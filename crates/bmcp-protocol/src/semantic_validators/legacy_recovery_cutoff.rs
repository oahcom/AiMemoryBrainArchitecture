//! Legacy Recovery Cutoff 1.0.5 (6 types including `RECOVERY_EPOCH_COMPLETED`)
//! and Recovery Join 1.0.2 semantic validators.

use super::{
    is_recovery_ref, reject_unknown, req_const, req_counter, req_enum, req_hex64, req_recovery_ref,
    req_str, require_keys, ExternalAuthorityStatus, MessageFamily, SemanticValidationError,
    SemanticValidationReport,
};
use crate::owner_admission_entry::validate_owner_admission_entry;
use serde_json::{Map, Value};
use std::collections::BTreeSet;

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

fn validate_recovery_envelope(
    mt: &'static str,
    value: &Value,
) -> Result<(), SemanticValidationError> {
    const ENV_FIELDS: &[&str] = &[
        "issuer_ref",
        "subject_ref",
        "owner_authority_ref",
        "audience_ref",
        "purpose",
        "key_ref",
        "key_version",
        "algorithm_profile_ref",
        "canonicalization_profile_ref",
        "digest_profile_ref",
        "payload_digest",
        "signature_ref",
    ];
    let env = value
        .as_object()
        .ok_or_else(|| bad_field(mt, "envelope", "envelope must be an object"))?;
    reject_unknown(mt, env, ENV_FIELDS)?;
    require_keys(mt, env, ENV_FIELDS)?;
    for f in [
        "issuer_ref",
        "subject_ref",
        "owner_authority_ref",
        "audience_ref",
        "key_ref",
        "algorithm_profile_ref",
        "canonicalization_profile_ref",
        "digest_profile_ref",
        "signature_ref",
    ] {
        req_recovery_ref(mt, env, f)?;
    }
    let _ = req_str(mt, env, "purpose")?;
    req_counter(mt, env, "key_version")?;
    req_hex64(mt, env, "payload_digest")?;
    Ok(())
}

fn validate_enumeration_status_cardinality(
    mt: &'static str,
    status: &str,
    count: u64,
    actual_len: usize,
    label: &'static str,
) -> Result<(), SemanticValidationError> {
    if actual_len as u64 != count {
        return Err(inv_err(
            mt,
            label,
            format!("array length ({actual_len}) != declared count ({count})"),
        ));
    }
    if status == "COMPLETE_EMPTY" && count != 0 {
        return Err(inv_err(
            mt,
            label,
            format!("COMPLETE_EMPTY requires count == 0, got {count}"),
        ));
    }
    if status == "COMPLETE_NON_EMPTY" && count == 0 {
        return Err(inv_err(mt, label, "COMPLETE_NON_EMPTY requires count > 0"));
    }
    Ok(())
}

fn validate_participant_entry_105(
    mt: &'static str,
    item: &Value,
    idx: usize,
) -> Result<(), SemanticValidationError> {
    const FIELDS: &[&str] = &[
        "participant_intent_ref",
        "owner_kind",
        "operation_identity_ref",
        "participant_digest",
        "prefix_term",
        "prefix_index",
        "entry_digest",
        "owner_admission_ref",
    ];
    let entry = item
        .as_object()
        .ok_or_else(|| bad_field(mt, format!("participant_entries[{idx}]"), "expected object"))?;
    reject_unknown(mt, entry, FIELDS)?;
    require_keys(mt, entry, FIELDS)?;
    for f in [
        "participant_intent_ref",
        "operation_identity_ref",
        "owner_admission_ref",
    ] {
        req_recovery_ref(mt, entry, f)?;
    }
    let _ = req_enum(mt, entry, "owner_kind", &["C", "STORAGE", "OTHER"])?;
    for f in ["participant_digest", "entry_digest"] {
        req_hex64(mt, entry, f)?;
    }
    for f in ["prefix_term", "prefix_index"] {
        req_counter(mt, entry, f)?;
    }
    Ok(())
}

