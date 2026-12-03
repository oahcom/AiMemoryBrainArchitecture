use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

use memory_domain::OpaqueId;
use memory_storage::StorageError;
use memory_storage_sqlite::authority::{DAuthorityPort, SqliteDAuthority};
use memory_storage_sqlite::{
    AuthoritativeCanonicalFence, CanonicalFenceTargetKind, SqliteMemoryStorage,
};
use rusqlite::Connection;

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("valid id")
}

fn fence(
    target_id: &str,
    generation: u64,
    cursor: u64,
    permission_epoch: u64,
) -> AuthoritativeCanonicalFence {
    AuthoritativeCanonicalFence {
        target_kind: CanonicalFenceTargetKind::Memory,
        target_id: id(target_id),
        memory_id: id(target_id),
        d_fence_generation: generation,
        d_commit_cursor: cursor,
        i_permission_epoch: permission_epoch,
        reason_digest: format!("reason-{target_id}"),
    }
}

fn temp_db_path(label: &str) -> PathBuf {
    static NEXT_ID: AtomicU64 = AtomicU64::new(0);

    let unique_id = NEXT_ID.fetch_add(1, Ordering::Relaxed);
    let path = std::env::temp_dir().join(format!(
        "uow-commit-boundary-{label}-{}-{unique_id}.sqlite",
        std::process::id(),
    ));

    remove_db_files(&path);
    path
}

fn remove_db_files(path: &Path) {
    let _ = std::fs::remove_file(path);

    let mut wal_path = path.as_os_str().to_os_string();
    wal_path.push("-wal");
    let _ = std::fs::remove_file(PathBuf::from(wal_path));

    let mut shm_path = path.as_os_str().to_os_string();
    shm_path.push("-shm");
    let _ = std::fs::remove_file(PathBuf::from(shm_path));
}

fn count_rows(connection: &Connection, table: &str) -> i64 {
    let sql = format!("SELECT COUNT(*) FROM {table}");
    connection
        .query_row(&sql, [], |row| row.get(0))
        .expect("count rows")
}

/// The integration test cannot access ActiveWriteTx::connection(), which is
/// crate-private. Advance the existing D cursor authority through its port
/// inside a setup write transaction before testing the fence commit boundary.
fn advance_cursor_to_one(path: &Path) {
    let connection = Connection::open(path).expect("open cursor setup connection");

    connection
        .execute_batch("BEGIN IMMEDIATE;")
        .expect("begin cursor setup transaction");

    let cursor = SqliteDAuthority
        .advance_commit_cursor(&connection)
        .expect("advance D cursor through DAuthorityPort");

    assert_eq!(cursor, 1);

    connection
        .execute_batch("COMMIT;")
        .expect("commit cursor setup transaction");
}

#[test]
fn consistent_authority_evidence_commits_and_is_visible_to_an_independent_connection() {
    let path = temp_db_path("consistent");
    let mut store = SqliteMemoryStorage::open(&path).expect("open file storage");

    advance_cursor_to_one(&path);

    {
        let mut tx = store.begin_write().expect("begin write transaction");

        SqliteDAuthority
            .advance_fence(&mut tx, &fence("consistent-target", 1, 1, 1))
            .expect("write authoritative fence");

        tx.commit().expect("consistent evidence must commit");
    }

    {
        let reader = Connection::open(&path).expect("open independent reader");

        assert_eq!(count_rows(&reader, "authoritative_canonical_fences"), 1);

        let (generation, cursor, epoch): (i64, i64, i64) = reader
            .query_row(
                "SELECT d_fence_generation, d_commit_cursor, i_permission_epoch
                 FROM authoritative_canonical_fences
                 WHERE target_kind = 'Memory' AND target_id = 'consistent-target'",
                [],
                |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)),
            )
            .expect("read committed fence");

        assert_eq!((generation, cursor, epoch), (1, 1, 1));

        let watermarks: (i64, i64) = reader
            .query_row(
                "SELECT max_d_fence_generation, max_i_permission_epoch
                 FROM canonical_authority_watermarks
                 WHERE singleton = 1",
                [],
                |row| Ok((row.get(0)?, row.get(1)?)),
            )
            .expect("read committed authority watermarks");

        assert_eq!(watermarks, (1, 1));

        let canonical_cursor: i64 = reader
            .query_row(
                "SELECT max_d_commit_cursor
                 FROM canonical_commit_authority
                 WHERE singleton = 1",
                [],
                |row| row.get(0),
            )
            .expect("read canonical commit cursor");

        assert_eq!(canonical_cursor, 1);
    }

    drop(store);
    remove_db_files(&path);
}

