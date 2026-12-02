// crates/brain-cli/tests/pub_gate_fence_e2e.rs
use memory_compiler::admission::{
    AdmissionStore, DependencyRegistrationRequest, ProducerRegistrationRequest,
    RegistrationDisposition,
};
use memory_compiler::authoritative_fence::{
    AuthoritativeCompilerFenceGate, AuthoritativeFencePublicationAuthority,
};
use memory_compiler::{
    AcceptedEvent, CompilerError, ExtractionStage, Identity, IngestionStage, MemoryCompiler,
    NormalizationStage, ProducerWorkItemId, PublicationAuthority, PublicationDisposition,
    PublicationProof, StagedDerivative, StagingInput, Visibility, WorkerLease,
};
use memory_domain::{CanonicalCommitRef, OpaqueId, ScopeKind, ScopeRef};
use memory_domain::{Claim, Memory, MemoryLifecycle, MemoryVersion};
use memory_event_store_sqlite::authoritative_fence::{
    AuthoritativeFenceProjection, AuthoritativeForgetFence, D_AUTHORITY_ISSUER,
};
use memory_storage::CommitRequest;
use memory_storage::MemoryStorage;
use memory_storage_sqlite::{
    AuthoritativeCanonicalFence, CanonicalFenceTargetKind, SqliteMemoryStorage,
};
use sha2::{Digest, Sha256};
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

static NEXT_TEST_ID: AtomicU64 = AtomicU64::new(1);

const NAMESPACE: &str = "pub-gate-fence-e2e";
const GENERATION: u64 = 1;

fn oid(value: &str) -> OpaqueId {
    OpaqueId::new(value.to_owned()).expect("valid opaque ID")
}

fn identity(value: &str) -> Identity {
    Identity::new(value.to_owned()).expect("valid compiler identity")
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: oid("scope-pub-gate"),
        scope_kind: ScopeKind::Project,
        namespace_key: NAMESPACE.to_owned(),
    }
}

fn projection() -> AuthoritativeFenceProjection {
    AuthoritativeFenceProjection {
        namespace_key: NAMESPACE.to_owned(),
        issuer: D_AUTHORITY_ISSUER.to_owned(),
        d_fence_generation: 1,
        d_commit_cursor: 1,
        i_permission_epoch: 1,
        reason_digest: "sha256:pub-gate-fence-test".to_owned(),
    }
}

struct TestDir {
    path: PathBuf,
}

impl TestDir {
    fn new(label: &str) -> Self {
        let id = NEXT_TEST_ID.fetch_add(1, Ordering::Relaxed);
        let path = std::env::temp_dir().join(format!(
            "brain-cli-pub-gate-{label}-{}-{id}",
            std::process::id()
        ));
        fs::create_dir_all(&path).expect("create isolated test directory");
        Self { path }
    }

    fn file(&self, name: &str) -> PathBuf {
        self.path.join(name)
    }
}

impl Drop for TestDir {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.path);
    }
}

fn remove_sqlite_files(path: &Path) {
    for suffix in ["", "-wal", "-shm"] {
        let candidate = if suffix.is_empty() {
            path.to_path_buf()
        } else {
            PathBuf::from(format!("{}{suffix}", path.display()))
        };
        let _ = fs::remove_file(candidate);
    }
}

fn event() -> AcceptedEvent {
    let payload = "publication gate fence integration test payload".to_owned();
    let digest = format!("sha256:{:x}", Sha256::digest(payload.as_bytes()));

    AcceptedEvent {
        event_id: identity("event-1"),
        receipt_id: identity("receipt-1"),
        payload_digest: digest,
        payload,
        compile_intent_durable: true,
    }
}

fn lease() -> WorkerLease {
    WorkerLease {
        operation_id: identity("operation-1"),
        worker_id: identity("worker-1"),
        generation: GENERATION,
    }
}

