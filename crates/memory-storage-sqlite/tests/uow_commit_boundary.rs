use memory_storage::StorageError;
use memory_storage_sqlite::SqliteMemoryStorage;
use rusqlite::Connection;
use std::path::PathBuf;
use std::sync::atomic::{AtomicU64, Ordering};

static NEXT_DB_ID: AtomicU64 = AtomicU64::new(1);

fn db_path(label: &str) -> PathBuf {
    std::env::temp_dir().join(format!(
        "uow_commit_boundary_{label}_{}_{}.sqlite3",
        std::process::id(),
        NEXT_DB_ID.fetch_add(1, Ordering::Relaxed),
    ))
}

fn remove_db(path: &PathBuf) {
    let _ = std::fs::remove_file(path);
    let _ = std::fs::remove_file(format!("{}-wal", path.display()));
    let _ = std::fs::remove_file(format!("{}-shm", path.display()));
}

fn read_watermarks(path: &PathBuf) -> (i64, i64) {
    let connection = Connection::open(path).expect("open independent reader");

    connection
        .query_row(
            "SELECT max_d_fence_generation, max_i_permission_epoch
             FROM canonical_authority_watermarks
             WHERE singleton = 1",
            [],
            |row| Ok((row.get(0)?, row.get(1)?)),
        )
        .expect("read committed watermarks")
}

#[test]
fn consistent_watermark_advance_commits_and_is_visible_to_independent_reader() {
    let path = db_path("consistent");
    let mut store = SqliteMemoryStorage::open(&path).expect("open storage");

    let tx = store.begin_write().expect("begin write");
    tx.execute(
        "UPDATE canonical_authority_watermarks
         SET max_d_fence_generation = 1,
             max_i_permission_epoch = 1
         WHERE singleton = 1",
        [],
    )
    .expect("advance watermarks");

    tx.commit().expect("commit monotonic watermark advance");

    assert_eq!(read_watermarks(&path), (1, 1));

    drop(store);
    remove_db(&path);
}

#[test]
fn watermark_regression_rolls_back_and_same_store_can_commit_again() {
    let path = db_path("regression");
    let mut store = SqliteMemoryStorage::open(&path).expect("open storage");

    {
        let connection = Connection::open(&path).expect("open setup connection");
        connection
            .execute(
                "UPDATE canonical_authority_watermarks
                 SET max_d_fence_generation = 1,
                     max_i_permission_epoch = 1
                 WHERE singleton = 1",
                [],
            )
            .expect("seed begin watermark snapshot");
    }

    assert_eq!(read_watermarks(&path), (1, 1));

    let tx = store.begin_write().expect("begin inconsistent write");
    tx.execute(
        "UPDATE canonical_authority_watermarks
         SET max_d_fence_generation = 0,
             max_i_permission_epoch = 0
         WHERE singleton = 1",
        [],
    )
    .expect("regress watermarks inside transaction");

    let error = tx.commit().expect_err("watermark regression must fail");
    assert!(
        matches!(error, StorageError::CommitEvidenceMismatch),
        "expected CommitEvidenceMismatch, got {error:?}"
    );

    // The failed transaction must have rolled back to the begin snapshot.
    assert_eq!(read_watermarks(&path), (1, 1));

    // The same storage handle must remain usable after the failed commit.
    let tx = store
        .begin_write()
        .expect("begin another write on the same store");
    tx.execute(
        "UPDATE canonical_authority_watermarks
         SET max_d_fence_generation = 2,
             max_i_permission_epoch = 2
         WHERE singleton = 1",
        [],
    )
    .expect("advance watermarks after rollback");
    tx.commit().expect("subsequent commit succeeds");

    assert_eq!(read_watermarks(&path), (2, 2));

    drop(store);
    remove_db(&path);
}
