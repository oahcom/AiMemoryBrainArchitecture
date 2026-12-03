//! SQLite single-writer transaction coordinator.
//!
//! All production write transactions in memory-event-store-sqlite
//! must be opened through SqliteUnitOfWork.
//!
//! A successful begin acquires exactly one BEGIN IMMEDIATE transaction
//! on the supplied connection.
//!
//! ActiveWriteTx owns the transaction lifecycle but borrows the
//! underlying connection. Statements executed through connection()
//! participate in the active transaction.
//!
//! Explicit commit is required for successful completion.
//! Dropping an uncommitted guard attempts ROLLBACK.
//!
//! This module is crate-private. It deliberately does not expose
//! raw transaction management to downstream crates.

use rusqlite::{Connection, Result as SqliteResult};

/// Namespace for the single SQLite write transaction entry point.
pub(crate) struct SqliteUnitOfWork;

impl SqliteUnitOfWork {
    /// Begin the crate's only supported immediate write transaction.
    ///
    /// The exclusive connection borrow prevents another coordinated
    /// transaction from being started through the same connection
    /// while this guard remains alive.
    pub(crate) fn begin(connection: &mut Connection) -> SqliteResult<ActiveWriteTx<'_>> {
        connection.execute_batch("BEGIN IMMEDIATE")?;

        Ok(ActiveWriteTx {
            connection,
            committed: false,
        })
    }
}

/// Exclusive owner of an active SQLite write transaction.
///
/// The guard borrows its connection rather than owning it.
/// Only `commit(self)` can mark the transaction as successfully committed.
///
/// An uncommitted guard attempts rollback when dropped.
pub(crate) struct ActiveWriteTx<'c> {
    connection: &'c Connection,
    committed: bool,
}

impl ActiveWriteTx<'_> {
    /// Access the connection participating in this transaction.
    ///
    /// Consumers may execute SQL but must not start, commit, or roll back
    /// transactions independently.
    pub(crate) fn connection(&self) -> &Connection {
        self.connection
    }

    /// Explicitly commit the active transaction.
    ///
    /// If COMMIT fails, `committed` remains false and Drop attempts rollback.
    pub(crate) fn commit(mut self) -> SqliteResult<()> {
        self.connection.execute_batch("COMMIT")?;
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
