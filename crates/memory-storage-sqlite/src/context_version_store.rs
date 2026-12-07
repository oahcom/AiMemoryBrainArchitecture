// crates/memory-storage-sqlite/src/context_version_store.rs

use memory_domain::{
    ActorRef, ClaimRevisionRef, ConflictSetId, DomainError, FactRevisionRef, OpaqueId, ScopeRef,
    TimeValue,
};
use memory_storage::{
    AppliedConflict, AppliedDecisionCommit, AppliedLedgerStore, AppliedPersistOutcome,
    AppliedReceipt, AppliedUnresolvedCommit, AppliedUseStatus, StorageError,
};
use rusqlite::{params, Connection, OptionalExtension};
use serde::{Deserialize, Serialize};
use std::{fmt, path::Path, time::Duration};

use crate::uow::SqliteUnitOfWork;

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum ContextVersionStoreError {
    Sqlite(String),
    Domain(DomainError),
    NotFound,
    AlreadyExists,
    InvalidParentChain,
    SequenceConflict,
    EmptyPinnedTruth,
    ForgottenReference,
    CorruptedVersion(String),
}

impl fmt::Display for ContextVersionStoreError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Sqlite(message) => write!(f, "SQLite error: {message}"),
            Self::Domain(error) => write!(f, "domain validation error: {error:?}"),
            Self::NotFound => write!(f, "context version not found"),
            Self::AlreadyExists => write!(f, "context version already exists"),
            Self::InvalidParentChain => write!(f, "invalid context version parent chain"),
            Self::SequenceConflict => write!(f, "context version sequence conflict"),
            Self::EmptyPinnedTruth => write!(f, "context version has no pinned truth"),
            Self::ForgottenReference => write!(f, "context version references forgotten truth"),
            Self::CorruptedVersion(message) => write!(f, "corrupted context version: {message}"),
        }
    }
}

impl std::error::Error for ContextVersionStoreError {}

impl From<DomainError> for ContextVersionStoreError {
    fn from(value: DomainError) -> Self {
        Self::Domain(value)
    }
}

impl From<rusqlite::Error> for ContextVersionStoreError {
    fn from(value: rusqlite::Error) -> Self {
        Self::Sqlite(value.to_string())
    }
}