fn validate_recovery_member_105(
    mt: &'static str,
    item: &Value,
    array_name: &str,
    idx: usize,
) -> Result<(), SemanticValidationError> {
    const ALLOWED: &[&str] = &[
        "sequence",
        "entry_digest",
        "coc_registration_state",
        "participant_intent_ref",
        "participant_position",
        "participant_entry_digest",
        "not_registered_reason",
        "effect_boundary",
        "terminal_state",
        "owner_entry_kind",
        "operation_identity_ref",
        "operation_digest",
        "scope_binding_digest",
        "source_ref",
        "producer_class_ref",
        "lineage_parent_ref",
        "dependency_closure_digest",
        "attempt_ref",
        "lease_generation",
        "reservation_ref",
        "provider_attempt_ref",
        "idempotency_key_ref",
        "prepared_participant_ref",
        "terminal_evidence_ref",
        "owner_entry_ref",
    ];
    const REQUIRED: &[&str] = &[
        "sequence",
        "entry_digest",
        "coc_registration_state",
        "effect_boundary",
        "terminal_state",
        "owner_entry_kind",
        "operation_identity_ref",
        "operation_digest",
        "scope_binding_digest",
        "owner_entry_ref",
    ];
    const BOUNDARIES: &[&str] = &[
        "LOCAL_ACCEPTANCE",
        "RECEIPT_ISSUE",
        "RECEIPT_CONSUME",
        "WORK_ADMISSION",
        "RESERVATION",
        "PROVIDER_ATTEMPT",
        "PUBLICATION",
        "RESTORE_REPLAY",
        "OTHER",
    ];
    const TERMINALS: &[&str] = &[
        "PENDING",
        "TERMINAL_SUCCESS",
        "TERMINAL_ABORT",
        "NO_EFFECT_PROVEN",
        "UNKNOWN",
        "IN_DOUBT",
    ];
    const KINDS: &[&str] = &[
        "REQUEST",
        "RECEIPT_ISSUE",
        "RECEIPT_CONSUME",
        "PRODUCER_REGISTRATION",
        "WORK_ITEM",
        "ATTEMPT",
        "DERIVATIVE",
        "RECALL",
        "CONTEXT",
        "RESTORE",
        "RESERVATION",
        "PROVIDER_ATTEMPT",
        "OTHER",
    ];
    let m = item
        .as_object()
        .ok_or_else(|| bad_field(mt, format!("{array_name}[{idx}]"), "expected object"))?;
    reject_unknown(mt, m, ALLOWED)?;
    require_keys(mt, m, REQUIRED)?;
    req_counter(mt, m, "sequence")?;
    for f in ["entry_digest", "operation_digest", "scope_binding_digest"] {
        req_hex64(mt, m, f)?;
    }
    for f in ["operation_identity_ref", "owner_entry_ref"] {
        req_recovery_ref(mt, m, f)?;
    }
    let reg = req_enum(
        mt,
        m,
        "coc_registration_state",
        &["REGISTERED", "NOT_REGISTERED"],
    )?;
    let _ = req_enum(mt, m, "effect_boundary", BOUNDARIES)?;
    let _ = req_enum(mt, m, "terminal_state", TERMINALS)?;
    let _ = req_enum(mt, m, "owner_entry_kind", KINDS)?;
    if reg == "REGISTERED" {
        req_recovery_ref(mt, m, "participant_intent_ref")?;
        req_recovery_ref(mt, m, "participant_position")?;
        req_hex64(mt, m, "participant_entry_digest")?;
        if m.contains_key("not_registered_reason") {
            return Err(SemanticValidationError::ForbiddenField {
                message_type: mt,
                field: format!("{array_name}[{idx}].not_registered_reason"),
            });
        }
    } else {
        let _ = req_str(mt, m, "not_registered_reason")?;
        for forb in [
            "participant_intent_ref",
            "participant_position",
            "participant_entry_digest",
        ] {
            if m.contains_key(forb) {
                return Err(SemanticValidationError::ForbiddenField {
                    message_type: mt,
                    field: format!("{array_name}[{idx}].{forb}"),
                });
            }
        }
    }
    for opt_ref in [
        "source_ref",
        "producer_class_ref",
        "lineage_parent_ref",
        "attempt_ref",
        "reservation_ref",
        "provider_attempt_ref",
        "idempotency_key_ref",
        "prepared_participant_ref",
        "terminal_evidence_ref",
    ] {
        if m.contains_key(opt_ref) {
            req_recovery_ref(mt, m, opt_ref)?;
        }
    }
    if m.contains_key("dependency_closure_digest") {
        req_hex64(mt, m, "dependency_closure_digest")?;
    }
    if m.contains_key("lease_generation") {
        req_counter(mt, m, "lease_generation")?;
    }
    Ok(())
}

