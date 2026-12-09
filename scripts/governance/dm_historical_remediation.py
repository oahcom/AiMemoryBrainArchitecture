"""Narrow, fail-closed historical-archive remediation predicates for DM-14.

The document-management checker owns parsing and Git-output policy. Its facade
passes those services explicitly; lazy resolution keeps this module directly
callable by legacy scripts and tests without introducing an import cycle.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path


def _load_checker():
    checker = sys.modules.get("check_document_management")
    if checker is not None:
        return checker
    try:
        import check_document_management as checker
    except ImportError:
        from scripts import check_document_management as checker
    return checker


_MACHINE_APPROVERS = frozenset({
    "architecture governance",
    "user-principal-delegated",
    "user-authorized operator (delegated by account owner)",
})
_MISSING = object()

_DECISION_STATUS_BASE_RE = re.compile(r"^(?P<indent>[ \t]*)decision_status: Approved\Z")
_DECISION_STATUS_HEAD_RE = re.compile(r"^(?P<indent>[ \t]*)decision_status: (?:Under-Review|Draft)\Z")


def _is_machine_approval_retirement(
    root: Path, merge_base: str, rel: str, *, checker=None
) -> bool:
    """Allow retiring a machine-stamped Approved status on an already-classified
    historical-archive document when every other line in the file is identical."""
    checker = checker or _load_checker()
    base_text = checker.git(root, "show", f"{merge_base}:{rel}", raw=True)
    head_text = checker.git(root, "show", f"HEAD:{rel}", raw=True)
    if base_text is None or head_text is None:
        return False
    schema_root = root if (root / checker.SCHEMA_FILE).is_file() else None
    base_errors, base_meta = checker.check_document(root / rel, base_text, schema_root)
    head_errors, head_meta = checker.check_document(root / rel, head_text, schema_root)
    if base_meta is None or head_meta is None or base_errors or head_errors:
        return False
    base_app = base_meta.get("lifecycle", {}).get("approval", {})
    head_app = head_meta.get("lifecycle", {}).get("approval", {})
    if (
        base_app.get("decision_status") != "Approved"
        or str(base_app.get("approver") or "").strip().lower() not in _MACHINE_APPROVERS
        or head_app.get("decision_status") not in ("Under-Review", "Draft")
    ):
        return False
    base_lines = checker._lf(base_text).split("\n")
    head_lines = checker._lf(head_text).split("\n")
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


def _is_metadata_defect_remediation(
    root: Path, merge_base: str, rel: str, *, checker=None
) -> bool:
    """Allow metadata-only remediation of pre-existing DM-02/DM-12 frontmatter
    defects (legacy lifecycle.archival key renames or defective
    bilingual_counterpart pointers) on a historical-archive document when the
    document body is strictly byte-identical and no other metadata field
    changes."""
    checker = checker or _load_checker()
    base_text = checker.git(root, "show", f"{merge_base}:{rel}", raw=True)
    head_text = checker.git(root, "show", f"HEAD:{rel}", raw=True)
    if base_text is None or head_text is None:
        return False
    def _raw_body_bytes(ref: str) -> bytes | None:
        proc = subprocess.run(
            ["git", "-C", str(root), "show", f"{ref}:{rel}"],
            capture_output=True,
        )
        if proc.returncode != 0:
            return None
        raw = proc.stdout
        if not raw.startswith(b"---"):
            return None
        lines = raw.splitlines(keepends=True)
        for idx in range(1, len(lines)):
            if lines[idx].rstrip(b"\r\n") in (b"---", b"..."):
                return b"".join(lines[idx + 1 :])
        return None

    base_body = _raw_body_bytes(merge_base)
    head_body = _raw_body_bytes("HEAD")
    if base_body is None or head_body is None or base_body != head_body:
        return False
    schema_root = root if (root / checker.SCHEMA_FILE).is_file() else None
    base_errors, base_meta = checker.check_document(root / rel, base_text, schema_root)
    head_errors, head_meta = checker.check_document(root / rel, head_text, schema_root)
    if base_meta is None or head_meta is None or head_errors:
        return False
    if any(not e.startswith(("DM-02", "DM-12")) for e in base_errors):
        return False
    base_bc = base_meta.get("bilingual_counterpart")
    is_mirror = rel.startswith(("docs/en/", "docs/zh-CN/"))
    base_source = (
        base_bc.get("source", _MISSING) if isinstance(base_bc, dict) else _MISSING
    )
    has_base_dm12_defect = (
        isinstance(base_bc, dict)
        and (
            any(
                (base_bc.get(lang) == rel)
                or (
                    isinstance(base_bc.get(lang), str)
                    and not base_bc[lang].startswith(prefix)
                )
                for lang, prefix in (("en", "docs/en/"), ("zh-CN", "docs/zh-CN/"))
            )
            or (
                not is_mirror
                and base_source is not None
                and base_source is not _MISSING
                and any(e.startswith("DM-12") for e in base_errors)
            )
        )
    )
    has_base_dm02_archival_defect = any(
        e.startswith("DM-02") and "archival" in e for e in base_errors
    )
    if not has_base_dm02_archival_defect and not has_base_dm12_defect:
        return False

    def _canonicalize_archival(archival: object) -> object:
        if not isinstance(archival, dict):
            return archival
        key_map = {
            "archived_reason": "archival_reason",
            "archived_reference": "archival_reference",
        }
        normalized: dict = {}
        for k, v in archival.items():
            nk = key_map.get(k, k)
            if nk in normalized:
                return archival
            normalized[nk] = v
        return normalized

    def _bilingual_counterpart_remediation_valid(
        b_bc: object, h_bc: object
    ) -> bool:
        if not isinstance(b_bc, dict) or not isinstance(h_bc, dict):
            return False
        allowed_keys = {
            "source",
            "en",
            "zh-CN",
            "additional_mirrors",
            "source_absence_reason",
        }
        if not set(h_bc.keys()).issubset(allowed_keys):
            return False
        extra_base_keys = set(b_bc.keys()) - allowed_keys
        if extra_base_keys - {"mirrors"}:
            return False
        if "mirrors" in b_bc and (
            not isinstance(b_bc["mirrors"], list) or b_bc["mirrors"] != []
        ):
            return False
        # Unaffected auxiliary keys must remain strictly identical.
        for aux_key in ("additional_mirrors", "source_absence_reason"):
            if b_bc.get(aux_key, _MISSING) != h_bc.get(aux_key, _MISSING):
                return False
        # source may change only when a non-mirror root file carried a defective
        # non-null source (DM-12 forbids source outside docs/en/ or docs/zh-CN/),
        # transitioning to None. Mirror files must preserve source unchanged.
        b_src = b_bc.get("source", _MISSING)
        h_src = h_bc.get("source", _MISSING)
        if not is_mirror and b_src is not None and b_src is not _MISSING:
            if h_src is not None:
                return False
        elif b_src != h_src:
            return False
        # Each mirror key may change only if base held a DM-12 defect on that exact key.
        for lang, prefix in (("en", "docs/en/"), ("zh-CN", "docs/zh-CN/")):
            b_val = b_bc.get(lang, _MISSING)
            h_val = h_bc.get(lang, _MISSING)
            key_defective = (b_val == rel) or (
                isinstance(b_val, str) and not b_val.startswith(prefix)
            )
            if not key_defective:
                if b_val != h_val:
                    return False
            else:
                if h_val is not None and not (
                    isinstance(h_val, str) and h_val.startswith(prefix)
                ):
                    return False
        return True

    if has_base_dm12_defect:
        if not _bilingual_counterpart_remediation_valid(
            base_meta.get("bilingual_counterpart"),
            head_meta.get("bilingual_counterpart"),
        ):
            return False

    def _normalize_remediable(meta: dict) -> dict:
        out = dict(meta)
        if has_base_dm12_defect:
            out.pop("bilingual_counterpart", None)
        if has_base_dm02_archival_defect and isinstance(out.get("lifecycle"), dict):
            lc = dict(out["lifecycle"])
            if "archival" in lc:
                lc["archival"] = _canonicalize_archival(lc["archival"])
            out["lifecycle"] = lc
        return out

    return _normalize_remediable(base_meta) == _normalize_remediable(head_meta)
