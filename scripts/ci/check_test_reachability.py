#!/usr/bin/env python3
"""Fail when a repository test_*.py file is not reachable from CI workflows.

Reachability is decided by `unittest discover` roots and by explicit command
references inside automatically triggered `.github/workflows/*.{yml,yaml}`
workflows (plus `workflow_call` workflows invoked by an automatic workflow and
repo-local `.sh` scripts executed from their `run:` blocks). Workflows are
parsed with `yaml.safe_load()` rather than regex heuristics, and this checker
never executes any workflow or shell command.

Workflows triggered only by manual events (such as `workflow_dispatch`) do NOT
make tests or gates count as reachable; references appearing only in
manual-only workflows are reported separately so orphaned tests cannot hide
behind unexecuted workflows.

The same rule is applied to gate-shaped scripts (#925): a
`scripts/**/{check,audit,validate,verify}_*.py` file counts as wired only when
its repository-relative path or basename is an exact shell token of an active
command in an automatic workflow (or an invoked repo-local `.sh` script). A
name in a comment, `name:` field, `echo`/`printf` statement, or disabled
(`if: false`) job/step does not count, and neither does wiring the gate's own
*test*.

The unwired set is baselined in `scripts/ci/baselines/gate-wiring.txt` with
`expires_on=YYYY-MM-DD` entries. Rule C (execution collectability) blocks when
a reachable test file collects zero tests under its workflow call form, and
reference integrity (REFERENCE_DANGLING) checks reference -> file across
workflows.
"""

from datetime import date
import fnmatch
import os
from pathlib import Path
import re
import sys

_CI_DIR = str(Path(__file__).resolve().parent)
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

from reachability_workflow_parser import (  # noqa: E402
    DEFAULT_AUTO_TRIGGERS,
    DEFAULT_MAX_SHELL_DEPTH,
    DEFAULT_MAX_WORKFLOW_CALL_DEPTH,
    DEFAULT_MAX_YAML_BYTES,
    ENV_AUTO_TRIGGERS,
    ENV_MAX_SHELL_DEPTH,
    ENV_MAX_WORKFLOW_CALL_DEPTH,
    ENV_MAX_YAML_BYTES,
    ParsedWorkflow,
    REFERENCE_PATTERN_CHARS,
    REFERENCE_ROOT_RE,
    ReachabilityConfig,
    SHELL_SPLIT_RE,
    WORKFLOW_GLOBS,
    classify_workflows,
    collect_active_shell_blocks,
    extract_commands_from_blocks,
    extract_exec_tokens,
    extract_triggers,
    _execution_targets,
    is_disabled_if,
    load_config,
    normalize_token,
    parse_workflow,
    read_workflows,
    strip_comment,
    unquote,
)

GATE_NAME_RE = re.compile(r"^(?:check|audit|validate|verify)_.*\.py$")
BASELINE = Path("scripts") / "ci" / "baselines" / "gate-wiring.txt"
BASELINE_ENTRY_RE = re.compile(
    r"^(?P<path>\S+)\s+expires_on=(?P<date>\d{4}-\d{2}-\d{2})$"
)

PYTHON_RE = re.compile(r"^(?:python(?:3(?:\.\d+)?)?(?:\.exe)?|py)$")
SCRIPT_ENTRY_RE = re.compile(
    r"if\s+__name__\s*==\s*['\"]__main__['\"]|unittest\.main\s*\("
)
TESTCASE_RE = re.compile(r"^\s*class\s+\w+\s*\(.*\bTestCase\b", re.M)
LOAD_TESTS_RE = re.compile(r"^def load_tests\b", re.M)
TEST_DEF_RE = re.compile(
    r"^\s*class\s+\w+\s*\(.*\bTestCase\b"
    r"|^\s*def test"
    r"|^\s*class Test"
    r"|^def load_tests\b",
    re.M,
)

REFERENCE_EXT = (
    ".py", ".sh", ".ps1", ".json", ".yml", ".yaml",
    ".toml", ".md", ".txt", ".cfg", ".ini",
)
LOCAL_USES_RE = re.compile(r"^\s*(?:-\s+)?uses:\s*(?P<path>\./\S+)")

