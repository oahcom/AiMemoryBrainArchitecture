//! Five-phase RESTORE_FENCED state machine, cross-store reconciliation, and forget replay.

use std::collections::{BTreeMap, BTreeSet};
use std::path::{Path, PathBuf};
use std::time::Duration;

use memory_domain::OpaqueId;
use memory_storage::StorageError;
use rusqlite::{params, Connection, OpenFlags, OptionalExtension};

use crate::authority::SqliteDAuthority;
use crate::forget::{checkpoint_truncate, reject_sqlite_symlinks};
use crate::gid_ledger::GidReplay;
use crate::restore_gate::{AnchorAuthKey, RestoreOutcome};
use crate::SqliteMemoryStorage;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RestoreGatePhase {
    Active,
    RestoreFenced,
    ParticipantsReconciled,
    ForgetReplayed,
    AuthorityVerified,
}

impl RestoreGatePhase {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Active => "Active",
            Self::RestoreFenced => "RestoreFenced",
            Self::ParticipantsReconciled => "ParticipantsReconciled",
            Self::ForgetReplayed => "ForgetReplayed",
            Self::AuthorityVerified => "AuthorityVerified",
        }
    }

    pub fn parse(value: &str) -> Result<Self, StorageError> {
        match value {
            "Active" => Ok(Self::Active),
            "RestoreFenced" => Ok(Self::RestoreFenced),
            "ParticipantsReconciled" => Ok(Self::ParticipantsReconciled),
            "ForgetReplayed" => Ok(Self::ForgetReplayed),
            "AuthorityVerified" => Ok(Self::AuthorityVerified),
            _ => Err(StorageError::InvalidSchema),
        }
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct RestoreAuthoritySnapshot {
    pub restore_id: String,
    pub anchor_id: String,
    pub d_fence_generation: u64,
    pub i_permission_epoch: u64,
    pub d_commit_cursor: u64,
    pub fenced_memory_ids: Vec<OpaqueId>,
    pub fenced_version_targets: Vec<(OpaqueId, OpaqueId)>,
}

pub trait RestoreReconciliationParticipant {
    fn participant_id(&self) -> &str;
    fn reconcile_gid_decisions(
        &mut self,
        gid_replays: &[GidReplay],
        authority: &RestoreAuthoritySnapshot,
    ) -> Result<(), StorageError>;
    fn replay_forget_fences(
        &mut self,
        authority: &RestoreAuthoritySnapshot,
    ) -> Result<usize, StorageError>;
    fn verify_authority_alignment(
        &self,
        authority: &RestoreAuthoritySnapshot,
    ) -> Result<(), StorageError>;
}

/// Built-in reconciliation participant for a separate SQLite vector index file.
pub struct SqliteVectorIndexRestoreParticipant {
    participant_id: String,
    db_path: PathBuf,
}

impl SqliteVectorIndexRestoreParticipant {
    pub fn new(participant_id: impl Into<String>, db_path: impl Into<PathBuf>) -> Self {
        Self {
            participant_id: participant_id.into(),
            db_path: db_path.into(),
        }
    }

    pub fn db_path(&self) -> &Path {
        &self.db_path
    }
}

impl RestoreReconciliationParticipant for SqliteVectorIndexRestoreParticipant {
    fn participant_id(&self) -> &str {
        &self.participant_id
    }

    fn reconcile_gid_decisions(
        &mut self,
        _gid_replays: &[GidReplay],
        _authority: &RestoreAuthoritySnapshot,
    ) -> Result<(), StorageError> {
        reject_sqlite_symlinks(&self.db_path, true)?;
        let _conn =
            Connection::open(&self.db_path).map_err(|_| StorageError::TransactionUnavailable)?;
        Ok(())
    }

    fn replay_forget_fences(
        &mut self,
        authority: &RestoreAuthoritySnapshot,
    ) -> Result<usize, StorageError> {
        reject_sqlite_symlinks(&self.db_path, true)?;
        let conn =
            Connection::open(&self.db_path).map_err(|_| StorageError::TransactionUnavailable)?;
        conn.busy_timeout(Duration::from_secs(5))
            .map_err(|_| StorageError::TransactionUnavailable)?;
        conn.execute_batch("PRAGMA secure_delete = ON;")
            .map_err(|_| StorageError::TransactionUnavailable)?;

        let mut deleted = 0usize;
        if !table_exists(&conn, "vector_documents")? {
            return Err(StorageError::InvalidSchema);
        }
        for memory_id in &authority.fenced_memory_ids {
            let changed = conn
                .execute(
                    "DELETE FROM vector_documents WHERE memory_id = ?1",
                    params![memory_id.as_str()],
                )
                .map_err(|_| StorageError::TransactionUnavailable)?;
            deleted = deleted.saturating_add(changed);
        }
        for (memory_id, version_id) in &authority.fenced_version_targets {
            let changed = conn
                .execute(
                    "DELETE FROM vector_documents WHERE memory_id = ?1 AND version_id = ?2",
                    params![memory_id.as_str(), version_id.as_str()],
                )
                .map_err(|_| StorageError::TransactionUnavailable)?;
            deleted = deleted.saturating_add(changed);
        }

        checkpoint_truncate(&conn)?;
        conn.execute_batch("VACUUM;")
            .map_err(|_| StorageError::TransactionUnavailable)?;
        checkpoint_truncate(&conn)?;
        Ok(deleted)
    }

    fn verify_authority_alignment(
        &self,
        authority: &RestoreAuthoritySnapshot,
    ) -> Result<(), StorageError> {
        reject_sqlite_symlinks(&self.db_path, true)?;
        let conn = Connection::open_with_flags(&self.db_path, OpenFlags::SQLITE_OPEN_READ_ONLY)
            .map_err(|_| StorageError::TransactionUnavailable)?;

        if !table_exists(&conn, "vector_documents")? {
            return Err(StorageError::InvalidSchema);
        }

        for memory_id in &authority.fenced_memory_ids {
            let remaining: i64 = conn
                .query_row(
                    "SELECT COUNT(*) FROM vector_documents WHERE memory_id = ?1",
                    params![memory_id.as_str()],
                    |row| row.get(0),
                )
                .map_err(|_| StorageError::TransactionUnavailable)?;
            if remaining > 0 {
                return Err(StorageError::PublicationStateConflict);
            }
        }
        for (memory_id, version_id) in &authority.fenced_version_targets {
            let remaining: i64 = conn
                .query_row(
                    "SELECT COUNT(*) FROM vector_documents WHERE memory_id = ?1 AND version_id = ?2",
                    params![memory_id.as_str(), version_id.as_str()],
                    |row| row.get(0),
                )
                .map_err(|_| StorageError::TransactionUnavailable)?;
            if remaining > 0 {
                return Err(StorageError::PublicationStateConflict);
            }
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::super::*;

    #[cfg(unix)]
    #[test]
    fn sync_parent_directory_returns_error_when_parent_is_missing() {
        let missing_parent = std::env::temp_dir().join(format!(
            "restore-gate-missing-parent-{}-{}",
            std::process::id(),
            ANCHOR_COUNTER.fetch_add(1, Ordering::SeqCst)
        ));
        assert!(!missing_parent.exists());
        assert!(matches!(
            sync_parent_directory(&missing_parent.join("anchor.json")),
            Err(StorageError::TransactionUnavailable)
        ));
    }

    #[test]
    fn sync_parent_directory_supports_relative_path_without_parent() {
        assert!(sync_parent_directory(Path::new("anchor-relative.json")).is_ok());
    }

    #[cfg(unix)]
    #[test]
    fn anchor_exists_fails_closed_for_non_not_found_errors() {
        let base = std::env::temp_dir().join(format!(
            "restore-gate-anchor-parent-{}-{}",
            std::process::id(),
            ANCHOR_COUNTER.fetch_add(1, Ordering::SeqCst)
        ));
        assert!(matches!(
            anchor_exists(&base.with_extension("missing")),
            Ok(false)
        ));
        fs::write(&base, b"file").unwrap();
        assert!(matches!(
            anchor_exists(&base.join("anchor.json")),
            Err(StorageError::TransactionUnavailable)
        ));
        fs::remove_file(&base).unwrap();
    }
}

pub(crate) fn table_exists(conn: &Connection, table: &str) -> Result<bool, StorageError> {
    conn.query_row(
        "SELECT EXISTS(
             SELECT 1 FROM sqlite_master
             WHERE type = 'table' AND name = ?1
         )",
        params![table],
        |row| row.get(0),
    )
    .map_err(|_| StorageError::TransactionUnavailable)
}

#[derive(Clone, Debug)]
struct RestoreGateRow {
    phase: RestoreGatePhase,
    restore_id: Option<String>,
    anchor_id: Option<String>,
    target_d_fence_generation: Option<u64>,
    target_i_permission_epoch: Option<u64>,
    target_d_commit_cursor: Option<u64>,
}

pub(crate) fn write_fenced_state_in_tx(
    conn: &Connection,
    restore_id: &str,
    anchor_id: &str,
    d_fence_generation: u64,
    i_permission_epoch: u64,
    d_commit_cursor: u64,
) -> Result<(), StorageError> {
    SqliteMemoryStorage::init_restore_gate_state_schema(conn)?;
    conn.execute_batch("BEGIN IMMEDIATE;")
        .map_err(|_| StorageError::TransactionUnavailable)?;

    let res = conn
        .execute(
            "INSERT INTO restore_gate_state (
                 singleton, state, restore_id, anchor_id,
                 target_d_fence_generation, target_i_permission_epoch,
                 target_d_commit_cursor, updated_at
             )
             VALUES (1, 'RestoreFenced', ?1, ?2, ?3, ?4, ?5, strftime('%Y-%m-%dT%H:%M:%fZ','now'))
             ON CONFLICT(singleton) DO UPDATE SET
                 state = 'RestoreFenced',
                 restore_id = excluded.restore_id,
                 anchor_id = excluded.anchor_id,
                 target_d_fence_generation = excluded.target_d_fence_generation,
                 target_i_permission_epoch = excluded.target_i_permission_epoch,
                 target_d_commit_cursor = excluded.target_d_commit_cursor,
                 updated_at = excluded.updated_at",
            params![
                restore_id,
                anchor_id,
                d_fence_generation as i64,
                i_permission_epoch as i64,
                d_commit_cursor as i64,
            ],
        )
        .map_err(|_| StorageError::TransactionUnavailable);

    match res {
        Ok(_) => {
            if conn.execute_batch("COMMIT;").is_err() {
                let _ = conn.execute_batch("ROLLBACK;");
                return Err(StorageError::TransactionUnavailable);
            }
            Ok(())
        }
        Err(err) => {
            let _ = conn.execute_batch("ROLLBACK;");
            Err(err)
        }
    }
}

fn set_restore_phase(conn: &Connection, phase: RestoreGatePhase) -> Result<(), StorageError> {
    conn.execute_batch("BEGIN IMMEDIATE;")
        .map_err(|_| StorageError::TransactionUnavailable)?;

    let res = if phase == RestoreGatePhase::Active {
        conn.execute(
            "UPDATE restore_gate_state
             SET state = 'Active',
                 restore_id = NULL,
                 updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now')
             WHERE singleton = 1",
            [],
        )
    } else {
        conn.execute(
            "UPDATE restore_gate_state
             SET state = ?1,
                 updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now')
             WHERE singleton = 1",
            params![phase.as_str()],
        )
    }
    .map_err(|_| StorageError::TransactionUnavailable);

    match res {
        Ok(_) => {
            if conn.execute_batch("COMMIT;").is_err() {
                let _ = conn.execute_batch("ROLLBACK;");
                return Err(StorageError::TransactionUnavailable);
            }
            Ok(())
        }
        Err(err) => {
            let _ = conn.execute_batch("ROLLBACK;");
            Err(err)
        }
    }
}

fn read_restore_gate_row(conn: &Connection) -> Result<RestoreGateRow, StorageError> {
    if !table_exists(conn, "restore_gate_state")? {
        return Ok(RestoreGateRow {
            phase: RestoreGatePhase::Active,
            restore_id: None,
            anchor_id: None,
            target_d_fence_generation: None,
            target_i_permission_epoch: None,
            target_d_commit_cursor: None,
        });
    }

    let row = conn
        .query_row(
            "SELECT state, restore_id, anchor_id,
                    target_d_fence_generation, target_i_permission_epoch,
                    target_d_commit_cursor
             FROM restore_gate_state WHERE singleton = 1",
            [],
            |row| {
                Ok((
                    row.get::<_, String>(0)?,
                    row.get::<_, Option<String>>(1)?,
                    row.get::<_, Option<String>>(2)?,
                    row.get::<_, Option<i64>>(3)?,
                    row.get::<_, Option<i64>>(4)?,
                    row.get::<_, Option<i64>>(5)?,
                ))
            },
        )
        .optional()
        .map_err(|_| StorageError::TransactionUnavailable)?;

    let Some((state, restore_id, anchor_id, d_fence, i_epoch, d_cursor)) = row else {
        return Ok(RestoreGateRow {
            phase: RestoreGatePhase::Active,
            restore_id: None,
            anchor_id: None,
            target_d_fence_generation: None,
            target_i_permission_epoch: None,
            target_d_commit_cursor: None,
        });
    };

    Ok(RestoreGateRow {
        phase: RestoreGatePhase::parse(&state)?,
        restore_id,
        anchor_id,
        target_d_fence_generation: d_fence
            .map(u64::try_from)
            .transpose()
            .map_err(|_| StorageError::InvalidSchema)?,
        target_i_permission_epoch: i_epoch
            .map(u64::try_from)
            .transpose()
            .map_err(|_| StorageError::InvalidSchema)?,
        target_d_commit_cursor: d_cursor
            .map(u64::try_from)
            .transpose()
            .map_err(|_| StorageError::InvalidSchema)?,
    })
}

fn collect_fenced_targets(
    conn: &Connection,
) -> Result<(BTreeMap<String, i64>, BTreeSet<(String, String)>), StorageError> {
    let mut memory_fences: BTreeMap<String, i64> = BTreeMap::new();
    let mut version_ids: BTreeSet<String> = BTreeSet::new();

    if table_exists(conn, "authoritative_canonical_fences")? {
        let mut stmt = conn
            .prepare(
                "SELECT target_kind, target_id, d_fence_generation
                 FROM authoritative_canonical_fences",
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
        for row in rows {
            let (kind, target_id, gen) = row.map_err(|_| StorageError::TransactionUnavailable)?;
            match kind.as_str() {
                "Memory" => {
                    memory_fences
                        .entry(target_id)
                        .and_modify(|existing| *existing = (*existing).max(gen.max(1)))
                        .or_insert(gen.max(1));
                }
                "Version" => {
                    version_ids.insert(target_id);
                }
                _ => {}
            }
        }
    }

    if table_exists(conn, "canonical_forget_fences")? {
        let mut stmt = conn
            .prepare(
                "SELECT target_kind, target_id, fence_sequence
                 FROM canonical_forget_fences",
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
        for row in rows {
            let (kind, target_id, seq) = row.map_err(|_| StorageError::TransactionUnavailable)?;
            match kind.as_str() {
                "Memory" => {
                    memory_fences
                        .entry(target_id)
                        .and_modify(|existing| *existing = (*existing).max(seq.max(1)))
                        .or_insert(seq.max(1));
                }
                "Version" => {
                    version_ids.insert(target_id);
                }
                _ => {}
            }
        }
    }

    let mut version_targets: BTreeSet<(String, String)> = BTreeSet::new();
    if !version_ids.is_empty() && table_exists(conn, "versions")? {
        for version_id in version_ids {
            if let Some(memory_id) = conn
                .query_row(
                    "SELECT memory_id FROM versions WHERE version_id = ?1",
                    params![version_id],
                    |row| row.get::<_, String>(0),
                )
                .optional()
                .map_err(|_| StorageError::TransactionUnavailable)?
            {
                version_targets.insert((memory_id, version_id));
            }
        }
    }

    Ok((memory_fences, version_targets))
}

impl SqliteMemoryStorage {
    pub fn init_restore_gate_state_schema(conn: &Connection) -> Result<(), StorageError> {
        conn.execute_batch(
            "CREATE TABLE IF NOT EXISTS restore_gate_state (
                 singleton INTEGER PRIMARY KEY CHECK(singleton = 1),
                 state TEXT NOT NULL CHECK(state IN (
                     'Active',
                     'RestoreFenced',
                     'ParticipantsReconciled',
                     'ForgetReplayed',
                     'AuthorityVerified'
                 )),
                 restore_id TEXT,
                 anchor_id TEXT,
                 target_d_fence_generation INTEGER,
                 target_i_permission_epoch INTEGER,
                 target_d_commit_cursor INTEGER,
                 updated_at TEXT NOT NULL
             );
             INSERT OR IGNORE INTO restore_gate_state (singleton, state, updated_at)
             VALUES (1, 'Active', strftime('%Y-%m-%dT%H:%M:%fZ','now'));",
        )
        .map_err(|_| StorageError::TransactionUnavailable)
    }

    pub fn restore_gate_phase(&self) -> Result<RestoreGatePhase, StorageError> {
        Ok(read_restore_gate_row(&self.connection)?.phase)
    }

    pub fn ensure_restore_activated(&self) -> Result<(), StorageError> {
        if self.restore_gate_phase()? != RestoreGatePhase::Active {
            return Err(StorageError::PublicationStateConflict);
        }
        Ok(())
    }

    pub fn resume_fenced_restore(
        &mut self,
        anchor_path: impl AsRef<Path>,
        key: &AnchorAuthKey,
        participants: &mut [&mut dyn RestoreReconciliationParticipant],
    ) -> Result<RestoreOutcome, StorageError> {
        self.drive_restore_phases(anchor_path.as_ref(), key, participants)
    }

    pub(crate) fn drive_restore_phases(
        &mut self,
        anchor_path: &Path,
        key: &AnchorAuthKey,
        participants: &mut [&mut dyn RestoreReconciliationParticipant],
    ) -> Result<RestoreOutcome, StorageError> {
        let row = read_restore_gate_row(&self.connection)?;
        let mut phase = row.phase;
        if phase == RestoreGatePhase::Active {
            return Ok(RestoreOutcome::Activated);
        }
        self.verify_required_participants_present(participants)?;

        let binding = self.restore_anchor_binding()?;
        let (memory_fences, version_targets) = collect_fenced_targets(&self.connection)?;
        let fenced_memory_ids = memory_fences
            .keys()
            .map(|id| OpaqueId::new(id).map_err(|_| StorageError::InvalidSchema))
            .collect::<Result<Vec<_>, _>>()?;
        let fenced_version_targets = version_targets
            .iter()
            .map(|(mem_id, ver_id)| {
                Ok((
                    OpaqueId::new(mem_id).map_err(|_| StorageError::InvalidSchema)?,
                    OpaqueId::new(ver_id).map_err(|_| StorageError::InvalidSchema)?,
                ))
            })
            .collect::<Result<Vec<_>, StorageError>>()?;

        let snapshot = RestoreAuthoritySnapshot {
            restore_id: row
                .restore_id
                .unwrap_or_else(|| "restore-resumed".to_owned()),
            anchor_id: row
                .anchor_id
                .or_else(|| binding.as_ref().map(|b| b.anchor_id.clone()))
                .unwrap_or_default(),
            d_fence_generation: row
                .target_d_fence_generation
                .or_else(|| binding.as_ref().map(|b| b.d_fence_generation))
                .unwrap_or(0),
            i_permission_epoch: row
                .target_i_permission_epoch
                .or_else(|| binding.as_ref().map(|b| b.i_permission_epoch))
                .unwrap_or(0),
            d_commit_cursor: row
                .target_d_commit_cursor
                .or_else(|| binding.as_ref().map(|b| b.d_commit_cursor))
                .unwrap_or(0),
            fenced_memory_ids,
            fenced_version_targets,
        };

        // Phase 2: RestoreFenced -> ParticipantsReconciled
        if phase == RestoreGatePhase::RestoreFenced {
            let gid_replays = self.collect_decided_gid_replays_or_fail_closed()?;
            for participant in participants.iter_mut() {
                participant.reconcile_gid_decisions(&gid_replays, &snapshot)?;
            }
            set_restore_phase(&self.connection, RestoreGatePhase::ParticipantsReconciled)?;
            phase = RestoreGatePhase::ParticipantsReconciled;
        }

        // Phase 3: ParticipantsReconciled -> ForgetReplayed
        if phase == RestoreGatePhase::ParticipantsReconciled {
            self.replay_fences_locally(&memory_fences, &snapshot.fenced_version_targets)?;
            for participant in participants.iter_mut() {
                participant.replay_forget_fences(&snapshot)?;
            }
            set_restore_phase(&self.connection, RestoreGatePhase::ForgetReplayed)?;
            phase = RestoreGatePhase::ForgetReplayed;
        }

        // Phase 4: ForgetReplayed -> AuthorityVerified
        if phase == RestoreGatePhase::ForgetReplayed {
            self.verify_local_authority_and_erasure(anchor_path, key, &snapshot)?;
            for participant in participants.iter() {
                participant.verify_authority_alignment(&snapshot)?;
            }
            set_restore_phase(&self.connection, RestoreGatePhase::AuthorityVerified)?;
            phase = RestoreGatePhase::AuthorityVerified;
        }

        // Phase 5: AuthorityVerified -> Active
        if phase == RestoreGatePhase::AuthorityVerified {
            set_restore_phase(&self.connection, RestoreGatePhase::Active)?;
        }

        Ok(RestoreOutcome::Activated)
    }

    fn collect_decided_gid_replays_or_fail_closed(&self) -> Result<Vec<GidReplay>, StorageError> {
        let has_participants = table_exists(&self.connection, "gid_participants")?;
        let has_decisions = table_exists(&self.connection, "gid_terminal_decisions")?;

        if has_participants {
            let undecided: bool = if has_decisions {
                self.connection
                    .query_row(
                        "SELECT EXISTS(
                             SELECT 1
                             FROM gid_participants p
                             LEFT JOIN gid_terminal_decisions d ON d.gid = p.gid
                             WHERE d.gid IS NULL
                         )",
                        [],
                        |row| row.get(0),
                    )
                    .map_err(|_| StorageError::TransactionUnavailable)?
            } else {
                self.connection
                    .query_row("SELECT EXISTS(SELECT 1 FROM gid_participants)", [], |row| {
                        row.get(0)
                    })
                    .map_err(|_| StorageError::TransactionUnavailable)?
            };

            if undecided {
                return Err(StorageError::PublicationStateConflict);
            }
        }

        let mut gids = BTreeSet::new();
        if has_decisions {
            let mut stmt = self
                .connection
                .prepare("SELECT gid FROM gid_terminal_decisions ORDER BY gid ASC")
                .map_err(|_| StorageError::TransactionUnavailable)?;
            let rows = stmt
                .query_map([], |row| row.get::<_, String>(0))
                .map_err(|_| StorageError::TransactionUnavailable)?;
            for row in rows {
                gids.insert(row.map_err(|_| StorageError::TransactionUnavailable)?);
            }
        }

        let mut replays = Vec::with_capacity(gids.len());
        for gid in gids {
            replays.push(self.replay_gid(&gid)?);
        }
        Ok(replays)
    }

    fn verify_required_participants_present(
        &self,
        participants: &[&mut dyn RestoreReconciliationParticipant],
    ) -> Result<(), StorageError> {
        if !table_exists(&self.connection, "forget_storage_domains")? {
            return Ok(());
        }

        let provided: BTreeSet<&str> = participants.iter().map(|p| p.participant_id()).collect();
        let mut stmt = self
            .connection
            .prepare(
                "SELECT domain_id FROM forget_storage_domains
                 WHERE required = 1
                 ORDER BY domain_id ASC",
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;
        let rows = stmt
            .query_map([], |row| row.get::<_, String>(0))
            .map_err(|_| StorageError::TransactionUnavailable)?;

        for row in rows {
            let required_id = row.map_err(|_| StorageError::TransactionUnavailable)?;
            if !provided.contains(required_id.as_str()) {
                return Err(StorageError::TransactionUnavailable);
            }
        }
        Ok(())
    }

    fn replay_fences_locally(
        &mut self,
        memory_fences: &BTreeMap<String, i64>,
        version_targets: &[(OpaqueId, OpaqueId)],
    ) -> Result<(), StorageError> {
        let has_memories = table_exists(&self.connection, "memories")?;
        let has_fts = table_exists(&self.connection, "fts5_documents")?;
        let has_cleanup = table_exists(&self.connection, "forget_cleanup_tasks")?;
        let has_versions = table_exists(&self.connection, "versions")?;
        let has_vector = table_exists(&self.connection, "vector_documents")?;

        let mut tx = self.begin_write()?;

        for (memory_id_str, fence_seq) in memory_fences {
            let memory_id =
                OpaqueId::new(memory_id_str).map_err(|_| StorageError::InvalidSchema)?;
            if has_memories {
                let exists: bool = tx
                    .connection()
                    .query_row(
                        "SELECT EXISTS(SELECT 1 FROM memories WHERE memory_id = ?1)",
                        params![memory_id.as_str()],
                        |row| row.get(0),
                    )
                    .map_err(|_| StorageError::TransactionUnavailable)?;
                if exists {
                    Self::fence_memory_lifecycle_in_tx(tx.connection(), &memory_id)?;
                }
            }
            if has_fts {
                crate::fts5::erase_and_reindex_in_tx(
                    &mut tx,
                    &SqliteDAuthority,
                    std::slice::from_ref(&memory_id),
                )?;
                // Also scrub any residual rows for legacy canonical_forget_fences targets.
                crate::fts5::erase_documents_in_tx(tx.connection(), &memory_id, None)?;
            }
            if has_versions {
                Self::tombstone_payload_in_tx(tx.connection(), &memory_id, None)?;
            }
            if has_vector {
                tx.connection()
                    .execute(
                        "DELETE FROM vector_documents WHERE memory_id = ?1",
                        params![memory_id.as_str()],
                    )
                    .map_err(|_| StorageError::TransactionUnavailable)?;
            }
            if has_cleanup {
                Self::enqueue_cleanup_task_in_tx(tx.connection(), memory_id.as_str(), *fence_seq)?;
            }
        }

        for (memory_id, version_id) in version_targets {
            if has_versions {
                Self::tombstone_payload_in_tx(tx.connection(), memory_id, Some(version_id))?;
            }
            if has_fts {
                crate::fts5::erase_documents_in_tx(tx.connection(), memory_id, Some(version_id))?;
            }
            if has_vector {
                tx.connection()
                    .execute(
                        "DELETE FROM vector_documents WHERE memory_id = ?1 AND version_id = ?2",
                        params![memory_id.as_str(), version_id.as_str()],
                    )
                    .map_err(|_| StorageError::TransactionUnavailable)?;
            }
        }

        tx.commit()
    }

    fn verify_local_authority_and_erasure(
        &self,
        anchor_path: &Path,
        key: &AnchorAuthKey,
        snapshot: &RestoreAuthoritySnapshot,
    ) -> Result<(), StorageError> {
        let anchor = Self::read_authenticated_anti_rollback_anchor(anchor_path, key)?;
        let binding = self
            .restore_anchor_binding()?
            .ok_or(StorageError::InvalidSchema)?;

        if binding.anchor_id != anchor.anchor_id {
            return Err(StorageError::InvalidSchema);
        }
        if binding.d_fence_generation < anchor.d_fence_generation
            || binding.i_permission_epoch < anchor.i_permission_epoch
            || binding.d_commit_cursor < anchor.d_commit_cursor
        {
            return Err(StorageError::StaleVersion);
        }

        let watermarks = self.canonical_authority_watermarks()?;
        if watermarks.max_d_fence_generation < anchor.d_fence_generation
            || watermarks.max_i_permission_epoch < anchor.i_permission_epoch
        {
            return Err(StorageError::StaleVersion);
        }

        let commit_cursor = self.canonical_commit_cursor()?;
        if commit_cursor < anchor.d_commit_cursor {
            return Err(StorageError::StaleVersion);
        }

        if table_exists(&self.connection, "fts5_documents")? {
            for memory_id in &snapshot.fenced_memory_ids {
                let remaining: i64 = self
                    .connection
                    .query_row(
                        "SELECT COUNT(*) FROM fts5_documents WHERE memory_id = ?1",
                        params![memory_id.as_str()],
                        |row| row.get(0),
                    )
                    .map_err(|_| StorageError::TransactionUnavailable)?;
                if remaining > 0 {
                    return Err(StorageError::PublicationStateConflict);
                }
            }
            for (memory_id, version_id) in &snapshot.fenced_version_targets {
                let remaining: i64 = self
                    .connection
                    .query_row(
                        "SELECT COUNT(*) FROM fts5_documents WHERE memory_id = ?1 AND version_id = ?2",
                        params![memory_id.as_str(), version_id.as_str()],
                        |row| row.get(0),
                    )
                    .map_err(|_| StorageError::TransactionUnavailable)?;
                if remaining > 0 {
                    return Err(StorageError::PublicationStateConflict);
                }
            }
        }

        if table_exists(&self.connection, "vector_documents")? {
            for memory_id in &snapshot.fenced_memory_ids {
                let remaining: i64 = self
                    .connection
                    .query_row(
                        "SELECT COUNT(*) FROM vector_documents WHERE memory_id = ?1",
                        params![memory_id.as_str()],
                        |row| row.get(0),
                    )
                    .map_err(|_| StorageError::TransactionUnavailable)?;
                if remaining > 0 {
                    return Err(StorageError::PublicationStateConflict);
                }
            }
            for (memory_id, version_id) in &snapshot.fenced_version_targets {
                let remaining: i64 = self
                    .connection
                    .query_row(
                        "SELECT COUNT(*) FROM vector_documents WHERE memory_id = ?1 AND version_id = ?2",
                        params![memory_id.as_str(), version_id.as_str()],
                        |row| row.get(0),
                    )
                    .map_err(|_| StorageError::TransactionUnavailable)?;
                if remaining > 0 {
                    return Err(StorageError::PublicationStateConflict);
                }
            }
        }

        Ok(())
    }
}
