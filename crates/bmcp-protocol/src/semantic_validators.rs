//! Complete deterministic semantic validators for all 22 BMCP message types:
//! - 11 Unified 1.2.17 messages (`validate_unified_1_2_17_semantics`)
//! - 11 Legacy messages (`validate_legacy_message_semantics`, including
//!   `APPLIED_DELIVERY_EVIDENCE_RECORDED`, `Storage.PreparedParticipantReceipt`,
//!   and the 9 previously `RootDiscriminatorOnly` legacy message types).
//!
//! External cryptographic signature verification, quorum proofs, and live-ledger
//! currentness checks are never fabricated here; every report explicitly records
//! `ExternalAuthorityStatus::Unknown` when external verifiers are absent.

use crate::owner_admission_entry::{validate_owner_admission_entry, OwnerAdmissionEntryError};
use crate::phase1_nfc_digest::{verify_value_phase1_nfc, Phase1CanonicalError};
use crate::unified_1_2_17::{validate_unified_1_2_17_envelope_report, Unified1217Error};
use crate::validate::EvidenceError;
use crate::{BMCP_SCHEMA_ARTIFACT_REVISION, BMCP_WIRE_SCHEMA_VERSION};
use serde_json::{Map, Value};
use std::collections::BTreeSet;
use std::fmt;

/// Honest boundary for external authority checks (signatures, quorum, live currentness).
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ExternalAuthorityStatus {
    /// Local deterministic schema + cross-field + Phase 1 NFC checks passed,
    /// while external authority verifiers were not supplied.
    Unknown,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum MessageFamily {
    Unified1217,
    AppliedDeliveryEvidence100,
    RecoveryCutoff105,
    AppliedAck111,
    RecoveryJoin102,
    StorageProof100,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct SemanticValidationReport {
    pub message_type: &'static str,
    pub family: MessageFamily,
    pub local_semantics_valid: bool,
    pub external_authority_status: ExternalAuthorityStatus,
    pub checked_invariants: Vec<&'static str>,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum SemanticValidationError {
    RootNotObject,
    MissingMessageType,
    MessageTypeNotString,
    UnknownMessageType(String),
    UnifiedEnvelope(Unified1217Error),
    Evidence(EvidenceError),
    OwnerAdmissionEntry(OwnerAdmissionEntryError),
    Phase1Nfc(Phase1CanonicalError),
    MissingField {
        message_type: &'static str,
        field: String,
    },
    UnknownField {
        message_type: &'static str,
        field: String,
    },
    ForbiddenField {
        message_type: &'static str,
        field: String,
    },
    InvalidField {
        message_type: &'static str,
        field: String,
        reason: String,
    },
    SemanticInvariantViolation {
        message_type: &'static str,
        invariant: &'static str,
        detail: String,
    },
}

impl fmt::Display for SemanticValidationError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::RootNotObject => write!(f, "root JSON value must be an object"),
            Self::MissingMessageType => write!(f, "missing root message_type"),
            Self::MessageTypeNotString => write!(f, "root message_type must be a string"),
            Self::UnknownMessageType(mt) => write!(f, "unknown message_type: {mt}"),
            Self::UnifiedEnvelope(e) => write!(f, "unified 1.2.17 envelope error: {e}"),
            Self::Evidence(e) => write!(f, "evidence/storage error: {e:?}"),
            Self::OwnerAdmissionEntry(e) => write!(f, "owner_admission_entry error: {e:?}"),
            Self::Phase1Nfc(e) => write!(f, "phase1 NFC error: {e}"),
            Self::MissingField {
                message_type,
                field,
            } => write!(f, "{message_type}: missing required field {field}"),
            Self::UnknownField {
                message_type,
                field,
            } => write!(f, "{message_type}: unknown field {field}"),
            Self::ForbiddenField {
                message_type,
                field,
            } => write!(f, "{message_type}: forbidden field {field}"),
            Self::InvalidField {
                message_type,
                field,
                reason,
            } => write!(f, "{message_type}: invalid field {field}: {reason}"),
            Self::SemanticInvariantViolation {
                message_type,
                invariant,
                detail,
            } => write!(f, "{message_type}: invariant {invariant} violated: {detail}"),
        }
    }
}

impl std::error::Error for SemanticValidationError {}

