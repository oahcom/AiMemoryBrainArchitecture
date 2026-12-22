"""Conformance tests for the CM18-05 architecture contract.

This is a test-only semantic oracle, not a production adapter, JCS library,
durable storage engine, or evidence that graduation has occurred.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
from pathlib import Path
import re
import unittest

from jsonschema import Draft202012Validator, ValidationError


ROOT = Path(__file__).resolve().parents[1]
ROOT_CONTRACT = ROOT / "context-delta-retention-snapshot-hash-and-gap-fallback-contract.md"
ROOT_TEXT = ROOT_CONTRACT.read_text(encoding="utf-8")
SCHEMA_MATCH = re.search(
    r"## 8\. Machine-Readable JSON Schema \(Draft 2020-12\).*?```json\n(.*?)\n```",
    ROOT_TEXT,
    re.DOTALL,
)
if SCHEMA_MATCH is None:
    raise RuntimeError("CM18-05 JSON Schema block missing from canonical contract")
SCHEMA = json.loads(SCHEMA_MATCH.group(1))
VALIDATOR = Draft202012Validator(SCHEMA)
APPLIED_LEDGER_SCHEMA = {
    "$schema": SCHEMA["$schema"],
    "$ref": "#/$defs/appliedLedgerRecord",
    "$defs": SCHEMA["$defs"],
}
APPLIED_LEDGER_VALIDATOR = Draft202012Validator(APPLIED_LEDGER_SCHEMA)
SHA = "a" * 64


def snapshot_projection():
    return {
        "schema_version": 1,
        "tenant_scope_id": "tenant-1",
        "context_scope_id": "context-1",
        "context_version": 7,
        "forget_fence_epoch": {
            "fence_scope_key": "tenant-1/context-1",
            "generation": 3,
            "target_set_digest": SHA,
        },
        "compiled_segments": [{"segment_id": "seg-1", "ordinal": 0}],
        "active_tombstone_refs": ["tombstone-1"],
        "policy_binding_digest": SHA,
    }


def ledger_record():
    record = {
        "ledger_seq": 1,
        "record_id": "record-1",
        "tenant_scope_id": "tenant-1",
        "context_scope_id": "context-1",
        "adapter_instance_id": "adapter-1",
        "delivery_id": "delivery-1",
        "delivery_attempt_id": "attempt-1",
        "agent_context_session_id": "session-1",
        "inference_request_id": "inference-1",
        "final_request_boundary_id": "boundary-1",
        "adapter_ack_id": "ack-1",
        "adapter_ack_digest": "b" * 64,
        "apply_coverage": "FULL",
        "permission_capability_epoch": {
            "authority_domain": "owner_i",
            "policy_domain": "default",
            "epoch": 4,
        },
        "forget_fence_cursor": {
            "authority_domain": "owner_d",
            "fence_scope_key": "tenant-1/context-1",
            "generation": 3,
            "target_set_digest": SHA,
        },
        "protected_zone_integrity_ref": "integrity-evidence-1",
        "previous_applied_version": 6,
        "applied_version": 7,
        "apply_mode": "DELTA_CHAIN",
        "applied_snapshot_hash": SHA,
        "forget_fence_epoch": {
            "fence_scope_key": "tenant-1/context-1",
            "generation": 3,
            "target_set_digest": SHA,
        },
        "prev_record_digest": None,
        "record_digest": "",
    }
    record["record_digest"] = record_digest(record)
    return record


def contract_document():
    return {
        "contract_version": "1.0.0",
        "algorithm_id": "aimba-ctx-snap-sha256-jcs-v1",
        "algorithm_status": "CANDIDATE_NON_GRADUATED",
        "canonicalization_profile": "RFC7493-I-JSON+RFC8785-JCS",
        "hash_algorithm": "SHA-256",
        "snapshot_included_fields": [
            "schema_version", "tenant_scope_id", "context_scope_id", "context_version",
            "forget_fence_epoch", "compiled_segments", "active_tombstone_refs",
            "policy_binding_digest",
        ],
        "snapshot_excluded_fields": [
            "generated_at_utc", "transport_trace_id", "request_correlation_id",
            "producer_node_id", "transport_encoding_hint", "local_cache_ttl_seconds",
        ],
        "canonical_rejections": [
            "NaN", "Inf", "-0.0", "LONE_UTF16_SURROGATE", "UNSAFE_INTEGER_AS_NUMBER",
        ],
        "retention_policy": {
            "min_retained_delta_count": 64,
            "max_retained_delta_count": 1024,
            "min_retention_horizon_seconds": 900,
            "max_retention_horizon_seconds": 86400,
            "max_delta_chain_len_for_catchup": 128,
            "max_cumulative_delta_to_snapshot_bytes_ratio": 0.75,
            "max_fallback_retry_budget": 3,
            "bookmark_emit_interval_seconds": 60,
            "min_audit_retention_days": 30,
            "strict_contiguous_version_check": True,
            "silent_applied_advance_on_gap": False,
            "calibration_status": "TO_VALIDATE",
        },
        "snapshot_projection_schema": snapshot_projection(),
        "graduation_policy": {
            "schema_frozen": False,
            "golden_vector_count": 0,
            "independent_runtime_count": 0,
            "cross_runtime_byte_identical": False,
            "fence_epoch_increment_changes_hash": False,
            "excluded_fields_do_not_change_hash": False,
            "owner_signoffs": [],
            "schema_digest": SHA,
            "vector_set_digest": SHA,
            "graduated": False,
        },
        "applied_ledger_record_schema": ledger_record(),
    }


def reject_non_ijson_values(value):
    """Reject the CM18-05 numeric/string edge cases before JCS serialization."""
    if isinstance(value, bool) or value is None:
        return
    if isinstance(value, int):
        if abs(value) > (2**53 - 1):
            raise ValueError("integer outside I-JSON safe range")
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("non-finite number")
        if value == 0.0 and math.copysign(1.0, value) < 0:
            raise ValueError("negative zero")
        return
    if isinstance(value, str):
        value.encode("utf-8", errors="strict")
        return
    if isinstance(value, list):
        for item in value:
            reject_non_ijson_values(item)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError("object key must be a string")
            key.encode("utf-8", errors="strict")
            reject_non_ijson_values(item)
        return
    raise ValueError("unsupported JSON value")


def validate_snapshot_projection(projection):
    """Normative validation path: recursive I-JSON rejection precedes JSON Schema."""
    reject_non_ijson_values(projection)
    Draft202012Validator(SCHEMA["$defs"]["snapshotProjection"]).validate(projection)


def validate_contract_envelope(envelope):
    reject_non_ijson_values(envelope)
    VALIDATOR.validate(envelope)


def validate_applied_ledger_record(record):
    """Validate a complete durable record against the embedded schema and I-JSON."""
    reject_non_ijson_values(record)
    try:
        APPLIED_LEDGER_VALIDATOR.validate(record)
    except ValidationError as exc:
        raise ValueError("appliedLedgerRecord schema validation failed") from exc


def _digest_projection(projection):
    """Deterministic test oracle for fence sensitivity (not a JCS implementation)."""
    reject_non_ijson_values(projection)
    encoded = json.dumps(
        projection, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


INCLUDED_FIELDS = (
    "schema_version", "tenant_scope_id", "context_scope_id", "context_version",
    "forget_fence_epoch", "compiled_segments", "active_tombstone_refs",
    "policy_binding_digest",
)


def project_snapshot(envelope):
    return {field: envelope[field] for field in INCLUDED_FIELDS}


def apply_delta(current_applied_version, incoming_version, oldest_retained_version):
    expected = current_applied_version + 1
    if incoming_version < oldest_retained_version:
        return current_applied_version, "ERR_CTX_VER_GAP_COMPACTED"
    if incoming_version != expected:
        return current_applied_version, "ERR_CTX_VER_GAP_DETECTED"
    return incoming_version, None


def fallback_fence_error(snapshot_fence_epoch, authoritative_fence_epoch):
    same_scope = (
        snapshot_fence_epoch["fence_scope_key"] == authoritative_fence_epoch["fence_scope_key"]
        and snapshot_fence_epoch["target_set_digest"] == authoritative_fence_epoch["target_set_digest"]
    )
    if not same_scope or snapshot_fence_epoch["generation"] < authoritative_fence_epoch["generation"]:
        return "ERR_CTX_VER_FENCE_STALE"
    return None


GOVERNING_PHASE1_MAX_DELTA_SPAN = 50
GOVERNING_PHASE1_MIN_BYTE_RATIO = 0.70
GOVERNING_PHASE1_MAX_REPLAY_LATENCY_MS = 50
GOVERNING_PHASE1_MAX_RETAINED_DELTA_COUNT = 100


def effective_retained_delta_cap(policy):
    return min(
        GOVERNING_PHASE1_MAX_RETAINED_DELTA_COUNT,
        policy["max_retained_delta_count"],
    )


def _is_valid_nonneg_int(val):
    return isinstance(val, int) and not isinstance(val, bool) and val >= 0


def _is_valid_nonneg_number(val):
    return (
        isinstance(val, (int, float))
        and not isinstance(val, bool)
        and math.isfinite(val)
        and val >= 0
    )


def fallback_error(
    chain_length,
    byte_ratio,
    retries,
    policy,
    *,
    replay_latency_ms=None,
    fence_valid=None,
    integrity_valid=None,
    schema_valid=None,
    full_snapshot_serialized_bytes=None,
    cumulative_delta_bytes=None,
):
    if not _is_valid_nonneg_int(retries):
        return "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED"
    if retries >= policy["max_fallback_retry_budget"]:
        return "ERR_CTX_VER_FALLBACK_BUDGET_EXHAUSTED"
    if fence_valid is not True:
        return "ERR_CTX_VER_FENCE_STALE"
    if integrity_valid is not True or schema_valid is not True:
        return "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED"
    if not _is_valid_nonneg_int(chain_length):
        return "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED"
    # §7.1: non-finite, negative, boolean, or zero snapshot/delta byte counts MUST fail closed to C_bytes = true.
    if cumulative_delta_bytes is not None:
        if not _is_valid_nonneg_number(cumulative_delta_bytes):
            return "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED"
        if full_snapshot_serialized_bytes is None:
            return "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED"
    if full_snapshot_serialized_bytes is not None:
        if (
            not _is_valid_nonneg_number(full_snapshot_serialized_bytes)
            or full_snapshot_serialized_bytes <= 0
        ):
            return "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED"
        if cumulative_delta_bytes is not None:
            byte_ratio = cumulative_delta_bytes / full_snapshot_serialized_bytes
    if not _is_valid_nonneg_number(byte_ratio):
        return "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED"
    if not _is_valid_nonneg_number(replay_latency_ms):
        return "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED"
    effective_max_span = min(
        GOVERNING_PHASE1_MAX_DELTA_SPAN,
        policy["max_delta_chain_len_for_catchup"],
    )
    effective_byte_ratio = min(
        GOVERNING_PHASE1_MIN_BYTE_RATIO,
        policy["max_cumulative_delta_to_snapshot_bytes_ratio"],
    )
    if (
        chain_length > effective_max_span
        or byte_ratio >= effective_byte_ratio
        or replay_latency_ms > GOVERNING_PHASE1_MAX_REPLAY_LATENCY_MS
    ):
        return "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED"
    return None


def record_digest(record):
    body = {key: value for key, value in record.items() if key != "record_digest"}
    encoded = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class LedgerProtocolModel:
    """Fail-closed ledger oracle with injected independent ACK verification."""

    def __init__(self, *, ack_verifier=None):
        self.durable_records = []
        self.applied_by_session = {}
        # adapter_ack_id -> (immutable adapter_ack_digest, original durable receipt)
        self.ack_evidence = {}
        self.events = []
        self.receipts = []
        self.ack_verifier = ack_verifier

    @staticmethod
    def _valid_fence_cursor(cursor):
        return (
            isinstance(cursor, dict)
            and cursor.get("authority_domain") == "owner_d"
            and isinstance(cursor.get("fence_scope_key"), str)
            and bool(cursor["fence_scope_key"])
            and isinstance(cursor.get("generation"), int)
            and not isinstance(cursor.get("generation"), bool)
            and cursor["generation"] >= 0
            and isinstance(cursor.get("target_set_digest"), str)
            and re.fullmatch(r"[0-9a-f]{64}", cursor["target_set_digest"]) is not None
        )

    @staticmethod
    def _valid_fence_epoch(epoch):
        return (
            isinstance(epoch, dict)
            and isinstance(epoch.get("fence_scope_key"), str)
            and bool(epoch["fence_scope_key"])
            and isinstance(epoch.get("generation"), int)
            and not isinstance(epoch.get("generation"), bool)
            and epoch["generation"] >= 0
            and isinstance(epoch.get("target_set_digest"), str)
            and re.fullmatch(r"[0-9a-f]{64}", epoch["target_set_digest"]) is not None
        )

    @classmethod
    def _same_fence_cursor(cls, left, right):
        fields = ("fence_scope_key", "generation", "target_set_digest")
        return (cls._valid_fence_cursor(left) and cls._valid_fence_cursor(right)
                and all(left[field] == right[field] for field in fields))

    @classmethod
    def _same_fence_tuple(cls, cursor, epoch):
        fields = ("fence_scope_key", "generation", "target_set_digest")
        return (cls._valid_fence_cursor(cursor) and cls._valid_fence_epoch(epoch)
                and all(cursor[field] == epoch[field] for field in fields))

    def append_and_ack(self, record, *, adapter_ack=None, expected=None, fsync_ok=True):
        # Full-tree I-JSON and the contract's complete appliedLedgerRecord schema
        # are mandatory before any append/fsync/watermark/receipt side effect.
        validate_applied_ledger_record(record)
        if adapter_ack is None:
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: missing authenticated Adapter ACK")
        if not isinstance(expected, dict) or "forget_fence_cursor" not in expected:
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: trusted authoritative ForgetFence cursor required")
        if self.ack_verifier is None or not self.ack_verifier(adapter_ack):
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: independent ACK verifier rejected evidence")
        ack_id = adapter_ack.get("adapter_ack_id")
        ack_digest = adapter_ack.get("adapter_ack_digest")
        if not ack_id or not ack_digest:
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: missing immutable ACK identity/digest")

        # Bind the authenticated ACK to the caller's trusted delivery/session before
        # idempotency lookup; this prevents replaying one session's ACK in another.
        identity_fields = (
            "adapter_instance_id", "delivery_id", "delivery_attempt_id",
            "agent_context_session_id", "inference_request_id", "final_request_boundary_id",
        )
        for field in identity_fields:
            if adapter_ack.get(field) != expected.get(field):
                raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: mismatched " + field)

        prior = self.ack_evidence.get(ack_id)
        if prior is not None:
            if prior[0] != ack_digest:
                raise ValueError("ERR_CTX_VER_ADAPTER_ACK_CONFLICT")
            self.events.append("idempotent_prior_receipt")
            return prior[1]

        bindings = {
            "adapter_instance_id": "adapter_instance_id", "delivery_id": "delivery_id",
            "delivery_attempt_id": "delivery_attempt_id",
            "agent_context_session_id": "agent_context_session_id",
            "inference_request_id": "inference_request_id",
            "final_request_boundary_id": "final_request_boundary_id",
            "permission_capability_epoch": "permission_capability_epoch",
        }
        for ack_key, record_key in bindings.items():
            if adapter_ack.get(ack_key) != expected.get(ack_key) or record.get(record_key) != expected.get(ack_key):
                raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: stale or mismatched " + ack_key)
        if adapter_ack.get("target_version") != expected.get("target_version") or record.get("applied_version") != expected.get("target_version"):
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: wrong target version")
        if adapter_ack.get("apply_coverage") != "FULL" or record.get("apply_coverage") != "FULL":
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: incomplete coverage")
        if adapter_ack.get("permission_capability_epoch") != expected.get("permission_capability_epoch"):
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: revoked/expired epoch")

        # All four fence representations must equal the trusted current cursor in
        # every scope/generation/digest component; no value is inferred from payload.
        authoritative = expected["forget_fence_cursor"]
        ack_cursor = adapter_ack.get("forget_fence_cursor")
        record_cursor = record.get("forget_fence_cursor")
        record_epoch = record.get("forget_fence_epoch")
        for candidate in (ack_cursor, record_cursor):
            if not self._same_fence_cursor(candidate, authoritative):
                raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: stale or mismatched ForgetFence cursor")
        if not self._same_fence_tuple(authoritative, record_epoch):
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: stale or mismatched ForgetFence cursor")
        if not self._same_fence_cursor(ack_cursor, record_cursor) or not self._same_fence_tuple(record_cursor, record_epoch):
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: inconsistent ForgetFence representations")

        if not adapter_ack.get("protected_zone_integrity_ref") or record.get("protected_zone_integrity_ref") != adapter_ack["protected_zone_integrity_ref"]:
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: missing final commit evidence")
        if record.get("adapter_ack_id") != ack_id or record.get("adapter_ack_digest") != ack_digest:
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: ledger does not bind ACK")

        session_key = (record["tenant_scope_id"], record["context_scope_id"], record["adapter_instance_id"], record["agent_context_session_id"])
        current = self.applied_by_session.get(session_key, record["previous_applied_version"])
        if record["previous_applied_version"] != current:
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: session watermark mismatch")

        # Validate sequence and hash-chain integrity before append/fsync or any
        # externally observable Applied advancement/receipt.
        expected_next_seq = len(self.durable_records) + 1
        expected_previous_digest = self.durable_records[-1]["record_digest"] if self.durable_records else None
        if record.get("ledger_seq") != expected_next_seq:
            raise ValueError("ERR_CTX_VER_LEDGER_SEQUENCE_INVALID: duplicate or skipped ledger_seq")
        if record.get("prev_record_digest") != expected_previous_digest:
            raise ValueError("ERR_CTX_VER_LEDGER_CHAIN_INVALID: previous digest mismatch")
        if record.get("record_digest") != record_digest(record):
            raise ValueError("ERR_CTX_VER_LEDGER_DIGEST_INVALID: record digest mismatch")

        self.events.append("append")
        if not fsync_ok:
            self.events.append("fsync_failed")
            raise OSError("ERR_CTX_VER_LEDGER_PERSIST_FAILED")
        self.events.append("fsync")
        self.durable_records.append(copy.deepcopy(record))
        self.applied_by_session[session_key] = record["applied_version"]
        receipt = {"ledger_seq": record["ledger_seq"], "record_digest": record["record_digest"], "durable": True}
        self.ack_evidence[ack_id] = (ack_digest, receipt)
        self.receipts.append(receipt)
        self.events.append("ledger_durable_commit_receipt")
        return receipt

    @staticmethod
    def recover(records):
        complete = list(records)
        if complete and complete[-1] is None:
            complete.pop()
        if any(record is None for record in complete):
            raise ValueError("corrupt non-tail ledger record")
        previous_digest = None
        previous_seq = 0
        for record in complete:
            validate_applied_ledger_record(record)
            if record["ledger_seq"] != previous_seq + 1:
                raise ValueError("ledger sequence discontinuity")
            if record["prev_record_digest"] != previous_digest:
                raise ValueError("ledger hash-chain predecessor mismatch")
            if record["record_digest"] != record_digest(record):
                raise ValueError("ledger record digest mismatch")
            previous_seq = record["ledger_seq"]
            previous_digest = record["record_digest"]
        return complete


class CM18_05SchemaTests(unittest.TestCase):
    def test_schema_is_valid_and_complete_contract_is_accepted(self):
        Draft202012Validator.check_schema(SCHEMA)
        errors = list(VALIDATOR.iter_errors(contract_document()))
        self.assertEqual(errors, [])

    def test_projection_rejects_missing_and_extra_fields(self):
        contract = contract_document()
        contract["snapshot_projection_schema"].pop("forget_fence_epoch")
        self.assertTrue(list(VALIDATOR.iter_errors(contract)))
        contract = contract_document()
        contract["snapshot_projection_schema"]["transport_trace_id"] = "excluded"
        self.assertTrue(list(VALIDATOR.iter_errors(contract)))

    def test_schema_freezes_jcs_field_sets_and_scope_bound_fence_shape(self):
        contract = contract_document()
        contract["snapshot_excluded_fields"].remove("transport_trace_id")
        self.assertTrue(list(VALIDATOR.iter_errors(contract)))
        contract = contract_document()
        contract["snapshot_projection_schema"]["forget_fence_epoch"]["fence_scope_key"] = ""
        self.assertTrue(list(VALIDATOR.iter_errors(contract)))

    def test_graduated_requires_24_vectors_two_runtimes_fence_test_and_all_signoffs(self):
        contract = contract_document()
        evidence = contract["graduation_policy"]
        evidence.update({
            "schema_frozen": True,
            "golden_vector_count": 24,
            "independent_runtime_count": 2,
            "cross_runtime_byte_identical": True,
            "fence_epoch_increment_changes_hash": True,
            "excluded_fields_do_not_change_hash": True,
            "owner_signoffs": ["G", "B", "D", "H", "I"],
            "graduated": True,
        })
        contract["algorithm_status"] = "GRADUATED_NORMATIVE"
        self.assertEqual(list(VALIDATOR.iter_errors(contract)), [])
        evidence["owner_signoffs"].remove("I")
        self.assertTrue(list(VALIDATOR.iter_errors(contract)))

    def test_ledger_record_requires_complete_typed_digest_chain_fields(self):
        contract = contract_document()
        contract["applied_ledger_record_schema"].pop("adapter_instance_id")
        self.assertTrue(list(VALIDATOR.iter_errors(contract)))
        contract = contract_document()
        contract["applied_ledger_record_schema"]["apply_mode"] = "UNKNOWN"
        self.assertTrue(list(VALIDATOR.iter_errors(contract)))

    def test_retention_policy_allows_phase1_defaults_and_rejects_max_lt_min(self):
        contract = contract_document()
        contract["retention_policy"].update({
            "max_retained_delta_count": 100,
            "max_delta_chain_len_for_catchup": 50,
            "max_cumulative_delta_to_snapshot_bytes_ratio": 0.70,
        })
        self.assertEqual(list(VALIDATOR.iter_errors(contract)), [])
        for invalid_max in (1, 63):
            bad = contract_document()
            bad["retention_policy"]["max_retained_delta_count"] = invalid_max
            self.assertTrue(list(VALIDATOR.iter_errors(bad)))

    def test_compiled_segments_rejects_unconstrained_objects(self):
        for bad_segment in ({}, {"arbitrary": 1}, {"segment_id": "seg-1", "ordinal": 0, "extra": True}):
            contract = contract_document()
            contract["snapshot_projection_schema"]["compiled_segments"] = [bad_segment]
            self.assertTrue(list(VALIDATOR.iter_errors(contract)))

    def test_ledger_record_enforces_typed_owner_d_cursor_and_owner_i_epoch(self):
        bad_scalar_epoch = contract_document()
        bad_scalar_epoch["applied_ledger_record_schema"]["permission_capability_epoch"] = 4
        self.assertTrue(list(VALIDATOR.iter_errors(bad_scalar_epoch)))
        bad_epoch_domain = contract_document()
        bad_epoch_domain["applied_ledger_record_schema"]["permission_capability_epoch"]["authority_domain"] = "owner_d"
        self.assertTrue(list(VALIDATOR.iter_errors(bad_epoch_domain)))
        bad_cursor_domain = contract_document()
        bad_cursor_domain["applied_ledger_record_schema"]["forget_fence_cursor"]["authority_domain"] = "owner_i"
        self.assertTrue(list(VALIDATOR.iter_errors(bad_cursor_domain)))

    def test_algorithm_status_gates_ungraduated_jcs_algorithm(self):
        contract = contract_document()
        contract["algorithm_status"] = "GRADUATED_NORMATIVE"
        self.assertTrue(list(VALIDATOR.iter_errors(contract)))


class CM18_05SemanticTests(unittest.TestCase):
    def test_i_json_validation_path_rejects_invalid_top_level_and_nested_values(self):
        invalid_values = (-0.0, float("nan"), float("inf"), float("-inf"), "\ud800", 2**53)
        for invalid in invalid_values:
            with self.subTest(location="top-level", invalid=repr(invalid)):
                top = snapshot_projection()
                if isinstance(invalid, str): top["tenant_scope_id"] = invalid
                else: top["context_version"] = invalid
                with self.assertRaises((ValueError, UnicodeEncodeError)):
                    validate_snapshot_projection(top)
            with self.subTest(location="nested", invalid=repr(invalid)):
                nested = snapshot_projection()
                nested["compiled_segments"] = [{"nested": [invalid]}]
                with self.assertRaises((ValueError, UnicodeEncodeError)):
                    validate_snapshot_projection(nested)
        with self.assertRaises((ValueError, UnicodeEncodeError)):
            validate_contract_envelope({**contract_document(), "bad": 2**53})

    def test_fence_epoch_increment_changes_projection_digest(self):
        before = snapshot_projection()
        after = copy.deepcopy(before)
        after["forget_fence_epoch"]["generation"] += 1
        self.assertNotEqual(_digest_projection(before), _digest_projection(after))

    def test_exact_projection_ignores_each_excluded_transport_field(self):
        envelope = {
            **snapshot_projection(),
            "generated_at_utc": "2026-12-10T00:00:00Z",
            "transport_trace_id": "trace-A",
            "request_correlation_id": "request-A",
            "producer_node_id": "node-A",
            "transport_encoding_hint": "json",
            "local_cache_ttl_seconds": 30,
        }
        baseline = _digest_projection(project_snapshot(envelope))
        for excluded in (
            "generated_at_utc", "transport_trace_id", "request_correlation_id",
            "producer_node_id", "transport_encoding_hint", "local_cache_ttl_seconds",
        ):
            changed = dict(envelope)
            changed[excluded] = f"changed-{excluded}"
            self.assertEqual(_digest_projection(project_snapshot(changed)), baseline)

    def test_gap_and_compacted_history_never_advance_applied(self):
        applied, error = apply_delta(6, 8, 4)
        self.assertEqual((applied, error), (6, "ERR_CTX_VER_GAP_DETECTED"))
        applied, error = apply_delta(6, 3, 4)
        self.assertEqual((applied, error), (6, "ERR_CTX_VER_GAP_COMPACTED"))
        applied, error = apply_delta(6, 7, 4)
        self.assertEqual((applied, error), (7, None))

    def test_stale_fence_snapshot_is_rejected(self):
        current = {
            "fence_scope_key": "tenant-1/context-1", "generation": 9,
            "target_set_digest": SHA,
        }
        stale = {**current, "generation": 8}
        self.assertEqual(fallback_fence_error(stale, current), "ERR_CTX_VER_FENCE_STALE")
        self.assertIsNone(fallback_fence_error(current, current))
        other_scope = {**current, "fence_scope_key": "tenant-1/context-2"}
        self.assertEqual(fallback_fence_error(other_scope, current), "ERR_CTX_VER_FENCE_STALE")

    def test_retry_budget_is_bounded(self):
        policy = contract_document()["retention_policy"]
        ok = dict(
            replay_latency_ms=0,
            fence_valid=True,
            integrity_valid=True,
            schema_valid=True,
        )
        self.assertEqual(fallback_error(129, 0.2, 0, policy, **ok),
                         "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED")
        self.assertEqual(fallback_error(10, 0.8, 0, policy, **ok),
                         "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED")
        self.assertEqual(fallback_error(10, 0.2, 3, policy, **ok),
                         "ERR_CTX_VER_FALLBACK_BUDGET_EXHAUSTED")
        self.assertIsNone(fallback_error(10, 0.2, 1, policy, **ok))

    def test_governing_phase1_six_predicate_fallback_thresholds(self):
        policy = contract_document()["retention_policy"]
        ok = dict(
            replay_latency_ms=0,
            fence_valid=True,
            integrity_valid=True,
            schema_valid=True,
        )
        # Subordinate uncalibrated bounds remain 1024 / 128 / 0.75 in policy, never relaxing §7.1.
        self.assertEqual(policy["max_retained_delta_count"], 1024)
        self.assertEqual(effective_retained_delta_cap(policy), 100)
        self.assertEqual(policy["max_delta_chain_len_for_catchup"], 128)
        self.assertEqual(policy["max_cumulative_delta_to_snapshot_bytes_ratio"], 0.75)
        # Omitted fence/integrity/schema/replay inputs MUST fail closed (no implicit success defaults).
        self.assertEqual(
            fallback_error(10, 0.2, 0, policy, replay_latency_ms=0, integrity_valid=True, schema_valid=True),
            "ERR_CTX_VER_FENCE_STALE",
        )
        self.assertEqual(
            fallback_error(10, 0.2, 0, policy, replay_latency_ms=0, fence_valid=True, schema_valid=True),
            "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED",
        )
        self.assertEqual(
            fallback_error(10, 0.2, 0, policy, replay_latency_ms=0, fence_valid=True, integrity_valid=True),
            "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED",
        )
        self.assertEqual(
            fallback_error(10, 0.2, 0, policy, fence_valid=True, integrity_valid=True, schema_valid=True),
            "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED",
        )
        # C_span (> 50)
        self.assertIsNone(fallback_error(50, 0.2, 0, policy, **ok))
        self.assertEqual(fallback_error(51, 0.2, 0, policy, **ok),
                         "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED")
        # C_bytes (>= 0.70)
        self.assertIsNone(fallback_error(10, 0.699, 0, policy, **ok))
        self.assertEqual(fallback_error(10, 0.70, 0, policy, **ok),
                         "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED")
        self.assertEqual(fallback_error(10, 0.75, 0, policy, **ok),
                         "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED")
        # C_replay (> 50ms)
        self.assertIsNone(fallback_error(10, 0.2, 0, policy, **{**ok, "replay_latency_ms": 50}))
        self.assertEqual(fallback_error(10, 0.2, 0, policy, **{**ok, "replay_latency_ms": 51}),
                         "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED")
        # C_fence | C_integrity | C_schema fail-closed
        self.assertEqual(fallback_error(10, 0.2, 0, policy, **{**ok, "fence_valid": False}),
                         "ERR_CTX_VER_FENCE_STALE")
        self.assertEqual(fallback_error(10, 0.2, 0, policy, **{**ok, "integrity_valid": False}),
                         "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED")
        self.assertEqual(fallback_error(10, 0.2, 0, policy, **{**ok, "schema_valid": False}),
                         "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED")
        # §7.1 zero-sized snapshot fail-closed (full_snapshot_serialized_bytes == 0 -> C_bytes = true)
        self.assertEqual(
            fallback_error(10, 0.0, 0, policy, full_snapshot_serialized_bytes=0, **ok),
            "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED",
        )
        self.assertEqual(
            fallback_error(
                10, 0.0, 0, policy,
                full_snapshot_serialized_bytes=0, cumulative_delta_bytes=0, **ok,
            ),
            "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED",
        )
        self.assertIsNone(
            fallback_error(
                10, 0.0, 0, policy,
                full_snapshot_serialized_bytes=100, cumulative_delta_bytes=69, **ok,
            )
        )
        self.assertEqual(
            fallback_error(
                10, 0.0, 0, policy,
                full_snapshot_serialized_bytes=100, cumulative_delta_bytes=70, **ok,
            ),
            "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED",
        )
        # Non-finite or negative byte counts must fail closed before division
        for snap_b, delta_b in (
            (float("inf"), 70),
            (float("nan"), 70),
            (100, float("nan")),
            (100, -1),
        ):
            self.assertEqual(
                fallback_error(
                    10, 0.0, 0, policy,
                    full_snapshot_serialized_bytes=snap_b, cumulative_delta_bytes=delta_b, **ok,
                ),
                "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED",
            )
        # Independent validation of invalid chain_length, retries, byte_ratio, replay_latency_ms, and orphan delta bytes.
        for bad_chain in (True, False, -1, 1.5, float("nan"), float("-inf"), float("inf")):
            self.assertEqual(
                fallback_error(bad_chain, 0.2, 0, policy, **ok),
                "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED",
            )
        for bad_retries in (True, False, -1, 1.5, float("nan")):
            self.assertEqual(
                fallback_error(10, 0.2, bad_retries, policy, **ok),
                "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED",
            )
        for bad_ratio in (True, False, -0.01, float("nan"), float("-inf"), float("inf"), "0.1"):
            self.assertEqual(
                fallback_error(10, bad_ratio, 0, policy, **ok),
                "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED",
            )
        for bad_latency in (True, False, -1, float("nan"), float("-inf"), float("inf"), "10"):
            self.assertEqual(
                fallback_error(10, 0.2, 0, policy, **{**ok, "replay_latency_ms": bad_latency}),
                "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED",
            )
        for orphan_delta in (-1, True, float("nan"), float("inf"), 10):
            self.assertEqual(
                fallback_error(10, 0.2, 0, policy, cumulative_delta_bytes=orphan_delta, **ok),
                "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED",
            )

    def _trusted_verifier(self, ack):
        return ack.get("signature") == "verified-by-test-trust-root"

    def _model(self):
        return LedgerProtocolModel(ack_verifier=self._trusted_verifier)

    def _expected(self, record):
        return {
            "adapter_instance_id": record["adapter_instance_id"],
            "delivery_id": record["delivery_id"],
            "delivery_attempt_id": record["delivery_attempt_id"],
            "agent_context_session_id": record["agent_context_session_id"],
            "inference_request_id": record["inference_request_id"],
            "final_request_boundary_id": record["final_request_boundary_id"],
            "target_version": record["applied_version"],
            "permission_capability_epoch": record["permission_capability_epoch"],
            "forget_fence_cursor": copy.deepcopy(record["forget_fence_cursor"]),
        }

    def _valid_ack(self, record=None, *, ack_id=None, digest=None):
        record = record or ledger_record()
        return {
            "authenticated": True, "signature": "verified-by-test-trust-root",
            "adapter_ack_id": ack_id or record["adapter_ack_id"],
            "adapter_ack_digest": digest or record["adapter_ack_digest"],
            "adapter_instance_id": record["adapter_instance_id"],
            "delivery_id": record["delivery_id"],
            "delivery_attempt_id": record["delivery_attempt_id"],
            "agent_context_session_id": record["agent_context_session_id"],
            "inference_request_id": record["inference_request_id"],
            "final_request_boundary_id": record["final_request_boundary_id"],
            "target_version": record["applied_version"], "apply_coverage": "FULL",
            "permission_capability_epoch": record["permission_capability_epoch"],
            "forget_fence_cursor": copy.deepcopy(record["forget_fence_cursor"]),
            "protected_zone_integrity_ref": record["protected_zone_integrity_ref"],
        }

    def _prepare_next(self, model, *, session="session-1", version=None, ack_id=None, ack_digest=None):
        record = ledger_record()
        if model.durable_records:
            tail = model.durable_records[-1]
            record.update({
                "ledger_seq": len(model.durable_records) + 1,
                "prev_record_digest": tail["record_digest"],
                "record_id": f"record-{len(model.durable_records) + 1}",
                "agent_context_session_id": session,
                "previous_applied_version": model.applied_by_session.get(
                    (record["tenant_scope_id"], record["context_scope_id"], record["adapter_instance_id"], session), 0
                ),
            })
        record["agent_context_session_id"] = session
        record["applied_version"] = version if version is not None else record["previous_applied_version"] + 1
        record["delivery_id"] = f"delivery-{record['ledger_seq']}"
        record["delivery_attempt_id"] = f"attempt-{record['ledger_seq']}"
        record["inference_request_id"] = f"inference-{record['ledger_seq']}"
        record["final_request_boundary_id"] = f"boundary-{record['ledger_seq']}"
        record["adapter_ack_id"] = ack_id or f"ack-{record['ledger_seq']}"
        record["adapter_ack_digest"] = ack_digest or hashlib.sha256(record["adapter_ack_id"].encode()).hexdigest()
        record["record_digest"] = record_digest(record)
        return record

    def test_missing_ack_old_attempt_revoked_epoch_and_stale_fence_fail_closed(self):
        record = ledger_record(); model = self._model(); expected = self._expected(record)
        with self.assertRaisesRegex(ValueError, "missing authenticated"):
            model.append_and_ack(record, expected=expected)
        for field, value in (
            ("delivery_attempt_id", "attempt-old"),
            ("permission_capability_epoch", {"authority_domain": "owner_i", "policy_domain": "default", "epoch": 3}),
        ):
            with self.subTest(field=field):
                bad_record = copy.deepcopy(record); bad_ack = self._valid_ack(record)
                bad_record[field] = value; bad_ack[field] = value
                m = self._model()
                with self.assertRaises(ValueError): m.append_and_ack(bad_record, adapter_ack=bad_ack, expected=expected)
                self.assertEqual((m.durable_records, m.applied_by_session, m.receipts), ([], {}, []))

    def test_forget_fence_requires_trusted_cursor_and_all_representations_match(self):
        record = ledger_record(); ack = self._valid_ack(record); expected = self._expected(record)
        with self.assertRaisesRegex(ValueError, "trusted authoritative"):
            self._model().append_and_ack(record, adapter_ack=ack)
        stale = {**expected["forget_fence_cursor"], "generation": 2}
        stale_epoch = {k: v for k, v in stale.items() if k != "authority_domain"}
        for mutate in (
            lambda r, a: (r.update(forget_fence_cursor=stale), a.update(forget_fence_cursor=stale)),
            lambda r, a: r.update(forget_fence_epoch=stale_epoch),
            lambda r, a: (r.update(forget_fence_cursor={**expected["forget_fence_cursor"], "fence_scope_key":"tenant-2/context-1"}), a.update(forget_fence_cursor={**expected["forget_fence_cursor"], "fence_scope_key":"tenant-2/context-1"})),
        ):
            bad_record=copy.deepcopy(record); bad_ack=copy.deepcopy(ack); mutate(bad_record,bad_ack)
            bad_record["record_digest"] = record_digest(bad_record)
            model=self._model()
            with self.assertRaises(ValueError): model.append_and_ack(bad_record,adapter_ack=bad_ack,expected=expected)
            self.assertEqual((model.durable_records,model.applied_by_session,model.receipts),([],{},[]))

    def test_append_rejects_bad_record_digest_chain_and_sequence_before_fsync(self):
        for defect in ("record_digest", "prev_record_digest", "duplicate_seq", "skipped_seq"):
            with self.subTest(defect=defect):
                model=self._model()
                if defect in ("duplicate_seq", "skipped_seq"):
                    first=ledger_record(); first_ack=self._valid_ack(first)
                    model.append_and_ack(first,adapter_ack=first_ack,expected=self._expected(first))
                    record=self._prepare_next(model)
                    if defect == "duplicate_seq": record["ledger_seq"] = 1
                    else: record["ledger_seq"] = 3
                else:
                    record=ledger_record()
                ack=self._valid_ack(record); expected=self._expected(record)
                if defect == "record_digest": record["record_digest"] = "f" * 64
                elif defect == "prev_record_digest":
                    record["prev_record_digest"] = "e" * 64; record["record_digest"] = record_digest(record)
                elif defect in ("duplicate_seq", "skipped_seq"):
                    record["record_digest"] = record_digest(record)
                with self.assertRaises(ValueError): model.append_and_ack(record,adapter_ack=ack,expected=expected)
                self.assertEqual(model.events[-1], "ledger_durable_commit_receipt") if defect in ("duplicate_seq", "skipped_seq") else self.assertEqual(model.events, [])
                self.assertEqual(len(model.durable_records), 1 if defect in ("duplicate_seq", "skipped_seq") else 0)
                self.assertEqual(len(model.receipts), 1 if defect in ("duplicate_seq", "skipped_seq") else 0)

    def test_append_rejects_non_schema_and_non_ijson_records_without_side_effects(self):
        mutations = (
            ("unexpected_field", lambda r: r.update(unexpected_field="nope")),
            ("apply_mode", lambda r: r.update(apply_mode="NOT_A_SCHEMA_ENUM")),
            ("ledger_seq_bool", lambda r: r.update(ledger_seq=True)),
            ("cursor_generation_unsafe", lambda r: r["forget_fence_cursor"].update(generation=2**53)),
            ("epoch_generation_unsafe", lambda r: r["forget_fence_epoch"].update(generation=2**53)),
            ("permission_epoch_unsafe", lambda r: r["permission_capability_epoch"].update(epoch=2**53)),
        )
        for defect, mutate in mutations:
            with self.subTest(defect=defect):
                record = ledger_record()
                mutate(record)
                record["record_digest"] = record_digest(record)
                model = self._model()
                with self.assertRaises((ValueError, UnicodeEncodeError)):
                    model.append_and_ack(
                        record, adapter_ack=self._valid_ack(record), expected=self._expected(record)
                    )
                self.assertEqual(model.durable_records, [])
                self.assertEqual(model.applied_by_session, {})
                self.assertEqual(model.receipts, [])
                self.assertEqual(model.ack_evidence, {})
                self.assertEqual(model.events, [])

    def test_recovery_rejects_schema_and_ijson_invalid_complete_records(self):
        mutations = (
            ("ledger_seq_bool", lambda r: r.update(ledger_seq=True)),
            ("generation_unsafe", lambda r: r["forget_fence_cursor"].update(generation=2**53)),
            ("unexpected_field", lambda r: r.update(unexpected_field="nope")),
            ("nested_non_finite", lambda r: r.update(protected_zone_integrity_ref=float("inf"))),
        )
        for defect, mutate in mutations:
            with self.subTest(defect=defect):
                record = ledger_record()
                mutate(record)
                record["record_digest"] = record_digest(record)
                with self.assertRaises((ValueError, UnicodeEncodeError)):
                    LedgerProtocolModel.recover([record])

    def test_authenticated_ack_requires_independent_verifier_and_fsync_failure_is_closed(self):
        record=ledger_record(); ack=self._valid_ack(record); expected=self._expected(record)
        unverified=copy.deepcopy(ack); unverified["signature"]="forged"
        model=LedgerProtocolModel(ack_verifier=lambda candidate: False)
        with self.assertRaisesRegex(ValueError,"independent ACK verifier"):
            model.append_and_ack(record,adapter_ack=unverified,expected=expected)
        self.assertEqual((model.durable_records,model.applied_by_session,model.receipts),([],{},[]))
        failed=self._model()
        with self.assertRaises(OSError): failed.append_and_ack(record,adapter_ack=ack,expected=expected,fsync_ok=False)
        self.assertEqual((failed.durable_records,failed.applied_by_session,failed.receipts),([],{},[]))

    def test_interleaved_ack_replay_returns_its_original_receipt_and_is_session_bound(self):
        model=self._model()
        record_a=self._prepare_next(model,ack_id="ack-A",ack_digest="a"*64)
        ack_a=self._valid_ack(record_a)
        receipt_a=model.append_and_ack(record_a,adapter_ack=ack_a,expected=self._expected(record_a))
        record_b=self._prepare_next(model,ack_id="ack-B",ack_digest="b"*64)
        ack_b=self._valid_ack(record_b)
        receipt_b=model.append_and_ack(record_b,adapter_ack=ack_b,expected=self._expected(record_b))
        self.assertEqual((receipt_a["ledger_seq"],receipt_b["ledger_seq"]),(1,2))
        replay=model.append_and_ack(record_a,adapter_ack=ack_a,expected=self._expected(record_a))
        self.assertEqual(replay,receipt_a)
        self.assertEqual(replay["record_digest"],record_a["record_digest"])
        # A replay presented as another Session is not allowed to hit the idempotency map.
        other_session_expected=self._expected(record_a)
        other_session_expected["agent_context_session_id"]="session-2"
        with self.assertRaisesRegex(ValueError,"agent_context_session_id"):
            model.append_and_ack(record_a,adapter_ack=ack_a,expected=other_session_expected)
        conflict=copy.deepcopy(ack_a); conflict["adapter_ack_digest"]="c"*64
        with self.assertRaisesRegex(ValueError,"ACK_CONFLICT"):
            model.append_and_ack(record_a,adapter_ack=conflict,expected=self._expected(record_a))

    def test_recovery_truncates_only_incomplete_tail_and_rejects_corruption(self):
        record = ledger_record()
        record["record_digest"] = record_digest(record)
        recovered = LedgerProtocolModel.recover([record, None])
        self.assertEqual(recovered, [record])
        corrupted = copy.deepcopy(record)
        corrupted["applied_version"] = 99
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            LedgerProtocolModel.recover([corrupted])
        with self.assertRaisesRegex(ValueError, "non-tail"):
            LedgerProtocolModel.recover([None, record])


if __name__ == "__main__":
    unittest.main()
