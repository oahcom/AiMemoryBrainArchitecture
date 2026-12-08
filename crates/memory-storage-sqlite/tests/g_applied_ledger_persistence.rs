use std::path::PathBuf;
use std::sync::{Arc, Barrier};
use std::thread;
use std::time::{SystemTime, UNIX_EPOCH};

use memory_domain::{ActorRef, FactRevisionRef, OpaqueId, ScopeKind, ScopeRef, TimeValue};
use memory_storage::{
    AppliedDecisionCommit, AppliedLedgerStore, AppliedPersistOutcome, AppliedUnresolvedCommit,
    AppliedUseStatus,
};
use memory_storage_sqlite::context_version_store::{
    ContextVersionStoreError, ImmutableContextVersion, PinnedTruthRef, SqliteContextVersionStore,
};
use sha2::{Digest, Sha256};

const EVIDENCE_DOMAIN_SEPARATOR: &[u8] = b"AIMBA-G-APPLIED-EVIDENCE-v1\0";

fn temp_db_path(label: &str) -> PathBuf {
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .expect("system clock after epoch")
        .as_nanos();
    std::env::temp_dir().join(format!(
        "aimba_g_applied_{label}_{}_{nanos}.sqlite",
        std::process::id()
    ))
}

fn id(raw: &str) -> OpaqueId {
    OpaqueId::new(raw).expect("valid opaque id")
}

fn scope(raw: &str) -> ScopeRef {
    ScopeRef {
        scope_kind: ScopeKind::User,
        scope_id: id(raw),
        namespace_key: format!("user:{raw}"),
    }
}

fn hex64(ch: char) -> String {
    std::iter::repeat_n(ch, 64).collect()
}

fn compute_evidence_digest(canonical_json: &str) -> String {
    let mut hasher = Sha256::new();
    hasher.update(EVIDENCE_DOMAIN_SEPARATOR);
    hasher.update(canonical_json.as_bytes());
    let digest = hasher.finalize();
    let mut hex = String::with_capacity(64);
    for byte in digest {
        use std::fmt::Write;
        let _ = write!(&mut hex, "{byte:02x}");
    }
    hex
}

fn sample_context_version(
    context_id: &str,
    version_id: &str,
    fact_ref: &str,
) -> ImmutableContextVersion {
    ImmutableContextVersion {
        context_version_id: id(version_id),
        context_id: id(context_id),
        canonical_commit_id: id("commit-1"),
        sequence: 1,
        parent_version_id: None,
        canonical_commit_cursor: 10,
        forget_fence_cursor: 0,
        permission_epoch: 1,
        scope_refs: vec![scope("ws-1")],
        actor_ref: ActorRef::new("owner-g").unwrap(),
        committed_at: TimeValue::Instant("2026-12-08T00:00:00Z".to_string()),
        pinned_truths: vec![PinnedTruthRef {
            fact_revision_ref: Some(FactRevisionRef::new(fact_ref).unwrap()),
            claim_revision_ref: None,
            conflict_set_id: None,
            conflict_set_version: None,
            scope: scope("ws-1"),
        }],
    }
}

fn sample_commit(
    identity_key: String,
    context_id: &str,
    version_id: &str,
    c_record_ref: &str,
    namespace: &str,
    high_water: u64,
) -> AppliedDecisionCommit {
    let proof_ref = "d-proof-1";
    let proof_digest = "0123456789abcdef0123456789abcdef";
    let canonical_evidence_json = format!(
        "{{\"c_outcome\":\"HANDOFF_ACCEPTED\",\"c_outcome_record_ref\":\"{c_record_ref}\",\"extra_evidence\":{{}},\"forget_fence\":{{\"forget_fence_currentness_proof_digest\":\"{proof_digest}\",\"forget_fence_currentness_proof_ref\":\"{proof_ref}\",\"forget_fence_generation_high_water\":{high_water},\"forget_fence_namespace_ref\":\"{namespace}\"}},\"gates\":{{\"c_outcome_authenticated\":true,\"coc_terminal_proof_valid\":true,\"d_forget_fence_clear\":true,\"g_context_delivery_current\":true,\"h_evidence_authenticated\":true,\"i_authorization_current\":true,\"storage_terminal_resolution_valid\":true}},\"h_evidence_ref\":\"h-ev-1\",\"permission_epoch\":1}}"
    );
    let evidence_digest = compute_evidence_digest(&canonical_evidence_json);
    AppliedDecisionCommit {
        identity_key,
        context_id: context_id.to_string(),
        context_version_id: version_id.to_string(),
        evidence_digest,
        canonical_evidence_json,
        forget_fence_currentness_proof_ref: proof_ref.to_string(),
        forget_fence_currentness_proof_digest: proof_digest.to_string(),
        forget_fence_namespace_ref: namespace.to_string(),
        forget_fence_generation_high_water: high_water,
    }
}

