use memory_authorization::{
    AuthorizationAudience, AuthorizationDecision, AuthorizationEffect, AuthorizationError,
    AuthorizationOperation, AuthorizationResourceRef, EpochError, InvalidationEvent,
    InvalidationSeq, PermissionEpoch, PermissionEpochRegistry, PolicyDomain, PolicyRef,
    PrincipalRef, ReasonCode, ScopeSet, Timestamp,
};
use memory_domain::{
    AuthorizationDecisionData, AuthorizationDecisionKind, AuthorizationDecisionRef, IssuerId,
    Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef, I_DEV_BASELINE_ISSUER,
};
use memory_runtime::{AuthorizationContext, AuthorizedMemoryStore, AuthorizedStoreError};
use memory_storage_sqlite::SqliteMemoryStorage;
use memory_store::{MemoryStore, RevisionWrite};

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).unwrap()
}

fn ts(value: &str) -> Timestamp {
    Timestamp::new(value).unwrap()
}

fn scope(scope_id: &str, namespace: &str) -> ScopeRef {
    ScopeRef {
        scope_id: id(scope_id),
        scope_kind: ScopeKind::User,
        namespace_key: namespace.to_owned(),
    }
}

fn sample_memory(memory_id: &str, scopes: Vec<ScopeRef>) -> Memory {
    Memory {
        memory_id: id(memory_id),
        memory_kind: "semantic".to_owned(),
        scope_refs: scopes,
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "default".to_owned(),
        sensitivity: "confidential".to_owned(),
        created_at: "2026-12-01T00:00:00Z".to_owned(),
        updated_at: "2026-12-01T00:00:00Z".to_owned(),
    }
}

fn sample_revision(memory_id: &str, version_id: &str, version_number: u64) -> MemoryVersion {
    MemoryVersion {
        memory_version_id: id(version_id),
        memory_id: id(memory_id),
        version_number,
        parent_version_id: None,
        created_at: "2026-12-01T00:00:01Z".to_owned(),
        author_kind: "agent".to_owned(),
        change_reason: "authorized-write".to_owned(),
        claims: vec![],
        entity_refs: vec![],
        relation_refs: vec![],
        source_refs: vec![],
        provenance_refs: vec![],
        content_digest: format!("sha256-{version_id}"),
        schema_version: "1".to_owned(),
    }
}

fn make_decision(
    operation: AuthorizationOperation,
    resource: &str,
    granted_scopes: Vec<ScopeRef>,
    epoch: u64,
    issued_at: &str,
    expires_at: &str,
) -> AuthorizationDecision {
    let issued = ts(issued_at);
    let expires = ts(expires_at);
    AuthorizationDecision::new(
        AuthorizationEffect::Allow,
        PrincipalRef::new("principal-alice").unwrap(),
        operation,
        AuthorizationResourceRef::new(resource).unwrap(),
        ScopeSet::new(granted_scopes).unwrap(),
        PermissionEpoch::new(epoch),
        AuthorizationDecisionRef::from_issued_data(AuthorizationDecisionData {
            decision_id: id("dec-authz-001"),
            issuer: IssuerId::new(I_DEV_BASELINE_ISSUER).unwrap(),
            subject_digest: id(&"a".repeat(64)),
            issued_at: issued.as_str().to_owned(),
            decision_kind: AuthorizationDecisionKind::Approved,
        })
        .unwrap(),
        PolicyRef::new("policy-v1").unwrap(),
        AuthorizationAudience::new("memory-store").unwrap(),
        issued,
        expires,
        true,
    )
    .unwrap()
}

fn setup_registry(
    domain_name: &str,
    initial_epoch: u64,
) -> (PermissionEpochRegistry, PolicyDomain) {
    let registry = PermissionEpochRegistry::new();
    let domain = PolicyDomain::new(
        id(domain_name),
        id("grant-domain-default"),
        IssuerId::new(I_DEV_BASELINE_ISSUER).unwrap(),
    );
    registry
        .register_domain(domain.clone(), PermissionEpoch::new(initial_epoch))
        .unwrap();
    (registry, domain)
}

