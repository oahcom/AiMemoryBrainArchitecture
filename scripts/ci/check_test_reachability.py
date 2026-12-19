#!/usr/bin/env python3
"""Fail when a repository test_*.py file is not reachable from CI workflows.

Reachability is decided by `unittest discover` roots and by explicit
references inside `.github/workflows/*.yml`. This is a structural check, not a
YAML or shell interpreter: it never executes a workflow.

The repository has 142 `test_*.py` files and all 142 are reachable today. That
number is the point. `repository-hygiene.yml` executes some of them from a
hand-written list, which is an instance of the coverage; this script is the
rule, so a new test file that no workflow runs fails the required gate instead
of appearing green.

The same rule is applied to gate-shaped scripts (#925): a
`scripts/**/{check,audit,validate,verify}_*.py` file counts as wired only when
its path or basename is an argument of a command in a `run:` block. A name in a
comment does not count, and neither does wiring the gate's own *test* -- that
confusion is what let `tests/test_policy_inheritance.py` run while
`scripts/check_policy_inheritance.py` ran nowhere.

The unwired set is baselined in `scripts/ci/baselines/gate-wiring.txt` with the
same doctrine as `scripts/ci/gate_ratchet.py`: a new unwired gate fails, and a
baselined gate that becomes wired fails until the line is removed. Every
baseline entry carries `expires_on=YYYY-MM-DD`; an expired entry that is still
unwired fails, so an exemption is a dated debt instead of a permanent green.

Two blind spots were closed after #1212. Workflows are read from both suffixes
GitHub honours, `.yml` and `.yaml`, so a `.yaml` workflow's `discover` root is
not invisible. And comments are stripped from the text both branches read, so a
test name that appears only in a comment -- and a `discover` command that only
appears in one -- is not executed by anything.

Two more were closed after the required-context review. Rule C used to be
advisory: a test wired through a call form that collects nothing printed a
warning and the gate stayed green. It now fails. And reachability was only ever
file -> reference; a `run:` that pointed at a deleted or renamed script was
invisible because the missing file was simply absent from the walk. Reference
integrity now checks reference -> file, including local `uses: ./path` actions.
"""

import fnmatch
import glob
import os
import re
import sys
from datetime import date
from pathlib import Path

GATE_NAME_RE = re.compile(r"^(?:check|audit|validate|verify)_.*\.py$")
RUN_KEY_RE = re.compile(r"^(?P<indent>[ ]*)(?:-\s+)?run:[ \t]*(?P<rest>.*)$")
RUN_BLOCK_RE = re.compile(r"^[|>][+-]?\d*$")
SHELL_SPLIT_RE = re.compile(r"[ \t\r\n;&|()<>]+")
BASELINE = Path("scripts") / "ci" / "baselines" / "gate-wiring.txt"
BASELINE_ENTRY_RE = re.compile(
    r"^(?P<path>\S+)\s+expires_on=(?P<date>\d{4}-\d{2}-\d{2})$"
)
# GitHub reads both suffixes; globbing only `*.yml` made a `.yaml` workflow's
# `discover` root and `run:` commands invisible.
WORKFLOW_GLOBS = ("*.yml", "*.yaml")

PYTHON_RE = re.compile(r"^(?:python(?:3(?:\.\d+)?)?(?:\.exe)?|py)$")
MAIN_GUARD_RE = re.compile(r"if\s+__name__\s*==\s*['\"]__main__['\"]")
SCRIPT_ENTRY_RE = re.compile(
    r"if\s+__name__\s*==\s*['\"]__main__['\"]|unittest\.main\s*\("
)
TESTCASE_RE = re.compile(r"^\s*class\s+\w+\s*\(.*\bTestCase\b", re.M)
LOAD_TESTS_RE = re.compile(r"^def load_tests\b", re.M)
# What unittest and pytest each collect: a TestCase subclass, a pytest-style
# `def test_*` function, a pytest-style `class Test*`, or unittest's load_tests
# hook. A file with none of them collects zero cases under every runner.
TEST_DEF_RE = re.compile(
    r"^\s*class\s+\w+\s*\(.*\bTestCase\b"
    r"|^\s*def test"
    r"|^\s*class Test"
    r"|^def load_tests\b",
    re.M,
)

