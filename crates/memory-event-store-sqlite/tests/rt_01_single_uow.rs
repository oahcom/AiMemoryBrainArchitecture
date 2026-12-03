use memory_storage_sqlite::SqliteMemoryStorage;

#[test]
fn active_write_tx_rejects_nested_transaction_control() {
    let mut storage = SqliteMemoryStorage::in_memory().expect("create in-memory storage");

    let tx = storage.begin_write().expect("begin outer UoW");

    for sql in [
        "BEGIN",
        "begin immediate",
        "COMMIT",
        "END",
        "ROLLBACK",
        "SAVEPOINT nested",
        "RELEASE nested",
        "-- comment\nBEGIN IMMEDIATE",
        "/* comment */ COMMIT",
        "SELECT 1; BEGIN",
    ] {
        assert!(
            tx.execute(sql, []).is_err(),
            "execute accepted transaction-control SQL: {sql:?}"
        );

        assert!(
            tx.query_row(sql, [], |_| Ok(())).is_err(),
            "query_row accepted transaction-control SQL: {sql:?}"
        );

        assert!(
            tx.query_collect(sql, [], |_| Ok(())).is_err(),
            "query_collect accepted transaction-control SQL: {sql:?}"
        );
    }

    // The outer transaction remains usable after every rejected attempt.
    tx.execute(
        "CREATE TABLE IF NOT EXISTS rt01_nested_tx_probe (id INTEGER PRIMARY KEY)",
        [],
    )
    .expect("outer transaction remains active");

    tx.commit().expect("commit outer transaction");
}
