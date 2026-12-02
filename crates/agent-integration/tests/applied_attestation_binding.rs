use agent_integration::{
    managed_region_digest, ApplyOutcome, AttestationError, BoundAppliedAttestation,
    BoundDeliveryRecord, BoundDeliveryState, ContextDeliveryAdapter, DeliveryIdentity,
    DeliveryPayload, FileContextDeliveryAdapter,
};
use memory_context::{
    build_context, ContextBudget, ContextCandidate, ContextIdentity, ContextTier,
};
use memory_domain::{MemoryLifecycle, OpaqueId, ScopeKind, ScopeRef};
use std::fs;
use std::path::PathBuf;
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::{SystemTime, UNIX_EPOCH};

static TEMP_DIR_COUNTER: AtomicU64 = AtomicU64::new(0);
const REGION: &[u8] = b"managed memory bytes at the inference boundary";

struct TempDir(PathBuf);

impl TempDir {
    fn new() -> Self {
        let timestamp = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .expect("system clock must be after UNIX epoch")
            .as_nanos();
        let counter = TEMP_DIR_COUNTER.fetch_add(1, Ordering::Relaxed);
        let path = std::env::temp_dir().join(format!(
            "applied-attestation-binding-{}-{timestamp}-{counter}",
            std::process::id()
        ));
        fs::create_dir(&path).expect("temporary directory must be created");
        Self(path)
    }

    fn path(&self) -> &std::path::Path {
        &self.0
    }
}

impl Drop for TempDir {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("fixture ID must be valid")
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("scope-1"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:attestation-binding-test".into(),
    }
}

fn context_identity() -> ContextIdentity {
    ContextIdentity {
        context_id: id("context-1"),
        scope_refs: vec![scope()],
        agent_id: id("agent-1"),
        agent_instance_id: id("agent-instance-1"),
        session_id: id("session-attestation"),
        task_id: None,
        environment_id: None,
        purpose: "applied attestation binding test".into(),
        schema_version: "1".into(),
    }
}

fn snapshot() -> memory_context::ContextSnapshot {
    let candidate = ContextCandidate {
        entry_id: id("entry-1"),
        memory_id: id("memory-1"),
        memory_version_id: id("memory-version-1"),
        memory_lifecycle: MemoryLifecycle::Active,
        scope_refs: vec![scope()],
        tier: ContextTier::P0,
        priority: 100,
        activation_reason: "test fixture".into(),
        rendered_content: "managed memory content".into(),
        source_refs: vec![id("source-1")],
        evidence_refs: vec![id("evidence-1")],
        epistemic_qualifiers: vec![],
        content_hash: "sha256:test-content".into(),
    };
    build_context(
        context_identity(),
        1,
        ContextBudget {
            max_entries: 8,
            max_rendered_bytes: 4096,
        },
        vec![candidate],
    )
    .expect("valid context snapshot")
}

fn delivery_identity() -> DeliveryIdentity {
    DeliveryIdentity {
        delivery_id: "delivery-1871".into(),
        context_id: "context-1".into(),
        context_session_id: "session-1".into(),
        target_context_version: 42,
        adapter_id: "adapter-1".into(),
        adapter_instance_id: "adapter-instance-1".into(),
        agent_instance_id: "agent-instance-1".into(),
        boundary_id: "boundary-1".into(),
        applied_at: "2026-12-01T12:00:00Z".into(),
    }
}

fn attestation(identity: &DeliveryIdentity, region: &[u8]) -> BoundAppliedAttestation {
    BoundAppliedAttestation {
        delivery_id: identity.delivery_id.clone(),
        context_id: identity.context_id.clone(),
        context_session_id: identity.context_session_id.clone(),
        target_context_version: identity.target_context_version,
        adapter_id: identity.adapter_id.clone(),
        adapter_instance_id: identity.adapter_instance_id.clone(),
        agent_instance_id: identity.agent_instance_id.clone(),
        boundary_id: identity.boundary_id.clone(),
        applied_at: identity.applied_at.clone(),
        managed_region_digest: managed_region_digest(region),
    }
}

fn accepted_record(identity: DeliveryIdentity) -> BoundDeliveryRecord {
    let mut record = BoundDeliveryRecord::new(identity).expect("valid delivery identity");
    record.mark_received().expect("delivery can be received");
    record
        .mark_accepted()
        .expect("received delivery can be accepted");
    record
}