pub(crate) fn validate_owner_admission_entry_105(
    value: &Value,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    validate_owner_admission_entry(value).map_err(SemanticValidationError::OwnerAdmissionEntry)?;
    Ok(SemanticValidationReport {
        message_type: "OWNER_ADMISSION_ENTRY",
        family: MessageFamily::RecoveryCutoff105,
        local_semantics_valid: true,
        external_authority_status: ExternalAuthorityStatus::Unknown,
        checked_invariants: vec!["owner_admission_entry_1_0_5", "phase1_nfc_strict"],
    })
}

pub(crate) fn validate_coc_participant_manifest_105(
    obj: &Map<String, Value>,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    const MT: &str = "COC_PARTICIPANT_MANIFEST";
    const REQUIRED: &[&str] = &[
        "schema_id",
        "schema_version",
        "message_type",
        "message_id",
        "recovery_epoch_ref",
        "prefix_term",
        "prefix_index",
        "prefix_root",
        "enumeration_status",
        "participant_count",
        "participant_set_root",
        "previous_prefix_digest",
        "quorum_commit_proof_ref",
        "envelope",
        "participant_entries",
        "recovery_batch_ref",
        "recovery_batch_digest",
        "participant_manifest_content_digest",
    ];
    reject_unknown(MT, obj, REQUIRED)?;
    require_keys(MT, obj, REQUIRED)?;
    req_const(MT, obj, "schema_id", "bmcp.recovery-cutoff")?;
    req_const(MT, obj, "schema_version", "1.0.5")?;
    req_const(MT, obj, "message_type", MT)?;
    for f in [
        "message_id",
        "recovery_epoch_ref",
        "quorum_commit_proof_ref",
        "recovery_batch_ref",
    ] {
        req_recovery_ref(MT, obj, f)?;
    }
    for f in ["prefix_term", "prefix_index"] {
        req_counter(MT, obj, f)?;
    }
    for f in [
        "prefix_root",
        "participant_set_root",
        "previous_prefix_digest",
        "recovery_batch_digest",
        "participant_manifest_content_digest",
    ] {
        req_hex64(MT, obj, f)?;
    }
    let enum_status = req_enum(
        MT,
        obj,
        "enumeration_status",
        &[
            "COMPLETE_NON_EMPTY",
            "COMPLETE_EMPTY",
            "NOT_ENUMERATED",
            "PARTIAL",
            "UNAVAILABLE",
            "UNKNOWN",
        ],
    )?;
    let count = obj
        .get("participant_count")
        .and_then(Value::as_u64)
        .ok_or_else(|| bad_field(MT, "participant_count", "expected non-negative integer"))?;
    let entries = obj
        .get("participant_entries")
        .and_then(Value::as_array)
        .ok_or_else(|| bad_field(MT, "participant_entries", "expected array"))?;
    for (idx, item) in entries.iter().enumerate() {
        validate_participant_entry_105(MT, item, idx)?;
    }
    validate_enumeration_status_cardinality(
        MT,
        enum_status,
        count,
        entries.len(),
        "participant_count_matches_entries",
    )?;
    validate_recovery_envelope(MT, &obj["envelope"])?;
    Ok(SemanticValidationReport {
        message_type: MT,
        family: MessageFamily::RecoveryCutoff105,
        local_semantics_valid: true,
        external_authority_status: ExternalAuthorityStatus::Unknown,
        checked_invariants: vec![
            "recovery_cutoff_1_0_5_schema",
            "phase1_nfc_strict",
            "participant_count_matches_entries",
        ],
    })
}

