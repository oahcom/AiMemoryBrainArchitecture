use memory_storage::StorageError;
use rusqlite::Connection;

fn map_sql_error(_: rusqlite::Error) -> StorageError {
    StorageError::TransactionUnavailable
}

/// Counts source rows and verifies membership in the FTS5 index.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct IndexConsistency {
    /// Number of rows in the versions source table.
    pub source_rows: i64,
    /// Number of documents in the FTS5 docsize shadow table.
    pub indexed_rows: i64,
    /// Number of rows visible through the external-content table.
    pub content_visible_rows: i64,
    /// Number of source rows missing from the FTS5 index.
    pub missing_in_index: i64,
    /// Number of indexed rows absent from the source table.
    pub orphan_in_index: i64,
}

/// Creates the external-content FTS5 table and its synchronization triggers.
pub fn ensure_schema(conn: &Connection) -> Result<(), StorageError> {
    conn.execute_batch(
        "CREATE VIRTUAL TABLE IF NOT EXISTS versions_fts
         USING fts5(
             version_json,
             content='versions',
             content_rowid='rowid',
             tokenize='unicode61'
         );

         CREATE TRIGGER IF NOT EXISTS versions_fts_ai
         AFTER INSERT ON versions BEGIN
             INSERT INTO versions_fts(rowid, version_json)
             VALUES (new.rowid, new.version_json);
         END;

         CREATE TRIGGER IF NOT EXISTS versions_fts_ad
         AFTER DELETE ON versions BEGIN
             INSERT INTO versions_fts(versions_fts, rowid, version_json)
             VALUES('delete', old.rowid, old.version_json);
         END;

         CREATE TRIGGER IF NOT EXISTS versions_fts_au
         AFTER UPDATE ON versions BEGIN
             INSERT INTO versions_fts(versions_fts, rowid, version_json)
             VALUES('delete', old.rowid, old.version_json);
             INSERT INTO versions_fts(rowid, version_json)
             VALUES (new.rowid, new.version_json);
         END;",
    )
    .map_err(map_sql_error)
}

/// Rebuilds the FTS5 index from its external content table.
pub fn rebuild(conn: &Connection) -> Result<(), StorageError> {
    conn.execute(
        "INSERT INTO versions_fts(versions_fts) VALUES('rebuild')",
        [],
    )
    .map_err(map_sql_error)?;
    Ok(())
}

/// Verifies actual FTS5 document membership against source rowids.
pub fn verify_consistency(conn: &Connection) -> Result<IndexConsistency, StorageError> {
    let source_rows = conn
        .query_row("SELECT count(*) FROM versions", [], |row| row.get(0))
        .map_err(map_sql_error)?;

    let indexed_rows = conn
        .query_row("SELECT count(*) FROM versions_fts_docsize", [], |row| {
            row.get(0)
        })
        .map_err(map_sql_error)?;

    // This reads the content table, is always equal to source_rows, and does not participate in the differences.
    let content_visible_rows = conn
        .query_row("SELECT count(*) FROM versions_fts", [], |row| row.get(0))
        .map_err(map_sql_error)?;

    let missing_in_index = conn
        .query_row(
            "SELECT count(*)
             FROM versions v
             WHERE NOT EXISTS (
                 SELECT 1
                 FROM versions_fts_docsize d
                 WHERE d.id = v.rowid
             )",
            [],
            |row| row.get(0),
        )
        .map_err(map_sql_error)?;

    let orphan_in_index = conn
        .query_row(
            "SELECT count(*)
             FROM versions_fts_docsize d
             WHERE NOT EXISTS (
                 SELECT 1
                 FROM versions v
                 WHERE v.rowid = d.id
             )",
            [],
            |row| row.get(0),
        )
        .map_err(map_sql_error)?;

    Ok(IndexConsistency {
        source_rows,
        indexed_rows,
        content_visible_rows,
        missing_in_index,
        orphan_in_index,
    })
}

#[cfg(test)]
mod tests {
    use super::{ensure_schema, rebuild, verify_consistency};
    use rusqlite::Connection;

    fn setup() -> Connection {
        let conn = Connection::open_in_memory().unwrap();

        conn.execute_batch(
            "CREATE TABLE memories (
                 memory_id TEXT PRIMARY KEY
             );

             CREATE TABLE versions (
                 version_id TEXT PRIMARY KEY,
                 memory_id TEXT NOT NULL REFERENCES memories(memory_id),
                 version_number INTEGER NOT NULL,
                 parent_version_id TEXT,
                 scope_json TEXT NOT NULL,
                 version_json TEXT NOT NULL,
                 commit_sequence INTEGER NOT NULL UNIQUE
             );",
        )
        .unwrap();