# A token is treated as a repository path reference when it starts under one of
# these roots and ends in one of these suffixes. Globs, substitutions and
# command substitutions are shell patterns, not paths, and are skipped.
REFERENCE_ROOT_RE = re.compile(r"^(?:scripts|tests|\.github)/")
REFERENCE_EXT = (
    ".py", ".sh", ".ps1", ".json", ".yml", ".yaml",
    ".toml", ".md", ".txt", ".cfg", ".ini",
)
REFERENCE_PATTERN_CHARS = set("*?[]{}" + "$`")
LOCAL_USES_RE = re.compile(r"^\s*(?:-\s+)?uses:\s*(?P<path>\./\S+)")

DISCOVER_RE = re.compile(
    r"\bdiscover\b"
    r"\s+-s\s+(?P<root>'[^']*'|\"[^\"]*\"|[^\s;&|]+)"
    r"(?:\s+-p\s+(?P<pattern>'[^']*'|\"[^\"]*\"|[^\s;&|]+))?"
)


def unquote(value):
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def walk(root):
    """Return every repository directory, every test_*.py, and every gate script."""
    root_resolved = Path(root).resolve()
    directories, tests, gates = [], [], []
    for current, dirnames, filenames in os.walk(root):
        current_resolved = Path(current).resolve()
        dirnames[:] = [
            name
            for name in dirnames
            if name != ".git"
            and not (current_resolved == root_resolved and name == "_trusted_base")
        ]
        directories.append(current_resolved)
        for filename in filenames:
            path = (Path(current) / filename).resolve()
            if filename.startswith("test_") and filename.endswith(".py"):
                tests.append(path)
            elif GATE_NAME_RE.match(filename) and path.relative_to(root).parts[0] == "scripts":
                gates.append(path)
    return directories, sorted(tests), sorted(gates)


def read_workflows(root):
    pattern_dir = root / ".github" / "workflows"
    paths = sorted(
        glob.glob(str(pattern_dir / pattern)) for pattern in WORKFLOW_GLOBS
    )
    return [Path(path) for group in paths for path in group]


def workflow_text(workflow):
    """The workflow's text with every comment stripped, line count preserved.

    Both branches read this rather than the raw file (#1212). Rule B is
    substring matching, so a test name in a comment was reported as executed;
    and a commented-out `discover -s ...` was a discovery root. `strip_comment`
    is the same reading the gate branch already used, so the two branches now
    agree on the file.
    """
    return "\n".join(
        strip_comment(line)
        for line in workflow.read_text(encoding="utf-8").splitlines()
    )


def discovery_rules(workflows, root, directories):
    """Resolve every `discover -s <root>` to a directory plus a filename glob."""
    rules = []
    for workflow in workflows:
        for match in DISCOVER_RE.finditer(workflow_text(workflow)):
            raw_root = unquote(match.group("root"))
            pattern = unquote(match.group("pattern") or "test*.py")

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
                # A discovery root can be relative to a `working-directory:` or
                # to a `cd` earlier in the same step, so it need not exist at
                # the repository root. Match its path suffix against the real
                # directories and refuse to guess if more than one fits.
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


def stem_collisions(tests, root):
    """Return {stem: [paths]} for every stem shared by two or more test files.

    Rule B below is substring matching, so it is sound only while no two test
    files share a stem. This turns that precondition into a check: a collision
    makes the gate fail closed instead of reporting the shadowed file reachable.
    """
    by_stem = {}
    for test in tests:
        by_stem.setdefault(test.stem, []).append(test.relative_to(root).as_posix())
    return {stem: paths for stem, paths in by_stem.items() if len(paths) > 1}


def is_reachable(test, root, workflow_text, rules):
    for discovery_root, pattern in rules:
        if (
            discovery_root == test.parent or discovery_root in test.parents
        ) and fnmatch.fnmatch(test.name, pattern):
            return True

    # ponytail: Rule B is substring matching, so a new test whose name is
    # contained in an existing wired name is reported as reachable when it is
    # not -- scripts/ci/test_check_fmt.py is hidden by scripts/test_check_fmt.
    # That is the deliberate trade: the alternative is parsing every `run:`
    # block, and a basename-only matcher was already the wrong answer twice
    # (#834 nearly reported two wired files as residual). The trade is bounded
    # by stem_collisions() above, which fails closed before this runs. Upgrade
    # path: parse `run:` blocks and match whole arguments.
    relative = test.relative_to(root)
    return any(
        reference in workflow_text
        for reference in (
            relative.as_posix(),
            relative.name,
            relative.stem,
            ".".join(relative.with_suffix("").parts),
        )
    )


