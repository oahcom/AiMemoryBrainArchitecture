//! Internal BMCP coordination contract: root-level message dispatch and
//! unified 1.2.17 / legacy coordination message routing.

use crate::{evidence, storage_receipt, storage_receipt_from_value, strict_json, validate};

/// A message whose discriminator is known, but whose payload has not been
/// validated against its JSON Schema or any message-specific semantic rules.
///
/// The contained value is the complete root JSON object. Its fields are
/// deliberately preserved without applying the APPLIED_DELIVERY_EVIDENCE
/// field allowlist.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct StructurallyUnvalidatedMessage {
    pub message_type: &'static str,
    pub value: serde_json::Value,
}

/// The strongest validation capability established for a dispatched message.
///
/// The three states are mutually exclusive. `StructurallyParsed` means a
/// message-specific structural parser accepted the message; it does not claim
/// complete semantic validation.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum DispatchValidationState {
    /// The message passed its complete message-specific semantic validator.
    SemanticallyValidated,

    /// The message passed its message-specific structural parser, but complete
    /// semantic validation is not established.
    StructurallyParsed,

    /// Only the root `message_type` discriminator was recognized.
    RootDiscriminatorOnly,
}

/// Result of dispatching a strictly parsed BMCP message.
///
/// `AppliedDeliveryEvidenceRecorded` is the only variant backed by complete
/// semantic validation. `StoragePreparedParticipantReceipt` is backed by its
/// message-specific structural parser. Every other variant is an explicitly
/// structurally-unvalidated value.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum DispatchMessage {
    AppliedDeliveryEvidenceRecorded(Box<evidence::AppliedDeliveryEvidence>),

    CocParticipantManifestStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    CocRecoveryCutoffBatchStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    CProviderOutcomeRecordedStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    IJf10TerminalDecisionObservedStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    Jf10BridgeReconciliationRecordedStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    Jf10ITerminalDecisionObservedStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    Jf10PreparedParticipantRegisteredStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    Jf10PrepareIntentRegisteredStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    Jf10StorageParticipantResolvedStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    OwnerAdmissionEntryStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    OwnerAdmissionSnapshotAttestationStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    OwnerGateReleaseAttestationStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    OwnerLocalGateReleaseStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    OwnerLocalPendingGateStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    ParticipantSetReconciliationStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    RecoveryCutoffBatchStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    RecoveryEpochCompletedStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    RecoveryJoinProofStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    StorageJf10ParticipantResolvedStructurallyUnvalidated(StructurallyUnvalidatedMessage),
    // Structural parser exists; complete semantic validation is not claimed.
    StoragePreparedParticipantReceipt(Box<storage_receipt::PreparedParticipantReceipt>),
    StorageStorageResolutionProofStructurallyUnvalidated(StructurallyUnvalidatedMessage),

    /// The complete message passed the unified 1.2.17 envelope validator.
    Unified1217Validated(crate::unified_1_2_17::Unified1217ValidatedMessage),
}

