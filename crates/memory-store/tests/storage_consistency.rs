use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::{
    CommitReceipt, MemoryStorage, PrepareRequest, PublicationState, StorageError,
};
use memory_storage_sqlite::SqliteMemoryStorage;
use memory_store::{MemoryStore, MemoryStoreError, RevisionWrite};
use rusqlite::Connection;
use std::path::PathBuf;
use std::time::{SystemTime, UNIX_EPOCH};

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).unwrap()
}

fn scope(idv: &str) -> ScopeRef {
    ScopeRef {
        scope_id: id(idv),
        scope_kind: ScopeKind::User,
        namespace_key: "test".into(),
    }
}

fn memory() -> Memory {
    Memory {
        memory_id: id("m1"),
        memory_kind: "semantic".into(),
        scope_refs: vec![scope("s1")],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Candidate,
        retention_class: "default".into(),
        sensitivity: "normal".into(),
        created_at: "now".into(),
        updated_at: "now".into(),
    }
}

fn revision(idv: &str, n: u64, parent: Option<&str>) -> MemoryVersion {
    MemoryVersion {
        memory_version_id: id(idv),
        memory_id: id("m1"),
        version_number: n,
        parent_version_id: parent.map(id),
        created_at: "now".into(),
        author_kind: "test".into(),
        change_reason: "integration".into(),
        claims: vec![],
        entity_refs: vec![],
        relation_refs: vec![],
        source_refs: vec![],
        provenance_refs: vec![],
        content_digest: format!("digest-{idv}"),
        schema_version: "1".into(),
    }
}

struct TestDb {
    path: PathBuf,
}

impl TestDb {
    fn new() -> Self {
        let nanos = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        Self {
            path: std::env::temp_dir().join(format!(
                "memory-store-consistency-{}-{nanos}.sqlite",
                std::process::id()
            )),
        }
    }

    fn open_store(&self) -> MemoryStore<SqliteMemoryStorage> {
        MemoryStore::new(SqliteMemoryStorage::open(&self.path).unwrap())
    }

    fn count(&self, table: &str) -> i64 {
        assert!(table == "versions" || table == "commit_log");
        Connection::open(&self.path)
            .unwrap()
            .query_row(&format!("SELECT count(*) FROM {table}"), [], |row| {
                row.get(0)
            })
            .unwrap()
    }
}

impl Drop for TestDb {
    fn drop(&mut self) {
        let _ = std::fs::remove_file(&self.path);
        let _ = std::fs::remove_file(format!("{}-wal", self.path.display()));
        let _ = std::fs::remove_file(format!("{}-shm", self.path.display()));
    }
}

fn commit(
    store: &mut MemoryStore<SqliteMemoryStorage>,
    version: MemoryVersion,
    expected: Option<&str>,
    key: &str,
    digest: &str,
) -> Result<CommitReceipt, MemoryStoreError> {
    store.write_revision(
        RevisionWrite {
            memory_id: id("m1"),
            expected_current_version: expected.map(id),
            revision: version,
            idempotency_key: key.into(),
            request_digest: digest.into(),
        },
        &[scope("s1")],
    )
}

fn commit_ok(
    store: &mut MemoryStore<SqliteMemoryStorage>,
    version: MemoryVersion,
    expected: Option<&str>,
    key: &str,
    digest: &str,
) -> CommitReceipt {
    commit(store, version, expected, key, digest).unwrap()
}

fn current_id(store: &MemoryStore<SqliteMemoryStorage>) -> String {
    store
        .read_current(&id("m1"), &[scope("s1")])
        .unwrap()
        .unwrap()
        .memory_version_id
        .as_str()
        .to_owned()
}

fn stored(store: &MemoryStore<SqliteMemoryStorage>, version_id: &str) -> MemoryVersion {
    store
        .read_revision(&id("m1"), &id(version_id), &[scope("s1")])
        .unwrap()
        .unwrap()
}

