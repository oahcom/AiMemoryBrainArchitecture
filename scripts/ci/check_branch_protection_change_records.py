#!/usr/bin/env python3
"""Append-only branch protection change records checker (AID-2026-552 / Issue #1946).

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
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RECORDS_DIR = (
    "14-ai-development/governance-register/protection-change-records/records"
)
DEFAULT_BASELINE_REL = "scripts/ci/baselines/protection-fingerprint.json"
DEFAULT_WORK_ITEMS_REL = "14-ai-development/work-items"

RECORD_ID_RE = re.compile(r"^PCR-\d{4}-\d{3,}$")
WORK_ITEM_ID_RE = re.compile(r"^AID-\d{4}-\d+$")

VALID_CHANGE_TYPES = frozenset(
    {
        "planned_authorized",
        "emergency_remediation",
        "retrospective_unattributed",
    }
)
VALID_ATTRIBUTIONS = frozenset({"attributable", "unattributable"})
VALID_COMPLETENESS = frozenset({"complete", "partial"})


class CheckerRuntimeError(Exception):
    """Raised when git or filesystem state cannot be evaluated (exit 2)."""


def _git(repo_root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo_root), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _git_ref_exists(repo_root: Path, ref: str) -> bool:
    proc = _git(repo_root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    return proc.returncode == 0


def _git_show_bytes(repo_root: Path, ref: str, rel_path: str) -> bytes | None:
    proc = subprocess.run(
        ["git", "-C", str(repo_root), "show", f"{ref}:{rel_path}"],
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        return None
    return proc.stdout


def _git_list_tree_files(repo_root: Path, ref: str, rel_dir: str) -> list[str]:
    proc = _git(repo_root, "ls-tree", "-r", "--name-only", ref, "--", rel_dir)
    if proc.returncode != 0:
        return []
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def _is_valid_iso_utc(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return False
    return dt.tzinfo is not None


def _is_non_negative_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def validate_record_data(
    data: Any,
    rel_path: str,
    expected_stem: str,
) -> list[str]:
    """Validate a single parsed PCR record dict and return error strings."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return [f"SCHEMA_ERROR: {rel_path}: root must be a YAML mapping"]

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

    unattributed = (
        attribution == "unattributable"
        or change_type == "retrospective_unattributed"
    )
    actor = data.get("actor")
    changed_at = data.get("changed_at")

    if change_type == "retrospective_unattributed" and attribution != "unattributable":
        errors.append(
            f"ATTRIBUTION_ERROR: {rel_path}: retrospective_unattributed records must set attribution: unattributable"
        )

    if unattributed:
        if actor is not None:
            errors.append(
                f"ATTRIBUTION_ERROR: {rel_path}: unattributable record must set actor: null"
            )
        if changed_at is not None:
            errors.append(
                f"ATTRIBUTION_ERROR: {rel_path}: unattributable record must set changed_at: null"
            )
    elif attribution == "attributable":
        if not isinstance(actor, str) or not actor.strip():
            errors.append(
                f"ATTRIBUTION_ERROR: {rel_path}: attributable record requires a non-empty actor"
            )
        if not _is_valid_iso_utc(changed_at):
            errors.append(
                f"ATTRIBUTION_ERROR: {rel_path}: attributable record requires an ISO-8601 UTC changed_at"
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
        if not has_fingerprint or not isinstance(data["fingerprint"], dict):
            errors.append(
                f"COMPLETENESS_ERROR: {rel_path}: complete record must carry a fingerprint mapping"
            )
        else:
            fp_contexts = data["fingerprint"].get("contexts")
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

    return errors


def _canonical_json_bytes(raw: bytes, label: str) -> tuple[str, dict[str, Any]]:
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CheckerRuntimeError(f"Invalid JSON in {label}: {exc}") from exc
    if not isinstance(parsed, dict):
        raise CheckerRuntimeError(f"Expected JSON object in {label}")
    return json.dumps(parsed, sort_keys=True, separators=(",", ":")), parsed


def check_repository(
    repo_root: Path,
    base_ref: str | None = None,
    records_rel_dir: str = DEFAULT_RECORDS_DIR,
    baseline_rel_path: str = DEFAULT_BASELINE_REL,
    work_items_rel_dir: str = DEFAULT_WORK_ITEMS_REL,
) -> list[str]:
    """Run all protection change record checks and return a list of violations."""
    violations: list[str] = []
    records_dir = repo_root / records_rel_dir
    if not records_dir.is_dir():
        return [f"MISSING_RECORDS_DIR: {records_rel_dir} does not exist"]

    current_files = sorted(records_dir.glob("PCR-*.yaml"))
    if not current_files:
        violations.append(
            f"EMPTY_RECORDS_DIR: no PCR-*.yaml files found in {records_rel_dir}"
        )

    base_record_bytes: dict[str, bytes] = {}
    if base_ref is not None:
        if not _git_ref_exists(repo_root, base_ref):
            raise CheckerRuntimeError(f"Git base ref not found: {base_ref}")
        for rel_file in _git_list_tree_files(repo_root, base_ref, records_rel_dir):
            if Path(rel_file).name.startswith("PCR-") and rel_file.endswith(".yaml"):
                content = _git_show_bytes(repo_root, base_ref, rel_file)
                if content is not None:
                    base_record_bytes[rel_file] = content

    seen_ids: dict[str, str] = {}
    parsed_records: dict[str, dict[str, Any]] = {}
    new_records: dict[str, dict[str, Any]] = {}

    for path in current_files:
        rel_path = path.relative_to(repo_root).as_posix()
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
            new_records[rel_path] = data
            work_item_id = data.get("work_item_id")
            if isinstance(work_item_id, str) and WORK_ITEM_ID_RE.match(work_item_id):
                manifest_path = (
                    repo_root / work_items_rel_dir / work_item_id / "manifest.yaml"
                )
                if not manifest_path.is_file():
                    violations.append(
                        f"WORK_ITEM_MISSING: {rel_path} references {work_item_id}, "
                        f"but {work_items_rel_dir}/{work_item_id}/manifest.yaml does not exist"
                    )

    if base_ref is not None:
        current_rel_set = {
            p.relative_to(repo_root).as_posix() for p in current_files
        }
        for base_rel in sorted(base_record_bytes):
            if base_rel not in current_rel_set:
                violations.append(
                    f"APPEND_ONLY_VIOLATION: {base_rel} existed on {base_ref} and was deleted"
                )

        baseline_file = repo_root / baseline_rel_path
        base_baseline_raw = _git_show_bytes(repo_root, base_ref, baseline_rel_path)
        if baseline_file.is_file() and base_baseline_raw is not None:
            head_canon, head_doc = _canonical_json_bytes(
                baseline_file.read_bytes(), baseline_rel_path
            )
            base_canon, _ = _canonical_json_bytes(
                base_baseline_raw, f"{base_ref}:{baseline_rel_path}"
            )
            if head_canon != base_canon:
                head_fp = head_doc.get("fingerprint", {})
                head_contexts = (
                    head_fp.get("contexts", []) if isinstance(head_fp, dict) else []
                )
                head_count = len(head_contexts) if isinstance(head_contexts, list) else -1
                head_sorted = sorted(head_contexts) if isinstance(head_contexts, list) else []

                matched = False
                for rec in new_records.values():
                    if (
                        rec.get("change_type") != "retrospective_unattributed"
                        and rec.get("attribution") == "attributable"
                        and rec.get("completeness") == "complete"
                        and rec.get("baseline_contexts_after") == head_count
                    ):
                        rec_fp = rec.get("fingerprint", {})
                        rec_contexts = (
                            rec_fp.get("contexts", [])
                            if isinstance(rec_fp, dict)
                            else []
                        )
                        if isinstance(rec_contexts, list) and sorted(rec_contexts) == head_sorted:
                            matched = True
                            break

                if not matched:
                    violations.append(
                        f"BASELINE_EDIT: {baseline_rel_path} changed versus {base_ref}, "
                        f"but no new attributable complete record describes an accepted "
                        f"{head_count}-context baseline. Editing the JSON alone is not an approval."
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
