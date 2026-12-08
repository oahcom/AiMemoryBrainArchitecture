use std::fs::{self, OpenOptions};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

use memory_domain::{
    Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef,
};
use memory_storage::{CommitRequest, MemoryStorage, StorageError};
use memory_storage_sqlite::authority::{AdvanceFenceRequest, DAuthorityPort, SqliteDAuthority};
use memory_storage_sqlite::forget::{
    sign_residual_exception_proof, ForgetDomainCleanupState, ForgetDomainKind,
    ForgetDomainPurgeReceipt, ForgetDomainPurgeRequest, ForgetStorageParticipant, RetrievalMode,
    SqliteVectorIndexFileParticipant,
};
use memory_storage_sqlite::fts5::{Fts5ConsistencyMode, Fts5SearchCompleteness, Fts5SearchRequest};
use memory_storage_sqlite::vector_index::SqliteVectorIndex;
use memory_storage_sqlite::{
    AnchorAuthKey, AntiRollbackAnchor, CanonicalFenceTargetKind, ParticipantIdentity,
    RestoreGatePhase, RestoreOutcome, SqliteMemoryStorage, SqliteVectorIndexRestoreParticipant,
    TerminalDecision,
};
use rusqlite::{params, Connection};

static NEXT: AtomicU64 = AtomicU64::new(0);

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).unwrap()
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("s1"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:s1".into(),
    }
}

fn temp_path(label: &str, ext: &str) -> PathBuf {
    std::env::temp_dir().join(format!(
        "track-d-{label}-{}-{}.{ext}",
        std::process::id(),
        NEXT.fetch_add(1, Ordering::SeqCst)
    ))
}

fn cleanup_sqlite(path: &Path) {
    for suffix in ["", "-wal", "-shm", "-journal", ".lock"] {
        let mut p = path.as_os_str().to_os_string();
        p.push(suffix);
        let _ = fs::remove_file(PathBuf::from(p));
    }
}

fn memory(memory_id: &str) -> Memory {
    Memory {
        memory_id: id(memory_id),
        memory_kind: "knowledge".into(),
        scope_refs: vec![scope()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "default".into(),
        sensitivity: "normal".into(),
        created_at: "now".into(),
        updated_at: "now".into(),
    }
}

fn version(memory_id: &str, version_id: &str, claim_text: &str) -> MemoryVersion {
    MemoryVersion {
        memory_version_id: id(version_id),
        memory_id: id(memory_id),
        version_number: 1,
        parent_version_id: None,
        created_at: "now".into(),
        author_kind: "test".into(),
        change_reason: "create".into(),
        claims: vec![Claim {
            claim_id: id(&format!("claim-{version_id}")),
            subject_ref: id("subject-1"),
            predicate: "secret".into(),
            object_value: claim_text.to_owned(),
            polarity: "positive".into(),
            epistemic_status: EpistemicStatus::Observed,
            confidence: None,
            temporal_ref: None,
            asserted_at: "now".into(),
            scope_refs: vec![scope()],
            qualifiers: vec![],
            evidence_refs: vec![],
        }],
        entity_refs: vec![],
        relation_refs: vec![],
        source_refs: vec![],
        provenance_refs: vec![],
        content_digest: format!("digest-{version_id}"),
        schema_version: "1".into(),
    }
}

fn seed_memory_with_fts(
    store: &mut SqliteMemoryStorage,
    memory_id: &str,
    version_id: &str,
    canary: &str,
) {
    store
        .create_memory(memory(memory_id), &[scope()])
        .expect("create memory");
    store
        .commit_version(
            CommitRequest {
                memory_id: id(memory_id),
                expected_current_version: None,
                new_version: version(memory_id, version_id, canary),
                idempotency_key: format!("op-{version_id}"),
                request_digest: format!("req-{version_id}"),
            },
            &[scope()],
        )
        .expect("commit version");
    store
        .upsert_fts5_entry(memory_id, version_id, canary, &[scope()])
        .expect("index fts5");
}

fn seed_vector_shard_in_partition(
    vec_path: &Path,
    partition_id: &str,
    memory_id: &str,
    version_id: &str,
) {
    let _index = SqliteVectorIndex::open(vec_path).expect("open vector shard");
    let conn = Connection::open(vec_path).expect("open vector shard conn");
    let scope_json = serde_json::to_string(&vec![scope()]).unwrap();
    conn.execute(
        "INSERT INTO vector_documents (
             partition_id, memory_id, version_id, scope_refs_json,
             canonical_cursor, forget_fence_cursor, permission_epoch, embedding_json
         ) VALUES (?1, ?2, ?3, ?4, 1, 0, 1, '[1.0,0.0,0.0]')",
        params![partition_id, memory_id, version_id, scope_json],
    )
    .expect("insert vector document");
}

fn seed_vector_shard(vec_path: &Path, memory_id: &str, version_id: &str) {
    seed_vector_shard_in_partition(vec_path, "partition-a", memory_id, version_id);
}

struct FailingAdapterParticipant {
    domain_id: String,
}

impl ForgetStorageParticipant for FailingAdapterParticipant {
    fn domain_id(&self) -> &str {
        &self.domain_id
    }

    fn domain_kind(&self) -> ForgetDomainKind {
        ForgetDomainKind::DeliveryAdapter
    }

