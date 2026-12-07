"""Conformance tests for Phase 1 NFC digest profile and all 19 added semantic validators."""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROTOCOL_ROOT = HERE.parents[2]
VALIDATORS_DIR = PROTOCOL_ROOT / "validators"
if str(VALIDATORS_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATORS_DIR))

from legacy_family_validators import (  # noqa: E402
    MESSAGE_TYPE_TO_FAMILY,
    validate_legacy_message,
    validate_raw_legacy_message,
)
from phase1_nfc_digest import (  # noqa: E402
    DigestDomain,
    FinalRequestHash,
    LineageManifestDigest,
    ManagedRegionHash,
    PHASE1_NFC_PINNED_UNICODE_VERSION,
    Phase1CanonicalError,
    Phase1NfcDigestError,
    Phase1Mode,
    RUNTIME_UNICODE_VERSION,
    TargetSetDigest,
    assert_unicode_version_compatible,
    canonicalize_phase1_json,
    is_nfc,
    normalize_nfc,
)
from unified_1_2_17_semantic_validator import (  # noqa: E402
    UNIFIED_1_2_17_MESSAGE_TYPES,
    validate_raw_unified_1_2_17_message,
    validate_unified_1_2_17_message,
)

VECTORS_PATH = HERE / "fixtures" / "phase1_nfc_digest_vectors.json"
VALID_UNIFIED_DIR = HERE / "fixtures" / "valid"
JOIN_FIXTURE_PATH = (
    PROTOCOL_ROOT
    / "tests"
    / "conformance"
    / "recovery_cutoff"
    / "fixtures"
    / "valid_recovery_join_1_0_2.json"
)


def _hex64(ch: str) -> str:
    return ch * 64


def _recovery_envelope() -> dict:
    return {
        "issuer_ref": "issuer:test",
        "subject_ref": "subject:test",
        "owner_authority_ref": "owner:test",
        "audience_ref": "audience:test",
        "purpose": "recovery-test",
        "key_ref": "key:1",
        "key_version": "1",
        "algorithm_profile_ref": "alg:ed25519",
        "canonicalization_profile_ref": "BMCP-PHASE1-NFC-V1",
        "digest_profile_ref": "SHA-256",
        "payload_digest": _hex64("a"),
        "signature_ref": "sig:1",
    }


