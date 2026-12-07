"""Dedicated deterministic semantic validator for all 11 BMCP Unified 1.2.17 messages.

Covers the 10 Unified 1.2.17 messages that previously had no dedicated validator,
plus deterministic coordination checks for ``C_PROVIDER_OUTCOME_RECORDED``
(complementing ``provider_outcome_validator.py`` / ``envelope_auth_validator.py``).

External cryptographic signature verification, quorum proofs, and live-ledger
currentness checks are never fabricated: when external verifiers are not supplied,
the returned status explicitly marks ``external_authority_status == "UNKNOWN"``.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from phase1_nfc_digest import Phase1CanonicalError, verify_value_phase1_nfc

BMCP_SCHEMA_ID = "bmcp.coc-jf10-unified"
BMCP_SCHEMA_ARTIFACT_REVISION = "1.2.17"
BMCP_WIRE_SCHEMA_VERSION = "1.3.0"

SCHEMA_PATH = (
    Path(__file__).resolve().parents[1]
    / "schemas"
    / "bmcp.coc-jf10-unified-1.2.17.schema.json"
)
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
SCHEMA_VALIDATOR = Draft202012Validator(SCHEMA)

UNIFIED_1_2_17_MESSAGE_TYPES = frozenset({
    "COC_RECOVERY_CUTOFF_BATCH",
    "PARTICIPANT_SET_RECONCILIATION",
    "OWNER_LOCAL_PENDING_GATE",
    "OWNER_LOCAL_GATE_RELEASE",
    "RECOVERY_EPOCH_COMPLETED",
    "JF10_PREPARE_INTENT_REGISTERED",
    "JF10_PREPARED_PARTICIPANT_REGISTERED",
    "JF10_I_TERMINAL_DECISION_OBSERVED",
    "JF10_STORAGE_PARTICIPANT_RESOLVED",
    "JF10_BRIDGE_RECONCILIATION_RECORDED",
    "C_PROVIDER_OUTCOME_RECORDED",
})

OWNER_HIGH_WATERS_KEYS = {
    "I": frozenset({
        "receipt_issue_high_water",
        "receipt_consume_high_water",
        "permission_epoch",
        "producer_domain_inventory_epoch_ref",
        "registry_snapshot_digest",
        "relevant_entry_set_root",
    }),
    "D": frozenset({
        "producer_registration_high_water",
        "work_item_high_water",
        "attempt_high_water",
        "barrier_generation",
        "barrier_root",
        "forget_fence_generation_high_water",
        "dependency_closure_cursor",
        "dependency_closure_root",
    }),
    "C": frozenset({
        "reservation_high_water",
        "provider_attempt_high_water",
        "provider_outcome_high_water",
        "provider_idempotency_namespace_ref",
        "final_request_boundary_generation",
    }),
}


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


def _fail(message_type: str | None, errors: list[str]) -> dict[str, Any]:
    return {
        "status": "INVALID",
        "message_type": message_type,
        "local_semantics_valid": False,
        "external_authority_status": "UNKNOWN",
        "errors": errors,
        "checked_invariants": [],
    }


def _check_owner_hw(owner_kind: str, hw: Any, context: str, errors: list[str]) -> None:
    expected = OWNER_HIGH_WATERS_KEYS.get(owner_kind)
    if expected is None:
        errors.append(f"{context}: unknown owner_kind {owner_kind!r}")
        return
    if not isinstance(hw, dict):
        errors.append(f"{context}: owner_specific_high_waters must be an object")
        return
    actual = frozenset(hw.keys())
    if actual != expected:
        errors.append(
            f"{context}: owner {owner_kind} high-waters keys mismatch: "
            f"expected {sorted(expected)}, got {sorted(actual)}"
        )


def validate_unified_1_2_17_message(message: dict[str, Any]) -> dict[str, Any]:
    """Validate one Unified 1.2.17 message dict (schema + Phase 1 NFC + cross-field semantics)."""
    if not isinstance(message, dict):
        return _fail(None, ["root message must be an object"])

    mt = message.get("message_type")
    if not isinstance(mt, str) or mt not in UNIFIED_1_2_17_MESSAGE_TYPES:
        return _fail(mt if isinstance(mt, str) else None, [f"unsupported unified 1.2.17 message_type: {mt!r}"])

    errors: list[str] = []
    checked: list[str] = []

    # 1. Dual version axis
    if (
        message.get("schema_id") != BMCP_SCHEMA_ID
        or message.get("schema_version") != BMCP_WIRE_SCHEMA_VERSION
        or message.get("schema_artifact_revision") != BMCP_SCHEMA_ARTIFACT_REVISION
    ):
        errors.append("dual version axis mismatch (require schema_id=bmcp.coc-jf10-unified, schema_version=1.3.0, schema_artifact_revision=1.2.17)")
        return _fail(mt, errors)
    checked.append("dual_version_axis_1_2_17_wire_1_3_0")

    # 2. Draft 2020-12 schema check
    schema_errors = sorted(
        SCHEMA_VALIDATOR.iter_errors(message),
        key=lambda e: list(e.absolute_path),
    )
    if schema_errors:
        return _fail(
            mt,
            [
                f"schema({'/'.join(map(str, e.absolute_path))}): {e.message}"
                for e in schema_errors
            ],
        )
    checked.append("unified_1_2_17_envelope_schema")

    # 3. Full-document Phase 1 NFC strict verification
    try:
        verify_value_phase1_nfc(message)
    except Phase1CanonicalError as exc:
        return _fail(mt, [f"phase1_nfc({exc.code}): {exc}"])
    checked.append("phase1_nfc_strict")

    # 4. Cross-field deterministic semantic checks
    if mt == "COC_RECOVERY_CUTOFF_BATCH":
        if message.get("owner_authority") != "COC":
            errors.append("COC_RECOVERY_CUTOFF_BATCH requires owner_authority == COC")
        snaps = message.get("owner_snapshots")
        if not isinstance(snaps, dict):
            errors.append("owner_snapshots must be an object")
        else:
            for ok in ("I", "D", "C"):
                snap = snaps.get(ok)
                if not isinstance(snap, dict):
                    errors.append(f"missing owner_snapshots[{ok}]")
                else:
                    if snap.get("owner") != ok:
                        errors.append(f"owner_snapshots[{ok}].owner != {ok}")
                    _check_owner_hw(ok, snap.get("owner_specific_high_waters"), f"owner_snapshots[{ok}]", errors)
        total = message.get("manifest_member_count")
        coc_c = message.get("coc_participant_count")
        loc_c = message.get("owner_local_admission_count")
        if not (isinstance(total, int) and isinstance(coc_c, int) and isinstance(loc_c, int) and total == coc_c + loc_c):
            errors.append("manifest_member_count != coc_participant_count + owner_local_admission_count")
        checked.extend(["owner_snapshots_key_owner_and_shape", "manifest_member_count_sum"])

    elif mt == "PARTICIPANT_SET_RECONCILIATION":
        if message.get("owner_authority") != "COC":
            errors.append("PARTICIPANT_SET_RECONCILIATION requires owner_authority == COC")
        total = message.get("manifest_member_count")
        coc_c = message.get("coc_participant_count")
        loc_c = message.get("owner_local_admission_count")
        members = message.get("manifest_members")
        if not (isinstance(total, int) and isinstance(coc_c, int) and isinstance(loc_c, int) and total == coc_c + loc_c):
            errors.append("manifest_member_count != coc_participant_count + owner_local_admission_count")
        if not isinstance(members, list) or len(members) != total:
            errors.append("manifest_members length does not match manifest_member_count")
        else:
            seen: set[tuple[str, ...]] = set()
            obs_coc = 0
            obs_loc = 0
            for idx, m in enumerate(members):
                if not isinstance(m, dict):
                    errors.append(f"manifest_members[{idx}] must be an object")
                    continue
                kind = m.get("member_kind")
                if kind == "COC_PARTICIPANT":
                    obs_coc += 1
                    key = ("COC_PARTICIPANT", str(m.get("participant_intent_ref", "")))
                elif kind == "OWNER_LOCAL_ADMISSION":
                    obs_loc += 1
                    key = ("OWNER_LOCAL_ADMISSION", str(m.get("owner_kind", "")), str(m.get("owner_admission_ref", "")))
                else:
                    errors.append(f"manifest_members[{idx}]: unexpected member_kind {kind!r}")
                    continue
                if key in seen:
                    errors.append(f"duplicate manifest member key: {key}")
                seen.add(key)
            if obs_coc != coc_c or obs_loc != loc_c:
                errors.append(
                    f"member classification counts mismatch: observed (coc={obs_coc}, local={obs_loc}) != declared (coc={coc_c}, local={loc_c})"
                )
        roots = message.get("owner_snapshot_roots")
        if not isinstance(roots, dict) or not all(k in roots for k in ("I", "D", "C")):
            errors.append("owner_snapshot_roots must contain I, D, and C")
        checked.extend(["manifest_member_classification_counts", "manifest_member_unique_key"])

    elif mt == "OWNER_LOCAL_PENDING_GATE":
        ok = message.get("owner_kind")
        oa = message.get("owner_authority")
        if ok not in ("I", "D", "C") or oa != ok:
            errors.append(f"owner_kind ({ok!r}) must match owner_authority ({oa!r})")
        checked.append("owner_kind_matches_owner_authority")

    elif mt == "OWNER_LOCAL_GATE_RELEASE":
        ok = message.get("owner_kind")
        oa = message.get("owner_authority")
        if ok not in ("I", "D", "C") or oa != ok:
            errors.append(f"owner_kind ({ok!r}) must match owner_authority ({oa!r})")
        if message.get("release_type") != "OUTAGE_ADMISSION_RELEASE_ONLY":
            errors.append("release_type must be OUTAGE_ADMISSION_RELEASE_ONLY")
        if isinstance(ok, str):
            _check_owner_hw(ok, message.get("owner_specific_high_waters"), "release", errors)
        checked.extend(["owner_kind_matches_owner_authority", "owner_specific_high_waters_shape"])

    elif mt == "RECOVERY_EPOCH_COMPLETED":
        if message.get("owner_authority") != "COC":
            errors.append("RECOVERY_EPOCH_COMPLETED requires owner_authority == COC")
        refs = message.get("owner_release_refs")
        if not isinstance(refs, list) or not refs or len(set(refs)) != len(refs):
            errors.append("owner_release_refs must be a non-empty list of unique refs")
        checked.append("owner_release_refs_unique")

    elif mt == "JF10_PREPARE_INTENT_REGISTERED":
        if message.get("owner_authority") != "COC":
            errors.append("JF10_PREPARE_INTENT_REGISTERED requires owner_authority == COC")
        checked.append("jf10_prepare_intent_invariants")

    elif mt == "JF10_PREPARED_PARTICIPANT_REGISTERED":
        if message.get("owner_authority") != "COC":
            errors.append("JF10_PREPARED_PARTICIPANT_REGISTERED requires owner_authority == COC")
        checked.append("jf10_prepared_participant_invariants")

    elif mt == "JF10_I_TERMINAL_DECISION_OBSERVED":
        if message.get("owner_authority") != "COC":
            errors.append("JF10_I_TERMINAL_DECISION_OBSERVED requires owner_authority == COC")
        if message.get("i_terminal_outcome") == "COMMIT_WON" and not message.get("receipt_consumption_proof_ref"):
            errors.append("COMMIT_WON requires non-empty receipt_consumption_proof_ref")
        checked.append("jf10_i_terminal_decision_invariants")

    elif mt == "JF10_STORAGE_PARTICIPANT_RESOLVED":
        if message.get("owner_authority") != "COC":
            errors.append("JF10_STORAGE_PARTICIPANT_RESOLVED requires owner_authority == COC")
        outcome = message.get("storage_resolution_outcome")
        if outcome == "COMMITTED":
            if not message.get("publication_receipt_ref") or "nonpublication_proof_ref" in message:
                errors.append("COMMITTED requires publication_receipt_ref and forbids nonpublication_proof_ref")
        elif outcome == "ROLLED_BACK":
            if not message.get("nonpublication_proof_ref") or "publication_receipt_ref" in message:
                errors.append("ROLLED_BACK requires nonpublication_proof_ref and forbids publication_receipt_ref")
        checked.append("jf10_storage_resolution_outcome_binding")

    elif mt == "JF10_BRIDGE_RECONCILIATION_RECORDED":
        if message.get("owner_authority") != "COC":
            errors.append("JF10_BRIDGE_RECONCILIATION_RECORDED requires owner_authority == COC")
        if message.get("reconciliation_state") == "RECONCILED_TERMINAL":
            for req_ref in (
                "i_terminal_decision_ref",
                "storage_resolution_proof_ref",
                "d_barrier_evidence_ref",
                "c_provider_outcome_ref",
            ):
                if not message.get(req_ref):
                    errors.append(f"RECONCILED_TERMINAL requires non-empty {req_ref}")
        checked.append("jf10_bridge_reconciliation_invariants")

    elif mt == "C_PROVIDER_OUTCOME_RECORDED":
        if message.get("owner_authority") != "C":
            errors.append("C_PROVIDER_OUTCOME_RECORDED requires owner_authority == C")
        try:
            seq = int(message["owner_local_sequence"])
            hw = int(message["owner_high_water"])
            if seq > hw:
                errors.append("owner_local_sequence exceeds owner_high_water")
        except (KeyError, TypeError, ValueError):
            errors.append("owner_local_sequence and owner_high_water must be decimal strings")
        intent = message.get("coc_participant_intent_ref")
        reservation = message.get("participant_reservation_ref")
        absence = message.get("coc_absence_reason")
        if intent is None:
            if reservation is not None or not absence:
                errors.append("null coc_participant_intent_ref requires null reservation and coc_absence_reason")
        else:
            if not reservation or absence is not None:
                errors.append("non-null coc_participant_intent_ref requires participant_reservation_ref and no coc_absence_reason")
        checked.append("c_provider_outcome_sequence_and_coc_binding")

    if errors:
        return _fail(mt, errors)

    return {
        "status": "LOCAL_SEMANTICS_VALID",
        "message_type": mt,
        "local_semantics_valid": True,
        "external_authority_status": "UNKNOWN",
        "errors": [],
        "checked_invariants": checked,
    }


def validate_raw_unified_1_2_17_message(raw: bytes | str) -> dict[str, Any]:
    try:
        msg = parse_strict_json(raw)
    except Exception as exc:
        return _fail(None, [f"strict JSON parse failed: {type(exc).__name__}: {exc}"])
    return validate_unified_1_2_17_message(msg)