fn register_compile_inputs(
    store: &mut AdmissionStore,
    producer_work_item_id: &str,
    scopes: Vec<ScopeRef>,
) -> ProducerWorkItemId {
    let producer_id = oid("producer-identity");

    store
        .register_producer(&producer_id, "compiler-test-registry-digest")
        .expect("register producer");

    store
        .register_producer_work(ProducerRegistrationRequest {
            producer_work_item_id: oid(producer_work_item_id),
            producer_class: "compiler".to_owned(),
            producer_identity: producer_id,
            source_refs: vec![oid("event-1")],
            source_lineage_digest: "lineage-1".to_owned(),
            scope_refs: scopes.clone(),
            operation_id: oid("operation-1"),
            correlation_id: oid("correlation-1"),
            causation_id: Some(oid("cause-1")),
            admission_canonical_commit_cursor: Some(oid("canonical-commit-1")),
            canonical_commit_ref: CanonicalCommitRef::pending_d(),
            observed_fence_cursor: oid("fence-observation-0"),
            permission_epoch: oid("permission-epoch-1"),
            request_digest: "producer-request-1".to_owned(),
            producer_schema_version: "v1".to_owned(),
        })
        .expect("register producer work");

    for (index, source) in ["source-1", "source-2"].iter().enumerate() {
        let suffix = index + 1;
        store
            .register_dependency(DependencyRegistrationRequest {
                dependency_registration_id: oid(&format!("dep-{suffix}")),
                artifact_ref: oid("derivative-1"),
                artifact_version: oid("publication-1"),
                producer_work_item_id: oid(producer_work_item_id),
                derivation_run_id: oid("run-1"),
                source_ref: oid(source),
                source_version: None,
                provenance_ref: oid("provenance-1"),
                scope_refs: scopes.clone(),
                lineage_digest: "lineage-1".to_owned(),
                required_dependency_count: 2,
                request_digest: format!("digest-dep-{suffix}"),
            })
            .expect("register dependency");
    }

    let receipt = store
        .producer_receipt(&oid(producer_work_item_id))
        .expect("read producer receipt");

    assert_eq!(
        receipt.disposition,
        RegistrationDisposition::Accepted,
        "the compile fixture requires an accepted producer admission"
    );

    ProducerWorkItemId::new(oid(producer_work_item_id))
}

fn staging_input(normalized: memory_compiler::NormalizedIR) -> StagingInput {
    StagingInput {
        normalized,
        derivative_id: identity("derivative-1"),
        publication_id: identity("publication-1"),
        dependency_ids: Vec::new(),
        dependency_closure_complete: false,
        producer_admitted: false,
        canonical_commit_cursor_recorded: false,
    }
}

fn compile_fixture<A: PublicationAuthority>(
    directory: &TestDir,
    authority: A,
    scopes: Vec<ScopeRef>,
) -> (
    MemoryCompiler<A>,
    AcceptedEvent,
    StagingInput,
    WorkerLease,
    ProducerWorkItemId,
) {
    let admission_path = directory.file("admission.sqlite");
    let mut store =
        AdmissionStore::open(&admission_path).expect("open independent admission database");

    let work_id = register_compile_inputs(&mut store, "work-1", scopes);

    let input_event = event();
    let normalized = NormalizationStage::run(
        ExtractionStage::run(
            IngestionStage::run(input_event.clone(), GENERATION).expect("ingestion stage"),
            GENERATION,
        )
        .expect("extraction stage"),
        GENERATION,
    )
    .expect("normalization stage");

    (
        MemoryCompiler {
            authority,
            admission: store,
        },
        input_event,
        staging_input(normalized),
        lease(),
        work_id,
    )
}

// This authority is deliberately a test-only comparison stub.
// It returns an all-true proof to isolate the authoritative fence behavior.
// It is not evidence that the production publication authority permits visibility.
#[derive(Default)]
struct HarnessAuthority;

impl PublicationAuthority for HarnessAuthority {
    fn obtain_proof(
        &mut self,
        staged: &StagedDerivative,
        lease: &WorkerLease,
    ) -> Result<PublicationProof, CompilerError> {
        Ok(PublicationProof {
            publication_id: staged.publication_id.clone(),
            generation: lease.generation,
            producer_admitted: true,
            dependency_closure_complete: true,
            canonical_commit_confirmed: true,
            storage_prepared_hidden: true,
            publication_participant_admitted: true,
            protected_visibility_authorized: true,
        })
    }
}

// Installs the authoritative projection inside obtain_proof.
// This models a D fence being installed after the first fence observation
// but before the authority returns its publication proof.
struct RaceAuthority {
    fence_path: PathBuf,
    projection: AuthoritativeFenceProjection,
}

impl PublicationAuthority for RaceAuthority {
    fn obtain_proof(
        &mut self,
        staged: &StagedDerivative,
        lease: &WorkerLease,
    ) -> Result<PublicationProof, CompilerError> {
        let fence = AuthoritativeForgetFence::open(&self.fence_path)
            .map_err(|_| CompilerError::AdmissionStoreFailure)?;

        fence
            .apply_projection(&self.projection)
            .map_err(|_| CompilerError::AdmissionStoreFailure)?;

        Ok(PublicationProof {
            publication_id: staged.publication_id.clone(),
            generation: lease.generation,
            producer_admitted: true,
            dependency_closure_complete: true,
            canonical_commit_confirmed: true,
            storage_prepared_hidden: true,
            publication_participant_admitted: true,
            protected_visibility_authorized: true,
        })
    }
}