def walk(root):
    """Return every repository directory, every test_*.py, and every gate script."""
    root_resolved = Path(root).resolve()
    directories, tests, gates = [], [], []
    for current, dirnames, filenames in os.walk(root):
        current_resolved = Path(current).resolve()
        kept_dirnames = []
        for name in dirnames:
            if name == ".git" or (current_resolved == root_resolved and name == "_trusted_base"):
                continue
            directory = (Path(current) / name).resolve()
            try:
                directory.relative_to(root_resolved)
            except ValueError as exc:
                raise OSError(
                    "repository directory symlink escapes root: %s"
                    % (Path(current) / name)
                ) from exc
            kept_dirnames.append(name)
        dirnames[:] = kept_dirnames
        directories.append(current_resolved)
        for filename in filenames:
            path = (Path(current) / filename).resolve()
            try:
                relative_path = path.relative_to(root_resolved)
            except ValueError as exc:
                raise OSError(
                    "repository file symlink escapes root: %s" % (Path(current) / filename)
                ) from exc
            if filename.startswith("test_") and filename.endswith(".py"):
                tests.append(path)
            elif GATE_NAME_RE.match(filename) and relative_path.parts[0] == "scripts":
                gates.append(path)
    return directories, sorted(tests), sorted(gates)


def discovery_rules(commands, root, directories):
    """Resolve every `discover -s <root>` in active commands to (dir, glob)."""
    rules = []
    for _, tokens in commands:
        discovery = _unittest_discover_options(tokens)
        if discovery is None:
            continue
        raw_root, pattern = discovery

        candidate = (root / raw_root).resolve()
        try:
            candidate.relative_to(root)
        except ValueError:
            raise OSError(
                "unittest discovery root escapes repository: %r" % raw_root
            )

        if candidate.is_dir():
            matches = [candidate]
        else:
            parts = Path(raw_root).parts
            matches = [
                directory
                for directory in directories
                if directory != root
                and directory.relative_to(root).parts[-len(parts):] == parts
            ]

        if len(matches) > 1:
            raise OSError(
                "ambiguous unittest discovery root %r: %s"
                % (
                    raw_root,
                    ", ".join(
                        path.relative_to(root).as_posix() for path in matches
                    ),
                )
            )
        if matches:
            rules.append((matches[0], pattern))
    return rules


def _unittest_discover_options(tokens):
    """Return (start_directory, pattern) only for real unittest discovery calls."""
    if not tokens:
        return None
    command = Path(tokens[0]).name
    if command == "unittest":
        index = 1
    elif PYTHON_RE.match(command):
        invocation = _python_invocation(tokens)
        if invocation is None or invocation[0] != "module" or invocation[1] != "unittest":
            return None
        index = invocation[2]
    else:
        return None
    if index >= len(tokens) or tokens[index] != "discover":
        return None

    start_directory = None
    pattern = "test*.py"
    args = tokens[index + 1:]
    index = 0
    value_options = {
        "-s": "start", "--start-directory": "start",
        "-p": "pattern", "--pattern": "pattern",
        "-t": "skip", "--top-level-directory": "skip",
        "-k": "skip", "--test-name-pattern": "skip",
    }
    while index < len(args):
        token = args[index]
        if token == "--":
            break
        option, separator, attached = token.partition("=")
        if separator and option in ("--start-directory", "--pattern"):
            if option == "--start-directory":
                start_directory = attached
            else:
                pattern = attached
            index += 1
            continue
        if token in value_options:
            kind = value_options[token]
            if index + 1 < len(args):
                if kind == "start":
                    start_directory = args[index + 1]
                elif kind == "pattern":
                    pattern = args[index + 1]
                index += 2
            else:
                index += 1
            continue
        if token.startswith("-s") and token != "-s":
            start_directory = token[2:]
        elif token.startswith("-p") and token != "-p":
            pattern = token[2:]
        index += 1

    if not start_directory:
        return None
    return unquote(start_directory), unquote(pattern)


PYTHON_FLAGS_WITH_VALUE = frozenset({"-X", "-W", "-Q", "--check-hash-based-pycs"})


