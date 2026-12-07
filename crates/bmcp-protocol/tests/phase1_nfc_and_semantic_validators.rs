#![recursion_limit = "512"]

use bmcp_protocol::digest::p0_digest_of_value;
use bmcp_protocol::phase1_nfc_digest::{
    canonicalize_phase1_json, compute_domain_digest, is_nfc, normalize_nfc, DigestDomain,
    FinalRequestHash, LineageManifestDigest, ManagedRegionHash, Phase1CanonicalError, Phase1Mode,
    TargetSetDigest,
};
use bmcp_protocol::semantic_validators::{
    validate_any_bmcp_message_semantics, validate_legacy_message_semantics,
    validate_unified_1_2_17_semantics, ExternalAuthorityStatus, MessageFamily,
    SemanticValidationError,
};
use bmcp_protocol::{parse_dispatch_semantic, LEGACY_DISPATCH_MESSAGE_TYPES, UNIFIED_1_2_17_MESSAGE_TYPES};
use serde_json::{json, Value};
use std::collections::BTreeSet;
use std::fs;
use std::path::Path;

fn repo_root() -> std::path::PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../..")
        .canonicalize()
        .expect("repo root")
}

fn hex64(ch: char) -> String {
    std::iter::repeat_n(ch, 64).collect()
}

fn recovery_envelope() -> Value {
    json!({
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
        "payload_digest": hex64('a'),
        "signature_ref": "sig:1"
    })
}

fn valid_applied_delivery_evidence() -> Value {
    let mut v = json!({
        "schema_artifact_revision": "1.0.0",
        "message_type": "APPLIED_DELIVERY_EVIDENCE_RECORDED",
        "issuer_ref": "issuer",
        "sender_authority_ref": "authority",
        "sender_subject_ref": "subject",
        "audience": "audience",
        "message_id": "message",
        "message_nonce": "nonce",
        "signing_sequence_namespace_ref": "namespace",
        "signing_record_sequence": "1",
        "signature_profile_id": "profile",
        "key_id_ref": "key",
        "key_version": "1",
        "adapter_instance_ref": "adapter-instance",
        "runtime_session_ref": "runtime-session",
        "delivery_id": "delivery",
        "delivery_attempt_id": "attempt",
        "inference_request_id": "inference",
        "final_request_boundary_id": "boundary",
        "adapter_capability_epoch": "1",
        "evidence_kind": "APPLIED_CONTEXT_OBSERVED",
        "evidence_tier": "TIER_2",
        "adapter_ref": "adapter",
        "runtime_instance_ref": "runtime",
        "context_id": "context",
        "context_version": "v1",
        "materialized_context_version": "v1",
        "final_request_boundary_type": "final",
        "managed_region_id": "region",
        "managed_region_revision": "1",
        "managed_region_inventory_digest": hex64('a'),
        "managed_region_coverage": "PARTIAL",
        "managed_region_digest": hex64('b'),
        "digest_profile": "p0",
        "evidence_issuer_ref": "evidence-issuer",
        "evidence_schema_version": "1.0.0",
        "submission_observed_at": "2026-01-01T12:30:45Z",
        "correlation_ref": "correlation",
        "causation_ref": "causation",
        "audit_ref": "audit",
        "c_submit_outcome_ref": "submit",
        "c_outcome_record_ref": "record",
        "c_outcome_record_sequence": "2",
        "c_outcome_payload_digest": hex64('c'),
        "payload_digest": hex64('0'),
        "signature": "signature",
        "integrity_proof_ref": "proof"
    });
    let digest = p0_digest_of_value(&v).expect("p0 digest");
    v["payload_digest"] = Value::String(digest);
    v
}

