#!/usr/bin/env python3
"""YAML workflow and shell command parser for check_test_reachability.py.

Parses `.github/workflows/*.{yml,yaml}` with `yaml.safe_load()`, classifies
automatically triggered vs manual-only workflows (including transitive
`workflow_call` promotion), extracts active `run:` blocks while skipping
statically disabled (`if: false`) jobs/steps, and tokenizes executable shell
commands without executing anything.
"""

from dataclasses import dataclass, field
import glob
import os
from pathlib import Path
import re
import shlex
import yaml

WORKFLOW_GLOBS = ("*.yml", "*.yaml")
SHELL_SPLIT_RE = re.compile(r"[ \t\r\n;&|()<>]+")

DEFAULT_AUTO_TRIGGERS = (
    "pull_request",
    "pull_request_target",
    "push",
    "merge_group",
    "schedule",
)
# Only events which GitHub can emit without a human explicitly dispatching a
# workflow (or a reusable-workflow caller) may establish automatic reachability.
ALLOWED_AUTO_TRIGGERS = frozenset({
    "branch_protection_rule", "check_run", "check_suite", "create",
    "delete", "deployment", "deployment_status", "discussion",
    "discussion_comment", "fork", "gollum", "issue_comment", "issues",
    "label", "merge_group", "milestone", "page_build", "pull_request",
    "pull_request_review", "pull_request_review_comment",
    "pull_request_target", "push", "registry_package", "release",
    "repository_dispatch", "schedule", "status", "watch", "workflow_run",
})
MAX_AUTO_TRIGGER_ENV_BYTES = 512
ENV_AUTO_TRIGGERS = "AIMBA_REACHABILITY_AUTO_TRIGGERS"
ENV_MAX_SHELL_DEPTH = "AIMBA_REACHABILITY_MAX_SHELL_DEPTH"
ENV_MAX_WORKFLOW_CALL_DEPTH = "AIMBA_REACHABILITY_MAX_WORKFLOW_CALL_DEPTH"
ENV_MAX_NESTED_DEPTH = "AIMBA_REACHABILITY_MAX_NESTED_DEPTH"
ENV_MAX_YAML_BYTES = "AIMBA_REACHABILITY_MAX_YAML_BYTES"
DEFAULT_MAX_SHELL_DEPTH = 4
DEFAULT_MAX_WORKFLOW_CALL_DEPTH = 4
DEFAULT_MAX_NESTED_DEPTH = 4
DEFAULT_MAX_YAML_BYTES = 4 * 1024 * 1024
MAX_DEPTH_LIMIT = 32
MAX_YAML_BYTES_LIMIT = 16 * 1024 * 1024

DISABLED_IF_RE = re.compile(r"^\$\{\{\s*false\s*\}\}$", re.I)
ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=.*$")
NON_EXEC_COMMANDS = frozenset({
    "echo", "printf", ":", "true", "false", "test", "[", "cat", "ls",
    "grep", "egrep", "fgrep", "chmod", "stat", "head", "tail", "wc",
    "file", "pwd", "which", "type", "readlink", "basename",
    "dirname", "find", "sed", "awk", "sort", "uniq", "cut", "tr",
    "tee", "touch", "mkdir", "rm", "cp", "mv", "install",
})
SHELL_KEYWORDS = frozenset(
    {"if", "then", "elif", "else", "fi", "do", "done", "while", "until", "case", "!", "{", "}"}
)
SHELL_INTERPRETERS = frozenset({"sh", "bash", "zsh", "dash", "ksh"})
COMMAND_FLAG_NESTED = frozenset({"--command", "--exec"})

REFERENCE_ROOT_RE = re.compile(r"^(?:scripts|tests|\.github)/")
REFERENCE_PATTERN_CHARS = set("*?[]{}" + "$`")
GITHUB_WORKSPACE_PREFIX_RE = re.compile(r"^\$\{?GITHUB_WORKSPACE\}?/")


@dataclass
class ParsedWorkflow:
    path: Path
    rel_path: str
    triggers: frozenset
    run_blocks: list = field(default_factory=list)
    called_workflows: list = field(default_factory=list)


@dataclass
class ReachabilityConfig:
    auto_triggers: frozenset
    max_shell_depth: int
    max_workflow_call_depth: int
    max_nested_depth: int
    max_yaml_bytes: int


