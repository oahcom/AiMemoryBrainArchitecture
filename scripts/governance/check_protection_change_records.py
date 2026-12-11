#!/usr/bin/env python3
"""Fail-closed validator for append-only branch-protection change records (Issue #1946)."""
from __future__ import annotations

import argparse
import hashlib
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
PCR_FENCE_RE = re.compile(r"```yaml pcr-ledger\r?\n(.*?)\r?\n```", re.DOTALL)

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

HISTORICAL_RECORD_SHA256: dict[str, str] = {
    "PCR-2026-001": "8ffc72bfc8a37b8c4d036ca63c6fc33107e3e6586edd6ba15a282db8ce976423",
    "PCR-2026-002": "338928baaf02ff8c5c1724e96d7a9ffb139fb0ece3e890bba60bf1e14186b36e",
    "PCR-2026-003": "c16f4db44ac7d8f06797dcca1706b21c81077056e779a0427a50a1d7e60232c5",
    "PCR-2026-004": "de958e5ea94375e4ea8957150caa58aba4138c03cf8a1c2510147ae81fc6fcd8",
}


def canonical_record_sha256(data: dict[str, Any]) -> str:
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


PCR_RECORD_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "Branch Protection Change Record (PCR)",
    "type": "object",
    "additionalProperties": False,
    "required": sorted(REQUIRED_FIELDS),
    "properties": {
        "record_id": {"type": "string", "pattern": RECORD_ID_RE.pattern},
        "schema_version": {"type": "integer", "const": 1},
        "repository": {"type": "string", "const": "oahcom/AiMemoryBrainArchitecture"},
        "branch": {"type": "string", "minLength": 1},
        "observed_window_utc": {"type": "string", "minLength": 1},
        "change_type": {"type": "string", "enum": sorted(ALLOWED_CHANGE_TYPES)},
        "attribution_status": {"type": "string", "enum": sorted(ALLOWED_ATTRIBUTION_STATUS)},
        "actor": {"type": ["string", "null"]},
        "work_item_id": {"type": ["string", "null"], "pattern": WORK_ITEM_ID_RE.pattern},
        "reconciliation_pr": {"type": ["string", "null"], "pattern": PR_REF_RE.pattern},
        "before_state": {"type": "object", "minProperties": 1},
        "after_state": {"type": "object", "minProperties": 1},
        "evidence_refs": {
            "type": "array",
            "minItems": 1,
            "items": {"type": "string", "minLength": 1},
        },
        "rationale": {"type": "string", "minLength": 1},
    },
}


class _StrictUniqueKeyLoader(yaml.SafeLoader):
    """YAML SafeLoader that rejects duplicate mapping keys fail-closed."""


def _construct_unique_mapping(
    loader: _StrictUniqueKeyLoader,
    node: yaml.MappingNode,
    deep: bool = False,
) -> dict[Any, Any]:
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


def extract_pcr_records(text: str, filename: str) -> list[Any]:
    matches = PCR_FENCE_RE.findall(text)
    if len(matches) != 1:
        raise ValueError(f"{filename}: expected exactly one 'yaml pcr-ledger' fenced block, found {len(matches)}")
    doc = load_yaml_strict(matches[0])
    if not isinstance(doc, dict) or not isinstance(doc.get("pcr_records"), list):
        raise ValueError(f"{filename}: 'yaml pcr-ledger' block must contain 'pcr_records' list")
    return doc["pcr_records"]


