use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::{ChangePage, CommitRequest, CommitSequence, MemoryStorage, StorageError};
use memory_storage_sqlite::SqliteMemoryStorage;
use std::path::PathBuf;
use std::sync::{Arc, Barrier};
use std::thread;
use std::time::{SystemTime, UNIX_EPOCH};

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).unwrap()
}

fn scope_named(value: &str) -> ScopeRef {
    ScopeRef {
        scope_id: id(value),
        scope_kind: ScopeKind::User,
        namespace_key: format!("user:{value}"),
    }
}

fn memory_named(memory_id: &str, item_scope: ScopeRef) -> Memory {
    Memory {
        memory_id: id(memory_id),
        memory_kind: "knowledge".into(),
        scope_refs: vec![item_scope],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Candidate,
        retention_class: "default".into(),
        sensitivity: "normal".into(),
        created_at: "2026-12-01T00:00:00Z".into(),
        updated_at: "2026-12-01T00:00:00Z".into(),
    }
}

fn version_named(memory_id: &str, version_id: &str, number: u64) -> MemoryVersion {
    MemoryVersion {
        memory_version_id: id(version_id),
        memory_id: id(memory_id),
        version_number: number,
        parent_version_id: None,
        created_at: "2026-12-01T00:00:00Z".into(),
        author_kind: "test".into(),
        change_reason: "canonical commit sequence conformance".into(),
        claims: vec![],
        entity_refs: vec![],
        relation_refs: vec![],
        source_refs: vec![],
        provenance_refs: vec![],
        content_digest: format!("digest-{version_id}"),
        schema_version: "1".into(),
    }
}

fn request(
    memory_id: &str,
    version_id: &str,
    number: u64,
    key: &str,
    parent: Option<&str>,
) -> CommitRequest {
    let mut new_version = version_named(memory_id, version_id, number);
    new_version.parent_version_id = parent.map(id);

    CommitRequest {
        memory_id: id(memory_id),
        expected_current_version: parent.map(id),
        new_version,
        idempotency_key: key.into(),
        request_digest: format!("request-{key}"),
    }
}

fn unique_db_path(label: &str) -> PathBuf {
    let nonce = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap()
        .as_nanos();

    std::env::temp_dir().join(format!(
        "memory-storage-sqlite-commit-sequence-{label}-{}-{nonce}.db",
        std::process::id()
    ))
}

fn remove_db_files(path: &PathBuf) {
    let _ = std::fs::remove_file(path);
    let _ = std::fs::remove_file(PathBuf::from(format!("{}-wal", path.display())));
    let _ = std::fs::remove_file(PathBuf::from(format!("{}-shm", path.display())));
}

fn setup_memory(path: &PathBuf, memory_id: &str, item_scope: ScopeRef) {
    let mut store = SqliteMemoryStorage::open(path).unwrap();
    store
        .create_memory(memory_named(memory_id, item_scope.clone()), &[item_scope])
        .unwrap();
}

fn sequences(page: &ChangePage) -> Vec<u64> {
    page.records
        .iter()
        .map(|record| record.commit_sequence.0)
        .collect()
}

#[test]
fn commits_across_scopes_share_one_strictly_increasing_sequence() {
    let path = unique_db_path("global-order");
    let scope_a = scope_named("scope-a");
    let scope_b = scope_named("scope-b");

    setup_memory(&path, "memory-a", scope_a.clone());
    setup_memory(&path, "memory-b", scope_b.clone());

    let mut store = SqliteMemoryStorage::open(&path).unwrap();

    let first = store
        .commit_version(
            request("memory-a", "version-a-1", 1, "operation-a-1", None),
            std::slice::from_ref(&scope_a),
        )
        .unwrap();

    let second = store
        .commit_version(
            request("memory-b", "version-b-1", 1, "operation-b-1", None),
            std::slice::from_ref(&scope_b),
        )
        .unwrap();

    let third = store
        .commit_version(
            request(
                "memory-a",
                "version-a-2",
                2,
                "operation-a-2",
                Some("version-a-1"),
            ),
            &[scope_a],
        )
        .unwrap();

    assert_eq!(first.commit_sequence, CommitSequence(1));
    assert_eq!(second.commit_sequence, CommitSequence(2));
    assert_eq!(third.commit_sequence, CommitSequence(3));

    assert!(
        first.commit_sequence < second.commit_sequence
            && second.commit_sequence < third.commit_sequence
    );

    drop(store);
    remove_db_files(&path);
}