def _python_invocation(tokens):
    """Return (kind, target, next-index) after Python interpreter options."""
    index = 1
    while index < len(tokens):
        token = tokens[index]
        if token == "-c" or token in ("-h", "--help", "-V", "--version"):
            return None
        if token == "-m":
            if index + 1 >= len(tokens):
                return None
            return "module", tokens[index + 1], index + 2
        if token in PYTHON_FLAGS_WITH_VALUE:
            index += 2
            continue
        if token.startswith("-"):
            index += 1
            continue
        return "script", token, index + 1
    return None


def stem_collisions(tests, root):
    """Return {stem: [paths]} for every stem shared by two or more test files.

    Rule B matches exact tokens including bare basenames and stems (for
    invocations after `cd`), so two test files sharing the exact same stem
    cannot be disambiguated by a bare stem token. Failing closed here prevents
    a shadowed file from being reported reachable.
    """
    by_stem = {}
    for test in tests:
        by_stem.setdefault(test.stem, []).append(test.relative_to(root).as_posix())
    return {stem: paths for stem, paths in by_stem.items() if len(paths) > 1}


def is_reachable(test, root, exec_tokens, rules):
    for discovery_root, pattern in rules:
        if (
            discovery_root == test.parent or discovery_root in test.parents
        ) and fnmatch.fnmatch(test.name, pattern):
            return True

    relative = test.relative_to(root)
    return any(
        reference in exec_tokens
        for reference in (
            relative.as_posix(),
            relative.name,
            relative.stem,
            ".".join(relative.with_suffix("").parts),
        )
    )


def manual_only_references(
    manual_workflows, tests, gates, root, directories, max_shell_depth,
    max_nested_depth,
):
    """Find tests and gates referenced only in manual-only workflows."""
    test_refs = {}
    gate_refs = {}
    for wf in manual_workflows:
        blocks = collect_active_shell_blocks(
            [wf], root, max_shell_depth=max_shell_depth,
            max_nested_depth=max_nested_depth,
        )
        commands = extract_commands_from_blocks(
            blocks, max_nested_depth=max_nested_depth
        )
        tokens = extract_exec_tokens(commands)
        try:
            rules = discovery_rules(commands, root, directories)
        except OSError:
            rules = []
        for test in tests:
            if is_reachable(test, root, tokens, rules):
                rel = test.relative_to(root).as_posix()
                test_refs.setdefault(rel, []).append(wf.rel_path)
        for gate in gates:
            rel = gate.relative_to(root).as_posix()
            if rel in tokens or gate.name in tokens:
                gate_refs.setdefault(rel, []).append(wf.rel_path)
    return test_refs, gate_refs


def gate_wiring(gates, exec_tokens, root):
    """Return {gate path: True/False} for wiring by an executed `run:` command."""
    wired = {}
    for gate in gates:
        relative = gate.relative_to(root).as_posix()
        wired[relative] = relative in exec_tokens or gate.name in exec_tokens
    return wired


def collectability_calls(commands):
    """[(kind, path token)] for python invocations that name a test file."""
    calls = []
    for _, tokens in commands:
        if not tokens or not PYTHON_RE.match(Path(tokens[0]).name):
            continue
        invocation = _python_invocation(tokens)
        if invocation is None:
            continue
        kind, target, next_index = invocation
        rest = tokens[next_index:]
        if kind == "module" and target == "unittest":
            if rest[:1] == ["discover"]:
                continue
            calls.extend(
                ("ZERO_COLLECTION", normalize_token(arg))
                for arg in _execution_targets(tokens)
                if arg.endswith(".py") and not arg.startswith("-")
            )
        elif kind == "module" and target == "pytest":
            calls.extend(
                ("PYTEST_ZERO", normalize_token(arg))
                for arg in _execution_targets(tokens)
                if arg.endswith(".py") and not arg.startswith("-")
            )
        elif kind == "script" and target.endswith(".py"):
            calls.append(("MISSING_ENTRYPOINT", normalize_token(target)))
    return calls


