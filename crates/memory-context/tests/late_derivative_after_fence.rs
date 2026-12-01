use memory_context::{
    admit_derived_snapshot, build_context, content_hash_for, evaluate_derivative_publication,
    ContextBudget, ContextCandidate, ContextEntry, ContextError, ContextIdentity, ContextSnapshot,
    ContextTier, DependencyLedger, DerivativePublication, RegistrationBarrier, RegistrationRecord,
    RegistrationRecordError, TerminalDisposition,
};
use memory_domain::{MemoryLifecycle, OpaqueId, ScopeKind, ScopeRef};

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("test identifier must be non-empty")
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("scope-late-derivative"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:late-derivative".into(),
    }
}

fn identity() -> ContextIdentity {
    ContextIdentity {
        context_id: id("context-late-derivative"),
        scope_refs: vec![scope()],
        agent_id: id("agent-late-derivative"),
        agent_instance_id: id("agent-instance-late-derivative"),
        session_id: id("session-late-derivative"),
        task_id: None,
        environment_id: None,
        purpose: "late-derivative-test".into(),
        schema_version: "1".into(),
    }
}

fn snapshot(rendered: &str) -> ContextSnapshot {
    let rendered_content = rendered.to_owned();

    let entry = ContextEntry {
        entry_id: id("entry-late-derivative"),
        memory_id: id("memory-late-derivative"),
        memory_version_id: id("memory-version-late-derivative"),
        tier: ContextTier::P1,
        priority: 50,
        activation_reason: "derived test fixture".into(),
        rendered_content: rendered_content.clone(),
        source_refs: vec![id("lineage-a")],
        evidence_refs: vec![id("evidence-a")],
        epistemic_qualifiers: vec!["test".into()],
        content_hash: content_hash_for(&rendered_content),
        rendered_bytes: rendered_content.len(),
    };

    ContextSnapshot {
        identity: identity(),
        context_version: 1,
        entries: vec![entry],
        tombstones: Vec::new(),
        operation_records: Vec::new(),
        rendered_bytes: rendered_content.len(),
    }
}

fn empty_snapshot() -> ContextSnapshot {
    ContextSnapshot {
        identity: identity(),
        context_version: 1,
        entries: Vec::new(),
        tombstones: Vec::new(),
        operation_records: Vec::new(),
        rendered_bytes: 0,
    }
}

fn record(sequence: u64) -> RegistrationRecord {
    RegistrationRecord {
        registration_sequence: sequence,
        atomicity_receipt: Some(format!("atomicity-receipt:v1:receipt-{sequence}")),
        registered_at: format!("2026-12-01T00:00:{sequence:02}Z"),
    }
}

fn ledger_with(sequence: u64) -> DependencyLedger {
    let mut ledger = DependencyLedger::default();

    for current in 1..=sequence {
        ledger
            .record(format!("producer-{current}"), record(current))
            .expect("registration sequence must be contiguous");
    }

    ledger
}

fn publication(sequence: u64) -> DerivativePublication {
    DerivativePublication {
        producer_work_item_id: format!("producer-{sequence}"),
        context_id: id("context-late-derivative"),
        registration_sequence: Some(sequence),
        lineages: vec!["lineage-a".into()],
        registered_after_close: false,
    }
}

fn barrier() -> RegistrationBarrier {
    RegistrationBarrier {
        barrier_id: "barrier-forget-001".into(),
        context_id: id("context-late-derivative"),
        barrier_sequence: 7,
        closed_at: "2026-12-01T00:00:07Z".into(),
        affected_lineages: vec!["lineage-a".into()],
    }
}

