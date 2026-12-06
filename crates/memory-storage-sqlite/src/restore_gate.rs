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
        write_authenticated_anchor_file(path.as_ref(), anchor)
    }

    pub fn read_anti_rollback_anchor(
        path: impl AsRef<Path>,
    ) -> Result<AntiRollbackAnchor, StorageError> {
        read_authenticated_anchor_file(path.as_ref())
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

// --- AIMBA Issue #2821: Authenticated AntiRollbackAnchor persistence v2 (private) ---
const ANCHOR_SCHEMA_VERSION: u32 = 2;
const MAX_ANCHOR_FILE_BYTES: usize = 16_384;
const ANCHOR_HMAC_KEY_HEX_ENV: &str = "AIMBA_ANCHOR_HMAC_KEY_HEX";

// Linux ARM64/ARM UAPI (`arch/arm64/include/uapi/asm/fcntl.h`):
// O_NOFOLLOW = 0o100000 = 0x8000 (0x10000 is O_DIRECT).
#[cfg(all(target_os = "linux", any(target_arch = "aarch64", target_arch = "arm")))]
const UNIX_O_NOFOLLOW: i32 = 0x8000;
// Linux generic UAPI (`include/uapi/asm-generic/fcntl.h`):
// O_NOFOLLOW = 0o400000 = 0x20000 on x86_64/x86/riscv64/s390x.
#[cfg(all(
    target_os = "linux",
    any(
        target_arch = "x86_64",
        target_arch = "x86",
        target_arch = "riscv64",
        target_arch = "s390x"
    )
))]
const UNIX_O_NOFOLLOW: i32 = 0x20000;
// BSD / Darwin UAPI: O_NOFOLLOW = 0x0100.
#[cfg(any(
    target_os = "macos",
    target_os = "freebsd",
    target_os = "ios",
    target_os = "openbsd",
    target_os = "netbsd"
))]
const UNIX_O_NOFOLLOW: i32 = 0x0100;
// Safe fallback for other Unix targets (e.g., powerpc/mips/sparc) where O_NOFOLLOW
// differs; post-open (dev, ino) fd verification still guards against TOCTOU.
#[cfg(all(
    unix,
    not(all(
        target_os = "linux",
        any(
            target_arch = "aarch64",
            target_arch = "arm",
            target_arch = "x86_64",
            target_arch = "x86",
            target_arch = "riscv64",
            target_arch = "s390x"
        )
    )),
    not(any(
        target_os = "macos",
        target_os = "freebsd",
        target_os = "ios",
        target_os = "openbsd",
        target_os = "netbsd"
    ))
))]
const UNIX_O_NOFOLLOW: i32 = 0;

static ANCHOR_TMP_SEQ: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);

#[derive(Debug, Clone, serde::Serialize, serde::Deserialize)]
#[serde(deny_unknown_fields)]
struct SignedAnchorFields {
    anchor_id: String,
    d_fence_generation: u64,
    i_permission_epoch: u64,
    d_commit_cursor: u64,
}

#[derive(Debug, Clone, serde::Serialize, serde::Deserialize)]
#[serde(deny_unknown_fields)]
struct SignedAntiRollbackAnchor {
    schema_version: u32,
    anchor: SignedAnchorFields,
    mac_hex: String,
}

fn anchor_invalid_schema(_msg: impl Into<String>) -> StorageError {
    StorageError::InvalidSchema
}

fn anchor_tx_unavailable(_msg: impl Into<String>) -> StorageError {
    StorageError::TransactionUnavailable
}

fn is_weak_key_32(key: &[u8; 32]) -> bool {
    key.iter().all(|&b| b == key[0])
}

fn resolve_anchor_hmac_key() -> Result<[u8; 32], StorageError> {
    match std::env::var(ANCHOR_HMAC_KEY_HEX_ENV) {
        Ok(raw) => {
            let trimmed = raw.trim();
            let decoded = crate::anchor_mac::hex_decode_any_case_32(trimmed).ok_or_else(|| {
                anchor_invalid_schema(format!(
                    "{ANCHOR_HMAC_KEY_HEX_ENV} must be exactly 64 valid hex characters (32 bytes)"
                ))
            })?;
            if is_weak_key_32(&decoded) {
                return Err(anchor_invalid_schema(format!(
                    "{ANCHOR_HMAC_KEY_HEX_ENV} must not be all-zero or repeated-byte weak key"
                )));
            }
            Ok(decoded)
        }
        Err(std::env::VarError::NotPresent) => Err(anchor_invalid_schema(format!(
            "{ANCHOR_HMAC_KEY_HEX_ENV} must be set (64 valid hex characters)"
        ))),
        Err(std::env::VarError::NotUnicode(_)) => Err(anchor_invalid_schema(format!(
            "{ANCHOR_HMAC_KEY_HEX_ENV} must be valid ASCII hex"
        ))),
    }
}

