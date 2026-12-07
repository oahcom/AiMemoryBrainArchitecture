use std::collections::BTreeSet;

use crate::{CanonicalCommitCursor, ForgetFenceCursor, GapState, PermissionEpoch};

/// Authority basis for interpreting a zero canonical commit cursor.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum CommitCursorAuthority {
    /// A positive canonical commit cursor is required.
    RequirePositive,
    /// Both authoritative stores were read successfully and confirmed
    /// that the initial store has no canonical commits, forget fences,
    /// or permission epochs.
    KnownEmptyInitialStore,
    /// A committed cursor must be positive and within the verified snapshot.
    RequireCommittedWithinSnapshot {
        snapshot_cursor: CanonicalCommitCursor,
    },
}

/// The policy's recommendation for an authorized activation candidate.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ActivationOutcome {
    RecommendNow,
    RecommendDeferred,
    Exclude,
    RequireExplicitRecall,
}

/// Stable reason codes suitable for audit records and downstream handling.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ActivationReasonCode {
    AuthorizedAndRelevant,
    AuthorityUnknown,
    MissingFenceProof,
    InvalidCandidateIdentity,
    ForgetFenced,
    PermissionEpochMismatch,
    ScopeDenied,
    CommitCursorLag,
    IndexGapOrUnverified,
    IndexGapStateUnknown,
    LifecycleIneligible,
    ExpiredFreshness,
    ExplicitRecallRequired,
    HighRiskRequiresRecall,
    UnresolvedConflictPreserved,
    DuplicateAlreadyInContext,
    OverBudgetDeferred,
    LowRelevanceExcluded,
}

/// Deterministic feature snapshot for one activation candidate.
///
/// Score fields use milli-units. Values above 1,000 are clamped during
/// scoring so malformed feature values cannot overflow or increase a score.
#[derive(Clone, Debug, Default, Eq, PartialEq)]
pub struct ActivationFeatures {
    pub semantic_relevance_milli: u16,
    pub entity_match_milli: u16,
    pub temporal_relevance_milli: u16,
    pub decision_impact_milli: u16,
    pub risk_sensitivity_milli: u16,
    pub confidence_milli: u16,
    pub source_trust_milli: u16,
    pub evidence_balance: i32,
    pub estimated_tokens: usize,
    pub already_in_context: bool,
    pub has_unresolved_conflict: bool,
    pub lifecycle_eligible: bool,
    pub requires_explicit_recall: bool,
}

/// An exact candidate/version and its read-only activation features.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ActivationCandidate {
    pub memory_id: String,
    pub version_id: String,
    pub scope_id: String,
    pub canonical_cursor: CanonicalCommitCursor,
    pub forget_fence_cursor: Option<ForgetFenceCursor>,
    pub permission_epoch: PermissionEpoch,
    pub conflict_set_id: Option<String>,
    pub evaluated_at_unix_secs: u64,
    pub expires_at_unix_secs: Option<u64>,
    pub features: ActivationFeatures,
}

/// Authority and freshness boundary for a single evaluation batch.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ActivationGateContext {
    pub required_scopes: BTreeSet<String>,
    pub required_permission_epoch: PermissionEpoch,
    pub required_commit_cursor: CanonicalCommitCursor,
    pub commit_cursor_authority: CommitCursorAuthority,
    pub active_forget_fence_cursor: ForgetFenceCursor,
    pub fenced_memory_ids: BTreeSet<String>,
    pub verified_index_gap_state: GapState,
    pub authority_verified: bool,
    pub require_candidate_fence_proof: bool,
    pub now_unix_secs: u64,
}