#[test]
fn authorized_store_allows_valid_crud_and_change_listing_with_desensitized_audit() {
    let sqlite = SqliteMemoryStorage::in_memory().unwrap();
    let mut store = AuthorizedMemoryStore::new(MemoryStore::new(sqlite));
    let (registry, domain) = setup_registry("tenant-alpha", 1);
    let allowed_scope = scope("scope-secret-alpha", "ns-private-alpha");
    let now = ts("2026-12-01T12:00:00Z");

    let create_decision = make_decision(
        AuthorizationOperation::MemoryCreate,
        "mem-1",
        vec![allowed_scope.clone()],
        1,
        "2026-12-01T11:55:00Z",
        "2026-12-01T12:05:00Z",
    );
    let create_ctx = AuthorizationContext {
        decision: &create_decision,
        epoch_registry: &registry,
        policy_domain: &domain,
        now: &now,
        decision_revoked: false,
    };
    let create_out = store.create_memory(
        sample_memory("mem-1", vec![allowed_scope.clone()]),
        std::slice::from_ref(&allowed_scope),
        &create_ctx,
    );
    assert!(create_out.result.is_ok());
    assert!(create_out.audit.allowed);
    assert_eq!(create_out.audit.reason_code, ReasonCode::Authorized);
    assert!(!create_out
        .audit
        .scope_fingerprint
        .contains("scope-secret-alpha"));
    assert!(!create_out
        .audit
        .scope_fingerprint
        .contains("ns-private-alpha"));
    assert!(create_out
        .audit
        .scope_fingerprint
        .bytes()
        .all(|b| b.is_ascii_hexdigit()));

    let write_decision = make_decision(
        AuthorizationOperation::MemoryWriteVersion,
        "mem-1",
        vec![allowed_scope.clone()],
        1,
        "2026-12-01T11:55:00Z",
        "2026-12-01T12:05:00Z",
    );
    let write_ctx = AuthorizationContext {
        decision: &write_decision,
        epoch_registry: &registry,
        policy_domain: &domain,
        now: &now,
        decision_revoked: false,
    };
    let write_out = store.write_revision(
        RevisionWrite {
            memory_id: id("mem-1"),
            expected_current_version: None,
            revision: sample_revision("mem-1", "ver-1", 1),
            idempotency_key: "idem-authz-1".to_owned(),
            request_digest: "req-digest-1".to_owned(),
        },
        std::slice::from_ref(&allowed_scope),
        &write_ctx,
    );
    let receipt = write_out.result.unwrap();
    assert_eq!(receipt.resulting_version_id, id("ver-1"));
    assert!(write_out.audit.allowed);

    let read_decision = make_decision(
        AuthorizationOperation::MemoryReadVersion,
        "mem-1",
        vec![allowed_scope.clone()],
        1,
        "2026-12-01T11:55:00Z",
        "2026-12-01T12:05:00Z",
    );
    let read_ctx = AuthorizationContext {
        decision: &read_decision,
        epoch_registry: &registry,
        policy_domain: &domain,
        now: &now,
        decision_revoked: false,
    };
    let current_out = store.read_current(
        &id("mem-1"),
        std::slice::from_ref(&allowed_scope),
        &read_ctx,
    );
    assert_eq!(
        current_out.result.unwrap().unwrap().memory_version_id,
        id("ver-1")
    );
    let rev_out = store.read_revision(
        &id("mem-1"),
        &id("ver-1"),
        std::slice::from_ref(&allowed_scope),
        &read_ctx,
    );
    assert_eq!(
        rev_out.result.unwrap().unwrap().memory_version_id,
        id("ver-1")
    );

    let agg_decision = make_decision(
        AuthorizationOperation::MemoryReadAggregate,
        "mem-1",
        vec![allowed_scope.clone()],
        1,
        "2026-12-01T11:55:00Z",
        "2026-12-01T12:05:00Z",
    );
    let agg_ctx = AuthorizationContext {
        decision: &agg_decision,
        epoch_registry: &registry,
        policy_domain: &domain,
        now: &now,
        decision_revoked: false,
    };
    let mem_out = store.read_memory(&id("mem-1"), std::slice::from_ref(&allowed_scope), &agg_ctx);
    assert_eq!(mem_out.result.unwrap().unwrap().memory_id, id("mem-1"));

    let list_decision = make_decision(
        AuthorizationOperation::MemoryListChanges,
        "changes-feed",
        vec![allowed_scope.clone()],
        1,
        "2026-12-01T11:55:00Z",
        "2026-12-01T12:05:00Z",
    );
    let list_ctx = AuthorizationContext {
        decision: &list_decision,
        epoch_registry: &registry,
        policy_domain: &domain,
        now: &now,
        decision_revoked: false,
    };
    let changes_out = store.list_changes(
        None,
        std::slice::from_ref(&allowed_scope),
        10,
        "changes-feed",
        &list_ctx,
    );
    assert_eq!(changes_out.result.unwrap().records.len(), 1);
    assert!(changes_out.audit.allowed);
}

