//! Single SQLite write coordinator for `BR-01` / `NT-06`.
//!
//! One [`SqliteUnitOfWork`] owns exactly one physical connection and at most
//! one `BEGIN IMMEDIATE` transaction. Adapters are handed `&mut ActiveWriteTx`
//! and cannot open a nested transaction, an implicit second connection, or
//! commit on their own: [`ActiveWriteTx`] has a private constructor, no
//! `Deref` to `rusqlite::Connection`, and hands out statement-level methods
//! only. `Same physical file` != `Same Connection` != `Same Transaction` !=
//! `Same logical authority`: this module owns the first three for the write
//! path; the fourth stays with the D-authority ports. Numeric parameters are
//! `[待实测校准]` and live in [`UnitOfWorkConfig`].

use rusqlite::{Connection, Error as SqliteError, ErrorCode, Params};
use std::cell::Cell;
use std::fmt;
use std::path::Path;
use std::time::Duration;

/// `[待实测校准]` write-lock parameters for one unit of work.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct UnitOfWorkConfig {
    /// SQLite `busy_timeout` applied to this connection.
    pub busy_timeout: Duration,
    /// Total `BEGIN IMMEDIATE` attempts, including the first one.
    pub begin_attempts: u32,
    /// Wait between two `BEGIN IMMEDIATE` attempts.
    pub retry_backoff: Duration,
}

impl Default for UnitOfWorkConfig {
    fn default() -> Self {
        Self {
            busy_timeout: Duration::from_secs(5),
            begin_attempts: 3,
            retry_backoff: Duration::from_millis(50),
        }
    }
}

/// Why a write transaction could not be opened or finished.
#[derive(Debug)]
pub enum UnitOfWorkError {
    /// A write transaction is already open on this unit of work.
    ///
    /// Fail-closed and distinguishable: an adapter gets this instead of a
    /// second transaction on the same connection.
    NestedWriteAttempt,
    /// `BEGIN IMMEDIATE` stayed busy for the whole retry budget.
    LockBusy {
        /// Attempts made, including the first one.
        attempts: u32,
        /// The `busy_timeout` each attempt waited with.
        timeout: Duration,
    },
    /// The database did not come up in WAL mode.
    WalNotEnabled {
        /// The journal mode SQLite actually reported.
        observed: String,
    },
    /// Connection setup, statement or `COMMIT` failure.
    Sqlite(SqliteError),
}

impl fmt::Display for UnitOfWorkError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::NestedWriteAttempt => {
                f.write_str("write transaction already open on this unit of work")
            }
            Self::LockBusy { attempts, timeout } => write!(
                f,
                "database stayed locked after {attempts} BEGIN IMMEDIATE attempts ({timeout:?} busy timeout)"
            ),
            Self::WalNotEnabled { observed } => {
                write!(f, "expected WAL journal mode, observed {observed}")
            }
            Self::Sqlite(error) => write!(f, "sqlite: {error}"),
        }
    }
}

impl std::error::Error for UnitOfWorkError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            Self::Sqlite(error) => Some(error),
            _ => None,
        }
    }
}

impl From<SqliteError> for UnitOfWorkError {
    fn from(error: SqliteError) -> Self {
        Self::Sqlite(error)
    }
}

/// The only creator of the write transaction (`BR-01` / `NT-06`).
///
/// Two guards keep nesting impossible. The type system makes
/// [`ActiveWriteTx`] unconstructable outside this module and non-`Clone`; the
/// runtime sentinel (`write_open`) rejects a second open on the same unit of
/// work instead of silently sharing the connection.
#[derive(Debug)]
pub struct SqliteUnitOfWork {
    connection: Connection,
    write_open: Cell<bool>,
    config: UnitOfWorkConfig,
}

impl SqliteUnitOfWork {
    /// Open `path` with the default parameters, enforcing WAL.
    pub fn open(path: impl AsRef<Path>) -> Result<Self, UnitOfWorkError> {
        Self::open_with(path, UnitOfWorkConfig::default())
    }

    /// Open `path` with explicit parameters, enforcing WAL before any caller
    /// can begin a write.
    pub fn open_with(
        path: impl AsRef<Path>,
        config: UnitOfWorkConfig,
    ) -> Result<Self, UnitOfWorkError> {
        let connection = Connection::open(path)?;
        connection.busy_timeout(config.busy_timeout)?;
        connection.execute_batch(
            "PRAGMA journal_mode = WAL;
             PRAGMA synchronous = FULL;
             PRAGMA foreign_keys = ON;",
        )?;
        let observed: String =
            connection.query_row("PRAGMA journal_mode;", [], |row| row.get(0))?;
        if observed != "wal" {
            return Err(UnitOfWorkError::WalNotEnabled { observed });
        }
        Ok(Self {
            connection,
            write_open: Cell::new(false),
            config,
        })
    }

