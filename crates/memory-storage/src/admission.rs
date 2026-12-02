//! Backend-neutral admission ledger contract for the Memory Compiler.
//!
//! The compiler depends on this contract only. Concrete persistence (SQLite
//! transactions, WAL, unique constraints) lives behind AdmissionLedger in an
//! adapter crate and is injected by the composition root. Nothing here opens a
//! connection, names a driver, or carries a driver error.

use memory_domain::{CanonicalCommitRef, OpaqueId, ScopeRef};
use serde::{Deserialize, Serialize};

/// E-side lifecycle state defined by compiler admission specification §2.
#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub enum WorkState {
    Received,
    Validating,
    Accepted,
    DRegistrationPending,
    Registered,
    Queued,
    Leased,
    Running,
    CandidatePrivate,
    StagedPrivate,
    DependencyRegistrationPending,
    DependencyRegistered,
    PreparedHidden,
    PublicationGatePending,
    Published,
    RetryQueued,
    DlqParked,
    SuppressedQuarantined,
    Rejected,
    Cancelled,
    UnknownReconciliation,
    Terminal,
}

/// D barrier interpretation for each E lifecycle state, per §3.
#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub enum BarrierMeaning {
    NoAdmissionImplied,
    RegistrationOutcomeMustBeResolved,
    DurableRegistrationOpen,
    DurableRegistrationOpenLeaseTelemetry,
    DurableRegistrationOpenExecutionTelemetry,
    DurableRegistrationOpenPrivateStaging,
    DependencyInventoryMustBeComplete,
    DependenciesDurableArtifactHidden,
    PublicationDecisionPendingArtifactHidden,
    PublicationReceiptDurable,
    NonTerminalReplayRemainsPossible,
    SuppressedNoPublicationEvidenceRequired,
    TerminalEvidenceRequiresDValidation,
    OutcomeUnknownFailClosed,
}

/// Port-level failure of one admission-ledger read or write.
///
/// The compiler distinguishes exactly two outcomes: a missing durable row
/// (which becomes CompilerError::MissingProducerAdmission) and everything
/// else (which becomes CompilerError::AdmissionStoreFailure). Driver detail
/// stays inside the adapter and is folded into Backend.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum AdmissionLedgerError {
    /// No durable row backs the requested identity.
    NotFound,
    /// The ledger could not complete the operation for any other reason.
    Backend(String),
}

impl std::fmt::Display for AdmissionLedgerError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::NotFound => write!(f, "admission receipt or work item not found"),
            Self::Backend(reason) => write!(f, "admission ledger failure: {reason}"),
        }
    }
}

impl std::error::Error for AdmissionLedgerError {}

/// Producer work registration request, carrying the minimum §4.1 identity,
/// lineage, scope, cursor, authorization and idempotency evidence.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct ProducerRegistrationRequest {
    pub producer_work_item_id: OpaqueId,
    pub producer_class: String,
    pub producer_identity: OpaqueId,
    pub source_refs: Vec<OpaqueId>,
    pub source_lineage_digest: String,
    pub scope_refs: Vec<ScopeRef>,
    pub operation_id: OpaqueId,
    pub correlation_id: OpaqueId,
    pub causation_id: Option<OpaqueId>,
    /// Caller-supplied cursor, persisted without validation. Its presence is not
    /// evidence that a canonical commit was confirmed (D6.3).
    pub admission_canonical_commit_cursor: Option<OpaqueId>,
    /// The reference the cursor selects. Only an issued reference can validate,
    /// and only against the durable `canonical_commits` row. Rows written before
    /// this field existed decode as `pending_d()`, which never validates (§6).
    #[serde(default = "pending_canonical_commit_ref")]
    pub canonical_commit_ref: CanonicalCommitRef,
    pub observed_fence_cursor: OpaqueId,
    pub permission_epoch: OpaqueId,
    pub request_digest: String,
    pub producer_schema_version: String,
}

/// Durable local receipt corresponding to §4.1.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct ProducerRegistrationReceipt {
    pub receipt_id: OpaqueId,
    pub producer_work_item_id: OpaqueId,
    pub request_digest: String,
    pub ledger_sequence: u64,
    pub disposition: RegistrationDisposition,
}

/// Admission disposition stored in the producer receipt.
#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub enum RegistrationDisposition {
    Accepted,
    Rejected,
}