fn valid_legacy_messages() -> Vec<(&'static str, Value)> {
    let join_fixture_path = repo_root()
        .join("08-bmcp-protocol/tests/conformance/recovery_cutoff/fixtures/valid_recovery_join_1_0_2.json");
    let recovery_join: Value =
        serde_json::from_str(&fs::read_to_string(join_fixture_path).expect("read join fixture"))
            .expect("parse join fixture");

    vec![
        ("APPLIED_DELIVERY_EVIDENCE_RECORDED", valid_applied_delivery_evidence()),
        (
            "OWNER_ADMISSION_ENTRY",
            json!({
                "schema_id": "bmcp.recovery-cutoff",
                "schema_version": "1.0.5",
                "message_type": "OWNER_ADMISSION_ENTRY",
                "message_id": "msg:entry:1",
                "owner_kind": "D",
                "admission_ref": "adm:1",
                "sequence": "1",
                "entry_digest": hex64('a'),
                "coc_registration_state": "NOT_REGISTERED",
                "not_registered_reason": "pending",
                "effect_boundary": "WORK_ADMISSION",
                "terminal_state": "PENDING",
                "envelope": recovery_envelope()
            }),
        ),
        (
            "COC_PARTICIPANT_MANIFEST",
            json!({
                "schema_id": "bmcp.recovery-cutoff",
                "schema_version": "1.0.5",
                "message_type": "COC_PARTICIPANT_MANIFEST",
                "message_id": "msg:manifest:1",
                "recovery_epoch_ref": "epoch:1",
                "prefix_term": "1",
                "prefix_index": "10",
                "prefix_root": hex64('a'),
                "enumeration_status": "COMPLETE_EMPTY",
                "participant_count": 0,
                "participant_set_root": hex64('b'),
                "previous_prefix_digest": hex64('c'),
                "quorum_commit_proof_ref": "quorum:1",
                "envelope": recovery_envelope(),
                "participant_entries": [],
                "recovery_batch_ref": "batch:1",
                "recovery_batch_digest": hex64('d'),
                "participant_manifest_content_digest": hex64('e')
            }),
        ),
        (
            "OWNER_ADMISSION_SNAPSHOT_ATTESTATION",
            json!({
                "schema_id": "bmcp.recovery-cutoff",
                "schema_version": "1.0.5",
                "message_type": "OWNER_ADMISSION_SNAPSHOT_ATTESTATION",
                "message_id": "msg:snap:1",
                "owner_kind": "I",
                "gate_ref": "gate:I:1",
                "gate_generation": "1",
                "scope_binding_digest": hex64('a'),
                "snapshot_generation": "2",
                "request_high_water": "10",
                "admission_high_water": "10",
                "ledger_source_ref": "ledger:I",
                "completeness_method_ref": "method:full",
                "anti_rollback_anchor_ref": "anchor:1",
                "recovery_epoch_ref": "epoch:1",
                "recovery_round_ref": "round:1",
                "envelope": recovery_envelope(),
                "scope_generation": "1",
                "request_enumeration_status": "COMPLETE_EMPTY",
                "request_members": [],
                "request_member_count": 0,
                "request_member_set_root": hex64('b'),
                "admission_enumeration_status": "COMPLETE_EMPTY",
                "admission_members": [],
                "admission_member_count": 0,
                "admission_member_set_root": hex64('c'),
                "secondary_high_waters": {
                    "receipt_issue": "1",
                    "receipt_consume": "1",
                    "producer_domain_inventory_epoch": "1"
                }
            }),
        ),
        (
            "RECOVERY_CUTOFF_BATCH",
            json!({
                "schema_id": "bmcp.recovery-cutoff",
                "schema_version": "1.0.5",
                "message_type": "RECOVERY_CUTOFF_BATCH",
                "message_id": "msg:batch:1",
                "recovery_epoch_ref": "epoch:1",
                "recovery_round_ref": "round:1",
                "prefix_term": "1",
                "prefix_index": "5",
                "prefix_root": hex64('a'),
                "participant_manifest_ref": "manifest:1",
                "participant_manifest_content_digest": hex64('b'),
                "owner_snapshot_refs": {"I": "snap:I", "D": "snap:D", "C": "snap:C"},
                "owner_snapshot_digests": {"I": hex64('1'), "D": hex64('2'), "C": hex64('3')},
                "scope_binding_digest": hex64('c'),
                "reconciliation_attempt_generation": "1",
                "batch_digest": hex64('d'),
                "quorum_commit_proof_ref": "quorum:1",
                "envelope": recovery_envelope()
            }),
        ),
        (
            "OWNER_GATE_RELEASE_ATTESTATION",
            json!({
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
                "recovery_batch_digest": hex64('a'),
                "participant_manifest_content_digest": hex64('b'),
                "snapshot_ref": "snap:C",
                "snapshot_digest": hex64('c'),
                "request_high_water": "4",
                "admission_high_water": "4",
                "member_set_root": hex64('d'),
                "scope_binding_digest": hex64('e'),
                "anti_rollback_anchor_ref": "anchor:1",
                "final_currentness_cas_ref": "cas:1",
                "envelope": recovery_envelope(),
                "scope_generation": "1",
                "request_member_set_root": hex64('1'),
                "admission_member_set_root": hex64('2'),
                "participant_manifest_record_digest": hex64('3')
            }),
        ),
        (
            "I_JF10_TERMINAL_DECISION_OBSERVED",
            json!({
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
                "payload_digest": hex64('a'),
                "integrity_proof_ref": "proof-1",
                "channel_binding_proof_ref": "cb-1",
                "sender_authority_ref": "auth-I",
                "publication_operation_id": "pub-1",
                "request_digest": hex64('b'),
                "owner_boundary": "boundary-1",
                "participant_intent_ref": "intent-1",
                "policy_domain_ref": "policy-1",
                "participant_digest": hex64('c'),
                "storage_authority_db_ref": "db-1",
                "i_authorization_terminal_ref": "term-1",
                "i_commit_authorization_receipt_ref": "rcpt-1",
                "i_receipt_consumption_proof_ref": "cons-1",
                "i_sequencer_ref": "seq-1",
                "i_sequencer_epoch": "1",
                "i_sequencer_position": "10",
                "i_decision_id": "dec-1",
                "i_decision_digest": hex64('d'),
                "i_terminal_outcome": "COMMIT_WON",
                "i_revocation_request_state": "NONE_AT_TERMINALIZATION",
                "observed_coc_prepare_intent_position": "pos-1",
                "observed_coc_prepared_position": "pos-2",
                "i_owner_signature_ref": "sig-I",
                "coc_observation_commit_proof_ref": "coc-proof-1",
                "prepared_participant_ref": "part-1",
                "prepared_transaction_gid": "GID_1"
            }),
        ),
        (
            "STORAGE_JF10_PARTICIPANT_RESOLVED",
            json!({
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
                "payload_digest": hex64('a'),
                "integrity_proof_ref": "proof-1",
                "channel_binding_proof_ref": "cb-1",
                "sender_authority_ref": "auth-S",
                "publication_operation_id": "pub-1",
                "request_digest": hex64('b'),
                "owner_boundary": "boundary-1",
                "participant_intent_ref": "intent-1",
                "policy_domain_ref": "policy-1",
                "participant_digest": hex64('c'),
                "storage_authority_db_ref": "db-1",
                "storage_resolution_outcome": "COMMITTED",
                "storage_resolution_transaction_ref": "res-tx-1",
                "storage_resolution_position": "pos-3",
                "storage_resolution_digest": hex64('d'),
                "storage_owner_outcome_ref": "out-1",
                "storage_owner_signature_ref": "sig-S",
                "storage_visibility_state": "VISIBLE",
                "storage_lock_release_state": "RELEASED_AFTER_TERMINAL",
                "storage_same_xid_proof_ref": "xid-proof-1",
                "storage_publication_receipt_ref": "pub-rcpt-1",
                "visibility_pointer_transaction_ref": "vis-tx-1",
                "coc_observation_position": "pos-4",
                "coc_observation_epoch": "1",
                "coc_observation_entry_digest": hex64('e'),
                "coc_commit_proof_ref": "coc-proof-2",
                "prepared_participant_ref": "part-1",
                "prepared_transaction_gid": "GID_1",
                "engine_native_transaction_xid_ref": "12345",
                "postgres_system_identifier": "1234567890",
                "target_database_oid": "16384",
                "prepare_timeline": 1,
                "prepare_lsn": "0/16B3748",
                "storage_signer_key_version": "1"
            }),
        ),
        ("RECOVERY_JOIN_PROOF", recovery_join),
        (
            "Storage.PreparedParticipantReceipt",
            json!({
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
                    "payload_digest": hex64('a'),
                    "signature": "AbCd_123-"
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
                    "request_digest": hex64('a'),
                    "participant_tuple_digest": hex64('b'),
                    "owner_boundary_ref": "boundary",
                    "causal_order_domain_ref": "causal-domain",
                    "policy_domain_ref": "policy-domain",
                    "coc_prepare_intent_position": "position",
                    "coc_prepare_intent_digest": hex64('c'),
                    "prepare_attempt_ref": "attempt",
                    "prepare_attempt_generation": 1,
                    "participant_ledger_ref": "ledger",
                    "participant_ledger_version": 1,
                    "prepared_state": "PREPARED",
                    "prepared_observation_source": "AUTHORITATIVE_WRITABLE_PRIMARY_READBACK",
                    "prepared_observed_at": "2026-11-21T12:00:00Z"
                }
            }),
        ),
        (
            "Storage.StorageResolutionProof",
            json!({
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
                    "payload_digest": hex64('a'),
                    "signature": "AbCd_123-"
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
                    "request_digest": hex64('a'),
                    "participant_tuple_digest": hex64('b'),
                    "owner_boundary_ref": "boundary",
                    "causal_order_domain_ref": "causal-domain",
                    "policy_domain_ref": "policy-domain",
                    "coc_prepare_intent_position": "position",
                    "coc_prepare_intent_digest": hex64('c'),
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
                    "commit_authorization_receipt_digest": hex64('1'),
                    "i_receipt_consumption_ref": "i-cons",
                    "i_receipt_consumption_digest": hex64('2'),
                    "i_terminal_proof_ref": "i-proof",
                    "i_terminal_proof_digest": hex64('3'),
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
                    "publication_receipt_digest": hex64('4'),
                    "atomic_publication_transaction_ref": "atomic-tx",
                    "recovery_observations": []
                }
            }),
        ),
    ]
}