/// Versioned deterministic policy configuration.
///
/// Thresholds and the risk ceiling are configurable. Prefer
/// [`ScoringMode::SimpleRelevanceBaseline`] (via [`ActivationPolicyConfig::simple_baseline`]
/// or [`ActivationPolicyEngine::simple_baseline`]); [`ScoringMode::ProvisionalEightDimWeighted`]
/// is retained solely as a non-normative, unbenchmarked compatibility path.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ActivationPolicyConfig {
    pub policy_id: String,
    pub policy_version: String,
    pub recommend_now_threshold_milli: u16,
    pub defer_threshold_milli: u16,
    pub max_risk_for_auto_inject_milli: u16,
    pub remaining_token_budget: usize,
}

/// Scoring mode applied after Priority 1 hard authority/freshness gates pass.
///
/// Neither mode can bypass Priority 1 hard admission gates or Priority 2
/// safety gates (unresolved conflicts, explicit recall, high-risk ceiling).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ScoringMode {
    /// Recommended benchmark-neutral baseline: scores solely on clamped
    /// `semantic_relevance_milli` (`0..=1000`).
    SimpleRelevanceBaseline,
    /// Provisional, unbenchmarked 8-dimension fixed-weight heuristic retained
    /// solely as a compatibility path for legacy callers and contract tests
    /// asserting historical 8-dimension scores.
    ProvisionalEightDimWeighted,
}

impl Default for ScoringMode {
    fn default() -> Self {
        Self::SimpleRelevanceBaseline
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum ActivationPolicyConfigError {
    EmptyPolicyId,
    EmptyPolicyVersion,
    ScoreOutOfRange,
    DeferThresholdAboveRecommendNow,
}

impl ActivationPolicyConfig {
    /// Construct a standard configuration intended for [`ScoringMode::SimpleRelevanceBaseline`].
    pub fn simple_baseline(
        policy_id: impl Into<String>,
        policy_version: impl Into<String>,
        remaining_token_budget: usize,
    ) -> Self {
        Self {
            policy_id: policy_id.into(),
            policy_version: policy_version.into(),
            recommend_now_threshold_milli: 700,
            defer_threshold_milli: 400,
            max_risk_for_auto_inject_milli: 700,
            remaining_token_budget,
        }
    }

    /// Build an [`ActivationPolicyEngine`] using an explicit [`ScoringMode`].
    pub fn with_scoring_mode(
        self,
        scoring_mode: ScoringMode,
    ) -> Result<ActivationPolicyEngine, ActivationPolicyConfigError> {
        ActivationPolicyEngine::with_scoring_mode(self, scoring_mode)
    }

    /// Validate policy identity and all configured milli-unit values.
    pub fn validate(&self) -> Result<(), ActivationPolicyConfigError> {
        if self.policy_id.trim().is_empty() {
            return Err(ActivationPolicyConfigError::EmptyPolicyId);
        }
        if self.policy_version.trim().is_empty() {
            return Err(ActivationPolicyConfigError::EmptyPolicyVersion);
        }
        if self.recommend_now_threshold_milli > 1_000
            || self.defer_threshold_milli > 1_000
            || self.max_risk_for_auto_inject_milli > 1_000
        {
            return Err(ActivationPolicyConfigError::ScoreOutOfRange);
        }
        if self.defer_threshold_milli > self.recommend_now_threshold_milli {
            return Err(ActivationPolicyConfigError::DeferThresholdAboveRecommendNow);
        }
        Ok(())
    }
}

/// Immutable activation decision returned to the caller.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ActivationDecision {
    pub policy_id: String,
    pub policy_version: String,
    pub memory_id: String,
    pub version_id: String,
    pub outcome: ActivationOutcome,
    pub reason_codes: Vec<ActivationReasonCode>,
    pub score_milli: u16,
    pub conflict_warning: Option<String>,
    pub estimated_tokens: usize,
    pub permission_epoch: PermissionEpoch,
    pub forget_fence_cursor: Option<ForgetFenceCursor>,
    pub evaluated_at_unix_secs: u64,
}

impl ActivationDecision {
    /// Produce a stable audit snapshot of this decision.
    pub fn to_audit_record(&self) -> ActivationAuditRecord {
        ActivationAuditRecord {
            policy_id: self.policy_id.clone(),
            policy_version: self.policy_version.clone(),
            memory_id: self.memory_id.clone(),
            version_id: self.version_id.clone(),
            outcome: self.outcome,
            reason_codes: self.reason_codes.clone(),
            score_milli: self.score_milli,
            conflict_warning: self.conflict_warning.clone(),
            estimated_tokens: self.estimated_tokens,
            permission_epoch: self.permission_epoch,
            forget_fence_cursor: self.forget_fence_cursor,
            evaluated_at_unix_secs: self.evaluated_at_unix_secs,
        }
    }
}

/// Append-only audit representation of an activation decision.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ActivationAuditRecord {
    pub policy_id: String,
    pub policy_version: String,
    pub memory_id: String,
    pub version_id: String,
    pub outcome: ActivationOutcome,
    pub reason_codes: Vec<ActivationReasonCode>,
    pub score_milli: u16,
    pub conflict_warning: Option<String>,
    pub estimated_tokens: usize,
    pub permission_epoch: PermissionEpoch,
    pub forget_fence_cursor: Option<ForgetFenceCursor>,
    pub evaluated_at_unix_secs: u64,
}

