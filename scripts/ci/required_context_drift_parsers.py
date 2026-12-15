#!/usr/bin/env python3
"""Snapshot, declaration, Git-ref, and baseline YAML parsers for drift checks.

Extracted from scripts/ci/check_required_context_drift.py to keep each CI
governance module strictly below the <1,000-line production limit while
preserving 100% backward-compatible symbols and fail-closed semantics.
"""
from __future__ import annotations

import json
import re
import subprocess
from datetime import date
from pathlib import Path
from typing import Callable

MARKER = "<!-- declared-check-contexts"
FENCE_RE = re.compile(r"^```")
VIOLATION_TYPES = {
    "missing_from_snapshot",
    "extra_in_snapshot",
    "missing_from_declaration",
}
BASELINE_FIELDS = {
    "context",
    "violation_type",
    "reason",
    "work_item_id",
    "expires_on",
}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class IncompleteError(Exception):
    """The live payload or recorded baseline cannot be safely compared."""


def _parse_snapshot_text(text: str) -> list[str]:
    """Parse and validate a snapshot JSON document."""
    try:
        payload = json.loads(text)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IncompleteError(
            f"Snapshot file cannot be parsed: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise IncompleteError("Snapshot root must be a JSON object")

    inventories = payload.get("inventories")
    if not isinstance(inventories, list):
        raise IncompleteError("Snapshot inventories must be a list")

    effective = [
        inventory
        for inventory in inventories
        if isinstance(inventory, dict)
        and inventory.get("effective_until") is None
    ]
    if len(effective) != 1:
        raise IncompleteError(
            "Snapshot must contain exactly one inventory with "
            f"effective_until=null; found {len(effective)}"
        )

    contexts = effective[0].get("contexts")
    if (
        not isinstance(contexts, list)
        or not contexts
        or not all(isinstance(context, str) and context for context in contexts)
    ):
        raise IncompleteError(
            "Effective snapshot inventory contexts must be a "
            "non-empty list of non-empty strings"
        )

    return contexts


def _load_snapshot(snapshot_path: Path) -> list[str]:
    """Load the single currently effective context inventory."""
    try:
        text = snapshot_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise IncompleteError(
            f"Snapshot file does not exist: {snapshot_path}"
        ) from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"Snapshot file cannot be read: {exc}"
        ) from exc

    return _parse_snapshot_text(text)


def declared_contexts(doc_text: str) -> list[str] | None:
    """Read the first fenced block after the declared-context marker."""
    lines = doc_text.splitlines()
    start = next(
        (
            index
            for index, line in enumerate(lines)
            if line.lstrip().startswith(MARKER)
        ),
        None,
    )
    if start is None:
        return None

    opening = next(
        (
            index
            for index in range(start, len(lines))
            if FENCE_RE.match(lines[index])
        ),
        None,
    )
    if opening is None:
        return None

    contexts = []
    for line in lines[opening + 1:]:
        if FENCE_RE.match(line):
            break
        name = line.strip()
        if name:
            contexts.append(name)

    return contexts or None


def _parse_declaration_text(doc_text: str) -> list[str]:
    """Parse and validate a declared context block."""
    contexts = declared_contexts(doc_text)
    if contexts is None:
        raise IncompleteError(
            "Declaration marker or its non-empty fenced context block is missing"
        )
    return contexts


def _load_declaration(declaration_path: Path) -> list[str]:
    """Load and validate the declared context block."""
    try:
        doc_text = declaration_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise IncompleteError(
            f"Declaration file does not exist: {declaration_path}"
        ) from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"Declaration file cannot be read: {exc}"
        ) from exc

    return _parse_declaration_text(doc_text)


def _read_ref_file(root: Path, ref: str, path: str) -> str:
    """Read a UTF-8 repository file at a Git ref using git show."""
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), "show", f"{ref}:{path}"],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
    except (OSError, UnicodeError) as exc:
        raise IncompleteError(
            f"Cannot read base ref {ref!r} file {path!r}: {exc}"
        ) from exc

    if completed.returncode != 0:
        detail = completed.stderr.strip() or (
            f"git show exited {completed.returncode}"
        )
        raise IncompleteError(
            f"Cannot read base ref {ref!r} file {path!r}: {detail}"
        )

    return completed.stdout


def _repository_path(path: Path, root: Path) -> str:
    """Return a repository-relative POSIX path for git show."""
    try:
        relative = path.relative_to(root)
    except ValueError as exc:
        raise IncompleteError(
            f"Ratchet file path is outside repository root: {path}"
        ) from exc

    return relative.as_posix()


def _read_base_tree(
    root: Path,
    ref: str,
    snapshot_path: Path,
    declaration_path: Path,
    read_ref_file: Callable[[str, str], str],
) -> tuple[list[str], list[str]]:
    """Read and validate both required base-side files."""
    snapshot_name = _repository_path(snapshot_path, root)
    declaration_name = _repository_path(declaration_path, root)

    try:
        snapshot_text = read_ref_file(ref, snapshot_name)
    except Exception as exc:
        raise IncompleteError(
            f"Base snapshot is unavailable at ref {ref!r}: {exc}"
        ) from exc

    try:
        declaration_text = read_ref_file(ref, declaration_name)
    except Exception as exc:
        raise IncompleteError(
            f"Base declaration is unavailable at ref {ref!r}: {exc}"
        ) from exc

    try:
        snapshot = _parse_snapshot_text(snapshot_text)
    except Exception as exc:
        raise IncompleteError(
            f"Base snapshot is invalid at ref {ref!r}: {exc}"
        ) from exc

    try:
        declared = _parse_declaration_text(declaration_text)
    except Exception as exc:
        raise IncompleteError(
            f"Base declaration is invalid at ref {ref!r}: {exc}"
        ) from exc

    return snapshot, declared