#[test]
fn fenced_namespace_refuses_publication_at_the_real_gate() {
    let directory = TestDir::new("fenced");
    let fence_path = directory.file("authoritative-fence.sqlite");

    let fence =
        AuthoritativeForgetFence::open(&fence_path).expect("open authoritative fence database");
    fence
        .apply_projection(&projection())
        .expect("install authoritative D/I projection");

    let gate = AuthoritativeCompilerFenceGate::open(&fence_path).expect("open compiler fence gate");

    let authority =
        AuthoritativeFencePublicationAuthority::new(HarnessAuthority, gate, vec![scope()], 1, 1);

    let (mut compiler, input_event, staging, worker_lease, work_id) =
        compile_fixture(&directory, authority, vec![scope()]);

    let result = compiler.compile(input_event, staging, worker_lease, GENERATION, &work_id);

    assert_eq!(
        result,
        Err(CompilerError::PublicationSuppressed),
        "a namespace with an authoritative D/I fence must be rejected by the real compile publication gate"
    );

    assert_ne!(
        result,
        Err(CompilerError::AdmissionStoreFailure),
        "an authoritative suppression must not be misclassified as an admission-store failure"
    );

    assert_ne!(
        result,
        Err(CompilerError::MissingProducerAdmission),
        "an authoritative suppression must not be misclassified as missing producer admission"
    );

    assert_eq!(
        compiler
            .admission
            .publication_receipt_count()
            .expect("count publication receipts"),
        0,
        "a suppressed compile must not create a publication receipt"
    );

    drop(compiler);
    drop(fence);
    remove_sqlite_files(&fence_path);
    remove_sqlite_files(&directory.file("admission.sqlite"));
}

#[test]
fn unfenced_namespace_publishes_and_persists_visible_receipt() {
    let directory = TestDir::new("unfenced");
    let fence_path = directory.file("authoritative-fence.sqlite");

    let fence =
        AuthoritativeForgetFence::open(&fence_path).expect("create empty authoritative fence");
    assert_eq!(
        fence
            .projection_for(NAMESPACE)
            .expect("read namespace projection"),
        None,
        "the positive control requires an existing fence database without a namespace projection"
    );

    let gate = AuthoritativeCompilerFenceGate::open(&fence_path).expect("open compiler fence gate");

    let authority =
        AuthoritativeFencePublicationAuthority::new(HarnessAuthority, gate, vec![scope()], 0, 0);

    let (mut compiler, input_event, staging, worker_lease, work_id) =
        compile_fixture(&directory, authority, vec![scope()]);

    let result = compiler.compile(input_event, staging, worker_lease, GENERATION, &work_id);

    let published = result.expect(
        "an unfenced namespace with a complete harness proof must reach normal publication",
    );

    assert_eq!(
        published.disposition,
        PublicationDisposition::Published,
        "the unfenced positive control must reach PublicationDisposition::Published"
    );

    assert_eq!(
        published.derivative.visibility,
        Visibility::Visible,
        "successful publication must transition the derivative to visible"
    );

    assert_eq!(
        compiler
            .admission
            .publication_receipt_count()
            .expect("count publication receipts"),
        1,
        "successful publication must persist exactly one publication receipt"
    );

    let receipt = compiler
        .admission
        .publication_receipt(&oid("compiler-publication:publication-1"))
        .expect("read persisted publication receipt");

    assert!(
        receipt.visible,
        "the persisted publication receipt must record visible=true"
    );

    drop(compiler);
    drop(fence);
    remove_sqlite_files(&fence_path);
    remove_sqlite_files(&directory.file("admission.sqlite"));
}

