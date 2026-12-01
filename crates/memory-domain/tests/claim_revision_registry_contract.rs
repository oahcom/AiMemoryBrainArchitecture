use memory_domain::{
    ClaimRef, ClaimRevision, ClaimRevisionRef, ClaimRevisionRegistry, DomainError, EpistemicStatus,
    OpaqueId, ScopeKind, ScopeRef, TimeValue,
};

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: OpaqueId::new("scope-1").unwrap(),
        scope_kind: ScopeKind::User,
        namespace_key: "user:scope-1".into(),
    }
}

fn initial_with_object(revision: &str, claim: &str, object: &str) -> ClaimRevision {
    ClaimRevision::initial(
        ClaimRevisionRef::new(revision).unwrap(),
        ClaimRef::new(claim).unwrap(),
        "subject".into(),
        "predicate".into(),
        object.into(),
        "affirm".into(),
        vec![],
        EpistemicStatus::Observed,
        TimeValue::Unknown,
        vec![],
        vec![],
        "2026-01-01T00:00:00Z".into(),
        "initial".into(),
        vec![scope()],
    )
    .unwrap()
}

fn initial(revision: &str, claim: &str) -> ClaimRevision {
    initial_with_object(revision, claim, "initial-value")
}

fn successor(revision: &str, parent: &ClaimRevision, object: &str) -> ClaimRevision {
    ClaimRevision::successor(
        ClaimRevisionRef::new(revision).unwrap(),
        parent.claim_ref().clone(),
        parent,
        "subject".into(),
        "predicate".into(),
        object.into(),
        "affirm".into(),
        vec![],
        EpistemicStatus::Observed,
        TimeValue::Unknown,
        vec![],
        vec![],
        "2026-01-02T00:00:00Z".into(),
        "correction".into(),
        vec![scope()],
    )
    .unwrap()
}

// I-1: 锁定当前行为，非规格要求。
// UnknownClaimRevision 必须在失败时保持现有 accepted/head 状态。
#[test]
fn accepting_unregistered_revision_preserves_registry_state() {
    let existing = initial("revision-existing", "claim-1");

    let existing_ref = existing.revision_ref().clone();
    let claim_ref = existing.claim_ref().clone();
    let unknown_ref = ClaimRevisionRef::new("revision-unknown").unwrap();

    let mut registry = ClaimRevisionRegistry::default();

    registry.register(existing).unwrap();
    registry.accept(&existing_ref).unwrap();

    assert_eq!(
        registry.accept(&unknown_ref),
        Err(DomainError::UnknownClaimRevision)
    );

    assert!(registry.is_accepted(&existing_ref));
    assert!(!registry.is_accepted(&unknown_ref));

    assert_eq!(
        registry.resolve_head(&claim_ref).unwrap().revision_ref(),
        &existing_ref
    );

    assert!(registry.resolve_exact(&unknown_ref).is_none());
}

// I-2: 锁定当前行为，非规格要求。
// register 使 revision 可精确解析，但不隐式 accept 或建立 head。
#[test]
fn registering_revision_does_not_establish_head() {
    let revision = initial("revision-1", "claim-1");

    let revision_ref = revision.revision_ref().clone();
    let claim_ref = revision.claim_ref().clone();

    let mut registry = ClaimRevisionRegistry::default();

    registry.register(revision).unwrap();

    assert!(registry.revision(&revision_ref).is_some());
    assert!(registry.resolve_exact(&revision_ref).is_some());

    assert!(!registry.is_accepted(&revision_ref));
    assert!(registry.resolve_head(&claim_ref).is_none());
}

// I-4: 重复 ref 不得覆盖已经接受的 revision。
// 锁定当前行为，非规格要求：重复注册返回的具体错误变体及状态保持。
#[test]
fn duplicate_registration_cannot_replace_accepted_revision() {
    let original = initial_with_object("revision-1", "claim-1", "original-value");

    let duplicate = initial_with_object("revision-1", "claim-1", "replacement-value");

    let revision_ref = original.revision_ref().clone();
    let claim_ref = original.claim_ref().clone();

    let mut registry = ClaimRevisionRegistry::default();

    registry.register(original).unwrap();
    registry.accept(&revision_ref).unwrap();

    assert_eq!(
        registry.register(duplicate),
        Err(DomainError::DuplicateClaimRevisionRef)
    );

    assert!(registry.is_accepted(&revision_ref));

    assert_eq!(
        registry.revision(&revision_ref).unwrap().object(),
        "original-value"
    );

    assert_eq!(
        registry.resolve_exact(&revision_ref).unwrap().object(),
        "original-value"
    );

    assert_eq!(
        registry.resolve_head(&claim_ref).unwrap().revision_ref(),
        &revision_ref
    );
}

