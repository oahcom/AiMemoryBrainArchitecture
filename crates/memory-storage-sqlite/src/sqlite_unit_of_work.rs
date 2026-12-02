use std::cell::RefCell;
use std::path::Path;
use std::sync::Mutex;
use std::time::Duration;

use rusqlite::{Connection, Transaction, TransactionBehavior};

/// Shared SQLite connection and transaction infrastructure.
///
/// The connection is owned by this object exactly once. Multiple adapters
/// must share the same `Arc<SqliteUnitOfWork>` to participate in the same
/// physical transaction.
pub struct SqliteUnitOfWork {
    connection: Mutex<Connection>,
    config: UowConfig,
}

/// Caller-supplied SQLite connection configuration.
///
/// `[待实测校准]`: production busy-timeout values must be selected by callers
/// using repository-specific concurrency and integration-test evidence.
#[derive(Clone, Debug)]
pub struct UowConfig {
    /// `[待实测校准]` Caller-supplied SQLite busy timeout.
    pub busy_timeout: Duration,
}

thread_local! {
    /// Tracks active UoW callbacks on the current thread.
    ///
    /// This detects recursive calls on the same thread. It does not detect
    /// re-entry from another thread; see the documented limitation below.
    static ACTIVE_UOWS: RefCell<Vec<usize>> = const { RefCell::new(Vec::new()) };
}

struct ActiveUowGuard {
    key: usize,
}

impl ActiveUowGuard {
    fn enter(key: usize) -> Result<Self, rusqlite::Error> {
        let already_active =
            ACTIVE_UOWS.with(|active| active.borrow().iter().any(|candidate| *candidate == key));

        if already_active {
            return Err(rusqlite::Error::SqliteFailure(
                rusqlite::ffi::Error::new(rusqlite::ffi::SQLITE_MISUSE),
                Some("nested SqliteUnitOfWork transaction rejected".to_owned()),
            ));
        }

        ACTIVE_UOWS.with(|active| active.borrow_mut().push(key));

        Ok(Self { key })
    }
}

impl Drop for ActiveUowGuard {
    fn drop(&mut self) {
        ACTIVE_UOWS.with(|active| {
            let mut active = active.borrow_mut();

            if let Some(index) = active.iter().rposition(|key| *key == self.key) {
                active.remove(index);
            }
        });
    }
}

impl SqliteUnitOfWork {
    /// Opens a SQLite connection and applies the supplied configuration.
    pub fn open<P: AsRef<Path>>(path: P, config: UowConfig) -> Result<Self, rusqlite::Error> {
        let connection = Connection::open(path)?;
        Self::from_connection(connection, config)
    }

    /// Opens an in-memory SQLite connection and applies the supplied config.
    pub fn in_memory(config: UowConfig) -> Result<Self, rusqlite::Error> {
        let connection = Connection::open_in_memory()?;
        Self::from_connection(connection, config)
    }

    /// Takes ownership of an existing SQLite connection.
    pub fn from_connection(
        connection: Connection,
        config: UowConfig,
    ) -> Result<Self, rusqlite::Error> {
        connection.busy_timeout(config.busy_timeout)?;

        Ok(Self {
            connection: Mutex::new(connection),
            config,
        })
    }

    /// Returns the configuration used to construct this UoW.
    pub fn config(&self) -> &UowConfig {
        &self.config
    }

    /// Runs a callback in an IMMEDIATE transaction on the owned connection.
    ///
    /// Callback success commits the transaction.
    /// Callback failure rolls it back when the transaction is dropped.
    /// Commit failures are propagated through `E::from`.
    ///
    /// Recursive invocation on the same UoW and same thread is rejected with
    /// SQLITE_MISUSE before trying to acquire the non-reentrant Mutex.
    ///
    /// Concurrent calls from other threads serialize on the Mutex.
    ///
    /// A poisoned Mutex is recovered with `into_inner()`. If a callback
    /// panics, stack unwinding drops the Transaction, which rolls it back.
    ///
    /// Cross-thread recursive invocation is not detected by the thread-local
    /// guard. Such a call waits on the Mutex. If the outer callback joins
    /// that waiting thread, the application can deadlock. Callbacks must
    /// therefore not synchronously wait for another thread to re-enter this
    /// UoW.
    pub fn with_immediate_transaction<T, E>(
        &self,
        f: impl FnOnce(&Transaction<'_>) -> Result<T, E>,
    ) -> Result<T, E>
    where
        E: From<rusqlite::Error>,
    {
        let key = self as *const Self as usize;
        let _active_guard = ActiveUowGuard::enter(key).map_err(E::from)?;

        let mut connection = match self.connection.lock() {
            Ok(guard) => guard,
            Err(poisoned) => poisoned.into_inner(),
        };

        let transaction = connection
            .transaction_with_behavior(TransactionBehavior::Immediate)
            .map_err(E::from)?;

        let value = f(&transaction)?;

        transaction.commit().map_err(E::from)?;

        Ok(value)
    }
}
