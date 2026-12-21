"""Strict 4-invariant narrow whitelist for DM-14 front-matter metadata repair.

Allows modifying an existing ``historical-archive`` file's YAML front-matter
only to repair pre-existing ``DM-02``/``DM-12`` errors or unauthorized
``steward`` values (``STEWARD_UNAUTHORIZED``) when: (1) both base and HEAD
carry closed front-matter with byte-identical body and pre-metadata prefix;
(2) only ``lifecycle.archival`` mistyped keys (preserving values and
``archived_date``), explicitly whitelisted ``bilingual_counterpart`` repairs
mapped 1-to-1 to base errors, and/or converging a non-canonical ``steward``
value to an allowed canonical steward change (with strict single-line,
no-comment, same-indent front-matter diff verification when only ``steward``
is repaired); (3) base has >= 1 eligible pre-existing error (no other doc
errors, evaluated strictly from ``merge_base``) and HEAD has 0 errors
(evaluated strictly from ``HEAD``); (4) invoked strictly for Git status ``M``
without relaxing any other rule.
"""

from __future__ import annotations

import os
import re
import tempfile
from collections import deque
from pathlib import Path, PurePosixPath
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

_STEWARD_LINE_RE = re.compile(r"^(?P<indent>[ \t]*)steward:[ \t]*(?P<value>.+?)\Z")


def _load_steward_policy() -> tuple[frozenset[str], Callable[[str], int]] | None:
    """Load canonical steward allowlist and key counter from the owner-governance gate."""
    try:
        from ci.check_owner_governance_traceability import ALLOWED_STEWARDS, steward_count
    except ImportError:
        try:
            from scripts.ci.check_owner_governance_traceability import (
                ALLOWED_STEWARDS,
                steward_count,
            )
        except ImportError:
            return None
    if not ALLOWED_STEWARDS:
        return None
    return frozenset(ALLOWED_STEWARDS), steward_count


def _has_unauthorized_steward(
    text: str,
    meta: dict,
    allowed_stewards: frozenset[str],
    steward_count_fn: Callable[[str], int],
) -> bool:
    """Return True iff ``meta`` has a single non-canonical ``steward`` string."""
    if "steward" not in meta or not isinstance(meta["steward"], str):
        return False
    if steward_count_fn(text) != 1:
        return False
    return meta["steward"].strip() not in allowed_stewards


def _unquote_exact_steward_scalar(raw_value: str) -> str | None:
    """Return exact scalar text for a canonical steward line without inline comments."""
    stripped = raw_value.strip()
    if not stripped or " #" in stripped:
        return None
    if len(stripped) >= 2 and stripped[0] == stripped[-1] and stripped[0] in ("'", '"'):
        return stripped[1:-1]
    return stripped


_IMMUTABLE_PROMPT_NAME_RE = re.compile(r"^prompt-v\d+\.md$")


def _is_immutable_prompt_snapshot(rel: str) -> bool:
    """Return True for immutable executed prompt snapshots under work-items/."""
    norm = rel.replace("\\", "/")
    return norm.startswith("14-ai-development/work-items/") and bool(
        _IMMUTABLE_PROMPT_NAME_RE.fullmatch(PurePosixPath(norm).name)
    )


def _steward_line_strictly_matches(
    base_fm: str, head_fm: str, expected_head_steward: str
) -> bool:
    """Verify the single ``steward:`` line kept exact indent/EOL and has no inline comments."""
    base_hits = [
        (line, m)
        for line in base_fm.split("\n")
        if (m := _STEWARD_LINE_RE.fullmatch(line[:-1] if line.endswith("\r") else line)) is not None
    ]
    head_hits = [
        (line, m)
        for line in head_fm.split("\n")
        if (m := _STEWARD_LINE_RE.fullmatch(line[:-1] if line.endswith("\r") else line)) is not None
    ]
    if len(base_hits) != 1 or len(head_hits) != 1:
        return False
    (base_line, base_match), (head_line, head_match) = base_hits[0], head_hits[0]
    if base_line.endswith("\r") != head_line.endswith("\r"):
        return False
    if base_match.group("indent") != head_match.group("indent"):
        return False
    head_scalar = _unquote_exact_steward_scalar(head_match.group("value"))
    return head_scalar == expected_head_steward


