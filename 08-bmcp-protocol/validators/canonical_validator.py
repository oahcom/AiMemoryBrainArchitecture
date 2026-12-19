"""Canonical data-driven BMCP validator, breaking-change detector, and coverage gate.

Consolidates per-version provider_outcome_validator*.py forks into a single
data-driven validator backed by 08-bmcp-protocol/version-release-policy.yaml
and JSON Schema Draft 2020-12 schemas in 08-bmcp-protocol/schemas/.

This module does NOT authenticate the outer BMCP envelope, transport principal,
channel binding, or message replay on its own. Production ingress MUST pass
envelope_auth_validator.py / gateway_attestation_validator.py and supply real
owner-authority verifiers.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional

import rfc8785
from jsonschema import Draft202012Validator, FormatChecker


PROTOCOL_DIR = Path(__file__).resolve().parents[1]
POLICY_PATH = PROTOCOL_DIR / "version-release-policy.yaml"
SCHEMAS_DIR = PROTOCOL_DIR / "schemas"

SCHEMA_ARTIFACT_REVISION = "1.2.17"
WIRE_SCHEMA_VERSION = "1.3.0"
BMCP_SCHEMA_ID = "bmcp.coc-jf10-unified"
BMCP_SCHEMA_URI = "https://schemas.aimemorybrainarchitecture.invalid/bmcp.coc-jf10-unified/1.2.17"
C_OBJECT_SCHEMA_ID = "CSubmitOutcome"
C_OBJECT_SCHEMA_URI = "urn:aimba:schema:c-submit-outcome:1.0.1"
C_PROFILE_ID = "AIMBA-C-CRYPTO-1.0"

WIRE_TO_C = {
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
    pass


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


def load_policy(policy_path: Path = POLICY_PATH) -> dict[str, Any]:
    return json.loads(
        policy_path.read_text(encoding="utf-8"),
        object_pairs_hook=_reject_duplicate_pairs,
    )


def load_all_schemas(schemas_dir: Path = SCHEMAS_DIR) -> dict[str, dict[str, Any]]:
    schemas: dict[str, dict[str, Any]] = {}
    for path in sorted(schemas_dir.glob("*.schema.json")):
        schemas[path.name] = parse_strict_json(path.read_bytes())
    return schemas


def _extract_message_types(node: Any) -> set[str]:
    found: set[str] = set()
    if isinstance(node, dict):
        if "message_type" in node and isinstance(node["message_type"], dict):
            mt = node["message_type"]
            if isinstance(mt.get("const"), str):
                found.add(mt["const"])
            if isinstance(mt.get("enum"), list):
                found.update(v for v in mt["enum"] if isinstance(v, str))
        for key, child in node.items():
            if key != "message_type":
                found.update(_extract_message_types(child))
    elif isinstance(node, list):
        for child in node:
            found.update(_extract_message_types(child))
    return found


def discover_message_type_map(
    schemas: dict[str, dict[str, Any]],
) -> dict[str, list[str]]:
    """Map each message_type string to sorted schema filenames defining it."""
    mapping: dict[str, list[str]] = {}
    for filename, schema in sorted(schemas.items()):
        for mt in sorted(_extract_message_types(schema)):
            mapping.setdefault(mt, []).append(filename)
    return mapping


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
        if side_effect != "PROVEN_NONE" or not record.get("ProviderNoHandoffProofRef") or not record.get("NotInvokedProofRef"):
            errors.append("NOT_INVOKED requires durable no-handoff proofs and PROVEN_NONE")
    elif outcome in ("UNKNOWN", "IN_DOUBT"):
        if side_effect != "POSSIBLE_OR_UNKNOWN" or not record.get("UnknownReasonRef"):
            errors.append("UNKNOWN/IN_DOUBT must remain nonterminal with a reason")
    return errors


def _p0(record: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in record.items() if k not in ("payload_digest", "signature")}


def _candidate_digest_and_preimage(record: dict[str, Any]) -> tuple[str, bytes]:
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


def _expected_revision_from_schema(envelope_schema: dict[str, Any]) -> str:
    schema_id = envelope_schema.get("$id", "")
    if isinstance(schema_id, str) and schema_id.rsplit("/", 1)[-1]:
        tail = schema_id.rsplit("/", 1)[-1]
        if re.fullmatch(r"\d+\.\d+\.\d+", tail):
            return tail
    return SCHEMA_ARTIFACT_REVISION


def validate_provider_outcome(
    envelope: dict[str, Any],
    c_object: dict[str, Any],
    envelope_schema: dict[str, Any],
    c_object_schema: dict[str, Any],
    checks: AuthorityChecks,
    *,
    schema_artifact_revision: str | None = None,
) -> dict[str, Any]:
    """Data-driven H/C schema and C Provider Outcome validator across BMCP revisions."""
    invalid: list[str] = []
    unknown: list[str] = []

    expected_rev = schema_artifact_revision or _expected_revision_from_schema(envelope_schema)
    expected_uri = f"https://schemas.aimemorybrainarchitecture.invalid/{BMCP_SCHEMA_ID}/{expected_rev}"

    if envelope.get("schema_id") != BMCP_SCHEMA_ID:
        invalid.append("wrong BMCP schema_id")
    if envelope_schema.get("$id") != expected_uri:
        invalid.append("wrong loaded BMCP schema artifact URI")
    if c_object_schema.get("$id") != C_OBJECT_SCHEMA_URI:
        invalid.append("wrong loaded C object schema artifact URI")
    if envelope.get("schema_artifact_revision") != expected_rev:
        invalid.append("wrong BMCP schema_artifact_revision")
    if envelope.get("schema_version") != WIRE_SCHEMA_VERSION:
        invalid.append("wrong BMCP schema_version")
    if envelope.get("message_type") != "C_PROVIDER_OUTCOME_RECORDED":
        invalid.append("wrong BMCP message_type")

    invalid.extend("BMCP schema: " + e for e in _schema_errors(envelope, envelope_schema))
    invalid.extend("C object schema: " + e for e in _schema_errors(c_object, c_object_schema))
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
    if c_object.get("message_type") != "C_PROVIDER_OUTCOME_RECORDED" or envelope.get("message_type") != c_object.get("message_type"):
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

    invalid.extend(_semantic_errors(c_object))
    if invalid:
        return {"status": "INVALID", "errors": invalid, "unknown": []}

    try:
        computed_digest, preimage = _candidate_digest_and_preimage(c_object)
    except Exception as exc:
        return {"status": "INVALID", "errors": [f"C canonicalization failed: {type(exc).__name__}"], "unknown": []}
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
        result = callback(*args)
        if result is False:
            invalid.append(label + " verification contradiction")
        elif result is None:
            unknown.append(label + " evidence unavailable")
        elif result is not True:
            raise TypeError(f"{label} verifier returned non-boolean result: {type(result).__name__}")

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
    schema_artifact_revision: str | None = None,
) -> dict[str, Any]:
    try:
        envelope = parse_strict_json(envelope_raw)
        c_object = parse_strict_json(c_object_raw)
    except (UnicodeDecodeError, DuplicateJSONKey, json.JSONDecodeError, ValueError, TypeError) as exc:
        return {"status": "INVALID", "errors": [f"strict JSON parse failed: {type(exc).__name__}"], "unknown": []}
    return validate_provider_outcome(
        envelope,
        c_object,
        envelope_schema,
        c_object_schema,
        checks,
        schema_artifact_revision=schema_artifact_revision,
    )


def validate_message(instance: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    """Validate any BMCP message against a Draft 2020-12 schema."""
    errors = _schema_errors(instance, schema)
    if errors:
        return {"status": "INVALID", "errors": errors}
    return {"status": "VALID", "errors": []}


def _is_finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _is_nonneg_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _effective_numeric_bound(
    schema: dict[str, Any],
    inclusive_key: str,
    exclusive_key: str,
    *,
    is_lower: bool,
) -> tuple[Optional[tuple[float | int, bool]], Optional[str]]:
    """Return ((bound_value, is_inclusive), malformed_reason) for a numeric bound pair."""
    has_inc = inclusive_key in schema
    has_exc = exclusive_key in schema
    if not has_inc and not has_exc:
        return None, None
    inc_val = schema.get(inclusive_key)
    exc_val = schema.get(exclusive_key)
    if has_inc and not _is_finite_number(inc_val):
        return None, f"malformed {inclusive_key}={inc_val!r}"
    if has_exc and not _is_finite_number(exc_val):
        return None, f"malformed {exclusive_key}={exc_val!r}"
    if has_inc and has_exc:
        if is_lower:
            return ((inc_val, True) if inc_val > exc_val else (exc_val, False)), None
        return ((inc_val, True) if inc_val < exc_val else (exc_val, False)), None
    if has_inc:
        return (inc_val, True), None
    return (exc_val, False), None


def _check_constraint_tightening(
    old_schema: dict[str, Any],
    new_schema: dict[str, Any],
    path: str,
) -> list[str]:
    """Detect directional tightening of numeric, length, array-size, and pattern constraints."""
    breaks: list[str] = []

    for inc_key, exc_key, is_lower, label in (
        ("minimum", "exclusiveMinimum", True, "numeric lower bound"),
        ("maximum", "exclusiveMaximum", False, "numeric upper bound"),
    ):
        old_bound, old_err = _effective_numeric_bound(old_schema, inc_key, exc_key, is_lower=is_lower)
        new_bound, new_err = _effective_numeric_bound(new_schema, inc_key, exc_key, is_lower=is_lower)
        if new_err:
            breaks.append(f"{path}: {label} cannot be proven compatible ({new_err})")
        elif new_bound is not None:
            if old_err:
                breaks.append(f"{path}: {label} cannot be proven compatible (old {old_err})")
            elif old_bound is None:
                breaks.append(f"{path}: added {label} constraint {new_bound!r}")
            else:
                o_val, o_inc = old_bound
                n_val, n_inc = new_bound
                tightened = (
                    (n_val > o_val or (n_val == o_val and o_inc and not n_inc))
                    if is_lower
                    else (n_val < o_val or (n_val == o_val and o_inc and not n_inc))
                )
                if tightened:
                    breaks.append(f"{path}: {label} tightened from {old_bound!r} to {new_bound!r}")

    for key in ("minLength", "minItems", "minProperties"):
        if key in new_schema:
            new_val = new_schema[key]
            if not _is_nonneg_int(new_val):
                breaks.append(f"{path}: {key} cannot be proven compatible (malformed {new_val!r})")
            elif key not in old_schema:
                if new_val > 0:
                    breaks.append(f"{path}: added {key} constraint {new_val!r}")
            else:
                old_val = old_schema[key]
                if not _is_nonneg_int(old_val):
                    breaks.append(f"{path}: {key} cannot be proven compatible (old malformed {old_val!r})")
                elif new_val > old_val:
                    breaks.append(f"{path}: {key} tightened from {old_val!r} to {new_val!r}")

    for key in ("maxLength", "maxItems", "maxProperties"):
        if key in new_schema:
            new_val = new_schema[key]
            if not _is_nonneg_int(new_val):
                breaks.append(f"{path}: {key} cannot be proven compatible (malformed {new_val!r})")
            elif key not in old_schema:
                breaks.append(f"{path}: added {key} constraint {new_val!r}")
            else:
                old_val = old_schema[key]
                if not _is_nonneg_int(old_val):
                    breaks.append(f"{path}: {key} cannot be proven compatible (old malformed {old_val!r})")
                elif new_val < old_val:
                    breaks.append(f"{path}: {key} tightened from {old_val!r} to {new_val!r}")

    if "uniqueItems" in new_schema and not isinstance(new_schema["uniqueItems"], bool):
        breaks.append(f"{path}: uniqueItems cannot be proven compatible (malformed {new_schema['uniqueItems']!r})")
    elif "uniqueItems" in old_schema and not isinstance(old_schema["uniqueItems"], bool):
        breaks.append(f"{path}: uniqueItems cannot be proven compatible (old malformed {old_schema['uniqueItems']!r})")
    elif new_schema.get("uniqueItems") is True and old_schema.get("uniqueItems") is not True:
        breaks.append(f"{path}: uniqueItems tightened to true")

    if "multipleOf" in new_schema:
        new_mul = new_schema["multipleOf"]
        if isinstance(new_mul, bool) or not isinstance(new_mul, (int, float)) or new_mul <= 0:
            breaks.append(f"{path}: multipleOf cannot be proven compatible (malformed {new_mul!r})")
        elif "multipleOf" not in old_schema:
            breaks.append(f"{path}: added multipleOf constraint {new_mul!r}")
        elif old_schema["multipleOf"] != new_mul:
            breaks.append(f"{path}: multipleOf changed from {old_schema['multipleOf']!r} to {new_mul!r} (fail-closed)")

    if "pattern" in new_schema:
        new_pat = new_schema["pattern"]
        if not isinstance(new_pat, str):
            breaks.append(f"{path}: pattern cannot be proven compatible (malformed {new_pat!r})")
        elif "pattern" not in old_schema:
            breaks.append(f"{path}: added pattern constraint {new_pat!r}")
        else:
            old_pat = old_schema["pattern"]
            if not isinstance(old_pat, str):
                breaks.append(f"{path}: pattern cannot be proven compatible (old malformed {old_pat!r})")
            elif old_pat != new_pat:
                breaks.append(f"{path}: pattern changed from {old_pat!r} to {new_pat!r} (fail-closed)")

    return breaks


def _json_equal(a: Any, b: Any) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a is b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_json_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_json_equal(a[k], b[k]) for k in a)
    return a == b

def check_breaking_changes(
    old_schema: dict[str, Any],
    new_schema: dict[str, Any],
    *,
    path: str = "$",
) -> list[str]:
    """Detect Buf-style wire-breaking changes recursively between two JSON Schemas."""
    breaks: list[str] = []

    old_req = set(old_schema.get("required", [])) if isinstance(old_schema.get("required"), list) else set()
    new_req = set(new_schema.get("required", [])) if isinstance(new_schema.get("required"), list) else set()
    removed_req = sorted(old_req - new_req)
    if removed_req:
        breaks.append(f"{path}: removed required field(s): {', '.join(removed_req)}")
    added_req = sorted(new_req - old_req)
    if added_req:
        breaks.append(f"{path}: added required field(s): {', '.join(added_req)}")

    if "$ref" in old_schema and old_schema["$ref"] != new_schema.get("$ref"):
        breaks.append(f"{path}: $ref changed from {old_schema['$ref']!r} to {new_schema.get('$ref')!r}")
    elif "$ref" not in old_schema and "$ref" in new_schema:
        breaks.append(f"{path}: added $ref constraint {new_schema['$ref']!r}")

    if "const" in old_schema:
        if "const" not in new_schema:
            breaks.append(f"{path}: removed const constraint {old_schema['const']!r}")
        elif not _json_equal(old_schema["const"], new_schema["const"]):
            breaks.append(f"{path}: const changed from {old_schema['const']!r} to {new_schema['const']!r}")
    elif "const" in new_schema:
        breaks.append(f"{path}: added const constraint {new_schema['const']!r}")

    if isinstance(old_schema.get("enum"), list):
        if not isinstance(new_schema.get("enum"), list):
            breaks.append(f"{path}: enum constraint removed or replaced")
        else:
            narrowed = [v for v in old_schema["enum"] if not any(_json_equal(v, nv) for nv in new_schema["enum"])]
            if narrowed:
                breaks.append(f"{path}: enum narrowed (removed {narrowed!r})")
    elif isinstance(new_schema.get("enum"), list):
        breaks.append(f"{path}: added enum constraint {new_schema['enum']!r}")

    old_type = old_schema.get("type")
    new_type = new_schema.get("type")
    if old_type is None and new_type is not None:
        breaks.append(f"{path}: added type constraint {new_type!r}")
    elif old_type is not None and new_type is not None and old_type != new_type:
        old_set = {old_type} if isinstance(old_type, str) else set(old_type)
        new_set = {new_type} if isinstance(new_type, str) else set(new_type)
        if not old_set.issubset(new_set):
            breaks.append(f"{path}: wire type changed from {old_type!r} to {new_type!r}")

    breaks.extend(_check_constraint_tightening(old_schema, new_schema, path))

    old_ap = old_schema.get("additionalProperties", True)
    new_ap = new_schema.get("additionalProperties", True)
    if "additionalProperties" in old_schema or "additionalProperties" in new_schema:
        if old_ap is not False and new_ap is False:
            breaks.append(f"{path}: additionalProperties tightened to false")
        elif old_ap is True and isinstance(new_ap, dict):
            breaks.append(f"{path}: additionalProperties narrowed from true to schema constraint")
        elif isinstance(old_ap, dict) and isinstance(new_ap, dict):
            breaks.extend(check_breaking_changes(old_ap, new_ap, path=f"{path}.additionalProperties"))
        elif not isinstance(new_ap, (dict, bool)):
            breaks.append(f"{path}: malformed additionalProperties {new_ap!r} (fail-closed)")

    old_props = old_schema.get("properties")
    new_props = new_schema.get("properties")
    if isinstance(old_props, dict):
        if not isinstance(new_props, dict):
            for prop_name in sorted(old_props):
                breaks.append(f"{path}.properties.{prop_name}: property removed")
        else:
            for prop_name, old_prop_schema in old_props.items():
                if prop_name not in new_props:
                    breaks.append(f"{path}.properties.{prop_name}: property removed")
                elif isinstance(old_prop_schema, dict) and isinstance(new_props[prop_name], dict):
                    breaks.extend(
                        check_breaking_changes(
                            old_prop_schema,
                            new_props[prop_name],
                            path=f"{path}.properties.{prop_name}",
                        )
                    )
                elif old_prop_schema is not False and new_props[prop_name] is False:
                    breaks.append(f"{path}.properties.{prop_name}: property schema tightened to false")
                elif old_prop_schema is True and isinstance(new_props[prop_name], dict):
                    breaks.append(f"{path}.properties.{prop_name}: property schema tightened from boolean true")
    if old_ap is False and isinstance(new_props, dict):
        old_prop_names = set(old_props) if isinstance(old_props, dict) else set()
        for prop_name in sorted(set(new_props) - old_prop_names):
            breaks.append(
                f"{path}.properties.{prop_name}: added property under closed object (additionalProperties: false)"
            )

    for defs_key in ("$defs", "definitions"):
        old_defs = old_schema.get(defs_key)
        if isinstance(old_defs, dict):
            new_defs = new_schema.get(defs_key)
            if not isinstance(new_defs, dict):
                for def_name in sorted(old_defs):
                    breaks.append(f"{path}.{defs_key}.{def_name}: definition removed")
            else:
                for def_name, old_def in old_defs.items():
                    if def_name not in new_defs:
                        breaks.append(f"{path}.{defs_key}.{def_name}: definition removed")
                    elif isinstance(old_def, dict) and isinstance(new_defs[def_name], dict):
                        breaks.extend(
                            check_breaking_changes(old_def, new_defs[def_name], path=f"{path}.{defs_key}.{def_name}")
                        )
                    elif old_def is not False and new_defs[def_name] is False:
                        breaks.append(f"{path}.{defs_key}.{def_name}: definition tightened to false")
                    elif old_def is True and isinstance(new_defs[def_name], dict):
                        breaks.append(f"{path}.{defs_key}.{def_name}: definition narrowed from true to schema constraint")
                    elif not isinstance(new_defs[def_name], (dict, bool)):
                        breaks.append(f"{path}.{defs_key}.{def_name}: malformed definition schema {new_defs[def_name]!r} (fail-closed)")

    if "items" in old_schema or "items" in new_schema:
        old_items = old_schema.get("items", True)
        new_items = new_schema.get("items", True)
        if "items" in old_schema and "items" not in new_schema:
            breaks.append(f"{path}.items: items schema removed")
        elif old_items is not False and new_items is False:
            breaks.append(f"{path}.items: items tightened to false")
        elif old_items is True and isinstance(new_items, dict):
            breaks.append(f"{path}.items: added items schema constraint")
        elif isinstance(old_items, dict) and isinstance(new_items, dict):
            breaks.extend(check_breaking_changes(old_items, new_items, path=f"{path}.items"))
        elif not isinstance(new_items, (dict, bool)):
            breaks.append(f"{path}.items: malformed items schema {new_items!r} (fail-closed)")

    try:
        from breaking_change_keywords import check_draft2020_12_breaking_keywords
    except ImportError:
        import importlib.util

        _kw_path = Path(__file__).resolve().parent / "breaking_change_keywords.py"
        _spec = importlib.util.spec_from_file_location("breaking_change_keywords", _kw_path)
        assert _spec is not None and _spec.loader is not None
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        check_draft2020_12_breaking_keywords = _mod.check_draft2020_12_breaking_keywords

    breaks.extend(
        check_draft2020_12_breaking_keywords(old_schema, new_schema, path, check_breaking_changes)
    )
    return breaks


def _resolve_ref(ref: str, root_schema: dict[str, Any]) -> dict[str, Any]:
    if not ref.startswith("#/"):
        return {}
    node: Any = root_schema
    for part in ref[2:].split("/"):
        token = part.replace("~1", "/").replace("~0", "~")
        if isinstance(node, dict) and token in node:
            node = node[token]
        else:
            return {}
    return node if isinstance(node, dict) else {}


def _merge_dict_schema(base: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for k, v in overlay.items():
        if k == "required" and isinstance(merged.get("required"), list) and isinstance(v, list):
            seen = list(merged["required"])
            for item in v:
                if item not in seen:
                    seen.append(item)
            merged["required"] = seen
        elif k == "properties" and isinstance(merged.get("properties"), dict) and isinstance(v, dict):
            props = dict(merged["properties"])
            for pk, pv in v.items():
                if pk in props and isinstance(props[pk], dict) and isinstance(pv, dict):
                    props[pk] = _merge_dict_schema(props[pk], pv)
                else:
                    props[pk] = pv
            merged["properties"] = props
        else:
            merged[k] = v
    return merged


def _synthesize_string(schema: dict[str, Any]) -> str:
    fmt = schema.get("format")
    pattern = schema.get("pattern", "")
    min_len = int(schema.get("minLength", 1))
    if fmt == "date-time":
        return "2026-12-12T00:00:00Z"
    if fmt == "date":
        return "2026-12-12"
    if fmt == "uri":
        return "https://example.invalid/resource"
    if "a-f0-9" in pattern and "{64}" in pattern:
        return "a" * 64
    if "0-9a-f" in pattern and "{64}" in pattern:
        return "a" * 64
    if "[A-Za-z0-9_-]{86}" in pattern:
        return "A" * 86
    if pattern == "^(0|[1-9][0-9]*)$":
        return "1"
    if pattern == "^(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)$":
        return "1.2.17"
    if "T" in pattern and "Z" in pattern:
        return "2026-12-12T00:00:00Z"
    if pattern.startswith("^") and min_len <= 16:
        for candidate in ("0/1", "1.2.17", "1", "a" * max(min_len, 1), "bmcp-ref-1"):
            if re.match(pattern, candidate):
                return candidate
    val = "sample-value"
    if len(val) < min_len:
        val = val + ("x" * (min_len - len(val)))
    max_len = schema.get("maxLength")
    if isinstance(max_len, int) and len(val) > max_len:
        val = val[:max_len]
    return val


def _branch_message_types(branch: Any, root_schema: dict[str, Any]) -> set[str]:
    if isinstance(branch, dict) and "$ref" in branch:
        branch = _resolve_ref(branch["$ref"], root_schema)
    return _extract_message_types(branch)


def _synthesize_value(
    schema: dict[str, Any],
    root_schema: dict[str, Any],
    *,
    target_message_type: str | None = None,
    depth: int = 0,
) -> Any:
    if depth > 14:
        return "sample"
    if "$ref" in schema:
        schema = _resolve_ref(schema["$ref"], root_schema)
    if "const" in schema:
        return schema["const"]
    if isinstance(schema.get("enum"), list) and schema["enum"]:
        if target_message_type and target_message_type in schema["enum"]:
            return target_message_type
        return schema["enum"][0]

    conditionals: list[dict[str, Any]] = []
    if "allOf" in schema and isinstance(schema["allOf"], list):
        merged: dict[str, Any] = {k: v for k, v in schema.items() if k != "allOf"}
        for branch in schema["allOf"]:
            if isinstance(branch, dict):
                if "$ref" in branch:
                    branch = _resolve_ref(branch["$ref"], root_schema)
                if "if" in branch:
                    conditionals.append(branch)
                    continue
                merged = _merge_dict_schema(merged, branch)
        schema = merged

    if "oneOf" in schema and isinstance(schema["oneOf"], list):
        for branch in schema["oneOf"]:
            if target_message_type is None or target_message_type in _branch_message_types(branch, root_schema):
                return _synthesize_value(
                    branch,
                    root_schema,
                    target_message_type=target_message_type,
                    depth=depth + 1,
                )
        return _synthesize_value(schema["oneOf"][0], root_schema, target_message_type=target_message_type, depth=depth + 1)

    if "anyOf" in schema and isinstance(schema["anyOf"], list):
        return _synthesize_value(schema["anyOf"][0], root_schema, target_message_type=target_message_type, depth=depth + 1)

    t = schema.get("type")
    if isinstance(t, list):
        t = next((x for x in t if x != "null"), t[0])

    if t == "object" or "properties" in schema or "required" in schema:
        obj: dict[str, Any] = {}
        props = schema.get("properties", {})
        req = list(schema.get("required", []))
        if not req and int(schema.get("minProperties", 0)) > 0:
            if props:
                req = [next(iter(props.keys()))]
            else:
                obj["entry"] = "1"
        addl = schema.get("additionalProperties")
        fallback_prop = addl if isinstance(addl, dict) else {"type": "string"}
        for key in req:
            prop_schema = props.get(key, fallback_prop)
            if key == "message_type" and target_message_type:
                obj[key] = target_message_type
            else:
                obj[key] = _synthesize_value(prop_schema, root_schema, target_message_type=None, depth=depth + 1)
        for cond in conditionals:
            if_schema = cond.get("if", {})
            if_validator = Draft202012Validator(
                {**if_schema, "$defs": root_schema.get("$defs", {})},
                format_checker=FormatChecker(),
            )
            matched = if_validator.is_valid(obj)
            branch = cond.get("then") if matched else cond.get("else")
            if isinstance(branch, dict):
                if "$ref" in branch:
                    branch = _resolve_ref(branch["$ref"], root_schema)
                b_props = branch.get("properties", {})
                b_req = branch.get("required", [])
                for k, pv in b_props.items():
                    if k in obj or k in b_req:
                        if isinstance(pv, dict) and "$ref" in pv:
                            pv = _resolve_ref(pv["$ref"], root_schema)
                        if isinstance(pv, dict) and any(
                            key in pv for key in ("const", "enum", "properties", "required", "minProperties")
                        ):
                            if isinstance(obj.get(k), dict) and any(
                                key in pv for key in ("properties", "required", "minProperties")
                            ):
                                base_sub = props.get(k, {})
                                if "$ref" in base_sub:
                                    base_sub = _resolve_ref(base_sub["$ref"], root_schema)
                                merged_sub = _merge_dict_schema(base_sub, pv)
                                obj[k] = _synthesize_value(merged_sub, root_schema, depth=depth + 1)
                            else:
                                obj[k] = _synthesize_value(pv, root_schema, depth=depth + 1)
                        elif k not in obj:
                            obj[k] = _synthesize_value(pv, root_schema, depth=depth + 1)
                for rk in b_req:
                    if rk not in obj:
                        ps = b_props.get(rk) or props.get(rk) or {"type": "string"}
                        obj[rk] = _synthesize_value(ps, root_schema, depth=depth + 1)
        return obj
    if t == "array":
        min_items = int(schema.get("minItems", 1))
        item_schema = schema.get("items", {"type": "string"})
        items = []
        for i in range(max(1, min_items)):
            val = _synthesize_value(item_schema, root_schema, depth=depth + 1)
            if isinstance(val, str) and i > 0:
                val = f"{val}-{i}"
            items.append(val)
        return items
    if t == "integer":
        return max(int(schema.get("minimum", 1)), 1)
    if t == "number":
        return max(float(schema.get("minimum", 1.0)), 1.0)
    if t == "boolean":
        return True
    if t == "null":
        return None
    return _synthesize_string(schema)


def verify_coverage(
    policy_path: Path = POLICY_PATH,
    schemas_dir: Path = SCHEMAS_DIR,
) -> dict[str, Any]:
    """Verify 22/22 message types + 1.2.17 + breaking checks with positive/negative vectors."""
    policy = load_policy(policy_path)
    schemas = load_all_schemas(schemas_dir)
    mt_map = discover_message_type_map(schemas)

    registered_files = {
        art["filename"]
        for fam in policy.get("families", [])
        for art in fam.get("artifacts", [])
    }
    missing_from_disk = sorted(registered_files - set(schemas.keys()))
    extra_on_disk = sorted(set(schemas.keys()) - registered_files)

    covered: list[str] = []
    failures: list[str] = []

    # Explicit pin for historical-only message types whose frozen newer schema
    # revisions contain an immutable propertyNames-vs-required contradiction
    # (bmcp.recovery-cutoff-1.0.1..1.0.5 require snake_case keys under
    # secondary_high_waters while propertyNames restricts to ^[A-Z][A-Za-z0-9]*$).
    # Active 1.2.17 message types NEVER fall back and always fail closed on 1.2.17.
    historical_pins = {
        "OWNER_ADMISSION_SNAPSHOT_ATTESTATION": "bmcp.recovery-cutoff-1.0.0.schema.json",
    }

    for mt, filenames in sorted(mt_map.items()):
        # Pin to 1.2.17 unified schema when present (fail closed, no fallback),
        # else explicit historical pin or newest schema filename.
        if any("1.2.17" in f for f in filenames):
            chosen = next(f for f in filenames if "1.2.17" in f)
        else:
            chosen = historical_pins.get(mt, filenames[-1])
        schema = schemas[chosen]
        pos_instance = _synthesize_value(schema, schema, target_message_type=mt)
        pos_res = validate_message(pos_instance, schema)
        if pos_res["status"] != "VALID":
            failures.append(f"{mt} ({chosen}): positive vector failed: {pos_res['errors'][:2]}")
            continue

        neg_instance = dict(pos_instance)
        neg_instance["message_type"] = "__INVALID_MESSAGE_TYPE__"
        if validate_message(neg_instance, schema)["status"] != "INVALID":
            failures.append(f"{mt} ({chosen}): negative message_type vector unexpectedly passed")
            continue
        missing_neg = type_neg = False
        for fk, fv in pos_instance.items():
            if fk == "message_type":
                continue
            if not missing_neg and validate_message({k: v for k, v in pos_instance.items() if k != fk}, schema)["status"] == "INVALID":
                missing_neg = True
            if not type_neg:
                m_type = dict(pos_instance)
                m_type[fk] = 999999 if (not isinstance(fv, (int, float)) or isinstance(fv, bool)) else {"__bad__": 1}
                if validate_message(m_type, schema)["status"] == "INVALID":
                    type_neg = True
            if missing_neg and type_neg:
                break
        if not (missing_neg and type_neg):
            failures.append(f"{mt} ({chosen}): insufficient field-level negative coverage")
            continue
        covered.append(mt)

    # Verify breaking-change detector positive & negative (including newly narrowed constraints)
    base_s = {"type": "object", "required": ["a"], "properties": {"a": {"type": "string"}}}
    broken_s = {"type": "object", "required": [], "properties": {"a": {"type": "integer"}}}
    narrowed_s = {"type": "object", "required": ["a"], "properties": {"a": {"type": "string", "const": "fixed"}}}
    breaks = check_breaking_changes(base_s, broken_s)
    if len(breaks) < 2 or not check_breaking_changes(base_s, narrowed_s) or check_breaking_changes(base_s, base_s):
        failures.append("breaking-change detector self-check failed")

    # Verify compatibility of registered supersession_records version pairs from policy
    artifact_files = {}
    raw_families = policy.get("families") or []
    fam_iter = raw_families.values() if isinstance(raw_families, dict) else raw_families
    for fam in fam_iter:
        if isinstance(fam, dict):
            fam_name = fam.get("family") or fam.get("name")
            for entry in fam.get("artifacts") or []:
                if not isinstance(entry, dict) or not entry.get("filename"):
                    continue
                art_id = entry.get("id") or entry.get("logical_id")
                if not art_id and fam_name and entry.get("version"):
                    art_id = f"{fam_name}-{entry['version']}"
                if art_id:
                    artifact_files[art_id] = entry["filename"]
    supersession_pairs_checked = 0
    raw_supersession_records = policy.get("supersession_records")
    if raw_supersession_records is not None and not isinstance(raw_supersession_records, list):
        failures.append(
            f"supersession_records: expected list, got {type(raw_supersession_records).__name__}"
        )
        raw_supersession_records = []
    for idx, rec in enumerate(raw_supersession_records or []):
        if not isinstance(rec, dict):
            failures.append(
                f"supersession_records[{idx}]: malformed non-dict entry ({type(rec).__name__})"
            )
            continue
        old_id, new_id = rec.get("artifact"), rec.get("successor")
        old_fn, new_fn = artifact_files.get(old_id), artifact_files.get(new_id)
        if old_fn not in schemas or new_fn not in schemas:
            failures.append(f"supersession pair {old_id} -> {new_id}: schema file missing")
            continue
        supersession_pairs_checked += 1
        pair_breaks = check_breaking_changes(schemas[old_fn], schemas[new_fn])
        if pair_breaks:
            failures.append(
                f"supersession pair {old_id} -> {new_id} has breaking changes: {pair_breaks[:3]}"
            )

    return {
        "policy_version": policy.get("policy_version"),
        "schema_files": len(schemas),
        "missing_from_disk": missing_from_disk,
        "extra_on_disk": extra_on_disk,
        "message_types_total": len(mt_map),
        "message_types_covered": len(covered),
        "supersession_pairs_checked": supersession_pairs_checked,
        "failures": failures,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Canonical data-driven BMCP validator.")
    parser.add_argument("--verify-coverage", action="store_true", help="Verify 22/22 message-type positive/negative coverage.")
    args = parser.parse_args(argv)

    if args.verify_coverage:
        res = verify_coverage()
        print(f"policy_version={res['policy_version']}")
        print(f"schema_files={res['schema_files']}")
        print(f"message_types_covered={res['message_types_covered']}/{res['message_types_total']}")
        if res["missing_from_disk"] or res["extra_on_disk"] or res["failures"] or res["message_types_covered"] < 22:
            for item in res["missing_from_disk"]:
                print(f"ERROR: missing from disk: {item}")
            for item in res["extra_on_disk"]:
                print(f"ERROR: extra on disk: {item}")
            for item in res["failures"]:
                print(f"ERROR: {item}")
            print("FAIL")
            return 1
        print("PASS")
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
