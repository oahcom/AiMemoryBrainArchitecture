//! SC visibility and state-boundary evidence tests.
//! Produces reproducible evidence for SC-10 (single-process read-your-writes only) and SC-16; multi-replica convergence is NOT proven here and SC-10 remains EVIDENCE_REQUIRED.
//! Contract §8: SC-10 is EVIDENCE_REQUIRED; SC-16 is DOCUMENTED_ONLY. §9: "Passing unit tests … MUST NOT close these checks."
//! This file does NOT claim PASS or close any check; it produces reproducible slice-level evidence only.
//! `git grep -i "replica\|rpo\|rto" -- "crates/**/*.rs"` has zero matches: no replica/replication code exists, so replica applied-position/current-Fence-before-serving cannot be proven here.
//! Failed commits use existing API conflicts (`StaleVersion` / `IdempotencyConflict`), not SQLite triggers: brain-cli has no rusqlite dependency. Evidence covers four-path visibility and successful retry, NOT byte-level SQLite rollback.

use std::{fs, path::PathBuf, sync::atomic::{AtomicU64, Ordering}};
use agent_integration::{AdapterError, ApplyOutcome, AppliedAttestation, ContextDeliveryAdapter, DeliveryRecord, DeliveryState, InMemoryContextDeliveryAdapter};
use memory_context::{ContextIdentity, ContextSnapshot};
use memory_domain::{Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::{ChangeRecord, CommitRequest, MemoryStorage, StorageError};
use memory_storage_sqlite::SqliteMemoryStorage;

static NEXT_TEMP_DIR: AtomicU64 = AtomicU64::new(0);

struct TestDirectory(PathBuf);
impl TestDirectory {
    fn new(name: &str) -> Self {
        let n = NEXT_TEMP_DIR.fetch_add(1, Ordering::Relaxed);
        let path = std::env::temp_dir().join(format!("brain-cli-sc-{name}-{}-{n}", std::process::id()));
        fs::create_dir_all(&path).expect("temporary directory creation");
        Self(path)
    }
    fn database_path(&self) -> PathBuf { self.0.join("memory.sqlite") }
}
impl Drop for TestDirectory {
    fn drop(&mut self) { let _ = fs::remove_dir_all(&self.0); }
}

fn opaque_id(s: &str) -> OpaqueId { OpaqueId::new(s).expect("valid test identifier") }
fn test_scope() -> ScopeRef {
    ScopeRef { scope_id: opaque_id("scope-sc-visibility"), scope_kind: ScopeKind::User, namespace_key: "sc-visibility-tests".into() }
}
fn test_memory(id: &OpaqueId, scope: &ScopeRef) -> Memory {
    Memory {
        memory_id: id.clone(), memory_kind: "fact".into(), scope_refs: vec![scope.clone()],
        current_version_id: None, lifecycle_state: MemoryLifecycle::Active,
        retention_class: "standard".into(), sensitivity: "normal".into(),
        created_at: "2026-12-01T00:00:00Z".into(), updated_at: "2026-12-01T00:00:00Z".into(),
    }
}
fn test_version(id: &OpaqueId, vid: &OpaqueId, number: u64, parent: Option<OpaqueId>, scope: &ScopeRef) -> MemoryVersion {
    MemoryVersion {
        memory_version_id: vid.clone(), memory_id: id.clone(), version_number: number, parent_version_id: parent,
        created_at: "2026-12-01T00:00:00Z".into(), author_kind: "test".into(),
        change_reason: format!("SC visibility version {number}"),
        claims: vec![Claim {
            claim_id: opaque_id(&format!("claim-sc-{number}")), subject_ref: opaque_id("subject-sc-visibility"),
            predicate: "test.visibility".into(), object_value: format!("value-{number}"),
            polarity: "positive".into(), epistemic_status: EpistemicStatus::Reported,
            confidence: None, temporal_ref: None, asserted_at: "2026-12-01T00:00:00Z".into(),
            scope_refs: vec![scope.clone()], qualifiers: vec![], evidence_refs: vec![],
        }],
        entity_refs: vec![], relation_refs: vec![], source_refs: vec![], provenance_refs: vec![],
        content_digest: format!("digest-content-{number}"), schema_version: "1".into(),
    }
}
fn commit_request(id: &OpaqueId, expected: Option<OpaqueId>, version: MemoryVersion, key: &str, digest: &str) -> CommitRequest {
    CommitRequest { memory_id: id.clone(), expected_current_version: expected, new_version: version, idempotency_key: key.into(), request_digest: digest.into() }
}
fn create_test_memory(store: &mut SqliteMemoryStorage, id: &OpaqueId, scope: &ScopeRef) {
    store.create_memory(test_memory(id, scope), &[scope.clone()]).expect("create_memory");
}
fn assert_current_is(store: &SqliteMemoryStorage, id: &OpaqueId, scope: &ScopeRef, expected: Option<&OpaqueId>) {
    let actual = store.read_current(id, &[scope.clone()]).expect("read_current").map(|v| v.memory_version_id);
    assert_eq!(actual.as_ref(), expected, "read_current expected {:?}, actual {:?} (path: read_current)", expected, actual);
}
fn assert_memory_current_is(store: &SqliteMemoryStorage, id: &OpaqueId, scope: &ScopeRef, expected: Option<&OpaqueId>) {
    let actual = store.read_memory(id, &[scope.clone()]).expect("read_memory").and_then(|m| m.current_version_id);
    assert_eq!(actual.as_ref(), expected, "read_memory expected current {:?}, actual {:?} (path: read_memory)", expected, actual);
}
fn assert_version_visibility(store: &SqliteMemoryStorage, id: &OpaqueId, vid: &OpaqueId, scope: &ScopeRef, visible: bool) {
    let actual = store.read_version(id, vid, &[scope.clone()]).expect("read_version").is_some();
    assert_eq!(actual, visible, "read_version expected visibility {:?} for {:?}, actual {:?} (path: read_version)", visible, vid, actual);
}
fn change_records(store: &SqliteMemoryStorage, scope: &ScopeRef) -> Vec<ChangeRecord> {
    store.list_changes(None, &[scope.clone()], 100).expect("list_changes").records
}

#[test]
fn sc_10_read_your_writes_across_every_authoritative_read_path() {
    let dir = TestDirectory::new("ryw");
    let path = dir.database_path();
    let scope = test_scope();
    let id = opaque_id("memory-sc10-ryw");
    let v1 = opaque_id("version-sc10-ryw-v1");
    let mut writer = SqliteMemoryStorage::open(&path).expect("writer open");
    create_test_memory(&mut writer, &id, &scope);
    let receipt = writer.commit_version(commit_request(&id, None, test_version(&id, &v1, 1, None, &scope), "sc10-ryw-v1", "digest-sc10-ryw-v1"), &[scope.clone()]).expect("v1 commit");
    // A second connection verifies persisted visibility, not writer-local state.
    let reader = SqliteMemoryStorage::open(&path).expect("independent reader open");
    assert_current_is(&reader, &id, &scope, Some(&v1));
    assert_memory_current_is(&reader, &id, &scope, Some(&v1));
    assert_version_visibility(&reader, &id, &v1, &scope, true);
    let records = change_records(&reader, &scope);
    assert_eq!(records.len(), 1, "list_changes expected 1 record, actual {} (path: list_changes)", records.len());
    assert_eq!(records[0].version_id, v1, "list_changes expected v1, actual {:?} (path: list_changes)", records[0].version_id);
    assert_eq!(records[0].commit_sequence, receipt.commit_sequence, "list_changes expected receipt sequence {:?}, actual {:?} (path: list_changes)", receipt.commit_sequence, records[0].commit_sequence);
}

#[test]
fn sc_10_aborted_commit_leaves_no_visible_state() {
    let dir = TestDirectory::new("aborted");
    let path = dir.database_path();
    let scope = test_scope();
    let id = opaque_id("memory-sc10-aborted");
    let v1 = opaque_id("version-sc10-aborted-v1");
    let v2 = opaque_id("version-sc10-aborted-v2");
    let v3 = opaque_id("version-sc10-aborted-v3");
    let mut writer = SqliteMemoryStorage::open(&path).expect("writer open");
    create_test_memory(&mut writer, &id, &scope);
    writer.commit_version(commit_request(&id, None, test_version(&id, &v1, 1, None, &scope), "sc10-aborted-v1", "digest-sc10-aborted-v1"), &[scope.clone()]).expect("baseline v1 commit");

    // Failure A: stale expected-current fence; failure B: conflicting reused idempotency key.
    let stale = writer.commit_version(commit_request(&id, None, test_version(&id, &v2, 2, Some(v1.clone()), &scope), "sc10-aborted-v2", "digest-sc10-aborted-v2"), &[scope.clone()]);
    assert_eq!(stale, Err(StorageError::StaleVersion), "fence injection must return StaleVersion");
    let conflict = writer.commit_version(commit_request(&id, Some(v1.clone()), test_version(&id, &v3, 3, Some(v1.clone()), &scope), "sc10-aborted-v1", "digest-sc10-aborted-v1-conflict"), &[scope.clone()]);
    assert_eq!(conflict, Err(StorageError::IdempotencyConflict), "idempotency injection must return IdempotencyConflict");

    // Fresh connection verifies neither failed operation left visible state.
    let reader = SqliteMemoryStorage::open(&path).expect("post-failure reader open");
    assert_current_is(&reader, &id, &scope, Some(&v1));
    assert_memory_current_is(&reader, &id, &scope, Some(&v1));
    assert_version_visibility(&reader, &id, &v2, &scope, false);
    assert_version_visibility(&reader, &id, &v3, &scope, false);
    let records = change_records(&reader, &scope);
    assert_eq!(records.len(), 1, "list_changes expected baseline only, actual {} (path: list_changes)", records.len());
    assert!(records.iter().all(|r| r.version_id != v2 && r.version_id != v3), "list_changes must exclude failed v2/v3 (path: list_changes)");
    drop(reader);

    // Retry identical v2 key, digest and contents; only the expected fence changes.
    let retry = writer.commit_version(commit_request(&id, Some(v1.clone()), test_version(&id, &v2, 2, Some(v1.clone()), &scope), "sc10-aborted-v2", "digest-sc10-aborted-v2"), &[scope.clone()]).expect("corrected v2 retry");
    assert_eq!(retry.resulting_version_id, v2, "retry receipt must identify v2");
    let retry_reader = SqliteMemoryStorage::open(&path).expect("post-retry reader open");
    assert_current_is(&retry_reader, &id, &scope, Some(&v2));
    assert_memory_current_is(&retry_reader, &id, &scope, Some(&v2));
    assert_version_visibility(&retry_reader, &id, &v2, &scope, true);
    let records = change_records(&retry_reader, &scope);
    assert_eq!(records.len(), 2, "list_changes expected 2 records, actual {} (path: list_changes)", records.len());
    assert!(records.iter().any(|r| r.version_id == v2 && r.commit_sequence == retry.commit_sequence), "list_changes must expose retried v2 with receipt sequence (path: list_changes)");
}

#[test]
fn sc_16_storage_receipt_never_promotes_delivery_state() {
    let dir = TestDirectory::new("sc16");
    let path = dir.database_path();
    let scope = test_scope();
    let id = opaque_id("memory-sc16-storage");
    let v1 = opaque_id("version-sc16-storage-v1");
    let mut storage = SqliteMemoryStorage::open(&path).expect("SC-16 storage open");
    create_test_memory(&mut storage, &id, &scope);
    let receipt = storage.commit_version(commit_request(&id, None, test_version(&id, &v1, 1, None, &scope), "sc16-storage-v1", "digest-sc16-storage-v1"), &[scope.clone()]).expect("storage commit");
    assert_eq!(receipt.resulting_version_id, v1, "receipt must identify committed v1");

    let snapshot = ContextSnapshot {
        identity: ContextIdentity {
            context_id: opaque_id("context-sc16"), scope_refs: vec![scope],
            agent_id: opaque_id("agent-sc16"), agent_instance_id: opaque_id("agent-instance-sc16"),
            session_id: opaque_id("session-sc16"), task_id: None, environment_id: None,
            purpose: "SC-16 delivery boundary test".into(), schema_version: "1".into(),
        },
        context_version: 1, entries: vec![], tombstones: vec![], operation_records: vec![], rendered_bytes: 0,
    };
    let payload = agent_integration::DeliveryPayload::from_snapshot(&snapshot).expect("valid empty snapshot payload");
    let mut adapter = InMemoryContextDeliveryAdapter::default();
    assert!(adapter.applied_snapshot("session-sc16").is_none(), "storage receipt is not Delivered/Accepted/Applied evidence; snapshot must be None before explicit apply");
    assert_eq!(adapter.reconnect("session-sc16"), Ok(None), "storage receipt must not create reconnect state");

    let mut record = DeliveryRecord::new(1);
    assert_eq!(record.state(), DeliveryState::Delivered, "new record must start Delivered");
    assert_ne!(record.state(), DeliveryState::Accepted, "storage receipt is not Accepted evidence");
    assert_ne!(record.state(), DeliveryState::Applied, "storage receipt is not Applied evidence");
    assert_eq!(record.transition(DeliveryState::Applied), Err(AdapterError::IllegalStateTransition { from: DeliveryState::Delivered, to: DeliveryState::Applied }), "Delivered -> Applied must be illegal");
    assert_eq!(record.transition(DeliveryState::Received), Ok(()), "Delivered -> Received");
    assert_eq!(record.transition(DeliveryState::Accepted), Ok(()), "Received -> Accepted");
    assert_eq!(record.transition(DeliveryState::Applied), Err(AdapterError::AppliedRequiresAttestation), "receipt cannot substitute for Applied attestation");

    record.set_attestation(AppliedAttestation {
        context_id: "context-sc16".into(), context_session_id: "session-sc16".into(), target_context_version: 2,
        adapter_id: "adapter-sc16".into(), adapter_instance_id: "adapter-instance-sc16".into(),
        agent_instance_id: "agent-instance-sc16".into(), boundary_id: "boundary-sc16".into(),
        inference_request_id: None, applied_at: "2026-12-01T00:00:00Z".into(),
    });
    assert_eq!(record.transition(DeliveryState::Applied), Err(AdapterError::AppliedVersionMismatch { expected: 1, received: 2 }), "wrong attestation version must be rejected");

    record.set_attestation(AppliedAttestation {
        context_id: "context-sc16".into(), context_session_id: "session-sc16".into(), target_context_version: 1,
        adapter_id: "adapter-sc16".into(), adapter_instance_id: "adapter-instance-sc16".into(),
        agent_instance_id: "agent-instance-sc16".into(), boundary_id: "boundary-sc16".into(),
        inference_request_id: None, applied_at: "2026-12-01T00:00:00Z".into(),
    });
    assert_eq!(record.transition(DeliveryState::Applied), Ok(()), "matching attestation must permit Applied");
    assert_eq!(record.state(), DeliveryState::Applied, "valid attestation must establish Applied");

    // Only explicit adapter apply creates an applied snapshot.
    assert_eq!(adapter.apply("session-sc16", payload.clone()), Ok(ApplyOutcome::Applied), "explicit apply must create snapshot");
    let applied = adapter.applied_snapshot("session-sc16");
    assert!(applied.is_some(), "snapshot must be None before explicit apply and Some after explicit apply");
    assert_eq!(applied.map(|p| p.version()), Some(1), "explicit apply must expose version 1");
    assert_eq!(adapter.apply("session-sc16", payload), Ok(ApplyOutcome::AlreadyApplied), "second apply must be idempotent");
}
