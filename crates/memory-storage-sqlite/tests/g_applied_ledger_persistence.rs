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
    evidence_digest: String,
    namespace: &str,
    high_water: u64,
) -> AppliedDecisionCommit {
    AppliedDecisionCommit {
        identity_key,
        context_id: context_id.to_string(),
        context_version_id: version_id.to_string(),
        evidence_digest,
        canonical_evidence_json: format!("{{\"c_outcome\":\"HANDOFF_ACCEPTED\",\"hw\":{high_water}}}"),
        forget_fence_currentness_proof_ref: "d-proof-1".to_string(),
        forget_fence_currentness_proof_digest: "0123456789abcdef0123456789abcdef".to_string(),
        forget_fence_namespace_ref: namespace.to_string(),
        forget_fence_generation_high_water: high_water,
    }
}

#[test]
fn full_applied_commits_and_survives_restart_idempotent_replay() {
    let path = temp_db_path("restart_replay");
    let commit = sample_commit(hex64('a'), "ctx-1", "cv-1", hex64('1'), "ns:ws-1", 0);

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

    // Simulate process restart by opening a fresh store handle on the same file.
    let mut restarted = SqliteContextVersionStore::open(&path).unwrap();
    let loaded = restarted
        .read_applied_receipt(&commit.identity_key)
        .unwrap()
        .expect("persisted receipt must survive restart");
    assert_eq!(loaded, first_receipt);
    assert_eq!(loaded.use_status, AppliedUseStatus::Current);

    // Same identity + same evidence digest replays idempotently with original record_id.
    let replay = restarted
        .commit_applied_decision(&commit, "ns:ws-1", "2026-12-08T00:00:02Z")
        .unwrap();
    assert_eq!(replay, AppliedPersistOutcome::IdempotentReplay(first_receipt));

    let _ = std::fs::remove_file(&path);
}

#[test]
fn same_identity_changed_evidence_quarantines_conflict_without_overwriting_original() {
    let path = temp_db_path("conflict_quarantine");
    let mut store = SqliteContextVersionStore::open(&path).unwrap();
    store
        .commit_version(&sample_context_version("ctx-1", "cv-1", "fact-1"))
        .unwrap();

    let first = sample_commit(hex64('b'), "ctx-1", "cv-1", hex64('1'), "ns:ws-1", 0);
    let committed = match store
        .commit_applied_decision(&first, "ns:ws-1", "2026-12-08T00:00:01Z")
        .unwrap()
    {
        AppliedPersistOutcome::Committed(r) => r,
        other => panic!("expected Committed, got {other:?}"),
    };

    let conflicting = sample_commit(hex64('b'), "ctx-1", "cv-1", hex64('2'), "ns:ws-1", 0);
    let outcome = store
        .commit_applied_decision(&conflicting, "ns:ws-1", "2026-12-08T00:00:02Z")
        .unwrap();
    match outcome {
        AppliedPersistOutcome::Conflict(conflict) => {
            assert_eq!(conflict.record_id, committed.record_id);
            assert_eq!(conflict.original_evidence_digest, committed.evidence_digest);
            assert_eq!(conflict.conflicting_evidence_digest, conflicting.evidence_digest);
        }
        other => panic!("expected Conflict, got {other:?}"),
    }

    // Original Applied row remains immutable and conflict count is 1 after restart.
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

    // Restart: unresolved records stay unresolved, never promoted to Applied.
    drop(store);
    let reopened = SqliteContextVersionStore::open(&path).unwrap();
    let persisted = reopened
        .read_unresolved_outcome(&cases[0].0)
        .unwrap()
        .expect("UNKNOWN must be durably persisted");
    assert_eq!(persisted.outcome_kind, "UNKNOWN");
    assert!(reopened.read_applied_receipt(&cases[0].0).unwrap().is_none());

    let _ = std::fs::remove_file(&path);
}

#[test]
fn forget_fence_before_applied_blocks_commit_atomically() {
    let mut store = SqliteContextVersionStore::in_memory().unwrap();
    store
        .commit_version(&sample_context_version("ctx-1", "cv-1", "fact-1"))
        .unwrap();
    store.record_forget_fence("FactRevision", "fact-1", 5).unwrap();

    let commit = sample_commit(hex64('c'), "ctx-1", "cv-1", hex64('1'), "ns:ws-1", 5);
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

    let commit = sample_commit(hex64('d'), "ctx-1", "cv-1", hex64('1'), "ns:ws-1", 0);
    let committed = match store
        .commit_applied_decision(&commit, "ns:ws-1", "2026-12-08T00:00:01Z")
        .unwrap()
    {
        AppliedPersistOutcome::Committed(r) => r,
        other => panic!("expected Committed, got {other:?}"),
    };
    assert_eq!(committed.use_status, AppliedUseStatus::Current);

    // Later effective Forget must preserve historical record_id/digest and mark InvalidatedForCurrentUse.
    store.record_forget_fence("FactRevision", "fact-1", 42).unwrap();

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

    // Replaying the same decision after Forget MUST NOT resurrect Current use_status.
    let replay = store
        .commit_applied_decision(&commit, "ns:ws-1", "2026-12-08T00:00:05Z")
        .unwrap();
    assert_eq!(replay, AppliedPersistOutcome::IdempotentReplay(after_forget));

    let _ = std::fs::remove_file(&path);
}