fn is_hex64(s: &str) -> bool {
    s.len() == 64
        && s.bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

fn is_canonical_decimal(s: &str) -> bool {
    s == "0"
        || (!s.is_empty()
            && !s.starts_with('0')
            && s.bytes().all(|b| b.is_ascii_digit()))
}

fn is_recovery_ref(s: &str) -> bool {
    !s.is_empty()
        && s.len() <= 512
        && s.bytes().next().is_some_and(|b| b.is_ascii_alphabetic())
        && s.bytes()
            .all(|b| b.is_ascii_alphanumeric() || b"._:/-".contains(&b))
}

fn is_opaque_ref(s: &str) -> bool {
    !s.is_empty() && s.len() <= 512
}

fn is_gid(s: &str) -> bool {
    !s.is_empty()
        && s.len() <= 200
        && s.bytes()
            .all(|b| b.is_ascii_alphanumeric() || b == b'_' || b == b'-')
}

fn is_lsn(s: &str) -> bool {
    let bytes = s.as_bytes();
    (3..=32).contains(&bytes.len())
        && bytes.iter().filter(|&&b| b == b'/').count() == 1
        && bytes
            .iter()
            .all(|&b| b == b'/' || b.is_ascii_digit() || (b'A'..=b'F').contains(&b))
        && bytes.first() != Some(&b'/')
        && bytes.last() != Some(&b'/')
}

fn is_digit_string(s: &str, max_len: usize) -> bool {
    !s.is_empty() && s.len() <= max_len && s.bytes().all(|b| b.is_ascii_digit())
}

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
    let obj = hw.as_object().ok_or_else(|| {
        SemanticValidationError::SemanticInvariantViolation {
            message_type,
            invariant: "owner_specific_high_waters_shape",
            detail: format!("{context}: owner_specific_high_waters must be an object"),
        }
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

    // Dual version axis invariant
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

    // Full-document Phase 1 NFC verification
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
                        detail: format!("owner_snapshots[{owner_key}] missing owner_specific_high_waters"),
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
            let owner_kind = obj
                .get("owner_kind")
                .and_then(Value::as_str)
                .unwrap_or("");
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
            let owner_kind = obj
                .get("owner_kind")
                .and_then(Value::as_str)
                .unwrap_or("");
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
            if let Some(gen) = obj.get("prepare_attempt_generation").and_then(Value::as_u64) {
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
                    detail:
                        "JF10_PREPARED_PARTICIPANT_REGISTERED requires owner_authority == COC"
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
                    detail:
                        "JF10_BRIDGE_RECONCILIATION_RECORDED requires owner_authority == COC"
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

// ---------------------------------------------------------------------------
// Legacy 4 Schema Families + AppliedDeliveryEvidence + PreparedParticipantReceipt
// ---------------------------------------------------------------------------

fn reject_unknown(
    mt: &'static str,
    obj: &Map<String, Value>,
    allowed: &[&str],
) -> Result<(), SemanticValidationError> {
    for key in obj.keys() {
        if !allowed.contains(&key.as_str()) {
            return Err(SemanticValidationError::UnknownField {
                message_type: mt,
                field: key.clone(),
            });
        }
    }
    Ok(())
}

fn require_keys(
    mt: &'static str,
    obj: &Map<String, Value>,
    required: &[&str],
) -> Result<(), SemanticValidationError> {
    for &field in required {
        if !obj.contains_key(field) {
            return Err(SemanticValidationError::MissingField {
                message_type: mt,
                field: field.to_owned(),
            });
        }
    }
    Ok(())
}

fn req_str<'a>(
    mt: &'static str,
    obj: &'a Map<String, Value>,
    field: &str,
) -> Result<&'a str, SemanticValidationError> {
    obj.get(field)
        .and_then(Value::as_str)
        .filter(|s| !s.is_empty())
        .ok_or_else(|| SemanticValidationError::InvalidField {
            message_type: mt,
            field: field.to_owned(),
            reason: "expected non-empty string".to_owned(),
        })
}

fn req_const(
    mt: &'static str,
    obj: &Map<String, Value>,
    field: &str,
    expected: &str,
) -> Result<(), SemanticValidationError> {
    let actual = req_str(mt, obj, field)?;
    if actual != expected {
        return Err(SemanticValidationError::InvalidField {
            message_type: mt,
            field: field.to_owned(),
            reason: format!("expected {expected:?}, got {actual:?}"),
        });
    }
    Ok(())
}

fn req_enum<'a>(
    mt: &'static str,
    obj: &'a Map<String, Value>,
    field: &str,
    allowed: &[&str],
) -> Result<&'a str, SemanticValidationError> {
    let actual = req_str(mt, obj, field)?;
    if !allowed.contains(&actual) {
        return Err(SemanticValidationError::InvalidField {
            message_type: mt,
            field: field.to_owned(),
            reason: format!("value {actual:?} not in {allowed:?}"),
        });
    }
    Ok(actual)
}

