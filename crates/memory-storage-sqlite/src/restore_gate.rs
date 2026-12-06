use memory_storage::StorageError;
use rusqlite::{Connection, OptionalExtension};
use std::fs::{self, OpenOptions};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::Duration;

static STAGING_COUNTER: AtomicU64 = AtomicU64::new(0);

#[derive(Clone, Debug, Eq, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct AntiRollbackAnchor {
    pub anchor_id: String,
    pub d_fence_generation: u64,
    pub i_permission_epoch: u64,
    pub d_commit_cursor: u64,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AnchorBinding {
    pub anchor_id: String,
    pub d_fence_generation: u64,
    pub i_permission_epoch: u64,
    pub d_commit_cursor: u64,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RestoreOutcome {
    Activated,
}

#[derive(Clone, Copy)]
struct LiveAuthority {
    d_fence_generation: u64,
    i_permission_epoch: u64,
    d_commit_cursor: u64,
}

fn validate_anchor(anchor: &AntiRollbackAnchor) -> Result<(), StorageError> {
    if anchor.anchor_id.trim().is_empty()
        || [
            anchor.d_fence_generation,
            anchor.i_permission_epoch,
            anchor.d_commit_cursor,
        ]
        .iter()
        .any(|value| *value == 0 || *value > i64::MAX as u64)
    {
        return Err(StorageError::InvalidSchema);
    }
    Ok(())
}

fn sidecar(path: &Path, suffix: &str) -> PathBuf {
    let mut value = path.as_os_str().to_os_string();
    value.push(suffix);
    PathBuf::from(value)
}

fn remove_sidecars(path: &Path) -> Result<(), StorageError> {
    for suffix in ["-wal", "-shm"] {
        match fs::remove_file(sidecar(path, suffix)) {
            Ok(()) => {}
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => {}
            Err(_) => return Err(StorageError::TransactionUnavailable),
        }
    }
    Ok(())
}

fn sync_file(path: &Path) -> Result<(), StorageError> {
    // Windows requires a writable handle for FlushFileBuffers.
    OpenOptions::new()
        .read(true)
        .write(true)
        .open(path)
        .and_then(|file| file.sync_all())
        .map_err(|_| StorageError::TransactionUnavailable)
}

fn configure_connection(connection: &Connection) -> Result<(), StorageError> {
    connection
        .busy_timeout(Duration::from_secs(5))
        .map_err(|_| StorageError::TransactionUnavailable)?;
    connection
        .execute_batch(
            "PRAGMA synchronous = FULL;
             PRAGMA foreign_keys = ON;
             PRAGMA busy_timeout = 5000;",
        )
        .map_err(|_| StorageError::TransactionUnavailable)
}

fn checkpoint_and_truncate(connection: &Connection) -> Result<(), StorageError> {
    let checkpoint: (i64, i64, i64) = connection
        .query_row("PRAGMA wal_checkpoint(TRUNCATE)", [], |row| {
            Ok((row.get(0)?, row.get(1)?, row.get(2)?))
        })
        .map_err(|_| StorageError::TransactionUnavailable)?;

    if checkpoint.0 != 0 || checkpoint.1 != checkpoint.2 {
        return Err(StorageError::TransactionUnavailable);
    }
    Ok(())
}

fn normalize_staging(path: &Path) -> Result<(), StorageError> {
    let connection = Connection::open(path).map_err(|_| StorageError::TransactionUnavailable)?;
    configure_connection(&connection)?;

    // No committed WAL frame is discarded: the successful TRUNCATE
    // checkpoint above must report no busy reader and all frames checkpointed.
    checkpoint_and_truncate(&connection)?;

    let journal_mode: String = connection
        .query_row("PRAGMA journal_mode=DELETE", [], |row| row.get(0))
        .map_err(|_| StorageError::TransactionUnavailable)?;

    if !journal_mode.eq_ignore_ascii_case("delete") {
        return Err(StorageError::TransactionUnavailable);
    }

    drop(connection);
    remove_sidecars(path)?;
    sync_file(path)
}

fn read_live_authority(connection: &Connection) -> Result<LiveAuthority, StorageError> {
    let watermarks = super::SqliteMemoryStorage::read_watermarks(connection)?;
    let cursor: i64 = connection
        .query_row(
            "SELECT max_d_commit_cursor
             FROM canonical_commit_authority WHERE singleton=1",
            [],
            |row| row.get(0),
        )
        .optional()
        .map_err(|_| StorageError::TransactionUnavailable)?
        .ok_or(StorageError::InvalidSchema)?;

    let d_commit_cursor = u64::try_from(cursor).map_err(|_| StorageError::InvalidSchema)?;

    Ok(LiveAuthority {
        d_fence_generation: watermarks.max_d_fence_generation,
        i_permission_epoch: watermarks.max_i_permission_epoch,
        d_commit_cursor,
    })
}

fn read_candidate_binding(connection: &Connection) -> Result<AnchorBinding, StorageError> {
    let table_exists: bool = connection
        .query_row(
            "SELECT EXISTS(
                SELECT 1 FROM sqlite_master
                WHERE type='table' AND name='restore_anchor_binding'
            )",
            [],
            |row| row.get(0),
        )
        .map_err(|_| StorageError::InvalidSchema)?;

    if !table_exists {
        return Err(StorageError::InvalidSchema);
    }

    let binding = connection
        .query_row(
            "SELECT anchor_id, d_fence_generation,
                    i_permission_epoch, d_commit_cursor
             FROM restore_anchor_binding WHERE singleton=1",
            [],
            |row| {
                let d_generation: i64 = row.get(1)?;
                let i_epoch: i64 = row.get(2)?;
                let d_cursor: i64 = row.get(3)?;

                Ok(AnchorBinding {
                    anchor_id: row.get(0)?,
                    d_fence_generation: u64::try_from(d_generation)
                        .map_err(|_| rusqlite::Error::IntegralValueOutOfRange(1, d_generation))?,
                    i_permission_epoch: u64::try_from(i_epoch)
                        .map_err(|_| rusqlite::Error::IntegralValueOutOfRange(2, i_epoch))?,
                    d_commit_cursor: u64::try_from(d_cursor)
                        .map_err(|_| rusqlite::Error::IntegralValueOutOfRange(3, d_cursor))?,
                })
            },
        )
        .optional()
        .map_err(|_| StorageError::InvalidSchema)?
        .ok_or(StorageError::InvalidSchema)?;

    if binding.anchor_id.trim().is_empty()
        || binding.d_fence_generation == 0
        || binding.i_permission_epoch == 0
        || binding.d_commit_cursor == 0
    {
        return Err(StorageError::InvalidSchema);
    }

    Ok(binding)
}