def _steward_line_only_frontmatter_diff(
    base_fm: str, head_fm: str, expected_head_steward: str
) -> bool:
    """Verify front-matter changed on exactly one ``steward:`` line with preserved formatting."""
    base_lines = base_fm.split("\n")
    head_lines = head_fm.split("\n")
    if len(base_lines) != len(head_lines):
        return False
    diffs = [(b, h) for b, h in zip(base_lines, head_lines) if b != h]
    if len(diffs) != 1:
        return False
    base_line, head_line = diffs[0]
    base_has_cr, head_has_cr = base_line.endswith("\r"), head_line.endswith("\r")
    if base_has_cr != head_has_cr:
        return False
    if base_has_cr:
        base_line, head_line = base_line[:-1], head_line[:-1]
    base_match = _STEWARD_LINE_RE.fullmatch(base_line)
    head_match = _STEWARD_LINE_RE.fullmatch(head_line)
    if base_match is None or head_match is None:
        return False
    if base_match.group("indent") != head_match.group("indent"):
        return False
    head_scalar = _unquote_exact_steward_scalar(head_match.group("value"))
    return head_scalar == expected_head_steward


def _steward_is_repair_only(
    base_text: str,
    head_text: str,
    base_meta: dict,
    head_meta: dict,
    *,
    allowed_stewards: frozenset[str],
    steward_count_fn: Callable[[str], int],
) -> bool:
    """Allow only converging a single unauthorized ``steward`` value to a canonical value."""
    if not _has_unauthorized_steward(base_text, base_meta, allowed_stewards, steward_count_fn):
        return False
    if "steward" not in head_meta or not isinstance(head_meta["steward"], str):
        return False
    if steward_count_fn(head_text) != 1:
        return False
    head_steward = head_meta["steward"]
    return head_steward == head_steward.strip() and head_steward in allowed_stewards


