use memory_context::orthogonal::thinking_view::{
    RecoverableRef, RetentionPolicy, ThinkingView, ThinkingWindow,
};
use memory_context::{
    content_hash_for, select_within_budget, ContextBudget, ContextCandidate, ContextIdentity,
    ContextTier,
};
use memory_domain::{MemoryLifecycle, OpaqueId, ScopeKind, ScopeRef};

fn oid(value: &str) -> OpaqueId {
    OpaqueId::new(value).unwrap()
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: oid("scope-1"),
        scope_kind: ScopeKind::User,
        namespace_key: "user-1".into(),
    }
}

fn identity(scope: &ScopeRef) -> ContextIdentity {
    ContextIdentity {
        context_id: oid("context-1"),
        scope_refs: vec![scope.clone()],
        agent_id: oid("agent-1"),
        agent_instance_id: oid("instance-1"),
        session_id: oid("session-1"),
        task_id: None,
        environment_id: None,
        purpose: "integration-test".into(),
        schema_version: "1".into(),
    }
}

fn candidate(n: usize, scope: &ScopeRef) -> ContextCandidate {
    let content = format!("historical assistant content {n}");
    ContextCandidate {
        entry_id: oid(&format!("entry-{n}")),
        memory_id: oid(&format!("memory-{n}")),
        memory_version_id: oid(&format!("version-{n}")),
        memory_lifecycle: MemoryLifecycle::Active,
        scope_refs: vec![scope.clone()],
        tier: ContextTier::P0,
        priority: 10,
        activation_reason: "test evidence".into(),
        content_hash: content_hash_for(&content),
        rendered_content: content,
        source_refs: vec![oid(&format!("source-{n}"))],
        evidence_refs: vec![],
        epistemic_qualifiers: vec![],
        taint: memory_domain::TaintSet::clean(),
    }
}

fn view(summary: &str, reference: RecoverableRef, retention: RetentionPolicy) -> ThinkingView {
    ThinkingView::new(summary.into(), reference, retention).unwrap()
}

fn window_digest(window: &ThinkingWindow) -> String {
    content_hash_for(&serde_json::to_string(window).unwrap())
}

#[test]
fn rt09_thinking_window_is_isolated_from_context_selection() {
    let scope = scope();
    let identity = identity(&scope);
    let candidates = vec![candidate(1, &scope), candidate(2, &scope)];
    let budget = ContextBudget {
        max_entries: 1,
        max_rendered_bytes: 4096,
    };
    let expected = select_within_budget(&identity, &budget, candidates.clone()).unwrap();
    let hashes: Vec<_> = candidates.iter().map(|c| c.content_hash.clone()).collect();

    let mut window = ThinkingWindow::new(2);
    window.views.push(view(
        "summary one",
        RecoverableRef::InlineBody {
            content: "body one".into(),
        },
        RetentionPolicy::SessionScoped,
    ));
    window.views.push(view(
        "summary two",
        RecoverableRef::InlineBody {
            content: "body two".into(),
        },
        RetentionPolicy::SessionScoped,
    ));

    window.views[0] = view(
        "mutated summary",
        RecoverableRef::InlineBody {
            content: "mutated body".into(),
        },
        RetentionPolicy::RetainSteps(3),
    );
    window.views.push(view(
        "third",
        RecoverableRef::BodyAlias {
            alias: "body-3".into(),
        },
        RetentionPolicy::SessionScoped,
    ));
    window.trim_to_k();

    assert_eq!(
        expected,
        select_within_budget(&identity, &budget, candidates.clone()).unwrap()
    );
    assert_eq!(
        hashes,
        candidates
            .iter()
            .map(|c| c.content_hash.clone())
            .collect::<Vec<_>>()
    );
    assert_eq!(window.views.len(), 2);
}

#[test]
fn rt09_window_digest_changes_for_every_semantic_mutation() {
    let original = || {
        let mut window = ThinkingWindow::new(2);
        window.views.push(view(
            "summary",
            RecoverableRef::InlineBody {
                content: "body".into(),
            },
            RetentionPolicy::SessionScoped,
        ));
        window
    };
    let baseline = window_digest(&original());

    let mut changed = original();
    changed.views[0] = view(
        "changed summary",
        RecoverableRef::InlineBody {
            content: "body".into(),
        },
        RetentionPolicy::SessionScoped,
    );
    assert_ne!(baseline, window_digest(&changed));

    let mut changed = original();
    changed.views[0] = view(
        "summary",
        RecoverableRef::InlineBody {
            content: "changed body".into(),
        },
        RetentionPolicy::SessionScoped,
    );
    assert_ne!(baseline, window_digest(&changed));

    let mut changed = original();
    changed.views[0] = view(
        "summary",
        RecoverableRef::InlineBody {
            content: "body".into(),
        },
        RetentionPolicy::RetainSteps(5),
    );
    assert_ne!(baseline, window_digest(&changed));

    let mut changed = original();
    changed.views[0] = view(
        "summary",
        RecoverableRef::BodyAlias {
            alias: "body-alias".into(),
        },
        RetentionPolicy::SessionScoped,
    );
    assert_ne!(baseline, window_digest(&changed));
}

#[test]
fn rt09_unrecoverable_references_fail_closed_on_new_and_deserialize() {
    let invalid = [
        RecoverableRef::DigestOnly {
            content_hash: "sha256:only".into(),
        },
        RecoverableRef::BodyAlias {
            alias: String::new(),
        },
        RecoverableRef::HostMessageAnchor {
            message_id: String::new(),
        },
        RecoverableRef::InlineBody {
            content: String::new(),
        },
    ];

    for reference in invalid {
        assert!(ThinkingView::new(
            "summary".into(),
            reference.clone(),
            RetentionPolicy::SessionScoped,
        )
        .is_err());

        let serialized = serde_json::json!({
            "summary": "summary",
            "recoverable_ref": reference,
            "retention": RetentionPolicy::SessionScoped,
        });
        assert!(serde_json::from_str::<ThinkingView>(&serialized.to_string()).is_err());
    }
}