/// Deterministic activation policy evaluator.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ActivationPolicyEngine {
    config: ActivationPolicyConfig,
    scoring_mode: ScoringMode,
}

impl ActivationPolicyEngine {
    /// Construct an engine using the legacy [`ScoringMode::ProvisionalEightDimWeighted`]
    /// compatibility path so existing callers and contract tests asserting
    /// historical 8-dimension scores remain unbroken.
    ///
    /// New callers should prefer [`Self::simple_baseline`] or
    /// [`Self::with_scoring_mode`].
    pub fn new(config: ActivationPolicyConfig) -> Result<Self, ActivationPolicyConfigError> {
        Self::with_scoring_mode(config, ScoringMode::ProvisionalEightDimWeighted)
    }

    /// Construct an engine using the benchmark-neutral
    /// [`ScoringMode::SimpleRelevanceBaseline`].
    pub fn simple_baseline(
        config: ActivationPolicyConfig,
    ) -> Result<Self, ActivationPolicyConfigError> {
        Self::with_scoring_mode(config, ScoringMode::SimpleRelevanceBaseline)
    }

    /// Construct an engine with an explicit [`ScoringMode`].
    pub fn with_scoring_mode(
        config: ActivationPolicyConfig,
        scoring_mode: ScoringMode,
    ) -> Result<Self, ActivationPolicyConfigError> {
        config.validate()?;
        Ok(Self {
            config,
            scoring_mode,
        })
    }

    /// Return the active [`ScoringMode`] for this engine.
    pub fn scoring_mode(&self) -> ScoringMode {
        self.scoring_mode
    }

    /// Evaluate one candidate against the configured token budget.
    ///
    /// This method does not mutate the engine's configuration. Batch callers
    /// should use `evaluate_batch` to share and consume one budget.
    pub fn evaluate_candidate(
        &self,
        candidate: &ActivationCandidate,
        gate: &ActivationGateContext,
    ) -> ActivationDecision {
        self.evaluate_with_budget(candidate, gate, self.config.remaining_token_budget)
    }

    /// Evaluate candidates in input order against one shared token budget.
    ///
    /// Only `RecommendNow` decisions consume budget. Deferred, excluded, and
    /// explicit-recall decisions do not consume it.
    pub fn evaluate_batch(
        &self,
        candidates: &[ActivationCandidate],
        gate: &ActivationGateContext,
    ) -> Vec<ActivationDecision> {
        let mut remaining_budget = self.config.remaining_token_budget;
        let mut decisions = Vec::with_capacity(candidates.len());

        for candidate in candidates {
            let decision = self.evaluate_with_budget(candidate, gate, remaining_budget);

            if decision.outcome == ActivationOutcome::RecommendNow {
                remaining_budget = remaining_budget.saturating_sub(decision.estimated_tokens);
            }

            decisions.push(decision);
        }

        decisions
    }

