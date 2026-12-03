//! C 案（最小闭环）不可达性证明：集成测试以非 `cfg(test)` 档位链接库，
//! 因此 `LOCAL_MINT_ALLOWED == false`，四条本地铸造入口必须 fail-closed，
//! 且拒绝前后数据库行数完全一致。

use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::{CommitRequest, MemoryStorage, PrepareRequest, StorageError};
use memory_storage_sqlite::SqliteMemoryStorage;
use rusqlite::Connection;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

static NEXT_FILE_ID: AtomicU64 = AtomicU64::new(1);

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

fn version(version_id: &str) -> MemoryVersion {
    MemoryVersion {
        memory_version_id: id(version_id),
        memory_id: id("m1"),
        version_number: 1,
        parent_version_id: None,
        created_at: "now".into(),
        author_kind: "test".into(),
        change_reason: "test".into(),
        claims: vec![],
        entity_refs: vec![],
        relation_refs: vec![],
        source_refs: vec![],
        provenance_refs: vec![],
        content_digest: format!("digest-{version_id}"),
        schema_version: "1".into(),
    }
}

fn database_path(label: &str) -> PathBuf {
    let serial = NEXT_FILE_ID.fetch_add(1, Ordering::Relaxed);
    std::env::temp_dir().join(format!(
        "c-case-fail-closed-{label}-{}-{serial}.sqlite",
        std::process::id()
    ))
}

fn rows(path: &Path, table: &str) -> i64 {
    let connection = Connection::open(path).expect("open side connection");
    connection
        .query_row(&format!("SELECT COUNT(*) FROM {table}"), [], |row| {
            row.get(0)
        })
        .expect("count rows")
}

fn text(path: &Path, sql: &str) -> String {
    let connection = Connection::open(path).expect("open side connection");
    connection
        .query_row(sql, [], |row| row.get(0))
        .expect("read column")
}

fn prepared_request() -> PrepareRequest {
    PrepareRequest {
        memory_id: id("m1"),
        expected_current_version: None,
        new_version: version("v1"),
        idempotency_key: "op-1".into(),
        request_digest: "digest-op-1".into(),
        publication_id: "publication-1".into(),
        generation: 1,
    }
}

#[test]
fn commit_version_rejects_missing_d_commit_cursor() {
    let path = database_path("commit");
    let mut store = SqliteMemoryStorage::open(&path).unwrap();
    store.create_memory(memory(), &[scope()]).unwrap();

    let commit_log_before = rows(&path, "commit_log");
    let versions_before = rows(&path, "versions");

    let error = store
        .commit_version(
            CommitRequest {
                memory_id: id("m1"),
                expected_current_version: None,
                new_version: version("v1"),
                idempotency_key: "op-1".into(),
                request_digest: "digest-op-1".into(),
            },
            &[scope()],
        )
        .expect_err("commit_version must fail closed without D commit cursor");

    assert!(
        matches!(error, StorageError::ProvenanceIncomplete),
        "unexpected error: {error:?}"
    );
    assert_eq!(rows(&path, "commit_log"), commit_log_before);
    assert_eq!(rows(&path, "versions"), versions_before);
    assert!(store.read_current(&id("m1"), &[scope()]).unwrap().is_none());
}

#[test]
fn publish_prepared_rejects_missing_d_commit_cursor() {
    let path = database_path("publish");
    let mut store = SqliteMemoryStorage::open(&path).unwrap();
    store.create_memory(memory(), &[scope()]).unwrap();
    store
        .prepare_version(prepared_request(), &[scope()])
        .unwrap();

    let commit_log_before = rows(&path, "commit_log");
    let versions_before = rows(&path, "versions");

    let error = store
        .publish_prepared("publication-1", None, &[scope()])
        .expect_err("publish_prepared must fail closed without D commit cursor");

    assert!(
        matches!(error, StorageError::ProvenanceIncomplete),
        "unexpected error: {error:?}"
    );
    assert_eq!(rows(&path, "commit_log"), commit_log_before);
    assert_eq!(rows(&path, "versions"), versions_before);
    assert_eq!(
        text(
            &path,
            "SELECT state FROM publication_preparations WHERE publication_id = 'publication-1'"
        ),
        "PreparedHidden"
    );
}

#[test]
fn legacy_forget_memory_fails_closed_without_d_authority() {
    let path = database_path("forget-memory");
    let mut store = SqliteMemoryStorage::open(&path).unwrap();
    store.create_memory(memory(), &[scope()]).unwrap();

    let fences_before = rows(&path, "canonical_forget_fences");

    let error = store
        .forget_memory(&id("m1"), "reason-digest", &[scope()])
        .expect_err("forget_memory must fail closed without D fence authority");

    assert!(
        matches!(error, StorageError::ProvenanceIncomplete),
        "unexpected error: {error:?}"
    );
    assert_eq!(rows(&path, "canonical_forget_fences"), fences_before);
    assert!(store.read_memory(&id("m1"), &[scope()]).unwrap().is_some());
}

#[test]
fn legacy_forget_version_fails_closed_without_d_authority() {
    let path = database_path("forget-version");
    let mut store = SqliteMemoryStorage::open(&path).unwrap();
    store.create_memory(memory(), &[scope()]).unwrap();
    store
        .prepare_version(prepared_request(), &[scope()])
        .unwrap();

    let fences_before = rows(&path, "canonical_forget_fences");

    let error = store
        .forget_version(&id("m1"), &id("v1"), "reason-digest", &[scope()])
        .expect_err("forget_version must fail closed without D fence authority");

    assert!(
        matches!(error, StorageError::ProvenanceIncomplete),
        "unexpected error: {error:?}"
    );
    assert_eq!(rows(&path, "canonical_forget_fences"), fences_before);
    assert!(store
        .read_version(&id("m1"), &id("v1"), &[scope()])
        .unwrap()
        .is_none());
}