impl DispatchMessage {
    /// Returns the schema-declared discriminator for this result.
    pub const fn message_type(&self) -> &'static str {
        match self {
            Self::AppliedDeliveryEvidenceRecorded(_) => "APPLIED_DELIVERY_EVIDENCE_RECORDED",
            Self::CocParticipantManifestStructurallyUnvalidated(_) => "COC_PARTICIPANT_MANIFEST",
            Self::CocRecoveryCutoffBatchStructurallyUnvalidated(_) => "COC_RECOVERY_CUTOFF_BATCH",
            Self::CProviderOutcomeRecordedStructurallyUnvalidated(_) => {
                "C_PROVIDER_OUTCOME_RECORDED"
            }
            Self::IJf10TerminalDecisionObservedStructurallyUnvalidated(_) => {
                "I_JF10_TERMINAL_DECISION_OBSERVED"
            }
            Self::Jf10BridgeReconciliationRecordedStructurallyUnvalidated(_) => {
                "JF10_BRIDGE_RECONCILIATION_RECORDED"
            }
            Self::Jf10ITerminalDecisionObservedStructurallyUnvalidated(_) => {
                "JF10_I_TERMINAL_DECISION_OBSERVED"
            }
            Self::Jf10PreparedParticipantRegisteredStructurallyUnvalidated(_) => {
                "JF10_PREPARED_PARTICIPANT_REGISTERED"
            }
            Self::Jf10PrepareIntentRegisteredStructurallyUnvalidated(_) => {
                "JF10_PREPARE_INTENT_REGISTERED"
            }
            Self::Jf10StorageParticipantResolvedStructurallyUnvalidated(_) => {
                "JF10_STORAGE_PARTICIPANT_RESOLVED"
            }
            Self::OwnerAdmissionEntryStructurallyUnvalidated(_) => "OWNER_ADMISSION_ENTRY",
            Self::OwnerAdmissionSnapshotAttestationStructurallyUnvalidated(_) => {
                "OWNER_ADMISSION_SNAPSHOT_ATTESTATION"
            }
            Self::OwnerGateReleaseAttestationStructurallyUnvalidated(_) => {
                "OWNER_GATE_RELEASE_ATTESTATION"
            }
            Self::OwnerLocalGateReleaseStructurallyUnvalidated(_) => "OWNER_LOCAL_GATE_RELEASE",
            Self::OwnerLocalPendingGateStructurallyUnvalidated(_) => "OWNER_LOCAL_PENDING_GATE",
            Self::ParticipantSetReconciliationStructurallyUnvalidated(_) => {
                "PARTICIPANT_SET_RECONCILIATION"
            }
            Self::RecoveryCutoffBatchStructurallyUnvalidated(_) => "RECOVERY_CUTOFF_BATCH",
            Self::RecoveryEpochCompletedStructurallyUnvalidated(_) => "RECOVERY_EPOCH_COMPLETED",
            Self::RecoveryJoinProofStructurallyUnvalidated(_) => "RECOVERY_JOIN_PROOF",
            Self::StorageJf10ParticipantResolvedStructurallyUnvalidated(_) => {
                "STORAGE_JF10_PARTICIPANT_RESOLVED"
            }
            Self::StoragePreparedParticipantReceipt(_) => "Storage.PreparedParticipantReceipt",
            Self::StorageStorageResolutionProofStructurallyUnvalidated(_) => {
                "Storage.StorageResolutionProof"
            }
            Self::Unified1217Validated(message) => message.branch.message_type,
        }
    }

    /// Reports the strongest validation capability established for this message.
    pub const fn validation_state(&self) -> DispatchValidationState {
        match self {
            Self::AppliedDeliveryEvidenceRecorded(_) => {
                DispatchValidationState::SemanticallyValidated
            }

            Self::Unified1217Validated(_) => DispatchValidationState::SemanticallyValidated,

            Self::StoragePreparedParticipantReceipt(_) => {
                DispatchValidationState::StructurallyParsed
            }

            _ => DispatchValidationState::RootDiscriminatorOnly,
        }
    }

    /// True only when the message has received no message-specific structural
    /// or semantic validation.
    ///
    /// A `false` result does not imply semantic validation. Use
    /// [`Self::validation_state`] to distinguish structural parsing from
    /// complete semantic validation.
    pub const fn is_structurally_unvalidated(&self) -> bool {
        matches!(
            self.validation_state(),
            DispatchValidationState::RootDiscriminatorOnly
        )
    }
}

/// Errors produced while strictly parsing and dispatching a BMCP message.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum DispatchError {
    InvalidJson(strict_json::StrictJsonError),
    RootNotObject,
    MissingMessageType,
    MessageTypeNotString,
    UnknownMessageType(String),
    InvalidEvidence(validate::EvidenceError),
    InvalidStorageReceipt(validate::EvidenceError),
    InvalidUnified1217(crate::unified_1_2_17::Unified1217Error),
}

/// Message types dispatched through the unified 1.2.17 validator.
pub const UNIFIED_1_2_17_MESSAGE_TYPES: &[&str] = &[
    "COC_RECOVERY_CUTOFF_BATCH",
    "PARTICIPANT_SET_RECONCILIATION",
    "OWNER_LOCAL_PENDING_GATE",
    "OWNER_LOCAL_GATE_RELEASE",
    "RECOVERY_EPOCH_COMPLETED",
    "JF10_PREPARE_INTENT_REGISTERED",
    "JF10_PREPARED_PARTICIPANT_REGISTERED",
    "JF10_I_TERMINAL_DECISION_OBSERVED",
    "JF10_STORAGE_PARTICIPANT_RESOLVED",
    "JF10_BRIDGE_RECONCILIATION_RECORDED",
    "C_PROVIDER_OUTCOME_RECORDED",
];

/// Message types retaining their pre-existing dispatch paths.
pub const LEGACY_DISPATCH_MESSAGE_TYPES: &[&str] = &[
    "APPLIED_DELIVERY_EVIDENCE_RECORDED",
    "COC_PARTICIPANT_MANIFEST",
    "I_JF10_TERMINAL_DECISION_OBSERVED",
    "OWNER_ADMISSION_ENTRY",
    "OWNER_ADMISSION_SNAPSHOT_ATTESTATION",
    "OWNER_GATE_RELEASE_ATTESTATION",
    "RECOVERY_CUTOFF_BATCH",
    "RECOVERY_JOIN_PROOF",
    "STORAGE_JF10_PARTICIPANT_RESOLVED",
    "Storage.PreparedParticipantReceipt",
    "Storage.StorageResolutionProof",
];