        ensure_schema(&conn).unwrap();
        conn
    }

    fn insert_version(conn: &Connection, id: &str, json: &str, sequence: i64) {
        conn.execute(
            "INSERT INTO memories(memory_id) VALUES (?1)
             ON CONFLICT(memory_id) DO NOTHING",
            [id],
        )
        .unwrap();

        conn.execute(
            "INSERT INTO versions(
                 version_id, memory_id, version_number, parent_version_id,
                 scope_json, version_json, commit_sequence
             ) VALUES (?1, ?2, 1, NULL, '{}', ?3, ?4)",
            (id, id, json, sequence),
        )
        .unwrap();
    }

    #[test]
    fn three_inserted_rows_are_consistent() {
        let conn = setup();

        insert_version(&conn, "v1", "alpha memory", 1);
        insert_version(&conn, "v2", "beta memory", 2);
        insert_version(&conn, "v3", "gamma memory", 3);

        let result = verify_consistency(&conn).unwrap();

        assert_eq!(result.source_rows, 3);
        assert_eq!(result.indexed_rows, 3);
        assert_eq!(result.content_visible_rows, 3);
        assert_eq!(result.missing_in_index, 0);
        assert_eq!(result.orphan_in_index, 0);
    }

    #[test]
    fn update_removes_old_tokens_and_indexes_new_tokens() {
        let conn = setup();

        insert_version(&conn, "v1", "oldtoken", 1);

        conn.execute(
            "UPDATE versions SET version_json = 'newtoken' WHERE version_id = 'v1'",
            [],
        )
        .unwrap();

        let old_matches: i64 = conn
            .query_row(
                "SELECT count(*) FROM versions_fts WHERE versions_fts MATCH 'oldtoken'",
                [],
                |row| row.get(0),
            )
            .unwrap();

        let new_matches: i64 = conn
            .query_row(
                "SELECT count(*) FROM versions_fts WHERE versions_fts MATCH 'newtoken'",
                [],
                |row| row.get(0),
            )
            .unwrap();

        let result = verify_consistency(&conn).unwrap();

        assert_eq!(old_matches, 0);
        assert_eq!(new_matches, 1);
        assert_eq!(result.source_rows, result.indexed_rows);
        assert_eq!(result.missing_in_index, 0);
        assert_eq!(result.orphan_in_index, 0);
    }

    #[test]
    fn delete_removes_indexed_document() {
        let conn = setup();

        insert_version(&conn, "v1", "firsttoken", 1);
        insert_version(&conn, "v2", "secondtoken", 2);

        conn.execute("DELETE FROM versions WHERE version_id = 'v1'", [])
            .unwrap();

        let result = verify_consistency(&conn).unwrap();

        assert_eq!(result.source_rows, 1);
        assert_eq!(result.indexed_rows, 1);
        assert_eq!(result.missing_in_index, 0);
        assert_eq!(result.orphan_in_index, 0);
    }

    #[test]
    fn rebuild_repairs_missing_index_membership() {
        let conn = setup();

        insert_version(&conn, "v1", "firsttoken", 1);
        insert_version(&conn, "v2", "secondtoken", 2);
        insert_version(&conn, "v3", "thirdtoken", 3);

        // delete-all preserves the virtual table and synchronization triggers.
        conn.execute(
            "INSERT INTO versions_fts(versions_fts) VALUES('delete-all')",
            [],
        )
        .unwrap();

        let drifted = verify_consistency(&conn).unwrap();

        assert_eq!(drifted.source_rows, 3);
        assert_eq!(drifted.indexed_rows, 0);
        assert!(drifted.missing_in_index > 0);

        rebuild(&conn).unwrap();

        let repaired = verify_consistency(&conn).unwrap();

        assert_eq!(repaired.source_rows, 3);
        assert_eq!(repaired.indexed_rows, 3);
        assert_eq!(repaired.missing_in_index, 0);
        assert_eq!(repaired.orphan_in_index, 0);
    }

    #[test]
    fn non_ascii_text_is_indexed_with_unicode61() {
        let conn = setup();

        insert_version(&conn, "v1", "记忆大脑", 1);
        insert_version(&conn, "v2", "知识图谱构建完成", 2);
        insert_version(&conn, "v3", "rocket launch 🚀 successful", 3);

        let chinese_matches: i64 = conn
            .query_row(
                "SELECT count(*) FROM versions_fts WHERE versions_fts MATCH '记忆大脑'",
                [],
                |row| row.get(0),
            )
            .unwrap();

        let long_chinese_matches: i64 = conn
            .query_row(
                "SELECT count(*) FROM versions_fts WHERE versions_fts MATCH '知识图谱构建完成'",
                [],
                |row| row.get(0),
            )
            .unwrap();

        let launch_matches: i64 = conn
            .query_row(
                "SELECT count(*) FROM versions_fts WHERE versions_fts MATCH 'launch'",
                [],
                |row| row.get(0),
            )
            .unwrap();

        let result = verify_consistency(&conn).unwrap();

        assert_eq!(chinese_matches, 1);
        assert_eq!(long_chinese_matches, 1);
        assert_eq!(launch_matches, 1);
        assert_eq!(result.source_rows, 3);
        assert_eq!(result.indexed_rows, 3);
        assert_eq!(result.missing_in_index, 0);
        assert_eq!(result.orphan_in_index, 0);
    }

    #[test]
    fn empty_and_large_strings_do_not_break_indexing() {
        let conn = setup();
        let large = "largecontent ".repeat(1024);

        insert_version(&conn, "v1", "", 1);
        insert_version(&conn, "v2", &large, 2);

        let matches: i64 = conn
            .query_row(
                "SELECT count(*) FROM versions_fts WHERE versions_fts MATCH 'largecontent'",
                [],
                |row| row.get(0),
            )
            .unwrap();

        let result = verify_consistency(&conn).unwrap();

        assert_eq!(matches, 1);
        assert_eq!(result.source_rows, 2);
        assert_eq!(result.indexed_rows, 2);
        assert_eq!(result.missing_in_index, 0);
        assert_eq!(result.orphan_in_index, 0);
    }
}
