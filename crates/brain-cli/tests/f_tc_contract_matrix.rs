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

    // A namespace is not a global sequence: a fresh namespace starts at its own
    // D-issued generation and is not compared with any other namespace.
    assert!(authority
        .apply_projection(&AuthoritativeFenceProjection {
            namespace_key: "user:eve".into(),
            issuer: D_AUTHORITY_ISSUER.to_owned(),
            d_fence_generation: 3,
            d_commit_cursor: 41,
            i_permission_epoch: 3,
            reason_digest: digest("independent"),
        })
        .is_ok());

    // Within one namespace a D-issued generation may never move backwards.
    assert!(matches!(
        authority.apply_projection(&AuthoritativeFenceProjection {
            namespace_key: "user:dave".into(),
            issuer: D_AUTHORITY_ISSUER.to_owned(),
            d_fence_generation: 3,
            d_commit_cursor: 40,
            i_permission_epoch: 3,
            reason_digest: digest("regression"),
        }),
        Err(AuthoritativeFenceError::AuthorityRegression(_))
    ));

    let gate = AuthorityRestoreGate {
        required_projections: vec![AuthoritativeFenceProjection {
            namespace_key: "user:alice".into(),
            issuer: D_AUTHORITY_ISSUER.to_owned(),
            d_fence_generation: 5,
            d_commit_cursor: 20,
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
