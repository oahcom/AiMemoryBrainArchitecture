#!/usr/bin/env python3
"""Helpers for DM-14 historical-archive retirement and metadata remediation."""

from __future__ import annotations

import copy
import re
from pathlib import Path
from typing import Callable

_DECISION_STATUS_BASE_RE = re.compile(r"^(?P<indent>[ \t]*)decision_status: Approved\Z")
_DECISION_STATUS_HEAD_RE = re.compile(
    r"^(?P<indent>[ \t]*)decision_status: (?:Under-Review|Draft)\Z"
)


def is_machine_approval_retirement(
    root: Path,
    merge_base: str,
    rel: str,
    *,
    schema_file: str,
    git_fn: Callable[..., str | None],
    check_document_fn: Callable[..., tuple[list[str], dict | None]],
    machine_approvers: set[str] | frozenset[str],
    lf_fn: Callable[[str], str],
) -> bool:
    """Allow retiring a machine-stamped Approved status on an already-classified
    historical-archive document when every other line in the file is identical."""
    base_text = git_fn(root, "show", f"{merge_base}:{rel}", raw=True)
    head_text = git_fn(root, "show", f"HEAD:{rel}", raw=True)
    if base_text is None or head_text is None:
        return False
    schema_root = root if (root / schema_file).is_file() else None
    base_errors, base_meta = check_document_fn(root / rel, base_text, schema_root)
    head_errors, head_meta = check_document_fn(root / rel, head_text, schema_root)
    if base_meta is None or head_meta is None or base_errors or head_errors:
        return False
    base_app = base_meta.get("lifecycle", {}).get("approval", {})
    head_app = head_meta.get("lifecycle", {}).get("approval", {})
    if (
        base_app.get("decision_status") != "Approved"
        or str(base_app.get("approver") or "").strip().lower() not in machine_approvers
        or head_app.get("decision_status") not in ("Under-Review", "Draft")
    ):
        return False
    base_lines = lf_fn(base_text).split("\n")
    head_lines = lf_fn(head_text).split("\n")
    if len(base_lines) != len(head_lines):
        return False
    diffs = [(b, h) for b, h in zip(base_lines, head_lines) if b != h]
    if len(diffs) != 1:
        return False
    base_match = _DECISION_STATUS_BASE_RE.fullmatch(diffs[0][0])
    head_match = _DECISION_STATUS_HEAD_RE.fullmatch(diffs[0][1])
    return (
        base_match is not None
        and head_match is not None
        and base_match.group("indent") == head_match.group("indent")
    )


