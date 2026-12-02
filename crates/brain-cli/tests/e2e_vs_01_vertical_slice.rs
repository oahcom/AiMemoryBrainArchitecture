use agent_integration::{
    ApplyOutcome, ContextDeliveryAdapter, DeliveryPayload, InMemoryContextDeliveryAdapter,
};
use memory_context::{
    build_context, content_hash_for, ContextBudget, ContextCandidate, ContextIdentity, ContextTier,
};
use memory_domain::{
    Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef,
};
use memory_event_store::{EventClassification, EventEnvelope};
use memory_event_store_sqlite::{
    authoritative_fence::{
        AuthoritativeFenceError, AuthoritativeFenceProjection, AuthoritativeForgetFence,
        AuthorityRestoreGate, D_AUTHORITY_ISSUER,
    },
    PayloadEventStoreExt, SqliteEventStore,
};
use memory_storage::{CommitRequest, MemoryStorage, StorageError};
use memory_storage_sqlite::{
    AuthoritativeCanonicalFence, CanonicalAuthorityWatermarks, CanonicalFenceTargetKind,
    SqliteMemoryStorage,
};
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::{
    fs,
    path::PathBuf,
    process::{Command, Output},
    time::{SystemTime, UNIX_EPOCH},
};

fn temp_path(name: &str) -> PathBuf {
    let nonce = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .expect("system clock")
        .as_nanos();
    std::env::temp_dir().join(format!("{name}-{}-{nonce}.sqlite", std::process::id()))
}

fn opaque(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("valid opaque id")
}

fn scope(namespace_key: &str) -> ScopeRef {
    ScopeRef {
        scope_id: opaque(namespace_key),
        scope_kind: ScopeKind::User,
        namespace_key: namespace_key.to_owned(),
    }
}

