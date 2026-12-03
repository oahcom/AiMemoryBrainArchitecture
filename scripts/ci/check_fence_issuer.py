#!/usr/bin/env python3
"""Enforce the D-only Fence/Cursor issuance invariant.

D is the sole issuer of authoritative Fence generations and commit cursors.
Storage crates may accept and persist D-issued values, but must not mint
fence_sequence, commit_sequence, d_fence_generation, or d_commit_cursor.

The gate detects SQL MAX(...)+1 issuance, sequence increments, and local
sequence-generator definitions/calls. SQL detection deliberately preserves
string contents because Rust SQL statements commonly occur in string literals.
It requires an SQL verb and excludes comments and diagnostic/assertion macros.

Read-only MAX queries, MAX(a,b) comparisons, prose assertions, tests
directories, #[cfg(test)] modules, and #[test] functions are exempt.

The allowlist must be empty by default. Any explicitly configured entry must
have a valid file, shape, reason, and expected occurrence count. Entries that
match zero occurrences are stale and cause the gate to fail closed; they must
be deleted rather than retained as allowances for possible future regressions.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any


# 默认不允许任何本地签发例外；失效条目必须删除。
ALLOWLIST: tuple[dict[str, Any], ...] = ()

SQL_VERB = re.compile(
    r"\b(?:SELECT|INSERT|UPDATE|REPLACE|VALUES)\b",
    re.IGNORECASE,
)

ASSERTION_MACRO = re.compile(
    r"\b(?:assert|assert_eq|assert_ne|debug_assert|"
    r"debug_assert_eq|debug_assert_ne|panic)\s*!",
)

MAX_PLUS_ONE: dict[str, re.Pattern[str]] = {
    "max_plus_one_fence": re.compile(
        r"\bMAX\s*\(\s*fence_sequence\s*\)"
        r"[^;\n]*?\+\s*1\b",
        re.IGNORECASE,
    ),
    "max_plus_one_commit": re.compile(
        r"\bMAX\s*\(\s*commit_sequence\s*\)"
        r"[^;\n]*?\+\s*1\b",
        re.IGNORECASE,
    ),
    "max_plus_one_d_fence": re.compile(
        r"\bMAX\s*\(\s*d_fence_generation\s*\)"
        r"[^;\n]*?\+\s*1\b",
        re.IGNORECASE,
    ),
    "max_plus_one_d_cursor": re.compile(
        r"\bMAX\s*\(\s*d_commit_cursor\s*\)"
        r"[^;\n]*?\+\s*1\b",
        re.IGNORECASE,
    ),
}

INCREMENT_PATTERNS: dict[str, re.Pattern[str]] = {
    "fence_sequence_increment": re.compile(
        r"\bfence_sequence\s*\+\s*1\b",
        re.IGNORECASE,
    ),
    "commit_sequence_increment": re.compile(
        r"\bcommit_sequence\s*\+\s*1\b",
        re.IGNORECASE,
    ),
    "d_fence_generation_increment": re.compile(
        r"\bd_fence_generation\s*\+\s*1\b",
        re.IGNORECASE,
    ),
    "d_commit_cursor_increment": re.compile(
        r"\bd_commit_cursor\s*\+\s*1\b",
        re.IGNORECASE,
    ),
}

GENERATOR_DEFINITIONS: dict[str, re.Pattern[str]] = {
    "next_fence_sequence_definition": re.compile(
        r"\bfn\s+next_fence_sequence\s*\("
    ),
    "next_seq_definition": re.compile(
        r"\bfn\s+next_seq\s*\("
    ),
}

GENERATOR_CALLS: dict[str, re.Pattern[str]] = {
    "next_fence_sequence_call": re.compile(
        r"(?:(?:Self|self)::\s*)?next_fence_sequence\s*\("
    ),
    "next_seq_call": re.compile(
        r"(?:(?:Self|self)::\s*)?next_seq\s*\("
    ),
}


def strip_line_comment(line: str) -> str:
    """Remove // comments while preserving all string contents."""
    in_string = False
    escaped = False
    index = 0

    while index < len(line):
        char = line[index]

        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue

        if char == '"':
            in_string = True
            index += 1
            continue

        if char == "/" and index + 1 < len(line):
            if line[index + 1] == "/":
                return line[:index]

        index += 1

    return line


def strip_strings_and_comments(line: str) -> str:
    """Mask ordinary strings and comments for Rust structural checks."""
    line = strip_line_comment(line)
    return re.sub(r'"(?:\\.|[^"\\])*"', '""', line)


def find_matching_brace(
    lines: list[str],
    opening_line: int,
    opening_column: int,
) -> int:
    """Find the matching closing brace of a Rust block."""
    depth = 0

    for index in range(opening_line, len(lines)):
        cleaned = strip_strings_and_comments(lines[index])
        start = opening_column if index == opening_line else 0

        for char in cleaned[start:]:
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    return index

    return len(lines) - 1