def _parse_non_negative_int_env(name, default, max_value, allow_zero=True):
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw.strip())
    except ValueError as exc:
        raise OSError("invalid integer for %s: %r" % (name, raw)) from exc
    if value < 0:
        raise OSError("%s must be >= 0, got %d" % (name, value))
    if value == 0 and not allow_zero:
        raise OSError("%s must be > 0, got 0" % name)
    if value > max_value:
        raise OSError("%s must be <= %d, got %d" % (name, max_value, value))
    return value


def load_config():
    """Load env-var-driven limits and automatic trigger definitions."""
    raw_triggers = os.environ.get(ENV_AUTO_TRIGGERS)
    if raw_triggers is None or not raw_triggers.strip():
        triggers = frozenset(DEFAULT_AUTO_TRIGGERS)
    else:
        if len(raw_triggers.encode("utf-8")) > MAX_AUTO_TRIGGER_ENV_BYTES:
            raise OSError(
                "%s exceeds %d bytes"
                % (ENV_AUTO_TRIGGERS, MAX_AUTO_TRIGGER_ENV_BYTES)
            )
        triggers = frozenset(
            item.strip() for item in raw_triggers.split(",") if item.strip()
        )
        if not triggers:
            raise OSError("%s must specify at least one trigger" % ENV_AUTO_TRIGGERS)
        disallowed = triggers - ALLOWED_AUTO_TRIGGERS
        if disallowed:
            raise OSError(
                "%s contains non-automatic or unsupported trigger(s): %s; "
                "allowed automatic triggers: %s"
                % (
                    ENV_AUTO_TRIGGERS,
                    ", ".join(sorted(disallowed)),
                    ", ".join(sorted(ALLOWED_AUTO_TRIGGERS)),
                )
            )
    return ReachabilityConfig(
        auto_triggers=triggers,
        max_shell_depth=_parse_non_negative_int_env(
            ENV_MAX_SHELL_DEPTH, DEFAULT_MAX_SHELL_DEPTH, MAX_DEPTH_LIMIT
        ),
        max_workflow_call_depth=_parse_non_negative_int_env(
            ENV_MAX_WORKFLOW_CALL_DEPTH, DEFAULT_MAX_WORKFLOW_CALL_DEPTH,
            MAX_DEPTH_LIMIT,
        ),
        max_nested_depth=_parse_non_negative_int_env(
            ENV_MAX_NESTED_DEPTH, DEFAULT_MAX_NESTED_DEPTH, MAX_DEPTH_LIMIT
        ),
        max_yaml_bytes=_parse_non_negative_int_env(
            ENV_MAX_YAML_BYTES, DEFAULT_MAX_YAML_BYTES, MAX_YAML_BYTES_LIMIT,
            allow_zero=False,
        ),
    )


def unquote(value):
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def is_disabled_if(value):
    """Return True when a GitHub Actions `if:` condition is statically false."""
    if value is False:
        return True
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.lower() == "false" or DISABLED_IF_RE.match(stripped):
            return True
    return False


def extract_triggers(data):
    """Extract workflow `on:` triggers, handling PyYAML's YAML 1.1 `True` key."""
    if "on" in data:
        on_value = data["on"]
    elif True in data:
        on_value = data[True]
    else:
        on_value = None

    if isinstance(on_value, str):
        return frozenset({on_value})
    if isinstance(on_value, list):
        return frozenset(str(item) for item in on_value if isinstance(item, str))
    if isinstance(on_value, dict):
        return frozenset(str(key) for key in on_value.keys())
    return frozenset()


def read_workflows(root):
    """Return sorted resolved paths of all `.github/workflows/*.{yml,yaml}` files."""
    pattern_dir = root / ".github" / "workflows"
    found = set()
    for pattern in WORKFLOW_GLOBS:
        for match in glob.glob(str(pattern_dir / pattern)):
            found.add(Path(match).resolve())
    return sorted(found)