#[test]
fn phase1_nfc_shared_vectors_match_python_byte_for_byte() {
    let vec_path = repo_root().join(
        "08-bmcp-protocol/tests/conformance/unified_1_2_17/fixtures/phase1_nfc_digest_vectors.json",
    );
    let doc: Value = serde_json::from_str(&fs::read_to_string(&vec_path).expect("read vectors"))
        .expect("parse vectors");

    for entry in doc["vectors"].as_array().expect("vectors array") {
        let id = entry["id"].as_str().unwrap();
        let mode = match entry["mode"].as_str().unwrap() {
            "strict_verify" => Phase1Mode::StrictVerify,
            "canonicalize" => Phase1Mode::Canonicalize,
            other => panic!("unexpected mode {other}"),
        };
        let payload = &entry["payload"];
        let expected_canon = entry["expected_canonical_json"].as_str().unwrap();
        let actual_canon =
            String::from_utf8(canonicalize_phase1_json(payload, mode).expect(id)).unwrap();
        assert_eq!(actual_canon, expected_canon, "canonical JSON mismatch for {id}");

        let expected_digests = entry["expected_digests"].as_object().unwrap();
        let d_ts = TargetSetDigest::compute(payload, mode).expect(id);
        let d_lm = LineageManifestDigest::compute(payload, mode).expect(id);
        let d_mr = ManagedRegionHash::compute(payload, mode).expect(id);
        let d_fr = FinalRequestHash::compute(payload, mode).expect(id);

        assert_eq!(d_ts.as_hex(), expected_digests["target_set_digest"].as_str().unwrap(), "{id}");
        assert_eq!(
            d_lm.as_hex(),
            expected_digests["lineage_manifest_digest"].as_str().unwrap(),
            "{id}"
        );
        assert_eq!(
            d_mr.as_hex(),
            expected_digests["managed_region_hash"].as_str().unwrap(),
            "{id}"
        );
        assert_eq!(
            d_fr.as_hex(),
            expected_digests["final_request_hash"].as_str().unwrap(),
            "{id}"
        );

        let distinct: BTreeSet<&str> = [
            d_ts.as_hex(),
            d_lm.as_hex(),
            d_mr.as_hex(),
            d_fr.as_hex(),
        ]
        .into_iter()
        .collect();
        assert_eq!(distinct.len(), 4, "4 domains must stay strictly separated for {id}");
    }

    for entry in doc["rejected_vectors"].as_array().expect("rejected_vectors") {
        let id = entry["id"].as_str().unwrap();
        let mode = match entry["mode"].as_str().unwrap() {
            "strict_verify" => Phase1Mode::StrictVerify,
            "canonicalize" => Phase1Mode::Canonicalize,
            other => panic!("unexpected mode {other}"),
        };
        let err = canonicalize_phase1_json(&entry["payload"], mode)
            .expect_err(&format!("expected rejection for {id}"));
        match (entry["expected_error_code"].as_str().unwrap(), err) {
            ("non_nfc_string", Phase1CanonicalError::NonNfcString { .. }) => {}
            ("control_character", Phase1CanonicalError::ControlCharacter { .. }) => {}
            ("floating_point_not_allowed", Phase1CanonicalError::FloatingPointNotAllowed { .. }) => {}
            ("nfc_key_collision", Phase1CanonicalError::NfcKeyCollision { .. }) => {}
            (expected, actual) => panic!("{id}: expected {expected}, got {actual:?}"),
        }
    }
}