#[test]
fn inconsistent_authority_evidence_rolls_back_and_same_connection_remains_usable() {
    let path = temp_db_path("inconsistent");
    let mut store = SqliteMemoryStorage::open(&path).expect("open file storage");

    advance_cursor_to_one(&path);

    // Corrupt the aggregate watermark from inside the tested UoW. The trigger
    // fires when advance_fence writes its legitimate watermark update, so the
    // mismatch is created atomically with the fence write.
    {
        let setup = Connection::open(&path).expect("open trigger setup connection");

        setup
            .execute_batch(
                "CREATE TRIGGER corrupt_authority_watermark
                 AFTER UPDATE OF max_d_fence_generation
                 ON canonical_authority_watermarks
                 WHEN NEW.max_d_fence_generation > 0
                 BEGIN
                     UPDATE canonical_authority_watermarks
                     SET max_d_fence_generation = 0,
                         max_i_permission_epoch = 0
                     WHERE singleton = 1;
                 END;",
            )
            .expect("install in-transaction watermark corruption trigger");
    }

    {
        let mut tx = store
            .begin_write()
            .expect("begin transaction against consistent initial authority");

        SqliteDAuthority
            .advance_fence(&mut tx, &fence("rolled-back-target", 1, 1, 1))
            .expect("write fence; trigger makes its aggregate watermark inconsistent");

        assert_eq!(
            tx.commit(),
            Err(StorageError::CommitEvidenceMismatch),
            "commit must reject fence facts that disagree with authority watermarks"
        );
    }

    // Both the fence insertion and the trigger's watermark mutation must have
    // been rolled back by ActiveWriteTx::commit().
    {
        let reader = Connection::open(&path).expect("open independent rollback reader");

        assert_eq!(
            count_rows(&reader, "authoritative_canonical_fences"),
            0,
            "the transaction's fence must not be committed"
        );

        let watermarks: (i64, i64) = reader
            .query_row(
                "SELECT max_d_fence_generation, max_i_permission_epoch
                 FROM canonical_authority_watermarks
                 WHERE singleton = 1",
                [],
                |row| Ok((row.get(0)?, row.get(1)?)),
            )
            .expect("read watermarks after rollback");

        assert_eq!(
            watermarks,
            (0, 0),
            "the trigger's watermark mutation must also have rolled back"
        );

        let canonical_cursor: i64 = reader
            .query_row(
                "SELECT max_d_commit_cursor
                 FROM canonical_commit_authority
                 WHERE singleton = 1",
                [],
                |row| row.get(0),
            )
            .expect("read canonical cursor after rollback");

        assert_eq!(
            canonical_cursor, 1,
            "the previously committed D cursor must remain unchanged"
        );
    }

    // Remove the test trigger. The same SqliteMemoryStorage connection must
    // remain usable after the failed commit and its explicit rollback.
    {
        let repair = Connection::open(&path).expect("open trigger cleanup connection");

        repair
            .execute_batch("DROP TRIGGER corrupt_authority_watermark;")
            .expect("remove corruption trigger");
    }

    {
        let mut tx = store
            .begin_write()
            .expect("same storage connection must begin after failed commit");

        SqliteDAuthority
            .advance_fence(&mut tx, &fence("subsequent-target", 1, 1, 1))
            .expect("write using the same storage connection after rollback");

        tx.commit()
            .expect("subsequent consistent transaction must commit");
    }

    {
        let reader = Connection::open(&path).expect("open final independent reader");

        assert_eq!(
            count_rows(&reader, "authoritative_canonical_fences"),
            1,
            "only the subsequent committed fence must remain"
        );

        let subsequent_exists: i64 = reader
            .query_row(
                "SELECT COUNT(*)
                 FROM authoritative_canonical_fences
                 WHERE target_kind = 'Memory'
                   AND target_id = 'subsequent-target'",
                [],
                |row| row.get(0),
            )
            .expect("check subsequent committed fence");

        assert_eq!(subsequent_exists, 1);

        let watermarks: (i64, i64) = reader
            .query_row(
                "SELECT max_d_fence_generation, max_i_permission_epoch
                 FROM canonical_authority_watermarks
                 WHERE singleton = 1",
                [],
                |row| Ok((row.get(0)?, row.get(1)?)),
            )
            .expect("read final authority watermarks");

        assert_eq!(watermarks, (1, 1));
    }

    drop(store);
    remove_db_files(&path);
}
