"""Test-case and RT-mention discovery across Rust and Python targets."""

from __future__ import annotations

import ast
import os
import re
from pathlib import Path
from typing import Any

from .constants import (
    EXPECTED_IDS,
    RT_MENTION_PATTERN,
    RUST_TEST_PATTERN,
    SCANNED_SUFFIXES,
    SKIPPED_DIRECTORY_NAMES,
)
from .registry import _is_nonempty_string


def discover_rt_mentions(repo_root: Path) -> dict[str, list[str]]:
    """Map each RT id to repo-relative paths that mention it.

    This is attribution only, never evidence: a mention says "this file talks
    about RT-07", not "RT-07 passed". Excluded paths are dropped by the
    caller, which is what keeps `rt_scenarios.rs`'s `rt_01..rt_17` out of
    RT-01..RT-17.
    """
    wanted = set(EXPECTED_IDS)
    mentions: dict[str, set[str]] = {gate_id: set() for gate_id in wanted}

    for current, directory_names, file_names in os.walk(repo_root):
        directory_names[:] = sorted(
            name
            for name in directory_names
            if name not in SKIPPED_DIRECTORY_NAMES
        )

        for file_name in file_names:
            path = Path(current) / file_name

            if path.suffix not in SCANNED_SUFFIXES:
                continue

            numbers = set(RT_MENTION_PATTERN.findall(file_name))

            if not numbers:
                try:
                    text = path.read_text(
                        encoding="utf-8",
                        errors="ignore",
                    )
                except OSError:
                    continue

                numbers = set(RT_MENTION_PATTERN.findall(text))

            relative = path.relative_to(repo_root).as_posix()

            for number in numbers:
                gate_id = f"RT-{number}"

                if gate_id in mentions:
                    mentions[gate_id].add(relative)

    return {
        gate_id: sorted(found)
        for gate_id, found in mentions.items()
    }


def mentioned_outside_exclusions(
    gate_id: str,
    mentions: dict[str, list[str]],
    excluded: set[str],
) -> list[str]:
    """Return mentions of a gate that no exclusion covers."""
    return [
        path
        for path in mentions.get(gate_id, [])
        if path not in excluded
    ]


def ignored_only(path: Path) -> bool:
    """True when a Rust test file's tests are all `#[ignore]`d.

    ponytail: textual heuristic, not a parser. It only decides the no-run
    verdict; `--run` stays authoritative because cargo decides what runs.
    """
    if path.suffix != ".rs":
        return False

    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False

    ignore_count = text.count("#[ignore")
    test_count = text.count("#[test]") + text.count("#[tokio::test")

    return test_count > 0 and ignore_count >= test_count


def candidate_paths(gate: dict[str, Any]) -> list[str]:
    """Return all declared evidence candidate paths (planned_test_path + planned_test_paths)."""
    candidates: list[str] = []
    legacy = gate.get("planned_test_path")
    if _is_nonempty_string(legacy):
        candidates.append(legacy)
    declared = gate.get("planned_test_paths")
    if isinstance(declared, list):
        candidates.extend(item for item in declared if _is_nonempty_string(item))
    return list(dict.fromkeys(candidates))


def discover_rust_cases(path: Path) -> list[str]:
    """Return the `#[test]`/`#[tokio::test]` case names a file declares."""
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []

    return RUST_TEST_PATTERN.findall(text)


def discover_python_cases(path: Path) -> list[str]:
    """Return pytest functions named test_*, including TestCase methods."""
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
    except (OSError, UnicodeError, SyntaxError):
        return []

    definitions = [
        node for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name.startswith("test_")
    ]
    return [
        node.name
        for node in sorted(definitions, key=lambda item: item.lineno)
    ]


def case_selected(gate: dict[str, Any], case_name: str) -> bool:
    """True when a declared case matches the gate's name filter."""
    names = gate.get("case_names")
    pattern = gate.get("case_name_pattern")

    if not names and not pattern:
        return True

    exact = isinstance(names, list) and case_name in names
    matched = (
        bool(pattern)
        and re.fullmatch(pattern, case_name) is not None
    )

    return exact or matched


def discover_gate_tests(
    gate: dict[str, Any],
    repo_root: Path,
    excluded: set[str],
) -> dict[str, Any]:
    """Locate concrete test targets and verify all declared case_names exist."""
    candidates = candidate_paths(gate)
    existing: list[str] = []
    excluded_paths: list[str] = []
    discovered: list[tuple[str, str]] = []
    for relative in candidates:
        if relative in excluded:
            excluded_paths.append(relative)
            continue
        target = repo_root / relative
        if not target.is_file():
            continue
        existing.append(relative)
        if target.suffix == ".rs":
            for name in discover_rust_cases(target):
                if case_selected(gate, name):
                    discovered.append((relative, name))
        elif target.suffix == ".py":
            for name in discover_python_cases(target):
                if case_selected(gate, name):
                    discovered.append((relative, name))
        else:
            discovered.append((relative, ""))
    declared_cases = [
        name for name in (gate.get("case_names") or []) if _is_nonempty_string(name)
    ]
    found_names = {case_name for _, case_name in discovered if case_name}
    missing_cases = [name for name in declared_cases if name not in found_names]
    missing_paths = [
        p for p in candidates if p not in existing and p not in excluded_paths
    ]
    return {
        "candidates": candidates,
        "existing": existing,
        "excluded": excluded_paths,
        "discovered": discovered,
        "missing_cases": missing_cases,
        "missing_paths": missing_paths,
    }

