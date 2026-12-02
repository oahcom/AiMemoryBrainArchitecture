use std::collections::HashMap;

use crate::{
    ActorRef, ClaimRevisionRef, DomainError, EvidenceRef, FactRevisionRef, OpaqueId, ScopeRef,
    TemporalRef, TimeValue,
};

/// Stable identity of a conflict set.
#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq, Hash)]
pub struct ConflictSetId(OpaqueId);

impl ConflictSetId {
    pub fn new(value: impl Into<String>) -> Result<Self, DomainError> {
        Ok(Self(OpaqueId::new(value)?))
    }

    pub fn as_str(&self) -> &str {
        self.0.as_str()
    }

    pub fn validate(&self) -> Result<(), DomainError> {
        validate_id(&self.0)
    }
}

/// Stable identity of an E-side candidate proposition.
#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq, Hash)]
pub struct CandidatePropositionId(OpaqueId);

impl CandidatePropositionId {
    pub fn new(value: impl Into<String>) -> Result<Self, DomainError> {
        Ok(Self(OpaqueId::new(value)?))
    }

    pub fn as_str(&self) -> &str {
        self.0.as_str()
    }

    pub fn validate(&self) -> Result<(), DomainError> {
        validate_id(&self.0)
    }
}

/// Stable identity of a typed cross-object supersession relation.
#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq, Hash)]
pub struct SupersedesId(OpaqueId);

impl SupersedesId {
    pub fn new(value: impl Into<String>) -> Result<Self, DomainError> {
        Ok(Self(OpaqueId::new(value)?))
    }

    pub fn as_str(&self) -> &str {
        self.0.as_str()
    }

    pub fn validate(&self) -> Result<(), DomainError> {
        validate_id(&self.0)
    }
}

fn validate_id(id: &OpaqueId) -> Result<(), DomainError> {
    if id.as_str().trim().is_empty() {
        Err(DomainError::EmptyId)
    } else {
        Ok(())
    }
}

fn validate_text(value: &str, field: &'static str) -> Result<(), DomainError> {
    if value.trim().is_empty() {
        Err(DomainError::EmptyRequiredField(field))
    } else {
        Ok(())
    }
}

fn validate_evidence_refs(refs: &[EvidenceRef]) -> Result<(), DomainError> {
    if refs.is_empty() {
        return Err(DomainError::MissingFactEvidence);
    }

    for evidence in refs {
        evidence.validate()?;
    }

    Ok(())
}

fn validate_temporal_ref(value: &TemporalRef) -> Result<(), DomainError> {
    validate_time_value(&value.occurred_at)?;
    validate_time_value(&value.valid_time)
}

fn validate_time_value(value: &TimeValue) -> Result<(), DomainError> {
    match value {
        TimeValue::Instant(value) => validate_text(value, "temporal_instant"),
        TimeValue::Interval { start, end } => {
            validate_text(start, "temporal_interval_start")?;
            validate_text(end, "temporal_interval_end")
        }
        TimeValue::Unknown => Ok(()),
    }
}

/// An E-side proposition candidate.
///
/// A candidate is not itself an adjudicated Fact. It records a proposed
/// proposition together with the exact ClaimRevision and evidence that
/// support its consideration.
#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
pub struct CandidateProposition {
    pub proposition_id: CandidatePropositionId,
    pub scope: ScopeRef,
    pub subject: String,
    pub predicate: String,
    pub object_digest: String,
    pub claim_revision_ref: ClaimRevisionRef,
    pub valid_time: Option<TemporalRef>,
    pub evidence_refs: Vec<EvidenceRef>,
}

impl CandidateProposition {
    pub fn validate(&self) -> Result<(), DomainError> {
        self.proposition_id.validate()?;
        self.scope.validate()?;

        validate_text(&self.subject, "subject")?;
        validate_text(&self.predicate, "predicate")?;
        validate_text(&self.object_digest, "object_digest")?;

        self.claim_revision_ref.validate()?;
        validate_evidence_refs(&self.evidence_refs)?;

        if let Some(valid_time) = &self.valid_time {
            validate_temporal_ref(valid_time)?;
        }

        Ok(())
    }
}

