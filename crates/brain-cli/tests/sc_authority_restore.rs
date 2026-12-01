//! Produces reproducible evidence for SC-12/SC-13; it does not establish PASS —
//! statuses remain EVIDENCE_REQUIRED pending owner acceptance.
//! This test proves only that a caller-supplied projection value is compared against a
//! locally-held watermark. It does NOT prove that the D/I values originate from D/I
//! authority; `next_fence_sequence()` and `forget_fence.next_seq` remain local sequence
//! authorities in memory-storage-sqlite.

use std::{
    fs,
    path::{Path, PathBuf},
    sync::atomic::{AtomicU64, Ordering},
    time::{SystemTime, UNIX_EPOCH},
};

use memory_domain::{OpaqueId, ScopeKind, ScopeRef};
use memory_event_store::{EventClassification, EventEnvelope};
use memory_event_store_sqlite::{
    authoritative_fence::{
        AuthoritativeFenceError, AuthoritativeFenceProjection, AuthoritativeForgetFence,
        AuthorityRestoreGate, AuthorityWatermarks,
    },
    PayloadEventStoreExt, SqliteEventStore,
};
use sha2::{Digest, Sha256};

fn temp(name: &str) -> PathBuf {
    // Counter guarantees uniqueness within the process (Windows clock precision is limited).
    static COUNTER: AtomicU64 = AtomicU64::new(0);
    let seq = COUNTER.fetch_add(1, Ordering::Relaxed);
    let n = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .expect("system clock")
        .as_nanos();
    std::env::temp_dir().join(format!(
        "sc-authority-restore-{name}-{}-{n}-{seq}",
        std::process::id()
    ))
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

fn event_envelope(namespace: &str, id: &str, payload: &[u8]) -> EventEnvelope {
    EventEnvelope {
        event_kind: "memory.created".to_owned(),
        source_type: "memory".to_owned(),
        source_id: opaque(id),
        producer_actor_ref: opaque("actor-sc"),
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

fn projection(namespace: &str, generation: u64, epoch: u64) -> AuthoritativeFenceProjection {
    AuthoritativeFenceProjection {
        namespace_key: namespace.to_owned(),
        d_fence_generation: generation,
        d_commit_cursor: generation * 20,
        i_permission_epoch: epoch,
        reason_digest: format!("sha256:forget-{namespace}"),
    }
}

fn gate(generation: u64, epoch: u64) -> AuthorityRestoreGate {
    AuthorityRestoreGate {
        required_d_fence_generation: generation,
        required_i_permission_epoch: epoch,
    }
}

fn seed_store(path: &Path) {
    let mut store = SqliteEventStore::open(path).expect("open event store");
    let alice_payload = b"secret";
    store
        .accept_with_payload(
            event_envelope("user:alice", "event-alice", alice_payload),
            alice_payload,
            &[scope("user:alice")],
        )
        .expect("accept alice event");
    let bob_payload = b"public";
    store
        .accept_with_payload(
            event_envelope("user:bob", "event-bob", bob_payload),
            bob_payload,
            &[scope("user:bob")],
        )
        .expect("accept bob event");
}

fn event_namespaces(path: &Path) -> Vec<String> {
    let store = SqliteEventStore::open(path).expect("open event store for reading");
    let events = store
        .read_after(0, 100, &[scope("user:alice"), scope("user:bob")])
        .expect("read stored events");
    let mut namespaces: Vec<String> = events
        .iter()
        .map(|event| event.envelope.scope_refs[0].namespace_key.clone())
        .collect();
    namespaces.sort();
    namespaces
}

fn cleanup_db(path: &Path) {
    let _ = fs::remove_file(path);
    let _ = fs::remove_file(PathBuf::from(format!("{}-wal", path.display())));
    let _ = fs::remove_file(PathBuf::from(format!("{}-shm", path.display())));
}

/// Read-gate model for SC-12: a read may only be suppressed by an
/// authoritative projection that covers the exact namespace. A projection
/// that only covers a parent prefix of the namespace is underscoped and must
/// fail closed; a projection for an unrelated namespace does not apply.
fn authorize_read(
    fence: &AuthoritativeForgetFence,
    supplied: &AuthoritativeFenceProjection,
    target_namespace: &str,
) -> Result<bool, AuthoritativeFenceError> {
    if supplied.namespace_key == target_namespace {
        return fence.is_namespace_fenced(target_namespace);
    }
    if target_namespace.starts_with(&format!("{}:", supplied.namespace_key)) {
        return Err(AuthoritativeFenceError::StaleProjection(
            "underscoped projection does not cover target namespace",
        ));
    }
    Ok(false)
}

#[test]
fn sc_12_underscoped_projection_cannot_authorize_read() {
    let live = temp("sc12-live");
    let fence_path = temp("sc12-fence");
    {
        let mut store = SqliteEventStore::open(&live).expect("open live event store");
        let alice_payload = b"secret";
        store
            .accept_with_payload(
                event_envelope("user:alice", "event-alice", alice_payload),
                alice_payload,
                &[scope("user:alice")],
            )
            .expect("accept alice event");
        let bob_payload = b"public";
        store
            .accept_with_payload(
                event_envelope("user:bob", "event-bob", bob_payload),
                bob_payload,
                &[scope("user:bob")],
            )
            .expect("accept bob event");
        let team_payload = b"team";
        store
            .accept_with_payload(
                event_envelope("team:acme", "event-acme", team_payload),
                team_payload,
                &[scope("team:acme")],
            )
            .expect("accept team event");
    }
    {
        let fence = AuthoritativeForgetFence::open(&fence_path).expect("open fence");
        let underscoped = projection("user", 4, 2);
        assert_eq!(
            fence
                .apply_projection(&underscoped)
                .expect("apply underscoped projection"),
            AuthorityWatermarks {
                max_d_fence_generation: 4,
                max_i_permission_epoch: 2,
            },
            "underscoped projection updates watermarks"
        );
        assert!(
            !fence
                .is_namespace_fenced("user:alice")
                .expect("check alice fence"),
            "parent projection does not fence alice"
        );
        assert!(
            !fence
                .is_namespace_fenced("user:bob")
                .expect("check bob fence"),
            "parent projection does not fence bob"
        );
        assert!(
            matches!(
                authorize_read(&fence, &underscoped, "user:alice"),
                Err(AuthoritativeFenceError::StaleProjection(_))
            ),
            "underscoped projection blocks alice read"
        );
        assert!(
            matches!(
                authorize_read(&fence, &underscoped, "user:bob"),
                Err(AuthoritativeFenceError::StaleProjection(_))
            ),
            "underscoped projection blocks bob read"
        );
        assert!(
            !authorize_read(&fence, &underscoped, "team:acme")
                .expect("authorize unrelated team read"),
            "unrelated namespace is not suppressed"
        );
        let store = SqliteEventStore::open(&live).expect("open live store for team");
        let team_events = store
            .read_after(0, 10, &[scope("team:acme")])
            .expect("read team events");
        assert_eq!(team_events.len(), 1, "team event remains readable");
        assert_eq!(
            team_events[0].envelope.scope_refs[0].namespace_key, "team:acme",
            "team read returns the expected namespace"
        );
        let exact = projection("user:alice", 5, 3);
        fence
            .apply_projection(&exact)
            .expect("apply exact alice projection");
        assert!(
            fence
                .is_namespace_fenced("user:alice")
                .expect("check exact alice fence"),
            "exact projection fences alice"
        );
        assert!(
            !fence
                .is_namespace_fenced("user:bob")
                .expect("check exact bob fence"),
            "exact projection does not fence bob"
        );
        assert!(
            authorize_read(&fence, &exact, "user:alice").expect("authorize exact alice read"),
            "exact projection suppresses alice read"
        );
        assert!(
            !authorize_read(&fence, &exact, "user:bob").expect("authorize unrelated bob read"),
            "exact alice projection does not suppress bob read"
        );
        let store = SqliteEventStore::open(&live).expect("open live store for bob");
        let bob_events = store
            .read_after(0, 10, &[scope("user:bob")])
            .expect("read bob events");
        assert_eq!(bob_events.len(), 1, "bob event remains readable");
        assert_eq!(
            bob_events[0].envelope.scope_refs[0].namespace_key, "user:bob",
            "bob read returns the expected namespace"
        );
        assert!(
            !authorize_read(&fence, &exact, "team:acme")
                .expect("authorize unrelated team read after exact projection"),
            "exact alice projection does not suppress team read"
        );
    }
    cleanup_db(&live);
    cleanup_db(&fence_path);
}

#[test]
fn sc_13_restore_rejects_backup_taken_before_fence_commit() {
    let live = temp("a-live");
    let backup = temp("a-backup");
    let fence_path = temp("a-fence");
    let stale_fence_path = temp("a-stale-fence");
    seed_store(&live);
    fs::copy(&live, &backup).expect("copy pre-fence backup");
    let backup_namespaces = event_namespaces(&backup);
    assert!(
        backup_namespaces.contains(&"user:alice".to_owned()),
        "backup contains alice data"
    );
    assert!(
        backup_namespaces.contains(&"user:bob".to_owned()),
        "backup contains bob data"
    );
    {
        let fence =
            AuthoritativeForgetFence::open(&fence_path).expect("open empty fence before snapshot");
        drop(fence);
    }
    fs::copy(&fence_path, &stale_fence_path).expect("copy fence before authority projection");
    {
        let fence =
            AuthoritativeForgetFence::open(&fence_path).expect("reopen authoritative fence");
        fence
            .apply_projection(&projection("user:alice", 5, 3))
            .expect("commit alice forget projection");
    }
    {
        let stale =
            AuthoritativeForgetFence::open(&stale_fence_path).expect("open stale fence copy");
        let result = stale.restore_backup_with_gate(&backup, &live, &gate(5, 3));
        assert!(
            matches!(result, Err(AuthoritativeFenceError::StaleProjection(_))),
            "stale authority blocks restore"
        );
        assert_eq!(
            event_namespaces(&live),
            vec!["user:alice".to_owned(), "user:bob".to_owned()],
            "rejected restore leaves live events unchanged"
        );
    }
    {
        let fence = AuthoritativeForgetFence::open(&fence_path)
            .expect("open authoritative fence for restore");
        assert_eq!(
            fence
                .restore_backup_with_gate(&backup, &live, &gate(5, 3))
                .expect("restore with current authority"),
            1,
            "restore clears exactly one accepted event"
        );
    }
    assert_eq!(
        event_namespaces(&live),
        vec!["user:bob".to_owned()],
        "restore does not resurrect forgotten alice data"
    );
    cleanup_db(&live);
    cleanup_db(&backup);
    cleanup_db(&fence_path);
    cleanup_db(&stale_fence_path);
}

#[test]
fn sc_13_restore_gate_fails_closed_on_corrupt_fence_store() {
    let live = temp("corrupt-live");
    let backup = temp("corrupt-backup");
    let fence_path = temp("corrupt-fence");
    let garbage_fence = temp("garbage-fence");
    seed_store(&live);
    fs::copy(&live, &backup).expect("copy backup");
    {
        let fence = AuthoritativeForgetFence::open(&fence_path).expect("open fence");
        fence
            .apply_projection(&projection("user:alice", 5, 3))
            .expect("apply alice forget projection");
    }
    let _ = fs::remove_file(PathBuf::from(format!("{}-wal", fence_path.display())));
    let _ = fs::remove_file(PathBuf::from(format!("{}-shm", fence_path.display())));
    fs::write(&fence_path, b"").expect("truncate fence database");
    {
        let fence =
            AuthoritativeForgetFence::open(&fence_path).expect("reopen truncated fence database");
        assert_eq!(
            fence
                .authority_watermarks()
                .expect("read empty fence watermarks"),
            AuthorityWatermarks {
                max_d_fence_generation: 0,
                max_i_permission_epoch: 0,
            },
            "truncated fence has zero watermarks"
        );
        assert!(
            !fence
                .is_namespace_fenced("user:alice")
                .expect("check alice in empty fence"),
            "truncated fence has no alice projection"
        );
        let result = fence.restore_backup_with_gate(&backup, &live, &gate(5, 3));
        assert!(
            matches!(result, Err(AuthoritativeFenceError::StaleProjection(_))),
            "missing authority blocks restore"
        );
    }
    assert_eq!(
        event_namespaces(&live),
        vec!["user:alice".to_owned(), "user:bob".to_owned()],
        "blocked restore leaves live events unchanged"
    );
    fs::write(&garbage_fence, b"not a sqlite database at all").expect("write invalid fence bytes");
    assert!(
        AuthoritativeForgetFence::open(&garbage_fence).is_err(),
        "invalid fence bytes reject opening"
    );
    cleanup_db(&live);
    cleanup_db(&backup);
    cleanup_db(&fence_path);
    cleanup_db(&garbage_fence);
}
