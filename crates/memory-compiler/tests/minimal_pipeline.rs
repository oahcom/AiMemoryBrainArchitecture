use memory_compiler::pipeline::{
    deduplicate, invalidate_superseded, run_minimal_pipeline, trim_to_budget, CompilableCandidate,
    PipelineError,
};
use memory_context::{ContextBudget, ContextCandidate, ContextTier};
use memory_domain::{MemoryLifecycle, OpaqueId, ScopeKind, ScopeRef};

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("valid id")
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("scope"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:test".into(),
    }
}

fn candidate(entry: &str, tier: ContextTier, priority: i32, content: &str) -> ContextCandidate {
    ContextCandidate {
        entry_id: id(entry),
        memory_id: id(&format!("memory-{entry}")),
        memory_version_id: id(&format!("version-{entry}")),
        memory_lifecycle: MemoryLifecycle::Active,
        scope_refs: vec![scope()],
        tier,
        priority,
        activation_reason: "test".into(),
        rendered_content: content.into(),
        source_refs: vec![id("source")],
        evidence_refs: vec![],
        epistemic_qualifiers: vec![],
        content_hash: format!("sha256:test:{content}"),
    }
}

#[allow(clippy::too_many_arguments)]
fn compilable(
    entry: &str,
    tier: ContextTier,
    priority: i32,
    content: &str,
    identity: &str,
    revision: u64,
    required: bool,
) -> CompilableCandidate {
    CompilableCandidate::new(
        candidate(entry, tier, priority, content),
        identity,
        revision,
        required,
    )
    .expect("valid candidate")
}

fn budget(max_entries: usize, max_rendered_bytes: usize) -> ContextBudget {
    ContextBudget {
        max_entries,
        max_rendered_bytes,
    }
}

fn entry_ids(candidates: &[ContextCandidate]) -> Vec<&str> {
    candidates
        .iter()
        .map(|candidate| candidate.entry_id.as_str())
        .collect()
}

// --- dedupe ---------------------------------------------------------------

#[test]
fn dedupe_keeps_smallest_entry_id_for_same_content_hash() {
    let later = compilable("e-b", ContextTier::P1, 10, "same body", "fact:b", 1, false);
    let earlier = compilable("e-a", ContextTier::P1, 10, "same body", "fact:a", 1, false);

    let (kept, dropped) = deduplicate(vec![later, earlier]).expect("dedupe");

    assert_eq!(kept[0].candidate.entry_id, id("e-a"));
    assert_eq!(kept.len(), 1);
    assert_eq!(dropped.len(), 1);
    assert_eq!(dropped[0].kept_entry_id, id("e-a"));
}

#[test]
fn dedupe_collapses_same_identity_and_revision_even_with_different_content() {
    let winner = compilable(
        "e-y",
        ContextTier::P2,
        3,
        "first wording",
        "fact:tz",
        4,
        false,
    );
    let loser = compilable(
        "e-z",
        ContextTier::P2,
        3,
        "second wording",
        "fact:tz",
        4,
        false,
    );

    let (kept, dropped) = deduplicate(vec![winner, loser]).expect("dedupe");

    assert_eq!(kept.len(), 1);
    assert_eq!(kept[0].candidate.entry_id, id("e-y"));
    assert_eq!(dropped.len(), 1);
    assert_eq!(dropped[0].kept_entry_id, id("e-y"));
}

#[test]
fn dedupe_keeps_every_distinct_candidate() {
    let first = compilable("e-1", ContextTier::P0, 1, "one", "fact:a", 1, false);
    let second = compilable("e-2", ContextTier::P1, 2, "two", "fact:b", 1, false);

    let (kept, dropped) = deduplicate(vec![first, second]).expect("dedupe");

    assert_eq!(kept.len(), 2);
    assert!(dropped.is_empty());
}

#[test]
fn dedupe_rejects_blank_content_hash() {
    let mut broken = candidate("e-1", ContextTier::P1, 10, "body");
    broken.content_hash = "  ".into();
    let broken = CompilableCandidate {
        candidate: broken,
        identity_key: "fact:x".into(),
        revision: 1,
        required: false,
    };

    assert_eq!(
        deduplicate(vec![broken]),
        Err(PipelineError::EmptyContentHash {
            entry_id: id("e-1")
        })
    );
}

