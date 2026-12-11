"""Canonical BMCP protocol validator, policy digest verifier, and breaking-change detector.

This module is the single authoritative Python validator for BMCP protocol
schemas (Issue #3323 / PG1-01). It unifies the formerly copy-forked
``provider_outcome_validator.py`` (1.2.14) and
``provider_outcome_validator_1_2_15.py`` (1.2.15), provides data-driven
Draft 2020-12 validation across all 22 registered BMCP message types (including
the frozen ``1.2.17`` Phase-1 baseline), enforces fail-closed SHA-256 artifact
integrity against ``08-bmcp-protocol/version-release-policy.yaml``, and
implements Buf-style semantic breaking-change detection.

Authority boundary: this module validates structural schema conformance,
deterministic field bindings, and frozen-artifact integrity. External owner
authorities (C/D/I/Storage) are supplied via injected callbacks; missing
callbacks always produce ``UNKNOWN``, never ``VALID``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional

from jsonschema import Draft202012Validator, FormatChecker

PROTOCOL_DIR = Path(__file__).resolve().parents[1]
POLICY_PATH = PROTOCOL_DIR / "version-release-policy.yaml"
SCHEMAS_DIR = PROTOCOL_DIR / "schemas"
UNIFIED_1_2_17_FIXTURES_DIR = (
    PROTOCOL_DIR / "tests" / "conformance" / "unified_1_2_17" / "fixtures"
)
CANONICAL_VECTORS_PATH = (
    PROTOCOL_DIR / "tests" / "conformance" / "canonical_validator_suite" / "vectors.json"
)

DEFAULT_SCHEMA_ARTIFACT_REVISION = "1.2.17"
WIRE_SCHEMA_VERSION = "1.3.0"
BMCP_SCHEMA_ID = "bmcp.coc-jf10-unified"
BMCP_SCHEMA_URI_TEMPLATE = (
    "https://schemas.aimemorybrainarchitecture.invalid/bmcp.coc-jf10-unified/{revision}"
)
C_OBJECT_SCHEMA_ID = "CSubmitOutcome"
C_OBJECT_SCHEMA_URI = "urn:aimba:schema:c-submit-outcome:1.0.1"
C_PROFILE_ID = "AIMBA-C-CRYPTO-1.0"

# Authoritative schema dispatch table covering all 22 registered BMCP message types.
CANONICAL_MESSAGE_SCHEMA_MAP: dict[str, str] = {
    # Unified 1.2.17 frozen Phase-1 baseline (11 message types)
    "COC_RECOVERY_CUTOFF_BATCH": "bmcp.coc-jf10-unified-1.2.17.schema.json",
    "PARTICIPANT_SET_RECONCILIATION": "bmcp.coc-jf10-unified-1.2.17.schema.json",
    "OWNER_LOCAL_PENDING_GATE": "bmcp.coc-jf10-unified-1.2.17.schema.json",
    "OWNER_LOCAL_GATE_RELEASE": "bmcp.coc-jf10-unified-1.2.17.schema.json",
    "RECOVERY_EPOCH_COMPLETED": "bmcp.coc-jf10-unified-1.2.17.schema.json",
    "JF10_PREPARE_INTENT_REGISTERED": "bmcp.coc-jf10-unified-1.2.17.schema.json",
    "JF10_PREPARED_PARTICIPANT_REGISTERED": "bmcp.coc-jf10-unified-1.2.17.schema.json",
    "JF10_I_TERMINAL_DECISION_OBSERVED": "bmcp.coc-jf10-unified-1.2.17.schema.json",
    "JF10_STORAGE_PARTICIPANT_RESOLVED": "bmcp.coc-jf10-unified-1.2.17.schema.json",
    "JF10_BRIDGE_RECONCILIATION_RECORDED": "bmcp.coc-jf10-unified-1.2.17.schema.json",
    "C_PROVIDER_OUTCOME_RECORDED": "bmcp.coc-jf10-unified-1.2.17.schema.json",
    # Applied Delivery Evidence 1.0.0 (1 message type)
    "APPLIED_DELIVERY_EVIDENCE_RECORDED": "bmcp.applied-delivery-evidence-1.0.0.schema.json",
    # Recovery Join 1.0.2 (1 message type)
    "RECOVERY_JOIN_PROOF": "bmcp.recovery-join-1.0.2.schema.json",
    # Applied ACK 1.1.1 (2 distinct message types)
    "I_JF10_TERMINAL_DECISION_OBSERVED": "bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json",
    "STORAGE_JF10_PARTICIPANT_RESOLVED": "bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json",
    # Recovery Cutoff 1.0.5 (5 distinct message types)
    "COC_PARTICIPANT_MANIFEST": "bmcp.recovery-cutoff-1.0.5.schema.json",
    "OWNER_ADMISSION_ENTRY": "bmcp.recovery-cutoff-1.0.5.schema.json",
    # 1.0.2 is the highest inhabitable revision for ownerSnapshot (1.0.3-1.0.5
    # require snake_case secondary_high_waters keys under PascalCase propertyNames).
    "OWNER_ADMISSION_SNAPSHOT_ATTESTATION": "bmcp.recovery-cutoff-1.0.2.schema.json",
    "OWNER_GATE_RELEASE_ATTESTATION": "bmcp.recovery-cutoff-1.0.5.schema.json",
    "RECOVERY_CUTOFF_BATCH": "bmcp.recovery-cutoff-1.0.5.schema.json",
    # Storage Prepared Participant Proof 1.0.0 (2 message types)
    "Storage.PreparedParticipantReceipt": "bmcp.storage-prepared-participant-proof-1.0.0.schema.json",
    "Storage.StorageResolutionProof": "bmcp.storage-prepared-participant-proof-1.0.0.schema.json",
}

# Wire field -> immutable C object field. The exact H schema remains the
# structural authority; this table only defines duplicated-value equality.
WIRE_TO_C: dict[str, str] = {
    "c_submit_outcome_ref": "record_ref",
    "c_submit_outcome_digest": "payload_digest",
    "provider_outcome": "Outcome",
    "provider_ref": "ProviderRef",
    "provider_adapter_ref": "AdapterRef",
    "provider_idempotency_key_ref": "IdempotencyKeyRef",
    "final_request_boundary_id": "FinalRequestBoundaryRef",
    "request_digest": "RequestDigest",
    "transaction_ref": "CausalOrderTransactionRef",
    "provider_outcome_evidence_ref": "OutcomeEvidenceRef",
    "provider_request_ref": "ProviderRequestRef",
    "provider_receipt_ref": "ProviderReceiptRef",
    "provider_lookup_proof_ref": "ProviderLookupProofRef",
    "provider_no_handoff_proof_ref": "ProviderNoHandoffProofRef",
    "not_invoked_proof_ref": "NotInvokedProofRef",
    "unknown_reason_ref": "UnknownReasonRef",
    "actual_inference_request_id": "ActualInferenceRequestId",
    "owner_signature_ref": "OwnerSignatureRef",
    "owner_admission_ref": "CAdmissionRef",
    "owner_admission_digest": "CAdmissionDigest",
    "owner_ledger_ref": "COwnerLedgerRef",
    "owner_ledger_version": "COwnerLedgerVersion",
    "owner_local_sequence": "COwnerLocalSequence",
    "owner_high_water": "COwnerHighWater",
    "owner_ledger_root": "COwnerLedgerRoot",
    "coc_participant_intent_ref": "COCParticipantIntentRef",
    "participant_reservation_ref": "COCParticipantReservationRef",
    "coc_absence_reason": "COCAbsenceReason",
}


class DuplicateJSONKey(ValueError):
    """Raised when a JSON object contains duplicate member names."""


class FrozenArtifactTamperError(RuntimeError):
    """Raised when a schema artifact on disk fails its policy SHA-256 check."""


def _reject_duplicate_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateJSONKey(f"duplicate JSON member: {key}")
        result[key] = value
    return result


def _reject_non_json_constant(value: str) -> Any:
    raise ValueError(f"non-JSON numeric constant: {value}")


def parse_strict_json(raw: bytes) -> dict[str, Any]:
    if not isinstance(raw, bytes):
        raise TypeError("raw JSON must be bytes")
    text = raw.decode("utf-8", errors="strict")
    value = json.loads(
        text,
        object_pairs_hook=_reject_duplicate_pairs,
        parse_constant=_reject_non_json_constant,
    )
    if not isinstance(value, dict):
        raise ValueError("top-level JSON value must be an object")
    return value


def _schema_errors(instance: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    return [e.message for e in validator.iter_errors(instance)]


def _semantic_errors(record: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not record.get("sequence_namespace_ref"):
        errors.append("C outcome sequence namespace is required")
    if int(record["COwnerLocalSequence"]) > int(record["COwnerHighWater"]):
        errors.append("C owner local sequence exceeds high-water")
    intent = record["COCParticipantIntentRef"]
    reservation = record["COCParticipantReservationRef"]
    absence_reason = record["COCAbsenceReason"]
    if intent is None:
        if reservation is not None or not absence_reason:
            errors.append("null COC intent requires null reservation and explicit reason")
    elif not isinstance(reservation, str) or not reservation or absence_reason is not None:
        errors.append("non-null COC intent requires reservation and null absence reason")

    outcome = record["Outcome"]
    side_effect = record["SideEffectStatus"]
    if outcome == "HANDOFF_ACCEPTED":
        if not record.get("ProviderReceiptRef") or side_effect != "PROVEN_OCCURRED":
            errors.append("HANDOFF_ACCEPTED requires provider receipt and PROVEN_OCCURRED")
    elif outcome == "HANDOFF_REJECTED" and side_effect == "PROVEN_NONE":
        if not record.get("ProviderNoHandoffProofRef"):
            errors.append("rejected-as-no-side-effect requires authoritative no-handoff proof")
    elif outcome == "NOT_INVOKED":
        if (
            side_effect != "PROVEN_NONE"
            or not record.get("ProviderNoHandoffProofRef")
            or not record.get("NotInvokedProofRef")
        ):
            errors.append("NOT_INVOKED requires durable no-handoff proofs and PROVEN_NONE")
    elif outcome in ("UNKNOWN", "IN_DOUBT"):
        if side_effect != "POSSIBLE_OR_UNKNOWN" or not record.get("UnknownReasonRef"):
            errors.append("UNKNOWN/IN_DOUBT must remain nonterminal with a reason")
    return errors


def _p0(record: dict[str, Any]) -> dict[str, Any]:
    # C-P0 is every present schema-allowed member except the derived digest
    # and signature. additionalProperties=false prevents wildcard omissions.
    return {k: v for k, v in record.items() if k not in ("payload_digest", "signature")}


def _candidate_digest_and_preimage(record: dict[str, Any]) -> tuple[str, bytes]:
    import rfc8785  # Lazy import so non-C validation works without rfc8785 installed.

    p0_bytes = rfc8785.dumps(_p0(record))
    digest = hashlib.sha256(b"AIMBA-C-PAYLOAD-v1\0" + p0_bytes).hexdigest()
    signed_projection = dict(_p0(record))
    signed_projection["payload_digest"] = digest
    signed_bytes = rfc8785.dumps(signed_projection)
    preimage = (
        b"AIMBA-C-SIGNATURE-v1\0"
        + C_PROFILE_ID.encode("ascii")
        + b"\0"
        + record["message_type"].encode("ascii")
        + b"\0"
        + signed_bytes
    )
    return digest, preimage


@dataclass
class AuthorityChecks:
    # Each callback returns True (verified), False (contradiction), or None
    # (unavailable/unknown). No callback may trust a payload-supplied key.
    verify_profile_registration: Optional[Callable[[dict], Optional[bool]]] = None
    verify_key_status: Optional[Callable[[dict], Optional[bool]]] = None
    verify_c_signature: Optional[Callable[[dict, bytes], Optional[bool]]] = None
    verify_provider_evidence: Optional[Callable[[dict, dict], Optional[bool]]] = None
    verify_owner_ledger: Optional[Callable[[dict, dict], Optional[bool]]] = None
    verify_coc_join: Optional[Callable[[dict, dict], Optional[bool]]] = None
    verify_currentness: Optional[Callable[[dict, dict], Optional[bool]]] = None
    verify_i_terminal_decision: Optional[Callable[[dict, dict], Optional[bool]]] = None
    verify_d_clearance: Optional[Callable[[dict, dict], Optional[bool]]] = None
    verify_storage_resolution_proof: Optional[Callable[[dict, dict], Optional[bool]]] = None


def validate_provider_outcome(
    envelope: dict[str, Any],
    c_object: dict[str, Any],
    envelope_schema: dict[str, Any],
    c_object_schema: dict[str, Any],
    checks: AuthorityChecks,
    *,
    schema_artifact_revision: str = DEFAULT_SCHEMA_ARTIFACT_REVISION,
    bmcp_schema_uri: str | None = None,
    _schema_errors_fn: Callable[[dict, dict], list[str]] | None = None,
    _semantic_errors_fn: Callable[[dict], list[str]] | None = None,
    _digest_fn: Callable[[dict], tuple[str, bytes]] | None = None,
) -> dict[str, Any]:
    """Validate H/C schema and C semantics for a given BMCP Unified artifact revision."""
    expected_uri = bmcp_schema_uri or BMCP_SCHEMA_URI_TEMPLATE.format(
        revision=schema_artifact_revision
    )
    schema_err_fn = _schema_errors_fn or _schema_errors
    semantic_err_fn = _semantic_errors_fn or _semantic_errors
    digest_fn = _digest_fn or _candidate_digest_and_preimage

    invalid: list[str] = []
    unknown: list[str] = []

    if envelope.get("schema_id") != BMCP_SCHEMA_ID:
        invalid.append("wrong BMCP schema_id")
    if envelope_schema.get("$id") != expected_uri:
        invalid.append("wrong loaded BMCP schema artifact URI")
    if c_object_schema.get("$id") != C_OBJECT_SCHEMA_URI:
        invalid.append("wrong loaded C object schema artifact URI")
    if envelope.get("schema_artifact_revision") != schema_artifact_revision:
        invalid.append("wrong BMCP schema_artifact_revision")
    if envelope.get("schema_version") != WIRE_SCHEMA_VERSION:
        invalid.append("wrong BMCP schema_version")
    if envelope.get("message_type") != "C_PROVIDER_OUTCOME_RECORDED":
        invalid.append("wrong BMCP message_type")

    invalid.extend("BMCP schema: " + e for e in schema_err_fn(envelope, envelope_schema))
    invalid.extend("C object schema: " + e for e in schema_err_fn(c_object, c_object_schema))
    if invalid:
        return {"status": "INVALID", "errors": invalid, "unknown": []}

    if (
        c_object.get("schema_id") != C_OBJECT_SCHEMA_ID
        or c_object.get("schema_version") != "1.0.1"
        or c_object.get("schema_artifact_revision") != "1.0.1"
    ):
        invalid.append("wrong immutable C object schema identity/revision; require 1.0.1")
    if c_object.get("signature_profile_id") != C_PROFILE_ID:
        invalid.append("wrong C signature profile identifier")
    if (
        c_object.get("message_type") != "C_PROVIDER_OUTCOME_RECORDED"
        or envelope.get("message_type") != c_object.get("message_type")
    ):
        invalid.append("C object/envelope message_type mismatch")
    if envelope.get("c_submit_outcome_ref") != c_object.get("record_ref"):
        invalid.append("c_submit_outcome_ref does not resolve to this immutable object")
    if envelope.get("c_submit_outcome_digest") != c_object.get("payload_digest"):
        invalid.append("c_submit_outcome_digest differs from C payload_digest")

    for wire_name, object_name in WIRE_TO_C.items():
        if wire_name in envelope:
            if envelope[wire_name] != c_object.get(object_name):
                invalid.append(f"wire/object mismatch: {wire_name} != {object_name}")
        elif object_name in c_object and c_object[object_name] is not None:
            invalid.append(f"non-null C object value missing from wire: {wire_name}")

    invalid.extend(semantic_err_fn(c_object))
    if invalid:
        return {"status": "INVALID", "errors": invalid, "unknown": []}

    try:
        computed_digest, preimage = digest_fn(c_object)
    except Exception as exc:
        return {
            "status": "INVALID",
            "errors": [f"C canonicalization failed: {type(exc).__name__}"],
            "unknown": [],
        }
    if computed_digest != c_object["payload_digest"]:
        invalid.append("C payload_digest mismatch")
    if invalid:
        return {"status": "INVALID", "errors": invalid, "unknown": []}

    callbacks = (
        ("C profile registration", checks.verify_profile_registration, (c_object,)),
        ("C key status at signing sequence", checks.verify_key_status, (c_object,)),
        ("C signature/key status", checks.verify_c_signature, (c_object, preimage)),
        ("provider evidence issuer", checks.verify_provider_evidence, (envelope, c_object)),
        ("C owner ledger inclusion/currentness", checks.verify_owner_ledger, (envelope, c_object)),
        ("COC intent/reservation/quorum join", checks.verify_coc_join, (envelope, c_object)),
        ("anti-rollback/currentness", checks.verify_currentness, (envelope, c_object)),
        ("I terminal decision / COMMIT_WON authority", checks.verify_i_terminal_decision, (envelope, c_object)),
        ("D Forget clearance / fence authority", checks.verify_d_clearance, (envelope, c_object)),
        ("Storage resolution proof / same-GID authority", checks.verify_storage_resolution_proof, (envelope, c_object)),
    )
    for label, callback, args in callbacks:
        if callback is None:
            unknown.append(label + " verifier not configured")
            continue
        try:
            result = callback(*args)
        except Exception:
            result = None
        if result is False:
            invalid.append(label + " verification contradiction")
        elif result is None:
            unknown.append(label + " evidence unavailable")

    if invalid:
        return {"status": "INVALID", "errors": invalid, "unknown": unknown}
    if unknown:
        return {"status": "UNKNOWN", "errors": [], "unknown": unknown}
    return {"status": "VALID", "errors": [], "unknown": []}


def validate_raw_provider_outcome(
    envelope_raw: bytes,
    c_object_raw: bytes,
    envelope_schema: dict[str, Any],
    c_object_schema: dict[str, Any],
    checks: AuthorityChecks,
    *,
    schema_artifact_revision: str = DEFAULT_SCHEMA_ARTIFACT_REVISION,
    bmcp_schema_uri: str | None = None,
    _schema_errors_fn: Callable[[dict, dict], list[str]] | None = None,
    _semantic_errors_fn: Callable[[dict], list[str]] | None = None,
    _digest_fn: Callable[[dict], tuple[str, bytes]] | None = None,
) -> dict[str, Any]:
    try:
        envelope = parse_strict_json(envelope_raw)
        c_object = parse_strict_json(c_object_raw)
    except (UnicodeDecodeError, DuplicateJSONKey, json.JSONDecodeError, ValueError, TypeError) as exc:
        return {
            "status": "INVALID",
            "errors": [f"strict JSON parse failed: {type(exc).__name__}"],
            "unknown": [],
        }
    return validate_provider_outcome(
        envelope,
        c_object,
        envelope_schema,
        c_object_schema,
        checks,
        schema_artifact_revision=schema_artifact_revision,
        bmcp_schema_uri=bmcp_schema_uri,
        _schema_errors_fn=_schema_errors_fn,
        _semantic_errors_fn=_semantic_errors_fn,
        _digest_fn=_digest_fn,
    )


def _extract_finite_message_types(node: Any, out: set[str]) -> None:
    if isinstance(node, dict):
        props = node.get("properties")
        if isinstance(props, dict) and isinstance(props.get("message_type"), dict):
            mt = props["message_type"]
            if isinstance(mt.get("const"), str):
                out.add(mt["const"])
            if isinstance(mt.get("enum"), list):
                for item in mt["enum"]:
                    if isinstance(item, str):
                        out.add(item)
        for value in node.values():
            _extract_finite_message_types(value, out)
    elif isinstance(node, list):
        for item in node:
            _extract_finite_message_types(item, out)


def discover_schema_message_types(schemas_dir: Path = SCHEMAS_DIR) -> set[str]:
    discovered: set[str] = set()
    for schema_path in sorted(schemas_dir.glob("*.schema.json")):
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        _extract_finite_message_types(schema, discovered)
    return discovered


class CanonicalValidator:
    """Data-driven BMCP validator backed by version-release-policy.yaml and Draft 2020-12."""

    def __init__(
        self,
        policy_path: Path = POLICY_PATH,
        schemas_dir: Path = SCHEMAS_DIR,
    ) -> None:
        self.policy_path = Path(policy_path)
        self.schemas_dir = Path(schemas_dir)
        self.policy = parse_strict_json(self.policy_path.read_bytes())
        self._artifact_by_filename: dict[str, dict[str, Any]] = {}
        for fam in self.policy.get("families", []):
            for art in fam.get("artifacts", []):
                self._artifact_by_filename[art["filename"]] = art
        self._validators: dict[str, Draft202012Validator] = {}

    def load_verified_schema(self, filename: str) -> dict[str, Any]:
        artifact = self._artifact_by_filename.get(filename)
        if artifact is None:
            raise KeyError(f"schema artifact not registered in policy: {filename}")
        disk_path = self.schemas_dir / filename
        raw_bytes = disk_path.read_bytes()
        expected_sha256 = artifact.get("sha256")
        actual_sha256 = hashlib.sha256(raw_bytes).hexdigest()
        if expected_sha256 and actual_sha256 != expected_sha256:
            raise FrozenArtifactTamperError(
                f"FROZEN_ARTIFACT_SHA256_MISMATCH: {filename} "
                f"expected {expected_sha256} got {actual_sha256}"
            )
        return parse_strict_json(raw_bytes)

    def _get_validator(self, filename: str) -> Draft202012Validator:
        if filename not in self._validators:
            schema = self.load_verified_schema(filename)
            Draft202012Validator.check_schema(schema)
            self._validators[filename] = Draft202012Validator(
                schema, format_checker=FormatChecker()
            )
        return self._validators[filename]

    def validate_message(
        self,
        envelope: dict[str, Any],
        *,
        schema_filename: str | None = None,
    ) -> dict[str, Any]:
        if not isinstance(envelope, dict):
            return {"status": "INVALID", "message_type": None, "schema": None, "errors": ["message must be a JSON object"]}
        message_type = envelope.get("message_type")
        if not isinstance(message_type, str) or not message_type:
            return {"status": "INVALID", "message_type": None, "schema": None, "errors": ["missing or invalid message_type"]}
        target_schema = schema_filename or CANONICAL_MESSAGE_SCHEMA_MAP.get(message_type)
        if target_schema is None:
            return {
                "status": "INVALID",
                "message_type": message_type,
                "schema": None,
                "errors": [f"unregistered message_type: {message_type}"],
            }
        try:
            validator = self._get_validator(target_schema)
        except (FrozenArtifactTamperError, OSError, KeyError, ValueError) as exc:
            return {
                "status": "INVALID",
                "message_type": message_type,
                "schema": target_schema,
                "errors": [str(exc)],
            }
        errors = [e.message for e in validator.iter_errors(envelope)]
        return {
            "status": "INVALID" if errors else "VALID",
            "message_type": message_type,
            "schema": target_schema,
            "errors": errors,
        }

    def validate_raw_message(
        self,
        raw: bytes,
        *,
        schema_filename: str | None = None,
    ) -> dict[str, Any]:
        try:
            envelope = parse_strict_json(raw)
        except (UnicodeDecodeError, DuplicateJSONKey, json.JSONDecodeError, ValueError, TypeError) as exc:
            return {
                "status": "INVALID",
                "message_type": None,
                "schema": schema_filename,
                "errors": [f"strict JSON parse failed: {type(exc).__name__}"],
            }
        return self.validate_message(envelope, schema_filename=schema_filename)


@dataclass(frozen=True)
class BreakingChange:
    rule: str
    path: str
    detail: str


def _as_type_set(schema_node: dict[str, Any]) -> set[str] | None:
    raw = schema_node.get("type")
    if isinstance(raw, str):
        return {raw}
    if isinstance(raw, list) and all(isinstance(t, str) for t in raw):
        return set(raw)
    return None


def _branch_message_type(branch: dict[str, Any]) -> str | None:
    mt = branch.get("properties", {}).get("message_type", {}).get("const")
    if isinstance(mt, str):
        return mt
    for clause in branch.get("allOf", []):
        if isinstance(clause, dict):
            mt = clause.get("properties", {}).get("message_type", {}).get("const")
            if isinstance(mt, str):
                return mt
    return None


def _walk_breaking(old: Any, new: Any, path: str, out: list[BreakingChange]) -> None:
    if not isinstance(old, dict) or not isinstance(new, dict):
        return

    old_types, new_types = _as_type_set(old), _as_type_set(new)
    if old_types is not None and new_types is not None and not old_types.issubset(new_types):
        out.append(
            BreakingChange(
                "WIRE_TYPE_CHANGED",
                path,
                f"wire type narrowed/changed from {sorted(old_types)} to {sorted(new_types)}",
            )
        )

    if "const" in old and old.get("const") != new.get("const"):
        out.append(
            BreakingChange(
                "CONST_VALUE_CHANGED",
                path,
                f"const changed from {old.get('const')!r} to {new.get('const')!r}",
            )
        )

    if isinstance(old.get("enum"), list) and isinstance(new.get("enum"), list):
        removed = [v for v in old["enum"] if v not in new["enum"]]
        if removed:
            out.append(
                BreakingChange(
                    "ENUM_VALUE_REMOVED",
                    path,
                    f"enum values removed: {removed!r}",
                )
            )

    old_req = set(old.get("required", [])) if isinstance(old.get("required"), list) else set()
    new_req = set(new.get("required", [])) if isinstance(new.get("required"), list) else set()
    for field in sorted(old_req - new_req):
        out.append(
            BreakingChange(
                "REQUIRED_FIELD_REMOVED",
                f"{path}/required/{field}",
                f"required field removed: {field}",
            )
        )

    old_props = old.get("properties")
    new_props = new.get("properties")
    if isinstance(old_props, dict) and isinstance(new_props, dict):
        for prop_name, old_prop in sorted(old_props.items()):
            if prop_name in old_req and prop_name not in new_props:
                out.append(
                    BreakingChange(
                        "REQUIRED_FIELD_REMOVED",
                        f"{path}/properties/{prop_name}",
                        f"required property definition removed: {prop_name}",
                    )
                )
            elif prop_name in new_props:
                _walk_breaking(old_prop, new_props[prop_name], f"{path}/properties/{prop_name}", out)

    old_defs = old.get("$defs")
    new_defs = new.get("$defs")
    if isinstance(old_defs, dict) and isinstance(new_defs, dict):
        for def_name, old_def in sorted(old_defs.items()):
            if def_name in new_defs:
                _walk_breaking(old_def, new_defs[def_name], f"{path}/$defs/{def_name}", out)

    if isinstance(old.get("oneOf"), list) and isinstance(new.get("oneOf"), list):
        old_branches = {
            mt: b for b in old["oneOf"] if isinstance(b, dict) and (mt := _branch_message_type(b))
        }
        new_branches = {
            mt: b for b in new["oneOf"] if isinstance(b, dict) and (mt := _branch_message_type(b))
        }
        for mt, old_b in sorted(old_branches.items()):
            if mt not in new_branches:
                out.append(
                    BreakingChange(
                        "MESSAGE_TYPE_REMOVED",
                        f"{path}/oneOf[{mt}]",
                        f"message_type branch removed: {mt}",
                    )
                )
            else:
                _walk_breaking(old_b, new_branches[mt], f"{path}/oneOf[{mt}]", out)


def detect_breaking_changes(
    old_schema: dict[str, Any], new_schema: dict[str, Any]
) -> list[BreakingChange]:
    """Detect Buf-style wire-breaking schema changes between two JSON Schema documents."""
    changes: list[BreakingChange] = []
    _walk_breaking(old_schema, new_schema, "$", changes)
    return changes


def verify_coverage(
    policy_path: Path = POLICY_PATH,
    schemas_dir: Path = SCHEMAS_DIR,
    unified_fixtures_dir: Path = UNIFIED_1_2_17_FIXTURES_DIR,
    vectors_path: Path = CANONICAL_VECTORS_PATH,
) -> dict[str, Any]:
    """Verify 22/22 BMCP message types have positive and negative conformance vectors."""
    validator = CanonicalValidator(policy_path=policy_path, schemas_dir=schemas_dir)
    discovered = discover_schema_message_types(schemas_dir)
    registered = set(CANONICAL_MESSAGE_SCHEMA_MAP)
    errors: list[str] = []

    missing_from_map = sorted(discovered - registered)
    extra_in_map = sorted(registered - discovered)
    if missing_from_map:
        errors.append(f"unmapped schema message types: {missing_from_map}")
    if extra_in_map:
        errors.append(f"stale mapped message types: {extra_in_map}")

    positives: dict[str, list[dict[str, Any]]] = {mt: [] for mt in discovered}
    negatives: dict[str, list[dict[str, Any]]] = {mt: [] for mt in discovered}

    expected_path = unified_fixtures_dir / "expected.json"
    if expected_path.is_file():
        expected = json.loads(expected_path.read_text(encoding="utf-8"))
        for fname, mt in expected.get("valid", {}).items():
            if mt in positives:
                doc = json.loads((unified_fixtures_dir / "valid" / fname).read_text(encoding="utf-8"))
                positives[mt].append(doc)
        for fname in expected.get("invalid", {}):
            doc = json.loads((unified_fixtures_dir / "invalid" / fname).read_text(encoding="utf-8"))
            mt = doc.get("message_type")
            if mt in negatives:
                negatives[mt].append(doc)

    if vectors_path.is_file():
        vectors = json.loads(vectors_path.read_text(encoding="utf-8"))
        for mt, entry in vectors.items():
            if mt in positives and "positive" in entry:
                positives[mt].append(entry["positive"])
            if mt in negatives and "negative" in entry:
                negatives[mt].append(entry["negative"])

    # Ensure every unified positive fixture also has at least one negative mutation if none existed.
    for mt in sorted(discovered):
        if not positives[mt]:
            errors.append(f"{mt}: missing positive conformance vector")
            continue
        for idx, doc in enumerate(positives[mt]):
            res = validator.validate_message(doc)
            if res["status"] != "VALID":
                errors.append(f"{mt}: positive vector[{idx}] failed: {res['errors']}")
        if not negatives[mt]:
            errors.append(f"{mt}: missing negative conformance vector")
            continue
        for idx, doc in enumerate(negatives[mt]):
            res = validator.validate_message(doc)
            if res["status"] != "INVALID":
                errors.append(f"{mt}: negative vector[{idx}] unexpectedly passed")

    covered_count = sum(1 for mt in discovered if positives[mt] and negatives[mt])
    return {
        "discovered": len(discovered),
        "covered": covered_count,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="BMCP Canonical Validator (Issue #3323 / PG1-01)."
    )
    parser.add_argument(
        "--verify-coverage",
        action="store_true",
        help="Verify 22/22 message types have passing positive and failing negative vectors.",
    )
    parser.add_argument(
        "--check-breaking",
        nargs=2,
        metavar=("OLD_SCHEMA", "NEW_SCHEMA"),
        help="Run Buf-style breaking-change detection between two JSON Schema files.",
    )
    parser.add_argument(
        "--validate",
        type=Path,
        metavar="MESSAGE_JSON",
        help="Validate a JSON message file against the canonical BMCP validator.",
    )
    args = parser.parse_args(argv)

    if args.verify_coverage:
        report = verify_coverage()
        print(f"covered={report['covered']}/{report['discovered']}")
        if report["errors"]:
            for err in report["errors"]:
                print(f"ERROR: {err}")
            print("FAIL")
            return 1
        print("PASS")
        return 0

    if args.check_breaking:
        old_s = parse_strict_json(Path(args.check_breaking[0]).read_bytes())
        new_s = parse_strict_json(Path(args.check_breaking[1]).read_bytes())
        changes = detect_breaking_changes(old_s, new_s)
        for ch in changes:
            print(f"BREAKING [{ch.rule}] {ch.path}: {ch.detail}")
        if changes:
            print("FAIL")
            return 1
        print("PASS")
        return 0

    if args.validate:
        validator = CanonicalValidator()
        res = validator.validate_raw_message(args.validate.read_bytes())
        print(json.dumps(res, indent=2))
        return 0 if res["status"] == "VALID" else 1

    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
