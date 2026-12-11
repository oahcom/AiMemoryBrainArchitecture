"""Unified data-driven BMCP Canonical Validator (Issue #3323 / PG1-01).

Converges BMCP schema validation, immutable SHA-256 policy verification,
parameterized Provider Outcome validation (eliminating per-version copy forks),
Buf-style semantic breaking-change detection, and 22/22 message-type coverage
verification onto a single canonical entrypoint.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional

from jsonschema import Draft202012Validator, FormatChecker

try:
    import rfc8785 as _rfc8785
except ImportError:
    _rfc8785 = None

REPO_ROOT_DEFAULT = Path(__file__).resolve().parents[2]
POLICY_REL_PATH = Path("08-bmcp-protocol/version-release-policy.yaml")
SCHEMAS_REL_DIR = Path("08-bmcp-protocol/schemas")
DEFAULT_VECTORS_REL_PATH = Path(
    "08-bmcp-protocol/tests/conformance/canonical_validator/vectors_22_message_types.json"
)
FROZEN_LIFECYCLE_STATES = frozenset({"ACTIVE", "DEPRECATED", "RETIRED", "SUPERSEDED"})

BMCP_SCHEMA_ID = "bmcp.coc-jf10-unified"
WIRE_SCHEMA_VERSION = "1.3.0"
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
    """Raised when a JSON object contains duplicate member names."""


class SchemaIntegrityError(ValueError):
    """Raised when an on-disk schema fails immutable SHA-256 verification."""


def _reject_duplicate_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateJSONKey(f"duplicate JSON member: {key}")
        result[key] = value
    return result


def _reject_non_json_constant(value: str) -> None:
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


def _jcs_dumps(value: Any) -> bytes:
    """Serialize JSON value per RFC 8785 JCS (uses rfc8785 when installed)."""
    if _rfc8785 is not None:
        return _rfc8785.dumps(value)
    return _jcs_encode_fallback(value).encode("utf-8")


def _jcs_encode_fallback(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("non-finite float not permitted in JCS")
        return json.dumps(value, allow_nan=False)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ",".join(_jcs_encode_fallback(item) for item in value) + "]"
    if isinstance(value, dict):
        # RFC 8785 sorts object keys by UTF-16 code unit order.
        ordered_keys = sorted(value.keys(), key=lambda k: k.encode("utf-16-be"))
        parts = [
            f"{json.dumps(k, ensure_ascii=False)}:{_jcs_encode_fallback(value[k])}"
            for k in ordered_keys
        ]
        return "{" + ",".join(parts) + "}"
    raise TypeError(f"unsupported JCS value type: {type(value).__name__}")


def load_policy(repo_root: Path = REPO_ROOT_DEFAULT) -> dict[str, Any]:
    policy_path = Path(repo_root) / POLICY_REL_PATH
    return parse_strict_json(policy_path.read_bytes())


def index_policy_artifacts(policy: dict[str, Any]) -> dict[str, dict[str, Any]]:
    by_filename: dict[str, dict[str, Any]] = {}
    for family_entry in policy.get("families", []):
        family_name = family_entry.get("family", "")
        for artifact in family_entry.get("artifacts", []):
            entry = dict(artifact)
            entry["family"] = family_name
            by_filename[artifact["filename"]] = entry
    return by_filename


def load_verified_schema(
    filename: str,
    repo_root: Path = REPO_ROOT_DEFAULT,
    policy: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Load a registered schema file only after verifying its pinned SHA-256."""
    root = Path(repo_root)
    policy_data = policy if policy is not None else load_policy(root)
    artifacts = index_policy_artifacts(policy_data)
    if filename not in artifacts:
        raise SchemaIntegrityError(f"UNREGISTERED_SCHEMA_ARTIFACT: {filename}")
    entry = artifacts[filename]
    schema_path = root / SCHEMAS_REL_DIR / filename
    if not schema_path.is_file():
        raise SchemaIntegrityError(f"MISSING_SCHEMA_ARTIFACT: {filename}")
    raw_bytes = schema_path.read_bytes()
    actual_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    expected_sha256 = entry.get("sha256")
    if actual_sha256 != expected_sha256:
        is_frozen = (
            entry.get("lifecycle_state") in FROZEN_LIFECYCLE_STATES
            or entry.get("status") in {"DECIDED", "SUPERSEDED", "ARCHIVED"}
        )
        code = "FROZEN_ARTIFACT_SHA256_MISMATCH" if is_frozen else "ARTIFACT_SHA256_MISMATCH"
        raise SchemaIntegrityError(
            f"{code}: {filename} expected={expected_sha256} actual={actual_sha256}"
        )
    return parse_strict_json(raw_bytes)