def parse_workflow(workflow, root, max_yaml_bytes=DEFAULT_MAX_YAML_BYTES):
    """Parse a workflow YAML file with yaml.safe_load() and extract active steps."""
    try:
        rel_path = workflow.resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError as exc:
        raise OSError("workflow path escapes repository: %s" % workflow) from exc
    size = workflow.stat().st_size
    if size > max_yaml_bytes:
        raise OSError(
            "workflow %s exceeds max YAML size (%d > %d bytes)"
            % (rel_path, size, max_yaml_bytes)
        )
    raw = workflow.read_text(encoding="utf-8")
    try:
        data = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        raise OSError(
            "invalid YAML in %s: %s" % (rel_path, exc)
        ) from exc
    if not isinstance(data, dict):
        raise OSError(
            "workflow %s must parse to a YAML mapping"
            % rel_path
        )

    triggers = extract_triggers(data)
    run_blocks_list = []
    called_workflows = []

    jobs = data.get("jobs")
    if isinstance(jobs, dict):
        for job in jobs.values():
            if not isinstance(job, dict) or is_disabled_if(job.get("if")):
                continue
            job_uses = job.get("uses")
            if isinstance(job_uses, str):
                stripped_uses = job_uses.strip()
                if stripped_uses.startswith("./"):
                    called_workflows.append(stripped_uses[2:])
            steps = job.get("steps")
            if not isinstance(steps, list):
                continue
            for step in steps:
                if not isinstance(step, dict) or is_disabled_if(step.get("if")):
                    continue
                step_run = step.get("run")
                if isinstance(step_run, str):
                    run_blocks_list.append(step_run)

    return ParsedWorkflow(
        path=workflow,
        rel_path=rel_path,
        triggers=triggers,
        run_blocks=run_blocks_list,
        called_workflows=called_workflows,
    )


def classify_workflows(parsed_workflows, config):
    """Split workflows into effective automatic vs manual-only workflows.

    A workflow is automatic if its `on:` triggers intersect `config.auto_triggers`,
    or if it defines `workflow_call` and is invoked via `uses: ./.github/workflows/...`
    by an effective automatic workflow (transitively up to `max_workflow_call_depth`).
    """
    by_rel = {wf.rel_path: wf for wf in parsed_workflows}
    auto_rels = set()
    frontier = []

    for wf in parsed_workflows:
        if wf.triggers & config.auto_triggers:
            auto_rels.add(wf.rel_path)
            frontier.append((wf, 0))

    while frontier:
        current, depth = frontier.pop(0)
        if depth >= config.max_workflow_call_depth:
            continue
        for target_rel in current.called_workflows:
            norm = Path(target_rel).as_posix()
            target = by_rel.get(norm)
            if (
                target is not None
                and "workflow_call" in target.triggers
                and norm not in auto_rels
            ):
                auto_rels.add(norm)
                frontier.append((target, depth + 1))

    auto_wfs = [wf for wf in parsed_workflows if wf.rel_path in auto_rels]
    manual_wfs = [wf for wf in parsed_workflows if wf.rel_path not in auto_rels]
    return auto_wfs, manual_wfs


def strip_comment(line):
    """Drop a trailing shell comment, respecting quotes and backslash escapes."""
    quote = None
    escaped = False
    for index, char in enumerate(line):
        if escaped:
            escaped = False
            continue
        if quote == "'":
            if char == "'":
                quote = None
        elif quote == '"':
            if char == "\\":
                escaped = True
            elif char == '"':
                quote = None
        else:
            if char == "\\":
                escaped = True
            elif char in ("'", '"'):
                quote = char
            elif char == "#" and (index == 0 or line[index - 1] in " \t;&|("):
                return line[:index]
    return line


def preprocess_shell(block):
    """Strip comments per line and join backslash line continuations."""
    logical_lines = []
    buf = []
    for raw_line in block.splitlines():
        cleaned = strip_comment(raw_line)
        stripped_r = cleaned.rstrip()
        trailing_backslashes = len(stripped_r) - len(stripped_r.rstrip("\\"))
        if trailing_backslashes % 2:
            buf.append(stripped_r[:-1] + " ")
        else:
            buf.append(cleaned)
            logical_lines.append("".join(buf))
            buf = []
    if buf:
        logical_lines.append("".join(buf))
    return logical_lines


