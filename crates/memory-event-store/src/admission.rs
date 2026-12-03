//! Admission ledger capability port (V3 `#2180`, first stage).
//!
//! Backend-neutral: no SQL, no connection handle, no SQLite error type. The
//! physical schema, the eight `BEGIN IMMEDIATE` transactions and the WAL setup
//! live in `memory-event-store-sqlite`; this module only names the typed reads,
//! writes and the transaction callback the compiler's business rules run in.

/// Backend classification. Callers translate these into their own business
/// errors; no variant is a success.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum AdmissionPortError {
    /// The requested row does not exist.
    MissingRecord,
    /// A primary-key or unique insert conflicted with an existing row.
    UniqueConflict,
    /// The database could not be opened or read.
    StorageUnavailable,
    /// The transaction could not start or commit.
    TransactionAborted,
}

/// One `producer_work` row, columns only.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ProducerWorkRow {
    pub request_digest: String,
    pub request_json: String,
    pub receipt_json: String,
    pub state_json: String,
}

/// One `dependency_edges` row, columns only.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct DependencyEdgeRow {
    pub request_digest: String,
    pub request_json: String,
    pub receipt_json: String,
}

/// The `admission_meta` singleton.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct MetaRow {
    pub fence_generation: u64,
    pub protocol_sequence: u64,
}

/// One `publication_receipts` row's mutable columns.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct PublicationRow {
    pub request_digest: String,
    pub receipt_json: String,
}

/// One `canonical_commits` row.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct CanonicalCommitRow {
    pub issuer_id: String,
    pub subject_digest: String,
    pub issued_at: String,
    pub signature: String,
}

/// One `authorization_decisions` row.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AuthorizationDecisionRow {
    pub issuer_id: String,
    pub subject_digest: String,
    pub issued_at: String,
    pub decision_kind: String,
    pub signature: String,
}

/// One `i_attestations` row.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AttestationRow {
    pub issuer_id: String,
    pub subject_digest: String,
    pub issued_at: String,
    pub signature: String,
}

/// The columns of one `dependency_edges` insert, grouped because the row has
/// more positional fields than a readable argument list allows.
#[derive(Clone, Copy, Debug)]
pub struct DependencyInsert<'a> {
    pub dependency_id: &'a str,
    pub artifact_ref: &'a str,
    pub artifact_version: &'a str,
    pub work_item_id: &'a str,
    pub request_digest: &'a str,
    pub request_json: &'a str,
    pub receipt_json: &'a str,
}

/// Typed operations available inside one open immediate transaction.
///
/// Reads return `Ok(None)` for an absent row so the caller keeps the existing
/// "missing row vs unreadable database" distinction; only storage failures are
/// `Err`.
pub trait AdmissionTx {
    fn producer_work(
        &self,
        work_item_id: &str,
    ) -> Result<Option<ProducerWorkRow>, AdmissionPortError>;

    fn update_producer_work_state(
        &mut self,
        work_item_id: &str,
        state_json: &str,
    ) -> Result<(), AdmissionPortError>;

    fn insert_producer_work(
        &mut self,
        work_item_id: &str,
        request_digest: &str,
        request_json: &str,
        state_json: &str,
    ) -> Result<u64, AdmissionPortError>;

    fn update_producer_work_receipt(
        &mut self,
        work_item_id: &str,
        receipt_json: &str,
    ) -> Result<(), AdmissionPortError>;

    fn producer_work_exists(&self, work_item_id: &str) -> Result<bool, AdmissionPortError>;

    fn is_producer_registered(&self, producer_id: &str) -> Result<bool, AdmissionPortError>;

    fn dependency_by_id(
        &self,
        dependency_id: &str,
    ) -> Result<Option<DependencyEdgeRow>, AdmissionPortError>;

    fn dependency_edges_for_artifact(
        &self,
        artifact_ref: &str,
        artifact_version: &str,
    ) -> Result<Vec<DependencyEdgeRow>, AdmissionPortError>;

