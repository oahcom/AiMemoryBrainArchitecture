//! Minimal `DAuthorityPort` (`#2181` decisions 1 and 2).
//!
//! D Fence/Cursor authority lives in `authoritative_canonical_fences` plus
//! `canonical_authority_watermarks`. The local Storage Fence projection table
//! is deliberately never consulted here: a projection may not decide D
//! Authority (`StorageFenceProjection <= AuthorityFence`).

use crate::authoritative_fence::{
    AuthoritativeCanonicalFence, CanonicalAuthorityWatermarks, CanonicalFenceTargetKind,
};
use crate::uow::ActiveWriteTx;
use memory_storage::StorageError;
use rusqlite::{params, Connection, OptionalExtension};

/// The only decision surface for "is this target fenced by D Authority".
pub trait DAuthorityPort {
    /// Fail-closed D Authority verdict for an exact Memory/Version target.
    fn is_fenced(
        &self,
        connection: &Connection,
        target_kind: CanonicalFenceTargetKind,
        target_id: &str,
    ) -> Result<bool, StorageError>;

    /// Read the authoritative canonical commit cursor.
    fn read_canonical_commit_cursor(&self, connection: &Connection) -> Result<u64, StorageError>;

    /// Advance the D Fence inside the caller's transaction.
    fn advance_fence(
        &self,
        tx: &mut ActiveWriteTx<'_>,
        fence: &AuthoritativeCanonicalFence,
    ) -> Result<CanonicalAuthorityWatermarks, StorageError>;
}

/// Read-only/write-through adapter over the D Authority tables.
///
/// `authoritative_canonical_fences` has no issuer column; this type provides
/// authoritative read/write interfaces over the existing table structure but
/// does not constitute an issuer-validation closure.
pub struct SqliteDAuthority;

impl DAuthorityPort for SqliteDAuthority {
    fn is_fenced(
        &self,
        connection: &Connection,
        target_kind: CanonicalFenceTargetKind,
        target_id: &str,
    ) -> Result<bool, StorageError> {
        if target_id.trim().is_empty() {
            return Err(StorageError::InvalidReference);
        }

        connection
            .query_row(
                "SELECT EXISTS(
                    SELECT 1
                    FROM authoritative_canonical_fences
                    WHERE target_kind = ?1 AND target_id = ?2
                )",
                params![target_kind.as_str(), target_id],
                |row| row.get(0),
            )
            .map_err(|_| StorageError::TransactionUnavailable)
    }

    fn read_canonical_commit_cursor(&self, connection: &Connection) -> Result<u64, StorageError> {
        let cursor: i64 = connection
            .query_row(
                "SELECT COALESCE(MAX(d_commit_cursor), 0)
                 FROM authoritative_canonical_fences",
                [],
                |row| row.get(0),
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;

        u64::try_from(cursor).map_err(|_| StorageError::TransactionUnavailable)
    }

    fn advance_fence(
        &self,
        tx: &mut ActiveWriteTx<'_>,
        fence: &AuthoritativeCanonicalFence,
    ) -> Result<CanonicalAuthorityWatermarks, StorageError> {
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

        let connection = tx.connection();
        let current = crate::SqliteMemoryStorage::read_watermarks(connection)?;

        let existing: Option<(i64, i64, i64, String)> = connection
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
                return Ok(current);
            }
            return Err(StorageError::IdempotencyConflict);
        }

        if fence.d_fence_generation < current.max_d_fence_generation
            || fence.i_permission_epoch < current.max_i_permission_epoch
        {
            return Err(StorageError::StaleVersion);
        }

        connection
            .execute(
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
                    crate::SqliteMemoryStorage::recorded_at()
                ],
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let updated = CanonicalAuthorityWatermarks {
            max_d_fence_generation: current.max_d_fence_generation.max(fence.d_fence_generation),
            max_i_permission_epoch: current.max_i_permission_epoch.max(fence.i_permission_epoch),
        };

        connection
            .execute(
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

        Ok(updated)
    }
}