#[test]
fn fence_installed_during_proof_suppresses_publication() {
    let directory = TestDir::new("race");
    let fence_path = directory.file("authoritative-fence.sqlite");

    let fence =
        AuthoritativeForgetFence::open(&fence_path).expect("create empty authoritative fence");
    assert_eq!(
        fence
            .projection_for(NAMESPACE)
            .expect("read initial namespace projection"),
        None,
        "the race must begin before the namespace projection exists"
    );

    // The observed watermark is deliberately 1/1. Before installation,
    // no projection exists; after installation, the projection is current.
    // This makes the second observation distinguish suppression from stale
    // observer state.
    let gate = AuthoritativeCompilerFenceGate::open(&fence_path).expect("open compiler fence gate");

    let authority = AuthoritativeFencePublicationAuthority::new(
        RaceAuthority {
            fence_path: fence_path.clone(),
            projection: projection(),
        },
        gate,
        vec![scope()],
        1,
        1,
    );

    let (mut compiler, input_event, staging, worker_lease, work_id) =
        compile_fixture(&directory, authority, vec![scope()]);

    let result = compiler.compile(input_event, staging, worker_lease, GENERATION, &work_id);

    assert_eq!(
        result,
        Err(CompilerError::PublicationSuppressed),
        "the post-proof authoritative fence observation must suppress publication when D installs the projection during obtain_proof"
    );

    assert_eq!(
        compiler
            .admission
            .publication_receipt_count()
            .expect("count publication receipts"),
        0,
        "the TOCTOU race must fail closed before a publication receipt is written"
    );

    assert!(
        fence
            .is_namespace_fenced(NAMESPACE)
            .expect("verify race installed the authoritative projection"),
        "RaceAuthority must have installed the D/I projection during obtain_proof"
    );

    drop(compiler);
    drop(fence);
    remove_sqlite_files(&fence_path);
    remove_sqlite_files(&directory.file("admission.sqlite"));
}

#[test]
fn stale_observed_watermark_is_fail_closed_not_silently_allowed() {
    let directory = TestDir::new("stale");
    let fence_path = directory.file("authoritative-fence.sqlite");

    let fence =
        AuthoritativeForgetFence::open(&fence_path).expect("open authoritative fence database");
    fence
        .apply_projection(&projection())
        .expect("install authoritative projection");

    let gate = AuthoritativeCompilerFenceGate::open(&fence_path).expect("open compiler fence gate");

    // The projection is generation 1 / epoch 1, but the wrapper observes 0 / 0.
    // The adapter contract maps stale observed watermarks to AdmissionStoreFailure.
    let authority =
        AuthoritativeFencePublicationAuthority::new(HarnessAuthority, gate, vec![scope()], 0, 0);

    let (mut compiler, input_event, staging, worker_lease, work_id) =
        compile_fixture(&directory, authority, vec![scope()]);

    let result = compiler.compile(input_event, staging, worker_lease, GENERATION, &work_id);

    assert_eq!(
        result,
        Err(CompilerError::AdmissionStoreFailure),
        "an observer watermark behind the authoritative projection must fail closed as an authority observation failure"
    );

    assert_ne!(
        result,
        Err(CompilerError::PublicationSuppressed),
        "stale observer state is distinct from a current observation of an installed fence"
    );

    assert_eq!(
        compiler
            .admission
            .publication_receipt_count()
            .expect("count publication receipts"),
        0,
        "a stale watermark must never produce a publication receipt"
    );

    drop(compiler);
    drop(fence);
    remove_sqlite_files(&fence_path);
    remove_sqlite_files(&directory.file("admission.sqlite"));
}

fn commit_memory(
    storage: &mut SqliteMemoryStorage,
    memory_id: &OpaqueId,
    version_id: &OpaqueId,
    version_number: u64,
    parent_version_id: Option<OpaqueId>,
    scopes: &[ScopeRef],
) {
    let version = MemoryVersion {
        memory_version_id: version_id.clone(),
        memory_id: memory_id.clone(),
        version_number,
        parent_version_id: parent_version_id.clone(),
        created_at: "2026-12-01T00:00:00Z".to_owned(),
        author_kind: "test".to_owned(),
        change_reason: "pub gate version fence e2e".to_owned(),
        claims: Vec::<Claim>::new(),
        entity_refs: Vec::new(),
        relation_refs: Vec::new(),
        source_refs: Vec::new(),
        provenance_refs: Vec::new(),
        content_digest: format!("digest-version-{version_number}"),
        schema_version: "v1".to_owned(),
    };

    if version_number == 1 {
        storage
            .create_memory(
                Memory {
                    memory_id: memory_id.clone(),
                    memory_kind: "semantic".to_owned(),
                    scope_refs: scopes.to_vec(),
                    current_version_id: None,
                    lifecycle_state: MemoryLifecycle::Active,
                    retention_class: "standard".to_owned(),
                    sensitivity: "normal".to_owned(),
                    created_at: "2026-12-01T00:00:00Z".to_owned(),
                    updated_at: "2026-12-01T00:00:00Z".to_owned(),
                },
                scopes,
            )
            .expect("create memory");
    }

    storage
        .commit_version(
            CommitRequest {
                memory_id: memory_id.clone(),
                expected_current_version: parent_version_id,
                new_version: version,
                idempotency_key: format!("commit-version-{version_number}"),
                request_digest: format!("commit-digest-{version_number}"),
            },
            scopes,
        )
        .expect("commit memory version");
}

