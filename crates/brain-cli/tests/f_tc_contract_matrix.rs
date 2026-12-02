use memory_domain::{
    Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef,
};
use memory_event_store_sqlite::authoritative_fence::{
    AuthoritativeFenceError, AuthoritativeFenceProjection, AuthoritativeForgetFence,
    AuthorityRestoreGate, D_AUTHORITY_ISSUER,
};
use memory_storage::{CommitRequest, MemoryStorage, StorageError};
use memory_storage_sqlite::{
    AuthoritativeCanonicalFence, CanonicalFenceTargetKind, SqliteMemoryStorage,
};
use sha2::{Digest, Sha256};
use std::fs;
use std::path::{Path, PathBuf};

fn temp_path(name: &str) -> PathBuf {
    std::env::temp_dir().join(format!("brain-f-tc-{name}-{}.sqlite", std::process::id()))
}

fn opaque(value: &str) -> OpaqueId {
    OpaqueId::new(value.to_string()).expect("valid opaque ID")
}

fn scope(value: &str) -> ScopeRef {
    ScopeRef {
        scope_id: opaque(value),
        scope_kind: ScopeKind::User,
        namespace_key: value.to_string(),
    }
}

fn digest(value: &str) -> String {
    format!("sha256:{:x}", Sha256::digest(value.as_bytes()))
}

fn cleanup(path: &Path) {
    let _ = fs::remove_file(path);
    let _ = fs::remove_file(path.with_extension("sqlite-wal"));
    let _ = fs::remove_file(path.with_extension("sqlite-shm"));
}