def split_closed_frontmatter(text: str) -> tuple[str, str, str, str] | None:
    """Return ``(open_delim, frontmatter_body, close_delim, raw_body)`` or None.

    Preserves exact raw opening and closing delimiter lines (including exact
    delimiter characters, trailing whitespace, and line endings) as well as
    exact line endings and blank lines in ``raw_body`` so callers can verify
    strict byte-for-byte immutability.
    """
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return None
    for idx in range(1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            return (
                lines[0],
                "".join(lines[1:idx]),
                lines[idx],
                "".join(lines[idx + 1 :]),
            )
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


def _bilingual_targets(meta: dict) -> list[str]:
    bc = meta.get("bilingual_counterpart")
    if not isinstance(bc, dict):
        return []
    targets = [
        bc[k] for k in ("source", "en", "zh-CN")
        if isinstance(bc.get(k), str) and bc[k] and bc[k] != "NO_AUTHORITATIVE_SOURCE"
    ]
    if isinstance(bc.get("mirrors"), list):
        targets.extend(v for v in bc["mirrors"] if isinstance(v, str) and v)
    return targets


def _load_doc_at_rev(root: Path, rev: str, rel: str, git_fn: Callable, check_doc: Callable, schema_root: Path | None) -> dict | None:
    if not rel or rel.startswith("/") or ".." in Path(rel).parts:
        return None
    if _git_tree_mode(root, rev, rel, git_fn) != "100644":
        return None
    text = git_fn(root, "show", f"{rev}:{rel}", raw=True)
    if text is None:
        return None
    _, meta = check_doc(root / rel, text, schema_root)
    return meta if isinstance(meta, dict) else None


def _collect_counterpart_docs(
    root: Path, rev: str, rel: str, meta: dict, git_fn: Callable, check_document_fn: Callable, schema_root: Path | None,
) -> dict[str, dict]:
    """Build outgoing + reverse-referencing counterpart closure strictly from Git rev."""
    docs: dict[str, dict] = {rel: meta}
    queue: deque[str] = deque([rel])
    grep_out = git_fn(root, "grep", "-l", "-F", "--", rel, rev, "--", "*.md")
    if grep_out:
        prefix = f"{rev}:"
        for line in grep_out.splitlines():
            cand = (line[len(prefix):] if line.startswith(prefix) else line).strip()
            if not cand or cand in docs:
                continue
            cmeta = _load_doc_at_rev(root, rev, cand, git_fn, check_document_fn, schema_root)
            if cmeta is not None and rel in _bilingual_targets(cmeta):
                docs[cand] = cmeta
                queue.append(cand)
    while queue:
        cur = queue.popleft()
        for target in _bilingual_targets(docs[cur]):
            if target in docs:
                continue
            tmeta = _load_doc_at_rev(root, rev, target, git_fn, check_document_fn, schema_root)
            if tmeta is not None:
                docs[target] = tmeta
                queue.append(target)
    return docs


def _evaluate_dm12_at_rev(
    root: Path, rev: str, docs: dict[str, dict], git_fn: Callable, check_scope_and_relations_fn: Callable,
) -> list[str]:
    """Evaluate DM-12 against an isolated view of Git rev (never live worktree)."""
    all_paths: set[str] = set(docs.keys())
    for meta in docs.values():
        for t in _bilingual_targets(meta):
            if t and not t.startswith("/") and ".." not in Path(t).parts:
                all_paths.add(t)
    ancestors = {"/".join(Path(ps).parts[:i]) for ps in all_paths for i in range(1, len(Path(ps).parts))}
    with tempfile.TemporaryDirectory() as tmp:
        vroot = Path(tmp)
        sdirs: set[str] = set()
        for anc in sorted(ancestors, key=lambda s: (s.count("/"), s)):
            ap = anc.split("/")
            if any("/".join(ap[:i]) in sdirs for i in range(1, len(ap))):
                continue
            if _git_tree_mode(root, rev, anc, git_fn) == "120000":
                sdirs.add(anc)
                lp = vroot / anc
                lp.parent.mkdir(parents=True, exist_ok=True)
                os.symlink("__git_symlink__", lp)
        for ps in sorted(all_paths):
            pp = ps.split("/")
            if any("/".join(pp[:i]) in sdirs for i in range(1, len(pp))):
                continue
            mode = _git_tree_mode(root, rev, ps, git_fn)
            dest = vroot / ps
            if mode == "100644":
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(b"")
            elif mode == "120000":
                dest.parent.mkdir(parents=True, exist_ok=True)
                os.symlink("__git_symlink__", dest)
        return [e for e in check_scope_and_relations_fn(vroot, docs) if e.startswith("DM-12 ")]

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


def _removed_subsequence_entries(
    base_items: list, head_items: list
) -> list[tuple[int, object]] | None:
    """Return ``(index, value)`` pairs removed from ``base_items`` to yield ``head_items``.

    Returns ``None`` unless ``head_items`` is a strict order-preserving
    subsequence of ``base_items``. Matches greedily left-to-right so kept
    entries preserve earliest occurrences (e.g. keeping the first valid copy
    when pruning a duplicate entry).
    """
    if len(head_items) >= len(base_items):
        return None
    removed: list[tuple[int, object]] = []
    head_idx = 0
    for base_idx, item in enumerate(base_items):
        if head_idx < len(head_items) and item == head_items[head_idx]:
            head_idx += 1
        else:
            removed.append((base_idx, item))
    if head_idx != len(head_items):
        return None
    return removed


def _normalize_rel_entry(value: object) -> str | None:
    """Normalize a single leading ``./`` prefix on a string path."""
    if not isinstance(value, str) or not value:
        return None
    return value.removeprefix("./") if value.startswith("./") else value


def _mirror_entry_flagged_as_invalid(
    rel: str,
    idx: int,
    entry: object,
    *,
    base_bc: dict,
    head_mirrors: list,
    base_dm02: list[str],
    base_dm12: list[str],
) -> bool:
    """Return True iff ``mirrors[idx]`` (``entry``) is explicitly flagged by DM-02/DM-12."""
    idx_token = f"bilingual_counterpart.mirrors[{idx}]"
    if any(idx_token in e for e in base_dm02):
        return True
    if any(e == f"DM-12 {rel}: {idx_token} points to itself" for e in base_dm12):
        return True

    target = _normalize_rel_entry(entry)
    if target is None:
        return False

    exact_errors = {
        f"DM-12 {rel}: bilingual_counterpart.mirrors entry must point under docs/en/ or docs/zh-CN/, got {target}",
        f"DM-12 {rel}: counterpart {target} is not a regular repository file",
        f"DM-12 {rel}: counterpart {target} is reached through a symlinked parent",
        f"DM-12 {rel}: counterpart {target} exists but carries no document_metadata, so parity cannot be verified",
        f"DM-12 {rel}: both a document and its mirror claim Canonical ({target})",
    }
    dup_error = f"DM-12 {rel}: counterpart {target} is declared more than once"
    rel_prefix = f"DM-12 {rel}: "
    arrow_prefixes = (f"DM-12 {rel} -> {target}: ", f"DM-12 {rel} <-> {target}: ")
    disagree_token = f" disagrees with {target} ("

    for err in base_dm12:
        if err in exact_errors:
            return True
        if err.startswith(arrow_prefixes):
            return True
        if err.startswith(rel_prefix) and disagree_token in err:
            return True
        if err == dup_error:
            remaining_targets = {
                t
                for t in (
                    _normalize_rel_entry(base_bc.get("en")),
                    _normalize_rel_entry(base_bc.get("zh-CN")),
                    *(_normalize_rel_entry(m) for m in head_mirrors),
                )
                if t is not None
            }
            if target in remaining_targets:
                return True
    return False


def _protected_lang_key_structurally_invalid(
    rel: str, key: str, rel_dm12: list[str]
) -> bool:
    """Return True iff ``bilingual_counterpart.<key>`` (en/zh-CN) has a structural DM-12 error."""
    self_err = f"DM-12 {rel}: bilingual_counterpart.{key} points to itself"
    prefix_err = f"DM-12 {rel}: bilingual_counterpart.{key} must point under "
    return any(e == self_err or e.startswith(prefix_err) for e in rel_dm12)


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
    1. Complete removal of a ``bilingual_counterpart`` block ONLY when:
       (a) base has a non-mapping ``DM-02`` error on ``bilingual_counterpart``, or
       (b) ``rel`` is outside ``docs/en/`` and ``docs/zh-CN/`` AND every key
           present in ``base_bc`` is individually proven structurally invalid
           (or empty ``mirrors``) with zero valid protected counterpart targets.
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
        if not isinstance(base_bc, dict):
            return any("bilingual_counterpart" in e for e in base_dm02)

        # Documents under language mirror roots must always declare a source;
        # deleting their entire bilingual_counterpart block is never allowed.
        if rel.startswith(("docs/en/", "docs/zh-CN/")):
            return False

        if not base_bc:
            return False

        has_proven_invalid_key = False
        for key, value in base_bc.items():
            if key not in _BILINGUAL_ALLOWED_KEYS:
                if not any(
                    f"bilingual_counterpart.{key}" in e and "unknown key" in e
                    for e in base_dm02
                ):
                    return False
                has_proven_invalid_key = True
                continue

            if key in ("en", "zh-CN"):
                if value is None:
                    continue
                if not _protected_lang_key_structurally_invalid(rel, key, rel_dm12):
                    return False
                has_proven_invalid_key = True
                continue

            if key == "source":
                if value is None:
                    continue
                # Outside docs/en/ and docs/zh-CN/, a document can never legally
                # declare bilingual_counterpart.source under DM-12 reverse closure.
                has_proven_invalid_key = True
                continue

            if key == "source_absence_reason":
                if value is None:
                    continue
                if not any("source_absence_reason" in e for e in rel_dm12):
                    return False
                has_proven_invalid_key = True
                continue

            if key == "mirrors":
                if value is None or value == []:
                    continue
                if not isinstance(value, list):
                    if not any(
                        "bilingual_counterpart.mirrors" in e
                        for e in (*base_dm02, *rel_dm12)
                    ):
                        return False
                    has_proven_invalid_key = True
                    continue
                for idx, entry in enumerate(value):
                    if not _mirror_entry_flagged_as_invalid(
                        rel,
                        idx,
                        entry,
                        base_bc=base_bc,
                        head_mirrors=[],
                        base_dm02=base_dm02,
                        base_dm12=base_dm12,
                    ):
                        return False
                has_proven_invalid_key = True

        has_structural_dm12 = any(
            token in e for e in rel_dm12 for token in _BILINGUAL_REMOVAL_ERROR_TOKENS
        )
        return has_proven_invalid_key and has_structural_dm12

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
        base_mirrors = base_bc["mirrors"]
        head_mirrors = head_bc["mirrors"]
        if not isinstance(base_mirrors, list) or not isinstance(head_mirrors, list):
            return False
        removed_entries = _removed_subsequence_entries(base_mirrors, head_mirrors)
        if not removed_entries:
            return False
        for idx, entry in removed_entries:
            if not _mirror_entry_flagged_as_invalid(
                rel,
                idx,
                entry,
                base_bc=base_bc,
                head_mirrors=head_mirrors,
                base_dm02=base_dm02,
                base_dm12=base_dm12,
            ):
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
    base_text: str,
    head_text: str,
    base_fm: str,
    head_fm: str,
    allowed_stewards: frozenset[str] | None,
    steward_count_fn: Callable[[str], int] | None,
) -> bool:
    """Verify only archival key-renames, whitelisted bilingual_counterpart, and/or steward repairs changed."""
    _repairable_top_keys = ("lifecycle", "bilingual_counterpart", "steward")
    base_top = {
        k: v for k, v in base_meta.items() if k not in _repairable_top_keys
    }
    head_top = {
        k: v for k, v in head_meta.items() if k not in _repairable_top_keys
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

    steward_changed = (
        ("steward" in base_meta) != ("steward" in head_meta)
        or base_meta.get("steward") != head_meta.get("steward")
    )
    if steward_changed:
        if _is_immutable_prompt_snapshot(rel):
            return False
        if allowed_stewards is None or steward_count_fn is None:
            return False
        if not _steward_is_repair_only(
            base_text,
            head_text,
            base_meta,
            head_meta,
            allowed_stewards=allowed_stewards,
            steward_count_fn=steward_count_fn,
        ):
            return False
        if archival_changed or bc_changed:
            if not _steward_line_strictly_matches(
                base_fm, head_fm, head_meta["steward"]
            ):
                return False
        else:
            if not _steward_line_only_frontmatter_diff(
                base_fm, head_fm, head_meta["steward"]
            ):
                return False

    return archival_changed or bc_changed or steward_changed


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
    base_open, base_fm, base_close, base_body = base_split
    head_open, head_fm, head_close, head_body = head_split
    if base_open != head_open or base_close != head_close:
        return False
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
    carry: deque[str] = deque(t for t in base_docs if t not in head_docs)
    while carry:
        bt = carry.popleft()
        if bt in head_docs:
            continue
        bt_meta = _load_doc_at_rev(root, "HEAD", bt, git_fn, check_document_fn, schema_root)
        if bt_meta is not None:
            head_docs[bt] = bt_meta
            for nxt in _bilingual_targets(bt_meta):
                if nxt not in head_docs:
                    carry.append(nxt)
    base_dm12 = _evaluate_dm12_at_rev(root, merge_base, base_docs, git_fn, check_scope_and_relations_fn)
    head_dm12 = _evaluate_dm12_at_rev(root, "HEAD", head_docs, git_fn, check_scope_and_relations_fn)
    if head_dm12:
        return False

    steward_policy = _load_steward_policy()
    allowed_stewards = steward_policy[0] if steward_policy is not None else None
    steward_count_fn = steward_policy[1] if steward_policy is not None else None
    base_steward_unauthorized = (
        allowed_stewards is not None
        and steward_count_fn is not None
        and _has_unauthorized_steward(base_text, base_meta, allowed_stewards, steward_count_fn)
    )
    if not (base_dm02 or base_dm12 or base_steward_unauthorized):
        return False

    return _metadata_diff_is_strictly_repair(
        rel,
        base_meta,
        head_meta,
        base_dm02=base_dm02,
        base_dm12=base_dm12,
        base_text=base_text,
        head_text=head_text,
        base_fm=base_fm,
        head_fm=head_fm,
        allowed_stewards=allowed_stewards,
        steward_count_fn=steward_count_fn,
    )
# aimba-supersedes-reconcile: 9743196158394f449e2545ee8b7e347fe1545ab4 (Wave 2 Batch 3)
