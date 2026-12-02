//! OD-01-C skeleton: one connection, one transaction, no silent nesting.

use memory_storage_sqlite::{SqliteUnitOfWork, UnitOfWorkError};
use std::fs;
use std::path::PathBuf;
use std::sync::atomic::{AtomicU64, Ordering};

static NEXT_ID: AtomicU64 = AtomicU64::new(0);

struct TestDirectory(PathBuf);

impl TestDirectory {
    fn new() -> Self {
        let id = NEXT_ID.fetch_add(1, Ordering::Relaxed);
        let path =
            std::env::temp_dir().join(format!("brain-unit-of-work-{}-{id}", std::process::id()));
        fs::create_dir_all(&path).expect("create test directory");
        Self(path)
    }

    fn database(&self) -> PathBuf {
        self.0.join("brain.sqlite")
    }
}

impl Drop for TestDirectory {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

fn count(unit: &SqliteUnitOfWork<'_>, table: &str) -> i64 {
    unit.connection()
        .query_row(&format!("SELECT count(*) FROM {table}"), [], |row| {
            row.get(0)
        })
        .expect("count rows")
}

/// A second `begin_immediate` on the same unit of work must fail closed. SQLite
/// would let it through as a nested/savepoint transaction, which is exactly the
/// silent nesting OD-01-C reports.
#[test]
fn a_second_begin_immediate_is_refused_instead_of_nested() {
    let directory = TestDirectory::new();
    let mut unit = SqliteUnitOfWork::open(directory.database()).expect("open unit of work");

    unit.begin_immediate().expect("first begin must succeed");

    match unit.begin_immediate() {
        Err(UnitOfWorkError::TransactionAlreadyActive) => {}
        other => panic!("expected a refused nested begin, got {other:?}"),
    }

    // The outer transaction is untouched by the refusal and still commits.
    unit.connection()
        .execute_batch("CREATE TABLE t (v INTEGER)")
        .expect("create table");
    unit.commit().expect("outer transaction still commits");
}

#[test]
fn a_borrowed_connection_refuses_nesting_too() {
    let connection = rusqlite::Connection::open_in_memory().expect("open in memory");
    let mut unit = SqliteUnitOfWork::borrow(&connection);

    unit.begin_immediate().expect("first begin must succeed");

    match unit.begin_immediate() {
        Err(UnitOfWorkError::TransactionAlreadyActive) => {}
        other => panic!("expected a refused nested begin, got {other:?}"),
    }
}

/// Dropping an uncommitted unit of work rolls its work back, including a row
/// inserted after a committed schema, so the connection is reusable and the
/// write is gone.
#[test]
fn dropping_an_uncommitted_unit_of_work_rolls_back() {
    let directory = TestDirectory::new();
    let path = directory.database();

    {
        let mut unit = SqliteUnitOfWork::open(&path).expect("open unit of work");
        // Committed outside the transaction so the table survives the rollback.
        unit.connection()
            .execute_batch("CREATE TABLE t (v INTEGER)")
            .expect("create table");
        unit.begin_immediate().expect("begin");
        unit.connection()
            .execute("INSERT INTO t (v) VALUES (1)", [])
            .expect("insert");
        // No commit: `Drop` must roll this back.
    }

    let reopened = SqliteUnitOfWork::open(&path).expect("reopen unit of work");
    assert_eq!(
        count(&reopened, "t"),
        0,
        "an uncommitted insert must not survive Drop"
    );
}

#[test]
fn a_committed_unit_of_work_survives_its_own_drop() {
    let directory = TestDirectory::new();
    let path = directory.database();

    {
        let mut unit = SqliteUnitOfWork::open(&path).expect("open unit of work");
        unit.connection()
            .execute_batch("CREATE TABLE t (v INTEGER)")
            .expect("create table");
        unit.begin_immediate().expect("begin");
        unit.connection()
            .execute("INSERT INTO t (v) VALUES (1)", [])
            .expect("insert");
        unit.commit().expect("commit");
    }

    let reopened = SqliteUnitOfWork::open(&path).expect("reopen unit of work");
    assert_eq!(count(&reopened, "t"), 1, "committed work must persist");
}

#[test]
fn commit_and_rollback_without_a_transaction_are_reported_not_panics() {
    let directory = TestDirectory::new();
    let mut unit = SqliteUnitOfWork::open(directory.database()).expect("open unit of work");

    assert!(matches!(
        unit.commit(),
        Err(UnitOfWorkError::NoActiveTransaction)
    ));
    assert!(matches!(
        unit.rollback(),
        Err(UnitOfWorkError::NoActiveTransaction)
    ));

    // Dropping without ever beginning must not panic either.
    drop(unit);
}