impl From<StorageError> for ContextVersionStoreError {
    fn from(value: StorageError) -> Self {
        Self::Sqlite(format!("{value:?}"))
    }
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct PinnedTruthRef {
    pub fact_revision_ref: Option<FactRevisionRef>,
    pub claim_revision_ref: Option<ClaimRevisionRef>,
    pub conflict_set_id: Option<ConflictSetId>,
    pub conflict_set_version: Option<i64>,
    pub scope: ScopeRef,
}

impl PinnedTruthRef {
    pub fn validate(&self) -> Result<(), ContextVersionStoreError> {
        if self.fact_revision_ref.is_none()
            && self.claim_revision_ref.is_none()
            && self.conflict_set_id.is_none()
        {
            return Err(ContextVersionStoreError::EmptyPinnedTruth);
        }

        self.scope.validate()?;
        if self.scope.scope_id.as_str().trim().is_empty() {
            return Err(DomainError::EmptyId.into());
        }

        if let Some(reference) = &self.fact_revision_ref {
            reference.validate()?;
        }
        if let Some(reference) = &self.claim_revision_ref {
            reference.validate()?;
        }
        if let Some(reference) = &self.conflict_set_id {
            reference.validate()?;
        }

        match (&self.conflict_set_id, self.conflict_set_version) {
            (Some(_), Some(version)) if version >= 1 => {}
            (Some(_), _) => {
                return Err(DomainError::InvalidVersionNumber.into());
            }
            (None, Some(_)) => {
                return Err(DomainError::EmptyId.into());
            }
            (None, None) => {}
        }

        Ok(())
    }
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct ImmutableContextVersion {
    pub context_version_id: OpaqueId,
    pub context_id: OpaqueId,
    pub canonical_commit_id: OpaqueId,
    pub sequence: u64,
    pub parent_version_id: Option<OpaqueId>,
    pub canonical_commit_cursor: u64,
    pub forget_fence_cursor: u64,
    pub permission_epoch: u64,
    pub scope_refs: Vec<ScopeRef>,
    pub actor_ref: ActorRef,
    pub committed_at: TimeValue,
    pub pinned_truths: Vec<PinnedTruthRef>,
}

impl ImmutableContextVersion {
    pub fn validate(&self) -> Result<(), ContextVersionStoreError> {
        if self.sequence == 0 {
            return Err(DomainError::InvalidVersionNumber.into());
        }
        validate_opaque_id(&self.context_version_id)?;
        validate_opaque_id(&self.context_id)?;
        validate_opaque_id(&self.canonical_commit_id)?;
        self.actor_ref.validate()?;
        validate_time_value(&self.committed_at)?;

        if self.scope_refs.is_empty() {
            return Err(DomainError::EmptyRequiredField("scope_refs").into());
        }
        for scope in &self.scope_refs {
            scope.validate()?;
            validate_opaque_id(&scope.scope_id)?;
        }

        if self.pinned_truths.is_empty() {
            return Err(ContextVersionStoreError::EmptyPinnedTruth);
        }
        for pinned in &self.pinned_truths {
            pinned.validate()?;
        }

        match (self.sequence, &self.parent_version_id) {
            (1, None) => {}
            (1, Some(_)) => return Err(ContextVersionStoreError::InvalidParentChain),
            (_, None) => return Err(ContextVersionStoreError::InvalidParentChain),
            (_, Some(parent)) => validate_opaque_id(parent)?,
        }

        Ok(())
    }
}

fn validate_opaque_id(id: &OpaqueId) -> Result<(), ContextVersionStoreError> {
    if id.as_str().trim().is_empty() {
        Err(DomainError::EmptyId.into())
    } else {
        Ok(())
    }
}

fn validate_time_value(value: &TimeValue) -> Result<(), ContextVersionStoreError> {
    let validate_text = |value: &str, field| {
        if value.trim().is_empty() {
            Err(ContextVersionStoreError::Domain(
                DomainError::EmptyRequiredField(field),
            ))
        } else {
            Ok(())
        }
    };

    match value {
        TimeValue::Instant(value) => validate_text(value, "temporal_instant"),
        TimeValue::Interval { start, end } => {
            validate_text(start, "temporal_interval_start")?;
            validate_text(end, "temporal_interval_end")
        }
        TimeValue::Unknown => Ok(()),
    }
}

pub struct SqliteContextVersionStore {
    connection: Connection,
}

impl SqliteContextVersionStore {
    pub fn open(path: impl AsRef<Path>) -> Result<Self, ContextVersionStoreError> {
        let connection = Connection::open(path)?;
        connection.busy_timeout(Duration::from_millis(5_000))?;
        connection.execute_batch(
            "PRAGMA journal_mode = WAL;
             PRAGMA synchronous = FULL;
             PRAGMA foreign_keys = ON;
             PRAGMA busy_timeout = 5000;",
        )?;
        let store = Self { connection };
        store.initialize()?;
        Ok(store)
    }

    pub fn in_memory() -> Result<Self, ContextVersionStoreError> {
        let connection = Connection::open_in_memory()?;
        connection.busy_timeout(Duration::from_millis(5_000))?;
        connection.execute_batch(
            "PRAGMA journal_mode = MEMORY;
             PRAGMA foreign_keys = ON;
             PRAGMA busy_timeout = 5000;",
        )?;
        let store = Self { connection };
        store.initialize()?;
        Ok(store)
    }