#[test]
fn full_applied_commits_and_survives_restart_idempotent_replay() {
    let path = temp_db_path("restart_replay");
    let commit = sample_commit(hex64('a'), "ctx-1", "cv-1", "c-rec-1", "ns:ws-1", 0);

    let first_receipt = {
        let mut store = SqliteContextVersionStore::open(&path).unwrap();
        store
            .commit_version(&sample_context_version("ctx-1", "cv-1", "fact-1"))
            .unwrap();
        match store
            .commit_applied_decision(&commit, "ns:ws-1", "2026-12-08T00:00:01Z")
            .unwrap()
        {
            AppliedPersistOutcome::Committed(r) => r,
            other => panic!("expected Committed, got {other:?}"),
        }
    };

    let mut restarted = SqliteContextVersionStore::open(&path).unwrap();
    let loaded = restarted
        .read_applied_receipt(&commit.identity_key)
        .unwrap()
        .expect("persisted receipt must survive restart");
    assert_eq!(loaded, first_receipt);
    assert_eq!(loaded.use_status, AppliedUseStatus::Current);

    let replay = restarted
        .commit_applied_decision(&commit, "ns:ws-1", "2026-12-08T00:00:02Z")
        .unwrap();
    assert_eq!(
        replay,
        AppliedPersistOutcome::IdempotentReplay(first_receipt)
    );

    let _ = std::fs::remove_file(&path);
}

#[test]
fn same_identity_changed_evidence_quarantines_conflict_without_overwriting_original() {
    let path = temp_db_path("conflict_quarantine");
    let mut store = SqliteContextVersionStore::open(&path).unwrap();
    store
        .commit_version(&sample_context_version("ctx-1", "cv-1", "fact-1"))
        .unwrap();

    let first = sample_commit(hex64('b'), "ctx-1", "cv-1", "c-rec-1", "ns:ws-1", 0);
    let committed = match store
        .commit_applied_decision(&first, "ns:ws-1", "2026-12-08T00:00:01Z")
        .unwrap()
    {
        AppliedPersistOutcome::Committed(r) => r,
        other => panic!("expected Committed, got {other:?}"),
    };

    let conflicting = sample_commit(
        hex64('b'),
        "ctx-1",
        "cv-1",
        "c-rec-2-tampered",
        "ns:ws-1",
        0,
    );
    let outcome = store
        .commit_applied_decision(&conflicting, "ns:ws-1", "2026-12-08T00:00:02Z")
        .unwrap();
    match outcome {
        AppliedPersistOutcome::Conflict(conflict) => {
            assert_eq!(conflict.record_id, committed.record_id);
            assert_eq!(conflict.original_evidence_digest, committed.evidence_digest);
            assert_eq!(
                conflict.conflicting_evidence_digest,
                conflicting.evidence_digest
            );
        }
        other => panic!("expected Conflict, got {other:?}"),
    }

    drop(store);
    let reopened = SqliteContextVersionStore::open(&path).unwrap();
    let stored = reopened
        .read_applied_receipt(&first.identity_key)
        .unwrap()
        .unwrap();
    assert_eq!(stored, committed);
    assert_eq!(reopened.conflict_count(&first.identity_key).unwrap(), 1);

    let _ = std::fs::remove_file(&path);
}

