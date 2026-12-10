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

from jsonschema import Draft202012Validator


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
    return {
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
        "permission_capability_epoch": 4,
        "forget_fence_cursor": {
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
        "record_digest": SHA,
    }


def contract_document():
    return {
        "contract_version": "1.0.0",
        "algorithm_id": "aimba-ctx-snap-sha256-jcs-v1",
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


def fallback_error(chain_length, byte_ratio, retries, policy):
    if retries >= policy["max_fallback_retry_budget"]:
        return "ERR_CTX_VER_FALLBACK_BUDGET_EXHAUSTED"
    if (chain_length > policy["max_delta_chain_len_for_catchup"]
            or byte_ratio > policy["max_cumulative_delta_to_snapshot_bytes_ratio"]):
        return "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED"
    return None


def record_digest(record):
    body = {key: value for key, value in record.items() if key != "record_digest"}
    encoded = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class LedgerProtocolModel:
    """Authenticated Adapter ACK validation plus fsync-backed ledger receipt model."""

    def __init__(self):
        self.durable_records = []
        self.applied_by_session = {}
        self.ack_evidence = {}
        self.events = []
        self.receipts = []

    def append_and_ack(self, record, *, adapter_ack=None, expected=None, fsync_ok=True):
        if adapter_ack is None:
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: missing authenticated Adapter ACK")
        expected = expected or {
            "adapter_instance_id": "adapter-1", "delivery_id": "delivery-1",
            "delivery_attempt_id": "attempt-1", "agent_context_session_id": "session-1",
            "inference_request_id": "inference-1", "final_request_boundary_id": "boundary-1",
            "target_version": 7, "permission_capability_epoch": 4,
            "forget_fence_cursor": record["forget_fence_cursor"],
        }
        ack_id = adapter_ack.get("adapter_ack_id")
        ack_digest = adapter_ack.get("adapter_ack_digest")
        if not ack_id or not ack_digest or not adapter_ack.get("authenticated"):
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: unauthenticated/incomplete ACK")
        prior = self.ack_evidence.get(ack_id)
        if prior is not None:
            if prior != ack_digest:
                raise ValueError("ERR_CTX_VER_ADAPTER_ACK_CONFLICT")
            self.events.append("idempotent_prior_receipt")
            return self.receipts[-1]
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
        if adapter_ack.get("target_version") != expected["target_version"] or record["applied_version"] != expected["target_version"]:
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: wrong target version")
        if adapter_ack.get("apply_coverage") != "FULL" or record["apply_coverage"] != "FULL":
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: incomplete coverage")
        if adapter_ack.get("permission_capability_epoch") != expected["permission_capability_epoch"]:
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: revoked/expired epoch")
        if adapter_ack.get("forget_fence_cursor") != expected["forget_fence_cursor"] or record["forget_fence_cursor"] != expected["forget_fence_cursor"]:
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: stale ForgetFence")
        if not adapter_ack.get("protected_zone_integrity_ref") or record.get("protected_zone_integrity_ref") != adapter_ack["protected_zone_integrity_ref"]:
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: missing final commit evidence")
        if record.get("adapter_ack_id") != ack_id or record.get("adapter_ack_digest") != ack_digest:
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: ledger does not bind ACK")
        session_key = (record["tenant_scope_id"], record["context_scope_id"], record["adapter_instance_id"], record["agent_context_session_id"])
        current = self.applied_by_session.get(session_key, record["previous_applied_version"])
        if record["previous_applied_version"] != current:
            raise ValueError("ERR_CTX_VER_ADAPTER_ACK_INVALID: session watermark mismatch")
        self.events.append("append")
        if not fsync_ok:
            self.events.append("fsync_failed")
            raise OSError("ERR_CTX_VER_LEDGER_PERSIST_FAILED")
        self.events.append("fsync")
        self.durable_records.append(copy.deepcopy(record))
        self.applied_by_session[session_key] = record["applied_version"]
        self.ack_evidence[ack_id] = ack_digest
        receipt = {"ledger_seq": record["ledger_seq"], "record_digest": record["record_digest"], "durable": True}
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
        self.assertEqual(fallback_error(129, 0.2, 0, policy),
                         "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED")
        self.assertEqual(fallback_error(10, 0.8, 0, policy),
                         "ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED")
        self.assertEqual(fallback_error(10, 0.2, 3, policy),
                         "ERR_CTX_VER_FALLBACK_BUDGET_EXHAUSTED")
        self.assertIsNone(fallback_error(10, 0.2, 1, policy))

    def _valid_ack(self):
        return {
            "authenticated": True, "adapter_ack_id": "ack-1", "adapter_ack_digest": "b" * 64,
            "adapter_instance_id": "adapter-1", "delivery_id": "delivery-1",
            "delivery_attempt_id": "attempt-1", "agent_context_session_id": "session-1",
            "inference_request_id": "inference-1", "final_request_boundary_id": "boundary-1",
            "target_version": 7, "apply_coverage": "FULL", "permission_capability_epoch": 4,
            "forget_fence_cursor": ledger_record()["forget_fence_cursor"],
            "protected_zone_integrity_ref": "integrity-evidence-1",
        }

    def test_missing_ack_old_attempt_revoked_epoch_and_stale_fence_fail_closed(self):
        record = ledger_record()
        with self.assertRaisesRegex(ValueError, "missing authenticated"):
            LedgerProtocolModel().append_and_ack(record)
        for field, value in (("delivery_attempt_id", "attempt-old"), ("permission_capability_epoch", 3),
                             ("forget_fence_cursor", {"fence_scope_key":"tenant-1/context-1", "generation":2, "target_set_digest":SHA})):
            with self.subTest(field=field):
                model=LedgerProtocolModel(); ack=self._valid_ack(); ack[field]=value
                with self.assertRaises(ValueError): model.append_and_ack(record, adapter_ack=ack)
                self.assertEqual(model.durable_records, [])
                self.assertEqual(model.applied_by_session, {})

    def test_authenticated_ack_then_fsync_receipt_and_failure_ordering(self):
        model=LedgerProtocolModel(); record=ledger_record(); ack=self._valid_ack()
        receipt=model.append_and_ack(record, adapter_ack=ack)
        self.assertEqual(model.events, ["append", "fsync", "ledger_durable_commit_receipt"])
        self.assertTrue(receipt["durable"])
        failed=LedgerProtocolModel()
        with self.assertRaises(OSError): failed.append_and_ack(record, adapter_ack=ack, fsync_ok=False)
        self.assertEqual(failed.durable_records, []); self.assertEqual(failed.applied_by_session, {})

    def test_ack_idempotency_conflict_and_session_isolation(self):
        model=LedgerProtocolModel(); record=ledger_record(); ack=self._valid_ack()
        first=model.append_and_ack(record, adapter_ack=ack)
        second=model.append_and_ack(record, adapter_ack=ack)
        self.assertEqual(first, second); self.assertEqual(len(model.durable_records), 1)
        conflicting=self._valid_ack(); conflicting["adapter_ack_digest"]="c"*64
        with self.assertRaisesRegex(ValueError, "ACK_CONFLICT"):
            model.append_and_ack(record, adapter_ack=conflicting)
        # Same Adapter, different Context Session has a distinct watermark scope.
        other=ledger_record(); other.update({"ledger_seq":2,"record_id":"record-2","agent_context_session_id":"session-2","delivery_attempt_id":"attempt-2","delivery_id":"delivery-2","inference_request_id":"inference-2","final_request_boundary_id":"boundary-2","adapter_ack_id":"ack-2","adapter_ack_digest":"d"*64,"previous_applied_version":0})
        other_ack=self._valid_ack(); other_ack.update({"adapter_ack_id":"ack-2","adapter_ack_digest":"d"*64,"delivery_id":"delivery-2","delivery_attempt_id":"attempt-2","agent_context_session_id":"session-2","inference_request_id":"inference-2","final_request_boundary_id":"boundary-2"})
        expected={"adapter_instance_id":"adapter-1","delivery_id":"delivery-2","delivery_attempt_id":"attempt-2","agent_context_session_id":"session-2","inference_request_id":"inference-2","final_request_boundary_id":"boundary-2","target_version":7,"permission_capability_epoch":4,"forget_fence_cursor":other["forget_fence_cursor"]}
        model.append_and_ack(other, adapter_ack=other_ack, expected=expected)
        self.assertEqual(len(model.applied_by_session), 2)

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