def _valid_legacy_samples() -> dict[str, dict]:
    recovery_join = json.loads(JOIN_FIXTURE_PATH.read_text(encoding="utf-8"))
    return {
        "OWNER_ADMISSION_ENTRY": {
            "schema_id": "bmcp.recovery-cutoff",
            "schema_version": "1.0.5",
            "message_type": "OWNER_ADMISSION_ENTRY",
            "message_id": "msg:entry:1",
            "owner_kind": "D",
            "admission_ref": "adm:1",
            "sequence": "1",
            "entry_digest": _hex64("a"),
            "coc_registration_state": "NOT_REGISTERED",
            "not_registered_reason": "pending",
            "effect_boundary": "WORK_ADMISSION",
            "terminal_state": "PENDING",
            "envelope": _recovery_envelope(),
        },
        "COC_PARTICIPANT_MANIFEST": {
            "schema_id": "bmcp.recovery-cutoff",
            "schema_version": "1.0.5",
            "message_type": "COC_PARTICIPANT_MANIFEST",
            "message_id": "msg:manifest:1",
            "recovery_epoch_ref": "epoch:1",
            "prefix_term": "1",
            "prefix_index": "10",
            "prefix_root": _hex64("a"),
            "enumeration_status": "COMPLETE_EMPTY",
            "participant_count": 0,
            "participant_set_root": _hex64("b"),
            "previous_prefix_digest": _hex64("c"),
            "quorum_commit_proof_ref": "quorum:1",
            "envelope": _recovery_envelope(),
            "participant_entries": [],
            "recovery_batch_ref": "batch:1",
            "recovery_batch_digest": _hex64("d"),
            "participant_manifest_content_digest": _hex64("e"),
        },
        "OWNER_ADMISSION_SNAPSHOT_ATTESTATION": {
            "schema_id": "bmcp.recovery-cutoff",
            "schema_version": "1.0.5",
            "message_type": "OWNER_ADMISSION_SNAPSHOT_ATTESTATION",
            "message_id": "msg:snap:1",
            "owner_kind": "I",
            "gate_ref": "gate:I:1",
            "gate_generation": "1",
            "scope_binding_digest": _hex64("a"),
            "snapshot_generation": "2",
            "request_high_water": "10",
            "admission_high_water": "10",
            "ledger_source_ref": "ledger:I",
            "completeness_method_ref": "method:full",
            "anti_rollback_anchor_ref": "anchor:1",
            "recovery_epoch_ref": "epoch:1",
            "recovery_round_ref": "round:1",
            "envelope": _recovery_envelope(),
            "scope_generation": "1",
            "request_enumeration_status": "COMPLETE_EMPTY",
            "request_members": [],
            "request_member_count": 0,
            "request_member_set_root": _hex64("b"),
            "admission_enumeration_status": "COMPLETE_EMPTY",
            "admission_members": [],
            "admission_member_count": 0,
            "admission_member_set_root": _hex64("c"),
            "secondary_high_waters": {
                "receipt_issue": "1",
                "receipt_consume": "1",
                "producer_domain_inventory_epoch": "1",
            },
        },
        "RECOVERY_CUTOFF_BATCH": {
            "schema_id": "bmcp.recovery-cutoff",
            "schema_version": "1.0.5",
            "message_type": "RECOVERY_CUTOFF_BATCH",
            "message_id": "msg:batch:1",
            "recovery_epoch_ref": "epoch:1",
            "recovery_round_ref": "round:1",
            "prefix_term": "1",
            "prefix_index": "5",
            "prefix_root": _hex64("a"),
            "participant_manifest_ref": "manifest:1",
            "participant_manifest_content_digest": _hex64("b"),
            "owner_snapshot_refs": {"I": "snap:I", "D": "snap:D", "C": "snap:C"},
            "owner_snapshot_digests": {"I": _hex64("1"), "D": _hex64("2"), "C": _hex64("3")},
            "scope_binding_digest": _hex64("c"),
            "reconciliation_attempt_generation": "1",
            "batch_digest": _hex64("d"),
            "quorum_commit_proof_ref": "quorum:1",
            "envelope": _recovery_envelope(),
        },
        "OWNER_GATE_RELEASE_ATTESTATION": {
            "schema_id": "bmcp.recovery-cutoff",
            "schema_version": "1.0.5",
            "message_type": "OWNER_GATE_RELEASE_ATTESTATION",
            "message_id": "msg:release:1",
            "owner_kind": "C",
            "gate_ref": "gate:C:1",
            "gate_generation": "1",
            "release_kind": "OUTAGE_ADMISSION_RELEASE_ONLY",
            "recovery_epoch_ref": "epoch:1",
            "recovery_round_ref": "round:1",
            "recovery_batch_ref": "batch:1",
            "recovery_batch_digest": _hex64("a"),
            "participant_manifest_content_digest": _hex64("b"),
            "snapshot_ref": "snap:C",
            "snapshot_digest": _hex64("c"),
            "request_high_water": "4",
            "admission_high_water": "4",
            "member_set_root": _hex64("d"),
            "scope_binding_digest": _hex64("e"),
            "anti_rollback_anchor_ref": "anchor:1",
            "final_currentness_cas_ref": "cas:1",
            "envelope": _recovery_envelope(),
            "scope_generation": "1",
            "request_member_set_root": _hex64("1"),
            "admission_member_set_root": _hex64("2"),
            "participant_manifest_record_digest": _hex64("3"),
        },
        "RECOVERY_EPOCH_COMPLETED": {
            "schema_id": "bmcp.recovery-cutoff",
            "schema_version": "1.0.5",
            "message_type": "RECOVERY_EPOCH_COMPLETED",
            "message_id": "msg:epoch:done:1",
            "recovery_epoch_ref": "epoch:1",
            "final_batch_ref": "batch:1",
            "final_batch_digest": _hex64("a"),
            "participant_manifest_content_digest": _hex64("b"),
            "required_owner_release_refs": ["rel:I:1", "rel:D:1", "rel:C:1"],
            "all_rounds_root": _hex64("c"),
            "completion_observation_ref": "obs:1",
            "quorum_commit_proof_ref": "quorum:1",
            "envelope": _recovery_envelope(),
            "participant_manifest_record_digest": _hex64("d"),
        },
        "JF10_PREPARE_INTENT_REGISTERED": {
            "schema_id": "bmcp.applied-ack",
            "schema_version": "1.1.1",
            "message_type": "JF10_PREPARE_INTENT_REGISTERED",
            "message_id": "msg-pi-1",
            "message_nonce": "nonce-1",
            "audience": "aud",
            "runtime_session_ref": "sess-1",
            "causal_order_profile_ref": "CausalOrderProfile/1.0",
            "causal_order_coordinator_ref": "coc-1",
            "causal_order_domain_ref": "dom-1",
            "causal_order_transaction_ref": "tx-1",
            "canonicalization_profile_id": "BMCP-PHASE1-NFC-V1",
            "digest_algorithm": "SHA-256",
            "payload_digest": _hex64("a"),
            "integrity_proof_ref": "proof-1",
            "channel_binding_proof_ref": "cb-1",
            "sender_authority_ref": "auth-coc",
            "publication_operation_id": "pub-1",
            "request_digest": _hex64("b"),
            "owner_boundary": "boundary-1",
            "participant_intent_ref": "intent-1",
            "policy_domain_ref": "policy-1",
            "participant_digest": _hex64("c"),
            "storage_authority_db_ref": "db-1",
            "prepare_intent_state": "REGISTERED",
            "prepare_intent_coc_position": "pos-1",
            "prepare_intent_coc_epoch": "1",
            "prepare_intent_entry_digest": _hex64("d"),
            "applicable_d_fence_request_refs": [],
            "d_fence_completeness_attestation_ref": "att-1",
            "registration_commit_proof_ref": "reg-proof-1",
            "prepared_participant_ref": "part-1",
            "prepared_transaction_gid": "GID_1",
        },
        "JF10_PREPARED_PARTICIPANT_REGISTERED": {
            "schema_id": "bmcp.applied-ack",
            "schema_version": "1.1.1",
            "message_type": "JF10_PREPARED_PARTICIPANT_REGISTERED",
            "message_id": "msg-pp-1",
            "message_nonce": "nonce-2",
            "audience": "aud",
            "runtime_session_ref": "sess-1",
            "causal_order_profile_ref": "CausalOrderProfile/1.0",
            "causal_order_coordinator_ref": "coc-1",
            "causal_order_domain_ref": "dom-1",
            "causal_order_transaction_ref": "tx-1",
            "canonicalization_profile_id": "BMCP-PHASE1-NFC-V1",
            "digest_algorithm": "SHA-256",
            "payload_digest": _hex64("a"),
            "integrity_proof_ref": "proof-1",
            "channel_binding_proof_ref": "cb-1",
            "sender_authority_ref": "auth-coc",
            "publication_operation_id": "pub-1",
            "request_digest": _hex64("b"),
            "owner_boundary": "boundary-1",
            "participant_intent_ref": "intent-1",
            "policy_domain_ref": "policy-1",
            "participant_digest": _hex64("c"),
            "storage_authority_db_ref": "db-1",
            "prepared_participant_receipt_ref": "rcpt-1",
            "prepared_participant_receipt_digest": _hex64("d"),
            "storage_prepare_state": "PREPARED_DURABLE",
            "prepared_coc_position": "pos-2",
            "prepared_coc_epoch": "1",
            "prepared_entry_digest": _hex64("e"),
            "prepare_intent_coc_position": "pos-1",
            "prepare_intent_entry_digest": _hex64("f"),
            "storage_private_visibility_state": "NOT_VISIBLE",
            "storage_lock_retention_state": "RETAINED",
            "registration_commit_proof_ref": "reg-proof-2",
            "prepared_participant_ref": "part-1",
            "prepared_transaction_gid": "GID_1",
            "engine_native_transaction_xid_ref": "12345",
            "postgres_system_identifier": "1234567890",
            "target_database_oid": "16384",
            "prepare_timeline": 1,
            "prepare_lsn": "0/16B3748",
            "storage_signer_key_version": "1",
        },
        "JF10_BRIDGE_RECONCILIATION_RECORDED": {
            "schema_id": "bmcp.applied-ack",
            "schema_version": "1.1.1",
            "message_type": "JF10_BRIDGE_RECONCILIATION_RECORDED",
            "message_id": "msg-br-1",
            "message_nonce": "nonce-3",
            "audience": "aud",
            "runtime_session_ref": "sess-1",
            "causal_order_profile_ref": "CausalOrderProfile/1.0",
            "causal_order_coordinator_ref": "coc-1",
            "causal_order_domain_ref": "dom-1",
            "causal_order_transaction_ref": "tx-1",
            "canonicalization_profile_id": "BMCP-PHASE1-NFC-V1",
            "digest_algorithm": "SHA-256",
            "payload_digest": _hex64("a"),
            "integrity_proof_ref": "proof-1",
            "channel_binding_proof_ref": "cb-1",
            "sender_authority_ref": "auth-coc",
            "publication_operation_id": "pub-1",
            "request_digest": _hex64("b"),
            "owner_boundary": "boundary-1",
            "participant_intent_ref": "intent-1",
            "policy_domain_ref": "policy-1",
            "participant_digest": _hex64("c"),
            "storage_authority_db_ref": "db-1",
            "reconciliation_id": "rec-1",
            "reconciliation_digest": _hex64("d"),
            "reconciliation_state": "RECONCILED_TERMINAL",
            "reconciled_coc_prefix_position": "pos-5",
            "reconciled_coc_prefix_digest": _hex64("e"),
            "i_authoritative_lookup_ref": "i-lookup-1",
            "i_lookup_state": "COMMIT_WON",
            "storage_authoritative_lookup_ref": "s-lookup-1",
            "storage_lookup_state": "UNKNOWN",
            "d_barrier_lookup_ref": "d-lookup-1",
            "d_barrier_state": "SATISFIED",
            "reconciliation_observation_ref": "obs-1",
            "coc_commit_proof_ref": "coc-proof-3",
            "prepared_participant_ref": "part-1",
            "prepared_transaction_gid": "GID_1",
        },
        "I_JF10_TERMINAL_DECISION_OBSERVED": {
            "schema_id": "bmcp.applied-ack",
            "schema_version": "1.1.1",
            "message_type": "I_JF10_TERMINAL_DECISION_OBSERVED",
            "message_id": "msg-i-1",
            "message_nonce": "nonce-1",
            "audience": "aud",
            "runtime_session_ref": "sess-1",
            "causal_order_profile_ref": "CausalOrderProfile/1.0",
            "causal_order_coordinator_ref": "coc-1",
            "causal_order_domain_ref": "dom-1",
            "causal_order_transaction_ref": "tx-1",
            "canonicalization_profile_id": "BMCP-PHASE1-NFC-V1",
            "digest_algorithm": "SHA-256",
            "payload_digest": _hex64("a"),
            "integrity_proof_ref": "proof-1",
            "channel_binding_proof_ref": "cb-1",
            "sender_authority_ref": "auth-I",
            "publication_operation_id": "pub-1",
            "request_digest": _hex64("b"),
            "owner_boundary": "boundary-1",
            "participant_intent_ref": "intent-1",
            "policy_domain_ref": "policy-1",
            "participant_digest": _hex64("c"),
            "storage_authority_db_ref": "db-1",
            "i_authorization_terminal_ref": "term-1",
            "i_commit_authorization_receipt_ref": "rcpt-1",
            "i_receipt_consumption_proof_ref": "cons-1",
            "i_sequencer_ref": "seq-1",
            "i_sequencer_epoch": "1",
            "i_sequencer_position": "10",
            "i_decision_id": "dec-1",
            "i_decision_digest": _hex64("d"),
            "i_terminal_outcome": "COMMIT_WON",
            "i_revocation_request_state": "NONE_AT_TERMINALIZATION",
            "observed_coc_prepare_intent_position": "pos-1",
            "observed_coc_prepared_position": "pos-2",
            "i_owner_signature_ref": "sig-I",
            "coc_observation_commit_proof_ref": "coc-proof-1",
            "prepared_participant_ref": "part-1",
            "prepared_transaction_gid": "GID_1",
        },
        "STORAGE_JF10_PARTICIPANT_RESOLVED": {
            "schema_id": "bmcp.applied-ack",
            "schema_version": "1.1.1",
            "message_type": "STORAGE_JF10_PARTICIPANT_RESOLVED",
            "message_id": "msg-s-1",
            "message_nonce": "nonce-2",
            "audience": "aud",
            "runtime_session_ref": "sess-1",
            "causal_order_profile_ref": "CausalOrderProfile/1.0",
            "causal_order_coordinator_ref": "coc-1",
            "causal_order_domain_ref": "dom-1",
            "causal_order_transaction_ref": "tx-1",
            "canonicalization_profile_id": "BMCP-PHASE1-NFC-V1",
            "digest_algorithm": "SHA-256",
            "payload_digest": _hex64("a"),
            "integrity_proof_ref": "proof-1",
            "channel_binding_proof_ref": "cb-1",
            "sender_authority_ref": "auth-S",
            "publication_operation_id": "pub-1",
            "request_digest": _hex64("b"),
            "owner_boundary": "boundary-1",
            "participant_intent_ref": "intent-1",
            "policy_domain_ref": "policy-1",
            "participant_digest": _hex64("c"),
            "storage_authority_db_ref": "db-1",
            "storage_resolution_outcome": "COMMITTED",
            "storage_resolution_transaction_ref": "res-tx-1",
            "storage_resolution_position": "pos-3",
            "storage_resolution_digest": _hex64("d"),
            "storage_owner_outcome_ref": "out-1",
            "storage_owner_signature_ref": "sig-S",
            "storage_visibility_state": "VISIBLE",
            "storage_lock_release_state": "RELEASED_AFTER_TERMINAL",
            "storage_same_xid_proof_ref": "xid-proof-1",
            "storage_publication_receipt_ref": "pub-rcpt-1",
            "visibility_pointer_transaction_ref": "vis-tx-1",
            "coc_observation_position": "pos-4",
            "coc_observation_epoch": "1",
            "coc_observation_entry_digest": _hex64("e"),
            "coc_commit_proof_ref": "coc-proof-2",
            "prepared_participant_ref": "part-1",
            "prepared_transaction_gid": "GID_1",
            "engine_native_transaction_xid_ref": "12345",
            "postgres_system_identifier": "1234567890",
            "target_database_oid": "16384",
            "prepare_timeline": 1,
            "prepare_lsn": "0/16B3748",
            "storage_signer_key_version": "1",
        },
        "RECOVERY_JOIN_PROOF": recovery_join,
        "Storage.PreparedParticipantReceipt": {
            "schema_id": "bmcp.storage-prepared-participant-proof",
            "schema_version": "1.0.0",
            "message_type": "Storage.PreparedParticipantReceipt",
            "message_id": "message-1",
            "message_nonce": "nonce-1",
            "signature_envelope": {
                "payload_type": "Storage.PreparedParticipantReceipt",
                "schema_version": "1.0.0",
                "issuer_principal_ref": "issuer",
                "subject_ref": "subject",
                "owner_authority_ref": "authority",
                "audience_ref": "audience",
                "target_environment_ref": "environment",
                "purpose": "prepared-receipt",
                "key_id": "key",
                "key_version": "1",
                "algorithm_profile_ref": "algorithm",
                "canonicalization_profile_ref": "canonicalization",
                "digest_profile_ref": "digest-profile",
                "issued_at": "2026-11-21T12:00:00Z",
                "trust_status_evidence_ref": "trust-evidence",
                "payload_digest": _hex64("a"),
                "signature": "AbCd_123-",
            },
            "payload": {
                "prepared_participant_ref": "participant",
                "prepared_transaction_gid": "GID_123",
                "postgresql_native_xid": 0,
                "canonical_authority_db_ref": "authority-db",
                "database_incarnation_ref": "incarnation",
                "postgresql_system_identifier": "0123456789",
                "postgresql_database_oid": "00042",
                "original_prepare_timeline": 1,
                "original_prepare_lsn": "A/BC",
                "publication_operation_id": "operation",
                "request_digest": _hex64("a"),
                "participant_tuple_digest": _hex64("b"),
                "owner_boundary_ref": "boundary",
                "causal_order_domain_ref": "causal-domain",
                "policy_domain_ref": "policy-domain",
                "coc_prepare_intent_position": "position",
                "coc_prepare_intent_digest": _hex64("c"),
                "prepare_attempt_ref": "attempt",
                "prepare_attempt_generation": 1,
                "participant_ledger_ref": "ledger",
                "participant_ledger_version": 1,
                "prepared_state": "PREPARED",
                "prepared_observation_source": "AUTHORITATIVE_WRITABLE_PRIMARY_READBACK",
                "prepared_observed_at": "2026-11-21T12:00:00Z",
            },
        },
        "Storage.StorageResolutionProof": {
            "schema_id": "bmcp.storage-prepared-participant-proof",
            "schema_version": "1.0.0",
            "message_type": "Storage.StorageResolutionProof",
            "message_id": "message-2",
            "message_nonce": "nonce-2",
            "signature_envelope": {
                "payload_type": "Storage.StorageResolutionProof",
                "schema_version": "1.0.0",
                "issuer_principal_ref": "issuer",
                "subject_ref": "subject",
                "owner_authority_ref": "authority",
                "audience_ref": "audience",
                "target_environment_ref": "environment",
                "purpose": "resolution-proof",
                "key_id": "key",
                "key_version": "1",
                "algorithm_profile_ref": "algorithm",
                "canonicalization_profile_ref": "canonicalization",
                "digest_profile_ref": "digest-profile",
                "issued_at": "2026-11-21T12:00:00Z",
                "trust_status_evidence_ref": "trust-evidence",
                "payload_digest": _hex64("a"),
                "signature": "AbCd_123-",
            },
            "payload": {
                "prepared_participant_ref": "participant",
                "prepared_transaction_gid": "GID_123",
                "postgresql_native_xid": 42,
                "canonical_authority_db_ref": "authority-db",
                "database_incarnation_ref": "incarnation",
                "postgresql_system_identifier": "0123456789",
                "postgresql_database_oid": "00042",
                "original_prepare_timeline": 1,
                "original_prepare_lsn": "A/BC",
                "publication_operation_id": "operation",
                "request_digest": _hex64("a"),
                "participant_tuple_digest": _hex64("b"),
                "owner_boundary_ref": "boundary",
                "causal_order_domain_ref": "causal-domain",
                "policy_domain_ref": "policy-domain",
                "coc_prepare_intent_position": "position",
                "coc_prepare_intent_digest": _hex64("c"),
                "prepare_attempt_ref": "attempt",
                "prepare_attempt_generation": 1,
                "participant_ledger_ref": "ledger",
                "participant_ledger_version": 1,
                "storage_resolution_outcome": "COMMITTED",
                "participant_outcome_ledger_ref": "outcome-ledger",
                "participant_outcome_ledger_version": 2,
                "authoritative_source_role": "CANONICAL_WRITABLE_PRIMARY",
                "owner_final_gate_participant_ref": "final-gate",
                "commit_authorization_receipt_ref": "commit-rcpt",
                "commit_authorization_receipt_digest": _hex64("1"),
                "i_receipt_consumption_ref": "i-cons",
                "i_receipt_consumption_digest": _hex64("2"),
                "i_terminal_proof_ref": "i-proof",
                "i_terminal_proof_digest": _hex64("3"),
                "i_sequencer_ref": "seq-1",
                "i_sequencer_epoch": "1",
                "i_sequencer_position": "10",
                "i_permission_epoch": "1",
                "i_terminal_outcome": "COMMIT_WON",
                "storage_same_gid_resolution_ref": "same-gid-1",
                "storage_private_visibility_state": "VISIBLE",
                "storage_lock_retention_state": "RELEASED_AFTER_TERMINAL",
                "visibility_pointer_transaction_ref": "vis-tx",
                "publication_receipt_ref": "pub-rcpt",
                "publication_receipt_digest": _hex64("4"),
                "atomic_publication_transaction_ref": "atomic-tx",
                "recovery_observations": [],
            },
        },
    }