#[test]
fn non_accepted_and_unknown_outcomes_persist_as_unresolved_and_never_promote() {
    let path = temp_db_path("unknown_unresolved");
    let mut store = SqliteContextVersionStore::open(&path).unwrap();
    store
        .commit_version(&sample_context_version("ctx-1", "cv-1", "fact-1"))
        .unwrap();

    let cases = [
        (hex64('1'), "UNKNOWN"),
        (hex64('2'), "IN_DOUBT"),
        (hex64('3'), "HANDOFF_REJECTED"),
        (hex64('4'), "NOT_INVOKED"),
    ];
    for (key, outcome_kind) in &cases {
        let unresolved = AppliedUnresolvedCommit {
            identity_key: key.clone(),
            outcome_kind: (*outcome_kind).to_string(),
            block_reason: format!("c_outcome={outcome_kind}"),
            evidence_digest: hex64('e'),
            record_json: format!("{{\"outcome\":\"{outcome_kind}\"}}"),
        };
        store
            .record_unresolved_outcome(&unresolved, "2026-12-08T00:00:01Z")
            .unwrap();
        assert!(store.read_applied_receipt(key).unwrap().is_none());
    }

    // Conflicting digest for an existing unresolved key is quarantined without overwriting.
    let conflicting_unresolved = AppliedUnresolvedCommit {
        identity_key: cases[0].0.clone(),
        outcome_kind: "IN_DOUBT".to_string(),
        block_reason: "c_outcome=IN_DOUBT".to_string(),
        evidence_digest: hex64('f'),
        record_json: "{\"outcome\":\"IN_DOUBT\"}".to_string(),
    };
    assert_eq!(
        store
            .record_unresolved_outcome(&conflicting_unresolved, "2026-12-08T00:00:02Z")
            .unwrap_err(),
        ContextVersionStoreError::AlreadyExists
    );
    assert_eq!(store.conflict_count(&cases[0].0).unwrap(), 1);

    drop(store);
    let reopened = SqliteContextVersionStore::open(&path).unwrap();
    let persisted = reopened
        .read_unresolved_outcome(&cases[0].0)
        .unwrap()
        .expect("UNKNOWN must be durably persisted");
    assert_eq!(persisted.outcome_kind, "UNKNOWN");
    assert!(reopened
        .read_applied_receipt(&cases[0].0)
        .unwrap()
        .is_none());

    let _ = std::fs::remove_file(&path);
}

#[test]
fn forget_fence_before_applied_blocks_commit_atomically() {
    let mut store = SqliteContextVersionStore::in_memory().unwrap();
    store
        .commit_version(&sample_context_version("ctx-1", "cv-1", "fact-1"))
        .unwrap();
    store
        .record_forget_fence("FactRevision", "fact-1", 5)
        .unwrap();

    let commit = sample_commit(hex64('c'), "ctx-1", "cv-1", "c-rec-1", "ns:ws-1", 5);
    let outcome = store
        .commit_applied_decision(&commit, "ns:ws-1", "2026-12-08T00:00:01Z")
        .unwrap();
    assert_eq!(outcome, AppliedPersistOutcome::BlockedByForgottenReference);
    assert!(store
        .read_applied_receipt(&commit.identity_key)
        .unwrap()
        .is_none());
}