    fn evaluate_with_budget(
        &self,
        candidate: &ActivationCandidate,
        gate: &ActivationGateContext,
        remaining_token_budget: usize,
    ) -> ActivationDecision {
        // Priority 1: hard authority, index, lifecycle, and freshness gates.
        // These gates always precede scoring, conflict handling, and budget.
        if let Some(reason) = Self::fail_closed_reason(candidate, gate) {
            return self.make_decision(
                candidate,
                ActivationOutcome::Exclude,
                vec![reason],
                0,
                None,
            );
        }

        let score_milli = self.score_milli(&candidate.features);
        let mut reason_codes = Vec::new();

        // Priority 2: preserve unresolved conflict information. This is
        // deliberately not a truth adjudication or winner-selection step.
        let conflict_warning = if candidate.features.has_unresolved_conflict {
            reason_codes.push(ActivationReasonCode::UnresolvedConflictPreserved);
            Some(match candidate.conflict_set_id.as_deref() {
                Some(conflict_set_id) => format!(
                    "Unresolved conflict set {conflict_set_id} is preserved; \
                     this policy does not select a winning claim."
                ),
                None => "An unresolved conflict is present; this policy does not \
                     select a winning claim."
                    .to_owned(),
            })
        } else {
            None
        };

        let explicit_recall_required = candidate.features.requires_explicit_recall;
        let high_risk =
            candidate.features.risk_sensitivity_milli > self.config.max_risk_for_auto_inject_milli;

        if explicit_recall_required {
            reason_codes.push(ActivationReasonCode::ExplicitRecallRequired);
        }
        if high_risk {
            reason_codes.push(ActivationReasonCode::HighRiskRequiresRecall);
        }
        if explicit_recall_required || high_risk {
            return self.make_decision(
                candidate,
                ActivationOutcome::RequireExplicitRecall,
                reason_codes,
                score_milli,
                conflict_warning,
            );
        }

        // Priority 3: duplicate handling precedes score-based exclusion.
        if candidate.features.already_in_context {
            reason_codes.push(ActivationReasonCode::DuplicateAlreadyInContext);
            return self.make_decision(
                candidate,
                ActivationOutcome::RecommendDeferred,
                reason_codes,
                score_milli,
                conflict_warning,
            );
        }

        if score_milli < self.config.defer_threshold_milli {
            reason_codes.push(ActivationReasonCode::LowRelevanceExcluded);
            return self.make_decision(
                candidate,
                ActivationOutcome::Exclude,
                reason_codes,
                score_milli,
                conflict_warning,
            );
        }

        reason_codes.push(ActivationReasonCode::AuthorizedAndRelevant);

        if score_milli >= self.config.recommend_now_threshold_milli {
            if candidate.features.estimated_tokens > remaining_token_budget {
                reason_codes.push(ActivationReasonCode::OverBudgetDeferred);
                return self.make_decision(
                    candidate,
                    ActivationOutcome::RecommendDeferred,
                    reason_codes,
                    score_milli,
                    conflict_warning,
                );
            }

            return self.make_decision(
                candidate,
                ActivationOutcome::RecommendNow,
                reason_codes,
                score_milli,
                conflict_warning,
            );
        }

        self.make_decision(
            candidate,
            ActivationOutcome::RecommendDeferred,
            reason_codes,
            score_milli,
            conflict_warning,
        )
    }

    fn candidate_cursor_exceeds_frontier(
        candidate: CanonicalCommitCursor,
        frontier: CanonicalCommitCursor,
    ) -> bool {
        candidate > frontier
    }

