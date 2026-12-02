//! Single SQLite write coordinator (`#2180` `BR-01` / `NT-06`).
//!
//! One `SqliteUnitOfWork::begin` is exactly one `BEGIN IMMEDIATE` on the
//! caller's connection. Adapters receive `&mut ActiveWriteTx` and must never
//! start a nested transaction, open a second connection, or commit on their
//! own: only the owner of the `ActiveWriteTx` may commit.

use crate::SqliteMemoryStorage;
use memory_storage::StorageError;
use rusqlite::{Connection, Transaction, TransactionBehavior};

/// Namespace for opening the single write transaction of a unit of work.
pub struct SqliteUnitOfWork;

impl SqliteUnitOfWork {
    /// Opens the one and only `BEGIN IMMEDIATE` for this unit of work.
    pub fn begin(connection: &mut Connection) -> Result<ActiveWriteTx<'_>, StorageError> {
        let tx = connection
            .transaction_with_behavior(TransactionBehavior::Immediate)
            .map_err(|_| StorageError::TransactionUnavailable)?;

        Ok(ActiveWriteTx { tx })
    }
}

impl SqliteMemoryStorage {
    /// Opens the single write transaction for this storage handle.
    pub fn begin_write(&mut self) -> Result<ActiveWriteTx<'_>, StorageError> {
        SqliteUnitOfWork::begin(&mut self.connection)
    }
}

/// Exclusive write handle produced by the single `BEGIN IMMEDIATE`.
pub struct ActiveWriteTx<'conn> {
    tx: Transaction<'conn>,
}

impl ActiveWriteTx<'_> {
    /// The connection bound to this transaction. Statements executed here run
    /// inside it; there is no second connection to reach.
    pub fn connection(&self) -> &Connection {
        &self.tx
    }

    /// Adapters must never nest. The attempt is real — SQLite rejects `BEGIN`
    /// inside an open transaction — and always fails closed.
    pub fn begin_nested(&self) -> Result<(), StorageError> {
        let _ = self.tx.execute_batch("BEGIN IMMEDIATE");
        Err(StorageError::TransactionUnavailable)
    }

    /// The single commit point of the unit of work.
    pub fn commit(self) -> Result<(), StorageError> {
        self.tx
            .commit()
            .map_err(|_| StorageError::TransactionUnavailable)
    }
}
