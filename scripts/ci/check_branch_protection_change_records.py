#!/usr/bin/env python3
"""Append-only branch protection change records checker (AID-2026-2857 / Issue #1946).

Enforces governance invariants over
``14-ai-development/governance-register/protection-change-records/records/PCR-*.yaml``:

1. Schema validity and ``record_id`` uniqueness (must match filename stem).
2. Honest attribution: ``unattributable`` / ``retrospective_unattributed`` records
   MUST set ``actor: null`` and ``changed_at: null``; ``attributable`` records
   MUST provide non-empty ``actor`` and a valid ISO-8601 UTC ``changed_at``.
3. Completeness contract: ``completeness: partial`` records MUST NOT carry a
   ``fingerprint`` object; ``completeness: complete`` records MUST carry a
   ``fingerprint`` object whose ``contexts`` length matches
   ``baseline_contexts_after``.
4. Append-only immutability: records existing on ``--base-ref`` MUST NOT be
   modified or deleted.
5. Work-item backing: newly added records MUST reference an existing
   ``14-ai-development/work-items/<work_item_id>/manifest.yaml``.
6. Baseline coupling: if ``scripts/ci/baselines/protection-fingerprint.json``
   changed relative to ``--base-ref``, at least one newly added attributable
   complete record MUST describe the updated baseline (matching context count
   and context list).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RECORDS_DIR = (
    "14-ai-development/governance-register/protection-change-records/records"
)
DEFAULT_BASELINE_REL = "scripts/ci/baselines/protection-fingerprint.json"
DEFAULT_WORK_ITEMS_REL = "14-ai-development/work-items"

RECORD_ID_RE = re.compile(r"^PCR-[0-9]{4}-[0-9]{3,}$")
WORK_ITEM_ID_RE = re.compile(r"^AID-[0-9]{4}-[0-9]+$")
SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")

VALID_CHANGE_TYPES = frozenset(
    {
        "planned_authorized",
        "emergency_remediation",
        "retrospective_unattributed",
    }
)
ATTRIBUTABLE_CHANGE_TYPES = frozenset(
    {
        "planned_authorized",
        "emergency_remediation",
    }
)
VALID_ATTRIBUTIONS = frozenset({"attributable", "unattributable"})
VALID_COMPLETENESS = frozenset({"complete", "partial"})
PLACEHOLDER_ACTORS = frozenset(
    {
        "unknown",
        "tbd",
        "n/a",
        "na",
        "none",
        "null",
        "unattributed",
        "anonymous",
        "todo",
        "-",
        "?",
    }
)
ALLOWED_RECORD_KEYS = frozenset(
    {
        "record_id",
        "change_type",
        "attribution",
        "completeness",
        "actor",
        "changed_at",
        "work_item_id",
        "related_issue",
        "reconciliation_pr",
        "observed_window",
        "summary",
        "baseline_contexts_before",
        "baseline_contexts_after",
        "contexts_added",
        "contexts_removed",
        "fingerprint",
        "notes",
    }
)
ALLOWED_FINGERPRINT_KEYS = frozenset({"contexts", "sha256"})
MAX_FUTURE_CLOCK_SKEW = timedelta(minutes=5)


class CheckerRuntimeError(Exception):
    """Raised when git or filesystem state cannot be evaluated (exit 2)."""


def _git(repo_root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo_root), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _validate_base_ref(base_ref: str) -> str:
    ref = base_ref.strip()
    if not ref or ref.startswith("-"):
        raise CheckerRuntimeError(
            f"INVALID_BASE_REF: base ref must be non-empty and must not start with '-': {base_ref!r}"
        )
    return ref


def _git_ref_exists(repo_root: Path, ref: str) -> bool:
    ref = _validate_base_ref(ref)
    proc = _git(
        repo_root, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{ref}^{{commit}}"
    )
    return proc.returncode == 0


def _git_show_bytes(repo_root: Path, ref: str, rel_path: str) -> bytes | None:
    ref = _validate_base_ref(ref)
    proc = subprocess.run(
        ["git", "-C", str(repo_root), "show", "--end-of-options", f"{ref}:{rel_path}"],
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        return None
    return proc.stdout


def _git_list_tree_files(repo_root: Path, ref: str, rel_dir: str) -> list[str]:
    ref = _validate_base_ref(ref)
    normalized_dir = rel_dir.strip("/")
    tree_arg = f"{normalized_dir}/" if normalized_dir else ""
    proc = _git(
        repo_root,
        "ls-tree",
        "--name-only",
        "--end-of-options",
        ref,
        "--",
        tree_arg,
    )
    if proc.returncode != 0:
        return []
    results: list[str] = []
    for line in proc.stdout.splitlines():
        entry = line.strip()
        if not entry:
            continue
        parent = Path(entry).parent.as_posix()
        if parent == normalized_dir:
            results.append(entry)
    return results


def _resolve_repo_path(repo_root: Path, raw_path: str, label: str) -> tuple[Path, str]:
    """Resolve a path inside ``repo_root``, rejecting escapes and symlinks."""
    root = repo_root.resolve()
    raw = Path(raw_path)
    candidate = raw if raw.is_absolute() else (root / raw)

    if candidate.is_symlink():
        raise CheckerRuntimeError(
            f"PATH_ERROR: {label} must not be a symlink: {raw_path}"
        )
    for ancestor in candidate.parents:
        if ancestor == root:
            break
        if ancestor.is_symlink():
            raise CheckerRuntimeError(
                f"PATH_ERROR: {label} must not traverse a symlink: {raw_path}"
            )

    resolved = candidate.resolve(strict=False)
    if not resolved.is_relative_to(root):
        raise CheckerRuntimeError(
            f"PATH_ERROR: {label} escapes repository root: {raw_path}"
        )
    rel_posix = resolved.relative_to(root).as_posix()
    return resolved, rel_posix


def _is_valid_iso_utc(value: Any, *, now: datetime | None = None) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    raw = value.strip()
    if "T" not in raw and "t" not in raw:
        return False
    if raw.endswith(("Z", "z")):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return False
    if dt.tzinfo is None or dt.utcoffset() != timedelta(0):
        return False
    current = now if now is not None else datetime.now(timezone.utc)
    if dt > current + MAX_FUTURE_CLOCK_SKEW:
        return False
    return True


def _is_non_negative_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def validate_record_data(
    data: Any,
    rel_path: str,
    expected_stem: str,
    *,
    now: datetime | None = None,
) -> list[str]:
    """Validate a single parsed PCR record dict and return error strings."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return [f"SCHEMA_ERROR: {rel_path}: root must be a YAML mapping"]

    unknown_keys = sorted(set(data) - ALLOWED_RECORD_KEYS)
    if unknown_keys:
        errors.append(
            f"SCHEMA_ERROR: {rel_path}: unexpected top-level field(s): {unknown_keys}"
        )

    record_id = data.get("record_id")
    if not isinstance(record_id, str) or not RECORD_ID_RE.match(record_id):
        errors.append(
            f"SCHEMA_ERROR: {rel_path}: invalid or missing record_id ({record_id!r})"
        )
    elif record_id != expected_stem:
        errors.append(
            f"SCHEMA_ERROR: {rel_path}: record_id {record_id!r} must match filename stem {expected_stem!r}"
        )

    change_type = data.get("change_type")
    if change_type not in VALID_CHANGE_TYPES:
        errors.append(
            f"SCHEMA_ERROR: {rel_path}: change_type must be one of {sorted(VALID_CHANGE_TYPES)}"
        )

    attribution = data.get("attribution")
    if attribution not in VALID_ATTRIBUTIONS:
        errors.append(
            f"SCHEMA_ERROR: {rel_path}: attribution must be one of {sorted(VALID_ATTRIBUTIONS)}"
        )

    completeness = data.get("completeness")
    if completeness not in VALID_COMPLETENESS:
        errors.append(
            f"SCHEMA_ERROR: {rel_path}: completeness must be one of {sorted(VALID_COMPLETENESS)}"
        )

    work_item_id = data.get("work_item_id")
    if not isinstance(work_item_id, str) or not WORK_ITEM_ID_RE.match(work_item_id):
        errors.append(
            f"SCHEMA_ERROR: {rel_path}: invalid or missing work_item_id ({work_item_id!r})"
        )

    summary = data.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        errors.append(f"SCHEMA_ERROR: {rel_path}: summary must be a non-empty string")

    actor = data.get("actor")
    changed_at = data.get("changed_at")

    if change_type == "retrospective_unattributed" and attribution != "unattributable":
        errors.append(
            f"ATTRIBUTION_ERROR: {rel_path}: retrospective_unattributed records must set attribution: unattributable"
        )
    if change_type in ATTRIBUTABLE_CHANGE_TYPES and attribution != "attributable":
        errors.append(
            f"ATTRIBUTION_ERROR: {rel_path}: {change_type} records must set attribution: attributable"
        )

    if attribution == "unattributable" and change_type == "retrospective_unattributed":
        if actor is not None:
            errors.append(
                f"ATTRIBUTION_ERROR: {rel_path}: unattributable record must set actor: null"
            )
        if changed_at is not None:
            errors.append(
                f"ATTRIBUTION_ERROR: {rel_path}: unattributable record must set changed_at: null"
            )
    elif attribution == "attributable" or change_type in ATTRIBUTABLE_CHANGE_TYPES:
        if not isinstance(actor, str) or not actor.strip():
            errors.append(
                f"ATTRIBUTION_ERROR: {rel_path}: attributable record requires a non-empty actor"
            )
        elif actor.strip().lower() in PLACEHOLDER_ACTORS:
            errors.append(
                f"ATTRIBUTION_ERROR: {rel_path}: attributable record actor {actor!r} must not be a placeholder"
            )
        if not _is_valid_iso_utc(changed_at, now=now):
            errors.append(
                f"ATTRIBUTION_ERROR: {rel_path}: attributable record requires a valid non-future ISO-8601 UTC changed_at"
            )

    before_count = data.get("baseline_contexts_before")
    after_count = data.get("baseline_contexts_after")
    if before_count is not None and not _is_non_negative_int(before_count):
        errors.append(
            f"SCHEMA_ERROR: {rel_path}: baseline_contexts_before must be a non-negative integer or null"
        )
    if after_count is not None and not _is_non_negative_int(after_count):
        errors.append(
            f"SCHEMA_ERROR: {rel_path}: baseline_contexts_after must be a non-negative integer or null"
        )

    has_fingerprint = "fingerprint" in data and data["fingerprint"] is not None
    if completeness == "partial":
        if has_fingerprint:
            errors.append(
                f"COMPLETENESS_ERROR: {rel_path}: partial record must not carry a fingerprint"
            )
    elif completeness == "complete":
        if before_count is None:
            errors.append(
                f"COMPLETENESS_ERROR: {rel_path}: complete record requires non-null baseline_contexts_before"
            )
        if not has_fingerprint or not isinstance(data["fingerprint"], dict):
            errors.append(
                f"COMPLETENESS_ERROR: {rel_path}: complete record must carry a fingerprint mapping"
            )
        else:
            fp_obj = data["fingerprint"]
            unknown_fp_keys = sorted(set(fp_obj) - ALLOWED_FINGERPRINT_KEYS)
            if unknown_fp_keys:
                errors.append(
                    f"SCHEMA_ERROR: {rel_path}: unexpected fingerprint field(s): {unknown_fp_keys}"
                )
            fp_contexts = fp_obj.get("contexts")
            if not isinstance(fp_contexts, list) or not all(
                isinstance(c, str) and c.strip() for c in fp_contexts
            ):
                errors.append(
                    f"COMPLETENESS_ERROR: {rel_path}: complete record fingerprint.contexts must be a list of non-empty strings"
                )
            elif after_count is None or len(fp_contexts) != after_count:
                errors.append(
                    f"COMPLETENESS_ERROR: {rel_path}: complete record baseline_contexts_after ({after_count!r}) must match len(fingerprint.contexts) ({len(fp_contexts)})"
                )
            fp_sha256 = fp_obj.get("sha256")
            if not isinstance(fp_sha256, str) or not SHA256_HEX_RE.match(fp_sha256):
                errors.append(
                    f"COMPLETENESS_ERROR: {rel_path}: complete record fingerprint.sha256 must be a 64-character lowercase hex digest"
                )

    return errors