    fn initialize(&self) -> Result<(), ContextVersionStoreError> {
        self.connection.execute_batch(
            "PRAGMA foreign_keys = ON;
             CREATE TABLE IF NOT EXISTS context_versions (
               context_version_id TEXT PRIMARY KEY,
               context_id TEXT NOT NULL,
               sequence INTEGER NOT NULL CHECK (sequence >= 1),
               parent_version_id TEXT,
               version_json TEXT NOT NULL,
               UNIQUE(context_id, sequence)
             );
             CREATE INDEX IF NOT EXISTS context_versions_latest_idx
               ON context_versions(context_id, sequence DESC);
             CREATE TABLE IF NOT EXISTS context_forget_fences (
               ref_kind TEXT NOT NULL
                 CHECK (ref_kind IN ('FactRevision', 'ClaimRevision', 'ConflictSet')),
               ref_id TEXT NOT NULL,
               fence_cursor INTEGER NOT NULL CHECK (fence_cursor >= 0),
               PRIMARY KEY (ref_kind, ref_id)
             );
             CREATE TABLE IF NOT EXISTS context_g_applied (
               record_id INTEGER PRIMARY KEY AUTOINCREMENT,
               identity_key TEXT NOT NULL UNIQUE,
               context_id TEXT NOT NULL,
               context_version_id TEXT NOT NULL,
               evidence_digest TEXT NOT NULL,
               evidence_json TEXT NOT NULL,
               forget_fence_namespace_ref TEXT NOT NULL,
               forget_fence_generation_high_water INTEGER NOT NULL CHECK (forget_fence_generation_high_water >= 0),
               use_status TEXT NOT NULL DEFAULT 'Current'
                 CHECK (use_status IN ('Current', 'InvalidatedForCurrentUse')),
               invalidated_by_fence_cursor INTEGER,
               created_at TEXT NOT NULL
             );
             CREATE INDEX IF NOT EXISTS context_g_applied_version_idx
               ON context_g_applied(context_version_id, use_status);
             CREATE TABLE IF NOT EXISTS context_g_applied_conflicts (
               identity_key TEXT NOT NULL,
               conflicting_evidence_digest TEXT NOT NULL,
               evidence_json TEXT NOT NULL,
               created_at TEXT NOT NULL,
               PRIMARY KEY (identity_key, conflicting_evidence_digest)
             );
             CREATE TABLE IF NOT EXISTS context_g_applied_unresolved (
               identity_key TEXT PRIMARY KEY,
               outcome_kind TEXT NOT NULL
                 CHECK (outcome_kind IN ('HANDOFF_ACCEPTED', 'HANDOFF_REJECTED', 'NOT_INVOKED', 'UNKNOWN', 'IN_DOUBT')),
               block_reason TEXT NOT NULL,
               evidence_digest TEXT NOT NULL,
               record_json TEXT NOT NULL,
               created_at TEXT NOT NULL
             );",
        )?;
        Ok(())
    }

    pub fn commit_version(
        &mut self,
        version: &ImmutableContextVersion,
    ) -> Result<(), ContextVersionStoreError> {
        version.validate()?;
        let sequence = to_sqlite_integer(version.sequence)?;
        let canonical_cursor = to_sqlite_integer(version.canonical_commit_cursor)?;
        let forget_cursor = to_sqlite_integer(version.forget_fence_cursor)?;

        let tx = SqliteUnitOfWork::begin(&mut self.connection)?;

        let exists: bool = tx.connection().query_row(
            "SELECT EXISTS(SELECT 1 FROM context_versions WHERE context_version_id = ?1)",
            params![version.context_version_id.as_str()],
            |row| row.get(0),
        )?;
        if exists {
            return Err(ContextVersionStoreError::AlreadyExists);
        }

        ensure_pinned_truth_not_forgotten(tx.connection(), &version.pinned_truths)?;

        match version.sequence {
            1 => {
                let prior_exists: bool = tx.connection().query_row(
                    "SELECT EXISTS(SELECT 1 FROM context_versions WHERE context_id = ?1)",
                    params![version.context_id.as_str()],
                    |row| row.get(0),
                )?;
                if prior_exists {
                    return Err(ContextVersionStoreError::SequenceConflict);
                }
            }
            _ => {
                let parent_id = version
                    .parent_version_id
                    .as_ref()
                    .ok_or(ContextVersionStoreError::InvalidParentChain)?;
                let parent = tx
                .connection()
                .query_row(
                    "SELECT context_version_id, context_id, sequence, parent_version_id, version_json
                     FROM context_versions
                     WHERE context_version_id = ?1",
                    params![parent_id.as_str()],
                    |row| {
                        Ok((
                            row.get(0)?,
                            row.get(1)?,
                            row.get(2)?,
                            row.get(3)?,
                            row.get(4)?,
                        ))
                    },
                )
                .optional()?
                .map(decode_version_row_tuple)
                .transpose()?;

                let Some(parent) = parent else {
                    return Err(ContextVersionStoreError::InvalidParentChain);
                };

                if parent.context_version_id != *parent_id
                    || parent.context_id != version.context_id
                {
                    return Err(ContextVersionStoreError::InvalidParentChain);
                }
                if parent.sequence != version.sequence - 1 {
                    return Err(ContextVersionStoreError::SequenceConflict);
                }
                if version.permission_epoch < parent.permission_epoch {
                    return Err(ContextVersionStoreError::SequenceConflict);
                }
                if canonical_cursor < to_sqlite_integer(parent.canonical_commit_cursor)?
                    || forget_cursor < to_sqlite_integer(parent.forget_fence_cursor)?
                {
                    return Err(ContextVersionStoreError::SequenceConflict);
                }
                if version.permission_epoch < parent.permission_epoch {
                    return Err(ContextVersionStoreError::SequenceConflict);
                }
                if canonical_cursor < to_sqlite_integer(parent.canonical_commit_cursor)?
                    || forget_cursor < to_sqlite_integer(parent.forget_fence_cursor)?
                {
                    return Err(ContextVersionStoreError::SequenceConflict);
                }
            }
        }

        let version_json = serde_json::to_string(version)
            .map_err(|error| ContextVersionStoreError::Sqlite(error.to_string()))?;
        tx.connection().execute(
            "INSERT INTO context_versions
           (context_version_id, context_id, sequence, parent_version_id, version_json)
         VALUES (?1, ?2, ?3, ?4, ?5)",
            params![
                version.context_version_id.as_str(),
                version.context_id.as_str(),
                sequence,
                version.parent_version_id.as_ref().map(OpaqueId::as_str),
                version_json
            ],
        )?;

        tx.commit()?;
        Ok(())
    }

