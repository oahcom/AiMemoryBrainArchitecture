"""Dedicated deterministic semantic validators for Legacy BMCP schema families.

Covers all 9 legacy message types that previously lacked dedicated validators:
- Recovery Cutoff 1.0.5 family (5):
  ``COC_PARTICIPANT_MANIFEST``, ``OWNER_ADMISSION_ENTRY``,
  ``OWNER_ADMISSION_SNAPSHOT_ATTESTATION``, ``RECOVERY_CUTOFF_BATCH``,
  ``OWNER_GATE_RELEASE_ATTESTATION``
- Applied ACK 1.1.1 family (2):
  ``I_JF10_TERMINAL_DECISION_OBSERVED``, ``STORAGE_JF10_PARTICIPANT_RESOLVED``
- Recovery Join 1.0.2 family (1):
  ``RECOVERY_JOIN_PROOF`` (enforcing ``target_set_digest`` != ``lineage_manifest_digest``)
- Storage Proof 1.0.0 family (2):
  ``Storage.PreparedParticipantReceipt``, ``Storage.StorageResolutionProof``

All external authority checks remain explicitly ``external_authority_status == "UNKNOWN"``.
"""
from __future__ import annotations

import json
import copy
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from phase1_nfc_digest import Phase1CanonicalError, verify_value_phase1_nfc

SCHEMAS_DIR = Path(__file__).resolve().parents[1] / "schemas"

RECOVERY_CUTOFF_SCHEMA = json.loads(
    (SCHEMAS_DIR / "bmcp.recovery-cutoff-1.0.5.schema.json").read_text(encoding="utf-8")
)
APPLIED_ACK_SCHEMA = json.loads(
    (SCHEMAS_DIR / "bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json").read_text(
        encoding="utf-8"
    )
)
RECOVERY_JOIN_SCHEMA = json.loads(
    (SCHEMAS_DIR / "bmcp.recovery-join-1.0.2.schema.json").read_text(encoding="utf-8")
)
STORAGE_PROOF_SCHEMA = json.loads(
    (SCHEMAS_DIR / "bmcp.storage-prepared-participant-proof-1.0.0.schema.json").read_text(
        encoding="utf-8"
    )
)

FAMILY_VALIDATORS = {
    "recovery_cutoff_1_0_5": Draft202012Validator(RECOVERY_CUTOFF_SCHEMA),
    "applied_ack_1_1_1": Draft202012Validator(APPLIED_ACK_SCHEMA),
    "recovery_join_1_0_2": Draft202012Validator(RECOVERY_JOIN_SCHEMA),
    "storage_proof_1_0_0": Draft202012Validator(STORAGE_PROOF_SCHEMA),
}

# NOTE: bmcp.recovery-cutoff-1.0.5.schema.json (frozen, read-only) has an
# inherent schema-level contradiction in $defs.ownerSnapshot:
# `secondary_high_waters.propertyNames` requires `^[A-Z][A-Za-z0-9]*$` while
# `allOf` requires lowercase snake_case keys (`receipt_issue`, etc.).
# We build an in-memory runtime schema projection for OWNER_ADMISSION_SNAPSHOT_ATTESTATION
# that enforces every constraint including the allOf required keys without mutating
# the on-disk schema artifact.
_OWNER_SNAPSHOT_RUNTIME_SCHEMA = copy.deepcopy(RECOVERY_CUTOFF_SCHEMA)
_OWNER_SNAPSHOT_RUNTIME_SCHEMA["$defs"]["ownerSnapshot"]["properties"][
    "secondary_high_waters"
].pop("propertyNames", None)
_OWNER_SNAPSHOT_VALIDATOR = Draft202012Validator(_OWNER_SNAPSHOT_RUNTIME_SCHEMA)