#[test]
fn phase1_nfc_forbids_nfkc_and_handles_composition_exclusions() {
    // Fullwidth A, ligature fi, fullwidth solidus are NFC already and must NOT fold.
    assert!(is_nfc("\u{FF21}"));
    assert!(is_nfc("\u{FB01}"));
    assert!(is_nfc("\u{FF0F}"));
    assert_eq!(normalize_nfc("\u{FF21}"), "\u{FF21}");
    assert_eq!(normalize_nfc("\u{FB01}"), "\u{FB01}");
    assert_eq!(normalize_nfc("\u{FF0F}"), "\u{FF0F}");

    assert_ne!(
        compute_domain_digest(DigestDomain::TargetSetDigest, &json!({"v": "\u{FF21}"}), Phase1Mode::StrictVerify).unwrap(),
        compute_domain_digest(DigestDomain::TargetSetDigest, &json!({"v": "A"}), Phase1Mode::StrictVerify).unwrap(),
    );
    assert_ne!(
        compute_domain_digest(DigestDomain::TargetSetDigest, &json!({"v": "\u{FB01}"}), Phase1Mode::StrictVerify).unwrap(),
        compute_domain_digest(DigestDomain::TargetSetDigest, &json!({"v": "fi"}), Phase1Mode::StrictVerify).unwrap(),
    );
    assert_ne!(
        compute_domain_digest(DigestDomain::TargetSetDigest, &json!({"v": "\u{FF0F}"}), Phase1Mode::StrictVerify).unwrap(),
        compute_domain_digest(DigestDomain::TargetSetDigest, &json!({"v": "/"}), Phase1Mode::StrictVerify).unwrap(),
    );

    // Composition exclusion check: U+0958 (DEVANAGARI LETTER QA) decomposes canonically to U+0915 + U+093C
    // and must NOT recompose back to U+0958 under NFC.
    assert_eq!(normalize_nfc("\u{0958}"), "\u{0915}\u{093C}");
    assert!(!is_nfc("\u{0958}"));
    assert!(is_nfc("\u{0915}\u{093C}"));
}

