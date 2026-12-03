use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::{
    CommitRequest, MemoryStorage, PrepareRequest, PublicationState, StorageError,
};
use memory_storage_sqlite::{
    AppliedPosition, AuthoritativeCanonicalFence, CanonicalFenceTargetKind, ReplicaServingDecision,
    SqliteMemoryStorage,
};
use rusqlite::Connection;
use std::path::PathBuf;
use std::sync::atomic::{AtomicU64, Ordering};

static NEXT: AtomicU64 = AtomicU64::new(0);

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).unwrap()
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("s1"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:s1".into(),
    }
}

fn memory() -> Memory {
    Memory {
        memory_id: id("m1"),
        memory_kind: "knowledge".into(),
        scope_refs: vec![scope()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Candidate,
        retention_class: "default".into(),
        sensitivity: "normal".into(),
        created_at: "now".into(),
        updated_at: "now".into(),
    }
}

fn version(version_id: &str, number: u64, parent: Option<&str>) -> MemoryVersion {
    MemoryVersion {
        memory_version_id: id(version_id),
        memory_id: id("m1"),
        version_number: number,
        parent_version_id: parent.map(id),
        created_at: "now".into(),
        author_kind: "test".into(),
        change_reason: "update".into(),
        claims: vec![],
        entity_refs: vec![],
        relation_refs: vec![],
        source_refs: vec![],
        provenance_refs: vec![],
        content_digest: format!("digest-{version_id}"),
        schema_version: "1".into(),
    }
}

fn path(label: &str) -> PathBuf {
    std::env::temp_dir().join(format!(
        "sc10-{label}-{}-{}.sqlite",
        std::process::id(),
        NEXT.fetch_add(1, Ordering::SeqCst)
    ))
}

fn cleanup(path: &PathBuf) {
    let _ = std::fs::remove_file(path);
    let _ = std::fs::remove_file(format!("{}-wal", path.display()));
    let _ = std::fs::remove_file(format!("{}-shm", path.display()));
}

fn replica_store(path: &PathBuf) -> SqliteMemoryStorage {
    {
        let connection = Connection::open(path).unwrap();
        SqliteMemoryStorage::init_replica_visibility_schema(&connection).unwrap();
    }
    SqliteMemoryStorage::open(path).unwrap()
}

fn create_store() -> SqliteMemoryStorage {
    let mut store = SqliteMemoryStorage::in_memory().unwrap();
    store.create_memory(memory(), &[scope()]).unwrap();
    store
}

fn commit(store: &mut SqliteMemoryStorage, version_id: &str, number: u64, parent: Option<&str>) {
    store
        .commit_version(
            CommitRequest {
                memory_id: id("m1"),
                expected_current_version: parent.map(id),
                new_version: version(version_id, number, parent),
                idempotency_key: format!("op-{version_id}"),
                request_digest: format!("request-{version_id}"),
            },
            &[scope()],
        )
        .unwrap();
}

#[test]
fn read_your_writes_holds_on_every_authoritative_read_path() {
    let mut store = create_store();
    commit(&mut store, "v1", 1, None);

    let receipt = store
        .commit_version(
            CommitRequest {
                memory_id: id("m1"),
                expected_current_version: Some(id("v1")),
                new_version: version("v2", 2, Some("v1")),
                idempotency_key: "op-v2".into(),
                request_digest: "request-v2".into(),
            },
            &[scope()],
        )
        .unwrap();

    assert_eq!(receipt.resulting_version_id, id("v2"));
    assert_eq!(
        store.read_current(&id("m1"), &[scope()]).unwrap(),
        Some(version("v2", 2, Some("v1")))
    );
    assert_eq!(
        store
            .read_version(&id("m1"), &id("v2"), &[scope()])
            .unwrap(),
        Some(version("v2", 2, Some("v1")))
    );

    assert_eq!(
        store
            .read_memory(&id("m1"), &[scope()])
            .unwrap()
            .unwrap()
            .current_version_id,
        Some(id("v2"))
    );

    let changes = store.list_changes(None, &[scope()], 10).unwrap();
    assert_eq!(changes.records.len(), 2);
    assert_eq!(changes.records[1].version_id, id("v2"));
    assert_eq!(changes.records[1].commit_sequence, receipt.commit_sequence);
}

#[test]
fn post_commit_visibility_survives_reopen_and_is_visible_to_a_fresh_handle() {
    let db = path("reopen");

    {
        let mut store = SqliteMemoryStorage::open(&db).unwrap();
        store.create_memory(memory(), &[scope()]).unwrap();
        commit(&mut store, "v1", 1, None);
    }

    let reopened = SqliteMemoryStorage::open(&db).unwrap();
    assert_eq!(
        reopened.read_current(&id("m1"), &[scope()]).unwrap(),
        Some(version("v1", 1, None))
    );
    assert_eq!(
        reopened
            .read_version(&id("m1"), &id("v1"), &[scope()])
            .unwrap(),
        Some(version("v1", 1, None))
    );

    drop(reopened);
    cleanup(&db);
}

#[test]
fn prepared_hidden_version_is_never_reported_as_current() {
    let mut store = create_store();
    commit(&mut store, "v1", 1, None);
    let before = store.authoritative_serving_position().unwrap();

    store
        .prepare_version(
            PrepareRequest {
                memory_id: id("m1"),
                expected_current_version: Some(id("v1")),
                new_version: version("v2", 2, Some("v1")),
                idempotency_key: "prepare-v2".into(),
                request_digest: "prepare-digest-v2".into(),
                publication_id: "publication-v2".into(),
                generation: 1,
            },
            &[scope()],
        )
        .unwrap();

    assert_eq!(
        store.read_current(&id("m1"), &[scope()]).unwrap(),
        Some(version("v1", 1, None))
    );
    assert_eq!(
        store
            .read_version(&id("m1"), &id("v2"), &[scope()])
            .unwrap(),
        None
    );
    assert_eq!(
        store
            .publication_state("publication-v2", &[scope()])
            .unwrap(),
        Some(PublicationState::PreparedHidden)
    );
    assert_eq!(store.authoritative_serving_position().unwrap(), before);
}

#[test]
fn replica_with_lagging_position_must_not_serve() {
    let db = path("lag");
    let mut store = replica_store(&db);

    let authoritative = AppliedPosition {
        commit_sequence: 2,
        d_fence_generation: 3,
        i_permission_epoch: 2,
    };

    assert_eq!(
        store
            .replica_serving_decision("replica-1", authoritative)
            .unwrap(),
        ReplicaServingDecision::DenyMissingAppliedPosition
    );

    let cases = [
        (
            AppliedPosition {
                commit_sequence: 1,
                d_fence_generation: 2,
                i_permission_epoch: 1,
            },
            ReplicaServingDecision::DenyStaleCommitSequence {
                applied: 1,
                authoritative: 2,
            },
        ),
        (
            AppliedPosition {
                commit_sequence: 2,
                d_fence_generation: 2,
                i_permission_epoch: 1,
            },
            ReplicaServingDecision::DenyStaleFence {
                applied: 2,
                authoritative: 3,
            },
        ),
        (
            AppliedPosition {
                commit_sequence: 2,
                d_fence_generation: 3,
                i_permission_epoch: 1,
            },
            ReplicaServingDecision::DenyStalePermissionEpoch {
                applied: 1,
                authoritative: 2,
            },
        ),
    ];

    for (position, expected) in cases {
        store
            .record_replica_applied_position("replica-1", position)
            .unwrap();
        assert_eq!(
            store
                .replica_serving_decision("replica-1", authoritative)
                .unwrap(),
            expected
        );
    }

    store
        .record_replica_applied_position("replica-1", authoritative)
        .unwrap();
    assert_eq!(
        store
            .replica_serving_decision("replica-1", authoritative)
            .unwrap(),
        ReplicaServingDecision::Serve
    );

    drop(store);
    cleanup(&db);
}

#[test]
fn replica_position_regression_is_rejected() {
    let db = path("regression");
    let mut store = replica_store(&db);

    let original = AppliedPosition {
        commit_sequence: 5,
        d_fence_generation: 5,
        i_permission_epoch: 5,
    };

    store
        .record_replica_applied_position("replica-1", original)
        .unwrap();

    assert_eq!(
        store.record_replica_applied_position(
            "replica-1",
            AppliedPosition {
                commit_sequence: 4,
                d_fence_generation: 5,
                i_permission_epoch: 5,
            }
        ),
        Err(StorageError::StaleVersion)
    );

    assert_eq!(
        store.replica_applied_position("replica-1").unwrap(),
        Some(original)
    );

    drop(store);
    cleanup(&db);
}

#[test]
fn read_your_writes_never_resurrects_a_forgotten_memory() {
    let mut store = create_store();
    commit(&mut store, "v1", 1, None);

    let fence = AuthoritativeCanonicalFence {
        target_kind: CanonicalFenceTargetKind::Memory,
        target_id: id("m1"),
        memory_id: id("m1"),
        d_fence_generation: 1,
        d_commit_cursor: 1,
        i_permission_epoch: 1,
        reason_digest: "sha256:test-d".into(),
    };
    store
        .apply_authoritative_forget_fence(&fence, &[scope()])
        .unwrap();
    assert_eq!(
        store
            .forget_memory(&id("m1"), "forget-reason", &[scope()])
            .unwrap(),
        1
    );

    assert!(store.read_current(&id("m1"), &[scope()]).unwrap().is_none());
    assert!(store.read_memory(&id("m1"), &[scope()]).unwrap().is_none());
    assert!(store
        .read_version(&id("m1"), &id("v1"), &[scope()])
        .unwrap()
        .is_none());
}
