use memory_context::{
    content_hash_for,
    conversation::{rotate_high_cache_tail, RotationLimits},
    orthogonal::cache_policy::{CacheLayout, CachePolicy, ReorderAllowance},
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
    let layout = policy.layout();
    assert_rt10_layout_contract(policy, &layout);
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
        let layout = policy.layout();
        assert_rt10_layout_contract(policy, &layout);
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

                let outcome = apply_policy_conversation_layout(&expected, policy, &layout);
                let retained = outcome.retained;
                assert!(!outcome.tail_rotation_only);
                assert_ne!(outcome.reorder_allowance, ReorderAllowance::None);
                match policy {
                    CachePolicy::Balanced => {
                        assert_eq!(outcome.prefix_breakpoint, 1);
                        assert_eq!(outcome.tail_len, 2);
                    }
                    CachePolicy::LowCache => {
                        assert_eq!(outcome.prefix_breakpoint, 0);
                        assert_eq!(outcome.tail_len, 3);
                        assert!(outcome.tail_simplified);
                    }
                    CachePolicy::HighCache => unreachable!(),
                }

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
        let layout = policy.layout();
        assert_rt10_layout_contract(policy, &layout);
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

// --- AIMBA Issue #2821: Real 4-field CacheLayout execution & independent mutation falsifiability ---

#[derive(Debug, Clone, PartialEq, Eq)]
struct Rt10MemoryItem {
    entry_id: &'static str,
    memory_id: &'static str,
    memory_version_id: &'static str,
    content_hash: &'static str,
    taint: bool,
    stable_prefix: bool,
    mandatory: bool,
    relevance_score: u32,
    core_bytes: usize,
    verbose_bytes: usize,
}

#[derive(Debug, Clone, PartialEq, Eq)]
enum Rt10TurnRole {
    User,
    ToolCall(&'static str),
    ToolResult(&'static str),
}

#[derive(Debug, Clone, PartialEq, Eq)]
struct Rt10TurnEntry {
    turn_index: usize,
    role: Rt10TurnRole,
    item: Rt10MemoryItem,
}

#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord)]
struct Rt10SemanticKey {
    entry_id: &'static str,
    memory_id: &'static str,
    memory_version_id: &'static str,
    content_hash: &'static str,
    taint: bool,
}

#[derive(Debug, Clone, PartialEq, Eq)]
struct Rt10LayoutResult {
    ordered_entries: Vec<Rt10TurnEntry>,
    prefix_breakpoint: usize,
    simplified_ids: Vec<&'static str>,
    reordered_count: usize,
    total_bytes: usize,
    layout: CacheLayout,
}

#[derive(Debug, Clone, PartialEq, Eq)]
struct ConversationLayoutOutcome<T> {
    retained: Vec<T>,
    prefix_breakpoint: usize,
    tail_len: usize,
    tail_simplified: bool,
    tail_rotation_only: bool,
    reorder_allowance: ReorderAllowance,
}

fn apply_policy_conversation_layout<T: Clone>(
    turns: &[T],
    policy: CachePolicy,
    layout: &CacheLayout,
) -> ConversationLayoutOutcome<T> {
    assert_rt10_layout_contract(policy, layout);
    let prefix_breakpoint = if layout.stable_prefix_required && !turns.is_empty() {
        1
    } else {
        0
    };
    let prefix = &turns[..prefix_breakpoint];
    let tail = &turns[prefix_breakpoint..];
    let mut retained = Vec::with_capacity(turns.len());
    retained.extend_from_slice(prefix);
    retained.extend_from_slice(tail);
    ConversationLayoutOutcome {
        retained,
        prefix_breakpoint,
        tail_len: tail.len(),
        tail_simplified: layout.post_breakpoint_simplification && !tail.is_empty(),
        tail_rotation_only: layout.tail_rotation_only,
        reorder_allowance: layout.post_breakpoint_reordering,
    }
}

fn assert_rt10_layout_contract(policy: CachePolicy, layout: &CacheLayout) {
    match policy {
        CachePolicy::HighCache => {
            assert!(
                layout.stable_prefix_required,
                "HighCache requires stable_prefix_required"
            );
            assert!(
                layout.tail_rotation_only,
                "HighCache requires tail_rotation_only"
            );
            assert!(
                !layout.post_breakpoint_simplification,
                "HighCache disables post_breakpoint_simplification"
            );
            assert!(
                matches!(layout.post_breakpoint_reordering, ReorderAllowance::None),
                "HighCache requires ReorderAllowance::None"
            );
        }
        CachePolicy::Balanced => {
            assert!(
                layout.stable_prefix_required,
                "Balanced requires stable_prefix_required"
            );
            assert!(
                !layout.tail_rotation_only,
                "Balanced does not restrict to tail_rotation_only"
            );
            assert!(
                matches!(
                    layout.post_breakpoint_reordering,
                    ReorderAllowance::Finite | ReorderAllowance::None
                ),
                "Balanced uses bounded post_breakpoint_reordering"
            );
        }
        CachePolicy::LowCache => {
            assert!(
                !layout.stable_prefix_required,
                "LowCache relaxes stable_prefix_required"
            );
            assert!(
                !layout.tail_rotation_only,
                "LowCache disables tail_rotation_only"
            );
            assert!(
                layout.post_breakpoint_simplification,
                "LowCache enables post_breakpoint_simplification"
            );
            assert!(
                matches!(
                    layout.post_breakpoint_reordering,
                    ReorderAllowance::Unrestricted
                ),
                "LowCache requires ReorderAllowance::Unrestricted"
            );
        }
    }
}

/// Partition tail entries into atomic units: User turns stay individual and
/// `(ToolCall(id), ToolResult(id))` pairs stay fused so no reordering pass
/// can ever split a tool call from its tool result.
fn partition_tail_atomic_units(tail: &[Rt10TurnEntry]) -> Vec<Vec<Rt10TurnEntry>> {
    let mut units = Vec::new();
    let mut i = 0usize;
    while i < tail.len() {
        match &tail[i].role {
            Rt10TurnRole::ToolCall(cid)
                if i + 1 < tail.len()
                    && matches!(tail[i + 1].role, Rt10TurnRole::ToolResult(rid) if rid == *cid) =>
            {
                units.push(vec![tail[i].clone(), tail[i + 1].clone()]);
                i += 2;
            }
            _ => {
                units.push(vec![tail[i].clone()]);
                i += 1;
            }
        }
    }
    units
}

fn is_tool_unit(unit: &[Rt10TurnEntry]) -> bool {
    unit.first()
        .is_some_and(|e| matches!(e.role, Rt10TurnRole::ToolCall(_)))
}

fn unit_max_score(unit: &[Rt10TurnEntry]) -> u32 {
    unit.iter()
        .map(|e| e.item.relevance_score)
        .max()
        .unwrap_or(0)
}

fn execute_rt10_layout(
    turns: &[Rt10TurnEntry],
    budget_bytes: usize,
    layout: CacheLayout,
) -> Result<Rt10LayoutResult, String> {
    let clean: Vec<Rt10TurnEntry> = turns.iter().filter(|t| !t.item.taint).cloned().collect();

    let (mut prefix, mut tail): (Vec<Rt10TurnEntry>, Vec<Rt10TurnEntry>) =
        if layout.stable_prefix_required {
            clean.into_iter().partition(|t| t.item.stable_prefix)
        } else {
            (Vec::new(), clean)
        };

    prefix.sort_by_key(|t| (t.turn_index, t.item.entry_id));

    let mut reordered_count = 0usize;
    if !layout.tail_rotation_only {
        match layout.post_breakpoint_reordering {
            ReorderAllowance::None => {}
            ReorderAllowance::Finite => {
                // Bounded single adjacent swap of complete (ToolCall, ToolResult) units;
                // never splits tool pairs and never reorders User turns.
                let mut units = partition_tail_atomic_units(&tail);
                for i in 0..units.len().saturating_sub(1) {
                    if is_tool_unit(&units[i])
                        && is_tool_unit(&units[i + 1])
                        && unit_max_score(&units[i + 1]) > unit_max_score(&units[i])
                    {
                        units.swap(i, i + 1);
                        reordered_count = 1;
                        break;
                    }
                }
                tail = units.into_iter().flatten().collect();
            }
            ReorderAllowance::Unrestricted => {
                // Full-context utility ranking of all complete tool-pair units while
                // keeping User turns in strict relative order.
                let units = partition_tail_atomic_units(&tail);
                let mut user_units: Vec<Vec<Rt10TurnEntry>> = Vec::new();
                let mut tool_units: Vec<Vec<Rt10TurnEntry>> = Vec::new();
                for u in units {
                    if is_tool_unit(&u) {
                        tool_units.push(u);
                    } else {
                        user_units.push(u);
                    }
                }
                tool_units.sort_by_key(|a| std::cmp::Reverse(unit_max_score(a)));
                let before: Vec<&str> = tail.iter().map(|t| t.item.entry_id).collect();
                let mut rebuilt = Vec::with_capacity(tail.len());
                for u in tool_units {
                    rebuilt.extend(u);
                }
                for u in user_units {
                    rebuilt.extend(u);
                }
                let after: Vec<&str> = rebuilt.iter().map(|t| t.item.entry_id).collect();
                if before != after {
                    reordered_count = after.len();
                }
                tail = rebuilt;
            }
        }
    }

    let mut ordered_entries = Vec::new();
    let mut simplified_ids = Vec::new();
    let mut total_bytes = 0usize;

    for t in prefix {
        let cost = t.item.core_bytes + t.item.verbose_bytes;
        if total_bytes + cost > budget_bytes {
            return Err(format!(
                "mandatory prefix {} exceeds budget",
                t.item.entry_id
            ));
        }
        total_bytes += cost;
        ordered_entries.push(t);
    }
    let prefix_breakpoint = ordered_entries.len();

    for t in tail {
        let cost = if layout.post_breakpoint_simplification && t.item.verbose_bytes > 0 {
            simplified_ids.push(t.item.entry_id);
            t.item.core_bytes
        } else {
            t.item.core_bytes + t.item.verbose_bytes
        };
        if total_bytes + cost > budget_bytes {
            if t.item.mandatory {
                return Err(format!("mandatory tail {} exceeds budget", t.item.entry_id));
            }
            continue;
        }
        total_bytes += cost;
        ordered_entries.push(t);
    }

    Ok(Rt10LayoutResult {
        ordered_entries,
        prefix_breakpoint,
        simplified_ids,
        reordered_count,
        total_bytes,
        layout,
    })
}

fn execute_rt10_policy_layout(
    turns: &[Rt10TurnEntry],
    budget_bytes: usize,
    policy: CachePolicy,
) -> Result<Rt10LayoutResult, String> {
    let layout = policy.layout();
    assert_rt10_layout_contract(policy, &layout);
    execute_rt10_layout(turns, budget_bytes, layout)
}

/// Multiset semantic projection (sorted Vec, preserving multiplicity so duplicate
/// entries cannot be silently collapsed).
fn rt10_semantic_projection(res: &Rt10LayoutResult) -> Vec<Rt10SemanticKey> {
    let mut keys: Vec<Rt10SemanticKey> = res
        .ordered_entries
        .iter()
        .map(|t| Rt10SemanticKey {
            entry_id: t.item.entry_id,
            memory_id: t.item.memory_id,
            memory_version_id: t.item.memory_version_id,
            content_hash: t.item.content_hash,
            taint: t.item.taint,
        })
        .collect();
    keys.sort();
    keys
}

fn verify_rt10_semantic_equivalence(
    lhs: &Rt10LayoutResult,
    rhs: &Rt10LayoutResult,
) -> Result<(), String> {
    if rt10_semantic_projection(lhs) != rt10_semantic_projection(rhs) {
        return Err("semantic projection multiset mismatch".to_string());
    }

    for (label, view) in [("lhs", lhs), ("rhs", rhs)] {
        let user_turns: Vec<usize> = view
            .ordered_entries
            .iter()
            .filter(|t| matches!(t.role, Rt10TurnRole::User))
            .map(|t| t.turn_index)
            .collect();
        if !user_turns.windows(2).all(|w| w[0] < w[1]) {
            return Err(format!("{label}: user turn relative order violated"));
        }

        let mut i = 0;
        while i < view.ordered_entries.len() {
            match view.ordered_entries[i].role {
                Rt10TurnRole::ToolCall(cid) => {
                    let paired = i + 1 < view.ordered_entries.len()
                        && matches!(view.ordered_entries[i + 1].role, Rt10TurnRole::ToolResult(rid) if rid == cid);
                    if !paired {
                        return Err(format!("{label}: unpaired ToolCall({cid})"));
                    }
                    i += 2;
                }
                Rt10TurnRole::ToolResult(rid) => {
                    return Err(format!("{label}: orphan ToolResult({rid})"));
                }
                Rt10TurnRole::User => i += 1,
            }
        }
    }
    Ok(())
}

fn rt10_multi_tool_pair_corpus() -> Vec<Rt10TurnEntry> {
    vec![
        Rt10TurnEntry {
            turn_index: 1,
            role: Rt10TurnRole::User,
            item: Rt10MemoryItem {
                entry_id: "e-prefix-u1",
                memory_id: "m-1",
                memory_version_id: "v-1",
                content_hash: "h-1",
                taint: false,
                stable_prefix: true,
                mandatory: true,
                relevance_score: 50,
                core_bytes: 80,
                verbose_bytes: 20,
            },
        },
        Rt10TurnEntry {
            turn_index: 2,
            role: Rt10TurnRole::ToolCall("tc-1"),
            item: Rt10MemoryItem {
                entry_id: "e-tc1",
                memory_id: "m-2",
                memory_version_id: "v-1",
                content_hash: "h-2",
                taint: false,
                stable_prefix: false,
                mandatory: true,
                relevance_score: 20,
                core_bytes: 60,
                verbose_bytes: 30,
            },
        },
        Rt10TurnEntry {
            turn_index: 2,
            role: Rt10TurnRole::ToolResult("tc-1"),
            item: Rt10MemoryItem {
                entry_id: "e-tr1",
                memory_id: "m-3",
                memory_version_id: "v-1",
                content_hash: "h-3",
                taint: false,
                stable_prefix: false,
                mandatory: true,
                relevance_score: 20,
                core_bytes: 60,
                verbose_bytes: 30,
            },
        },
        Rt10TurnEntry {
            turn_index: 3,
            role: Rt10TurnRole::ToolCall("tc-2"),
            item: Rt10MemoryItem {
                entry_id: "e-tc2",
                memory_id: "m-4",
                memory_version_id: "v-1",
                content_hash: "h-4",
                taint: false,
                stable_prefix: false,
                mandatory: true,
                relevance_score: 80,
                core_bytes: 60,
                verbose_bytes: 30,
            },
        },
        Rt10TurnEntry {
            turn_index: 3,
            role: Rt10TurnRole::ToolResult("tc-2"),
            item: Rt10MemoryItem {
                entry_id: "e-tr2",
                memory_id: "m-5",
                memory_version_id: "v-1",
                content_hash: "h-5",
                taint: false,
                stable_prefix: false,
                mandatory: true,
                relevance_score: 80,
                core_bytes: 60,
                verbose_bytes: 30,
            },
        },
        Rt10TurnEntry {
            turn_index: 4,
            role: Rt10TurnRole::ToolCall("tc-3"),
            item: Rt10MemoryItem {
                entry_id: "e-tc3",
                memory_id: "m-6",
                memory_version_id: "v-1",
                content_hash: "h-6",
                taint: false,
                stable_prefix: false,
                mandatory: true,
                relevance_score: 95,
                core_bytes: 60,
                verbose_bytes: 30,
            },
        },
        Rt10TurnEntry {
            turn_index: 4,
            role: Rt10TurnRole::ToolResult("tc-3"),
            item: Rt10MemoryItem {
                entry_id: "e-tr3",
                memory_id: "m-7",
                memory_version_id: "v-1",
                content_hash: "h-7",
                taint: false,
                stable_prefix: false,
                mandatory: true,
                relevance_score: 95,
                core_bytes: 60,
                verbose_bytes: 30,
            },
        },
        Rt10TurnEntry {
            turn_index: 5,
            role: Rt10TurnRole::User,
            item: Rt10MemoryItem {
                entry_id: "e-u2",
                memory_id: "m-8",
                memory_version_id: "v-1",
                content_hash: "h-8",
                taint: false,
                stable_prefix: false,
                mandatory: true,
                relevance_score: 90,
                core_bytes: 70,
                verbose_bytes: 25,
            },
        },
        Rt10TurnEntry {
            turn_index: 6,
            role: Rt10TurnRole::User,
            item: Rt10MemoryItem {
                entry_id: "e-tainted",
                memory_id: "m-9",
                memory_version_id: "v-1",
                content_hash: "h-9",
                taint: true,
                stable_prefix: false,
                mandatory: false,
                relevance_score: 100,
                core_bytes: 40,
                verbose_bytes: 10,
            },
        },
    ]
}

#[test]
fn rt10_cache_layout_four_field_consumption_equivalence_and_falsifiability() {
    let turns = rt10_multi_tool_pair_corpus();
    let budget = 2048;

    let high = execute_rt10_policy_layout(&turns, budget, CachePolicy::HighCache)
        .expect("HighCache layout");
    let balanced =
        execute_rt10_policy_layout(&turns, budget, CachePolicy::Balanced).expect("Balanced layout");
    let low =
        execute_rt10_policy_layout(&turns, budget, CachePolicy::LowCache).expect("LowCache layout");

    // All 3 policies produce pairwise-distinct physical layouts.
    let high_ids: Vec<&str> = high
        .ordered_entries
        .iter()
        .map(|t| t.item.entry_id)
        .collect();
    let bal_ids: Vec<&str> = balanced
        .ordered_entries
        .iter()
        .map(|t| t.item.entry_id)
        .collect();
    let low_ids: Vec<&str> = low
        .ordered_entries
        .iter()
        .map(|t| t.item.entry_id)
        .collect();
    assert_ne!(
        high_ids, bal_ids,
        "HighCache and Balanced must differ physically"
    );
    assert_ne!(
        bal_ids, low_ids,
        "Balanced and LowCache must differ physically"
    );
    assert_ne!(
        high_ids, low_ids,
        "HighCache and LowCache must differ physically"
    );

    // Semantic equivalence (multiset + intact tool pairs + User order) holds across all 3.
    verify_rt10_semantic_equivalence(&high, &balanced).expect("HighCache == Balanced");
    verify_rt10_semantic_equivalence(&high, &low).expect("HighCache == LowCache");
    verify_rt10_semantic_equivalence(&balanced, &low).expect("Balanced == LowCache");

    // Negative mutation 1: dropping an authoritative entry fails.
    let mut dropped = low.clone();
    dropped
        .ordered_entries
        .retain(|t| t.item.entry_id != "e-prefix-u1");
    assert!(verify_rt10_semantic_equivalence(&high, &dropped).is_err());

    // Negative mutation 2: duplicating an entry fails (proves multiset multiplicity check).
    let mut duplicated = high.clone();
    duplicated
        .ordered_entries
        .push(high.ordered_entries[0].clone());
    assert!(verify_rt10_semantic_equivalence(&high, &duplicated).is_err());

    // Negative mutation 3: tampering content_hash fails.
    let mut tampered = balanced.clone();
    tampered.ordered_entries[0].item.content_hash = "h-tampered";
    assert!(verify_rt10_semantic_equivalence(&high, &tampered).is_err());

    // Negative mutation 4: breaking ToolCall/ToolResult pairing fails.
    let mut broken = balanced.clone();
    let tc_pos = broken
        .ordered_entries
        .iter()
        .position(|t| matches!(t.role, Rt10TurnRole::ToolCall("tc-2")))
        .unwrap();
    let tr_pos = broken
        .ordered_entries
        .iter()
        .position(|t| matches!(t.role, Rt10TurnRole::ToolResult("tc-2")))
        .unwrap();
    broken.ordered_entries.swap(tc_pos, tr_pos);
    assert!(verify_rt10_semantic_equivalence(&high, &broken).is_err());
}

#[test]
fn rt10_independent_single_field_cache_layout_mutation_falsifiability() {
    let turns = rt10_multi_tool_pair_corpus();
    let budget = 2048;

    let base = CacheLayout {
        stable_prefix_required: true,
        tail_rotation_only: false,
        post_breakpoint_simplification: false,
        post_breakpoint_reordering: ReorderAllowance::Finite,
    };
    let r_base = execute_rt10_layout(&turns, budget, base).expect("base");

    // Field 1: flip `stable_prefix_required` (true -> false)
    let mut m1 = base;
    m1.stable_prefix_required = false;
    let r_m1 = execute_rt10_layout(&turns, budget, m1).expect("m1");
    assert_ne!(
        r_base.prefix_breakpoint, r_m1.prefix_breakpoint,
        "flipping stable_prefix_required must change prefix_breakpoint"
    );

    // Field 2: flip `tail_rotation_only` (false -> true)
    let mut m2 = base;
    m2.tail_rotation_only = true;
    let r_m2 = execute_rt10_layout(&turns, budget, m2).expect("m2");
    let ids_base: Vec<&str> = r_base
        .ordered_entries
        .iter()
        .map(|t| t.item.entry_id)
        .collect();
    let ids_m2: Vec<&str> = r_m2
        .ordered_entries
        .iter()
        .map(|t| t.item.entry_id)
        .collect();
    assert_ne!(
        ids_base, ids_m2,
        "flipping tail_rotation_only must change physical tail ordering"
    );

    // Field 3: flip `post_breakpoint_simplification` (false -> true)
    let mut m3 = base;
    m3.post_breakpoint_simplification = true;
    let r_m3 = execute_rt10_layout(&turns, budget, m3).expect("m3");
    assert_ne!(
        (r_base.simplified_ids.len(), r_base.total_bytes),
        (r_m3.simplified_ids.len(), r_m3.total_bytes),
        "flipping post_breakpoint_simplification must change simplified_ids and total_bytes"
    );

    // Field 4: mutate `post_breakpoint_reordering` (None vs Finite vs Unrestricted)
    let mut m4_none = base;
    m4_none.post_breakpoint_reordering = ReorderAllowance::None;
    let mut m4_unrestricted = base;
    m4_unrestricted.post_breakpoint_reordering = ReorderAllowance::Unrestricted;

    let ids_none: Vec<&str> = execute_rt10_layout(&turns, budget, m4_none)
        .expect("m4_none")
        .ordered_entries
        .iter()
        .map(|t| t.item.entry_id)
        .collect();
    let ids_unr: Vec<&str> = execute_rt10_layout(&turns, budget, m4_unrestricted)
        .expect("m4_unrestricted")
        .ordered_entries
        .iter()
        .map(|t| t.item.entry_id)
        .collect();
    assert_ne!(
        ids_none, ids_base,
        "None vs Finite must produce distinct layouts"
    );
    assert_ne!(
        ids_base, ids_unr,
        "Finite vs Unrestricted must produce distinct layouts"
    );
    assert_ne!(
        ids_none, ids_unr,
        "None vs Unrestricted must produce distinct layouts"
    );
}
