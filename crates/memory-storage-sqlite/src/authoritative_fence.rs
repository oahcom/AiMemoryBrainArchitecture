//! **NON-AUTHORITATIVE (phase 1, AID-2026-837).**
//!
//! `memory-event-store` (D) is the only logical Fence/Cursor issuer in this
//! architecture. The storage layer must not be a second fence authority:
//!
//! * [`SqliteMemoryStorage::apply_authoritative_forget_fence`] refuses with an
//!   explicit "fence authority unavailable" error and writes nothing.
//! * [`SqliteMemoryStorage::is_canonical_target_fenced`],
//!   [`SqliteMemoryStorage::max_canonical_commit_cursor`] and
//!   [`SqliteMemoryStorage::canonical_authority_watermarks`] refuse for the same
//!   reason: all three could only be answered from the local mirror.
//! * The `authoritative_canonical_fences` and `canonical_authority_watermarks`
//!   tables stay as a **read-only migration source** for phase 2. No
//!   storage-side write path targets them any more; the only sanctioned writer
//!   is `authority::DAuthorityPort::advance_fence` (D's own surface), and no
//!   read path here decides anything from their contents.
//! * [`SqliteMemoryStorage::import_legacy_fence_projection_from_d`] is the
//!   migration/test-only importer. It records a D-issued fence in the legacy
//!   local projection (`canonical_forget_fences`), never in the mirror.
//! * [`SqliteMemoryStorage::legacy_fence_mirror_watermarks`] exposes the frozen
//!   mirror for migration and tests. It is not an authority answer.
//!
//! The physical migration of the six fence tables (field mapping, conflict
//! handling, before/after counts, backup and rollback) is a separate phase-2
//! work item and is deliberately **not** part of this module's change.
use memory_domain::{OpaqueId, ScopeRef};
use memory_storage::{MemoryStorage, StorageError};
use rusqlite::{params, Connection, OptionalExtension};

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum CanonicalFenceTargetKind {
    Memory,
    Version,
}

impl CanonicalFenceTargetKind {
    // Used by `authority::SqliteDAuthority` (the sanctioned D write surface).
    pub(crate) fn as_str(self) -> &'static str {
        match self {
            Self::Memory => "Memory",
            Self::Version => "Version",
        }
    }
}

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

/// The error returned by every fence-authority API in this module.
///
/// `StorageError` is owned by `memory-storage` and has no dedicated variant, so
/// `TransactionUnavailable` carries it: "this store cannot perform that
/// operation". Callers must read it as `FenceAuthorityUnavailable` and refuse —
/// never as "no fence" / "no cursor".
pub fn fence_authority_unavailable() -> StorageError {
    StorageError::TransactionUnavailable
}

