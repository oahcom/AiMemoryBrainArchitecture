use std::sync::Arc;
use std::time::Duration;

use memory_storage_sqlite::{SqliteUnitOfWork, UowConfig};
use rusqlite::{params, OptionalExtension};

fn test_config() -> UowConfig {
    UowConfig {
        busy_timeout: Duration::ZERO,
    }
}

fn new_uow() -> Arc<SqliteUnitOfWork> {
    Arc::new(SqliteUnitOfWork::in_memory(test_config()).unwrap())
}

fn create_table(uow: &SqliteUnitOfWork) {
    uow.with_immediate_transaction::<_, rusqlite::Error>(|tx| {
        tx.execute(
            "CREATE TABLE uow_test (
                id INTEGER PRIMARY KEY,
                value TEXT NOT NULL
            )",
            [],
        )?;
        Ok(())
    })
    .unwrap();
}

fn read_value(uow: &SqliteUnitOfWork, id: i64) -> Option<String> {
    uow.with_immediate_transaction::<_, rusqlite::Error>(|tx| {
        tx.query_row(
            "SELECT value FROM uow_test WHERE id = ?1",
            params![id],
            |row| row.get::<_, String>(0),
        )
        .optional()
    })
    .unwrap()
}

#[test]
fn commits_successful_transaction() {
    let uow = new_uow();
    create_table(&uow);

    uow.with_immediate_transaction::<_, rusqlite::Error>(|tx| {
        tx.execute(
            "INSERT INTO uow_test (id, value) VALUES (?1, ?2)",
            params![1_i64, "committed"],
        )?;
        Ok(())
    })
    .unwrap();

    assert_eq!(read_value(&uow, 1).as_deref(), Some("committed"));
}

#[test]
fn rolls_back_when_callback_returns_error() {
    let uow = new_uow();
    create_table(&uow);

    let result = uow.with_immediate_transaction::<(), rusqlite::Error>(|tx| {
        tx.execute(
            "INSERT INTO uow_test (id, value) VALUES (?1, ?2)",
            params![2_i64, "must roll back"],
        )?;

        Err(rusqlite::Error::InvalidQuery)
    });

    assert!(matches!(result, Err(rusqlite::Error::InvalidQuery)));
    assert_eq!(read_value(&uow, 2), None);
}

#[test]
fn multiple_writes_in_one_transaction_commit_together() {
    let uow = new_uow();
    create_table(&uow);

    uow.with_immediate_transaction::<_, rusqlite::Error>(|tx| {
        tx.execute(
            "INSERT INTO uow_test (id, value) VALUES (?1, ?2)",
            params![10_i64, "participant-a"],
        )?;

        tx.execute(
            "INSERT INTO uow_test (id, value) VALUES (?1, ?2)",
            params![11_i64, "participant-b"],
        )?;

        Ok(())
    })
    .unwrap();

    assert_eq!(read_value(&uow, 10).as_deref(), Some("participant-a"));
    assert_eq!(read_value(&uow, 11).as_deref(), Some("participant-b"));
}

#[test]
fn all_writes_in_one_transaction_roll_back_together() {
    let uow = new_uow();
    create_table(&uow);

    let result = uow.with_immediate_transaction::<(), rusqlite::Error>(|tx| {
        tx.execute(
            "INSERT INTO uow_test (id, value) VALUES (?1, ?2)",
            params![20_i64, "memory-side"],
        )?;

        tx.execute(
            "INSERT INTO uow_test (id, value) VALUES (?1, ?2)",
            params![21_i64, "event-side"],
        )?;

        Err(rusqlite::Error::InvalidQuery)
    });

    assert!(matches!(result, Err(rusqlite::Error::InvalidQuery)));
    assert_eq!(read_value(&uow, 20), None);
    assert_eq!(read_value(&uow, 21), None);
}

#[test]
fn cloned_arc_references_the_same_uow_instance() {
    let first = new_uow();
    let second = Arc::clone(&first);

    assert!(Arc::ptr_eq(&first, &second));
}

#[test]
fn nested_transaction_on_same_thread_is_rejected() {
    let uow = new_uow();
    create_table(&uow);

    let result = uow.with_immediate_transaction::<(), rusqlite::Error>(|_outer| {
        let nested = uow.with_immediate_transaction::<(), rusqlite::Error>(|_inner| Ok(()));

        assert!(matches!(
            nested,
            Err(rusqlite::Error::SqliteFailure(ref error, _))
                if error.code == rusqlite::ErrorCode::ApiMisuse
        ));

        Ok(())
    });

    assert!(result.is_ok());
}

#[derive(Debug, PartialEq)]
enum TestError {
    Sqlite(rusqlite::Error),
    Sentinel,
}

impl From<rusqlite::Error> for TestError {
    fn from(value: rusqlite::Error) -> Self {
        Self::Sqlite(value)
    }
}

#[test]
fn callback_error_is_propagated_without_rewriting() {
    let uow = new_uow();
    create_table(&uow);

    let result = uow.with_immediate_transaction::<(), TestError>(|tx| {
        tx.execute(
            "INSERT INTO uow_test (id, value) VALUES (?1, ?2)",
            params![30_i64, "will roll back"],
        )?;

        Err(TestError::Sentinel)
    });

    assert_eq!(result, Err(TestError::Sentinel));
    assert_eq!(read_value(&uow, 30), None);
}

#[test]
fn sql_error_is_propagated_through_callers_error_type() {
    let uow = new_uow();
    create_table(&uow);

    let result = uow.with_immediate_transaction::<(), TestError>(|tx| {
        tx.execute(
            "INSERT INTO uow_test (id, value) VALUES (?1, ?2)",
            params![40_i64, "first"],
        )?;

        tx.execute(
            "INSERT INTO uow_test (id, value) VALUES (?1, ?2)",
            params![40_i64, "duplicate"],
        )?;

        Ok(())
    });

    assert!(matches!(result, Err(TestError::Sqlite(_))));
    assert_eq!(read_value(&uow, 40), None);
}
