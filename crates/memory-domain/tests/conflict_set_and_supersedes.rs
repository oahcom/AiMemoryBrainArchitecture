use memory_domain::{
    ActorRef, CandidateProposition, CandidatePropositionId, ClaimRef, ClaimRevision,
    ClaimRevisionRef, ConflictAdjudication, ConflictMember, ConflictSetId, ConflictSetRegistry,
    ConflictSetStatus, DomainError, EpistemicStatus, EvidenceRef, FactOutcome, FactRef,
    FactRevision, FactRevisionRef, OpaqueId, ProvenanceRef, ScopeKind, ScopeRef, SupersedesId,
    TemporalRef, TimeValue, TypedSupersedes,
};

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).unwrap()
}

fn scope(name: &str) -> ScopeRef {
    ScopeRef {
        scope_id: id(name),
        scope_kind: ScopeKind::User,
        namespace_key: format!("user:{name}"),
    }
}

fn evidence(value: &str) -> EvidenceRef {
    EvidenceRef::new(value).unwrap()
}

fn claim_revision(value: &str, scope: ScopeRef) -> ClaimRevision {
    ClaimRevision::initial(
        ClaimRevisionRef::new(value).unwrap(),
        ClaimRef::new("claim-stable").unwrap(),
        "alice".into(),
        "owns".into(),
        "bicycle".into(),
        "+".into(),
        vec![],
        EpistemicStatus::Observed,
        TimeValue::Unknown,
        vec![evidence("claim-evidence-1")],
        vec![ProvenanceRef::new("claim-provenance-1").unwrap()],
        "2026-12-01T00:00:00Z".into(),
        "initial assertion".into(),
        vec![scope],
    )
    .unwrap()
}

fn fact_revision(
    fact: &str,
    revision: &str,
    claim_revision: &str,
    scope: ScopeRef,
) -> FactRevision {
    FactRevision::initial(
        FactRef::new(fact).unwrap(),
        FactRevisionRef::new(revision).unwrap(),
        vec![ClaimRevisionRef::new(claim_revision).unwrap()],
        vec![evidence("fact-evidence-1")],
        vec![ProvenanceRef::new("fact-provenance-1").unwrap()],
        scope,
        memory_domain::AttestorRef::pending_i(),
        memory_domain::AuthorizationDecisionRef::pending_i(),
        "independent_review".into(),
        "1.0".into(),
        FactOutcome::Attested,
        "reviewed exact claim revision".into(),
        memory_domain::CanonicalCommitRef::pending_d(),
        None,
    )
    .unwrap()
}

fn member(revision: &str, claim_revision: &str, scope: ScopeRef) -> ConflictMember {
    ConflictMember {
        fact_revision_ref: Some(FactRevisionRef::new(revision).unwrap()),
        claim_revision_ref: Some(ClaimRevisionRef::new(claim_revision).unwrap()),
        scope,
        evidence_refs: vec![evidence("member-evidence")],
        recorded_at: TimeValue::Instant("2026-12-01T10:00:00Z".into()),
    }
}

fn adjudication(scope: ScopeRef, winner: Option<&str>) -> ConflictAdjudication {
    ConflictAdjudication {
        adjudicator: ActorRef::new("authorized-adjudicator").unwrap(),
        scope,
        winning_revision: winner.map(|value| FactRevisionRef::new(value).unwrap()),
        rationale: "Evidence reviewed; decision explicitly recorded".into(),
        canonical_commit_id: id("canonical-commit-1"),
        evidence_refs: vec![evidence("adjudication-evidence")],
        valid_time: Some(TemporalRef {
            occurred_at: TimeValue::Instant("2026-12-01T10:00:00Z".into()),
            valid_time: TimeValue::Instant("2026-12-01T00:00:00Z".into()),
        }),
        adjudicated_at: TimeValue::Instant("2026-12-01T10:00:00Z".into()),
    }
}