impl super::SqliteMemoryStorage {
    pub fn init_authoritative_fence_schema(connection: &Connection) -> Result<(), StorageError> {
        connection
            .execute_batch(
                "-- NON-AUTHORITATIVE (phase 1, AID-2026-837): read-only migration source.
                 -- D (memory-event-store) issues every Fence and Cursor; this table is frozen.
                 CREATE TABLE IF NOT EXISTS authoritative_canonical_fences (
                    -- NON-AUTHORITATIVE-MIRROR (phase 1, AID-2026-837): no writes, no decisions.
                    target_kind TEXT NOT NULL CHECK(target_kind IN ('Memory','Version')),
                    target_id TEXT NOT NULL,
                    d_fence_generation INTEGER NOT NULL CHECK(d_fence_generation > 0),
                    d_commit_cursor INTEGER NOT NULL CHECK(d_commit_cursor > 0),
                    i_permission_epoch INTEGER NOT NULL CHECK(i_permission_epoch > 0),
                    reason_digest TEXT NOT NULL,
                    recorded_at TEXT NOT NULL,
                    PRIMARY KEY (target_kind, target_id)
                );
                -- NON-AUTHORITATIVE (phase 1, AID-2026-837): frozen legacy mirror.
                CREATE TABLE IF NOT EXISTS canonical_authority_watermarks (
                    singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                    max_d_fence_generation INTEGER NOT NULL CHECK(max_d_fence_generation >= 0),
                    max_i_permission_epoch INTEGER NOT NULL CHECK(max_i_permission_epoch >= 0)
                );
                INSERT OR IGNORE INTO canonical_authority_watermarks
                    (singleton, max_d_fence_generation, max_i_permission_epoch)
                    VALUES (1, 0, 0);",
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

    /// Reads the frozen legacy mirror. **Not an authority answer.**
    ///
    /// Only migration tooling and regression tests may call this; production
    /// decisions must take D-issued watermarks from the caller instead.
    pub fn legacy_fence_mirror_watermarks(
        &self,
    ) -> Result<CanonicalAuthorityWatermarks, StorageError> {
        Self::read_watermarks(&self.connection)
    }

    /// Refuses: D owns the D/I watermarks, this store only mirrors them.
    pub fn canonical_authority_watermarks(
        &self,
    ) -> Result<CanonicalAuthorityWatermarks, StorageError> {
        Err(fence_authority_unavailable())
    }

    /// Refuses: answering this from the local mirror would make the storage
    /// layer a second fence authority. Callers must ask D.
    pub fn is_canonical_target_fenced(
        &self,
        target_kind: CanonicalFenceTargetKind,
        target_id: &str,
    ) -> Result<bool, StorageError> {
        if target_id.trim().is_empty() {
            return Err(StorageError::InvalidReference);
        }
        let _ = target_kind;
        Err(fence_authority_unavailable())
    }

    /// Refuses: the maximum D commit cursor is a D fact, not a storage fact.
    pub fn max_canonical_commit_cursor(&self) -> Result<u64, StorageError> {
        Err(fence_authority_unavailable())
    }

    /// Refuses to write. D is the only logical fence authority (phase 1).
    ///
    /// Use [`Self::import_legacy_fence_projection_from_d`] for migration and
    /// tests. This method must not be reintroduced as a write path: a silent
    /// success here is exactly the authority split this phase removes.
    pub fn apply_authoritative_forget_fence(
        &mut self,
        fence: &AuthoritativeCanonicalFence,
        scope: &[ScopeRef],
    ) -> Result<CanonicalAuthorityWatermarks, StorageError> {
        Self::validate_scope_set(scope)?;
        if fence.reason_digest.trim().is_empty() {
            return Err(StorageError::InvalidSchema);
        }
        Err(fence_authority_unavailable())
    }

    /// Migration/test-only import of a D-issued fence.
    ///
    /// **NON-AUTHORITATIVE.** It records the fence in the legacy local
    /// projection (`canonical_forget_fences`) and advances the frozen mirror so
    /// phase-2 migration can compare before/after counts. It never writes
    /// `authoritative_canonical_fences`, so no read path gains an authority
    /// answer from it.
    #[doc(hidden)]
    pub fn import_legacy_fence_projection_from_d(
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

        match fence.target_kind {
            CanonicalFenceTargetKind::Memory if fence.target_id != fence.memory_id => {
                return Err(StorageError::InvalidReference);
            }
            _ => {}
        }

        let current = Self::read_watermarks(&self.connection)?;

        // Exact replay of an already-projected D fence: idempotent, and it must
        // not move the mirror backwards.
        let (kind, target_id) = match fence.target_kind {
            CanonicalFenceTargetKind::Memory => ("Memory", fence.target_id.as_str()),
            CanonicalFenceTargetKind::Version => ("Version", fence.target_id.as_str()),
        };
        let already_projected: Option<String> = self
            .connection
            .query_row(
                "SELECT reason_digest FROM canonical_forget_fences
                 WHERE target_kind = ?1 AND target_id = ?2",
                params![kind, target_id],
                |row| row.get(0),
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)?;

        if let Some(existing_digest) = already_projected {
            if existing_digest == fence.reason_digest {
                return Ok(current);
            }
            return Err(StorageError::IdempotencyConflict);
        }

        if fence.d_fence_generation < current.max_d_fence_generation
            || fence.i_permission_epoch < current.max_i_permission_epoch
        {
            return Err(StorageError::StaleVersion);
        }

        match fence.target_kind {
            CanonicalFenceTargetKind::Memory => {
                MemoryStorage::forget_memory(self, &fence.memory_id, &fence.reason_digest, scope)?;
            }
            CanonicalFenceTargetKind::Version => {
                MemoryStorage::forget_version(
                    self,
                    &fence.memory_id,
                    &fence.target_id,
                    &fence.reason_digest,
                    scope,
                )?;
            }
        }

        let updated = CanonicalAuthorityWatermarks {
            max_d_fence_generation: current.max_d_fence_generation.max(fence.d_fence_generation),
            max_i_permission_epoch: current.max_i_permission_epoch.max(fence.i_permission_epoch),
        };

        self.connection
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
