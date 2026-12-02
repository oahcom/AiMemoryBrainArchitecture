//! One transaction boundary over one SQLite connection.
//!
//! The two adapters each open their own connection, and `brain-cli` used to
//! open two databases per run. Nothing in the tree could say "this run is one
//! transaction", and a caller who nested `BEGIN` got SQLite's own savepoint-ish
//! behaviour instead of a refusal. This type is the smallest honest step:
//!
//! * one connection, owned ([`SqliteUnitOfWork::open`]) or borrowed
//!   ([`SqliteUnitOfWork::borrow`]);
//! * one transaction at a time -- a second `begin_immediate` is an error, not a
//!   silent savepoint;
//! * `Drop` rolls back whatever was still open, and never panics doing it.
//!
//! ponytail: this does not make the two adapters share a connection. They still
//! take a path and open their own. Sharing needs a single owned `Connection`
//! handed to `SqliteMemoryStorage::from_connection` and
//! `SqliteEventStore::from_connection`; until then nothing may claim
//! cross-adapter atomicity.

use crate::enable_wal;
use memory_storage::StorageError;
use rusqlite::Connection;
use std::fmt;
use std::path::Path;
use std::time::Duration;

/// Why a unit-of-work operation did not happen.
#[derive(Debug)]
pub enum UnitOfWorkError {
    /// A transaction is already open on this connection. Nested boundaries are
    /// refused: a savepoint would let the inner boundary commit work the outer
    /// one still has to decide on.
    TransactionAlreadyActive,
    /// `commit` or `rollback` with no open transaction.
    NoActiveTransaction,
    /// `BEGIN IMMEDIATE` failed. The wrapped error keeps busy/locked/read-only
    /// distinguishable from a refused nesting.
    Begin(rusqlite::Error),
    /// `COMMIT` failed; the transaction is still open and `Drop` will roll back.
    Commit(rusqlite::Error),
    /// `ROLLBACK` failed. Reported to an explicit caller; `Drop` ignores it.
    Rollback(rusqlite::Error),
}

impl fmt::Display for UnitOfWorkError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::TransactionAlreadyActive => {
                write!(formatter, "a transaction is already active")
            }
            Self::NoActiveTransaction => write!(formatter, "no active transaction"),
            Self::Begin(error) => {
                write!(formatter, "failed to begin immediate transaction: {error}")
            }
            Self::Commit(error) => write!(formatter, "failed to commit transaction: {error}"),
            Self::Rollback(error) => write!(formatter, "failed to roll back transaction: {error}"),
        }
    }
}

impl std::error::Error for UnitOfWorkError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            Self::Begin(error) | Self::Commit(error) | Self::Rollback(error) => Some(error),
            Self::TransactionAlreadyActive | Self::NoActiveTransaction => None,
        }
    }
}

enum ConnectionHandle<'a> {
    Owned(Connection),
    Borrowed(&'a Connection),
}

/// One connection and, at most, one transaction on it.
pub struct SqliteUnitOfWork<'a> {
    handle: ConnectionHandle<'a>,
    active: bool,
}

impl SqliteUnitOfWork<'static> {
    /// Open `path` with the same pragmas the storage adapter applies, and own
    /// the connection.
    pub fn open(path: impl AsRef<Path>) -> Result<Self, StorageError> {
        let connection =
            Connection::open(path).map_err(|_| StorageError::TransactionUnavailable)?;
        connection
            .busy_timeout(Duration::from_secs(5))
            .map_err(|_| StorageError::TransactionUnavailable)?;
        enable_wal(&connection).map_err(|_| StorageError::TransactionUnavailable)?;
        connection
            .execute_batch(
                "PRAGMA synchronous = FULL;
             PRAGMA foreign_keys = ON;
             PRAGMA busy_timeout = 5000;",
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;

        Ok(Self {
            handle: ConnectionHandle::Owned(connection),
            active: false,
        })
    }
}

impl<'a> SqliteUnitOfWork<'a> {
    /// Wrap a connection the caller already owns. The unit of work borrows it
    /// for `'a` and never outlives it.
    pub fn borrow(connection: &'a Connection) -> Self {
        Self {
            handle: ConnectionHandle::Borrowed(connection),
            active: false,
        }
    }

    pub fn connection(&self) -> &Connection {
        match &self.handle {
            ConnectionHandle::Owned(connection) => connection,
            ConnectionHandle::Borrowed(connection) => connection,
        }
    }

    /// Start a write transaction. Fails closed when one is already open.
    pub fn begin_immediate(&mut self) -> Result<(), UnitOfWorkError> {
        if self.active {
            return Err(UnitOfWorkError::TransactionAlreadyActive);
        }

        self.connection()
            .execute_batch("BEGIN IMMEDIATE")
            .map_err(UnitOfWorkError::Begin)?;

        self.active = true;
        Ok(())
    }

    pub fn commit(&mut self) -> Result<(), UnitOfWorkError> {
        if !self.active {
            return Err(UnitOfWorkError::NoActiveTransaction);
        }

        self.connection()
            .execute_batch("COMMIT")
            .map_err(UnitOfWorkError::Commit)?;

        // Only a successful COMMIT clears the flag: a failed one leaves the
        // transaction open for an explicit rollback or for `Drop`.
        self.active = false;
        Ok(())
    }

    pub fn rollback(&mut self) -> Result<(), UnitOfWorkError> {
        if !self.active {
            return Err(UnitOfWorkError::NoActiveTransaction);
        }

        self.connection()
            .execute_batch("ROLLBACK")
            .map_err(UnitOfWorkError::Rollback)?;

        self.active = false;
        Ok(())
    }
}

impl Drop for SqliteUnitOfWork<'_> {
    fn drop(&mut self) {
        if self.active {
            // Best effort: a failed rollback during unwind must not panic a
            // second time, so the error is dropped on purpose.
            let _ = self.connection().execute_batch("ROLLBACK");
            self.active = false;
        }
    }
}
