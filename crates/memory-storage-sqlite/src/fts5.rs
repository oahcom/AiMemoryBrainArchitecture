use crate::authoritative_fence::CanonicalFenceTargetKind;
use crate::authority::{DAuthorityPort, SqliteDAuthority};
use crate::uow::{ActiveWriteTx, SqliteUnitOfWork};
use crate::SqliteMemoryStorage;
use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeRef};
use memory_storage::StorageError;
use rusqlite::{params, Connection, OptionalExtension};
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
        let existing_sql: Option<String> = conn
            .query_row(
                "SELECT sql FROM sqlite_master
                 WHERE type = 'table' AND name = 'memories_fts'",
                [],
                |row| row.get(0),
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)?;

        if let Some(sql) = existing_sql {
            if !sql.to_ascii_lowercase().contains("content=") {
                // The previous ordinary FTS5 table owns a private content
                // shadow table containing plaintext. Dropping it removes
                // that duplicate. Historical entries cannot be safely
                // migrated into the external-content table here; callers
                // must invoke rebuild_fts5_index after schema initialization.
                conn.execute_batch("DROP TABLE memories_fts;")
                    .map_err(|_| StorageError::TransactionUnavailable)?;
            }
        }

        conn.execute_batch(
            "CREATE TABLE IF NOT EXISTS fts5_documents (
                 doc_id INTEGER PRIMARY KEY,
                 memory_id TEXT NOT NULL,
                 version_id TEXT NOT NULL,
                 content_text TEXT NOT NULL
             );

             CREATE UNIQUE INDEX IF NOT EXISTS fts5_documents_target
             ON fts5_documents(memory_id, version_id);

             CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts
             USING fts5(
                 content_text,
                 content='fts5_documents',
                 content_rowid='doc_id',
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
        // Transitional shim: opens the unit of work, delegates the write, and
        // owns the single commit. The adapter body below never commits.
        let authority = SqliteDAuthority;
        let mut tx = SqliteUnitOfWork::begin(&mut self.connection)?;
        upsert_fts5_entry_in_tx(
            &mut tx,
            &authority,
            memory_id,
            version_id,
            content_text,
            scope,
        )?;
        tx.commit()
    }

    pub fn advance_fts5_watermark(
        &mut self,
        watermark: &IndexWatermark,
    ) -> Result<(), StorageError> {
        let mut tx = SqliteUnitOfWork::begin(&mut self.connection)?;
        advance_fts5_watermark_in_tx(&mut tx, watermark)?;
        tx.commit()
    }

    pub fn fts5_watermark(
        &self,
        partition_id: &str,
    ) -> Result<Option<IndexWatermark>, StorageError> {
        read_fts5_watermark(&self.connection, partition_id)
    }

    pub fn rebuild_fts5_index(
        &mut self,
        partition_id: &str,
        canonical_cursor: i64,
        lifecycle_cursor: i64,
    ) -> Result<(), StorageError> {
        let authority = SqliteDAuthority;
        let mut tx = SqliteUnitOfWork::begin(&mut self.connection)?;
        rebuild_fts5_index_in_tx(
            &mut tx,
            &authority,
            partition_id,
            canonical_cursor,
            lifecycle_cursor,
        )?;
        tx.commit()
    }

    pub fn erase_and_reindex(&mut self, memory_ids: &[OpaqueId]) -> Result<usize, StorageError> {
        let authority = SqliteDAuthority;
        let mut tx = SqliteUnitOfWork::begin(&mut self.connection)?;
        let erased = erase_and_reindex_in_tx(&mut tx, &authority, memory_ids)?;
        tx.commit()?;

        // T2 maintenance only: VACUUM and WAL checkpoint never run inside the
        // T1 transaction.
        // Checkpoint busy results are SQLite status values, not SQL errors.
        // The checkpoint itself must still execute successfully.
        self.connection
            .query_row("PRAGMA wal_checkpoint(TRUNCATE)", [], |row| {
                Ok((
                    row.get::<_, i64>(0)?,
                    row.get::<_, i64>(1)?,
                    row.get::<_, i64>(2)?,
                ))
            })
            .map_err(|_| StorageError::TransactionUnavailable)?;

        self.connection
            .execute_batch("VACUUM")
            .map_err(|_| StorageError::TransactionUnavailable)?;

        self.connection
            .query_row("PRAGMA wal_checkpoint(TRUNCATE)", [], |row| {
                Ok((
                    row.get::<_, i64>(0)?,
                    row.get::<_, i64>(1)?,
                    row.get::<_, i64>(2)?,
                ))
            })
            .map_err(|_| StorageError::TransactionUnavailable)?;

        Ok(erased)
    }

    pub fn fts5_indexed_match_count(&self, query: &str) -> Result<usize, StorageError> {
        self.connection
            .query_row(
                "SELECT COUNT(*) FROM memories_fts
                 WHERE memories_fts MATCH ?1",
                params![query],
                |row| row.get::<_, i64>(0),
            )
            .map(|count| count.max(0) as usize)
            .map_err(|_| StorageError::TransactionUnavailable)
    }

    pub fn search_fts5(
        &self,
        request: &Fts5SearchRequest,
        scope: &[ScopeRef],
    ) -> Result<Fts5SearchResponse, StorageError> {
        Self::validate_scope_set(scope)?;

        // D Authority, not the local Storage Fence projection, decides whether
        // a candidate is still visible.
        let authority = SqliteDAuthority;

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
            Some(watermark) => watermark.schema_version != FTS_SCHEMA_VERSION,
            None => true,
        };

        if stale && request.consistency == Fts5ConsistencyMode::Strict {
            return Err(StorageError::StaleVersion);
        }

        let limit = request.limit.clamp(1, 1000);

        let requested_scopes_json = Self::encode(&scope.to_vec())?;

        let mut stmt = self
            .connection
            .prepare(
                "SELECT d.memory_id, d.version_id, f.content_text,
                        m.memory_json, m.scope_json
                 FROM memories_fts f
                 JOIN fts5_documents d ON d.doc_id = f.rowid
                 JOIN memories m ON m.memory_id = d.memory_id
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
                              AND cf.target_id = d.memory_id)
                          OR (cf.target_kind = 'Version'
                              AND cf.target_id = d.version_id)
                   )

                   AND NOT EXISTS (
                       SELECT 1
                       FROM authoritative_canonical_fences af
                       WHERE (af.target_kind = 'Memory'
                              AND af.target_id = d.memory_id)
                          OR (af.target_kind = 'Version'
                              AND af.target_id = d.version_id)
                   )

                 LIMIT ?3",
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let rows = stmt
            .query_map(
                params![request.query, requested_scopes_json, limit as i64],
                |row| {
                    Ok((
                        row.get::<_, String>(0)?,
                        row.get::<_, String>(1)?,
                        row.get::<_, String>(2)?,
                        row.get::<_, String>(3)?,
                        row.get::<_, String>(4)?,
                    ))
                },
            )
            .map_err(|_| StorageError::InvalidSchema)?;

        let mut hits = Vec::new();

        for row in rows {
            let (memory_id, version_id, content_text, memory_json, scope_json) =
                row.map_err(|_| StorageError::TransactionUnavailable)?;

            let memory: Memory = Self::decode(&memory_json)?;

            if memory.lifecycle_state == MemoryLifecycle::Forgotten
                || authority.is_fenced(
                    &self.connection,
                    CanonicalFenceTargetKind::Memory,
                    &memory_id,
                )?
                || authority.is_fenced(
                    &self.connection,
                    CanonicalFenceTargetKind::Version,
                    &version_id,
                )?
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

    /// Lexical candidate search over canonical state.
    ///
    /// Reads canonical tables only (`memories` joined to its current
    /// `versions` row); it never touches `memories_fts`, `fts5_documents` or
    /// `fts5_index_watermarks`, so an absent, empty or stale FTS5 index cannot
    /// fail or skew this path. Query terms are split on non-alphanumeric
    /// characters and both terms and text are normalized with
    /// `str::to_lowercase`; a Memory matches when any term is a case-insensitive
    /// substring of its current Claims JSON, the same text FTS5 indexes. An
    /// empty query returns nothing, never everything, and hits are ordered by
    /// `(memory_id, version_id)` so repeated calls are stable. No BM25 or other
    /// ranking, no phrase, prefix or tokenizer semantics; `consistency` exists
    /// only for `search_fts5` signature parity and the response is always
    /// `Complete`.
    ///
    /// ponytail: one canonical scan per call; add an inverted index when a
    /// measured full scan, not speculation, becomes the bottleneck.
    pub fn search_lexical(
        &self,
        request: &Fts5SearchRequest,
        scope: &[ScopeRef],
    ) -> Result<Fts5SearchResponse, StorageError> {
        Self::validate_scope_set(scope)?;

        let authority = SqliteDAuthority;

        let terms: Vec<String> = request
            .query
            .split(|character: char| !character.is_alphanumeric())
            .filter(|term| !term.is_empty())
            .map(str::to_lowercase)
            .collect();

        if terms.is_empty() {
            return Ok(Fts5SearchResponse {
                hits: Vec::new(),
                completeness: Fts5SearchCompleteness::Complete,
            });
        }

        let limit = request.limit.clamp(1, 1000);

        let mut stmt = self
            .connection
            .prepare(
                "SELECT m.memory_id, m.memory_json, m.scope_json,
                        v.version_id, v.version_json
                 FROM memories m
                 JOIN versions v ON v.version_id = m.current_version_id",
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let rows = stmt
            .query_map([], |row| {
                Ok((
                    row.get::<_, String>(0)?,
                    row.get::<_, String>(1)?,
                    row.get::<_, String>(2)?,
                    row.get::<_, String>(3)?,
                    row.get::<_, String>(4)?,
                ))
            })
            .map_err(|_| StorageError::InvalidSchema)?;

        let mut hits = Vec::new();

        for row in rows {
            let (memory_id, memory_json, scope_json, version_id, version_json) =
                row.map_err(|_| StorageError::TransactionUnavailable)?;

            let memory: Memory = Self::decode(&memory_json)?;

            if memory.lifecycle_state == MemoryLifecycle::Forgotten
                || authority.is_fenced(
                    &self.connection,
                    CanonicalFenceTargetKind::Memory,
                    &memory_id,
                )?
                || authority.is_fenced(
                    &self.connection,
                    CanonicalFenceTargetKind::Version,
                    &version_id,
                )?
            {
                continue;
            }

            if Self::scope_allowed(&scope_json, scope).is_err() {
                continue;
            }

            let version: MemoryVersion = Self::decode(&version_json)?;
            let content_text =
                serde_json::to_string(&version.claims).map_err(|_| StorageError::InvalidSchema)?;
            let normalized = content_text.to_lowercase();

            if !terms.iter().any(|term| normalized.contains(term)) {
                continue;
            }

            hits.push(Fts5SearchHit {
                memory_id,
                version_id,
                content_text,
            });
        }

        hits.sort_by(|left, right| {
            left.memory_id
                .cmp(&right.memory_id)
                .then_with(|| left.version_id.cmp(&right.version_id))
        });
        hits.truncate(limit);

        Ok(Fts5SearchResponse {
            hits,
            completeness: Fts5SearchCompleteness::Complete,
        })
    }
}

fn deny_if_d_fenced(
    authority: &dyn DAuthorityPort,
    connection: &Connection,
    target_kind: CanonicalFenceTargetKind,
    target_id: &str,
) -> Result<(), StorageError> {
    if authority.is_fenced(connection, target_kind, target_id)? {
        return Err(StorageError::Forgotten);
    }
    Ok(())
}

fn validate_watermark(watermark: &IndexWatermark) -> Result<(), StorageError> {
    if watermark.generation < 0
        || watermark.applied_canonical_cursor < 0
        || watermark.applied_lifecycle_cursor < 0
        || watermark.schema_version != FTS_SCHEMA_VERSION
    {
        return Err(StorageError::InvalidSchema);
    }
    Ok(())
}

fn read_fts5_watermark(
    connection: &Connection,
    partition_id: &str,
) -> Result<Option<IndexWatermark>, StorageError> {
    connection
        .query_row(
            "SELECT partition_id, generation,
                    applied_canonical_cursor, applied_lifecycle_cursor,
                    schema_version
             FROM fts5_index_watermarks WHERE partition_id = ?1",
            params![partition_id],
            |row| {
                Ok(IndexWatermark {
                    partition_id: row.get(0)?,
                    generation: row.get(1)?,
                    applied_canonical_cursor: row.get(2)?,
                    applied_lifecycle_cursor: row.get(3)?,
                    schema_version: row.get(4)?,
                })
            },
        )
        .optional()
        .map_err(|_| StorageError::TransactionUnavailable)
}

/// FTS5 upsert inside the caller's single `ActiveWriteTx`.
///
/// The D Authority verdict comes from `authority`, never from the local
/// `canonical_forget_fences` projection.
pub fn upsert_fts5_entry_in_tx(
    tx: &mut ActiveWriteTx<'_>,
    authority: &dyn DAuthorityPort,
    memory_id: &str,
    version_id: &str,
    content_text: &str,
    scope: &[ScopeRef],
) -> Result<(), StorageError> {
    SqliteMemoryStorage::validate_scope_set(scope)?;

    let connection = tx.connection();

    deny_if_d_fenced(
        authority,
        connection,
        CanonicalFenceTargetKind::Memory,
        memory_id,
    )?;
    deny_if_d_fenced(
        authority,
        connection,
        CanonicalFenceTargetKind::Version,
        version_id,
    )?;

    let memory_json: String = connection
        .query_row(
            "SELECT memory_json FROM memories WHERE memory_id = ?1",
            params![memory_id],
            |row| row.get(0),
        )
        .map_err(|_| StorageError::NotFoundOrNotVisible)?;

    let memory: Memory = SqliteMemoryStorage::decode(&memory_json)?;

    if memory.lifecycle_state == MemoryLifecycle::Forgotten {
        return Err(StorageError::Forgotten);
    }

    SqliteMemoryStorage::scope_allowed(&SqliteMemoryStorage::encode(&memory.scope_refs)?, scope)?;

    let old: Option<(i64, String)> = connection
        .query_row(
            "SELECT doc_id, content_text
             FROM fts5_documents
             WHERE memory_id = ?1 AND version_id = ?2",
            params![memory_id, version_id],
            |row| Ok((row.get(0)?, row.get(1)?)),
        )
        .optional()
        .map_err(|_| StorageError::TransactionUnavailable)?;

    match old {
        Some((doc_id, old_text)) => {
            if old_text != content_text {
                connection
                    .execute(
                        "INSERT INTO memories_fts(memories_fts, rowid, content_text)
                         VALUES ('delete', ?1, ?2)",
                        params![doc_id, old_text],
                    )
                    .map_err(|_| StorageError::TransactionUnavailable)?;

                connection
                    .execute(
                        "UPDATE fts5_documents
                         SET content_text = ?1
                         WHERE doc_id = ?2",
                        params![content_text, doc_id],
                    )
                    .map_err(|_| StorageError::TransactionUnavailable)?;

                connection
                    .execute(
                        "INSERT INTO memories_fts(rowid, content_text)
                         VALUES (?1, ?2)",
                        params![doc_id, content_text],
                    )
                    .map_err(|_| StorageError::TransactionUnavailable)?;
            }
        }
        None => {
            connection
                .execute(
                    "INSERT INTO fts5_documents
                     (memory_id, version_id, content_text)
                     VALUES (?1, ?2, ?3)",
                    params![memory_id, version_id, content_text],
                )
                .map_err(|_| StorageError::TransactionUnavailable)?;

            let doc_id = connection.last_insert_rowid();

            connection
                .execute(
                    "INSERT INTO memories_fts(rowid, content_text)
                     VALUES (?1, ?2)",
                    params![doc_id, content_text],
                )
                .map_err(|_| StorageError::TransactionUnavailable)?;
        }
    }

    Ok(())
}

/// Watermark advance inside the caller's single `ActiveWriteTx`.
pub fn advance_fts5_watermark_in_tx(
    tx: &mut ActiveWriteTx<'_>,
    watermark: &IndexWatermark,
) -> Result<(), StorageError> {
    validate_watermark(watermark)?;

    let connection = tx.connection();

    let old: Option<(i64, i64, i64)> = connection
        .query_row(
            "SELECT generation, applied_canonical_cursor,
                    applied_lifecycle_cursor
             FROM fts5_index_watermarks WHERE partition_id = ?1",
            params![watermark.partition_id],
            |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)),
        )
        .optional()
        .map_err(|_| StorageError::TransactionUnavailable)?;

    if let Some((generation, canonical, lifecycle)) = old {
        if watermark.generation < generation
            || watermark.applied_canonical_cursor < canonical
            || watermark.applied_lifecycle_cursor < lifecycle
        {
            return Err(StorageError::StaleVersion);
        }
    }

    connection
        .execute(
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

    Ok(())
}