#[test]
fn late_derivative_after_closed_barrier_is_rejected() {
    let ledger = ledger_with(8);
    let publication = publication(8);
    let barrier = barrier();
    let original = snapshot("late-private-content");
    let original_entries = original.entries.clone();

    assert_eq!(
        evaluate_derivative_publication(Some(&barrier), &ledger, &publication),
        TerminalDisposition::RejectedLateDerivative {
            producer_work_item_id: "producer-8".into(),
            registration_sequence: 8,
            barrier_sequence: 7,
        }
    );

    let error = admit_derived_snapshot(Some(&barrier), &ledger, &publication, original)
        .expect_err("late derivative must remain private");

    assert_eq!(
        error,
        ContextError::LateDerivativeAfterClosedBarrier {
            producer_work_item_id: "producer-8".into(),
            registration_sequence: 8,
            barrier_sequence: 7,
        }
    );

    // The rejected value was not modified or admitted.
    assert_eq!(original_entries.len(), 1);
    assert_eq!(original_entries[0].rendered_content, "late-private-content");
}

#[test]
fn derivative_registered_inside_barrier_is_published() {
    let ledger = ledger_with(6);
    let publication = publication(6);
    let barrier = barrier();
    let original = snapshot("inside-barrier-content");

    assert_eq!(
        evaluate_derivative_publication(Some(&barrier), &ledger, &publication),
        TerminalDisposition::Published
    );

    let admitted = admit_derived_snapshot(Some(&barrier), &ledger, &publication, original.clone())
        .expect("in-barrier derivative with receipt may be admitted");

    assert_eq!(admitted, original);
    assert_eq!(admitted.entries.len(), 1);
    assert_eq!(
        admitted.entries[0].rendered_content,
        "inside-barrier-content"
    );
}

#[test]
fn unknown_registration_fails_closed() {
    let ledger = DependencyLedger::default();
    let publication = publication(1);
    let barrier = barrier();

    assert_eq!(
        evaluate_derivative_publication(Some(&barrier), &ledger, &publication),
        TerminalDisposition::BlockedUnknownRegistration {
            producer_work_item_id: "producer-1".into(),
            reason: "unknown_registration".into(),
        }
    );

    let error = admit_derived_snapshot(
        Some(&barrier),
        &ledger,
        &publication,
        snapshot("unknown-registration-private"),
    )
    .expect_err("unknown registration must not be admitted");

    assert_eq!(
        error,
        ContextError::UnknownDerivativeRegistration {
            producer_work_item_id: "producer-1".into(),
        }
    );
}

#[test]
fn unknown_atomicity_fails_closed() {
    let mut ledger = DependencyLedger::default();

    ledger
        .record(
            "producer-1",
            RegistrationRecord {
                registration_sequence: 1,
                atomicity_receipt: None,
                registered_at: "2026-12-01T00:00:01Z".into(),
            },
        )
        .expect("registration record");

    let publication = publication(1);
    let barrier = barrier();

    assert_eq!(
        evaluate_derivative_publication(Some(&barrier), &ledger, &publication),
        TerminalDisposition::BlockedUnknownAtomicity {
            producer_work_item_id: "producer-1".into(),
        }
    );

    let error = admit_derived_snapshot(
        Some(&barrier),
        &ledger,
        &publication,
        snapshot("unknown-atomicity-private"),
    )
    .expect_err("missing atomicity receipt must block admission");

    assert_eq!(
        error,
        ContextError::UnknownDerivativeAtomicity {
            producer_work_item_id: "producer-1".into(),
        }
    );
}

#[test]
fn registered_after_close_flag_is_late_even_with_low_sequence() {
    let ledger = ledger_with(3);
    let mut publication = publication(3);
    publication.registered_after_close = true;
    let barrier = barrier();

    assert_eq!(
        evaluate_derivative_publication(Some(&barrier), &ledger, &publication),
        TerminalDisposition::RejectedLateDerivative {
            producer_work_item_id: "producer-3".into(),
            registration_sequence: 3,
            barrier_sequence: 7,
        }
    );

    let error = admit_derived_snapshot(
        Some(&barrier),
        &ledger,
        &publication,
        snapshot("registered-after-close-private"),
    )
    .expect_err("post-close registration must be rejected");

    assert_eq!(
        error,
        ContextError::LateDerivativeAfterClosedBarrier {
            producer_work_item_id: "producer-3".into(),
            registration_sequence: 3,
            barrier_sequence: 7,
        }
    );
}

