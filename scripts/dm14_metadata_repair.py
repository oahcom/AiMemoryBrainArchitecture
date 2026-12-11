"""Strict 4-invariant narrow whitelist for DM-14 front-matter metadata repair.

Allows modifying an existing ``historical-archive`` file's YAML front-matter
only to repair pre-existing ``DM-02``/``DM-12`` errors when: (1) both base and
HEAD carry closed front-matter with byte-identical body and pre-metadata prefix;
(2) only ``lifecycle.archival`` mistyped keys (preserving values and
``archived_date``) and ``bilingual_counterpart`` mirror fields change; (3) base
has >= 1 ``DM-02``/``DM-12`` error (no other doc errors) and HEAD has 0 errors;
(4) invoked strictly for Git status ``M`` without relaxing any other rule.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

_ARCHIVAL_KEY_RENAMES: tuple[tuple[str, str], ...] = (
    ("archived_reason", "archival_reason"),
    ("archived_reference", "archival_reference"),
)


def split_closed_frontmatter(text: str) -> tuple[str, str] | None:
    """Return ``(frontmatter_body, raw_body_after_closing_delimiter)`` or None.

    Preserves exact line endings and blank lines in ``raw_body`` so callers can
    verify strict byte-for-byte body immutability.
    """
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return None
    for idx in range(1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            return "".join(lines[1:idx]), "".join(lines[idx + 1 :])
    return None


def _frontmatter_prefix(frontmatter_body: str) -> str:
    """Return raw lines before ``document_metadata:`` inside front-matter."""
    lines = frontmatter_body.splitlines(keepends=True)
    for idx, line in enumerate(lines):
        if line.lstrip().startswith("document_metadata:"):
            return "".join(lines[:idx])
    return frontmatter_body


def _collect_counterpart_docs(
    root: Path,
    rel: str,
    meta: dict,
    check_document_fn: Callable,
    schema_root: Path | None,
) -> dict[str, dict]:
    """Build minimal docs map for evaluating DM-12 on ``rel``."""
    docs: dict[str, dict] = {rel: meta}
    bc = meta.get("bilingual_counterpart")
    if not isinstance(bc, dict):
        return docs
    candidates: list[str] = []
    for key in ("source", "en", "zh-CN"):
        val = bc.get(key)
        if isinstance(val, str) and val and val != "NO_AUTHORITATIVE_SOURCE":
            candidates.append(val)
    mirrors = bc.get("mirrors")
    if isinstance(mirrors, list):
        candidates.extend(v for v in mirrors if isinstance(v, str) and v)
    for target in candidates:
        if target in docs or target.startswith("/") or ".." in Path(target).parts:
            continue
        target_path = root / target
        if not target_path.is_file() or target_path.is_symlink():
            continue
        try:
            _, target_meta = check_document_fn(
                target_path, target_path.read_text(encoding="utf-8"), schema_root
            )
        except OSError:
            continue
        if isinstance(target_meta, dict):
            docs[target] = target_meta
    return docs


def _archival_is_key_repair_only(base_archival: object, head_archival: object) -> bool:
    """Allow only renaming mistyped archival keys while preserving all values."""
    if not isinstance(base_archival, dict) or not isinstance(head_archival, dict):
        return False
    if ("archived_date" in base_archival) != ("archived_date" in head_archival):
        return False
    if base_archival.get("archived_date") != head_archival.get("archived_date"):
        return False
    expected = dict(base_archival)
    renamed = False
    for old_key, new_key in _ARCHIVAL_KEY_RENAMES:
        if old_key in expected and new_key not in expected:
            expected[new_key] = expected.pop(old_key)
            renamed = True
    return renamed and head_archival == expected


def _metadata_diff_is_strictly_repair(
    base_meta: dict,
    head_meta: dict,
    *,
    base_dm02: list[str],
    base_dm12: list[str],
) -> bool:
    """Verify only archival key-renames and/or bilingual_counterpart changed."""
    base_top = {
        k: v for k, v in base_meta.items() if k not in ("lifecycle", "bilingual_counterpart")
    }
    head_top = {
        k: v for k, v in head_meta.items() if k not in ("lifecycle", "bilingual_counterpart")
    }
    if base_top != head_top:
        return False

    base_lc = base_meta.get("lifecycle")
    head_lc = head_meta.get("lifecycle")
    if not isinstance(base_lc, dict) or not isinstance(head_lc, dict):
        return False
    base_lc_rest = {k: v for k, v in base_lc.items() if k != "archival"}
    head_lc_rest = {k: v for k, v in head_lc.items() if k != "archival"}
    if base_lc_rest != head_lc_rest:
        return False

    archival_changed = base_lc.get("archival") != head_lc.get("archival")
    if archival_changed:
        if not base_dm02:
            return False
        if not _archival_is_key_repair_only(base_lc.get("archival"), head_lc.get("archival")):
            return False

    bc_changed = base_meta.get("bilingual_counterpart") != head_meta.get("bilingual_counterpart")
    if bc_changed:
        has_bc_error = bool(base_dm12) or any("bilingual_counterpart" in e for e in base_dm02)
        if not has_bc_error:
            return False

    return archival_changed or bc_changed


def _git_tree_mode(root: Path, rev: str, rel: str, git_fn: Callable) -> str | None:
    """Return the Git tree mode (e.g. ``100644``) for ``rel`` at ``rev``."""
    out = git_fn(root, "ls-tree", rev, "--", rel)
    if not out:
        return None
    parts = out.strip().split(None, 3)
    return parts[0] if parts else None


def is_frontmatter_metadata_repair(
    root: Path,
    merge_base: str,
    rel: str,
    *,
    git_fn: Callable,
    check_document_fn: Callable,
    check_scope_and_relations_fn: Callable,
    schema_file: str,
) -> bool:
    """Return True iff ``rel`` is a strict DM-02/DM-12 front-matter repair."""
    base_mode = _git_tree_mode(root, merge_base, rel, git_fn)
    head_mode = _git_tree_mode(root, "HEAD", rel, git_fn)
    if base_mode != "100644" or head_mode != "100644":
        return False

    base_text = git_fn(root, "show", f"{merge_base}:{rel}", raw=True)
    head_text = git_fn(root, "show", f"HEAD:{rel}", raw=True)
    if base_text is None or head_text is None:
        return False

    base_split = split_closed_frontmatter(base_text)
    head_split = split_closed_frontmatter(head_text)
    if base_split is None or head_split is None:
        return False
    base_fm, base_body = base_split
    head_fm, head_body = head_split
    if base_body != head_body:
        return False
    if _frontmatter_prefix(base_fm) != _frontmatter_prefix(head_fm):
        return False

    schema_root = root if (root / schema_file).is_file() else None
    base_doc_errors, base_meta = check_document_fn(root / rel, base_text, schema_root)
    head_doc_errors, head_meta = check_document_fn(root / rel, head_text, schema_root)
    if base_meta is None or head_meta is None or head_doc_errors:
        return False

    base_dm02 = [e for e in base_doc_errors if "DM-02" in e]
    base_other = [e for e in base_doc_errors if "DM-02" not in e]
    if base_other:
        return False

    base_docs = _collect_counterpart_docs(root, rel, base_meta, check_document_fn, schema_root)
    head_docs = _collect_counterpart_docs(root, rel, head_meta, check_document_fn, schema_root)
    base_dm12 = [
        e for e in check_scope_and_relations_fn(root, base_docs) if e.startswith("DM-12 ")
    ]
    head_dm12 = [
        e for e in check_scope_and_relations_fn(root, head_docs) if e.startswith("DM-12 ")
    ]
    if head_dm12:
        return False
    if not (base_dm02 or base_dm12):
        return False

    return _metadata_diff_is_strictly_repair(
        base_meta, head_meta, base_dm02=base_dm02, base_dm12=base_dm12
    )
