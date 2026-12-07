//! Complete deterministic semantic validators for all BMCP message types:
//! - 11 Unified 1.2.17 messages (`validate_unified_1_2_17_semantics`)
//! - 15 Legacy messages across 5 legacy families (`validate_legacy_message_semantics`),
//!   including the 4 overlapping message types (`RECOVERY_EPOCH_COMPLETED` 1.0.5 and
//!   `JF10_PREPARE_INTENT_REGISTERED` / `JF10_PREPARED_PARTICIPANT_REGISTERED` /
//!   `JF10_BRIDGE_RECONCILIATION_RECORDED` 1.1.1).
//!
//! External cryptographic signature verification, quorum proofs, and live-ledger
//! currentness checks are never fabricated here; every report explicitly records
//! `ExternalAuthorityStatus::Unknown` when external verifiers are absent.

mod legacy_jf10;
mod legacy_recovery_cutoff;
mod legacy_recovery_join;
mod legacy_storage;
mod unified;

pub use unified::validate_unified_1_2_17_semantics;

use crate::owner_admission_entry::OwnerAdmissionEntryError;
use crate::phase1_nfc_digest::{verify_value_phase1_nfc, Phase1CanonicalError};
use crate::unified_1_2_17::Unified1217Error;
use crate::validate::EvidenceError;
use serde_json::{Map, Value};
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
            } => write!(
                f,
                "{message_type}: invariant {invariant} violated: {detail}"
            ),
        }
    }
}

impl std::error::Error for SemanticValidationError {}

