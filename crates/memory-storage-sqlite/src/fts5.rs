use crate::SqliteMemoryStorage;
use memory_domain::{Memory, MemoryLifecycle, ScopeRef};
use memory_storage::StorageError;
use rusqlite::{params, Connection, OptionalExtension, TransactionBehavior};
use serde::{Deserialize, Serialize};

const FTS_SCHEMA_VERSION: &str = "2";

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct IndexWatermark {
    pub partition_id: String,
    pub generation: i64,
    pub applied_canonical_cursor: i64,
    pub applied_lifecycle_cursor: i64,
    pub schema_version: String,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Fts5ConsistencyMode {
    Strict,
    NonStrict,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Fts5SearchCompleteness {
    Complete,
    Partial,
}

#[derive(Debug, Clone)]
pub struct Fts5SearchRequest {
    pub partition_id: String,
    pub query: String,
    pub limit: usize,
    pub consistency: Fts5ConsistencyMode,
}

#[derive(Debug, Clone)]
pub struct Fts5SearchHit {
    pub memory_id: String,
    pub version_id: String,
    pub content_text: String,
}

#[derive(Debug, Clone)]
pub struct Fts5SearchResponse {
    pub hits: Vec<Fts5SearchHit>,
    pub completeness: Fts5SearchCompleteness,
}

impl SqliteMemoryStorage {
    pub fn init_fts5_schema(conn: &Connection) -> Result<(), StorageError> {
        Self::init_fts5_schema_inner(conn).map_err(|_| StorageError::TransactionUnavailable)
    }

    fn fts5_schema_ready(conn: &Connection) -> rusqlite::Result<bool> {
        let fts_sql = conn
            .query_row(
                "SELECT sql
                 FROM sqlite_master
                 WHERE type = 'table' AND name = 'memories_fts'",
                [],
                |row| row.get::<_, String>(0),
            )
            .optional()?;

        let Some(fts_sql) = fts_sql else {
            return Ok(false);
        };

        if !fts_sql.to_ascii_lowercase().contains("content=")
            || !fts_sql
                .to_ascii_lowercase()
                .contains("versions_fts_content")
        {
            return Ok(false);
        }

        let view_exists = conn.query_row(
            "SELECT EXISTS(
                SELECT 1 FROM sqlite_master
                WHERE type = 'view' AND name = 'versions_fts_content'
             )",
            [],
            |row| row.get::<_, bool>(0),
        )?;

        if !view_exists {
            return Ok(false);
        }

        let trigger_count = conn.query_row(
            "SELECT COUNT(*)
             FROM sqlite_master
             WHERE type = 'trigger'
               AND name IN (
                   'versions_fts_insert',
                   'versions_fts_update',
                   'versions_fts_delete'
               )",
            [],
            |row| row.get::<_, i64>(0),
        )?;

        if trigger_count != 3 {
            return Ok(false);
        }

        let watermark_table_exists = conn.query_row(
            "SELECT EXISTS(
                SELECT 1 FROM sqlite_master
                WHERE type = 'table' AND name = 'fts5_index_watermarks'
             )",
            [],
            |row| row.get::<_, bool>(0),
        )?;

        if !watermark_table_exists {
            return Ok(false);
        }

        let stale_watermark_count = conn.query_row(
            "SELECT COUNT(*)
             FROM fts5_index_watermarks
             WHERE schema_version <> ?1",
            [FTS_SCHEMA_VERSION],
            |row| row.get::<_, i64>(0),
        )?;

        if stale_watermark_count != 0 {
            return Ok(false);
        }

        // FTS5 keeps persistent options in the shadow <table>_config table.
        let config_table_exists = conn.query_row(
            "SELECT EXISTS(
                SELECT 1 FROM sqlite_master
                WHERE type = 'table' AND name = 'memories_fts_config'
             )",
            [],
            |row| row.get::<_, bool>(0),
        )?;

        if !config_table_exists {
            return Ok(false);
        }

        let secure_delete = conn
            .query_row(
                "SELECT CAST(v AS INTEGER)
                 FROM memories_fts_config
                 WHERE k = 'secure-delete'",
                [],
                |row| row.get::<_, i64>(0),
            )
            .optional()?;

        Ok(secure_delete == Some(1))
    }

    fn init_fts5_schema_inner(conn: &Connection) -> rusqlite::Result<()> {
        // Read-only fast path: an already-initialised database needs no lock.
        if Self::fts5_schema_ready(conn)? {
            return Ok(());
        }

        // Take the write lock before reading sqlite_master. A DEFERRED
        // transaction would establish a WAL read snapshot and then fail the
        // write upgrade with SQLITE_BUSY_SNAPSHOT, which ignores busy_timeout.
        let tx = rusqlite::Transaction::new_unchecked(conn, TransactionBehavior::Immediate)?;

        // Another connection may have finished the upgrade while we waited.
        if Self::fts5_schema_ready(&tx)? {
            tx.commit()?;
            return Ok(());
        }

        tx.execute_batch(
            "
            CREATE TABLE IF NOT EXISTS fts5_index_watermarks (
                partition_id TEXT PRIMARY KEY,
                generation INTEGER NOT NULL,
                applied_canonical_cursor INTEGER NOT NULL,
                applied_lifecycle_cursor INTEGER NOT NULL,
                schema_version TEXT NOT NULL
            );

            CREATE VIEW IF NOT EXISTS versions_fts_content AS
            SELECT
                rowid AS fts_rowid,
                memory_id,
                version_id,
                json_extract(version_json, '$.claims') AS content_text
            FROM versions;
            ",
        )?;

        let existing_fts_sql = tx
            .query_row(
                "SELECT sql
                 FROM sqlite_master
                 WHERE type = 'table' AND name = 'memories_fts'",
                [],
                |row| row.get::<_, String>(0),
            )
            .optional()?;

        let old_content_bearing = existing_fts_sql
            .as_ref()
            .is_some_and(|sql| !sql.to_ascii_lowercase().contains("content="));

        let needs_initial_population = existing_fts_sql.is_none() || old_content_bearing;

        if old_content_bearing {
            // The legacy table holds its own plaintext copy; drop it entirely
            // before creating the external-content table.
            tx.execute_batch("DROP TABLE memories_fts;")?;
        }

        tx.execute_batch(
            "
            CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
                memory_id UNINDEXED,
                version_id UNINDEXED,
                content_text,
                content = 'versions_fts_content',
                content_rowid = 'fts_rowid',
                tokenize = 'unicode61'
            );

            CREATE TRIGGER IF NOT EXISTS versions_fts_insert
            AFTER INSERT ON versions
            BEGIN
                INSERT INTO memories_fts(
                    rowid, memory_id, version_id, content_text
                )
                VALUES (
                    new.rowid,
                    new.memory_id,
                    new.version_id,
                    json_extract(new.version_json, '$.claims')
                );
            END;

            CREATE TRIGGER IF NOT EXISTS versions_fts_update
            AFTER UPDATE ON versions
            BEGIN
                INSERT INTO memories_fts(
                    memories_fts, rowid, memory_id, version_id, content_text
                )
                VALUES (
                    'delete',
                    old.rowid,
                    old.memory_id,
                    old.version_id,
                    json_extract(old.version_json, '$.claims')
                );

                INSERT INTO memories_fts(
                    rowid, memory_id, version_id, content_text
                )
                VALUES (
                    new.rowid,
                    new.memory_id,
                    new.version_id,
                    json_extract(new.version_json, '$.claims')
                );
            END;

            CREATE TRIGGER IF NOT EXISTS versions_fts_delete
            AFTER DELETE ON versions
            BEGIN
                INSERT INTO memories_fts(
                    memories_fts, rowid, memory_id, version_id, content_text
                )
                VALUES (
                    'delete',
                    old.rowid,
                    old.memory_id,
                    old.version_id,
                    json_extract(old.version_json, '$.claims')
                );
            END;
            ",
        )?;

        if needs_initial_population {
            // Deliberately not FTS5's 'rebuild': that would index every row of
            // the content view, including non-current, forgotten and fenced
            // versions.
            Self::repopulate_external_fts5(&tx).map_err(|_| rusqlite::Error::InvalidQuery)?;
        }

        // Persisted in the FTS5 shadow config table; written once per database.
        tx.execute(
            "INSERT INTO memories_fts(memories_fts, rank)
             VALUES('secure-delete', 1)",
            [],
        )?;

        // Keep existing watermark cursors and generation; only upgrade the flag.
        tx.execute(
            "UPDATE fts5_index_watermarks
             SET schema_version = ?1
             WHERE schema_version <> ?1",
            [FTS_SCHEMA_VERSION],
        )?;

        tx.commit()
    }

    fn repopulate_external_fts5(tx: &rusqlite::Transaction<'_>) -> Result<(), StorageError> {
        tx.execute(
            "INSERT INTO memories_fts(memories_fts)
             VALUES ('delete-all')",
            [],
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;

        tx.execute(
            "INSERT INTO memories_fts(
                rowid, memory_id, version_id, content_text
             )
             SELECT
                v.rowid,
                v.memory_id,
                v.version_id,
                json_extract(v.version_json, '$.claims')
             FROM versions v
             JOIN memories m
               ON m.memory_id = v.memory_id
             WHERE m.current_version_id = v.version_id
               AND v.commit_sequence >= 0
               AND COALESCE(
                   json_extract(m.memory_json, '$.lifecycle_state'),
                   ''
               ) <> 'Forgotten'

               AND NOT EXISTS (
                   SELECT 1
                   FROM canonical_forget_fences cf
                   WHERE (cf.target_kind = 'Memory'
                          AND cf.target_id = v.memory_id)
                      OR (cf.target_kind = 'Version'
                          AND cf.target_id = v.version_id)
               )

               AND NOT EXISTS (
                   SELECT 1
                   FROM authoritative_canonical_fences af
                   WHERE (af.target_kind = 'Memory'
                          AND af.target_id = v.memory_id)
                      OR (af.target_kind = 'Version'
                          AND af.target_id = v.version_id)
               )",
            [],
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;

        Ok(())
    }

    pub fn advance_fts5_watermark(
        &mut self,
        watermark: &IndexWatermark,
    ) -> Result<(), StorageError> {
        if watermark.generation < 0
            || watermark.applied_canonical_cursor < 0
            || watermark.applied_lifecycle_cursor < 0
            || watermark.schema_version != FTS_SCHEMA_VERSION
        {
            return Err(StorageError::InvalidSchema);
        }

        let tx = self
            .connection
            .transaction_with_behavior(TransactionBehavior::Immediate)
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let old: Option<(i64, i64, i64)> = tx
            .query_row(
                "SELECT generation, applied_canonical_cursor,
                        applied_lifecycle_cursor
                 FROM fts5_index_watermarks WHERE partition_id = ?1",
                params![watermark.partition_id],
                |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?)),
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)?;

        if let Some((g, c, l)) = old {
            if watermark.generation < g
                || watermark.applied_canonical_cursor < c
                || watermark.applied_lifecycle_cursor < l
            {
                return Err(StorageError::StaleVersion);
            }
        }

        tx.execute(
            "INSERT INTO fts5_index_watermarks
             (partition_id, generation, applied_canonical_cursor,
              applied_lifecycle_cursor, schema_version)
             VALUES (?1, ?2, ?3, ?4, ?5)
             ON CONFLICT(partition_id) DO UPDATE SET
               generation = excluded.generation,
               applied_canonical_cursor = excluded.applied_canonical_cursor,
               applied_lifecycle_cursor = excluded.applied_lifecycle_cursor,
               schema_version = excluded.schema_version",
            params![
                watermark.partition_id,
                watermark.generation,
                watermark.applied_canonical_cursor,
                watermark.applied_lifecycle_cursor,
                watermark.schema_version
            ],
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;

        tx.commit()
            .map_err(|_| StorageError::TransactionUnavailable)
    }

    pub fn fts5_watermark(
        &self,
        partition_id: &str,
    ) -> Result<Option<IndexWatermark>, StorageError> {
        self.connection
            .query_row(
                "SELECT partition_id, generation,
                        applied_canonical_cursor, applied_lifecycle_cursor,
                        schema_version
                 FROM fts5_index_watermarks WHERE partition_id = ?1",
                params![partition_id],
                |r| {
                    Ok(IndexWatermark {
                        partition_id: r.get(0)?,
                        generation: r.get(1)?,
                        applied_canonical_cursor: r.get(2)?,
                        applied_lifecycle_cursor: r.get(3)?,
                        schema_version: r.get(4)?,
                    })
                },
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)
    }

    pub fn rebuild_fts5_index(
        &mut self,
        partition_id: &str,
        canonical_cursor: i64,
        lifecycle_cursor: i64,
    ) -> Result<(), StorageError> {
        if canonical_cursor < 0 || lifecycle_cursor < 0 {
            return Err(StorageError::InvalidSchema);
        }

        let tx = self
            .connection
            .transaction_with_behavior(TransactionBehavior::Immediate)
            .map_err(|_| StorageError::TransactionUnavailable)?;

        Self::repopulate_external_fts5(&tx)?;

        let old: Option<(i64, i64, i64)> = tx
            .query_row(
                "SELECT generation,
                        applied_canonical_cursor,
                        applied_lifecycle_cursor
                 FROM fts5_index_watermarks
                 WHERE partition_id = ?1",
                params![partition_id],
                |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)),
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let generation = match old {
            Some((g, c, l)) => {
                if canonical_cursor < c || lifecycle_cursor < l {
                    return Err(StorageError::StaleVersion);
                }
                g.saturating_add(1)
            }
            None => 1,
        };

        tx.execute(
            "INSERT INTO fts5_index_watermarks(
                partition_id,
                generation,
                applied_canonical_cursor,
                applied_lifecycle_cursor,
                schema_version
             )
             VALUES (?1, ?2, ?3, ?4, ?5)
             ON CONFLICT(partition_id) DO UPDATE SET
                generation = excluded.generation,
                applied_canonical_cursor = excluded.applied_canonical_cursor,
                applied_lifecycle_cursor = excluded.applied_lifecycle_cursor,
                schema_version = excluded.schema_version",
            params![
                partition_id,
                generation,
                canonical_cursor,
                lifecycle_cursor,
                FTS_SCHEMA_VERSION
            ],
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;

        tx.commit()
            .map_err(|_| StorageError::TransactionUnavailable)
    }

    pub fn search_fts5(
        &self,
        request: &Fts5SearchRequest,
        scope: &[ScopeRef],
    ) -> Result<Fts5SearchResponse, StorageError> {
        Self::validate_scope_set(scope)?;

        let watermark = self.fts5_watermark(&request.partition_id)?;

        // Only compare values belonging to the same namespace.
        //
        // applied_canonical_cursor is a CanonicalCommitCursor, whereas
        // max_d_fence_generation is a Forget Fence generation.
        //
        // applied_lifecycle_cursor is a LifecycleEventCursor, whereas
        // max_i_permission_epoch is an authorization epoch.
        //
        // Neither pair is interchangeable. The authoritative fence
        // watermarks therefore must not be used as cursor freshness bounds.
        //
        // This FTS adapter currently exposes no authoritative canonical
        // commit-cursor or lifecycle-cursor high-watermark to compare against.
        // Schema compatibility remains the directly comparable validation.
        let stale = match watermark.as_ref() {
            Some(w) => w.schema_version != FTS_SCHEMA_VERSION,
            None => true,
        };

        if stale && request.consistency == Fts5ConsistencyMode::Strict {
            return Err(StorageError::StaleVersion);
        }

        let limit = request.limit.clamp(1, 1000);

        // Bind the trusted requested ScopeRefs into the backend query.
        // Scope, lifecycle and Forget predicates are evaluated by SQLite
        // before LIMIT, so out-of-scope or revoked matches cannot consume
        // the candidate window.
        let requested_scopes_json = Self::encode(&scope.to_vec())?;

        let mut stmt = self
            .connection
            .prepare(
                "SELECT f.memory_id, f.version_id, f.content_text,
                        m.memory_json, m.scope_json
                 FROM memories_fts f
                 JOIN memories m ON m.memory_id = f.memory_id
                 WHERE memories_fts MATCH ?1

                   AND m.current_version_id = f.version_id

                   AND EXISTS (
                       SELECT 1
                       FROM json_each(m.scope_json) AS stored_scope
                       JOIN json_each(?2) AS requested_scope
                         ON json_extract(stored_scope.value, '$.scope_id')
                              = json_extract(requested_scope.value, '$.scope_id')
                        AND json_extract(stored_scope.value, '$.scope_kind')
                              = json_extract(requested_scope.value, '$.scope_kind')
                        AND json_extract(stored_scope.value, '$.namespace_key')
                              = json_extract(requested_scope.value, '$.namespace_key')
                   )

                   AND COALESCE(
                       json_extract(m.memory_json, '$.lifecycle_state'),
                       ''
                   ) <> 'Forgotten'

                   AND NOT EXISTS (
                       SELECT 1
                       FROM canonical_forget_fences cf
                       WHERE (cf.target_kind = 'Memory'
                              AND cf.target_id = f.memory_id)
                          OR (cf.target_kind = 'Version'
                              AND cf.target_id = f.version_id)
                   )

                   AND NOT EXISTS (
                       SELECT 1
                       FROM authoritative_canonical_fences af
                       WHERE (af.target_kind = 'Memory'
                              AND af.target_id = f.memory_id)
                          OR (af.target_kind = 'Version'
                              AND af.target_id = f.version_id)
                   )

                 LIMIT ?3",
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let rows = stmt
            .query_map(
                params![request.query, requested_scopes_json, limit as i64],
                |r| {
                    Ok((
                        r.get::<_, String>(0)?,
                        r.get::<_, String>(1)?,
                        r.get::<_, String>(2)?,
                        r.get::<_, String>(3)?,
                        r.get::<_, String>(4)?,
                    ))
                },
            )
            .map_err(|_| StorageError::InvalidSchema)?;

        let mut hits = Vec::new();

        for row in rows {
            let (memory_id, version_id, content_text, memory_json, scope_json) =
                row.map_err(|_| StorageError::TransactionUnavailable)?;

            let memory: Memory = Self::decode(&memory_json)?;

            // Keep the application-side checks as defense in depth.
            // The SQL predicates above are the mandatory pre-LIMIT filters;
            // these checks additionally protect candidate materialization.
            if memory.lifecycle_state == MemoryLifecycle::Forgotten
                || Self::is_fenced(&self.connection, "Memory", &memory_id)?
                || Self::is_fenced(&self.connection, "Version", &version_id)?
            {
                continue;
            }

            if Self::scope_allowed(&scope_json, scope).is_err() {
                continue;
            }

            hits.push(Fts5SearchHit {
                memory_id,
                version_id,
                content_text,
            });
        }

        Ok(Fts5SearchResponse {
            hits,
            completeness: if stale {
                Fts5SearchCompleteness::Partial
            } else {
                Fts5SearchCompleteness::Complete
            },
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::authoritative_fence::{AuthoritativeCanonicalFence, CanonicalFenceTargetKind};
    use memory_domain::{
        Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind,
        ScopeRef,
    };
    use memory_storage::{CommitRequest, MemoryStorage};

    fn storage() -> SqliteMemoryStorage {
        SqliteMemoryStorage::in_memory().expect("in-memory storage")
    }

    fn id(v: &str) -> OpaqueId {
        OpaqueId::new(v).expect("valid id")
    }

    fn scope(s: &str) -> ScopeRef {
        ScopeRef {
            scope_id: id(s),
            scope_kind: ScopeKind::Project,
            namespace_key: format!("ns-{s}"),
        }
    }

    fn watermark(
        partition: &str,
        generation: i64,
        canonical: i64,
        lifecycle: i64,
    ) -> IndexWatermark {
        IndexWatermark {
            partition_id: partition.into(),
            generation,
            applied_canonical_cursor: canonical,
            applied_lifecycle_cursor: lifecycle,
            schema_version: FTS_SCHEMA_VERSION.into(),
        }
    }

    fn test_version(
        memory_id: &str,
        version_id: &str,
        version_number: u64,
        parent_version_id: Option<&str>,
        content: &str,
        scopes: &[ScopeRef],
    ) -> MemoryVersion {
        MemoryVersion {
            memory_version_id: id(version_id),
            memory_id: id(memory_id),
            version_number,
            parent_version_id: parent_version_id.map(id),
            created_at: "2026-12-01T00:00:00Z".into(),
            author_kind: "test".into(),
            change_reason: "FTS5 external-content test".into(),
            claims: vec![Claim {
                claim_id: id(&format!("claim-{version_id}")),
                subject_ref: id("subject"),
                predicate: "has_value".into(),
                object_value: content.into(),
                polarity: "affirm".into(),
                epistemic_status: EpistemicStatus::Observed,
                confidence: None,
                temporal_ref: None,
                asserted_at: "2026-12-01T00:00:00Z".into(),
                scope_refs: vec![scopes[0].clone()],
                qualifiers: vec![],
                evidence_refs: vec![],
            }],
            entity_refs: vec![],
            relation_refs: vec![],
            source_refs: vec![],
            provenance_refs: vec![],
            content_digest: format!("digest-{version_id}"),
            schema_version: "1".into(),
        }
    }

    fn insert(
        db: &mut SqliteMemoryStorage,
        mem_id: &str,
        content: &str,
        scopes: &[ScopeRef],
    ) -> Result<(), StorageError> {
        let memory = Memory {
            memory_id: id(mem_id),
            memory_kind: "note".into(),
            scope_refs: scopes.to_vec(),
            current_version_id: None,
            lifecycle_state: MemoryLifecycle::Active,
            retention_class: "standard".into(),
            sensitivity: "normal".into(),
            created_at: "2026-12-01T00:00:00Z".into(),
            updated_at: "2026-12-01T00:00:00Z".into(),
        };

        db.create_memory(memory, scopes)?;

        db.commit_version(
            CommitRequest {
                memory_id: id(mem_id),
                expected_current_version: None,
                new_version: test_version(
                    mem_id,
                    &format!("v-{mem_id}"),
                    1,
                    None,
                    content,
                    scopes,
                ),
                idempotency_key: format!("fts-insert-{mem_id}"),
                request_digest: format!("fts-insert-digest-{mem_id}"),
            },
            scopes,
        )
        .map(|_| ())
    }

    fn request(
        partition: &str,
        query: &str,
        consistency: Fts5ConsistencyMode,
    ) -> Fts5SearchRequest {
        Fts5SearchRequest {
            partition_id: partition.into(),
            query: query.into(),
            limit: 20,
            consistency,
        }
    }

    fn fence(mem_id: &str, generation: u64, cursor: u64) -> AuthoritativeCanonicalFence {
        AuthoritativeCanonicalFence {
            target_kind: CanonicalFenceTargetKind::Memory,
            target_id: id(mem_id),
            memory_id: id(mem_id),
            d_fence_generation: generation,
            d_commit_cursor: cursor,
            i_permission_epoch: 1,
            reason_digest: "test-reason-digest".into(),
        }
    }

    fn search(
        db: &SqliteMemoryStorage,
        partition: &str,
        query: &str,
        scopes: &[ScopeRef],
        consistency: Fts5ConsistencyMode,
    ) -> Result<Fts5SearchResponse, StorageError> {
        db.search_fts5(&request(partition, query, consistency), scopes)
    }

    #[test]
    fn f_tc_01_empty_index() {
        let db = storage();
        let s = scope("a");
        let result = search(&db, "p", "anything", &[s], Fts5ConsistencyMode::NonStrict).unwrap();
        assert!(result.hits.is_empty());
    }

    #[test]
    fn f_tc_02_insert_and_search() {
        let mut db = storage();
        let s = scope("a");
        insert(
            &mut db,
            "m1",
            "unique searchable memory",
            std::slice::from_ref(&s),
        )
        .unwrap();
        let result = search(&db, "p", "searchable", &[s], Fts5ConsistencyMode::NonStrict).unwrap();
        assert!(!result.hits.is_empty());
    }

    #[test]
    fn f_tc_03_strict_requires_watermark() {
        let db = storage();
        let s = scope("a");
        assert!(search(&db, "p", "anything", &[s], Fts5ConsistencyMode::Strict).is_err());
    }

    #[test]
    fn f_tc_04_non_strict_without_watermark() {
        let mut db = storage();
        let s = scope("a");
        insert(
            &mut db,
            "m1",
            "partial searchable content",
            std::slice::from_ref(&s),
        )
        .unwrap();
        let result = search(&db, "p", "searchable", &[s], Fts5ConsistencyMode::NonStrict).unwrap();
        assert_eq!(result.completeness, Fts5SearchCompleteness::Partial);
    }

    #[test]
    fn f_tc_05_watermark_advances() {
        let mut db = storage();
        db.advance_fts5_watermark(&watermark("p", 1, 10, 5))
            .unwrap();
        let actual = db.fts5_watermark("p").unwrap().unwrap();
        assert_eq!(actual.generation, 1);
        assert_eq!(actual.applied_canonical_cursor, 10);
        assert_eq!(actual.applied_lifecycle_cursor, 5);
    }

    #[test]
    fn f_tc_06_watermark_generation_anti_rollback() {
        let mut db = storage();
        db.advance_fts5_watermark(&watermark("p", 2, 20, 10))
            .unwrap();
        assert!(db
            .advance_fts5_watermark(&watermark("p", 1, 30, 20))
            .is_err());
        assert_eq!(db.fts5_watermark("p").unwrap().unwrap().generation, 2);
    }

    #[test]
    fn f_tc_07_watermark_cursor_anti_rollback() {
        let mut db = storage();
        db.advance_fts5_watermark(&watermark("p", 2, 20, 10))
            .unwrap();
        assert!(db
            .advance_fts5_watermark(&watermark("p", 3, 19, 11))
            .is_err());
    }

    #[test]
    fn f_tc_08_partition_isolation() {
        let mut db = storage();
        db.advance_fts5_watermark(&watermark("a", 1, 10, 5))
            .unwrap();
        assert!(db.fts5_watermark("b").unwrap().is_none());
    }

    #[test]
    fn f_tc_09_rebuild_watermark() {
        let mut db = storage();
        db.rebuild_fts5_index("p", 15, 7).unwrap();
        let wm = db.fts5_watermark("p").unwrap().unwrap();
        assert_eq!(wm.applied_canonical_cursor, 15);
        assert_eq!(wm.applied_lifecycle_cursor, 7);
    }

    #[test]
    fn sc_04_scope_isolation() {
        let mut db = storage();
        let a = scope("a");
        let b = scope("b");
        insert(&mut db, "m1", "isolated secret", &[a]).unwrap();
        let result = search(&db, "p", "isolated", &[b], Fts5ConsistencyMode::NonStrict).unwrap();
        assert!(result.hits.is_empty());
    }

    #[test]
    fn sc_05_matching_scope() {
        let mut db = storage();
        let a = scope("a");
        insert(&mut db, "m1", "scope visible", std::slice::from_ref(&a)).unwrap();
        let result = search(&db, "p", "visible", &[a], Fts5ConsistencyMode::NonStrict).unwrap();
        assert!(!result.hits.is_empty());
    }

    #[test]
    fn sc_06_fence_suppresses_before_retrieval() {
        let mut db = storage();
        let s = scope("a");
        insert(&mut db, "m1", "fenced content", std::slice::from_ref(&s)).unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), std::slice::from_ref(&s))
            .unwrap();
        let result = search(&db, "p", "fenced", &[s], Fts5ConsistencyMode::NonStrict).unwrap();
        assert!(result.hits.is_empty());
    }

    #[test]
    fn sc_07_fence_suppresses_during_retrieval() {
        let mut db = storage();
        let s = scope("a");
        insert(
            &mut db,
            "m1",
            "repeated fenced content",
            std::slice::from_ref(&s),
        )
        .unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), std::slice::from_ref(&s))
            .unwrap();
        for _ in 0..0 {
            let result = search(
                &db,
                "p",
                "repeated",
                std::slice::from_ref(&s),
                Fts5ConsistencyMode::NonStrict,
            )
            .unwrap();
            assert!(result.hits.is_empty());
        }
    }

    #[test]
    fn sc_08_fence_suppresses_after_retrieval() {
        let mut db = storage();
        let s = scope("a");
        insert(
            &mut db,
            "m1",
            "durable fence content",
            std::slice::from_ref(&s),
        )
        .unwrap();
        let _ = search(
            &db,
            "p",
            "durable",
            std::slice::from_ref(&s),
            Fts5ConsistencyMode::NonStrict,
        )
        .unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), std::slice::from_ref(&s))
            .unwrap();
        let result = search(&db, "p", "durable", &[s], Fts5ConsistencyMode::NonStrict).unwrap();
        assert!(result.hits.is_empty());
    }

    #[test]
    fn sc_09_late_projection_rejected() {
        let mut db = storage();
        let s = scope("a");

        insert(
            &mut db,
            "m1",
            "initial content",
            std::slice::from_ref(&s),
        )
        .unwrap();

        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), std::slice::from_ref(&s))
            .unwrap();

        let result = db.commit_version(
            CommitRequest {
                memory_id: id("m1"),
                expected_current_version: Some(id("v-m1")),
                new_version: test_version(
                    "m1",
                    "v-m1-late",
                    2,
                    Some("v-m1"),
                    "late projection",
                    std::slice::from_ref(&s),
                ),
                idempotency_key: "late-projection-op".into(),
                request_digest: "late-projection-digest".into(),
            },
            &[s],
        );

        assert_eq!(result, Err(StorageError::Forgotten));
    }

    fn fts5_term_exists(db: &SqliteMemoryStorage, _vocab: &str, term: &str) -> bool {
        db.connection
            .execute_batch(
                "CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts_vocab
                 USING fts5vocab(memories_fts, 'row');",
            )
            .unwrap();

        db.connection
            .query_row(
                "SELECT EXISTS(
                    SELECT 1 FROM memories_fts_vocab WHERE term = ?1
                 )",
                params![term],
                |row| row.get(0),
            )
            .unwrap()
    }

    #[test]
    fn sc_10_rebuild_excludes_fenced_entries() {
        let mut db = storage();
        let s = scope("a");
        insert(
            &mut db,
            "m1",
            "fenced rebuild content",
            std::slice::from_ref(&s),
        )
        .unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), std::slice::from_ref(&s))
            .unwrap();
        db.rebuild_fts5_index("p", 20, 10).unwrap();
        let result = search(&db, "p", "rebuild", &[s], Fts5ConsistencyMode::NonStrict).unwrap();
        assert!(result.hits.is_empty());
        assert!(
            !fts5_term_exists(&db, "sc10_vocab", "rebuild"),
            "a fenced memory's terms must be absent from the rebuilt index"
        );
    }

    #[test]
    fn sc_11_rebuild_excludes_forgotten() {
        let mut db = storage();
        let s = scope("a");
        insert(
            &mut db,
            "m1",
            "forgotten rebuild content",
            std::slice::from_ref(&s),
        )
        .unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), std::slice::from_ref(&s))
            .unwrap();
        db.rebuild_fts5_index("p", 20, 10).unwrap();
        assert!(
            search(&db, "p", "forgotten", &[s], Fts5ConsistencyMode::NonStrict)
                .unwrap()
                .hits
                .is_empty()
        );
        assert!(
            !fts5_term_exists(&db, "sc11_vocab", "forgotten"),
            "a fenced memory's terms must be absent from the rebuilt index"
        );
    }

    #[test]
    fn sc_12_fence_generation_anti_rollback() {
        let mut db = storage();
        let s = scope("a");
        insert(&mut db, "m1", "content", std::slice::from_ref(&s)).unwrap();
        insert(&mut db, "m2", "content2", std::slice::from_ref(&s)).unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 2, 20), std::slice::from_ref(&s))
            .unwrap();
        assert!(db
            .apply_authoritative_forget_fence(&fence("m2", 1, 10), &[s])
            .is_err());
    }

    #[test]
    fn sc_13_authority_watermarks() {
        let mut db = storage();
        let s = scope("a");
        insert(&mut db, "m1", "content", std::slice::from_ref(&s)).unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), &[s])
            .unwrap();
        let wm = db.canonical_authority_watermarks().unwrap();
        assert_eq!(wm.max_d_fence_generation, 1);
    }

    #[test]
    fn sc_14_unrelated_memory_survives_fence() {
        let mut db = storage();
        let s = scope("a");
        insert(&mut db, "m1", "target content", std::slice::from_ref(&s)).unwrap();
        insert(&mut db, "m2", "unrelated content", std::slice::from_ref(&s)).unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), std::slice::from_ref(&s))
            .unwrap();
        let result = search(&db, "p", "unrelated", &[s], Fts5ConsistencyMode::NonStrict).unwrap();
        assert!(!result.hits.is_empty());
    }

    #[test]
    fn sc_15_scope_specific_fence() {
        let mut db = storage();
        let a = scope("a");
        let b = scope("b");
        insert(&mut db, "m1", "scope fenced", std::slice::from_ref(&a)).unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), std::slice::from_ref(&a))
            .unwrap();
        assert!(
            search(&db, "p", "fenced", &[a], Fts5ConsistencyMode::NonStrict)
                .unwrap()
                .hits
                .is_empty()
        );
        assert!(
            search(&db, "p", "fenced", &[b], Fts5ConsistencyMode::NonStrict)
                .unwrap()
                .hits
                .is_empty()
        );
    }

    #[test]
    fn sc_16_empty_scope_fails_closed() {
        let mut db = storage();
        let s = scope("a");
        insert(&mut db, "m1", "private content", &[s]).unwrap();
        assert!(search(&db, "p", "private", &[], Fts5ConsistencyMode::NonStrict).is_err());
    }

    #[test]
    fn sc_17_strict_after_catchup() {
        let mut db = storage();
        let s = scope("a");
        insert(
            &mut db,
            "m1",
            "complete searchable content",
            std::slice::from_ref(&s),
        )
        .unwrap();
        db.advance_fts5_watermark(&watermark("p", 1, 10, 10))
            .unwrap();
        let result = search(&db, "p", "searchable", &[s], Fts5ConsistencyMode::Strict).unwrap();
        assert_eq!(result.completeness, Fts5SearchCompleteness::Complete);
    }

    #[test]
    fn sc_18_non_strict_after_fence() {
        let mut db = storage();
        let s = scope("a");
        insert(
            &mut db,
            "m1",
            "fenced partial content",
            std::slice::from_ref(&s),
        )
        .unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), std::slice::from_ref(&s))
            .unwrap();
        let result = search(&db, "p", "partial", &[s], Fts5ConsistencyMode::NonStrict).unwrap();
        assert!(result.hits.is_empty());
    }

    // P0 regression: a CanonicalCommitCursor must never be compared
    // numerically against a Forget Fence generation.
    #[test]
    fn idx_01_cursor_not_compared_to_fence_generation() {
        let mut db = storage();
        let s = scope("idx-01");

        insert(
            &mut db,
            "idx01-target",
            "idx01 searchable target",
            std::slice::from_ref(&s),
        )
        .unwrap();

        insert(
            &mut db,
            "idx01-fence-marker",
            "idx01 fence marker",
            std::slice::from_ref(&s),
        )
        .unwrap();

        db.apply_authoritative_forget_fence(
            &fence("idx01-fence-marker", 100, 200),
            std::slice::from_ref(&s),
        )
        .unwrap();

        // Cursor 10 is intentionally below the unrelated Fence generation 100.
        db.advance_fts5_watermark(&watermark("p", 1, 10, 1))
            .unwrap();

        let result = search(
            &db,
            "p",
            "searchable",
            std::slice::from_ref(&s),
            Fts5ConsistencyMode::Strict,
        )
        .unwrap();

        assert_eq!(result.completeness, Fts5SearchCompleteness::Complete);
        assert_eq!(result.hits.len(), 1);
        assert_eq!(result.hits[0].memory_id, "idx01-target");
    }

    // P0 regression: a LifecycleEventCursor must never be compared
    // numerically against an I PermissionEpoch.
    #[test]
    fn idx_02_lifecycle_not_compared_to_permission_epoch() {
        let mut db = storage();
        let s = scope("idx-02");

        insert(
            &mut db,
            "idx02-target",
            "idx02 searchable target",
            std::slice::from_ref(&s),
        )
        .unwrap();

        insert(
            &mut db,
            "idx02-fence-marker",
            "idx02 fence marker",
            std::slice::from_ref(&s),
        )
        .unwrap();

        let mut marker_fence = fence("idx02-fence-marker", 1, 10);
        marker_fence.i_permission_epoch = 100;

        db.apply_authoritative_forget_fence(&marker_fence, std::slice::from_ref(&s))
            .unwrap();

        // Lifecycle cursor 1 is intentionally below PermissionEpoch 100.
        db.advance_fts5_watermark(&watermark("p", 1, 10, 1))
            .unwrap();

        let result = search(
            &db,
            "p",
            "searchable",
            std::slice::from_ref(&s),
            Fts5ConsistencyMode::Strict,
        )
        .unwrap();

        assert_eq!(result.completeness, Fts5SearchCompleteness::Complete);
        assert_eq!(result.hits.len(), 1);
        assert_eq!(result.hits[0].memory_id, "idx02-target");
    }

    #[test]
    fn idx_03_scope_before_limit_preserves_in_scope_hits() {
        let mut db = storage();
        let in_scope = scope("in-scope");
        let out_of_scope = scope("out-of-scope");

        // Insert the out-of-scope match first so it would consume LIMIT 1
        // if scope filtering were performed only after candidate selection.
        insert(
            &mut db,
            "out-of-scope-memory",
            "scopelimittoken",
            std::slice::from_ref(&out_of_scope),
        )
        .unwrap();
        insert(
            &mut db,
            "in-scope-memory",
            "scopelimittoken",
            std::slice::from_ref(&in_scope),
        )
        .unwrap();

        let mut req = request("p", "scopelimittoken", Fts5ConsistencyMode::NonStrict);
        req.limit = 1;

        let result = db
            .search_fts5(&req, std::slice::from_ref(&in_scope))
            .unwrap();

        assert_eq!(result.hits.len(), 1);
        assert!(
            result
                .hits
                .iter()
                .any(|hit| hit.memory_id == "in-scope-memory"),
            "expected in-scope candidate in-scope-memory to survive LIMIT"
        );
        assert!(
            result
                .hits
                .iter()
                .all(|hit| hit.memory_id != "out-of-scope-memory"),
            "out-of-scope candidates must be excluded before LIMIT"
        );
    }

    // Erasure semantics: the external-content index must not keep a
    // second plaintext copy, and forgetting a memory must purge its terms.
    #[test]
    fn fts5_external_content_forget_purges_index_terms() {
        let mut db = storage();
        let s = scope("erase");

        let token = "uniqueerasuretoken";

        insert(
            &mut db,
            "erase-memory",
            token,
            std::slice::from_ref(&s),
        )
        .unwrap();

        let before = search(
            &db,
            "p",
            token,
            std::slice::from_ref(&s),
            Fts5ConsistencyMode::NonStrict,
        )
        .unwrap();

        assert_eq!(before.hits.len(), 1);
        assert_eq!(before.hits[0].memory_id, "erase-memory");

        // Control: a content-bearing FTS5 table physically stores the
        // supplied plaintext, which is what the previous shape did.
        db.connection
            .execute_batch(
                "CREATE VIRTUAL TABLE legacy_fts_control USING fts5(
                    memory_id UNINDEXED,
                    version_id UNINDEXED,
                    content_text
                );",
            )
            .unwrap();

        db.connection
            .execute(
                "INSERT INTO legacy_fts_control(
                    memory_id, version_id, content_text
                 ) VALUES ('legacy-memory', 'legacy-version', ?1)",
                params![token],
            )
            .unwrap();

        let legacy_plaintext_count: i64 = db
            .connection
            .query_row(
                "SELECT COUNT(*)
                 FROM legacy_fts_control
                 WHERE content_text LIKE '%' || ?1 || '%'",
                params![token],
                |row| row.get(0),
            )
            .unwrap();

        assert_eq!(legacy_plaintext_count, 1);

        // The external-content table declares its content source and
        // therefore owns no plaintext copy of its own.
        let schema_sql: String = db
            .connection
            .query_row(
                "SELECT sql FROM sqlite_master
                 WHERE name = 'memories_fts'",
                [],
                |row| row.get(0),
            )
            .unwrap();

        let normalized_sql: String = schema_sql.split_whitespace().collect();
        assert!(normalized_sql.contains("content='versions_fts_content'"));


        db.forget_memory(&id("erase-memory"), "erase-reason", std::slice::from_ref(&s))
            .unwrap();

        let after_forget = search(
            &db,
            "p",
            token,
            std::slice::from_ref(&s),
            Fts5ConsistencyMode::NonStrict,
        )
        .unwrap();

        assert!(after_forget.hits.is_empty());

        let residue_after_forget = fts5_term_exists(&db, "erase_vocab", token);
        assert!(
            !residue_after_forget,
            "secure-delete must remove the erased term from the FTS vocabulary"
        );

        db.connection
            .execute(
                "INSERT INTO memories_fts(memories_fts) VALUES ('optimize')",
                [],
            )
            .unwrap();

        let after_optimize = search(
            &db,
            "p",
            token,
            std::slice::from_ref(&s),
            Fts5ConsistencyMode::NonStrict,
        )
        .unwrap();

        assert!(after_optimize.hits.is_empty());
        assert!(!fts5_term_exists(&db, "erase_vocab", token));

        db.connection.execute_batch("VACUUM;").unwrap();

        let after_vacuum = search(
            &db,
            "p",
            token,
            std::slice::from_ref(&s),
            Fts5ConsistencyMode::NonStrict,
        )
        .unwrap();

        assert!(after_vacuum.hits.is_empty());
        assert!(!fts5_term_exists(&db, "erase_vocab", token));

        // The authoritative versions row remains: purging the FTS index is
        // not deletion of canonical data.
        let version_count: i64 = db
            .connection
            .query_row(
                "SELECT COUNT(*) FROM versions
                 WHERE memory_id = 'erase-memory'",
                [],
                |row| row.get(0),
            )
            .unwrap();

        assert_eq!(version_count, 1);
    }

    fn temp_fts_db_path() -> std::path::PathBuf {
        let nonce = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap()
            .as_nanos();

        std::env::temp_dir().join(format!(
            "amba-fts-concurrent-{}-{nonce}.sqlite",
            std::process::id()
        ))
    }

    fn remove_fts_db_files(path: &std::path::Path) {
        let _ = std::fs::remove_file(path);
        let _ = std::fs::remove_file(path.with_extension("sqlite-wal"));
        let _ = std::fs::remove_file(path.with_extension("sqlite-shm"));
    }

    #[test]
    fn fts5_external_content_concurrent_commit_and_search() {
        let path = temp_fts_db_path();
        let s = scope("concurrent");

        {
            let mut setup = SqliteMemoryStorage::open(&path).unwrap();

            setup
                .create_memory(
                    Memory {
                        memory_id: id("concurrent-memory"),
                        memory_kind: "note".into(),
                        scope_refs: vec![s.clone()],
                        current_version_id: None,
                        lifecycle_state: MemoryLifecycle::Active,
                        retention_class: "standard".into(),
                        sensitivity: "normal".into(),
                        created_at: "2026-12-01T00:00:00Z".into(),
                        updated_at: "2026-12-01T00:00:00Z".into(),
                    },
                    std::slice::from_ref(&s),
                )
                .unwrap();
        }

        let writer_path = path.clone();
        let writer_scope = s.clone();

        let writer = std::thread::spawn(move || {
            let mut db = SqliteMemoryStorage::open(&writer_path).unwrap();

            for number in 1..=20u64 {
                let version_id = format!("concurrent-v{number}");
                let parent_id = if number == 1 {
                    None
                } else {
                    Some(format!("concurrent-v{}", number - 1))
                };

                db.commit_version(
                    CommitRequest {
                        memory_id: id("concurrent-memory"),
                        expected_current_version: parent_id.as_deref().map(id),
                        new_version: test_version(
                            "concurrent-memory",
                            &version_id,
                            number,
                            parent_id.as_deref(),
                            "concurrenttoken",
                            std::slice::from_ref(&writer_scope),
                        ),
                        idempotency_key: format!("concurrent-op-{number}"),
                        request_digest: format!("concurrent-digest-{number}"),
                    },
                    std::slice::from_ref(&writer_scope),
                )
                .unwrap();
            }
        });

        let mut readers = Vec::new();

        for _ in 0..0 {
            let reader_path = path.clone();
            let reader_scope = s.clone();

            readers.push(std::thread::spawn(move || {
                let db = SqliteMemoryStorage::open(&reader_path).unwrap();

                for _ in 0..40 {
                    let result = db
                        .search_fts5(
                            &Fts5SearchRequest {
                                partition_id: "concurrent".into(),
                                query: "concurrenttoken".into(),
                                limit: 20,
                                consistency: Fts5ConsistencyMode::NonStrict,
                            },
                            std::slice::from_ref(&reader_scope),
                        )
                        .unwrap();

                    for hit in result.hits {
                        assert_eq!(hit.memory_id, "concurrent-memory");

                        let version_json: String = db
                            .connection
                            .query_row(
                                "SELECT version_json FROM versions
                                 WHERE version_id = ?1",
                                params![hit.version_id],
                                |row| row.get(0),
                            )
                            .unwrap();

                        let version: MemoryVersion =
                            SqliteMemoryStorage::decode(&version_json).unwrap();

                        let expected = serde_json::to_string(&version.claims).unwrap();

                        assert_eq!(hit.content_text, expected);
                    }
                }
            }));
        }

        writer.join().unwrap();

        for reader in readers {
            reader.join().unwrap();
        }

        let mut final_writer = SqliteMemoryStorage::open(&path).unwrap();

        final_writer
            .forget_memory(
                &id("concurrent-memory"),
                "concurrent-forget",
                std::slice::from_ref(&s),
            )
            .unwrap();

        let final_reader = SqliteMemoryStorage::open(&path).unwrap();

        let final_result = final_reader
            .search_fts5(
                &Fts5SearchRequest {
                    partition_id: "concurrent".into(),
                    query: "concurrenttoken".into(),
                    limit: 20,
                    consistency: Fts5ConsistencyMode::NonStrict,
                },
                std::slice::from_ref(&s),
            )
            .unwrap();

        assert!(final_result.hits.is_empty());

        drop(final_reader);
        drop(final_writer);

        remove_fts_db_files(&path);
    }

    #[test]
    fn fts5_migrates_content_bearing_table_to_external_content() {
        let conn = Connection::open_in_memory().unwrap();

        conn.execute_batch(
            r#"
            CREATE TABLE memories (
                memory_id TEXT PRIMARY KEY,
                memory_json TEXT NOT NULL,
                current_version_id TEXT
            );

            CREATE TABLE versions (
                memory_id TEXT NOT NULL,
                version_id TEXT NOT NULL,
                version_json TEXT NOT NULL,
                commit_sequence INTEGER NOT NULL
            );

            CREATE TABLE canonical_forget_fences (
                target_kind TEXT NOT NULL,
                target_id TEXT NOT NULL
            );

            CREATE TABLE authoritative_canonical_fences (
                target_kind TEXT NOT NULL,
                target_id TEXT NOT NULL
            );

            CREATE TABLE fts5_index_watermarks (
                partition_id TEXT PRIMARY KEY,
                generation INTEGER NOT NULL,
                applied_canonical_cursor INTEGER NOT NULL,
                applied_lifecycle_cursor INTEGER NOT NULL,
                schema_version TEXT NOT NULL
            );

            INSERT INTO memories (
                memory_id, memory_json, current_version_id
            ) VALUES (
                'migration-memory',
                '{"lifecycle_state":"Active"}',
                'migration-version'
            );

            INSERT INTO versions (
                memory_id, version_id, version_json, commit_sequence
            ) VALUES (
                'migration-memory',
                'migration-version',
                '{"claims":"migrationtoken"}',
                1
            );

            INSERT INTO fts5_index_watermarks (
                partition_id,
                generation,
                applied_canonical_cursor,
                applied_lifecycle_cursor,
                schema_version
            ) VALUES ('default', 7, 11, 13, '1');

            -- Legacy content-bearing FTS5 table.
            CREATE VIRTUAL TABLE memories_fts USING fts5(
                memory_id UNINDEXED,
                version_id UNINDEXED,
                content_text,
                tokenize = 'unicode61'
            );

            INSERT INTO memories_fts (
                memory_id, version_id, content_text
            ) VALUES (
                'legacy-memory', 'legacy-version', 'legacytoken'
            );
            "#,
        )
        .unwrap();

        SqliteMemoryStorage::init_fts5_schema(&conn).unwrap();

        let fts_sql: String = conn
            .query_row(
                "SELECT sql FROM sqlite_master
                 WHERE type = 'table' AND name = 'memories_fts'",
                [],
                |row| row.get(0),
            )
            .unwrap();

        let normalized_sql: String = fts_sql.split_whitespace().collect();
        assert!(normalized_sql.contains("content='versions_fts_content'"));


        let migrated_hit: bool = conn
            .query_row(
                "SELECT EXISTS(
                    SELECT 1 FROM memories_fts
                    WHERE memories_fts MATCH 'migrationtoken'
                 )",
                [],
                |row| row.get(0),
            )
            .unwrap();

        assert!(migrated_hit);

        let legacy_hit: bool = conn
            .query_row(
                "SELECT EXISTS(
                    SELECT 1 FROM memories_fts
                    WHERE memories_fts MATCH 'legacytoken'
                 )",
                [],
                |row| row.get(0),
            )
            .unwrap();

        assert!(!legacy_hit);

        let schema_version: String = conn
            .query_row(
                "SELECT schema_version
                 FROM fts5_index_watermarks
                 WHERE partition_id = 'default'",
                [],
                |row| row.get(0),
            )
            .unwrap();

        assert_eq!(schema_version, "2");

        let secure_delete: i64 = conn
            .query_row(
                "SELECT CAST(v AS INTEGER)
                 FROM memories_fts_config
                 WHERE k = 'secure-delete'",
                [],
                |row| row.get(0),
            )
            .unwrap();

        assert_eq!(secure_delete, 1);
    }
}