#[test]
fn e2e_12_candidate_preserves_claim_revision_and_evidence_traceability() {
    let claim = claim_revision("claim-revision-12", scope("s1"));

    assert_eq!(claim.revision_ref().as_str(), "claim-revision-12");
    assert_eq!(claim.evidence_refs().len(), 1);
    assert_eq!(claim.evidence_refs()[0].as_str(), "claim-evidence-1");
    assert_eq!(claim.provenance_refs()[0].as_str(), "claim-provenance-1");

    let candidate = CandidateProposition {
        proposition_id: CandidatePropositionId::new("candidate-12").unwrap(),
        scope: scope("s1"),
        subject: "alice".into(),
        predicate: "owns".into(),
        object_digest: "sha256:object-digest".into(),
        claim_revision_ref: claim.revision_ref().clone(),
        valid_time: None,
        evidence_refs: claim.evidence_refs().to_vec(),
    };

    assert!(candidate.validate().is_ok());
    assert_eq!(candidate.claim_revision_ref, *claim.revision_ref());
    assert_eq!(candidate.evidence_refs, claim.evidence_refs());

    let fact = fact_revision(
        "fact-12",
        "fact-revision-12",
        "claim-revision-12",
        scope("s1"),
    );

    assert!(fact.validate().is_ok());
    assert_eq!(fact.revision_ref().as_str(), "fact-revision-12");
    assert_eq!(
        fact.claim_revision_refs(),
        &[ClaimRevisionRef::new("claim-revision-12").unwrap()]
    );
    assert_eq!(fact.evidence_refs()[0].as_str(), "fact-evidence-1");
    assert_eq!(fact.provenance_refs()[0].as_str(), "fact-provenance-1");
}

#[test]
fn e2e_12_candidate_rejects_missing_required_fields_and_evidence() {
    let mut candidate = CandidateProposition {
        proposition_id: CandidatePropositionId::new("candidate-invalid").unwrap(),
        scope: scope("s1"),
        subject: "alice".into(),
        predicate: "owns".into(),
        object_digest: "digest".into(),
        claim_revision_ref: ClaimRevisionRef::new("claim-revision").unwrap(),
        valid_time: None,
        evidence_refs: vec![evidence("e1")],
    };

    assert!(candidate.validate().is_ok());

    candidate.subject.clear();
    assert_eq!(
        candidate.validate(),
        Err(DomainError::EmptyRequiredField("subject"))
    );

    candidate.subject = "alice".into();
    candidate.evidence_refs.clear();

    assert_eq!(candidate.validate(), Err(DomainError::MissingFactEvidence));
}

#[test]
fn e2e_13_conflict_set_retains_all_competing_members() {
    let mut registry = ConflictSetRegistry::new();
    let conflict_id = ConflictSetId::new("conflict-13").unwrap();

    registry
        .create(
            conflict_id.clone(),
            scope("s1"),
            TimeValue::Instant("2026-12-01T09:00:00Z".into()),
        )
        .unwrap();

    assert_eq!(registry.len(), 1);

    let first = member("fact-revision-1", "claim-revision-1", scope("s1"));
    let second = member("fact-revision-2", "claim-revision-2", scope("s1"));

    registry.add_member(&conflict_id, first.clone()).unwrap();
    registry.add_member(&conflict_id, second.clone()).unwrap();

    let conflict = registry.get(&conflict_id).unwrap();

    assert_eq!(conflict.status(), &ConflictSetStatus::Open);
    assert_eq!(conflict.members().len(), 2);
    assert_eq!(conflict.members()[0], first);
    assert_eq!(conflict.members()[1], second);

    assert_eq!(
        conflict.members()[0].fact_revision_ref,
        Some(FactRevisionRef::new("fact-revision-1").unwrap())
    );
    assert_eq!(
        conflict.members()[1].fact_revision_ref,
        Some(FactRevisionRef::new("fact-revision-2").unwrap())
    );

    assert!(conflict.validate().is_ok());
}

#[test]
fn e2e_13_cross_scope_members_are_rejected_without_mutation() {
    let mut registry = ConflictSetRegistry::new();
    let conflict_id = ConflictSetId::new("conflict-scope").unwrap();

    registry
        .create(conflict_id.clone(), scope("s1"), TimeValue::Unknown)
        .unwrap();

    registry
        .add_member(
            &conflict_id,
            member("fact-revision-1", "claim-revision-1", scope("s1")),
        )
        .unwrap();

    let result = registry.add_member(
        &conflict_id,
        member("fact-revision-2", "claim-revision-2", scope("s2")),
    );

    assert_eq!(result, Err(DomainError::CrossScopeReference));

    let conflict = registry.get(&conflict_id).unwrap();
    assert_eq!(conflict.members().len(), 1);
    assert_eq!(conflict.members()[0].scope, scope("s1"));
}

