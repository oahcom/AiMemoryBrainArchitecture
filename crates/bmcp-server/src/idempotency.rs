//! Process-local BMCP H idempotency ledger.
//!
//! This is an in-process reference implementation only. It does not claim
//! durable persistence, crash recovery, or cross-process exactly-once
//! execution. The mutex serializes admission and the supplied effect executes
//! while that mutex is held. Real business effects and their atomicity belong
//! to Storage/C, not this server module.
//!
//! The H/I cryptographic profile remains OPEN. The ordinary `admit` method
//! performs structural checks only; callers requiring crypto verification
//! must use the explicitly fail-closed `admit_with_integrity_check` entry.

use bmcp_protocol::idempotency::{
    IdempotencyIdentity, IdempotencyNamespace, IdempotencyReceipt, ReceiptDisposition,
    ReceiptIntegrity, ReceiptIssuer, ReceiptState, RequestDigest, RECEIPT_SCHEMA,
};
use std::collections::HashMap;
use std::sync::{Mutex, OnceLock};

/// All data needed to attempt admission of one H logical operation.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct AdmissionRequest {
    pub protocol_domain: String,
    pub namespace: IdempotencyNamespace,
    pub request_digest: RequestDigest,
    pub final_request_boundary_ref: String,
    pub attempt_id: String,
    pub receipt_id: String,
    pub logical_operation_id: String,
    pub admitted_at: String,
    pub issuer: ReceiptIssuer,
    pub integrity: ReceiptIntegrity,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum AdmissionDisposition {
    New,
    Duplicate,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ReplayRejected {
    Conflict {
        existing_logical_operation_id: String,
    },
    Rejected(String),
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct AdmissionOutcome {
    pub disposition: AdmissionDisposition,
    pub logical_operation_id: String,
    /// For a duplicate this is a projection of the admitted receipt with only
    /// `observed_attempt_id` updated; the stored receipt remains unchanged.
    pub receipt: IdempotencyReceipt,
    pub attempt_observations: usize,
}

#[derive(Debug)]
struct LedgerEntry {
    receipt: IdempotencyReceipt,
    attempt_observations: usize,
}

/// A process-local, mutex-serialized ledger keyed by the complete H identity.
#[derive(Debug, Default)]
pub struct IdempotencyLedger {
    entries: Mutex<HashMap<IdempotencyIdentity, LedgerEntry>>,
}

impl IdempotencyLedger {
    pub fn new() -> Self {
        Self::default()
    }

    /// Admit a new logical operation or return the existing receipt on replay.
    ///
    /// The effect runs while the ledger lock is held to provide one winner
    /// within this process. A successful effect is followed by a PENDING
    /// receipt admission. If the effect reports an error, no receipt is
    /// recorded: the outcome remains Unknown rather than being fabricated as
    /// a durable FAILED result.
    pub fn admit<F>(
        &self,
        request: AdmissionRequest,
        effect: F,
    ) -> Result<AdmissionOutcome, ReplayRejected>
    where
        F: FnOnce() -> Result<(), String>,
    {
        let identity = IdempotencyIdentity {
            protocol_domain: request.protocol_domain.clone(),
            namespace: request.namespace.clone(),
        };
        let mut entries = self
            .entries
            .lock()
            .map_err(|_| ReplayRejected::Rejected("idempotency ledger lock poisoned".to_owned()))?;

        if let Some(existing) = entries.get_mut(&identity) {
            if existing.receipt.request_digest != request.request_digest {
                return Err(ReplayRejected::Conflict {
                    existing_logical_operation_id: existing.receipt.logical_operation_id.clone(),
                });
            }

            existing.attempt_observations = existing
                .attempt_observations
                .checked_add(1)
                .ok_or_else(|| {
                    ReplayRejected::Rejected("attempt observation count overflow".to_owned())
                })?;

            let mut projected_receipt = existing.receipt.clone();
            projected_receipt.observed_attempt_id = request.attempt_id;
            return Ok(AdmissionOutcome {
                disposition: AdmissionDisposition::Duplicate,
                logical_operation_id: existing.receipt.logical_operation_id.clone(),
                receipt: projected_receipt,
                attempt_observations: existing.attempt_observations,
            });
        }

        let receipt = IdempotencyReceipt {
            receipt_schema: RECEIPT_SCHEMA.to_owned(),
            receipt_id: request.receipt_id,
            protocol_domain: request.protocol_domain,
            namespace: request.namespace,
            logical_operation_id: request.logical_operation_id,
            request_digest: request.request_digest,
            final_request_boundary_ref: request.final_request_boundary_ref,
            first_attempt_id: request.attempt_id.clone(),
            observed_attempt_id: request.attempt_id,
            receipt_state: ReceiptState::Pending,
            disposition: ReceiptDisposition::New,
            admitted_at: request.admitted_at,
            terminal_at: None,
            domain_commit_ref: None,
            c_outcome_ref: None,
            applied_attestation_ref: None,
            issuer: request.issuer,
            integrity: request.integrity,
        };

        receipt
            .validate_structure()
            .map_err(|error| ReplayRejected::Rejected(error.to_string()))?;

        // This placeholder represents no real domain mutation. Actual
        // business effects and atomicity are owned by Storage/C.
        effect().map_err(ReplayRejected::Rejected)?;

        let logical_operation_id = receipt.logical_operation_id.clone();
        entries.insert(
            identity,
            LedgerEntry {
                receipt: receipt.clone(),
                attempt_observations: 1,
            },
        );

        Ok(AdmissionOutcome {
            disposition: AdmissionDisposition::New,
            logical_operation_id,
            receipt,
            attempt_observations: 1,
        })
    }

    /// Explicit crypto-verification entry point.
    ///
    /// No digest, signature, issuer, or key-profile algorithm is selected
    /// while the crypto profile is OPEN. Reject before calling the effect or
    /// touching the ledger.
    pub fn admit_with_integrity_check<F>(
        &self,
        _request: AdmissionRequest,
        _effect: F,
    ) -> Result<AdmissionOutcome, ReplayRejected>
    where
        F: FnOnce() -> Result<(), String>,
    {
        Err(ReplayRejected::Rejected("crypto profile OPEN".to_owned()))
    }

    /// Return the originally admitted receipt, without duplicate projection.
    pub fn lookup(&self, identity: &IdempotencyIdentity) -> Option<IdempotencyReceipt> {
        let entries = self.entries.lock().ok()?;
        entries.get(identity).map(|entry| entry.receipt.clone())
    }
}

/// The process-wide ledger used by the JSON-RPC tool path.
pub fn default_ledger() -> &'static IdempotencyLedger {
    static LEDGER: OnceLock<IdempotencyLedger> = OnceLock::new();
    LEDGER.get_or_init(IdempotencyLedger::new)
}