#[test]
fn version_level_fence_filters_without_marking_memory_forgotten() {
    let directory = TestDir::new("version");
    let storage_path = directory.file("canonical-storage.sqlite");
    let compiler_fence_path = directory.file("compiler-authoritative-fence.sqlite");

    let scopes = vec![scope()];
    let memory_id = oid("version-fence-memory");
    let v1 = oid("version-fence-v1");
    let v2 = oid("version-fence-v2");

    let mut storage = SqliteMemoryStorage::open(&storage_path).expect("open canonical storage");

    commit_memory(&mut storage, &memory_id, &v1, 1, None, &scopes);

    commit_memory(&mut storage, &memory_id, &v2, 2, Some(v1.clone()), &scopes);

    let version_fence = AuthoritativeCanonicalFence {
        target_kind: CanonicalFenceTargetKind::Version,
        target_id: v1.clone(),
        memory_id: memory_id.clone(),
        d_fence_generation: 1,
        d_commit_cursor: 1,
        i_permission_epoch: 1,
        reason_digest: "sha256:version-level-forget".to_owned(),
    };

    storage
        .apply_authoritative_forget_fence(&version_fence, &scopes)
        .expect("apply authoritative Version fence");

    // Preserve the existing f_tc_04 contract:
    // Version-level forget filters only the targeted version. It must not
    // transition the owning Memory lifecycle to Forgotten.
    assert_eq!(
        storage
            .read_version(&memory_id, &v1, &scopes)
            .expect("read fenced version"),
        None,
        "f_tc_04: the Version-fenced v1 must be filtered from read_version"
    );

    assert!(
        storage
            .read_version(&memory_id, &v2, &scopes)
            .expect("read sibling version")
            .is_some(),
        "f_tc_04: the unfenced sibling v2 must remain readable"
    );

    assert!(
        storage
            .read_current(&memory_id, &scopes)
            .expect("read current version")
            .is_some(),
        "f_tc_04: the Memory current version must remain readable"
    );

    let memory = storage
        .read_memory(&memory_id, &scopes)
        .expect("read memory lifecycle")
        .expect("memory must remain present");

    assert_eq!(
        memory.lifecycle_state,
        MemoryLifecycle::Active,
        "a Version-level fence must not mark the owning Memory as Forgotten"
    );

    // A Version fence is a target-level canonical storage filter.
    // The compiler adapter is namespace-projection based; an empty
    // namespace projection must therefore not suppress this publication.
    let compiler_fence = AuthoritativeForgetFence::open(&compiler_fence_path)
        .expect("create independent empty compiler fence database");

    assert_eq!(
        compiler_fence
            .projection_for(NAMESPACE)
            .expect("read compiler namespace projection"),
        None,
        "a Version-level canonical fence must not create a namespace-level compiler projection"
    );

    let gate = AuthoritativeCompilerFenceGate::open(&compiler_fence_path)
        .expect("open compiler namespace gate");

    let authority =
        AuthoritativeFencePublicationAuthority::new(HarnessAuthority, gate, scopes.clone(), 0, 0);

    let (mut compiler, input_event, staging, worker_lease, work_id) =
        compile_fixture(&directory, authority, scopes);

    let result = compiler.compile(input_event, staging, worker_lease, GENERATION, &work_id);

    let published = result.expect(
        "a Version-level fence without a namespace projection must not suppress namespace publication",
    );

    assert_eq!(
        published.disposition,
        PublicationDisposition::Published,
        "Version-level filtering must not be reinterpreted as namespace-level publication suppression"
    );

    assert_eq!(
        published.derivative.visibility,
        Visibility::Visible,
        "the Version-level fence must not prevent the independent namespace publication"
    );

    let receipt = compiler
        .admission
        .publication_receipt(&oid("compiler-publication:publication-1"))
        .expect("read publication receipt");

    assert!(
        receipt.visible,
        "the Version-level fence positive control must persist a visible publication receipt"
    );

    drop(compiler);
    drop(compiler_fence);
    drop(storage);

    remove_sqlite_files(&compiler_fence_path);
    remove_sqlite_files(&directory.file("admission.sqlite"));
    remove_sqlite_files(&storage_path);
}
