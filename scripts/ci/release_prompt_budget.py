#!/usr/bin/env python3
"""Owner-specific release prompt partitioning and hard character budgets.

This module deliberately has no repository I/O. The caller supplies the
authoritative release-owners configuration and the complete change inventory.
"""
from __future__ import annotations

import posixpath
import re
from collections.abc import Mapping, Sequence
from typing import Any

MAX_PROMPT_CHARS = 32768

_STAT_ROW_RE = re.compile(r"^\s*(?P<path>.*?)\s+\|\s+(?=\d|Bin(?:ary)?\b)")
_STAT_FOOTER_RE = re.compile(r"^\s*\d[\d,]*\s+files?\s+changed\b", re.IGNORECASE)
_RENAME_BRACE_RE = re.compile(r"\{([^{}]*?)\s+=>\s+([^{}]*?)\}")
_RENAME_ARROW_RE = re.compile(r"^(.+?)\s+=>\s+(.+?)$")


class PromptBudgetExceededError(ValueError):
    """Raised when a complete owner prompt cannot fit the dispatch limit."""


def normalize_repo_path(raw_path: str) -> str:
    """Normalize a repository-relative path; reject paths escaping the repo."""
    if not isinstance(raw_path, str):
        raise TypeError("repository paths must be strings")
    path = raw_path.strip().replace("\\", "/").lstrip("/")
    normalized = posixpath.normpath(path)
    if (
        not normalized
        or normalized == "."
        or normalized == ".."
        or normalized.startswith("../")
    ):
        return ""
    return normalized


def path_matches_owner(path: str, owner_spec: Mapping[str, Any]) -> bool:
    """Apply the canonical prefix and bilateral-keyword matching rules."""
    normalized = normalize_repo_path(path)
    if not normalized:
        return False

    prefixes = owner_spec.get("path_prefixes") or ()
    for raw_prefix in prefixes:
        prefix = normalize_repo_path(str(raw_prefix))
        if prefix and (
            normalized == prefix or normalized.startswith(prefix + "/")
        ):
            return True

    lowered = normalized.lower()
    keywords = owner_spec.get("bilateral_path_keywords") or ()
    return any(
        str(keyword).strip().lower() in lowered
        for keyword in keywords
        if str(keyword).strip()
    )


def matching_module_owners(
    path: str,
    config: Mapping[str, Any],
) -> list[str]:
    """Return all matching non-chief owners; bilateral ownership is preserved."""
    owners = config["owners"]
    chief = str(config["chief_owner"]).upper()
    return sorted(
        str(owner_id).upper()
        for owner_id, spec in owners.items()
        if str(owner_id).upper() != chief and path_matches_owner(path, spec)
    )


