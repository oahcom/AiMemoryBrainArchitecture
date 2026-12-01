use crate::SqliteMemoryStorage;
use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, ScopeRef};
use memory_storage::StorageError;
use rusqlite::{params, Connection, OptionalExtension, TransactionBehavior};
use serde::{Deserialize, Serialize};

const FTS_SCHEMA_VERSION: &str = "1";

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
        conn.execute_batch(
            "CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts
             USING fts5(
                 memory_id UNINDEXED,
                 version_id UNINDEXED,
                 content_text,
                 tokenize='unicode61'
             );

             CREATE TABLE IF NOT EXISTS fts5_index_watermarks (
                 partition_id TEXT PRIMARY KEY,
                 generation INTEGER NOT NULL,
                 applied_canonical_cursor INTEGER NOT NULL,
                 applied_lifecycle_cursor INTEGER NOT NULL,
                 schema_version TEXT NOT NULL
             );",
        )
        .map_err(|_| StorageError::TransactionUnavailable)
    }

    pub fn upsert_fts5_entry(
        &mut self,
        memory_id: &str,
        version_id: &str,
        content_text: &str,
        scope: &[ScopeRef],
    ) -> Result<(), StorageError> {
        Self::validate_scope_set(scope)?;

        let conn = &mut self.connection;
        let tx = conn
            .transaction_with_behavior(TransactionBehavior::Immediate)
            .map_err(|_| StorageError::TransactionUnavailable)?;

        if Self::is_fenced(&tx, "Memory", memory_id)?
            || Self::is_fenced(&tx, "Version", version_id)?
        {
            return Err(StorageError::Forgotten);
        }

        let memory_json: String = tx
            .query_row(
                "SELECT memory_json FROM memories WHERE memory_id = ?1",
                params![memory_id],
                |r| r.get(0),
            )
            .map_err(|_| StorageError::NotFoundOrNotVisible)?;

        let memory: Memory = Self::decode(&memory_json)?;

        if memory.lifecycle_state == MemoryLifecycle::Forgotten {
            return Err(StorageError::Forgotten);
        }

        Self::scope_allowed(&Self::encode(&memory.scope_refs)?, scope)?;

        tx.execute(
            "INSERT INTO memories_fts(memory_id, version_id, content_text)
             VALUES (?1, ?2, ?3)",
            params![memory_id, version_id, content_text],
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;

        tx.commit()
            .map_err(|_| StorageError::TransactionUnavailable)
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

        tx.execute("DELETE FROM memories_fts", [])
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let mut stmt = tx
            .prepare("SELECT memory_id, scope_json, memory_json FROM memories")
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let rows = stmt
            .query_map([], |r| {
                Ok((
                    r.get::<_, String>(0)?,
                    r.get::<_, String>(1)?,
                    r.get::<_, String>(2)?,
                ))
            })
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let mut entries = Vec::new();

        for row in rows {
            let (id, scope_json, memory_json) =
                row.map_err(|_| StorageError::TransactionUnavailable)?;

            let memory: Memory = Self::decode(&memory_json)?;

            if memory.lifecycle_state == MemoryLifecycle::Forgotten
                || Self::is_fenced(&tx, "Memory", &id)?
            {
                continue;
            }

            let version_id = match memory.current_version_id.as_ref() {
                Some(id) => id.as_str().to_owned(),
                None => continue,
            };

            if Self::is_fenced(&tx, "Version", &version_id)? {
                continue;
            }

            let version_json: Option<String> = tx
                .query_row(
                    "SELECT version_json FROM versions
                     WHERE memory_id = ?1 AND version_id = ?2",
                    params![id, version_id],
                    |r| r.get(0),
                )
                .optional()
                .map_err(|_| StorageError::TransactionUnavailable)?;

            if let Some(json) = version_json {
                let version: MemoryVersion = Self::decode(&json)?;
                let text = serde_json::to_string(&version.claims)
                    .map_err(|_| StorageError::InvalidSchema)?;

                entries.push((id, version_id, text));
            }

            let _ = scope_json;
        }

        drop(stmt);

        for (id, version_id, content) in entries {
            tx.execute(
                "INSERT INTO memories_fts
                 (memory_id, version_id, content_text)
                 VALUES (?1, ?2, ?3)",
                params![id, version_id, content],
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;
        }

        tx.commit()
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let generation = self
            .fts5_watermark(partition_id)?
            .map(|w| w.generation.saturating_add(1))
            .unwrap_or(1);

        self.advance_fts5_watermark(&IndexWatermark {
            partition_id: partition_id.to_owned(),
            generation,
            applied_canonical_cursor: canonical_cursor,
            applied_lifecycle_cursor: lifecycle_cursor,
            schema_version: FTS_SCHEMA_VERSION.to_owned(),
        })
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
    use memory_domain::{Memory, MemoryLifecycle, OpaqueId, ScopeKind, ScopeRef};
    use memory_storage::MemoryStorage;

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

    fn insert(
        db: &mut SqliteMemoryStorage,
        mem_id: &str,
        content: &str,
        scopes: &[ScopeRef],
    ) -> Result<(), StorageError> {
        let m = Memory {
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
        let _ = db.create_memory(m, scopes);
        db.upsert_fts5_entry(mem_id, &format!("v-{mem_id}"), content, scopes)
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
        for _ in 0..3 {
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
        insert(&mut db, "m1", "initial content", std::slice::from_ref(&s)).unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), std::slice::from_ref(&s))
            .unwrap();
        assert!(matches!(
            db.upsert_fts5_entry("m1", "v-m1-late", "late projection", &[s]),
            Err(StorageError::Forgotten)
        ));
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

        db.apply_authoritative_forget_fence(
            &marker_fence,
            std::slice::from_ref(&s),
        )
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

        let mut req = request(
            "p",
            "scopelimittoken",
            Fts5ConsistencyMode::NonStrict,
        );
        req.limit = 1;

        let result = db
            .search_fts5(&req, std::slice::from_ref(&in_scope))
            .unwrap();

        assert_eq!(result.hits.len(), 1);
        for memory_id in ["in-scope-memory"] {
            assert!(
                result.hits.iter().any(|hit| hit.memory_id == memory_id),
                "expected in-scope candidate {memory_id} to survive LIMIT"
            );
        }
        assert!(
            result
                .hits
                .iter()
                .all(|hit| hit.memory_id != "out-of-scope-memory"),
            "out-of-scope candidates must be excluded before LIMIT"
        );
    }
}