def find_block_end(
    lines: list[str],
    start_line: int,
) -> int:
    """Find the end of a function or module body."""
    for index in range(start_line, len(lines)):
        cleaned = strip_strings_and_comments(lines[index])
        opening = cleaned.find("{")
        if opening >= 0:
            return find_matching_brace(lines, index, opening)

    return len(lines) - 1


def exempt_lines(relative_path: str, lines: list[str]) -> set[int]:
    """Return zero-based lines exempted as test code."""
    if "/tests/" in f"/{relative_path}/":
        return set(range(len(lines)))

    exempt: set[int] = set()
    index = 0

    while index < len(lines):
        stripped = lines[index].strip()

        if re.search(r"#\[\s*cfg\s*\(\s*test\s*\)\s*\]", stripped):
            exempt.add(index)

            # #[cfg(test)] use ...;
            if re.search(r"\buse\b", stripped):
                index += 1
                continue

            # Find a following mod tests declaration.
            mod_index = index if re.search(
                r"\bmod\s+tests\b", stripped
            ) else -1

            if mod_index < 0:
                for candidate in range(index + 1, min(index + 10, len(lines))):
                    candidate_text = strip_line_comment(
                        lines[candidate]
                    )
                    if re.search(r"\bmod\s+tests\b", candidate_text):
                        mod_index = candidate
                        break
                    if ";" in candidate_text:
                        break

            if mod_index >= 0:
                exempt.update(range(index, mod_index + 1))
                closing = find_block_end(lines, mod_index)
                exempt.update(range(mod_index, closing + 1))
                index = closing + 1
                continue

        if re.search(
            r"#\[\s*(?:tokio::)?test\s*\]",
            stripped,
        ):
            exempt.add(index)
            function_index = index + 1

            while function_index < len(lines):
                exempt.add(function_index)
                if re.search(
                    r"\bfn\s+\w+\s*(?:<[^>]*>)?\s*\(",
                    lines[function_index],
                ):
                    break
                function_index += 1

            if function_index < len(lines):
                closing = find_block_end(lines, function_index)
                exempt.update(range(index, closing + 1))
                index = closing + 1
                continue

        index += 1

    return exempt


def detect_shapes(
    relative_path: str,
    source: str,
) -> list[tuple[int, str]]:
    """Detect issuance patterns, returning one-based line numbers."""
    lines = source.splitlines()
    exempt = exempt_lines(relative_path, lines)
    findings: list[tuple[int, str]] = []

    for index, original in enumerate(lines):
        if index in exempt:
            continue

        # SQL inspection intentionally uses the original line with only
        # // comments removed. Do not remove string contents here.
        sql_line = strip_line_comment(original)

        # Assertion and diagnostic messages are not issuance operations.
        is_assertion = bool(ASSERTION_MACRO.search(sql_line))

        if not is_assertion and SQL_VERB.search(sql_line):
            for shape, pattern in MAX_PLUS_ONE.items():
                if pattern.search(sql_line):
                    findings.append((index + 1, shape))

        # Rust expression checks use code with string literals masked.
        code_line = strip_strings_and_comments(original)

        for shape, pattern in GENERATOR_DEFINITIONS.items():
            if pattern.search(code_line):
                findings.append((index + 1, shape))

        for shape, pattern in GENERATOR_CALLS.items():
            # A function definition must never consume a call allowance.
            if re.search(r"\bfn\s+", code_line):
                continue
            if pattern.search(code_line):
                findings.append((index + 1, shape))

        for shape, pattern in INCREMENT_PATTERNS.items():
            if pattern.search(code_line):
                findings.append((index + 1, shape))

    return sorted(findings)


def build_allowlist_index() -> dict[tuple[str, str], dict[str, Any]]:
    """Validate and index file/shape occurrence allowances."""
    result: dict[tuple[str, str], dict[str, Any]] = {}

    known_shapes = (
        set(MAX_PLUS_ONE)
        | set(INCREMENT_PATTERNS)
        | set(GENERATOR_DEFINITIONS)
        | set(GENERATOR_CALLS)
    )

    for entry in ALLOWLIST:
        if not isinstance(entry, dict):
            raise ValueError(f"invalid allowlist entry: {entry!r}")

        file = entry.get("file")
        shape = entry.get("shape")
        expected = entry.get("expected_count")
        reason = entry.get("reason")

        if not isinstance(file, str) or not file.strip():
            raise ValueError(f"invalid allowlist file: {file!r}")

        if not isinstance(shape, str) or shape not in known_shapes:
            raise ValueError(f"unknown allowlist shape: {shape!r}")

        key = (file, shape)

        if key in result:
            raise ValueError(f"duplicate allowlist entry: {key}")

        if (
            not isinstance(expected, int)
            or isinstance(expected, bool)
            or expected < 1
        ):
            raise ValueError(f"invalid expected_count: {key}")

        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(f"missing allowlist reason: {key}")

        tracked_by = entry.get("tracked_by")
        if tracked_by is not None and (
            not isinstance(tracked_by, str) or not tracked_by.strip()
        ):
            raise ValueError(f"invalid tracked_by: {key}")

        result[key] = entry

    return result