def validate_record_object(data: Any, label: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return [f"FAIL_CLOSED: {label}: record must be a YAML mapping"]

    keys = set(data.keys())
    missing = sorted(REQUIRED_FIELDS - keys)
    extra = sorted(keys - REQUIRED_FIELDS)
    if missing:
        errors.append(f"FAIL_CLOSED: {label}: missing required field(s): {missing}")
    if extra:
        errors.append(f"FAIL_CLOSED: {label}: unexpected field(s): {extra}")
    if errors:
        return errors

    record_id = data["record_id"]
    if not isinstance(record_id, str) or not RECORD_ID_RE.match(record_id):
        errors.append(f"FAIL_CLOSED: {label}: invalid record_id {record_id!r}")

    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        errors.append(f"FAIL_CLOSED: {label}: schema_version must be integer 1")

    if data["repository"] != "oahcom/AiMemoryBrainArchitecture":
        errors.append(f"FAIL_CLOSED: {label}: unexpected repository {data['repository']!r}")

    for str_field in ("branch", "observed_window_utc", "rationale"):
        val = data[str_field]
        if not isinstance(val, str) or not val.strip():
            errors.append(f"FAIL_CLOSED: {label}: {str_field} must be a non-empty string")

    if data["change_type"] not in ALLOWED_CHANGE_TYPES:
        errors.append(f"FAIL_CLOSED: {label}: invalid change_type {data['change_type']!r}")

    attr = data["attribution_status"]
    if attr not in ALLOWED_ATTRIBUTION_STATUS:
        errors.append(f"FAIL_CLOSED: {label}: invalid attribution_status {attr!r}")
    elif attr == "unattributable":
        if record_id not in HISTORICAL_UNATTRIBUTABLE_IDS:
            errors.append(
                f"FAIL_CLOSED: {label}: unattributable is restricted to historical records "
                f"{sorted(HISTORICAL_UNATTRIBUTABLE_IDS)}"
            )
        if data["actor"] is not None:
            errors.append(f"FAIL_CLOSED: {label}: unattributable record must have actor: null")
    else:
        if record_id in HISTORICAL_UNATTRIBUTABLE_IDS:
            errors.append(
                f"FAIL_CLOSED: {label}: historical record {record_id} must remain attribution_status: unattributable"
            )
        actor = data["actor"]
        if not isinstance(actor, str) or not actor.strip():
            errors.append(f"FAIL_CLOSED: {label}: attributable record requires non-empty actor")
        wi = data["work_item_id"]
        if not isinstance(wi, str) or not WORK_ITEM_ID_RE.match(wi):
            errors.append(
                f"FAIL_CLOSED: {label}: attributable record requires valid work_item_id (AID-YYYY-NNN)"
            )

    if data["work_item_id"] is not None:
        wi = data["work_item_id"]
        if not isinstance(wi, str) or not WORK_ITEM_ID_RE.match(wi):
            errors.append(f"FAIL_CLOSED: {label}: invalid work_item_id {wi!r}")

    if data["reconciliation_pr"] is not None:
        pr = data["reconciliation_pr"]
        if not isinstance(pr, str) or not PR_REF_RE.match(pr):
            errors.append(f"FAIL_CLOSED: {label}: invalid reconciliation_pr {pr!r}")

    for state_field in ("before_state", "after_state"):
        state = data[state_field]
        if not isinstance(state, dict) or not state:
            errors.append(f"FAIL_CLOSED: {label}: {state_field} must be a non-empty mapping")

    ev = data["evidence_refs"]
    if not isinstance(ev, list) or not ev or not all(isinstance(x, str) and x.strip() for x in ev):
        errors.append(f"FAIL_CLOSED: {label}: evidence_refs must be a non-empty list of strings")

    if not errors and record_id in HISTORICAL_RECORD_SHA256:
        actual_digest = canonical_record_sha256(data)
        expected_digest = HISTORICAL_RECORD_SHA256[record_id]
        if actual_digest != expected_digest:
            errors.append(
                f"FAIL_CLOSED: {label}: immutable historical record digest mismatch "
                f"(expected {expected_digest[:12]}, got {actual_digest[:12]})"
            )

    return errors


def validate_ledger(ledger_dir: Path = DEFAULT_LEDGER_DIR) -> list[str]:
    errors: list[str] = []
    if set(PCR_RECORD_SCHEMA.get("required") or []) != set(REQUIRED_FIELDS):
        return ["FAIL_CLOSED: PCR_RECORD_SCHEMA required fields drifted from REQUIRED_FIELDS"]
    if set((PCR_RECORD_SCHEMA.get("properties") or {}).keys()) != set(REQUIRED_FIELDS):
        return ["FAIL_CLOSED: PCR_RECORD_SCHEMA properties drifted from REQUIRED_FIELDS"]

    zh_ledger = ledger_dir / "records" / "README.md"
    en_ledger = ledger_dir / "records" / "README.en.md"
    if not zh_ledger.is_file() or not en_ledger.is_file():
        return ["FAIL_CLOSED: missing bilingual records/README.md or records/README.en.md"]

    try:
        zh_records = extract_pcr_records(zh_ledger.read_text(encoding="utf-8"), zh_ledger.name)
        en_records = extract_pcr_records(en_ledger.read_text(encoding="utf-8"), en_ledger.name)
    except Exception as exc:
        return [f"FAIL_CLOSED: parse error: {exc}"]

    if zh_records != en_records:
        errors.append("FAIL_CLOSED: bilingual pcr_records parity mismatch between README.md and README.en.md")

    if not zh_records:
        return ["FAIL_CLOSED: pcr_records list is empty"]

    seen_ids: set[str] = set()
    seq_by_year: dict[int, list[int]] = {}

    for idx, data in enumerate(zh_records):
        label = data.get("record_id", f"index[{idx}]") if isinstance(data, dict) else f"index[{idx}]"
        rec_errors = validate_record_object(data, str(label))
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
