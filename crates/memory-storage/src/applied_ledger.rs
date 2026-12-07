//! Storage-port abstraction for Owner G's durable Applied decision ledger.
//!
//! This module defines only the backend-neutral persistence port and record
//! shapes. Full Applied decision authority belongs exclusively to Owner G
//! (`memory-context::GAppliedAuthority`); storage implementations must not
//! mint Full Applied decisions independently and must enforce atomic
//! ForgetFence + ContextVersion + uniqueness checks inside one write
//! transaction.

use serde::{Deserialize, Serialize};

/// Current-use validity projection of a persisted historical Applied receipt.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum AppliedUseStatus {
    Current,
    InvalidatedForCurrentUse { invalidated_by_fence_cursor: u64 },
}

/// Verified input passed from Owner G (`ValidatedAppliedDecision`) into the
/// durable storage port.
///
/// Intentionally does not implement `Deserialize` so external untrusted JSON
/// payloads cannot bypass Owner G validation directly into storage.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct AppliedDecisionCommit {
    pub identity_key: String,
    pub context_id: String,
    pub context_version_id: String,
    pub evidence_digest: String,
    pub canonical_evidence_json: String,
    pub forget_fence_currentness_proof_ref: String,
    pub forget_fence_currentness_proof_digest: String,
    pub forget_fence_namespace_ref: String,
    pub forget_fence_generation_high_water: u64,
}

/// Durable non-Full unresolved/blocked outcome record (`UNKNOWN`, `IN_DOUBT`,
/// `HANDOFF_REJECTED`, `NOT_INVOKED`, or gate failure).
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct AppliedUnresolvedCommit {
    pub identity_key: String,
    pub outcome_kind: String,
    pub block_reason: String,
    pub evidence_digest: String,
    pub record_json: String,
}

/// Durable receipt returned when a Full Applied decision is committed or replayed.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct AppliedReceipt {
    pub record_id: i64,
    pub identity_key: String,
    pub evidence_digest: String,
    pub use_status: AppliedUseStatus,
    pub forget_fence_namespace_ref: String,
    pub forget_fence_generation_high_water: u64,
}

/// Durable conflict report when the same `identity_key` is submitted with a
/// different `evidence_digest`.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct AppliedConflict {
    pub identity_key: String,
    pub original_evidence_digest: String,
    pub conflicting_evidence_digest: String,
    pub record_id: i64,
}

/// Outcome of persisting a G-validated Applied decision inside an atomic
/// storage write transaction.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub enum AppliedPersistOutcome {
    Committed(AppliedReceipt),
    IdempotentReplay(AppliedReceipt),
    Conflict(AppliedConflict),
    BlockedByForgetFence {
        observed_cursor: u64,
        claimed_high_water: u64,
    },
    BlockedByFenceNamespaceMismatch {
        expected_namespace: String,
        observed_namespace: String,
    },
    BlockedByContextVersionNotFound,
    BlockedByForgottenReference,
}

/// Backend-neutral persistence port for Owner G's durable Applied ledger.
pub trait AppliedLedgerStore {
    type Error;

    fn commit_applied_decision(
        &mut self,
        commit: &AppliedDecisionCommit,
        expected_fence_namespace: &str,
        recorded_at: &str,
    ) -> Result<AppliedPersistOutcome, Self::Error>;

    fn record_unresolved_outcome(
        &mut self,
        record: &AppliedUnresolvedCommit,
        recorded_at: &str,
    ) -> Result<(), Self::Error>;

    fn read_applied_receipt(
        &self,
        identity_key: &str,
    ) -> Result<Option<AppliedReceipt>, Self::Error>;

    fn read_unresolved_outcome(
        &self,
        identity_key: &str,
    ) -> Result<Option<AppliedUnresolvedCommit>, Self::Error>;

    fn conflict_count(&self, identity_key: &str) -> Result<u64, Self::Error>;
}