#[test]
fn current_pointer_tracks_latest_committed_version() {
    let db = TestDb::new();
    let mut store = db.open_store();
    store.create_memory(memory(), &[scope("s1")]).unwrap();
    let v1 = commit_ok(&mut store, revision("v1", 1, None), None, "op1", "digest-1");
    assert_eq!(v1.resulting_version_id, id("v1"));
    assert_eq!(current_id(&store), "v1");
    let v2 = commit_ok(
        &mut store,
        revision("v2", 2, Some("v1")),
        Some("v1"),
        "op2",
        "digest-2",
    );
    assert_eq!(v2.resulting_version_id, id("v2"));
    assert_eq!(current_id(&store), "v2");
    assert_eq!(stored(&store, "v1").memory_version_id, id("v1"));
    assert_eq!(stored(&store, "v1").version_number, 1);
    assert_eq!(store.read_current(&id("m1"), &[scope("s2")]), Ok(None));
}

#[test]
fn version_numbers_and_commit_sequences_are_contiguous() {
    let db = TestDb::new();
    let mut store = db.open_store();
    store.create_memory(memory(), &[scope("s1")]).unwrap();
    let a = commit_ok(&mut store, revision("v1", 1, None), None, "op1", "digest-1");
    let b = commit_ok(
        &mut store,
        revision("v2", 2, Some("v1")),
        Some("v1"),
        "op2",
        "digest-2",
    );
    let c = commit_ok(
        &mut store,
        revision("v3", 3, Some("v2")),
        Some("v2"),
        "op3",
        "digest-3",
    );
    assert_eq!(
        [
            a.commit_sequence.0,
            b.commit_sequence.0,
            c.commit_sequence.0
        ],
        [1, 2, 3]
    );
    for (v, n) in [("v1", 1), ("v2", 2), ("v3", 3)] {
        assert_eq!(stored(&store, v).version_number, n);
    }
    let storage = store.into_storage();
    let changes = storage.list_changes(None, &[scope("s1")], 10).unwrap();
    assert_eq!(
        changes
            .records
            .iter()
            .map(|r| r.commit_sequence.0)
            .collect::<Vec<_>>(),
        vec![1, 2, 3]
    );
    let before = db.count("versions");
    let mut store = MemoryStore::new(storage);
    assert_eq!(
        commit(
            &mut store,
            revision("v4", 9, Some("v3")),
            Some("v3"),
            "op4",
            "digest-4"
        ),
        Err(MemoryStoreError::Storage(StorageError::StaleVersion))
    );
    assert_eq!(db.count("versions"), before);
}

#[test]
fn idempotent_replay_preserves_the_original_receipt_and_rows() {
    let db = TestDb::new();
    let mut store = db.open_store();
    store.create_memory(memory(), &[scope("s1")]).unwrap();
    let first = commit_ok(
        &mut store,
        revision("v1", 1, None),
        None,
        "same-key",
        "same-digest",
    );
    let versions = db.count("versions");
    let commits = db.count("commit_log");
    let replay = commit_ok(
        &mut store,
        revision("v1", 1, None),
        None,
        "same-key",
        "same-digest",
    );
    assert_eq!(replay, first);
    assert_eq!(db.count("versions"), versions);
    assert_eq!(db.count("commit_log"), commits);
    // Idempotency compares memory identity and digest, not the replayed payload.
    let changed = commit_ok(
        &mut store,
        revision("v2", 2, Some("v1")),
        Some("v1"),
        "same-key",
        "same-digest",
    );
    assert_eq!(changed, first);
    assert_eq!(changed.resulting_version_id, id("v1"));
    assert_eq!(db.count("versions"), 1);
    assert_eq!(db.count("commit_log"), 1);
}

