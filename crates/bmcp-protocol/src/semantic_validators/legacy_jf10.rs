//! Legacy Applied ACK 1.1.1 (all 5 JF-10 message types), Storage Proof 1.0.0
//! (2 types), and `APPLIED_DELIVERY_EVIDENCE_RECORDED` semantic validators.

use super::{
    is_digit_string, is_gid, is_lsn, is_opaque_ref, req_const, req_enum, req_hex64, req_opaque_ref,
    req_str, req_u64_range, require_keys, ExternalAuthorityStatus, MessageFamily,
    SemanticValidationError, SemanticValidationReport,
};
use serde_json::{Map, Value};
use std::collections::BTreeSet;

fn bad_field(mt: &'static str, field: impl Into<String>, reason: &str) -> SemanticValidationError {
    SemanticValidationError::InvalidField {
        message_type: mt,
        field: field.into(),
        reason: reason.to_owned(),
    }
}

fn inv_err(mt: &'static str, invariant: &'static str, detail: &str) -> SemanticValidationError {
    SemanticValidationError::SemanticInvariantViolation {
        message_type: mt,
        invariant,
        detail: detail.to_owned(),
    }
}

fn forbid_keys(
    mt: &'static str,
    obj: &Map<String, Value>,
    prefix: &str,
    keys: &[&str],
) -> Result<(), SemanticValidationError> {
    for &k in keys {
        if obj.contains_key(k) {
            return Err(SemanticValidationError::ForbiddenField {
                message_type: mt,
                field: if prefix.is_empty() {
                    k.to_owned()
                } else {
                    format!("{prefix}.{k}")
                },
            });
        }
    }
    Ok(())
}

const APPLIED_ACK_COMMON_REQUIRED: &[&str] = &[
    "schema_id",
    "schema_version",
    "message_type",
    "message_id",
    "message_nonce",
    "audience",
    "runtime_session_ref",
    "causal_order_profile_ref",
    "causal_order_coordinator_ref",
    "causal_order_domain_ref",
    "causal_order_transaction_ref",
    "canonicalization_profile_id",
    "digest_algorithm",
    "payload_digest",
    "integrity_proof_ref",
    "channel_binding_proof_ref",
    "sender_authority_ref",
    "publication_operation_id",
    "request_digest",
    "owner_boundary",
    "participant_intent_ref",
    "policy_domain_ref",
    "participant_digest",
    "storage_authority_db_ref",
    "prepared_participant_ref",
    "prepared_transaction_gid",
];

const APPLIED_ACK_COMMON_OPAQUE_REFS: &[&str] = &[
    "message_id",
    "message_nonce",
    "audience",
    "runtime_session_ref",
    "causal_order_coordinator_ref",
    "causal_order_domain_ref",
    "causal_order_transaction_ref",
    "canonicalization_profile_id",
    "integrity_proof_ref",
    "channel_binding_proof_ref",
    "sender_authority_ref",
    "publication_operation_id",
    "owner_boundary",
    "participant_intent_ref",
    "policy_domain_ref",
    "storage_authority_db_ref",
    "prepared_participant_ref",
];

fn validate_applied_ack_common_111(
    mt: &'static str,
    obj: &Map<String, Value>,
) -> Result<(), SemanticValidationError> {
    require_keys(mt, obj, APPLIED_ACK_COMMON_REQUIRED)?;
    req_const(mt, obj, "schema_id", "bmcp.applied-ack")?;
    req_const(mt, obj, "schema_version", "1.1.1")?;
    req_const(mt, obj, "message_type", mt)?;
    req_const(
        mt,
        obj,
        "causal_order_profile_ref",
        "CausalOrderProfile/1.0",
    )?;
    req_const(mt, obj, "digest_algorithm", "SHA-256")?;
    for f in APPLIED_ACK_COMMON_OPAQUE_REFS {
        let _ = req_opaque_ref(mt, obj, f)?;
    }
    for f in ["payload_digest", "request_digest", "participant_digest"] {
        req_hex64(mt, obj, f)?;
    }
    if !is_gid(req_str(mt, obj, "prepared_transaction_gid")?) {
        return Err(bad_field(
            mt,
            "prepared_transaction_gid",
            "invalid prepared_transaction_gid",
        ));
    }
    Ok(())
}