def execution_collectability(commands, tests, root, reachable):
    """Rule C (blocking): every reachable test file must collect at least one case."""
    known = {test.resolve() for test in tests}
    findings = {}
    script_calls = set()
    for kind, raw in collectability_calls(commands):
        path = (root / unquote(raw)).resolve()
        if path not in known:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if kind == "MISSING_ENTRYPOINT":
            script_calls.add(path)
            if SCRIPT_ENTRY_RE.search(text):
                continue
        elif kind == "ZERO_COLLECTION":
            if TESTCASE_RE.search(text) or LOAD_TESTS_RE.search(text):
                continue
        elif kind == "PYTEST_ZERO":
            if TEST_DEF_RE.search(text):
                continue
        findings.setdefault(path, kind)

    for test in reachable:
        path = test.resolve()
        if path in findings or path in script_calls:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if TEST_DEF_RE.search(text):
            continue
        findings[path] = "NO_TESTS"

    return sorted(
        (kind, path.relative_to(root).as_posix())
        for path, kind in findings.items()
    )


def workflow_text(workflow):
    """The workflow's text with every comment stripped, line count preserved."""
    return "\n".join(
        strip_comment(line)
        for line in workflow.read_text(encoding="utf-8").splitlines()
    )


def referenced_paths(workflows, root):
    """[(workflow, line, path)] for path-shaped references in a workflow."""
    found = []
    for workflow in workflows:
        name = workflow.relative_to(root).as_posix()
        for number, line in enumerate(workflow_text(workflow).splitlines(), 1):
            uses = LOCAL_USES_RE.match(line)
            if uses:
                candidates = [uses.group("path")]
            else:
                candidates = [
                    token.strip("'\"") for token in SHELL_SPLIT_RE.split(line)
                ]
            for token in candidates:
                if not token or any(char in token for char in REFERENCE_PATTERN_CHARS):
                    continue
                path = token[2:] if token.startswith("./") else token
                if uses:
                    if path == token:
                        continue
                elif not path.endswith(REFERENCE_EXT):
                    continue
                if not uses and not REFERENCE_ROOT_RE.match(path):
                    continue
                found.append((name, number, path))
    return found


def dangling_references(workflows, root):
    """Return [(workflow, line, path)] for references to files that are gone."""
    missing = set()
    for workflow, number, path in referenced_paths(workflows, root):
        if not (root / path).exists():
            missing.add((workflow, number, path))
    return sorted(missing)


def read_baseline(root):
    """Return {path: expires_on date} for the gate-wiring baseline."""
    path = root / BASELINE
    if not path.is_file():
        raise OSError("gate-wiring baseline not found: %s" % BASELINE.as_posix())
    entries = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = BASELINE_ENTRY_RE.match(stripped)
        if not match:
            raise OSError(
                "gate-wiring baseline entry needs `expires_on=YYYY-MM-DD`: %r"
                % stripped
            )
        try:
            expires = date.fromisoformat(match.group("date"))
        except ValueError:
            raise OSError(
                "gate-wiring baseline entry has an invalid expires_on: %r"
                % stripped
            )
        entries[match.group("path")] = expires
    return entries