    pub fn record_forget_fence(
        &mut self,
        ref_kind: &str,
        ref_id: &str,
        fence_cursor: u64,
    ) -> Result<(), ContextVersionStoreError> {
        if !matches!(ref_kind, "FactRevision" | "ClaimRevision" | "ConflictSet") {
            return Err(ContextVersionStoreError::Sqlite(
                "invalid forget-fence reference kind".into(),
            ));
        }
        if ref_id.trim().is_empty() {
            return Err(DomainError::EmptyId.into());
        }
        let cursor = to_sqlite_integer(fence_cursor)?;
        let tx = SqliteUnitOfWork::begin(&mut self.connection)?;
        tx.connection().execute(
            "INSERT INTO context_forget_fences(ref_kind, ref_id, fence_cursor)
             VALUES (?1, ?2, ?3)
             ON CONFLICT(ref_kind, ref_id) DO UPDATE SET
               fence_cursor = MAX(context_forget_fences.fence_cursor, excluded.fence_cursor)",
            params![ref_kind, ref_id, cursor],
        )?;

        // Atomically invalidate current-use projection for historical Applied
        // records whose ContextVersion pins the newly forgotten reference,
        // preserving the immutable historical Applied row itself.
        let mut affected_version_ids = Vec::new();
        {
            let mut stmt = tx
                .connection()
                .prepare("SELECT context_version_id, version_json FROM context_versions")?;
            let rows = stmt.query_map([], |row| {
                Ok((row.get::<_, String>(0)?, row.get::<_, String>(1)?))
            })?;
            for row in rows {
                let (version_id, version_json) = row?;
                let version = decode_version(&version_json)?;
                if version_pins_reference(&version, ref_kind, ref_id) {
                    affected_version_ids.push(version_id);
                }
            }
        }
        for version_id in affected_version_ids {
            tx.connection().execute(
                "UPDATE context_g_applied
                 SET use_status = 'InvalidatedForCurrentUse',
                     invalidated_by_fence_cursor = CASE
                         WHEN invalidated_by_fence_cursor IS NULL THEN ?1
                         WHEN invalidated_by_fence_cursor < ?1 THEN ?1
                         ELSE invalidated_by_fence_cursor
                     END
                 WHERE context_version_id = ?2
                   AND use_status = 'Current'",
                params![cursor, version_id],
            )?;
        }

        tx.commit()?;
        Ok(())
    }

    pub fn load_version(
        &self,
        id: &OpaqueId,
    ) -> Result<ImmutableContextVersion, ContextVersionStoreError> {
        let tx = self.connection.unchecked_transaction()?;

        let version = tx
            .query_row(
                "SELECT context_version_id, context_id, sequence, parent_version_id, version_json
                 FROM context_versions
                 WHERE context_version_id = ?1",
                params![id.as_str()],
                |row| {
                    Ok((
                        row.get(0)?,
                        row.get(1)?,
                        row.get(2)?,
                        row.get(3)?,
                        row.get(4)?,
                    ))
                },
            )
            .optional()?
            .map(decode_version_row_tuple)
            .transpose()?
            .ok_or(ContextVersionStoreError::NotFound)?;

        if version.context_version_id != *id {
            return Err(ContextVersionStoreError::CorruptedVersion(
                "stored context_version_id does not match lookup key".into(),
            ));
        }

        ensure_pinned_truth_not_forgotten(&tx, &version.pinned_truths)?;

        tx.commit()?;
        Ok(version)
    }

