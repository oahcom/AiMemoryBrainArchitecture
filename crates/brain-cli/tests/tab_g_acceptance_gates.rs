//! TAB-G acceptance evidence tests.
//!
//! Produces reproducible evidence for TAB-G1..TAB-G5 only where marked TEST_PROVABLE_NOW. It does not constitute Gate A acceptance; gates remain open pending Owner decision.
//!
//! E2E-VS-01 stand-ins: agent-integration=brain-adapter-sdk (no persistence dependency); memory-storage + memory-storage-sqlite=brain-storage; memory-context=brain-context; brain-cli brain binary=brain-ingress. The four blueprint crate directories do not exist.
//!
//! Registration table:
//! | Gate | Verbatim definition | Classification | Test proves | Explicitly not claimed |
//! |---|---|---|---|---|
//! | G1 | Required domain boundaries, terminology, ownership, invariants, and cross-module interfaces MUST be explicitly documented and accepted by their accountable owners. | PARTIAL | Adapter stand-in has no persistence dependency; all four blueprint crate directories are absent. | Accountable-owner acceptance. |
//! | G2 | Canonical Memory ownership, identity, lifecycle, consistency, retention, and deletion semantics MUST be specified without unresolved ownership conflicts. | PARTIAL | Storage-enforced identity, version chain, idempotency, deletion, and namespace isolation. | Complete ownership, retention, and architecture-wide conflict resolution. |
//! | G3 | Public interfaces, schemas, versioning, error semantics, idempotency, and compatibility obligations MUST have explicit contracts and validation criteria. | PARTIAL | Typed adapter errors, capability authorization, and context-version sequence enforcement. | Released-version compatibility obligations; storage idempotency is tested by G2. |
//! | G4 | Authorization, capability boundaries, auditability, privacy, and global Forget obligations MUST have testable acceptance criteria. | PARTIAL | Protected-region refusal, protected-marker refusal, namespace isolation, and observable change ledger. | Cross-store global Forget; namespace-fence reconciliation remains open. |
//! | G5 | Required automated tests, integration evidence, operational checks, owner sign-offs, and release criteria MUST be satisfied before declaring the architecture frozen. | NOT_PROVABLE | #[ignore] registration test; intentionally empty. | Accountable-owner sign-off records, release-criteria acceptance, and operational checks outside this repository cannot be established by an in-process assertion. |
//!
//! E2E-VS-01 does not establish architecture-wide freeze, production readiness, or technology-selection approval.
//! G4 non-claim: cross-store global Forget and namespace-fence reconciliation are not proven.

use agent_integration::{
    authorize, AdapterError, AdapterOperation, ApplyOutcome, CapabilityTier,
    ContextDeliveryAdapter, ContextRegion, DeliveryPayload, InMemoryContextDeliveryAdapter,
};
use memory_context::{build_context, ContextBudget, ContextIdentity};
use memory_domain::{
    Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef,
};
use memory_storage::{CommitRequest, MemoryStorage, StorageError};
use memory_storage_sqlite::SqliteMemoryStorage;
use sha2::{Digest, Sha256};
use std::{fs, path::{Path, PathBuf}, sync::atomic::{AtomicU64, Ordering}};

static NONCE: AtomicU64 = AtomicU64::new(0);

struct Cleanup(Vec<PathBuf>);

impl Cleanup {
    fn new() -> Self { Self(Vec::new()) }
    fn sqlite(&mut self, path: &Path) {
        self.0.push(path.to_path_buf());
        self.0.push(PathBuf::from(format!("{}-wal", path.display())));
        self.0.push(PathBuf::from(format!("{}-shm", path.display())));
    }
}

impl Drop for Cleanup {
    fn drop(&mut self) {
        for path in &self.0 { let _ = fs::remove_file(path); }
    }
}

fn temp_path(name: &str) -> PathBuf {
    let nonce = NONCE.fetch_add(1, Ordering::Relaxed);
    std::env::temp_dir().join(format!("{name}-{}-{nonce}.sqlite", std::process::id()))
}

fn opaque(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("valid opaque id")
}

fn scope(namespace: &str) -> ScopeRef {
    ScopeRef {
        scope_id: opaque(namespace),
        scope_kind: ScopeKind::User,
        namespace_key: namespace.into(),
    }
}

