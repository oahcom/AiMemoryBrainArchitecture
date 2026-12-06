use agent_integration::{
    managed_region_digest, snapshot_digest, ApplyOutcome, AttestationAuthority, AttestationError,
    BoundAppliedAttestation, BoundDeliveryRecord, BoundDeliveryState, ContextDeliveryAdapter,
    DeliveryIdentity, DeliveryPayload, FileContextDeliveryAdapter, MANAGED_REGION_DIGEST_PROFILE,
    SNAPSHOT_DIGEST_PROFILE,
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
const OTHER_REGION: &[u8] = b"a different complete managed region";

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

fn snapshot_with(
    version: u64,
    context_id: &str,
    session_id: &str,
    agent_instance_id: &str,
    rendered_content: &str,
) -> memory_context::ContextSnapshot {
    let identity = ContextIdentity {
        context_id: id(context_id),
        scope_refs: vec![scope()],
        agent_id: id("agent-1"),
        agent_instance_id: id(agent_instance_id),
        session_id: id(session_id),
        task_id: None,
        environment_id: None,
        purpose: "applied attestation binding test".into(),
        schema_version: "1".into(),
    };
    let candidate = ContextCandidate {
        entry_id: id("entry-1"),
        memory_id: id("memory-1"),
        memory_version_id: id("memory-version-1"),
        memory_lifecycle: MemoryLifecycle::Active,
        scope_refs: vec![scope()],
        tier: ContextTier::P0,
        priority: 100,
        activation_reason: "test fixture".into(),
        rendered_content: rendered_content.into(),
        source_refs: vec![id("source-1")],
        evidence_refs: vec![id("evidence-1")],
        epistemic_qualifiers: vec![],
        content_hash: "sha256:test-content".into(),
        taint: memory_domain::TaintSet::clean(),
    };
    build_context(
        identity,
        version,
        ContextBudget {
            max_entries: 8,
            max_rendered_bytes: 4096,
        },
        vec![candidate],
    )
    .expect("valid context snapshot")
}

fn snapshot() -> memory_context::ContextSnapshot {
    snapshot_with(
        1,
        "context-1",
        "session-attestation",
        "agent-instance-1",
        "managed memory content",
    )
}

#[allow(clippy::too_many_arguments)]
fn identity_with(
    delivery_id: &str,
    attempt_id: &str,
    context_version_id: &str,
    snapshot: &memory_context::ContextSnapshot,
    managed_region_id: &str,
    managed_region_bytes: &[u8],
    adapter_id: &str,
    adapter_instance_id: &str,
    boundary_id: &str,
    inference_request_id: &str,
) -> DeliveryIdentity {
    DeliveryIdentity::new(
        delivery_id,
        attempt_id,
        context_version_id,
        snapshot,
        managed_region_id,
        managed_region_bytes,
        adapter_id,
        adapter_instance_id,
        boundary_id,
        inference_request_id,
    )
    .expect("valid delivery identity")
}

fn delivery_identity() -> DeliveryIdentity {
    let snapshot = snapshot_with(
        42,
        "context-1",
        "session-attestation",
        "agent-instance-1",
        "managed memory content",
    );
    identity_with(
        "delivery-1871",
        "attempt-1871-1",
        "context-version-42",
        &snapshot,
        "brain-managed-memory",
        REGION,
        "adapter-1",
        "adapter-instance-1",
        "boundary-1",
        "request-1",
    )
}

fn authority(key: u8) -> AttestationAuthority {
    AttestationAuthority::new("authority-test", [key; 32]).expect("valid authority")
}

fn attestation(
    identity: &DeliveryIdentity,
    region: &[u8],
    signer: &AttestationAuthority,
) -> BoundAppliedAttestation {
    signer
        .issue_applied(identity, region, "2026-12-01T12:00:00Z")
        .expect("authority signs valid delivery")
}

fn accepted_record(identity: DeliveryIdentity) -> BoundDeliveryRecord {
    let trusted = authority(7);
    let mut record =
        BoundDeliveryRecord::new(identity, trusted.verifier()).expect("valid delivery identity");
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
    let trusted = authority(7);
    let mut record =
        BoundDeliveryRecord::new(delivery_identity(), trusted.verifier()).expect("valid identity");
    record
        .mark_materialized_locally()
        .expect("local materialization is a valid state");
    assert_eq!(record.state(), BoundDeliveryState::MaterializedLocally);
    assert_eq!(
        record.verify_and_record_applied(
            attestation(&delivery_identity(), REGION, &authority(7)),
            REGION,
        ),
        Err(AttestationError::InvalidState)
    );
    assert_eq!(record.state(), BoundDeliveryState::MaterializedLocally);
}

#[test]
fn unauthorized_authority_signature_is_rejected_fail_closed() {
    let identity = delivery_identity();
    let signer = AttestationAuthority::new("attacker-controlled", [8; 32])
        .expect("attacker can construct its own authority");
    let verifier = authority(7);
    let proof = attestation(&identity, REGION, &signer);
    let mut record =
        BoundDeliveryRecord::new(identity, verifier.verifier()).expect("valid delivery identity");
    record.mark_received().expect("delivery can be received");
    record.mark_accepted().expect("delivery can be accepted");
    assert_eq!(
        record.verify_and_record_applied(proof, REGION),
        Err(AttestationError::InvalidAttestationSignature)
    );
    assert_eq!(record.state(), BoundDeliveryState::Accepted);
    assert!(record.applied_attestation().is_none());
}

#[test]
fn modified_managed_region_bytes_are_rejected_fail_closed() {
    let identity = delivery_identity();
    let signer = authority(7);
    let proof = attestation(&identity, REGION, &signer);
    let mut record = accepted_record(identity);
    assert_eq!(
        record.verify_and_record_applied(proof, b"tampered managed bytes"),
        Err(AttestationError::DigestMismatch)
    );
    assert_eq!(record.state(), BoundDeliveryState::Accepted);
    assert!(record.applied_attestation().is_none());
}

#[test]
fn authority_signed_identity_and_exact_region_are_applied() {
    let identity = delivery_identity();
    let signer = authority(7);
    let proof = attestation(&identity, REGION, &signer);
    let snapshot = snapshot_with(
        42,
        "context-1",
        "session-attestation",
        "agent-instance-1",
        "managed memory content",
    );
    assert_eq!(proof.authority_id(), "authority-test");
    assert_eq!(proof.delivery_id(), "delivery-1871");
    assert_eq!(proof.delivery_attempt_id(), "attempt-1871-1");
    assert_eq!(proof.context_id(), "context-1");
    assert_eq!(proof.context_session_id(), "session-attestation");
    assert_eq!(proof.context_version_id(), "context-version-42");
    assert_eq!(proof.target_context_version(), 42);
    assert_eq!(proof.agent_instance_id(), "agent-instance-1");
    assert_eq!(proof.managed_region_id(), "brain-managed-memory");
    assert_eq!(
        proof.snapshot_digest(),
        snapshot_digest(snapshot.serialize().unwrap().as_bytes())
    );
    assert_eq!(proof.snapshot_digest_profile(), SNAPSHOT_DIGEST_PROFILE);
    assert_eq!(
        proof.managed_region_digest_profile(),
        MANAGED_REGION_DIGEST_PROFILE
    );
    assert_eq!(proof.managed_region_digest(), managed_region_digest(REGION));
    assert_eq!(proof.applied_at(), "2026-12-01T12:00:00Z");

    let mut record = accepted_record(identity);
    assert_eq!(record.verify_and_record_applied(proof, REGION), Ok(()));
    assert_eq!(record.state(), BoundDeliveryState::Applied);
    assert!(record.applied_attestation().is_some());
}

#[test]
fn all_zero_authority_secret_is_rejected() {
    assert_eq!(
        AttestationAuthority::new("authority-test", [0; 32]).err(),
        Some(AttestationError::InvalidAuthority)
    );
}

#[test]
fn expected_managed_region_bytes_are_committed_before_attestation_issuance() {
    let identity = delivery_identity();
    assert_eq!(
        authority(7).issue_applied(&identity, b"different bytes", "2026-12-01T12:00:00Z"),
        Err(AttestationError::DigestMismatch)
    );
}

#[test]
fn attestation_from_another_delivery_attempt_is_rejected() {
    let snapshot = snapshot_with(
        42,
        "context-1",
        "session-attestation",
        "agent-instance-1",
        "managed memory content",
    );
    let other_identity = identity_with(
        "delivery-1871",
        "attempt-1871-2",
        "context-version-42",
        &snapshot,
        "brain-managed-memory",
        REGION,
        "adapter-1",
        "adapter-instance-1",
        "boundary-1",
        "request-1",
    );
    let proof = attestation(&other_identity, REGION, &authority(7));
    let mut record = accepted_record(delivery_identity());
    assert_eq!(
        record.verify_and_record_applied(proof, REGION),
        Err(AttestationError::IdentityMismatch("delivery_attempt_id"))
    );
    assert_eq!(record.state(), BoundDeliveryState::Accepted);
}

#[test]
fn every_identity_dimension_is_bound_to_the_attestation() {
    let base = delivery_identity();
    let base_snapshot = snapshot_with(
        42,
        "context-1",
        "session-attestation",
        "agent-instance-1",
        "managed memory content",
    );
    let cases = [
        (
            "delivery_id",
            identity_with(
                "delivery-other",
                "attempt-1871-1",
                "context-version-42",
                &base_snapshot,
                "brain-managed-memory",
                REGION,
                "adapter-1",
                "adapter-instance-1",
                "boundary-1",
                "request-1",
            ),
            REGION,
            AttestationError::IdentityMismatch("delivery_id"),
        ),
        (
            "context_id",
            identity_with(
                "delivery-1871",
                "attempt-1871-1",
                "context-version-42",
                &snapshot_with(
                    42,
                    "context-other",
                    "session-attestation",
                    "agent-instance-1",
                    "managed memory content",
                ),
                "brain-managed-memory",
                REGION,
                "adapter-1",
                "adapter-instance-1",
                "boundary-1",
                "request-1",
            ),
            REGION,
            AttestationError::IdentityMismatch("context_id"),
        ),
        (
            "context_session_id",
            identity_with(
                "delivery-1871",
                "attempt-1871-1",
                "context-version-42",
                &snapshot_with(
                    42,
                    "context-1",
                    "session-other",
                    "agent-instance-1",
                    "managed memory content",
                ),
                "brain-managed-memory",
                REGION,
                "adapter-1",
                "adapter-instance-1",
                "boundary-1",
                "request-1",
            ),
            REGION,
            AttestationError::IdentityMismatch("context_session_id"),
        ),
        (
            "context_version_id",
            identity_with(
                "delivery-1871",
                "attempt-1871-1",
                "context-version-other",
                &base_snapshot,
                "brain-managed-memory",
                REGION,
                "adapter-1",
                "adapter-instance-1",
                "boundary-1",
                "request-1",
            ),
            REGION,
            AttestationError::IdentityMismatch("context_version_id"),
        ),
        (
            "target_context_version",
            identity_with(
                "delivery-1871",
                "attempt-1871-1",
                "context-version-42",
                &snapshot_with(
                    43,
                    "context-1",
                    "session-attestation",
                    "agent-instance-1",
                    "managed memory content",
                ),
                "brain-managed-memory",
                REGION,
                "adapter-1",
                "adapter-instance-1",
                "boundary-1",
                "request-1",
            ),
            REGION,
            AttestationError::IdentityMismatch("target_context_version"),
        ),
        (
            "snapshot_digest",
            identity_with(
                "delivery-1871",
                "attempt-1871-1",
                "context-version-42",
                &snapshot_with(
                    42,
                    "context-1",
                    "session-attestation",
                    "agent-instance-1",
                    "different rendered content",
                ),
                "brain-managed-memory",
                REGION,
                "adapter-1",
                "adapter-instance-1",
                "boundary-1",
                "request-1",
            ),
            REGION,
            AttestationError::IdentityMismatch("snapshot_digest"),
        ),
        (
            "managed_region_id",
            identity_with(
                "delivery-1871",
                "attempt-1871-1",
                "context-version-42",
                &base_snapshot,
                "other-managed-region",
                REGION,
                "adapter-1",
                "adapter-instance-1",
                "boundary-1",
                "request-1",
            ),
            REGION,
            AttestationError::IdentityMismatch("managed_region_id"),
        ),
        (
            "adapter_id",
            identity_with(
                "delivery-1871",
                "attempt-1871-1",
                "context-version-42",
                &base_snapshot,
                "brain-managed-memory",
                REGION,
                "adapter-other",
                "adapter-instance-1",
                "boundary-1",
                "request-1",
            ),
            REGION,
            AttestationError::IdentityMismatch("adapter_id"),
        ),
        (
            "adapter_instance_id",
            identity_with(
                "delivery-1871",
                "attempt-1871-1",
                "context-version-42",
                &base_snapshot,
                "brain-managed-memory",
                REGION,
                "adapter-1",
                "adapter-instance-other",
                "boundary-1",
                "request-1",
            ),
            REGION,
            AttestationError::IdentityMismatch("adapter_instance_id"),
        ),
        (
            "agent_instance_id",
            identity_with(
                "delivery-1871",
                "attempt-1871-1",
                "context-version-42",
                &snapshot_with(
                    42,
                    "context-1",
                    "session-attestation",
                    "agent-instance-other",
                    "managed memory content",
                ),
                "brain-managed-memory",
                REGION,
                "adapter-1",
                "adapter-instance-1",
                "boundary-1",
                "request-1",
            ),
            REGION,
            AttestationError::IdentityMismatch("agent_instance_id"),
        ),
        (
            "boundary_id",
            identity_with(
                "delivery-1871",
                "attempt-1871-1",
                "context-version-42",
                &base_snapshot,
                "brain-managed-memory",
                REGION,
                "adapter-1",
                "adapter-instance-1",
                "boundary-other",
                "request-1",
            ),
            REGION,
            AttestationError::IdentityMismatch("boundary_id"),
        ),
        (
            "inference_request_id",
            identity_with(
                "delivery-1871",
                "attempt-1871-1",
                "context-version-42",
                &base_snapshot,
                "brain-managed-memory",
                REGION,
                "adapter-1",
                "adapter-instance-1",
                "boundary-1",
                "request-other",
            ),
            REGION,
            AttestationError::IdentityMismatch("inference_request_id"),
        ),
        (
            "expected_managed_region_digest",
            identity_with(
                "delivery-1871",
                "attempt-1871-1",
                "context-version-42",
                &base_snapshot,
                "brain-managed-memory",
                OTHER_REGION,
                "adapter-1",
                "adapter-instance-1",
                "boundary-1",
                "request-1",
            ),
            OTHER_REGION,
            AttestationError::DigestMismatch,
        ),
    ];

    for (field, foreign_identity, signing_region, expected_error) in cases {
        let proof = attestation(&foreign_identity, signing_region, &authority(7));
        let mut record = accepted_record(base.clone());
        assert_eq!(
            record.verify_and_record_applied(proof, REGION),
            Err(expected_error),
            "identity field {field} must be checked"
        );
        assert_eq!(record.state(), BoundDeliveryState::Accepted);
    }
}

#[test]
fn applied_timestamp_is_signed_and_must_be_nonempty() {
    let identity = delivery_identity();
    let signer = authority(7);
    let first = signer
        .issue_applied(&identity, REGION, "2026-12-01T12:00:00Z")
        .unwrap();
    let second = signer
        .issue_applied(&identity, REGION, "2026-12-01T12:00:01Z")
        .unwrap();
    assert_ne!(first, second);
    assert_eq!(signer.verify_applied(&identity, &first, REGION), Ok(()));
    assert_eq!(
        signer.issue_applied(&identity, REGION, " "),
        Err(AttestationError::EmptyField("applied_at"))
    );
}