    fn purge_and_verify(
        &mut self,
        _request: &ForgetDomainPurgeRequest<'_>,
    ) -> Result<ForgetDomainPurgeReceipt, StorageError> {
        Err(StorageError::TransactionUnavailable)
    }
}

#[test]
fn multi_domain_t1_t2_requires_vector_shard_participant_before_done() {
    let db_path = temp_path("multi-domain-main", "sqlite");
    let vec_path = temp_path("multi-domain-vec", "sqlite");
    let canary = "CANARY_SHARD_ERASE_98765";

    let mut store = SqliteMemoryStorage::open(&db_path).expect("open main store");

    assert_eq!(
        store.register_forget_storage_domain("", ForgetDomainKind::VectorIndex, true),
        Err(StorageError::InvalidSchema)
    );
    store
        .register_forget_storage_domain("vec-shard-1", ForgetDomainKind::VectorIndex, true)
        .expect("register vector shard");
    // Idempotent re-registration with same kind succeeds; conflicting kind fails.
    store
        .register_forget_storage_domain("vec-shard-1", ForgetDomainKind::VectorIndex, true)
        .expect("idempotent re-register");
    assert_eq!(
        store.register_forget_storage_domain("vec-shard-1", ForgetDomainKind::EventStore, true),
        Err(StorageError::IdempotencyConflict)
    );
    assert_eq!(store.list_forget_storage_domains().unwrap().len(), 1);

    seed_memory_with_fts(&mut store, "m-shard-1", "v-shard-1", canary);
    // Embed canary in version_id of the vector shard so raw bytes contain canary.
    seed_vector_shard(&vec_path, "m-shard-1", canary);

    let seq = store
        .forget_t1(&id("m-shard-1"), "gdpr-erasure", &[scope()])
        .expect("forget_t1");

    let statuses = store
        .forget_domain_cleanup_status(&id("m-shard-1"))
        .expect("domain statuses");
    assert_eq!(statuses.len(), 1);
    assert_eq!(statuses[0].domain_id, "vec-shard-1");
    assert_eq!(statuses[0].fence_sequence, seq);
    assert_eq!(statuses[0].state, ForgetDomainCleanupState::Pending);

    // Calling forget_t2 without the required shard participant must leave task pending.
    let outcome_without_shard = store
        .forget_t2(&id("m-shard-1"), canary.as_bytes())
        .expect("forget_t2 without participant");
    assert_eq!(outcome_without_shard.canary_hits, 0);
    assert_eq!(outcome_without_shard.cleanup_state, "pending");
    assert_eq!(store.pending_forget_cleanup().unwrap().len(), 1);

    // Now supply the real SqliteVectorIndexFileParticipant.
    let mut vec_participant = SqliteVectorIndexFileParticipant::new("vec-shard-1", &vec_path);
    let outcome_with_shard = store
        .forget_t2_with_participants(
            &id("m-shard-1"),
            canary.as_bytes(),
            &mut [&mut vec_participant],
        )
        .expect("forget_t2 with participant");
    assert_eq!(outcome_with_shard.canary_hits, 0);
    assert_eq!(outcome_with_shard.cleanup_state, "done");
    assert!(store.pending_forget_cleanup().unwrap().is_empty());

    let statuses_after = store
        .forget_domain_cleanup_status(&id("m-shard-1"))
        .expect("domain statuses after");
    assert_eq!(statuses_after[0].state, ForgetDomainCleanupState::Confirmed);
    assert!(statuses_after[0].tombstone_confirmed);
    assert_eq!(statuses_after[0].canary_hits, Some(0));

    drop(store);
    cleanup_sqlite(&db_path);
    cleanup_sqlite(&vec_path);
}

