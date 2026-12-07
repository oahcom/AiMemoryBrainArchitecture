//! Unified 1.2.17 semantic validator covering all 11 branches.

use super::{
    ExternalAuthorityStatus, MessageFamily, SemanticValidationError, SemanticValidationReport,
};
use crate::phase1_nfc_digest::verify_value_phase1_nfc;
use crate::unified_1_2_17::validate_unified_1_2_17_envelope_report;
use crate::{BMCP_SCHEMA_ARTIFACT_REVISION, BMCP_WIRE_SCHEMA_VERSION};
use serde_json::Value;
use std::collections::BTreeSet;

const OWNER_I_HIGH_WATERS: &[&str] = &[
    "receipt_issue_high_water",
    "receipt_consume_high_water",
    "permission_epoch",
    "producer_domain_inventory_epoch_ref",
    "registry_snapshot_digest",
    "relevant_entry_set_root",
];

const OWNER_D_HIGH_WATERS: &[&str] = &[
    "producer_registration_high_water",
    "work_item_high_water",
    "attempt_high_water",
    "barrier_generation",
    "barrier_root",
    "forget_fence_generation_high_water",
    "dependency_closure_cursor",
    "dependency_closure_root",
];

const OWNER_C_HIGH_WATERS: &[&str] = &[
    "reservation_high_water",
    "provider_attempt_high_water",
    "provider_outcome_high_water",
    "provider_idempotency_namespace_ref",
    "final_request_boundary_generation",
];

fn expected_high_waters_keys(owner_kind: &str) -> Option<&'static [&'static str]> {
    match owner_kind {
        "I" => Some(OWNER_I_HIGH_WATERS),
        "D" => Some(OWNER_D_HIGH_WATERS),
        "C" => Some(OWNER_C_HIGH_WATERS),
        _ => None,
    }
}

fn check_owner_specific_high_waters(
    message_type: &'static str,
    owner_kind: &str,
    hw: &Value,
    context: &str,
) -> Result<(), SemanticValidationError> {
    let expected = expected_high_waters_keys(owner_kind).ok_or_else(|| {
        SemanticValidationError::SemanticInvariantViolation {
            message_type,
            invariant: "owner_kind_domain",
            detail: format!("{context}: unknown owner_kind {owner_kind}"),
        }
    })?;
    let obj =
        hw.as_object()
            .ok_or_else(|| SemanticValidationError::SemanticInvariantViolation {
                message_type,
                invariant: "owner_specific_high_waters_shape",
                detail: format!("{context}: owner_specific_high_waters must be an object"),
            })?;
    let actual_keys: BTreeSet<&str> = obj.keys().map(String::as_str).collect();
    let expected_keys: BTreeSet<&str> = expected.iter().copied().collect();
    if actual_keys != expected_keys {
        return Err(SemanticValidationError::SemanticInvariantViolation {
            message_type,
            invariant: "owner_specific_high_waters_shape",
            detail: format!(
                "{context}: owner {owner_kind} expected keys {expected_keys:?}, got {actual_keys:?}"
            ),
        });
    }
    Ok(())
}