fn validate_candidate(
    path: &Path,
    anchor: &AntiRollbackAnchor,
    live: Option<LiveAuthority>,
) -> Result<AnchorBinding, StorageError> {
    validate_anchor(anchor)?;

    let connection = Connection::open_with_flags(path, rusqlite::OpenFlags::SQLITE_OPEN_READ_ONLY)
        .map_err(|_| StorageError::InvalidSchema)?;

    let binding = read_candidate_binding(&connection)?;

    if binding.anchor_id != anchor.anchor_id {
        return Err(StorageError::InvalidSchema);
    }

    let candidate_authority =
        read_live_authority(&connection).map_err(|_| StorageError::InvalidSchema)?;

    let binding_below_anchor = binding.d_fence_generation < anchor.d_fence_generation
        || binding.d_commit_cursor < anchor.d_commit_cursor
        || binding.i_permission_epoch < anchor.i_permission_epoch;

    let candidate_below_anchor = candidate_authority.d_fence_generation < anchor.d_fence_generation
        || candidate_authority.d_commit_cursor < anchor.d_commit_cursor
        || candidate_authority.i_permission_epoch < anchor.i_permission_epoch;

    let below_live = live.is_some_and(|current| {
        binding.d_fence_generation < current.d_fence_generation
            || binding.d_commit_cursor < current.d_commit_cursor
            || binding.i_permission_epoch < current.i_permission_epoch
            || candidate_authority.d_fence_generation < current.d_fence_generation
            || candidate_authority.d_commit_cursor < current.d_commit_cursor
            || candidate_authority.i_permission_epoch < current.i_permission_epoch
    });

    if binding_below_anchor || candidate_below_anchor || below_live {
        return Err(StorageError::StaleVersion);
    }

    let max_sequence = super::SqliteMemoryStorage::latest_committed_sequence(&connection)
        .map_err(|_| StorageError::InvalidSchema)?;

    let count: i64 = connection
        .query_row("SELECT COUNT(*) FROM commit_log", [], |row| row.get(0))
        .map_err(|_| StorageError::InvalidSchema)?;

    if max_sequence < 0 || count != max_sequence {
        return Err(StorageError::InvalidSchema);
    }

    let invalid_sequence: bool = connection
        .query_row(
            "SELECT EXISTS(
                SELECT 1 FROM commit_log WHERE commit_sequence <= 0
            )",
            [],
            |row| row.get(0),
        )
        .map_err(|_| StorageError::InvalidSchema)?;

    if invalid_sequence {
        return Err(StorageError::InvalidSchema);
    }

    Ok(binding)
}