#[test]
fn partial_domain_failure_and_audited_exception_flow() {
    let db_path = temp_path("partial-fail-main", "sqlite");
    let vec_path = temp_path("partial-fail-vec", "sqlite");
    let canary = "CANARY_PARTIAL_FAIL_54321";
    let key = AnchorAuthKey::new([0x77; 32]).unwrap();

    let mut store = SqliteMemoryStorage::open(&db_path).expect("open main store");
    store
        .register_forget_storage_domain("vec-shard-2", ForgetDomainKind::VectorIndex, true)
        .expect("register vector shard");
    store
        .register_forget_storage_domain("offline-adapter", ForgetDomainKind::DeliveryAdapter, true)
        .expect("register offline adapter");

    seed_memory_with_fts(&mut store, "m-partial", "v-partial", canary);
    seed_vector_shard(&vec_path, "m-partial", canary);

    let seq = store
        .forget_t1(&id("m-partial"), "gdpr-erasure", &[scope()])
        .expect("forget_t1");

    let mut vec_participant = SqliteVectorIndexFileParticipant::new("vec-shard-2", &vec_path);
    let mut failing_adapter = FailingAdapterParticipant {
        domain_id: "offline-adapter".into(),
    };

    let outcome = store
        .forget_t2_with_participants(
            &id("m-partial"),
            canary.as_bytes(),
            &mut [&mut failing_adapter, &mut vec_participant],
        )
        .expect("partial failure returns Ok with pending state");
    assert_eq!(outcome.cleanup_state, "pending");

    // Healthy vector shard is confirmed even though offline adapter failed.
    let statuses = store
        .forget_domain_cleanup_status(&id("m-partial"))
        .expect("statuses");
    let vec_status = statuses
        .iter()
        .find(|s| s.domain_id == "vec-shard-2")
        .unwrap();
    let adapter_status = statuses
        .iter()
        .find(|s| s.domain_id == "offline-adapter")
        .unwrap();
    assert_eq!(vec_status.state, ForgetDomainCleanupState::Confirmed);
    assert_eq!(adapter_status.state, ForgetDomainCleanupState::Pending);

    // Invalid proof inputs are rejected at signing.
    assert_eq!(
        sign_residual_exception_proof(
            &id("m-partial"),
            "offline-adapter",
            seq,
            "   ",
            "cred-1",
            7,
            &key
        ),
        Err(StorageError::InvalidSchema)
    );
    assert_eq!(
        sign_residual_exception_proof(
            &id("m-partial"),
            "offline-adapter",
            seq,
            "ticket-1",
            "cred-1",
            0,
            &key
        ),
        Err(StorageError::InvalidSchema)
    );

    // Before I authority watermark is advanced (max_i_permission_epoch == 0), any exception is rejected.
    let valid_proof = sign_residual_exception_proof(
        &id("m-partial"),
        "offline-adapter",
        seq,
        "audit-ticket-I-2026-01",
        "cred-revoked-01",
        42,
        &key,
    )
    .expect("sign valid proof");
    assert_eq!(
        store.record_forget_domain_exception(
            &id("m-partial"),
            "offline-adapter",
            seq,
            &valid_proof,
            &key
        ),
        Err(StorageError::PermissionDenied)
    );

    // Advance persisted I authority watermark to 42.
    {
        let conn = Connection::open(&db_path).unwrap();
        conn.execute(
            "UPDATE canonical_authority_watermarks SET max_i_permission_epoch = 42 WHERE singleton = 1",
            [],
        )
        .unwrap();
    }

    // Before I-authority key is bound to the store, even a validly signed proof is rejected.
    assert_eq!(
        store.record_forget_domain_exception(
            &id("m-partial"),
            "offline-adapter",
            seq,
            &valid_proof,
            &key
        ),
        Err(StorageError::PermissionDenied)
    );
    store
        .bind_exception_authority_key(&key)
        .expect("bind I-authority key");
    store
        .bind_exception_authority_key(&key)
        .expect("idempotent re-bind same key");
    let rogue_key = AnchorAuthKey::new([0x99; 32]).unwrap();
    assert_eq!(
        store.bind_exception_authority_key(&rogue_key),
        Err(StorageError::IdempotencyConflict)
    );
    let rogue_proof = sign_residual_exception_proof(
        &id("m-partial"),
        "offline-adapter",
        seq,
        "audit-ticket-I-2026-01",
        "cred-revoked-01",
        42,
        &rogue_key,
    )
    .unwrap();
    assert_eq!(
        store.record_forget_domain_exception(
            &id("m-partial"),
            "offline-adapter",
            seq,
            &rogue_proof,
            &rogue_key
        ),
        Err(StorageError::PermissionDenied)
    );

    // Forged MAC is rejected.
    let mut forged_mac = valid_proof.clone();
    forged_mac.mac = "00".repeat(32);
    assert_eq!(
        store.record_forget_domain_exception(
            &id("m-partial"),
            "offline-adapter",
            seq,
            &forged_mac,
            &key
        ),
        Err(StorageError::PermissionDenied)
    );

    // Wrong domain_id binding is rejected.
    let wrong_domain_proof = sign_residual_exception_proof(
        &id("m-partial"),
        "other-domain",
        seq,
        "audit-ticket-I-2026-01",
        "cred-revoked-01",
        42,
        &key,
    )
    .unwrap();
    assert_eq!(
        store.record_forget_domain_exception(
            &id("m-partial"),
            "offline-adapter",
            seq,
            &wrong_domain_proof,
            &key
        ),
        Err(StorageError::PermissionDenied)
    );

    // Future revocation_permission_epoch > max_i_permission_epoch is rejected.
    let future_epoch_proof = sign_residual_exception_proof(
        &id("m-partial"),
        "offline-adapter",
        seq,
        "audit-ticket-I-2026-01",
        "cred-revoked-01",
        43,
        &key,
    )
    .unwrap();
    assert_eq!(
        store.record_forget_domain_exception(
            &id("m-partial"),
            "offline-adapter",
            seq,
            &future_epoch_proof,
            &key
        ),
        Err(StorageError::PermissionDenied)
    );

    // Non-DeliveryAdapter domains (e.g., VectorIndex) cannot enter excepted state.
    let downgrade_proof = sign_residual_exception_proof(
        &id("m-partial"),
        "vec-shard-2",
        seq,
        "ticket-downgrade",
        "cred-revoked-02",
        7,
        &key,
    )
    .unwrap();
    assert_eq!(
        store.record_forget_domain_exception(
            &id("m-partial"),
            "vec-shard-2",
            seq,
            &downgrade_proof,
            &key,
        ),
        Err(StorageError::PermissionDenied)
    );

    // Record audited exception for the offline adapter; same proof is idempotent.
    store
        .record_forget_domain_exception(
            &id("m-partial"),
            "offline-adapter",
            seq,
            &valid_proof,
            &key,
        )
        .expect("record exception");
    store
        .record_forget_domain_exception(
            &id("m-partial"),
            "offline-adapter",
            seq,
            &valid_proof,
            &key,
        )
        .expect("idempotent re-recording of same exception proof");

    // Overwriting an existing exception with different ref/epoch must fail with IdempotencyConflict.
    let overwrite_proof = sign_residual_exception_proof(
        &id("m-partial"),
        "offline-adapter",
        seq,
        "audit-ticket-I-2026-99",
        "cred-revoked-99",
        42,
        &key,
    )
    .unwrap();
    assert_eq!(
        store.record_forget_domain_exception(
            &id("m-partial"),
            "offline-adapter",
            seq,
            &overwrite_proof,
            &key,
        ),
        Err(StorageError::IdempotencyConflict)
    );

    // A subsequent failing participant retry must NOT wipe the excepted audit record.
    let mut failing_retry = FailingAdapterParticipant {
        domain_id: "offline-adapter".to_owned(),
    };
    let retry_outcome = store
        .forget_t2_with_participants(
            &id("m-partial"),
            canary.as_bytes(),
            &mut [&mut failing_retry],
        )
        .expect("retry after exception");
    assert_eq!(retry_outcome.cleanup_state, "pending");
    assert_eq!(
        store.record_forget_domain_exception(
            &id("m-partial"),
            "offline-adapter",
            seq,
            &overwrite_proof,
            &key
        ),
        Err(StorageError::IdempotencyConflict)
    );

    let final_outcome = store
        .forget_t2(&id("m-partial"), canary.as_bytes())
        .expect("final t2");
    assert_eq!(final_outcome.cleanup_state, "done");
    assert!(store.pending_forget_cleanup().unwrap().is_empty());

    // Deleting the restore_gate_state singleton must fail closed (InvalidSchema).
    {
        let conn = Connection::open(&db_path).unwrap();
        conn.execute("DELETE FROM restore_gate_state WHERE singleton = 1", [])
            .unwrap();
    }
    assert_eq!(
        store.ensure_restore_activated(),
        Err(StorageError::InvalidSchema)
    );

    drop(store);
    cleanup_sqlite(&db_path);
    cleanup_sqlite(&vec_path);
}