pub(crate) fn is_hex64(s: &str) -> bool {
    s.len() == 64
        && s.bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

pub(crate) fn is_canonical_decimal(s: &str) -> bool {
    s == "0" || (!s.is_empty() && !s.starts_with('0') && s.bytes().all(|b| b.is_ascii_digit()))
}

pub(crate) fn is_recovery_ref(s: &str) -> bool {
    !s.is_empty()
        && s.len() <= 512
        && s.bytes().next().is_some_and(|b| b.is_ascii_alphabetic())
        && s.bytes()
            .all(|b| b.is_ascii_alphanumeric() || b"._:/-".contains(&b))
}

pub(crate) fn is_opaque_ref(s: &str) -> bool {
    !s.is_empty() && s.len() <= 512
}

pub(crate) fn is_gid(s: &str) -> bool {
    !s.is_empty()
        && s.len() <= 200
        && s.bytes()
            .all(|b| b.is_ascii_alphanumeric() || b == b'_' || b == b'-')
}

pub(crate) fn is_lsn(s: &str) -> bool {
    let bytes = s.as_bytes();
    (3..=32).contains(&bytes.len())
        && bytes.iter().filter(|&&b| b == b'/').count() == 1
        && bytes
            .iter()
            .all(|&b| b == b'/' || b.is_ascii_digit() || (b'A'..=b'F').contains(&b))
        && bytes.first() != Some(&b'/')
        && bytes.last() != Some(&b'/')
}

pub(crate) fn is_digit_string(s: &str, max_len: usize) -> bool {
    !s.is_empty() && s.len() <= max_len && s.bytes().all(|b| b.is_ascii_digit())
}

pub(crate) fn reject_unknown(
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

pub(crate) fn require_keys(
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

pub(crate) fn req_str<'a>(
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

pub(crate) fn req_opaque_ref<'a>(
    mt: &'static str,
    obj: &'a Map<String, Value>,
    field: &str,
) -> Result<&'a str, SemanticValidationError> {
    let actual = req_str(mt, obj, field)?;
    if !is_opaque_ref(actual) {
        return Err(SemanticValidationError::InvalidField {
            message_type: mt,
            field: field.to_owned(),
            reason: "expected opaqueRef string (1..=512 chars)".to_owned(),
        });
    }
    Ok(actual)
}

pub(crate) fn req_const(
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

pub(crate) fn req_enum<'a>(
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

pub(crate) fn req_hex64(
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

pub(crate) fn req_counter(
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

pub(crate) fn req_recovery_ref(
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

pub(crate) fn req_u64_range(
    mt: &'static str,
    obj: &Map<String, Value>,
    field: &str,
    min: u64,
    max: u64,
) -> Result<u64, SemanticValidationError> {
    obj.get(field)
        .and_then(Value::as_u64)
        .filter(|&v| v >= min && v <= max)
        .ok_or_else(|| SemanticValidationError::InvalidField {
            message_type: mt,
            field: field.to_owned(),
            reason: format!("expected integer in {min}..={max}"),
        })
}

/// Validate any Legacy BMCP message across all 5 legacy families (including the
/// 4 legacy message types whose `message_type` names overlap Unified 1.2.17).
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

    verify_value_phase1_nfc(value).map_err(SemanticValidationError::Phase1Nfc)?;

    match mt {
        "APPLIED_DELIVERY_EVIDENCE_RECORDED" => {
            legacy_jf10::validate_applied_delivery_evidence_100(value)
        }
        "OWNER_ADMISSION_ENTRY" => {
            legacy_recovery_cutoff::validate_owner_admission_entry_105(value)
        }
        "COC_PARTICIPANT_MANIFEST" => {
            legacy_recovery_cutoff::validate_coc_participant_manifest_105(obj)
        }
        "OWNER_ADMISSION_SNAPSHOT_ATTESTATION" => {
            legacy_recovery_cutoff::validate_owner_admission_snapshot_attestation_105(obj)
        }
        "RECOVERY_CUTOFF_BATCH" => legacy_recovery_cutoff::validate_recovery_cutoff_batch_105(obj),
        "OWNER_GATE_RELEASE_ATTESTATION" => {
            legacy_recovery_cutoff::validate_owner_gate_release_attestation_105(obj)
        }
        "RECOVERY_EPOCH_COMPLETED" => {
            legacy_recovery_cutoff::validate_recovery_epoch_completed_105(obj)
        }
        "RECOVERY_JOIN_PROOF" => legacy_recovery_join::validate_recovery_join_proof_102(value, obj),
        "JF10_PREPARE_INTENT_REGISTERED" => {
            legacy_jf10::validate_jf10_prepare_intent_registered_111(obj)
        }
        "JF10_PREPARED_PARTICIPANT_REGISTERED" => {
            legacy_jf10::validate_jf10_prepared_participant_registered_111(obj)
        }
        "JF10_BRIDGE_RECONCILIATION_RECORDED" => {
            legacy_jf10::validate_jf10_bridge_reconciliation_recorded_111(obj)
        }
        "I_JF10_TERMINAL_DECISION_OBSERVED" => {
            legacy_jf10::validate_i_jf10_terminal_decision_observed_111(obj)
        }
        "STORAGE_JF10_PARTICIPANT_RESOLVED" => {
            legacy_jf10::validate_storage_jf10_participant_resolved_111(obj)
        }
        "Storage.PreparedParticipantReceipt" => {
            legacy_storage::validate_storage_prepared_participant_receipt_100(value)
        }
        "Storage.StorageResolutionProof" => {
            legacy_storage::validate_storage_resolution_proof_100(obj)
        }
        other => Err(SemanticValidationError::UnknownMessageType(
            other.to_owned(),
        )),
    }
}

/// Unified semantic validator entrypoint across all BMCP message families.
///
/// Routes by `(schema_id, schema_version/schema_artifact_revision, message_type)` so
/// overlapping legacy message types (`RECOVERY_EPOCH_COMPLETED` 1.0.5 and the 3 JF-10
/// 1.1.1 message types) are never misrouted to Unified 1.2.17.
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

    let schema_id = obj.get("schema_id").and_then(Value::as_str);
    let schema_version = obj.get("schema_version").and_then(Value::as_str);
    let schema_artifact_revision = obj.get("schema_artifact_revision").and_then(Value::as_str);

    if schema_id == Some("bmcp.coc-jf10-unified")
        || schema_artifact_revision == Some(crate::BMCP_SCHEMA_ARTIFACT_REVISION)
    {
        return validate_unified_1_2_17_semantics(value);
    }

    let is_legacy_recovery_105 = mt == "RECOVERY_EPOCH_COMPLETED"
        && (schema_id == Some("bmcp.recovery-cutoff")
            || (schema_artifact_revision.is_none() && schema_version == Some("1.0.5")));

    let is_legacy_applied_ack_111 = matches!(
        mt,
        "JF10_PREPARE_INTENT_REGISTERED"
            | "JF10_PREPARED_PARTICIPANT_REGISTERED"
            | "JF10_BRIDGE_RECONCILIATION_RECORDED"
    ) && (schema_id == Some("bmcp.applied-ack")
        || (schema_artifact_revision.is_none() && schema_version == Some("1.1.1")));

    if is_legacy_recovery_105 || is_legacy_applied_ack_111 {
        return validate_legacy_message_semantics(value);
    }

    if crate::UNIFIED_1_2_17_MESSAGE_TYPES.contains(&mt) {
        validate_unified_1_2_17_semantics(value)
    } else {
        validate_legacy_message_semantics(value)
    }
}
