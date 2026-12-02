#![cfg(feature = "event-store")]

use memory_compiler::authoritative_fence::{
    AuthoritativeCompilerFenceError, AuthoritativeCompilerFenceGate,
    AuthoritativeFencePublicationAuthority,
};
use memory_compiler::{
    CompilerError, Identity, Provenance, PublicationAuthority, PublicationProof, StageName,
    StagedDerivative, Visibility, WorkerLease, COMPILER_VERSION,
};
use memory_domain::{OpaqueId, ScopeKind, ScopeRef};
use memory_event_store::ports::{FenceProjection, FenceProjectionSource};
use std::collections::HashMap;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::Arc;

fn scope(namespace: &str) -> ScopeRef {
    ScopeRef {
        scope_id: OpaqueId::new(format!("scope-{namespace}")).unwrap(),
        scope_kind: ScopeKind::User,
        namespace_key: namespace.to_owned(),
    }
}

/// Test double for the injected projection source: the gate must not care
/// which store answered.
#[derive(Clone, Default)]
struct FakeFence {
    projections: HashMap<String, FenceProjection>,
}

impl FakeFence {
    fn with(namespace: &str) -> Self {
        let mut projections = HashMap::new();
        projections.insert(
            namespace.to_owned(),
            FenceProjection {
                namespace_key: namespace.to_owned(),
                d_fence_generation: 5,
                i_permission_epoch: 3,
            },
        );
        Self { projections }
    }
}

impl FenceProjectionSource for FakeFence {
    fn projection_for(&self, namespace_key: &str) -> Result<Option<FenceProjection>, String> {
        Ok(self.projections.get(namespace_key).cloned())
    }
}

fn gate(fence: FakeFence) -> AuthoritativeCompilerFenceGate {
    AuthoritativeCompilerFenceGate::new(Arc::new(fence))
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
}

#[test]
fn unfenced_scope_with_current_watermarks_is_allowed_and_delegates() {
    let inner = DummyAuthority::new();
    let calls = inner.clone();
    let mut wrapped = AuthoritativeFencePublicationAuthority::new(
        inner,
        gate(FakeFence::default()),
        vec![scope("user:alice")],
        0,
        0,
    );

    let proof = wrapped.obtain_proof(&staged(), &lease()).unwrap();

    assert!(proof.producer_admitted);
    assert_eq!(proof.publication_id, Identity("publication-1".into()));
    assert_eq!(calls.call_count(), 1);
}

#[test]
fn fenced_scope_suppresses_publication_even_when_inner_authority_allows() {
    let inner = DummyAuthority::new();
    let calls = inner.clone();
    let mut wrapped = AuthoritativeFencePublicationAuthority::new(
        inner,
        gate(FakeFence::with("user:alice")),
        vec![scope("user:alice")],
        5,
        3,
    );

    assert_eq!(
        wrapped.obtain_proof(&staged(), &lease()),
        Err(CompilerError::PublicationSuppressed)
    );
    assert_eq!(calls.call_count(), 0);
}

#[test]
fn multi_scope_publication_suppresses_when_any_scope_is_fenced() {
    let inner = DummyAuthority::new();
    let calls = inner.clone();
    let mut wrapped = AuthoritativeFencePublicationAuthority::new(
        inner,
        gate(FakeFence::with("user:bob")),
        vec![scope("user:alice"), scope("user:bob")],
        5,
        3,
    );

    assert_eq!(
        wrapped.obtain_proof(&staged(), &lease()),
        Err(CompilerError::PublicationSuppressed)
    );
    assert_eq!(calls.call_count(), 0);
}

#[test]
fn stale_observed_watermarks_fail_closed() {
    let fence = gate(FakeFence::with("user:alice"));
    assert!(matches!(
        fence.evaluate_scopes(&[scope("user:alice")], 4, 3),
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
        AuthoritativeFencePublicationAuthority::new(inner, fence, vec![scope("user:alice")], 4, 3);

    assert_eq!(
        wrapped.obtain_proof(&staged(), &lease()),
        Err(CompilerError::AdmissionStoreFailure)
    );
    assert_eq!(calls.call_count(), 0);
}

#[test]
fn empty_scope_list_fails_closed() {
    let fence = gate(FakeFence::default());

    assert!(matches!(
        fence.evaluate_scopes(&[], 0, 0),
        Err(AuthoritativeCompilerFenceError::EmptyScopeList)
    ));

    let inner = DummyAuthority::new();
    let calls = inner.clone();
    let mut wrapped = AuthoritativeFencePublicationAuthority::new(inner, fence, Vec::new(), 0, 0);

    assert_eq!(
        wrapped.obtain_proof(&staged(), &lease()),
        Err(CompilerError::AdmissionStoreFailure)
    );
    assert_eq!(calls.call_count(), 0);
}