/// One dependency edge request for a derived artifact, per §4.2.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct DependencyRegistrationRequest {
    pub dependency_registration_id: OpaqueId,
    pub artifact_ref: OpaqueId,
    pub artifact_version: OpaqueId,
    pub producer_work_item_id: OpaqueId,
    pub derivation_run_id: OpaqueId,
    pub source_ref: OpaqueId,
    pub source_version: Option<OpaqueId>,
    pub provenance_ref: OpaqueId,
    pub scope_refs: Vec<ScopeRef>,
    pub lineage_digest: String,
    pub required_dependency_count: u32,
    pub request_digest: String,
}

/// Durable local receipt for one dependency edge, per §4.2.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct DependencyRegistrationReceipt {
    pub receipt_id: OpaqueId,
    pub dependency_registration_id: OpaqueId,
    pub artifact_ref: OpaqueId,
    pub artifact_version: OpaqueId,
    pub request_digest: String,
}

/// Final gate request, per §4.3. The protocol sequence and fence generation
/// are separate typed observations; neither is a PermissionEpoch.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct PublicationGateRequest {
    pub publication_operation_id: OpaqueId,
    pub artifact_ref: OpaqueId,
    pub artifact_version: OpaqueId,
    pub producer_work_item_id: OpaqueId,
    pub derivation_run_id: OpaqueId,
    pub attempt_id: OpaqueId,
    pub lease_id: OpaqueId,
    pub dependency_receipt_ids: Vec<OpaqueId>,
    pub permission_epoch: OpaqueId,
    pub observed_fence_generation: u64,
    pub observed_protocol_sequence: u64,
    pub scope_refs: Vec<ScopeRef>,
    pub request_digest: String,
}

/// Why a canonical commit could not be established (§4.2 of
/// `D-OWNER-DECISION-CANONICAL-COMMIT-001`).
///
/// Every variant maps to `Err` at the validator boundary. `Ok(false)` is
/// reserved for exactly one case: a readable record whose subject digest does
/// not equal the expected one.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub enum CanonicalCommitValidationError {
    /// The reference is `pending_d()`; it carries no commit evidence.
    PendingReference,
    /// The cursor is a lookup selector and must name the reference's commit.
    CursorMismatch,
    /// No durable `canonical_commits` row exists for the commit id.
    RecordMissing,
    /// The stored row exists but is not a well-formed record.
    RecordMalformed,
    /// A stored field differs from the reference it is supposed to back.
    RecordMismatch(&'static str),
    /// The issuer is not the dev-baseline trust anchor.
    UnsupportedIssuer,
    /// The database could not be read.
    ReadFailed,
}

impl std::fmt::Display for CanonicalCommitValidationError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::PendingReference => write!(f, "reference is pending"),
            Self::CursorMismatch => write!(f, "cursor does not select the reference's commit"),
            Self::RecordMissing => write!(f, "no durable canonical commit record"),
            Self::RecordMalformed => write!(f, "canonical commit record is malformed"),
            Self::RecordMismatch(field) => {
                write!(f, "canonical commit record disagrees on {field}")
            }
            Self::UnsupportedIssuer => write!(f, "issuer is not on the dev-baseline allowlist"),
            Self::ReadFailed => write!(f, "canonical commit record is unreadable"),
        }
    }
}

impl std::error::Error for CanonicalCommitValidationError {}

/// Why a durable authorization decision could not be validated.
///
/// Missing and unreadable records are errors, never `Ok(false)`.
/// `Ok(false)` is reserved exclusively for a matching record whose
/// subject digest differs from the expected digest.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum AuthorizationDecisionValidationError {
    /// The reference does not carry issued decision data.
    PendingReference,
    /// No durable authorization decision row exists.
    RecordMissing,
    /// The stored row is not a well-formed record.
    RecordMalformed,
    /// A stored field differs from the issued reference.
    RecordMismatch(&'static str),
    /// The issuer is not the I dev-baseline trust anchor.
    UnsupportedIssuer,
    /// The database could not be read.
    ReadFailed,
}

impl std::fmt::Display for AuthorizationDecisionValidationError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::PendingReference => write!(f, "reference is pending"),
            Self::RecordMissing => {
                write!(f, "no durable authorization decision record")
            }
            Self::RecordMalformed => {
                write!(f, "authorization decision record is malformed")
            }
            Self::RecordMismatch(field) => {
                write!(f, "authorization decision record disagrees on {field}")
            }
            Self::UnsupportedIssuer => {
                write!(f, "issuer is not on the I dev-baseline allowlist")
            }
            Self::ReadFailed => {
                write!(f, "authorization decision record is unreadable")
            }
        }
    }
}

impl std::error::Error for AuthorizationDecisionValidationError {}