#[test]
fn unified_1_2_17_semantic_validator_covers_all_11_valid_fixtures_and_negatives() {
    let valid_dir = repo_root().join("08-bmcp-protocol/tests/conformance/unified_1_2_17/fixtures/valid");
    let mut covered = BTreeSet::new();

    for entry in fs::read_dir(&valid_dir).expect("read valid dir") {
        let path = entry.unwrap().path();
        if path.extension().and_then(|s| s.to_str()) != Some("json") {
            continue;
        }
        let raw = fs::read(&path).unwrap();
        let msg = parse_dispatch_semantic(&raw)
            .unwrap_or_else(|e| panic!("{}: unexpected error: {e}", path.display()));
        assert_eq!(msg.report.family, MessageFamily::Unified1217);
        assert!(msg.report.local_semantics_valid);
        assert_eq!(
            msg.report.external_authority_status,
            ExternalAuthorityStatus::Unknown
        );
        covered.insert(msg.report.message_type);
    }

    let expected: BTreeSet<&str> = UNIFIED_1_2_17_MESSAGE_TYPES.iter().copied().collect();
    assert_eq!(covered, expected, "must cover all 11 unified 1.2.17 message types");

    // Negative 1: COC_RECOVERY_CUTOFF_BATCH manifest_member_count mismatch
    let mut batch: Value = serde_json::from_str(
        &fs::read_to_string(valid_dir.join("coc_recovery_cutoff_batch.json")).unwrap(),
    )
    .unwrap();
    batch["manifest_member_count"] = json!(1);
    assert!(matches!(
        validate_unified_1_2_17_semantics(&batch),
        Err(SemanticValidationError::SemanticInvariantViolation {
            invariant: "manifest_member_count_sum",
            ..
        })
    ));

    // Negative 2: OWNER_LOCAL_GATE_RELEASE NFD string injection
    let mut release: Value = serde_json::from_str(
        &fs::read_to_string(valid_dir.join("owner_local_gate_release_i.json")).unwrap(),
    )
    .unwrap();
    release["audience"] = json!("cafe\u{0301}");
    assert!(matches!(
        validate_unified_1_2_17_semantics(&release),
        Err(SemanticValidationError::Phase1Nfc(
            Phase1CanonicalError::NonNfcString { .. }
        ))
    ));

    // Negative 3: C_PROVIDER_OUTCOME_RECORDED owner_local_sequence > owner_high_water
    let mut c_out: Value = serde_json::from_str(
        &fs::read_to_string(valid_dir.join("c_provider_outcome_recorded.json")).unwrap(),
    )
    .unwrap();
    c_out["owner_local_sequence"] = json!("99");
    c_out["owner_high_water"] = json!("31");
    assert!(matches!(
        validate_unified_1_2_17_semantics(&c_out),
        Err(SemanticValidationError::SemanticInvariantViolation {
            invariant: "owner_local_sequence_le_high_water",
            ..
        })
    ));
}