    pub fn load_latest_head(
        &self,
        context_id: &OpaqueId,
    ) -> Result<Option<ImmutableContextVersion>, ContextVersionStoreError> {
        let tx = self.connection.unchecked_transaction()?;

        let version = tx
            .query_row(
                "SELECT context_version_id, context_id, sequence, parent_version_id, version_json
                 FROM context_versions
                 WHERE context_id = ?1
                 ORDER BY sequence DESC
                 LIMIT 1",
                params![context_id.as_str()],
                |row| {
                    Ok((
                        row.get(0)?,
                        row.get(1)?,
                        row.get(2)?,
                        row.get(3)?,
                        row.get(4)?,
                    ))
                },
            )
            .optional()?
            .map(decode_version_row_tuple)
            .transpose()?;

        let Some(version) = version else {
            tx.commit()?;
            return Ok(None);
        };

        if version.context_id != *context_id {
            return Err(ContextVersionStoreError::CorruptedVersion(
                "stored context_id does not match lookup key".into(),
            ));
        }

        ensure_pinned_truth_not_forgotten(&tx, &version.pinned_truths)?;

        tx.commit()?;
        Ok(Some(version))
    }
}

impl AppliedLedgerStore for SqliteContextVersionStore {
    type Error = ContextVersionStoreError;

    fn commit_applied_decision(
        &mut self,
        commit: &AppliedDecisionCommit,
        expected_fence_namespace: &str,
        recorded_at: &str,
    ) -> Result<AppliedPersistOutcome, Self::Error> {
        let identity_key = normalize_hex64(&commit.identity_key)?;
        let evidence_digest = normalize_hex64(&commit.evidence_digest)?;
        if commit.context_id.trim().is_empty()
            || commit.context_version_id.trim().is_empty()
            || commit.canonical_evidence_json.trim().is_empty()
            || commit.forget_fence_currentness_proof_ref.trim().is_empty()
            || commit.forget_fence_currentness_proof_digest.chars().count() < 16
            || commit
                .forget_fence_currentness_proof_digest
                .chars()
                .any(char::is_whitespace)
            || commit.forget_fence_namespace_ref.trim().is_empty()
            || expected_fence_namespace.trim().is_empty()
            || recorded_at.trim().is_empty()
        {
            return Err(DomainError::EmptyId.into());
        }

        // 1. Fail closed on ForgetFence namespace mismatch BEFORE touching
        //    the durable ledger (prevents cross-namespace receipt probing or
        //    conflict-table pollution).
        if commit.forget_fence_namespace_ref != expected_fence_namespace {
            return Ok(AppliedPersistOutcome::BlockedByFenceNamespaceMismatch {
                expected_namespace: expected_fence_namespace.to_string(),
                observed_namespace: commit.forget_fence_namespace_ref.clone(),
            });
        }

        let evidence_json = commit.canonical_evidence_json.as_str();
        let claimed_high_water = commit.forget_fence_generation_high_water;
        let claimed_high_water_sql = to_sqlite_integer(claimed_high_water)?;

        let tx = SqliteUnitOfWork::begin(&mut self.connection)?;

        // 2. Check durable uniqueness: exact replay returns original
        //    receipt (including any subsequent InvalidatedForCurrentUse status);
        //    conflicting digest is quarantined without overwriting original row.
        let existing: Option<(i64, String, String, Option<i64>, String, i64)> = tx
            .connection()
            .query_row(
                "SELECT record_id, evidence_digest, use_status, invalidated_by_fence_cursor,
                        forget_fence_namespace_ref, forget_fence_generation_high_water
                 FROM context_g_applied
                 WHERE identity_key = ?1",
                params![identity_key],
                |row| {
                    Ok((
                        row.get(0)?,
                        row.get(1)?,
                        row.get(2)?,
                        row.get(3)?,
                        row.get(4)?,
                        row.get(5)?,
                    ))
                },
            )
            .optional()?;

        if let Some((
            record_id,
            existing_digest,
            use_status_raw,
            invalidated_cursor,
            ns_ref,
            hw_sql,
        )) = existing
        {
            if existing_digest == evidence_digest {
                let receipt = decode_applied_receipt(
                    record_id,
                    &identity_key,
                    existing_digest,
                    &use_status_raw,
                    invalidated_cursor,
                    ns_ref,
                    hw_sql,
                )?;
                tx.commit()?;
                return Ok(AppliedPersistOutcome::IdempotentReplay(receipt));
            }

            tx.connection().execute(
                "INSERT OR IGNORE INTO context_g_applied_conflicts
                   (identity_key, conflicting_evidence_digest, evidence_json, created_at)
                 VALUES (?1, ?2, ?3, ?4)",
                params![identity_key, evidence_digest, evidence_json, recorded_at],
            )?;
            tx.commit()?;
            return Ok(AppliedPersistOutcome::Conflict(AppliedConflict {
                identity_key,
                original_evidence_digest: existing_digest,
                conflicting_evidence_digest: evidence_digest,
                record_id,
            }));
        }

        // 3. Verify ContextVersion exists and matches context_id inside the same
        //    BEGIN IMMEDIATE transaction (no TOCTOU window).
        let version = tx
            .connection()
            .query_row(
                "SELECT context_version_id, context_id, sequence, parent_version_id, version_json
                 FROM context_versions
                 WHERE context_version_id = ?1",
                params![commit.context_version_id.as_str()],
                |row| {
                    Ok((
                        row.get(0)?,
                        row.get(1)?,
                        row.get(2)?,
                        row.get(3)?,
                        row.get(4)?,
                    ))
                },
            )
            .optional()?
            .map(decode_version_row_tuple)
            .transpose()?;

        let Some(version) = version else {
            return Ok(AppliedPersistOutcome::BlockedByContextVersionNotFound);
        };
        if version.context_id.as_str() != commit.context_id {
            return Ok(AppliedPersistOutcome::BlockedByContextVersionNotFound);
        }

        // 4. Atomically verify pinned truths are not forgotten and ForgetFence
        //    high-water has not advanced past the claimed carrier generation.
        match ensure_pinned_truth_not_forgotten(tx.connection(), &version.pinned_truths) {
            Ok(()) => {}
            Err(ContextVersionStoreError::ForgottenReference) => {
                return Ok(AppliedPersistOutcome::BlockedByForgottenReference);
            }
            Err(other) => return Err(other),
        }

        let observed_cursor_sql: i64 = tx.connection().query_row(
            "SELECT COALESCE(MAX(fence_cursor), 0) FROM context_forget_fences",
            [],
            |row| row.get(0),
        )?;
        let observed_cursor = u64::try_from(observed_cursor_sql).map_err(|_| {
            ContextVersionStoreError::CorruptedVersion("negative forget fence cursor".into())
        })?;
        // Strict equality fail-closed: both stale (`claimed < observed`) and
        // unknown future/forged (`claimed > observed`) high-waters are blocked,
        // matching `agent-integration::DeliveryPayload::require_forget_fence_currentness`.
        if observed_cursor != claimed_high_water {
            return Ok(AppliedPersistOutcome::BlockedByForgetFence {
                observed_cursor,
                claimed_high_water,
            });
        }

        // 5. Commit the unique immutable Full Applied row and clear any prior
        //    unresolved row for the same identity_key in the same transaction
        //    to prevent cross-table split-brain.
        tx.connection().execute(
            "INSERT INTO context_g_applied (
               identity_key,
               context_id,
               context_version_id,
               evidence_digest,
               evidence_json,
               forget_fence_namespace_ref,
               forget_fence_generation_high_water,
               use_status,
               invalidated_by_fence_cursor,
               created_at
             ) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, 'Current', NULL, ?8)",
            params![
                identity_key.as_str(),
                commit.context_id.as_str(),
                commit.context_version_id.as_str(),
                evidence_digest.as_str(),
                evidence_json,
                commit.forget_fence_namespace_ref.as_str(),
                claimed_high_water_sql,
                recorded_at,
            ],
        )?;
        let record_id = tx.connection().last_insert_rowid();
        tx.connection().execute(
            "DELETE FROM context_g_applied_unresolved WHERE identity_key = ?1",
            params![identity_key.as_str()],
        )?;
        tx.commit()?;