#[test]
fn forget_after_applied_preserves_history_and_invalidates_current_use_without_resurrection() {
    let path = temp_db_path("forget_after_applied");
    let mut store = SqliteContextVersionStore::open(&path).unwrap();
    store
        .commit_version(&sample_context_version("ctx-1", "cv-1", "fact-1"))
        .unwrap();

    let commit = sample_commit(hex64('d'), "ctx-1", "cv-1", "c-rec-1", "ns:ws-1", 0);
    let committed = match store
        .commit_applied_decision(&commit, "ns:ws-1", "2026-12-08T00:00:01Z")
        .unwrap()
    {
        AppliedPersistOutcome::Committed(r) => r,
        other => panic!("expected Committed, got {other:?}"),
    };
    assert_eq!(committed.use_status, AppliedUseStatus::Current);

    store
        .record_forget_fence("FactRevision", "fact-1", 42)
        .unwrap();

    let after_forget = store
        .read_applied_receipt(&commit.identity_key)
        .unwrap()
        .expect("historical Applied record must remain readable");
    assert_eq!(after_forget.record_id, committed.record_id);
    assert_eq!(after_forget.evidence_digest, committed.evidence_digest);
    assert_eq!(
        after_forget.use_status,
        AppliedUseStatus::InvalidatedForCurrentUse {
            invalidated_by_fence_cursor: 42
        }
    );

    let replay = store
        .commit_applied_decision(&commit, "ns:ws-1", "2026-12-08T00:00:05Z")
        .unwrap();
    assert_eq!(
        replay,
        AppliedPersistOutcome::IdempotentReplay(after_forget)
    );

    let _ = std::fs::remove_file(&path);
}

#[test]
fn stale_high_water_namespace_mismatch_and_missing_version_fail_closed() {
    let mut store = SqliteContextVersionStore::in_memory().unwrap();
    store
        .commit_version(&sample_context_version("ctx-1", "cv-1", "fact-1"))
        .unwrap();
    store
        .record_forget_fence("FactRevision", "fact-other", 20)
        .unwrap();

    let stale = sample_commit(hex64('5'), "ctx-1", "cv-1", "c-rec-1", "ns:ws-1", 10);
    assert_eq!(
        store
            .commit_applied_decision(&stale, "ns:ws-1", "2026-12-08T00:00:01Z")
            .unwrap(),
        AppliedPersistOutcome::BlockedByForgetFence {
            observed_cursor: 20,
            claimed_high_water: 10,
        }
    );

    let wrong_ns = sample_commit(hex64('6'), "ctx-1", "cv-1", "c-rec-1", "ns:other", 20);
    assert_eq!(
        store
            .commit_applied_decision(&wrong_ns, "ns:ws-1", "2026-12-08T00:00:01Z")
            .unwrap(),
        AppliedPersistOutcome::BlockedByFenceNamespaceMismatch {
            expected_namespace: "ns:ws-1".to_string(),
            observed_namespace: "ns:other".to_string(),
        }
    );

    let missing_cv = sample_commit(hex64('7'), "ctx-1", "cv-missing", "c-rec-1", "ns:ws-1", 20);
    assert_eq!(
        store
            .commit_applied_decision(&missing_cv, "ns:ws-1", "2026-12-08T00:00:01Z")
            .unwrap(),
        AppliedPersistOutcome::BlockedByContextVersionNotFound
    );
}

#[test]
fn concurrent_forget_and_applied_threads_linearize_without_toctou() {
    for round in 0..20 {
        let path = temp_db_path(&format!("race_{round}"));
        {
            let mut init = SqliteContextVersionStore::open(&path).unwrap();
            init.commit_version(&sample_context_version("ctx-race", "cv-race", "fact-race"))
                .unwrap();
        }

        let key = format!("{round:064x}");
        let commit = sample_commit(key.clone(), "ctx-race", "cv-race", "c-race", "ns:race", 0);

        let barrier = Arc::new(Barrier::new(2));
        let p1 = path.clone();
        let b1 = Arc::clone(&barrier);
        let t_apply = thread::spawn(move || {
            let mut store = SqliteContextVersionStore::open(&p1).unwrap();
            b1.wait();
            store
                .commit_applied_decision(&commit, "ns:race", "2026-12-08T00:00:01Z")
                .unwrap()
        });

        let p2 = path.clone();
        let b2 = Arc::clone(&barrier);
        let t_forget = thread::spawn(move || {
            let mut store = SqliteContextVersionStore::open(&p2).unwrap();
            b2.wait();
            store
                .record_forget_fence("FactRevision", "fact-race", 100)
                .unwrap();
        });

        let apply_outcome = t_apply.join().expect("apply thread");
        t_forget.join().expect("forget thread");

        let verifier = SqliteContextVersionStore::open(&path).unwrap();
        let final_receipt = verifier.read_applied_receipt(&key).unwrap();

        match apply_outcome {
            AppliedPersistOutcome::BlockedByForgottenReference
            | AppliedPersistOutcome::BlockedByForgetFence { .. } => {
                assert!(
                    final_receipt.is_none(),
                    "round {round}: blocked apply must leave no persisted receipt"
                );
            }
            AppliedPersistOutcome::Committed(receipt) => {
                let final_receipt = final_receipt.expect("historical receipt must exist");
                assert_eq!(final_receipt.record_id, receipt.record_id);
                assert_eq!(
                    final_receipt.use_status,
                    AppliedUseStatus::InvalidatedForCurrentUse {
                        invalidated_by_fence_cursor: 100
                    },
                    "round {round}: post-forget receipt must NEVER remain Current"
                );
            }
            other => panic!("round {round}: unexpected outcome {other:?}"),
        }

        let _ = std::fs::remove_file(&path);
    }
}