/// Why an attestor could not be established from its durable I-side record.
///
/// A subject digest mismatch is an authority error here, not a boolean
/// disposition: unlike an authorization decision, an attestation has no
/// `Ok(false)` outcome.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum AttestorValidationError {
    /// The reference does not carry issued attestation data.
    PendingReference,
    /// No durable attestation row exists.
    RecordMissing,
    /// The stored row is not a well-formed record.
    RecordMalformed,
    /// A stored field differs from the issued reference, or from the expected
    /// subject digest.
    RecordMismatch(&'static str),
    /// The issuer is not the I dev-baseline trust anchor.
    UnsupportedIssuer,
    /// The database could not be read.
    ReadFailed,
}

impl std::fmt::Display for AttestorValidationError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::PendingReference => write!(f, "attestor reference is pending"),
            Self::RecordMissing => write!(f, "no durable attestation record"),
            Self::RecordMalformed => write!(f, "attestation record is malformed"),
            Self::RecordMismatch(field) => {
                write!(f, "attestation record disagrees on {field}")
            }
            Self::UnsupportedIssuer => {
                write!(
                    f,
                    "attestation issuer is not on the I dev-baseline allowlist"
                )
            }
            Self::ReadFailed => write!(f, "attestation record is unreadable"),
        }
    }
}

impl std::error::Error for AttestorValidationError {}

/// Durable publication decision bound to the exact artifact, dependencies,
/// fence generation and permission epoch, per §4.3.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct PublicationReceipt {
    pub receipt_id: OpaqueId,
    pub publication_operation_id: OpaqueId,
    pub artifact_ref: OpaqueId,
    pub artifact_version: OpaqueId,
    pub producer_work_item_id: OpaqueId,
    pub dependency_receipt_ids: Vec<OpaqueId>,
    pub fence_generation: u64,
    pub permission_epoch: OpaqueId,
    pub protocol_sequence: u64,
    pub visible: bool,
}

/// Result of a local fence-installation compare-and-swap, used to make the
/// local serialization boundary explicit in tests.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct FenceInstallReceipt {
    pub fence_generation: u64,
    pub protocol_sequence: u64,
}

/// §6 migration: a persisted request written before the reference existed
/// decodes as the legacy pending marker, which never validates.
fn pending_canonical_commit_ref() -> CanonicalCommitRef {
    CanonicalCommitRef::pending_d()
}

/// The exact set of durable admission operations the compiler needs.
///
/// This is deliberately narrower than any concrete store: it is the seam that
/// keeps SQL, WAL and driver errors out of memory-compiler. An implementation
/// is supplied by the caller; the compiler never constructs one.
pub trait AdmissionLedger {
    /// Receipt for a registered producer work item.
    fn producer_receipt(
        &self,
        producer_work_item_id: &OpaqueId,
    ) -> Result<ProducerRegistrationReceipt, AdmissionLedgerError>;

    /// The persisted registration request, which carries the scope boundary,
    /// the permission epoch and the canonical-commit reference.
    fn producer_request(
        &self,
        producer_work_item_id: &OpaqueId,
    ) -> Result<ProducerRegistrationRequest, AdmissionLedgerError>;

    /// Whether the producer identity itself is registered.
    fn is_producer_registered(&self, producer_id: &OpaqueId) -> Result<bool, AdmissionLedgerError>;

    /// Whether every declared dependency edge for the artifact is durable.
    fn dependencies_complete(
        &self,
        artifact_ref: &OpaqueId,
        artifact_version: &OpaqueId,
    ) -> Result<bool, AdmissionLedgerError>;

    /// The registered dependency edges for the artifact owned by this work item.
    fn dependency_entries_for(
        &self,
        artifact_ref: &OpaqueId,
        artifact_version: &OpaqueId,
        producer_work_item_id: &OpaqueId,
    ) -> Result<
        Vec<(DependencyRegistrationRequest, DependencyRegistrationReceipt)>,
        AdmissionLedgerError,
    >;

    /// Local fence observation used to bind a publication to one protocol
    /// sequence.
    fn observe_fence(&self) -> Result<FenceInstallReceipt, AdmissionLedgerError>;

    /// The final publication decision, durable before the artifact is visible.
    fn final_publication_gate(
        &mut self,
        request: PublicationGateRequest,
    ) -> Result<PublicationReceipt, AdmissionLedgerError>;

    /// Validates the canonical-commit reference against its durable row.
    fn validate_canonical_commit(
        &self,
        cursor: &OpaqueId,
        reference: &CanonicalCommitRef,
        expected_subject_digest: &OpaqueId,
    ) -> Result<bool, CanonicalCommitValidationError>;
}
