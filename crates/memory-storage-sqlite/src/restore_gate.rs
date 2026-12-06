use memory_storage::StorageError;
use rusqlite::{backup::Backup, Connection, OptionalExtension};
use std::fs::OpenOptions;
use std::io::copy;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

static STAGING_COUNTER: AtomicU64 = AtomicU64::new(0);

fn release_exclusive_lock(connection: &Connection) -> Result<(), StorageError> {
    connection
        .execute_batch("PRAGMA locking_mode = NORMAL;")
        .map_err(|_| StorageError::TransactionUnavailable)?;

    // SQLite releases the retained EXCLUSIVE lock only after a subsequent
    // transaction completes. Finalizing this read statement completes that
    // transaction before the connection is returned to its caller.
    connection
        .query_row("SELECT 1 FROM sqlite_master LIMIT 1", [], |row| {
            row.get::<_, i64>(0)
        })
        .optional()
        .map_err(|_| StorageError::TransactionUnavailable)?;

    Ok(())
}

fn remove_staging_files(path: &Path) -> Result<(), StorageError> {
    let mut failed = false;

    for suffix in ["", "-wal", "-shm", "-journal"] {
        let mut file_path = path.as_os_str().to_os_string();
        file_path.push(suffix);

        match std::fs::remove_file(PathBuf::from(file_path)) {
            Ok(()) => {}
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => {}
            Err(_) => failed = true,
        }
    }

    if failed {
        Err(StorageError::TransactionUnavailable)
    } else {
        Ok(())
    }
}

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

impl super::SqliteMemoryStorage {
    pub fn write_anti_rollback_anchor(
        path: impl AsRef<Path>,
        anchor: &AntiRollbackAnchor,
    ) -> Result<(), StorageError> {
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

        let encoded = serde_json::to_vec(anchor).map_err(|_| StorageError::InvalidSchema)?;
        std::fs::write(path, encoded).map_err(|_| StorageError::TransactionUnavailable)
    }