#[test]
fn future_high_water_fails_closed_strictly() {
    let mut store = SqliteContextVersionStore::in_memory().unwrap();
    store
        .commit_version(&sample_context_version("ctx-1", "cv-1", "fact-1"))
        .unwrap();
    store
        .record_forget_fence("FactRevision", "fact-other", 10)
        .unwrap();

    let future = sample_commit(hex64('8'), "ctx-1", "cv-1", "c-rec-1", "ns:ws-1", 99);
    assert_eq!(
        store
            .commit_applied_decision(&future, "ns:ws-1", "2026-12-08T00:00:01Z")
            .unwrap(),
        AppliedPersistOutcome::BlockedByForgetFence {
            observed_cursor: 10,
            claimed_high_water: 99,
        }
    );
    assert!(store
        .read_applied_receipt(&future.identity_key)
        .unwrap()
        .is_none());
}

#[test]
fn uppercase_hex_keys_normalize_symmetrically_across_reads_and_writes() {
    let mut store = SqliteContextVersionStore::in_memory().unwrap();
    store
        .commit_version(&sample_context_version("ctx-1", "cv-1", "fact-1"))
        .unwrap();

    let upper_key = hex64('A');
    let lower_key = hex64('a');
    let mut commit = sample_commit(upper_key.clone(), "ctx-1", "cv-1", "c-rec-1", "ns:ws-1", 0);
    commit.evidence_digest = commit.evidence_digest.to_ascii_uppercase();
    let receipt = match store
        .commit_applied_decision(&commit, "ns:ws-1", "2026-12-08T00:00:01Z")
        .unwrap()
    {
        AppliedPersistOutcome::Committed(r) => r,
        other => panic!("expected Committed, got {other:?}"),
    };
    assert_eq!(receipt.identity_key, lower_key);
    assert_eq!(
        store.read_applied_receipt(&upper_key).unwrap(),
        Some(receipt.clone())
    );
    assert_eq!(
        store.read_applied_receipt(&lower_key).unwrap(),
        Some(receipt)
    );
    assert_eq!(store.conflict_count(&upper_key).unwrap(), 0);
}

#[test]
fn committed_and_unresolved_tables_are_mutually_exclusive() {
    let mut store = SqliteContextVersionStore::in_memory().unwrap();
    store
        .commit_version(&sample_context_version("ctx-1", "cv-1", "fact-1"))
        .unwrap();

    let key = hex64('9');
    let unresolved = AppliedUnresolvedCommit {
        identity_key: key.clone(),
        outcome_kind: "UNKNOWN".to_string(),
        block_reason: "c_outcome=UNKNOWN".to_string(),
        evidence_digest: hex64('e'),
        record_json: "{\"outcome\":\"UNKNOWN\"}".to_string(),
    };
    store
        .record_unresolved_outcome(&unresolved, "2026-12-08T00:00:01Z")
        .unwrap();
    assert!(store.read_unresolved_outcome(&key).unwrap().is_some());

    let commit = sample_commit(key.clone(), "ctx-1", "cv-1", "c-rec-1", "ns:ws-1", 0);
    assert!(matches!(
        store
            .commit_applied_decision(&commit, "ns:ws-1", "2026-12-08T00:00:02Z")
            .unwrap(),
        AppliedPersistOutcome::Committed(_)
    ));
    assert!(store.read_unresolved_outcome(&key).unwrap().is_none());

    let err = store
        .record_unresolved_outcome(&unresolved, "2026-12-08T00:00:03Z")
        .unwrap_err();
    assert_eq!(err, ContextVersionStoreError::AlreadyExists);
}

