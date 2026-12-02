//! Phase 1 fence-authority convergence (AID-2026-837).
//!
//! Contract under test: `memory-event-store` (D) is the only logical fence
//! authority. The storage layer refuses to write a D fence, refuses to answer
//! fence-authority questions from its frozen mirror, and keeps the frozen
//! `authoritative_canonical_fences` table as a deny-only, read-only migration
//! source that can never permit anything.
use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::{CommitRequest, MemoryStorage, StorageError};
use memory_storage_sqlite::{
    fence_authority_unavailable, AuthoritativeCanonicalFence, CanonicalAuthorityWatermarks,
    CanonicalFenceTargetKind, SqliteMemoryStorage,
};
use rusqlite::Connection;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

static NEXT: AtomicU64 = AtomicU64::new(0);

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("valid id")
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

fn fence(generation: u64, cursor: u64, epoch: u64, reason: &str) -> AuthoritativeCanonicalFence {
    AuthoritativeCanonicalFence {
        target_kind: CanonicalFenceTargetKind::Memory,
        target_id: id("m1"),
        memory_id: id("m1"),
        d_fence_generation: generation,
        d_commit_cursor: cursor,
        i_permission_epoch: epoch,
        reason_digest: reason.into(),
    }
}

fn path() -> PathBuf {
    std::env::temp_dir().join(format!(
        "fence-phase1-{}-{}.sqlite",
        std::process::id(),
        NEXT.fetch_add(1, Ordering::SeqCst)
    ))
}

fn cleanup(path: &Path) {
    let _ = std::fs::remove_file(path);
    let _ = std::fs::remove_file(format!("{}-wal", path.display()));
    let _ = std::fs::remove_file(format!("{}-shm", path.display()));
}

fn store_with_one_commit() -> (PathBuf, SqliteMemoryStorage) {
    let db = path();
    let mut store = SqliteMemoryStorage::open(&db).expect("open store");
    store
        .create_memory(memory(), &[scope()])
        .expect("create m1");
    store
        .commit_version(
            CommitRequest {
                memory_id: id("m1"),
                expected_current_version: None,
                new_version: version("v1"),
                idempotency_key: "phase1-commit".into(),
                request_digest: "phase1-commit-digest".into(),
            },
            &[scope()],
        )
        .expect("commit v1");
    (db, store)
}

fn mirror_row_count(path: &Path) -> i64 {
    let connection = Connection::open(path).expect("open for inspection");
    connection
        .query_row(
            "SELECT COUNT(*) FROM authoritative_canonical_fences",
            [],
            |row| row.get(0),
        )
        .expect("count frozen mirror rows")
}

#[test]
fn write_path_is_refused_and_the_frozen_mirror_stays_empty() {
    let (db, mut store) = store_with_one_commit();

    assert_eq!(
        store.apply_authoritative_forget_fence(&fence(3, 7, 2, "reason"), &[scope()]),
        Err(fence_authority_unavailable()),
        "the production write path must return an explicit error"
    );
    assert_eq!(
        mirror_row_count(&db),
        0,
        "a refused write must not leave a row behind"
    );

    // A refused write must not forget the memory either: the operation has no
    // partial side effects.
    assert!(store.read_current(&id("m1"), &[scope()]).unwrap().is_some());

    drop(store);
    cleanup(&db);
}

#[test]
fn authority_queries_fail_closed_when_only_the_old_table_has_a_row() {
    let (db, store) = store_with_one_commit();

    // Simulate a database written by a pre-phase-1 build: the mirror has a row
    // and D has no corresponding record.
    {
        let connection = Connection::open(&db).expect("open for legacy row");
        connection
            .execute(
                "INSERT INTO authoritative_canonical_fences
                    (target_kind, target_id, d_fence_generation, d_commit_cursor,
                     i_permission_epoch, reason_digest, recorded_at)
                 VALUES ('Memory', 'm1', 4, 9, 3, 'legacy-reason', 'then')",
                [],
            )
            .expect("insert legacy mirror row");
    }

    // The storage layer must refuse to answer the authority question rather
    // than answer it from the frozen table (either direction would be a lie).
    assert_eq!(
        store.is_canonical_target_fenced(CanonicalFenceTargetKind::Memory, "m1"),
        Err(fence_authority_unavailable())
    );
    assert_eq!(
        store.max_canonical_commit_cursor(),
        Err(fence_authority_unavailable())
    );
    assert_eq!(
        store.canonical_authority_watermarks(),
        Err(fence_authority_unavailable())
    );

    // The legacy row still suppresses reads: the frozen floor is deny-only, so
    // the failure direction is closed, never permissive.
    assert!(store.read_current(&id("m1"), &[scope()]).unwrap().is_none());

    drop(store);
    cleanup(&db);
}

#[test]
fn frozen_mirror_and_legacy_projection_stay_readable_for_migration() {
    let (db, mut store) = store_with_one_commit();

    let imported = store
        .import_legacy_fence_projection_from_d(&fence(5, 9, 4, "migration"), &[scope()])
        .expect("migration importer records the legacy projection");

    assert_eq!(
        imported,
        CanonicalAuthorityWatermarks {
            max_d_fence_generation: 5,
            max_i_permission_epoch: 4,
        }
    );
    assert_eq!(
        store.legacy_fence_mirror_watermarks().unwrap(),
        imported,
        "the frozen mirror stays readable for phase-2 migration"
    );
    assert_eq!(
        mirror_row_count(&db),
        0,
        "the importer never writes the frozen mirror"
    );

    // The imported fence is a local projection: it suppresses, it does not
    // become a second authority answer.
    assert!(store.read_current(&id("m1"), &[scope()]).unwrap().is_none());
    assert_eq!(
        store.is_canonical_target_fenced(CanonicalFenceTargetKind::Memory, "m1"),
        Err(fence_authority_unavailable())
    );

    drop(store);
    cleanup(&db);
}

#[test]
fn ordinary_commit_and_read_path_is_unaffected() {
    let (db, mut store) = store_with_one_commit();

    assert!(store.read_current(&id("m1"), &[scope()]).unwrap().is_some());
    assert_eq!(
        store.legacy_fence_mirror_watermarks().unwrap(),
        CanonicalAuthorityWatermarks {
            max_d_fence_generation: 0,
            max_i_permission_epoch: 0,
        },
        "no fence authority is invented by an ordinary commit"
    );
    assert_eq!(
        store
            .read_version(&id("m1"), &id("v1"), &[scope()])
            .unwrap(),
        Some(version("v1"))
    );

    // A refused fence write leaves the normal path intact.
    assert_eq!(
        store.apply_authoritative_forget_fence(&fence(1, 1, 1, "noop"), &[scope()]),
        Err(StorageError::TransactionUnavailable)
    );
    assert!(store.read_current(&id("m1"), &[scope()]).unwrap().is_some());

    drop(store);
    cleanup(&db);
}