def _split_shell_segments_with_operators(line):
    """Split commands while retaining &&/|| so constant-dead RHS is omitted."""
    segments = []
    buf = []
    quote = None
    escaped = False
    operator = ";"
    index = 0
    while index < len(line):
        char = line[index]
        if escaped:
            buf.append(char)
            escaped = False
            index += 1
            continue
        if quote:
            buf.append(char)
            if quote == '"' and char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            index += 1
            continue
        if char == "\\":
            buf.append(char)
            escaped = True
            index += 1
            continue
        if char in ("'", '"'):
            quote = char
            buf.append(char)
            index += 1
            continue
        if char in ";|&()":
            segment = "".join(buf).strip()
            if segment:
                segments.append((segment, operator))
            buf = []
            if char in "&|" and index + 1 < len(line) and line[index + 1] == char:
                operator = char * 2
                index += 2
            else:
                operator = char
                index += 1
            continue
        buf.append(char)
        index += 1
    segment = "".join(buf).strip()
    if segment:
        segments.append((segment, operator))
    return segments


def tokenize_segment(segment):
    """Tokenize a shell command segment using shlex with a safe fallback."""
    try:
        return shlex.split(segment, comments=False, posix=True)
    except ValueError:
        return [
            tok.strip("'\"")
            for tok in SHELL_SPLIT_RE.split(segment)
            if tok.strip("'\"")
        ]


def normalize_token(token):
    """Normalize a shell token for repo-relative path comparison."""
    cleaned = token.strip("'\"")
    cleaned = GITHUB_WORKSPACE_PREFIX_RE.sub("", cleaned)
    if cleaned.startswith("./"):
        cleaned = cleaned[2:]
    return cleaned


def _unwrap_command_tokens(tokens):
    """Strip shell/env wrappers and unwrap command/builtin invocations."""
    idx = 0
    length = len(tokens)
    while idx < length:
        tok = tokens[idx]
        if tok in SHELL_KEYWORDS or ENV_ASSIGN_RE.match(tok):
            idx += 1
            continue
        if tok == "env":
            idx += 1
            while idx < length:
                nxt = tokens[idx]
                if nxt == "-u" and idx + 1 < length:
                    idx += 2
                elif nxt.startswith("-") or ENV_ASSIGN_RE.match(nxt):
                    idx += 1
                else:
                    break
            continue
        if tok == "run_check":
            idx += 2
            continue
        if tok == "exec":
            idx += 1
            if idx < length and tokens[idx] == "-a":
                idx += 2
            continue
        if tok == "timeout":
            idx += 1
            while idx < length and tokens[idx].startswith("-"):
                option = tokens[idx]
                idx += 1
                if option in ("-k", "--kill-after", "-s", "--signal") and idx < length:
                    idx += 1
            if idx < length and not tokens[idx].startswith("-"):
                idx += 1
            continue
        if tok == "xargs":
            idx += 1
            value_options = {"-a", "-d", "-E", "-I", "-L", "-n", "-P", "-s"}
            while idx < length and tokens[idx].startswith("-"):
                option = tokens[idx]
                idx += 1
                if option in value_options and idx < length:
                    idx += 1
            continue
        if tok in ("command", "builtin"):
            wrapper = tok
            idx += 1
            if (
                wrapper == "command"
                and idx < length
                and tokens[idx] in ("-v", "-V")
            ):
                return []
            while idx < length and tokens[idx].startswith("-"):
                if tokens[idx] == "--":
                    idx += 1
                    break
                if wrapper == "command" and tokens[idx] == "-p":
                    idx += 1
                    continue
                break
            continue
        break
    return tokens[idx:]


def _positional_targets(tokens, value_options=()):
    """Return positional operands, excluding option values and option flags."""
    targets = []
    skip_value = False
    for token in tokens:
        if skip_value:
            skip_value = False
            continue
        option = token.split("=", 1)[0]
        if token.startswith("-"):
            if option in value_options and "=" not in token:
                skip_value = True
            continue
        targets.append(token)
    return targets