#[test]
fn wrong_namespace_cannot_probe_receipt_or_pollute_conflicts_for_existing_key() {
    let mut store = SqliteContextVersionStore::in_memory().unwrap();
    store
        .commit_version(&sample_context_version("ctx-1", "cv-1", "fact-1"))
        .unwrap();

    let key = hex64('7');
    let legit = sample_commit(key.clone(), "ctx-1", "cv-1", "c-rec-1", "ns:ws-1", 0);
    assert!(matches!(
        store
            .commit_applied_decision(&legit, "ns:ws-1", "2026-12-08T00:00:01Z")
            .unwrap(),
        AppliedPersistOutcome::Committed(_)
    ));

    let probe = sample_commit(key.clone(), "ctx-1", "cv-1", "c-rec-2", "ns:attacker", 0);
    assert_eq!(
        store
            .commit_applied_decision(&probe, "ns:ws-1", "2026-12-08T00:00:02Z")
            .unwrap(),
        AppliedPersistOutcome::BlockedByFenceNamespaceMismatch {
            expected_namespace: "ns:ws-1".to_string(),
            observed_namespace: "ns:attacker".to_string(),
        }
    );
    assert_eq!(store.conflict_count(&key).unwrap(), 0);
}

#[test]
fn forged_digest_non_accepted_or_failed_gate_rejected_by_storage_boundary() {
    let mut store = SqliteContextVersionStore::in_memory().unwrap();
    store
        .commit_version(&sample_context_version("ctx-1", "cv-1", "fact-1"))
        .unwrap();

    // 1. Forged evidence_digest (does not match canonical_evidence_json)
    let mut forged_digest = sample_commit(hex64('e'), "ctx-1", "cv-1", "c-rec-1", "ns:ws-1", 0);
    forged_digest.evidence_digest = hex64('0');
    assert!(matches!(
        store.commit_applied_decision(&forged_digest, "ns:ws-1", "2026-12-08T00:00:01Z"),
        Err(ContextVersionStoreError::CorruptedVersion(_))
    ));

    // 2. Non-HANDOFF_ACCEPTED c_outcome with matching digest is still rejected
    let mut bad_outcome = sample_commit(hex64('e'), "ctx-1", "cv-1", "c-rec-1", "ns:ws-1", 0);
    bad_outcome.canonical_evidence_json = bad_outcome
        .canonical_evidence_json
        .replace("HANDOFF_ACCEPTED", "UNKNOWN");
    bad_outcome.evidence_digest = compute_evidence_digest(&bad_outcome.canonical_evidence_json);
    assert!(matches!(
        store.commit_applied_decision(&bad_outcome, "ns:ws-1", "2026-12-08T00:00:01Z"),
        Err(ContextVersionStoreError::CorruptedVersion(_))
    ));

    // 3. Single failed gate with matching digest is rejected
    let mut bad_gate = sample_commit(hex64('e'), "ctx-1", "cv-1", "c-rec-1", "ns:ws-1", 0);
    bad_gate.canonical_evidence_json = bad_gate.canonical_evidence_json.replace(
        "\"d_forget_fence_clear\":true",
        "\"d_forget_fence_clear\":false",
    );
    bad_gate.evidence_digest = compute_evidence_digest(&bad_gate.canonical_evidence_json);
    assert!(matches!(
        store.commit_applied_decision(&bad_gate, "ns:ws-1", "2026-12-08T00:00:01Z"),
        Err(ContextVersionStoreError::CorruptedVersion(_))
    ));

    assert!(store.read_applied_receipt(&hex64('e')).unwrap().is_none());
}