def scan(root: Path) -> tuple[list[str], list[str], int, int]:
    """Scan Rust files and enforce occurrence-count and stale-entry checks."""
    allowlist = build_allowlist_index()
    files = sorted(root.glob("crates/**/*.rs"))

    counts: dict[tuple[str, str], list[int]] = {}

    for path in files:
        relative = path.relative_to(root).as_posix()

        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            raise RuntimeError(
                f"cannot read {relative}: {exc}"
            ) from exc

        for line, shape in detect_shapes(relative, source):
            counts.setdefault((relative, shape), []).append(line)

    errors: list[str] = []
    effective = 0

    # Unregistered issuance and excess occurrences are independent failures.
    for key in sorted(counts):
        occurrences = sorted(counts[key])
        entry = allowlist.get(key)

        if entry is None:
            for line in occurrences:
                errors.append(f"{key[0]}:{line}: {key[1]}")
            continue

        expected = entry["expected_count"]
        effective += min(len(occurrences), expected)

        # Additional occurrences are new issuance, even when the file
        # and shape already have a legacy allowlist entry.
        for line in occurrences[expected:]:
            errors.append(f"{key[0]}:{line}: {key[1]}")

    # An allowance that matches nothing is stale and must be deleted.
    stale: list[str] = []

    for key, entry in sorted(allowlist.items()):
        found = len(counts.get(key, []))
        if found == 0:
            expected = entry["expected_count"]
            stale.append(
                f"{key[0]}:{key[1]} "
                f"(expected {expected}, found 0); "
                "delete the entry — 已失效的 allowlist 条目必须删除"
            )

    return sorted(errors), stale, len(files), effective


def self_test() -> bool:
    """Test detector invariants, including Rust-wrapped single-line SQL."""
    tests: tuple[tuple[str, str], ...] = (
        (
            'let sql = "SELECT COALESCE(MAX(fence_sequence), 0) + 1 '
            'FROM canonical_forget_fences";',
            "max_plus_one_fence",
        ),
        (
            'let sql = "SELECT COALESCE(MAX(commit_sequence), 0) + 1 '
            'FROM commit_log";',
            "max_plus_one_commit",
        ),
        (
            'let sql = "SELECT MAX(d_fence_generation) + 1 FROM fences";',
            "max_plus_one_d_fence",
        ),
        (
            'let sql = "SELECT MAX(d_commit_cursor) + 1 FROM cursors";',
            "max_plus_one_d_cursor",
        ),
    )

    for source_line, expected_shape in tests:
        findings = detect_shapes(
            "crates/example/src/lib.rs",
            f"fn issue() {{ {source_line} }}",
        )
        if (1, expected_shape) not in findings:
            return False

    negative_cases = (
        # Read-only MAX.
        'let sql = "SELECT COALESCE(MAX(fence_sequence), 0) FROM fences";',
        # UPSERT two-argument MAX.
        'let sql = "UPDATE tasks SET fence_sequence = '
        'MAX(tasks.fence_sequence, excluded.fence_sequence)";',
        # Assertion text must not be considered SQL issuance.
        'assert!("legacy MAX(fence_sequence) + 1");',
        # Line comment must not be considered SQL issuance.
        '// SELECT COALESCE(MAX(fence_sequence), 0) + 1',
    )

    for source_line in negative_cases:
        findings = detect_shapes(
            "crates/example/src/lib.rs",
            source_line,
        )
        if any(shape.startswith("max_plus_one") for _, shape in findings):
            return False

    definition = detect_shapes(
        "crates/example/src/lib.rs",
        "fn next_fence_sequence() {}",
    )
    if definition != [(1, "next_fence_sequence_definition")]:
        return False

    call = detect_shapes(
        "crates/example/src/lib.rs",
        "Self::next_fence_sequence(&tx)?;",
    )
    if call != [(1, "next_fence_sequence_call")]:
        return False

    return True


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check D-only Fence/Cursor issuance."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="repository or fixture root",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="test internal detector invariants",
    )

    args = parser.parse_args()

    if args.self_test:
        if not self_test():
            print("Fence/Cursor self-test FAILED", file=sys.stderr)
            return 1
        print("Fence/Cursor self-test PASSED")
        return 0

    try:
        errors, stale, file_count, effective = scan(args.root.resolve())
    except (RuntimeError, ValueError) as exc:
        print(f"Fence/Cursor gate ERROR: {exc}", file=sys.stderr)
        return 2

    for error in errors:
        print(error)

    for entry in stale:
        print(
            f"scripts/ci/check_fence_issuer.py: stale allowlist entry: {entry}"
        )

    if errors or stale:
        print(
            f"Fence/Cursor gate FAILED: {len(errors)} unregistered "
            f"issuance occurrence(s); "
            f"{len(stale)} stale allowlist entry(ies) must be deleted; "
            f"scanned {file_count} Rust files; "
            f"{effective} allowlist occurrence(s) applied."
        )
        return 1

    print(
        f"Fence/Cursor gate PASSED: scanned {file_count} Rust files; "
        f"{effective} allowlist occurrence(s) applied; "
        f"0 stale allowlist entry(ies)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
