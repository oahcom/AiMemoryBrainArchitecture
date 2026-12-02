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
use sha2::{Digest, Sha256};
use std::{
    fs,
    path::PathBuf,
    process::Command,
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
fn e2e_vs_01_cli_forget_authoritative_reads_d_target_projection_without_writing() {
    let store_path = temp_path("cli-authoritative-forget-read-only");

    let fence = AuthoritativeForgetFence::open(&store_path).expect("open authoritative fence");

    fence
        .apply_target_projection(
            &memory_event_store_sqlite::authoritative_fence::AuthoritativeTargetFenceProjection {
                target_kind:
                    memory_event_store_sqlite::authoritative_fence::CanonicalFenceTargetKind::Memory,
                target_id: "m-secret".to_owned(),
                namespace_key: "user:alice".to_owned(),
                issuer: D_AUTHORITY_ISSUER.to_owned(),
                d_fence_generation: 5,
                d_commit_cursor: 100,
                i_permission_epoch: 3,
                reason_digest: "sha256:cli-auth-forget".to_owned(),
            },
        )
        .expect("write D target projection");

    drop(fence);

    let output = Command::new(env!("CARGO_BIN_EXE_brain"))
        .args([
            "forget-authoritative",
            "--store",
            store_path.to_str().expect("authority store path"),
            "--forget",
            "m-secret",
        ])
        .output()
        .expect("invoke read-only authoritative forget CLI");

    assert!(
        output.status.success(),
        "authoritative target projection read failed: {}",
        String::from_utf8_lossy(&output.stderr)
    );

    let stdout = String::from_utf8_lossy(&output.stdout);

    assert!(
        stdout.contains("target=Memory"),
        "unexpected stdout: {stdout}"
    );
    assert!(
        stdout.contains("target_id=m-secret"),
        "unexpected stdout: {stdout}"
    );
    assert!(
        stdout.contains("fence_generation=5"),
        "unexpected stdout: {stdout}"
    );
    assert!(
        stdout.contains("commit_cursor=100"),
        "unexpected stdout: {stdout}"
    );
    assert!(
        stdout.contains("permission_epoch=3"),
        "unexpected stdout: {stdout}"
    );

    let reopened = AuthoritativeForgetFence::open(&store_path).expect("reopen authoritative fence");

    let projection = reopened
        .target_projection_for(
            memory_event_store_sqlite::authoritative_fence::CanonicalFenceTargetKind::Memory,
            "m-secret",
        )
        .expect("read target projection")
        .expect("target projection remains present");

    assert_eq!(projection.d_fence_generation, 5);
    assert_eq!(projection.d_commit_cursor, 100);
    assert_eq!(projection.i_permission_epoch, 3);
    assert_eq!(projection.reason_digest, "sha256:cli-auth-forget");

    drop(reopened);

    for path in [&store_path] {
        let _ = fs::remove_file(path);
        for suffix in ["-wal", "-shm"] {
            let mut sidecar = path.as_os_str().to_os_string();
            sidecar.push(suffix);
            let _ = fs::remove_file(PathBuf::from(sidecar));
        }
    }
}