fn validate_anchor_fields(anchor: &AntiRollbackAnchor) -> Result<(), StorageError> {
    if anchor.anchor_id.trim().is_empty()
        || anchor.d_fence_generation == 0
        || anchor.d_fence_generation > i64::MAX as u64
        || anchor.i_permission_epoch == 0
        || anchor.i_permission_epoch > i64::MAX as u64
        || anchor.d_commit_cursor == 0
        || anchor.d_commit_cursor > i64::MAX as u64
    {
        return Err(anchor_invalid_schema(
            "anti-rollback anchor fields must have non-empty anchor_id and positive i64-bounded counters",
        ));
    }
    Ok(())
}

fn normalize_anchor_path(path: &Path) -> std::path::PathBuf {
    let raw = path.to_string_lossy();
    let trimmed = raw.trim_end_matches('/');
    if trimmed.is_empty() && !raw.is_empty() {
        std::path::PathBuf::from("/")
    } else if trimmed.len() == raw.len() {
        path.to_path_buf()
    } else {
        std::path::PathBuf::from(trimmed)
    }
}

fn reject_symlink_path(path: &Path, label: &str) -> Result<(), StorageError> {
    match std::fs::symlink_metadata(path) {
        Ok(meta) => {
            if meta.file_type().is_symlink() {
                return Err(anchor_invalid_schema(format!(
                    "symlink rejected at {label}"
                )));
            }
            Ok(())
        }
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => Ok(()),
        Err(err) => Err(anchor_invalid_schema(format!(
            "failed to inspect {label}: {err}"
        ))),
    }
}

fn write_authenticated_anchor_file(
    path: &Path,
    anchor: &AntiRollbackAnchor,
) -> Result<(), StorageError> {
    validate_anchor_fields(anchor)?;
    let key = resolve_anchor_hmac_key()?;
    let norm_path = normalize_anchor_path(path);
    reject_symlink_path(&norm_path, "anti-rollback anchor path")?;

    let parent = norm_path
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or_else(|| Path::new("."));
    let norm_parent = normalize_anchor_path(parent);
    reject_symlink_path(&norm_parent, "anti-rollback anchor parent directory")?;
    std::fs::create_dir_all(&norm_parent).map_err(|err| {
        anchor_invalid_schema(format!("failed to create anchor directory: {err}"))
    })?;
    reject_symlink_path(&norm_parent, "anti-rollback anchor parent directory")?;

    let mac_hex = crate::anchor_mac::sign_anchor_hex(
        &key,
        ANCHOR_SCHEMA_VERSION,
        &anchor.anchor_id,
        anchor.d_fence_generation,
        anchor.i_permission_epoch,
        anchor.d_commit_cursor,
    );
    let envelope = SignedAntiRollbackAnchor {
        schema_version: ANCHOR_SCHEMA_VERSION,
        anchor: SignedAnchorFields {
            anchor_id: anchor.anchor_id.clone(),
            d_fence_generation: anchor.d_fence_generation,
            i_permission_epoch: anchor.i_permission_epoch,
            d_commit_cursor: anchor.d_commit_cursor,
        },
        mac_hex,
    };
    let payload = serde_json::to_vec(&envelope).map_err(|err| {
        anchor_invalid_schema(format!("failed to serialize signed anchor: {err}"))
    })?;
    if payload.len() > MAX_ANCHOR_FILE_BYTES {
        return Err(anchor_invalid_schema(format!(
            "signed anchor exceeds {MAX_ANCHOR_FILE_BYTES} bytes"
        )));
    }

    let file_name = norm_path
        .file_name()
        .and_then(|n| n.to_str())
        .unwrap_or("anchor");
    let pid = std::process::id();

    let mut created: Option<(std::path::PathBuf, std::fs::File)> = None;
    for _ in 0..64 {
        let seq = ANCHOR_TMP_SEQ.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        let nanos = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map(|d| d.as_nanos())
            .unwrap_or(0);
        let tmp_path = norm_parent.join(format!(".{file_name}.tmp.{pid}.{seq}.{nanos}"));
        let mut opts = std::fs::OpenOptions::new();
        opts.write(true).create_new(true);
        #[cfg(unix)]
        {
            use std::os::unix::fs::OpenOptionsExt;
            opts.mode(0o600);
        }
        match opts.open(&tmp_path) {
            Ok(file) => {
                created = Some((tmp_path, file));
                break;
            }
            Err(err) if err.kind() == std::io::ErrorKind::AlreadyExists => continue,
            Err(err) => {
                return Err(anchor_invalid_schema(format!(
                    "failed to create temporary anchor file: {err}"
                )));
            }
        }
    }

    let (tmp_path, mut file) = created
        .ok_or_else(|| anchor_invalid_schema("failed to allocate unique temporary anchor file"))?;

    let mut renamed = false;
    let write_res: Result<(), StorageError> = (|| {
        use std::io::Write;
        file.write_all(&payload).map_err(|err| {
            anchor_invalid_schema(format!("failed to write temporary anchor file: {err}"))
        })?;
        file.sync_all().map_err(|err| {
            anchor_tx_unavailable(format!("failed to fsync temporary anchor file: {err}"))
        })?;
        drop(file);
        reject_symlink_path(&norm_path, "anti-rollback anchor path")?;
        std::fs::rename(&tmp_path, &norm_path).map_err(|err| {
            anchor_invalid_schema(format!("failed to atomically replace anchor file: {err}"))
        })?;
        renamed = true;
        #[cfg(unix)]
        {
            let dir_file = std::fs::File::open(&norm_parent).map_err(|err| {
                anchor_tx_unavailable(format!(
                    "failed to open anchor parent directory for fsync: {err}"
                ))
            })?;
            dir_file.sync_all().map_err(|err| {
                anchor_tx_unavailable(format!("failed to fsync anchor parent directory: {err}"))
            })?;
        }
        Ok(())
    })();

    if write_res.is_err() && !renamed {
        let _ = std::fs::remove_file(&tmp_path);
    }
    write_res
}

