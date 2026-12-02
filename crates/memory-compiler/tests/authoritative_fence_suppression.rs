#![cfg(feature = "sqlite")]

use memory_compiler::admission::{
    AdmissionStore, DependencyRegistrationRequest, ProducerRegistrationRequest,
};
use memory_compiler::authoritative_fence::{
    AuthoritativeCompilerFenceError, AuthoritativeCompilerFenceGate,
    AuthoritativeFencePublicationAuthority,
};
use memory_compiler::{
    AcceptedEvent, CompilerError, ExtractionStage, Identity, IngestionStage, MemoryCompiler,
    NormalizationStage, ProducerWorkItemId, Provenance, PublicationAuthority,
    PublicationDisposition, PublicationProof, StageName, StagedDerivative, StagingInput,
    Visibility, WorkerLease, COMPILER_VERSION,
};
use memory_domain::{CanonicalCommitRef, OpaqueId, ScopeKind, ScopeRef};
use memory_event_store_sqlite::authoritative_fence::{
    AuthoritativeFenceProjection, AuthoritativeForgetFence, D_AUTHORITY_ISSUER,
};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::Arc;

static NEXT_FILE_ID: AtomicU64 = AtomicU64::new(0);

fn temp_path(name: &str) -> PathBuf {
    let id = NEXT_FILE_ID.fetch_add(1, Ordering::Relaxed);
    std::env::temp_dir().join(format!(
        "compiler-authoritative-fence-{name}-{}-{id}.sqlite",
        std::process::id()
    ))
}

fn cleanup(path: &Path) {
    let _ = std::fs::remove_file(path);
    for suffix in ["-wal", "-shm"] {
        let mut sidecar = path.as_os_str().to_os_string();
        sidecar.push(suffix);
        let _ = std::fs::remove_file(PathBuf::from(sidecar));
    }
}

fn scope(namespace: &str) -> ScopeRef {
    ScopeRef {
        scope_id: OpaqueId::new(format!("scope-{namespace}")).unwrap(),
        scope_kind: ScopeKind::User,
        namespace_key: namespace.to_owned(),
    }
}

fn projection(namespace: &str) -> AuthoritativeFenceProjection {
    AuthoritativeFenceProjection {
        namespace_key: namespace.to_owned(),
        issuer: D_AUTHORITY_ISSUER.to_owned(),
        d_fence_generation: 5,
        d_commit_cursor: 100,
        i_permission_epoch: 3,
        reason_digest: "sha256:compiler-fence-test".to_owned(),
    }
}

fn staged() -> StagedDerivative {
    let identity = |value: &str| Identity(value.to_owned());

    StagedDerivative {
        derivative_id: identity("derivative-1"),
        publication_id: identity("publication-1"),
        event_id: identity("event-1"),
        values: vec!["value".to_owned()],
        dependency_ids: vec![identity("event-1")],
        dependency_closure_digest: "sha256:dependencies".to_owned(),
        visibility: Visibility::Hidden,
        provenance: Provenance {
            source_event_id: identity("event-1"),
            source_payload_digest: "sha256:source".to_owned(),
            payload_digest_algorithm: "sha256".to_owned(),
            canonicalization_version: "raw-v1".to_owned(),
            stage_output_id: identity("stage-output-1"),
            upstream_outputs: Vec::new(),
            compiler_version: COMPILER_VERSION.to_owned(),
            parameter_digest: "sha256:parameters".to_owned(),
            stage_name: StageName::Staging,
            attempt_generation: 1,
        },
    }
}

fn lease() -> WorkerLease {
    WorkerLease {
        operation_id: Identity("operation-1".to_owned()),
        worker_id: Identity("worker-1".to_owned()),
        generation: 1,
    }
}

#[derive(Clone)]
struct DummyAuthority {
    calls: Arc<AtomicU64>,
}

impl DummyAuthority {
    fn new() -> Self {
        Self {
            calls: Arc::new(AtomicU64::new(0)),
        }
    }