fn create_memory(storage: &mut SqliteMemoryStorage, id: &str, namespace: &str) {
    let scope_ref = scope(namespace);
    let now = "2026-12-01T00:00:00Z".to_owned();
    storage.create_memory(Memory {
        memory_id: opaque(id),
        memory_kind: "fact".into(),
        scope_refs: vec![scope_ref.clone()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "standard".into(),
        sensitivity: "normal".into(),
        created_at: now.clone(),
        updated_at: now,
    }, std::slice::from_ref(&scope_ref)).expect("create memory");
}

fn commit_request(
    id: &str, namespace: &str, number: u64, parent: Option<&str>,
    text: &str, key: &str, digest_override: Option<&str>,
) -> CommitRequest {
    let memory_id = opaque(id);
    let scope_ref = scope(namespace);
    let source = opaque(&format!("src-{id}-{number}"));
    let now = "2026-12-01T00:00:00Z".to_owned();
    let digest = format!("sha256:{:x}", Sha256::digest(text.as_bytes()));
    CommitRequest {
        memory_id: memory_id.clone(),
        expected_current_version: parent.map(opaque),
        new_version: MemoryVersion {
            memory_version_id: opaque(&format!("version-{id}-{number}")),
            memory_id: memory_id.clone(),
            version_number: number,
            parent_version_id: parent.map(opaque),
            created_at: now.clone(),
            author_kind: "user".into(),
            change_reason: "TAB-G acceptance test".into(),
            claims: vec![Claim {
                claim_id: opaque(&format!("claim-{id}-{number}")),
                subject_ref: memory_id,
                predicate: "contains".into(),
                object_value: text.into(),
                polarity: "positive".into(),
                epistemic_status: EpistemicStatus::Reported,
                confidence: Some("high".into()),
                temporal_ref: None,
                asserted_at: now,
                scope_refs: vec![scope_ref],
                qualifiers: vec![],
                evidence_refs: vec![source.clone()],
            }],
            entity_refs: vec![],
            relation_refs: vec![],
            source_refs: vec![source],
            provenance_refs: vec![],
            content_digest: digest.clone(),
            schema_version: "1".into(),
        },
        idempotency_key: key.into(),
        request_digest: digest_override.unwrap_or(&digest).into(),
    }
}

fn snapshot(version: u64) -> memory_context::ContextSnapshot {
    build_context(ContextIdentity {
        context_id: opaque("tab-g-context"),
        scope_refs: vec![scope("user:tab-g")],
        agent_id: opaque("tab-g-agent"),
        agent_instance_id: opaque("tab-g-instance"),
        session_id: opaque("tab-g-session"),
        task_id: None,
        environment_id: None,
        purpose: "TAB-G acceptance".into(),
        schema_version: "1".into(),
    }, version, ContextBudget {
        max_entries: 16,
        max_rendered_bytes: 65_536,
    }, vec![]).expect("build context snapshot")
}

#[test]
fn tab_g1_adapter_boundary_and_missing_crates() {
    let root = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .parent().expect("crates directory")
        .parent().expect("workspace root").to_path_buf();

    // agent-integration is the brain-adapter-sdk stand-in.
    let bytes = fs::read(root.join("crates/agent-integration/Cargo.toml"))
        .expect("read adapter manifest");
    let manifest = String::from_utf8(bytes).expect("UTF-8 manifest");
    let mut in_dependencies = false;
    let mut dependencies = Vec::new();
    for line in manifest.lines() {
        let line = line.trim();
        if line.starts_with('[') && line.ends_with(']') {
            in_dependencies = line == "[dependencies]";
        } else if in_dependencies && !line.is_empty() && !line.starts_with('#') {
            dependencies.push(line.to_owned());
        }
    }
    for forbidden in [
        "memory-storage", "memory-storage-sqlite", "memory-event-store",
        "memory-event-store-sqlite", "memory-store",
    ] {
        assert!(!dependencies.iter().any(|line|
            line.split('=').next().unwrap_or("").trim() == forbidden
        ), "adapter declares persistence dependency: {forbidden}");
    }
    for missing in ["brain-ingress", "brain-storage", "brain-context", "brain-adapter-sdk"] {
        assert!(!root.join("crates").join(missing).is_dir(),
            "unexpected blueprint crate directory: {missing}");
    }
}

#[test]
fn tab_g2_storage_identity_version_idempotency_and_deletion() {
    let path = temp_path("tab-g2");
    let mut cleanup = Cleanup::new();
    cleanup.sqlite(&path);
    let alice = scope("user:alice");
    let bob = scope("user:bob");
    let mut storage = SqliteMemoryStorage::open(&path).expect("open storage");
    create_memory(&mut storage, "tab-g-secret", "user:alice");
    create_memory(&mut storage, "tab-g-public", "user:bob");

    let receipt1 = storage.commit_version(
        commit_request("tab-g-secret", "user:alice", 1, None,
            "first version", "tab-g-commit-1", None),
        std::slice::from_ref(&alice),
    ).expect("first commit");

    let request2 = commit_request("tab-g-secret", "user:alice", 2,
        Some("version-tab-g-secret-1"), "second version", "tab-g-commit-2", None);
    let receipt2 = storage.commit_version(
        request2.clone(), std::slice::from_ref(&alice),
    ).expect("second commit");

    assert!(receipt2.commit_sequence.0 > receipt1.commit_sequence.0);
    assert_eq!(receipt2.resulting_version_id, opaque("version-tab-g-secret-2"));

    let replay = storage.commit_version(request2, std::slice::from_ref(&alice))
        .expect("idempotent replay");
    assert_eq!(replay.commit_sequence, receipt2.commit_sequence);

    assert!(matches!(
        storage.commit_version(
            commit_request("tab-g-secret", "user:alice", 2,
                Some("version-tab-g-secret-1"), "different content",
                "tab-g-commit-2", Some("sha256:different-request")),
            std::slice::from_ref(&alice)
        ),
        Err(StorageError::IdempotencyConflict)
    ));

    assert!(matches!(
        storage.commit_version(
            commit_request("tab-g-secret", "user:alice", 3,
                Some("version-does-not-exist"), "stale update", "tab-g-stale", None),
            std::slice::from_ref(&alice)
        ),
        Err(StorageError::StaleVersion)
    ));

    assert!(storage.read_current(&opaque("tab-g-secret"), std::slice::from_ref(&bob))
        .expect("cross-namespace read").is_none());

    let fence1 = storage.forget_memory(
        &opaque("tab-g-secret"), "sha256:tab-g-forget", std::slice::from_ref(&alice),
    ).expect("forget memory");
    let fence2 = storage.forget_memory(
        &opaque("tab-g-secret"), "sha256:tab-g-forget", std::slice::from_ref(&alice),
    ).expect("repeat forget");
    assert_eq!(fence1, fence2);

    assert!(storage.read_memory(&opaque("tab-g-secret"), std::slice::from_ref(&alice))
        .expect("read forgotten alice memory").is_none());
    assert!(storage.read_memory(&opaque("tab-g-public"), std::slice::from_ref(&bob))
        .expect("read bob memory").is_some());
}

#[test]
fn tab_g3_typed_errors_and_context_version_sequence() {
    assert!(authorize(
        CapabilityTier::Tier1, AdapterOperation::ApplyFullBoundaryMemory
    ).is_ok());
    assert!(matches!(
        authorize(CapabilityTier::Tier3, AdapterOperation::ApplyFullBoundaryMemory),
        Err(AdapterError::TierInsufficient {
            required: CapabilityTier::Tier1, actual: CapabilityTier::Tier3
        })
    ));

    let mut adapter = InMemoryContextDeliveryAdapter::default();
    let first = DeliveryPayload::from_snapshot(&snapshot(1)).expect("first payload");
    assert_eq!(
        adapter.apply("tab-g-session", first).expect("apply version 1"),
        ApplyOutcome::Applied
    );
    let gap = DeliveryPayload::from_snapshot(&snapshot(3)).expect("gap payload");
    assert!(matches!(
        adapter.apply("tab-g-session", gap),
        Err(AdapterError::VersionGap { current: 1, received: 3 })
    ));
    assert_eq!(
        adapter.applied_snapshot("tab-g-session").expect("retained snapshot").version(),
        1
    );
    assert_eq!(adapter.reconnect("tab-g-session").expect("reconnect"), Some(1));
}

#[test]
fn tab_g4_protection_scope_and_change_ledger() {
    let open = agent_integration::AssemblyState::Open { staged_version: 1 };
    assert!(matches!(
        agent_integration::validate_context_write(ContextRegion::SystemInstructions, &open),
        Err(AdapterError::ProtectedRegionMutation(ContextRegion::SystemInstructions))
    ));
    assert!(matches!(
        agent_integration::assert_region_isolation(
            ContextRegion::BrainManagedMemory, "<|system|>"
        ),
        Err(AdapterError::ProtectedRegionLeak { marker: "<|system|>" })
    ));

    let path = temp_path("tab-g4");
    let mut cleanup = Cleanup::new();
    cleanup.sqlite(&path);
    let alice = scope("user:alice");
    let bob = scope("user:bob");
    let mut storage = SqliteMemoryStorage::open(&path).expect("open storage");
    create_memory(&mut storage, "tab-g4-alice", "user:alice");
    create_memory(&mut storage, "tab-g4-bob", "user:bob");

    let receipt = storage.commit_version(
        commit_request("tab-g4-alice", "user:alice", 1, None,
            "alice observable change", "tab-g4-alice-commit", None),
        std::slice::from_ref(&alice),
    ).expect("commit alice memory");

    assert!(storage.read_current(&opaque("tab-g4-alice"), std::slice::from_ref(&bob))
        .expect("cross-namespace read").is_none());

    let page = storage.list_changes(None, std::slice::from_ref(&alice), 100)
        .expect("list observable changes");
    assert!(page.records.iter().any(|record|
        record.memory_id == opaque("tab-g4-alice")
            && record.version_id == receipt.resulting_version_id
            && record.commit_sequence == receipt.commit_sequence
    ));
    assert!(storage.list_changes(None, std::slice::from_ref(&bob), 100)
        .expect("list isolated namespace changes").records.is_empty());

    // Non-claim: cross-store global Forget is not proven.
    // Namespace-fence reconciliation remains an open question in brain ingress.
}

#[test]
#[ignore = "NOT_PROVABLE: accountable-owner sign-off records, release-criteria acceptance, and operational checks live outside this repository and cannot be established by an in-process assertion"]
fn tab_g5_external_release_evidence() {
}