class Phase1NfcAndSemanticValidatorsTests(unittest.TestCase):
    def test_01_phase1_nfc_shared_vectors(self) -> None:
        doc = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))
        for vec in doc["vectors"]:
            mode = Phase1Mode(vec["mode"])
            with self.subTest(vector=vec["id"]):
                actual_canon = canonicalize_phase1_json(vec["payload"], mode=mode).decode("utf-8")
                self.assertEqual(actual_canon, vec["expected_canonical_json"])
                d_ts = TargetSetDigest.compute(vec["payload"], mode=mode).hex_digest
                d_lm = LineageManifestDigest.compute(vec["payload"], mode=mode).hex_digest
                d_mr = ManagedRegionHash.compute(vec["payload"], mode=mode).hex_digest
                d_fr = FinalRequestHash.compute(vec["payload"], mode=mode).hex_digest
                self.assertEqual(d_ts, vec["expected_digests"]["target_set_digest"])
                self.assertEqual(d_lm, vec["expected_digests"]["lineage_manifest_digest"])
                self.assertEqual(d_mr, vec["expected_digests"]["managed_region_hash"])
                self.assertEqual(d_fr, vec["expected_digests"]["final_request_hash"])
                self.assertEqual(len({d_ts, d_lm, d_mr, d_fr}), 4)

        for vec in doc["rejected_vectors"]:
            mode = Phase1Mode(vec["mode"])
            with self.subTest(rejected=vec["id"]):
                with self.assertRaises(Phase1CanonicalError) as ctx:
                    canonicalize_phase1_json(vec["payload"], mode=mode)
                self.assertEqual(ctx.exception.code, vec["expected_error_code"])

    def test_02_nfkc_forbidden_and_nfc_normalization(self) -> None:
        self.assertTrue(is_nfc("\uff21"))
        self.assertTrue(is_nfc("\ufb01"))
        self.assertTrue(is_nfc("\uff0f"))
        self.assertEqual(normalize_nfc("cafe\u0301"), "caf\u00e9")
        self.assertNotEqual(
            TargetSetDigest.compute({"v": "\uff21"}).hex_digest,
            TargetSetDigest.compute({"v": "A"}).hex_digest,
        )

    def test_02b_unicode_version_pin_and_integer_bounds(self) -> None:
        self.assertEqual(PHASE1_NFC_PINNED_UNICODE_VERSION, "15.0.0")
        self.assertEqual(RUNTIME_UNICODE_VERSION, "15.0.0")
        assert_unicode_version_compatible()

        self.assertEqual(
            canonicalize_phase1_json({"n": -(1 << 63)}).decode("utf-8"),
            '{"n":-9223372036854775808}',
        )
        self.assertEqual(
            canonicalize_phase1_json({"n": (1 << 64) - 1}).decode("utf-8"),
            '{"n":18446744073709551615}',
        )
        for bad in (1 << 64, -(1 << 63) - 1):
            with self.assertRaises(Phase1NfcDigestError) as ctx:
                canonicalize_phase1_json({"n": bad})
            self.assertEqual(ctx.exception.code, "integer_out_of_range")

    def test_03_unified_1_2_17_semantic_validator_all_11_valid_and_negatives(self) -> None:
        covered: set[str] = set()
        for path in sorted(VALID_UNIFIED_DIR.glob("*.json")):
            res = validate_raw_unified_1_2_17_message(path.read_bytes())
            self.assertEqual(res["status"], "LOCAL_SEMANTICS_VALID", msg=f"{path.name}: {res}")
            self.assertEqual(res["external_authority_status"], "UNKNOWN")
            covered.add(res["message_type"])
        self.assertEqual(covered, set(UNIFIED_1_2_17_MESSAGE_TYPES))

        # Negative: count sum mismatch
        batch = json.loads((VALID_UNIFIED_DIR / "coc_recovery_cutoff_batch.json").read_text())
        batch["manifest_member_count"] = 2
        res = validate_unified_1_2_17_message(batch)
        self.assertEqual(res["status"], "INVALID")

        # Negative: NFD injection
        rel = json.loads((VALID_UNIFIED_DIR / "owner_local_gate_release_i.json").read_text())
        rel["audience"] = "cafe\u0301"
        res = validate_unified_1_2_17_message(rel)
        self.assertEqual(res["status"], "INVALID")

    def test_04_legacy_family_validators_all_10_types_and_negatives(self) -> None:
        samples = _valid_legacy_samples()
        self.assertEqual(set(samples.keys()), set(MESSAGE_TYPE_TO_FAMILY.keys()))
        for mt, sample in samples.items():
            with self.subTest(legacy_message_type=mt):
                res = validate_raw_legacy_message(json.dumps(sample).encode("utf-8"))
                self.assertEqual(res["status"], "LOCAL_SEMANTICS_VALID", msg=f"{mt}: {res}")
                self.assertEqual(res["external_authority_status"], "UNKNOWN")

        # Negative: RECOVERY_JOIN_PROOF target_set_digest == lineage_manifest_digest
        bad_join = copy.deepcopy(samples["RECOVERY_JOIN_PROOF"])
        bad_join["participant_to_owner_evidence"] = [
            {
                "participant_intent_ref": "intent:1",
                "owner_kind": "D",
                "owner_evidence_ref": "ev:1",
                "owner_evidence_digest": _hex64("1"),
                "target_set_digest": _hex64("f"),
                "lineage_manifest_digest": _hex64("f"),
            }
        ]
        res = validate_legacy_message(bad_join)
        self.assertEqual(res["status"], "INVALID")

        # Negative: Unified 1.2.17 overlapping message_type must not route as legacy
        unified_epoch = json.loads((VALID_UNIFIED_DIR / "recovery_epoch_completed.json").read_text())
        res_u = validate_legacy_message(unified_epoch)
        self.assertEqual(res_u["status"], "INVALID")


if __name__ == "__main__":
    unittest.main(verbosity=2)
