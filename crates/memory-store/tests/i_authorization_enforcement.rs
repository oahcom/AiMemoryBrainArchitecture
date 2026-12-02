use memory_authorization::{
    AuthorizationAudience, AuthorizationAuthority, AuthorizationDecision, AuthorizationEffect,
    AuthorizationError, AuthorizationOperation, AuthorizationRequest, AuthorizationResourceRef,
    AuthorizationTarget, InvalidationSeq, PermissionEpoch, PermissionEpochRegistry, PolicyDomain,
    PolicyRef, PrincipalRef, ReasonCode, RequestContextRef, ScopeSet, Timestamp,
    UnavailableAuthorizationAuthority,
};
use memory_domain::{
    AuthorizationDecisionData, AuthorizationDecisionKind, AuthorizationDecisionRef, IssuerId,
    Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef, I_DEV_BASELINE_ISSUER,
};
use memory_storage::MemoryStorage;
use memory_storage_sqlite::SqliteMemoryStorage;
use memory_store::{
    AuthorizationContext, AuthorizedMemoryStore, AuthorizedStoreError, RevisionWrite,
};

const NOW: &str = "2026-12-01T12:00:00Z";
const LATER: &str = "2026-12-01T12:05:00Z";

struct TestAuthority;

impl AuthorizationAuthority for TestAuthority {
    fn decide(
        &self,
        request: &AuthorizationRequest,
    ) -> Result<AuthorizationDecision, AuthorizationError> {
        AuthorizationDecision::new(
            AuthorizationEffect::Allow,
            request.principal.clone(),
            request.operation,
            request.resource.clone(),
            request.requested_scope_set.clone(),
            PermissionEpoch::new(1),
            AuthorizationDecisionRef::from_issued_data(AuthorizationDecisionData {
                decision_id: id("dec-authz-001"),
                issuer: IssuerId::new(I_DEV_BASELINE_ISSUER).unwrap(),
                subject_digest: id(&"a".repeat(64)),
                issued_at: NOW.to_owned(),
                decision_kind: AuthorizationDecisionKind::Approved,
            })
            .unwrap(),
            PolicyRef::new("policy-v1")?,
            request.audience.clone(),
            ts(NOW),
            ts(LATER),
            true,
        )
    }

    fn revalidate(
        &self,
        _capability: &memory_authorization::AuthorizationCapability,
        _target: &AuthorizationTarget,
    ) -> Result<(), AuthorizationError> {
        Ok(())
    }

    fn permission_epoch_high_watermark(
        &self,
        _domain: &PolicyDomain,
    ) -> Result<(PermissionEpoch, InvalidationSeq), AuthorizationError> {
        Ok((PermissionEpoch::new(1), InvalidationSeq::new(0)))
    }

    fn is_decision_revoked(
        &self,
        _decision_ref: &AuthorizationDecisionRef,
    ) -> Result<bool, AuthorizationError> {
        Ok(false)
    }

    fn current_time(&self) -> Result<Timestamp, AuthorizationError> {
        Ok(ts(NOW))
    }
}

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
        created_at: NOW.to_owned(),
        updated_at: NOW.to_owned(),
    }
}

fn sample_revision(memory_id: &str, version_id: &str) -> MemoryVersion {
    MemoryVersion {
        memory_version_id: id(version_id),
        memory_id: id(memory_id),
        version_number: 1,
        parent_version_id: None,
        created_at: LATER.to_owned(),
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

fn setup_registry() -> (PermissionEpochRegistry, PolicyDomain) {
    let registry = PermissionEpochRegistry::new();
    let domain = PolicyDomain::new(
        id("tenant-alpha"),
        id("grant-domain-default"),
        IssuerId::new(I_DEV_BASELINE_ISSUER).unwrap(),
    );
    registry
        .register_domain(domain.clone(), PermissionEpoch::new(1))
        .unwrap();
    (registry, domain)
}

fn authorize<'a, S: MemoryStorage>(
    store: &AuthorizedMemoryStore<'a, S>,
    operation: AuthorizationOperation,
    resource: &str,
    scopes: &[ScopeRef],
) -> AuthorizationContext<'a> {
    let audience = AuthorizationAudience::new("memory-store").unwrap();
    let principal = PrincipalRef::new("principal-alice").unwrap();
    let resource_ref = AuthorizationResourceRef::new(resource).unwrap();
    let scope_set = ScopeSet::new(scopes.to_vec()).unwrap();
    let request = AuthorizationRequest::new(
        principal.clone(),
        operation,
        resource_ref.clone(),
        scope_set.clone(),
        audience.clone(),
        RequestContextRef::new(format!("request-{resource}")).unwrap(),
    );
    let target = AuthorizationTarget::new(principal, operation, resource_ref, scope_set, audience);
    store.authorize(&request, target).unwrap()
}