/// Lifecycle of a conflict set.
///
/// The only permitted transitions are:
///
/// Open -> Adjudicated -> Closed
#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
pub enum ConflictSetStatus {
    Open,
    Adjudicated,
    Closed,
}

/// One competing interpretation retained by a ConflictSet.
///
/// Both revision references are optional because a member may originate
/// from either a FactRevision, a ClaimRevision, or both.
///
/// At least one revision reference is required.
#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
pub struct ConflictMember {
    pub fact_revision_ref: Option<FactRevisionRef>,
    pub claim_revision_ref: Option<ClaimRevisionRef>,
    pub scope: ScopeRef,
    pub evidence_refs: Vec<EvidenceRef>,
    pub recorded_at: TimeValue,
}

impl ConflictMember {
    pub fn validate(&self) -> Result<(), DomainError> {
        if self.fact_revision_ref.is_none() && self.claim_revision_ref.is_none() {
            return Err(DomainError::EmptyRequiredField("revision_reference"));
        }

        if let Some(reference) = &self.fact_revision_ref {
            reference.validate()?;
        }

        if let Some(reference) = &self.claim_revision_ref {
            reference.validate()?;
        }

        self.scope.validate()?;
        validate_evidence_refs(&self.evidence_refs)?;
        validate_time_value(&self.recorded_at)?;

        Ok(())
    }
}

/// Authoritative decision concerning a conflict set.
///
/// `winning_revision == None` explicitly represents an adjudication
/// without selecting a winning FactRevision.
#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
pub struct ConflictAdjudication {
    pub adjudicator: ActorRef,
    pub scope: ScopeRef,
    pub winning_revision: Option<FactRevisionRef>,
    pub rationale: String,
    pub canonical_commit_id: OpaqueId,
    pub evidence_refs: Vec<EvidenceRef>,
    pub valid_time: Option<TemporalRef>,
    pub adjudicated_at: TimeValue,
}

impl ConflictAdjudication {
    pub fn validate(&self) -> Result<(), DomainError> {
        self.adjudicator.validate()?;
        self.scope.validate()?;

        validate_text(&self.rationale, "rationale")?;
        validate_id(&self.canonical_commit_id)?;
        validate_evidence_refs(&self.evidence_refs)?;
        validate_time_value(&self.adjudicated_at)?;

        if let Some(reference) = &self.winning_revision {
            reference.validate()?;
        }

        if let Some(valid_time) = &self.valid_time {
            validate_temporal_ref(valid_time)?;
        }

        Ok(())
    }
}

/// A conflict set preserves every competing member until an explicit
/// authoritative adjudication.
///
/// Members are append-only. No operation silently replaces a competing
/// member based on insertion time or identifier.
#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
pub struct ConflictSet {
    conflict_set_id: ConflictSetId,
    scope: ScopeRef,
    status: ConflictSetStatus,
    members: Vec<ConflictMember>,
    adjudications: Vec<ConflictAdjudication>,
    created_at: TimeValue,
    closed_at: Option<TimeValue>,
}

impl ConflictSet {
    pub fn new(
        conflict_set_id: ConflictSetId,
        scope: ScopeRef,
        created_at: TimeValue,
    ) -> Result<Self, DomainError> {
        conflict_set_id.validate()?;
        scope.validate()?;
        validate_time_value(&created_at)?;

        Ok(Self {
            conflict_set_id,
            scope,
            status: ConflictSetStatus::Open,
            members: Vec::new(),
            adjudications: Vec::new(),
            created_at,
            closed_at: None,
        })
    }