def strip_comment(line):
    """Drop a trailing shell comment, ignoring `#` inside quotes."""
    quote = None
    for index, char in enumerate(line):
        if quote:
            if char == quote:
                quote = None
        elif char in "'\"":
            quote = char
        elif char == "#" and (index == 0 or line[index - 1] in " \t;&|("):
            return line[:index]
    return line


def run_blocks(text):
    """Return the shell text of every `run:` block in a workflow file.

    A `run:` value is either inline (`run: cmd`) or a `|`/`>` block whose body
    is the more-indented lines that follow. Comments are stripped so a gate
    named only in a comment is not an executed argument. This is a structural
    reading of the YAML that workflows actually use here, not a parser.
    """
    lines = text.splitlines()
    blocks = []
    index = 0
    while index < len(lines):
        match = RUN_KEY_RE.match(lines[index])
        if not match:
            index += 1
            continue
        rest, indent = match.group("rest").strip(), len(match.group("indent"))
        index += 1
        if RUN_BLOCK_RE.match(rest):
            body = []
            while index < len(lines):
                line = lines[index]
                if line.strip() and len(line) - len(line.lstrip()) <= indent:
                    break
                body.append(line)
                index += 1
            rest = "\n".join(body)
        blocks.append("\n".join(strip_comment(line) for line in rest.splitlines()))
    return blocks


def gate_wiring(gates, workflows, root):
    """Return {gate path: True/False} for wiring by an executed `run:` command.

    An argument matches when it is the gate's repository-relative path or its
    basename. Both are compared as whole tokens, so `check_policy_inheritance`
    in a comment, `tests/test_policy_inheritance.py`, and
    `scripts/check_policy_inheritance.py.bak` are all non-matches.
    """
    tokens = set()
    for workflow in workflows:
        for block in run_blocks(workflow.read_text(encoding="utf-8")):
            # Quotes are stripped per token because a gate is sometimes handed
            # to a wrapper as one quoted argument, e.g. gate_ratchet.py
            # --command "python3 scripts/check_bilingual_docs_full.py".
            tokens.update(
                token.strip("'\"")
                for token in SHELL_SPLIT_RE.split(block)
                if token.strip("'\"")
            )

    wired = {}
    for gate in gates:
        relative = gate.relative_to(root).as_posix()
        wired[relative] = relative in tokens or gate.name in tokens
    return wired


def collectability_calls(workflows):
    """[(kind, path token)] for python invocations that name a test file.

    The same structural reading of `run:` tokens gate_wiring uses: no YAML
    parse, no shell, nothing executed.
    """
    calls = []
    for workflow in workflows:
        for block in run_blocks(workflow.read_text(encoding="utf-8")):
            for line in block.splitlines():
                tokens = [t for t in (tok.strip("'\"") for tok in SHELL_SPLIT_RE.split(line)) if t]
                for index, token in enumerate(tokens):
                    if not PYTHON_RE.match(token):
                        continue
                    rest = tokens[index + 1:]
                    while rest and rest[0].startswith("-") and rest[0] != "-m":
                        rest = rest[1:]
                    if rest[:2] == ["-m", "unittest"]:
                        calls.extend(
                            ("ZERO_COLLECTION", arg)
                            for arg in rest[2:]
                            if arg.endswith(".py") and not arg.startswith("-")
                        )
                    elif rest[:2] == ["-m", "pytest"]:
                        calls.extend(
                            ("PYTEST_ZERO", arg)
                            for arg in rest[2:]
                            if arg.endswith(".py") and not arg.startswith("-")
                        )
                    elif rest and rest[0].endswith(".py"):
                        calls.append(("MISSING_ENTRYPOINT", rest[0]))
    return calls