#[test]
fn authorized_store_allows_valid_crud_and_change_listing() {
    let sqlite = SqliteMemoryStorage::in_memory().unwrap();
    let (registry, domain) = setup_registry();
    let authority = TestAuthority;
    let audience = AuthorizationAudience::new("memory-store").unwrap();
    let mut store = AuthorizedMemoryStore::new(sqlite, &authority, &registry, &domain, audience);
    let allowed_scope = scope("scope-alpha", "ns-alpha");

    let create_ctx = authorize(
        &store,
        AuthorizationOperation::MemoryCreate,
        "mem-1",
        std::slice::from_ref(&allowed_scope),
    );
    let create_out = store.create_memory(
        sample_memory("mem-1", vec![allowed_scope.clone()]),
        std::slice::from_ref(&allowed_scope),
        &create_ctx,
    );
    assert!(create_out.result.is_ok());
    assert!(create_out.audit.allowed);
    assert_eq!(create_out.audit.reason_code, ReasonCode::Authorized);

    let write_ctx = authorize(
        &store,
        AuthorizationOperation::MemoryWriteVersion,
        "mem-1",
        std::slice::from_ref(&allowed_scope),
    );
    let write_out = store.write_revision(
        RevisionWrite {
            memory_id: id("mem-1"),
            expected_current_version: None,
            revision: sample_revision("mem-1", "ver-1"),
            idempotency_key: "idem-authz-1".to_owned(),
            request_digest: "req-digest-1".to_owned(),
        },
        std::slice::from_ref(&allowed_scope),
        &write_ctx,
    );
    assert_eq!(write_out.result.unwrap().resulting_version_id, id("ver-1"));

    let read_ctx = authorize(
        &store,
        AuthorizationOperation::MemoryReadVersion,
        "mem-1",
        std::slice::from_ref(&allowed_scope),
    );
    let current = store.read_current(
        &id("mem-1"),
        std::slice::from_ref(&allowed_scope),
        &read_ctx,
    );
    assert_eq!(
        current.result.unwrap().unwrap().memory_version_id,
        id("ver-1")
    );
    let revision = store.read_revision(
        &id("mem-1"),
        &id("ver-1"),
        std::slice::from_ref(&allowed_scope),
        &read_ctx,
    );
    assert_eq!(
        revision.result.unwrap().unwrap().memory_version_id,
        id("ver-1")
    );

    let aggregate_ctx = authorize(
        &store,
        AuthorizationOperation::MemoryReadAggregate,
        "mem-1",
        std::slice::from_ref(&allowed_scope),
    );
    assert_eq!(
        store
            .read_memory(
                &id("mem-1"),
                std::slice::from_ref(&allowed_scope),
                &aggregate_ctx,
            )
            .result
            .unwrap()
            .unwrap()
            .memory_id,
        id("mem-1")
    );

    let list_ctx = authorize(
        &store,
        AuthorizationOperation::MemoryListChanges,
        "changes-feed",
        std::slice::from_ref(&allowed_scope),
    );
    let changes = store.list_changes(
        None,
        std::slice::from_ref(&allowed_scope),
        10,
        "changes-feed",
        &list_ctx,
    );
    assert_eq!(changes.result.unwrap().records.len(), 1);
    assert!(changes.audit.allowed);
}

#[test]
fn unauthorized_scope_fails_closed_without_storage_side_effects() {
    let sqlite = SqliteMemoryStorage::in_memory().unwrap();
    let (registry, domain) = setup_registry();
    let authority = TestAuthority;
    let audience = AuthorizationAudience::new("memory-store").unwrap();
    let mut store = AuthorizedMemoryStore::new(sqlite, &authority, &registry, &domain, audience);
    let granted = scope("scope-granted", "ns-granted");
    let denied = scope("scope-denied", "ns-denied");
    let context = authorize(
        &store,
        AuthorizationOperation::MemoryCreate,
        "mem-denied",
        std::slice::from_ref(&granted),
    );
    let outcome = store.create_memory(
        sample_memory("mem-denied", vec![denied.clone()]),
        std::slice::from_ref(&denied),
        &context,
    );
    assert_eq!(outcome.result, Err(AuthorizedStoreError::ScopeMismatch));
    assert!(!outcome.audit.allowed);

    let raw = store.into_storage();
    assert_eq!(
        raw.read_memory(&id("mem-denied"), std::slice::from_ref(&denied))
            .unwrap(),
        None
    );
}

#[test]
fn unavailable_authority_rejects_authorization_fail_closed() {
    let sqlite = SqliteMemoryStorage::in_memory().unwrap();
    let (registry, domain) = setup_registry();
    let authority = UnavailableAuthorizationAuthority;
    let audience = AuthorizationAudience::new("memory-store").unwrap();
    let store =
        AuthorizedMemoryStore::new(sqlite, &authority, &registry, &domain, audience.clone());
    let granted = scope("scope-alpha", "ns-alpha");
    let principal = PrincipalRef::new("principal-alice").unwrap();
    let resource = AuthorizationResourceRef::new("mem-unavailable").unwrap();
    let scope_set = ScopeSet::new(vec![granted]).unwrap();
    let request = AuthorizationRequest::new(
        principal.clone(),
        AuthorizationOperation::MemoryCreate,
        resource.clone(),
        scope_set.clone(),
        audience.clone(),
        RequestContextRef::new("request-unavailable").unwrap(),
    );
    let target = AuthorizationTarget::new(
        principal,
        AuthorizationOperation::MemoryCreate,
        resource,
        scope_set,
        audience,
    );

    assert!(matches!(
        store.authorize(&request, target),
        Err(AuthorizedStoreError::Authorization(
            AuthorizationError::AuthorityUnavailable
        ))
    ));
}