    pub fn read_anti_rollback_anchor(
        path: impl AsRef<Path>,
    ) -> Result<AntiRollbackAnchor, StorageError> {
        let bytes = std::fs::read(path).map_err(|_| StorageError::InvalidSchema)?;
        let anchor: AntiRollbackAnchor =
            serde_json::from_slice(&bytes).map_err(|_| StorageError::InvalidSchema)?;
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

        self.connection
            .execute_batch("BEGIN IMMEDIATE;")
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let result = (|| -> Result<AnchorBinding, StorageError> {
            let watermarks = self.canonical_authority_watermarks()?;
            if anchor.d_fence_generation < watermarks.max_d_fence_generation
                || anchor.i_permission_epoch < watermarks.max_i_permission_epoch
            {
                return Err(StorageError::StaleVersion);
            }

            let current_commit_cursor = self.canonical_commit_cursor()?;
            if anchor.d_commit_cursor < current_commit_cursor {
                return Err(StorageError::StaleVersion);
            }

            if let Some(existing) = self.restore_anchor_binding()? {
                if existing.anchor_id != anchor.anchor_id {
                    return Err(StorageError::IdempotencyConflict);
                }
                if anchor.d_fence_generation < existing.d_fence_generation
                    || anchor.i_permission_epoch < existing.i_permission_epoch
                    || anchor.d_commit_cursor < existing.d_commit_cursor
                {
                    return Err(StorageError::StaleVersion);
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
        })();

        match result {
            Ok(binding) => {
                if self.connection.execute_batch("COMMIT;").is_err() {
                    let _ = self.connection.execute_batch("ROLLBACK;");
                    return Err(StorageError::TransactionUnavailable);
                }
                Ok(binding)
            }
            Err(error) => {
                let _ = self.connection.execute_batch("ROLLBACK;");
                Err(error)
            }
        }
    }

    pub fn restore_anchor_binding(&self) -> Result<Option<AnchorBinding>, StorageError> {
        let row = self
            .connection
            .query_row(
                "SELECT anchor_id, d_fence_generation,
                        i_permission_epoch, d_commit_cursor
                 FROM restore_anchor_binding WHERE singleton=1",
                [],
                |row| {
                    Ok((
                        row.get::<_, String>(0)?,
                        row.get::<_, i64>(1)?,
                        row.get::<_, i64>(2)?,
                        row.get::<_, i64>(3)?,
                    ))
                },
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)?;

        match row {
            Some((anchor_id, d_fence_generation, i_permission_epoch, d_commit_cursor)) => {
                if d_fence_generation <= 0 || i_permission_epoch <= 0 || d_commit_cursor <= 0 {
                    return Err(StorageError::InvalidSchema);
                }
                Ok(Some(AnchorBinding {
                    anchor_id,
                    d_fence_generation: d_fence_generation as u64,
                    i_permission_epoch: i_permission_epoch as u64,
                    d_commit_cursor: d_commit_cursor as u64,
                }))
            }
            None => Ok(None),
        }
    }

    pub fn validate_restore_candidate(
        path: impl AsRef<Path>,
        anchor_path: impl AsRef<Path>,
    ) -> Result<AnchorBinding, StorageError> {
        Self::validate_restore_candidate_details(path, anchor_path).map(|(binding, _)| binding)
    }

    fn validate_restore_candidate_details(
        path: impl AsRef<Path>,
        anchor_path: impl AsRef<Path>,
    ) -> Result<(AnchorBinding, (u64, u64, u64)), StorageError> {
        let anchor = Self::read_anti_rollback_anchor(anchor_path)?;
        let connection =
            Connection::open_with_flags(path, rusqlite::OpenFlags::SQLITE_OPEN_READ_ONLY)
                .map_err(|_| StorageError::InvalidSchema)?;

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

        let (anchor_id, d_fence_generation, i_permission_epoch, d_commit_cursor): (
            String,
            i64,
            i64,
            i64,
        ) = connection
            .query_row(
                "SELECT anchor_id, d_fence_generation,
                        i_permission_epoch, d_commit_cursor
                 FROM restore_anchor_binding WHERE singleton=1",
                [],
                |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?, row.get(3)?)),
            )
            .optional()
            .map_err(|_| StorageError::InvalidSchema)?
            .ok_or(StorageError::InvalidSchema)?;

        if d_fence_generation <= 0 || i_permission_epoch <= 0 || d_commit_cursor <= 0 {
            return Err(StorageError::InvalidSchema);
        }

        let binding = AnchorBinding {
            anchor_id,
            d_fence_generation: d_fence_generation as u64,
            i_permission_epoch: i_permission_epoch as u64,
            d_commit_cursor: d_commit_cursor as u64,
        };

        if binding.anchor_id != anchor.anchor_id {
            return Err(StorageError::InvalidSchema);
        }

        let watermarks: (i64, i64) = connection
            .query_row(
                "SELECT max_d_fence_generation, max_i_permission_epoch
                 FROM canonical_authority_watermarks WHERE singleton=1",
                [],
                |row| Ok((row.get(0)?, row.get(1)?)),
            )
            .optional()
            .map_err(|_| StorageError::InvalidSchema)?
            .ok_or(StorageError::InvalidSchema)?;

        if watermarks.0 < 0
            || watermarks.1 < 0
            || (watermarks.0 as u64) < anchor.d_fence_generation
            || (watermarks.1 as u64) < anchor.i_permission_epoch
        {
            return Err(StorageError::StaleVersion);
        }

        if binding.d_fence_generation < anchor.d_fence_generation
            || binding.i_permission_epoch < anchor.i_permission_epoch
            || binding.d_commit_cursor < anchor.d_commit_cursor
        {
            return Err(StorageError::StaleVersion);
        }

        let cursor: i64 = connection
            .query_row(
                "SELECT max_d_commit_cursor FROM canonical_commit_authority WHERE singleton=1",
                [],
                |row| row.get(0),
            )
            .optional()
            .map_err(|_| StorageError::InvalidSchema)?
            .ok_or(StorageError::InvalidSchema)?;

        if cursor < 0 {
            return Err(StorageError::InvalidSchema);
        }
        if (cursor as u64) < anchor.d_commit_cursor {
            return Err(StorageError::StaleVersion);
        }

        let max_sequence = Self::latest_committed_sequence(&connection)
            .map_err(|_| StorageError::InvalidSchema)?;

        let count: i64 = connection
            .query_row("SELECT COUNT(*) FROM commit_log", [], |row| row.get(0))
            .map_err(|_| StorageError::InvalidSchema)?;

        if max_sequence < 0 || count != max_sequence {
            return Err(StorageError::InvalidSchema);
        }

        let gap: bool = connection
            .query_row(
                "SELECT EXISTS(
                    SELECT 1 FROM commit_log
                    WHERE commit_sequence <= 0
                )",
                [],
                |row| row.get(0),
            )
            .map_err(|_| StorageError::InvalidSchema)?;

