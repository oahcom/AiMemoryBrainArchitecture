use memory_domain::{Memory, MemoryLifecycle, ScopeRef};
use memory_storage::{AuthoritativeForgetPort, StorageError};
use rusqlite::{params, Connection, OptionalExtension, TransactionBehavior};

/// Canonical definition lives in `memory-domain`; this path is kept as a
/// re-export so existing callers keep the same type identity.
pub use memory_domain::CanonicalFenceTargetKind;
/// Canonical definitions live in `memory-storage`; this path is kept as a
/// re-export so existing callers keep the same type identity.
pub use memory_storage::{AuthoritativeCanonicalFence, CanonicalAuthorityWatermarks};

impl super::SqliteMemoryStorage {
    pub fn init_authoritative_fence_schema(connection: &Connection) -> Result<(), StorageError> {
        connection
            .execute_batch(
                "CREATE TABLE IF NOT EXISTS authoritative_canonical_fences (
                    target_kind TEXT NOT NULL CHECK(target_kind IN ('Memory','Version')),
                    target_id TEXT NOT NULL,
                    d_fence_generation INTEGER NOT NULL CHECK(d_fence_generation > 0),
                    d_commit_cursor INTEGER NOT NULL CHECK(d_commit_cursor >= 0),
                    i_permission_epoch INTEGER NOT NULL CHECK(i_permission_epoch > 0),
                    reason_digest TEXT NOT NULL,
                    recorded_at TEXT NOT NULL,
                    PRIMARY KEY (target_kind, target_id)
                );
                CREATE TABLE IF NOT EXISTS canonical_authority_watermarks (
                    singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                    max_d_fence_generation INTEGER NOT NULL CHECK(max_d_fence_generation >= 0),
                    max_i_permission_epoch INTEGER NOT NULL CHECK(max_i_permission_epoch >= 0)
                );
                INSERT OR IGNORE INTO canonical_authority_watermarks
                    (singleton, max_d_fence_generation, max_i_permission_epoch)
                    VALUES (1, 0, 0);
                CREATE TABLE IF NOT EXISTS canonical_commit_authority (
                    singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                    max_d_commit_cursor INTEGER NOT NULL CHECK(max_d_commit_cursor >= 0)
                );
                INSERT OR IGNORE INTO canonical_commit_authority
                    (singleton, max_d_commit_cursor)
                    VALUES (1, 0);",
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;
        Ok(())
    }

    pub(crate) fn read_watermarks(
        conn: &Connection,
    ) -> Result<CanonicalAuthorityWatermarks, StorageError> {
        conn.query_row(
            "SELECT max_d_fence_generation, max_i_permission_epoch
             FROM canonical_authority_watermarks WHERE singleton=1",
            [],
            |row| {
                Ok(CanonicalAuthorityWatermarks {
                    max_d_fence_generation: row.get::<_, i64>(0)? as u64,
                    max_i_permission_epoch: row.get::<_, i64>(1)? as u64,
                })
            },
        )
        .optional()
        .map_err(|_| StorageError::TransactionUnavailable)?
        .ok_or(StorageError::InvalidSchema)
    }

    pub fn canonical_authority_watermarks(
        &self,
    ) -> Result<CanonicalAuthorityWatermarks, StorageError> {
        Self::read_watermarks(&self.connection)
    }

    /// Returns whether the exact canonical Memory or Version target is fenced.
    pub fn is_canonical_target_fenced(
        &self,
        target_kind: CanonicalFenceTargetKind,
        target_id: &str,
    ) -> Result<bool, StorageError> {
        if target_id.trim().is_empty() {
            return Err(StorageError::InvalidReference);
        }

        Self::is_fenced(&self.connection, target_kind.as_str(), target_id)
    }

