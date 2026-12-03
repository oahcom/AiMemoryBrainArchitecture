//! `#2185`: commit-boundary authority verification and whole-unit rollback.

use crate::uow::{ActiveWriteTx, UowCommitError};
use crate::SqliteMemoryStorage;
use rusqlite::{params, Connection};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

fn temp_db(label: &str) -> PathBuf {
    static NEXT_ID: AtomicU64 = AtomicU64::new(0);
    std::env::temp_dir().join(format!(
        "commit-boundary-{label}-{}-{}.sqlite",
        std::process::id(),
        NEXT_ID.fetch_add(1, Ordering::Relaxed)
    ))
}

fn storage(label: &str) -> (PathBuf, SqliteMemoryStorage) {
    let path = temp_db(label);
    let store = SqliteMemoryStorage::open(&path).expect("open file-backed storage");
    (path, store)
}

fn authority_schema(tx: &ActiveWriteTx<'_>) {
    SqliteMemoryStorage::init_authoritative_fence_schema(tx.connection())
        .expect("initialize authority schema");
}

fn insert_memory(tx: &ActiveWriteTx<'_>, id: &str) {
    tx.connection()
        .execute(
            "INSERT INTO memories (memory_id, scope_json, current_version_id, memory_json)
             VALUES (?1, '[]', NULL, '{}')",
            params![id],
        )
        .expect("insert memory");
}

fn insert_version(tx: &ActiveWriteTx<'_>, id: &str, version: u64) {
    tx.connection()
        .execute(
            "INSERT INTO versions (
                version_id, memory_id, version_number, parent_version_id,
                scope_json, version_json, commit_sequence
             ) VALUES (?1, ?2, ?3, NULL, '[]', '{}', ?3)",
            params![format!("{id}-v{version}"), id, version as i64],
        )
        .expect("insert version");
}

fn scalar(path: &Path, sql: &str, id: &str) -> i64 {
    Connection::open(path)
        .expect("open verification connection")
        .query_row(sql, params![id], |row| row.get(0))
        .expect("read verification value")
}

#[test]
fn permission_epoch_advance_inside_the_transaction_refuses_commit() {
    let (path, mut store) = storage("epoch");
    let mut tx = store.begin_write().expect("begin unit of work");
    authority_schema(&tx);
    tx.expect_permission_epoch(0);
    insert_memory(&tx, "m-epoch");

    tx.connection()
        .execute(
            "UPDATE canonical_authority_watermarks
             SET max_i_permission_epoch=2 WHERE singleton=1",
            [],
        )
        .expect("advance permission epoch");

    let result = tx.commit();
    assert!(
        matches!(
            result,
            Err(UowCommitError::PermissionEpochMismatch {
                expected: 0,
                actual: 2
            })
        ),
        "expected PermissionEpochMismatch {{ expected: 0, actual: 2 }}, got {result:?}"
    );
    assert_eq!(
        scalar(
            &path,
            "SELECT COUNT(*) FROM memories WHERE memory_id=?1",
            "m-epoch"
        ),
        0
    );
}

#[test]
fn forget_fence_advance_inside_the_transaction_refuses_commit() {
    let (path, mut store) = storage("fence");
    let mut tx = store.begin_write().expect("begin unit of work");
    authority_schema(&tx);
    tx.expect_forget_fence_generation(0);
    insert_memory(&tx, "m-fence");

    tx.connection()
        .execute(
            "UPDATE canonical_authority_watermarks
             SET max_d_fence_generation=7 WHERE singleton=1",
            [],
        )
        .expect("advance forget fence");

    let result = tx.commit();
    assert!(
        matches!(
            result,
            Err(UowCommitError::ForgetFenceMismatch {
                expected: 0,
                actual: 7
            })
        ),
        "expected ForgetFenceMismatch {{ expected: 0, actual: 7 }}, got {result:?}"
    );
    assert_eq!(
        scalar(
            &path,
            "SELECT COUNT(*) FROM memories WHERE memory_id=?1",
            "m-fence"
        ),
        0
    );
}

#[test]
fn revision_mismatch_inside_the_transaction_refuses_commit() {
    let (path, mut store) = storage("revision");

    {
        let seed = store.begin_write().expect("begin seed transaction");
        authority_schema(&seed);
        insert_memory(&seed, "m-rev");
        insert_version(&seed, "m-rev", 1);
        seed.commit().expect("commit seeded revision");
    }

    let mut tx = store.begin_write().expect("begin unit of work");
    tx.expect_revision("m-rev", 1);
    insert_version(&tx, "m-rev", 2);

    let result = tx.commit();
    assert!(
        matches!(
            result,
            Err(UowCommitError::RevisionMismatch {
                ref memory_id,
                expected: 1,
                actual: 2
            }) if memory_id == "m-rev"
        ),
        "expected RevisionMismatch {{ memory_id: m-rev, expected: 1, actual: 2 }}, got {result:?}"
    );
    assert_eq!(
        scalar(
            &path,
            "SELECT COALESCE(MAX(version_number),0) FROM versions WHERE memory_id=?1",
            "m-rev"
        ),
        1
    );
}

#[test]
fn matching_authority_expectations_allow_commit_and_preserve_data() {
    let (path, mut store) = storage("matching");
    let mut tx = store.begin_write().expect("begin unit of work");
    authority_schema(&tx);
    tx.expect_permission_epoch(0);
    tx.expect_forget_fence_generation(0);
    insert_memory(&tx, "m-matching");
    insert_version(&tx, "m-matching", 1);
    tx.expect_revision("m-matching", 1);

    tx.commit().expect("matching expectations permit commit");

    assert_eq!(
        scalar(
            &path,
            "SELECT COUNT(*) FROM memories WHERE memory_id=?1",
            "m-matching"
        ),
        1
    );
    assert_eq!(
        scalar(
            &path,
            "SELECT COALESCE(MAX(version_number),0) FROM versions WHERE memory_id=?1",
            "m-matching"
        ),
        1
    );

    let connection = Connection::open(&path).expect("open verification connection");
    let watermarks: (i64, i64) = connection
        .query_row(
            "SELECT max_i_permission_epoch, max_d_fence_generation
             FROM canonical_authority_watermarks WHERE singleton=1",
            [],
            |row| Ok((row.get(0)?, row.get(1)?)),
        )
        .expect("read committed watermarks");
    assert_eq!(watermarks, (0, 0));
}