#[test]
fn reopening_database_continues_after_last_committed_sequence() {
    let path = unique_db_path("reopen");
    let item_scope = scope_named("scope-reopen");

    setup_memory(&path, "memory-reopen", item_scope.clone());

    let first_sequence = {
        let mut store = SqliteMemoryStorage::open(&path).unwrap();
        store
            .commit_version(
                request("memory-reopen", "version-reopen-1", 1, "reopen-1", None),
                std::slice::from_ref(&item_scope),
            )
            .unwrap()
            .commit_sequence
    };

    let second_sequence = {
        let mut reopened = SqliteMemoryStorage::open(&path).unwrap();
        reopened
            .commit_version(
                request(
                    "memory-reopen",
                    "version-reopen-2",
                    2,
                    "reopen-2",
                    Some("version-reopen-1"),
                ),
                &[item_scope],
            )
            .unwrap()
            .commit_sequence
    };

    assert_eq!(first_sequence, CommitSequence(1));
    assert_eq!(second_sequence, CommitSequence(2));
    assert!(second_sequence > first_sequence);

    remove_db_files(&path);
}

#[test]
fn concurrent_writers_allocate_unique_sequences_without_regression() {
    let path = unique_db_path("concurrent");
    let scope_a = scope_named("scope-concurrent-a");
    let scope_b = scope_named("scope-concurrent-b");

    setup_memory(&path, "memory-concurrent-a", scope_a.clone());
    setup_memory(&path, "memory-concurrent-b", scope_b.clone());

    let first_store = SqliteMemoryStorage::open(&path).unwrap();
    let second_store = SqliteMemoryStorage::open(&path).unwrap();

    let barrier = Arc::new(Barrier::new(2));

    let first_barrier = barrier.clone();
    let first = thread::spawn(move || {
        let mut store = first_store;
        first_barrier.wait();

        store.commit_version(
            request(
                "memory-concurrent-a",
                "version-concurrent-a",
                1,
                "concurrent-a",
                None,
            ),
            &[scope_a],
        )
    });

    let second_barrier = barrier.clone();
    let second = thread::spawn(move || {
        let mut store = second_store;
        second_barrier.wait();

        store.commit_version(
            request(
                "memory-concurrent-b",
                "version-concurrent-b",
                1,
                "concurrent-b",
                None,
            ),
            &[scope_b],
        )
    });

    let first_result = first.join().unwrap().unwrap();
    let second_result = second.join().unwrap().unwrap();

    let mut assigned = [
        first_result.commit_sequence.0,
        second_result.commit_sequence.0,
    ];
    assigned.sort_unstable();

    assert_eq!(assigned, [1, 2]);

    let reopened = SqliteMemoryStorage::open(&path).unwrap();
    let all_changes = reopened
        .list_changes(
            None,
            &[
                scope_named("scope-concurrent-a"),
                scope_named("scope-concurrent-b"),
            ],
            10,
        )
        .unwrap();

    assert_eq!(sequences(&all_changes), vec![1, 2]);
    assert_eq!(all_changes.next_cursor, Some(CommitSequence(2)));

    drop(reopened);
    remove_db_files(&path);
}

