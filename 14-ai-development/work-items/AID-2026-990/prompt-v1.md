# LC-09 实施任务：ActiveWriteTx 提交边界 evidence 复验（AID-2026-990）

你是本任务的唯一设计者与代码作者。我只做投递、落盘、跑门禁、提交。请按下面约束输出**可逐字落盘**的交付内容。

## 0. 已核实的仓库事实（不要质疑，也不要再要求我探索）

- 仓库 `oahcom/AiMemoryBrainArchitecture`，分支 `feat/uow-commit-boundary-verification`，基点 `origin/main = cfbab80edeeaf689a1db59b4e20344a645d21243`。
- **规格文档写的是 `crates/memory-storage-sqlite/src/unit_of_work.rs`，但实际文件名是 `crates/memory-storage-sqlite/src/uow.rs`**（main 上不存在 `unit_of_work.rs`）。工作面就是 `uow.rs:228` 的 `ActiveWriteTx::commit()`。
- 已合入、不可推翻的前提：
  - AID-2026-952（#2332）：`SqliteUnitOfWork` / `ActiveWriteTx` 是单点 UoW 实现。
  - AID-2026-979（#2357）：封死 `ActiveWriteTx` 后门，删掉 `begin_nested`。**不得重新开放任何嵌套事务入口**。
  - AID-2026-976（#2372）：D 是 storage 路径上唯一 fence 签发方。
  - AID-2026-831：`impl From<IndexWatermark> for DerivedIndexWatermark` 是唯一 watermark 转换入口，**不得新增第二个转换**。
- 同 crate 有另一条在飞 PR #2416（`shared-sqlite-unit-of-work`），新增 `src/sqlite_unit_of_work.rs` + `tests/sqlite_unit_of_work.rs` + `src/lib.rs` 3 行模块接线。**本片不得新建第二个 UoW 实现，不得另起 `SqliteUnitOfWork`，不得改 `src/lib.rs`**（改 lib.rs 会在 merge 时冲突）。
- `crates/memory-storage-sqlite/src/uow.rs` 现有单元测试里有两条**在无 schema 的内存连接上直接 `tx.commit()`**（`begin_with_config_restores_original_busy_timeout_while_transaction_is_active`、以及 `tests/uow_atomicity.rs` 的若干用例在真实库上 commit）。你的复验实现必须保证这些既有测试**不加改动**仍然通过。

## 1. `crates/memory-storage-sqlite/src/uow.rs` 当前全文

```rust
//! Single SQLite write coordinator (`#2180` `BR-01` / `NT-06`).
//!
//! One successful `SqliteUnitOfWork::begin` creates exactly one
//! `BEGIN IMMEDIATE` transaction on the caller's connection.
//!
//! Lock contention is handled using bounded application-level retries.
//! Only SQLITE_BUSY and SQLITE_LOCKED are retryable. Other SQLite errors
//! fail immediately.
//!
//! The connection's original busy timeout is restored before returning,
//! whether transaction acquisition succeeds or fails.
//!
//! Adapters receive `&mut ActiveWriteTx` and must never start a nested
//! transaction, open a second connection, or commit on their own:
//! only the owner of the `ActiveWriteTx` may commit.

use crate::SqliteMemoryStorage;
use memory_storage::StorageError;
use rusqlite::{Connection, Error as SqliteError, ErrorCode};
use std::thread;
use std::time::Duration;

/// Default maximum number of BEGIN IMMEDIATE attempts.
///
/// [待实测校准]
pub const DEFAULT_UOW_MAX_ATTEMPTS: u32 = 3;

/// Default SQLite busy timeout for each individual attempt.
///
/// This is deliberately smaller than SqliteMemoryStorage's normal
/// five-second connection timeout.
///
/// [待实测校准]
pub const DEFAULT_UOW_BUSY_TIMEOUT: Duration = Duration::from_millis(10);

/// Default delay between retryable attempts.
///
/// [待实测校准]
pub const DEFAULT_UOW_RETRY_BACKOFF: Duration = Duration::from_millis(10);

/// Bounded retry policy for acquiring a SQLite write transaction.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct UowRetryConfig {
    /// Maximum total attempts, including the first attempt.
    pub max_attempts: u32,

    /// SQLite's busy-handler timeout for each individual attempt.
    pub per_attempt_busy_timeout: Duration,

    /// Delay between retryable attempts.
    pub retry_backoff: Duration,
}

impl Default for UowRetryConfig {
    fn default() -> Self {
        Self {
            max_attempts: DEFAULT_UOW_MAX_ATTEMPTS,
            per_attempt_busy_timeout: DEFAULT_UOW_BUSY_TIMEOUT,
            retry_backoff: DEFAULT_UOW_RETRY_BACKOFF,
        }
    }
}

impl UowRetryConfig {
    /// Calculates the maximum configured lock-wait budget.
    ///
    /// The budget includes each attempt's SQLite busy timeout and the
    /// backoff intervals between attempts.
    fn timeout_ms(self, attempts: u32) -> u64 {
        let attempt_wait = self.per_attempt_busy_timeout.saturating_mul(attempts);

        let backoff_wait = self
            .retry_backoff
            .saturating_mul(attempts.saturating_sub(1));

        attempt_wait
            .saturating_add(backoff_wait)
            .as_millis()
            .min(u128::from(u64::MAX)) as u64
    }
}

/// Namespace for opening the single write transaction of a unit of work.
pub struct SqliteUnitOfWork;