/// Full rebuild plus watermark advance inside the caller's single
/// `ActiveWriteTx`.
pub fn rebuild_fts5_index_in_tx(
    tx: &mut ActiveWriteTx<'_>,
    authority: &dyn DAuthorityPort,
    partition_id: &str,
    canonical_cursor: i64,
    lifecycle_cursor: i64,
) -> Result<(), StorageError> {
    if canonical_cursor < 0 || lifecycle_cursor < 0 {
        return Err(StorageError::InvalidSchema);
    }

    let connection = tx.connection();

    connection
        .execute("DELETE FROM fts5_documents", [])
        .map_err(|_| StorageError::TransactionUnavailable)?;

    let mut entries = Vec::new();

    {
        let mut stmt = connection
            .prepare("SELECT memory_id, scope_json, memory_json FROM memories")
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let rows = stmt
            .query_map([], |row| {
                Ok((
                    row.get::<_, String>(0)?,
                    row.get::<_, String>(1)?,
                    row.get::<_, String>(2)?,
                ))
            })
            .map_err(|_| StorageError::TransactionUnavailable)?;

        for row in rows {
            let (id, scope_json, memory_json) =
                row.map_err(|_| StorageError::TransactionUnavailable)?;

            let memory: Memory = SqliteMemoryStorage::decode(&memory_json)?;

            if memory.lifecycle_state == MemoryLifecycle::Forgotten
                || authority.is_fenced(connection, CanonicalFenceTargetKind::Memory, &id)?
            {
                continue;
            }

            let version_id = match memory.current_version_id.as_ref() {
                Some(id) => id.as_str().to_owned(),
                None => continue,
            };

            if authority.is_fenced(connection, CanonicalFenceTargetKind::Version, &version_id)? {
                continue;
            }

            let version_json: Option<String> = connection
                .query_row(
                    "SELECT version_json FROM versions
                     WHERE memory_id = ?1 AND version_id = ?2",
                    params![id, version_id],
                    |row| row.get(0),
                )
                .optional()
                .map_err(|_| StorageError::TransactionUnavailable)?;

            if let Some(json) = version_json {
                let version: MemoryVersion = SqliteMemoryStorage::decode(&json)?;
                let content = serde_json::to_string(&version.claims)
                    .map_err(|_| StorageError::InvalidSchema)?;

                entries.push((id, version_id, content));
            }

            let _ = scope_json;
        }
    }

    for (memory_id, version_id, content_text) in entries {
        connection
            .execute(
                "INSERT INTO fts5_documents
                 (memory_id, version_id, content_text)
                 VALUES (?1, ?2, ?3)",
                params![memory_id, version_id, content_text],
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;
    }

    connection
        .execute(
            "INSERT INTO memories_fts(memories_fts) VALUES ('rebuild')",
            [],
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;

    let generation = read_fts5_watermark(connection, partition_id)?
        .map(|watermark| watermark.generation.saturating_add(1))
        .unwrap_or(1);

    advance_fts5_watermark_in_tx(
        tx,
        &IndexWatermark {
            partition_id: partition_id.to_owned(),
            generation,
            applied_canonical_cursor: canonical_cursor,
            applied_lifecycle_cursor: lifecycle_cursor,
            schema_version: FTS_SCHEMA_VERSION.to_owned(),
        },
    )
}

/// Erase the FTS documents of forgotten or fenced memories inside the
/// caller's single `ActiveWriteTx`. Physical maintenance stays outside.
pub fn erase_and_reindex_in_tx(
    tx: &mut ActiveWriteTx<'_>,
    authority: &dyn DAuthorityPort,
    memory_ids: &[OpaqueId],
) -> Result<usize, StorageError> {
    let connection = tx.connection();
    let mut erased = 0usize;

    for memory_id in memory_ids {
        let id = memory_id.as_str();

        let memory_json: Option<String> = connection
            .query_row(
                "SELECT memory_json FROM memories WHERE memory_id = ?1",
                params![id],
                |row| row.get(0),
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let forgotten = match memory_json {
            Some(json) => {
                let memory: Memory = SqliteMemoryStorage::decode(&json)?;
                memory.lifecycle_state == MemoryLifecycle::Forgotten
            }
            None => false,
        };

        let fenced = authority.is_fenced(connection, CanonicalFenceTargetKind::Memory, id)?;

        if !forgotten && !fenced {
            continue;
        }

        let documents: Vec<(i64, String)> = {
            let mut stmt = connection
                .prepare(
                    "SELECT doc_id, content_text
                     FROM fts5_documents
                     WHERE memory_id = ?1",
                )
                .map_err(|_| StorageError::TransactionUnavailable)?;

            let rows = stmt
                .query_map(params![id], |row| {
                    Ok((row.get::<_, i64>(0)?, row.get::<_, String>(1)?))
                })
                .map_err(|_| StorageError::TransactionUnavailable)?;

            rows.collect::<Result<Vec<_>, _>>()
                .map_err(|_| StorageError::TransactionUnavailable)?
        };

        for (doc_id, content_text) in &documents {
            connection
                .execute(
                    "INSERT INTO memories_fts(memories_fts, rowid, content_text)
                     VALUES ('delete', ?1, ?2)",
                    params![doc_id, content_text],
                )
                .map_err(|_| StorageError::TransactionUnavailable)?;
        }

        connection
            .execute(
                "DELETE FROM fts5_documents WHERE memory_id = ?1",
                params![id],
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;

        erased = erased.saturating_add(documents.len());
    }

    connection
        .execute(
            "INSERT INTO memories_fts(memories_fts) VALUES ('optimize')",
            [],
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;

    Ok(erased)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::authoritative_fence::{AuthoritativeCanonicalFence, CanonicalFenceTargetKind};
    use memory_domain::{
        Claim, EpistemicStatus, Memory, MemoryLifecycle, OpaqueId, ScopeKind, ScopeRef,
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
        let _ = db.create_memory(memory, scopes);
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
        let scope = scope("a");
        let result = search(
            &db,
            "p",
            "anything",
            &[scope],
            Fts5ConsistencyMode::NonStrict,
        )
        .unwrap();
        assert!(result.hits.is_empty());
    }

    #[test]
    fn f_tc_02_insert_and_search() {
        let mut db = storage();
        let scope = scope("a");
        insert(
            &mut db,
            "m1",
            "unique searchable memory",
            std::slice::from_ref(&scope),
        )
        .unwrap();
        let result = search(
            &db,
            "p",
            "searchable",
            &[scope],
            Fts5ConsistencyMode::NonStrict,
        )
        .unwrap();
        assert!(!result.hits.is_empty());
    }

    #[test]
    fn f_tc_03_strict_requires_watermark() {
        let db = storage();
        let scope = scope("a");
        assert!(search(&db, "p", "anything", &[scope], Fts5ConsistencyMode::Strict).is_err());
    }

    #[test]
    fn f_tc_04_non_strict_without_watermark() {
        let mut db = storage();
        let scope = scope("a");
        insert(
            &mut db,
            "m1",
            "partial searchable content",
            std::slice::from_ref(&scope),
        )
        .unwrap();
        let result = search(
            &db,
            "p",
            "searchable",
            &[scope],
            Fts5ConsistencyMode::NonStrict,
        )
        .unwrap();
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
        let watermark = db.fts5_watermark("p").unwrap().unwrap();
        assert_eq!(watermark.applied_canonical_cursor, 15);
        assert_eq!(watermark.applied_lifecycle_cursor, 7);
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
        let scope = scope("a");
        insert(
            &mut db,
            "m1",
            "fenced content",
            std::slice::from_ref(&scope),
        )
        .unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), std::slice::from_ref(&scope))
            .unwrap();
        let result = search(&db, "p", "fenced", &[scope], Fts5ConsistencyMode::NonStrict).unwrap();
        assert!(result.hits.is_empty());
    }

    #[test]
    fn sc_07_fence_suppresses_during_retrieval() {
        let mut db = storage();
        let scope = scope("a");
        insert(
            &mut db,
            "m1",
            "repeated fenced content",
            std::slice::from_ref(&scope),
        )
        .unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), std::slice::from_ref(&scope))
            .unwrap();
        for _ in 0..3 {
            let result = search(
                &db,
                "p",
                "repeated",
                std::slice::from_ref(&scope),
                Fts5ConsistencyMode::NonStrict,
            )
            .unwrap();
            assert!(result.hits.is_empty());
        }
    }

    #[test]
    fn sc_08_fence_suppresses_after_retrieval() {
        let mut db = storage();
        let scope = scope("a");
        insert(
            &mut db,
            "m1",
            "durable fence content",
            std::slice::from_ref(&scope),
        )
        .unwrap();
        let _ = search(
            &db,
            "p",
            "durable",
            std::slice::from_ref(&scope),
            Fts5ConsistencyMode::NonStrict,
        )
        .unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), std::slice::from_ref(&scope))
            .unwrap();
        let result = search(
            &db,
            "p",
            "durable",
            &[scope],
            Fts5ConsistencyMode::NonStrict,
        )
        .unwrap();
        assert!(result.hits.is_empty());
    }

    #[test]
    fn sc_09_late_projection_rejected() {
        let mut db = storage();
        let scope = scope("a");
        insert(
            &mut db,
            "m1",
            "initial content",
            std::slice::from_ref(&scope),
        )
        .unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), std::slice::from_ref(&scope))
            .unwrap();
        assert!(matches!(
            db.upsert_fts5_entry("m1", "v-m1-late", "late projection", &[scope]),
            Err(StorageError::Forgotten)
        ));
    }

    #[test]
    fn sc_10_rebuild_excludes_fenced_entries() {
        let mut db = storage();
        let scope = scope("a");
        insert(
            &mut db,
            "m1",
            "fenced rebuild content",
            std::slice::from_ref(&scope),
        )
        .unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), std::slice::from_ref(&scope))
            .unwrap();
        db.rebuild_fts5_index("p", 20, 10).unwrap();
        let result = search(
            &db,
            "p",
            "rebuild",
            &[scope],
            Fts5ConsistencyMode::NonStrict,
        )
        .unwrap();
        assert!(result.hits.is_empty());
    }

    #[test]
    fn sc_11_rebuild_excludes_forgotten() {
        let mut db = storage();
        let scope = scope("a");
        insert(
            &mut db,
            "m1",
            "forgotten rebuild content",
            std::slice::from_ref(&scope),
        )
        .unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), std::slice::from_ref(&scope))
            .unwrap();
        db.rebuild_fts5_index("p", 20, 10).unwrap();
        assert!(search(
            &db,
            "p",
            "forgotten",
            &[scope],
            Fts5ConsistencyMode::NonStrict
        )
        .unwrap()
        .hits
        .is_empty());
    }

    #[test]
    fn sc_12_fence_generation_anti_rollback() {
        let mut db = storage();
        let scope = scope("a");
        insert(&mut db, "m1", "content", std::slice::from_ref(&scope)).unwrap();
        insert(&mut db, "m2", "content2", std::slice::from_ref(&scope)).unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 2, 20), std::slice::from_ref(&scope))
            .unwrap();
        assert!(db
            .apply_authoritative_forget_fence(&fence("m2", 1, 10), &[scope])
            .is_err());
    }

    #[test]
    fn sc_13_authority_watermarks() {
        let mut db = storage();
        let scope = scope("a");
        insert(&mut db, "m1", "content", std::slice::from_ref(&scope)).unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), &[scope])
            .unwrap();
        let watermarks = db.canonical_authority_watermarks().unwrap();
        assert_eq!(watermarks.max_d_fence_generation, 1);
    }

    #[test]
    fn sc_14_unrelated_memory_survives_fence() {
        let mut db = storage();
        let scope = scope("a");
        insert(
            &mut db,
            "m1",
            "target content",
            std::slice::from_ref(&scope),
        )
        .unwrap();
        insert(
            &mut db,
            "m2",
            "unrelated content",
            std::slice::from_ref(&scope),
        )
        .unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), std::slice::from_ref(&scope))
            .unwrap();
        let result = search(
            &db,
            "p",
            "unrelated",
            &[scope],
            Fts5ConsistencyMode::NonStrict,
        )
        .unwrap();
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
        let scope = scope("a");
        insert(&mut db, "m1", "private content", &[scope]).unwrap();
        assert!(search(&db, "p", "private", &[], Fts5ConsistencyMode::NonStrict).is_err());
    }

    #[test]
    fn sc_17_strict_after_catchup() {
        let mut db = storage();
        let scope = scope("a");
        insert(
            &mut db,
            "m1",
            "complete searchable content",
            std::slice::from_ref(&scope),
        )
        .unwrap();
        db.advance_fts5_watermark(&watermark("p", 1, 10, 10))
            .unwrap();
        let result = search(
            &db,
            "p",
            "searchable",
            &[scope],
            Fts5ConsistencyMode::Strict,
        )
        .unwrap();
        assert_eq!(result.completeness, Fts5SearchCompleteness::Complete);
    }

    #[test]
    fn sc_18_non_strict_after_fence() {
        let mut db = storage();
        let scope = scope("a");
        insert(
            &mut db,
            "m1",
            "fenced partial content",
            std::slice::from_ref(&scope),
        )
        .unwrap();
        db.apply_authoritative_forget_fence(&fence("m1", 1, 10), std::slice::from_ref(&scope))
            .unwrap();
        let result = search(
            &db,
            "p",
            "partial",
            &[scope],
            Fts5ConsistencyMode::NonStrict,
        )
        .unwrap();
        assert!(result.hits.is_empty());
    }

    // P0 regression: a CanonicalCommitCursor must never be compared
    // numerically against a Forget Fence generation.
    #[test]
    fn idx_01_cursor_not_compared_to_fence_generation() {
        let mut db = storage();
        let scope = scope("idx-01");

        insert(
            &mut db,
            "idx01-target",
            "idx01 searchable target",
            std::slice::from_ref(&scope),
        )
        .unwrap();

        insert(
            &mut db,
            "idx01-fence-marker",
            "idx01 fence marker",
            std::slice::from_ref(&scope),
        )
        .unwrap();

        db.apply_authoritative_forget_fence(
            &fence("idx01-fence-marker", 100, 200),
            std::slice::from_ref(&scope),
        )
        .unwrap();

        db.advance_fts5_watermark(&watermark("p", 1, 10, 1))
            .unwrap();

        let result = search(
            &db,
            "p",
            "searchable",
            std::slice::from_ref(&scope),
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
        let scope = scope("idx-02");

        insert(
            &mut db,
            "idx02-target",
            "idx02 searchable target",
            std::slice::from_ref(&scope),
        )
        .unwrap();

        insert(
            &mut db,
            "idx02-fence-marker",
            "idx02 fence marker",
            std::slice::from_ref(&scope),
        )
        .unwrap();

        let mut marker_fence = fence("idx02-fence-marker", 1, 10);
        marker_fence.i_permission_epoch = 100;

        db.apply_authoritative_forget_fence(&marker_fence, std::slice::from_ref(&scope))
            .unwrap();

        db.advance_fts5_watermark(&watermark("p", 1, 10, 1))
            .unwrap();

        let result = search(
            &db,
            "p",
            "searchable",
            std::slice::from_ref(&scope),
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

        let mut request = request("p", "scopelimittoken", Fts5ConsistencyMode::NonStrict);
        request.limit = 1;

        let result = db
            .search_fts5(&request, std::slice::from_ref(&in_scope))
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

    // search_lexical: the production default.

    /// Persist one Memory plus its canonical current version. No FTS5 write,
    /// no rebuild, no watermark: the FTS5 index stays entirely empty.
    fn canonical_entry(
        db: &mut SqliteMemoryStorage,
        mem_id: &str,
        version_id: &str,
        object_value: &str,
        scopes: &[ScopeRef],
    ) {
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
        db.create_memory(memory, scopes).unwrap();

        let version = MemoryVersion {
            memory_version_id: id(version_id),
            memory_id: id(mem_id),
            version_number: 1,
            parent_version_id: None,
            created_at: "2026-12-01T00:00:00Z".into(),
            author_kind: "test".into(),
            change_reason: "lexical fixture".into(),
            claims: vec![Claim {
                claim_id: id(&format!("claim-{version_id}")),
                subject_ref: id("subject"),
                predicate: "contains".into(),
                object_value: object_value.into(),
                polarity: "affirm".into(),
                epistemic_status: EpistemicStatus::Observed,
                confidence: None,
                temporal_ref: None,
                asserted_at: "2026-12-01T00:00:00Z".into(),
                scope_refs: scopes.to_vec(),
                qualifiers: vec![],
                evidence_refs: vec![],
            }],
            entity_refs: vec![],
            relation_refs: vec![],
            source_refs: vec![],
            provenance_refs: vec![],
            content_digest: format!("digest-{version_id}"),
            schema_version: "1".into(),
        };

        db.commit_version(
            CommitRequest {
                memory_id: id(mem_id),
                expected_current_version: None,
                new_version: version,
                idempotency_key: format!("op-{version_id}"),
                request_digest: format!("req-{version_id}"),
            },
            scopes,
        )
        .unwrap();
    }

    fn lexical_hits(db: &SqliteMemoryStorage, query: &str, scopes: &[ScopeRef]) -> String {
        db.search_lexical(&request("p", query, Fts5ConsistencyMode::Strict), scopes)
            .unwrap()
            .hits
            .iter()
            .map(|hit| hit.memory_id.as_str())
            .collect::<Vec<_>>()
            .join(",")
    }

    #[test]
    fn lexical_search_does_not_touch_fts5_tables() {
        let mut db = storage();
        let sc = [scope("a")];
        canonical_entry(&mut db, "m1", "v-m1", "lexical needle", &sc);

        // Any lexical read of the virtual table would now fail.
        db.connection
            .execute_batch("DROP TABLE memories_fts")
            .unwrap();
        assert_eq!(lexical_hits(&db, "needle", &sc), "m1");
        assert!(db
            .search_fts5(&request("p", "needle", Fts5ConsistencyMode::NonStrict), &sc)
            .is_err());
        assert!(db.fts5_watermark("p").unwrap().is_none());
    }

    #[test]
    fn lexical_search_normalizes_case_and_unicode() {
        let mut db = storage();
        let sc = [scope("a")];
        canonical_entry(
            &mut db,
            "m1",
            "v-m1",
            "\u{c4}PFEL with a Hidden Needle",
            &sc,
        );

        // Case-insensitive substring, Unicode lowercase, and any-term matching.
        for query in [
            "needle",
            "NEEDLE",
            "nEeDlE",
            "\u{e4}pfel",
            "\u{c4}PFEL",
            "hidden needle",
        ] {
            assert_eq!(lexical_hits(&db, query, &sc), "m1", "{query}");
        }
        assert_eq!(lexical_hits(&db, "apfel", &sc), "");
    }

    #[test]
    fn lexical_search_empty_or_unmatched_query_returns_empty() {
        let mut db = storage();
        let sc = [scope("a")];
        canonical_entry(&mut db, "m1", "v-m1", "any content", &sc);

        for query in ["", "   ", "\t\n", "absent-token"] {
            assert_eq!(lexical_hits(&db, query, &sc), "", "{query:?}");
        }
    }

    #[test]
    fn lexical_search_ordering_is_deterministic() {
        let mut db = storage();
        let sc = [scope("a")];
        for mem_id in ["m3", "m1", "m4", "m2"] {
            let version_id = format!("v-{mem_id}");
            canonical_entry(&mut db, mem_id, &version_id, "shared needle", &sc);
        }

        // Ties break on the canonical identifier, not SQLite row order.
        for _ in 0..5 {
            assert_eq!(lexical_hits(&db, "needle", &sc), "m1,m2,m3,m4");
        }

        let mut limited = request("p", "needle", Fts5ConsistencyMode::Strict);
        limited.limit = 2;
        let hits = db.search_lexical(&limited, &sc).unwrap().hits;
        assert_eq!(
            hits.iter()
                .map(|hit| hit.memory_id.as_str())
                .collect::<Vec<_>>(),
            ["m1", "m2"]
        );
    }
}