def _execution_targets(tokens):
    """Return only script/module operands that an invocation actually executes.

    Arbitrary command arguments are data, not evidence that a test or gate ran.
    """
    command = _unwrap_command_tokens(tokens)
    if not command:
        return []
    head = Path(command[0]).name
    args = command[1:]
    if head in SHELL_INTERPRETERS:
        for index, token in enumerate(args):
            if token == "-c":
                return []
            if token == "--":
                return args[index + 1:index + 2]
            if not token.startswith("-"):
                return [token]
        return []
    if head in ("source", "."):
        return args[:1]
    if re.match(r"^(?:python(?:3(?:\.\d+)?)?(?:\.exe)?|py)$", head):
        index = 0
        while index < len(args):
            token = args[index]
            if token == "-m":
                if index + 1 >= len(args):
                    return []
                module = args[index + 1]
                if module == "unittest" and args[index + 2:index + 3] == ["discover"]:
                    return []
                if module in ("unittest", "pytest"):
                    options = {"-s", "--start-directory", "-p", "--pattern", "-t",
                               "--top-level-directory", "-k", "--test-name-pattern",
                               "-c", "--config-file", "--rootdir", "--ignore",
                               "--confcutdir", "--basetemp", "-m", "--maxfail"}
                    return _positional_targets(args[index + 2:], options)
                return [module]
            if token == "-c" or token in ("-h", "--help", "-V", "--version"):
                return []
            if token in ("-X", "-W", "-Q", "--check-hash-based-pycs"):
                index += 2
                continue
            if token.startswith("-"):
                index += 1
                continue
            return [token]
        return []
    if head in ("pytest", "unittest"):
        if head == "unittest" and args[:1] == ["discover"]:
            return []
        options = {"-s", "--start-directory", "-p", "--pattern", "-t",
                   "--top-level-directory", "-k", "--test-name-pattern",
                   "-c", "--config-file", "--rootdir", "--ignore",
                   "--confcutdir", "--basetemp", "-m", "--maxfail"}
        return _positional_targets(args, options)
    if head in NON_EXEC_COMMANDS:
        return []
    return command[:1]


def extract_commands_from_blocks(blocks, max_nested_depth=DEFAULT_MAX_NESTED_DEPTH):
    """Extract executable (segment, tokens) pairs from shell `run:` blocks."""
    results = []

    def _visit(text, depth):
        active_loop = None
        conditions = []
        last_status = None
        for logical in preprocess_shell(text):
            for segment, operator in _split_shell_segments_with_operators(logical):
                tokens = tokenize_segment(segment)
                if not tokens:
                    continue
                keyword = tokens[0]
                if keyword == "if":
                    condition = tokens[1:] == ["true"] or tokens[1:] == ["false"]
                    outcome = (tokens[1] == "true") if condition else None
                    parent_active = all(c["active"] for c in conditions)
                    conditions.append({
                        "parent": parent_active,
                        "taken": outcome,
                        "active": parent_active and outcome is not False,
                    })
                    if condition:
                        last_status = outcome
                        continue
                    tokens = tokens[1:]
                if keyword == "elif" and conditions:
                    frame = conditions[-1]
                    outcome = tokens[1] == "true" if tokens[1:] in (["true"], ["false"]) else None
                    frame["active"] = (
                        frame["parent"]
                        and frame["taken"] is not True
                        and outcome is not False
                    )
                    if frame["taken"] is not True and outcome is True:
                        frame["taken"] = True
                    elif frame["taken"] is False and outcome is None:
                        frame["taken"] = None
                    last_status = None
                    continue
                if keyword == "else" and conditions:
                    frame = conditions[-1]
                    frame["active"] = frame["parent"] and frame["taken"] is not True
                    frame["taken"] = True
                    tokens = tokens[1:]
                    if not tokens:
                        last_status = None
                        continue
                if keyword == "fi" and conditions:
                    conditions.pop()
                    last_status = None
                    continue
                if keyword == "then":
                    tokens = tokens[1:]
                    if not tokens:
                        continue
                if not tokens:
                    continue
                if conditions and not all(frame["active"] for frame in conditions):
                    continue
                if operator == "&&" and last_status is False:
                    continue
                if operator == "||" and last_status is True:
                    continue
                if tokens[0] == "for" and "in" in tokens[2:]:
                    in_idx = tokens.index("in", 2)
                    active_loop = {
                        "variable": tokens[1],
                        "items": tokens[in_idx + 1:],
                        "executed": False,
                        "shell_invoked": False,
                    }
                    continue
                if active_loop is not None and tokens[0] == "done":
                    if active_loop["executed"]:
                        marker = (
                            "__loop_shell_items__"
                            if active_loop["shell_invoked"]
                            else "__loop_items__"
                        )
                        results.append((marker, active_loop["items"]))
                    active_loop = None
                    continue
                unwrapped = _unwrap_command_tokens(tokens)
                if not unwrapped:
                    last_status = None
                    continue
                head = Path(unwrapped[0]).name
                if head in NON_EXEC_COMMANDS:
                    last_status = (
                        True if head == "true"
                        else False if head == "false" else None
                    )
                    continue

                if active_loop is not None:
                    variable = active_loop["variable"]
                    variable_re = re.compile(
                        r"\$" + re.escape(variable) + r"\b|\$\{"
                        + re.escape(variable) + r"\}"
                    )
                    if any(variable_re.search(token) for token in unwrapped):
                        active_loop["executed"] = True
                        if (
                            head in SHELL_INTERPRETERS
                            or head in ("source", ".")
                            or any(
                                variable_re.search(target)
                                for target in _execution_targets(unwrapped)
                            )
                        ):
                            active_loop["shell_invoked"] = True

                results.append((segment, unwrapped))
                last_status = (
                    True if head == "true"
                    else False if head == "false" else None
                )
                if depth >= max_nested_depth:
                    continue

                for idx, tok in enumerate(unwrapped):
                    if tok in COMMAND_FLAG_NESTED and idx + 1 < len(unwrapped):
                        _visit(unwrapped[idx + 1], depth + 1)
                    elif (
                        tok == "-c"
                        and idx + 1 < len(unwrapped)
                        and any(
                            Path(prev).name in SHELL_INTERPRETERS
                            for prev in unwrapped[:idx]
                        )
                    ):
                        _visit(unwrapped[idx + 1], depth + 1)

    for block in blocks:
        _visit(block, 0)
    return results