fn req_hex64(
    mt: &'static str,
    obj: &Map<String, Value>,
    field: &str,
) -> Result<(), SemanticValidationError> {
    let actual = req_str(mt, obj, field)?;
    if !is_hex64(actual) {
        return Err(SemanticValidationError::InvalidField {
            message_type: mt,
            field: field.to_owned(),
            reason: "expected 64 lowercase hex chars".to_owned(),
        });
    }
    Ok(())
}

fn req_counter(
    mt: &'static str,
    obj: &Map<String, Value>,
    field: &str,
) -> Result<(), SemanticValidationError> {
    let actual = req_str(mt, obj, field)?;
    if !is_canonical_decimal(actual) {
        return Err(SemanticValidationError::InvalidField {
            message_type: mt,
            field: field.to_owned(),
            reason: "expected canonical unsigned decimal string".to_owned(),
        });
    }
    Ok(())
}

fn req_recovery_ref(
    mt: &'static str,
    obj: &Map<String, Value>,
    field: &str,
) -> Result<(), SemanticValidationError> {
    let actual = req_str(mt, obj, field)?;
    if !is_recovery_ref(actual) {
        return Err(SemanticValidationError::InvalidField {
            message_type: mt,
            field: field.to_owned(),
            reason: "invalid recovery ref".to_owned(),
        });
    }
    Ok(())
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
        .ok_or_else(|| SemanticValidationError::InvalidField {
            message_type: mt,
            field: "envelope".to_owned(),
            reason: "envelope must be an object".to_owned(),
        })?;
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
        return Err(SemanticValidationError::SemanticInvariantViolation {
            message_type: mt,
            invariant: label,
            detail: format!("array length ({actual_len}) != declared count ({count})"),
        });
    }
    if status == "COMPLETE_EMPTY" && count != 0 {
        return Err(SemanticValidationError::SemanticInvariantViolation {
            message_type: mt,
            invariant: label,
            detail: format!("COMPLETE_EMPTY requires count == 0, got {count}"),
        });
    }
    if status == "COMPLETE_NON_EMPTY" && count == 0 {
        return Err(SemanticValidationError::SemanticInvariantViolation {
            message_type: mt,
            invariant: label,
            detail: "COMPLETE_NON_EMPTY requires count > 0".to_owned(),
        });
    }
    Ok(())
}