        Ok(AppliedPersistOutcome::Committed(AppliedReceipt {
            record_id,
            identity_key,
            evidence_digest,
            use_status: AppliedUseStatus::Current,
            forget_fence_namespace_ref: commit.forget_fence_namespace_ref.clone(),
            forget_fence_generation_high_water: claimed_high_water,
        }))
    }

    fn record_unresolved_outcome(
        &mut self,
        record: &AppliedUnresolvedCommit,
        recorded_at: &str,
    ) -> Result<(), Self::Error> {
        let identity_key = normalize_hex64(&record.identity_key)?;
        let evidence_digest = normalize_hex64(&record.evidence_digest)?;
        if record.block_reason.trim().is_empty()
            || record.record_json.trim().is_empty()
            || recorded_at.trim().is_empty()
        {
            return Err(DomainError::EmptyId.into());
        }
        if !matches!(
            record.outcome_kind.as_str(),
            "HANDOFF_ACCEPTED" | "HANDOFF_REJECTED" | "NOT_INVOKED" | "UNKNOWN" | "IN_DOUBT"
        ) {
            return Err(ContextVersionStoreError::Sqlite(
                "invalid unresolved outcome_kind".into(),
            ));
        }
        let tx = SqliteUnitOfWork::begin(&mut self.connection)?;
        // Never allow an already-committed Full Applied identity to be
        // shadowed by an unresolved row (prevents cross-table split-brain).
        let already_applied: bool = tx.connection().query_row(
            "SELECT EXISTS(SELECT 1 FROM context_g_applied WHERE identity_key = ?1)",
            params![identity_key.as_str()],
            |row| row.get(0),
        )?;
        if already_applied {
            return Err(ContextVersionStoreError::AlreadyExists);
        }
        tx.connection().execute(
            "INSERT INTO context_g_applied_unresolved (
               identity_key,
               outcome_kind,
               block_reason,
               evidence_digest,
               record_json,
               created_at
             ) VALUES (?1, ?2, ?3, ?4, ?5, ?6)
             ON CONFLICT(identity_key) DO UPDATE SET
               outcome_kind = excluded.outcome_kind,
               block_reason = excluded.block_reason,
               evidence_digest = excluded.evidence_digest,
               record_json = excluded.record_json,
               created_at = excluded.created_at",
            params![
                identity_key,
                record.outcome_kind.as_str(),
                record.block_reason.as_str(),
                evidence_digest,
                record.record_json.as_str(),
                recorded_at,
            ],
        )?;
        tx.commit()?;
        Ok(())
    }

    fn read_applied_receipt(
        &self,
        identity_key: &str,
    ) -> Result<Option<AppliedReceipt>, Self::Error> {
        let identity_key = normalize_hex64(identity_key)?;
        let row: Option<(i64, String, String, Option<i64>, String, i64)> = self
            .connection
            .query_row(
                "SELECT record_id, evidence_digest, use_status, invalidated_by_fence_cursor,
                        forget_fence_namespace_ref, forget_fence_generation_high_water
                 FROM context_g_applied
                 WHERE identity_key = ?1",
                params![identity_key.as_str()],
                |row| {
                    Ok((
                        row.get(0)?,
                        row.get(1)?,
                        row.get(2)?,
                        row.get(3)?,
                        row.get(4)?,
                        row.get(5)?,
                    ))
                },
            )
            .optional()?;

        let Some((
            record_id,
            evidence_digest,
            use_status_raw,
            invalidated_cursor,
            ns_ref,
            hw_sql,
        )) = row
        else {
            return Ok(None);
        };

        decode_applied_receipt(
            record_id,
            &identity_key,
            evidence_digest,
            &use_status_raw,
            invalidated_cursor,
            ns_ref,
            hw_sql,
        )
        .map(Some)
    }

    fn read_unresolved_outcome(
        &self,
        identity_key: &str,
    ) -> Result<Option<AppliedUnresolvedCommit>, Self::Error> {
        let identity_key = normalize_hex64(identity_key)?;
        let row: Option<(String, String, String, String)> = self
            .connection
            .query_row(
                "SELECT outcome_kind, block_reason, evidence_digest, record_json
                 FROM context_g_applied_unresolved
                 WHERE identity_key = ?1",
                params![identity_key.as_str()],
                |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?, row.get(3)?)),
            )
            .optional()?;

        let Some((outcome_kind, block_reason, evidence_digest, record_json)) = row else {
            return Ok(None);
        };
        Ok(Some(AppliedUnresolvedCommit {
            identity_key,
            outcome_kind,
            block_reason,
            evidence_digest,
            record_json,
        }))
    }

    fn conflict_count(&self, identity_key: &str) -> Result<u64, Self::Error> {
        let identity_key = normalize_hex64(identity_key)?;
        let count: i64 = self.connection.query_row(
            "SELECT COUNT(*) FROM context_g_applied_conflicts WHERE identity_key = ?1",
            params![identity_key.as_str()],
            |row| row.get(0),
        )?;
        u64::try_from(count).map_err(|_| {
            ContextVersionStoreError::CorruptedVersion("negative conflict count".into())
        })
    }
}