fn validate_applied_ack_pg_evidence_111(
    mt: &'static str,
    obj: &Map<String, Value>,
) -> Result<(), SemanticValidationError> {
    require_keys(
        mt,
        obj,
        &[
            "engine_native_transaction_xid_ref",
            "postgres_system_identifier",
            "target_database_oid",
            "prepare_timeline",
            "prepare_lsn",
            "storage_signer_key_version",
        ],
    )?;
    let _ = req_opaque_ref(mt, obj, "engine_native_transaction_xid_ref")?;
    let _ = req_opaque_ref(mt, obj, "storage_signer_key_version")?;
    if !is_digit_string(req_str(mt, obj, "postgres_system_identifier")?, 20) {
        return Err(bad_field(
            mt,
            "postgres_system_identifier",
            "expected 1..=20 ASCII digits",
        ));
    }
    if !is_digit_string(req_str(mt, obj, "target_database_oid")?, 10) {
        return Err(bad_field(
            mt,
            "target_database_oid",
            "expected 1..=10 ASCII digits",
        ));
    }
    let _ = req_u64_range(mt, obj, "prepare_timeline", 1, u64::MAX)?;
    if !is_lsn(req_str(mt, obj, "prepare_lsn")?) {
        return Err(bad_field(mt, "prepare_lsn", "invalid PostgreSQL LSN"));
    }
    Ok(())
}

fn ok_report(
    message_type: &'static str,
    family: MessageFamily,
    checked_invariants: Vec<&'static str>,
) -> SemanticValidationReport {
    SemanticValidationReport {
        message_type,
        family,
        local_semantics_valid: true,
        external_authority_status: ExternalAuthorityStatus::Unknown,
        checked_invariants,
    }
}

pub(crate) fn validate_applied_delivery_evidence_100(
    value: &Value,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    crate::validate::from_strict_value(value).map_err(SemanticValidationError::Evidence)?;
    Ok(ok_report(
        "APPLIED_DELIVERY_EVIDENCE_RECORDED",
        MessageFamily::AppliedDeliveryEvidence100,
        vec!["applied_delivery_evidence_p0", "phase1_nfc_strict"],
    ))
}

pub(crate) fn validate_jf10_prepare_intent_registered_111(
    obj: &Map<String, Value>,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    const MT: &str = "JF10_PREPARE_INTENT_REGISTERED";
    validate_applied_ack_common_111(MT, obj)?;
    require_keys(
        MT,
        obj,
        &[
            "prepare_intent_state",
            "prepare_intent_coc_position",
            "prepare_intent_coc_epoch",
            "prepare_intent_entry_digest",
            "applicable_d_fence_request_refs",
            "registration_commit_proof_ref",
        ],
    )?;
    req_const(MT, obj, "prepare_intent_state", "REGISTERED")?;
    for f in [
        "prepare_intent_coc_position",
        "prepare_intent_coc_epoch",
        "registration_commit_proof_ref",
    ] {
        let _ = req_opaque_ref(MT, obj, f)?;
    }
    req_hex64(MT, obj, "prepare_intent_entry_digest")?;
    let fences = obj
        .get("applicable_d_fence_request_refs")
        .and_then(Value::as_array)
        .ok_or_else(|| bad_field(MT, "applicable_d_fence_request_refs", "expected array"))?;
    let mut seen = BTreeSet::new();
    for (idx, item) in fences.iter().enumerate() {
        let s = item.as_str().filter(|v| is_opaque_ref(v)).ok_or_else(|| {
            bad_field(
                MT,
                format!("applicable_d_fence_request_refs[{idx}]"),
                "expected opaqueRef string",
            )
        })?;
        if !seen.insert(s) {
            return Err(bad_field(
                MT,
                "applicable_d_fence_request_refs",
                "duplicate fence ref",
            ));
        }
    }
    if fences.is_empty() || obj.contains_key("d_fence_completeness_attestation_ref") {
        let _ = req_opaque_ref(MT, obj, "d_fence_completeness_attestation_ref")?;
    }
    Ok(ok_report(
        MT,
        MessageFamily::AppliedAck111,
        vec![
            "applied_ack_1_1_1_schema",
            "phase1_nfc_strict",
            "jf10_prepare_intent_1_1_1_fence_completeness",
        ],
    ))
}

