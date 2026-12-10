#!/usr/bin/env python3
"""Shared Rust libtest stdout parsing and scoping helpers for RT CI gates."""

from __future__ import annotations

import re

# Matches both normal passing tests (`test foo ... ok`) and should_panic tests
# (`test foo - should panic ... ok`).
PASSED_CASE_PATTERN = re.compile(
    r"^test[ \t]+(\S+)(?:[ \t]+-[ \t]+should[ \t]+panic)?[ \t]+\.\.\.[ \t]+ok[ \t]*$",
    re.MULTILINE,
)

LIBTEST_STDOUT_HEADER_PATTERN = re.compile(
    r"^----[ \t]+(\S+)[ \t]+stdout[ \t]+----$"
)

LIBTEST_SECTION_BOUNDARY_PATTERN = re.compile(
    r"^(?:successes:|failures:|test result:)"
)

LIBTEST_RUNNING_COUNT_PATTERN = re.compile(
    r"^running[ \t]+(\d+)[ \t]+tests?[ \t]*$"
)

# Anchored to end-of-line so trailing stdout garbage cannot spoof a footer.
LIBTEST_OK_RESULT_COUNT_PATTERN = re.compile(
    r"^test result:[ \t]+ok\.[ \t]+(\d+)[ \t]+passed;[ \t]+0[ \t]+failed"
    r"(?:;[ \t]+(\d+)[ \t]+ignored"
    r"(?:;[ \t]+(\d+)[ \t]+measured"
    r"(?:;[ \t]+(\d+)[ \t]+filtered out)?)?)?"
    r"(?:;[ \t]+finished in[ \t]+\d+(?:\.\d+)?s)?[ \t]*$"
)


def rust_name_matches_selector(name: str, selector: str) -> bool:
    """Return True if a Rust test name matches an exact or module-scoped selector."""
    return name == selector or name.endswith("::" + selector)


def _parse_rust_libtest(stdout: str) -> tuple[set[str], int, int] | None:
    """Parse libtest stdout and return (passed_names, running_idx, boundary_idx) if valid.

    Closes captured --show-output spoofing and direct stdout injection during normal
    stable libtest runs (in-process std::process::exit(0) harness hijacking is out of
    scope of a stdout parser, equivalent to deleting assertions in the test binary).
    """
    lines = (stdout or "").splitlines()
    boundary_idx = len(lines)
    for idx, line in enumerate(lines):
        if LIBTEST_SECTION_BOUNDARY_PATTERN.match(line):
            boundary_idx = idx
            break
    summary_lines = lines[:boundary_idx]

    running_hits = [
        (idx, int(m.group(1)))
        for idx, line in enumerate(summary_lines)
        if (m := LIBTEST_RUNNING_COUNT_PATTERN.match(line))
    ]
    if len(running_hits) != 1:
        return None
    running_idx, expected_running = running_hits[0]

    matched_cases = PASSED_CASE_PATTERN.findall(
        "\n".join(summary_lines[running_idx + 1 :])
    )
    unique_cases = set(matched_cases)
    if len(unique_cases) != len(matched_cases) or len(unique_cases) > expected_running:
        return None

    non_empty = [line for line in lines if line.strip()]
    if not non_empty:
        return None
    footer = LIBTEST_OK_RESULT_COUNT_PATTERN.match(non_empty[-1])
    if not footer:
        return None
    passed_count = int(footer.group(1))
    ignored_count = int(footer.group(2) or 0)
    measured_count = int(footer.group(3) or 0)
    if passed_count != len(unique_cases):
        return None
    if passed_count + ignored_count + measured_count != expected_running:
        return None
    return unique_cases, running_idx, boundary_idx


def extract_passed_rust_cases(stdout: str) -> set[str]:
    """Extract passed case names only when libtest header, summary, and footer agree."""
    parsed = _parse_rust_libtest(stdout)
    return parsed[0] if parsed is not None else set()


def _parse_successes_blocks(
    lines: list[str], boundary_idx: int
) -> list[tuple[str, list[str]]]:
    all_blocks: list[tuple[str, list[str]]] = []
    if boundary_idx >= len(lines) or lines[boundary_idx].strip() != "successes:":
        return all_blocks
    current_name: str | None = None
    current_body: list[str] = []
    for line in lines[boundary_idx + 1 :]:
        if LIBTEST_SECTION_BOUNDARY_PATTERN.match(line):
            break
        header = LIBTEST_STDOUT_HEADER_PATTERN.match(line)
        if header:
            if current_name is not None:
                all_blocks.append((current_name, current_body))
            current_name = header.group(1)
            current_body = []
        elif current_name is not None:
            current_body.append(line)
    if current_name is not None:
        all_blocks.append((current_name, current_body))
    return all_blocks


def scope_test_output(
    target: str | None, selector: str | None, stdout: str
) -> tuple[str, bool]:
    """Return (scoped_stdout, verified_passed) strictly from stdout.

    For all Rust (.rs) targets — including gates without an explicit --exact
    selector — enforces full libtest header/summary/footer consistency (running N,
    0 failed, N > 0) and section-boundary scoping.
    """
    if not target:
        return stdout, True

    if target.endswith(".rs"):
        parsed = _parse_rust_libtest(stdout)
        if parsed is None or not parsed[0]:
            return "", False
        passed_names, running_idx, boundary_idx = parsed

        lines = (stdout or "").splitlines()
        result_lines: list[tuple[str, str]] = []
        for line in lines[running_idx + 1 : boundary_idx]:
            match = PASSED_CASE_PATTERN.match(line)
            if match and match.group(1) in passed_names:
                result_lines.append((match.group(1), line))

        all_blocks = _parse_successes_blocks(lines, boundary_idx)
        if any(name not in passed_names for name, _ in all_blocks):
            return "", False

        if not selector:
            scoped = [line for _, line in result_lines]
            for _, body in all_blocks:
                scoped.extend(body)
            return "\n".join(scoped), True

        matching_result_lines = [
            line
            for name, line in result_lines
            if rust_name_matches_selector(name, selector)
        ]
        if not matching_result_lines:
            return "", False

        if all_blocks:
            matching_blocks = [
                body
                for name, body in all_blocks
                if rust_name_matches_selector(name, selector)
            ]
            if len(matching_blocks) > 1:
                return "", False
            # Only trust captured stdout when this selector ran in strict
            # single-test isolation; in multi-test libtest --show-output runs,
            # any sibling test can emit a forged `---- <selector> stdout ----`
            # header and marker indistinguishable from libtest's own delimiter.
            if (
                len(passed_names) == 1
                and len(matching_result_lines) == 1
                and len(matching_blocks) == 1
            ):
                scoped = list(matching_result_lines)
                scoped.extend(matching_blocks[0])
                return "\n".join(scoped), True

        return "\n".join(matching_result_lines), True

    if not selector:
        return stdout, True

    if target.endswith(".py"):
        selector_re = re.compile(
            r"::" + re.escape(selector) + r"(?:\[[^\]]*\])?\s+PASSED\b"
        )
        matching_lines = [
            line for line in (stdout or "").splitlines() if selector_re.search(line)
        ]
        if not matching_lines:
            return "", False
        return "\n".join(matching_lines), True

    return "", False