fn normalize_hex64(raw: &str) -> Result<String, ContextVersionStoreError> {
    if raw.len() != 64 || !raw.bytes().all(|b| b.is_ascii_hexdigit()) {
        return Err(DomainError::EmptyId.into());
    }
    Ok(raw.to_ascii_lowercase())
}

fn version_pins_reference(
    version: &ImmutableContextVersion,
    ref_kind: &str,
    ref_id: &str,
) -> bool {
    version.pinned_truths.iter().any(|pinned| match ref_kind {
        "FactRevision" => pinned
            .fact_revision_ref
            .as_ref()
            .is_some_and(|r| r.as_str() == ref_id),
        "ClaimRevision" => pinned
            .claim_revision_ref
            .as_ref()
            .is_some_and(|r| r.as_str() == ref_id),
        "ConflictSet" => pinned
            .conflict_set_id
            .as_ref()
            .is_some_and(|r| r.as_str() == ref_id),
        _ => false,
    })
}

fn decode_applied_receipt(
    record_id: i64,
    identity_key: &str,
    evidence_digest: String,
    use_status_raw: &str,
    invalidated_cursor: Option<i64>,
    forget_fence_namespace_ref: String,
    forget_fence_generation_high_water: i64,
) -> Result<AppliedReceipt, ContextVersionStoreError> {
    if identity_key.len() != 64 || !identity_key.bytes().all(|b| b.is_ascii_hexdigit()) {
        return Err(ContextVersionStoreError::CorruptedVersion(
            "corrupted identity_key hex".into(),
        ));
    }
    let identity_key = identity_key.to_ascii_lowercase();
    let high_water = u64::try_from(forget_fence_generation_high_water).map_err(|_| {
        ContextVersionStoreError::CorruptedVersion("negative forget fence high-water".into())
    })?;
    let use_status = match use_status_raw {
        "Current" => AppliedUseStatus::Current,
        "InvalidatedForCurrentUse" => {
            let cursor_sql = invalidated_cursor.ok_or_else(|| {
                ContextVersionStoreError::CorruptedVersion(
                    "InvalidatedForCurrentUse row missing invalidated_by_fence_cursor".into(),
                )
            })?;
            let cursor = u64::try_from(cursor_sql).map_err(|_| {
                ContextVersionStoreError::CorruptedVersion(
                    "negative invalidated_by_fence_cursor".into(),
                )
            })?;
            AppliedUseStatus::InvalidatedForCurrentUse {
                invalidated_by_fence_cursor: cursor,
            }
        }
        other => {
            return Err(ContextVersionStoreError::CorruptedVersion(format!(
                "unknown applied use_status: {other}"
            )));
        }
    };

    Ok(AppliedReceipt {
        record_id,
        identity_key,
        evidence_digest,
        use_status,
        forget_fence_namespace_ref,
        forget_fence_generation_high_water: high_water,
    })
}