def main(argv):
    if len(argv) > 2:
        print("usage: %s [repository-root]" % Path(argv[0]).name, file=sys.stderr)
        return 2

    try:
        config = load_config()
        root = (
            Path(argv[1]).resolve()
            if len(argv) == 2
            else Path(__file__).resolve().parent.parent.parent
        )
        if not (root / ".github" / "workflows").is_dir():
            raise OSError("no .github/workflows under %s" % root)

        workflow_paths = read_workflows(root)
        parsed_workflows = [
            parse_workflow(wf, root, max_yaml_bytes=config.max_yaml_bytes)
            for wf in workflow_paths
        ]
        auto_workflows, manual_workflows = classify_workflows(parsed_workflows, config)
        directories, tests, gates = walk(root)

        collisions = stem_collisions(tests, root)
        if collisions:
            for stem, paths in sorted(collisions.items()):
                print(
                    "::error::Test file stem %r is shared by %s. Bare basename/stem "
                    "matching cannot distinguish them and would report the "
                    "unreferenced one reachable." % (stem, " and ".join(paths)),
                    file=sys.stderr,
                )
            return 1

        active_blocks = collect_active_shell_blocks(
            auto_workflows, root, max_shell_depth=config.max_shell_depth,
            max_nested_depth=config.max_nested_depth,
        )
        active_commands = extract_commands_from_blocks(
            active_blocks, max_nested_depth=config.max_nested_depth
        )
        exec_tokens = extract_exec_tokens(active_commands)
        rules = discovery_rules(active_commands, root, directories)

        reachable = [
            test for test in tests
            if is_reachable(test, root, exec_tokens, rules)
        ]
        unreachable = [
            test.relative_to(root).as_posix()
            for test in tests
            if test not in reachable
        ]

        wired = gate_wiring(gates, exec_tokens, root)
        baseline = read_baseline(root)
        unwired = sorted(path for path, ok in wired.items() if not ok)
        new_unwired = [path for path in unwired if path not in baseline]
        stale = sorted(set(baseline) - set(unwired))
        expired = sorted(
            path for path in unwired
            if path in baseline and baseline[path] <= date.today()
        )
        collectability = execution_collectability(active_commands, tests, root, reachable)
        dangling = dangling_references(workflow_paths, root)
        manual_test_refs, manual_gate_refs = manual_only_references(
            manual_workflows,
            tests,
            gates,
            root,
            directories,
            config.max_shell_depth,
            config.max_nested_depth,
        )
    except (OSError, UnicodeError) as exc:
        print("::error::Test reachability could not be checked: %s" % exc, file=sys.stderr)
        return 2

    failed = False
    if unreachable:
        failed = True
        for path in unreachable:
            print(path)
            if path in manual_test_refs:
                print(
                    "::notice::Manual-only reference (not counted as reachable): %s "
                    "is referenced only in non-automatic workflow(s): %s"
                    % (path, ", ".join(sorted(manual_test_refs[path]))),
                    file=sys.stderr,
                )
        print(
            "::error::Test reachability: %d of %d test files are executed by no "
            "automatically triggered workflow. Wire them, or the next one arrives "
            "silently."
            % (len(unreachable), len(tests)),
            file=sys.stderr,
        )

    for path in new_unwired:
        print(path)
        if path in manual_gate_refs:
            print(
                "::notice::Manual-only gate reference (not counted as wired): %s "
                "is referenced only in non-automatic workflow(s): %s"
                % (path, ", ".join(sorted(manual_gate_refs[path]))),
                file=sys.stderr,
            )
    if new_unwired:
        failed = True
        print(
            "::error::Gate wiring: %d gate-shaped script(s) are executed by no "
            "automatically triggered workflow and are not in %s. Wire them, or the "
            "next one arrives silently (#925)." % (len(new_unwired), BASELINE.as_posix()),
            file=sys.stderr,
        )

    for path in stale:
        print(
            "::error::Gate wiring baseline is stale (now wired or gone): %s" % path,
            file=sys.stderr,
        )
        failed = True

    for path in expired:
        print(
            "::error::Gate wiring baseline entry expired (expires_on %s): %s. "
            "Wire it or re-justify it with a new expires_on."
            % (baseline[path].isoformat(), path),
            file=sys.stderr,
        )
        failed = True

    for kind, path in collectability:
        failed = True
        print(
            "::error::Execution collectability (%s): %s collects no tests under "
            "the call form its workflow uses." % (kind, path),
            file=sys.stderr,
        )

    for workflow, number, path in dangling:
        failed = True
        print(
            "::error::Reference integrity (REFERENCE_DANGLING): %s:%d references "
            "%s, which does not exist." % (workflow, number, path),
            file=sys.stderr,
        )

    if failed:
        return 1

    print(
        "Workflows: %d automatic, %d manual-only (excluded from reachability)"
        % (len(auto_workflows), len(manual_workflows)),
        file=sys.stderr,
    )
    print(
        "Test reachability: %d test files, %d reachable, 0 unreachable"
        % (len(tests), len(reachable)),
        file=sys.stderr,
    )
    print(
        "Gate wiring: %d gate scripts, %d unwired, %d baselined, %d expired"
        % (len(gates), len(unwired), len(baseline), len(expired)),
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