#[test]
fn e2e_13_authoritative_adjudication_requires_reason_evidence_and_commit() {
    let mut registry = ConflictSetRegistry::new();
    let conflict_id = ConflictSetId::new("conflict-adjudication").unwrap();

    registry
        .create(conflict_id.clone(), scope("s1"), TimeValue::Unknown)
        .unwrap();

    registry
        .add_member(
            &conflict_id,
            member("fact-revision-1", "claim-revision-1", scope("s1")),
        )
        .unwrap();

    let mut missing_reason = adjudication(scope("s1"), Some("fact-revision-1"));
    missing_reason.rationale.clear();

    assert_eq!(
        registry.adjudicate(&conflict_id, missing_reason),
        Err(DomainError::EmptyRequiredField("rationale"))
    );

    let mut missing_evidence = adjudication(scope("s1"), Some("fact-revision-1"));
    missing_evidence.evidence_refs.clear();

    assert_eq!(
        registry.adjudicate(&conflict_id, missing_evidence),
        Err(DomainError::MissingFactEvidence)
    );

    let mut missing_commit = adjudication(scope("s1"), Some("fact-revision-1"));
    missing_commit.canonical_commit_id = serde_json::from_str("\"\"").unwrap();

    assert_eq!(
        registry.adjudicate(&conflict_id, missing_commit),
        Err(DomainError::EmptyId)
    );

    let invalid_winner = adjudication(scope("s1"), Some("not-a-member"));

    assert_eq!(
        registry.adjudicate(&conflict_id, invalid_winner),
        Err(DomainError::InvalidParent)
    );

    let conflict = registry.get(&conflict_id).unwrap();
    assert_eq!(conflict.status(), &ConflictSetStatus::Open);
    assert!(conflict.adjudications().is_empty());

    registry
        .adjudicate(
            &conflict_id,
            adjudication(scope("s1"), Some("fact-revision-1")),
        )
        .unwrap();

    let conflict = registry.get(&conflict_id).unwrap();

    assert_eq!(conflict.status(), &ConflictSetStatus::Adjudicated);
    assert_eq!(conflict.adjudications().len(), 1);
    assert_eq!(
        conflict.adjudications()[0].winning_revision,
        Some(FactRevisionRef::new("fact-revision-1").unwrap())
    );
    assert!(conflict.validate().is_ok());
}

#[test]
fn e2e_13_adjudication_without_winner_is_explicit_and_valid() {
    let mut registry = ConflictSetRegistry::new();
    let conflict_id = ConflictSetId::new("conflict-no-winner").unwrap();

    registry
        .create(conflict_id.clone(), scope("s1"), TimeValue::Unknown)
        .unwrap();

    registry
        .add_member(
            &conflict_id,
            member("fact-revision-1", "claim-revision-1", scope("s1")),
        )
        .unwrap();

    registry
        .adjudicate(&conflict_id, adjudication(scope("s1"), None))
        .unwrap();

    let conflict = registry.get(&conflict_id).unwrap();

    assert_eq!(conflict.status(), &ConflictSetStatus::Adjudicated);
    assert_eq!(conflict.adjudications()[0].winning_revision, None);
    assert!(conflict.validate().is_ok());
}