    pub fn validate(&self) -> Result<(), DomainError> {
        self.conflict_set_id.validate()?;
        self.scope.validate()?;
        validate_time_value(&self.created_at)?;

        for member in &self.members {
            member.validate()?;

            if member.scope != self.scope {
                return Err(DomainError::CrossScopeReference);
            }
        }

        for adjudication in &self.adjudications {
            adjudication.validate()?;

            if adjudication.scope != self.scope {
                return Err(DomainError::CrossScopeReference);
            }

            if let Some(winner) = &adjudication.winning_revision {
                if !self
                    .members
                    .iter()
                    .any(|member| member.fact_revision_ref.as_ref() == Some(winner))
                {
                    return Err(DomainError::InvalidParent);
                }
            }
        }

        match &self.status {
            ConflictSetStatus::Open => {
                if !self.adjudications.is_empty() || self.closed_at.is_some() {
                    return Err(DomainError::InvalidMergeState);
                }
            }
            ConflictSetStatus::Adjudicated => {
                if self.adjudications.len() != 1 || self.closed_at.is_some() {
                    return Err(DomainError::InvalidMergeState);
                }
            }
            ConflictSetStatus::Closed => {
                if self.adjudications.len() != 1 || self.closed_at.is_none() {
                    return Err(DomainError::InvalidMergeState);
                }
            }
        }

        if let Some(closed_at) = &self.closed_at {
            validate_time_value(closed_at)?;
        }

        Ok(())
    }

    /// Appends a competing member without removing or replacing existing
    /// members.
    ///
    /// Only Open conflict sets accept new members.
    pub fn add_member(&mut self, member: ConflictMember) -> Result<(), DomainError> {
        self.ensure_open()?;
        member.validate()?;

        if member.scope != self.scope {
            return Err(DomainError::CrossScopeReference);
        }

        self.members.push(member);

        Ok(())
    }

    /// Executes one authoritative adjudication.
    ///
    /// A winner, when supplied, must identify a FactRevision already
    /// retained as a member of this conflict set.
    pub fn adjudicate(&mut self, adjudication: ConflictAdjudication) -> Result<(), DomainError> {
        self.ensure_open()?;
        adjudication.validate()?;

        if adjudication.scope != self.scope {
            return Err(DomainError::CrossScopeReference);
        }

        if let Some(winner) = &adjudication.winning_revision {
            if !self
                .members
                .iter()
                .any(|member| member.fact_revision_ref.as_ref() == Some(winner))
            {
                return Err(DomainError::InvalidParent);
            }
        }

        self.adjudications.push(adjudication);
        self.status = ConflictSetStatus::Adjudicated;

        Ok(())
    }

    /// Closes an already adjudicated conflict set.
    ///
    /// Closing an Open set is prohibited: the domain requires an explicit
    /// adjudication before the lifecycle can terminate.
    pub fn close(&mut self, closed_at: TimeValue) -> Result<(), DomainError> {
        if self.status != ConflictSetStatus::Adjudicated {
            return Err(DomainError::InvalidMergeState);
        }

        validate_time_value(&closed_at)?;

        self.closed_at = Some(closed_at);
        self.status = ConflictSetStatus::Closed;

        Ok(())
    }

    pub fn conflict_set_id(&self) -> &ConflictSetId {
        &self.conflict_set_id
    }

    pub fn status(&self) -> &ConflictSetStatus {
        &self.status
    }

    pub fn scope(&self) -> &ScopeRef {
        &self.scope
    }

    pub fn created_at(&self) -> &TimeValue {
        &self.created_at
    }

    pub fn closed_at(&self) -> Option<&TimeValue> {
        self.closed_at.as_ref()
    }

    pub fn members(&self) -> &[ConflictMember] {
        &self.members
    }

    pub fn adjudications(&self) -> &[ConflictAdjudication] {
        &self.adjudications
    }

    pub fn ensure_open(&self) -> Result<(), DomainError> {
        if self.status != ConflictSetStatus::Open {
            return Err(DomainError::InvalidMergeState);
        }

        Ok(())
    }

    pub fn is_closed(&self) -> bool {
        self.status == ConflictSetStatus::Closed
    }
}

/// In-memory registry for conflict sets.
///
/// This registry is a domain aggregate helper, not a persistence layer.
/// It guarantees uniqueness of registered ConflictSet IDs and delegates
/// lifecycle validation to the aggregate.
#[derive(Clone, Debug, Default)]
pub struct ConflictSetRegistry {
    conflict_sets: HashMap<ConflictSetId, ConflictSet>,
}

