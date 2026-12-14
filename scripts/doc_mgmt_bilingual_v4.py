#!/usr/bin/env python3
"""DM-12 Schema v4 pairing_mode validation helpers.

Extracted as a standalone <500-line module so check_document_management.py
stays modular while enforcing explicit bilingual pairing modes:
  - mirror: docs/en/... <-> docs/zh-CN/...
  - side-by-side: same-directory .md / .en.md / .zh-CN.md pairs
  - embedded: single-file bilingual document
  - exempt: explicitly exempted with non-empty exempt_reason
"""
from __future__ import annotations

from pathlib import Path

PAIRING_MODES = frozenset({"mirror", "side-by-side", "embedded", "exempt"})

def _side_by_side_stem_and_lang(name: str) -> tuple[str, str] | None:
    """Parse a side-by-side markdown filename into (stem, lang_tag)."""
    if name.endswith(".zh-CN.md") and len(name) > len(".zh-CN.md"):
        return name[:-len(".zh-CN.md")], "zh-CN"
    if name.endswith(".en.md") and len(name) > len(".en.md"):
        return name[:-len(".en.md")], "en"
    if name.endswith(".md") and len(name) > len(".md"):
        return name[:-len(".md")], "base"
    return None


def validate_bilingual_v4_entry(
    rel: str,
    counterpart: dict,
    mirror_prefixes: tuple[str, ...],
    own_source: str | None,
    errors: list[str],
) -> None:
    """Validate Schema v4 pairing_mode and exempt_reason invariants."""
    pairing_mode = counterpart.get("pairing_mode")
    exempt_reason = counterpart.get("exempt_reason")
    has_targets = bool(
        own_source
        or counterpart.get("en")
        or counterpart.get("zh-CN")
        or counterpart.get("mirrors")
    )

    if exempt_reason is not None and pairing_mode != "exempt":
        errors.append(
            f"DM-12 {rel}: bilingual_counterpart.exempt_reason is only valid "
            "when pairing_mode is 'exempt'"
        )

    if pairing_mode == "exempt":
        if not isinstance(exempt_reason, str) or not exempt_reason.strip():
            errors.append(
                f"DM-12 {rel}: pairing_mode 'exempt' requires a non-empty "
                "exempt_reason"
            )
        if has_targets:
            errors.append(
                f"DM-12 {rel}: pairing_mode 'exempt' must not declare "
                "counterpart paths or source"
            )
        return

    if pairing_mode == "embedded":
        if has_targets:
            errors.append(
                f"DM-12 {rel}: pairing_mode 'embedded' must not declare "
                "external counterpart paths or source"
            )
        return

    if pairing_mode == "side-by-side":
        if rel.startswith(mirror_prefixes):
            errors.append(
                f"DM-12 {rel}: pairing_mode 'side-by-side' is invalid under "
                "docs/en/ or docs/zh-CN/"
            )
        if not has_targets:
            errors.append(
                f"DM-12 {rel}: pairing_mode 'side-by-side' requires at least "
                "one non-null counterpart (null counterpart is forbidden)"
            )
        return

    if pairing_mode == "mirror" and not has_targets:
        errors.append(
            f"DM-12 {rel}: pairing_mode 'mirror' requires at least one "
            "non-null counterpart"
        )


def validate_target_prefix_v4(
    rel: str,
    field: str,
    target_rel: str,
    expected_prefix: str | None,
    mirror_prefixes: tuple[str, ...],
    pairing_mode: str | None,
    errors: list[str],
) -> None:
    """Enforce path placement rules for mirror vs side-by-side counterparts."""
    if pairing_mode == "side-by-side":
        if target_rel.startswith(mirror_prefixes):
            errors.append(
                f"DM-12 {rel}: side-by-side bilingual_counterpart.{field} must "
                "be in the same directory, not under docs/en/ or docs/zh-CN/, "
                f"got {target_rel}"
            )
            return
        expected_dir = Path(rel).parent
        if Path(target_rel).parent != expected_dir:
            errors.append(
                f"DM-12 {rel}: side-by-side bilingual_counterpart.{field} must "
                f"be in the same directory ({expected_dir.as_posix()}), "
                f"got {target_rel}"
            )
            return
        src_parsed = _side_by_side_stem_and_lang(Path(rel).name)
        tgt_parsed = _side_by_side_stem_and_lang(Path(target_rel).name)
        if src_parsed is None or tgt_parsed is None:
            errors.append(
                f"DM-12 {rel}: side-by-side bilingual_counterpart.{field} must "
                "use .md / .en.md / .zh-CN.md naming, "
                f"got {target_rel}"
            )
            return
        src_stem, src_lang = src_parsed
        tgt_stem, tgt_lang = tgt_parsed
        if src_stem != tgt_stem:
            errors.append(
                f"DM-12 {rel}: side-by-side bilingual_counterpart.{field} stem "
                f"mismatch ({src_stem!r} != {tgt_stem!r}), got {target_rel}"
            )
            return
        if field == "en" and tgt_lang not in ("en", "base"):
            errors.append(
                f"DM-12 {rel}: side-by-side bilingual_counterpart.en must "
                f"use .en.md or .md suffix, got {target_rel}"
            )
            return
        if field == "zh-CN" and tgt_lang not in ("zh-CN", "base"):
            errors.append(
                f"DM-12 {rel}: side-by-side bilingual_counterpart.zh-CN must "
                f"use .zh-CN.md or .md suffix, got {target_rel}"
            )
            return
        if src_lang == tgt_lang:
            errors.append(
                f"DM-12 {rel}: side-by-side bilingual_counterpart.{field} must "
                f"differ in language suffix from source, got {target_rel}"
            )
        return

    if expected_prefix is not None:
        if not target_rel.startswith(expected_prefix):
            errors.append(
                f"DM-12 {rel}: bilingual_counterpart.{field} must point "
                f"under {expected_prefix}, got {target_rel}"
            )
    elif not target_rel.startswith(mirror_prefixes):
        errors.append(
            f"DM-12 {rel}: bilingual_counterpart.mirrors entry must "
            f"point under docs/en/ or docs/zh-CN/, got {target_rel}"
        )