def _canonical_json_bytes(raw: bytes, label: str) -> tuple[str, dict[str, Any]]:
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CheckerRuntimeError(f"Invalid JSON in {label}: {exc}") from exc
    if not isinstance(parsed, dict):
        raise CheckerRuntimeError(f"Expected JSON object in {label}")
    return (
        json.dumps(parsed, sort_keys=True, separators=(",", ":"), ensure_ascii=False),
        parsed,
    )


def compute_baseline_sha256(raw: bytes, label: str = "baseline") -> str:
    """Compute canonical JSON SHA-256 hex digest for a baseline document."""
    canon, _ = _canonical_json_bytes(raw, label)
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def check_repository(
    repo_root: Path,
    base_ref: str | None = None,
    records_rel_dir: str = DEFAULT_RECORDS_DIR,
    baseline_rel_path: str = DEFAULT_BASELINE_REL,
    work_items_rel_dir: str = DEFAULT_WORK_ITEMS_REL,
) -> list[str]:
    """Run all protection change record checks and return a list of violations."""
    violations: list[str] = []
    root = repo_root.resolve()
    records_dir, records_rel_posix = _resolve_repo_path(
        root, records_rel_dir, "--records-dir"
    )
    baseline_file, baseline_rel_posix = _resolve_repo_path(
        root, baseline_rel_path, "--baseline"
    )
    if not records_dir.is_dir():
        return [f"MISSING_RECORDS_DIR: {records_rel_posix} does not exist"]

    current_files = sorted(records_dir.glob("PCR-*.yaml"))
    if not current_files:
        violations.append(
            f"EMPTY_RECORDS_DIR: no PCR-*.yaml files found in {records_rel_posix}"
        )

    base_record_bytes: dict[str, bytes] = {}
    if base_ref is not None:
        base_ref = _validate_base_ref(base_ref)
        if not _git_ref_exists(root, base_ref):
            raise CheckerRuntimeError(f"Git base ref not found: {base_ref}")
        for rel_file in _git_list_tree_files(root, base_ref, records_rel_posix):
            if Path(rel_file).name.startswith("PCR-") and rel_file.endswith(".yaml"):
                content = _git_show_bytes(root, base_ref, rel_file)
                if content is not None:
                    base_record_bytes[rel_file] = content

    seen_ids: dict[str, str] = {}
    parsed_records: dict[str, dict[str, Any]] = {}
    new_records: dict[str, dict[str, Any]] = {}

    for path in current_files:
        if path.is_symlink():
            raise CheckerRuntimeError(
                f"PATH_ERROR: record file must not be a symlink: {path.name}"
            )
        resolved_path = path.resolve(strict=False)
        if not resolved_path.is_relative_to(root):
            raise CheckerRuntimeError(
                f"PATH_ERROR: record file escapes repository root: {path}"
            )
        rel_path = resolved_path.relative_to(root).as_posix()
        raw_bytes = path.read_bytes()

        if rel_path in base_record_bytes and raw_bytes != base_record_bytes[rel_path]:
            violations.append(
                f"APPEND_ONLY_VIOLATION: {rel_path} was modified relative to {base_ref}; existing records are immutable"
            )

        try:
            data = yaml.safe_load(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, yaml.YAMLError) as exc:
            violations.append(f"YAML_ERROR: {rel_path}: {exc}")
            continue

        record_errors = validate_record_data(data, rel_path, path.stem)
        violations.extend(record_errors)
        if not isinstance(data, dict):
            continue

        record_id = data.get("record_id")
        if isinstance(record_id, str):
            if record_id in seen_ids:
                violations.append(
                    f"DUPLICATE_RECORD_ID: {record_id} appears in both {seen_ids[record_id]} and {rel_path}"
                )
            else:
                seen_ids[record_id] = rel_path

        parsed_records[rel_path] = data
        is_new = base_ref is None or rel_path not in base_record_bytes
        if is_new:
            if not record_errors:
                new_records[rel_path] = data
            work_item_id = data.get("work_item_id")
            if isinstance(work_item_id, str) and WORK_ITEM_ID_RE.match(work_item_id):
                manifest_path = (
                    root / work_items_rel_dir / work_item_id / "manifest.yaml"
                )
                if not manifest_path.is_file():
                    violations.append(
                        f"WORK_ITEM_MISSING: {rel_path} references {work_item_id}, "
                        f"but {work_items_rel_dir}/{work_item_id}/manifest.yaml does not exist"
                    )

    if base_ref is not None:
        current_rel_set = {
            p.resolve(strict=False).relative_to(root).as_posix() for p in current_files
        }
        for base_rel in sorted(base_record_bytes):
            if base_rel not in current_rel_set:
                violations.append(
                    f"APPEND_ONLY_VIOLATION: {base_rel} existed on {base_ref} and was deleted"
                )

        base_baseline_raw = _git_show_bytes(root, base_ref, baseline_rel_posix)
        if base_baseline_raw is not None:
            if not baseline_file.is_file():
                violations.append(
                    f"BASELINE_DELETED: {baseline_rel_posix} existed on {base_ref} "
                    f"and was deleted in the current workspace"
                )
            else:
                head_canon, head_doc = _canonical_json_bytes(
                    baseline_file.read_bytes(), baseline_rel_posix
                )
                base_canon, base_doc = _canonical_json_bytes(
                    base_baseline_raw, f"{base_ref}:{baseline_rel_posix}"
                )
                if head_canon != base_canon:
                    base_fp = base_doc.get("fingerprint", {})
                    base_contexts = (
                        base_fp.get("contexts", []) if isinstance(base_fp, dict) else []
                    )
                    base_count = (
                        len(base_contexts) if isinstance(base_contexts, list) else -1
                    )
                    head_fp = head_doc.get("fingerprint", {})
                    head_contexts = (
                        head_fp.get("contexts", []) if isinstance(head_fp, dict) else []
                    )
                    head_count = (
                        len(head_contexts) if isinstance(head_contexts, list) else -1
                    )
                    head_sorted = (
                        sorted(head_contexts) if isinstance(head_contexts, list) else []
                    )
                    head_sha256 = hashlib.sha256(head_canon.encode("utf-8")).hexdigest()

                    matched = False
                    for rec in new_records.values():
                        if (
                            rec.get("change_type") in ATTRIBUTABLE_CHANGE_TYPES
                            and rec.get("attribution") == "attributable"
                            and rec.get("completeness") == "complete"
                            and rec.get("baseline_contexts_before") == base_count
                            and rec.get("baseline_contexts_after") == head_count
                        ):
                            rec_fp = rec.get("fingerprint", {})
                            if not isinstance(rec_fp, dict):
                                continue
                            rec_contexts = rec_fp.get("contexts", [])
                            rec_sha256 = rec_fp.get("sha256")
                            if (
                                isinstance(rec_contexts, list)
                                and sorted(rec_contexts) == head_sorted
                                and rec_sha256 == head_sha256
                            ):
                                matched = True
                                break

                    if not matched:
                        violations.append(
                            f"BASELINE_EDIT: {baseline_rel_posix} changed versus {base_ref}, "
                            f"but no new attributable complete record matches before={base_count}, "
                            f"after={head_count}, contexts, and canonical sha256={head_sha256}. "
                            f"Editing the JSON alone is not an approval."
                        )

    return violations


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate append-only branch protection change records."
    )
    parser.add_argument(
        "--repo-root",
        default=str(REPO_ROOT),
        help="Repository root directory (default: derived from script path)",
    )
    parser.add_argument(
        "--base-ref",
        default=None,
        help="Git base ref for append-only and baseline-coupling verification",
    )
    parser.add_argument(
        "--records-dir",
        default=DEFAULT_RECORDS_DIR,
        help=f"Relative path to PCR records directory (default: {DEFAULT_RECORDS_DIR})",
    )
    parser.add_argument(
        "--baseline",
        default=DEFAULT_BASELINE_REL,
        help=f"Relative path to protection-fingerprint.json (default: {DEFAULT_BASELINE_REL})",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        violations = check_repository(
            repo_root=Path(args.repo_root).resolve(),
            base_ref=args.base_ref,
            records_rel_dir=args.records_dir,
            baseline_rel_path=args.baseline,
        )
    except CheckerRuntimeError as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"INCOMPLETE: unexpected checker error: {exc}", file=sys.stderr)
        return 2

    if violations:
        for item in violations:
            print(item)
        print(f"PROTECTION CHANGE RECORDS: FAIL ({len(violations)} violation(s))")
        return 1

    print("PROTECTION CHANGE RECORDS: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
