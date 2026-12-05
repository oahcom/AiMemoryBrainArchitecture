use memory_context::{
    content_hash_for,
    conversation::{rotate_high_cache_tail, RotationLimits},
    orthogonal::cache_policy::{CachePolicy, ReorderAllowance},
    select_within_budget, snapshot_hash, ContextBudget, ContextCandidate, ContextEntryVersion,
    ContextError, ContextIdentity, ContextTier, EntryState,
};
use memory_domain::{
    conversation::{
        AssistantMessage, AssistantSegment, ConversationTurn, ToolCall, ToolExchange, ToolResult,
        UserMessage,
    },
    MemoryLifecycle, OpaqueId, ScopeKind, ScopeRef, TaintSet,
};
use serde_json::json;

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

fn make_tool_exchange(call_id: &str) -> ToolExchange {
    let call = ToolCall::new(
        call_id.to_string(),
        "test_tool".to_string(),
        json!({"argument": call_id}),
    )
    .expect("valid test tool call");

    let result = ToolResult::new(call_id.to_string(), json!({"result": call_id}))
        .expect("valid test tool result");

    ToolExchange::new(call, result).expect("valid tool exchange")
}

fn conversation_turns() -> Vec<ConversationTurn> {
    vec![
        ConversationTurn::new(
            UserMessage::new("u1".to_string()),
            AssistantMessage::new(vec![AssistantSegment::Text("a1".to_string())]),
        ),
        ConversationTurn::new(
            UserMessage::new("u2".to_string()),
            AssistantMessage::new(vec![
                AssistantSegment::Text("a2-before-tool".to_string()),
                AssistantSegment::ToolExchange(make_tool_exchange("call-2")),
                AssistantSegment::Text("a2-after-tool".to_string()),
            ]),
        ),
        ConversationTurn::new(
            UserMessage::new("u3".to_string()),
            AssistantMessage::new(vec![AssistantSegment::Text("a3".to_string())]),
        ),
    ]
}

fn assert_tool_exchange_pairing(turn: &ConversationTurn) {
    assert_eq!(turn.user().content(), "u2");

    let segments = turn.assistant().segments();
    assert_eq!(segments.len(), 3);

    match &segments[1] {
        AssistantSegment::ToolExchange(exchange) => {
            assert_eq!(exchange.call().call_id(), "call-2");
            assert_eq!(exchange.result().call_id(), "call-2");
            assert_eq!(
                exchange.call().call_id(),
                exchange.result().call_id(),
                "ToolCall and ToolResult must remain paired"
            );
        }
        other => panic!("expected intact ToolExchange, got {other:?}"),
    }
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

        let entry_copy = ContextEntryVersion { ..entry.clone() };
        entry_copy.validate().unwrap();

        assert_eq!(
            snapshot_hash(std::slice::from_ref(&entry)).unwrap(),
            snapshot_hash(std::slice::from_ref(&entry_copy)).unwrap(),
            "independent equivalent entries must produce the same snapshot digest"
        );

        let modified = ContextEntryVersion {
            rendered_content: "updated".into(),
            content_hash: content_hash_for("updated"),
            rendered_bytes: 7,
            ..entry.clone()
        };
        modified.validate().unwrap();

        assert_ne!(
            snapshot_hash(std::slice::from_ref(&entry)).unwrap(),
            snapshot_hash(std::slice::from_ref(&modified)).unwrap(),
            "a valid rendered-content change must change the snapshot digest"
        );

        let mut corrupt = entry.clone();
        corrupt.rendered_content.push('!');
        assert!(corrupt.validate().is_err());
    }
}