fn unique_sibling(path: &Path, suffix: &str) -> Result<PathBuf, StorageError> {
    let name = path
        .file_name()
        .ok_or(StorageError::InvalidSchema)?
        .to_string_lossy();

    let counter = STAGING_COUNTER.fetch_add(1, Ordering::SeqCst);
    Ok(path
        .parent()
        .unwrap_or_else(|| Path::new("."))
        .join(format!("{name}-{suffix}-{counter}")))
}

fn reopen_live(path: &Path) -> Result<Connection, StorageError> {
    let connection = Connection::open(path).map_err(|_| StorageError::TransactionUnavailable)?;
    configure_connection(&connection)?;
    connection
        .execute_batch("PRAGMA secure_delete=ON;")
        .map_err(|_| StorageError::TransactionUnavailable)?;

    let secure_delete: i64 = connection
        .query_row("PRAGMA secure_delete", [], |row| row.get(0))
        .map_err(|_| StorageError::TransactionUnavailable)?;

    if secure_delete != 1 {
        return Err(StorageError::TransactionUnavailable);
    }

    Ok(connection)
}

fn recover_previous(
    live_path: &Path,
    recovery_path: &Path,
    stage_path: &Path,
) -> Result<Connection, StorageError> {
    // recovery_path is a second, closed, fsynced copy prepared before the
    // original connection was closed. Replacing live_path is one same-volume
    // rename; the live name is never removed or populated by a partial copy.
    remove_sidecars(live_path)?;
    fs::rename(recovery_path, live_path).map_err(|_| StorageError::TransactionUnavailable)?;
    sync_file(live_path)?;
    remove_sidecars(live_path)?;

    let _ = fs::remove_file(stage_path);
    let _ = remove_sidecars(stage_path);

    reopen_live(live_path)
}

impl super::SqliteMemoryStorage {
    pub fn write_anti_rollback_anchor(
        path: impl AsRef<Path>,
        anchor: &AntiRollbackAnchor,
    ) -> Result<(), StorageError> {
        validate_anchor(anchor)?;
        let encoded = serde_json::to_vec(anchor).map_err(|_| StorageError::InvalidSchema)?;
        fs::write(path, encoded).map_err(|_| StorageError::TransactionUnavailable)
    }

    pub fn read_anti_rollback_anchor(
        path: impl AsRef<Path>,
    ) -> Result<AntiRollbackAnchor, StorageError> {
        let bytes = fs::read(path).map_err(|_| StorageError::InvalidSchema)?;
        let anchor: AntiRollbackAnchor =
            serde_json::from_slice(&bytes).map_err(|_| StorageError::InvalidSchema)?;
        validate_anchor(&anchor)?;
        Ok(anchor)
    }