#[test]
fn e2e_13_closed_conflict_set_rejects_all_lifecycle_mutations() {
    let mut registry = ConflictSetRegistry::new();
    let conflict_id = ConflictSetId::new("conflict-closed").unwrap();

    registry
        .create(conflict_id.clone(), scope("s1"), TimeValue::Unknown)
        .unwrap();

    registry
        .add_member(
            &conflict_id,
            member("fact-revision-1", "claim-revision-1", scope("s1")),
        )
        .unwrap();

    registry
        .adjudicate(
            &conflict_id,
            adjudication(scope("s1"), Some("fact-revision-1")),
        )
        .unwrap();

    registry
        .close(
            &conflict_id,
            TimeValue::Instant("2026-12-01T11:00:00Z".into()),
        )
        .unwrap();

    let conflict = registry.get(&conflict_id).unwrap();

    assert_eq!(conflict.status(), &ConflictSetStatus::Closed);
    assert!(conflict.is_closed());
    assert!(conflict.validate().is_ok());

    assert_eq!(
        registry.add_member(
            &conflict_id,
            member("fact-revision-2", "claim-revision-2", scope("s1")),
        ),
        Err(DomainError::InvalidMergeState)
    );

    assert_eq!(
        registry.adjudicate(
            &conflict_id,
            adjudication(scope("s1"), Some("fact-revision-1")),
        ),
        Err(DomainError::InvalidMergeState)
    );

    assert_eq!(
        registry.close(&conflict_id, TimeValue::Unknown),
        Err(DomainError::InvalidMergeState)
    );

    let conflict = registry.get(&conflict_id).unwrap();

    assert_eq!(conflict.status(), &ConflictSetStatus::Closed);
    assert_eq!(conflict.members().len(), 1);
    assert_eq!(conflict.adjudications().len(), 1);
}

fn supersedes() -> TypedSupersedes {
    TypedSupersedes::new(
        SupersedesId::new("supersedes-14").unwrap(),
        FactRevisionRef::new("predecessor-revision").unwrap(),
        FactRevisionRef::new("successor-revision").unwrap(),
        scope("s1"),
        Some(TemporalRef {
            occurred_at: TimeValue::Instant("2026-12-01T12:00:00Z".into()),
            valid_time: TimeValue::Instant("2026-12-01T00:00:00Z".into()),
        }),
        ActorRef::new("authorized-adjudicator").unwrap(),
        "The successor explicitly replaces the predecessor".into(),
        id("canonical-commit-14"),
        vec![evidence("supersedes-evidence")],
    )
    .unwrap()
}

#[test]
fn e2e_14_typed_supersedes_binds_both_revision_identities() {
    let relation = supersedes();

    assert!(relation.validate().is_ok());
    assert_eq!(relation.predecessor.as_str(), "predecessor-revision");
    assert_eq!(relation.successor.as_str(), "successor-revision");
    assert_ne!(relation.predecessor, relation.successor);
    assert_eq!(relation.scope, scope("s1"));
    assert_eq!(relation.canonical_commit_id.as_str(), "canonical-commit-14");
    assert_eq!(
        relation.adjudicator.actor_id.as_str(),
        "authorized-adjudicator"
    );
    assert_eq!(relation.evidence_refs.len(), 1);
}

#[test]
fn e2e_14_typed_supersedes_rejects_self_supersession() {
    let revision = FactRevisionRef::new("same-revision").unwrap();

    let result = TypedSupersedes::new(
        SupersedesId::new("self-supersedes").unwrap(),
        revision.clone(),
        revision,
        scope("s1"),
        None,
        ActorRef::new("adjudicator").unwrap(),
        "Invalid self replacement".into(),
        id("canonical-commit"),
        vec![evidence("e1")],
    );

    assert_eq!(result, Err(DomainError::InvalidParent));
}

#[test]
fn e2e_14_typed_supersedes_rejects_missing_rationale_and_evidence() {
    let mut relation = supersedes();
    relation.rationale.clear();

    assert_eq!(
        relation.validate(),
        Err(DomainError::EmptyRequiredField("rationale"))
    );

    let mut relation = supersedes();
    relation.evidence_refs.clear();

    assert_eq!(relation.validate(), Err(DomainError::MissingFactEvidence));
}

#[test]
fn e2e_14_typed_supersedes_rejects_empty_canonical_commit() {
    let mut relation = supersedes();
    relation.canonical_commit_id = serde_json::from_str("\"\"").unwrap();

    assert_eq!(relation.validate(), Err(DomainError::EmptyId));
}

#[test]
fn e2e_14_typed_supersedes_rejects_empty_revision_references() {
    let mut relation = supersedes();
    relation.predecessor = serde_json::from_str("\"\"").unwrap();

    assert_eq!(relation.validate(), Err(DomainError::EmptyId));

    let mut relation = supersedes();
    relation.successor = serde_json::from_str("\"\"").unwrap();

    assert_eq!(relation.validate(), Err(DomainError::EmptyId));
}
