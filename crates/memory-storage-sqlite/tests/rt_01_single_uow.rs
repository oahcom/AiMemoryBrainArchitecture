//! `RT-01` evidence: one write unit of work (`BEGIN IMMEDIATE`) per storage
//! handle, a second writer fails closed with `WriteLockBusy`, and dropping an
//! uncommitted `ActiveWriteTx` rolls the whole batch back atomically.
//!
//! The "no nested transaction entry point" boundary is not reachable from an
//! integration test because `ActiveWriteTx::connection` is crate-private; that
//! boundary is proven by the `compile_fail` doctest on `ActiveWriteTx` in
//! `src/uow.rs`, not here.

use memory_storage::StorageError;
use memory_storage_sqlite::SqliteMemoryStorage;
use rusqlite::params;
use std::path::PathBuf;
use std::time::{SystemTime, UNIX_EPOCH};

fn database_path(label: &str) -> PathBuf {
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .expect("system clock")
        .as_nanos();

    std::env::temp_dir().join(format!(
        "aimb-{label}-{}-{nanos}.sqlite",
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

fn insert_memory(tx: &memory_storage_sqlite::uow::ActiveWriteTx<'_>, id: &str) {
    // `ActiveWriteTx` exposes `execute`/`query_row` publicly while keeping the
    // raw connection crate-private, so the UoW is the only write entry point.
    tx.execute(
        "INSERT INTO memories (
            memory_id, scope_json, current_version_id, memory_json
         ) VALUES (?1, '[]', NULL, '{}')",
        params![id],
    )
    .expect("insert memory inside active UoW");
}

#[test]
fn rt01_second_writer_fails_closed() {
    let path = database_path("rt01-second-writer");

    let mut a = SqliteMemoryStorage::open(&path).expect("open A");
    let mut b = SqliteMemoryStorage::open(&path).expect("open B");

    let tx_a = a.begin_write().expect("A acquires write transaction");

    let result_b = b.begin_write();

    assert!(
        matches!(result_b, Err(StorageError::WriteLockBusy { .. })),
        "B must fail with WriteLockBusy"
    );

    // Release the borrow of `b` held by the failed acquisition result.
    drop(result_b);

    // B's failed acquisition must not damage A's active transaction.
    insert_memory(&tx_a, "rt01-writer-a");

    tx_a.commit().expect("A must still commit successfully");

    drop(a);
    drop(b);
    cleanup(&path);
}

#[test]
fn rt01_mid_transaction_failure_rolls_back_whole_batch() {
    let path = database_path("rt01-rollback");

    {
        let mut storage = SqliteMemoryStorage::open(&path).expect("open initial storage");

        {
            let tx = storage.begin_write().expect("begin UoW");

            insert_memory(&tx, "rt01-rollback-1");
            insert_memory(&tx, "rt01-rollback-2");
            insert_memory(&tx, "rt01-rollback-3");

            let memories_inside: i64 = tx
                .query_row("SELECT COUNT(*) FROM memories", [], |row| row.get(0))
                .expect("count inside transaction");

            assert_eq!(memories_inside, 3);

            // Deterministic primary-key violation. The first three writes have
            // succeeded, but the UoW must not commit any of them.
            let failure = tx.execute(
                "INSERT INTO memories (
                    memory_id, scope_json, current_version_id, memory_json
                 ) VALUES ('rt01-rollback-1', '[]', NULL, '{}')",
                [],
            );

            assert!(failure.is_err(), "duplicate primary key must fail");

            // No commit: dropping ActiveWriteTx rolls back the entire batch.
            drop(tx);
        }
    }

    // Inspect through an independent connection after reopening.
    {
        let inspection = rusqlite::Connection::open(&path).expect("reopen database");

        for table in ["memories", "versions", "commit_log"] {
            let count: i64 = inspection
                .query_row(&format!("SELECT COUNT(*) FROM {table}"), [], |row| {
                    row.get(0)
                })
                .expect("count table rows");

            assert_eq!(count, 0, "{table} must contain zero rows after rollback");
        }
    }

    cleanup(&path);
}
