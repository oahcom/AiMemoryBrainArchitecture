#!/usr/bin/env python3
"""Fail-closed validator for append-only branch-protection change records (Issue #1946)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any
import yaml

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_LEDGER_DIR = (
    REPOSITORY_ROOT / "14-ai-development" / "governance" / "protection-change-records"
)

RECORD_ID_RE = re.compile(r"^PCR-([0-9]{4})-([0-9]{3})$")
WORK_ITEM_ID_RE = re.compile(r"^AID-[0-9]{4}-[0-9]+$")
PR_REF_RE = re.compile(r"^#[0-9]+$")

ALLOWED_CHANGE_TYPES = frozenset({
    "strict_status_checks_drift",
    "required_contexts_expansion",
    "required_contexts_contraction",
    "policy_boolean_change",
    "other_protection_mutation",
})
ALLOWED_ATTRIBUTION_STATUS = frozenset({"attributable", "unattributable"})
REQUIRED_FIELDS = frozenset({
    "record_id",
    "schema_version",
    "repository",
    "branch",
    "observed_window_utc",
    "change_type",
    "attribution_status",
    "actor",
    "work_item_id",
    "reconciliation_pr",
    "before_state",
    "after_state",
    "evidence_refs",
    "rationale",
})
HISTORICAL_UNATTRIBUTABLE_IDS = frozenset({
    "PCR-2026-001",
    "PCR-2026-002",
    "PCR-2026-003",
    "PCR-2026-004",
})


class _StrictUniqueKeyLoader(yaml.SafeLoader):
    """YAML SafeLoader that rejects duplicate mapping keys fail-closed."""


def _construct_unique_mapping(loader: _StrictUniqueKeyLoader, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
    mapping: dict[Any, Any] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise yaml.constructor.ConstructorError(
                "while constructing a mapping",
                node.start_mark,
                f"found duplicate key: {key!r}",
                key_node.start_mark,
            )
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


_StrictUniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_unique_mapping,
)


def load_yaml_strict(text: str) -> Any:
    return yaml.load(text, Loader=_StrictUniqueKeyLoader)


def validate_record_object(data: Any, filename: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return [f"FAIL_CLOSED: {filename}: record must be a YAML mapping"]

    keys = set(data.keys())
    missing = sorted(REQUIRED_FIELDS - keys)
    extra = sorted(keys - REQUIRED_FIELDS)
    if missing:
        errors.append(f"FAIL_CLOSED: {filename}: missing required field(s): {missing}")
    if extra:
        errors.append(f"FAIL_CLOSED: {filename}: unexpected field(s): {extra}")
    if errors:
        return errors

    record_id = data["record_id"]
    if not isinstance(record_id, str) or not RECORD_ID_RE.match(record_id):
        errors.append(f"FAIL_CLOSED: {filename}: invalid record_id {record_id!r}")
    elif filename != f"{record_id}.yaml":
        errors.append(
            f"FAIL_CLOSED: {filename}: filename must match record_id '{record_id}.yaml'"
        )

    if data["schema_version"] != 1 or isinstance(data["schema_version"], bool):
        errors.append(f"FAIL_CLOSED: {filename}: schema_version must be integer 1")

    if data["repository"] != "oahcom/AiMemoryBrainArchitecture":
        errors.append(f"FAIL_CLOSED: {filename}: unexpected repository {data['repository']!r}")

    for str_field in ("branch", "observed_window_utc", "rationale"):
        val = data[str_field]
        if not isinstance(val, str) or not val.strip():
            errors.append(f"FAIL_CLOSED: {filename}: {str_field} must be a non-empty string")

    if data["change_type"] not in ALLOWED_CHANGE_TYPES:
        errors.append(f"FAIL_CLOSED: {filename}: invalid change_type {data['change_type']!r}")

    attr = data["attribution_status"]
    if attr not in ALLOWED_ATTRIBUTION_STATUS:
        errors.append(f"FAIL_CLOSED: {filename}: invalid attribution_status {attr!r}")
    elif attr == "unattributable":
        if record_id not in HISTORICAL_UNATTRIBUTABLE_IDS:
            errors.append(
                f"FAIL_CLOSED: {filename}: unattributable is restricted to historical records "
                f"{sorted(HISTORICAL_UNATTRIBUTABLE_IDS)}"
            )
        if data["actor"] is not None:
            errors.append(
                f"FAIL_CLOSED: {filename}: unattributable record must have actor: null"
            )
    else:  # attributable
        actor = data["actor"]
        if not isinstance(actor, str) or not actor.strip():
            errors.append(f"FAIL_CLOSED: {filename}: attributable record requires non-empty actor")
        wi = data["work_item_id"]
        if not isinstance(wi, str) or not WORK_ITEM_ID_RE.match(wi):
            errors.append(
                f"FAIL_CLOSED: {filename}: attributable record requires valid work_item_id (AID-YYYY-NNN)"
            )

    if data["work_item_id"] is not None:
        wi = data["work_item_id"]
        if not isinstance(wi, str) or not WORK_ITEM_ID_RE.match(wi):
            errors.append(f"FAIL_CLOSED: {filename}: invalid work_item_id {wi!r}")

    if data["reconciliation_pr"] is not None:
        pr = data["reconciliation_pr"]
        if not isinstance(pr, str) or not PR_REF_RE.match(pr):
            errors.append(f"FAIL_CLOSED: {filename}: invalid reconciliation_pr {pr!r}")

    for state_field in ("before_state", "after_state"):
        state = data[state_field]
        if not isinstance(state, dict) or not state:
            errors.append(f"FAIL_CLOSED: {filename}: {state_field} must be a non-empty mapping")

    ev = data["evidence_refs"]
    if not isinstance(ev, list) or not ev or not all(isinstance(x, str) and x.strip() for x in ev):
        errors.append(f"FAIL_CLOSED: {filename}: evidence_refs must be a non-empty list of strings")

    return errors


def validate_ledger(ledger_dir: Path = DEFAULT_LEDGER_DIR) -> list[str]:
    errors: list[str] = []
    schema_path = ledger_dir / "schema.json"
    records_dir = ledger_dir / "records"

    if not schema_path.is_file():
        return [f"FAIL_CLOSED: missing schema file: {schema_path}"]
    try:
        schema_doc = json.loads(schema_path.read_text(encoding="utf-8"))
        if not isinstance(schema_doc, dict) or not schema_doc.get("properties"):
            errors.append("FAIL_CLOSED: schema.json must be a non-empty JSON Schema object")
        else:
            schema_req = set(schema_doc.get("required") or [])
            if schema_req != set(REQUIRED_FIELDS):
                errors.append(
                    f"FAIL_CLOSED: schema.json required fields {sorted(schema_req)} "
                    f"do not match validator REQUIRED_FIELDS {sorted(REQUIRED_FIELDS)}"
                )
    except Exception as exc:
        return [f"FAIL_CLOSED: invalid schema.json: {exc}"]

    if not records_dir.is_dir():
        return [f"FAIL_CLOSED: missing records directory: {records_dir}"]

    record_files = sorted(records_dir.glob("*.yaml"))
    if not record_files:
        return ["FAIL_CLOSED: records directory contains zero YAML records"]

    seen_ids: set[str] = set()
    seq_by_year: dict[int, list[int]] = {}

    for path in record_files:
        try:
            data = load_yaml_strict(path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"FAIL_CLOSED: {path.name}: YAML parse error: {exc}")
            continue
        rec_errors = validate_record_object(data, path.name)
        errors.extend(rec_errors)
        if not rec_errors:
            rid = data["record_id"]
            if rid in seen_ids:
                errors.append(f"FAIL_CLOSED: duplicate record_id {rid}")
            seen_ids.add(rid)
            m = RECORD_ID_RE.match(rid)
            assert m is not None
            seq_by_year.setdefault(int(m.group(1)), []).append(int(m.group(2)))

    for year, seqs in sorted(seq_by_year.items()):
        expected = list(range(1, len(seqs) + 1))
        if sorted(seqs) != expected:
            errors.append(
                f"FAIL_CLOSED: non-contiguous PCR sequence for {year}: got {sorted(seqs)}, expected {expected}"
            )

    missing_hist = sorted(HISTORICAL_UNATTRIBUTABLE_IDS - seen_ids)
    if missing_hist:
        errors.append(f"FAIL_CLOSED: missing required historical drift record(s): {missing_hist}")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ledger-dir",
        type=Path,
        default=DEFAULT_LEDGER_DIR,
        help="Path to protection-change-records directory",
    )
    args = parser.parse_args(argv)
    errors = validate_ledger(args.ledger_dir)
    if errors:
        for err in errors:
            print(err, file=sys.stderr)
        return 1
    print(f"PROTECTION CHANGE RECORDS: PASS ({args.ledger_dir})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