pub(crate) fn validate_owner_admission_snapshot_attestation_105(
    obj: &Map<String, Value>,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    const MT: &str = "OWNER_ADMISSION_SNAPSHOT_ATTESTATION";
    const REQUIRED: &[&str] = &[
        "schema_id",
        "schema_version",
        "message_type",
        "message_id",
        "owner_kind",
        "gate_ref",
        "gate_generation",
        "scope_binding_digest",
        "snapshot_generation",
        "request_high_water",
        "admission_high_water",
        "ledger_source_ref",
        "completeness_method_ref",
        "anti_rollback_anchor_ref",
        "recovery_epoch_ref",
        "recovery_round_ref",
        "envelope",
        "scope_generation",
        "request_enumeration_status",
        "request_members",
        "request_member_count",
        "request_member_set_root",
        "admission_enumeration_status",
        "admission_members",
        "admission_member_count",
        "admission_member_set_root",
        "secondary_high_waters",
    ];
    reject_unknown(MT, obj, REQUIRED)?;
    require_keys(MT, obj, REQUIRED)?;
    req_const(MT, obj, "schema_id", "bmcp.recovery-cutoff")?;
    req_const(MT, obj, "schema_version", "1.0.5")?;
    req_const(MT, obj, "message_type", MT)?;
    let owner_kind = req_enum(MT, obj, "owner_kind", &["I", "D", "C"])?;
    for f in [
        "message_id",
        "gate_ref",
        "ledger_source_ref",
        "completeness_method_ref",
        "anti_rollback_anchor_ref",
        "recovery_epoch_ref",
        "recovery_round_ref",
    ] {
        req_recovery_ref(MT, obj, f)?;
    }
    for f in [
        "gate_generation",
        "snapshot_generation",
        "request_high_water",
        "admission_high_water",
        "scope_generation",
    ] {
        req_counter(MT, obj, f)?;
    }
    for f in [
        "scope_binding_digest",
        "request_member_set_root",
        "admission_member_set_root",
    ] {
        req_hex64(MT, obj, f)?;
    }
    let statuses = &[
        "COMPLETE_NON_EMPTY",
        "COMPLETE_EMPTY",
        "NOT_ENUMERATED",
        "PARTIAL",
        "UNAVAILABLE",
        "UNKNOWN",
    ];
    for (status_f, count_f, arr_f, label) in [
        (
            "request_enumeration_status",
            "request_member_count",
            "request_members",
            "request_member_cardinality",
        ),
        (
            "admission_enumeration_status",
            "admission_member_count",
            "admission_members",
            "admission_member_cardinality",
        ),
    ] {
        let st = req_enum(MT, obj, status_f, statuses)?;
        let count = obj
            .get(count_f)
            .and_then(Value::as_u64)
            .ok_or_else(|| bad_field(MT, count_f, "expected non-negative integer"))?;
        let members = obj
            .get(arr_f)
            .and_then(Value::as_array)
            .ok_or_else(|| bad_field(MT, arr_f, "expected array"))?;
        for (idx, item) in members.iter().enumerate() {
            validate_recovery_member_105(MT, item, arr_f, idx)?;
        }
        validate_enumeration_status_cardinality(MT, st, count, members.len(), label)?;
    }
    let shw = obj["secondary_high_waters"]
        .as_object()
        .ok_or_else(|| bad_field(MT, "secondary_high_waters", "expected object"))?;
    let required_shw: &[&str] = match owner_kind {
        "I" => &[
            "receipt_issue",
            "receipt_consume",
            "producer_domain_inventory_epoch",
        ],
        "D" => &["producer_registration", "work_item", "attempt", "barrier"],
        "C" => &["reservation", "provider_attempt"],
        _ => unreachable!(),
    };
    require_keys(MT, shw, required_shw)?;
    for (k, _) in shw {
        req_counter(MT, shw, k)?;
    }
    validate_recovery_envelope(MT, &obj["envelope"])?;
    Ok(SemanticValidationReport {
        message_type: MT,
        family: MessageFamily::RecoveryCutoff105,
        local_semantics_valid: true,
        external_authority_status: ExternalAuthorityStatus::Unknown,
        checked_invariants: vec![
            "recovery_cutoff_1_0_5_schema",
            "phase1_nfc_strict",
            "request_and_admission_cardinality",
        ],
    })
}