#[test]
fn restore_fenced_blocks_on_undecided_gid_and_resumes_after_decision() {
    let live_db = temp_path("gid-live", "sqlite");
    let backup_db = temp_path("gid-backup", "sqlite");
    let anchor_path = temp_path("gid-anchor", "anchor");
    let key = AnchorAuthKey::new([0x24; 32]).unwrap();

    {
        let conn = Connection::open(&backup_db).unwrap();
        SqliteMemoryStorage::init_restore_anchor_schema(&conn).unwrap();
        SqliteMemoryStorage::init_gid_ledger_schema(&conn).unwrap();
    }

    {
        let mut src = SqliteMemoryStorage::open(&backup_db).unwrap();
        seed_memory_with_fts(&mut src, "m-gid", "v-gid", "hello gid restore");
        src.record_participant_prepare(&ParticipantIdentity {
            gid: "gid-undecided-1".into(),
            participant_id: "participant-a".into(),
            participant_tuple_digest: "digest-a".into(),
        })
        .unwrap();

        let anchor = AntiRollbackAnchor {
            anchor_id: "anchor-gid".into(),
            d_fence_generation: 1,
            i_permission_epoch: 1,
            d_commit_cursor: 1,
        };
        src.bind_restore_anchor(&anchor).unwrap();
        SqliteMemoryStorage::write_authenticated_anti_rollback_anchor(&anchor_path, &anchor, &key)
            .unwrap();
    }

    // Advance authority watermark in backup so validation passes.
    {
        let conn = Connection::open(&backup_db).unwrap();
        conn.execute(
            "UPDATE canonical_authority_watermarks
             SET max_d_fence_generation = 1, max_i_permission_epoch = 1
             WHERE singleton = 1",
            [],
        )
        .unwrap();
        conn.execute(
            "UPDATE canonical_commit_authority
             SET max_d_commit_cursor = 1
             WHERE singleton = 1",
            [],
        )
        .unwrap();
    }

    {
        let conn = Connection::open(&live_db).unwrap();
        SqliteMemoryStorage::init_restore_anchor_schema(&conn).unwrap();
        SqliteMemoryStorage::init_gid_ledger_schema(&conn).unwrap();
    }

    {
        let mut live = SqliteMemoryStorage::open(&live_db).unwrap();
        let err = live
            .restore_backup_with_authenticated_gate(&backup_db, &anchor_path, &key)
            .expect_err("undecided GID must fail closed");
        assert_eq!(err, StorageError::PublicationStateConflict);
        assert_eq!(
            live.restore_gate_phase().unwrap(),
            RestoreGatePhase::RestoreFenced
        );
        assert_eq!(
            live.ensure_restore_activated(),
            Err(StorageError::PublicationStateConflict)
        );
        assert_eq!(
            live.forget_t1(&id("m-gid"), "blocked", &[scope()]),
            Err(StorageError::PublicationStateConflict)
        );

        let req = Fts5SearchRequest {
            partition_id: "partition-a".into(),
            query: "hello".into(),
            limit: 10,
            consistency: Fts5ConsistencyMode::Strict,
        };
        assert!(matches!(
            live.retrieve(RetrievalMode::Fts5, &req, &[scope()]),
            Err(StorageError::PublicationStateConflict)
        ));
        let fallback = live
            .retrieve(RetrievalMode::LexicalFallback, &req, &[scope()])
            .expect("lexical fallback returns empty Partial");
        assert!(fallback.hits.is_empty());
        assert_eq!(fallback.completeness, Fts5SearchCompleteness::Partial);
    }

    // Simulate crash & restart: phase must remain RestoreFenced.
    {
        let mut live = SqliteMemoryStorage::open(&live_db).unwrap();
        assert_eq!(
            live.restore_gate_phase().unwrap(),
            RestoreGatePhase::RestoreFenced
        );

        // Record terminal decision and resume the 5-phase state machine.
        live.record_terminal_decision("gid-undecided-1", TerminalDecision::Commit, "d-auth", 1)
            .unwrap();
        let outcome = live
            .resume_fenced_restore(&anchor_path, &key, &mut [])
            .expect("resume fenced restore");
        assert_eq!(outcome, RestoreOutcome::Activated);
        assert_eq!(live.restore_gate_phase().unwrap(), RestoreGatePhase::Active);
        assert!(live.ensure_restore_activated().is_ok());
    }

    cleanup_sqlite(&live_db);
    cleanup_sqlite(&backup_db);
    cleanup_sqlite(&anchor_path);
}