pub(crate) fn validate_jf10_prepared_participant_registered_111(
    obj: &Map<String, Value>,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    const MT: &str = "JF10_PREPARED_PARTICIPANT_REGISTERED";
    validate_applied_ack_common_111(MT, obj)?;
    validate_applied_ack_pg_evidence_111(MT, obj)?;
    require_keys(
        MT,
        obj,
        &[
            "prepared_participant_receipt_ref",
            "prepared_participant_receipt_digest",
            "storage_prepare_state",
            "prepared_coc_position",
            "prepared_coc_epoch",
            "prepared_entry_digest",
            "prepare_intent_coc_position",
            "prepare_intent_entry_digest",
            "storage_private_visibility_state",
            "storage_lock_retention_state",
            "registration_commit_proof_ref",
        ],
    )?;
    req_const(MT, obj, "storage_prepare_state", "PREPARED_DURABLE")?;
    req_const(MT, obj, "storage_private_visibility_state", "NOT_VISIBLE")?;
    req_const(MT, obj, "storage_lock_retention_state", "RETAINED")?;
    for f in [
        "prepared_participant_receipt_ref",
        "prepared_coc_position",
        "prepared_coc_epoch",
        "prepare_intent_coc_position",
        "registration_commit_proof_ref",
    ] {
        let _ = req_opaque_ref(MT, obj, f)?;
    }
    for f in [
        "prepared_participant_receipt_digest",
        "prepared_entry_digest",
        "prepare_intent_entry_digest",
    ] {
        req_hex64(MT, obj, f)?;
    }
    Ok(ok_report(
        MT,
        MessageFamily::AppliedAck111,
        vec![
            "applied_ack_1_1_1_schema",
            "phase1_nfc_strict",
            "jf10_prepared_participant_1_1_1_binding",
        ],
    ))
}

pub(crate) fn validate_jf10_bridge_reconciliation_recorded_111(
    obj: &Map<String, Value>,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    const MT: &str = "JF10_BRIDGE_RECONCILIATION_RECORDED";
    validate_applied_ack_common_111(MT, obj)?;
    require_keys(
        MT,
        obj,
        &[
            "reconciliation_id",
            "reconciliation_digest",
            "reconciliation_state",
            "reconciled_coc_prefix_position",
            "reconciled_coc_prefix_digest",
            "i_authoritative_lookup_ref",
            "i_lookup_state",
            "storage_authoritative_lookup_ref",
            "storage_lookup_state",
            "d_barrier_lookup_ref",
            "d_barrier_state",
            "reconciliation_observation_ref",
            "coc_commit_proof_ref",
        ],
    )?;
    for f in [
        "reconciliation_id",
        "reconciled_coc_prefix_position",
        "i_authoritative_lookup_ref",
        "storage_authoritative_lookup_ref",
        "d_barrier_lookup_ref",
        "reconciliation_observation_ref",
        "coc_commit_proof_ref",
    ] {
        let _ = req_opaque_ref(MT, obj, f)?;
    }
    for f in ["reconciliation_digest", "reconciled_coc_prefix_digest"] {
        req_hex64(MT, obj, f)?;
    }
    let _ = req_enum(
        MT,
        obj,
        "reconciliation_state",
        &["RECONCILED_TERMINAL", "PENDING", "UNKNOWN"],
    )?;
    let _ = req_enum(
        MT,
        obj,
        "i_lookup_state",
        &[
            "COMMIT_WON",
            "REVOCATION_WON",
            "INDETERMINATE_ABORTED",
            "PENDING",
            "UNKNOWN",
        ],
    )?;
    let storage_state = req_enum(
        MT,
        obj,
        "storage_lookup_state",
        &["PREPARED", "COMMITTED", "ROLLED_BACK", "UNKNOWN"],
    )?;
    let _ = req_enum(
        MT,
        obj,
        "d_barrier_state",
        &["OPEN", "SATISFIED", "UNKNOWN"],
    )?;
    if matches!(storage_state, "PREPARED" | "COMMITTED" | "ROLLED_BACK") {
        validate_applied_ack_pg_evidence_111(MT, obj)?;
    }
    Ok(ok_report(
        MT,
        MessageFamily::AppliedAck111,
        vec![
            "applied_ack_1_1_1_schema",
            "phase1_nfc_strict",
            "jf10_bridge_reconciliation_1_1_1_binding",
        ],
    ))
}

