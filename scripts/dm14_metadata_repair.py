"""Strict 4-invariant narrow whitelist for DM-14 front-matter metadata repair.

Allows modifying an existing ``historical-archive`` file's YAML front-matter
only to repair pre-existing ``DM-02``/``DM-12`` errors when: (1) both base and
HEAD carry closed front-matter with byte-identical body and pre-metadata prefix;
(2) only ``lifecycle.archival`` mistyped keys (preserving values and
``archived_date``) and explicitly whitelisted ``bilingual_counterpart`` repairs
mapped 1-to-1 to base errors change; (3) base has >= 1 ``DM-02``/``DM-12`` error
(no other doc errors, evaluated strictly from ``merge_base``) and HEAD has 0
errors (evaluated strictly from ``HEAD``); (4) invoked strictly for Git status
``M`` without relaxing any other rule.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

_ARCHIVAL_KEY_RENAMES: tuple[tuple[str, str], ...] = (
    ("archived_reason", "archival_reason"),
    ("archived_reference", "archival_reference"),
)

_BILINGUAL_ALLOWED_KEYS: frozenset[str] = frozenset({
    "source",
    "en",
    "zh-CN",
    "mirrors",
    "source_absence_reason",
})
_BILINGUAL_PROTECTED_KEYS: tuple[str, ...] = (
    "source",
    "en",
    "zh-CN",
    "source_absence_reason",
)
_BILINGUAL_REMOVAL_ERROR_TOKENS: tuple[str, ...] = (
    "bilingual_counterpart.en points to itself",
    "bilingual_counterpart.zh-CN points to itself",
    "bilingual_counterpart.en must point under docs/en/",
    "bilingual_counterpart.zh-CN must point under docs/zh-CN/",
    "source must be the authoritative file, not a mirror",
    "NO_AUTHORITATIVE_SOURCE is valid only for a document under docs/en/ or docs/zh-CN/",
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


def _git_tree_mode(root: Path, rev: str, rel: str, git_fn: Callable) -> str | None:
    """Return the Git tree mode (e.g. ``100644``) for ``rel`` at ``rev``."""
    out = git_fn(root, "ls-tree", rev, "--", rel)
    if not out:
        return None
    parts = out.strip().split(None, 3)
    return parts[0] if parts else None


def _collect_counterpart_docs(
    root: Path,
    rev: str,
    rel: str,
    meta: dict,
    git_fn: Callable,
    check_document_fn: Callable,
    schema_root: Path | None,
) -> dict[str, dict]:
    """Build minimal docs map strictly from Git ``rev`` for evaluating DM-12."""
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
        if _git_tree_mode(root, rev, target, git_fn) != "100644":
            continue
        target_text = git_fn(root, "show", f"{rev}:{target}", raw=True)
        if target_text is None:
            continue
        _, target_meta = check_document_fn(root / target, target_text, schema_root)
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


def _is_strict_subsequence(smaller: list, larger: list) -> bool:
    """Return True iff ``smaller`` is a strict order-preserving subsequence of ``larger``."""
    if len(smaller) >= len(larger):
        return False
    it = iter(larger)
    return all(any(item == elem for elem in it) for item in smaller)


def _bilingual_counterpart_is_repair_only(
    rel: str,
    base_meta: dict,
    head_meta: dict,
    *,
    base_dm02: list[str],
    base_dm12: list[str],
) -> bool:
    """Allow only explicit, error-mapped ``bilingual_counterpart`` repairs.

    Permitted actions (never mutating ``source``, ``en``, ``zh-CN``, or
    ``source_absence_reason``):
    1. Complete removal of a structurally invalid ``bilingual_counterpart``
       block when base has a non-mapping ``DM-02`` error or a structural
       self-pointer/prefix/source ``DM-12`` error on ``rel``.
    2. In-place removal of unknown keys explicitly flagged by ``DM-02`` and/or
       strict pruning of invalid ``mirrors`` entries explicitly flagged by
       ``DM-02``/``DM-12`` on ``rel``.
    """
    base_has = "bilingual_counterpart" in base_meta
    head_has = "bilingual_counterpart" in head_meta
    if not base_has:
        return False

    base_bc = base_meta.get("bilingual_counterpart")
    head_bc = head_meta.get("bilingual_counterpart")
    rel_dm12 = [e for e in base_dm12 if e.startswith(f"DM-12 {rel}: ")]

    if not head_has:
        has_type_error = (not isinstance(base_bc, dict)) and any(
            "bilingual_counterpart" in e for e in base_dm02
        )
        has_structural_dm12 = any(
            token in e for e in rel_dm12 for token in _BILINGUAL_REMOVAL_ERROR_TOKENS
        )
        return has_type_error or has_structural_dm12

    if not isinstance(base_bc, dict) or not isinstance(head_bc, dict):
        return False

    for key in _BILINGUAL_PROTECTED_KEYS:
        if (key in base_bc) != (key in head_bc) or base_bc.get(key) != head_bc.get(key):
            return False

    if set(head_bc) - set(base_bc):
        return False
    if any(k not in _BILINGUAL_ALLOWED_KEYS for k in head_bc):
        return False

    repaired = False
    removed_keys = set(base_bc) - set(head_bc)
    for key in removed_keys:
        if key in _BILINGUAL_ALLOWED_KEYS:
            return False
        if not any(f"bilingual_counterpart.{key}" in e and "unknown key" in e for e in base_dm02):
            return False
        repaired = True

    if base_bc.get("mirrors") != head_bc.get("mirrors"):
        if "mirrors" not in base_bc or "mirrors" not in head_bc:
            return False
        has_mirrors_err = any("bilingual_counterpart.mirrors" in e for e in rel_dm12) or any(
            "bilingual_counterpart.mirrors" in e for e in base_dm02
        )
        if not has_mirrors_err:
            return False
        base_mirrors = base_bc["mirrors"]
        head_mirrors = head_bc["mirrors"]
        if not isinstance(base_mirrors, list) or not isinstance(head_mirrors, list):
            return False
        if not _is_strict_subsequence(head_mirrors, base_mirrors):
            return False
        repaired = True

    return repaired


def _metadata_diff_is_strictly_repair(
    rel: str,
    base_meta: dict,
    head_meta: dict,
    *,
    base_dm02: list[str],
    base_dm12: list[str],
) -> bool:
    """Verify only archival key-renames and/or whitelisted bilingual_counterpart repairs changed."""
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

    bc_changed = (
        ("bilingual_counterpart" in base_meta) != ("bilingual_counterpart" in head_meta)
        or base_meta.get("bilingual_counterpart") != head_meta.get("bilingual_counterpart")
    )
    if bc_changed:
        if not _bilingual_counterpart_is_repair_only(
            rel, base_meta, head_meta, base_dm02=base_dm02, base_dm12=base_dm12
        ):
            return False

    return archival_changed or bc_changed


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

    base_docs = _collect_counterpart_docs(
        root, merge_base, rel, base_meta, git_fn, check_document_fn, schema_root
    )
    head_docs = _collect_counterpart_docs(
        root, "HEAD", rel, head_meta, git_fn, check_document_fn, schema_root
    )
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
        rel, base_meta, head_meta, base_dm02=base_dm02, base_dm12=base_dm12
    )
