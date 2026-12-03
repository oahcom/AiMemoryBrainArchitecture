use memory_domain::OpaqueId;
use memory_storage::StorageError;
use rusqlite::{Connection, OptionalExtension};

/// Canonical definition lives in `memory-domain`; this path is kept as a
/// re-export so existing callers keep the same type identity.
pub use memory_domain::CanonicalFenceTargetKind;

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AuthoritativeCanonicalFence {
    pub target_kind: CanonicalFenceTargetKind,
    pub target_id: OpaqueId,
    pub memory_id: OpaqueId,
    pub d_fence_generation: u64,
    pub d_commit_cursor: u64,
    pub i_permission_epoch: u64,
    pub reason_digest: String,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct CanonicalAuthorityWatermarks {
    pub max_d_fence_generation: u64,
    pub max_i_permission_epoch: u64,
}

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
}