def execution_collectability(workflows, tests, root, reachable):
    """Rule C (blocking): every reachable test file must collect at least one case.

    A call site that cannot collect is a finding:

    - `python X.py` collects nothing without a `__main__` guard or
      `unittest.main()`.
    - `python -m unittest X.py` collects nothing when X has no TestCase
      subclass and no load_tests hook.
    - `python -m pytest X.py` collects nothing when X defines no test at all.

    Independently, a reachable test file with zero test definitions is a
    finding unless a workflow runs it directly as a script (`python X.py`) --
    that is the single-shot form, where the module body is the whole check.
    Non-test scripts are never a collection question: they are not in `tests`
    and are skipped by construction, so a check_*.py gate that runs once is not
    misreported.

    `-m pytest` over `def test_` is never reported, and neither is a plain
    script.
    """
    known = {test.resolve() for test in tests}
    findings = {}
    script_calls = set()
    for kind, raw in collectability_calls(workflows):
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


def referenced_paths(workflows, root):
    """[(workflow, line, path)] for path-shaped references in a workflow.

    Covers inline `run:`, block `run:`, and local `uses: ./path` actions. The
    whole comment-stripped workflow is scanned so a reference keeps its line
    number in the message; globs and `${{ }}` expressions are patterns, not
    paths, and are skipped.
    """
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
                    # A local action is any repo path, not only scripts/tests;
                    # it may be a directory and need not carry a suffix.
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
    """Return {path: expires_on date} for the gate-wiring baseline.

    An entry without `expires_on=YYYY-MM-DD` is incomplete, not a pass: the
    baseline is a dated debt list, and a line that cannot say when it expires is
    exactly the permanent exemption this ratchet exists to prevent.
    """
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
        root = (
            Path(argv[1]).resolve()
            if len(argv) == 2
            else Path(__file__).resolve().parent.parent.parent
        )
        if not (root / ".github" / "workflows").is_dir():
            raise OSError("no .github/workflows under %s" % root)

        workflows = read_workflows(root)
        text = "\n".join(workflow_text(workflow) for workflow in workflows)
        directories, tests, gates = walk(root)

        collisions = stem_collisions(tests, root)
        if collisions:
            for stem, paths in sorted(collisions.items()):
                print(
                    "::error::Test file stem %r is shared by %s. Rule B matches "
                    "by substring, so it cannot tell them apart and would report "
                    "the unreferenced one reachable." % (stem, " and ".join(paths)),
                    file=sys.stderr,
                )
            return 1

        rules = discovery_rules(workflows, root, directories)

        reachable = [
            test for test in tests
            if is_reachable(test, root, text, rules)
        ]
        unreachable = [
            test.relative_to(root).as_posix()
            for test in tests
            if test not in reachable
        ]

        wired = gate_wiring(gates, workflows, root)
        baseline = read_baseline(root)
        unwired = sorted(path for path, ok in wired.items() if not ok)
        new_unwired = [path for path in unwired if path not in baseline]
        stale = sorted(set(baseline) - set(unwired))
        expired = sorted(
            path for path in unwired
            if path in baseline and baseline[path] <= date.today()
        )
        collectability = execution_collectability(workflows, tests, root, reachable)
        dangling = dangling_references(workflows, root)
    except (OSError, UnicodeError) as exc:
        print("::error::Test reachability could not be checked: %s" % exc, file=sys.stderr)
        return 2

    failed = False
    if unreachable:
        failed = True
        for path in unreachable:
            print(path)
        print(
            "::error::Test reachability: %d of %d test files are executed by no "
            "workflow. Wire them, or the next one arrives silently."
            % (len(unreachable), len(tests)),
            file=sys.stderr,
        )

    for path in new_unwired:
        print(path)
    if new_unwired:
        failed = True
        print(
            "::error::Gate wiring: %d gate-shaped script(s) are executed by no "
            "workflow and are not in %s. Wire them, or the next one arrives "
            "silently (#925)." % (len(new_unwired), BASELINE.as_posix()),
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

    # Rule C blocks. A call site that collects zero tests is the "green but
    # empty" shape this gate exists to prevent, so it cannot stay a warning.
    for kind, path in collectability:
        failed = True
        print(
            "::error::Execution collectability (%s): %s collects no tests under "
            "the call form its workflow uses." % (kind, path),
            file=sys.stderr,
        )

    # Reference integrity: reachability alone only proves file -> reference.
    # A `run:` that points at a deleted or renamed script must fail too.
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