impl ConflictSetRegistry {
    pub fn new() -> Self {
        Self::default()
    }

    pub fn create(
        &mut self,
        conflict_set_id: ConflictSetId,
        scope: ScopeRef,
        created_at: TimeValue,
    ) -> Result<(), DomainError> {
        conflict_set_id.validate()?;

        if self.conflict_sets.contains_key(&conflict_set_id) {
            return Err(DomainError::InvalidParent);
        }

        let conflict_set = ConflictSet::new(conflict_set_id.clone(), scope, created_at)?;

        self.conflict_sets.insert(conflict_set_id, conflict_set);

        Ok(())
    }

    pub fn get(&self, id: &ConflictSetId) -> Option<&ConflictSet> {
        self.conflict_sets.get(id)
    }

    pub fn get_mut(&mut self, id: &ConflictSetId) -> Option<&mut ConflictSet> {
        self.conflict_sets.get_mut(id)
    }

    pub fn add_member(
        &mut self,
        id: &ConflictSetId,
        member: ConflictMember,
    ) -> Result<(), DomainError> {
        self.conflict_sets
            .get_mut(id)
            .ok_or(DomainError::InvalidParent)?
            .add_member(member)
    }

    pub fn adjudicate(
        &mut self,
        id: &ConflictSetId,
        adjudication: ConflictAdjudication,
    ) -> Result<(), DomainError> {
        self.conflict_sets
            .get_mut(id)
            .ok_or(DomainError::InvalidParent)?
            .adjudicate(adjudication)
    }

    pub fn close(&mut self, id: &ConflictSetId, closed_at: TimeValue) -> Result<(), DomainError> {
        self.conflict_sets
            .get_mut(id)
            .ok_or(DomainError::InvalidParent)?
            .close(closed_at)
    }

    pub fn len(&self) -> usize {
        self.conflict_sets.len()
    }

    pub fn is_empty(&self) -> bool {
        self.conflict_sets.is_empty()
    }
}

/// A typed cross-object supersession relation.
///
/// This relation is distinct from MemoryLifecycle::Superseded:
/// it explicitly connects two FactRevision identities and records the
/// scope, temporal qualification, adjudicator, rationale, evidence and
/// Canonical Commit identity of the replacement decision.
#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
pub struct TypedSupersedes {
    pub supersedes_id: SupersedesId,
    pub predecessor: FactRevisionRef,
    pub successor: FactRevisionRef,
    pub scope: ScopeRef,
    pub valid_time: Option<TemporalRef>,
    pub adjudicator: ActorRef,
    pub rationale: String,
    pub canonical_commit_id: OpaqueId,
    pub evidence_refs: Vec<EvidenceRef>,
}

impl TypedSupersedes {
    #[allow(clippy::too_many_arguments)]
    pub fn new(
        supersedes_id: SupersedesId,
        predecessor: FactRevisionRef,
        successor: FactRevisionRef,
        scope: ScopeRef,
        valid_time: Option<TemporalRef>,
        adjudicator: ActorRef,
        rationale: String,
        canonical_commit_id: OpaqueId,
        evidence_refs: Vec<EvidenceRef>,
    ) -> Result<Self, DomainError> {
        let value = Self {
            supersedes_id,
            predecessor,
            successor,
            scope,
            valid_time,
            adjudicator,
            rationale,
            canonical_commit_id,
            evidence_refs,
        };

        value.validate()?;

        Ok(value)
    }

    pub fn validate(&self) -> Result<(), DomainError> {
        self.supersedes_id.validate()?;
        self.predecessor.validate()?;
        self.successor.validate()?;

        if self.predecessor == self.successor {
            return Err(DomainError::InvalidParent);
        }

        self.scope.validate()?;
        self.adjudicator.validate()?;

        validate_text(&self.rationale, "rationale")?;
        validate_id(&self.canonical_commit_id)?;
        validate_evidence_refs(&self.evidence_refs)?;

        if let Some(valid_time) = &self.valid_time {
            validate_temporal_ref(valid_time)?;
        }

        Ok(())
    }
}