#[test]
fn legacy_semantic_validators_cover_all_11_legacy_types_and_domain_separation() {
    let mut covered = BTreeSet::new();
    for (mt, value) in valid_legacy_messages() {
        let raw = serde_json::to_vec(&value).unwrap();
        let dispatched = parse_dispatch_semantic(&raw)
            .unwrap_or_else(|e| panic!("legacy {mt} should pass semantic dispatch: {e}"));
        assert_eq!(dispatched.report.message_type, mt);
        assert!(dispatched.report.local_semantics_valid);
        assert_eq!(
            dispatched.report.external_authority_status,
            ExternalAuthorityStatus::Unknown
        );
        covered.insert(mt);
    }

    let expected: BTreeSet<&str> = LEGACY_DISPATCH_MESSAGE_TYPES.iter().copied().collect();
    assert_eq!(covered, expected, "must cover all 11 legacy message types");

    // Negative: RECOVERY_JOIN_PROOF conflating target_set_digest and lineage_manifest_digest
    let mut join = valid_legacy_messages()
        .into_iter()
        .find(|(mt, _)| *mt == "RECOVERY_JOIN_PROOF")
        .unwrap()
        .1;
    let same = hex64('f');
    join["participant_to_owner_evidence"] = json!([{
        "target_set_digest": same,
        "lineage_manifest_digest": same
    }]);
    assert!(matches!(
        validate_legacy_message_semantics(&join),
        Err(SemanticValidationError::SemanticInvariantViolation {
            invariant: "target_set_and_lineage_manifest_digest_non_interchangeable",
            ..
        })
    ));

    // Negative: Storage.StorageResolutionProof COMMITTED with NOT_VISIBLE
    let mut proof = valid_legacy_messages()
        .into_iter()
        .find(|(mt, _)| *mt == "Storage.StorageResolutionProof")
        .unwrap()
        .1;
    proof["payload"]["storage_private_visibility_state"] = json!("NOT_VISIBLE");
    assert!(matches!(
        validate_any_bmcp_message_semantics(&proof),
        Err(SemanticValidationError::SemanticInvariantViolation {
            invariant: "committed_state_binding",
            ..
        })
    ));
}