// --- invalidation ---------------------------------------------------------

#[test]
fn invalidation_marks_older_revision_superseded() {
    let older = compilable("e-1", ContextTier::P1, 5, "v1", "fact:tz", 1, false);
    let newer = compilable("e-2", ContextTier::P1, 5, "v2", "fact:tz", 2, false);

    let (kept, invalidated) = invalidate_superseded(vec![older, newer]).expect("invalidate");

    assert_eq!(kept.len(), 1);
    assert_eq!(kept[0].candidate.entry_id, id("e-2"));
    assert_eq!(invalidated.len(), 1);
    assert_eq!(invalidated[0].candidate.entry_id, id("e-1"));
    assert_eq!(invalidated[0].superseded_by, id("e-2"));
}

#[test]
fn invalidation_is_order_independent() {
    let older = compilable("e-1", ContextTier::P1, 5, "v1", "fact:tz", 1, false);
    let newer = compilable("e-2", ContextTier::P1, 5, "v2", "fact:tz", 2, false);

    let forward = invalidate_superseded(vec![older.clone(), newer.clone()]).expect("forward");
    let reverse = invalidate_superseded(vec![newer, older]).expect("reverse");

    assert_eq!(forward, reverse);
}

#[test]
fn invalidation_leaves_distinct_identity_keys_alone() {
    let a = compilable("e-1", ContextTier::P1, 5, "a", "fact:a", 1, false);
    let b = compilable("e-2", ContextTier::P1, 5, "b", "fact:b", 9, false);

    let (kept, invalidated) = invalidate_superseded(vec![a, b]).expect("invalidate");

    assert_eq!(kept.len(), 2);
    assert!(invalidated.is_empty());
}

#[test]
fn invalidation_same_revision_tie_breaks_on_entry_id() {
    let winner = compilable("e-a", ContextTier::P1, 5, "a", "fact:tz", 7, false);
    let loser = compilable("e-b", ContextTier::P1, 5, "b", "fact:tz", 7, false);

    let (kept, invalidated) = invalidate_superseded(vec![loser, winner]).expect("invalidate");

    assert_eq!(kept.len(), 1);
    assert_eq!(kept[0].candidate.entry_id, id("e-a"));
    assert_eq!(invalidated[0].superseded_by, id("e-a"));
}

// --- budget trimming ------------------------------------------------------

#[test]
fn trim_keeps_everything_when_budget_fits() {
    let first = compilable("e-1", ContextTier::P1, 5, "aaaa", "fact:a", 1, false);
    let second = compilable("e-2", ContextTier::P0, 9, "bb", "fact:b", 1, false);

    let outcome = trim_to_budget(&budget(8, 1024), vec![first, second]).expect("trim");

    assert_eq!(entry_ids(&outcome.retained), vec!["e-2", "e-1"]);
    assert!(outcome.dropped.is_empty());
    assert!(!outcome.required_overflow);
}

#[test]
fn trim_drops_lowest_priority_first() {
    let low = compilable("e-1", ContextTier::P1, 1, "123456", "fact:a", 1, false);
    let high = compilable("e-2", ContextTier::P1, 9, "123456", "fact:b", 1, false);
    let middle = compilable("e-3", ContextTier::P1, 5, "123456", "fact:c", 1, false);

    let outcome = trim_to_budget(&budget(8, 6), vec![low, high, middle]).expect("trim");

    assert_eq!(entry_ids(&outcome.retained), vec!["e-2"]);
    assert_eq!(entry_ids(&outcome.dropped), vec!["e-1", "e-3"]);
}

#[test]
fn trim_never_drops_required_candidates() {
    let required = compilable("e-1", ContextTier::P0, 1, "1234567890", "fact:a", 1, true);
    let optional = compilable("e-2", ContextTier::P1, 99, "b", "fact:b", 1, false);

    let outcome = trim_to_budget(&budget(1, 4), vec![required, optional]).expect("trim");

    assert_eq!(entry_ids(&outcome.retained), vec!["e-1"]);
    assert_eq!(entry_ids(&outcome.dropped), vec!["e-2"]);
    assert!(outcome.required_overflow);
}

