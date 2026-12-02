//! `RT-01` / `RT-02` evidence: FTS writes run inside the caller's single
//! `ActiveWriteTx` and are gated by `DAuthorityPort`, not by the local Storage
//! Fence projection.

use std::path::Path;

use memory_domain::{Memory, MemoryLifecycle, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::{MemoryStorage, StorageError};
use memory_storage_sqlite::authority::{DAuthorityPort, SqliteDAuthority};
use memory_storage_sqlite::fts5::{
    advance_fts5_watermark_in_tx, erase_and_reindex_in_tx, rebuild_fts5_index_in_tx,
    upsert_fts5_entry_in_tx, Fts5ConsistencyMode, Fts5SearchCompleteness, Fts5SearchRequest,
    IndexWatermark,
};
use memory_storage_sqlite::uow::ActiveWriteTx;
use memory_storage_sqlite::{
    AuthoritativeCanonicalFence, CanonicalFenceTargetKind, SqliteMemoryStorage,
};
use rusqlite::Connection;

type UpsertFts5InTx = fn(
    &mut ActiveWriteTx<'_>,
    &dyn DAuthorityPort,
    &str,
    &str,
    &str,
    &[ScopeRef],
) -> Result<(), StorageError>;

type AdvanceWatermarkInTx = fn(&mut ActiveWriteTx<'_>, &IndexWatermark) -> Result<(), StorageError>;

type RebuildFts5InTx =
    fn(&mut ActiveWriteTx<'_>, &dyn DAuthorityPort, &str, i64, i64) -> Result<(), StorageError>;

type EraseAndReindexInTx =
    fn(&mut ActiveWriteTx<'_>, &dyn DAuthorityPort, &[OpaqueId]) -> Result<usize, StorageError>;

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("valid id")
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("rt02-scope"),
        scope_kind: ScopeKind::Project,
        namespace_key: "ns-rt02".into(),
    }
}

fn memory(memory_id: &str, scope: &ScopeRef) -> Memory {
    Memory {
        memory_id: id(memory_id),
        memory_kind: "note".into(),
        scope_refs: vec![scope.clone()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "standard".into(),
        sensitivity: "normal".into(),
        created_at: "2026-12-02T00:00:00Z".into(),
        updated_at: "2026-12-02T00:00:00Z".into(),
    }
}

fn fence(memory_id: &str) -> AuthoritativeCanonicalFence {
    fence_at(memory_id, 1, 10)
}

fn fence_at(memory_id: &str, generation: u64, cursor: u64) -> AuthoritativeCanonicalFence {
    AuthoritativeCanonicalFence {
        target_kind: CanonicalFenceTargetKind::Memory,
        target_id: id(memory_id),
        memory_id: id(memory_id),
        d_fence_generation: generation,
        d_commit_cursor: cursor,
        i_permission_epoch: 1,
        reason_digest: "rt02-reason-digest".into(),
    }
}

fn temp_db_path(label: &str) -> std::path::PathBuf {
    use std::sync::atomic::{AtomicU64, Ordering};

    static NEXT_ID: AtomicU64 = AtomicU64::new(0);

    let unique_id = NEXT_ID.fetch_add(1, Ordering::Relaxed);
    let path = std::env::temp_dir().join(format!(
        "uow-atomicity-{label}-{}-{unique_id}.sqlite",
        std::process::id(),
    ));

    remove_db_files(&path);
    path
}

fn remove_db_files(path: &Path) {
    let _ = std::fs::remove_file(path);

    let mut wal_path = path.as_os_str().to_os_string();
    wal_path.push("-wal");
    let _ = std::fs::remove_file(std::path::PathBuf::from(wal_path));

    let mut shm_path = path.as_os_str().to_os_string();
    shm_path.push("-shm");
    let _ = std::fs::remove_file(std::path::PathBuf::from(shm_path));
}

fn count_rows(connection: &Connection, table: &str) -> i64 {
    let sql = format!("SELECT COUNT(*) FROM {table}");
    connection
        .query_row(&sql, [], |row| row.get(0))
        .expect("count rows")
}

fn search_request(query: &str, consistency: Fts5ConsistencyMode) -> Fts5SearchRequest {
    Fts5SearchRequest {
        partition_id: "p".into(),
        query: query.into(),
        limit: 20,
        consistency,
    }
}

#[test]
fn uow_atomicity_rolls_back_fence_and_index_together() {
    let path = temp_db_path("atomicity");
    let scope = scope();
    let mut store = SqliteMemoryStorage::open(&path).expect("open file storage");

    store
        .create_memory(memory("m1", &scope), std::slice::from_ref(&scope))
        .expect("seed m1");
    store
        .create_memory(memory("m2", &scope), std::slice::from_ref(&scope))
        .expect("seed m2");

    let authority = SqliteDAuthority;

    // Inject a failure after both the authoritative fence and a different
    // memory's FTS document have been written in the same transaction.
    {
        let mut tx = store.begin_write().expect("begin rollback transaction");

        authority
            .advance_fence(&mut tx, &fence("m1"))
            .expect("advance D fence");

        upsert_fts5_entry_in_tx(
            &mut tx,
            &authority,
            "m2",
            "v-m2",
            "indexed text",
            std::slice::from_ref(&scope),
        )
        .expect("write m2 FTS document");

        assert_eq!(
            count_rows(tx.connection(), "fts5_documents"),
            1,
            "the FTS document must exist inside the transaction before rollback"
        );

        assert_eq!(
            upsert_fts5_entry_in_tx(
                &mut tx,
                &authority,
                "m1",
                "v-m1",
                "late",
                std::slice::from_ref(&scope),
            ),
            Err(StorageError::Forgotten)
        );

        // Deliberately do not commit: dropping the active UoW must roll back
        // both the fence and the successful FTS write.
        drop(tx);
    }

    {
        let connection = Connection::open(&path).expect("open read-only verification connection");

        assert_eq!(count_rows(&connection, "authoritative_canonical_fences"), 0);
        assert_eq!(count_rows(&connection, "fts5_documents"), 0);
        assert_eq!(count_rows(&connection, "memories_fts"), 0);
    }

    let response = store
        .search_fts5(
            &search_request("indexed", Fts5ConsistencyMode::NonStrict),
            std::slice::from_ref(&scope),
        )
        .unwrap_or_else(|error| panic!("search after rollback must not fail: {error:?}"));

    assert!(
        response.hits.is_empty(),
        "rolled-back FTS document must not be searchable"
    );

    // Commit control: the same fence and FTS writes must persist when the
    // caller commits the shared transaction.
    {
        let mut tx = store.begin_write().expect("begin commit transaction");

        authority
            .advance_fence(&mut tx, &fence("m1"))
            .expect("advance D fence in commit control");

        upsert_fts5_entry_in_tx(
            &mut tx,
            &authority,
            "m2",
            "v-m2",
            "indexed text",
            std::slice::from_ref(&scope),
        )
        .expect("write m2 FTS document in commit control");

        tx.commit().expect("commit control transaction");
    }

    {
        let connection = Connection::open(&path).expect("open committed verification connection");

        assert_eq!(count_rows(&connection, "authoritative_canonical_fences"), 1);
        assert_eq!(count_rows(&connection, "fts5_documents"), 1);
        assert_eq!(count_rows(&connection, "memories_fts"), 1);
    }

    drop(store);
    remove_db_files(&path);
}

#[test]
fn uow_fts_write_path_requires_active_write_tx() {
    let _: UpsertFts5InTx = upsert_fts5_entry_in_tx;
    let _: AdvanceWatermarkInTx = advance_fts5_watermark_in_tx;
    let _: RebuildFts5InTx = rebuild_fts5_index_in_tx;
    let _: EraseAndReindexInTx = erase_and_reindex_in_tx;

    let path = temp_db_path("visibility");
    let scope = scope();
    let mut store = SqliteMemoryStorage::open(&path).expect("open file storage");

    store
        .create_memory(memory("m1", &scope), std::slice::from_ref(&scope))
        .expect("seed m1");

    let authority = SqliteDAuthority;
    let mut tx = store.begin_write().expect("begin unit of work");

    upsert_fts5_entry_in_tx(
        &mut tx,
        &authority,
        "m1",
        "v-m1",
        "transactional text",
        std::slice::from_ref(&scope),
    )
    .expect("write FTS document in active transaction");

    {
        let connection = Connection::open(&path).expect("open pre-commit reader");
        assert_eq!(
            count_rows(&connection, "fts5_documents"),
            0,
            "uncommitted FTS writes must not be visible to another connection"
        );
    }

    tx.commit().expect("commit unit of work");

    {
        let connection = Connection::open(&path).expect("open post-commit reader");
        assert_eq!(
            count_rows(&connection, "fts5_documents"),
            1,
            "committed FTS write must be visible to another connection"
        );
    }

    drop(store);
    remove_db_files(&path);
}

#[test]
fn uow_lock_contention_fails_closed_and_does_not_poison_the_handle() {
    let path = temp_db_path("lock");
    let scope = scope();
    let mut store = SqliteMemoryStorage::open(&path).expect("open file storage");

    store
        .create_memory(memory("m1", &scope), std::slice::from_ref(&scope))
        .expect("seed m1");

    let blocker = Connection::open(&path).expect("open blocking connection");
    blocker
        .execute_batch("BEGIN IMMEDIATE;")
        .expect("take the write lock on the second connection");

    // The deleted self-owning UoW retried BEGIN IMMEDIATE and surfaced
    // `LockBusy { attempts, timeout }`. The single-entry UoW has no retry
    // budget: contention must fail closed as a plain transaction error.
    assert_eq!(
        store.begin_write().err(),
        Some(StorageError::TransactionUnavailable)
    );

    blocker.execute_batch("ROLLBACK;").expect("release lock");
    drop(blocker);

    // A refused begin must not poison the storage handle.
    let mut tx = store.begin_write().expect("begin after lock release");
    upsert_fts5_entry_in_tx(
        &mut tx,
        &SqliteDAuthority,
        "m1",
        "v-m1",
        "after lock release",
        std::slice::from_ref(&scope),
    )
    .expect("write FTS document after lock release");
    tx.commit().expect("commit after lock release");

    drop(store);
    remove_db_files(&path);
}

#[test]
fn rt02_stale_when_cursor_advances_without_generation_change() {
    let path = temp_db_path("rt02");
    let scope = scope();
    let mut store = SqliteMemoryStorage::open(&path).expect("open file storage");

    store
        .create_memory(memory("m1", &scope), std::slice::from_ref(&scope))
        .expect("seed m1");

    let initial_watermark = IndexWatermark {
        partition_id: "p".into(),
        generation: 7,
        applied_canonical_cursor: 1,
        applied_lifecycle_cursor: 0,
        schema_version: "2".into(),
    };

    {
        let mut tx = store
            .begin_write()
            .expect("begin initial watermark transaction");
        advance_fts5_watermark_in_tx(&mut tx, &initial_watermark)
            .expect("write initial FTS watermark");
        tx.commit().expect("commit initial watermark");
    }

    {
        let mut tx = store.begin_write().expect("begin D fence transaction");
        SqliteDAuthority
            .advance_fence(&mut tx, &fence_at("m1", 3, 5))
            .expect("advance D fence with cursor 5 and generation 3");
        tx.commit().expect("commit D fence");
    }

    let generation_before: i64 = {
        let connection = Connection::open(&path).expect("open watermark reader");
        connection
            .query_row(
                "SELECT generation FROM fts5_index_watermarks WHERE partition_id = ?1",
                ["p"],
                |row| row.get(0),
            )
            .expect("read watermark generation before cursor catch-up")
    };
    assert_eq!(generation_before, 7);

    assert_eq!(
        store
            .search_fts5(
                &search_request("anything", Fts5ConsistencyMode::Strict),
                std::slice::from_ref(&scope),
            )
            .err(),
        Some(StorageError::StaleVersion),
        "the authoritative cursor advancing from 1 to 5 must make the index stale"
    );

    let generation_after_stale: i64 = {
        let connection = Connection::open(&path).expect("open watermark reader");
        connection
            .query_row(
                "SELECT generation FROM fts5_index_watermarks WHERE partition_id = ?1",
                ["p"],
                |row| row.get(0),
            )
            .expect("read watermark generation after stale search")
    };
    assert_eq!(generation_after_stale, 7);

    let caught_up_watermark = IndexWatermark {
        partition_id: "p".into(),
        generation: 7,
        applied_canonical_cursor: 5,
        applied_lifecycle_cursor: 0,
        schema_version: "2".into(),
    };

    {
        let mut tx = store
            .begin_write()
            .expect("begin watermark catch-up transaction");
        advance_fts5_watermark_in_tx(&mut tx, &caught_up_watermark)
            .expect("advance applied canonical cursor without changing generation");
        tx.commit().expect("commit watermark catch-up");
    }

    let generation_after_catch_up: i64 = {
        let connection = Connection::open(&path).expect("open watermark reader");
        connection
            .query_row(
                "SELECT generation FROM fts5_index_watermarks WHERE partition_id = ?1",
                ["p"],
                |row| row.get(0),
            )
            .expect("read watermark generation after cursor catch-up")
    };
    assert_eq!(generation_after_catch_up, 7);

    let response = store
        .search_fts5(
            &search_request("anything", Fts5ConsistencyMode::Strict),
            std::slice::from_ref(&scope),
        )
        .unwrap_or_else(|error| panic!("caught-up strict search must succeed: {error:?}"));

    assert_eq!(response.completeness, Fts5SearchCompleteness::Complete);

    drop(store);
    remove_db_files(&path);
}