#[test]
fn file_adapter_reports_local_materialization_and_idempotent_replay() {
    let root = TempDir::new();
    let snapshot = snapshot();
    let payload = DeliveryPayload::from_snapshot(&snapshot).expect("valid delivery payload");
    let mut adapter =
        FileContextDeliveryAdapter::open(root.path()).expect("open file delivery adapter");

    assert_eq!(
        adapter.apply("session-attestation", payload.clone()),
        Ok(ApplyOutcome::MaterializedLocally)
    );
    assert_eq!(
        adapter.apply("session-attestation", payload),
        Ok(ApplyOutcome::AlreadyMaterializedLocally)
    );
    assert_eq!(
        adapter
            .applied_snapshot("session-attestation")
            .expect("locally materialized snapshot exists")
            .version(),
        snapshot.context_version
    );
}

#[test]
fn local_materialization_cannot_advance_attestation_to_applied() {
    let identity = delivery_identity();
    let mut record = BoundDeliveryRecord::new(identity.clone()).expect("valid identity");
    record
        .mark_materialized_locally()
        .expect("local materialization is a valid state");
    assert_eq!(record.state(), BoundDeliveryState::MaterializedLocally);
    assert_eq!(
        record.verify_and_record_applied(attestation(&identity, REGION), REGION),
        Err(AttestationError::InvalidState)
    );
    assert_eq!(record.state(), BoundDeliveryState::MaterializedLocally);
}

#[test]
fn modified_managed_region_digest_is_rejected_without_advancing_state() {
    let modified = b"managed region: tampered content";
    let identity = delivery_identity();
    let mut record = accepted_record(identity.clone());

    assert_eq!(
        record.verify_and_record_applied(attestation(&identity, REGION), modified),
        Err(AttestationError::DigestMismatch)
    );
    assert_eq!(record.state(), BoundDeliveryState::Accepted);
    assert!(record.applied_attestation().is_none());
}

#[test]
fn missing_or_mismatched_required_identity_fields_fail_closed() {
    let identity = delivery_identity();

    let mut missing_delivery = attestation(&identity, REGION);
    missing_delivery.delivery_id.clear();
    let mut record = accepted_record(identity.clone());
    assert_eq!(
        record.verify_and_record_applied(missing_delivery, REGION),
        Err(AttestationError::EmptyField("delivery_id"))
    );

    let mut mismatched_delivery = attestation(&identity, REGION);
    mismatched_delivery.delivery_id = "other-delivery".into();
    let mut record = accepted_record(identity.clone());
    assert_eq!(
        record.verify_and_record_applied(mismatched_delivery, REGION),
        Err(AttestationError::IdentityMismatch("delivery_id"))
    );

    let mut missing_context = attestation(&identity, REGION);
    missing_context.context_id.clear();
    let mut record = accepted_record(identity.clone());
    assert_eq!(
        record.verify_and_record_applied(missing_context, REGION),
        Err(AttestationError::EmptyField("context_id"))
    );

    let mut mismatched_context = attestation(&identity, REGION);
    mismatched_context.context_id = "other-context".into();
    let mut record = accepted_record(identity.clone());
    assert_eq!(
        record.verify_and_record_applied(mismatched_context, REGION),
        Err(AttestationError::IdentityMismatch("context_id"))
    );

    let mut mismatched_version = attestation(&identity, REGION);
    mismatched_version.target_context_version += 1;
    let mut record = accepted_record(identity.clone());
    assert_eq!(
        record.verify_and_record_applied(mismatched_version, REGION),
        Err(AttestationError::IdentityMismatch("target_context_version"))
    );

    let mut missing_boundary = attestation(&identity, REGION);
    missing_boundary.boundary_id.clear();
    let mut record = accepted_record(identity.clone());
    assert_eq!(
        record.verify_and_record_applied(missing_boundary, REGION),
        Err(AttestationError::EmptyField("boundary_id"))
    );

    let mut mismatched_boundary = attestation(&identity, REGION);
    mismatched_boundary.boundary_id = "other-boundary".into();
    let mut record = accepted_record(identity);
    assert_eq!(
        record.verify_and_record_applied(mismatched_boundary, REGION),
        Err(AttestationError::IdentityMismatch("boundary_id"))
    );
    assert_eq!(record.state(), BoundDeliveryState::Accepted);
    assert!(record.applied_attestation().is_none());
}

#[test]
fn complete_identity_and_exact_managed_region_digest_are_applied() {
    let identity = delivery_identity();
    let expected = attestation(&identity, REGION);
    let mut record = accepted_record(identity.clone());

    assert_eq!(
        record.verify_and_record_applied(expected.clone(), REGION),
        Ok(())
    );
    assert_eq!(record.state(), BoundDeliveryState::Applied);
    assert_eq!(record.applied_attestation(), Some(&expected));
    assert_eq!(
        expected.managed_region_digest,
        managed_region_digest(REGION)
    );
}