fn read_authenticated_anchor_file(path: &Path) -> Result<AntiRollbackAnchor, StorageError> {
    let key = resolve_anchor_hmac_key()?;
    let norm_path = normalize_anchor_path(path);

    let meta = std::fs::symlink_metadata(&norm_path).map_err(|err| {
        anchor_invalid_schema(format!("failed to stat anti-rollback anchor: {err}"))
    })?;
    if meta.file_type().is_symlink() {
        return Err(anchor_invalid_schema(
            "symlink rejected at anti-rollback anchor",
        ));
    }
    if !meta.file_type().is_file() {
        return Err(anchor_invalid_schema(
            "non-regular file rejected at anti-rollback anchor",
        ));
    }
    if meta.len() > MAX_ANCHOR_FILE_BYTES as u64 {
        return Err(anchor_invalid_schema(format!(
            "anti-rollback anchor exceeds {MAX_ANCHOR_FILE_BYTES} bytes"
        )));
    }

    let file = {
        let mut opts = std::fs::OpenOptions::new();
        opts.read(true);
        #[cfg(unix)]
        {
            use std::os::unix::fs::OpenOptionsExt;
            if UNIX_O_NOFOLLOW != 0 {
                opts.custom_flags(UNIX_O_NOFOLLOW);
            }
        }
        opts.open(&norm_path).map_err(|err| {
            anchor_invalid_schema(format!("failed to open anti-rollback anchor: {err}"))
        })?
    };

    let fd_meta = file.metadata().map_err(|err| {
        anchor_invalid_schema(format!("failed to fstat anti-rollback anchor: {err}"))
    })?;
    if !fd_meta.is_file() {
        return Err(anchor_invalid_schema(
            "non-regular file rejected at anti-rollback anchor",
        ));
    }
    #[cfg(unix)]
    {
        use std::os::unix::fs::MetadataExt;
        if (meta.dev(), meta.ino()) != (fd_meta.dev(), fd_meta.ino()) {
            return Err(anchor_invalid_schema(
                "anti-rollback anchor identity changed during open (TOCTOU rejected)",
            ));
        }
    }
    if fd_meta.len() > MAX_ANCHOR_FILE_BYTES as u64 {
        return Err(anchor_invalid_schema(format!(
            "anti-rollback anchor exceeds {MAX_ANCHOR_FILE_BYTES} bytes"
        )));
    }

    let mut bytes = Vec::new();
    use std::io::Read;
    file.take((MAX_ANCHOR_FILE_BYTES + 1) as u64)
        .read_to_end(&mut bytes)
        .map_err(|err| {
            anchor_invalid_schema(format!("failed to read anti-rollback anchor: {err}"))
        })?;
    if bytes.len() > MAX_ANCHOR_FILE_BYTES {
        return Err(anchor_invalid_schema(format!(
            "anti-rollback anchor exceeds {MAX_ANCHOR_FILE_BYTES} bytes"
        )));
    }

    let envelope: SignedAntiRollbackAnchor = serde_json::from_slice(&bytes).map_err(|err| {
        anchor_invalid_schema(format!(
            "invalid or unsigned anti-rollback anchor envelope: {err}"
        ))
    })?;
    if envelope.schema_version != ANCHOR_SCHEMA_VERSION {
        return Err(anchor_invalid_schema(format!(
            "unsupported anti-rollback anchor schema_version: {}",
            envelope.schema_version
        )));
    }

    let anchor = AntiRollbackAnchor {
        anchor_id: envelope.anchor.anchor_id,
        d_fence_generation: envelope.anchor.d_fence_generation,
        i_permission_epoch: envelope.anchor.i_permission_epoch,
        d_commit_cursor: envelope.anchor.d_commit_cursor,
    };

    let verified = crate::anchor_mac::verify_anchor_hex(
        &key,
        envelope.schema_version,
        &anchor.anchor_id,
        anchor.d_fence_generation,
        anchor.i_permission_epoch,
        anchor.d_commit_cursor,
        &envelope.mac_hex,
    );
    if !verified {
        return Err(anchor_invalid_schema(
            "anti-rollback anchor integrity verification failed",
        ));
    }
    validate_anchor_fields(&anchor)?;
    Ok(anchor)
}