#[test]
fn restore_fenced_replays_forgets_to_fts5_and_vector_shard() {
    let live_db = temp_path("replay-live", "sqlite");
    let backup_db = temp_path("replay-backup", "sqlite");
    let vec_path = temp_path("replay-vec", "sqlite");
    let anchor_path = temp_path("replay-anchor", "anchor");
    let key = AnchorAuthKey::new([0x33; 32]).unwrap();

    {
        let conn = Connection::open(&backup_db).unwrap();
        SqliteMemoryStorage::init_restore_anchor_schema(&conn).unwrap();
    }

    {
        let mut src = SqliteMemoryStorage::open(&backup_db).unwrap();
        src.register_forget_storage_domain(
            "vec-restore-shard",
            ForgetDomainKind::VectorIndex,
            true,
        )
        .unwrap();
        seed_memory_with_fts(&mut src, "m-fenced", "v-fenced", "secret_fenced_token");
        seed_vector_shard(&vec_path, "m-fenced", "v-fenced");
    }

    // Record authoritative fence in backup WITHOUT scrubbing FTS5 or vector shard
    // (simulating stale projection snapshot).
    {
        let conn = Connection::open(&backup_db).unwrap();
        SqliteDAuthority
            .advance_fence_for_target(
                &conn,
                &AdvanceFenceRequest {
                    target_kind: CanonicalFenceTargetKind::Memory,
                    target_id: id("m-fenced"),
                    memory_id: id("m-fenced"),
                    reason_digest: "erasure-before-backup".into(),
                },
            )
            .unwrap();
        conn.execute(
            "UPDATE canonical_authority_watermarks
             SET max_i_permission_epoch = 1
             WHERE singleton = 1",
            [],
        )
        .unwrap();
        conn.execute(
            "UPDATE canonical_commit_authority
             SET max_d_commit_cursor = 1
             WHERE singleton = 1",
            [],
        )
        .unwrap();
    }

    {
        let mut src = SqliteMemoryStorage::open(&backup_db).unwrap();
        let anchor = AntiRollbackAnchor {
            anchor_id: "anchor-replay".into(),
            d_fence_generation: 1,
            i_permission_epoch: 1,
            d_commit_cursor: 1,
        };
        src.bind_restore_anchor(&anchor).unwrap();
        SqliteMemoryStorage::write_authenticated_anti_rollback_anchor(&anchor_path, &anchor, &key)
            .unwrap();
    }

    {
        let conn = Connection::open(&live_db).unwrap();
        SqliteMemoryStorage::init_restore_anchor_schema(&conn).unwrap();
    }

    let mut live = SqliteMemoryStorage::open(&live_db).unwrap();
    // Missing required participant must fail closed in Phase 2.
    let err = live
        .restore_backup_with_authenticated_gate(&backup_db, &anchor_path, &key)
        .expect_err("missing required participant must fail closed");
    assert_eq!(err, StorageError::TransactionUnavailable);
    assert_eq!(
        live.restore_gate_phase().unwrap(),
        RestoreGatePhase::RestoreFenced
    );

    // Resume with the real SqliteVectorIndexRestoreParticipant.
    let mut vec_restore_participant =
        SqliteVectorIndexRestoreParticipant::new("vec-restore-shard", &vec_path);
    let outcome = live
        .resume_fenced_restore(&anchor_path, &key, &mut [&mut vec_restore_participant])
        .expect("resume with vector shard participant");
    assert_eq!(outcome, RestoreOutcome::Activated);
    assert_eq!(live.restore_gate_phase().unwrap(), RestoreGatePhase::Active);
    drop(live);

    // Verify main DB FTS5 and vector shard both have 0 residual rows for m-fenced.
    let main_conn = Connection::open(&live_db).unwrap();
    let fts_remaining: i64 = main_conn
        .query_row(
            "SELECT COUNT(*) FROM fts5_documents WHERE memory_id = ?1",
            params!["m-fenced"],
            |row| row.get(0),
        )
        .unwrap();
    assert_eq!(fts_remaining, 0);

    let vec_conn = Connection::open(&vec_path).unwrap();
    let vec_remaining: i64 = vec_conn
        .query_row(
            "SELECT COUNT(*) FROM vector_documents WHERE memory_id = ?1",
            params!["m-fenced"],
            |row| row.get(0),
        )
        .unwrap();
    assert_eq!(vec_remaining, 0);

    cleanup_sqlite(&live_db);
    cleanup_sqlite(&backup_db);
    cleanup_sqlite(&vec_path);
    cleanup_sqlite(&anchor_path);
}

