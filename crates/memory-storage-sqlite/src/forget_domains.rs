//! Multi-domain Forget T1/T2 tracking and storage participants.

use std::fs;
use std::path::{Path, PathBuf};
use std::time::Duration;

use memory_domain::OpaqueId;
use memory_storage::StorageError;
use rusqlite::{params, Connection, OptionalExtension};

use crate::anchor_crypto::{constant_time_eq, hex_decode, hex_encode, hmac_sha256};
use crate::restore_gate::AnchorAuthKey;
use crate::SqliteMemoryStorage;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ForgetDomainKind {
    VectorIndex,
    EventStore,
    ContextVersionStore,
    DeliveryAdapter,
    Custom,
}

impl ForgetDomainKind {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::VectorIndex => "VectorIndex",
            Self::EventStore => "EventStore",
            Self::ContextVersionStore => "ContextVersionStore",
            Self::DeliveryAdapter => "DeliveryAdapter",
            Self::Custom => "Custom",
        }
    }

    pub fn parse(value: &str) -> Result<Self, StorageError> {
        match value {
            "VectorIndex" => Ok(Self::VectorIndex),
            "EventStore" => Ok(Self::EventStore),
            "ContextVersionStore" => Ok(Self::ContextVersionStore),
            "DeliveryAdapter" => Ok(Self::DeliveryAdapter),
            "Custom" => Ok(Self::Custom),
            _ => Err(StorageError::InvalidSchema),
        }
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ForgetStorageDomain {
    pub domain_id: String,
    pub domain_kind: ForgetDomainKind,
    pub required: bool,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ForgetDomainCleanupState {
    Pending,
    Confirmed,
    Excepted,
}

impl ForgetDomainCleanupState {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Pending => "pending",
            Self::Confirmed => "confirmed",
            Self::Excepted => "excepted",
        }
    }

    pub fn parse(value: &str) -> Result<Self, StorageError> {
        match value {
            "pending" => Ok(Self::Pending),
            "confirmed" => Ok(Self::Confirmed),
            "excepted" => Ok(Self::Excepted),
            _ => Err(StorageError::InvalidSchema),
        }
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ForgetDomainCleanupStatus {
    pub memory_id: String,
    pub domain_id: String,
    pub fence_sequence: i64,
    pub state: ForgetDomainCleanupState,
    pub tombstone_confirmed: bool,
    pub canary_hits: Option<usize>,
    pub exception_ref: Option<String>,
    pub revocation_permission_epoch: Option<u64>,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ForgetDomainPurgeRequest<'a> {
    pub memory_id: &'a OpaqueId,
    pub fence_sequence: i64,
    pub canary: &'a [u8],
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ForgetDomainPurgeReceipt {
    pub domain_id: String,
    pub fence_sequence: i64,
    pub tombstone_confirmed: bool,
    pub canary_hits: usize,
}

#[derive(Clone, Debug, Eq, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct ResidualExceptionProof {
    pub memory_id: String,
    pub domain_id: String,
    pub fence_sequence: i64,
    pub exception_ref: String,
    pub revoked_credential_id: String,
    pub revocation_permission_epoch: u64,
    pub mac: String,
}

fn exception_key_fp(key: &AnchorAuthKey) -> String {
    hex_encode(&hmac_sha256(
        key.as_bytes(),
        b"memory-storage-sqlite/i-exception-authority-v1",
    ))
}

fn residual_exception_payload(
    memory_id: &str,
    domain_id: &str,
    fence_sequence: i64,
    exception_ref: &str,
    revoked_credential_id: &str,
    revocation_permission_epoch: u64,
) -> Result<Vec<u8>, StorageError> {
    fn append_field(out: &mut Vec<u8>, field: &[u8]) -> Result<(), StorageError> {
        let len = u64::try_from(field.len()).map_err(|_| StorageError::InvalidSchema)?;
        out.extend_from_slice(&len.to_be_bytes());
        out.extend_from_slice(field);
        Ok(())
    }
    let mut out = Vec::with_capacity(160);
    append_field(&mut out, b"memory-storage-sqlite/residual-exception-proof")?;
    append_field(&mut out, memory_id.as_bytes())?;
    append_field(&mut out, domain_id.as_bytes())?;
    append_field(&mut out, &fence_sequence.to_be_bytes())?;
    append_field(&mut out, exception_ref.as_bytes())?;
    append_field(&mut out, revoked_credential_id.as_bytes())?;
    append_field(&mut out, &revocation_permission_epoch.to_be_bytes())?;
    Ok(out)
}

pub fn sign_residual_exception_proof(
    memory_id: &OpaqueId,
    domain_id: &str,
    fence_sequence: i64,
    exception_ref: &str,
    revoked_credential_id: &str,
    revocation_permission_epoch: u64,
    key: &AnchorAuthKey,
) -> Result<ResidualExceptionProof, StorageError> {
    if domain_id.trim().is_empty()
        || exception_ref.trim().is_empty()
        || revoked_credential_id.trim().is_empty()
        || fence_sequence <= 0
        || revocation_permission_epoch == 0
        || revocation_permission_epoch > i64::MAX as u64
    {
        return Err(StorageError::InvalidSchema);
    }
    let payload = residual_exception_payload(
        memory_id.as_str(),
        domain_id,
        fence_sequence,
        exception_ref,
        revoked_credential_id,
        revocation_permission_epoch,
    )?;
    let mac = hex_encode(&hmac_sha256(key.as_bytes(), &payload));
    Ok(ResidualExceptionProof {
        memory_id: memory_id.as_str().to_owned(),
        domain_id: domain_id.to_owned(),
        fence_sequence,
        exception_ref: exception_ref.to_owned(),
        revoked_credential_id: revoked_credential_id.to_owned(),
        revocation_permission_epoch,
        mac,
    })
}

pub trait ForgetStorageParticipant {
    fn domain_id(&self) -> &str;
    fn domain_kind(&self) -> ForgetDomainKind;
    fn purge_and_verify(
        &mut self,
        request: &ForgetDomainPurgeRequest<'_>,
    ) -> Result<ForgetDomainPurgeReceipt, StorageError>;
}

/// Real file-backed SQLite vector index participant for T2 physical erasure.
pub struct SqliteVectorIndexFileParticipant {
    domain_id: String,
    db_path: PathBuf,
}

impl SqliteVectorIndexFileParticipant {
    pub fn new(domain_id: impl Into<String>, db_path: impl Into<PathBuf>) -> Self {
        Self {
            domain_id: domain_id.into(),
            db_path: db_path.into(),
        }
    }

    pub fn db_path(&self) -> &Path {
        &self.db_path
    }
}

impl ForgetStorageParticipant for SqliteVectorIndexFileParticipant {
    fn domain_id(&self) -> &str {
        &self.domain_id
    }

    fn domain_kind(&self) -> ForgetDomainKind {
        ForgetDomainKind::VectorIndex
    }

    fn purge_and_verify(
        &mut self,
        request: &ForgetDomainPurgeRequest<'_>,
    ) -> Result<ForgetDomainPurgeReceipt, StorageError> {
        if request.canary.is_empty() || request.fence_sequence <= 0 {
            return Err(StorageError::InvalidSchema);
        }

        reject_sqlite_symlinks(&self.db_path, true)?;

        let conn =
            Connection::open(&self.db_path).map_err(|_| StorageError::TransactionUnavailable)?;
        conn.busy_timeout(Duration::from_secs(5))
            .map_err(|_| StorageError::TransactionUnavailable)?;
        conn.execute_batch("PRAGMA secure_delete = ON;")
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let has_vector_table: bool = conn
            .query_row(
                "SELECT EXISTS(
                     SELECT 1 FROM sqlite_master
                     WHERE type = 'table' AND name = 'vector_documents'
                 )",
                [],
                |row| row.get(0),
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;

        if !has_vector_table {
            return Err(StorageError::InvalidSchema);
        }
        conn.execute(
            "DELETE FROM vector_documents WHERE memory_id = ?1",
            params![request.memory_id.as_str()],
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;

        checkpoint_truncate(&conn)?;
        conn.execute_batch("VACUUM;")
            .map_err(|_| StorageError::TransactionUnavailable)?;
        checkpoint_truncate(&conn)?;
        drop(conn);

        reject_sqlite_symlinks(&self.db_path, true)?;
        let canary_hits = scan_sqlite_files_for_canary(&self.db_path, request.canary)?;

        Ok(ForgetDomainPurgeReceipt {
            domain_id: self.domain_id.clone(),
            fence_sequence: request.fence_sequence,
            tombstone_confirmed: true,
            canary_hits,
        })
    }
}

pub(crate) fn init_forget_domains_schema(conn: &Connection) -> Result<(), StorageError> {
    conn.execute_batch(
        "CREATE TABLE IF NOT EXISTS forget_storage_domains (
             domain_id TEXT PRIMARY KEY NOT NULL,
             domain_kind TEXT NOT NULL CHECK(domain_kind IN ('VectorIndex','EventStore','ContextVersionStore','DeliveryAdapter','Custom')),
             required INTEGER NOT NULL DEFAULT 1 CHECK(required IN (0,1)),
             registered_at TEXT NOT NULL
         );
         CREATE TABLE IF NOT EXISTS forget_domain_cleanup_status (
             memory_id TEXT NOT NULL,
             domain_id TEXT NOT NULL,
             fence_sequence INTEGER NOT NULL CHECK(fence_sequence > 0),
             state TEXT NOT NULL CHECK(state IN ('pending','confirmed','excepted')),
             tombstone_confirmed INTEGER NOT NULL DEFAULT 0 CHECK(tombstone_confirmed IN (0,1)),
             canary_hits INTEGER,
             exception_ref TEXT,
             revocation_permission_epoch INTEGER,
             updated_at TEXT NOT NULL,
             PRIMARY KEY(memory_id, domain_id),
             CHECK((state = 'pending')
                 OR (state = 'confirmed' AND tombstone_confirmed = 1 AND canary_hits = 0)
                 OR (state = 'excepted' AND exception_ref IS NOT NULL AND length(trim(exception_ref)) > 0
                     AND revocation_permission_epoch IS NOT NULL AND revocation_permission_epoch > 0))
         );
         CREATE TABLE IF NOT EXISTS forget_exception_authority_binding (
             singleton INTEGER PRIMARY KEY CHECK(singleton = 1),
             key_fingerprint TEXT NOT NULL,
             bound_at TEXT NOT NULL
         );",
    )
    .map_err(|_| StorageError::TransactionUnavailable)
}

pub(crate) fn checkpoint_truncate(connection: &Connection) -> Result<(i64, i64), StorageError> {
    let previous_timeout_ms: i64 = connection
        .query_row("PRAGMA busy_timeout", [], |row| row.get(0))
        .map_err(|_| StorageError::TransactionUnavailable)?;

    connection
        .busy_timeout(Duration::ZERO)
        .map_err(|_| StorageError::TransactionUnavailable)?;

    let checkpoint_result = connection
        .query_row("PRAGMA wal_checkpoint(TRUNCATE)", [], |row| {
            Ok((
                row.get::<_, i64>(0)?,
                row.get::<_, i64>(1)?,
                row.get::<_, i64>(2)?,
            ))
        })
        .map_err(|_| StorageError::TransactionUnavailable);

    let restore_result = connection
        .busy_timeout(Duration::from_millis(previous_timeout_ms.max(0) as u64))
        .map_err(|_| StorageError::TransactionUnavailable);

    restore_result?;
    super::validate_wal_checkpoint(checkpoint_result?)
}

pub(crate) fn reject_sqlite_symlinks(
    path: &Path,
    require_primary_exists: bool,
) -> Result<(), StorageError> {
    for (index, suffix) in ["", "-wal", "-shm"].iter().enumerate() {
        let candidate = sqlite_sidecar(path, suffix);
        match fs::symlink_metadata(&candidate) {
            Ok(meta) => {
                if meta.file_type().is_symlink() || !meta.is_file() {
                    return Err(StorageError::PermissionDenied);
                }
            }
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => {
                if index == 0 && require_primary_exists {
                    return Err(StorageError::InvalidReference);
                }
            }
            Err(_) => return Err(StorageError::TransactionUnavailable),
        }
    }
    Ok(())
}

pub(crate) fn scan_sqlite_files_for_canary(
    path: &Path,
    canary: &[u8],
) -> Result<usize, StorageError> {
    if canary.is_empty() {
        return Err(StorageError::InvalidSchema);
    }

    let mut hits = 0usize;
    for suffix in ["", "-wal", "-shm"] {
        let candidate = sqlite_sidecar(path, suffix);
        match fs::read(&candidate) {
            Ok(bytes) => hits += super::count_occurrences(&bytes, canary),
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => {}
            Err(_) => return Err(StorageError::TransactionUnavailable),
        }
    }
    Ok(hits)
}

fn sqlite_sidecar(path: &Path, suffix: &str) -> PathBuf {
    let mut name = path.as_os_str().to_os_string();
    name.push(suffix);
    PathBuf::from(name)
}

pub(crate) fn enqueue_required_domain_cleanup_in_tx(
    connection: &Connection,
    memory_id: &str,
    sequence: i64,
) -> Result<(), StorageError> {
    let tables_exist: bool = connection
        .query_row(
            "SELECT EXISTS(
                 SELECT 1 FROM sqlite_master
                 WHERE type = 'table' AND name = 'forget_storage_domains'
             ) AND EXISTS(
                 SELECT 1 FROM sqlite_master
                 WHERE type = 'table' AND name = 'forget_domain_cleanup_status'
             )",
            [],
            |row| row.get(0),
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;

    if !tables_exist {
        return Ok(());
    }

    connection
        .execute(
            "INSERT INTO forget_domain_cleanup_status (
                 memory_id, domain_id, fence_sequence, state,
                 tombstone_confirmed, canary_hits, exception_ref,
                 revocation_permission_epoch, updated_at
             )
             SELECT
                 ?1, d.domain_id, ?2, 'pending',
                 0, NULL, NULL, NULL, strftime('%Y-%m-%dT%H:%M:%fZ','now')
             FROM forget_storage_domains d
             WHERE d.required = 1
             ON CONFLICT(memory_id, domain_id) DO UPDATE SET
                 fence_sequence = MAX(
                     forget_domain_cleanup_status.fence_sequence,
                     excluded.fence_sequence
                 ),
                 state = CASE
                     WHEN excluded.fence_sequence > forget_domain_cleanup_status.fence_sequence
                         THEN 'pending'
                     ELSE forget_domain_cleanup_status.state
                 END,
                 tombstone_confirmed = CASE
                     WHEN excluded.fence_sequence > forget_domain_cleanup_status.fence_sequence
                         THEN 0
                     ELSE forget_domain_cleanup_status.tombstone_confirmed
                 END,
                 canary_hits = CASE
                     WHEN excluded.fence_sequence > forget_domain_cleanup_status.fence_sequence
                         THEN NULL
                     ELSE forget_domain_cleanup_status.canary_hits
                 END,
                 exception_ref = CASE
                     WHEN excluded.fence_sequence > forget_domain_cleanup_status.fence_sequence
                         THEN NULL
                     ELSE forget_domain_cleanup_status.exception_ref
                 END,
                 revocation_permission_epoch = CASE
                     WHEN excluded.fence_sequence > forget_domain_cleanup_status.fence_sequence
                         THEN NULL
                     ELSE forget_domain_cleanup_status.revocation_permission_epoch
                 END,
                 updated_at = excluded.updated_at",
            params![memory_id, sequence],
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;

    Ok(())
}

pub(crate) fn complete_cleanup_task_atomic(
    connection: &Connection,
    memory_id: &str,
    fence_sequence: i64,
) -> Result<bool, StorageError> {
    connection
        .execute_batch("BEGIN IMMEDIATE;")
        .map_err(|_| StorageError::TransactionUnavailable)?;

    let result = (|| -> Result<bool, StorageError> {
        let changed = connection
            .execute(
                "UPDATE forget_cleanup_tasks
                 SET state = 'done'
                 WHERE memory_id = ?1
                   AND fence_sequence = ?2
                   AND NOT EXISTS (
                       SELECT 1
                       FROM forget_storage_domains d
                       LEFT JOIN forget_domain_cleanup_status s
                         ON s.memory_id = ?1
                        AND s.domain_id = d.domain_id
                        AND s.fence_sequence = ?2
                       WHERE d.required = 1
                         AND (
                             s.domain_id IS NULL
                             OR s.state = 'pending'
                             OR (s.state = 'confirmed' AND (s.tombstone_confirmed <> 1 OR s.canary_hits <> 0))
                             OR (s.state = 'excepted' AND (d.domain_kind <> 'DeliveryAdapter'
                                 OR s.exception_ref IS NULL OR length(trim(s.exception_ref)) = 0
                                 OR s.revocation_permission_epoch IS NULL OR s.revocation_permission_epoch <= 0))
                         )
                   )
                   AND NOT EXISTS (
                       SELECT 1 FROM forget_domain_cleanup_status s2
                       WHERE s2.memory_id = ?1 AND s2.fence_sequence = ?2 AND s2.state = 'pending'
                   )",
                params![memory_id, fence_sequence],
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;
        Ok(changed == 1)
    })();

    match result {
        Ok(completed) => {
            if connection.execute_batch("COMMIT;").is_err() {
                let _ = connection.execute_batch("ROLLBACK;");
                return Err(StorageError::TransactionUnavailable);
            }
            Ok(completed)
        }
        Err(error) => {
            let _ = connection.execute_batch("ROLLBACK;");
            Err(error)
        }
    }
}

impl SqliteMemoryStorage {
    pub fn register_forget_storage_domain(
        &mut self,
        domain_id: &str,
        domain_kind: ForgetDomainKind,
        required: bool,
    ) -> Result<(), StorageError> {
        self.ensure_restore_activated()?;
        if domain_id.trim().is_empty() {
            return Err(StorageError::InvalidSchema);
        }

        let tx = self.begin_write()?;
        let existing: Option<(String, i64)> = tx
            .connection()
            .query_row(
                "SELECT domain_kind, required FROM forget_storage_domains WHERE domain_id = ?1",
                params![domain_id],
                |row| Ok((row.get(0)?, row.get(1)?)),
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)?;

        if let Some((existing_kind, existing_required)) = existing {
            if existing_kind != domain_kind.as_str() {
                return Err(StorageError::IdempotencyConflict);
            }
            if existing_required != 0 && !required {
                let has_pending: bool = tx
                    .connection()
                    .query_row(
                        "SELECT EXISTS(
                             SELECT 1 FROM forget_domain_cleanup_status
                             WHERE domain_id = ?1 AND state = 'pending'
                         ) OR EXISTS(
                             SELECT 1 FROM forget_cleanup_tasks
                             WHERE state = 'pending'
                         )",
                        params![domain_id],
                        |row| row.get(0),
                    )
                    .map_err(|_| StorageError::TransactionUnavailable)?;
                if has_pending {
                    return Err(StorageError::PublicationStateConflict);
                }
            }
            tx.connection()
                .execute(
                    "UPDATE forget_storage_domains SET required = ?2 WHERE domain_id = ?1",
                    params![domain_id, i64::from(required)],
                )
                .map_err(|_| StorageError::TransactionUnavailable)?;
            tx.commit()?;
            return Ok(());
        }

        tx.connection()
            .execute(
                "INSERT INTO forget_storage_domains
                     (domain_id, domain_kind, required, registered_at)
                 VALUES (?1, ?2, ?3, strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
                params![domain_id, domain_kind.as_str(), i64::from(required)],
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;
        tx.commit()
    }

    pub fn list_forget_storage_domains(&self) -> Result<Vec<ForgetStorageDomain>, StorageError> {
        let mut stmt = self
            .connection
            .prepare(
                "SELECT domain_id, domain_kind, required
                 FROM forget_storage_domains
                 ORDER BY domain_id ASC",
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let rows = stmt
            .query_map([], |row| {
                Ok((
                    row.get::<_, String>(0)?,
                    row.get::<_, String>(1)?,
                    row.get::<_, i64>(2)?,
                ))
            })
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let mut domains = Vec::new();
        for row in rows {
            let (domain_id, kind_raw, required_raw) =
                row.map_err(|_| StorageError::TransactionUnavailable)?;
            domains.push(ForgetStorageDomain {
                domain_id,
                domain_kind: ForgetDomainKind::parse(&kind_raw)?,
                required: required_raw != 0,
            });
        }
        Ok(domains)
    }

    pub fn forget_domain_cleanup_status(
        &self,
        memory_id: &OpaqueId,
    ) -> Result<Vec<ForgetDomainCleanupStatus>, StorageError> {
        let mut stmt = self
            .connection
            .prepare(
                "SELECT memory_id, domain_id, fence_sequence, state,
                        tombstone_confirmed, canary_hits, exception_ref,
                        revocation_permission_epoch
                 FROM forget_domain_cleanup_status
                 WHERE memory_id = ?1
                 ORDER BY domain_id ASC",
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let rows = stmt
            .query_map(params![memory_id.as_str()], |row| {
                Ok((
                    row.get::<_, String>(0)?,
                    row.get::<_, String>(1)?,
                    row.get::<_, i64>(2)?,
                    row.get::<_, String>(3)?,
                    row.get::<_, i64>(4)?,
                    row.get::<_, Option<i64>>(5)?,
                    row.get::<_, Option<String>>(6)?,
                    row.get::<_, Option<i64>>(7)?,
                ))
            })
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let mut statuses = Vec::new();
        for row in rows {
            let (
                memory_id,
                domain_id,
                fence_sequence,
                state_raw,
                tombstone_confirmed_raw,
                canary_hits_raw,
                exception_ref,
                revocation_epoch_raw,
            ) = row.map_err(|_| StorageError::TransactionUnavailable)?;

            let canary_hits = match canary_hits_raw {
                Some(hits) => Some(usize::try_from(hits).map_err(|_| StorageError::InvalidSchema)?),
                None => None,
            };
            let revocation_permission_epoch = match revocation_epoch_raw {
                Some(epoch) => Some(u64::try_from(epoch).map_err(|_| StorageError::InvalidSchema)?),
                None => None,
            };

            statuses.push(ForgetDomainCleanupStatus {
                memory_id,
                domain_id,
                fence_sequence,
                state: ForgetDomainCleanupState::parse(&state_raw)?,
                tombstone_confirmed: tombstone_confirmed_raw != 0,
                canary_hits,
                exception_ref,
                revocation_permission_epoch,
            });
        }
        Ok(statuses)
    }

    pub fn bind_exception_authority_key(
        &mut self,
        key: &AnchorAuthKey,
    ) -> Result<(), StorageError> {
        self.ensure_restore_activated()?;
        let fp = exception_key_fp(key);
        let tx = self.begin_write()?;
        let conn = tx.connection();
        let existing: Option<String> = conn
            .query_row("SELECT key_fingerprint FROM forget_exception_authority_binding WHERE singleton = 1", [], |r| r.get(0))
            .optional().map_err(|_| StorageError::TransactionUnavailable)?;
        if let Some(bound) = existing {
            return if constant_time_eq(bound.as_bytes(), fp.as_bytes()) {
                tx.commit()
            } else {
                Err(StorageError::IdempotencyConflict)
            };
        }
        conn.execute("INSERT INTO forget_exception_authority_binding (singleton, key_fingerprint, bound_at) VALUES (1, ?1, strftime('%Y-%m-%dT%H:%M:%fZ','now'))", params![fp])
            .map_err(|_| StorageError::TransactionUnavailable)?;
        tx.commit()
    }

    pub fn record_forget_domain_exception(
        &mut self,
        memory_id: &OpaqueId,
        domain_id: &str,
        fence_sequence: i64,
        proof: &ResidualExceptionProof,
        key: &AnchorAuthKey,
    ) -> Result<(), StorageError> {
        self.ensure_restore_activated()?;
        if domain_id.trim().is_empty()
            || proof.exception_ref.trim().is_empty()
            || proof.revoked_credential_id.trim().is_empty()
            || fence_sequence <= 0
            || proof.revocation_permission_epoch == 0
            || proof.revocation_permission_epoch > i64::MAX as u64
        {
            return Err(StorageError::InvalidSchema);
        }
        if proof.memory_id != memory_id.as_str()
            || proof.domain_id != domain_id
            || proof.fence_sequence != fence_sequence
        {
            return Err(StorageError::PermissionDenied);
        }
        let payload = residual_exception_payload(
            &proof.memory_id,
            &proof.domain_id,
            proof.fence_sequence,
            &proof.exception_ref,
            &proof.revoked_credential_id,
            proof.revocation_permission_epoch,
        )?;
        let expected_mac = hmac_sha256(key.as_bytes(), &payload);
        let supplied_mac = hex_decode(&proof.mac)?;
        if !constant_time_eq(&expected_mac, &supplied_mac) {
            return Err(StorageError::PermissionDenied);
        }

        let tx = self.begin_write()?;
        let conn = tx.connection();

        let bound_fp: Option<String> = conn
            .query_row("SELECT key_fingerprint FROM forget_exception_authority_binding WHERE singleton = 1", [], |r| r.get(0))
            .optional().map_err(|_| StorageError::TransactionUnavailable)?;
        if !bound_fp
            .as_deref()
            .is_some_and(|b| constant_time_eq(b.as_bytes(), exception_key_fp(key).as_bytes()))
        {
            return Err(StorageError::PermissionDenied);
        }

        let max_i_epoch: Option<i64> = conn
            .query_row(
                "SELECT max_i_permission_epoch FROM canonical_authority_watermarks WHERE singleton = 1",
                [],
                |row| row.get(0),
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)?;
        let Some(max_i_epoch) = max_i_epoch else {
            return Err(StorageError::PermissionDenied);
        };
        if max_i_epoch <= 0 || proof.revocation_permission_epoch > max_i_epoch as u64 {
            return Err(StorageError::PermissionDenied);
        }

        let domain_kind: Option<String> = conn
            .query_row(
                "SELECT domain_kind FROM forget_storage_domains WHERE domain_id = ?1",
                params![domain_id],
                |r| r.get(0),
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)?;
        match domain_kind.as_deref() {
            None => return Err(StorageError::InvalidReference),
            Some("DeliveryAdapter") => {}
            Some(_) => return Err(StorageError::PermissionDenied),
        }

        let task_matches: bool = conn
            .query_row(
                "SELECT EXISTS(
                     SELECT 1 FROM forget_cleanup_tasks
                     WHERE memory_id = ?1 AND fence_sequence = ?2
                 )",
                params![memory_id.as_str(), fence_sequence],
                |row| row.get(0),
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;
        if !task_matches {
            return Err(StorageError::InvalidReference);
        }

        let existing: Option<(i64, String, Option<String>, Option<i64>)> = conn
            .query_row(
                "SELECT fence_sequence, state, exception_ref, revocation_permission_epoch
                 FROM forget_domain_cleanup_status
                 WHERE memory_id = ?1 AND domain_id = ?2",
                params![memory_id.as_str(), domain_id],
                |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?, row.get(3)?)),
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)?;

        if let Some((existing_seq, existing_state, existing_ref, existing_epoch)) = existing {
            if existing_seq > fence_sequence {
                return Err(StorageError::StaleVersion);
            }
            if existing_seq == fence_sequence {
                if existing_state == "confirmed" {
                    return Err(StorageError::PublicationStateConflict);
                }
                if existing_state == "excepted" {
                    if existing_ref.as_deref() == Some(proof.exception_ref.as_str())
                        && existing_epoch == Some(proof.revocation_permission_epoch as i64)
                    {
                        tx.commit()?;
                        return Ok(());
                    }
                    return Err(StorageError::IdempotencyConflict);
                }
            }
        }

        conn.execute(
            "INSERT INTO forget_domain_cleanup_status (
                 memory_id, domain_id, fence_sequence, state,
                 tombstone_confirmed, canary_hits, exception_ref,
                 revocation_permission_epoch, updated_at
             )
             VALUES (?1, ?2, ?3, 'excepted', 0, NULL, ?4, ?5, strftime('%Y-%m-%dT%H:%M:%fZ','now'))
             ON CONFLICT(memory_id, domain_id) DO UPDATE SET
                 fence_sequence = excluded.fence_sequence,
                 state = 'excepted',
                 tombstone_confirmed = 0,
                 canary_hits = NULL,
                 exception_ref = excluded.exception_ref,
                 revocation_permission_epoch = excluded.revocation_permission_epoch,
                 updated_at = excluded.updated_at",
            params![
                memory_id.as_str(),
                domain_id,
                fence_sequence,
                proof.exception_ref.as_str(),
                proof.revocation_permission_epoch as i64,
            ],
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;

        tx.commit()
    }

    pub(crate) fn run_forget_participants(
        &mut self,
        memory_id: &OpaqueId,
        fence_sequence: i64,
        canary: &[u8],
        participants: &mut [&mut dyn ForgetStorageParticipant],
    ) -> Result<bool, StorageError> {
        let request = ForgetDomainPurgeRequest {
            memory_id,
            fence_sequence,
            canary,
        };
        let mut all_ok = true;

        for participant in participants.iter_mut() {
            let domain_id = participant.domain_id().to_owned();
            let reg_kind: Option<String> = self
                .connection
                .query_row(
                    "SELECT domain_kind FROM forget_storage_domains WHERE domain_id = ?1",
                    params![&domain_id],
                    |r| r.get(0),
                )
                .optional()
                .map_err(|_| StorageError::TransactionUnavailable)?;
            if reg_kind
                .as_deref()
                .is_some_and(|k| k != participant.domain_kind().as_str())
            {
                all_ok = false;
                continue;
            }
            match participant.purge_and_verify(&request) {
                Ok(receipt)
                    if receipt.domain_id == domain_id
                        && receipt.fence_sequence == fence_sequence =>
                {
                    let confirmed = receipt.tombstone_confirmed && receipt.canary_hits == 0;
                    if !confirmed {
                        all_ok = false;
                    }
                    self.record_participant_status(
                        memory_id.as_str(),
                        &domain_id,
                        fence_sequence,
                        confirmed,
                        Some(receipt.canary_hits),
                    )?;
                }
                Ok(_) | Err(_) => {
                    all_ok = false;
                    self.record_participant_status(
                        memory_id.as_str(),
                        &domain_id,
                        fence_sequence,
                        false,
                        None,
                    )?;
                }
            }
        }

        Ok(all_ok)
    }

    fn record_participant_status(
        &mut self,
        memory_id: &str,
        domain_id: &str,
        fence_sequence: i64,
        confirmed: bool,
        canary_hits: Option<usize>,
    ) -> Result<(), StorageError> {
        let tx = self.begin_write()?;
        let conn = tx.connection();

        let existing: Option<(i64, String)> = conn
            .query_row(
                "SELECT fence_sequence, state
                 FROM forget_domain_cleanup_status
                 WHERE memory_id = ?1 AND domain_id = ?2",
                params![memory_id, domain_id],
                |row| Ok((row.get(0)?, row.get(1)?)),
            )
            .optional()
            .map_err(|_| StorageError::TransactionUnavailable)?;

        if let Some((existing_seq, existing_state)) = existing {
            if existing_seq > fence_sequence {
                tx.commit()?;
                return Ok(());
            }
            if existing_seq == fence_sequence
                && (existing_state == "excepted" || (!confirmed && existing_state == "confirmed"))
            {
                tx.commit()?;
                return Ok(());
            }
        }

        let hits_i64 = match canary_hits {
            Some(h) => Some(i64::try_from(h).map_err(|_| StorageError::InvalidSchema)?),
            None => None,
        };
        let (state, tomb, hits) = if confirmed {
            ("confirmed", 1i64, Some(0i64))
        } else {
            ("pending", 0i64, hits_i64)
        };
        conn.execute(
            "INSERT INTO forget_domain_cleanup_status (
                 memory_id, domain_id, fence_sequence, state,
                 tombstone_confirmed, canary_hits, exception_ref,
                 revocation_permission_epoch, updated_at
             )
             VALUES (?1, ?2, ?3, ?4, ?5, ?6, NULL, NULL, strftime('%Y-%m-%dT%H:%M:%fZ','now'))
             ON CONFLICT(memory_id, domain_id) DO UPDATE SET
                 fence_sequence = excluded.fence_sequence,
                 state = excluded.state,
                 tombstone_confirmed = excluded.tombstone_confirmed,
                 canary_hits = excluded.canary_hits,
                 exception_ref = NULL,
                 revocation_permission_epoch = NULL,
                 updated_at = excluded.updated_at",
            params![memory_id, domain_id, fence_sequence, state, tomb, hits],
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;

        tx.commit()
    }
}
