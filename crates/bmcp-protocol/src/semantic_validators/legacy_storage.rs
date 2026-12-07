//! Legacy Applied ACK 1.1.1 (all 5 JF-10 message types), Storage Proof 1.0.0
//! (2 types), and `APPLIED_DELIVERY_EVIDENCE_RECORDED` semantic validators.

use super::{
    is_digit_string, is_gid, is_lsn, reject_unknown, req_const, req_enum, req_hex64,
    req_opaque_ref, req_str, req_u64_range, require_keys, ExternalAuthorityStatus, MessageFamily,
    SemanticValidationError, SemanticValidationReport,
};
use serde_json::{Map, Value};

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

pub(crate) fn validate_storage_prepared_participant_receipt_100(
    value: &Value,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    crate::validate::validate_storage_receipt_value(value)
        .map_err(SemanticValidationError::Evidence)?;
    Ok(ok_report(
        "Storage.PreparedParticipantReceipt",
        MessageFamily::StorageProof100,
        vec![
            "storage_prepared_participant_receipt_1_0_0",
            "phase1_nfc_strict",
        ],
    ))
}

pub(crate) fn validate_storage_resolution_proof_100(
    obj: &Map<String, Value>,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    const MT: &str = "Storage.StorageResolutionProof";
    const ROOT_FIELDS: &[&str] = &[
        "schema_id",
        "schema_version",
        "message_type",
        "message_id",
        "message_nonce",
        "signature_envelope",
        "payload",
    ];
    const ENVELOPE_FIELDS: &[&str] = &[
        "payload_type",
        "schema_version",
        "issuer_principal_ref",
        "subject_ref",
        "owner_authority_ref",
        "audience_ref",
        "target_environment_ref",
        "purpose",
        "key_id",
        "key_version",
        "algorithm_profile_ref",
        "canonicalization_profile_ref",
        "digest_profile_ref",
        "issued_at",
        "trust_status_evidence_ref",
        "payload_digest",
        "signature",
    ];
    const COMMON_PAYLOAD: &[&str] = &[
        "prepared_participant_ref",
        "prepared_transaction_gid",
        "postgresql_native_xid",
        "canonical_authority_db_ref",
        "database_incarnation_ref",
        "postgresql_system_identifier",
        "postgresql_database_oid",
        "original_prepare_timeline",
        "original_prepare_lsn",
        "publication_operation_id",
        "request_digest",
        "participant_tuple_digest",
        "owner_boundary_ref",
        "causal_order_domain_ref",
        "policy_domain_ref",
        "coc_prepare_intent_position",
        "coc_prepare_intent_digest",
        "prepare_attempt_ref",
        "prepare_attempt_generation",
        "participant_ledger_ref",
        "participant_ledger_version",
    ];
    const RESOLUTION_REQUIRED: &[&str] = &[
        "storage_resolution_outcome",
        "participant_outcome_ledger_ref",
        "participant_outcome_ledger_version",
        "authoritative_source_role",
        "storage_same_gid_resolution_ref",
        "storage_private_visibility_state",
        "storage_lock_retention_state",
        "recovery_observations",
        "i_terminal_outcome",
    ];
    const ALL_PAYLOAD_FIELDS: &[&str] = &[
        "prepared_participant_ref",
        "prepared_transaction_gid",
        "postgresql_native_xid",
        "canonical_authority_db_ref",
        "database_incarnation_ref",
        "postgresql_system_identifier",
        "postgresql_database_oid",
        "original_prepare_timeline",
        "original_prepare_lsn",
        "publication_operation_id",
        "request_digest",
        "participant_tuple_digest",
        "owner_boundary_ref",
        "causal_order_domain_ref",
        "policy_domain_ref",
        "coc_prepare_intent_position",
        "coc_prepare_intent_digest",
        "prepare_attempt_ref",
        "prepare_attempt_generation",
        "participant_ledger_ref",
        "participant_ledger_version",
        "storage_resolution_outcome",
        "participant_outcome_ledger_ref",
        "participant_outcome_ledger_version",
        "authoritative_source_role",
        "owner_final_gate_participant_ref",
        "commit_authorization_receipt_ref",
        "commit_authorization_receipt_digest",
        "i_receipt_consumption_ref",
        "i_receipt_consumption_digest",
        "i_terminal_proof_ref",
        "i_terminal_proof_digest",
        "i_sequencer_ref",
        "i_sequencer_epoch",
        "i_sequencer_position",
        "i_permission_epoch",
        "i_terminal_outcome",
        "storage_same_gid_resolution_ref",
        "storage_private_visibility_state",
        "storage_lock_retention_state",
        "visibility_pointer_transaction_ref",
        "publication_receipt_ref",
        "publication_receipt_digest",
        "atomic_publication_transaction_ref",
        "nonpublication_proof_ref",
        "unknown_reason_class",
        "recovery_observations",
    ];
    const SOURCE_ROLES: &[&str] = &[
        "CANONICAL_WRITABLE_PRIMARY",
        "RECOVERY_AUTHORITY",
        "DURABLE_PARTICIPANT_LEDGER",
    ];

    reject_unknown(MT, obj, ROOT_FIELDS)?;
    require_keys(MT, obj, ROOT_FIELDS)?;
    req_const(
        MT,
        obj,
        "schema_id",
        "bmcp.storage-prepared-participant-proof",
    )?;
    req_const(MT, obj, "schema_version", "1.0.0")?;
    req_const(MT, obj, "message_type", MT)?;
    for f in ["message_id", "message_nonce"] {
        let _ = req_opaque_ref(MT, obj, f)?;
    }

    let env = obj["signature_envelope"]
        .as_object()
        .ok_or_else(|| bad_field(MT, "signature_envelope", "expected object"))?;
    reject_unknown(MT, env, ENVELOPE_FIELDS)?;
    require_keys(MT, env, ENVELOPE_FIELDS)?;
    req_const(MT, env, "schema_version", "1.0.0")?;
    req_const(MT, env, "payload_type", MT)?;
    for f in [
        "issuer_principal_ref",
        "subject_ref",
        "owner_authority_ref",
        "audience_ref",
        "target_environment_ref",
        "key_id",
        "key_version",
        "algorithm_profile_ref",
        "canonicalization_profile_ref",
        "digest_profile_ref",
        "trust_status_evidence_ref",
    ] {
        let _ = req_opaque_ref(MT, env, f)?;
    }
    if req_str(MT, env, "purpose")?.len() > 128 {
        return Err(bad_field(
            MT,
            "signature_envelope.purpose",
            "expected 1..=128 chars",
        ));
    }
    let _ = req_str(MT, env, "issued_at")?;
    req_hex64(MT, env, "payload_digest")?;
    let sig = req_str(MT, env, "signature")?;
    if sig.len() > 16384
        || !sig
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b == b'_' || b == b'-')
    {
        return Err(bad_field(
            MT,
            "signature_envelope.signature",
            "invalid base64url signature",
        ));
    }

    let payload = obj["payload"]
        .as_object()
        .ok_or_else(|| bad_field(MT, "payload", "expected object"))?;
    reject_unknown(MT, payload, ALL_PAYLOAD_FIELDS)?;
    require_keys(MT, payload, COMMON_PAYLOAD)?;
    require_keys(MT, payload, RESOLUTION_REQUIRED)?;

    for f in [
        "prepared_participant_ref",
        "canonical_authority_db_ref",
        "database_incarnation_ref",
        "publication_operation_id",
        "owner_boundary_ref",
        "causal_order_domain_ref",
        "policy_domain_ref",
        "coc_prepare_intent_position",
        "prepare_attempt_ref",
        "participant_ledger_ref",
        "participant_outcome_ledger_ref",
        "storage_same_gid_resolution_ref",
    ] {
        let _ = req_opaque_ref(MT, payload, f)?;
    }
    if !is_gid(req_str(MT, payload, "prepared_transaction_gid")?) {
        return Err(bad_field(
            MT,
            "payload.prepared_transaction_gid",
            "invalid GID",
        ));
    }
    let _ = req_u64_range(MT, payload, "postgresql_native_xid", 0, u32::MAX as u64)?;
    let _ = req_u64_range(MT, payload, "original_prepare_timeline", 1, u32::MAX as u64)?;
    for vf in [
        "prepare_attempt_generation",
        "participant_ledger_version",
        "participant_outcome_ledger_version",
    ] {
        let _ = req_u64_range(MT, payload, vf, 1, 9_007_199_254_740_991)?;
    }
    if !is_digit_string(req_str(MT, payload, "postgresql_system_identifier")?, 20) {
        return Err(bad_field(
            MT,
            "payload.postgresql_system_identifier",
            "expected 1..=20 digits",
        ));
    }
    if !is_digit_string(req_str(MT, payload, "postgresql_database_oid")?, 10) {
        return Err(bad_field(
            MT,
            "payload.postgresql_database_oid",
            "expected 1..=10 digits",
        ));
    }
    if !is_lsn(req_str(MT, payload, "original_prepare_lsn")?) {
        return Err(bad_field(MT, "payload.original_prepare_lsn", "invalid LSN"));
    }
    for df in [
        "request_digest",
        "participant_tuple_digest",
        "coc_prepare_intent_digest",
    ] {
        req_hex64(MT, payload, df)?;
    }

    let _ = req_enum(MT, payload, "authoritative_source_role", SOURCE_ROLES)?;
    let outcome = req_enum(
        MT,
        payload,
        "storage_resolution_outcome",
        &["COMMITTED", "ROLLED_BACK", "UNKNOWN"],
    )?;
    let i_outcome = req_enum(
        MT,
        payload,
        "i_terminal_outcome",
        &[
            "COMMIT_WON",
            "REVOCATION_WON",
            "INDETERMINATE_ABORTED",
            "UNKNOWN",
            "PENDING",
        ],
    )?;
    let vis = req_enum(
        MT,
        payload,
        "storage_private_visibility_state",
        &["VISIBLE", "NOT_VISIBLE"],
    )?;
    let lock = req_enum(
        MT,
        payload,
        "storage_lock_retention_state",
        &["RETAINED", "RELEASED_AFTER_TERMINAL"],
    )?;

    const TERMINAL_REFS: &[&str] = &[
        "owner_final_gate_participant_ref",
        "commit_authorization_receipt_ref",
        "i_receipt_consumption_ref",
        "i_terminal_proof_ref",
        "i_sequencer_ref",
        "i_sequencer_epoch",
        "i_sequencer_position",
        "i_permission_epoch",
    ];
    const TERMINAL_DIGESTS: &[&str] = &[
        "commit_authorization_receipt_digest",
        "i_receipt_consumption_digest",
        "i_terminal_proof_digest",
    ];
    match outcome {
        "COMMITTED" => {
            require_keys(MT, payload, TERMINAL_REFS)?;
            require_keys(MT, payload, TERMINAL_DIGESTS)?;
            require_keys(
                MT,
                payload,
                &[
                    "visibility_pointer_transaction_ref",
                    "publication_receipt_ref",
                    "publication_receipt_digest",
                    "atomic_publication_transaction_ref",
                ],
            )?;
            for f in TERMINAL_REFS {
                let _ = req_opaque_ref(MT, payload, f)?;
            }
            for f in [
                "visibility_pointer_transaction_ref",
                "publication_receipt_ref",
                "atomic_publication_transaction_ref",
            ] {
                let _ = req_opaque_ref(MT, payload, f)?;
            }
            for df in TERMINAL_DIGESTS {
                req_hex64(MT, payload, df)?;
            }
            req_hex64(MT, payload, "publication_receipt_digest")?;
            if i_outcome != "COMMIT_WON" || vis != "VISIBLE" || lock != "RELEASED_AFTER_TERMINAL" {
                return Err(inv_err(
                    MT,
                    "committed_state_binding",
                    "COMMITTED requires COMMIT_WON, VISIBLE, RELEASED_AFTER_TERMINAL",
                ));
            }
            forbid_keys(
                MT,
                payload,
                "payload",
                &["nonpublication_proof_ref", "unknown_reason_class"],
            )?;
        }
        "ROLLED_BACK" => {
            require_keys(MT, payload, TERMINAL_REFS)?;
            require_keys(MT, payload, TERMINAL_DIGESTS)?;
            require_keys(MT, payload, &["nonpublication_proof_ref"])?;
            for f in TERMINAL_REFS {
                let _ = req_opaque_ref(MT, payload, f)?;
            }
            let _ = req_opaque_ref(MT, payload, "nonpublication_proof_ref")?;
            for df in TERMINAL_DIGESTS {
                req_hex64(MT, payload, df)?;
            }
            if !["REVOCATION_WON", "INDETERMINATE_ABORTED"].contains(&i_outcome)
                || vis != "NOT_VISIBLE"
                || lock != "RELEASED_AFTER_TERMINAL"
            {
                return Err(inv_err(
                    MT,
                    "rolled_back_state_binding",
                    "ROLLED_BACK requires REVOCATION_WON/INDETERMINATE_ABORTED, NOT_VISIBLE, RELEASED_AFTER_TERMINAL",
                ));
            }
            forbid_keys(
                MT,
                payload,
                "payload",
                &[
                    "visibility_pointer_transaction_ref",
                    "publication_receipt_ref",
                    "publication_receipt_digest",
                    "atomic_publication_transaction_ref",
                    "unknown_reason_class",
                ],
            )?;
        }
        "UNKNOWN" => {
            let _ = req_enum(
                MT,
                payload,
                "unknown_reason_class",
                &[
                    "I_PROOF_MISSING",
                    "I_OUTCOME_UNKNOWN",
                    "STORAGE_LOOKUP_AMBIGUOUS",
                    "DB_INCARNATION_UNVERIFIED",
                    "AUTHORITATIVE_SOURCE_UNAVAILABLE",
                    "CONFLICTING_EVIDENCE",
                ],
            )?;
            if !["UNKNOWN", "PENDING"].contains(&i_outcome)
                || vis != "NOT_VISIBLE"
                || lock != "RETAINED"
            {
                return Err(inv_err(
                    MT,
                    "unknown_state_binding",
                    "UNKNOWN requires i_terminal_outcome in UNKNOWN/PENDING, NOT_VISIBLE, RETAINED",
                ));
            }
            forbid_keys(
                MT,
                payload,
                "payload",
                &[
                    "owner_final_gate_participant_ref",
                    "i_terminal_proof_ref",
                    "i_terminal_proof_digest",
                    "visibility_pointer_transaction_ref",
                    "publication_receipt_ref",
                    "publication_receipt_digest",
                    "atomic_publication_transaction_ref",
                    "nonpublication_proof_ref",
                ],
            )?;
        }
        _ => unreachable!(),
    }

    let obs = payload
        .get("recovery_observations")
        .and_then(Value::as_array)
        .ok_or_else(|| bad_field(MT, "payload.recovery_observations", "expected array"))?;
    const OBS_FIELDS: &[&str] = &[
        "recovery_epoch_ref",
        "observed_database_incarnation_ref",
        "postgresql_system_identifier",
        "recovery_timeline",
        "recovery_lsn",
        "source_role",
        "observed_at",
        "evidence_ref",
        "evidence_digest",
    ];
    for (idx, item) in obs.iter().enumerate() {
        let o = item.as_object().ok_or_else(|| {
            bad_field(
                MT,
                format!("payload.recovery_observations[{idx}]"),
                "expected object",
            )
        })?;
        reject_unknown(MT, o, OBS_FIELDS)?;
        require_keys(MT, o, OBS_FIELDS)?;
        for f in [
            "recovery_epoch_ref",
            "observed_database_incarnation_ref",
            "evidence_ref",
        ] {
            let _ = req_opaque_ref(MT, o, f)?;
        }
        if !is_digit_string(req_str(MT, o, "postgresql_system_identifier")?, 20) {
            return Err(bad_field(
                MT,
                format!("payload.recovery_observations[{idx}].postgresql_system_identifier"),
                "expected 1..=20 digits",
            ));
        }
        let _ = req_u64_range(MT, o, "recovery_timeline", 1, u32::MAX as u64)?;
        if !is_lsn(req_str(MT, o, "recovery_lsn")?) {
            return Err(bad_field(
                MT,
                format!("payload.recovery_observations[{idx}].recovery_lsn"),
                "invalid LSN",
            ));
        }
        let _ = req_enum(MT, o, "source_role", SOURCE_ROLES)?;
        let _ = req_str(MT, o, "observed_at")?;
        req_hex64(MT, o, "evidence_digest")?;
    }

    Ok(ok_report(
        MT,
        MessageFamily::StorageProof100,
        vec![
            "storage_proof_1_0_0_schema",
            "phase1_nfc_strict",
            "storage_resolution_outcome_branch_invariants",
        ],
    ))
}