#[cfg(test)]
mod anchor_integrity_tests {
    use super::*;
    use crate::SqliteMemoryStorage;
    use std::sync::Mutex;

    static ENV_LOCK: Mutex<()> = Mutex::new(());
    static TEST_DIR_SEQ: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);

    const TEST_KEY_A_HEX: &str = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";
    const TEST_KEY_B_HEX: &str = "fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210";

    fn unique_dir(label: &str) -> std::path::PathBuf {
        let seq = TEST_DIR_SEQ.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        let pid = std::process::id();
        let dir = std::env::temp_dir().join(format!("aimba-rg-integrity-{label}-{pid}-{seq}"));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).expect("create temp dir");
        dir
    }

    struct EnvGuard {
        prev: Option<String>,
    }

    impl EnvGuard {
        fn set(val: Option<&str>) -> Self {
            let prev = std::env::var(ANCHOR_HMAC_KEY_HEX_ENV).ok();
            match val {
                Some(v) => std::env::set_var(ANCHOR_HMAC_KEY_HEX_ENV, v),
                None => std::env::remove_var(ANCHOR_HMAC_KEY_HEX_ENV),
            }
            Self { prev }
        }
    }

    impl Drop for EnvGuard {
        fn drop(&mut self) {
            match &self.prev {
                Some(v) => std::env::set_var(ANCHOR_HMAC_KEY_HEX_ENV, v),
                None => std::env::remove_var(ANCHOR_HMAC_KEY_HEX_ENV),
            }
        }
    }

    fn sample_anchor(gen: u64, epoch: u64, cursor: u64) -> AntiRollbackAnchor {
        AntiRollbackAnchor {
            anchor_id: "anchor-prod-01".to_string(),
            d_fence_generation: gen,
            i_permission_epoch: epoch,
            d_commit_cursor: cursor,
        }
    }

    #[cfg(unix)]
    #[test]
    fn unix_o_nofollow_constant_matches_target_uapi() {
        #[cfg(all(target_os = "linux", any(target_arch = "aarch64", target_arch = "arm")))]
        assert_eq!(UNIX_O_NOFOLLOW, 0x8000);
        #[cfg(all(
            target_os = "linux",
            any(
                target_arch = "x86_64",
                target_arch = "x86",
                target_arch = "riscv64",
                target_arch = "s390x"
            )
        ))]
        assert_eq!(UNIX_O_NOFOLLOW, 0x20000);
        #[cfg(any(
            target_os = "macos",
            target_os = "freebsd",
            target_os = "ios",
            target_os = "openbsd",
            target_os = "netbsd"
        ))]
        assert_eq!(UNIX_O_NOFOLLOW, 0x0100);
    }

    #[test]
    fn missing_env_key_fails_closed() {
        let _guard = ENV_LOCK.lock().unwrap();
        let _env = EnvGuard::set(None);
        let dir = unique_dir("missing-key");
        let path = dir.join("anchor.json");
        assert!(
            SqliteMemoryStorage::write_anti_rollback_anchor(&path, &sample_anchor(1, 1, 1))
                .is_err(),
            "write must fail closed when AIMBA_ANCHOR_HMAC_KEY_HEX is unset"
        );
        assert!(
            SqliteMemoryStorage::read_anti_rollback_anchor(&path).is_err(),
            "read must fail closed when AIMBA_ANCHOR_HMAC_KEY_HEX is unset"
        );
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn roundtrip_overwrite_and_posix_0600_mode() {
        let _guard = ENV_LOCK.lock().unwrap();
        let _env = EnvGuard::set(Some(TEST_KEY_A_HEX));
        let dir = unique_dir("roundtrip");
        let path = dir.join("anchor.json");

        let a1 = sample_anchor(3, 2, 100);
        SqliteMemoryStorage::write_anti_rollback_anchor(&path, &a1).expect("write a1");

        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            let mode = std::fs::symlink_metadata(&path)
                .expect("stat anchor")
                .permissions()
                .mode()
                & 0o777;
            assert_eq!(mode, 0o600, "anchor file must be created with 0600 mode");
        }

        let got1 = SqliteMemoryStorage::read_anti_rollback_anchor(&path).expect("read a1");
        assert_eq!(got1.anchor_id, a1.anchor_id);
        assert_eq!(got1.d_fence_generation, 3);
        assert_eq!(got1.i_permission_epoch, 2);
        assert_eq!(got1.d_commit_cursor, 100);

        let a2 = sample_anchor(4, 3, 200);
        SqliteMemoryStorage::write_anti_rollback_anchor(&path, &a2).expect("overwrite a2");
        let got2 = SqliteMemoryStorage::read_anti_rollback_anchor(&path).expect("read a2");
        assert_eq!(got2.d_fence_generation, 4);
        assert_eq!(got2.i_permission_epoch, 3);
        assert_eq!(got2.d_commit_cursor, 200);

        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn field_bounds_validation_enforced_on_write() {
        let _guard = ENV_LOCK.lock().unwrap();
        let _env = EnvGuard::set(Some(TEST_KEY_A_HEX));
        let dir = unique_dir("bounds");
        let path = dir.join("anchor.json");

        let invalid_cases = [
            AntiRollbackAnchor {
                anchor_id: "   ".to_string(),
                d_fence_generation: 1,
                i_permission_epoch: 1,
                d_commit_cursor: 1,
            },
            sample_anchor(0, 1, 1),
            sample_anchor(1, 0, 1),
            sample_anchor(1, 1, 0),
            sample_anchor((i64::MAX as u64) + 1, 1, 1),
            sample_anchor(1, (i64::MAX as u64) + 1, 1),
            sample_anchor(1, 1, (i64::MAX as u64) + 1),
        ];
        let key = crate::anchor_mac::hex_decode_any_case_32(TEST_KEY_A_HEX).unwrap();
        for bad in &invalid_cases {
            assert!(
                SqliteMemoryStorage::write_anti_rollback_anchor(&path, bad).is_err(),
                "invalid anchor {bad:?} must be rejected on write"
            );
            // Even if validly signed on disk, read path must reject semantically invalid fields.
            let mac = crate::anchor_mac::sign_anchor_hex(
                &key,
                ANCHOR_SCHEMA_VERSION,
                &bad.anchor_id,
                bad.d_fence_generation,
                bad.i_permission_epoch,
                bad.d_commit_cursor,
            );
            let env = SignedAntiRollbackAnchor {
                schema_version: ANCHOR_SCHEMA_VERSION,
                anchor: SignedAnchorFields {
                    anchor_id: bad.anchor_id.clone(),
                    d_fence_generation: bad.d_fence_generation,
                    i_permission_epoch: bad.i_permission_epoch,
                    d_commit_cursor: bad.d_commit_cursor,
                },
                mac_hex: mac,
            };
            std::fs::write(&path, serde_json::to_vec(&env).unwrap()).expect("write signed bad");
            assert!(
                SqliteMemoryStorage::read_anti_rollback_anchor(&path).is_err(),
                "invalid anchor {bad:?} must be rejected on read after MAC verify"
            );
        }

        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn single_bit_tamper_rejected() {
        let _guard = ENV_LOCK.lock().unwrap();
        let _env = EnvGuard::set(Some(TEST_KEY_A_HEX));
        let dir = unique_dir("tamper");
        let path = dir.join("anchor.json");

        SqliteMemoryStorage::write_anti_rollback_anchor(&path, &sample_anchor(10, 5, 999))
            .expect("write");
        let raw = std::fs::read_to_string(&path).expect("read raw");

        for (from, to) in [
            ("\"d_fence_generation\":10", "\"d_fence_generation\":11"),
            ("\"i_permission_epoch\":5", "\"i_permission_epoch\":6"),
            ("\"d_commit_cursor\":999", "\"d_commit_cursor\":998"),
            ("anchor-prod-01", "anchor-prod-02"),
        ] {
            assert!(raw.contains(from), "expected {from} in {raw}");
            std::fs::write(&path, raw.replacen(from, to, 1)).expect("write tampered");
            assert!(
                SqliteMemoryStorage::read_anti_rollback_anchor(&path).is_err(),
                "tampered field ({from} -> {to}) must fail closed"
            );
        }

        let mut parsed: serde_json::Value = serde_json::from_str(&raw).expect("parse");
        let mac = parsed["mac_hex"].as_str().expect("mac_hex").to_string();
        let flipped = if let Some(rest) = mac.strip_prefix('a') {
            format!("b{rest}")
        } else {
            format!("a{}", &mac[1..])
        };
        parsed["mac_hex"] = serde_json::Value::String(flipped);
        std::fs::write(&path, serde_json::to_vec(&parsed).unwrap()).expect("write flipped mac");
        assert!(SqliteMemoryStorage::read_anti_rollback_anchor(&path).is_err());

        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn legacy_unsigned_outer_and_nested_unknown_fields_rejected() {
        let _guard = ENV_LOCK.lock().unwrap();
        let _env = EnvGuard::set(Some(TEST_KEY_A_HEX));
        let dir = unique_dir("legacy-unknown");
        let path = dir.join("anchor.json");

        let legacy = serde_json::json!({
            "anchor_id": "anchor-prod-01",
            "d_fence_generation": 1,
            "i_permission_epoch": 1,
            "d_commit_cursor": 1
        });
        std::fs::write(&path, serde_json::to_vec(&legacy).unwrap()).expect("write legacy");
        assert!(SqliteMemoryStorage::read_anti_rollback_anchor(&path).is_err());

        SqliteMemoryStorage::write_anti_rollback_anchor(&path, &sample_anchor(1, 1, 1))
            .expect("write signed");
        let valid_bytes = std::fs::read(&path).unwrap();

        // Outer unknown field rejected
        let mut outer: serde_json::Value = serde_json::from_slice(&valid_bytes).unwrap();
        outer
            .as_object_mut()
            .unwrap()
            .insert("unexpected".to_string(), serde_json::json!(true));
        std::fs::write(&path, serde_json::to_vec(&outer).unwrap()).expect("write outer");
        assert!(SqliteMemoryStorage::read_anti_rollback_anchor(&path).is_err());

        // Nested unknown field inside `anchor` rejected
        let mut nested: serde_json::Value = serde_json::from_slice(&valid_bytes).unwrap();
        nested["anchor"]
            .as_object_mut()
            .unwrap()
            .insert("nested_extra".to_string(), serde_json::json!(42));
        std::fs::write(&path, serde_json::to_vec(&nested).unwrap()).expect("write nested");
        assert!(SqliteMemoryStorage::read_anti_rollback_anchor(&path).is_err());

        // Older schema_version == 1 rejected
        let mut old_ver: serde_json::Value = serde_json::from_slice(&valid_bytes).unwrap();
        old_ver["schema_version"] = serde_json::json!(1);
        std::fs::write(&path, serde_json::to_vec(&old_ver).unwrap()).expect("write old_ver");
        assert!(SqliteMemoryStorage::read_anti_rollback_anchor(&path).is_err());

        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn wrong_key_weak_all_zero_and_repeated_byte_keys_rejected() {
        let _guard = ENV_LOCK.lock().unwrap();
        let dir = unique_dir("key-env");
        let path = dir.join("anchor.json");

        {
            let _env = EnvGuard::set(Some(TEST_KEY_A_HEX));
            SqliteMemoryStorage::write_anti_rollback_anchor(&path, &sample_anchor(5, 2, 10))
                .expect("write with key A");
        }
        {
            let _env = EnvGuard::set(Some(TEST_KEY_B_HEX));
            assert!(SqliteMemoryStorage::read_anti_rollback_anchor(&path).is_err());
        }
        for bad_key in [
            "00".repeat(32), // all-zero weak key
            "aa".repeat(32), // repeated-byte weak key
            "ab".repeat(31), // 31 bytes (< 64 hex chars)
            "ab".repeat(33), // 33 bytes (> 64 hex chars)
            "not-valid-hex!!!".to_string(),
        ] {
            let _env = EnvGuard::set(Some(&bad_key));
            assert!(
                SqliteMemoryStorage::write_anti_rollback_anchor(&path, &sample_anchor(6, 2, 11))
                    .is_err(),
                "bad key {bad_key} must fail closed on write"
            );
            assert!(
                SqliteMemoryStorage::read_anti_rollback_anchor(&path).is_err(),
                "bad key {bad_key} must fail closed on read"
            );
        }
        {
            let _env = EnvGuard::set(Some(TEST_KEY_A_HEX));
            let preserved = SqliteMemoryStorage::read_anti_rollback_anchor(&path)
                .expect("original anchor preserved after failed writes");
            assert_eq!(preserved.d_fence_generation, 5);
        }

        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn oversized_and_o_nofollow_symlink_rejected() {
        let _guard = ENV_LOCK.lock().unwrap();
        let _env = EnvGuard::set(Some(TEST_KEY_A_HEX));
        let dir = unique_dir("symlink-size");

        let big = dir.join("oversized.json");
        std::fs::write(&big, vec![b' '; MAX_ANCHOR_FILE_BYTES + 1]).expect("write big");
        assert!(SqliteMemoryStorage::read_anti_rollback_anchor(&big).is_err());

        #[cfg(unix)]
        {
            let target = dir.join("outside.json");
            let link = dir.join("link.json");
            std::os::unix::fs::symlink(&target, &link).expect("create symlink");
            assert!(SqliteMemoryStorage::write_anti_rollback_anchor(
                &link,
                &sample_anchor(1, 1, 1)
            )
            .is_err());
            assert!(!target.exists(), "symlink target must not be created");

            SqliteMemoryStorage::write_anti_rollback_anchor(&target, &sample_anchor(1, 1, 1))
                .expect("write target");
            assert!(
                SqliteMemoryStorage::read_anti_rollback_anchor(&link).is_err(),
                "O_NOFOLLOW read must reject symlink"
            );
        }

        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn concurrent_multithreaded_writes_leave_valid_anchor_and_no_temp_files() {
        let _guard = ENV_LOCK.lock().unwrap();
        let _env = EnvGuard::set(Some(TEST_KEY_A_HEX));
        let dir = unique_dir("concurrent");
        let path = dir.join("anchor.json");

        std::thread::scope(|scope| {
            for t in 1u64..=8 {
                let p = path.clone();
                scope.spawn(move || {
                    for iter in 1u64..=10 {
                        let a = sample_anchor(t, iter, t * 100 + iter);
                        SqliteMemoryStorage::write_anti_rollback_anchor(&p, &a)
                            .expect("concurrent atomic write");
                    }
                });
            }
        });

        let final_anchor =
            SqliteMemoryStorage::read_anti_rollback_anchor(&path).expect("valid final anchor");
        assert!((1..=8).contains(&final_anchor.d_fence_generation));
        assert!((1..=10).contains(&final_anchor.i_permission_epoch));

        let leftovers: Vec<String> = std::fs::read_dir(&dir)
            .expect("read dir")
            .filter_map(|e| e.ok())
            .map(|e| e.file_name().to_string_lossy().into_owned())
            .filter(|name| name.contains(".tmp."))
            .collect();
        assert!(
            leftovers.is_empty(),
            "no temporary files may remain after concurrent writes: {leftovers:?}"
        );

        let _ = std::fs::remove_dir_all(&dir);
    }
}