// I-3R: 血缘回退必须拒绝。
// 依据 typed-reference-and-scope-semantics.md:85（monotonic per-Claim sequence，
// one parent except genesis）与 lifecycle-model.md:128（stale writer receives
// conflict，禁止 last-write-wins）。这里断言的是 parent/head 单调性这一可观测
// 代理性质：ClaimRevision 没有 sequence 字段，测试不假装断言了序列号。
#[test]
fn stale_ancestor_successor_is_rejected_without_head_rollback() {
    let a = initial("revision-a", "claim-1");
    let b = successor("revision-b", &a, "value-b");
    let c = successor("revision-c", &b, "value-c");
    let d = successor("revision-d", &a, "value-d");

    let a_ref = a.revision_ref().clone();
    let b_ref = b.revision_ref().clone();
    let c_ref = c.revision_ref().clone();
    let d_ref = d.revision_ref().clone();
    let claim_ref = a.claim_ref().clone();

    let mut registry = ClaimRevisionRegistry::default();

    registry.register(a).unwrap();
    registry.register(b).unwrap();
    registry.register(c).unwrap();
    registry.register(d).unwrap();

    assert_eq!(registry.accept(&a_ref), Ok(()));
    assert_eq!(registry.accept(&b_ref), Ok(()));
    assert_eq!(registry.accept(&c_ref), Ok(()));

    assert_eq!(registry.accept(&d_ref), Err(DomainError::StaleVersion));

    assert!(!registry.is_accepted(&d_ref));

    assert_eq!(
        registry.resolve_head(&claim_ref).unwrap().revision_ref(),
        &c_ref
    );

    assert_eq!(
        registry.resolve_exact(&b_ref).unwrap().revision_ref(),
        &b_ref
    );
}

// I-6: 锁定当前行为，非规格要求。
// 不同 ClaimRef 的 head 必须相互隔离。
#[test]
fn accepted_revisions_keep_claim_heads_isolated() {
    let claim_a = initial("revision-a", "claim-a");
    let claim_b = initial("revision-b", "claim-b");

    let revision_a_ref = claim_a.revision_ref().clone();
    let revision_b_ref = claim_b.revision_ref().clone();

    let claim_a_ref = claim_a.claim_ref().clone();
    let claim_b_ref = claim_b.claim_ref().clone();

    let mut registry = ClaimRevisionRegistry::default();

    registry.register(claim_a).unwrap();
    registry.register(claim_b).unwrap();

    assert_eq!(registry.accept(&revision_a_ref), Ok(()));

    assert!(registry.is_accepted(&revision_a_ref));
    assert!(!registry.is_accepted(&revision_b_ref));

    assert_eq!(
        registry.resolve_head(&claim_a_ref).unwrap().revision_ref(),
        &revision_a_ref
    );

    assert!(registry.resolve_head(&claim_b_ref).is_none());

    assert_eq!(registry.accept(&revision_b_ref), Ok(()));

    assert!(registry.is_accepted(&revision_a_ref));
    assert!(registry.is_accepted(&revision_b_ref));

    assert_eq!(
        registry.resolve_head(&claim_a_ref).unwrap().revision_ref(),
        &revision_a_ref
    );

    assert_eq!(
        registry.resolve_head(&claim_b_ref).unwrap().revision_ref(),
        &revision_b_ref
    );
}

// I-9: serde 可以绕过 ClaimRevision 构造器（见 src/lib.rs:738-740 的
// validate_parent 说明），registry 作为加载方必须重新验证 parent 与 child
// 的 Claim 身份一致。
#[test]
fn grafted_cross_claim_parent_is_rejected() {
    let parent = initial("revision-parent", "claim-a");
    let valid_child = successor("revision-child", &parent, "child-value");

    let parent_ref = parent.revision_ref().clone();
    let claim_a_ref = parent.claim_ref().clone();
    let claim_b_ref = ClaimRef::new("claim-b").unwrap();

    // 通过 serde 序列化合法 child，只修改 claim_ref，
    // 避免手工重建私有字段或依赖不确定的 JSON 表示。
    let mut serialized = serde_json::to_value(&valid_child).unwrap();
    serialized["claim_ref"] = serde_json::to_value(&claim_b_ref).unwrap();

    let grafted: ClaimRevision = serde_json::from_value(serialized).unwrap();
    let grafted_ref = grafted.revision_ref().clone();

    assert_eq!(grafted.parent_revision_ref(), Some(&parent_ref));
    assert_eq!(grafted.claim_ref(), &claim_b_ref);

    let mut registry = ClaimRevisionRegistry::default();

    registry.register(parent).unwrap();
    registry.register(grafted).unwrap();

    assert_eq!(registry.accept(&parent_ref), Ok(()));

    assert_eq!(
        registry.accept(&grafted_ref),
        Err(DomainError::InvalidParent)
    );

    assert!(!registry.is_accepted(&grafted_ref));

    assert_eq!(
        registry.resolve_head(&claim_a_ref).unwrap().revision_ref(),
        &parent_ref
    );

    assert!(registry.resolve_head(&claim_b_ref).is_none());
}