    fn fail_closed_reason(
        candidate: &ActivationCandidate,
        gate: &ActivationGateContext,
    ) -> Option<ActivationReasonCode> {
        if candidate.memory_id.trim().is_empty()
            || candidate.version_id.trim().is_empty()
            || candidate.scope_id.trim().is_empty()
        {
            return Some(ActivationReasonCode::InvalidCandidateIdentity);
        }

        if !gate.authority_verified {
            return Some(ActivationReasonCode::AuthorityUnknown);
        }

        match gate.verified_index_gap_state {
            GapState::KnownNoGap => {}
            GapState::KnownGap => {
                return Some(ActivationReasonCode::IndexGapOrUnverified);
            }
            GapState::Unknown => {
                return Some(ActivationReasonCode::IndexGapStateUnknown);
            }
        }

        if gate.require_candidate_fence_proof && candidate.forget_fence_cursor.is_none() {
            return Some(ActivationReasonCode::MissingFenceProof);
        }

        if gate.fenced_memory_ids.contains(&candidate.memory_id)
            || candidate
                .forget_fence_cursor
                .is_some_and(|cursor| cursor != gate.active_forget_fence_cursor)
        {
            return Some(ActivationReasonCode::ForgetFenced);
        }

        if candidate.permission_epoch != gate.required_permission_epoch {
            return Some(ActivationReasonCode::PermissionEpochMismatch);
        }

        if !gate.required_scopes.contains(&candidate.scope_id) {
            return Some(ActivationReasonCode::ScopeDenied);
        }

        match gate.commit_cursor_authority {
            CommitCursorAuthority::RequirePositive => {
                if candidate.canonical_cursor == CanonicalCommitCursor::new(0)
                    || (gate.required_commit_cursor != CanonicalCommitCursor::new(0)
                        && Self::candidate_cursor_exceeds_frontier(
                            candidate.canonical_cursor,
                            gate.required_commit_cursor,
                        ))
                {
                    return Some(ActivationReasonCode::CommitCursorLag);
                }

                // A zero required cursor means that no canonical D fence
                // frontier is available for comparison. It is not a synthesized
                // maximum or a locally minted authority value. Positive candidate
                // cursors remain eligible; zero candidate cursors remain unknown
                // and fail closed.
            }
            CommitCursorAuthority::KnownEmptyInitialStore => {
                let verified_empty_store = gate.authority_verified
                    && gate.required_commit_cursor == CanonicalCommitCursor::new(0)
                    && gate.active_forget_fence_cursor == ForgetFenceCursor::new(0)
                    && gate.required_permission_epoch == PermissionEpoch::new(0);

                if candidate.canonical_cursor == CanonicalCommitCursor::new(0) {
                    if !verified_empty_store {
                        return Some(ActivationReasonCode::CommitCursorLag);
                    }
                } else if verified_empty_store
                    || (gate.required_commit_cursor != CanonicalCommitCursor::new(0)
                        && Self::candidate_cursor_exceeds_frontier(
                            candidate.canonical_cursor,
                            gate.required_commit_cursor,
                        ))
                {
                    return Some(ActivationReasonCode::CommitCursorLag);
                }

                // A verified empty initial store is the only case in which
                // a zero candidate cursor is accepted.
            }
            CommitCursorAuthority::RequireCommittedWithinSnapshot { snapshot_cursor } => {
                if snapshot_cursor < gate.required_commit_cursor {
                    return Some(ActivationReasonCode::CommitCursorLag);
                }

                if candidate.canonical_cursor == CanonicalCommitCursor::new(0) {
                    return Some(ActivationReasonCode::CommitCursorLag);
                }

                // The snapshot cursor is the authoritative frontier.
                // A zero snapshot means no frontier is available for comparison,
                // not that only a zero candidate can be accepted.
                if snapshot_cursor != CanonicalCommitCursor::new(0)
                    && Self::candidate_cursor_exceeds_frontier(
                        candidate.canonical_cursor,
                        snapshot_cursor,
                    )
                {
                    return Some(ActivationReasonCode::CommitCursorLag);
                }
            }
        }

        if !candidate.features.lifecycle_eligible {
            return Some(ActivationReasonCode::LifecycleIneligible);
        }

        if candidate
            .expires_at_unix_secs
            .is_some_and(|expires_at| expires_at <= gate.now_unix_secs)
        {
            return Some(ActivationReasonCode::ExpiredFreshness);
        }

        None
    }