#[test]
fn unauthorized_scope_write_and_read_fail_closed_with_zero_storage_side_effects() {
    let sqlite = SqliteMemoryStorage::in_memory().unwrap();
    let mut store = AuthorizedMemoryStore::new(MemoryStore::new(sqlite));
    let (registry, domain) = setup_registry("tenant-alpha", 1);
    let scope_a = scope("scope-a", "ns-a");
    let scope_b = scope("scope-b", "ns-b");
    let now = ts("2026-12-01T12:00:00Z");

    // Decision only grants scope_a; attempting to create under scope_b must fail closed.
    let create_decision = make_decision(
        AuthorizationOperation::MemoryCreate,
        "mem-denied",
        vec![scope_a.clone()],
        1,
        "2026-12-01T11:55:00Z",
        "2026-12-01T12:05:00Z",
    );
    let create_ctx = AuthorizationContext {
        decision: &create_decision,
        epoch_registry: &registry,
        policy_domain: &domain,
        now: &now,
        decision_revoked: false,
    };
    let denied_create = store.create_memory(
        sample_memory("mem-denied", vec![scope_b.clone()]),
        std::slice::from_ref(&scope_b),
        &create_ctx,
    );
    assert_eq!(
        denied_create.result,
        Err(AuthorizedStoreError::ScopeMismatch)
    );
    assert!(!denied_create.audit.allowed);
    assert_eq!(denied_create.audit.reason_code, ReasonCode::ScopeMismatch);

    // Seed a real memory in scope_b directly on underlying storage after verifying zero side effects.
    let mut raw = store.into_store();
    assert_eq!(
        raw.read_memory(&id("mem-denied"), std::slice::from_ref(&scope_b))
            .unwrap(),
        None,
        "denied create must not write to underlying SQLite storage"
    );
    raw.create_memory(
        sample_memory("mem-secret", vec![scope_b.clone()]),
        std::slice::from_ref(&scope_b),
    )
    .unwrap();

    // Attempt to read scope_b with a decision only granting scope_a -> fail-closed.
    let store = AuthorizedMemoryStore::new(raw);
    let read_decision = make_decision(
        AuthorizationOperation::MemoryReadAggregate,
        "mem-secret",
        vec![scope_a],
        1,
        "2026-12-01T11:55:00Z",
        "2026-12-01T12:05:00Z",
    );
    let read_ctx = AuthorizationContext {
        decision: &read_decision,
        epoch_registry: &registry,
        policy_domain: &domain,
        now: &now,
        decision_revoked: false,
    };
    let denied_read =
        store.read_memory(&id("mem-secret"), std::slice::from_ref(&scope_b), &read_ctx);
    assert_eq!(denied_read.result, Err(AuthorizedStoreError::ScopeMismatch));
    assert!(!denied_read.audit.allowed);
    assert_eq!(denied_read.audit.reason_code, ReasonCode::ScopeMismatch);
}