def _unique_normalized_paths(paths: Sequence[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for raw_path in paths:
        normalized = normalize_repo_path(raw_path)
        if normalized and normalized not in seen:
            seen.add(normalized)
            result.append(normalized)
    return result


def _unquote_git_path(token: str) -> str:
    """Decode one complete Git C-quoted path token; leave other text intact."""
    if len(token) < 2 or token[0] != '"' or token[-1] != '"':
        return token

    decoded = bytearray()
    index = 1
    end = len(token) - 1
    escapes = {
        '"': b'"',
        "\\": b"\\",
        "t": b"\t",
        "n": b"\n",
        "r": b"\r",
        "a": b"\a",
        "b": b"\b",
        "f": b"\f",
        "v": b"\v",
    }
    while index < end:
        char = token[index]
        if char == '"':
            return token
        if char != "\\":
            decoded.extend(char.encode("utf-8"))
            index += 1
            continue

        index += 1
        if index >= end:
            return token
        escaped = token[index]
        if escaped in escapes:
            decoded.extend(escapes[escaped])
            index += 1
        elif (
            escaped in "01234567"
            and index + 2 < end
            and all(c in "01234567" for c in token[index:index + 3])
        ):
            value = int(token[index:index + 3], 8)
            if value > 255:
                return token
            decoded.append(value)
            index += 3
        else:
            return token

    try:
        return decoded.decode("utf-8")
    except UnicodeDecodeError:
        return token


def partition_changed_files(
    changed_files: Sequence[str],
    config: Mapping[str, Any],
) -> tuple[dict[str, list[str]], dict[str, int]]:
    """Partition all paths into B-I slices and the Chief A slice.

    A file matching multiple module owners is deliberately present in each
    matching slice. A file matching no module owner is routed to Chief A.
    Chief A also receives files matching its own configured prefixes.
    """
    owners = config["owners"]
    chief = str(config["chief_owner"]).upper()
    paths = _unique_normalized_paths(changed_files)

    slices: dict[str, list[str]] = {
        str(owner_id).upper(): []
        for owner_id in owners
        if str(owner_id).upper() != chief
    }
    chief_spec = owners.get(chief) or {}
    chief_paths: list[str] = []
    unclaimed_count = 0

    for path in paths:
        matches = matching_module_owners(path, config)
        for owner_id in matches:
            slices[owner_id].append(path)

        if not matches:
            unclaimed_count += 1

        if not matches or path_matches_owner(path, chief_spec):
            chief_paths.append(path)

    slices[chief] = chief_paths
    counts = {owner: len(files) for owner, files in slices.items()}
    counts["TOTAL_UNIQUE"] = len(paths)
    counts["UNCLAIMED_BY_BI"] = unclaimed_count
    return slices, counts


def _expand_rename_paths(raw_path: str) -> list[str]:
    """Expand Git's old => new and {old => new} stat path notation."""
    candidate = _unquote_git_path(raw_path.strip())
    candidates = [candidate]
    match = _RENAME_BRACE_RE.search(candidate)
    if match:
        before = candidate[:match.start()]
        after = candidate[match.end():]
        candidates = [
            before + match.group(1).strip() + after,
            before + match.group(2).strip() + after,
        ]
        return list(dict.fromkeys(
            normalized
            for normalized in (
                normalize_repo_path(_unquote_git_path(path.strip()))
                for path in candidates
            )
            if normalized
        ))

    final: list[str] = []
    for candidate in candidates:
        match = _RENAME_ARROW_RE.match(candidate)
        if match:
            final.extend((
                _unquote_git_path(match.group(1).strip()),
                _unquote_git_path(match.group(2).strip()),
            ))
        else:
            final.append(_unquote_git_path(candidate.strip()))
    return list(dict.fromkeys(
        normalized
        for normalized in (normalize_repo_path(path) for path in final)
        if normalized
    ))


def _stat_path_matches_owner(
    raw_path: str,
    owner_id: str,
    config: Mapping[str, Any],
    selected_files: set[str],
) -> bool:
    chief = str(config["chief_owner"]).upper()
    owners = config["owners"]
    candidates = _expand_rename_paths(raw_path)

    for candidate in candidates:
        if candidate in selected_files:
            return True
        if owner_id != chief and path_matches_owner(candidate, owners[owner_id]):
            return True
        if owner_id == chief:
            module_matches = matching_module_owners(candidate, config)
            if (
                not module_matches
                or path_matches_owner(candidate, owners.get(chief) or {})
            ):
                return True
    return False


def filter_diff_summary(
    diff_summary: str,
    owner_id: str,
    config: Mapping[str, Any],
    selected_files: Sequence[str],
) -> str:
    """Filter git diff --stat rows; preserve non-stat prose for compatibility."""
    if not diff_summary:
        return diff_summary

    rows: list[tuple[str, str]] = []
    for line in diff_summary.splitlines():
        if _STAT_FOOTER_RE.match(line):
            continue
        match = _STAT_ROW_RE.match(line)
        if match:
            rows.append((match.group("path").strip(), line))

    if not rows:
        return diff_summary

    selected = {
        normalize_repo_path(path)
        for path in selected_files
        if normalize_repo_path(path)
    }
    kept = [
        line
        for raw_path, line in rows
        if _stat_path_matches_owner(raw_path, owner_id, config, selected)
    ]
    return "\n".join(kept)


def build_coverage_index(
    config: Mapping[str, Any],
    counts: Mapping[str, int],
) -> str:
    """Build the compact, deterministic global coverage index for Chief A."""
    chief = str(config["chief_owner"]).upper()
    lines = [
        "## Global Owner Domain Coverage Index",
        f"- Total unique changed files: {counts['TOTAL_UNIQUE']}",
        f"- Files unclaimed by Owners B-I (routed to A): {counts['UNCLAIMED_BY_BI']}",
    ]
    for owner in sorted(
        str(key).upper()
        for key in config["owners"]
        if str(key).upper() != chief
    ):
        lines.append(f"- Owner {owner} domain files: {counts.get(owner, 0)}")
    lines.append(f"- Chief Owner {chief} review files: {counts.get(chief, 0)}")
    return "\n".join(lines)


def prepare_owner_review_inputs(
    owner_id: str,
    config: Mapping[str, Any],
    changed_files: Sequence[str],
    diff_summary: str,
) -> tuple[list[str], str, str]:
    """Return (owner_files, owner_diff, chief_coverage_index)."""
    owner = owner_id.upper()
    owners = {str(k).upper(): v for k, v in (config.get("owners") or {}).items()}
    if owner not in owners:
        raise ValueError(f"Unknown owner: {owner}")
    slices, counts = partition_changed_files(changed_files, config)

    files = slices[owner]
    filtered_diff = filter_diff_summary(
        diff_summary, owner, config, files
    )
    coverage = (
        build_coverage_index(config, counts)
        if owner == str(config["chief_owner"]).upper()
        else ""
    )
    return files, filtered_diff, coverage


def validate_prompt_budget(
    prompt: str,
    owner_id: str,
    baseline_prompt: str,
    max_prompt_chars: int = MAX_PROMPT_CHARS,
) -> str:
    """Return the unchanged prompt or fail closed with complete diagnostics."""
    if (
        isinstance(max_prompt_chars, bool)
        or not isinstance(max_prompt_chars, int)
        or max_prompt_chars <= 0
    ):
        raise ValueError("max_prompt_chars must be a positive integer")

    actual = len(prompt)
    if actual > max_prompt_chars:
        fixed_overhead = actual - len(baseline_prompt)
        raise PromptBudgetExceededError(
            f"Owner {owner_id} prompt exceeds hard character budget: "
            f"actual={actual}, budget={max_prompt_chars}, "
            f"baseline_chars={len(baseline_prompt)}, "
            f"non_baseline_chars={fixed_overhead}, "
            f"over_by={actual - max_prompt_chars}. "
            "No content was truncated; dispatch refused (Fail-Closed)."
        )
    return prompt