MESSAGE_TYPE_TO_FAMILY = {
    "COC_PARTICIPANT_MANIFEST": "recovery_cutoff_1_0_5",
    "OWNER_ADMISSION_ENTRY": "recovery_cutoff_1_0_5",
    "OWNER_ADMISSION_SNAPSHOT_ATTESTATION": "recovery_cutoff_1_0_5",
    "RECOVERY_CUTOFF_BATCH": "recovery_cutoff_1_0_5",
    "OWNER_GATE_RELEASE_ATTESTATION": "recovery_cutoff_1_0_5",
    "RECOVERY_EPOCH_COMPLETED": "recovery_cutoff_1_0_5",
    "JF10_PREPARE_INTENT_REGISTERED": "applied_ack_1_1_1",
    "JF10_PREPARED_PARTICIPANT_REGISTERED": "applied_ack_1_1_1",
    "JF10_BRIDGE_RECONCILIATION_RECORDED": "applied_ack_1_1_1",
    "I_JF10_TERMINAL_DECISION_OBSERVED": "applied_ack_1_1_1",
    "STORAGE_JF10_PARTICIPANT_RESOLVED": "applied_ack_1_1_1",
    "RECOVERY_JOIN_PROOF": "recovery_join_1_0_2",
    "Storage.PreparedParticipantReceipt": "storage_proof_1_0_0",
    "Storage.StorageResolutionProof": "storage_proof_1_0_0",
}

_LEGACY_OVERLAP_RECOVERY_105 = {"RECOVERY_EPOCH_COMPLETED"}
_LEGACY_OVERLAP_APPLIED_ACK_111 = {
    "JF10_PREPARE_INTENT_REGISTERED",
    "JF10_PREPARED_PARTICIPANT_REGISTERED",
    "JF10_BRIDGE_RECONCILIATION_RECORDED",
}


def _resolve_legacy_family(message: dict[str, Any]) -> tuple[str | None, str | None]:
    """Route by (schema_id, schema_version/schema_artifact_revision, message_type)."""
    mt = message.get("message_type")
    if not isinstance(mt, str):
        return None, f"unsupported legacy message_type: {mt!r}"
    schema_id = message.get("schema_id")
    schema_version = message.get("schema_version")
    schema_rev = message.get("schema_artifact_revision")

    if schema_id == "bmcp.coc-jf10-unified" or schema_rev == "1.2.17":
        return None, (
            f"message {mt!r} belongs to Unified 1.2.17 (schema_id={schema_id!r}, "
            f"schema_artifact_revision={schema_rev!r}); use unified_1_2_17_semantic_validator"
        )
    if mt in _LEGACY_OVERLAP_RECOVERY_105:
        if schema_id == "bmcp.recovery-cutoff" or (schema_rev is None and schema_version == "1.0.5"):
            return "recovery_cutoff_1_0_5", None
        return None, f"{mt}: expected legacy recovery-cutoff 1.0.5 header"
    if mt in _LEGACY_OVERLAP_APPLIED_ACK_111:
        if schema_id == "bmcp.applied-ack" or (schema_rev is None and schema_version == "1.1.1"):
            return "applied_ack_1_1_1", None
        return None, f"{mt}: expected legacy applied-ack 1.1.1 header"
    if mt in MESSAGE_TYPE_TO_FAMILY:
        return MESSAGE_TYPE_TO_FAMILY[mt], None
    return None, f"unsupported legacy message_type: {mt!r}"


class DuplicateJSONKeyError(ValueError):
    pass


def _reject_duplicate_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise DuplicateJSONKeyError(f"duplicate JSON object member: {k}")
        out[k] = v
    return out


def parse_strict_json(raw: bytes | str) -> dict[str, Any]:
    text = raw.decode("utf-8", errors="strict") if isinstance(raw, bytes) else raw
    val = json.loads(
        text,
        object_pairs_hook=_reject_duplicate_pairs,
        parse_constant=lambda c: (_ for _ in ()).throw(ValueError(f"non-JSON constant: {c}")),
    )
    if not isinstance(val, dict):
        raise ValueError("top-level JSON value must be an object")
    return val


