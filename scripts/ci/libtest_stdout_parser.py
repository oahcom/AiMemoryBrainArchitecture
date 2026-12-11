#!/usr/bin/env python3
"""Strict full-transcript state-machine parser for stable Rust libtest stdout.

Shared by `check_rt_gates.py` and `check_rt_contract.py` so both validators
enforce identical structural invariants and fail closed on any forged or
malformed transcript (including count-balanced prefix `successes:` injection,
stray non-status lines, duplicate case names/blocks, trailing decoy lines, or
duplicate `test result:` footers).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_RUNNING_RE = re.compile(r"^running[ \t]+(\d+)[ \t]+tests?[ \t]*$")
_CASE_STATUS_RE = re.compile(
    r"^test[ \t]+(\S+)[ \t]+\.\.\.[ \t]+(ok|ignored(?:,.*)?|bench:.*|FAILED)[ \t]*$"
)
_SUCCESSES_RE = re.compile(r"^successes:[ \t]*$")
_FAILURES_RE = re.compile(r"^failures:[ \t]*$")
_STDOUT_HEADER_RE = re.compile(r"^----[ \t]+(\S+)[ \t]+stdout[ \t]+----[ \t]*$")
_INDENTED_NAME_RE = re.compile(r"^    (\S+)[ \t]*$")
_ANY_RESULT_RE = re.compile(r"^test result:")
_OK_FOOTER_RE = re.compile(
    r"^test result:[ \t]+ok\.[ \t]+(\d+)[ \t]+passed;[ \t]+0[ \t]+failed"
    r"(?:;[ \t]+(\d+)[ \t]+ignored)?"
    r"(?:;[ \t]+(\d+)[ \t]+measured)?"
    r"(?:;[ \t]+\d+[ \t]+filtered out)?"
    r"(?:;[ \t]+finished in [^\r\n]+)?[ \t]*$"
)

_STATE_PRE_RUNNING = "PRE_RUNNING"
_STATE_SUMMARY = "SUMMARY"
_STATE_SUCCESSES_BODY = "SUCCESSES_BODY"
_STATE_SUCCESSES_NAMES = "SUCCESSES_NAMES"
_STATE_AFTER_FOOTER = "AFTER_FOOTER"


@dataclass(frozen=True)
class ParsedLibtestStdout:
    """Validated structural representation of a passing stable libtest stdout."""

    expected_running: int
    passed_names: tuple[str, ...]
    passed_lines: dict[str, str]
    ignored_count: int
    measured_count: int
    stdout_blocks: dict[str, tuple[str, ...]]


def _footer_matches(
    match: re.Match[str],
    expected_running: int,
    passed_count: int,
    ignored_count: int,
    measured_count: int,
) -> bool:
    footer_passed = int(match.group(1))
    footer_ignored = int(match.group(2) or 0)
    footer_measured = int(match.group(3) or 0)
    return (
        footer_passed == passed_count
        and footer_ignored == ignored_count
        and footer_measured == measured_count
        and (footer_passed + footer_ignored + footer_measured) == expected_running
    )


def parse_libtest_stdout(stdout: str) -> ParsedLibtestStdout | None:
    """Parse a full stable libtest stdout transcript, returning None on any violation."""
    if not isinstance(stdout, str) or not stdout:
        return None

    state = _STATE_PRE_RUNNING
    expected_running = 0
    seen_cases: set[str] = set()
    passed_names: list[str] = []
    passed_lines: dict[str, str] = {}
    ignored_count = 0
    measured_count = 0
    stdout_blocks: dict[str, tuple[str, ...]] = {}
    listed_success_names: set[str] = set()
    current_block_name: str | None = None
    current_block_lines: list[str] = []

    def _flush_block() -> None:
        nonlocal current_block_name, current_block_lines
        if current_block_name is not None:
            stdout_blocks[current_block_name] = tuple(current_block_lines)
            current_block_name = None
            current_block_lines = []

    for line in stdout.splitlines():
        if state == _STATE_PRE_RUNNING:
            if not line.strip():
                continue
            running_match = _RUNNING_RE.match(line)
            if running_match:
                expected_running = int(running_match.group(1))
                state = _STATE_SUMMARY
                continue
            if (
                _CASE_STATUS_RE.match(line)
                or _SUCCESSES_RE.match(line)
                or _FAILURES_RE.match(line)
                or _ANY_RESULT_RE.match(line)
                or _STDOUT_HEADER_RE.match(line)
            ):
                return None
            # Legitimate pre-run compiler/cargo noise line.
            continue

        if state == _STATE_SUMMARY:
            if not line.strip():
                continue
            if _SUCCESSES_RE.match(line):
                if len(seen_cases) != expected_running:
                    return None
                state = _STATE_SUCCESSES_BODY
                continue
            ok_footer = _OK_FOOTER_RE.match(line)
            if ok_footer:
                if len(seen_cases) != expected_running:
                    return None
                if not _footer_matches(
                    ok_footer,
                    expected_running,
                    len(passed_names),
                    ignored_count,
                    measured_count,
                ):
                    return None
                state = _STATE_AFTER_FOOTER
                continue
            if (
                _FAILURES_RE.match(line)
                or _ANY_RESULT_RE.match(line)
                or _RUNNING_RE.match(line)
                or _STDOUT_HEADER_RE.match(line)
            ):
                return None
            case_match = _CASE_STATUS_RE.match(line)
            if not case_match:
                return None
            case_name, status = case_match.group(1), case_match.group(2)
            if case_name in seen_cases:
                return None
            seen_cases.add(case_name)
            if status == "ok":
                passed_names.append(case_name)
                passed_lines[case_name] = line
            elif status.startswith("ignored"):
                ignored_count += 1
            elif status.startswith("bench:"):
                measured_count += 1
            else:
                # FAILED or any non-passing status fails closed.
                return None
            continue

        if state == _STATE_SUCCESSES_BODY:
            if _ANY_RESULT_RE.match(line):
                # Entering `successes:` requires closing through the mandatory
                # `successes:` indented name-list section before `test result:`.
                return None
            if _SUCCESSES_RE.match(line):
                _flush_block()
                state = _STATE_SUCCESSES_NAMES
                continue
            header_match = _STDOUT_HEADER_RE.match(line)
            if header_match:
                _flush_block()
                block_name = header_match.group(1)
                if block_name not in passed_lines or block_name in stdout_blocks:
                    return None
                current_block_name = block_name
                current_block_lines = []
                continue
            if current_block_name is not None:
                current_block_lines.append(line)
                continue
            if not line.strip():
                continue
            indented_match = _INDENTED_NAME_RE.match(line)
            if indented_match:
                listed_name = indented_match.group(1)
                if listed_name not in passed_lines or listed_name in listed_success_names:
                    return None
                listed_success_names.add(listed_name)
                state = _STATE_SUCCESSES_NAMES
                continue
            # Outside any valid stdout block: reject bare test lines, running headers, failures, etc.
            return None

        if state == _STATE_SUCCESSES_NAMES:
            if not line.strip():
                continue
            indented_match = _INDENTED_NAME_RE.match(line)
            if indented_match:
                listed_name = indented_match.group(1)
                if listed_name not in passed_lines or listed_name in listed_success_names:
                    return None
                listed_success_names.add(listed_name)
                continue
            ok_footer = _OK_FOOTER_RE.match(line)
            if ok_footer:
                if not passed_lines or listed_success_names != set(passed_lines.keys()):
                    return None
                if not _footer_matches(
                    ok_footer,
                    expected_running,
                    len(passed_names),
                    ignored_count,
                    measured_count,
                ):
                    return None
                state = _STATE_AFTER_FOOTER
                continue
            return None

        if state == _STATE_AFTER_FOOTER:
            if not line.strip():
                continue
            # Any non-empty line after the final `test result: ok.` fails closed.
            return None

    if state != _STATE_AFTER_FOOTER:
        return None

    return ParsedLibtestStdout(
        expected_running=expected_running,
        passed_names=tuple(passed_names),
        passed_lines=passed_lines,
        ignored_count=ignored_count,
        measured_count=measured_count,
        stdout_blocks=stdout_blocks,
    )


def extract_passed_rust_cases(stdout: str) -> set[str]:
    """Return the set of passed Rust test case names, or empty set on any violation."""
    parsed = parse_libtest_stdout(stdout)
    return set(parsed.passed_names) if parsed is not None else set()


def rust_name_matches_selector(name: str, selector: str) -> bool:
    """Return True when a libtest case name equals or ends with `::<selector>`."""
    return name == selector or name.endswith("::" + selector)


def scope_rust_stdout(selector: str, stdout: str) -> tuple[str, bool]:
    """Return `(scoped_stdout, selector_passed)` strictly from validated libtest stdout."""
    parsed = parse_libtest_stdout(stdout)
    if parsed is None:
        return "", False

    matching_result_lines = [
        parsed.passed_lines[name]
        for name in parsed.passed_names
        if rust_name_matches_selector(name, selector)
    ]
    if not matching_result_lines:
        return "", False

    matching_blocks = [
        body
        for name, body in parsed.stdout_blocks.items()
        if rust_name_matches_selector(name, selector)
    ]
    if len(matching_blocks) > 1:
        return "", False

    # Only trust captured stdout when this selector ran in strict single-test
    # isolation; in multi-test libtest --show-output runs, any sibling test can
    # emit a forged `---- <selector> stdout ----` header and marker.
    if (
        parsed.expected_running == 1
        and len(parsed.passed_names) == 1
        and len(matching_result_lines) == 1
        and len(matching_blocks) == 1
    ):
        scoped = list(matching_result_lines)
        scoped.extend(matching_blocks[0])
        return "\n".join(scoped), True

    return "\n".join(matching_result_lines), True


def rust_passed_test_count(stdout: str) -> int:
    """Return the validated passed Rust test count, or 0 on any structural violation."""
    parsed = parse_libtest_stdout(stdout)
    return len(parsed.passed_names) if parsed is not None else 0


def rust_running_test_count(stdout: str) -> int:
    """Return the validated total running Rust test count (ok + ignored + measured), or 0."""
    parsed = parse_libtest_stdout(stdout)
    return parsed.expected_running if parsed is not None else 0
