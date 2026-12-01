//! TAB-G acceptance evidence tests.
//!
//! Produces reproducible evidence for TAB-G1..TAB-G5 only where marked TEST_PROVABLE_NOW. It does not constitute Gate A acceptance; gates remain open pending Owner decision.
//!
//! E2E-VS-01 stand-ins: agent-integration=brain-adapter-sdk (no persistence dependency); memory-storage + memory-storage-sqlite=brain-storage; memory-context=brain-context; brain-cli brain binary=brain-ingress. The four blueprint crate directories do not exist.
//!
//! Registration table:
//! | Gate | Verbatim definition | Classification | Test proves | Explicitly not claimed |
//! |---|---|---|---|---|
//! | G1 | Required domain boundaries, terminology, ownership, invariants, and cross-module interfaces MUST be explicitly documented and accepted by their accountable owners. | PARTIAL | Adapter manifest has no persistence dependency; blueprint crate directories are absent; invalid snapshots are rejected; file adapter writes one session JSON record with the applied version. | Accountable-owner acceptance; universal isolation from storage. |
//! | G2 | Canonical Memory ownership, identity, lifecycle, consistency, retention, and deletion semantics MUST be specified without unresolved ownership conflicts. | PARTIAL | Identity, version chain, idempotency conflict/replay, stale-write rejection, durable pointer/receipt, replay suppression after Forget, namespace visibility, and bounded change paging. | Complete ownership, retention, and architecture-wide conflict resolution. |
//! | G3 | Public interfaces, schemas, versioning, error semantics, idempotency, and compatibility obligations MUST have explicit contracts and validation criteria. | PARTIAL | Capability errors, context-version gap/stale/duplicate handling, delivery transition guards, attestation version matching, and terminal-state behavior. | Released-version compatibility obligations; storage idempotency is tested by G2. |
//! | G4 | Authorization, capability boundaries, auditability, privacy, and global Forget obligations MUST have testable acceptance criteria. | PARTIAL | Protected-region and marker refusal, namespace isolation, change-ledger visibility, version-scoped Forget, surviving-current-version visibility, and idempotent version fencing. | Cross-store global Forget; namespace-fence reconciliation remains open. |
//! | G5 | Required automated tests, integration evidence, operational checks, owner sign-offs, and release criteria MUST be satisfied before declaring the architecture frozen. | NOT_PROVABLE | #[ignore] registration test; intentionally empty. | Accountable-owner sign-off records, release-criteria acceptance, and operational checks outside this repository cannot be established by an in-process assertion. |
//!
//! E2E-VS-01 does not establish architecture-wide freeze, production readiness, or technology-selection approval.
//! G4 non-claim: cross-store global Forget and namespace-fence reconciliation are not proven.

use agent_integration::{
    authorize, AdapterError, AdapterOperation, AppliedAttestation, ApplyOutcome,
    CapabilityTier, ContextDeliveryAdapter, ContextRegion, DeliveryPayload, DeliveryRecord,
    DeliveryState, FileContextDeliveryAdapter, InMemoryContextDeliveryAdapter,
};
use memory_context::{build_context, ContextBudget, ContextIdentity};
use memory_domain::{
    Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef,
};
use memory_storage::{CommitRequest, MemoryStorage, StorageError};
use memory_storage_sqlite::SqliteMemoryStorage;
use sha2::{Digest, Sha256};
use std::{
    fs,
    path::{Path, PathBuf},
    sync::atomic::{AtomicU64, Ordering},
};

static NONCE: AtomicU64 = AtomicU64::new(0);

struct Cleanup(Vec<PathBuf>);
impl Cleanup {
    fn new() -> Self { Self(Vec::new()) }
    fn sqlite(&mut self, path: &Path) {
        self.0.extend([path.to_path_buf(),
            PathBuf::from(format!("{}-wal", path.display())),
            PathBuf::from(format!("{}-shm", path.display()))]);
    }
    fn dir(&mut self, path: &Path) { self.0.push(path.to_path_buf()); }
}
impl Drop for Cleanup {
    fn drop(&mut self) {
        for path in &self.0 {
            if path.is_dir() { let _ = fs::remove_dir_all(path); }
            else { let _ = fs::remove_file(path); }
        }
    }
}