/// Validate a Unified 1.2.17 message:
/// 1. Runs `validate_unified_1_2_17_envelope_report` unchanged.
/// 2. Enforces dual version axis (`schema_artifact_revision == 1.2.17`, `schema_version == 1.3.0`).
/// 3. Enforces full-document Phase 1 NFC strict check.
/// 4. Enforces message-specific cross-field deterministic semantic invariants for all 11 branches.
pub fn validate_unified_1_2_17_semantics(
    value: &Value,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    let report = validate_unified_1_2_17_envelope_report(value)
        .map_err(SemanticValidationError::UnifiedEnvelope)?;
    let mt = report.spec.message_type;
    let obj = value
        .as_object()
        .ok_or(SemanticValidationError::RootNotObject)?;

    let mut checked = vec!["unified_1_2_17_envelope_schema"];

    if obj.get("schema_id").and_then(Value::as_str) != Some("bmcp.coc-jf10-unified")
        || obj.get("schema_version").and_then(Value::as_str) != Some(BMCP_WIRE_SCHEMA_VERSION)
        || obj.get("schema_artifact_revision").and_then(Value::as_str)
            != Some(BMCP_SCHEMA_ARTIFACT_REVISION)
    {
        return Err(SemanticValidationError::SemanticInvariantViolation {
            message_type: mt,
            invariant: "dual_version_axis",
            detail: "schema_id/schema_version/schema_artifact_revision mismatch".to_owned(),
        });
    }
    checked.push("dual_version_axis_1_2_17_wire_1_3_0");

    verify_value_phase1_nfc(value).map_err(SemanticValidationError::Phase1Nfc)?;
    checked.push("phase1_nfc_strict");

    match mt {
        "COC_RECOVERY_CUTOFF_BATCH" => {
            if obj.get("owner_authority").and_then(Value::as_str) != Some("COC") {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "owner_authority_is_coc",
                    detail: "COC_RECOVERY_CUTOFF_BATCH requires owner_authority == COC".to_owned(),
                });
            }
            let snapshots = obj
                .get("owner_snapshots")
                .and_then(Value::as_object)
                .ok_or_else(|| SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "owner_snapshots_complete",
                    detail: "owner_snapshots must be an object".to_owned(),
                })?;
            for owner_key in ["I", "D", "C"] {
                let snap = snapshots
                    .get(owner_key)
                    .and_then(Value::as_object)
                    .ok_or_else(|| SemanticValidationError::SemanticInvariantViolation {
                        message_type: mt,
                        invariant: "owner_snapshots_complete",
                        detail: format!("missing owner_snapshots[{owner_key}]"),
                    })?;
                if snap.get("owner").and_then(Value::as_str) != Some(owner_key) {
                    return Err(SemanticValidationError::SemanticInvariantViolation {
                        message_type: mt,
                        invariant: "owner_snapshot_key_matches_owner",
                        detail: format!("owner_snapshots[{owner_key}].owner != {owner_key}"),
                    });
                }
                let hw = snap.get("owner_specific_high_waters").ok_or_else(|| {
                    SemanticValidationError::SemanticInvariantViolation {
                        message_type: mt,
                        invariant: "owner_specific_high_waters_shape",
                        detail: format!(
                            "owner_snapshots[{owner_key}] missing owner_specific_high_waters"
                        ),
                    }
                })?;
                check_owner_specific_high_waters(
                    mt,
                    owner_key,
                    hw,
                    &format!("owner_snapshots[{owner_key}]"),
                )?;
            }
            let total = obj
                .get("manifest_member_count")
                .and_then(Value::as_u64)
                .ok_or_else(|| SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "manifest_member_count_sum",
                    detail: "manifest_member_count must be a non-negative integer".to_owned(),
                })?;
            let coc_count = obj
                .get("coc_participant_count")
                .and_then(Value::as_u64)
                .ok_or_else(|| SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "manifest_member_count_sum",
                    detail: "coc_participant_count must be a non-negative integer".to_owned(),
                })?;
            let local_count = obj
                .get("owner_local_admission_count")
                .and_then(Value::as_u64)
                .ok_or_else(|| SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "manifest_member_count_sum",
                    detail: "owner_local_admission_count must be a non-negative integer".to_owned(),
                })?;
            if coc_count.checked_add(local_count) != Some(total) {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "manifest_member_count_sum",
                    detail: format!(
                        "manifest_member_count ({total}) != coc_participant_count ({coc_count}) + owner_local_admission_count ({local_count})"
                    ),
                });
            }
            checked.push("owner_snapshots_key_owner_and_shape");
            checked.push("manifest_member_count_sum");
        }
        "PARTICIPANT_SET_RECONCILIATION" => {
            if obj.get("owner_authority").and_then(Value::as_str) != Some("COC") {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "owner_authority_is_coc",
                    detail: "PARTICIPANT_SET_RECONCILIATION requires owner_authority == COC"
                        .to_owned(),
                });
            }
            let total = obj
                .get("manifest_member_count")
                .and_then(Value::as_u64)
                .unwrap_or(u64::MAX);
            let coc_count = obj
                .get("coc_participant_count")
                .and_then(Value::as_u64)
                .unwrap_or(u64::MAX);
            let local_count = obj
                .get("owner_local_admission_count")
                .and_then(Value::as_u64)
                .unwrap_or(u64::MAX);
            if coc_count.checked_add(local_count) != Some(total) {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "manifest_member_count_sum",
                    detail: format!(
                        "manifest_member_count ({total}) != coc_participant_count ({coc_count}) + owner_local_admission_count ({local_count})"
                    ),
                });
            }
            let members = obj
                .get("manifest_members")
                .and_then(Value::as_array)
                .ok_or_else(|| SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "manifest_members_cardinality",
                    detail: "manifest_members must be an array".to_owned(),
                })?;
            if members.len() as u64 != total {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "manifest_members_cardinality",
                    detail: format!(
                        "manifest_members.len() ({}) != manifest_member_count ({total})",
                        members.len()
                    ),
                });
            }
            let mut seen_keys = BTreeSet::new();
            let mut observed_coc = 0u64;
            let mut observed_local = 0u64;
            for (idx, member) in members.iter().enumerate() {
                let m = member.as_object().ok_or_else(|| {
                    SemanticValidationError::SemanticInvariantViolation {
                        message_type: mt,
                        invariant: "manifest_member_unique_key",
                        detail: format!("manifest_members[{idx}] must be an object"),
                    }
                })?;
                let kind = m.get("member_kind").and_then(Value::as_str).unwrap_or("");
                let key = match kind {
                    "COC_PARTICIPANT" => {
                        observed_coc += 1;
                        let intent = m
                            .get("participant_intent_ref")
                            .and_then(Value::as_str)
                            .unwrap_or("");
                        format!("COC:{intent}")
                    }
                    "OWNER_LOCAL_ADMISSION" => {
                        observed_local += 1;
                        let ok = m.get("owner_kind").and_then(Value::as_str).unwrap_or("");
                        let adm = m
                            .get("owner_admission_ref")
                            .and_then(Value::as_str)
                            .unwrap_or("");
                        format!("LOCAL:{ok}:{adm}")
                    }
                    other => {
                        return Err(SemanticValidationError::SemanticInvariantViolation {
                            message_type: mt,
                            invariant: "manifest_member_kind",
                            detail: format!("unexpected member_kind {other:?}"),
                        });
                    }
                };
                if !seen_keys.insert(key.clone()) {
                    return Err(SemanticValidationError::SemanticInvariantViolation {
                        message_type: mt,
                        invariant: "manifest_member_unique_key",
                        detail: format!("duplicate manifest member key {key}"),
                    });
                }
            }
            if observed_coc != coc_count || observed_local != local_count {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "manifest_member_classification_counts",
                    detail: format!(
                        "observed (coc={observed_coc}, local={observed_local}) != declared (coc={coc_count}, local={local_count})"
                    ),
                });
            }
            let roots = obj
                .get("owner_snapshot_roots")
                .and_then(Value::as_object)
                .ok_or_else(|| SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "owner_snapshot_roots_complete",
                    detail: "owner_snapshot_roots must be an object".to_owned(),
                })?;
            for owner_key in ["I", "D", "C"] {
                if !roots.contains_key(owner_key) {
                    return Err(SemanticValidationError::SemanticInvariantViolation {
                        message_type: mt,
                        invariant: "owner_snapshot_roots_complete",
                        detail: format!("owner_snapshot_roots missing {owner_key}"),
                    });
                }
            }
            checked.push("manifest_member_classification_counts");
            checked.push("manifest_member_unique_key");
            checked.push("owner_snapshot_roots_complete");
        }
        "OWNER_LOCAL_PENDING_GATE" => {
            let owner_kind = obj.get("owner_kind").and_then(Value::as_str).unwrap_or("");
            let owner_authority = obj
                .get("owner_authority")
                .and_then(Value::as_str)
                .unwrap_or("");
            if !["I", "D", "C"].contains(&owner_kind) || owner_authority != owner_kind {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "owner_kind_matches_owner_authority",
                    detail: format!(
                        "owner_kind ({owner_kind}) must match owner_authority ({owner_authority})"
                    ),
                });
            }
            checked.push("owner_kind_matches_owner_authority");
        }
        "OWNER_LOCAL_GATE_RELEASE" => {
            let owner_kind = obj.get("owner_kind").and_then(Value::as_str).unwrap_or("");
            let owner_authority = obj
                .get("owner_authority")
                .and_then(Value::as_str)
                .unwrap_or("");
            if !["I", "D", "C"].contains(&owner_kind) || owner_authority != owner_kind {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "owner_kind_matches_owner_authority",
                    detail: format!(
                        "owner_kind ({owner_kind}) must match owner_authority ({owner_authority})"
                    ),
                });
            }
            if obj.get("release_type").and_then(Value::as_str)
                != Some("OUTAGE_ADMISSION_RELEASE_ONLY")
            {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "release_type_const",
                    detail: "release_type must be OUTAGE_ADMISSION_RELEASE_ONLY".to_owned(),
                });
            }
            let hw = obj.get("owner_specific_high_waters").ok_or_else(|| {
                SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "owner_specific_high_waters_shape",
                    detail: "missing owner_specific_high_waters".to_owned(),
                }
            })?;
            check_owner_specific_high_waters(mt, owner_kind, hw, "release")?;
            checked.push("owner_kind_matches_owner_authority");
            checked.push("owner_specific_high_waters_shape");
        }
        "RECOVERY_EPOCH_COMPLETED" => {
            if obj.get("owner_authority").and_then(Value::as_str) != Some("COC") {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "owner_authority_is_coc",
                    detail: "RECOVERY_EPOCH_COMPLETED requires owner_authority == COC".to_owned(),
                });
            }
            let refs = obj
                .get("owner_release_refs")
                .and_then(Value::as_array)
                .ok_or_else(|| SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "owner_release_refs_unique",
                    detail: "owner_release_refs must be an array".to_owned(),
                })?;
            let mut seen = BTreeSet::new();
            for item in refs {
                let s = item.as_str().unwrap_or("");
                if s.is_empty() || !seen.insert(s) {
                    return Err(SemanticValidationError::SemanticInvariantViolation {
                        message_type: mt,
                        invariant: "owner_release_refs_unique",
                        detail: format!("duplicate or empty owner_release_ref: {s:?}"),
                    });
                }
            }
            if seen.is_empty() {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "owner_release_refs_non_empty",
                    detail: "owner_release_refs must not be empty".to_owned(),
                });
            }
            checked.push("owner_release_refs_unique");
        }
        "JF10_PREPARE_INTENT_REGISTERED" => {
            if obj.get("owner_authority").and_then(Value::as_str) != Some("COC") {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "owner_authority_is_coc",
                    detail: "JF10_PREPARE_INTENT_REGISTERED requires owner_authority == COC"
                        .to_owned(),
                });
            }
            if let Some(gen) = obj
                .get("prepare_attempt_generation")
                .and_then(Value::as_u64)
            {
                if gen < 1 {
                    return Err(SemanticValidationError::SemanticInvariantViolation {
                        message_type: mt,
                        invariant: "prepare_attempt_generation_positive",
                        detail: "prepare_attempt_generation must be >= 1".to_owned(),
                    });
                }
            }
            checked.push("jf10_prepare_intent_invariants");
        }
        "JF10_PREPARED_PARTICIPANT_REGISTERED" => {
            if obj.get("owner_authority").and_then(Value::as_str) != Some("COC") {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "owner_authority_is_coc",
                    detail: "JF10_PREPARED_PARTICIPANT_REGISTERED requires owner_authority == COC"
                        .to_owned(),
                });
            }
            checked.push("jf10_prepared_participant_invariants");
        }
        "JF10_I_TERMINAL_DECISION_OBSERVED" => {
            if obj.get("owner_authority").and_then(Value::as_str) != Some("COC") {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "owner_authority_is_coc",
                    detail: "JF10_I_TERMINAL_DECISION_OBSERVED requires owner_authority == COC"
                        .to_owned(),
                });
            }
            if obj.get("i_terminal_outcome").and_then(Value::as_str) == Some("COMMIT_WON")
                && obj
                    .get("receipt_consumption_proof_ref")
                    .and_then(Value::as_str)
                    .is_none_or(str::is_empty)
            {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "commit_won_requires_receipt_consumption",
                    detail: "COMMIT_WON requires non-empty receipt_consumption_proof_ref"
                        .to_owned(),
                });
            }
            checked.push("jf10_i_terminal_decision_invariants");
        }
        "JF10_STORAGE_PARTICIPANT_RESOLVED" => {
            if obj.get("owner_authority").and_then(Value::as_str) != Some("COC") {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "owner_authority_is_coc",
                    detail: "JF10_STORAGE_PARTICIPANT_RESOLVED requires owner_authority == COC"
                        .to_owned(),
                });
            }
            let outcome = obj
                .get("storage_resolution_outcome")
                .and_then(Value::as_str)
                .unwrap_or("");
            match outcome {
                "COMMITTED" => {
                    if obj
                        .get("publication_receipt_ref")
                        .and_then(Value::as_str)
                        .is_none_or(str::is_empty)
                        || obj.contains_key("nonpublication_proof_ref")
                    {
                        return Err(SemanticValidationError::SemanticInvariantViolation {
                            message_type: mt,
                            invariant: "committed_requires_publication_receipt",
                            detail: "COMMITTED requires publication_receipt_ref and forbids nonpublication_proof_ref".to_owned(),
                        });
                    }
                }
                "ROLLED_BACK" => {
                    if obj
                        .get("nonpublication_proof_ref")
                        .and_then(Value::as_str)
                        .is_none_or(str::is_empty)
                        || obj.contains_key("publication_receipt_ref")
                    {
                        return Err(SemanticValidationError::SemanticInvariantViolation {
                            message_type: mt,
                            invariant: "rolled_back_requires_nonpublication_proof",
                            detail: "ROLLED_BACK requires nonpublication_proof_ref and forbids publication_receipt_ref".to_owned(),
                        });
                    }
                }
                _ => {}
            }
            checked.push("jf10_storage_resolution_outcome_binding");
        }
        "JF10_BRIDGE_RECONCILIATION_RECORDED" => {
            if obj.get("owner_authority").and_then(Value::as_str) != Some("COC") {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "owner_authority_is_coc",
                    detail: "JF10_BRIDGE_RECONCILIATION_RECORDED requires owner_authority == COC"
                        .to_owned(),
                });
            }
            if obj.get("reconciliation_state").and_then(Value::as_str)
                == Some("RECONCILED_TERMINAL")
            {
                for req_ref in [
                    "i_terminal_decision_ref",
                    "storage_resolution_proof_ref",
                    "d_barrier_evidence_ref",
                    "c_provider_outcome_ref",
                ] {
                    if obj
                        .get(req_ref)
                        .and_then(Value::as_str)
                        .is_none_or(str::is_empty)
                    {
                        return Err(SemanticValidationError::SemanticInvariantViolation {
                            message_type: mt,
                            invariant: "reconciled_terminal_requires_all_authority_refs",
                            detail: format!("RECONCILED_TERMINAL requires non-empty {req_ref}"),
                        });
                    }
                }
            }
            checked.push("jf10_bridge_reconciliation_invariants");
        }
        "C_PROVIDER_OUTCOME_RECORDED" => {
            if obj.get("owner_authority").and_then(Value::as_str) != Some("C") {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "owner_authority_is_c",
                    detail: "C_PROVIDER_OUTCOME_RECORDED requires owner_authority == C".to_owned(),
                });
            }
            let seq = obj
                .get("owner_local_sequence")
                .and_then(Value::as_str)
                .and_then(|s| s.parse::<u128>().ok());
            let hw = obj
                .get("owner_high_water")
                .and_then(Value::as_str)
                .and_then(|s| s.parse::<u128>().ok());
            match (seq, hw) {
                (Some(s), Some(h)) if s <= h => {}
                _ => {
                    return Err(SemanticValidationError::SemanticInvariantViolation {
                        message_type: mt,
                        invariant: "owner_local_sequence_le_high_water",
                        detail: "owner_local_sequence must be <= owner_high_water".to_owned(),
                    });
                }
            }
            let intent_is_null = obj
                .get("coc_participant_intent_ref")
                .is_none_or(Value::is_null);
            let res_present = obj
                .get("participant_reservation_ref")
                .and_then(Value::as_str)
                .is_some_and(|s| !s.is_empty());
            let absence_present = obj
                .get("coc_absence_reason")
                .and_then(Value::as_str)
                .is_some_and(|s| !s.is_empty());
            if intent_is_null {
                if res_present || !absence_present {
                    return Err(SemanticValidationError::SemanticInvariantViolation {
                        message_type: mt,
                        invariant: "coc_intent_absence_binding",
                        detail: "null coc_participant_intent_ref requires null reservation and non-empty coc_absence_reason".to_owned(),
                    });
                }
            } else if !res_present || absence_present {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: mt,
                    invariant: "coc_intent_presence_binding",
                    detail: "non-null coc_participant_intent_ref requires non-empty participant_reservation_ref and no coc_absence_reason".to_owned(),
                });
            }
            checked.push("c_provider_outcome_sequence_and_coc_binding");
        }
        _ => {}
    }

    Ok(SemanticValidationReport {
        message_type: mt,
        family: MessageFamily::Unified1217,
        local_semantics_valid: true,
        external_authority_status: ExternalAuthorityStatus::Unknown,
        checked_invariants: checked,
    })
}