impl SqliteUnitOfWork {
    /// Opens the one and only BEGIN IMMEDIATE using the default bounded
    /// retry policy.
    pub fn begin(connection: &mut Connection) -> Result<ActiveWriteTx<'_>, StorageError> {
        Self::begin_with_config(connection, UowRetryConfig::default())
    }

    /// Opens the one and only BEGIN IMMEDIATE using an explicit retry policy.
    ///
    /// Only SQLITE_BUSY and SQLITE_LOCKED trigger another attempt.
    ///
    /// The connection's existing busy timeout is restored before returning.
    pub fn begin_with_config(
        connection: &mut Connection,
        config: UowRetryConfig,
    ) -> Result<ActiveWriteTx<'_>, StorageError> {
        let max_attempts = config.max_attempts.max(1);

        // rusqlite does not implement FromSql for u64.
        let original_busy_timeout_ms: u64 = connection
            .query_row("PRAGMA busy_timeout", [], |row| row.get::<_, i64>(0))
            .ok()
            .and_then(|ms| u64::try_from(ms).ok())
            .ok_or(StorageError::TransactionUnavailable)?;

        // Temporarily install the smaller per-attempt timeout.
        if connection
            .busy_timeout(config.per_attempt_busy_timeout)
            .is_err()
        {
            let _ = restore_busy_timeout(connection, original_busy_timeout_ms);
            return Err(StorageError::TransactionUnavailable);
        }

        for attempt in 1..=max_attempts {
            // execute_batch returns Result<(), SqliteError>, so no
            // Transaction<'_> borrow survives across the loop iteration.
            match connection.execute_batch("BEGIN IMMEDIATE") {
                Ok(()) => {
                    // Restore the caller's timeout while the transaction
                    // is active. busy_timeout is connection-scoped.
                    if connection
                        .busy_timeout(Duration::from_millis(original_busy_timeout_ms))
                        .is_err()
                    {
                        // No guard has been returned yet; explicitly roll
                        // back before returning the error.
                        let _ = connection.execute_batch("ROLLBACK");
                        let _ = restore_busy_timeout(connection, original_busy_timeout_ms);

                        return Err(StorageError::TransactionUnavailable);
                    }

                    return Ok(ActiveWriteTx {
                        connection,
                        committed: false,
                    });
                }

                Err(error) if is_retryable_lock_error(&error) => {
                    if attempt == max_attempts {
                        restore_busy_timeout(connection, original_busy_timeout_ms)?;

                        return Err(StorageError::WriteLockBusy {
                            attempts: attempt,
                            timeout_ms: config.timeout_ms(max_attempts),
                        });
                    }

                    thread::sleep(config.retry_backoff);
                }

                Err(_) => {
                    restore_busy_timeout(connection, original_busy_timeout_ms)?;

                    return Err(StorageError::WriteTransactionFailed { attempts: attempt });
                }
            }
        }

        unreachable!("max_attempts is normalized to at least one")
    }
}

/// Returns whether an SQLite error represents retryable lock contention.
fn is_retryable_lock_error(error: &SqliteError) -> bool {
    matches!(
        error,
        SqliteError::SqliteFailure(code, _)
            if matches!(
                code.code,
                ErrorCode::DatabaseBusy | ErrorCode::DatabaseLocked
            )
    )
}

/// Restores the connection's original busy timeout.
fn restore_busy_timeout(connection: &Connection, timeout_ms: u64) -> Result<(), StorageError> {
    connection
        .busy_timeout(Duration::from_millis(timeout_ms))
        .map_err(|_| StorageError::TransactionUnavailable)
}

impl SqliteMemoryStorage {
    /// Opens the single write transaction for this storage handle.
    pub fn begin_write(&mut self) -> Result<ActiveWriteTx<'_>, StorageError> {
        SqliteUnitOfWork::begin(&mut self.connection)
    }
}

/// Exclusive write handle produced by the single BEGIN IMMEDIATE.
///
/// The guard owns no SQLite connection. It borrows the connection whose
/// transaction it manages. Dropping an uncommitted guard rolls back.
///
/// The connection accessor is crate-private: external consumers cannot reach
/// the underlying connection through this guard.
///
/// ```compile_fail,E0624
/// use memory_storage_sqlite::uow::ActiveWriteTx;
///
/// fn external_access_is_rejected(tx: &ActiveWriteTx<'_>) {
///     let _ = tx.connection();
/// }
/// ```
pub struct ActiveWriteTx<'conn> {
    connection: &'conn Connection,
    committed: bool,
}

impl ActiveWriteTx<'_> {
    /// The connection bound to this transaction. Statements executed here
    /// run inside it; there is no second connection to reach.
    ///
    /// Crate-private on purpose: a `&Connection` still admits
    /// `unchecked_transaction()` and `execute_batch("BEGIN ...")`, so handing
    /// it to another crate would let callers bypass the single coordinator.
    pub(crate) fn connection(&self) -> &Connection {
        self.connection
    }

    /// The single commit point of the unit of work.
    pub fn commit(mut self) -> Result<(), StorageError> {
        self.connection
            .execute_batch("COMMIT")
            .map_err(|_| StorageError::TransactionUnavailable)?;

        self.committed = true;
        Ok(())
    }
}

impl Drop for ActiveWriteTx<'_> {
    fn drop(&mut self) {
        if !self.committed {
            let _ = self.connection.execute_batch("ROLLBACK");
        }
    }
}