    fn insert_dependency(&mut self, row: DependencyInsert<'_>) -> Result<(), AdmissionPortError>;

    fn meta(&self) -> Result<MetaRow, AdmissionPortError>;

    fn update_meta(
        &mut self,
        fence_generation: u64,
        protocol_sequence: u64,
    ) -> Result<(), AdmissionPortError>;

    fn publication_by_id(
        &self,
        publication_id: &str,
    ) -> Result<Option<PublicationRow>, AdmissionPortError>;

    fn insert_publication(
        &mut self,
        publication_id: &str,
        artifact_ref: &str,
        artifact_version: &str,
        request_digest: &str,
        receipt_json: &str,
    ) -> Result<(), AdmissionPortError>;

    fn canonical_commit(
        &self,
        commit_id: &str,
    ) -> Result<Option<CanonicalCommitRow>, AdmissionPortError>;

    fn insert_canonical_commit(
        &mut self,
        commit_id: &str,
        issuer_id: &str,
        subject_digest: &str,
        issued_at: &str,
        signature: &str,
    ) -> Result<(), AdmissionPortError>;

    fn authorization_decision(
        &self,
        decision_id: &str,
    ) -> Result<Option<AuthorizationDecisionRow>, AdmissionPortError>;

    fn insert_authorization_decision(
        &mut self,
        decision_id: &str,
        issuer_id: &str,
        subject_digest: &str,
        issued_at: &str,
        decision_kind: &str,
        signature: &str,
    ) -> Result<(), AdmissionPortError>;

    fn attestation(
        &self,
        attestation_id: &str,
    ) -> Result<Option<AttestationRow>, AdmissionPortError>;

    fn insert_attestation(
        &mut self,
        attestation_id: &str,
        issuer_id: &str,
        subject_digest: &str,
        issued_at: &str,
        signature: &str,
    ) -> Result<(), AdmissionPortError>;
}

/// The admission ledger. One implementation owns one physical database.
///
/// `with_immediate_tx` is the only way to write. It opens exactly one
/// `BEGIN IMMEDIATE`, runs the caller's business rule, commits on `Ok` and
/// rolls back on `Err`. The generic callback keeps the compiler's error type
/// without erasing it into a string or a bool.
pub trait AdmissionLedgerPort {
    fn initialize(&mut self) -> Result<(), AdmissionPortError>;

    fn insert_producer(
        &mut self,
        producer_id: &str,
        registered_at: &str,
        registry_digest: &str,
    ) -> Result<(), AdmissionPortError>;

    fn is_producer_registered(&self, producer_id: &str) -> Result<bool, AdmissionPortError>;

    fn producer_work(
        &self,
        work_item_id: &str,
    ) -> Result<Option<ProducerWorkRow>, AdmissionPortError>;

    fn producer_work_exists(&self, work_item_id: &str) -> Result<bool, AdmissionPortError>;

    fn dependency_edges_for_artifact(
        &self,
        artifact_ref: &str,
        artifact_version: &str,
    ) -> Result<Vec<DependencyEdgeRow>, AdmissionPortError>;

    fn producer_ledger_count(&self) -> Result<u64, AdmissionPortError>;

    fn dependency_ledger_count(&self) -> Result<u64, AdmissionPortError>;

    fn publication_receipt_count(&self) -> Result<u64, AdmissionPortError>;

    fn is_artifact_visible(
        &self,
        artifact_ref: &str,
        artifact_version: &str,
    ) -> Result<bool, AdmissionPortError>;

    fn publication_by_id(
        &self,
        publication_id: &str,
    ) -> Result<Option<PublicationRow>, AdmissionPortError>;

    fn meta(&self) -> Result<MetaRow, AdmissionPortError>;

    fn canonical_commit(
        &self,
        commit_id: &str,
    ) -> Result<Option<CanonicalCommitRow>, AdmissionPortError>;

    fn authorization_decision(
        &self,
        decision_id: &str,
    ) -> Result<Option<AuthorizationDecisionRow>, AdmissionPortError>;

    fn attestation(
        &self,
        attestation_id: &str,
    ) -> Result<Option<AttestationRow>, AdmissionPortError>;