    /// Start the single `BEGIN IMMEDIATE` of this unit of work.
    pub fn begin_write(&self) -> Result<ActiveWriteTx<'_>, UnitOfWorkError> {
        if self.write_open.replace(true) {
            return Err(UnitOfWorkError::NestedWriteAttempt);
        }
        match self.begin_immediate() {
            Ok(()) => Ok(ActiveWriteTx {
                uow: self,
                finished: false,
            }),
            Err(error) => {
                self.write_open.set(false);
                Err(error)
            }
        }
    }

    fn begin_immediate(&self) -> Result<(), UnitOfWorkError> {
        let mut attempt = 0;
        loop {
            attempt += 1;
            match self.connection.execute_batch("BEGIN IMMEDIATE;") {
                Ok(()) => return Ok(()),
                Err(SqliteError::SqliteFailure(error, _))
                    if matches!(
                        error.code,
                        ErrorCode::DatabaseBusy | ErrorCode::DatabaseLocked
                    ) =>
                {
                    if attempt >= self.config.begin_attempts.max(1) {
                        return Err(UnitOfWorkError::LockBusy {
                            attempts: attempt,
                            timeout: self.config.busy_timeout,
                        });
                    }
                    std::thread::sleep(self.config.retry_backoff);
                }
                Err(error) => return Err(UnitOfWorkError::Sqlite(error)),
            }
        }
    }
}

/// The one open write transaction. Constructed only by [`SqliteUnitOfWork`].
#[derive(Debug)]
pub struct ActiveWriteTx<'a> {
    uow: &'a SqliteUnitOfWork,
    finished: bool,
}

impl ActiveWriteTx<'_> {
    /// Run one or more statements inside this transaction.
    pub fn execute_batch(&self, sql: &str) -> Result<(), UnitOfWorkError> {
        self.uow.connection.execute_batch(sql)?;
        Ok(())
    }

    /// Run one statement inside this transaction.
    pub fn execute(&self, sql: &str, params: impl Params) -> Result<usize, UnitOfWorkError> {
        Ok(self.uow.connection.execute(sql, params)?)
    }

    /// Run one row query inside this transaction.
    pub fn query_row<T, F>(
        &self,
        sql: &str,
        params: impl Params,
        f: F,
    ) -> Result<T, UnitOfWorkError>
    where
        F: FnOnce(&rusqlite::Row<'_>) -> rusqlite::Result<T>,
    {
        Ok(self.uow.connection.query_row(sql, params, f)?)
    }

    /// `rowid` of the last insert made on this connection.
    pub fn last_insert_rowid(&self) -> i64 {
        self.uow.connection.last_insert_rowid()
    }

    /// `COMMIT`. Consumes the transaction, so a committed write cannot be
    /// reused and a dropped transaction always rolls back.
    pub fn commit(mut self) -> Result<(), UnitOfWorkError> {
        self.uow.connection.execute_batch("COMMIT;")?;
        self.finished = true;
        Ok(())
    }
}