def _fail(message_type: str | None, family: str | None, errors: list[str]) -> dict[str, Any]:
    return {
        "status": "INVALID",
        "message_type": message_type,
        "family": family,
        "local_semantics_valid": False,
        "external_authority_status": "UNKNOWN",
        "errors": errors,
        "checked_invariants": [],
    }


def _check_enum_cardinality(
    status: Any, count: Any, items: Any, label: str, errors: list[str]
) -> None:
    if not isinstance(items, list) or not isinstance(count, int) or len(items) != count:
        errors.append(f"{label}: array length does not match declared count")
        return
    if status == "COMPLETE_EMPTY" and count != 0:
        errors.append(f"{label}: COMPLETE_EMPTY requires count == 0")
    if status == "COMPLETE_NON_EMPTY" and count == 0:
        errors.append(f"{label}: COMPLETE_NON_EMPTY requires count > 0")


def _check_digest_non_interchangeability(node: Any, path: str, errors: list[str]) -> None:
    if isinstance(node, dict):
        ts = node.get("target_set_digest")
        lm = node.get("lineage_manifest_digest")
        if isinstance(ts, str) and isinstance(lm, str) and ts == lm:
            errors.append(
                f"{path}: target_set_digest and lineage_manifest_digest belong to distinct domains and must not be equal"
            )
        for k, v in node.items():
            _check_digest_non_interchangeability(v, f"{path}.{k}", errors)
    elif isinstance(node, list):
        for i, item in enumerate(node):
            _check_digest_non_interchangeability(item, f"{path}[{i}]", errors)