fn temp_path(name: &str) -> PathBuf {
    std::env::temp_dir().join(format!(
        "{name}-{}-{}.sqlite", std::process::id(), NONCE.fetch_add(1, Ordering::Relaxed)
    ))
}
fn temp_dir(name: &str) -> PathBuf {
    std::env::temp_dir().join(format!(
        "{name}-{}-{}", std::process::id(), NONCE.fetch_add(1, Ordering::Relaxed)
    ))
}
fn opaque(value: &str) -> OpaqueId { OpaqueId::new(value).expect("valid opaque id") }
fn scope(namespace: &str) -> ScopeRef {
    ScopeRef { scope_id: opaque(namespace), scope_kind: ScopeKind::User, namespace_key: namespace.into() }
}
fn request_digest(text: &str) -> String { format!("sha256:{:x}", Sha256::digest(text.as_bytes())) }

fn create_memory(storage: &mut SqliteMemoryStorage, id: &str, namespace: &str) {
    let scope_ref = scope(namespace);
    let now = "2026-12-01T00:00:00Z".to_owned();
    storage.create_memory(Memory {
        memory_id: opaque(id), memory_kind: "fact".into(), scope_refs: vec![scope_ref.clone()],
        current_version_id: None, lifecycle_state: MemoryLifecycle::Active,
        retention_class: "standard".into(), sensitivity: "normal".into(),
        created_at: now.clone(), updated_at: now,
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
    let digest = request_digest(text);
    CommitRequest {
        memory_id: memory_id.clone(), expected_current_version: parent.map(opaque),
        new_version: MemoryVersion {
            memory_version_id: opaque(&format!("version-{id}-{number}")), memory_id: memory_id.clone(),
            version_number: number, parent_version_id: parent.map(opaque), created_at: now.clone(),
            author_kind: "user".into(), change_reason: "TAB-G acceptance test".into(),
            claims: vec![Claim {
                claim_id: opaque(&format!("claim-{id}-{number}")), subject_ref: memory_id,
                predicate: "contains".into(), object_value: text.into(), polarity: "positive".into(),
                epistemic_status: EpistemicStatus::Reported, confidence: Some("high".into()),
                temporal_ref: None, asserted_at: now, scope_refs: vec![scope_ref], qualifiers: vec![],
                evidence_refs: vec![source.clone()],
            }],
            entity_refs: vec![], relation_refs: vec![], source_refs: vec![source],
            provenance_refs: vec![], content_digest: digest.clone(), schema_version: "1".into(),
        },
        idempotency_key: key.into(), request_digest: digest_override.unwrap_or(&digest).into(),
    }
}

fn snapshot(version: u64) -> memory_context::ContextSnapshot {
    build_context(ContextIdentity {
        context_id: opaque("tab-g-context"), scope_refs: vec![scope("user:tab-g")],
        agent_id: opaque("tab-g-agent"), agent_instance_id: opaque("tab-g-instance"),
        session_id: opaque("tab-g-session"), task_id: None, environment_id: None,
        purpose: "TAB-G acceptance".into(), schema_version: "1".into(),
    }, version, ContextBudget { max_entries: 16, max_rendered_bytes: 65_536 }, vec![])
        .expect("build context snapshot")
}

fn attestation(version: u64) -> AppliedAttestation {
    AppliedAttestation {
        context_id: "tab-g-context".into(), context_session_id: "tab-g-session".into(),
        target_context_version: version, adapter_id: "tab-g-adapter".into(),
        adapter_instance_id: "tab-g-adapter-instance".into(),
        agent_instance_id: "tab-g-agent-instance".into(), boundary_id: "tab-g-boundary".into(),
        inference_request_id: None, applied_at: "2026-12-01T00:00:00Z".into(),
    }
}

#[test]
fn tab_g1_adapter_boundary_and_missing_crates() {
    let root = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .parent().expect("crates directory").parent().expect("workspace root").to_path_buf();
    let bytes = fs::read(root.join("crates/agent-integration/Cargo.toml")).expect("read adapter manifest");
    let manifest = String::from_utf8(bytes).expect("UTF-8 manifest");
    let mut in_dependencies = false;
    let mut dependencies = Vec::new();
    for line in manifest.lines() {
        let line = line.trim();
        if line.starts_with('[') && line.ends_with(']') { in_dependencies = line == "[dependencies]"; }
        else if in_dependencies && !line.is_empty() && !line.starts_with('#') { dependencies.push(line.to_owned()); }
    }
    for forbidden in ["memory-storage", "memory-storage-sqlite", "memory-event-store",
        "memory-event-store-sqlite", "memory-store"] {
        assert!(!dependencies.iter().any(|line| line.split('=').next().unwrap_or("").trim() == forbidden),
            "adapter declares persistence dependency: {forbidden}");
    }
    for missing in ["brain-ingress", "brain-storage", "brain-context", "brain-adapter-sdk"] {
        assert!(!root.join("crates").join(missing).is_dir(), "unexpected blueprint crate directory: {missing}");
    }

    let mut invalid = snapshot(1);
    invalid.rendered_bytes += 1;
    assert!(matches!(DeliveryPayload::from_snapshot(&invalid), Err(AdapterError::InvalidSnapshot { .. })));

    let dir = temp_dir("tab-g1-adapter");
    let mut cleanup = Cleanup::new();
    cleanup.dir(&dir);
    let mut adapter = FileContextDeliveryAdapter::open(&dir).expect("open file adapter");
    let payload = DeliveryPayload::from_snapshot(&snapshot(1)).expect("valid payload");
    assert_eq!(adapter.apply("tab-g-file-session", payload).expect("persist payload"), ApplyOutcome::Applied);

    // Adapter persistence is confined to its own session record.
    let expected = dir.join("tab-g-file-session.json");
    let entries: Vec<PathBuf> = fs::read_dir(&dir).expect("read adapter root")
        .map(|entry| entry.expect("directory entry").path()).collect();
    assert_eq!(entries, vec![expected.clone()]);
    let bytes = fs::read(&expected).expect("read session record");
    let record = String::from_utf8(bytes).expect("UTF-8 session record");
    assert!(record.contains("\"version\":1"));
    assert!(!entries.iter().any(|path| path.extension().and_then(|s| s.to_str()) == Some("sqlite")));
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
        commit_request("tab-g-secret", "user:alice", 1, None, "first version", "tab-g-commit-1", None),
        std::slice::from_ref(&alice)).expect("first commit");
    let request2 = commit_request("tab-g-secret", "user:alice", 2,
        Some("version-tab-g-secret-1"), "second version", "tab-g-commit-2", None);
    let receipt2 = storage.commit_version(request2.clone(), std::slice::from_ref(&alice)).expect("second commit");
    assert!(receipt2.commit_sequence.0 > receipt1.commit_sequence.0);
    assert_eq!(receipt2.resulting_version_id, opaque("version-tab-g-secret-2"));
    assert_eq!(storage.commit_version(request2, std::slice::from_ref(&alice))
        .expect("idempotent replay").commit_sequence, receipt2.commit_sequence);
    assert!(matches!(storage.commit_version(
        commit_request("tab-g-secret", "user:alice", 2, Some("version-tab-g-secret-1"),
            "different content", "tab-g-commit-2", Some("sha256:different-request")),
        std::slice::from_ref(&alice)), Err(StorageError::IdempotencyConflict)));
    assert!(matches!(storage.commit_version(
        commit_request("tab-g-secret", "user:alice", 3, Some("version-does-not-exist"),
            "stale update", "tab-g-stale", None),
        std::slice::from_ref(&alice)), Err(StorageError::StaleVersion)));
    assert!(storage.read_current(&opaque("tab-g-secret"), std::slice::from_ref(&bob))
        .expect("cross-namespace read").is_none());

    storage.commit_version(commit_request("tab-g-public", "user:bob", 1, None,
        "bob version", "tab-g-bob-commit", None), std::slice::from_ref(&bob)).expect("bob commit");
    drop(storage);
    let mut storage = SqliteMemoryStorage::open(&path).expect("reopen durable storage");
    assert_eq!(storage.read_current(&opaque("tab-g-secret"), std::slice::from_ref(&alice))
        .expect("durable current").expect("current version").memory_version_id,
        opaque("version-tab-g-secret-2"));
    let durable = storage.resolve_idempotency("tab-g-commit-2", &request_digest("second version"),
        std::slice::from_ref(&alice)).expect("durable idempotency").expect("stored receipt");
    assert_eq!(durable.resulting_version_id, receipt2.resulting_version_id);

    let page = storage.list_changes(None, std::slice::from_ref(&bob), 1).expect("first page");
    assert_eq!(page.records.len(), 1);
    let cursor = page.records[0].commit_sequence;
    assert_eq!(page.next_cursor, Some(cursor));
    let next = storage.list_changes(Some(cursor), std::slice::from_ref(&bob), 1).expect("next page");
    assert!(!next.records.iter().any(|record| record.commit_sequence == cursor));

    let fence1 = storage.forget_memory(&opaque("tab-g-secret"), "sha256:tab-g-forget",
        std::slice::from_ref(&alice)).expect("forget memory");
    let fence2 = storage.forget_memory(&opaque("tab-g-secret"), "sha256:tab-g-forget",
        std::slice::from_ref(&alice)).expect("repeat forget");
    assert_eq!(fence1, fence2);
    assert!(storage.read_memory(&opaque("tab-g-secret"), std::slice::from_ref(&alice))
        .expect("read forgotten memory").is_none());
    assert!(storage.resolve_idempotency("tab-g-commit-2", &request_digest("second version"),
        std::slice::from_ref(&alice)).expect("forgotten replay lookup").is_none());
    assert!(storage.read_memory(&opaque("tab-g-public"), std::slice::from_ref(&bob))
        .expect("read bob memory").is_some());
}

#[test]
fn tab_g3_typed_errors_and_context_version_sequence() {
    assert!(authorize(CapabilityTier::Tier1, AdapterOperation::ApplyFullBoundaryMemory).is_ok());
    assert!(matches!(authorize(CapabilityTier::Tier3, AdapterOperation::ApplyFullBoundaryMemory),
        Err(AdapterError::TierInsufficient { required: CapabilityTier::Tier1, actual: CapabilityTier::Tier3 })));

    let mut adapter = InMemoryContextDeliveryAdapter::default();
    let first = DeliveryPayload::from_snapshot(&snapshot(1)).expect("first payload");
    assert_eq!(adapter.apply("tab-g-session", first).expect("apply version 1"), ApplyOutcome::Applied);
    assert_eq!(adapter.apply("tab-g-session", DeliveryPayload::from_snapshot(&snapshot(1)).expect("replay payload"))
        .expect("identical re-apply"), ApplyOutcome::AlreadyApplied);
    let gap = DeliveryPayload::from_snapshot(&snapshot(3)).expect("gap payload");
    assert!(matches!(adapter.apply("tab-g-session", gap),
        Err(AdapterError::VersionGap { current: 1, received: 3 })));
    let mut changed = snapshot(1);
    changed.identity.purpose.push_str(" changed");
    assert!(matches!(adapter.apply("tab-g-session", DeliveryPayload::from_snapshot(&changed).expect("changed payload")),
        Err(AdapterError::VersionMismatch { expected: 2, received: 1 })));
    assert_eq!(adapter.applied_snapshot("tab-g-session").expect("retained snapshot").version(), 1);
    assert_eq!(adapter.reconnect("tab-g-session").expect("reconnect"), Some(1));

    let mut record = DeliveryRecord::new(1);
    assert!(matches!(record.transition(DeliveryState::Applied),
        Err(AdapterError::IllegalStateTransition { .. })));
    record.transition(DeliveryState::Received).expect("received");
    record.transition(DeliveryState::Accepted).expect("accepted");
    assert_eq!(record.transition(DeliveryState::Applied), Err(AdapterError::AppliedRequiresAttestation));
    record.set_attestation(attestation(2));
    assert_eq!(record.transition(DeliveryState::Applied),
        Err(AdapterError::AppliedVersionMismatch { expected: 1, received: 2 }));
    record.set_attestation(attestation(1));
    record.transition(DeliveryState::Applied).expect("attested apply");
    assert_eq!(record.state(), DeliveryState::Applied);
    assert!(DeliveryState::Applied.is_terminal());
    assert!(!DeliveryState::Applied.can_transition_to(DeliveryState::Received));
}

#[test]
fn tab_g4_protection_scope_and_change_ledger() {
    let open = agent_integration::AssemblyState::Open { staged_version: 1 };
    assert!(matches!(agent_integration::validate_context_write(ContextRegion::SystemInstructions, &open),
        Err(AdapterError::ProtectedRegionMutation(ContextRegion::SystemInstructions))));
    assert!(matches!(agent_integration::assert_region_isolation(ContextRegion::BrainManagedMemory, "<|system|>"),
        Err(AdapterError::ProtectedRegionLeak { marker: "<|system|>" })));

    let path = temp_path("tab-g4");
    let mut cleanup = Cleanup::new();
    cleanup.sqlite(&path);
    let alice = scope("user:alice");
    let bob = scope("user:bob");
    let mut storage = SqliteMemoryStorage::open(&path).expect("open storage");
    create_memory(&mut storage, "tab-g4-alice", "user:alice");
    create_memory(&mut storage, "tab-g4-bob", "user:bob");
    let first = storage.commit_version(commit_request("tab-g4-alice", "user:alice", 1, None,
        "alice version one", "tab-g4-alice-v1", None), std::slice::from_ref(&alice)).expect("commit v1");
    let second = storage.commit_version(commit_request("tab-g4-alice", "user:alice", 2,
        Some("version-tab-g4-alice-1"), "alice version two", "tab-g4-alice-v2", None),
        std::slice::from_ref(&alice)).expect("commit v2");
    assert!(storage.read_current(&opaque("tab-g4-alice"), std::slice::from_ref(&bob))
        .expect("cross-namespace read").is_none());

    let fence1 = storage.forget_version(&opaque("tab-g4-alice"), &first.resulting_version_id,
        "sha256:tab-g4-version-forget", std::slice::from_ref(&alice)).expect("forget v1");
    let fence2 = storage.forget_version(&opaque("tab-g4-alice"), &first.resulting_version_id,
        "sha256:tab-g4-version-forget", std::slice::from_ref(&alice)).expect("repeat forget v1");
    assert_eq!(fence1, fence2);
    assert!(storage.read_version(&opaque("tab-g4-alice"), &first.resulting_version_id,
        std::slice::from_ref(&alice)).expect("read forgotten v1").is_none());
    assert_eq!(storage.read_current(&opaque("tab-g4-alice"), std::slice::from_ref(&alice))
        .expect("read surviving current").expect("v2 remains").memory_version_id, second.resulting_version_id);

    let page = storage.list_changes(None, std::slice::from_ref(&alice), 100).expect("list changes after version Forget");
    assert!(!page.records.iter().any(|record| record.version_id == first.resulting_version_id));
    assert!(page.records.iter().any(|record| record.version_id == second.resulting_version_id
        && record.commit_sequence == second.commit_sequence));
    assert!(storage.list_changes(None, std::slice::from_ref(&bob), 100)
        .expect("list isolated namespace changes").records.is_empty());

    // Non-claim: cross-store global Forget is not proven.
    // Namespace-fence reconciliation remains an open question in brain ingress.
}

#[test]
#[ignore = "NOT_PROVABLE: accountable-owner sign-off records, release-criteria acceptance, and operational checks live outside this repository and cannot be established by an in-process assertion"]
fn tab_g5_external_release_evidence() {
}