    fn score_milli(&self, features: &ActivationFeatures) -> u16 {
        match self.scoring_mode {
            ScoringMode::SimpleRelevanceBaseline => Self::simple_relevance_score_milli(features),
            ScoringMode::ProvisionalEightDimWeighted => {
                Self::provisional_eight_dim_weighted_score_milli(features)
            }
        }
    }

    /// Compute the benchmark-neutral 0..=1000 baseline score solely from
    /// clamped `semantic_relevance_milli`.
    fn simple_relevance_score_milli(features: &ActivationFeatures) -> u16 {
        features.semantic_relevance_milli.min(1_000)
    }

    /// Compute the provisional, unbenchmarked 0..=1000 8-dimension weighted
    /// compatibility score.
    ///
    /// Weights are unbenchmarked compatibility constants summing to 1,000:
    /// semantic 250, entity 100, temporal 100, decision impact 150,
    /// confidence 100, source trust 100, evidence 100, and inverse risk 100.
    ///
    /// Evidence balance is mapped from [-1000, 1000] to [0, 1000].
    /// Risk is a score penalty; the independent explicit-recall gate above
    /// still prevents high-risk candidates from being auto-injected.
    fn provisional_eight_dim_weighted_score_milli(features: &ActivationFeatures) -> u16 {
        let semantic = u64::from(features.semantic_relevance_milli.min(1_000));
        let entity = u64::from(features.entity_match_milli.min(1_000));
        let temporal = u64::from(features.temporal_relevance_milli.min(1_000));
        let impact = u64::from(features.decision_impact_milli.min(1_000));
        let confidence = u64::from(features.confidence_milli.min(1_000));
        let trust = u64::from(features.source_trust_milli.min(1_000));
        let risk = u64::from(features.risk_sensitivity_milli.min(1_000));

        let evidence_balance = features.evidence_balance.clamp(-1_000, 1_000);
        let evidence = ((evidence_balance + 1_000) / 2) as u64;
        let inverse_risk = 1_000 - risk;

        let weighted_sum = semantic * 250
            + entity * 100
            + temporal * 100
            + impact * 150
            + confidence * 100
            + trust * 100
            + evidence * 100
            + inverse_risk * 100;

        (weighted_sum / 1_000) as u16
    }