#[test]
fn stale_high_water_namespace_mismatch_and_missing_version_fail_closed() {
    let mut store = SqliteContextVersionStore::in_memory().unwrap();
    store
        .commit_version(&sample_context_version("ctx-1", "cv-1", "fact-1"))
        .unwrap();
    store.record_forget_fence("FactRevision", "fact-other", 20).unwrap();

    // 1. Stale high-water (10 < 20)
    let stale = sample_commit(hex64('5'), "ctx-1", "cv-1", hex64('1'), "ns:ws-1", 10);
    assert_eq!(
        store
            .commit_applied_decision(&stale, "ns:ws-1", "2026-12-08T00:00:01Z")
            .unwrap(),
        AppliedPersistOutcome::BlockedByForgetFence {
            observed_cursor: 20,
            claimed_high_water: 10,
        }
    );

    // 2. Namespace mismatch
    let wrong_ns = sample_commit(hex64('6'), "ctx-1", "cv-1", hex64('1'), "ns:other", 20);
    assert_eq!(
        store
            .commit_applied_decision(&wrong_ns, "ns:ws-1", "2026-12-08T00:00:01Z")
            .unwrap(),
        AppliedPersistOutcome::BlockedByFenceNamespaceMismatch {
            expected_namespace: "ns:ws-1".to_string(),
            observed_namespace: "ns:other".to_string(),
        }
    );

    // 3. Missing context version
    let missing_cv = sample_commit(hex64('7'), "ctx-1", "cv-missing", hex64('1'), "ns:ws-1", 20);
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
        let commit = sample_commit(key.clone(), "ctx-race", "cv-race", hex64('f'), "ns:race", 0);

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

    // Claiming a future/forged high-water (99 > 10) MUST fail closed.
    let future = sample_commit(hex64('8'), "ctx-1", "cv-1", hex64('1'), "ns:ws-1", 99);
    assert_eq!(
        store
            .commit_applied_decision(&future, "ns:ws-1", "2026-12-08T00:00:01Z")
            .unwrap(),
        AppliedPersistOutcome::BlockedByForgetFence {
            observed_cursor: 10,
            claimed_high_water: 99,
        }
    );
    assert!(store.read_applied_receipt(&future.identity_key).unwrap().is_none());
}

#[test]
fn uppercase_hex_keys_normalize_symmetrically_across_reads_and_writes() {
    let mut store = SqliteContextVersionStore::in_memory().unwrap();
    store
        .commit_version(&sample_context_version("ctx-1", "cv-1", "fact-1"))
        .unwrap();

    let upper_key = hex64('A');
    let lower_key = hex64('a');
    let commit = sample_commit(upper_key.clone(), "ctx-1", "cv-1", hex64('B'), "ns:ws-1", 0);
    let receipt = match store
        .commit_applied_decision(&commit, "ns:ws-1", "2026-12-08T00:00:01Z")
        .unwrap()
    {
        AppliedPersistOutcome::Committed(r) => r,
        other => panic!("expected Committed, got {other:?}"),
    };
    assert_eq!(receipt.identity_key, lower_key);
    assert_eq!(store.read_applied_receipt(&upper_key).unwrap(), Some(receipt.clone()));
    assert_eq!(store.read_applied_receipt(&lower_key).unwrap(), Some(receipt));
    assert_eq!(store.conflict_count(&upper_key).unwrap(), 0);
}

#[test]
fn committed_and_unresolved_tables_are_mutually_exclusive() {
    let mut store = SqliteContextVersionStore::in_memory().unwrap();
    store
        .commit_version(&sample_context_version("ctx-1", "cv-1", "fact-1"))
        .unwrap();

    let key = hex64('9');
    // 1. Record UNKNOWN first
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

    // 2. Subsequent valid Full Applied clears unresolved atomically
    let commit = sample_commit(key.clone(), "ctx-1", "cv-1", hex64('1'), "ns:ws-1", 0);
    assert!(matches!(
        store
            .commit_applied_decision(&commit, "ns:ws-1", "2026-12-08T00:00:02Z")
            .unwrap(),
        AppliedPersistOutcome::Committed(_)
    ));
    assert!(store.read_unresolved_outcome(&key).unwrap().is_none());

    // 3. Attempting to record unresolved for an already-committed key is rejected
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
    let legit = sample_commit(key.clone(), "ctx-1", "cv-1", hex64('1'), "ns:ws-1", 0);
    assert!(matches!(
        store
            .commit_applied_decision(&legit, "ns:ws-1", "2026-12-08T00:00:01Z")
            .unwrap(),
        AppliedPersistOutcome::Committed(_)
    ));

    // Wrong namespace with conflicting digest must be rejected BEFORE touching conflicts table.
    let probe = sample_commit(key.clone(), "ctx-1", "cv-1", hex64('2'), "ns:attacker", 0);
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
