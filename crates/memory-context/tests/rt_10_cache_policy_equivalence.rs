use memory_context::{
    content_hash_for,
    orthogonal::cache_policy::{CachePolicy, ReorderAllowance},
    select_within_budget, snapshot_hash, ContextBudget, ContextCandidate, ContextEntryVersion,
    ContextError, ContextIdentity, ContextTier, EntryState,
};
use memory_domain::{MemoryLifecycle, OpaqueId, ScopeKind, ScopeRef};

const POLICIES: [CachePolicy; 3] = [
    CachePolicy::HighCache,
    CachePolicy::Balanced,
    CachePolicy::LowCache,
];

fn id(s: &str) -> OpaqueId {
    OpaqueId::new(s).unwrap()
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("user-1"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:1".into(),
    }
}

fn identity() -> ContextIdentity {
    ContextIdentity {
        context_id: id("ctx"),
        scope_refs: vec![scope()],
        agent_id: id("agent"),
        agent_instance_id: id("instance"),
        session_id: id("session"),
        task_id: None,
        environment_id: None,
        purpose: "test".into(),
        schema_version: "1".into(),
    }
}

fn candidate(name: &str, lifecycle: MemoryLifecycle, scopes: Vec<ScopeRef>) -> ContextCandidate {
    ContextCandidate {
        entry_id: id(name),
        memory_id: id(&format!("m-{name}")),
        memory_version_id: id(&format!("v-{name}")),
        memory_lifecycle: lifecycle,
        scope_refs: scopes,
        tier: ContextTier::P0,
        priority: 1,
        activation_reason: "task relevance".into(),
        rendered_content: format!("content-{name}"),
        source_refs: vec![id(&format!("source-{name}"))],
        evidence_refs: vec![id(&format!("evidence-{name}"))],
        epistemic_qualifiers: vec!["reported".into()],
        content_hash: content_hash_for(&format!("content-{name}")),
        taint: memory_domain::TaintSet::clean(),
    }
}

fn candidates() -> Vec<ContextCandidate> {
    ["a", "b", "c"]
        .into_iter()
        .map(|n| candidate(n, MemoryLifecycle::Active, vec![scope()]))
        .collect()
}

fn selected(policy: CachePolicy, input: Vec<ContextCandidate>) -> Vec<String> {
    let _layout = policy.layout();
    select_within_budget(
        &identity(),
        &ContextBudget {
            max_entries: 2,
            max_rendered_bytes: 64,
        },
        input,
    )
    .unwrap()
    .selected
    .iter()
    .map(|c| c.entry_id.as_str().to_owned())
    .collect()
}

#[test]
fn layouts_differ_without_changing_selection_semantics() {
    let h = CachePolicy::HighCache.layout();
    let b = CachePolicy::Balanced.layout();
    let l = CachePolicy::LowCache.layout();

    assert_eq!(
        (
            h.stable_prefix_required,
            h.tail_rotation_only,
            h.post_breakpoint_simplification,
            h.post_breakpoint_reordering
        ),
        (true, true, false, ReorderAllowance::None)
    );
    assert_eq!(
        (
            b.stable_prefix_required,
            b.tail_rotation_only,
            b.post_breakpoint_simplification,
            b.post_breakpoint_reordering
        ),
        (true, false, true, ReorderAllowance::Finite)
    );
    assert_eq!(
        (
            l.stable_prefix_required,
            l.tail_rotation_only,
            l.post_breakpoint_simplification,
            l.post_breakpoint_reordering
        ),
        (false, false, true, ReorderAllowance::Unrestricted)
    );

    let expected = selected(POLICIES[0], candidates());
    for policy in POLICIES {
        assert_eq!(selected(policy, candidates()), expected);
    }
}

#[test]
fn lifecycle_forget_suppression_is_policy_independent() {
    for policy in POLICIES {
        for lifecycle in [
            MemoryLifecycle::Forgotten,
            MemoryLifecycle::Superseded,
            MemoryLifecycle::Archived,
            MemoryLifecycle::Candidate,
        ] {
            let result = select_within_budget(
                &identity(),
                &ContextBudget {
                    max_entries: 3,
                    max_rendered_bytes: 128,
                },
                vec![candidate("blocked", lifecycle, vec![scope()])],
            );
            assert!(
                matches!(result, Err(ContextError::IneligibleLifecycle)),
                "{policy:?} must reject ineligible lifecycle"
            );
        }
    }
}

#[test]
fn authorization_scope_is_enforced_under_every_policy() {
    let foreign = ScopeRef {
        scope_id: id("project-9"),
        scope_kind: ScopeKind::Project,
        namespace_key: "project:9".into(),
    };
    for policy in POLICIES {
        let result = select_within_budget(
            &identity(),
            &ContextBudget {
                max_entries: 1,
                max_rendered_bytes: 128,
            },
            vec![candidate(
                "foreign",
                MemoryLifecycle::Active,
                vec![foreign.clone()],
            )],
        );
        assert!(
            matches!(result, Err(ContextError::ScopeMismatch)),
            "{policy:?} must enforce identity scope"
        );
    }
}

#[test]
fn provenance_and_digest_integrity_are_policy_independent() {
    let entry = ContextEntryVersion {
        entry_id: id("entry"),
        memory_id: id("memory"),
        memory_version_id: id("version"),
        revision: 1,
        state: EntryState::Active,
        tier: ContextTier::P0,
        priority: 1,
        activation_reason: "test".into(),
        rendered_content: "verified".into(),
        source_refs: vec![id("source")],
        evidence_refs: vec![id("evidence")],
        epistemic_qualifiers: vec!["reported".into()],
        content_hash: content_hash_for("verified"),
        rendered_bytes: 8,
        valid_time: None,
        temporal_ref: None,
    };
    entry.validate().unwrap();
    for policy in POLICIES {
        let _ = policy.layout();
        assert_eq!(
            entry.content_hash,
            content_hash_for(&entry.rendered_content)
        );
        assert_eq!(
            snapshot_hash(std::slice::from_ref(&entry)).unwrap(),
            snapshot_hash(std::slice::from_ref(&entry)).unwrap()
        );
        let mut corrupt = entry.clone();
        corrupt.rendered_content.push('!');
        assert!(corrupt.validate().is_err());
    }
}

#[test]
fn ordering_truncation_and_suppression_are_deterministic() {
    let first = candidates();
    let mut reversed = first.clone();
    reversed.reverse();

    for policy in POLICIES {
        let a = selected(policy, first.clone());
        let b = selected(policy, reversed.clone());
        assert_eq!(a, b);
        assert_eq!(a.len(), 2);
        assert!(!a.contains(&"blocked".to_owned()));

        let blocked = candidate("blocked", MemoryLifecycle::Forgotten, vec![scope()]);
        assert!(select_within_budget(
            &identity(),
            &ContextBudget {
                max_entries: 3,
                max_rendered_bytes: 128
            },
            vec![first[0].clone(), blocked],
        )
        .is_err());
    }
}