fn validate_coc_participant_manifest_105(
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
        .ok_or_else(|| SemanticValidationError::InvalidField {
            message_type: MT,
            field: "participant_count".to_owned(),
            reason: "expected non-negative integer".to_owned(),
        })?;
    let entries = obj
        .get("participant_entries")
        .and_then(Value::as_array)
        .ok_or_else(|| SemanticValidationError::InvalidField {
            message_type: MT,
            field: "participant_entries".to_owned(),
            reason: "expected array".to_owned(),
        })?;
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

fn validate_owner_admission_snapshot_attestation_105(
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
    let req_status = req_enum(MT, obj, "request_enumeration_status", statuses)?;
    let req_count = obj
        .get("request_member_count")
        .and_then(Value::as_u64)
        .ok_or_else(|| SemanticValidationError::InvalidField {
            message_type: MT,
            field: "request_member_count".to_owned(),
            reason: "expected non-negative integer".to_owned(),
        })?;
    let req_members = obj
        .get("request_members")
        .and_then(Value::as_array)
        .ok_or_else(|| SemanticValidationError::InvalidField {
            message_type: MT,
            field: "request_members".to_owned(),
            reason: "expected array".to_owned(),
        })?;
    validate_enumeration_status_cardinality(
        MT,
        req_status,
        req_count,
        req_members.len(),
        "request_member_cardinality",
    )?;
    let adm_status = req_enum(MT, obj, "admission_enumeration_status", statuses)?;
    let adm_count = obj
        .get("admission_member_count")
        .and_then(Value::as_u64)
        .ok_or_else(|| SemanticValidationError::InvalidField {
            message_type: MT,
            field: "admission_member_count".to_owned(),
            reason: "expected non-negative integer".to_owned(),
        })?;
    let adm_members = obj
        .get("admission_members")
        .and_then(Value::as_array)
        .ok_or_else(|| SemanticValidationError::InvalidField {
            message_type: MT,
            field: "admission_members".to_owned(),
            reason: "expected array".to_owned(),
        })?;
    validate_enumeration_status_cardinality(
        MT,
        adm_status,
        adm_count,
        adm_members.len(),
        "admission_member_cardinality",
    )?;
    let shw = obj["secondary_high_waters"]
        .as_object()
        .ok_or_else(|| SemanticValidationError::InvalidField {
            message_type: MT,
            field: "secondary_high_waters".to_owned(),
            reason: "expected object".to_owned(),
        })?;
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

fn validate_recovery_cutoff_batch_105(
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
        .ok_or_else(|| SemanticValidationError::InvalidField {
            message_type: MT,
            field: "owner_snapshot_refs".to_owned(),
            reason: "expected object".to_owned(),
        })?;
    let digests = obj
        .get("owner_snapshot_digests")
        .and_then(Value::as_object)
        .ok_or_else(|| SemanticValidationError::InvalidField {
            message_type: MT,
            field: "owner_snapshot_digests".to_owned(),
            reason: "expected object".to_owned(),
        })?;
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

fn validate_owner_gate_release_attestation_105(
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

fn validate_i_jf10_terminal_decision_observed_111(
    obj: &Map<String, Value>,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    const MT: &str = "I_JF10_TERMINAL_DECISION_OBSERVED";
    const REQUIRED: &[&str] = &[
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
        "prepared_participant_ref",
        "prepared_transaction_gid",
    ];
    require_keys(MT, obj, REQUIRED)?;
    req_const(MT, obj, "schema_id", "bmcp.applied-ack")?;
    req_const(MT, obj, "schema_version", "1.1.1")?;
    req_const(MT, obj, "message_type", MT)?;
    req_const(MT, obj, "causal_order_profile_ref", "CausalOrderProfile/1.0")?;
    req_const(MT, obj, "digest_algorithm", "SHA-256")?;
    for f in [
        "payload_digest",
        "request_digest",
        "participant_digest",
        "i_decision_digest",
    ] {
        req_hex64(MT, obj, f)?;
    }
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
    if !is_gid(req_str(MT, obj, "prepared_transaction_gid")?) {
        return Err(SemanticValidationError::InvalidField {
            message_type: MT,
            field: "prepared_transaction_gid".to_owned(),
            reason: "invalid prepared_transaction_gid".to_owned(),
        });
    }
    if rev_state == "PRESENT" {
        let _ = req_str(MT, obj, "i_revocation_request_ref")?;
        let _ = req_str(MT, obj, "i_revocation_cutoff_proof_ref")?;
    } else {
        for forbidden in ["i_revocation_request_ref", "i_revocation_cutoff_proof_ref"] {
            if obj.contains_key(forbidden) {
                return Err(SemanticValidationError::ForbiddenField {
                    message_type: MT,
                    field: forbidden.to_owned(),
                });
            }
        }
    }
    Ok(SemanticValidationReport {
        message_type: MT,
        family: MessageFamily::AppliedAck111,
        local_semantics_valid: true,
        external_authority_status: ExternalAuthorityStatus::Unknown,
        checked_invariants: vec![
            "applied_ack_1_1_1_schema",
            "phase1_nfc_strict",
            "revocation_request_state_conditional",
        ],
    })
}

fn validate_storage_jf10_participant_resolved_111(
    obj: &Map<String, Value>,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    const MT: &str = "STORAGE_JF10_PARTICIPANT_RESOLVED";
    const REQUIRED: &[&str] = &[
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
        "prepared_participant_ref",
        "prepared_transaction_gid",
        "engine_native_transaction_xid_ref",
        "postgres_system_identifier",
        "target_database_oid",
        "prepare_timeline",
        "prepare_lsn",
        "storage_signer_key_version",
    ];
    require_keys(MT, obj, REQUIRED)?;
    req_const(MT, obj, "schema_id", "bmcp.applied-ack")?;
    req_const(MT, obj, "schema_version", "1.1.1")?;
    req_const(MT, obj, "message_type", MT)?;
    req_const(MT, obj, "causal_order_profile_ref", "CausalOrderProfile/1.0")?;
    req_const(MT, obj, "digest_algorithm", "SHA-256")?;
    req_const(MT, obj, "storage_lock_release_state", "RELEASED_AFTER_TERMINAL")?;
    for f in [
        "payload_digest",
        "request_digest",
        "participant_digest",
        "storage_resolution_digest",
        "coc_observation_entry_digest",
    ] {
        req_hex64(MT, obj, f)?;
    }
    if !is_gid(req_str(MT, obj, "prepared_transaction_gid")?) {
        return Err(SemanticValidationError::InvalidField {
            message_type: MT,
            field: "prepared_transaction_gid".to_owned(),
            reason: "invalid GID".to_owned(),
        });
    }
    if !is_digit_string(req_str(MT, obj, "postgres_system_identifier")?, 20) {
        return Err(SemanticValidationError::InvalidField {
            message_type: MT,
            field: "postgres_system_identifier".to_owned(),
            reason: "expected 1..=20 ASCII digits".to_owned(),
        });
    }
    if !is_digit_string(req_str(MT, obj, "target_database_oid")?, 10) {
        return Err(SemanticValidationError::InvalidField {
            message_type: MT,
            field: "target_database_oid".to_owned(),
            reason: "expected 1..=10 ASCII digits".to_owned(),
        });
    }
    if obj
        .get("prepare_timeline")
        .and_then(Value::as_u64)
        .is_none_or(|v| v < 1)
    {
        return Err(SemanticValidationError::InvalidField {
            message_type: MT,
            field: "prepare_timeline".to_owned(),
            reason: "expected integer >= 1".to_owned(),
        });
    }
    if !is_lsn(req_str(MT, obj, "prepare_lsn")?) {
        return Err(SemanticValidationError::InvalidField {
            message_type: MT,
            field: "prepare_lsn".to_owned(),
            reason: "invalid PostgreSQL LSN".to_owned(),
        });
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
            return Err(SemanticValidationError::SemanticInvariantViolation {
                message_type: MT,
                invariant: "committed_visibility_must_be_visible",
                detail: "COMMITTED requires storage_visibility_state == VISIBLE".to_owned(),
            });
        }
        let _ = req_str(MT, obj, "storage_publication_receipt_ref")?;
        let _ = req_str(MT, obj, "visibility_pointer_transaction_ref")?;
        if obj.contains_key("storage_nonpublication_proof_ref") {
            return Err(SemanticValidationError::ForbiddenField {
                message_type: MT,
                field: "storage_nonpublication_proof_ref".to_owned(),
            });
        }
    } else {
        if visibility != "NOT_VISIBLE" {
            return Err(SemanticValidationError::SemanticInvariantViolation {
                message_type: MT,
                invariant: "rolled_back_visibility_must_be_not_visible",
                detail: "ROLLED_BACK requires storage_visibility_state == NOT_VISIBLE".to_owned(),
            });
        }
        let _ = req_str(MT, obj, "storage_nonpublication_proof_ref")?;
        for forbidden in [
            "storage_publication_receipt_ref",
            "visibility_pointer_transaction_ref",
        ] {
            if obj.contains_key(forbidden) {
                return Err(SemanticValidationError::ForbiddenField {
                    message_type: MT,
                    field: forbidden.to_owned(),
                });
            }
        }
    }
    Ok(SemanticValidationReport {
        message_type: MT,
        family: MessageFamily::AppliedAck111,
        local_semantics_valid: true,
        external_authority_status: ExternalAuthorityStatus::Unknown,
        checked_invariants: vec![
            "applied_ack_1_1_1_schema",
            "phase1_nfc_strict",
            "storage_resolution_outcome_and_visibility_binding",
        ],
    })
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
                    return Err(SemanticValidationError::InvalidField {
                        message_type: mt,
                        field: format!("{path}.target_set_digest"),
                        reason: "expected hex64".to_owned(),
                    });
                }
                if !is_hex64(lm) {
                    return Err(SemanticValidationError::InvalidField {
                        message_type: mt,
                        field: format!("{path}.lineage_manifest_digest"),
                        reason: "expected hex64".to_owned(),
                    });
                }
                if ts == lm {
                    return Err(SemanticValidationError::SemanticInvariantViolation {
                        message_type: mt,
                        invariant: "target_set_and_lineage_manifest_digest_non_interchangeable",
                        detail: format!(
                            "{path}: target_set_digest and lineage_manifest_digest belong to distinct digest domains and must not be conflated"
                        ),
                    });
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

fn validate_recovery_join_proof_102(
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
        return Err(SemanticValidationError::InvalidField {
            message_type: MT,
            field: "recovery_round".to_owned(),
            reason: "expected integer >= 1".to_owned(),
        });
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
        .ok_or_else(|| SemanticValidationError::InvalidField {
            message_type: MT,
            field: "owner_snapshots".to_owned(),
            reason: "expected object".to_owned(),
        })?;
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
            return Err(SemanticValidationError::InvalidField {
                message_type: MT,
                field: arr_field.to_owned(),
                reason: "expected array".to_owned(),
            });
        }
    }
    if !obj["coc_prefix"].is_object()
        || !obj["completeness"].is_object()
        || !obj["difference_sets"].is_object()
    {
        return Err(SemanticValidationError::InvalidField {
            message_type: MT,
            field: "coc_prefix/completeness/difference_sets".to_owned(),
            reason: "expected object".to_owned(),
        });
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
    let env = obj["envelope"].as_object().ok_or_else(|| {
        SemanticValidationError::InvalidField {
            message_type: MT,
            field: "envelope".to_owned(),
            reason: "expected object".to_owned(),
        }
    })?;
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

fn validate_storage_resolution_proof_100(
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

    reject_unknown(MT, obj, ROOT_FIELDS)?;
    require_keys(MT, obj, ROOT_FIELDS)?;
    req_const(MT, obj, "schema_id", "bmcp.storage-prepared-participant-proof")?;
    req_const(MT, obj, "schema_version", "1.0.0")?;
    req_const(MT, obj, "message_type", MT)?;
    for f in ["message_id", "message_nonce"] {
        if !is_opaque_ref(req_str(MT, obj, f)?) {
            return Err(SemanticValidationError::InvalidField {
                message_type: MT,
                field: f.to_owned(),
                reason: "invalid opaque ref".to_owned(),
            });
        }
    }

    let env = obj["signature_envelope"]
        .as_object()
        .ok_or_else(|| SemanticValidationError::InvalidField {
            message_type: MT,
            field: "signature_envelope".to_owned(),
            reason: "expected object".to_owned(),
        })?;
    reject_unknown(MT, env, ENVELOPE_FIELDS)?;
    require_keys(MT, env, ENVELOPE_FIELDS)?;
    req_const(MT, env, "schema_version", "1.0.0")?;
    req_const(MT, env, "payload_type", MT)?;
    req_hex64(MT, env, "payload_digest")?;
    let sig = req_str(MT, env, "signature")?;
    if sig.len() > 16384
        || !sig
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b == b'_' || b == b'-')
    {
        return Err(SemanticValidationError::InvalidField {
            message_type: MT,
            field: "signature_envelope.signature".to_owned(),
            reason: "invalid base64url signature".to_owned(),
        });
    }

    let payload = obj["payload"]
        .as_object()
        .ok_or_else(|| SemanticValidationError::InvalidField {
            message_type: MT,
            field: "payload".to_owned(),
            reason: "expected object".to_owned(),
        })?;
    reject_unknown(MT, payload, ALL_PAYLOAD_FIELDS)?;
    require_keys(MT, payload, COMMON_PAYLOAD)?;
    require_keys(MT, payload, RESOLUTION_REQUIRED)?;

    if !is_gid(req_str(MT, payload, "prepared_transaction_gid")?) {
        return Err(SemanticValidationError::InvalidField {
            message_type: MT,
            field: "payload.prepared_transaction_gid".to_owned(),
            reason: "invalid GID".to_owned(),
        });
    }
    if payload
        .get("postgresql_native_xid")
        .and_then(Value::as_u64)
        .is_none_or(|v| v > u32::MAX as u64)
    {
        return Err(SemanticValidationError::InvalidField {
            message_type: MT,
            field: "payload.postgresql_native_xid".to_owned(),
            reason: "expected 0..=u32::MAX".to_owned(),
        });
    }
    if payload
        .get("original_prepare_timeline")
        .and_then(Value::as_u64)
        .is_none_or(|v| v < 1 || v > u32::MAX as u64)
    {
        return Err(SemanticValidationError::InvalidField {
            message_type: MT,
            field: "payload.original_prepare_timeline".to_owned(),
            reason: "expected 1..=u32::MAX".to_owned(),
        });
    }
    for vf in [
        "prepare_attempt_generation",
        "participant_ledger_version",
        "participant_outcome_ledger_version",
    ] {
        if payload
            .get(vf)
            .and_then(Value::as_u64)
            .is_none_or(|v| v < 1 || v > 9_007_199_254_740_991)
        {
            return Err(SemanticValidationError::InvalidField {
                message_type: MT,
                field: format!("payload.{vf}"),
                reason: "expected positive safe integer".to_owned(),
            });
        }
    }
    if !is_digit_string(req_str(MT, payload, "postgresql_system_identifier")?, 20) {
        return Err(SemanticValidationError::InvalidField {
            message_type: MT,
            field: "payload.postgresql_system_identifier".to_owned(),
            reason: "expected 1..=20 digits".to_owned(),
        });
    }
    if !is_digit_string(req_str(MT, payload, "postgresql_database_oid")?, 10) {
        return Err(SemanticValidationError::InvalidField {
            message_type: MT,
            field: "payload.postgresql_database_oid".to_owned(),
            reason: "expected 1..=10 digits".to_owned(),
        });
    }
    if !is_lsn(req_str(MT, payload, "original_prepare_lsn")?) {
        return Err(SemanticValidationError::InvalidField {
            message_type: MT,
            field: "payload.original_prepare_lsn".to_owned(),
            reason: "invalid LSN".to_owned(),
        });
    }
    for df in [
        "request_digest",
        "participant_tuple_digest",
        "coc_prepare_intent_digest",
    ] {
        req_hex64(MT, payload, df)?;
    }

    let _ = req_enum(
        MT,
        payload,
        "authoritative_source_role",
        &[
            "CANONICAL_WRITABLE_PRIMARY",
            "RECOVERY_AUTHORITY",
            "DURABLE_PARTICIPANT_LEDGER",
        ],
    )?;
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

    match outcome {
        "COMMITTED" => {
            const REQ: &[&str] = &[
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
                "visibility_pointer_transaction_ref",
                "publication_receipt_ref",
                "publication_receipt_digest",
                "atomic_publication_transaction_ref",
            ];
            require_keys(MT, payload, REQ)?;
            for df in [
                "commit_authorization_receipt_digest",
                "i_receipt_consumption_digest",
                "i_terminal_proof_digest",
                "publication_receipt_digest",
            ] {
                req_hex64(MT, payload, df)?;
            }
            if i_outcome != "COMMIT_WON"
                || vis != "VISIBLE"
                || lock != "RELEASED_AFTER_TERMINAL"
            {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: MT,
                    invariant: "committed_state_binding",
                    detail: "COMMITTED requires COMMIT_WON, VISIBLE, RELEASED_AFTER_TERMINAL"
                        .to_owned(),
                });
            }
            for forb in ["nonpublication_proof_ref", "unknown_reason_class"] {
                if payload.contains_key(forb) {
                    return Err(SemanticValidationError::ForbiddenField {
                        message_type: MT,
                        field: format!("payload.{forb}"),
                    });
                }
            }
        }
        "ROLLED_BACK" => {
            const REQ: &[&str] = &[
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
                "nonpublication_proof_ref",
            ];
            require_keys(MT, payload, REQ)?;
            for df in [
                "commit_authorization_receipt_digest",
                "i_receipt_consumption_digest",
                "i_terminal_proof_digest",
            ] {
                req_hex64(MT, payload, df)?;
            }
            if !["REVOCATION_WON", "INDETERMINATE_ABORTED"].contains(&i_outcome)
                || vis != "NOT_VISIBLE"
                || lock != "RELEASED_AFTER_TERMINAL"
            {
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: MT,
                    invariant: "rolled_back_state_binding",
                    detail:
                        "ROLLED_BACK requires REVOCATION_WON/INDETERMINATE_ABORTED, NOT_VISIBLE, RELEASED_AFTER_TERMINAL"
                            .to_owned(),
                });
            }
            for forb in [
                "visibility_pointer_transaction_ref",
                "publication_receipt_ref",
                "publication_receipt_digest",
                "atomic_publication_transaction_ref",
                "unknown_reason_class",
            ] {
                if payload.contains_key(forb) {
                    return Err(SemanticValidationError::ForbiddenField {
                        message_type: MT,
                        field: format!("payload.{forb}"),
                    });
                }
            }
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
                return Err(SemanticValidationError::SemanticInvariantViolation {
                    message_type: MT,
                    invariant: "unknown_state_binding",
                    detail: "UNKNOWN requires i_terminal_outcome in UNKNOWN/PENDING, NOT_VISIBLE, RETAINED".to_owned(),
                });
            }
            for forb in [
                "owner_final_gate_participant_ref",
                "i_terminal_proof_ref",
                "i_terminal_proof_digest",
                "visibility_pointer_transaction_ref",
                "publication_receipt_ref",
                "publication_receipt_digest",
                "atomic_publication_transaction_ref",
                "nonpublication_proof_ref",
            ] {
                if payload.contains_key(forb) {
                    return Err(SemanticValidationError::ForbiddenField {
                        message_type: MT,
                        field: format!("payload.{forb}"),
                    });
                }
            }
        }
        _ => unreachable!(),
    }

    let obs = payload
        .get("recovery_observations")
        .and_then(Value::as_array)
        .ok_or_else(|| SemanticValidationError::InvalidField {
            message_type: MT,
            field: "payload.recovery_observations".to_owned(),
            reason: "expected array".to_owned(),
        })?;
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
            SemanticValidationError::InvalidField {
                message_type: MT,
                field: format!("payload.recovery_observations[{idx}]"),
                reason: "expected object".to_owned(),
            }
        })?;
        reject_unknown(MT, o, OBS_FIELDS)?;
        require_keys(MT, o, OBS_FIELDS)?;
        if !is_lsn(req_str(MT, o, "recovery_lsn")?) {
            return Err(SemanticValidationError::InvalidField {
                message_type: MT,
                field: format!("payload.recovery_observations[{idx}].recovery_lsn"),
                reason: "invalid LSN".to_owned(),
            });
        }
        req_hex64(MT, o, "evidence_digest")?;
    }

    Ok(SemanticValidationReport {
        message_type: MT,
        family: MessageFamily::StorageProof100,
        local_semantics_valid: true,
        external_authority_status: ExternalAuthorityStatus::Unknown,
        checked_invariants: vec![
            "storage_proof_1_0_0_schema",
            "phase1_nfc_strict",
            "storage_resolution_outcome_branch_invariants",
        ],
    })
}