    fn make_decision(
        &self,
        candidate: &ActivationCandidate,
        outcome: ActivationOutcome,
        reason_codes: Vec<ActivationReasonCode>,
        score_milli: u16,
        conflict_warning: Option<String>,
    ) -> ActivationDecision {
        ActivationDecision {
            policy_id: self.config.policy_id.clone(),
            policy_version: self.config.policy_version.clone(),
            memory_id: candidate.memory_id.clone(),
            version_id: candidate.version_id.clone(),
            outcome,
            reason_codes,
            score_milli,
            conflict_warning,
            estimated_tokens: candidate.features.estimated_tokens,
            permission_epoch: candidate.permission_epoch,
            forget_fence_cursor: candidate.forget_fence_cursor,
            evaluated_at_unix_secs: candidate.evaluated_at_unix_secs,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_gate() -> ActivationGateContext {
        ActivationGateContext {
            required_scopes: BTreeSet::from(["memory:read".to_owned()]),
            required_permission_epoch: PermissionEpoch::new(3),
            required_commit_cursor: CanonicalCommitCursor::new(50),
            commit_cursor_authority: CommitCursorAuthority::RequirePositive,
            active_forget_fence_cursor: ForgetFenceCursor::new(10),
            fenced_memory_ids: BTreeSet::new(),
            verified_index_gap_state: GapState::KnownNoGap,
            authority_verified: true,
            require_candidate_fence_proof: true,
            now_unix_secs: 1_000,
        }
    }

    fn sample_candidate(id: &str, semantic_relevance_milli: u16) -> ActivationCandidate {
        ActivationCandidate {
            memory_id: id.to_owned(),
            version_id: format!("{id}-v1"),
            scope_id: "memory:read".to_owned(),
            canonical_cursor: CanonicalCommitCursor::new(50),
            forget_fence_cursor: Some(ForgetFenceCursor::new(10)),
            permission_epoch: PermissionEpoch::new(3),
            conflict_set_id: None,
            evaluated_at_unix_secs: 1_000,
            expires_at_unix_secs: None,
            features: ActivationFeatures {
                semantic_relevance_milli,
                entity_match_milli: 0,
                temporal_relevance_milli: 0,
                decision_impact_milli: 0,
                risk_sensitivity_milli: 0,
                confidence_milli: 0,
                source_trust_milli: 0,
                evidence_balance: -1_000,
                estimated_tokens: 10,
                already_in_context: false,
                has_unresolved_conflict: false,
                lifecycle_eligible: true,
                requires_explicit_recall: false,
            },
        }
    }

    #[test]
    fn simple_relevance_baseline_scores_and_ranks_solely_by_semantic_relevance() {
        assert_eq!(ScoringMode::default(), ScoringMode::SimpleRelevanceBaseline);

        let engine = ActivationPolicyConfig::simple_baseline("baseline", "1", 100)
            .with_scoring_mode(ScoringMode::SimpleRelevanceBaseline)
            .expect("valid baseline config");
        assert_eq!(engine.scoring_mode(), ScoringMode::SimpleRelevanceBaseline);

        // High semantic relevance with zeroed-out auxiliary heuristic dimensions
        // must score strictly by semantic_relevance_milli (clamped at 1_000).
        let mut high_semantic = sample_candidate("mem-high-sem", 1_500);
        high_semantic.features.entity_match_milli = 0;
        high_semantic.features.temporal_relevance_milli = 0;
        high_semantic.features.decision_impact_milli = 0;
        high_semantic.features.confidence_milli = 0;
        high_semantic.features.source_trust_milli = 0;
        high_semantic.features.evidence_balance = -1_000;
        high_semantic.features.risk_sensitivity_milli = 700; // at ceiling, not over

        // Low semantic relevance with maxed-out auxiliary heuristic dimensions
        // must NOT be inflated above its semantic_relevance_milli.
        let mut low_semantic = sample_candidate("mem-low-sem", 350);
        low_semantic.features.entity_match_milli = 1_000;
        low_semantic.features.temporal_relevance_milli = 1_000;
        low_semantic.features.decision_impact_milli = 1_000;
        low_semantic.features.confidence_milli = 1_000;
        low_semantic.features.source_trust_milli = 1_000;
        low_semantic.features.evidence_balance = 1_000;
        low_semantic.features.risk_sensitivity_milli = 0;

        let mid_semantic = sample_candidate("mem-mid-sem", 550);

        let decisions =
            engine.evaluate_batch(&[high_semantic, mid_semantic, low_semantic], &sample_gate());

        assert_eq!(decisions[0].score_milli, 1_000);
        assert_eq!(decisions[0].outcome, ActivationOutcome::RecommendNow);
        assert_eq!(decisions[1].score_milli, 550);
        assert_eq!(decisions[1].outcome, ActivationOutcome::RecommendDeferred);
        assert_eq!(decisions[2].score_milli, 350);
        assert_eq!(decisions[2].outcome, ActivationOutcome::Exclude);
        assert!(decisions[2]
            .reason_codes
            .contains(&ActivationReasonCode::LowRelevanceExcluded));
        assert!(decisions[0].score_milli > decisions[1].score_milli);
        assert!(decisions[1].score_milli > decisions[2].score_milli);
    }

    #[test]
    fn simple_relevance_baseline_enforces_all_hard_gates_and_safety_gates() {
        let engine = ActivationPolicyEngine::simple_baseline(
            ActivationPolicyConfig::simple_baseline("baseline", "1", 100),
        )
        .expect("valid baseline engine");
        let gate = sample_gate();

        // Priority 1: forget fence overrides maximum semantic relevance.
        let mut fenced_gate = gate.clone();
        fenced_gate.fenced_memory_ids.insert("mem-fenced".to_owned());
        let fenced = sample_candidate("mem-fenced", 1_000);
        let decision = engine.evaluate_candidate(&fenced, &fenced_gate);
        assert_eq!(decision.outcome, ActivationOutcome::Exclude);
        assert_eq!(decision.score_milli, 0);
        assert!(decision
            .reason_codes
            .contains(&ActivationReasonCode::ForgetFenced));

        // Priority 1: scope denial fails closed.
        let mut wrong_scope = sample_candidate("mem-scope", 1_000);
        wrong_scope.scope_id = "memory:secret".to_owned();
        let decision = engine.evaluate_candidate(&wrong_scope, &gate);
        assert_eq!(decision.outcome, ActivationOutcome::Exclude);
        assert_eq!(decision.score_milli, 0);
        assert!(decision
            .reason_codes
            .contains(&ActivationReasonCode::ScopeDenied));

        // Priority 1: index gap fails closed.
        let mut gap_gate = gate.clone();
        gap_gate.verified_index_gap_state = GapState::KnownGap;
        let decision = engine.evaluate_candidate(&sample_candidate("mem-gap", 1_000), &gap_gate);
        assert_eq!(decision.outcome, ActivationOutcome::Exclude);
        assert_eq!(decision.score_milli, 0);
        assert!(decision
            .reason_codes
            .contains(&ActivationReasonCode::IndexGapOrUnverified));

        // Priority 1: expired freshness fails closed.
        let mut expired = sample_candidate("mem-expired", 1_000);
        expired.expires_at_unix_secs = Some(1_000);
        let decision = engine.evaluate_candidate(&expired, &gate);
        assert_eq!(decision.outcome, ActivationOutcome::Exclude);
        assert_eq!(decision.score_milli, 0);
        assert!(decision
            .reason_codes
            .contains(&ActivationReasonCode::ExpiredFreshness));

        // Priority 2: high risk requires explicit recall even with max semantic relevance.
        let mut high_risk = sample_candidate("mem-risk", 1_000);
        high_risk.features.risk_sensitivity_milli = 701;
        high_risk.features.source_trust_milli = 1_000;
        high_risk.features.evidence_balance = 1_000;
        let decision = engine.evaluate_candidate(&high_risk, &gate);
        assert_eq!(decision.outcome, ActivationOutcome::RequireExplicitRecall);
        assert_eq!(decision.score_milli, 1_000);
        assert!(decision
            .reason_codes
            .contains(&ActivationReasonCode::HighRiskRequiresRecall));

        // Priority 2: unresolved conflict + explicit recall are both preserved.
        let mut disputed = sample_candidate("mem-disputed", 950);
        disputed.conflict_set_id = Some("cs-9".to_owned());
        disputed.features.has_unresolved_conflict = true;
        disputed.features.requires_explicit_recall = true;
        let decision = engine.evaluate_candidate(&disputed, &gate);
        assert_eq!(decision.outcome, ActivationOutcome::RequireExplicitRecall);
        assert_eq!(decision.score_milli, 950);
        assert!(decision.conflict_warning.is_some());
        assert!(decision
            .reason_codes
            .contains(&ActivationReasonCode::UnresolvedConflictPreserved));
        assert!(decision
            .reason_codes
            .contains(&ActivationReasonCode::ExplicitRecallRequired));
    }
}