#[test]
fn trim_respects_entry_cap_with_stable_tie_break() {
    let third = compilable("e-c", ContextTier::P2, 5, "x", "fact:c", 1, false);
    let first = compilable("e-a", ContextTier::P2, 5, "y", "fact:a", 1, false);
    let second = compilable("e-b", ContextTier::P2, 5, "z", "fact:b", 1, false);

    let outcome = trim_to_budget(&budget(2, 1024), vec![third, first, second]).expect("trim");

    assert_eq!(entry_ids(&outcome.retained), vec!["e-a", "e-b"]);
    assert_eq!(entry_ids(&outcome.dropped), vec!["e-c"]);
}

#[test]
fn trim_rejects_zero_budget() {
    let only = compilable("e-1", ContextTier::P1, 5, "x", "fact:a", 1, false);

    assert_eq!(
        trim_to_budget(&budget(0, 10), vec![only.clone()]),
        Err(PipelineError::InvalidBudget)
    );
    assert_eq!(
        trim_to_budget(&budget(1, 0), vec![only]),
        Err(PipelineError::InvalidBudget)
    );
}

#[test]
fn pipeline_rejects_duplicate_entry_ids() {
    let first = compilable("e-1", ContextTier::P1, 5, "x", "fact:a", 1, false);
    let duplicate = compilable("e-1", ContextTier::P2, 1, "y", "fact:b", 1, false);

    assert_eq!(
        run_minimal_pipeline(&budget(8, 1024), vec![first, duplicate]),
        Err(PipelineError::DuplicateEntryId {
            entry_id: id("e-1")
        })
    );
}

// --- determinism ----------------------------------------------------------

fn mixed_candidates() -> Vec<CompilableCandidate> {
    let tiers = [
        ContextTier::P1,
        ContextTier::P0,
        ContextTier::P2,
        ContextTier::P1,
    ];
    let mut candidates = Vec::new();
    for index in 0..12u64 {
        let entry = format!("e{index:02}");
        let tier = tiers[(index % tiers.len() as u64) as usize];
        // e00/e01 share content, e02/e03 share identity+revision, e04/e05 share identity.
        let (content, identity, revision) = match index {
            0 => ("alpha".to_owned(), "fact:alpha", 1),
            1 => ("alpha".to_owned(), "fact:beta", 1),
            2 => ("gamma-1".to_owned(), "fact:gamma", 1),
            3 => ("gamma-2".to_owned(), "fact:gamma", 1),
            4 => ("delta-old".to_owned(), "fact:delta", 1),
            5 => ("delta-new".to_owned(), "fact:delta", 2),
            _ => (format!("body-{index}"), "fact:stable", 1),
        };
        candidates.push(compilable(
            &entry,
            tier,
            (index as i32 % 5) * 2,
            &content,
            identity,
            revision,
            index == 6,
        ));
    }
    candidates
}

#[test]
fn pipeline_is_byte_identical_across_100_runs() {
    let outcome = run_minimal_pipeline(&budget(3, 24), mixed_candidates()).expect("pipeline");
    assert!(!outcome.dropped_duplicates.is_empty());
    assert!(!outcome.invalidated.is_empty());
    assert!(!outcome.dropped_by_budget.is_empty());

    let baseline = serde_json::to_string(&outcome).expect("serialize");

    for _ in 0..100 {
        let serialized = serde_json::to_string(
            &run_minimal_pipeline(&budget(3, 24), mixed_candidates()).expect("pipeline"),
        )
        .expect("serialize");
        assert_eq!(serialized, baseline);
    }
}

#[test]
fn pipeline_is_invariant_under_input_permutation() {
    let mut reversed = mixed_candidates();
    reversed.reverse();

    let forward = serde_json::to_string(
        &run_minimal_pipeline(&budget(3, 24), mixed_candidates()).expect("pipeline"),
    )
    .expect("serialize");
    let backward =
        serde_json::to_string(&run_minimal_pipeline(&budget(3, 24), reversed).expect("pipeline"))
            .expect("serialize");

    assert_eq!(forward, backward);
}