def effective_pairing_mode_v4(counterpart: dict | None) -> str:
    """Return explicit pairing_mode or legacy default 'mirror' for linked groups."""
    if not isinstance(counterpart, dict):
        return "mirror"
    mode = counterpart.get("pairing_mode")
    return mode if isinstance(mode, str) and mode else "mirror"


def validate_group_pairing_mode_v4(
    rel: str,
    counterpart: dict | None,
    target_rel: str,
    other_counterpart: dict | None,
    errors: list[str],
) -> None:
    """Ensure every member of a bilingual counterpart group agrees on pairing_mode."""
    mine = effective_pairing_mode_v4(counterpart)
    theirs = effective_pairing_mode_v4(other_counterpart)
    if mine != theirs:
        errors.append(
            f"DM-12 {rel}: bilingual_counterpart.pairing_mode {mine!r} "
            f"disagrees with {target_rel} ({theirs!r})"
        )


def resolve_counterpart_targets_v4(
    root: Path,
    docs: dict[str, dict],
    meta: dict,
    rel: str,
    lang_prefix: dict[str, str],
    mirror_prefixes: tuple[str, ...],
    rel_path_fn,
    errors: list[str],
) -> list[str]:
    """Resolve all declared mirror targets, failing closed on bad shape."""
    node = meta.get("bilingual_counterpart")
    if not isinstance(node, dict):
        return []
    pairing_mode = node.get("pairing_mode")

    targets: list[str] = []
    seen: set[str] = set()

    def add_target(field: str, value, expected_prefix: str | None) -> None:
        if value is None:
            return
        target_rel = rel_path_fn(value, f"{rel}: bilingual_counterpart.{field}", errors)
        if target_rel is None:
            return
        if target_rel == rel:
            errors.append(f"DM-12 {rel}: bilingual_counterpart.{field} points to itself")
            return
        if target_rel in seen:
            errors.append(
                f"DM-12 {rel}: counterpart {target_rel} is declared more than once"
            )
            return
        seen.add(target_rel)

        validate_target_prefix_v4(
            rel, field, target_rel, expected_prefix, mirror_prefixes, pairing_mode, errors
        )

        target_path = root / target_rel
        if target_path.is_symlink() or not target_path.is_file():
            errors.append(
                f"DM-12 {rel}: counterpart {target_rel} is not a regular repository file"
            )
            return

        parent = target_path.parent
        unsafe_parent = False
        while parent != root and root in parent.parents:
            if parent.is_symlink():
                unsafe_parent = True
                break
            parent = parent.parent
        if unsafe_parent:
            errors.append(
                f"DM-12 {rel}: counterpart {target_rel} is reached through a symlinked parent"
            )
            return

        other = docs.get(target_rel)
        if other is None:
            errors.append(
                f"DM-12 {rel}: counterpart {target_rel} exists but carries "
                "no document_metadata, so parity cannot be verified"
            )
            return

        targets.append(target_rel)

    for lang, expected_prefix in lang_prefix.items():
        add_target(lang, node.get(lang), expected_prefix)

    mirrors = node.get("mirrors", [])
    if not isinstance(mirrors, list):
        errors.append(f"DM-12 {rel}: bilingual_counterpart.mirrors must be a list")
    else:
        for index, value in enumerate(mirrors):
            add_target(f"mirrors[{index}]", value, None)

    return targets