pub(crate) fn validate_recovery_cutoff_batch_105(
    obj: &Map<String, Value>,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    const MT: &str = "RECOVERY_CUTOFF_BATCH";
    const REQUIRED: &[&str] = &[
        "schema_id",
        "schema_version",
        "message_type",
        "message_id",
        "recovery_epoch_ref",
        "recovery_round_ref",
        "prefix_term",
        "prefix_index",
        "prefix_root",
        "participant_manifest_ref",
        "participant_manifest_content_digest",
        "owner_snapshot_refs",
        "owner_snapshot_digests",
        "scope_binding_digest",
        "reconciliation_attempt_generation",
        "batch_digest",
        "quorum_commit_proof_ref",
        "envelope",
    ];
    const ALLOWED: &[&str] = &[
        "schema_id",
        "schema_version",
        "message_type",
        "message_id",
        "recovery_epoch_ref",
        "recovery_round_ref",
        "prefix_term",
        "prefix_index",
        "prefix_root",
        "participant_manifest_ref",
        "participant_manifest_content_digest",
        "owner_snapshot_refs",
        "owner_snapshot_digests",
        "scope_binding_digest",
        "reconciliation_attempt_generation",
        "previous_batch_digest",
        "batch_digest",
        "quorum_commit_proof_ref",
        "envelope",
    ];
    reject_unknown(MT, obj, ALLOWED)?;
    require_keys(MT, obj, REQUIRED)?;
    req_const(MT, obj, "schema_id", "bmcp.recovery-cutoff")?;
    req_const(MT, obj, "schema_version", "1.0.5")?;
    req_const(MT, obj, "message_type", MT)?;
    for f in [
        "message_id",
        "recovery_epoch_ref",
        "recovery_round_ref",
        "participant_manifest_ref",
        "quorum_commit_proof_ref",
    ] {
        req_recovery_ref(MT, obj, f)?;
    }
    for f in [
        "prefix_term",
        "prefix_index",
        "reconciliation_attempt_generation",
    ] {
        req_counter(MT, obj, f)?;
    }
    for f in [
        "prefix_root",
        "participant_manifest_content_digest",
        "scope_binding_digest",
        "batch_digest",
    ] {
        req_hex64(MT, obj, f)?;
    }
    if obj.contains_key("previous_batch_digest") {
        req_hex64(MT, obj, "previous_batch_digest")?;
    }
    let refs = obj
        .get("owner_snapshot_refs")
        .and_then(Value::as_object)
        .ok_or_else(|| bad_field(MT, "owner_snapshot_refs", "expected object"))?;
    let digests = obj
        .get("owner_snapshot_digests")
        .and_then(Value::as_object)
        .ok_or_else(|| bad_field(MT, "owner_snapshot_digests", "expected object"))?;
    reject_unknown(MT, refs, &["I", "D", "C"])?;
    reject_unknown(MT, digests, &["I", "D", "C"])?;
    for owner in ["I", "D", "C"] {
        req_recovery_ref(MT, refs, owner)?;
        req_hex64(MT, digests, owner)?;
    }
    validate_recovery_envelope(MT, &obj["envelope"])?;
    Ok(SemanticValidationReport {
        message_type: MT,
        family: MessageFamily::RecoveryCutoff105,
        local_semantics_valid: true,
        external_authority_status: ExternalAuthorityStatus::Unknown,
        checked_invariants: vec![
            "recovery_cutoff_1_0_5_schema",
            "phase1_nfc_strict",
            "owner_snapshot_refs_and_digests_idc",
        ],
    })
}