def collect_active_shell_blocks(
    workflows, root, max_shell_depth=DEFAULT_MAX_SHELL_DEPTH,
    max_nested_depth=DEFAULT_MAX_NESTED_DEPTH,
):
    """Collect active `run:` blocks plus repo-local `.sh` scripts they invoke."""
    initial_blocks = [block for wf in workflows for block in wf.run_blocks]
    all_blocks = list(initial_blocks)
    if max_shell_depth <= 0:
        return all_blocks

    visited = set()
    frontier = [(block, 0) for block in initial_blocks]
    while frontier:
        block, depth = frontier.pop(0)
        if depth >= max_shell_depth:
            continue
        for segment, tokens in extract_commands_from_blocks(
            [block], max_nested_depth=max_nested_depth
        ):
            script_tokens = (
                tokens
                if segment == "__loop_shell_items__"
                else [_invoked_shell_script(tokens)]
            )
            if segment == "__loop_items__":
                continue
            for script_token in script_tokens:
                if script_token is None:
                    continue
                norm = normalize_token(script_token)
                if not norm.endswith(".sh") or any(
                    ch in norm for ch in REFERENCE_PATTERN_CHARS
                ) or not REFERENCE_ROOT_RE.match(norm):
                    continue
                candidate = (root / norm).resolve()
                try:
                    candidate.relative_to(root)
                except ValueError:
                    continue
                if candidate in visited or not candidate.is_file():
                    continue
                visited.add(candidate)
                script_text = candidate.read_text(encoding="utf-8", errors="replace")
                all_blocks.append(script_text)
                frontier.append((script_text, depth + 1))
    return all_blocks


def _invoked_shell_script(tokens):
    """Return a .sh path only when it is the actual command being invoked."""
    command = _unwrap_command_tokens(tokens)
    if not command:
        return None
    head = Path(command[0]).name
    if head in ("source", "."):
        return command[1] if len(command) > 1 else None
    if head in SHELL_INTERPRETERS:
        index = 1
        while index < len(command):
            token = command[index]
            if token == "--":
                index += 1
                break
            if token in ("-c", "-lc", "-cl"):
                return None
            if token in ("-o", "+o"):
                index += 2
                continue
            if token.startswith("-") and len(token) > 2 and "o" in token[1:]:
                index += 2
                continue
            if token.startswith("-"):
                index += 1
                continue
            break
        return command[index] if index < len(command) else None
    return command[0]


def extract_exec_tokens(commands):
    """Return exact script/module targets from executable command positions."""
    tokens = set()
    for segment, command_tokens in commands:
        if segment == "__loop_items__":
            continue
        targets = (
            command_tokens
            if segment == "__loop_shell_items__"
            else _execution_targets(command_tokens)
        )
        for target in targets:
            if not target:
                continue
            tokens.add(target)
            norm = normalize_token(target)
            if norm:
                tokens.add(norm)
                if "/" in norm:
                    tokens.add(Path(norm).name)
    return tokens