_VALIDATOR_CACHE: dict[str, Draft202012Validator] = {}


def _schema_errors(instance: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    cache_key = hashlib.sha256(
        json.dumps(schema, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    validator = _VALIDATOR_CACHE.get(cache_key)
    if validator is None:
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema, format_checker=FormatChecker())
        _VALIDATOR_CACHE[cache_key] = validator
    return [e.message for e in validator.iter_errors(instance)]


def validate_bmcp_message(
    instance: dict[str, Any],
    schema_filename: str,
    repo_root: Path = REPO_ROOT_DEFAULT,
    policy: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate a BMCP wire message against its SHA-256-verified Draft 2020-12 schema."""
    try:
        schema = load_verified_schema(schema_filename, repo_root=repo_root, policy=policy)
    except (OSError, SchemaIntegrityError, DuplicateJSONKey, ValueError) as exc:
        return {"status": "INVALID", "errors": [str(exc)]}
    errors = _schema_errors(instance, schema)
    if errors:
        return {"status": "INVALID", "errors": errors}
    return {"status": "VALID", "errors": []}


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
    return {k: v for k, v in record.items() if k not in ("payload_digest", "signature")}


def _candidate_digest_and_preimage(record: dict[str, Any]) -> tuple[str, bytes]:
    p0_bytes = _jcs_dumps(_p0(record))
    digest = hashlib.sha256(b"AIMBA-C-PAYLOAD-v1\0" + p0_bytes).hexdigest()
    signed_projection = dict(_p0(record))
    signed_projection["payload_digest"] = digest
    signed_bytes = _jcs_dumps(signed_projection)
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


def validate_provider_outcome_for_revision(
    envelope: dict[str, Any],
    c_object: dict[str, Any],
    envelope_schema: dict[str, Any],
    c_object_schema: dict[str, Any],
    checks: AuthorityChecks,
    *,
    schema_artifact_revision: str = "1.2.17",
    bmcp_schema_uri: str | None = None,
    schema_errors_fn: Callable[[dict, dict], list[str]] = _schema_errors,
    semantic_errors_fn: Callable[[dict], list[str]] = _semantic_errors,
    digest_preimage_fn: Callable[[dict], tuple[str, bytes]] = _candidate_digest_and_preimage,
) -> dict[str, Any]:
    """Parameterized H/C Provider Outcome validator supporting 1.2.14, 1.2.15, and 1.2.17."""
    expected_uri = (
        bmcp_schema_uri
        or f"https://schemas.aimemorybrainarchitecture.invalid/bmcp.coc-jf10-unified/{schema_artifact_revision}"
    )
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

    invalid.extend("BMCP schema: " + e for e in schema_errors_fn(envelope, envelope_schema))
    invalid.extend("C object schema: " + e for e in schema_errors_fn(c_object, c_object_schema))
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

    invalid.extend(semantic_errors_fn(c_object))
    if invalid:
        return {"status": "INVALID", "errors": invalid, "unknown": []}

    try:
        computed_digest, preimage = digest_preimage_fn(c_object)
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


def validate_raw_provider_outcome_for_revision(
    envelope_raw: bytes,
    c_object_raw: bytes,
    envelope_schema: dict[str, Any],
    c_object_schema: dict[str, Any],
    checks: AuthorityChecks,
    *,
    schema_artifact_revision: str = "1.2.17",
    bmcp_schema_uri: str | None = None,
    schema_errors_fn: Callable[[dict, dict], list[str]] = _schema_errors,
    semantic_errors_fn: Callable[[dict], list[str]] = _semantic_errors,
    digest_preimage_fn: Callable[[dict], tuple[str, bytes]] = _candidate_digest_and_preimage,
) -> dict[str, Any]:
    try:
        envelope = parse_strict_json(envelope_raw)
        c_object = parse_strict_json(c_object_raw)
    except (UnicodeDecodeError, DuplicateJSONKey, json.JSONDecodeError, ValueError, TypeError) as exc:
        return {"status": "INVALID", "errors": [f"strict JSON parse failed: {type(exc).__name__}"], "unknown": []}
    return validate_provider_outcome_for_revision(
        envelope,
        c_object,
        envelope_schema,
        c_object_schema,
        checks,
        schema_artifact_revision=schema_artifact_revision,
        bmcp_schema_uri=bmcp_schema_uri,
        schema_errors_fn=schema_errors_fn,
        semantic_errors_fn=semantic_errors_fn,
        digest_preimage_fn=digest_preimage_fn,
    )


def _norm_types(schema_node: dict[str, Any]) -> set[str] | None:
    raw = schema_node.get("type")
    if isinstance(raw, str):
        return {raw}
    if isinstance(raw, list) and all(isinstance(x, str) for x in raw):
        return set(raw)
    return None


def detect_breaking_changes(
    old_schema: dict[str, Any],
    new_schema: dict[str, Any],
    pointer: str = "#",
) -> list[dict[str, Any]]:
    """Detect Buf-style semantic breaking changes between two JSON Schema objects."""
    findings: list[dict[str, Any]] = []
    if not isinstance(old_schema, dict) or not isinstance(new_schema, dict):
        return findings

    old_types = _norm_types(old_schema)
    new_types = _norm_types(new_schema)
    if old_types is not None and new_types is not None and not old_types.issubset(new_types):
        findings.append({
            "rule": "WIRE_TYPE_CHANGED",
            "pointer": pointer,
            "old": sorted(old_types),
            "new": sorted(new_types),
        })

    if "const" in old_schema and old_schema.get("const") != new_schema.get("const"):
        findings.append({
            "rule": "CONST_VALUE_CHANGED",
            "pointer": pointer,
            "old": old_schema.get("const"),
            "new": new_schema.get("const"),
        })

    if isinstance(old_schema.get("enum"), list):
        new_enum = new_schema.get("enum")
        if not isinstance(new_enum, list):
            findings.append({
                "rule": "ENUM_VALUE_REMOVED",
                "pointer": pointer,
                "removed": old_schema["enum"],
            })
        else:
            removed = [v for v in old_schema["enum"] if v not in new_enum]
            if removed:
                findings.append({
                    "rule": "ENUM_VALUE_REMOVED",
                    "pointer": pointer,
                    "removed": removed,
                })

    old_required = set(old_schema.get("required", [])) if isinstance(old_schema.get("required"), list) else set()
    new_required = set(new_schema.get("required", [])) if isinstance(new_schema.get("required"), list) else set()
    for field in sorted(old_required - new_required):
        findings.append({
            "rule": "REQUIRED_FIELD_REMOVED",
            "pointer": f"{pointer}/required/{field}",
            "field": field,
        })

    old_props = old_schema.get("properties")
    new_props = new_schema.get("properties")
    if isinstance(old_props, dict) and isinstance(new_props, dict):
        for prop_name, old_prop_schema in old_props.items():
            if prop_name not in new_props:
                findings.append({
                    "rule": "PROPERTY_REMOVED",
                    "pointer": f"{pointer}/properties/{prop_name}",
                    "property": prop_name,
                })
            else:
                findings.extend(
                    detect_breaking_changes(
                        old_prop_schema,
                        new_props[prop_name],
                        f"{pointer}/properties/{prop_name}",
                    )
                )

    old_defs = old_schema.get("$defs")
    new_defs = new_schema.get("$defs")
    if isinstance(old_defs, dict) and isinstance(new_defs, dict):
        for def_name, old_def_schema in old_defs.items():
            if def_name in new_defs:
                findings.extend(
                    detect_breaking_changes(
                        old_def_schema,
                        new_defs[def_name],
                        f"{pointer}/$defs/{def_name}",
                    )
                )

    return findings


def _extract_message_types_from_schema(schema: Any) -> set[str]:
    found: set[str] = set()

    def _collect_vals(node: Any) -> None:
        if isinstance(node, dict):
            if isinstance(node.get("const"), str):
                found.add(node["const"])
            if isinstance(node.get("enum"), list):
                for v in node["enum"]:
                    if isinstance(v, str):
                        found.add(v)
            for k, child in node.items():
                if k not in ("const", "enum"):
                    _collect_vals(child)
        elif isinstance(node, list):
            for child in node:
                _collect_vals(child)

    def _walk(node: Any) -> None:
        if isinstance(node, dict):
            for k, child in node.items():
                if k == "message_type":
                    _collect_vals(child)
                _walk(child)
        elif isinstance(node, list):
            for child in node:
                _walk(child)

    _walk(schema)
    return found


def discover_all_message_types(repo_root: Path = REPO_ROOT_DEFAULT) -> dict[str, list[str]]:
    schemas_dir = Path(repo_root) / SCHEMAS_REL_DIR
    mapping: dict[str, list[str]] = defaultdict(list)
    for schema_path in sorted(schemas_dir.glob("*.schema.json")):
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        for mt in sorted(_extract_message_types_from_schema(schema)):
            mapping[mt].append(schema_path.name)
    return dict(mapping)


def verify_coverage(
    repo_root: Path = REPO_ROOT_DEFAULT,
    vectors_path: Path | None = None,
) -> dict[str, Any]:
    """Verify 22/22 BMCP message types have verified positive + negative vectors."""
    root = Path(repo_root)
    policy = load_policy(root)
    all_types = discover_all_message_types(root)
    vec_file = vectors_path or (root / DEFAULT_VECTORS_REL_PATH)
    errors: list[str] = []

    if not vec_file.is_file():
        return {
            "total_message_types": len(all_types),
            "covered_message_types": 0,
            "errors": [f"vectors file missing: {vec_file}"],
        }

    vectors_doc = parse_strict_json(vec_file.read_bytes())
    vectors_map = vectors_doc.get("message_types", {})
    covered = 0

    for mt in sorted(all_types):
        entry = vectors_map.get(mt)
        if not isinstance(entry, dict):
            errors.append(f"MISSING_COVERAGE: {mt} has no vector entry")
            continue
        schema_file = entry.get("schema_file")
        valid_vec = entry.get("valid")
        invalid_vec = entry.get("invalid")
        if not isinstance(schema_file, str) or schema_file not in all_types[mt]:
            errors.append(f"INVALID_SCHEMA_BINDING: {mt} -> {schema_file}")
            continue
        if not isinstance(valid_vec, dict) or not isinstance(invalid_vec, dict):
            errors.append(f"INCOMPLETE_VECTORS: {mt} requires both valid and invalid dict vectors")
            continue

        pos = validate_bmcp_message(valid_vec, schema_file, repo_root=root, policy=policy)
        neg = validate_bmcp_message(invalid_vec, schema_file, repo_root=root, policy=policy)
        if pos["status"] != "VALID":
            errors.append(f"POSITIVE_VECTOR_FAILED ({mt}): {pos['errors']}")
            continue
        if neg["status"] != "INVALID":
            errors.append(f"NEGATIVE_VECTOR_UNEXPECTEDLY_PASSED ({mt})")
            continue
        covered += 1

    return {
        "total_message_types": len(all_types),
        "covered_message_types": covered,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Unified BMCP Canonical Validator.")
    parser.add_argument("--root", type=Path, default=REPO_ROOT_DEFAULT)
    parser.add_argument(
        "--verify-coverage",
        action="store_true",
        help="Verify 22/22 message types have positive and negative conformance vectors.",
    )
    parser.add_argument("--vectors", type=Path, default=None)
    args = parser.parse_args(argv)

    if args.verify_coverage:
        result = verify_coverage(repo_root=args.root, vectors_path=args.vectors)
        print(
            f"covered_message_types={result['covered_message_types']}/{result['total_message_types']}"
        )
        if result["errors"] or result["covered_message_types"] != result["total_message_types"]:
            for err in result["errors"]:
                print(f"ERROR: {err}")
            print("FAIL")
            return 1
        print("PASS")
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