#[cfg(test)]
mod tests {
    use super::SqliteUnitOfWork;
    use rusqlite::Connection;

    #[test]
    fn dropping_uncommitted_write_tx_rolls_back_insert() {
        let mut connection = Connection::open_in_memory().unwrap();

        connection
            .execute_batch(
                "CREATE TABLE uow_rollback_test (
                    id INTEGER PRIMARY KEY
                )",
            )
            .unwrap();

        {
            let tx = SqliteUnitOfWork::begin(&mut connection).unwrap();

            tx.connection()
                .execute("INSERT INTO uow_rollback_test (id) VALUES (1)", [])
                .unwrap();

            let count_inside: i64 = tx
                .connection()
                .query_row("SELECT COUNT(*) FROM uow_rollback_test", [], |row| {
                    row.get(0)
                })
                .unwrap();

            assert_eq!(
                count_inside, 1,
                "the uncommitted insert must be visible inside its transaction"
            );
        }

        let count_after_drop: i64 = connection
            .query_row("SELECT COUNT(*) FROM uow_rollback_test", [], |row| {
                row.get(0)
            })
            .unwrap();

        assert_eq!(
            count_after_drop, 0,
            "dropping an uncommitted ActiveWriteTx must roll back its insert"
        );
    }

    #[test]
    fn begin_with_config_restores_original_busy_timeout_while_transaction_is_active() {
        use super::UowRetryConfig;
        use std::time::Duration;

        let mut connection = Connection::open_in_memory().unwrap();
        let original_timeout = Duration::from_secs(5);

        connection.busy_timeout(original_timeout).unwrap();

        let config = UowRetryConfig {
            max_attempts: 3,
            per_attempt_busy_timeout: Duration::from_millis(10),
            retry_backoff: Duration::from_millis(100),
        };

        let tx = SqliteUnitOfWork::begin_with_config(&mut connection, config).unwrap();

        let actual_timeout_ms: i64 = tx
            .connection()
            .query_row("PRAGMA busy_timeout", [], |row| row.get(0))
            .unwrap();

        assert_eq!(
            actual_timeout_ms, 5_000,
            "successful begin must restore the caller's original busy timeout while the transaction is active"
        );

        tx.commit().unwrap();
    }
}

```

## 2. 你要依据的既有权威来源（全部已存在于 main，只读使用）

```rust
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
use memory_domain::OpaqueId;
use memory_storage::StorageError;
use rusqlite::{params, Connection, OptionalExtension};

/// A Fence advance request that carries no authoritative numbers.
///
/// The caller names the target and the reason; `SqliteDAuthority` mints the
/// generation, reads the D commit cursor, and binds the I permission epoch
/// inside the caller's `ActiveWriteTx`. Nothing here can be used to supply a
/// D value (U-05 §3.1).
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AdvanceFenceRequest {
    pub target_kind: CanonicalFenceTargetKind,
    pub target_id: OpaqueId,
    pub memory_id: OpaqueId,
    pub reason_digest: String,
}