    pub fn init_restore_anchor_schema(connection: &Connection) -> Result<(), StorageError> {
        connection
            .execute_batch(
                "CREATE TABLE IF NOT EXISTS restore_anchor_binding (
                    singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                    anchor_id TEXT NOT NULL,
                    d_fence_generation INTEGER NOT NULL,
                    i_permission_epoch INTEGER NOT NULL,
                    d_commit_cursor INTEGER NOT NULL,
                    bound_at TEXT NOT NULL
                );",
            )
            .map_err(|_| StorageError::TransactionUnavailable)
    }

    pub fn bind_restore_anchor(
        &mut self,
        anchor: &AntiRollbackAnchor,
    ) -> Result<AnchorBinding, StorageError> {
        validate_anchor(anchor)?;

        let watermarks = self.canonical_authority_watermarks()?;

        if anchor.d_fence_generation < watermarks.max_d_fence_generation
            || anchor.i_permission_epoch < watermarks.max_i_permission_epoch
        {
            return Err(StorageError::StaleVersion);
        }

        if let Some(existing) = self.restore_anchor_binding()? {
            if existing.anchor_id != anchor.anchor_id {
                return Err(StorageError::IdempotencyConflict);
            }
        }

        let binding = AnchorBinding {
            anchor_id: anchor.anchor_id.clone(),
            d_fence_generation: anchor.d_fence_generation,
            i_permission_epoch: anchor.i_permission_epoch,
            d_commit_cursor: anchor.d_commit_cursor,
        };

        self.connection
            .execute(
                "INSERT INTO restore_anchor_binding
                    (singleton, anchor_id, d_fence_generation,
                     i_permission_epoch, d_commit_cursor, bound_at)
                 VALUES (1, ?1, ?2, ?3, ?4,
                         strftime('%Y-%m-%dT%H:%M:%fZ','now'))
                 ON CONFLICT(singleton) DO UPDATE SET
                    d_fence_generation=excluded.d_fence_generation,
                    i_permission_epoch=excluded.i_permission_epoch,
                    d_commit_cursor=excluded.d_commit_cursor,
                    bound_at=excluded.bound_at",
                rusqlite::params![
                    binding.anchor_id,
                    binding.d_fence_generation as i64,
                    binding.i_permission_epoch as i64,
                    binding.d_commit_cursor as i64,
                ],
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;

        Ok(binding)
    }

    pub fn restore_anchor_binding(&self) -> Result<Option<AnchorBinding>, StorageError> {
        self.connection
            .query_row(
                "SELECT anchor_id, d_fence_generation,
                        i_permission_epoch, d_commit_cursor
                 FROM restore_anchor_binding WHERE singleton=1",
                [],
                |row| {
                    let d_generation: i64 = row.get(1)?;
                    let i_epoch: i64 = row.get(2)?;
                    let d_cursor: i64 = row.get(3)?;

                    Ok(AnchorBinding {
                        anchor_id: row.get(0)?,
                        d_fence_generation: u64::try_from(d_generation).map_err(|_| {
                            rusqlite::Error::IntegralValueOutOfRange(1, d_generation)
                        })?,
                        i_permission_epoch: u64::try_from(i_epoch)
                            .map_err(|_| rusqlite::Error::IntegralValueOutOfRange(2, i_epoch))?,
                        d_commit_cursor: u64::try_from(d_cursor)
                            .map_err(|_| rusqlite::Error::IntegralValueOutOfRange(3, d_cursor))?,
                    })
                },
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)
    }

    pub fn validate_restore_candidate(
        path: impl AsRef<Path>,
        anchor_path: impl AsRef<Path>,
    ) -> Result<AnchorBinding, StorageError> {
        let anchor = Self::read_anti_rollback_anchor(anchor_path)?;
        validate_candidate(path.as_ref(), &anchor, None)
    }

    pub fn restore_backup_with_gate(
        &mut self,
        backup: impl AsRef<Path>,
        anchor_path: impl AsRef<Path>,
    ) -> Result<RestoreOutcome, StorageError> {
        let live_path = self
            .db_path
            .as_deref()
            .ok_or(StorageError::TransactionUnavailable)?
            .to_path_buf();

        if !live_path.is_file() {
            return Err(StorageError::TransactionUnavailable);
        }

        let backup = backup.as_ref();
        let anchor = Self::read_anti_rollback_anchor(anchor_path)?;
        let live_authority = read_live_authority(&self.connection)?;

        let stage_path = unique_sibling(&live_path, "restore-staging")?;
        let rollback_path = unique_sibling(&live_path, "restore-rollback")?;
        let recovery_path = unique_sibling(&live_path, "restore-recovery")?;

        // Complete all candidate work while the old connection remains open.
        fs::copy(backup, &stage_path).map_err(|_| StorageError::TransactionUnavailable)?;

        let preparation = (|| {
            sync_file(&stage_path)?;
            validate_candidate(&stage_path, &anchor, Some(live_authority))?;
            normalize_staging(&stage_path)?;
            validate_candidate(&stage_path, &anchor, Some(live_authority))?;
            Ok::<(), StorageError>(())
        })();

        if let Err(error) = preparation {
            let _ = fs::remove_file(&stage_path);
            let _ = remove_sidecars(&stage_path);
            return Err(error);
        }

        // The live database must also become self-contained before its
        // rollback copy is made. A busy or incomplete checkpoint fails closed.
        if checkpoint_and_truncate(&self.connection).is_err() {
            let _ = fs::remove_file(&stage_path);
            let _ = remove_sidecars(&stage_path);
            return Err(StorageError::TransactionUnavailable);
        }

        let journal_mode: String =
            match self
                .connection
                .query_row("PRAGMA journal_mode=DELETE", [], |row| row.get(0))
            {
                Ok(mode) => mode,
                Err(_) => {
                    let _ = fs::remove_file(&stage_path);
                    let _ = remove_sidecars(&stage_path);
                    return Err(StorageError::TransactionUnavailable);
                }
            };

        if !journal_mode.eq_ignore_ascii_case("delete")
            || sync_file(&live_path).is_err()
            || fs::copy(&live_path, &rollback_path).is_err()
            || sync_file(&rollback_path).is_err()
            || fs::copy(&rollback_path, &recovery_path).is_err()
            || sync_file(&recovery_path).is_err()
        {
            let _ = fs::remove_file(&stage_path);
            let _ = fs::remove_file(&rollback_path);
            let _ = fs::remove_file(&recovery_path);
            let _ = remove_sidecars(&stage_path);
            return Err(StorageError::TransactionUnavailable);
        }

        // Keep a live SQLite connection to the durable rollback copy before
        // closing the original handle. From this point onward, every error
        // path leaves self.connection bound to the previous live contents,
        // even if filesystem recovery itself fails.
        let rollback_connection = match reopen_live(&rollback_path) {
            Ok(connection) => connection,
            Err(error) => {
                let _ = fs::remove_file(&stage_path);
                let _ = fs::remove_file(&rollback_path);
                let _ = fs::remove_file(&recovery_path);
                let _ = remove_sidecars(&stage_path);
                return Err(error);
            }
        };

        let old_connection = std::mem::replace(&mut self.connection, rollback_connection);
        drop(old_connection);

        let activation = (|| {
            remove_sidecars(&live_path)?;
            // Replace the existing main database in one same-volume rename.
            // The previous bytes remain in rollback_path until activation is
            // fully verified, so there is no live-path absence window.
            fs::rename(&stage_path, &live_path)
                .map_err(|_| StorageError::TransactionUnavailable)?;
            sync_file(&live_path)?;

            let connection = reopen_live(&live_path)?;
            let activated_authority = read_live_authority(&connection)?;

            if activated_authority.d_fence_generation < live_authority.d_fence_generation
                || activated_authority.d_commit_cursor < live_authority.d_commit_cursor
                || activated_authority.i_permission_epoch < live_authority.i_permission_epoch
            {
                return Err(StorageError::StaleVersion);
            }

            let verified_binding = read_candidate_binding(&connection)?;
            if verified_binding.anchor_id != anchor.anchor_id
                || verified_binding.d_fence_generation < anchor.d_fence_generation
                || verified_binding.d_commit_cursor < anchor.d_commit_cursor
                || verified_binding.i_permission_epoch < anchor.i_permission_epoch
            {
                return Err(StorageError::StaleVersion);
            }

            Ok::<Connection, StorageError>(connection)
        })();

        let new_connection = match activation {
            Ok(connection) => connection,
            Err(error) => {
                let failure = match recover_previous(&live_path, &recovery_path, &stage_path) {
                    Ok(recovered) => {
                        let rollback_connection =
                            std::mem::replace(&mut self.connection, recovered);
                        drop(rollback_connection);
                        let _ = fs::remove_file(&rollback_path);
                        let _ = fs::remove_file(&recovery_path);
                        error
                    }
                    Err(_) => {
                        // Keep the already-open rollback connection. It is
                        // the previous live database, not an empty placeholder.
                        // Retain rollback_path because this handle depends on it.
                        // recovery_path is also retained if the atomic rename failed.
                        StorageError::TransactionUnavailable
                    }
                };
                return Err(failure);
            }
        };

        let rollback_connection = std::mem::replace(&mut self.connection, new_connection);
        drop(rollback_connection);

        // The rollback handle is closed; cleanup is now safe and best-effort.
        let _ = fs::remove_file(&rollback_path);
        let _ = fs::remove_file(&recovery_path);

        Ok(RestoreOutcome::Activated)
    }
}