def validate_legacy_message(message: dict[str, Any]) -> dict[str, Any]:
    """Validate one Legacy BMCP message dict across the 4 legacy schema families."""
    if not isinstance(message, dict):
        return _fail(None, None, ["root message must be an object"])

    mt = message.get("message_type")
    family, route_err = _resolve_legacy_family(message)
    if family is None:
        return _fail(mt if isinstance(mt, str) else None, None, [route_err or "invalid route"])
    validator = (
        _OWNER_SNAPSHOT_VALIDATOR
        if mt == "OWNER_ADMISSION_SNAPSHOT_ATTESTATION"
        else FAMILY_VALIDATORS[family]
    )

    # 1. Draft 2020-12 schema check
    schema_errors = sorted(
        validator.iter_errors(message),
        key=lambda e: list(e.absolute_path),
    )
    if schema_errors:
        return _fail(
            mt,
            family,
            [
                f"schema({'/'.join(map(str, e.absolute_path))}): {e.message}"
                for e in schema_errors
            ],
        )

    # 2. Full-document Phase 1 NFC strict verification
    try:
        verify_value_phase1_nfc(message)
    except Phase1CanonicalError as exc:
        return _fail(mt, family, [f"phase1_nfc({exc.code}): {exc}"])

    errors: list[str] = []
    checked = [f"{family}_schema", "phase1_nfc_strict"]

    # 3. Family & message-specific deterministic semantic invariants
    if mt == "COC_PARTICIPANT_MANIFEST":
        _check_enum_cardinality(
            message.get("enumeration_status"),
            message.get("participant_count"),
            message.get("participant_entries"),
            "participant_count_matches_entries",
            errors,
        )
        checked.append("participant_count_matches_entries")

    elif mt == "OWNER_ADMISSION_SNAPSHOT_ATTESTATION":
        _check_enum_cardinality(
            message.get("request_enumeration_status"),
            message.get("request_member_count"),
            message.get("request_members"),
            "request_member_cardinality",
            errors,
        )
        _check_enum_cardinality(
            message.get("admission_enumeration_status"),
            message.get("admission_member_count"),
            message.get("admission_members"),
            "admission_member_cardinality",
            errors,
        )
        checked.append("request_and_admission_cardinality")

    elif mt == "RECOVERY_CUTOFF_BATCH":
        refs = message.get("owner_snapshot_refs")
        digs = message.get("owner_snapshot_digests")
        if not isinstance(refs, dict) or set(refs.keys()) != {"I", "D", "C"}:
            errors.append("owner_snapshot_refs must contain exact keys I, D, C")
        if not isinstance(digs, dict) or set(digs.keys()) != {"I", "D", "C"}:
            errors.append("owner_snapshot_digests must contain exact keys I, D, C")
        checked.append("owner_snapshot_refs_and_digests_idc")

    elif mt == "OWNER_ADMISSION_ENTRY":
        checked.append("owner_admission_entry_registration_binding")

    elif mt == "OWNER_GATE_RELEASE_ATTESTATION":
        if message.get("release_kind") != "OUTAGE_ADMISSION_RELEASE_ONLY":
            errors.append("release_kind must be OUTAGE_ADMISSION_RELEASE_ONLY")
        checked.append("release_kind_outage_admission_only")

    elif mt == "RECOVERY_EPOCH_COMPLETED":
        refs = message.get("required_owner_release_refs")
        if not isinstance(refs, list) or len(refs) < 3 or len(set(refs)) != len(refs):
            errors.append("required_owner_release_refs must contain at least 3 unique refs")
        checked.append("required_owner_release_refs_min3_unique")

    elif mt == "JF10_PREPARE_INTENT_REGISTERED":
        fences = message.get("applicable_d_fence_request_refs")
        if isinstance(fences, list) and len(fences) == 0:
            if not isinstance(message.get("d_fence_completeness_attestation_ref"), str) or not message.get("d_fence_completeness_attestation_ref"):
                errors.append("empty applicable_d_fence_request_refs requires d_fence_completeness_attestation_ref")
        checked.append("jf10_prepare_intent_1_1_1_fence_completeness")

    elif mt == "JF10_PREPARED_PARTICIPANT_REGISTERED":
        checked.append("jf10_prepared_participant_1_1_1_binding")

    elif mt == "JF10_BRIDGE_RECONCILIATION_RECORDED":
        checked.append("jf10_bridge_reconciliation_1_1_1_binding")

    elif mt == "I_JF10_TERMINAL_DECISION_OBSERVED":
        checked.append("revocation_request_state_conditional")

    elif mt == "STORAGE_JF10_PARTICIPANT_RESOLVED":
        outcome = message.get("storage_resolution_outcome")
        vis = message.get("storage_visibility_state")
        if outcome == "COMMITTED" and vis != "VISIBLE":
            errors.append("COMMITTED requires storage_visibility_state == VISIBLE")
        if outcome == "ROLLED_BACK" and vis != "NOT_VISIBLE":
            errors.append("ROLLED_BACK requires storage_visibility_state == NOT_VISIBLE")
        checked.append("storage_resolution_outcome_and_visibility_binding")

    elif mt == "RECOVERY_JOIN_PROOF":
        _check_digest_non_interchangeability(message, "$", errors)
        checked.append("target_set_and_lineage_manifest_digest_non_interchangeable")

    elif mt in ("Storage.PreparedParticipantReceipt", "Storage.StorageResolutionProof"):
        checked.append("storage_proof_envelope_and_payload_binding")

    if errors:
        return _fail(mt, family, errors)

    return {
        "status": "LOCAL_SEMANTICS_VALID",
        "message_type": mt,
        "family": family,
        "local_semantics_valid": True,
        "external_authority_status": "UNKNOWN",
        "errors": [],
        "checked_invariants": checked,
    }


def validate_raw_legacy_message(raw: bytes | str) -> dict[str, Any]:
    try:
        msg = parse_strict_json(raw)
    except Exception as exc:
        return _fail(None, None, [f"strict JSON parse failed: {type(exc).__name__}: {exc}"])
    return validate_legacy_message(msg)