pub(crate) fn validate_owner_gate_release_attestation_105(
    obj: &Map<String, Value>,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    const MT: &str = "OWNER_GATE_RELEASE_ATTESTATION";
    const REQUIRED: &[&str] = &[
        "schema_id",
        "schema_version",
        "message_type",
        "message_id",
        "owner_kind",
        "gate_ref",
        "gate_generation",
        "release_kind",
        "recovery_epoch_ref",
        "recovery_round_ref",
        "recovery_batch_ref",
        "recovery_batch_digest",
        "participant_manifest_content_digest",
        "snapshot_ref",
        "snapshot_digest",
        "request_high_water",
        "admission_high_water",
        "member_set_root",
        "scope_binding_digest",
        "anti_rollback_anchor_ref",
        "final_currentness_cas_ref",
        "envelope",
        "scope_generation",
        "request_member_set_root",
        "admission_member_set_root",
        "participant_manifest_record_digest",
    ];
    reject_unknown(MT, obj, REQUIRED)?;
    require_keys(MT, obj, REQUIRED)?;
    req_const(MT, obj, "schema_id", "bmcp.recovery-cutoff")?;
    req_const(MT, obj, "schema_version", "1.0.5")?;
    req_const(MT, obj, "message_type", MT)?;
    let _ = req_enum(MT, obj, "owner_kind", &["I", "D", "C"])?;
    req_const(MT, obj, "release_kind", "OUTAGE_ADMISSION_RELEASE_ONLY")?;
    for f in [
        "message_id",
        "gate_ref",
        "recovery_epoch_ref",
        "recovery_round_ref",
        "recovery_batch_ref",
        "snapshot_ref",
        "anti_rollback_anchor_ref",
        "final_currentness_cas_ref",
    ] {
        req_recovery_ref(MT, obj, f)?;
    }
    for f in [
        "gate_generation",
        "request_high_water",
        "admission_high_water",
        "scope_generation",
    ] {
        req_counter(MT, obj, f)?;
    }
    for f in [
        "recovery_batch_digest",
        "participant_manifest_content_digest",
        "snapshot_digest",
        "member_set_root",
        "scope_binding_digest",
        "request_member_set_root",
        "admission_member_set_root",
        "participant_manifest_record_digest",
    ] {
        req_hex64(MT, obj, f)?;
    }
    validate_recovery_envelope(MT, &obj["envelope"])?;
    Ok(SemanticValidationReport {
        message_type: MT,
        family: MessageFamily::RecoveryCutoff105,
        local_semantics_valid: true,
        external_authority_status: ExternalAuthorityStatus::Unknown,
        checked_invariants: vec![
            "recovery_cutoff_1_0_5_schema",
            "phase1_nfc_strict",
            "release_kind_outage_admission_only",
        ],
    })
}

pub(crate) fn validate_recovery_epoch_completed_105(
    obj: &Map<String, Value>,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    const MT: &str = "RECOVERY_EPOCH_COMPLETED";
    const REQUIRED: &[&str] = &[
        "schema_id",
        "schema_version",
        "message_type",
        "message_id",
        "recovery_epoch_ref",
        "final_batch_ref",
        "final_batch_digest",
        "participant_manifest_content_digest",
        "required_owner_release_refs",
        "all_rounds_root",
        "completion_observation_ref",
        "quorum_commit_proof_ref",
        "envelope",
        "participant_manifest_record_digest",
    ];
    reject_unknown(MT, obj, REQUIRED)?;
    require_keys(MT, obj, REQUIRED)?;
    req_const(MT, obj, "schema_id", "bmcp.recovery-cutoff")?;
    req_const(MT, obj, "schema_version", "1.0.5")?;
    req_const(MT, obj, "message_type", MT)?;
    for f in [
        "message_id",
        "recovery_epoch_ref",
        "final_batch_ref",
        "completion_observation_ref",
        "quorum_commit_proof_ref",
    ] {
        req_recovery_ref(MT, obj, f)?;
    }
    for f in [
        "final_batch_digest",
        "participant_manifest_content_digest",
        "all_rounds_root",
        "participant_manifest_record_digest",
    ] {
        req_hex64(MT, obj, f)?;
    }
    let refs = obj
        .get("required_owner_release_refs")
        .and_then(Value::as_array)
        .ok_or_else(|| bad_field(MT, "required_owner_release_refs", "expected array"))?;
    if refs.len() < 3 {
        return Err(bad_field(
            MT,
            "required_owner_release_refs",
            "expected at least 3 release refs",
        ));
    }
    let mut seen = BTreeSet::new();
    for (idx, item) in refs.iter().enumerate() {
        let s = item
            .as_str()
            .filter(|v| is_recovery_ref(v))
            .ok_or_else(|| {
                bad_field(
                    MT,
                    format!("required_owner_release_refs[{idx}]"),
                    "invalid recovery ref",
                )
            })?;
        if !seen.insert(s) {
            return Err(inv_err(
                MT,
                "required_owner_release_refs_min3_unique",
                format!("duplicate release ref: {s:?}"),
            ));
        }
    }
    validate_recovery_envelope(MT, &obj["envelope"])?;
    Ok(SemanticValidationReport {
        message_type: MT,
        family: MessageFamily::RecoveryCutoff105,
        local_semantics_valid: true,
        external_authority_status: ExternalAuthorityStatus::Unknown,
        checked_invariants: vec![
            "recovery_cutoff_1_0_5_schema",
            "phase1_nfc_strict",
            "required_owner_release_refs_min3_unique",
        ],
    })
}