/// Strictly parse a root-level BMCP message and dispatch on its `message_type`.
///
/// The schema JSON Pointers identifying `oneOf` branches and `$defs` are
/// pointers into schema documents. They are not instance paths. The message
/// discriminator for the message types handled here is read from the root
/// instance object's `message_type` member.
///
/// APPLIED_DELIVERY_EVIDENCE_RECORDED continues through the existing
/// semantic evidence validator.
///
/// The 11 unified 1.2.17 message types are validated through the unified
/// envelope validator. A validation failure is returned as an error and
/// never downgraded to a discriminator-only result.
///
/// Storage.PreparedParticipantReceipt is passed to its existing
/// message-specific structural parser.
///
/// The remaining 9 recognized legacy message types retain their original
/// root-discriminator-only behavior. Their complete root objects are
/// preserved without claiming that their payloads have been validated.
pub fn parse_dispatch(raw: &[u8]) -> Result<DispatchMessage, DispatchError> {
    let value = strict_json::parse_strict(raw).map_err(DispatchError::InvalidJson)?;

    let object = value.as_object().ok_or(DispatchError::RootNotObject)?;

    let message_type = object
        .get("message_type")
        .ok_or(DispatchError::MissingMessageType)?
        .as_str()
        .ok_or(DispatchError::MessageTypeNotString)?;

    if UNIFIED_1_2_17_MESSAGE_TYPES.contains(&message_type) {
        let branch = crate::unified_1_2_17::validate_unified_1_2_17_envelope(&value)
            .map_err(DispatchError::InvalidUnified1217)?;

        return Ok(DispatchMessage::Unified1217Validated(
            crate::unified_1_2_17::Unified1217ValidatedMessage { branch, value },
        ));
    }

    match message_type {
        "APPLIED_DELIVERY_EVIDENCE_RECORDED" => {
            let evidence =
                validate::from_strict_value(&value).map_err(DispatchError::InvalidEvidence)?;
            Ok(DispatchMessage::AppliedDeliveryEvidenceRecorded(Box::new(
                evidence,
            )))
        }

        "COC_PARTICIPANT_MANIFEST" => Ok(
            DispatchMessage::CocParticipantManifestStructurallyUnvalidated(
                StructurallyUnvalidatedMessage {
                    message_type: "COC_PARTICIPANT_MANIFEST",
                    value,
                },
            ),
        ),
        "I_JF10_TERMINAL_DECISION_OBSERVED" => Ok(
            DispatchMessage::IJf10TerminalDecisionObservedStructurallyUnvalidated(
                StructurallyUnvalidatedMessage {
                    message_type: "I_JF10_TERMINAL_DECISION_OBSERVED",
                    value,
                },
            ),
        ),
        "OWNER_ADMISSION_ENTRY" => Ok(DispatchMessage::OwnerAdmissionEntryStructurallyUnvalidated(
            StructurallyUnvalidatedMessage {
                message_type: "OWNER_ADMISSION_ENTRY",
                value,
            },
        )),
        "OWNER_ADMISSION_SNAPSHOT_ATTESTATION" => Ok(
            DispatchMessage::OwnerAdmissionSnapshotAttestationStructurallyUnvalidated(
                StructurallyUnvalidatedMessage {
                    message_type: "OWNER_ADMISSION_SNAPSHOT_ATTESTATION",
                    value,
                },
            ),
        ),
        "OWNER_GATE_RELEASE_ATTESTATION" => Ok(
            DispatchMessage::OwnerGateReleaseAttestationStructurallyUnvalidated(
                StructurallyUnvalidatedMessage {
                    message_type: "OWNER_GATE_RELEASE_ATTESTATION",
                    value,
                },
            ),
        ),
        "RECOVERY_CUTOFF_BATCH" => Ok(DispatchMessage::RecoveryCutoffBatchStructurallyUnvalidated(
            StructurallyUnvalidatedMessage {
                message_type: "RECOVERY_CUTOFF_BATCH",
                value,
            },
        )),
        "RECOVERY_JOIN_PROOF" => Ok(DispatchMessage::RecoveryJoinProofStructurallyUnvalidated(
            StructurallyUnvalidatedMessage {
                message_type: "RECOVERY_JOIN_PROOF",
                value,
            },
        )),
        "STORAGE_JF10_PARTICIPANT_RESOLVED" => Ok(
            DispatchMessage::StorageJf10ParticipantResolvedStructurallyUnvalidated(
                StructurallyUnvalidatedMessage {
                    message_type: "STORAGE_JF10_PARTICIPANT_RESOLVED",
                    value,
                },
            ),
        ),
        "Storage.PreparedParticipantReceipt" => {
            validate::validate_storage_receipt_value(&value)
                .map_err(DispatchError::InvalidStorageReceipt)?;

            let receipt = storage_receipt_from_value(&value);

            Ok(DispatchMessage::StoragePreparedParticipantReceipt(
                Box::new(receipt),
            ))
        }
        "Storage.StorageResolutionProof" => Ok(
            DispatchMessage::StorageStorageResolutionProofStructurallyUnvalidated(
                StructurallyUnvalidatedMessage {
                    message_type: "Storage.StorageResolutionProof",
                    value,
                },
            ),
        ),

        other => Err(DispatchError::UnknownMessageType(other.to_owned())),
    }
}