        if gap {
            return Err(StorageError::InvalidSchema);
        }

        Ok((
            binding,
            (watermarks.0 as u64, watermarks.1 as u64, cursor as u64),
        ))
    }

    fn validate_live_authority_for_restore(
        &self,
        candidate_binding: &AnchorBinding,
        candidate_watermarks: (u64, u64, u64),
    ) -> Result<(), StorageError> {
        let live_watermarks = self.canonical_authority_watermarks()?;
        let live_commit_cursor = self.canonical_commit_cursor()?;

        if candidate_watermarks.0 < live_watermarks.max_d_fence_generation
            || candidate_watermarks.1 < live_watermarks.max_i_permission_epoch
            || candidate_watermarks.2 < live_commit_cursor
            || candidate_binding.d_fence_generation < live_watermarks.max_d_fence_generation
            || candidate_binding.i_permission_epoch < live_watermarks.max_i_permission_epoch
            || candidate_binding.d_commit_cursor < live_commit_cursor
        {
            return Err(StorageError::StaleVersion);
        }

        let live_binding_table_exists: bool = self
            .connection
            .query_row(
                "SELECT EXISTS(
                    SELECT 1 FROM sqlite_master
                    WHERE type = 'table' AND name = 'restore_anchor_binding'
                )",
                [],
                |row| row.get(0),
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let live_binding = if live_binding_table_exists {
            self.restore_anchor_binding()?
        } else {
            None
        };

        if let Some(live_binding) = live_binding {
            if candidate_binding.anchor_id != live_binding.anchor_id {
                return Err(StorageError::IdempotencyConflict);
            }

            if candidate_binding.d_fence_generation < live_binding.d_fence_generation
                || candidate_binding.i_permission_epoch < live_binding.i_permission_epoch
                || candidate_binding.d_commit_cursor < live_binding.d_commit_cursor
            {
                return Err(StorageError::StaleVersion);
            }
        }

        Ok(())
    }

    pub fn restore_backup_with_gate(
        &mut self,
        backup: impl AsRef<Path>,
        anchor_path: impl AsRef<Path>,
    ) -> Result<RestoreOutcome, StorageError> {
        let backup = backup.as_ref();
        let anchor_path = anchor_path.as_ref();

        let parent = backup.parent().unwrap_or_else(|| Path::new("."));
        let file_name = backup
            .file_name()
            .ok_or(StorageError::InvalidSchema)?
            .to_string_lossy();

        let staging_path: PathBuf = parent.join(format!(
            "{}-restore-staging-{}",
            file_name,
            STAGING_COUNTER.fetch_add(1, Ordering::SeqCst)
        ));

        let mut source =
            std::fs::File::open(backup).map_err(|_| StorageError::TransactionUnavailable)?;

        let mut staging_file = OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(&staging_path)
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let staging_result = (|| -> Result<(), StorageError> {
            copy(&mut source, &mut staging_file)
                .map_err(|_| StorageError::TransactionUnavailable)?;
            staging_file
                .sync_all()
                .map_err(|_| StorageError::TransactionUnavailable)?;
            Ok(())
        })();

        drop(staging_file);

        if let Err(error) = staging_result {
            let _ = remove_staging_files(&staging_path);
            return Err(error);
        }

        let validation = Self::validate_restore_candidate_details(&staging_path, anchor_path);

        let (candidate_binding, candidate_watermarks) = match validation {
            Ok(details) => details,
            Err(error) => {
                let _ = remove_staging_files(&staging_path);
                return Err(error);
            }
        };

        // Prepare the candidate connection before acquiring the live database lock.
        // This keeps candidate setup outside the critical section.
        let staging_connection_result = (|| -> Result<Connection, StorageError> {
            let staging_connection = Connection::open(&staging_path)
                .map_err(|_| StorageError::TransactionUnavailable)?;

            staging_connection
                .busy_timeout(std::time::Duration::from_secs(5))
                .map_err(|_| StorageError::TransactionUnavailable)?;

            super::enable_wal(&staging_connection)
                .map_err(|_| StorageError::TransactionUnavailable)?;

            staging_connection
                .execute_batch(
                    "PRAGMA synchronous = FULL;
                     PRAGMA secure_delete = ON;
                     PRAGMA foreign_keys = ON;
                     PRAGMA busy_timeout = 5000;",
                )
                .map_err(|_| StorageError::TransactionUnavailable)?;

            Ok(staging_connection)
        })();

        let staging_connection = match staging_connection_result {
            Ok(connection) => connection,
            Err(error) => {
                let _ = remove_staging_files(&staging_path);
                return Err(error);
            }
        };

        // First check under normal WAL locking. This permits us to observe a
        // committed authority advance even while another connection remains open.
        if self.connection.execute_batch("BEGIN IMMEDIATE;").is_err() {
            drop(staging_connection);
            let _ = remove_staging_files(&staging_path);
            return Err(StorageError::TransactionUnavailable);
        }

        if let Err(error) =
            self.validate_live_authority_for_restore(&candidate_binding, candidate_watermarks)
        {
            let _ = self.connection.execute_batch("ROLLBACK;");
            drop(staging_connection);
            let _ = remove_staging_files(&staging_path);
            return Err(error);
        }

        if self.connection.execute_batch("ROLLBACK;").is_err() {
            drop(staging_connection);
            let _ = remove_staging_files(&staging_path);
            return Err(StorageError::TransactionUnavailable);
        }

        // Revalidate under an exclusive connection lock immediately before
        // activation, closing the race between the normal-mode check and backup.
        if self
            .connection
            .execute_batch("PRAGMA locking_mode = EXCLUSIVE;")
            .is_err()
        {
            drop(staging_connection);
            let _ = remove_staging_files(&staging_path);
            return Err(StorageError::TransactionUnavailable);
        }

        if self.connection.execute_batch("BEGIN IMMEDIATE;").is_err() {
            let _ = release_exclusive_lock(&self.connection);
            drop(staging_connection);
            let _ = remove_staging_files(&staging_path);
            return Err(StorageError::TransactionUnavailable);
        }

        if let Err(error) =
            self.validate_live_authority_for_restore(&candidate_binding, candidate_watermarks)
        {
            let _ = self.connection.execute_batch("ROLLBACK;");
            let _ = release_exclusive_lock(&self.connection);
            drop(staging_connection);
            let _ = remove_staging_files(&staging_path);
            return Err(error);
        }

        if self.connection.execute_batch("COMMIT;").is_err() {
            let _ = self.connection.execute_batch("ROLLBACK;");
            let _ = release_exclusive_lock(&self.connection);
            drop(staging_connection);
            let _ = remove_staging_files(&staging_path);
            return Err(StorageError::TransactionUnavailable);
        }

        let restore_result = (|| -> Result<(), StorageError> {
            let backup = Backup::new(&staging_connection, &mut self.connection)
                .map_err(|_| StorageError::TransactionUnavailable)?;
            let result = backup
                .run_to_completion(5, std::time::Duration::from_millis(50), None)
                .map_err(|_| StorageError::TransactionUnavailable);
            drop(backup);
            result?;

            self.connection
                .execute_batch(
                    "PRAGMA journal_mode = WAL;
                     PRAGMA synchronous = FULL;
                     PRAGMA foreign_keys = ON;
                     PRAGMA busy_timeout = 5000;
                     PRAGMA secure_delete = ON;",
                )
                .map_err(|_| StorageError::TransactionUnavailable)?;
            Ok(())
        })();

        let locking_mode_result = release_exclusive_lock(&self.connection);

        drop(staging_connection);
        let cleanup_result = remove_staging_files(&staging_path);

        restore_result?;
        locking_mode_result?;
        cleanup_result?;
        Ok(RestoreOutcome::Activated)
    }
}
