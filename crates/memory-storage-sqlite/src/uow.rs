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
                        expectations: CommitExpectations::default(),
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

/// Commit-boundary verification failure.
///
/// Each authority dimension has its own variant so callers can tell a
/// permission, forget-fence, and revision conflict apart.
#[derive(Debug)]
pub enum UowCommitError {
    /// The I PermissionEpoch watermark moved away from the expected value.
    PermissionEpochMismatch { expected: u64, actual: u64 },

    /// The D ForgetFence generation moved away from the expected value.
    ForgetFenceMismatch { expected: u64, actual: u64 },

    /// The memory's aggregate revision moved away from the expected value.
    RevisionMismatch {
        memory_id: String,
        expected: u64,
        actual: u64,
    },

    /// A read or COMMIT failed; the unit of work was already rolled back.
    Storage(StorageError),
}

impl From<UowCommitError> for StorageError {
    fn from(error: UowCommitError) -> Self {
        match error {
            UowCommitError::PermissionEpochMismatch { .. }
            | UowCommitError::ForgetFenceMismatch { .. }
            | UowCommitError::RevisionMismatch { .. } => StorageError::StaleVersion,

            UowCommitError::Storage(error) => error,
        }
    }
}

/// Caller-declared expectations. An absent dimension is not verified, which
/// preserves the commit semantics of call sites not yet wired to authority.
#[derive(Debug, Default)]
struct CommitExpectations {
    permission_epoch: Option<u64>,
    forget_fence_generation: Option<u64>,
    revisions: Vec<(String, u64)>,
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
    expectations: CommitExpectations,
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

    /// Declares the expected I PermissionEpoch.
    pub fn expect_permission_epoch(&mut self, expected: u64) {
        self.expectations.permission_epoch = Some(expected);
    }

    /// Declares the expected D ForgetFence generation.
    pub fn expect_forget_fence_generation(&mut self, expected: u64) {
        self.expectations.forget_fence_generation = Some(expected);
    }

    /// Declares the expected aggregate revision for a memory.
    pub fn expect_revision(&mut self, memory_id: impl Into<String>, expected: u64) {
        let memory_id = memory_id.into();
        if let Some((_, value)) = self
            .expectations
            .revisions
            .iter_mut()
            .find(|(id, _)| id == &memory_id)
        {
            *value = expected;
        } else {
            self.expectations.revisions.push((memory_id, expected));
        }
    }

    /// Reads a nonnegative integer from the existing transaction.
    fn read_u64(&self, sql: &str, parameter: Option<&str>) -> Result<u64, UowCommitError> {
        let value: i64 = match parameter {
            Some(id) => self.connection.query_row(sql, [id], |row| row.get(0)),
            None => self.connection.query_row(sql, [], |row| row.get(0)),
        }
        .map_err(|_| UowCommitError::Storage(StorageError::TransactionUnavailable))?;

        u64::try_from(value)
            .map_err(|_| UowCommitError::Storage(StorageError::TransactionUnavailable))
    }

    /// Re-verifies declared expectations using the same transaction. Each
    /// dimension fails closed on its own.
    fn verify_commit_boundary(&self) -> Result<(), UowCommitError> {
        if let Some(expected) = self.expectations.permission_epoch {
            let actual = self.read_u64(
                "SELECT max_i_permission_epoch FROM canonical_authority_watermarks WHERE singleton=1",
                None,
            )?;
            if actual != expected {
                return Err(UowCommitError::PermissionEpochMismatch { expected, actual });
            }
        }

        if let Some(expected) = self.expectations.forget_fence_generation {
            let actual = self.read_u64(
                "SELECT max_d_fence_generation FROM canonical_authority_watermarks WHERE singleton=1",
                None,
            )?;
            if actual != expected {
                return Err(UowCommitError::ForgetFenceMismatch { expected, actual });
            }
        }

        for (memory_id, expected) in &self.expectations.revisions {
            let actual = self.read_u64(
                "SELECT COALESCE(MAX(version_number),0) FROM versions WHERE memory_id=?1",
                Some(memory_id),
            )?;
            if actual != *expected {
                return Err(UowCommitError::RevisionMismatch {
                    memory_id: memory_id.clone(),
                    expected: *expected,
                    actual,
                });
            }
        }

        Ok(())
    }

    /// The single commit point of the unit of work.
    ///
    /// Declared PermissionEpoch, ForgetFence, and Revision expectations are
    /// re-verified at the commit boundary. 在提交边界复验，失败即整体回滚。
    pub fn commit(mut self) -> Result<(), UowCommitError> {
        if let Err(error) = self.verify_commit_boundary() {
            let _ = self.connection.execute_batch("ROLLBACK");
            self.committed = true;
            return Err(error);
        }

        self.connection
            .execute_batch("COMMIT")
            .map_err(|_| UowCommitError::Storage(StorageError::TransactionUnavailable))?;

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