#[test]
fn anchor_file_lock_survives_stale_lock_file_and_blocks_active_holder() {
    let anchor_path = temp_path("lock-safety", "anchor");
    let lock_file_path = {
        let mut p = anchor_path.as_os_str().to_os_string();
        p.push(".lock");
        PathBuf::from(p)
    };
    let key = AnchorAuthKey::new([0x55; 32]).unwrap();
    let anchor1 = AntiRollbackAnchor {
        anchor_id: "anchor-lock".into(),
        d_fence_generation: 1,
        i_permission_epoch: 1,
        d_commit_cursor: 1,
    };

    // Simulate a leftover empty .lock file from a SIGKILL'd process.
    fs::write(&lock_file_path, b"").unwrap();
    SqliteMemoryStorage::write_authenticated_anti_rollback_anchor(&anchor_path, &anchor1, &key)
        .expect("stale .lock file must not permanently block anchor writes");

    // Holding an active OS advisory lock on .lock must reject concurrent writers.
    let held_lock = OpenOptions::new()
        .read(true)
        .write(true)
        .create(true)
        .truncate(false)
        .open(&lock_file_path)
        .unwrap();
    held_lock.try_lock().unwrap();

    let anchor2 = AntiRollbackAnchor {
        anchor_id: "anchor-lock".into(),
        d_fence_generation: 2,
        i_permission_epoch: 1,
        d_commit_cursor: 2,
    };
    assert_eq!(
        SqliteMemoryStorage::write_authenticated_anti_rollback_anchor(&anchor_path, &anchor2, &key),
        Err(StorageError::TransactionUnavailable)
    );

    drop(held_lock);
    SqliteMemoryStorage::write_authenticated_anti_rollback_anchor(&anchor_path, &anchor2, &key)
        .expect("releasing active lock restores anchor writes");

    cleanup_sqlite(&anchor_path);
}

#[test]
fn cannot_downgrade_required_domain_while_cleanup_pending() {
    let db_path = temp_path("downgrade-main", "sqlite");
    let vec_path = temp_path("downgrade-vec", "sqlite");
    let canary = "CANARY_DOWNGRADE_GUARD_111";

    let mut store = SqliteMemoryStorage::open(&db_path).expect("open main store");
    store
        .register_forget_storage_domain("vec-guard", ForgetDomainKind::VectorIndex, true)
        .expect("register required domain");
    seed_memory_with_fts(&mut store, "m-dg", "v-dg", canary);
    seed_vector_shard(&vec_path, "m-dg", canary);
    store
        .forget_t1(&id("m-dg"), "erasure", &[scope()])
        .expect("forget_t1");

    assert_eq!(
        store.register_forget_storage_domain("vec-guard", ForgetDomainKind::VectorIndex, false),
        Err(StorageError::PublicationStateConflict)
    );

    let mut vec_participant = SqliteVectorIndexFileParticipant::new("vec-guard", &vec_path);
    let outcome = store
        .forget_t2_with_participants(&id("m-dg"), canary.as_bytes(), &mut [&mut vec_participant])
        .expect("forget_t2");
    assert_eq!(outcome.cleanup_state, "done");

    store
        .register_forget_storage_domain("vec-guard", ForgetDomainKind::VectorIndex, false)
        .expect("downgrade allowed once no cleanup is pending");

    drop(store);
    cleanup_sqlite(&db_path);
    cleanup_sqlite(&vec_path);
}