pub(crate) fn validate_i_jf10_terminal_decision_observed_111(
    obj: &Map<String, Value>,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    const MT: &str = "I_JF10_TERMINAL_DECISION_OBSERVED";
    validate_applied_ack_common_111(MT, obj)?;
    require_keys(
        MT,
        obj,
        &[
            "i_authorization_terminal_ref",
            "i_commit_authorization_receipt_ref",
            "i_receipt_consumption_proof_ref",
            "i_sequencer_ref",
            "i_sequencer_epoch",
            "i_sequencer_position",
            "i_decision_id",
            "i_decision_digest",
            "i_terminal_outcome",
            "i_revocation_request_state",
            "observed_coc_prepare_intent_position",
            "observed_coc_prepared_position",
            "i_owner_signature_ref",
            "coc_observation_commit_proof_ref",
        ],
    )?;
    for f in [
        "i_authorization_terminal_ref",
        "i_commit_authorization_receipt_ref",
        "i_receipt_consumption_proof_ref",
        "i_sequencer_ref",
        "i_sequencer_epoch",
        "i_sequencer_position",
        "i_decision_id",
        "observed_coc_prepare_intent_position",
        "observed_coc_prepared_position",
        "i_owner_signature_ref",
        "coc_observation_commit_proof_ref",
    ] {
        let _ = req_opaque_ref(MT, obj, f)?;
    }
    req_hex64(MT, obj, "i_decision_digest")?;
    let _ = req_enum(
        MT,
        obj,
        "i_terminal_outcome",
        &["COMMIT_WON", "REVOCATION_WON", "INDETERMINATE_ABORTED"],
    )?;
    let rev_state = req_enum(
        MT,
        obj,
        "i_revocation_request_state",
        &["PRESENT", "NONE_AT_TERMINALIZATION"],
    )?;
    if rev_state == "PRESENT" {
        let _ = req_opaque_ref(MT, obj, "i_revocation_request_ref")?;
        let _ = req_opaque_ref(MT, obj, "i_revocation_cutoff_proof_ref")?;
    } else {
        forbid_keys(
            MT,
            obj,
            "",
            &["i_revocation_request_ref", "i_revocation_cutoff_proof_ref"],
        )?;
    }
    Ok(ok_report(
        MT,
        MessageFamily::AppliedAck111,
        vec![
            "applied_ack_1_1_1_schema",
            "phase1_nfc_strict",
            "revocation_request_state_conditional",
        ],
    ))
}

pub(crate) fn validate_storage_jf10_participant_resolved_111(
    obj: &Map<String, Value>,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    const MT: &str = "STORAGE_JF10_PARTICIPANT_RESOLVED";
    validate_applied_ack_common_111(MT, obj)?;
    validate_applied_ack_pg_evidence_111(MT, obj)?;
    require_keys(
        MT,
        obj,
        &[
            "storage_resolution_outcome",
            "storage_resolution_transaction_ref",
            "storage_resolution_position",
            "storage_resolution_digest",
            "storage_owner_outcome_ref",
            "storage_owner_signature_ref",
            "storage_visibility_state",
            "storage_lock_release_state",
            "storage_same_xid_proof_ref",
            "coc_observation_position",
            "coc_observation_epoch",
            "coc_observation_entry_digest",
            "coc_commit_proof_ref",
        ],
    )?;
    req_const(
        MT,
        obj,
        "storage_lock_release_state",
        "RELEASED_AFTER_TERMINAL",
    )?;
    for f in [
        "storage_resolution_transaction_ref",
        "storage_resolution_position",
        "storage_owner_outcome_ref",
        "storage_owner_signature_ref",
        "storage_same_xid_proof_ref",
        "coc_observation_position",
        "coc_observation_epoch",
        "coc_commit_proof_ref",
    ] {
        let _ = req_opaque_ref(MT, obj, f)?;
    }
    for f in ["storage_resolution_digest", "coc_observation_entry_digest"] {
        req_hex64(MT, obj, f)?;
    }
    let outcome = req_enum(
        MT,
        obj,
        "storage_resolution_outcome",
        &["COMMITTED", "ROLLED_BACK"],
    )?;
    let visibility = req_enum(
        MT,
        obj,
        "storage_visibility_state",
        &["VISIBLE", "NOT_VISIBLE"],
    )?;
    if outcome == "COMMITTED" {
        if visibility != "VISIBLE" {
            return Err(inv_err(
                MT,
                "committed_visibility_must_be_visible",
                "COMMITTED requires storage_visibility_state == VISIBLE",
            ));
        }
        let _ = req_opaque_ref(MT, obj, "storage_publication_receipt_ref")?;
        let _ = req_opaque_ref(MT, obj, "visibility_pointer_transaction_ref")?;
        forbid_keys(MT, obj, "", &["storage_nonpublication_proof_ref"])?;
    } else {
        if visibility != "NOT_VISIBLE" {
            return Err(inv_err(
                MT,
                "rolled_back_visibility_must_be_not_visible",
                "ROLLED_BACK requires storage_visibility_state == NOT_VISIBLE",
            ));
        }
        let _ = req_opaque_ref(MT, obj, "storage_nonpublication_proof_ref")?;
        forbid_keys(
            MT,
            obj,
            "",
            &[
                "storage_publication_receipt_ref",
                "visibility_pointer_transaction_ref",
            ],
        )?;
    }
    Ok(ok_report(
        MT,
        MessageFamily::AppliedAck111,
        vec![
            "applied_ack_1_1_1_schema",
            "phase1_nfc_strict",
            "storage_resolution_outcome_and_visibility_binding",
        ],
    ))
}