#[test]
fn normal_ordering_is_unaffected_and_composes_with_forget_semantics() {
    let ledger = ledger_with(1);
    let in_barrier_publication = publication(1);

    assert_eq!(
        evaluate_derivative_publication(None, &ledger, &in_barrier_publication),
        TerminalDisposition::Published
    );

    let ordinary = snapshot("ordinary-visible-content");

    let admitted = admit_derived_snapshot(None, &ledger, &in_barrier_publication, ordinary.clone())
        .expect("normal publication without a barrier remains admissible");

    assert_eq!(admitted, ordinary);

    let normal_scope = scope();

    let normal_candidate = ContextCandidate {
        entry_id: id("entry-normal-sibling"),
        memory_id: id("memory-normal-sibling"),
        memory_version_id: id("memory-version-normal-sibling"),
        memory_lifecycle: MemoryLifecycle::Active,
        scope_refs: vec![normal_scope],
        tier: ContextTier::P1,
        priority: 100,
        activation_reason: "normal eligible sibling".into(),
        rendered_content: "normal sibling content".into(),
        source_refs: vec![id("lineage-sibling")],
        evidence_refs: vec![id("evidence-sibling")],
        epistemic_qualifiers: vec!["test".into()],
        content_hash: content_hash_for("normal sibling content"),
    };

    let normal_context = build_context(
        identity(),
        2,
        ContextBudget {
            max_entries: 4,
            max_rendered_bytes: 4096,
        },
        vec![normal_candidate],
    )
    .expect("normal context construction remains unaffected");

    assert_eq!(normal_context.entries.len(), 1);
    assert_eq!(
        normal_context.entries[0].rendered_content,
        "normal sibling content"
    );

    // A late derivative is rejected independently of the normal sibling.
    let late_ledger = ledger_with(8);
    let late_publication = publication(8);
    let late_barrier = barrier();
    let late_private = snapshot("forgotten-secret-derived-content");

    let error = admit_derived_snapshot(
        Some(&late_barrier),
        &late_ledger,
        &late_publication,
        late_private,
    )
    .expect_err("late derivative cannot become visible");

    assert!(matches!(
        error,
        ContextError::LateDerivativeAfterClosedBarrier { .. }
    ));

    assert_eq!(normal_context.entries.len(), 1);
    assert!(!normal_context
        .entries
        .iter()
        .any(|entry| entry.rendered_content.contains("forgotten-secret")));
}

#[test]
fn registration_ledger_rejects_sequence_gaps() {
    let mut ledger = DependencyLedger::default();

    let error = ledger
        .record("producer-2", record(2))
        .expect_err("a sequence gap must not be recorded");

    assert_eq!(
        error,
        RegistrationRecordError::InvalidRegistrationSequence {
            expected: 1,
            actual: 2,
        }
    );

    assert!(ledger.is_empty());
    assert_eq!(ledger.len(), 0);
}

#[test]
fn ambiguous_barrier_scope_fails_closed() {
    let ledger = ledger_with(1);
    let publication = publication(1);
    let mut barrier = barrier();
    barrier.affected_lineages.clear();

    assert_eq!(
        evaluate_derivative_publication(Some(&barrier), &ledger, &publication),
        TerminalDisposition::BlockedUnknownRegistration {
            producer_work_item_id: "producer-1".into(),
            reason: "unknown_lineage_scope".into(),
        }
    );

    let error = admit_derived_snapshot(Some(&barrier), &ledger, &publication, empty_snapshot())
        .expect_err("ambiguous scope must block admission");

    assert_eq!(
        error,
        ContextError::UnknownDerivativeRegistration {
            producer_work_item_id: "producer-1".into(),
        }
    );
}