#[test]
fn idempotency_rejects_digest_and_memory_identity_conflicts() {
    let db = TestDb::new();
    let mut store = db.open_store();
    store.create_memory(memory(), &[scope("s1")]).unwrap();
    commit_ok(
        &mut store,
        revision("v1", 1, None),
        None,
        "shared-key",
        "digest-1",
    );
    let before = db.count("versions");
    assert_eq!(
        commit(
            &mut store,
            revision("v2", 2, Some("v1")),
            Some("v1"),
            "shared-key",
            "digest-2"
        ),
        Err(MemoryStoreError::Storage(StorageError::IdempotencyConflict))
    );
    assert_eq!(db.count("versions"), before);
    assert_eq!(
        store.resolve_idempotency("shared-key", "digest-2", &[scope("s1")]),
        Err(MemoryStoreError::Storage(StorageError::IdempotencyConflict))
    );
    let mut second = memory();
    second.memory_id = id("m2");
    store.create_memory(second, &[scope("s1")]).unwrap();
    let mut other = revision("other-v1", 1, None);
    other.memory_id = id("m2");
    assert_eq!(
        store.write_revision(
            RevisionWrite {
                memory_id: id("m2"),
                expected_current_version: None,
                revision: other,
                idempotency_key: "shared-key".into(),
                request_digest: "digest-1".into(),
            },
            &[scope("s1")]
        ),
        Err(MemoryStoreError::Storage(StorageError::IdempotencyConflict))
    );
    assert_eq!(db.count("versions"), before);
}

#[test]
fn prepared_versions_remain_hidden_until_atomic_publication() {
    let db = TestDb::new();
    let mut store = db.open_store();
    store.create_memory(memory(), &[scope("s1")]).unwrap();
    commit_ok(&mut store, revision("v1", 1, None), None, "op1", "digest-1");
    let prepared = store
        .prepare_version(
            PrepareRequest {
                memory_id: id("m1"),
                expected_current_version: Some(id("v1")),
                new_version: revision("v2", 2, Some("v1")),
                idempotency_key: "op2".into(),
                request_digest: "digest-2".into(),
                publication_id: "publication-2".into(),
                generation: 1,
            },
            &[scope("s1")],
        )
        .unwrap();
    assert_eq!(prepared.prepared_version_id, id("v2"));
    assert_eq!(db.count("versions"), 2);
    assert_eq!(current_id(&store), "v1");
    assert_eq!(
        store.read_revision(&id("m1"), &id("v2"), &[scope("s1")]),
        Ok(None)
    );
    assert_eq!(
        store.publication_state("publication-2", &[scope("s1")]),
        Ok(Some(PublicationState::PreparedHidden))
    );
    assert_eq!(
        commit(
            &mut store,
            revision("v3", 3, Some("v2")),
            Some("wrong-version"),
            "op3",
            "digest-3"
        ),
        Err(MemoryStoreError::Storage(StorageError::StaleVersion))
    );
    assert_eq!(current_id(&store), "v1");
    assert_eq!(stored(&store, "v1").memory_version_id, id("v1"));
    let published = store
        .publish_prepared("publication-2", Some(id("v1")), &[scope("s1")])
        .unwrap();
    assert_eq!(published.resulting_version_id, id("v2"));
    assert_eq!(published.commit_sequence.0, 2);
    assert_eq!(current_id(&store), "v2");
    assert_eq!(stored(&store, "v2").version_number, 2);
    assert_eq!(
        store.publication_state("publication-2", &[scope("s1")]),
        Ok(Some(PublicationState::Published))
    );
    assert_eq!(db.count("versions"), 2);
}

#[test]
fn committed_version_ids_are_immutable() {
    let db = TestDb::new();
    let mut store = db.open_store();
    store.create_memory(memory(), &[scope("s1")]).unwrap();
    commit_ok(&mut store, revision("v1", 1, None), None, "op1", "digest-1");
    commit_ok(
        &mut store,
        revision("v2", 2, Some("v1")),
        Some("v1"),
        "op2",
        "digest-2",
    );
    let original = stored(&store, "v2");
    let before = db.count("versions");
    assert_eq!(
        commit(
            &mut store,
            revision("v2", 3, Some("v2")),
            Some("v2"),
            "different-key",
            "different-digest"
        ),
        Err(MemoryStoreError::Storage(StorageError::InvalidReference))
    );
    assert_eq!(db.count("versions"), before);
    let after = stored(&store, "v2");
    assert_eq!(after.memory_version_id, original.memory_version_id);
    assert_eq!(after.version_number, original.version_number);
    assert_eq!(after.content_digest, original.content_digest);
    assert_eq!(after.version_number, 2);
    assert_eq!(after.content_digest, "digest-v2");
}