def split_frontmatter_and_body(text: str) -> tuple[str, str] | None:
    """Split raw Markdown into (frontmatter_block, exact_body_tail).

    Returns None when the document does not start with a closed YAML frontmatter
    fence. The returned body preserves exact bytes/line endings so any single-byte
    body edit is detected.
    """
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return None
    for idx in range(1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            return ("".join(lines[: idx + 1]), "".join(lines[idx + 1 :]))
    return None


def local_dm12_invalid_fields(rel: str, meta: dict) -> tuple[list[str], set[str]]:
    """Self-contained per-file DM-12 bilingual_counterpart checks returning (errors, invalid_fields)."""
    node = meta.get("bilingual_counterpart")
    if not isinstance(node, dict):
        return ([], set())
    errors: list[str] = []
    invalid_fields: set[str] = set()
    seen: set[str] = set()
    mirror_prefixes = ("docs/en/", "docs/zh-CN/")
    is_mirror = rel.startswith(mirror_prefixes)
    for field, expected_prefix in (("en", "docs/en/"), ("zh-CN", "docs/zh-CN/")):
        val = node.get(field)
        if val is None:
            continue
        if not isinstance(val, str):
            errors.append(f"DM-12 {rel}: bilingual_counterpart.{field} must be a string")
            invalid_fields.add(field)
            continue
        if val == rel:
            errors.append(f"DM-12 {rel}: bilingual_counterpart.{field} points to itself")
            invalid_fields.add(field)
            continue
        if val in seen:
            errors.append(f"DM-12 {rel}: counterpart {val} is declared more than once")
            invalid_fields.add(field)
            continue
        seen.add(val)
        if not val.startswith(expected_prefix):
            errors.append(
                f"DM-12 {rel}: bilingual_counterpart.{field} must point under {expected_prefix}"
            )
            invalid_fields.add(field)
    mirrors = node.get("mirrors")
    if mirrors is not None:
        if not isinstance(mirrors, list):
            errors.append(f"DM-12 {rel}: bilingual_counterpart.mirrors must be a list")
            invalid_fields.add("mirrors")
        else:
            for item in mirrors:
                if not isinstance(item, str):
                    errors.append(
                        f"DM-12 {rel}: bilingual_counterpart.mirrors entry must be a string"
                    )
                    invalid_fields.add("mirrors")
                elif item == rel:
                    errors.append(
                        f"DM-12 {rel}: bilingual_counterpart.mirrors points to itself"
                    )
                    invalid_fields.add("mirrors")
                elif item in seen:
                    errors.append(
                        f"DM-12 {rel}: counterpart {item} is declared more than once"
                    )
                    invalid_fields.add("mirrors")
                else:
                    seen.add(item)
                    if not item.startswith(mirror_prefixes):
                        errors.append(
                            f"DM-12 {rel}: bilingual_counterpart.mirrors entry must point under docs/en/ or docs/zh-CN/"
                        )
                        invalid_fields.add("mirrors")
    source = node.get("source")
    if source is not None:
        if not isinstance(source, str):
            errors.append(f"DM-12 {rel}: bilingual_counterpart.source must be a string")
            invalid_fields.add("source")
        elif source == rel:
            errors.append(f"DM-12 {rel}: bilingual_counterpart.source points to itself")
            invalid_fields.add("source")
        elif not is_mirror and source != "NO_AUTHORITATIVE_SOURCE":
            errors.append(
                f"DM-12 {rel}: non-mirror document must not declare bilingual_counterpart.source={source!r}"
            )
            invalid_fields.add("source")
    return (errors, invalid_fields)


def local_dm12_errors(rel: str, meta: dict) -> list[str]:
    """Self-contained per-file DM-12 bilingual_counterpart shape checks."""
    return local_dm12_invalid_fields(rel, meta)[0]


def _git_tree_mode(
    root: Path, rev: str, rel: str, git_fn: Callable[..., str | None]
) -> str | None:
    """Return the exact Git tree entry mode (e.g. '100644') for rev:rel."""
    entry = git_fn(root, "ls-tree", "-z", rev, "--", rel, nul=True)
    if not entry:
        return None
    record = entry.split("\0", 1)[0]
    parts = record.split(" ", 2)
    return parts[0] if len(parts) >= 3 and parts[0] else None


def is_historical_archive_metadata_remediation(
    root: Path,
    merge_base: str,
    rel: str,
    *,
    schema_file: str,
    git_fn: Callable[..., str | None],
    check_document_fn: Callable[..., tuple[list[str], dict | None]],
) -> bool:
    """Allow surgical frontmatter-only remediation of pre-existing legacy archival
    keys (DM-02) and/or local bilingual_counterpart violations (DM-12) on an
    already-classified historical-archive document.
    """
    if not (root / schema_file).is_file():
        return False
    base_mode = _git_tree_mode(root, merge_base, rel, git_fn)
    head_mode = _git_tree_mode(root, "HEAD", rel, git_fn)
    if base_mode is None or head_mode is None or base_mode != head_mode:
        return False
    base_text = git_fn(root, "show", f"{merge_base}:{rel}", raw=True)
    head_text = git_fn(root, "show", f"HEAD:{rel}", raw=True)
    if base_text is None or head_text is None:
        return False
    base_parts = split_frontmatter_and_body(base_text)
    head_parts = split_frontmatter_and_body(head_text)
    if base_parts is None or head_parts is None:
        return False
    if base_parts[1] != head_parts[1]:
        return False
    _base_errors, base_meta = check_document_fn(root / rel, base_text, root)
    head_errors, head_meta = check_document_fn(root / rel, head_text, root)
    if base_meta is None or head_meta is None:
        return False
    if head_errors or local_dm12_errors(rel, head_meta):
        return False

    expected = copy.deepcopy(base_meta)
    remediated = False

    lifecycle = expected.get("lifecycle")
    if isinstance(lifecycle, dict):
        archival = lifecycle.get("archival")
        if isinstance(archival, dict):
            for legacy_key, canonical_key in (
                ("archived_reason", "archival_reason"),
                ("archived_reference", "archival_reference"),
            ):
                if legacy_key in archival and canonical_key not in archival:
                    archival[canonical_key] = archival.pop(legacy_key)
                    remediated = True

    base_dm12_errors, invalid_dm12_fields = local_dm12_invalid_fields(rel, base_meta)
    if (
        base_dm12_errors
        and invalid_dm12_fields
        and isinstance(expected.get("bilingual_counterpart"), dict)
        and isinstance(head_meta.get("bilingual_counterpart"), dict)
    ):
        exp_bc = expected["bilingual_counterpart"]
        head_bc = head_meta["bilingual_counterpart"]
        for field in invalid_dm12_fields:
            if field in head_bc:
                exp_bc[field] = copy.deepcopy(head_bc[field])
                remediated = True
            elif field in exp_bc:
                exp_bc.pop(field)
                remediated = True

    if not remediated:
        return False
    return expected == head_meta


def is_historical_archive_allowed_modification(
    root: Path,
    merge_base: str,
    rel: str,
    *,
    schema_file: str,
    git_fn: Callable[..., str | None],
    check_document_fn: Callable[..., tuple[list[str], dict | None]],
    machine_approvers: set[str] | frozenset[str],
    lf_fn: Callable[[str], str],
) -> bool:
    """Return True if a modified historical-archive file is an allowed retirement or remediation."""
    return is_machine_approval_retirement(
        root,
        merge_base,
        rel,
        schema_file=schema_file,
        git_fn=git_fn,
        check_document_fn=check_document_fn,
        machine_approvers=machine_approvers,
        lf_fn=lf_fn,
    ) or is_historical_archive_metadata_remediation(
        root,
        merge_base,
        rel,
        schema_file=schema_file,
        git_fn=git_fn,
        check_document_fn=check_document_fn,
    )