/// The D-minted values behind one persisted target fence.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ForgetFenceEvidence {
    pub d_fence_generation: u64,
    pub d_commit_cursor: u64,
    pub i_permission_epoch: u64,
}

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

    /// Mint the next D canonical commit cursor inside the caller's transaction.
    ///
    /// The value is allocated from `canonical_commit_authority`, the D-owned
    /// cursor singleton; it is never derived from `commit_log` maxima. Callers
    /// must pass the connection of an open write transaction: the allocation is
    /// only durable if that transaction commits.
    fn advance_commit_cursor(&self, connection: &Connection) -> Result<u64, StorageError>;

    /// Advance (or create) one target's D fence from a number-free request.
    ///
    /// Fails closed when the D commit cursor does not exist yet: a fence may
    /// not invent the canonical cursor it is recorded against. Like
    /// `advance_commit_cursor`, this must run inside the caller's write
    /// transaction.
    fn advance_fence_for_target(
        &self,
        connection: &Connection,
        request: &AdvanceFenceRequest,
    ) -> Result<ForgetFenceEvidence, StorageError>;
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

    fn advance_commit_cursor(&self, connection: &Connection) -> Result<u64, StorageError> {
        let changed = connection
            .execute(
                "UPDATE canonical_commit_authority
                 SET max_d_commit_cursor = max_d_commit_cursor + 1
                 WHERE singleton = 1",
                [],
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;
        if changed != 1 {
            return Err(StorageError::InvalidSchema);
        }

        let cursor: i64 = connection
            .query_row(
                "SELECT max_d_commit_cursor FROM canonical_commit_authority
                 WHERE singleton = 1",
                [],
                |row| row.get(0),
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;
        let cursor = u64::try_from(cursor).map_err(|_| StorageError::InvalidSchema)?;
        if cursor == 0 {
            return Err(StorageError::InvalidSchema);
        }
        Ok(cursor)
    }

    fn advance_fence_for_target(
        &self,
        connection: &Connection,
        request: &AdvanceFenceRequest,
    ) -> Result<ForgetFenceEvidence, StorageError> {
        if request.reason_digest.trim().is_empty() {
            return Err(StorageError::InvalidSchema);
        }
        if request.target_id.as_str().trim().is_empty()
            || request.memory_id.as_str().trim().is_empty()
        {
            return Err(StorageError::InvalidReference);
        }
        if request.target_kind == CanonicalFenceTargetKind::Memory
            && request.target_id != request.memory_id
        {
            return Err(StorageError::InvalidReference);
        }

        // A fence is recorded against the D cursor singleton. No row means no D
        // authority to record against: fail closed, write nothing.
        let cursor: i64 = connection
            .query_row(
                "SELECT max_d_commit_cursor FROM canonical_commit_authority
                 WHERE singleton = 1",
                [],
                |row| row.get(0),
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)?
            .ok_or(StorageError::InvalidSchema)?;
        let cursor = u64::try_from(cursor).map_err(|_| StorageError::InvalidSchema)?;

        let existing: Option<(i64, i64, i64, String)> = connection
            .query_row(
                "SELECT d_fence_generation, d_commit_cursor,
                        i_permission_epoch, reason_digest
                 FROM authoritative_canonical_fences
                 WHERE target_kind=?1 AND target_id=?2",
                params![request.target_kind.as_str(), request.target_id.as_str()],
                |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?, row.get(3)?)),
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)?;

        if let Some((generation, recorded_cursor, epoch, digest)) = existing {
            if digest != request.reason_digest {
                return Err(StorageError::IdempotencyConflict);
            }
            return Ok(ForgetFenceEvidence {
                d_fence_generation: u64::try_from(generation)
                    .map_err(|_| StorageError::InvalidSchema)?,
                d_commit_cursor: u64::try_from(recorded_cursor)
                    .map_err(|_| StorageError::InvalidSchema)?,
                i_permission_epoch: u64::try_from(epoch)
                    .map_err(|_| StorageError::InvalidSchema)?,
            });
        }

        let current = crate::SqliteMemoryStorage::read_watermarks(connection)?;
        let generation = current
            .max_d_fence_generation
            .checked_add(1)
            .ok_or(StorageError::InvalidSchema)?;
        let epoch = current.max_i_permission_epoch.max(1);

        connection
            .execute(
                "INSERT INTO authoritative_canonical_fences (
                    target_kind, target_id, d_fence_generation,
                    d_commit_cursor, i_permission_epoch, reason_digest, recorded_at
                 ) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7)",
                params![
                    request.target_kind.as_str(),
                    request.target_id.as_str(),
                    generation as i64,
                    cursor as i64,
                    epoch as i64,
                    request.reason_digest.as_str(),
                    crate::SqliteMemoryStorage::recorded_at()
                ],
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;

        connection
            .execute(
                "UPDATE canonical_authority_watermarks
                 SET max_d_fence_generation=?1,
                     max_i_permission_epoch=?2
                 WHERE singleton=1",
                params![generation as i64, epoch as i64],
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;

        Ok(ForgetFenceEvidence {
            d_fence_generation: generation,
            d_commit_cursor: cursor,
            i_permission_epoch: epoch,
        })
    }
}

```

```rust
pub enum StorageError {
    NotFoundOrNotVisible,
    StaleVersion,
    IdempotencyConflict,
    VersionImmutable,
    InvalidReference,
    ScopeMismatch,
    PermissionDenied,
    InvalidSchema,
    ProvenanceIncomplete,
    ContentDigestMismatch,
    HistoryUnavailable,
    TransactionUnavailable,
    PublicationStateConflict,
    Forgotten,

    /// A SQLite write transaction could not acquire its lock within the
    /// configured bounded retry budget.
    WriteLockBusy {
        attempts: u32,
        timeout_ms: u64,
    },

    /// A SQLite write transaction failed for a reason other than lock
    /// contention. `attempts` is one because non-busy errors are not retried.
    WriteTransactionFailed {
        attempts: u32,
    },
}

#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]

```

```rust
//! Single owner of the derived-index watermark contract (V3:36).

use memory_domain::{
    CanonicalCommitCursor, ForgetFenceCursor, LifecycleEventCursor, PermissionEpoch,
};

/// The kind of a derived-index partition.
#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub enum IndexPartitionKind {
    Fts5,
    Vector,
}

/// Raw watermark reported by one derived-index partition.
///
/// This is the only `IndexWatermark` definition in the workspace; the runtime
/// and SQLite adapters depend on it instead of carrying their own copies.
///
/// Every field is *reported*, not verified. `index_generation` is an
/// index-local counter and is never a `CanonicalCommitCursor` or a
/// `LifecycleEventCursor`. Dimensions the producer did not report stay `None`;
/// callers must not substitute zero.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct IndexWatermark {
    pub partition_id: String,
    pub partition_kind: IndexPartitionKind,
    /// Highest canonical commit the partition claims to have applied.
    pub applied_through: CanonicalCommitCursor,
    /// Highest forget-fence cursor the partition claims to have applied.
    pub applied_fence_cursor: Option<ForgetFenceCursor>,
    /// Permission epoch the partition was built under.
    pub permission_epoch: Option<PermissionEpoch>,
    /// Highest lifecycle event cursor the partition claims to have applied.
    pub applied_lifecycle_cursor: Option<LifecycleEventCursor>,
    /// Index-local generation. Not interchangeable with any cursor.
    pub index_generation: u64,
    /// Partition format tag, when the adapter reports one.
    pub schema_version: Option<String>,
    /// True when the partition reports that it has not applied everything.
    pub has_gap: bool,
}