/// Validate any of the 11 Legacy BMCP message types (the 9 previously
/// `RootDiscriminatorOnly` messages + `APPLIED_DELIVERY_EVIDENCE_RECORDED`
/// + `Storage.PreparedParticipantReceipt`).
pub fn validate_legacy_message_semantics(
    value: &Value,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    let obj = value
        .as_object()
        .ok_or(SemanticValidationError::RootNotObject)?;
    let mt = obj
        .get("message_type")
        .ok_or(SemanticValidationError::MissingMessageType)?
        .as_str()
        .ok_or(SemanticValidationError::MessageTypeNotString)?;

    // Full-document Phase 1 NFC check for all legacy messages
    verify_value_phase1_nfc(value).map_err(SemanticValidationError::Phase1Nfc)?;

    match mt {
        "APPLIED_DELIVERY_EVIDENCE_RECORDED" => {
            crate::validate::from_strict_value(value).map_err(SemanticValidationError::Evidence)?;
            Ok(SemanticValidationReport {
                message_type: "APPLIED_DELIVERY_EVIDENCE_RECORDED",
                family: MessageFamily::AppliedDeliveryEvidence100,
                local_semantics_valid: true,
                external_authority_status: ExternalAuthorityStatus::Unknown,
                checked_invariants: vec!["applied_delivery_evidence_p0", "phase1_nfc_strict"],
            })
        }
        "OWNER_ADMISSION_ENTRY" => {
            validate_owner_admission_entry(value)
                .map_err(SemanticValidationError::OwnerAdmissionEntry)?;
            Ok(SemanticValidationReport {
                message_type: "OWNER_ADMISSION_ENTRY",
                family: MessageFamily::RecoveryCutoff105,
                local_semantics_valid: true,
                external_authority_status: ExternalAuthorityStatus::Unknown,
                checked_invariants: vec!["owner_admission_entry_1_0_5", "phase1_nfc_strict"],
            })
        }
        "COC_PARTICIPANT_MANIFEST" => validate_coc_participant_manifest_105(obj),
        "OWNER_ADMISSION_SNAPSHOT_ATTESTATION" => {
            validate_owner_admission_snapshot_attestation_105(obj)
        }
        "RECOVERY_CUTOFF_BATCH" => validate_recovery_cutoff_batch_105(obj),
        "OWNER_GATE_RELEASE_ATTESTATION" => validate_owner_gate_release_attestation_105(obj),
        "I_JF10_TERMINAL_DECISION_OBSERVED" => validate_i_jf10_terminal_decision_observed_111(obj),
        "STORAGE_JF10_PARTICIPANT_RESOLVED" => validate_storage_jf10_participant_resolved_111(obj),
        "RECOVERY_JOIN_PROOF" => validate_recovery_join_proof_102(value, obj),
        "Storage.PreparedParticipantReceipt" => {
            crate::validate::validate_storage_receipt_value(value)
                .map_err(SemanticValidationError::Evidence)?;
            Ok(SemanticValidationReport {
                message_type: "Storage.PreparedParticipantReceipt",
                family: MessageFamily::StorageProof100,
                local_semantics_valid: true,
                external_authority_status: ExternalAuthorityStatus::Unknown,
                checked_invariants: vec![
                    "storage_prepared_participant_receipt_1_0_0",
                    "phase1_nfc_strict",
                ],
            })
        }
        "Storage.StorageResolutionProof" => validate_storage_resolution_proof_100(obj),
        other => Err(SemanticValidationError::UnknownMessageType(
            other.to_owned(),
        )),
    }
}

/// Unified semantic validator entrypoint across all 22 BMCP message types.
pub fn validate_any_bmcp_message_semantics(
    value: &Value,
) -> Result<SemanticValidationReport, SemanticValidationError> {
    let obj = value
        .as_object()
        .ok_or(SemanticValidationError::RootNotObject)?;
    let mt = obj
        .get("message_type")
        .ok_or(SemanticValidationError::MissingMessageType)?
        .as_str()
        .ok_or(SemanticValidationError::MessageTypeNotString)?;

    if crate::UNIFIED_1_2_17_MESSAGE_TYPES.contains(&mt) {
        validate_unified_1_2_17_semantics(value)
    } else {
        validate_legacy_message_semantics(value)
    }
}
