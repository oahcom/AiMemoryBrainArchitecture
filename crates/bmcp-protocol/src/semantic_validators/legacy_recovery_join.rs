//! Legacy Recovery Cutoff 1.0.5 (6 types including `RECOVERY_EPOCH_COMPLETED`)
//! and Recovery Join 1.0.2 semantic validators.

use super::{
    is_hex64, reject_unknown, req_const, req_counter, req_hex64, req_recovery_ref, req_str,
    require_keys, ExternalAuthorityStatus, MessageFamily, SemanticValidationError,
    SemanticValidationReport,
};
use serde_json::{Map, Value};

fn inv_err(
    mt: &'static str,
    invariant: &'static str,
    detail: impl Into<String>,
) -> SemanticValidationError {
    SemanticValidationError::SemanticInvariantViolation {
        message_type: mt,
        invariant,
        detail: detail.into(),
    }
}

fn bad_field(
    mt: &'static str,
    field: impl Into<String>,
    reason: impl Into<String>,
) -> SemanticValidationError {
    SemanticValidationError::InvalidField {
        message_type: mt,
        field: field.into(),
        reason: reason.into(),
    }
}

fn check_target_set_and_lineage_digest_non_interchangeability(
    mt: &'static str,
    node: &Value,
    path: &str,
) -> Result<(), SemanticValidationError> {
    match node {
        Value::Object(map) => {
            if let (Some(ts), Some(lm)) = (
                map.get("target_set_digest").and_then(Value::as_str),
                map.get("lineage_manifest_digest").and_then(Value::as_str),
            ) {
                if !is_hex64(ts) {
                    return Err(bad_field(
                        mt,
                        format!("{path}.target_set_digest"),
                        "expected hex64",
                    ));
                }
                if !is_hex64(lm) {
                    return Err(bad_field(
                        mt,
                        format!("{path}.lineage_manifest_digest"),
                        "expected hex64",
                    ));
                }
                if ts == lm {
                    return Err(inv_err(
                        mt,
                        "target_set_and_lineage_manifest_digest_non_interchangeable",
                        format!("{path}: target_set_digest and lineage_manifest_digest must not be conflated"),
                    ));
                }
            }
            for (k, v) in map {
                check_target_set_and_lineage_digest_non_interchangeability(
                    mt,
                    v,
                    &format!("{path}.{k}"),
                )?;
            }
        }
        Value::Array(items) => {
            for (i, item) in items.iter().enumerate() {
                check_target_set_and_lineage_digest_non_interchangeability(
                    mt,
                    item,
                    &format!("{path}[{i}]"),
                )?;
            }
        }
        _ => {}
    }
    Ok(())
}

pub(crate) fn validate_recovery_join_proof_102(
    value: &Value,
    obj: &Map<String, Value>,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    const MT: &str = "RECOVERY_JOIN_PROOF";
    const REQUIRED: &[&str] = &[
        "schema_id",
        "schema_version",
        "message_type",
        "message_id",
        "recovery_epoch_ref",
        "recovery_round",
        "reconciliation_attempt_generation",
        "causal_order_domain_ref",
        "scope_ref",
        "scope_generation",
        "recovery_cutoff_batch_ref",
        "recovery_batch_digest",
        "participant_manifest_ref",
        "participant_manifest_content_digest",
        "participant_manifest_record_digest",
        "coc_prefix",
        "owner_snapshots",
        "owner_admission_to_participant",
        "owner_admission_no_participant",
        "participant_to_owner_evidence",
        "jf10_participant_joins",
        "completeness",
        "difference_sets",
        "join_root",
        "canonicalization_profile_ref",
        "digest_profile_ref",
        "envelope",
        "owner_request_dispositions",
        "owner_snapshot_membership_proofs",
    ];
    reject_unknown(MT, obj, REQUIRED)?;
    require_keys(MT, obj, REQUIRED)?;
    req_const(MT, obj, "schema_id", "bmcp.recovery-join")?;
    req_const(MT, obj, "schema_version", "1.0.2")?;
    req_const(MT, obj, "message_type", MT)?;
    for f in [
        "message_id",
        "recovery_epoch_ref",
        "causal_order_domain_ref",
        "scope_ref",
        "recovery_cutoff_batch_ref",
        "participant_manifest_ref",
        "canonicalization_profile_ref",
        "digest_profile_ref",
    ] {
        req_recovery_ref(MT, obj, f)?;
    }
    if obj
        .get("recovery_round")
        .and_then(Value::as_u64)
        .is_none_or(|v| v < 1)
    {
        return Err(bad_field(MT, "recovery_round", "expected integer >= 1"));
    }
    for f in ["reconciliation_attempt_generation", "scope_generation"] {
        req_counter(MT, obj, f)?;
    }
    for f in [
        "recovery_batch_digest",
        "participant_manifest_content_digest",
        "participant_manifest_record_digest",
        "join_root",
    ] {
        req_hex64(MT, obj, f)?;
    }
    let snapshots = obj
        .get("owner_snapshots")
        .and_then(Value::as_object)
        .ok_or_else(|| bad_field(MT, "owner_snapshots", "expected object"))?;
    reject_unknown(MT, snapshots, &["I", "D", "C"])?;
    for owner in ["I", "D", "C"] {
        if !snapshots.get(owner).is_some_and(Value::is_object) {
            return Err(SemanticValidationError::MissingField {
                message_type: MT,
                field: format!("owner_snapshots.{owner}"),
            });
        }
    }
    for arr_field in [
        "owner_admission_to_participant",
        "owner_admission_no_participant",
        "participant_to_owner_evidence",
        "jf10_participant_joins",
        "owner_request_dispositions",
        "owner_snapshot_membership_proofs",
    ] {
        if !obj[arr_field].is_array() {
            return Err(bad_field(MT, arr_field, "expected array"));
        }
    }
    if !obj["coc_prefix"].is_object()
        || !obj["completeness"].is_object()
        || !obj["difference_sets"].is_object()
    {
        return Err(bad_field(
            MT,
            "coc_prefix/completeness/difference_sets",
            "expected object",
        ));
    }
    const JOIN_ENV_FIELDS: &[&str] = &[
        "issuer_ref",
        "subject_ref",
        "audience_ref",
        "owner_authority_ref",
        "key_id",
        "key_version",
        "signature_profile_ref",
        "signature_ref",
    ];
    let env = obj["envelope"]
        .as_object()
        .ok_or_else(|| bad_field(MT, "envelope", "expected object"))?;
    reject_unknown(MT, env, JOIN_ENV_FIELDS)?;
    require_keys(MT, env, JOIN_ENV_FIELDS)?;
    for f in JOIN_ENV_FIELDS {
        let _ = req_str(MT, env, f)?;
    }
    check_target_set_and_lineage_digest_non_interchangeability(MT, value, "$")?;
    Ok(SemanticValidationReport {
        message_type: MT,
        family: MessageFamily::RecoveryJoin102,
        local_semantics_valid: true,
        external_authority_status: ExternalAuthorityStatus::Unknown,
        checked_invariants: vec![
            "recovery_join_1_0_2_schema",
            "phase1_nfc_strict",
            "target_set_and_lineage_manifest_digest_non_interchangeable",
        ],
    })
}