#[test]
fn expired_revoked_stale_epoch_and_partition_gap_are_rejected_and_isolated_from_forget_fence() {
    let sqlite = SqliteMemoryStorage::in_memory().unwrap();
    let mut store = AuthorizedMemoryStore::new(MemoryStore::new(sqlite));
    let (registry, domain_a) = setup_registry("tenant-a", 1);
    let domain_b = PolicyDomain::new(
        id("tenant-b"),
        id("grant-domain-default"),
        IssuerId::new(I_DEV_BASELINE_ISSUER).unwrap(),
    );
    registry
        .register_domain(domain_b.clone(), PermissionEpoch::new(1))
        .unwrap();
    let allowed_scope = scope("scope-a", "ns-a");

    let decision = make_decision(
        AuthorizationOperation::MemoryCreate,
        "mem-guarded",
        vec![allowed_scope.clone()],
        1,
        "2026-12-01T11:55:00Z",
        "2026-12-01T12:05:00Z",
    );

    // 1. Expired decision rejected fail-closed.
    let expired_now = ts("2026-12-01T12:05:00Z");
    let expired_ctx = AuthorizationContext {
        decision: &decision,
        epoch_registry: &registry,
        policy_domain: &domain_a,
        now: &expired_now,
        decision_revoked: false,
    };
    let expired_out = store.create_memory(
        sample_memory("mem-guarded", vec![allowed_scope.clone()]),
        std::slice::from_ref(&allowed_scope),
        &expired_ctx,
    );
    assert_eq!(
        expired_out.result,
        Err(AuthorizedStoreError::Authorization(
            AuthorizationError::DecisionExpired
        ))
    );
    assert!(!expired_out.audit.allowed);

    // 2. Revoked decision rejected and NEVER mapped to ForgetFenceActive (Section 12 isolation).
    let valid_now = ts("2026-12-01T12:00:00Z");
    let revoked_ctx = AuthorizationContext {
        decision: &decision,
        epoch_registry: &registry,
        policy_domain: &domain_a,
        now: &valid_now,
        decision_revoked: true,
    };
    let revoked_out = store.create_memory(
        sample_memory("mem-guarded", vec![allowed_scope.clone()]),
        std::slice::from_ref(&allowed_scope),
        &revoked_ctx,
    );
    assert_eq!(
        revoked_out.result,
        Err(AuthorizedStoreError::Authorization(
            AuthorizationError::DecisionRevoked
        ))
    );
    assert!(!revoked_out.audit.allowed);
    assert_eq!(revoked_out.audit.reason_code, ReasonCode::DecisionRevoked);
    assert_ne!(revoked_out.audit.reason_code, ReasonCode::ForgetFenceActive);

    // 3. Stale epoch rejected after domain_a advances to epoch 2.
    registry
        .advance_epoch(InvalidationEvent {
            domain: domain_a.clone(),
            epoch: PermissionEpoch::new(2),
            sequence: InvalidationSeq::new(1),
        })
        .unwrap();
    let stale_ctx = AuthorizationContext {
        decision: &decision,
        epoch_registry: &registry,
        policy_domain: &domain_a,
        now: &valid_now,
        decision_revoked: false,
    };
    let stale_out = store.create_memory(
        sample_memory("mem-guarded", vec![allowed_scope.clone()]),
        std::slice::from_ref(&allowed_scope),
        &stale_ctx,
    );
    assert_eq!(
        stale_out.result,
        Err(AuthorizedStoreError::Epoch(EpochError::Regression))
    );
    assert_eq!(
        stale_out.audit.reason_code,
        ReasonCode::PermissionEpochStale
    );

    // 4. PartitionGap on domain_b fails closed on subsequent store access.
    assert_eq!(
        registry.advance_epoch(InvalidationEvent {
            domain: domain_b.clone(),
            epoch: PermissionEpoch::new(2),
            sequence: InvalidationSeq::new(3),
        }),
        Err(EpochError::PartitionGap)
    );
    let gap_ctx = AuthorizationContext {
        decision: &decision,
        epoch_registry: &registry,
        policy_domain: &domain_b,
        now: &valid_now,
        decision_revoked: false,
    };
    let gap_out = store.create_memory(
        sample_memory("mem-guarded", vec![allowed_scope.clone()]),
        std::slice::from_ref(&allowed_scope),
        &gap_ctx,
    );
    assert_eq!(
        gap_out.result,
        Err(AuthorizedStoreError::Epoch(EpochError::PartitionGap))
    );
    assert!(!gap_out.audit.allowed);

    // Confirm zero storage side effects across all rejected attempts.
    let raw = store.into_store();
    assert_eq!(
        raw.read_memory(&id("mem-guarded"), std::slice::from_ref(&allowed_scope))
            .unwrap(),
        None
    );
}
