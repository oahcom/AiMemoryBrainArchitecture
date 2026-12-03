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
use rusqlite::{Connection, Error as SqliteError, ErrorCode, OptionalExtension, Params, Row};
use std::thread;
use std::time::Duration;

/// Default maximum number of BEGIN IMMEDIATE attempts.
///
pub const DEFAULT_UOW_MAX_ATTEMPTS: u32 = 3;

/// Default SQLite busy timeout for each individual attempt.
///
/// This is deliberately smaller than SqliteMemoryStorage's normal
/// five-second connection timeout.
///
pub const DEFAULT_UOW_BUSY_TIMEOUT: Duration = Duration::from_millis(500);

/// Default delay between retryable attempts.
///
pub const DEFAULT_UOW_RETRY_BACKOFF: Duration = Duration::from_millis(10);

// Calibration evidence:
// - concurrent_identical_idempotency_requests_replay_one_durable_receipt:
//   the previous 50ms total budget caused legitimate concurrent idempotent
//   writers to exhaust retries. A 500ms per-attempt timeout provides
//   sufficient contention tolerance for millisecond-scale serialized writes.
// - file_db_busy_timeout_bounds_wait_for_long_immediate_transaction:
//   external long-held write locks must still exhaust the bounded retry
//   budget and return WriteLockBusy within the 2-second upper bound.
//
// Total retry budget:
//   3 * 500ms + 2 * 10ms = 1520ms.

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
    /// Opens BEGIN IMMEDIATE using the caller's configured busy timeout.
    ///
    /// The connection's own timeout is authoritative. A single attempt
    /// avoids multiplying the caller's configured lock-wait budget.
    pub fn begin(connection: &mut Connection) -> Result<ActiveWriteTx<'_>, StorageError> {
        let config = Self::config_from_connection(connection)?;
        Self::begin_with_config(connection, config)
    }

    /// Derives a single-attempt retry policy from the connection's
    /// currently configured SQLite busy timeout.
    fn config_from_connection(connection: &Connection) -> Result<UowRetryConfig, StorageError> {
        let timeout_ms: i64 = connection
            .query_row("PRAGMA busy_timeout", [], |row| row.get(0))
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let timeout_ms =
            u64::try_from(timeout_ms).map_err(|_| StorageError::TransactionUnavailable)?;

        Ok(UowRetryConfig {
            max_attempts: 1,
            per_attempt_busy_timeout: Duration::from_millis(timeout_ms),
            retry_backoff: Duration::ZERO,
        })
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

                    let begin_authority_watermarks =
                        match read_begin_authority_watermarks(connection) {
                            Ok(watermarks) => watermarks,
                            Err(error) => {
                                if connection.execute_batch("ROLLBACK").is_err() {
                                    return Err(StorageError::TransactionUnavailable);
                                }
                                return Err(error);
                            }
                        };

                    return Ok(ActiveWriteTx {
                        connection,
                        begin_authority_watermarks,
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

/// Reads the authority watermark snapshot taken when the transaction opens.
///
/// A database without the watermark table has no watermark to hold monotonic.
fn read_begin_authority_watermarks(
    connection: &Connection,
) -> Result<Option<(i64, i64)>, StorageError> {
    let table_exists: bool = connection
        .query_row(
            "SELECT EXISTS(
                 SELECT 1
                 FROM sqlite_schema
                 WHERE type = 'table'
                   AND name = 'canonical_authority_watermarks'
             )",
            [],
            |row| row.get(0),
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;

    if !table_exists {
        return Ok(None);
    }

    let watermarks: Option<(i64, i64)> = connection
        .query_row(
            "SELECT max_d_fence_generation, max_i_permission_epoch
             FROM canonical_authority_watermarks
             WHERE singleton = 1",
            [],
            |row| Ok((row.get(0)?, row.get(1)?)),
        )
        .optional()
        .map_err(|_| StorageError::TransactionUnavailable)?;

    let watermarks = watermarks.ok_or(StorageError::CommitEvidenceMismatch)?;

    if watermarks.0 < 0 || watermarks.1 < 0 {
        return Err(StorageError::CommitEvidenceMismatch);
    }

    Ok(Some(watermarks))
}

/// Revalidates the existing D-authority facts and their persisted watermarks.
///
/// Fence facts and their watermarks form one validation group. The commit
/// cursor authority is an independent, optional validation group.
fn validate_commit_evidence(
    connection: &Connection,
    begin_authority_watermarks: Option<(i64, i64)>,
) -> Result<(), StorageError> {
    let authority_tables: (i64, i64, i64) = connection
        .query_row(
            "SELECT
                 COALESCE(SUM(CASE WHEN name = 'authoritative_canonical_fences' THEN 1 ELSE 0 END), 0),
                 COALESCE(SUM(CASE WHEN name = 'canonical_authority_watermarks' THEN 1 ELSE 0 END), 0),
                 COALESCE(SUM(CASE WHEN name = 'canonical_commit_authority' THEN 1 ELSE 0 END), 0)
             FROM sqlite_schema
             WHERE type = 'table'
               AND name IN (
                   'authoritative_canonical_fences',
                   'canonical_authority_watermarks',
                   'canonical_commit_authority'
               )",
            [],
            |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)),
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;

    let (fences_table, watermarks_table, commit_authority_table) = authority_tables;

    if fences_table == 1 && watermarks_table == 1 {
        let fence_maxima: (i64, i64) = connection
            .query_row(
                "SELECT
                     COALESCE(MAX(d_fence_generation), 0),
                     COALESCE(MAX(i_permission_epoch), 0)
                 FROM authoritative_canonical_fences",
                [],
                |row| Ok((row.get(0)?, row.get(1)?)),
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let current_watermarks: Option<(i64, i64)> = connection
            .query_row(
                "SELECT max_d_fence_generation, max_i_permission_epoch
                 FROM canonical_authority_watermarks
                 WHERE singleton = 1",
                [],
                |row| Ok((row.get(0)?, row.get(1)?)),
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let current_watermarks = current_watermarks.ok_or(StorageError::CommitEvidenceMismatch)?;

        let (fence_generation, fence_epoch) = fence_maxima;
        let (current_generation, current_epoch) = current_watermarks;

        if fence_generation < 0 || fence_epoch < 0 || current_generation < 0 || current_epoch < 0 {
            return Err(StorageError::CommitEvidenceMismatch);
        }

        if let Some((begin_generation, begin_epoch)) = begin_authority_watermarks {
            if current_generation < begin_generation || current_epoch < begin_epoch {
                return Err(StorageError::CommitEvidenceMismatch);
            }
        }
    } else if fences_table != 0 || watermarks_table != 0 {
        return Err(StorageError::CommitEvidenceMismatch);
    }

    if commit_authority_table == 1 {
        let canonical_commit_cursor: Option<i64> = connection
            .query_row(
                "SELECT max_d_commit_cursor
                 FROM canonical_commit_authority
                 WHERE singleton = 1",
                [],
                |row| row.get(0),
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let canonical_commit_cursor =
            canonical_commit_cursor.ok_or(StorageError::CommitEvidenceMismatch)?;

        if canonical_commit_cursor < 0 {
            return Err(StorageError::CommitEvidenceMismatch);
        }
    }

    Ok(())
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
    begin_authority_watermarks: Option<(i64, i64)>,
    committed: bool,
}

fn skip_sql_whitespace_and_comments(sql: &[u8], mut index: usize) -> usize {
    loop {
        while index < sql.len() && sql[index].is_ascii_whitespace() {
            index += 1;
        }
        if sql.get(index..index + 2) == Some(b"--") {
            index += 2;
            while index < sql.len() && sql[index] != b'\n' {
                index += 1;
            }
        } else if sql.get(index..index + 2) == Some(b"/*") {
            index += 2;
            while index + 1 < sql.len() && &sql[index..index + 2] != b"*/" {
                index += 1;
            }
            index = (index + 2).min(sql.len());
        } else {
            return index;
        }
    }
}

fn validate_participant_dml_sql(sql: &str) -> rusqlite::Result<()> {
    let bytes = sql.as_bytes();
    let start = skip_sql_whitespace_and_comments(bytes, 0);
    let end = bytes[start..]
        .iter()
        .position(|byte| !byte.is_ascii_alphabetic())
        .map_or(bytes.len(), |offset| start + offset);
    let keyword = &bytes[start..end];

    const FORBIDDEN: &[&[u8]] = &[
        b"BEGIN",
        b"COMMIT",
        b"END",
        b"ROLLBACK",
        b"SAVEPOINT",
        b"RELEASE",
        b"ATTACH",
        b"DETACH",
        b"VACUUM",
        b"PRAGMA",
    ];
    if FORBIDDEN
        .iter()
        .any(|forbidden| keyword.eq_ignore_ascii_case(forbidden))
    {
        return Err(rusqlite::Error::InvalidQuery);
    }

    let mut index = 0;
    while index < bytes.len() {
        if bytes.get(index..index + 2) == Some(b"--") || bytes.get(index..index + 2) == Some(b"/*")
        {
            index = skip_sql_whitespace_and_comments(bytes, index);
            continue;
        }

        let quote_end = match bytes[index] {
            b'\'' | b'"' | b'`' => Some(bytes[index]),
            b'[' => Some(b']'),
            _ => None,
        };
        if let Some(close) = quote_end {
            index += 1;
            while index < bytes.len() {
                if bytes[index] == close {
                    if bytes.get(index + 1) == Some(&close) && close != b']' {
                        index += 2;
                        continue;
                    }
                    index += 1;
                    break;
                }
                index += 1;
            }
            continue;
        }

        if bytes[index] == b';' && skip_sql_whitespace_and_comments(bytes, index + 1) < bytes.len()
        {
            return Err(rusqlite::Error::InvalidQuery);
        }
        index += 1;
    }

    Ok(())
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

    /// Execute a SQL statement inside the active write transaction.
    pub fn execute<P: Params>(&self, sql: &str, params: P) -> rusqlite::Result<usize> {
        validate_participant_dml_sql(sql)?;
        self.connection.execute(sql, params)
    }

    /// Query one row inside the active write transaction.
    pub fn query_row<T, P, F>(&self, sql: &str, params: P, f: F) -> rusqlite::Result<T>
    where
        P: Params,
        F: FnOnce(&Row<'_>) -> rusqlite::Result<T>,
    {
        validate_participant_dml_sql(sql)?;
        self.connection.query_row(sql, params, f)
    }

    /// Return the row ID generated by the most recent INSERT.
    pub fn last_insert_rowid(&self) -> i64 {
        self.connection.last_insert_rowid()
    }

    /// The single commit point of the unit of work.
    pub fn commit(mut self) -> Result<(), StorageError> {
        if let Err(error) =
            validate_commit_evidence(self.connection, self.begin_authority_watermarks)
        {
            if self.connection.execute_batch("ROLLBACK").is_err() {
                self.committed = true;
                return Err(StorageError::TransactionUnavailable);
            }

            // The transaction has already been rolled back explicitly.
            // Prevent Drop from attempting a second rollback.
            self.committed = true;
            return Err(error);
        }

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

#[cfg(test)]
mod active_write_tx_guard_tests {
    use super::*;

    #[test]
    fn participant_cannot_control_or_end_the_active_transaction() {
        let connection = rusqlite::Connection::open_in_memory().unwrap();
        connection.execute_batch("BEGIN IMMEDIATE").unwrap();
        let tx = ActiveWriteTx {
            connection: &connection,
            begin_authority_watermarks: None,
            committed: false,
        };

        for sql in [
            "COMMIT",
            "ROLLBACK",
            "/* bypass */ COMMIT",
            "-- comment\nROLLBACK",
            "BEGIN IMMEDIATE",
            "SAVEPOINT s1",
            "RELEASE s1",
            "PRAGMA user_version = 1",
            "ATTACH DATABASE ':memory:' AS extra",
            "SELECT 1; COMMIT",
        ] {
            assert!(matches!(
                tx.execute(sql, []),
                Err(rusqlite::Error::InvalidQuery)
            ));
            assert!(!connection.is_autocommit());
            assert_eq!(
                tx.query_row("SELECT 1", [], |row| row.get::<_, i64>(0))
                    .unwrap(),
                1
            );
        }

        for sql in ["COMMIT", "SELECT 1; ROLLBACK"] {
            assert!(matches!(
                tx.query_row(sql, [], |row| row.get::<_, i64>(0)),
                Err(rusqlite::Error::InvalidQuery)
            ));
            assert!(!connection.is_autocommit());
        }

        assert_eq!(
            tx.query_row("SELECT 'COMMIT; ROLLBACK'", [], |row| {
                row.get::<_, String>(0)
            })
            .unwrap(),
            "COMMIT; ROLLBACK"
        );
        assert!(!connection.is_autocommit());

        drop(tx);
        assert!(connection.is_autocommit());
    }
}