impl IndexWatermark {
    /// Watermark of a partition that reports no fence, epoch, lifecycle cursor
    /// or schema tag.
    ///
    /// The unreported dimensions are `None`: this constructor never invents a
    /// fence cursor, an epoch, or a generation.
    pub fn new(
        partition_id: impl Into<String>,
        partition_kind: IndexPartitionKind,
        applied_through: CanonicalCommitCursor,
        index_generation: u64,
        has_gap: bool,
    ) -> Self {
        Self {
            partition_id: partition_id.into(),
            partition_kind,
            applied_through,
            applied_fence_cursor: None,
            permission_epoch: None,
            applied_lifecycle_cursor: None,
            index_generation,
            schema_version: None,
            has_gap,
        }
    }
}

```

## 3. 既有测试夹具（不得删、不得降级断言；新测试要和它风格一致）

```rust
//! `RT-01` / `RT-02` evidence: FTS writes run inside the caller's single
//! `ActiveWriteTx` and are gated by `DAuthorityPort`, not by the local Storage
//! Fence projection.

use std::path::Path;
use std::time::Duration;

use memory_domain::{
    CanonicalCommitCursor, LifecycleEventCursor, Memory, MemoryLifecycle, OpaqueId, ScopeKind,
    ScopeRef,
};
use memory_storage::{MemoryStorage, StorageError};
use memory_storage_sqlite::authority::{DAuthorityPort, SqliteDAuthority};
use memory_storage_sqlite::fts5::{
    advance_fts5_watermark_in_tx, erase_and_reindex_in_tx, rebuild_fts5_index_in_tx,
    upsert_fts5_entry_in_tx, Fts5ConsistencyMode, Fts5SearchCompleteness, Fts5SearchRequest,
    IndexPartitionKind, IndexWatermark,
};
use memory_storage_sqlite::uow::{ActiveWriteTx, SqliteUnitOfWork, UowRetryConfig};
use memory_storage_sqlite::{
    AuthoritativeCanonicalFence, CanonicalFenceTargetKind, SqliteMemoryStorage,
};
use rusqlite::Connection;

type UpsertFts5InTx = fn(
    &mut ActiveWriteTx<'_>,
    &dyn DAuthorityPort,
    &str,
    &str,
    &str,
    &[ScopeRef],
) -> Result<(), StorageError>;