fn commit_memory(
    storage: &mut SqliteMemoryStorage,
    memory_id: &str,
    namespace_key: &str,
    text: &str,
) {
    let scope_ref = scope(namespace_key);
    let memory_id = opaque(memory_id);
    let now = "2026-11-30T00:00:00Z".to_owned();
    let source_ref = opaque(&format!("src-{}", memory_id.as_str()));
    let claim = Claim {
        claim_id: opaque(&format!("claim-{}", memory_id.as_str())),
        subject_ref: memory_id.clone(),
        predicate: "contains".to_owned(),
        object_value: text.to_owned(),
        polarity: "positive".into(),
        epistemic_status: EpistemicStatus::Reported,
        confidence: Some("high".into()),
        temporal_ref: None,
        asserted_at: now.clone(),
        scope_refs: vec![scope_ref.clone()],
        qualifiers: vec![],
        evidence_refs: vec![source_ref.clone()],
    };
    let content_digest = format!("sha256:{:x}", Sha256::digest(text.as_bytes()));
    let version = MemoryVersion {
        memory_version_id: opaque(&format!("version-{}", memory_id.as_str())),
        memory_id: memory_id.clone(),
        version_number: 1,
        parent_version_id: None,
        created_at: now.clone(),
        author_kind: "user".to_owned(),
        change_reason: "initial".to_owned(),
        claims: vec![claim],
        entity_refs: vec![],
        relation_refs: vec![],
        source_refs: vec![source_ref],
        provenance_refs: vec![],
        content_digest: content_digest.clone(),
        schema_version: "1".into(),
    };
    let memory = Memory {
        memory_id: memory_id.clone(),
        memory_kind: "fact".to_owned(),
        scope_refs: vec![scope_ref.clone()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "standard".to_owned(),
        sensitivity: "normal".to_owned(),
        created_at: now.clone(),
        updated_at: now,
    };
    let request = CommitRequest {
        memory_id,
        expected_current_version: None,
        new_version: version,
        idempotency_key: format!("commit-{text}"),
        request_digest: content_digest,
    };
    storage
        .create_memory(memory, std::slice::from_ref(&scope_ref))
        .expect("create memory");
    storage
        .commit_version(request, &[scope_ref])
        .expect("commit memory");
}

#[test]
fn e2e_vs_01_canonical_context_delivery_and_authoritative_forget_suppression() {
    let path = temp_path("vs01-canonical");
    let secret_scope = scope("user:alice");
    let public_scope = scope("user:bob");
    let mut storage = SqliteMemoryStorage::open(&path).expect("open storage");

    commit_memory(&mut storage, "m-secret", "user:alice", "secret material");
    commit_memory(&mut storage, "m-public", "user:bob", "public material");

    let secret_id = opaque("m-secret");
    let version_id = opaque("version-m-secret");
    let rendered = "secret material".to_owned();
    let source_ref = opaque("src-m-secret");
    let candidate = ContextCandidate {
        entry_id: opaque("entry-secret"),
        memory_id: secret_id.clone(),
        memory_version_id: version_id.clone(),
        memory_lifecycle: MemoryLifecycle::Active,
        scope_refs: vec![secret_scope.clone()],
        tier: ContextTier::P0,
        priority: 0,
        activation_reason: "relevant".to_owned(),
        content_hash: content_hash_for(&rendered),
        rendered_content: rendered,
        source_refs: vec![source_ref.clone()],
        evidence_refs: vec![source_ref],
        epistemic_qualifiers: vec![],
    };
    let identity = ContextIdentity {
        context_id: opaque("context-vs-01"),
        scope_refs: vec![secret_scope.clone()],
        agent_id: opaque("agent-vs-01"),
        agent_instance_id: opaque("instance-vs-01"),
        session_id: opaque("session-vs-01"),
        task_id: None,
        environment_id: None,
        purpose: "e2e vertical slice".to_owned(),
        schema_version: "1".into(),
    };
    let snapshot = build_context(
        identity,
        1,
        ContextBudget {
            max_entries: 16,
            max_rendered_bytes: 65_536,
        },
        vec![candidate],
    )
    .expect("build context snapshot");
    let mut adapter = InMemoryContextDeliveryAdapter::default();
    assert_eq!(
        adapter
            .apply(
                "session-vs-01",
                DeliveryPayload::from_snapshot(&snapshot).expect("payload"),
            )
            .expect("deliver snapshot"),
        ApplyOutcome::Applied
    );
    assert_eq!(
        adapter
            .applied_snapshot("session-vs-01")
            .expect("applied payload")
            .content()
            .as_bytes(),
        snapshot.serialize().expect("serialize snapshot").as_bytes(),
        "delivered content must equal the source snapshot serialization"
    );

    let fence = AuthoritativeCanonicalFence {
        target_kind: CanonicalFenceTargetKind::Memory,
        target_id: secret_id.clone(),
        memory_id: secret_id.clone(),
        d_fence_generation: 5,
        d_commit_cursor: 100,
        i_permission_epoch: 3,
        reason_digest: "sha256:forget-secret".to_owned(),
    };
    let expected = CanonicalAuthorityWatermarks {
        max_d_fence_generation: 5,
        max_i_permission_epoch: 3,
    };
    assert_eq!(
        storage
            .apply_authoritative_forget_fence(&fence, std::slice::from_ref(&secret_scope))
            .expect("apply authoritative fence"),
        expected
    );

    assert!(storage
        .read_current(&secret_id, std::slice::from_ref(&secret_scope))
        .expect("read secret current")
        .is_none());
    assert!(storage
        .read_memory(&secret_id, std::slice::from_ref(&secret_scope))
        .expect("read secret memory")
        .is_none());
    assert!(storage
        .read_version(&secret_id, &version_id, std::slice::from_ref(&secret_scope))
        .expect("read secret version")
        .is_none());
    assert!(storage
        .list_changes(None, std::slice::from_ref(&secret_scope), 100)
        .expect("list secret changes")
        .records
        .is_empty());

    let public_id = opaque("m-public");
    assert!(storage
        .read_current(&public_id, std::slice::from_ref(&public_scope))
        .expect("read public current")
        .is_some());

    assert_eq!(
        storage
            .apply_authoritative_forget_fence(&fence, std::slice::from_ref(&secret_scope))
            .expect("replay authoritative fence"),
        expected
    );

    let conflicting = AuthoritativeCanonicalFence {
        reason_digest: "sha256:conflicting-reason".to_owned(),
        ..fence.clone()
    };
    assert!(matches!(
        storage.apply_authoritative_forget_fence(&conflicting, std::slice::from_ref(&secret_scope)),
        Err(StorageError::IdempotencyConflict)
    ));

    let regressed_d = AuthoritativeCanonicalFence {
        target_id: public_id.clone(),
        memory_id: public_id.clone(),
        d_fence_generation: 4,
        d_commit_cursor: 101,
        i_permission_epoch: 3,
        reason_digest: "sha256:regressed-d".to_owned(),
        ..fence.clone()
    };
    assert!(matches!(
        storage.apply_authoritative_forget_fence(&regressed_d, std::slice::from_ref(&public_scope)),
        Err(StorageError::StaleVersion)
    ));

    let regressed_i = AuthoritativeCanonicalFence {
        target_id: public_id.clone(),
        memory_id: public_id,
        d_fence_generation: 6,
        d_commit_cursor: 102,
        i_permission_epoch: 2,
        reason_digest: "sha256:regressed-i".to_owned(),
        ..fence
    };
    assert!(matches!(
        storage.apply_authoritative_forget_fence(&regressed_i, std::slice::from_ref(&public_scope)),
        Err(StorageError::StaleVersion)
    ));

    drop(storage);
    let _ = fs::remove_file(path);
}

fn event_envelope(namespace: &str, id: &str, payload: &[u8]) -> EventEnvelope {
    EventEnvelope {
        event_kind: "memory.created".to_owned(),
        source_type: "memory".to_owned(),
        source_id: opaque(id),
        producer_actor_ref: opaque("actor-e2e"),
        scope_refs: vec![scope(namespace)],
        event_time: None,
        payload_ref: format!("payload:{id}"),
        payload_digest: format!("sha256:{:x}", Sha256::digest(payload)),
        classification: EventClassification::Observed,
        idempotency_key: format!("event-{id}"),
        retention_class: "standard".to_owned(),
        correlation_id: opaque(&format!("correlation-{id}")),
    }
}

#[test]
fn e2e_vs_01_event_store_backup_restore_enforces_authoritative_anti_resurrection() {
    let live = temp_path("vs01-live");
    let backup = temp_path("vs01-backup");
    let fence_path = temp_path("vs01-fence");
    let alice = scope("user:alice");
    let bob = scope("user:bob");

    let mut store = SqliteEventStore::open(&live).expect("open live event store");
    let alice_payload = br#"{"memory":"alice-secret"}"#;
    let bob_payload = br#"{"memory":"bob-public"}"#;
    store
        .accept_with_payload(
            event_envelope("user:alice", "event-alice", alice_payload),
            alice_payload,
            std::slice::from_ref(&alice),
        )
        .expect("append alice event");
    store
        .accept_with_payload(
            event_envelope("user:bob", "event-bob", bob_payload),
            bob_payload,
            std::slice::from_ref(&bob),
        )
        .expect("append bob event");
    drop(store);

    fs::copy(&live, &backup).expect("copy checkpointed live database");

    let fence_store =
        AuthoritativeForgetFence::open(&fence_path).expect("open authoritative fence store");
    fence_store
        .apply_projection(&AuthoritativeFenceProjection {
            namespace_key: "user:alice".to_owned(),
            issuer: D_AUTHORITY_ISSUER.to_owned(),
            d_fence_generation: 5,
            d_commit_cursor: 100,
            i_permission_epoch: 3,
            reason_digest: "sha256:forget-alice".to_owned(),
        })
        .expect("apply authoritative projection");

    let stale_gate = AuthorityRestoreGate {
        required_targets: Vec::new(),
        required_projections: vec![AuthoritativeFenceProjection {
            namespace_key: "user:alice".to_owned(),
            issuer: D_AUTHORITY_ISSUER.to_owned(),
            d_fence_generation: 6,
            d_commit_cursor: 100,
            i_permission_epoch: 3,
            reason_digest: "sha256:forget-alice".to_owned(),
        }],
    };
    assert!(matches!(
        fence_store.restore_backup_with_gate(&backup, &live, &stale_gate),
        Err(AuthoritativeFenceError::StaleProjection(_))
    ));

    let valid_gate = AuthorityRestoreGate {
        required_targets: Vec::new(),
        required_projections: vec![AuthoritativeFenceProjection {
            namespace_key: "user:alice".to_owned(),
            issuer: D_AUTHORITY_ISSUER.to_owned(),
            d_fence_generation: 5,
            d_commit_cursor: 100,
            i_permission_epoch: 3,
            reason_digest: "sha256:forget-alice".to_owned(),
        }],
    };
    assert_eq!(
        fence_store
            .restore_backup_with_gate(&backup, &live, &valid_gate)
            .expect("restore with authoritative gate"),
        1
    );

    let restored = SqliteEventStore::open(&live).expect("reopen restored event store");
    let events = restored
        .read_after(0, 100, &[alice.clone(), bob.clone()])
        .expect("read restored events");
    assert_eq!(events.len(), 1);
    assert_eq!(events[0].envelope.scope_refs[0].namespace_key, "user:bob");

    drop(restored);
    drop(fence_store);
    for path in [&live, &backup, &fence_path] {
        let _ = fs::remove_file(path);
    }
}

#[test]
fn e2e_vs_01_cli_forget_authoritative_is_reachable_and_fails_closed_on_regression() {
    let store_path = temp_path("cli-authoritative-forget-store");
    let secret_scope_path = temp_path("cli-authoritative-forget-secret-scope.json");
    let public_scope_path = temp_path("cli-authoritative-forget-public-scope.json");

    let secret_scope = scope("user:alice");
    let public_scope = scope("user:bob");

    let secret_scope_bytes =
        serde_json::to_vec(&vec![secret_scope.clone()]).expect("serialize secret scope");
    let public_scope_bytes =
        serde_json::to_vec(&vec![public_scope.clone()]).expect("serialize public scope");

    fs::write(&secret_scope_path, secret_scope_bytes).expect("write secret scope file");
    fs::write(&public_scope_path, public_scope_bytes).expect("write public scope file");

    {
        let mut storage = SqliteMemoryStorage::open(&store_path).expect("open seed store");

        commit_memory(&mut storage, "m-secret", "user:alice", "secret material");
        commit_memory(&mut storage, "m-public", "user:bob", "public material");
    }

    let output = Command::new(env!("CARGO_BIN_EXE_brain"))
        .args([
            "forget-authoritative",
            "--store",
            store_path.to_str().expect("store path"),
            "--scope",
            secret_scope_path.to_str().expect("secret scope path"),
            "--forget",
            "m-secret",
            "--d-fence-generation",
            "5",
            "--d-commit-cursor",
            "100",
            "--i-permission-epoch",
            "3",
            "--forget-reason",
            "sha256:cli-auth-forget",
        ])
        .output()
        .expect("invoke authoritative forget CLI");

    assert!(
        output.status.success(),
        "authoritative forget failed: {}",
        String::from_utf8_lossy(&output.stderr)
    );

    let stdout = String::from_utf8_lossy(&output.stdout);

    assert!(
        stdout.contains("authoritative forget applied:"),
        "unexpected stdout: {stdout}"
    );
    assert!(
        stdout.contains("max_d_fence_generation=5"),
        "unexpected stdout: {stdout}"
    );
    assert!(
        stdout.contains("max_i_permission_epoch=3"),
        "unexpected stdout: {stdout}"
    );

    {
        let storage = SqliteMemoryStorage::open(&store_path).expect("reopen store");

        assert!(
            storage
                .read_current(&opaque("m-secret"), std::slice::from_ref(&secret_scope),)
                .expect("read forgotten memory")
                .is_none(),
            "forgotten secret memory must not be readable"
        );

        assert!(
            storage
                .read_current(&opaque("m-public"), std::slice::from_ref(&public_scope),)
                .expect("read public memory")
                .is_some(),
            "unrelated public memory must remain readable"
        );
    }

    let regression_output = Command::new(env!("CARGO_BIN_EXE_brain"))
        .args([
            "forget-authoritative",
            "--store",
            store_path.to_str().expect("store path"),
            "--scope",
            public_scope_path.to_str().expect("public scope path"),
            "--forget",
            "m-public",
            "--d-fence-generation",
            "4",
            "--d-commit-cursor",
            "101",
            "--i-permission-epoch",
            "3",
            "--forget-reason",
            "sha256:cli-auth-forget",
        ])
        .output()
        .expect("invoke regressed authoritative forget");

    assert!(
        !regression_output.status.success(),
        "regressed fence must fail closed"
    );
    assert!(
        String::from_utf8_lossy(&regression_output.stderr).contains("StaleVersion"),
        "regression must report StaleVersion; nonzero exit alone also accepts argument and lookup errors without proving the fence rejected the regression"
    );

    {
        let storage =
            SqliteMemoryStorage::open(&store_path).expect("reopen store after regression");

        assert!(
            storage
                .read_current(&opaque("m-public"), std::slice::from_ref(&public_scope),)
                .expect("read public memory after regression")
                .is_some(),
            "failed regression must not make public memory unreadable"
        );
    }

    fs::remove_file(&secret_scope_path).expect("remove secret scope file");
    fs::remove_file(&public_scope_path).expect("remove public scope file");
    fs::remove_file(&store_path).expect("remove SQLite store");

    let wal_path = PathBuf::from(format!("{}-wal", store_path.display()));
    let shm_path = PathBuf::from(format!("{}-shm", store_path.display()));

    let _ = fs::remove_file(wal_path);
    let _ = fs::remove_file(shm_path);
}

#[test]
fn e2e_vs_01_cli_restore_authoritative_enforces_gate_and_anti_resurrection() {
    let live = temp_path("cli-restore-live");
    let backup = temp_path("cli-restore-backup");
    let fence_path = temp_path("cli-restore-fence");

    let alice = scope("user:alice");
    let bob = scope("user:bob");
    let alice_payload = br#"{"memory":"alice-cli"}"#;
    let bob_payload = br#"{"memory":"bob-cli"}"#;

    let mut store = SqliteEventStore::open(&live).expect("open live store");
    store
        .accept_with_payload(
            event_envelope("user:alice", "cli-alice", alice_payload),
            alice_payload,
            std::slice::from_ref(&alice),
        )
        .expect("seed alice");
    store
        .accept_with_payload(
            event_envelope("user:bob", "cli-bob", bob_payload),
            bob_payload,
            std::slice::from_ref(&bob),
        )
        .expect("seed bob");
    drop(store);

    std::fs::copy(&live, &backup).expect("copy backup");

    let fence = AuthoritativeForgetFence::open(&fence_path).expect("open authoritative fence");
    fence
        .apply_projection(&AuthoritativeFenceProjection {
            namespace_key: "user:alice".to_owned(),
            issuer: D_AUTHORITY_ISSUER.to_owned(),
            d_fence_generation: 5,
            d_commit_cursor: 100,
            i_permission_epoch: 3,
            reason_digest: "sha256:cli-restore-forget".to_owned(),
        })
        .expect("apply forget projection");
    drop(fence);

    let stale = Command::new(env!("CARGO_BIN_EXE_brain"))
        .args([
            "restore-authoritative",
            "--fence",
            fence_path.to_str().expect("fence path"),
            "--backup",
            backup.to_str().expect("backup path"),
            "--live",
            live.to_str().expect("live path"),
            "--required-d-generation",
            "6",
            "--required-i-epoch",
            "3",
        ])
        .output()
        .expect("run stale restore");
    assert!(!stale.status.success(), "stale gate must fail closed");
    assert!(
        String::from_utf8_lossy(&stale.stderr).contains("StaleProjection"),
        "stale gate must report StaleProjection; nonzero exit alone also accepts argument parsing errors without proving the gate was evaluated"
    );

    let accepted = Command::new(env!("CARGO_BIN_EXE_brain"))
        .args([
            "restore-authoritative",
            "--fence",
            fence_path.to_str().expect("fence path"),
            "--backup",
            backup.to_str().expect("backup path"),
            "--live",
            live.to_str().expect("live path"),
            "--required-d-generation",
            "5",
            "--required-i-epoch",
            "3",
        ])
        .output()
        .expect("run authorized restore");

    assert!(
        accepted.status.success(),
        "restore failed: {}",
        String::from_utf8_lossy(&accepted.stderr)
    );
    assert!(String::from_utf8_lossy(&accepted.stdout)
        .contains("authoritative restore applied: purged=1"));

    let restored = SqliteEventStore::open(&live).expect("reopen live store");
    let events = restored
        .read_after(0, 100, &[alice, bob])
        .expect("read restored events");

    assert_eq!(events.len(), 1);
    assert_eq!(events[0].envelope.scope_refs[0].namespace_key, "user:bob");

    drop(restored);

    for path in [&live, &backup, &fence_path] {
        let _ = std::fs::remove_file(path);
        for suffix in ["-wal", "-shm"] {
            let mut sidecar = path.as_os_str().to_os_string();
            sidecar.push(suffix);
            let _ = std::fs::remove_file(std::path::PathBuf::from(sidecar));
        }
    }
}

fn e2e_vs_01_command(args: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_brain"))
        .arg("e2e-vs-01")
        .args(args)
        .output()
        .expect("failed to run brain e2e-vs-01")
}

fn e2e_vs_01_run(budget: usize) -> Output {
    let budget = budget.to_string();
    e2e_vs_01_command(&["--max-rendered-bytes", budget.as_str()])
}

fn e2e_vs_01_records(output: &Output) -> Vec<Value> {
    String::from_utf8_lossy(&output.stdout)
        .lines()
        .map(|line| serde_json::from_str(line).expect("invalid JSON hop record"))
        .collect()
}

fn e2e_vs_01_hops(output: &Output) -> Vec<String> {
    e2e_vs_01_records(output)
        .iter()
        .map(|record| {
            record["hop"]
                .as_str()
                .expect("hop record carries a hop name")
                .to_owned()
        })
        .collect()
}

/// The complete hop vocabulary this slice claims, in emission order.
///
/// `renderer`, `injector` and `fallback` have no implementation anywhere in
/// `crates/`, so they are absent here and the result hop never reports them.
/// Wiring one of them into the command must widen this list first, which turns
/// the test below red instead of silently widening what the slice claims.
const E2E_VS_01_HOPS: [&str; 6] = ["domain", "store", "compiler", "context", "cli", "result"];

#[test]
fn e2e_vs_01_hop_set_is_exactly_the_declared_slice() {
    let output = e2e_vs_01_run(65_536);
    assert!(
        output.status.success(),
        "stdout:\n{}\nstderr:\n{}",
        String::from_utf8_lossy(&output.stdout),
        String::from_utf8_lossy(&output.stderr)
    );

    let hops = e2e_vs_01_hops(&output);
    assert_eq!(hops, E2E_VS_01_HOPS, "hop order drifted from the claim");

    let mut emitted = hops.clone();
    emitted.sort();
    emitted.dedup();
    let mut declared: Vec<String> = E2E_VS_01_HOPS.iter().map(|hop| (*hop).to_owned()).collect();
    declared.sort();
    assert_eq!(emitted, declared, "emitted hop set is not the declared set");
    assert_eq!(
        hops.len(),
        declared.len(),
        "no hop may be emitted twice: {hops:?}"
    );
}

#[test]
fn e2e_vs_01_reports_all_successful_hops() {
    let output = e2e_vs_01_run(65_536);
    assert!(
        output.status.success(),
        "stdout:\n{}\nstderr:\n{}",
        String::from_utf8_lossy(&output.stdout),
        String::from_utf8_lossy(&output.stderr)
    );
    let rows = e2e_vs_01_records(&output);
    assert_eq!(rows.len(), 6, "{rows:?}");
    assert_eq!(
        e2e_vs_01_hops(&output),
        ["domain", "store", "compiler", "context", "cli", "result"]
    );
    assert_eq!(rows[0]["event_id"], "event-demo-001");
    assert_eq!(rows[1]["memory_version_id"], "memory-version-demo-001");
    assert_eq!(rows[2]["disposition"], "blocked");
    assert_eq!(rows[3]["context_version"], 1);
    assert_eq!(rows[3]["entries"], 1);
    assert!(rows[3]["rendered_bytes"].as_u64().unwrap() > 0);
    assert_eq!(rows[4]["delivery"], "applied");
    assert_eq!(rows[5]["ok"], true);
    assert_eq!(
        rows[5]["publication"], "blocked",
        "`ok:true` must stay distinguishable from a published disposition"
    );
}

#[test]
fn e2e_vs_01_budget_failure_never_emits_success() {
    let output = e2e_vs_01_run(1);
    assert!(!output.status.success(), "command unexpectedly succeeded");
    assert_eq!(e2e_vs_01_hops(&output), ["domain", "store", "compiler"]);
    assert!(!e2e_vs_01_records(&output)
        .iter()
        .any(|record| record["ok"] == true));
    assert!(String::from_utf8_lossy(&output.stderr)
        .contains("brain: hop context: rendered byte budget exceeded"));
}

#[test]
fn e2e_vs_01_budget_boundary_is_exact() {
    let baseline = e2e_vs_01_run(65_536);
    assert!(
        baseline.status.success(),
        "stderr:\n{}",
        String::from_utf8_lossy(&baseline.stderr)
    );
    let rendered = e2e_vs_01_records(&baseline)[3]["rendered_bytes"]
        .as_u64()
        .expect("context hop reports rendered_bytes") as usize;
    assert!(rendered > 1, "fixture renders {rendered} bytes");

    let exact = e2e_vs_01_run(rendered);
    assert!(
        exact.status.success(),
        "a budget exactly equal to the rendered bytes must pass; stderr:\n{}",
        String::from_utf8_lossy(&exact.stderr)
    );
    assert_eq!(e2e_vs_01_records(&exact).len(), 6);

    let short = e2e_vs_01_run(rendered - 1);
    assert!(!short.status.success(), "one byte short must fail closed");
    assert_eq!(e2e_vs_01_hops(&short), ["domain", "store", "compiler"]);
    assert!(String::from_utf8_lossy(&short.stderr)
        .contains("brain: hop context: rendered byte budget exceeded"));
}

#[test]
fn e2e_vs_01_zero_budget_is_rejected_before_any_hop() {
    let output = e2e_vs_01_run(0);
    assert!(!output.status.success(), "a zero budget must be rejected");
    assert!(
        output.stdout.is_empty(),
        "no hop record may be emitted; stdout:\n{}",
        String::from_utf8_lossy(&output.stdout)
    );
    assert!(String::from_utf8_lossy(&output.stderr)
        .contains("--max-rendered-bytes must be greater than zero"));
}

#[test]
fn e2e_vs_01_rejects_an_invalid_fixture_before_the_store_hop() {
    let path = temp_path("vs01-bad-fixture");
    let dir = path.with_extension("dir");
    fs::create_dir_all(&dir).expect("create fixture directory");
    let fixture_path = dir.join("event.json");

    let mut fixture: Value = serde_json::from_str(include_str!("../fixtures/event.json"))
        .expect("embedded fixture is valid JSON");
    fixture["event"]["event_kind"] = Value::String(String::new());
    fs::write(
        &fixture_path,
        serde_json::to_vec(&fixture).expect("serialize broken fixture"),
    )
    .expect("write broken fixture");

    let output = e2e_vs_01_command(&["--fixture", fixture_path.to_str().expect("fixture path")]);
    let _ = fs::remove_dir_all(&dir);

    assert!(
        !output.status.success(),
        "a fixture that fails domain validation must fail the slice"
    );
    let hops = e2e_vs_01_hops(&output);
    assert!(
        !hops.iter().any(|hop| hop == "store"),
        "the store hop must not run on an invalid fixture; hops were {hops:?}"
    );
    assert!(
        String::from_utf8_lossy(&output.stderr).contains("brain: hop domain:"),
        "stderr:\n{}",
        String::from_utf8_lossy(&output.stderr)
    );
}