fn memory(memory_id: &OpaqueId, s: &ScopeRef) -> Memory {
    let now = "2026-11-30T00:00:00Z".to_string();
    Memory {
        memory_id: memory_id.clone(),
        memory_kind: "fact".into(),
        scope_refs: vec![s.clone()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "standard".into(),
        sensitivity: "normal".into(),
        created_at: now.clone(),
        updated_at: now,
    }
}

fn version(
    memory_id: &OpaqueId,
    version_id: &OpaqueId,
    version_number: u64,
    parent_version_id: Option<OpaqueId>,
    s: &ScopeRef,
    text: &str,
) -> MemoryVersion {
    let now = "2026-11-30T00:00:00Z".to_string();
    let claim_id = opaque(&format!("claim-{}", version_id.as_str()));
    let src = opaque(&format!("source-{}", version_id.as_str()));
    let d = digest(text);

    MemoryVersion {
        memory_version_id: version_id.clone(),
        memory_id: memory_id.clone(),
        version_number,
        parent_version_id,
        created_at: now.clone(),
        author_kind: "user".into(),
        change_reason: "test".into(),
        claims: vec![Claim {
            claim_id,
            subject_ref: memory_id.clone(),
            predicate: "p".into(),
            object_value: text.into(),
            polarity: "positive".into(),
            epistemic_status: EpistemicStatus::Reported,
            confidence: Some("high".into()),
            temporal_ref: None,
            asserted_at: now.clone(),
            scope_refs: vec![s.clone()],
            qualifiers: vec![],
            evidence_refs: vec![src.clone()],
        }],
        entity_refs: vec![],
        relation_refs: vec![],
        source_refs: vec![src],
        provenance_refs: vec![],
        content_digest: d.clone(),
        schema_version: "1".into(),
    }
}

fn commit_memory(
    storage: &mut SqliteMemoryStorage,
    memory_id: &OpaqueId,
    s: &ScopeRef,
    version_id: &OpaqueId,
    version_number: u64,
    parent: Option<OpaqueId>,
    text: &str,
) {
    let m = memory(memory_id, s);
    let v = version(
        memory_id,
        version_id,
        version_number,
        parent.clone(),
        s,
        text,
    );
    let d = digest(text);

    if version_number == 1 {
        storage
            .create_memory(m, std::slice::from_ref(s))
            .expect("create memory");
    }

    let req = CommitRequest {
        memory_id: memory_id.clone(),
        expected_current_version: parent,
        new_version: v,
        idempotency_key: format!("idem-{}", version_id.as_str()),
        request_digest: d,
    };

    storage
        .commit_version(req, std::slice::from_ref(s))
        .expect("commit version");
}

fn canonical_fence(
    memory_id: &OpaqueId,
    generation: u64,
    cursor: u64,
    epoch: u64,
    reason: &str,
) -> AuthoritativeCanonicalFence {
    AuthoritativeCanonicalFence {
        target_kind: CanonicalFenceTargetKind::Memory,
        target_id: memory_id.clone(),
        memory_id: memory_id.clone(),
        d_fence_generation: generation,
        d_commit_cursor: cursor,
        i_permission_epoch: epoch,
        reason_digest: digest(reason),
    }
}

#[test]
fn f_tc_01_02_03_authoritative_fence_rejects_regression_and_conflict() {
    let path = temp_path("regression");
    let s = scope("user:alice");
    let memory_id = opaque("m-regression");
    let other_id = opaque("m-other");

    let mut storage = SqliteMemoryStorage::open(&path).expect("open store");

    commit_memory(
        &mut storage,
        &memory_id,
        &s,
        &opaque("v-reg"),
        1,
        None,
        "secret",
    );
    commit_memory(
        &mut storage,
        &other_id,
        &s,
        &opaque("v-other"),
        1,
        None,
        "other",
    );

    let original = canonical_fence(&memory_id, 5, 100, 3, "original");

    assert!(storage
        .apply_authoritative_forget_fence(&original, std::slice::from_ref(&s))
        .is_ok());

    assert!(storage
        .apply_authoritative_forget_fence(&original, std::slice::from_ref(&s))
        .is_ok());

    let conflict = canonical_fence(&memory_id, 5, 100, 3, "conflicting");
    assert!(matches!(
        storage.apply_authoritative_forget_fence(&conflict, std::slice::from_ref(&s)),
        Err(StorageError::IdempotencyConflict)
    ));

    let generation_regression = canonical_fence(&other_id, 4, 101, 3, "generation");

    assert!(matches!(
        storage.apply_authoritative_forget_fence(&generation_regression, std::slice::from_ref(&s)),
        Err(StorageError::StaleVersion)
    ));

    let epoch_regression = canonical_fence(&other_id, 6, 101, 2, "epoch");
    assert!(matches!(
        storage.apply_authoritative_forget_fence(&epoch_regression, std::slice::from_ref(&s)),
        Err(StorageError::StaleVersion)
    ));

    drop(storage);
    cleanup(&path);
}

#[test]
fn f_tc_04_version_level_authoritative_forget_isolates_sibling_version() {
    let path = temp_path("version-isolation");
    let s = scope("user:carol");
    let memory_id = opaque("m-ver");
    let v1 = opaque("v-ver-1");
    let v2 = opaque("v-ver-2");

    let mut storage = SqliteMemoryStorage::open(&path).expect("open store");

    commit_memory(&mut storage, &memory_id, &s, &v1, 1, None, "version one");
    commit_memory(
        &mut storage,
        &memory_id,
        &s,
        &v2,
        2,
        Some(v1.clone()),
        "version two",
    );

    let forget = AuthoritativeCanonicalFence {
        target_kind: CanonicalFenceTargetKind::Version,
        target_id: v1.clone(),
        memory_id: memory_id.clone(),
        d_fence_generation: 3,
        d_commit_cursor: 30,
        i_permission_epoch: 2,
        reason_digest: digest("forget-v1"),
    };

    storage
        .apply_authoritative_forget_fence(&forget, std::slice::from_ref(&s))
        .expect("forget v1");

    assert!(storage
        .read_version(&memory_id, &v1, std::slice::from_ref(&s))
        .expect("read v1")
        .is_none());

    assert!(storage
        .read_version(&memory_id, &v2, std::slice::from_ref(&s))
        .expect("read v2")
        .is_some());

    assert!(storage
        .read_current(&memory_id, std::slice::from_ref(&s))
        .expect("read current")
        .is_some());

    drop(storage);
    cleanup(&path);
}

#[test]
fn f_tc_05_post_forget_commit_against_forgotten_memory_fails_closed() {
    let path = temp_path("post-forget");
    let s = scope("user:carol");
    let memory_id = opaque("m-lock");
    let v1 = opaque("v-lock-1");
    let v2 = opaque("v-lock-2");

    let mut storage = SqliteMemoryStorage::open(&path).expect("open store");

    commit_memory(&mut storage, &memory_id, &s, &v1, 1, None, "version one");

    let forget = canonical_fence(&memory_id, 5, 100, 3, "lock-memory");

    storage
        .apply_authoritative_forget_fence(&forget, std::slice::from_ref(&s))
        .expect("forget memory");

    let v = version(&memory_id, &v2, 2, Some(v1.clone()), &s, "version two");
    let req = CommitRequest {
        memory_id: memory_id.clone(),
        expected_current_version: Some(v1),
        new_version: v,
        idempotency_key: "idem-lock-v2".to_string(),
        request_digest: digest("version two"),
    };

    assert!(matches!(
        storage.commit_version(req, std::slice::from_ref(&s)),
        Err(StorageError::Forgotten)
    ));

    drop(storage);
    cleanup(&path);
}

#[test]
fn f_tc_06_multi_scope_authoritative_restore_enforces_watermarks_and_no_resurrection() {
    let fence_path = temp_path("authority-fence");
    let backup = temp_path("authority-backup");
    let live = temp_path("authority-live");

    fs::write(&backup, b"backup").expect("write backup");
    fs::write(&live, b"live").expect("write live");

    let authority = AuthoritativeForgetFence::open(&fence_path).expect("open authority fence");

    authority
        .apply_projection(&AuthoritativeFenceProjection {
            namespace_key: "user:alice".into(),
            issuer: D_AUTHORITY_ISSUER.to_owned(),
            d_fence_generation: 2,
            d_commit_cursor: 20,
            i_permission_epoch: 2,
            reason_digest: digest("alice"),
        })
        .expect("apply alice projection");

    authority
        .apply_projection(&AuthoritativeFenceProjection {
            namespace_key: "user:dave".into(),
            issuer: D_AUTHORITY_ISSUER.to_owned(),
            d_fence_generation: 4,
            d_commit_cursor: 40,
            i_permission_epoch: 3,
            reason_digest: digest("dave"),
        })
        .expect("apply dave projection");

    assert!(matches!(
        authority.apply_projection(&AuthoritativeFenceProjection {
            namespace_key: "user:dave".into(),
            issuer: D_AUTHORITY_ISSUER.to_owned(),
            d_fence_generation: 3,
            d_commit_cursor: 41,
            i_permission_epoch: 3,
            reason_digest: digest("regression"),
        }),
        Err(AuthoritativeFenceError::AuthorityRegression(_))
    ));

    let gate = AuthorityRestoreGate {
        required_targets: Vec::new(),
        required_projections: vec![AuthoritativeFenceProjection {
            namespace_key: "user:alice".into(),
            issuer: D_AUTHORITY_ISSUER.to_owned(),
            d_fence_generation: 5,
            d_commit_cursor: 100,
            i_permission_epoch: 3,
            reason_digest: digest("alice"),
        }],
    };

    assert!(matches!(
        authority.restore_backup_with_gate(&backup, &live, &gate),
        Err(AuthoritativeFenceError::StaleProjection(_))
    ));

    drop(authority);
    cleanup(&fence_path);
    let _ = fs::remove_file(backup);
    let _ = fs::remove_file(live);
}

// ---- SC evidence merge (verbatim from refs/remotes/sc/<N>) ----

mod sc_receipt_and_fence_authority {
    //! Produces reproducible evidence for SC-07/SC-08/SC-11 only. It does not establish PASS — those rows remain DOCUMENTED_ONLY pending Owner acceptance.

    use memory_domain::{Memory, MemoryLifecycle, OpaqueId, ScopeKind, ScopeRef};
    use memory_storage::{MemoryStorage, StorageError};
    use memory_storage_sqlite::{
        AuthoritativeCanonicalFence, CanonicalFenceTargetKind, SqliteMemoryStorage,
    };
    use std::path::PathBuf;
    use std::time::{SystemTime, UNIX_EPOCH};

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
    fn create_memory(storage: &mut SqliteMemoryStorage, id: &str, namespace: &str) {
        let scope_ref = scope(namespace);
        let now = "2026-11-30T00:00:00Z".to_owned();
        storage
            .create_memory(
                Memory {
                    memory_id: opaque(id),
                    memory_kind: "fact".to_owned(),
                    scope_refs: vec![scope_ref.clone()],
                    current_version_id: None,
                    lifecycle_state: MemoryLifecycle::Active,
                    retention_class: "standard".to_owned(),
                    sensitivity: "normal".to_owned(),
                    created_at: now.clone(),
                    updated_at: now,
                },
                std::slice::from_ref(&scope_ref),
            )
            .expect("create memory");
    }
    struct TemporarySqliteFile {
        path: PathBuf,
    }
    impl TemporarySqliteFile {
        fn new(label: &str) -> Self {
            let nanos = SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .expect("system time after UNIX epoch")
                .as_nanos();
            Self {
                path: std::env::temp_dir().join(format!(
                    "aimb-{label}-{}-{nanos}.sqlite",
                    std::process::id()
                )),
            }
        }

        fn path(&self) -> &PathBuf {
            &self.path
        }
    }
    #[test]
    fn sc_11_storage_projection_carries_d_exact_cursor_without_local_sequence() {
        let temporary = TemporarySqliteFile::new("sc11");
        let scope_ref = scope("user:sc11");
        let mut storage = SqliteMemoryStorage::open(temporary.path())
            .expect("open temporary SQLite memory storage");
        create_memory(&mut storage, "m-sc11", "user:sc11");

        let original = AuthoritativeCanonicalFence {
            target_kind: CanonicalFenceTargetKind::Memory,
            target_id: opaque("m-sc11"),
            memory_id: opaque("m-sc11"),
            d_fence_generation: 7,
            d_commit_cursor: 4_242_424,
            i_permission_epoch: 2,
            reason_digest: "sha256:sc11-forget".to_owned(),
        };
        let expected = memory_storage_sqlite::CanonicalAuthorityWatermarks {
            max_d_fence_generation: 7,
            max_i_permission_epoch: 2,
        };
        let applied = storage
            .apply_authoritative_forget_fence(&original, std::slice::from_ref(&scope_ref))
            .expect("apply authoritative D projection");
        assert_eq!(applied, expected);
        assert_eq!(
            storage
                .canonical_authority_watermarks()
                .expect("read canonical authority watermarks"),
            expected
        );

        let conflicting_cursor = AuthoritativeCanonicalFence {
            d_commit_cursor: 4_242_425,
            ..original.clone()
        };
        assert_eq!(
            storage.apply_authoritative_forget_fence(
                &conflicting_cursor,
                std::slice::from_ref(&scope_ref)
            ),
            Err(StorageError::IdempotencyConflict)
        );
        let reapplied = storage
            .apply_authoritative_forget_fence(&original, std::slice::from_ref(&scope_ref))
            .expect("reapply identical authoritative projection");
        assert_eq!(reapplied, expected);
        assert_eq!(
            storage
                .canonical_authority_watermarks()
                .expect("read watermarks after reapplication"),
            expected
        );

        create_memory(&mut storage, "m-sc11-low", "user:sc11");
        let stale_target = AuthoritativeCanonicalFence {
            target_kind: CanonicalFenceTargetKind::Memory,
            target_id: opaque("m-sc11-low"),
            memory_id: opaque("m-sc11-low"),
            d_fence_generation: 6,
            d_commit_cursor: 4_242_426,
            i_permission_epoch: 2,
            reason_digest: "sha256:sc11-low".to_owned(),
        };
        assert_eq!(
            storage
                .apply_authoritative_forget_fence(&stale_target, std::slice::from_ref(&scope_ref)),
            Err(StorageError::StaleVersion)
        );

        let local_sequence = storage
            .forget_memory(
                &opaque("m-sc11"),
                "sha256:sc11-local",
                std::slice::from_ref(&scope_ref),
            )
            .expect("forget already authoritatively fenced memory");
        assert_eq!(local_sequence, 1);
        let repeated = storage
            .forget_memory(&opaque("m-sc11"), "sha256:sc11-local", &[scope_ref])
            .expect("repeat local forget");
        assert_eq!(repeated, 1);

        // sc_11 does not pass: memory-storage-sqlite advances fence sequence locally via next_fence_sequence()/forget_fence.next_seq.
    }
}

mod sc_authority_restore {
    //! Produces reproducible evidence for SC-12/SC-13; it does not establish PASS —
    //! statuses remain EVIDENCE_REQUIRED pending owner acceptance.
    //! This test proves only that a caller-supplied projection value is compared against a
    //! locally-held watermark. It does NOT prove that the D/I values originate from D/I
    //! authority; `next_fence_sequence()` and `forget_fence.next_seq` remain local sequence
    //! authorities in memory-storage-sqlite.

    use memory_domain::{OpaqueId, ScopeKind, ScopeRef};
    use memory_event_store::{EventClassification, EventEnvelope};
    use memory_event_store_sqlite::{
        authoritative_fence::{
            AuthoritativeFenceError, AuthoritativeFenceProjection, AuthoritativeForgetFence,
            AuthorityRestoreGate, D_AUTHORITY_ISSUER,
        },
        PayloadEventStoreExt, SqliteEventStore,
    };
    use sha2::{Digest, Sha256};
    use std::{
        fs,
        path::{Path, PathBuf},
        sync::atomic::{AtomicU64, Ordering},
        time::{SystemTime, UNIX_EPOCH},
    };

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
            issuer: D_AUTHORITY_ISSUER.to_owned(),
            d_fence_generation: generation,
            d_commit_cursor: generation * 20,
            i_permission_epoch: epoch,
            reason_digest: format!("sha256:forget-{namespace}"),
        }
    }
    fn gate(generation: u64, epoch: u64) -> AuthorityRestoreGate {
        AuthorityRestoreGate {
            required_projections: vec![projection("user:alice", generation, epoch)],
            required_targets: vec![],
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
            fence
                .apply_projection(&underscoped)
                .expect("apply underscoped projection");
            assert_eq!(
                fence
                    .projection_for("user")
                    .expect("read underscoped projection"),
                Some(underscoped.clone()),
                "underscoped projection is stored exactly as supplied"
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
            let fence = AuthoritativeForgetFence::open(&fence_path)
                .expect("open empty fence before snapshot");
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
            let fence = AuthoritativeForgetFence::open(&fence_path)
                .expect("reopen truncated fence database");
            assert!(
                fence
                    .projections()
                    .expect("read empty fence projections")
                    .is_empty(),
                "truncated fence has no authoritative projections"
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
        fs::write(&garbage_fence, b"not a sqlite database at all")
            .expect("write invalid fence bytes");
        assert!(
            AuthoritativeForgetFence::open(&garbage_fence).is_err(),
            "invalid fence bytes reject opening"
        );
        cleanup_db(&live);
        cleanup_db(&backup);
        cleanup_db(&fence_path);
        cleanup_db(&garbage_fence);
    }
}
