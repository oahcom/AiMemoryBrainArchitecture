#!/usr/bin/env python3
"""Enforce append-only branch-protection change records.

The GitHub audit log is unavailable on this personal account, so no mechanism
can prove who mutated ``/branches/main/protection``. This checker enforces what
*is* provable inside the repository:

* every record is schema-valid, uniquely named, and honesty-preserving
  (an unattributable change must say ``unattributable`` and must not invent an
  actor or a mutation timestamp);
* records already on the base ref are immutable — no edit, no deletion;
* a new record must cite an existing work-item manifest (AID);
* a change to the approved fingerprint baseline requires a new record whose
  ``change.after`` describes the new baseline, so a raw JSON edit cannot pass.

Exit codes: 0 pass, 1 violation, 2 cannot evaluate (no git baseline).

Usage:
    python scripts/ci/check_protection_change_records.py [--base-ref origin/main]
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import yaml

RECORDS_DIR = "14-ai-development/governance/protection-change-records/records"
SCHEMA_PATH = "14-ai-development/governance/protection-change-records/schema.json"
BASELINE_PATH = "scripts/ci/baselines/protection-fingerprint.json"
WORK_ITEMS_DIR = "14-ai-development/work-items"

AID_RE = re.compile(r"^AID-\d{4}-\d+$")
RECORD_ID_RE = re.compile(r"^PCR-\d{4}-\d{3}$")
AUTHORIZATION_STATUSES = {"retrospective_unattributed", "approved_with_aid"}
ATTRIBUTION_STATUSES = {"unattributable", "attributed"}
CHANGE_TYPES = {"observed_drift", "baseline_update"}
COMPLETENESS = {"full", "partial"}

BaseReader = Callable[[str], "bytes | None"]


def _require(mapping: Any, key: str, where: str, errors: list[str]) -> Any:
    if not isinstance(mapping, dict) or key not in mapping:
        errors.append(f"{where}: missing required key '{key}'")
        return None
    return mapping[key]


def _require_str(mapping: Any, key: str, where: str, errors: list[str]) -> str:
    value = _require(mapping, key, where, errors)
    if value is not None and not isinstance(value, str):
        errors.append(f"{where}: '{key}' must be a string")
        return ""
    return value or ""


def _parse_timestamp(value: Any, field: str, where: str, errors: list[str]) -> None:
    if not isinstance(value, str):
        errors.append(f"{where}: '{field}' must be an ISO-8601 string")
        return
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        errors.append(f"{where}: '{field}' is not ISO-8601: {value!r}")
        return
    if parsed.tzinfo is None:
        errors.append(f"{where}: '{field}' must carry a UTC offset")


def _validate_side(side: Any, where: str, errors: list[str]) -> int | None:
    if not isinstance(side, dict):
        errors.append(f"{where}: must be a mapping")
        return None
    count = _require(side, "contexts_count", where, errors)
    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        errors.append(f"{where}: 'contexts_count' must be a positive integer")
        count = None
    completeness = _require(side, "completeness", where, errors)
    if completeness not in COMPLETENESS:
        errors.append(f"{where}: 'completeness' must be one of {sorted(COMPLETENESS)}")
    fingerprint = _require(side, "fingerprint", where, errors)
    if completeness == "full" and not isinstance(fingerprint, dict):
        errors.append(f"{where}: 'completeness: full' requires a fingerprint mapping")
    if completeness == "partial" and fingerprint is not None:
        errors.append(
            f"{where}: 'completeness: partial' must not carry a fingerprint "
            "(partial recovery must not be dressed up as a full observation)"
        )
    return count


def validate_record(record: Any, path: Path, errors: list[str]) -> None:
    where = path.name
    if not isinstance(record, dict):
        errors.append(f"{where}: record must be a mapping")
        return
    if record.get("schema_version") != 1:
        errors.append(f"{where}: 'schema_version' must be 1")

    record_id = _require_str(record, "record_id", where, errors)
    if record_id and not RECORD_ID_RE.match(record_id):
        errors.append(f"{where}: 'record_id' must match PCR-YYYY-NNN, got {record_id!r}")
    if record_id and path.stem != record_id:
        errors.append(f"{where}: file name must equal record_id {record_id!r}")

    change_type = _require(record, "change_type", where, errors)
    if change_type not in CHANGE_TYPES:
        errors.append(f"{where}: 'change_type' must be one of {sorted(CHANGE_TYPES)}")

    _parse_timestamp(_require(record, "recorded_at", where, errors), "recorded_at", where, errors)

    detection = _require(record, "detection", where, errors)
    if isinstance(detection, dict):
        _parse_timestamp(detection.get("detected_at"), "detection.detected_at", where, errors)
        _require_str(detection, "detected_by", f"{where}: detection", errors)
        _require_str(detection, "detection_method", f"{where}: detection", errors)
    elif detection is not None:
        errors.append(f"{where}: 'detection' must be a mapping")

    attribution = _require(record, "attribution", where, errors)
    status = None
    if isinstance(attribution, dict):
        status = _require(attribution, "status", f"{where}: attribution", errors)
        if status not in ATTRIBUTION_STATUSES:
            errors.append(
                f"{where}: 'attribution.status' must be one of {sorted(ATTRIBUTION_STATUSES)}"
            )
        _require(attribution, "actor", f"{where}: attribution", errors)
        if status == "unattributable":
            if attribution.get("actor") is not None:
                errors.append(
                    f"{where}: unattributable record must not name an actor "
                    "(the detector is not the mutator)"
                )
            if not attribution.get("source"):
                errors.append(
                    f"{where}: unattributable record must state the source of "
                    "the attribution gap"
                )
        if status == "attributed" and not attribution.get("actor"):
            errors.append(f"{where}: attributed record must name an actor")
    elif attribution is not None:
        errors.append(f"{where}: 'attribution' must be a mapping")

    change = _require(record, "change", where, errors)
    before_count = after_count = None
    if isinstance(change, dict):
        changed_at = _require(change, "changed_at", f"{where}: change", errors)
        changed_at_status = _require(change, "changed_at_status", f"{where}: change", errors)
        if changed_at_status not in {"known", "unknown"}:
            errors.append(f"{where}: 'change.changed_at_status' must be known|unknown")
        if changed_at_status == "unknown" and changed_at is not None:
            errors.append(f"{where}: 'changed_at' must be null when the status is unknown")
        if changed_at is not None:
            _parse_timestamp(changed_at, "change.changed_at", where, errors)
        before_count = _validate_side(change.get("before"), f"{where}: change.before", errors)
        after_count = _validate_side(change.get("after"), f"{where}: change.after", errors)
        diff = _require(change, "diff", f"{where}: change", errors)
        if isinstance(diff, dict):
            for key in ("only_base", "only_live", "changed"):
                if not isinstance(diff.get(key), list):
                    errors.append(f"{where}: 'change.diff.{key}' must be a list")
        elif diff is not None:
            errors.append(f"{where}: 'change.diff' must be a mapping")
        if status == "unattributable" and changed_at is not None:
            errors.append(
                f"{where}: an unattributable change cannot assert 'changed_at'"
            )
    elif change is not None:
        errors.append(f"{where}: 'change' must be a mapping")

    governance = _require(record, "governance", where, errors)
    if isinstance(governance, dict):
        authorization = _require(governance, "authorization_status", f"{where}: governance", errors)
        if authorization not in AUTHORIZATION_STATUSES:
            errors.append(
                f"{where}: 'governance.authorization_status' must be one of "
                f"{sorted(AUTHORIZATION_STATUSES)}"
            )
        aid = governance.get("aid")
        if aid is not None and not (isinstance(aid, str) and AID_RE.match(aid)):
            errors.append(f"{where}: 'governance.aid' must look like AID-YYYY-NNN, got {aid!r}")
        if authorization == "approved_with_aid" and not aid:
            errors.append(
                f"{where}: an approved baseline change must cite an AID; "
                "a bare fingerprint edit is not an approval"
            )
        if authorization == "retrospective_unattributed" and status != "unattributable":
            errors.append(
                f"{where}: retrospective records must be marked unattributable"
            )
    elif governance is not None:
        errors.append(f"{where}: 'governance' must be a mapping")

    evidence = _require(record, "evidence", where, errors)
    if not isinstance(evidence, list) or not evidence:
        errors.append(f"{where}: 'evidence' must be a non-empty list")


def load_record(path: Path, errors: list[str]) -> Any:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001 - any parse failure is a violation
        errors.append(f"{path.name}: cannot parse YAML: {exc}")
        return None


def _baseline_fingerprint(data: Any) -> Any:
    if not isinstance(data, dict):
        return None
    return data.get("fingerprint")


def check(
    root: Path,
    base_reader: BaseReader,
    records_dir: str = RECORDS_DIR,
    baseline_path: str = BASELINE_PATH,
) -> tuple[int, list[str]]:
    errors: list[str] = []
    errors_missing: list[str] = []

    records_root = root / records_dir
    if not records_root.is_dir():
        return 2, [f"MISSING: records directory {records_dir} does not exist"]

    current: dict[str, bytes] = {}
    for path in sorted(records_root.glob("*.yaml")):
        current[path.name] = path.read_bytes()
    if not current:
        errors.append(f"{records_dir}: no change records present")

    base_listing = base_reader(f"__list__{records_dir}")
    base_names: list[str] = []
    if base_listing:
        try:
            base_names = json.loads(base_listing.decode("utf-8"))
        except Exception:  # noqa: BLE001
            base_names = []

    # Append-only: records that exist on the base ref may never change or vanish.
    for name in base_names:
        if name not in current:
            errors.append(f"APPEND_ONLY: {name} was present on the base ref and is now deleted")
            continue
        base_bytes = base_reader(f"{records_dir}/{name}")
        if base_bytes is not None and base_bytes != current[name]:
            errors.append(f"APPEND_ONLY: {name} was modified after it was recorded")

    seen_ids: dict[str, str] = {}
    new_records: list[dict[str, Any]] = []
    for name, raw in current.items():
        path = records_root / name
        record = load_record(path, errors)
        if record is None:
            continue
        validate_record(record, path, errors)
        record_id = record.get("record_id")
        if isinstance(record_id, str):
            if record_id in seen_ids:
                errors.append(
                    f"UNIQUE: record_id {record_id} is used by both "
                    f"{seen_ids[record_id]} and {name}"
                )
            else:
                seen_ids[record_id] = name
        if name not in base_names:
            new_records.append(record)

    # New records must be backed by a real work item.
    for record in new_records:
        aid = (record.get("governance") or {}).get("aid")
        if not aid:
            continue
        if not (root / WORK_ITEMS_DIR / str(aid) / "manifest.yaml").is_file():
            errors.append(
                f"AID: {record.get('record_id')} cites {aid}, but "
                f"{WORK_ITEMS_DIR}/{aid}/manifest.yaml does not exist"
            )

    # A baseline edit requires a new record describing the accepted baseline.
    current_baseline_raw = (root / baseline_path).read_bytes() if (root / baseline_path).is_file() else None
    if current_baseline_raw is None:
        errors.append(f"MISSING: {baseline_path} does not exist")
    else:
        try:
            current_baseline = json.loads(current_baseline_raw.decode("utf-8-sig"))
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{baseline_path}: cannot parse JSON: {exc}")
            current_baseline = None
        base_baseline_raw = base_reader(baseline_path)
        if current_baseline is not None and base_baseline_raw is not None:
            try:
                base_baseline = json.loads(base_baseline_raw.decode("utf-8-sig"))
            except Exception as exc:  # noqa: BLE001
                errors_missing.append(f"{baseline_path}: base copy unparseable: {exc}")
                base_baseline = None
            if base_baseline is not None and _baseline_fingerprint(base_baseline) != _baseline_fingerprint(current_baseline):
                live_contexts = (_baseline_fingerprint(current_baseline) or {}).get("contexts") or []
                matching = [
                    record
                    for record in new_records
                    if (record.get("change") or {}).get("after", {}).get("contexts_count")
                    == len(live_contexts)
                    and (record.get("governance") or {}).get("authorization_status")
                    in AUTHORIZATION_STATUSES
                ]
                if not matching:
                    errors.append(
                        "BASELINE_EDIT: "
                        f"{baseline_path} changed versus the base ref, but no new "
                        f"record describes an accepted {len(live_contexts)}-context "
                        "baseline. Editing the JSON alone is not an approval."
                    )

    if errors_missing:
        return 2, errors_missing
    return (0 if not errors else 1), errors


def git_base_reader(ref: str, root: Path) -> BaseReader:
    def reader(posix_path: str) -> bytes | None:
        if posix_path.startswith("__list__"):
            directory = posix_path[len("__list__"):].rstrip("/")
            proc = subprocess.run(
                ["git", "ls-tree", "--name-only", ref, f"{directory}/"],
                cwd=root, capture_output=True, check=False,
            )
            if proc.returncode != 0:
                return None
            names = [
                line.rsplit("/", 1)[-1]
                for line in proc.stdout.decode("utf-8", "replace").splitlines()
                if line.endswith(".yaml")
            ]
            return json.dumps(names).encode("utf-8")
        proc = subprocess.run(
            ["git", "show", f"{ref}:{posix_path}"],
            cwd=root, capture_output=True, check=False,
        )
        return proc.stdout if proc.returncode == 0 else None

    return reader


def main(argv: "list[str] | None" = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--base-ref", default="origin/main")
    parser.add_argument("--records-dir", default=RECORDS_DIR)
    parser.add_argument("--baseline", default=BASELINE_PATH)
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    base_reader = git_base_reader(args.base_ref, root)
    if base_reader(BASELINE_PATH) is None:
        print(
            f"INCOMPLETE: cannot read {BASELINE_PATH} at {args.base_ref}; "
            "fetch the base ref first (git fetch origin main).",
            file=sys.stderr,
        )
        return 2

    code, errors = check(root, base_reader, args.records_dir, args.baseline)
    if code == 2:
        for error in errors:
            print(error, file=sys.stderr)
        print("PROTECTION CHANGE RECORDS: INCOMPLETE", file=sys.stderr)
        return 2
    for error in errors:
        print(f"::error::{error}")
    print(errors and "PROTECTION CHANGE RECORDS: FAIL" or "PROTECTION CHANGE RECORDS: PASS")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
