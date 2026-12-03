//! M20: `create_memory` must report *why* a write failed instead of folding
//! every SQLite error into `InvalidReference`.
//!
//! The reference diagnosis is `UNIQUE constraint failed: memories.memory_id`
//! being surfaced as `Storage(InvalidReference)`. These tests pin the split:
//! a key collision is `UniqueViolation`, contention is `BusyOrLocked`, and
//! `InvalidReference` stays reserved for a genuinely invalid reference.

use memory_domain::{Memory, MemoryLifecycle, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::{CommitRequest, MemoryStorage, StorageError};
use memory_storage_sqlite::SqliteMemoryStorage;
use std::path::PathBuf;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("valid identity")
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("scope-1"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:1".into(),
    }
}

fn memory(memory_id: &str, current_version_id: Option<OpaqueId>) -> Memory {
    Memory {
        memory_id: id(memory_id),
        memory_kind: "fact".into(),
        scope_refs: vec![scope()],
        current_version_id,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "standard".into(),
        sensitivity: "normal".into(),
        created_at: "2026-12-01T00:00:00Z".into(),
        updated_at: "2026-12-01T00:00:00Z".into(),
    }
}

fn database_path(label: &str) -> PathBuf {
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .expect("system clock")
        .as_nanos();

    std::env::temp_dir().join(format!(
        "aimb-errcls-{label}-{}-{nanos}.sqlite",
        std::process::id()
    ))
}

fn cleanup(path: &PathBuf) {
    let _ = std::fs::remove_file(path);

    for suffix in ["-wal", "-shm"] {
        let mut sidecar = path.as_os_str().to_os_string();
        sidecar.push(suffix);
        let _ = std::fs::remove_file(PathBuf::from(sidecar));
    }
}

#[test]
fn duplicate_memory_id_is_a_unique_violation_not_an_invalid_reference() {
    let path = database_path("duplicate");
    let mut storage = SqliteMemoryStorage::open(&path).expect("open");

    storage
        .create_memory(memory("m-dup", None), &[scope()])
        .expect("first insert succeeds");

    let second = storage.create_memory(memory("m-dup", None), &[scope()]);

    match second {
        Err(StorageError::UniqueViolation { ref entity }) => {
            assert_eq!(entity, "memories", "the colliding entity must be named");
        }
        other => panic!("expected UniqueViolation for a duplicate memory_id, got {other:?}"),
    }

    // The failed insert must not damage the row that already exists.
    assert!(
        storage
            .read_memory(&id("m-dup"), &[scope()])
            .expect("read after conflict")
            .is_some(),
        "the original row must survive a rejected duplicate"
    );

    drop(storage);
    cleanup(&path);
}

#[test]
fn create_memory_succeeds_for_a_fresh_id() {
    let path = database_path("fresh");
    let mut storage = SqliteMemoryStorage::open(&path).expect("open");

    assert_eq!(
        storage.create_memory(memory("m-fresh", None), &[scope()]),
        Ok(())
    );

    drop(storage);
    cleanup(&path);
}

#[test]
fn dangling_current_version_is_still_an_invalid_reference() {
    let path = database_path("dangling");
    let mut storage = SqliteMemoryStorage::open(&path).expect("open");

    // Creation persists no version, so pointing at one is a real bad reference.
    let result = storage.create_memory(memory("m-bad-ref", Some(id("v-missing"))), &[scope()]);

    assert_eq!(
        result,
        Err(StorageError::InvalidReference),
        "a dangling current_version_id must stay InvalidReference"
    );

    drop(storage);
    cleanup(&path);
}

#[test]
fn commit_with_mismatched_memory_id_is_still_an_invalid_reference() {
    let path = database_path("commit-mismatch");
    let mut storage = SqliteMemoryStorage::open(&path).expect("open");

    let request = CommitRequest {
        memory_id: id("m-owner"),
        expected_current_version: None,
        new_version: memory_version("m-other", "v-1"),
        idempotency_key: "commit-mismatch".into(),
        request_digest: "digest-mismatch".into(),
    };

    assert_eq!(
        storage.commit_version(request, &[scope()]),
        Err(StorageError::InvalidReference),
        "a version belonging to another memory must stay InvalidReference"
    );

    drop(storage);
    cleanup(&path);
}

#[test]
fn a_held_write_lock_surfaces_as_busy_or_locked() {
    let path = database_path("busy");
    let mut storage = SqliteMemoryStorage::open(&path).expect("open");

    // A second connection takes the write lock; the storage handle then
    // exhausts its busy_timeout and must report contention, not a bad reference.
    let blocker = rusqlite::Connection::open(&path).expect("open blocker connection");
    blocker
        .busy_timeout(Duration::from_secs(5))
        .expect("blocker busy timeout");
    blocker
        .execute_batch("BEGIN IMMEDIATE;")
        .expect("blocker takes the write lock");

    let result = storage.create_memory(memory("m-busy", None), &[scope()]);

    assert_eq!(
        result,
        Err(StorageError::BusyOrLocked),
        "lock contention must be retryable, not a bad reference"
    );

    blocker
        .execute_batch("ROLLBACK;")
        .expect("blocker releases the write lock");

    // Retrying after the lock is released must succeed: the failure was transient.
    assert_eq!(
        storage.create_memory(memory("m-busy", None), &[scope()]),
        Ok(())
    );

    drop(blocker);
    drop(storage);
    cleanup(&path);
}

fn memory_version(memory_id: &str, version_id: &str) -> memory_domain::MemoryVersion {
    memory_domain::MemoryVersion {
        memory_version_id: id(version_id),
        memory_id: id(memory_id),
        version_number: 1,
        parent_version_id: None,
        created_at: "2026-12-01T00:00:00Z".into(),
        author_kind: "test".into(),
        change_reason: "initial".into(),
        claims: vec![],
        entity_refs: vec![],
        relation_refs: vec![],
        source_refs: vec![],
        provenance_refs: vec![],
        content_digest: "sha256:initial".into(),
        schema_version: "1".into(),
    }
}