    fn with_immediate_tx<T, E, F>(&mut self, body: F) -> Result<T, E>
    where
        F: FnOnce(&mut dyn AdmissionTx) -> Result<T, E>,
        E: From<AdmissionPortError>;
}

// V3 admission contracts. These types are owned by the L1 event-store
// contract crate; memory-compiler re-exports them for source compatibility.

use memory_domain::{CanonicalCommitRef, OpaqueId, ScopeRef};
use serde::{Deserialize, Serialize};

fn pending_canonical_commit_ref() -> CanonicalCommitRef {
    CanonicalCommitRef::pending_d()
}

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
    pub admission_canonical_commit_cursor: Option<OpaqueId>,
    #[serde(default = "pending_canonical_commit_ref")]
    pub canonical_commit_ref: CanonicalCommitRef,
    pub observed_fence_cursor: OpaqueId,
    pub permission_epoch: OpaqueId,
    pub request_digest: String,
    pub producer_schema_version: String,
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct ProducerRegistrationReceipt {
    pub receipt_id: OpaqueId,
    pub producer_work_item_id: OpaqueId,
    pub request_digest: String,
    pub ledger_sequence: u64,
    pub disposition: RegistrationDisposition,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub enum RegistrationDisposition {
    Accepted,
    Rejected,
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct DependencyRegistrationRequest {
    pub dependency_registration_id: OpaqueId,
    pub artifact_ref: OpaqueId,
    pub artifact_version: String,
    pub producer_work_item_id: OpaqueId,
    pub derivation_run_id: OpaqueId,
    pub source_ref: OpaqueId,
    pub source_version: String,
    pub provenance_ref: OpaqueId,
    pub scope_refs: Vec<ScopeRef>,
    pub lineage_digest: String,
    pub required_dependency_count: u64,
    pub request_digest: String,
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct DependencyRegistrationReceipt {
    pub receipt_id: OpaqueId,
    pub dependency_registration_id: OpaqueId,
    pub artifact_ref: OpaqueId,
    pub artifact_version: String,
    pub request_digest: String,
}

/// The compiler-facing dependency projection. It contains only the identity
/// fields needed to verify the dependency set and its common derivation run.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct DependencyRegistrationEntry {
    pub dependency_registration_id: OpaqueId,
    pub receipt_id: OpaqueId,
    pub derivation_run_id: OpaqueId,
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct PublicationGateRequest {
    pub publication_operation_id: OpaqueId,
    pub artifact_ref: OpaqueId,
    pub artifact_version: String,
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

#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct PublicationReceipt {
    pub receipt_id: OpaqueId,
    pub publication_operation_id: OpaqueId,
    pub artifact_ref: OpaqueId,
    pub artifact_version: String,
    pub producer_work_item_id: OpaqueId,
    pub dependency_receipt_ids: Vec<OpaqueId>,
    pub fence_generation: u64,
    pub permission_epoch: OpaqueId,
    pub protocol_sequence: u64,
    pub visible: bool,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct FenceInstallReceipt {
    pub fence_generation: u64,
    pub protocol_sequence: u64,
}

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

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum PublicationDecisionError {
    MissingRecord,
    StaleFence { expected: u64, actual: u64 },
    StaleProtocol { expected: u64, actual: u64 },
    DependencySetIncomplete,
    ReceiptMismatch,
    IdempotencyConflict,
    UniqueConflict,
    StorageUnavailable,
    TransactionAborted,
    InvalidInput(&'static str),
    SerializationFailure(String),
}

impl From<AdmissionPortError> for PublicationDecisionError {
    fn from(error: AdmissionPortError) -> Self {
        match error {
            AdmissionPortError::MissingRecord => Self::MissingRecord,
            AdmissionPortError::UniqueConflict => Self::UniqueConflict,
            AdmissionPortError::StorageUnavailable => Self::StorageUnavailable,
            AdmissionPortError::TransactionAborted => Self::TransactionAborted,
        }
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum AdmissionRegistrationError {
    MissingRecord,
    UniqueConflict,
    StorageUnavailable,
    TransactionAborted,
    IdempotencyConflict,
    InvalidInput(&'static str),
    SerializationFailure(String),
}

impl From<AdmissionPortError> for AdmissionRegistrationError {
    fn from(error: AdmissionPortError) -> Self {
        match error {
            AdmissionPortError::MissingRecord => Self::MissingRecord,
            AdmissionPortError::UniqueConflict => Self::UniqueConflict,
            AdmissionPortError::StorageUnavailable => Self::StorageUnavailable,
            AdmissionPortError::TransactionAborted => Self::TransactionAborted,
        }
    }
}

/// Business-level result of validating a canonical commit against its
/// admission subject. It deliberately contains no backend error information.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum CanonicalCommitValidationError {
    MissingCommit,
    IssuerMismatch,
    SubjectMismatch,
    InvalidSignature,
    InvalidCommit,
}

/// The publication-decision capability consumed by MemoryCompiler.
///
/// This port deliberately exposes one atomic write operation. Registration
/// and fence-installation writes belong to AdmissionRegistrationPort.
pub trait PublicationDecisionPort: Send {
    fn finalize_publication(
        &mut self,
        request: PublicationGateRequest,
    ) -> Result<PublicationReceipt, PublicationDecisionError>;

    fn producer_request(
        &self,
        producer_work_item_id: &OpaqueId,
    ) -> Result<Option<ProducerRegistrationRequest>, PublicationDecisionError>;

    fn is_producer_registered(
        &self,
        producer_identity: &OpaqueId,
    ) -> Result<bool, PublicationDecisionError>;

    fn dependencies_complete(
        &self,
        artifact_ref: &OpaqueId,
        artifact_version: &str,
    ) -> Result<bool, PublicationDecisionError>;

    fn producer_receipt(
        &self,
        producer_work_item_id: &OpaqueId,
    ) -> Result<Option<ProducerRegistrationReceipt>, PublicationDecisionError>;

    fn dependency_entries_for(
        &self,
        artifact_ref: &OpaqueId,
        artifact_version: &str,
        producer_work_item_id: &OpaqueId,
    ) -> Result<Vec<DependencyRegistrationEntry>, PublicationDecisionError>;

    fn observe_fence(&self) -> Result<MetaRow, PublicationDecisionError>;

    fn publication_receipt_count(&self) -> Result<u64, PublicationDecisionError>;

    fn publication_receipt(
        &self,
        publication_operation_id: &OpaqueId,
    ) -> Result<Option<PublicationReceipt>, PublicationDecisionError>;

    fn is_artifact_visible(
        &self,
        artifact_ref: &OpaqueId,
        artifact_version: &str,
    ) -> Result<bool, PublicationDecisionError>;

    fn validate_canonical_commit(
        &self,
        commit_ref: &CanonicalCommitRef,
    ) -> Result<(), CanonicalCommitValidationError>;
}

/// Domain-level registration and fence-management capability. This is used
/// by brain-cli and test setup, never by MemoryCompiler.
pub trait AdmissionRegistrationPort: Send {
    fn register_producer(
        &mut self,
        producer_id: &OpaqueId,
        registered_at: &str,
        registry_digest: &str,
    ) -> Result<(), AdmissionRegistrationError>;

    fn register_producer_work(
        &mut self,
        request: ProducerRegistrationRequest,
    ) -> Result<ProducerRegistrationReceipt, AdmissionRegistrationError>;

    fn register_dependency(
        &mut self,
        request: DependencyRegistrationRequest,
    ) -> Result<DependencyRegistrationReceipt, AdmissionRegistrationError>;

    fn install_fence(
        &mut self,
        expected_fence_generation: u64,
        expected_protocol_sequence: u64,
    ) -> Result<FenceInstallReceipt, AdmissionRegistrationError>;

    fn is_producer_registered(
        &self,
        producer_id: &OpaqueId,
    ) -> Result<bool, AdmissionRegistrationError>;

    fn producer_request(
        &self,
        producer_work_item_id: &OpaqueId,
    ) -> Result<Option<ProducerRegistrationRequest>, AdmissionRegistrationError>;

    fn producer_receipt(
        &self,
        producer_work_item_id: &OpaqueId,
    ) -> Result<Option<ProducerRegistrationReceipt>, AdmissionRegistrationError>;

    fn dependency_receipt(
        &self,
        dependency_registration_id: &OpaqueId,
    ) -> Result<Option<DependencyRegistrationReceipt>, AdmissionRegistrationError>;

    fn observe_fence(&self) -> Result<MetaRow, AdmissionRegistrationError>;
}