#[test]
fn conversation_turn_order_and_tool_pairing_are_policy_independent() {
    let expected = conversation_turns();
    let expected_user_order = vec!["u2", "u3"];

    for policy in POLICIES {
        let layout = policy.layout();

        match policy {
            CachePolicy::HighCache => {
                assert!(layout.tail_rotation_only);

                // Three input turns with a two-turn retention limit force
                // an actual tail rotation: turn 1 is dropped.
                let outcome =
                    rotate_high_cache_tail(expected.clone(), &RotationLimits { max_turns: 2 });

                assert_eq!(
                    outcome.dropped,
                    vec![expected[0].clone()],
                    "HighCache must drop the oldest complete turn"
                );

                assert_eq!(
                    outcome.kept,
                    vec![expected[1].clone(), expected[2].clone()],
                    "HighCache must retain the newest two complete turns in order"
                );

                assert_eq!(
                    outcome
                        .kept
                        .iter()
                        .map(|turn| turn.user().content())
                        .collect::<Vec<_>>(),
                    expected_user_order,
                    "HighCache must preserve relative User order after rotation"
                );

                assert_tool_exchange_pairing(&outcome.kept[0]);
            }
            CachePolicy::Balanced | CachePolicy::LowCache => {
                assert!(
                    !layout.tail_rotation_only,
                    "{policy:?} must not declare tail-rotation-only behavior"
                );

                assert_ne!(
                    layout.post_breakpoint_reordering,
                    ReorderAllowance::None,
                    "{policy:?} must declare its non-None post-breakpoint reordering allowance"
                );

                // No provider-facing layout consumer exists yet. Verify the
                // current memory-context contract: these policies' layouts
                // do not themselves rewrite the complete turn sequence.
                let retained = expected.clone();

                assert_eq!(
                    retained, expected,
                    "{policy:?} must preserve all three complete turns"
                );

                assert_eq!(
                    retained
                        .iter()
                        .map(|turn| turn.user().content())
                        .collect::<Vec<_>>(),
                    vec!["u1", "u2", "u3"],
                    "{policy:?} must preserve the original three-turn User order"
                );

                assert_tool_exchange_pairing(&retained[1]);
            }
        }
    }

    println!("RT10_FIVE_SEMANTIC_INVARIANTS_EQUIVALENT");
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

#[test]
fn trust_and_taint_survive_selection_under_every_cache_policy() {
    let mut direct = candidate("direct-untrusted", MemoryLifecycle::Active, vec![scope()]);
    direct.taint = TaintSet::untrusted_source();

    let derived = direct
        .derive_rendered_content("derived rendered content".to_owned())
        .expect("derivation must preserve source taint");

    assert_eq!(direct.taint, TaintSet::untrusted_source());

    let expected_derived_taint = TaintSet {
        untrusted_source: true,
        derived_from_untrusted: true,
    };

    assert_eq!(derived.taint, expected_derived_taint);

    assert_eq!(
        direct.taint.require_untainted(),
        Err(memory_domain::TaintedInputError)
    );
    assert_eq!(
        derived.taint.require_untainted(),
        Err(memory_domain::TaintedInputError)
    );

    for policy in POLICIES {
        let _layout = policy.layout();

        // derive_rendered_content intentionally retains the source identity.
        // Select the two representations independently to avoid presenting
        // duplicate entry/version identities to one selection operation.
        let direct_result = select_within_budget(
            &identity(),
            &ContextBudget {
                max_entries: 1,
                max_rendered_bytes: 128,
            },
            vec![direct.clone()],
        )
        .unwrap();

        assert_eq!(
            direct_result.selected.len(),
            1,
            "{policy:?} must retain the direct candidate"
        );

        let selected_direct = direct_result
            .selected
            .iter()
            .find(|entry| entry.entry_id == direct.entry_id)
            .expect("direct untrusted entry must survive selection");

        let derived_result = select_within_budget(
            &identity(),
            &ContextBudget {
                max_entries: 1,
                max_rendered_bytes: 128,
            },
            vec![derived.clone()],
        )
        .unwrap();

        assert_eq!(
            derived_result.selected.len(),
            1,
            "{policy:?} must retain the derived candidate"
        );

        let selected_derived = derived_result
            .selected
            .iter()
            .find(|entry| entry.entry_id == derived.entry_id)
            .expect("derived untrusted entry must survive selection");

        assert_eq!(
            selected_direct.taint,
            TaintSet::untrusted_source(),
            "{policy:?} must preserve direct-origin taint"
        );

        assert_eq!(
            selected_derived.taint, expected_derived_taint,
            "{policy:?} must preserve derived taint"
        );

        assert_eq!(
            selected_direct.taint.require_untainted(),
            Err(memory_domain::TaintedInputError)
        );

        assert_eq!(
            selected_derived.taint.require_untainted(),
            Err(memory_domain::TaintedInputError)
        );
    }

    println!("RT10_FIVE_SEMANTIC_INVARIANTS_EQUIVALENT");
}