#[test]
fn scoped_pagination_does_not_skip_or_duplicate_records_across_hidden_sequence_gaps() {
    let path = unique_db_path("scoped-gap");
    let scope_a = scope_named("scope-gap-a");
    let scope_b = scope_named("scope-gap-b");

    setup_memory(&path, "memory-gap-a", scope_a.clone());
    setup_memory(&path, "memory-gap-b", scope_b.clone());

    let mut store = SqliteMemoryStorage::open(&path).unwrap();

    store
        .commit_version(
            request("memory-gap-a", "version-gap-a-1", 1, "gap-a-1", None),
            std::slice::from_ref(&scope_a),
        )
        .unwrap();

    store
        .commit_version(
            request("memory-gap-b", "version-gap-b-1", 1, "gap-b-1", None),
            &[scope_b],
        )
        .unwrap();

    store
        .commit_version(
            request(
                "memory-gap-a",
                "version-gap-a-2",
                2,
                "gap-a-2",
                Some("version-gap-a-1"),
            ),
            std::slice::from_ref(&scope_a),
        )
        .unwrap();

    store
        .commit_version(
            request(
                "memory-gap-a",
                "version-gap-a-3",
                3,
                "gap-a-3",
                Some("version-gap-a-2"),
            ),
            std::slice::from_ref(&scope_a),
        )
        .unwrap();

    let first_page = store
        .list_changes(None, std::slice::from_ref(&scope_a), 1)
        .unwrap();

    assert_eq!(sequences(&first_page), vec![1]);
    assert_eq!(first_page.next_cursor, Some(CommitSequence(1)));

    let second_page = store
        .list_changes(first_page.next_cursor, std::slice::from_ref(&scope_a), 1)
        .unwrap();

    assert_eq!(sequences(&second_page), vec![3]);
    assert_eq!(second_page.next_cursor, Some(CommitSequence(3)));

    let third_page = store
        .list_changes(second_page.next_cursor, std::slice::from_ref(&scope_a), 1)
        .unwrap();

    assert_eq!(sequences(&third_page), vec![4]);
    assert_eq!(third_page.next_cursor, Some(CommitSequence(4)));

    let end = store
        .list_changes(third_page.next_cursor, std::slice::from_ref(&scope_a), 1)
        .unwrap();

    assert!(end.records.is_empty());
    assert_eq!(end.next_cursor, None);

    // Exhaustion with no rows remaining also preserves the accepted None
    // cursor contract rather than returning the supplied cursor.
    let exhausted_again = store
        .list_changes(Some(CommitSequence(4)), &[scope_a], 1)
        .unwrap();

    assert!(exhausted_again.records.is_empty());
    assert_eq!(exhausted_again.next_cursor, None);

    drop(store);
    remove_db_files(&path);
}

#[test]
fn rolled_back_commit_does_not_consume_canonical_sequence() {
    let path = unique_db_path("rollback");
    let item_scope = scope_named("scope-rollback");

    setup_memory(&path, "memory-rollback-a", item_scope.clone());
    setup_memory(&path, "memory-rollback-b", item_scope.clone());

    let mut store = SqliteMemoryStorage::open(&path).unwrap();

    let first = store
        .commit_version(
            request(
                "memory-rollback-a",
                "version-rollback-shared",
                1,
                "rollback-first",
                None,
            ),
            std::slice::from_ref(&item_scope),
        )
        .unwrap();

    // The duplicate version primary key causes an error after the allocator
    // has calculated the next sequence. The failed transaction is rolled back.
    let failed = store.commit_version(
        request(
            "memory-rollback-b",
            "version-rollback-shared",
            1,
            "rollback-duplicate",
            None,
        ),
        std::slice::from_ref(&item_scope),
    );

    assert_eq!(failed, Err(StorageError::InvalidReference));

    let next = store
        .commit_version(
            request(
                "memory-rollback-b",
                "version-rollback-after",
                1,
                "rollback-after",
                None,
            ),
            std::slice::from_ref(&item_scope),
        )
        .unwrap();

    assert_eq!(first.commit_sequence, CommitSequence(1));
    assert_eq!(next.commit_sequence, CommitSequence(2));

    let page = store.list_changes(None, &[item_scope], 10).unwrap();

    assert_eq!(sequences(&page), vec![1, 2]);
    assert_eq!(page.next_cursor, Some(CommitSequence(2)));

    drop(store);
    remove_db_files(&path);
}

#[test]
fn zero_limit_preserves_the_supplied_cursor() {
    let store = SqliteMemoryStorage::in_memory().unwrap();
    let cursor = Some(CommitSequence(17));

    let page = store
        .list_changes(cursor, &[scope_named("scope-zero")], 0)
        .unwrap();

    assert!(page.records.is_empty());
    assert_eq!(page.next_cursor, cursor);
}