#[test]
fn phase2_crash_resume_enforces_required_participants_and_fenced_blocks_core_storage() {
    let live_db = temp_path("phase2-live", "sqlite");
    let backup_db = temp_path("phase2-backup", "sqlite");
    let vec_path = temp_path("phase2-vec", "sqlite");
    let anchor_path = temp_path("phase2-anchor", "anchor");
    let key = AnchorAuthKey::new([0x66; 32]).unwrap();

    {
        let conn = Connection::open(&backup_db).unwrap();
        SqliteMemoryStorage::init_restore_anchor_schema(&conn).unwrap();
    }
    {
        let mut src = SqliteMemoryStorage::open(&backup_db).unwrap();
        src.register_forget_storage_domain("vec-crash-shard", ForgetDomainKind::VectorIndex, true)
            .unwrap();
        seed_memory_with_fts(&mut src, "m-crash", "v-crash", "crash_token");
        seed_vector_shard(&vec_path, "m-crash", "v-crash");
    }
    {
        let conn = Connection::open(&backup_db).unwrap();
        conn.execute(
            "UPDATE canonical_authority_watermarks
             SET max_d_fence_generation = 1, max_i_permission_epoch = 1
             WHERE singleton = 1",
            [],
        )
        .unwrap();
        conn.execute(
            "UPDATE canonical_commit_authority SET max_d_commit_cursor = 1 WHERE singleton = 1",
            [],
        )
        .unwrap();
    }
    {
        let mut src = SqliteMemoryStorage::open(&backup_db).unwrap();
        let anchor = AntiRollbackAnchor {
            anchor_id: "anchor-phase2".into(),
            d_fence_generation: 1,
            i_permission_epoch: 1,
            d_commit_cursor: 1,
        };
        src.bind_restore_anchor(&anchor).unwrap();
        SqliteMemoryStorage::write_authenticated_anti_rollback_anchor(&anchor_path, &anchor, &key)
            .unwrap();
    }
    {
        let conn = Connection::open(&live_db).unwrap();
        SqliteMemoryStorage::init_restore_anchor_schema(&conn).unwrap();
    }

    let mut live = SqliteMemoryStorage::open(&live_db).unwrap();
    let err = live
        .restore_backup_with_authenticated_gate(&backup_db, &anchor_path, &key)
        .expect_err("missing required participant fails in Phase 2");
    assert_eq!(err, StorageError::TransactionUnavailable);
    assert_eq!(
        live.restore_gate_phase().unwrap(),
        RestoreGatePhase::RestoreFenced
    );

    // Core storage reads/writes and domain registration are blocked while RestoreFenced.
    assert_eq!(
        live.read_memory(&id("m-crash"), &[scope()]),
        Err(StorageError::PublicationStateConflict)
    );
    assert_eq!(
        live.create_memory(memory("m-blocked-create"), &[scope()]),
        Err(StorageError::PublicationStateConflict)
    );
    assert_eq!(
        live.register_forget_storage_domain("blocked-domain", ForgetDomainKind::Custom, false),
        Err(StorageError::PublicationStateConflict)
    );
    drop(live);

    // Simulate crash after Phase 2 persisted ParticipantsReconciled.
    {
        let conn = Connection::open(&live_db).unwrap();
        conn.execute(
            "UPDATE restore_gate_state SET state = 'ParticipantsReconciled' WHERE singleton = 1",
            [],
        )
        .unwrap();
    }

    let mut live = SqliteMemoryStorage::open(&live_db).unwrap();
    assert_eq!(
        live.restore_gate_phase().unwrap(),
        RestoreGatePhase::ParticipantsReconciled
    );
    // Resuming from ParticipantsReconciled without required participants MUST fail closed.
    assert_eq!(
        live.resume_fenced_restore(&anchor_path, &key, &mut []),
        Err(StorageError::TransactionUnavailable)
    );
    assert_eq!(
        live.restore_gate_phase().unwrap(),
        RestoreGatePhase::ParticipantsReconciled
    );

    let mut vec_participant =
        SqliteVectorIndexRestoreParticipant::new("vec-crash-shard", &vec_path);
    let outcome = live
        .resume_fenced_restore(&anchor_path, &key, &mut [&mut vec_participant])
        .expect("resume succeeds with required participant");
    assert_eq!(outcome, RestoreOutcome::Activated);
    assert!(live
        .read_memory(&id("m-crash"), &[scope()])
        .unwrap()
        .is_some());

    drop(live);
    cleanup_sqlite(&live_db);
    cleanup_sqlite(&backup_db);
    cleanup_sqlite(&vec_path);
    cleanup_sqlite(&anchor_path);
}