fn decode_version_row_tuple(
    row: (String, String, i64, Option<String>, String),
) -> Result<ImmutableContextVersion, ContextVersionStoreError> {
    let (context_version_id, context_id, sequence, parent_version_id, version_json) = row;

    let version = decode_version(&version_json)?;
    version
        .validate()
        .map_err(|error| ContextVersionStoreError::CorruptedVersion(error.to_string()))?;

    if context_version_id != version.context_version_id.as_str()
        || context_id != version.context_id.as_str()
        || i64::try_from(version.sequence).ok() != Some(sequence)
        || parent_version_id.as_deref() != version.parent_version_id.as_ref().map(OpaqueId::as_str)
    {
        return Err(ContextVersionStoreError::CorruptedVersion(
            "context version row metadata does not match its version payload".into(),
        ));
    }

    Ok(version)
}

fn to_sqlite_integer(value: u64) -> Result<i64, ContextVersionStoreError> {
    i64::try_from(value).map_err(|_| ContextVersionStoreError::SequenceConflict)
}

fn decode_version(json: &str) -> Result<ImmutableContextVersion, ContextVersionStoreError> {
    serde_json::from_str(json)
        .map_err(|error| ContextVersionStoreError::CorruptedVersion(error.to_string()))
}

fn ensure_pinned_truth_not_forgotten(
    connection: &Connection,
    pinned_truths: &[PinnedTruthRef],
) -> Result<(), ContextVersionStoreError> {
    for pinned in pinned_truths {
        let references = [
            pinned
                .fact_revision_ref
                .as_ref()
                .map(|reference| ("FactRevision", reference.as_str())),
            pinned
                .claim_revision_ref
                .as_ref()
                .map(|reference| ("ClaimRevision", reference.as_str())),
            pinned
                .conflict_set_id
                .as_ref()
                .map(|reference| ("ConflictSet", reference.as_str())),
        ];
        for (kind, id) in references.into_iter().flatten() {
            let fenced: bool = connection.query_row(
                "SELECT EXISTS(
                   SELECT 1 FROM context_forget_fences
                   WHERE ref_kind = ?1 AND ref_id = ?2
                 )",
                params![kind, id],
                |row| row.get(0),
            )?;
            if fenced {
                return Err(ContextVersionStoreError::ForgottenReference);
            }
        }
    }
    Ok(())
}