type AdvanceWatermarkInTx = fn(&mut ActiveWriteTx<'_>, &IndexWatermark) -> Result<(), StorageError>;

type RebuildFts5InTx =
    fn(&mut ActiveWriteTx<'_>, &dyn DAuthorityPort, &str, i64, i64) -> Result<(), StorageError>;

type EraseAndReindexInTx =
    fn(&mut ActiveWriteTx<'_>, &dyn DAuthorityPort, &[OpaqueId]) -> Result<usize, StorageError>;

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("valid id")
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("rt02-scope"),
        scope_kind: ScopeKind::Project,
        namespace_key: "ns-rt02".into(),
    }
}

fn memory(memory_id: &str, scope: &ScopeRef) -> Memory {
    Memory {
        memory_id: id(memory_id),
        memory_kind: "note".into(),
        scope_refs: vec![scope.clone()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "standard".into(),
        sensitivity: "normal".into(),
        created_at: "2026-12-02T00:00:00Z".into(),
        updated_at: "2026-12-02T00:00:00Z".into(),
    }
}

fn fence(memory_id: &str) -> AuthoritativeCanonicalFence {
    fence_at(memory_id, 1, 10)
}

fn fence_at(memory_id: &str, generation: u64, cursor: u64) -> AuthoritativeCanonicalFence {
    AuthoritativeCanonicalFence {
        target_kind: CanonicalFenceTargetKind::Memory,
        target_id: id(memory_id),
        memory_id: id(memory_id),
        d_fence_generation: generation,
        d_commit_cursor: cursor,
        i_permission_epoch: 1,
        reason_digest: "rt02-reason-digest".into(),
    }
}

fn temp_db_path(label: &str) -> std::path::PathBuf {
    use std::sync::atomic::{AtomicU64, Ordering};

    static NEXT_ID: AtomicU64 = AtomicU64::new(0);

    let unique_id = NEXT_ID.fetch_add(1, Ordering::Relaxed);
    let path = std::env::temp_dir().join(format!(
        "uow-atomicity-{label}-{}-{unique_id}.sqlite",
        std::process::id(),
    ));

    remove_db_files(&path);
    path
}

fn remove_db_files(path: &Path) {
    let _ = std::fs::remove_file(path);

    let mut wal_path = path.as_os_str().to_os_string();
    wal_path.push("-wal");
    let _ = std::fs::remove_file(std::path::PathBuf::from(wal_path));

    let mut shm_path = path.as_os_str().to_os_string();
    shm_path.push("-shm");
    let _ = std::fs::remove_file(std::path::PathBuf::from(shm_path));
}

fn count_rows(connection: &Connection, table: &str) -> i64 {
    let sql = format!("SELECT COUNT(*) FROM {table}");
    connection
        .query_row(&sql, [], |row| row.get(0))
        .expect("count rows")
}

fn search_request(query: &str, consistency: Fts5ConsistencyMode) -> Fts5SearchRequest {
    Fts5SearchRequest {
        partition_id: "p".into(),
        query: query.into(),
        limit: 20,
        consistency,
    }
}

#[test]
fn uow_atomicity_rolls_back_fence_and_index_together() {
    let path = temp_db_path("atomicity");
    let scope = scope();
    let mut store = SqliteMemoryStorage::open(&path).expect("open file storage");

    store
        .create_memory(memory("m1", &scope), std::slice::from_ref(&scope))
        .expect("seed m1");
    store
        .create_memory(memory("m2", &scope), std::slice::from_ref(&scope))
        .expect("seed m2");

    let authority = SqliteDAuthority;

    // Inject a failure after both the authoritative fence and a different
    // memory's FTS document have been written in the same transaction.
    {
        let mut tx = store.begin_write().expect("begin rollback transaction");

        authority
            .advance_fence(&mut tx, &fence("m1"))
            .expect("advance D fence");

        upsert_fts5_entry_in_tx(
            &mut tx,
            &authority,
            "m2",
            "v-m2",
            "indexed text",
            std::slice::from_ref(&scope),
        )
        .expect("write m2 FTS document");

        // Transaction-local visibility and drop rollback are asserted inside
        // the crate (`uow.rs` unit test); the rollback itself is verified
        // through an independent connection below.

        assert_eq!(
            upsert_fts5_entry_in_tx(
                &mut tx,
                &authority,
                "m1",
                "v-m1",
                "late",
                std::slice::from_ref(&scope),
            ),
            Err(StorageError::Forgotten)
        );

        // Deliberately do not commit: dropping the active UoW must roll back
        // both the fence and the successful FTS write.
        drop(tx);
    }

    {
        let connection = Connection::open(&path).expect("open read-only verification connection");

        assert_eq!(count_rows(&connection, "authoritative_canonical_fences"), 0);
        assert_eq!(count_rows(&connection, "fts5_documents"), 0);
        assert_eq!(count_rows(&connection, "memories_fts"), 0);
    }

    let response = store
        .search_fts5(
            &search_request("indexed", Fts5ConsistencyMode::NonStrict),
            std::slice::from_ref(&scope),
        )
        .unwrap_or_else(|error| panic!("search after rollback must not fail: {error:?}"));

    assert!(
        response.hits.is_empty(),
        "rolled-back FTS document must not be searchable"
    );

    // Commit control: the same fence and FTS writes must persist when the
    // caller commits the shared transaction.
    {
        let mut tx = store.begin_write().expect("begin commit transaction");

        authority
            .advance_fence(&mut tx, &fence("m1"))
            .expect("advance D fence in commit control");

        upsert_fts5_entry_in_tx(
            &mut tx,
            &authority,
            "m2",
            "v-m2",
            "indexed text",
            std::slice::from_ref(&scope),
        )
        .expect("write m2 FTS document in commit control");

        tx.commit().expect("commit control transaction");
    }

    {
        let connection = Connection::open(&path).expect("open committed verification connection");

        assert_eq!(count_rows(&connection, "authoritative_canonical_fences"), 1);
        assert_eq!(count_rows(&connection, "fts5_documents"), 1);
        assert_eq!(count_rows(&connection, "memories_fts"), 1);
    }

    drop(store);
    remove_db_files(&path);
}

#[test]
fn uow_fts_write_path_requires_active_write_tx() {
    let _: UpsertFts5InTx = upsert_fts5_entry_in_tx;
    let _: AdvanceWatermarkInTx = advance_fts5_watermark_in_tx;
    let _: RebuildFts5InTx = rebuild_fts5_index_in_tx;
    let _: EraseAndReindexInTx = erase_and_reindex_in_tx;

    let path = temp_db_path("visibility");
    let scope = scope();
    let mut store = SqliteMemoryStorage::open(&path).expect("open file storage");

    store
        .create_memory(memory("m1", &scope), std::slice::from_ref(&scope))
        .expect("seed m1");

    let authority = SqliteDAuthority;
    let mut tx = store.begin_write().expect("begin unit of work");

    upsert_fts5_entry_in_tx(
        &mut tx,
        &authority,
        "m1",
        "v-m1",
        "transactional text",
        std::slice::from_ref(&scope),
    )
    .expect("write FTS document in active transaction");

    {
        let connection = Connection::open(&path).expect("open pre-commit reader");
        assert_eq!(
            count_rows(&connection, "fts5_documents"),
            0,
            "uncommitted FTS writes must not be visible to another connection"
        );
    }

    tx.commit().expect("commit unit of work");

    {
        let connection = Connection::open(&path).expect("open post-commit reader");
        assert_eq!(
            count_rows(&connection, "fts5_documents"),
            1,
            "committed FTS write must be visible to another connection"
        );
    }

    drop(store);
    remove_db_files(&path);
}

fn test_uow_retry_config(backoff: Duration) -> UowRetryConfig {
    UowRetryConfig {
        max_attempts: 3,
        per_attempt_busy_timeout: Duration::from_millis(1),
        retry_backoff: backoff,
    }
}

fn read_busy_timeout_ms(connection: &Connection) -> i64 {
    connection
        .query_row("PRAGMA busy_timeout", [], |row| row.get(0))
        .expect("read busy timeout")
}

/// Drops any produced guard so the connection borrow ends before the test
/// inspects the connection again; only the error kind is observed.
fn begin_attempt(connection: &mut Connection, config: UowRetryConfig) -> Result<(), StorageError> {
    SqliteUnitOfWork::begin_with_config(connection, config).map(|_| ())
}

/// A writer initially encounters SQLITE_BUSY. The lock holder releases
/// its transaction while the writer is waiting between attempts.
#[test]
fn uow_begin_retries_and_succeeds_after_lock_release() {
    use std::sync::mpsc;
    use std::thread;

    let path = temp_db_path("retry-success");

    let blocker = Connection::open(&path).expect("open lock holder");
    blocker
        .execute_batch("BEGIN IMMEDIATE;")
        .expect("acquire write lock");

    let (started_tx, started_rx) = mpsc::channel();

    let release_thread = thread::spawn(move || {
        started_rx.recv().expect("writer started");

        // The writer's first attempt uses a 1ms busy timeout and then
        // waits for its configured 100ms retry backoff.
        thread::sleep(Duration::from_millis(10));

        blocker
            .execute_batch("ROLLBACK;")
            .expect("release write lock");
    });

    let worker_path = path.clone();

    let writer_thread = thread::spawn(move || {
        let mut connection = Connection::open(&worker_path).expect("open writer connection");

        // Verify that begin restores the caller's original timeout.
        connection
            .busy_timeout(Duration::from_secs(5))
            .expect("configure original timeout");

        started_tx.send(()).expect("notify writer started");

        let tx = SqliteUnitOfWork::begin_with_config(
            &mut connection,
            test_uow_retry_config(Duration::from_millis(100)),
        )
        .expect("begin succeeds after lock release");

        tx.commit().expect("commit retried transaction");

        assert_eq!(
            read_busy_timeout_ms(&connection),
            5_000,
            "commit must leave the original busy timeout intact"
        );
    });

    writer_thread.join().expect("writer thread succeeds");
    release_thread.join().expect("lock release thread succeeds");

    remove_db_files(&path);
}

/// A continuously held write lock exhausts the configured retry budget.
/// The same connection must remain usable after the lock is released.
#[test]
fn uow_begin_returns_lock_busy_after_retry_exhaustion() {
    let path = temp_db_path("retry-exhausted");

    let blocker = Connection::open(&path).expect("open lock holder");
    blocker
        .execute_batch("BEGIN IMMEDIATE;")
        .expect("acquire write lock");

    let mut connection = Connection::open(&path).expect("open writer");
    connection
        .busy_timeout(Duration::from_secs(5))
        .expect("configure original timeout");

    let result = begin_attempt(
        &mut connection,
        test_uow_retry_config(Duration::from_millis(1)),
    );

    match result {
        Err(StorageError::WriteLockBusy {
            attempts,
            timeout_ms,
        }) => {
            assert_eq!(
                attempts, 3,
                "attempt count must equal the configured upper limit"
            );
            assert_eq!(
                timeout_ms, 5,
                "timeout must include three attempts and two backoffs"
            );
        }
        other => panic!("expected WriteLockBusy, got {other:?}"),
    }

    assert_eq!(
        read_busy_timeout_ms(&connection),
        5_000,
        "failed begin must restore the original busy timeout"
    );

    blocker
        .execute_batch("ROLLBACK;")
        .expect("release write lock");

    // A failed begin must not poison the connection.
    let tx = SqliteUnitOfWork::begin(&mut connection)
        .expect("same connection must begin successfully after lock release");

    tx.commit().expect("commit after retry exhaustion");

    assert_eq!(read_busy_timeout_ms(&connection), 5_000);

    drop(connection);
    drop(blocker);
    remove_db_files(&path);
}

/// SQLITE_ERROR caused by an already-open transaction is not a lock
/// contention error and must fail immediately without retrying.
#[test]
fn uow_begin_does_not_retry_non_busy_sqlite_errors() {
    let path = temp_db_path("retry-non-busy");

    let mut connection = Connection::open(&path).expect("open connection");

    connection
        .busy_timeout(Duration::from_secs(5))
        .expect("configure original timeout");

    connection
        .execute_batch("BEGIN;")
        .expect("open an existing transaction");

    let result = begin_attempt(
        &mut connection,
        test_uow_retry_config(Duration::from_millis(100)),
    );

    assert!(matches!(
        result,
        Err(StorageError::WriteTransactionFailed { attempts: 1 })
    ));

    assert_eq!(
        read_busy_timeout_ms(&connection),
        5_000,
        "non-busy failure must also restore the original busy timeout"
    );

    connection
        .execute_batch("ROLLBACK;")
        .expect("rollback original transaction");

    // The failed nested BEGIN must not poison the connection.
    let tx = SqliteUnitOfWork::begin(&mut connection).expect("connection must remain usable");

    tx.commit().expect("commit subsequent transaction");

    drop(connection);
    remove_db_files(&path);
}

#[test]
fn rt02_stale_when_cursor_advances_without_generation_change() {
    let path = temp_db_path("rt02");
    let scope = scope();
    let mut store = SqliteMemoryStorage::open(&path).expect("open file storage");

    store
        .create_memory(memory("m1", &scope), std::slice::from_ref(&scope))
        .expect("seed m1");

    let initial_watermark = IndexWatermark {
        partition_id: "p".into(),
        partition_kind: IndexPartitionKind::Fts5,
        applied_through: CanonicalCommitCursor::new(1),
        applied_fence_cursor: None,
        permission_epoch: None,
        applied_lifecycle_cursor: Some(LifecycleEventCursor::new(0)),
        index_generation: 7,
        schema_version: Some("2".into()),
        has_gap: false,
    };

    {
        let mut tx = store
            .begin_write()
            .expect("begin initial watermark transaction");
        advance_fts5_watermark_in_tx(&mut tx, &initial_watermark)
            .expect("write initial FTS watermark");
        tx.commit().expect("commit initial watermark");
    }

    {
        let mut tx = store.begin_write().expect("begin D fence transaction");
        SqliteDAuthority
            .advance_fence(&mut tx, &fence_at("m1", 3, 5))
            .expect("advance D fence with cursor 5 and generation 3");
        tx.commit().expect("commit D fence");
    }

    let generation_before: i64 = {
        let connection = Connection::open(&path).expect("open watermark reader");
        connection
            .query_row(
                "SELECT generation FROM fts5_index_watermarks WHERE partition_id = ?1",
                ["p"],
                |row| row.get(0),
            )
            .expect("read watermark generation before cursor catch-up")
    };
    assert_eq!(generation_before, 7);

    assert_eq!(
        store
            .search_fts5(
                &search_request("anything", Fts5ConsistencyMode::Strict),
                std::slice::from_ref(&scope),
            )
            .err(),
        Some(StorageError::StaleVersion),
        "the authoritative cursor advancing from 1 to 5 must make the index stale"
    );

    let generation_after_stale: i64 = {
        let connection = Connection::open(&path).expect("open watermark reader");
        connection
            .query_row(
                "SELECT generation FROM fts5_index_watermarks WHERE partition_id = ?1",
                ["p"],
                |row| row.get(0),
            )
            .expect("read watermark generation after stale search")
    };
    assert_eq!(generation_after_stale, 7);

    let caught_up_watermark = IndexWatermark {
        partition_id: "p".into(),
        partition_kind: IndexPartitionKind::Fts5,
        applied_through: CanonicalCommitCursor::new(5),
        applied_fence_cursor: None,
        permission_epoch: None,
        applied_lifecycle_cursor: Some(LifecycleEventCursor::new(0)),
        index_generation: 7,
        schema_version: Some("2".into()),
        has_gap: false,
    };

    {
        let mut tx = store
            .begin_write()
            .expect("begin watermark catch-up transaction");
        advance_fts5_watermark_in_tx(&mut tx, &caught_up_watermark)
            .expect("advance applied canonical cursor without changing generation");
        tx.commit().expect("commit watermark catch-up");
    }

    let generation_after_catch_up: i64 = {
        let connection = Connection::open(&path).expect("open watermark reader");
        connection
            .query_row(
                "SELECT generation FROM fts5_index_watermarks WHERE partition_id = ?1",
                ["p"],
                |row| row.get(0),
            )
            .expect("read watermark generation after cursor catch-up")
    };
    assert_eq!(generation_after_catch_up, 7);

    let response = store
        .search_fts5(
            &search_request("anything", Fts5ConsistencyMode::Strict),
            std::slice::from_ref(&scope),
        )
        .unwrap_or_else(|error| panic!("caught-up strict search must succeed: {error:?}"));

    assert_eq!(response.completeness, Fts5SearchCompleteness::Complete);

    drop(store);
    remove_db_files(&path);
}

```

## 4. 目标（只做 LC-09，不要扩到 LC-08 / LC-10 / LC-11）

在 `ActiveWriteTx::commit()` 的**提交边界**上做一次可判定的 evidence 复验：

1. 提交前，在**同一个事务内**校验本事务写入的权威事实与水位/证据一致。校验什么由你依据上面的 `DAuthorityPort` 与既有表结构决定，但必须：
   - 只读**已有**权威来源（`authoritative_canonical_fences` / `canonical_authority_watermarks` / `canonical_commit_authority`），不许新造第二个权威；
   - 不许新增 watermark 转换入口（AID-2026-831 的唯一转换不动）；
   - 不许新开连接、不许改 `BEGIN`/`COMMIT` 的既有语义、不许在 `commit()` 里再开事务。
2. 不一致时 **fail-closed**：返回明确错误变体，事务**不提交**（必须真正回滚，不能只是返回错误把连接留在打开事务里），错误必须能被测试用 `assert_eq!` / `assert!(matches!)` 捕捉。
3. 不允许 `#[allow(...)]`；不允许删既有测试；不允许降级既有断言；不允许改 `scripts/ci/**`、baseline、allowlist、门禁配置。
4. 新测试放 `crates/memory-storage-sqlite/tests/`（文件名你定，建议 `uow_commit_boundary.rs`），必须能独立跑 `cargo test -p memory-storage-sqlite --test <文件名>`，至少覆盖：
   - 一致 → 提交成功（数据真的落盘，用独立连接读）；
   - 不一致 → 不提交、返回指定错误、独立连接看到零行 / 旧值；
   - 错误后同一连接仍可继续用（能再 `begin_write()` 并成功写入，无脏事务残留）。
5. 若因"表不存在"而无法校验（例如无 schema 的内存连接上的既有单测），必须有明确、可解释、可测的降级口径；**这个降级必须是"没有权威表 ⇒ 没有权威事实可校验"，不能是"读失败就放行"**。

## 5. 输出格式（严格）

按顺序给出：

1. **方案说明**（≤15 行）：校验的不变式是什么、为什么它等价于"权威事实与 evidence/水位一致"、为什么不需要第二个权威。
2. **逐处改动**：每处 `文件路径` + `old` 代码块 + `new` 代码块（old 必须与上面给的全文逐字一致，能被我直接做字符串替换）。不要给 unified diff 的 `@@` 行号，只要 old/new 两块。
3. **新文件全文**（测试文件）：一个 ```rust 围栏，完整可编译。
4. **语义折中**：有就逐条写清代价与触发条件；没有就写 "无"。
5. **风险清单**：≤5 条，只写真实存在的（例如与 #2416 的 lib.rs 冲突面、与既有内存单测的兼容）。

不要输出多余寒暄。不要贴我没要求的、与本次改动无关的文件。
