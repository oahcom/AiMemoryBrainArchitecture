//! SQLite implementation of the backend-neutral lexical retrieval port.
//!
//! Lexical matching is delegated to the existing FTS5 adapter. This module
//! adds the canonical current-version check that the FTS5 query does not
//! currently perform.

use crate::fts5::{Fts5ConsistencyMode, Fts5SearchRequest};
use crate::SqliteMemoryStorage;
use memory_domain::{OpaqueId, ScopeRef};
use memory_storage::{LexicalSearch, LexicalSearchHit, LexicalSearchRequest, StorageError};
use rusqlite::{params, OptionalExtension};

/// The lexical port has no partition field. Use one deterministic partition
/// for this adapter until partition selection is part of the backend-neutral
/// request contract.
const LEXICAL_SEARCH_PARTITION_ID: &str = "lexical-search-default";

impl LexicalSearch for SqliteMemoryStorage {
    fn search_lexical(
        &self,
        request: &LexicalSearchRequest,
        scope: &[ScopeRef],
    ) -> Result<Vec<LexicalSearchHit>, StorageError> {
        if request.query.trim().is_empty() {
            return Err(StorageError::InvalidSchema);
        }

        // Validate before delegating, including for an empty candidate set.
        Self::validate_scope_set(scope)?;

        // FTS5 applies scope, lifecycle and SQL-level Forget-fence predicates
        // before its LIMIT. Fetch its largest supported candidate window so
        // the canonical current-version check below can precede this port's
        // requested result limit.
        //
        // NonStrict is intentional: the backend-neutral request has no
        // consistency selector, while the existing FTS5 adapter treats a
        // missing watermark as stale and rejects it in Strict mode.
        let response = self.search_fts5(
            &Fts5SearchRequest {
                partition_id: LEXICAL_SEARCH_PARTITION_ID.to_owned(),
                query: request.query.clone(),
                limit: 1000,
                consistency: Fts5ConsistencyMode::NonStrict,
            },
            scope,
        )?;

        let mut visible_hits = Vec::with_capacity(response.hits.len());

        for hit in response.hits {
            let memory_id =
                OpaqueId::new(hit.memory_id.clone()).map_err(|_| StorageError::InvalidSchema)?;
            let version_id =
                OpaqueId::new(hit.version_id.clone()).map_err(|_| StorageError::InvalidSchema)?;

            // Use the existing canonical and authoritative Forget-fence
            // enforcement path. A fence on either the memory or this
            // version suppresses the candidate.
            match Self::ensure_not_forgotten(&self.connection, &memory_id, Some(&version_id), None)
            {
                Ok(()) => {}
                Err(StorageError::Forgotten) => continue,
                Err(error) => return Err(error),
            }

            // FTS5's SQL does not currently constrain indexed rows to the
            // memory's current_version_id. Check the canonical row before
            // accepting a hit so superseded indexed versions cannot escape.
            let current: Option<(Option<String>, String)> = self
                .connection
                .query_row(
                    "SELECT current_version_id, scope_json
                     FROM memories
                     WHERE memory_id = ?1",
                    params![hit.memory_id],
                    |row| Ok((row.get(0)?, row.get(1)?)),
                )
                .optional()
                .map_err(|_| StorageError::TransactionUnavailable)?;

            let Some((Some(current_version_id), stored_scope_json)) = current else {
                continue;
            };

            if current_version_id != hit.version_id {
                continue;
            }

            // Defense in depth: do not disclose a candidate unless its
            // canonical stored scope intersects the caller's complete scope.
            match Self::scope_allowed(&stored_scope_json, scope) {
                Ok(()) => {}
                Err(StorageError::ScopeMismatch) => continue,
                Err(error) => return Err(error),
            }

            visible_hits.push(LexicalSearchHit {
                memory_id: hit.memory_id,
                version_id: hit.version_id,
                content_text: hit.content_text,
            });

            if visible_hits.len() >= request.limit.clamp(1, 1000) {
                break;
            }
        }

        Ok(visible_hits)
    }
}