    fn call_count(&self) -> u64 {
        self.calls.load(Ordering::SeqCst)
    }
}

impl PublicationAuthority for DummyAuthority {
    fn obtain_proof(
        &mut self,
        staged: &StagedDerivative,
        lease: &WorkerLease,
    ) -> Result<PublicationProof, CompilerError> {
        self.calls.fetch_add(1, Ordering::SeqCst);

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

    // Test double: no authority snapshot to re-read.
    fn revalidate_commit(&mut self, _staged: &StagedDerivative) -> Result<(), CompilerError> {
        Ok(())
    }
}

fn authority(
    path: &Path,
    inner: DummyAuthority,
    scopes: Vec<ScopeRef>,
    d_generation: u64,
    i_epoch: u64,
) -> AuthoritativeFencePublicationAuthority<DummyAuthority> {
    let gate = AuthoritativeCompilerFenceGate::open(path).unwrap();
    AuthoritativeFencePublicationAuthority::new(inner, gate, scopes, d_generation, i_epoch)
}

#[test]
fn unfenced_scope_with_current_watermarks_is_allowed_and_delegates() {
    let path = temp_path("allowed");
    let inner = DummyAuthority::new();
    let calls = inner.clone();
    let mut wrapped = authority(&path, inner, vec![scope("user:alice")], 0, 0);

    let proof = wrapped.obtain_proof(&staged(), &lease()).unwrap();

    assert!(proof.producer_admitted);
    assert_eq!(proof.publication_id, Identity("publication-1".into()));
    assert_eq!(calls.call_count(), 1);

    cleanup(&path);
}

#[test]
fn fenced_scope_suppresses_publication_even_when_inner_authority_allows() {
    let path = temp_path("single");
    let fence = AuthoritativeForgetFence::open(&path).unwrap();
    fence.apply_projection(&projection("user:alice")).unwrap();
    drop(fence);

    let inner = DummyAuthority::new();
    let calls = inner.clone();
    let mut wrapped = authority(&path, inner, vec![scope("user:alice")], 5, 3);

    assert_eq!(
        wrapped.obtain_proof(&staged(), &lease()),
        Err(CompilerError::PublicationSuppressed)
    );
    assert_eq!(calls.call_count(), 0);

    cleanup(&path);
}

#[test]
fn multi_scope_publication_suppresses_when_any_scope_is_fenced() {
    let path = temp_path("multi");
    let fence = AuthoritativeForgetFence::open(&path).unwrap();
    fence.apply_projection(&projection("user:bob")).unwrap();
    drop(fence);

    let inner = DummyAuthority::new();
    let calls = inner.clone();
    let mut wrapped = authority(
        &path,
        inner,
        vec![scope("user:alice"), scope("user:bob")],
        5,
        3,
    );

    assert_eq!(
        wrapped.obtain_proof(&staged(), &lease()),
        Err(CompilerError::PublicationSuppressed)
    );
    assert_eq!(calls.call_count(), 0);

    cleanup(&path);
}

#[test]
fn stale_observed_watermarks_fail_closed() {
    let path = temp_path("stale");
    let fence = AuthoritativeForgetFence::open(&path).unwrap();
    fence.apply_projection(&projection("user:alice")).unwrap();

    let gate = AuthoritativeCompilerFenceGate::from_fence(fence);
    assert!(matches!(
        gate.evaluate_scopes(&[scope("user:alice")], 4, 3),
        Err(AuthoritativeCompilerFenceError::StaleObservedWatermark {
            observed_d_fence_generation: 4,
            authoritative_d_fence_generation: 5,
            observed_i_permission_epoch: 3,
            authoritative_i_permission_epoch: 3,
        })
    ));

    let inner = DummyAuthority::new();
    let calls = inner.clone();
    let mut wrapped =
        AuthoritativeFencePublicationAuthority::new(inner, gate, vec![scope("user:alice")], 4, 3);

    assert_eq!(
        wrapped.obtain_proof(&staged(), &lease()),
        Err(CompilerError::AdmissionStoreFailure)
    );
    assert_eq!(calls.call_count(), 0);

    cleanup(&path);
}

#[test]
fn empty_scope_list_fails_closed() {
    let path = temp_path("empty");
    let gate = AuthoritativeCompilerFenceGate::open(&path).unwrap();

    assert!(matches!(
        gate.evaluate_scopes(&[], 0, 0),
        Err(AuthoritativeCompilerFenceError::EmptyScopeList)
    ));

    let inner = DummyAuthority::new();
    let calls = inner.clone();
    let mut wrapped = AuthoritativeFencePublicationAuthority::new(inner, gate, Vec::new(), 0, 0);

    assert_eq!(
        wrapped.obtain_proof(&staged(), &lease()),
        Err(CompilerError::AdmissionStoreFailure)
    );
    assert_eq!(calls.call_count(), 0);

    cleanup(&path);
}

// --- commit-point revalidation ---------------------------------------------
//
// A write carries the fence watermark it observed while it was staged. The
// publication gate answers before the commit, so a fence installed in between
// has to be re-read at the commit point. Otherwise "stage, forget, commit" is a
// silent resurrection channel: the projection lands after the Forget.

const PAYLOAD: &str = "First sentence. Second sentence! Third one?";
const PAYLOAD_DIGEST: &str =
    "sha256:6c6885d7d1b77faf059ec91410374c984456b0dff2dcdb268f63b50cff0c25f0";

fn oid(value: &str) -> OpaqueId {
    OpaqueId::new(value).unwrap()
}

fn accepted_event() -> AcceptedEvent {
    AcceptedEvent {
        event_id: Identity("event-1".to_owned()),
        receipt_id: Identity("receipt-1".to_owned()),
        payload_digest: PAYLOAD_DIGEST.to_owned(),
        payload: PAYLOAD.to_owned(),
        compile_intent_durable: true,
    }
}

fn staging_input() -> StagingInput {
    let ingested = IngestionStage::run(accepted_event(), 1).unwrap();
    let extracted = ExtractionStage::run(ingested, 1).unwrap();
    let normalized = NormalizationStage::run(extracted, 1).unwrap();
    StagingInput {
        normalized,
        derivative_id: Identity("derivative-1".to_owned()),
        publication_id: Identity("publication-1".to_owned()),
        dependency_ids: vec![
            Identity("event-1".to_owned()),
            Identity("source-1".to_owned()),
        ],
        dependency_closure_complete: true,
        producer_admitted: true,
        canonical_commit_cursor_recorded: true,
    }
}

fn register_compile_inputs(store: &mut AdmissionStore) -> ProducerWorkItemId {
    let producer_id = oid("producer-identity");
    store
        .register_producer(&producer_id, "compiler-test-registry-digest")
        .unwrap();
    let work_id = oid("work-1");
    store
        .register_producer_work(ProducerRegistrationRequest {
            producer_work_item_id: work_id.clone(),
            producer_class: "compiler".into(),
            producer_identity: oid("producer-identity"),
            source_refs: vec![oid("event-1")],
            source_lineage_digest: "lineage-1".into(),
            scope_refs: vec![scope("user:alice")],
            operation_id: oid("operation-1"),
            correlation_id: oid("correlation-1"),
            causation_id: Some(oid("cause-1")),
            admission_canonical_commit_cursor: Some(oid("canonical-commit-1")),
            canonical_commit_ref: CanonicalCommitRef::pending_d(),
            observed_fence_cursor: oid("fence-observation-0"),
            permission_epoch: oid("permission-epoch-1"),
            request_digest: "producer-request-1".into(),
            producer_schema_version: "v1".into(),
        })
        .unwrap();
    for (edge, source) in [("dep-1", "source-1"), ("dep-2", "source-2")] {
        store
            .register_dependency(DependencyRegistrationRequest {
                dependency_registration_id: oid(edge),
                artifact_ref: oid("derivative-1"),
                artifact_version: oid("publication-1"),
                producer_work_item_id: work_id.clone(),
                derivation_run_id: oid("run-1"),
                source_ref: oid(source),
                source_version: None,
                provenance_ref: oid("provenance-1"),
                scope_refs: vec![scope("user:alice")],
                lineage_digest: "lineage-1".into(),
                required_dependency_count: 2,
                request_digest: format!("digest-{edge}"),
            })
            .unwrap();
    }
    ProducerWorkItemId::new(work_id)
}

/// Approves the gate, then records the Forget that the approval never saw.
struct FenceLandsAfterGate {
    path: PathBuf,
    namespace: String,
    calls: Arc<AtomicU64>,
}

impl PublicationAuthority for FenceLandsAfterGate {
    fn obtain_proof(
        &mut self,
        staged: &StagedDerivative,
        lease: &WorkerLease,
    ) -> Result<PublicationProof, CompilerError> {
        self.calls.fetch_add(1, Ordering::SeqCst);
        AuthoritativeForgetFence::open(&self.path)
            .unwrap()
            .apply_projection(&projection(&self.namespace))
            .unwrap();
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

    fn revalidate_commit(&mut self, _staged: &StagedDerivative) -> Result<(), CompilerError> {
        Ok(())
    }
}

#[test]
fn compile_commit_refuses_write_staged_before_a_fence_it_never_observed() {
    let path = temp_path("commit-race");
    let mut admission = AdmissionStore::in_memory().unwrap();
    let work_id = register_compile_inputs(&mut admission);

    let inner = FenceLandsAfterGate {
        path: path.clone(),
        namespace: "user:alice".to_owned(),
        calls: Arc::new(AtomicU64::new(0)),
    };
    let calls = inner.calls.clone();
    let gate = AuthoritativeCompilerFenceGate::open(&path).unwrap();
    let authority =
        AuthoritativeFencePublicationAuthority::new(inner, gate, vec![scope("user:alice")], 0, 0);
    let mut compiler = MemoryCompiler {
        authority,
        admission,
    };

    assert_eq!(
        compiler.compile(accepted_event(), staging_input(), lease(), 1, &work_id),
        Err(CompilerError::PublicationSuppressed)
    );

    // The gate ran and approved; the commit recheck is what refused. The inner
    // authority is never asked again once the recheck fails.
    assert_eq!(calls.load(Ordering::SeqCst), 1);
    // No residue: no receipt row, and the fence that caused the refusal is the
    // durable one that arrived after staging.
    assert_eq!(compiler.admission.publication_receipt_count().unwrap(), 0);
    assert!(AuthoritativeForgetFence::open(&path)
        .unwrap()
        .is_namespace_fenced("user:alice")
        .unwrap());

    cleanup(&path);
}

#[test]
fn compile_commit_succeeds_when_the_fence_predates_staging_outside_its_scope() {
    let path = temp_path("commit-clean");
    let mut admission = AdmissionStore::in_memory().unwrap();
    let work_id = register_compile_inputs(&mut admission);

    // The fence exists before staging, but for a namespace the write does not
    // touch. Per-namespace authority must not turn into a global stop.
    AuthoritativeForgetFence::open(&path)
        .unwrap()
        .apply_projection(&projection("user:someone-else"))
        .unwrap();

    let inner = DummyAuthority::new();
    let calls = inner.clone();
    let gate = AuthoritativeCompilerFenceGate::open(&path).unwrap();
    let authority =
        AuthoritativeFencePublicationAuthority::new(inner, gate, vec![scope("user:alice")], 0, 0);
    let mut compiler = MemoryCompiler {
        authority,
        admission,
    };

    let published = compiler
        .compile(accepted_event(), staging_input(), lease(), 1, &work_id)
        .unwrap();

    assert_eq!(published.disposition, PublicationDisposition::Published);
    assert_eq!(published.derivative.visibility, Visibility::Visible);
    assert_eq!(calls.call_count(), 1);
    assert_eq!(compiler.admission.publication_receipt_count().unwrap(), 1);

    cleanup(&path);
}

/// Runs the real fence recheck, then lands a projection before returning.
///
/// The window under test is the span between the commit-point recheck and the
/// receipt write. Nothing in the compiler can inject into that span, so this
/// decorator stands exactly at its start: the wrapped recheck has already read
/// the projections and answered `Allowed`.
struct FenceLandsAfterRecheck<A: PublicationAuthority> {
    inner: AuthoritativeFencePublicationAuthority<A>,
    path: PathBuf,
    namespace: String,
    armed: bool,
}

impl<A: PublicationAuthority> PublicationAuthority for FenceLandsAfterRecheck<A> {
    fn obtain_proof(
        &mut self,
        staged: &StagedDerivative,
        lease: &WorkerLease,
    ) -> Result<PublicationProof, CompilerError> {
        self.inner.obtain_proof(staged, lease)
    }

