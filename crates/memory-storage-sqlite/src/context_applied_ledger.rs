//! SQLite implementation of `memory_storage::AppliedLedgerStore` on top of
//! `SqliteContextVersionStore`, sharing one SQLite database and `BEGIN IMMEDIATE`
//! transaction boundary with `context_versions` and `context_forget_fences`.

use memory_domain::DomainError;
use memory_storage::{
    AppliedConflict, AppliedDecisionCommit, AppliedLedgerStore, AppliedPersistOutcome,
    AppliedReceipt, AppliedUnresolvedCommit, AppliedUseStatus,
};
use rusqlite::{params, OptionalExtension};
use serde_json::Value;
use sha2::{Digest, Sha256};

use crate::context_version_store::{
    decode_version_row_tuple, ensure_pinned_truth_not_forgotten, to_sqlite_integer,
    ContextVersionStoreError, SqliteContextVersionStore,
};
use crate::uow::SqliteUnitOfWork;

const EVIDENCE_DOMAIN_SEPARATOR: &[u8] = b"AIMBA-G-APPLIED-EVIDENCE-v1\0";

const REQUIRED_GATES: [&str; 7] = [
    "c_outcome_authenticated",
    "h_evidence_authenticated",
    "coc_terminal_proof_valid",
    "i_authorization_current",
    "d_forget_fence_clear",
    "storage_terminal_resolution_valid",
    "g_context_delivery_current",
];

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

        // 0. Storage-side defense-in-depth: independently verify that
        //    evidence_digest matches SHA-256("AIMBA-G-APPLIED-EVIDENCE-v1\0" ||
        //    canonical_evidence_json), that c_outcome == "HANDOFF_ACCEPTED",
        //    that all 7 required gates are true, and that the 4-field
        //    ForgetFence carrier matches the signed evidence payload.
        verify_canonical_evidence_integrity(commit, &evidence_digest)?;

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
        //    high-water matches the authoritative cursor strictly.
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
        // unknown future/forged (`claimed > observed`) high-waters are blocked.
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

        // Preserve immutability: identical unresolved replay is a no-op;
        // conflicting evidence digest for the same unresolved key is quarantined
        // rather than silently overwritten.
        let existing_unresolved: Option<String> = tx
            .connection()
            .query_row(
                "SELECT evidence_digest FROM context_g_applied_unresolved WHERE identity_key = ?1",
                params![identity_key.as_str()],
                |row| row.get(0),
            )
            .optional()?;
        if let Some(existing_digest) = existing_unresolved {
            if existing_digest == evidence_digest {
                tx.commit()?;
                return Ok(());
            }
            tx.connection().execute(
                "INSERT OR IGNORE INTO context_g_applied_conflicts
                   (identity_key, conflicting_evidence_digest, evidence_json, created_at)
                 VALUES (?1, ?2, ?3, ?4)",
                params![
                    identity_key.as_str(),
                    evidence_digest.as_str(),
                    record.record_json.as_str(),
                    recorded_at
                ],
            )?;
            tx.commit()?;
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
             ) VALUES (?1, ?2, ?3, ?4, ?5, ?6)",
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

fn verify_canonical_evidence_integrity(
    commit: &AppliedDecisionCommit,
    expected_digest: &str,
) -> Result<(), ContextVersionStoreError> {
    let mut hasher = Sha256::new();
    hasher.update(EVIDENCE_DOMAIN_SEPARATOR);
    hasher.update(commit.canonical_evidence_json.as_bytes());
    let computed = hasher.finalize();
    let mut computed_hex = String::with_capacity(64);
    for byte in computed {
        use std::fmt::Write;
        let _ = write!(&mut computed_hex, "{byte:02x}");
    }
    if computed_hex != expected_digest {
        return Err(ContextVersionStoreError::CorruptedVersion(
            "evidence_digest does not match canonical_evidence_json".into(),
        ));
    }

    let parsed: Value = serde_json::from_str(&commit.canonical_evidence_json)
        .map_err(|e| ContextVersionStoreError::CorruptedVersion(e.to_string()))?;
    let Some(obj) = parsed.as_object() else {
        return Err(ContextVersionStoreError::CorruptedVersion(
            "canonical_evidence_json must be a JSON object".into(),
        ));
    };

    if obj.get("c_outcome").and_then(Value::as_str) != Some("HANDOFF_ACCEPTED") {
        return Err(ContextVersionStoreError::CorruptedVersion(
            "Full Applied commit requires c_outcome == HANDOFF_ACCEPTED".into(),
        ));
    }

    let Some(gates) = obj.get("gates").and_then(Value::as_object) else {
        return Err(ContextVersionStoreError::CorruptedVersion(
            "canonical_evidence_json missing gates object".into(),
        ));
    };
    for gate in REQUIRED_GATES {
        if gates.get(gate).and_then(Value::as_bool) != Some(true) {
            return Err(ContextVersionStoreError::CorruptedVersion(format!(
                "Full Applied commit requires gate `{gate}` == true"
            )));
        }
    }

    let Some(fence) = obj.get("forget_fence").and_then(Value::as_object) else {
        return Err(ContextVersionStoreError::CorruptedVersion(
            "canonical_evidence_json missing forget_fence object".into(),
        ));
    };
    if fence
        .get("forget_fence_currentness_proof_ref")
        .and_then(Value::as_str)
        != Some(commit.forget_fence_currentness_proof_ref.as_str())
        || fence
            .get("forget_fence_currentness_proof_digest")
            .and_then(Value::as_str)
            != Some(commit.forget_fence_currentness_proof_digest.as_str())
        || fence
            .get("forget_fence_namespace_ref")
            .and_then(Value::as_str)
            != Some(commit.forget_fence_namespace_ref.as_str())
        || fence
            .get("forget_fence_generation_high_water")
            .and_then(Value::as_u64)
            != Some(commit.forget_fence_generation_high_water)
    {
        return Err(ContextVersionStoreError::CorruptedVersion(
            "canonical_evidence_json forget_fence fields do not match commit carrier".into(),
        ));
    }

    Ok(())
}

fn normalize_hex64(raw: &str) -> Result<String, ContextVersionStoreError> {
    if raw.len() != 64 || !raw.bytes().all(|b| b.is_ascii_hexdigit()) {
        return Err(DomainError::EmptyId.into());
    }
    Ok(raw.to_ascii_lowercase())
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
    let identity_key = normalize_hex64(identity_key)?;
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