    /// Returns the greatest D canonical commit cursor persisted with a target
    /// fence, or zero when no authoritative canonical target fence exists.
    pub fn max_canonical_commit_cursor(&self) -> Result<u64, StorageError> {
        let cursor: i64 = self
            .connection
            .query_row(
                "SELECT COALESCE(MAX(d_commit_cursor), 0)
                 FROM authoritative_canonical_fences",
                [],
                |row| row.get(0),
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;

        u64::try_from(cursor).map_err(|_| StorageError::TransactionUnavailable)
    }

    /// Returns the greatest sequence in the canonical commit log, or zero
    /// when the commit log is empty.
    pub fn max_commit_sequence(&self) -> Result<u64, StorageError> {
        let sequence = Self::latest_committed_sequence(&self.connection)?;

        u64::try_from(sequence).map_err(|_| StorageError::TransactionUnavailable)
    }

    pub fn apply_authoritative_forget_fence(
        &mut self,
        fence: &AuthoritativeCanonicalFence,
        scope: &[ScopeRef],
    ) -> Result<CanonicalAuthorityWatermarks, StorageError> {
        Self::validate_scope_set(scope)?;

        if fence.reason_digest.trim().is_empty()
            || [
                fence.d_fence_generation,
                fence.d_commit_cursor,
                fence.i_permission_epoch,
            ]
            .iter()
            .any(|value| *value == 0 || *value > i64::MAX as u64)
        {
            return Err(StorageError::InvalidSchema);
        }

        if fence.target_kind == CanonicalFenceTargetKind::Memory
            && fence.target_id != fence.memory_id
        {
            return Err(StorageError::InvalidReference);
        }

        let tx = self
            .connection
            .transaction_with_behavior(TransactionBehavior::Immediate)
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let (scope_json, memory_json): (String, String) = tx
            .query_row(
                "SELECT scope_json, memory_json FROM memories WHERE memory_id=?1",
                [fence.memory_id.as_str()],
                |row| Ok((row.get(0)?, row.get(1)?)),
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)?
            .ok_or(StorageError::NotFoundOrNotVisible)?;

        Self::scope_allowed(&scope_json, scope)?;

        if fence.target_kind == CanonicalFenceTargetKind::Version {
            let exists: bool = tx
                .query_row(
                    "SELECT EXISTS(
                        SELECT 1 FROM versions
                        WHERE memory_id=?1 AND version_id=?2
                    )",
                    params![fence.memory_id.as_str(), fence.target_id.as_str()],
                    |row| row.get(0),
                )
                .map_err(|_| StorageError::TransactionUnavailable)?;

            if !exists {
                return Err(StorageError::NotFoundOrNotVisible);
            }
        }

        let existing: Option<(i64, i64, i64, String)> = tx
            .query_row(
                "SELECT d_fence_generation, d_commit_cursor,
                        i_permission_epoch, reason_digest
                 FROM authoritative_canonical_fences
                 WHERE target_kind=?1 AND target_id=?2",
                params![fence.target_kind.as_str(), fence.target_id.as_str()],
                |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?, row.get(3)?)),
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)?;

        if let Some((generation, cursor, epoch, digest)) = existing {
            if generation as u64 == fence.d_fence_generation
                && cursor as u64 == fence.d_commit_cursor
                && epoch as u64 == fence.i_permission_epoch
                && digest == fence.reason_digest
            {
                let watermarks = Self::read_watermarks(&tx)?;
                tx.commit()
                    .map_err(|_| StorageError::TransactionUnavailable)?;
                return Ok(watermarks);
            }
            return Err(StorageError::IdempotencyConflict);
        }

        let current = Self::read_watermarks(&tx)?;
        if fence.d_fence_generation < current.max_d_fence_generation
            || fence.i_permission_epoch < current.max_i_permission_epoch
        {
            return Err(StorageError::StaleVersion);
        }

        tx.execute(
            "INSERT INTO authoritative_canonical_fences (
                target_kind, target_id, d_fence_generation,
                d_commit_cursor, i_permission_epoch, reason_digest, recorded_at
             ) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7)",
            params![
                fence.target_kind.as_str(),
                fence.target_id.as_str(),
                fence.d_fence_generation as i64,
                fence.d_commit_cursor as i64,
                fence.i_permission_epoch as i64,
                fence.reason_digest,
                Self::recorded_at()
            ],
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;

        let updated = CanonicalAuthorityWatermarks {
            max_d_fence_generation: current.max_d_fence_generation.max(fence.d_fence_generation),
            max_i_permission_epoch: current.max_i_permission_epoch.max(fence.i_permission_epoch),
        };

        tx.execute(
            "UPDATE canonical_authority_watermarks
             SET max_d_fence_generation=?1,
                 max_i_permission_epoch=?2
             WHERE singleton=1",
            params![
                updated.max_d_fence_generation as i64,
                updated.max_i_permission_epoch as i64
            ],
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;

        if fence.target_kind == CanonicalFenceTargetKind::Memory {
            let mut memory: Memory = Self::decode(&memory_json)?;
            memory.lifecycle_state = MemoryLifecycle::Forgotten;
            let memory_json = Self::encode(&memory)?;

            tx.execute(
                "UPDATE memories SET memory_json=?1 WHERE memory_id=?2",
                params![memory_json, fence.memory_id.as_str()],
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;

            crate::fts5::erase_documents_in_tx(&tx, &fence.memory_id, None)?;
            Self::tombstone_payload_in_tx(&tx, &fence.memory_id, None)?;
        } else {
            crate::fts5::erase_documents_in_tx(&tx, &fence.memory_id, Some(&fence.target_id))?;
            Self::tombstone_payload_in_tx(&tx, &fence.memory_id, Some(&fence.target_id))?;
        }

        tx.commit()
            .map_err(|_| StorageError::TransactionUnavailable)?;
        Ok(updated)
    }
}

impl AuthoritativeForgetPort for super::SqliteMemoryStorage {
    fn apply_authoritative_forget_fence(
        &mut self,
        fence: &AuthoritativeCanonicalFence,
        scope: &[ScopeRef],
    ) -> Result<CanonicalAuthorityWatermarks, StorageError> {
        // Explicitly qualified: `self.apply_..` would re-enter this trait method.
        super::SqliteMemoryStorage::apply_authoritative_forget_fence(self, fence, scope)
    }
}