#[test]
fn version_level_forget_fence_replays_fts5_and_vector_shard_and_corrupt_shard_fails_closed() {
    let live_db = temp_path("ver-replay-live", "sqlite");
    let backup_db = temp_path("ver-replay-backup", "sqlite");
    let vec_path = temp_path("ver-replay-vec", "sqlite");
    let corrupt_vec_path = temp_path("ver-replay-corrupt-vec", "sqlite");
    let anchor_path = temp_path("ver-replay-anchor", "anchor");
    let key = AnchorAuthKey::new([0x88; 32]).unwrap();

    // Create a corrupt vector shard SQLite file missing `vector_documents`.
    {
        let conn = Connection::open(&corrupt_vec_path).unwrap();
        conn.execute_batch("CREATE TABLE unrelated (id INTEGER PRIMARY KEY);")
            .unwrap();
    }
    let mut corrupt_forget_participant =
        SqliteVectorIndexFileParticipant::new("vec-ver-shard", &corrupt_vec_path);
    assert_eq!(
        corrupt_forget_participant.purge_and_verify(&ForgetDomainPurgeRequest {
            memory_id: &id("m-ver"),
            fence_sequence: 1,
            canary: b"secret_v2",
        }),
        Err(StorageError::InvalidSchema)
    );

    {
        let conn = Connection::open(&backup_db).unwrap();
        SqliteMemoryStorage::init_restore_anchor_schema(&conn).unwrap();
    }
    {
        let mut src = SqliteMemoryStorage::open(&backup_db).unwrap();
        src.register_forget_storage_domain("vec-ver-shard", ForgetDomainKind::VectorIndex, true)
            .unwrap();
        seed_memory_with_fts(&mut src, "m-ver", "v-keep", "keep_text_alpha");
        let mut v2 = version("m-ver", "v-fenced", "secret_v2_beta");
        v2.version_number = 2;
        v2.parent_version_id = Some(id("v-keep"));
        src.commit_version(
            CommitRequest {
                memory_id: id("m-ver"),
                expected_current_version: Some(id("v-keep")),
                new_version: v2,
                idempotency_key: "op-v-fenced".into(),
                request_digest: "req-v-fenced".into(),
            },
            &[scope()],
        )
        .unwrap();
        src.upsert_fts5_entry("m-ver", "v-fenced", "secret_v2_beta", &[scope()])
            .unwrap();
        seed_vector_shard_in_partition(&vec_path, "partition-a", "m-ver", "v-keep");
        seed_vector_shard_in_partition(&vec_path, "partition-b", "m-ver", "v-fenced");
    }

    // Record a Version-level authoritative fence on v-fenced without scrubbing FTS5/vector shard.
    {
        let conn = Connection::open(&backup_db).unwrap();
        SqliteDAuthority
            .advance_fence_for_target(
                &conn,
                &AdvanceFenceRequest {
                    target_kind: CanonicalFenceTargetKind::Version,
                    target_id: id("v-fenced"),
                    memory_id: id("m-ver"),
                    reason_digest: "version-erasure".into(),
                },
            )
            .unwrap();
        conn.execute(
            "UPDATE canonical_authority_watermarks SET max_i_permission_epoch = 1 WHERE singleton = 1",
            [],
        )
        .unwrap();
        conn.execute(
            "UPDATE canonical_commit_authority SET max_d_commit_cursor = 2 WHERE singleton = 1",
            [],
        )
        .unwrap();
    }
    {
        let mut src = SqliteMemoryStorage::open(&backup_db).unwrap();
        let anchor = AntiRollbackAnchor {
            anchor_id: "anchor-ver-replay".into(),
            d_fence_generation: 1,
            i_permission_epoch: 1,
            d_commit_cursor: 2,
        };
        src.bind_restore_anchor(&anchor).unwrap();
        SqliteMemoryStorage::write_authenticated_anti_rollback_anchor(&anchor_path, &anchor, &key)
            .unwrap();
    }
    {
        let conn = Connection::open(&live_db).unwrap();
        SqliteMemoryStorage::init_restore_anchor_schema(&conn).unwrap();
    }

    let mut live = SqliteMemoryStorage::open(&live_db).unwrap();
    // Corrupt vector shard missing `vector_documents` must fail closed in Phase 3.
    let mut corrupt_restore =
        SqliteVectorIndexRestoreParticipant::new("vec-ver-shard", &corrupt_vec_path);
    let err = live
        .restore_backup_with_authenticated_gate_and_participants(
            &backup_db,
            &anchor_path,
            &key,
            &mut [&mut corrupt_restore],
        )
        .expect_err("corrupt vector shard must fail closed");
    assert_eq!(err, StorageError::InvalidSchema);
    assert_ne!(live.restore_gate_phase().unwrap(), RestoreGatePhase::Active);

    // Resume with healthy vector shard participant.
    let mut healthy_restore = SqliteVectorIndexRestoreParticipant::new("vec-ver-shard", &vec_path);
    let outcome = live
        .resume_fenced_restore(&anchor_path, &key, &mut [&mut healthy_restore])
        .expect("resume with healthy vector shard");
    assert_eq!(outcome, RestoreOutcome::Activated);
    drop(live);

    // Verify main DB FTS5 and vector shard erased v-fenced while keeping v-keep.
    let main_conn = Connection::open(&live_db).unwrap();
    let fts_fenced: i64 = main_conn
        .query_row(
            "SELECT COUNT(*) FROM fts5_documents WHERE memory_id = 'm-ver' AND version_id = 'v-fenced'",
            [],
            |row| row.get(0),
        )
        .unwrap();
    let fts_keep: i64 = main_conn
        .query_row(
            "SELECT COUNT(*) FROM fts5_documents WHERE memory_id = 'm-ver' AND version_id = 'v-keep'",
            [],
            |row| row.get(0),
        )
        .unwrap();
    assert_eq!(fts_fenced, 0);
    assert_eq!(fts_keep, 1);

    let vec_conn = Connection::open(&vec_path).unwrap();
    let vec_fenced: i64 = vec_conn
        .query_row(
            "SELECT COUNT(*) FROM vector_documents WHERE memory_id = 'm-ver' AND version_id = 'v-fenced'",
            [],
            |row| row.get(0),
        )
        .unwrap();
    let vec_keep: i64 = vec_conn
        .query_row(
            "SELECT COUNT(*) FROM vector_documents WHERE memory_id = 'm-ver' AND version_id = 'v-keep'",
            [],
            |row| row.get(0),
        )
        .unwrap();
    assert_eq!(vec_fenced, 0);
    assert_eq!(vec_keep, 1);

    cleanup_sqlite(&live_db);
    cleanup_sqlite(&backup_db);
    cleanup_sqlite(&vec_path);
    cleanup_sqlite(&corrupt_vec_path);
    cleanup_sqlite(&anchor_path);
}