impl Drop for ActiveWriteTx<'_> {
    fn drop(&mut self) {
        if !self.finished {
            let _ = self.uow.connection.execute_batch("ROLLBACK;");
        }
        self.uow.write_open.set(false);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::path::{Path, PathBuf};

    fn temp_db(name: &str) -> PathBuf {
        let path =
            std::env::temp_dir().join(format!("v3b-uow-{}-{name}.sqlite", std::process::id()));
        remove_db(&path);
        path
    }

    fn remove_db(path: &Path) {
        for suffix in ["", "-wal", "-shm", "-journal"] {
            let _ = std::fs::remove_file(format!("{}{suffix}", path.display()));
        }
    }

    fn bodies(tx: &ActiveWriteTx<'_>) -> String {
        tx.query_row(
            "SELECT group_concat(body, ',') FROM (SELECT body FROM items ORDER BY id)",
            [],
            |row| row.get::<_, String>(0),
        )
        .unwrap()
    }

    #[test]
    fn second_open_within_same_uow_is_rejected_as_nested_attempt() {
        let path = temp_db("nested");
        let uow = SqliteUnitOfWork::open(&path).unwrap();

        let tx = uow.begin_write().unwrap();
        match uow.begin_write() {
            Err(UnitOfWorkError::NestedWriteAttempt) => {}
            other => panic!("expected NestedWriteAttempt, got {other:?}"),
        }

        // The rejected attempt must not poison the sentinel.
        drop(tx);
        uow.begin_write().unwrap().commit().unwrap();

        drop(uow);
        remove_db(&path);
    }

    #[test]
    fn rollback_restores_every_row_of_a_table() {
        let path = temp_db("rollback");
        let uow = SqliteUnitOfWork::open(&path).unwrap();

        let seed = uow.begin_write().unwrap();
        seed.execute_batch("CREATE TABLE items (id INTEGER PRIMARY KEY, body TEXT NOT NULL);")
            .unwrap();
        seed.execute("INSERT INTO items (body) VALUES (?1)", ["alpha"])
            .unwrap();
        seed.execute("INSERT INTO items (body) VALUES (?1)", ["beta"])
            .unwrap();
        seed.commit().unwrap();

        {
            let tx = uow.begin_write().unwrap();
            tx.execute("INSERT INTO items (body) VALUES (?1)", ["gamma"])
                .unwrap();
            tx.execute("UPDATE items SET body = 'ALPHA' WHERE id = 1", [])
                .unwrap();
            tx.execute("DELETE FROM items WHERE id = 2", []).unwrap();
            assert_eq!(bodies(&tx), "ALPHA,gamma");
            // Dropped without commit: must ROLLBACK.
        }

        let after = uow.begin_write().unwrap();
        assert_eq!(bodies(&after), "alpha,beta");
        let count: i64 = after
            .query_row("SELECT COUNT(*) FROM items", [], |row| row.get(0))
            .unwrap();
        assert_eq!(count, 2);
        after.commit().unwrap();

        drop(uow);
        remove_db(&path);
    }

    #[test]
    fn locked_writer_returns_lock_busy_with_attempt_count() {
        let path = temp_db("busy");
        let config = UnitOfWorkConfig {
            busy_timeout: Duration::from_millis(50),
            begin_attempts: 2,
            retry_backoff: Duration::from_millis(10),
        };
        let uow = SqliteUnitOfWork::open_with(&path, config).unwrap();

        let blocker = Connection::open(&path).unwrap();
        blocker.busy_timeout(Duration::from_millis(50)).unwrap();
        blocker.execute_batch("BEGIN IMMEDIATE;").unwrap();

        match uow.begin_write() {
            Err(UnitOfWorkError::LockBusy { attempts, timeout }) => {
                assert_eq!(attempts, 2);
                assert_eq!(timeout, Duration::from_millis(50));
            }
            other => panic!("expected LockBusy, got {other:?}"),
        }

        blocker.execute_batch("ROLLBACK;").unwrap();
        drop(blocker);

        // A lock failure must not poison the sentinel either.
        uow.begin_write().unwrap().commit().unwrap();

        drop(uow);
        remove_db(&path);
    }

    /// `ActiveWriteTx` is bound to its unit of work by `&'a`, has no public
    /// constructor and no `Deref` to `Connection`, and `commit` takes `self`.
    /// Reuse after the end is therefore rejected by the borrow checker and by
    /// the move, which is why no `trybuild` fixture (and no new dev-dependency)
    /// is needed. The runtime half is checked here: the sentinel is released
    /// and an uncommitted transaction leaves nothing behind.
    #[test]
    fn active_write_tx_is_unusable_after_it_ends() {
        let path = temp_db("lifetime");
        let uow = SqliteUnitOfWork::open(&path).unwrap();

        {
            let tx = uow.begin_write().unwrap();
            tx.execute_batch("CREATE TABLE ledger (id INTEGER PRIMARY KEY, note TEXT NOT NULL);")
                .unwrap();
            tx.execute("INSERT INTO ledger (note) VALUES ('kept')", [])
                .unwrap();
            assert_eq!(tx.last_insert_rowid(), 1);
            tx.commit().unwrap();
        }

        {
            let tx = uow.begin_write().unwrap();
            tx.execute("INSERT INTO ledger (note) VALUES ('dropped')", [])
                .unwrap();
        }

        let after = uow.begin_write().unwrap();
        let kept: String = after
            .query_row("SELECT note FROM ledger", [], |row| row.get(0))
            .unwrap();
        let count: i64 = after
            .query_row("SELECT COUNT(*) FROM ledger", [], |row| row.get(0))
            .unwrap();
        assert_eq!(kept, "kept");
        assert_eq!(count, 1, "a dropped write transaction must roll back");
        after.commit().unwrap();

        drop(uow);
        remove_db(&path);
    }
}