    fn revalidate_commit(&mut self, staged: &StagedDerivative) -> Result<(), CompilerError> {
        self.inner.revalidate_commit(staged)?;
        if self.armed {
            self.armed = false;
            AuthoritativeForgetFence::open(&self.path)
                .unwrap()
                .apply_projection(&projection(&self.namespace))
                .unwrap();
        }
        Ok(())
    }
}

/// Pins the transaction boundary instead of implying there is none.
///
/// The D projections live in their own database file, so the commit-point
/// recheck and the publication receipt are two transactions on two connections.
/// A fence that commits after the recheck read is therefore not seen by the
/// receipt write, and this write is reported `Published`. The window is the
/// in-flight span only: the projection is durable, so the same write replayed
/// against it is refused. Shrinking the span further would need the recheck
/// inside `final_publication_gate`'s transaction, which cannot make a cross-file
/// read atomic and would need a refusal code `AdmissionError` does not carry.
#[test]
fn commit_recheck_and_receipt_write_are_separate_transactions() {
    let path = temp_path("commit-window");
    let mut admission = AdmissionStore::in_memory().unwrap();
    let work_id = register_compile_inputs(&mut admission);

    let inner = DummyAuthority::new();
    let gate = AuthoritativeCompilerFenceGate::open(&path).unwrap();
    let proposed =
        AuthoritativeFencePublicationAuthority::new(inner, gate, vec![scope("user:alice")], 0, 0);
    let mut compiler = MemoryCompiler {
        authority: FenceLandsAfterRecheck {
            inner: proposed,
            path: path.clone(),
            namespace: "user:alice".to_owned(),
            armed: true,
        },
        admission,
    };

    // The recheck ran and allowed; the fence landed after it; the receipt still
    // wrote. This is the documented residual, not a passing grade.
    let published = compiler
        .compile(accepted_event(), staging_input(), lease(), 1, &work_id)
        .unwrap();
    assert_eq!(published.disposition, PublicationDisposition::Published);
    assert_eq!(published.derivative.visibility, Visibility::Visible);
    assert_eq!(compiler.admission.publication_receipt_count().unwrap(), 1);

    // The same write against the now-durable fence is refused, so the residual
    // is bounded by the in-flight span and cannot be replayed. The refusal comes
    // from the staging-time gate, which still reports a moved watermark as
    // `AdmissionStoreFailure` (`obtain_proof`'s historical mapping); only the
    // commit-point recheck names it `PublicationSuppressed`.
    assert_eq!(
        compiler.compile(accepted_event(), staging_input(), lease(), 1, &work_id),
        Err(CompilerError::AdmissionStoreFailure)
    );
    assert_eq!(compiler.admission.publication_receipt_count().unwrap(), 1);

    cleanup(&path);
}