def _yaml_scalar(value: str, line_number: int) -> str:
    """Parse one restricted YAML scalar without third-party dependencies."""
    value = value.strip()
    if not value:
        raise IncompleteError(
            f"Baseline line {line_number}: scalar value is empty"
        )

    if value.startswith('"'):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as exc:
            raise IncompleteError(
                f"Baseline line {line_number}: invalid quoted scalar: {exc}"
            ) from exc
        if not isinstance(parsed, str):
            raise IncompleteError(
                f"Baseline line {line_number}: value must be a string scalar"
            )
        return parsed

    if value.startswith("'"):
        if len(value) < 2 or not value.endswith("'"):
            raise IncompleteError(
                f"Baseline line {line_number}: invalid single-quoted scalar"
            )
        return value[1:-1].replace("''", "'")

    if value.startswith(("[", "{", "&", "*", "!", "|", ">", "`")):
        raise IncompleteError(
            f"Baseline line {line_number}: unsupported YAML scalar syntax"
        )

    if value in {"null", "Null", "NULL", "~", "true", "false", "True",
                 "False", "TRUE", "FALSE"}:
        raise IncompleteError(
            f"Baseline line {line_number}: value must be a string scalar"
        )

    return value


def _parse_baseline_text(text: str) -> list[dict]:
    """Parse the restricted YAML list-of-five-field-mappings baseline."""
    if text.startswith("\ufeff"):
        raise IncompleteError("Baseline file must not contain a UTF-8 BOM")

    lines = text.splitlines()
    content = [
        (number, line)
        for number, line in enumerate(lines, start=1)
        if line.strip() and not line.lstrip().startswith("#")
    ]

    if not content:
        raise IncompleteError("Baseline YAML document is empty")

    if len(content) == 1 and content[0][1].strip() == "[]":
        return []

    entries = []
    current = None
    seen_keys = set()

    def finish_entry(line_number):
        nonlocal current, seen_keys
        if current is None:
            return
        missing = BASELINE_FIELDS - set(current)
        extra = set(current) - BASELINE_FIELDS
        if missing or extra:
            details = []
            if missing:
                details.append("missing fields: " + ", ".join(sorted(missing)))
            if extra:
                details.append("unknown fields: " + ", ".join(sorted(extra)))
            raise IncompleteError(
                f"Baseline entry before line {line_number}: "
                + "; ".join(details)
            )
        entries.append(current)
        current = None
        seen_keys = set()

    for number, raw_line in content:
        if raw_line.startswith("- "):
            finish_entry(number)
            current = {}
            raw_line = raw_line[2:]
        elif raw_line == "-":
            finish_entry(number)
            current = {}
            continue
        elif raw_line.startswith("  ") and current is not None:
            raw_line = raw_line.strip()
        else:
            raise IncompleteError(
                f"Baseline line {number}: expected a top-level list item "
                "or an indented mapping field"
            )

        if current is None:
            raise IncompleteError(
                f"Baseline line {number}: expected a list item"
            )

        if ":" not in raw_line:
            raise IncompleteError(
                f"Baseline line {number}: expected key: value"
            )

        key, raw_value = raw_line.split(":", 1)
        key = key.strip()
        if key not in BASELINE_FIELDS:
            raise IncompleteError(
                f"Baseline line {number}: unknown field {key!r}"
            )
        if key in seen_keys:
            raise IncompleteError(
                f"Baseline line {number}: duplicate field {key!r}"
            )
        seen_keys.add(key)
        current[key] = _yaml_scalar(raw_value, number)

    finish_entry(len(lines) + 1)

    seen_pairs = set()
    for index, entry in enumerate(entries, start=1):
        if not all(isinstance(value, str) for value in entry.values()):
            raise IncompleteError(
                f"Baseline entry {index}: every field must be a scalar string"
            )
        if not entry["context"].strip():
            raise IncompleteError(
                f"Baseline entry {index}: context must not be empty"
            )
        if not entry["reason"].strip():
            raise IncompleteError(
                f"Baseline entry {index}: reason must not be empty"
            )
        if not entry["work_item_id"].strip():
            raise IncompleteError(
                f"Baseline entry {index}: work_item_id must not be empty"
            )
        if entry["violation_type"] not in VIOLATION_TYPES:
            raise IncompleteError(
                f"Baseline entry {index}: invalid violation_type "
                f"{entry['violation_type']!r}"
            )

        expires_on = entry["expires_on"]
        if not DATE_RE.fullmatch(expires_on):
            raise IncompleteError(
                f"Baseline entry {index}: expires_on must use YYYY-MM-DD"
            )
        try:
            date.fromisoformat(expires_on)
        except ValueError as exc:
            raise IncompleteError(
                f"Baseline entry {index}: expires_on is not a valid date"
            ) from exc

        pair = (entry["context"], entry["violation_type"])
        if pair in seen_pairs:
            raise IncompleteError(
                "Baseline contains duplicate (context, violation_type): "
                f"{pair[1]}: {pair[0]}"
            )
        seen_pairs.add(pair)

    return entries


def _load_baseline(baseline_path: Path) -> list[dict]:
    """Load the mandatory debt baseline."""
    try:
        text = baseline_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise IncompleteError(
            f"Baseline file does not exist: {baseline_path}"
        ) from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"Baseline file cannot be read: {exc}"
        ) from exc

    return _parse_baseline_text(text)


