//! Deterministic Phase 1 candidate pipeline: content dedupe, revision
//! invalidation, and budget trimming.
//!
//! Every ordering below is a total order over `OpaqueId`, and grouping uses
//! `BTreeMap`/`BTreeSet`, so the output never depends on input order or on
//! hash-map iteration order.

use memory_context::{ContextBudget, ContextCandidate};
use memory_domain::OpaqueId;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};
use std::fmt;

/// A candidate plus the metadata the pipeline needs that `ContextCandidate`
/// does not carry.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct CompilableCandidate {
    pub candidate: ContextCandidate,
    /// Logical identity of the fact/claim, e.g. `fact:user:timezone`.
    pub identity_key: String,
    /// Revision of that identity; a higher revision supersedes lower ones.
    pub revision: u64,
    /// Required candidates are never dropped by budget trimming.
    pub required: bool,
}

impl CompilableCandidate {
    pub fn new(
        candidate: ContextCandidate,
        identity_key: impl Into<String>,
        revision: u64,
        required: bool,
    ) -> Result<Self, PipelineError> {
        let candidate = Self {
            candidate,
            identity_key: identity_key.into(),
            revision,
            required,
        };
        validate_one(&candidate)?;
        Ok(candidate)
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum PipelineError {
    InvalidBudget,
    EmptyIdentityKey { entry_id: OpaqueId },
    EmptyContentHash { entry_id: OpaqueId },
    DuplicateEntryId { entry_id: OpaqueId },
}

impl fmt::Display for PipelineError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::InvalidBudget => write!(formatter, "budget limits must be non-zero"),
            Self::EmptyIdentityKey { entry_id } => {
                write!(
                    formatter,
                    "empty identity_key for entry {}",
                    entry_id.as_str()
                )
            }
            Self::EmptyContentHash { entry_id } => {
                write!(
                    formatter,
                    "empty content_hash for entry {}",
                    entry_id.as_str()
                )
            }
            Self::DuplicateEntryId { entry_id } => {
                write!(formatter, "duplicate entry_id {}", entry_id.as_str())
            }
        }
    }
}

impl std::error::Error for PipelineError {}

#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct DroppedDuplicate {
    pub candidate: ContextCandidate,
    pub kept_entry_id: OpaqueId,
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct InvalidatedCandidate {
    pub candidate: ContextCandidate,
    pub superseded_by: OpaqueId,
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct TrimOutcome {
    pub retained: Vec<ContextCandidate>,
    pub dropped: Vec<ContextCandidate>,
    pub required_overflow: bool,
}

#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct PipelineOutcome {
    pub retained: Vec<ContextCandidate>,
    pub dropped_duplicates: Vec<DroppedDuplicate>,
    pub invalidated: Vec<InvalidatedCandidate>,
    pub dropped_by_budget: Vec<ContextCandidate>,
    pub required_overflow: bool,
}

fn validate_one(candidate: &CompilableCandidate) -> Result<(), PipelineError> {
    let entry_id = &candidate.candidate.entry_id;
    if candidate.identity_key.trim().is_empty() {
        return Err(PipelineError::EmptyIdentityKey {
            entry_id: entry_id.clone(),
        });
    }
    if candidate.candidate.content_hash.trim().is_empty() {
        return Err(PipelineError::EmptyContentHash {
            entry_id: entry_id.clone(),
        });
    }
    Ok(())
}

fn validate_candidates(candidates: &[CompilableCandidate]) -> Result<(), PipelineError> {
    let mut seen = BTreeSet::new();
    for candidate in candidates {
        validate_one(candidate)?;
        if !seen.insert(candidate.candidate.entry_id.clone()) {
            return Err(PipelineError::DuplicateEntryId {
                entry_id: candidate.candidate.entry_id.clone(),
            });
        }
    }
    Ok(())
}

fn check_budget(budget: &ContextBudget) -> Result<(), PipelineError> {
    budget.validate().map_err(|_| PipelineError::InvalidBudget)
}

/// Keeps exactly one candidate per equivalent group: same `content_hash`, or
/// same `(identity_key, revision)`. The winner is the smallest `entry_id`, so
/// the outcome is independent of input order.
pub fn deduplicate(
    mut candidates: Vec<CompilableCandidate>,
) -> Result<(Vec<CompilableCandidate>, Vec<DroppedDuplicate>), PipelineError> {
    validate_candidates(&candidates)?;
    candidates.sort_by(|left, right| left.candidate.entry_id.cmp(&right.candidate.entry_id));

    let mut by_hash: BTreeMap<String, OpaqueId> = BTreeMap::new();
    let mut by_identity: BTreeMap<(String, u64), OpaqueId> = BTreeMap::new();
    let mut kept = Vec::new();
    let mut dropped = Vec::new();

    for candidate in candidates {
        let hash_key = candidate.candidate.content_hash.clone();
        let identity_key = (candidate.identity_key.clone(), candidate.revision);
        let duplicate_of = by_hash
            .get(&hash_key)
            .or_else(|| by_identity.get(&identity_key))
            .cloned();
        if let Some(kept_entry_id) = duplicate_of {
            dropped.push(DroppedDuplicate {
                candidate: candidate.candidate,
                kept_entry_id,
            });
            continue;
        }
        by_hash
            .entry(hash_key)
            .or_insert_with(|| candidate.candidate.entry_id.clone());
        by_identity
            .entry(identity_key)
            .or_insert_with(|| candidate.candidate.entry_id.clone());
        kept.push(candidate);
    }

    dropped.sort_by(|left, right| {
        left.kept_entry_id
            .cmp(&right.kept_entry_id)
            .then_with(|| left.candidate.entry_id.cmp(&right.candidate.entry_id))
    });
    Ok((kept, dropped))
}

/// Keeps only the winning revision per `identity_key`: highest `revision`,
/// then smallest `entry_id`. All revisions are aggregated before the decision,
/// so A-then-B and B-then-A produce the same result.
pub fn invalidate_superseded(
    mut candidates: Vec<CompilableCandidate>,
) -> Result<(Vec<CompilableCandidate>, Vec<InvalidatedCandidate>), PipelineError> {
    validate_candidates(&candidates)?;
    candidates.sort_by(|left, right| left.candidate.entry_id.cmp(&right.candidate.entry_id));

    let mut winners: BTreeMap<String, (u64, OpaqueId)> = BTreeMap::new();
    for candidate in &candidates {
        let replace = match winners.get(&candidate.identity_key) {
            None => true,
            Some((revision, entry_id)) => {
                candidate.revision > *revision
                    || (candidate.revision == *revision && candidate.candidate.entry_id < *entry_id)
            }
        };
        if replace {
            winners.insert(
                candidate.identity_key.clone(),
                (candidate.revision, candidate.candidate.entry_id.clone()),
            );
        }
    }

    let mut kept = Vec::new();
    let mut invalidated = Vec::new();
    for candidate in candidates {
        let superseded_by = winners
            .get(&candidate.identity_key)
            .map(|(_, entry_id)| entry_id.clone())
            .expect("every identity key inserted a winner");
        if superseded_by == candidate.candidate.entry_id {
            kept.push(candidate);
        } else {
            invalidated.push(InvalidatedCandidate {
                candidate: candidate.candidate,
                superseded_by,
            });
        }
    }

    invalidated.sort_by(|left, right| {
        left.superseded_by
            .cmp(&right.superseded_by)
            .then_with(|| left.candidate.entry_id.cmp(&right.candidate.entry_id))
    });
    Ok((kept, invalidated))
}

/// Required candidates are always retained. Optional candidates are admitted
/// by descending `priority`, ascending `tier`, ascending `entry_id`, skipping
/// any candidate that would overflow the entry or rendered-byte limit.
pub fn trim_to_budget(
    budget: &ContextBudget,
    mut candidates: Vec<CompilableCandidate>,
) -> Result<TrimOutcome, PipelineError> {
    check_budget(budget)?;
    validate_candidates(&candidates)?;
    candidates.sort_by(|left, right| left.candidate.entry_id.cmp(&right.candidate.entry_id));

    let (required, mut optional): (Vec<_>, Vec<_>) = candidates
        .into_iter()
        .partition(|candidate| candidate.required);

    let mut required_bytes = 0usize;
    let mut bytes_overflowed = false;
    for candidate in &required {
        match required_bytes.checked_add(candidate.candidate.rendered_content.len()) {
            Some(total) => required_bytes = total,
            None => bytes_overflowed = true,
        }
    }
    let required_overflow = bytes_overflowed
        || required.len() > budget.max_entries
        || required_bytes > budget.max_rendered_bytes;

    let mut retained: Vec<ContextCandidate> = required
        .into_iter()
        .map(|candidate| candidate.candidate)
        .collect();
    let mut dropped = Vec::new();

    if required_overflow {
        dropped.extend(optional.into_iter().map(|candidate| candidate.candidate));
    } else {
        optional.sort_by(|left, right| {
            right
                .candidate
                .priority
                .cmp(&left.candidate.priority)
                .then_with(|| left.candidate.tier.cmp(&right.candidate.tier))
                .then_with(|| left.candidate.entry_id.cmp(&right.candidate.entry_id))
        });

        let mut entries = retained.len();
        let mut rendered_bytes = required_bytes;
        for candidate in optional {
            let next_bytes = rendered_bytes.checked_add(candidate.candidate.rendered_content.len());
            let fits = entries < budget.max_entries
                && next_bytes
                    .map(|total| total <= budget.max_rendered_bytes)
                    .unwrap_or(false);
            if fits {
                entries += 1;
                rendered_bytes = next_bytes.expect("checked above");
                retained.push(candidate.candidate);
            } else {
                dropped.push(candidate.candidate);
            }
        }
    }

    retained.sort_by(|left, right| {
        left.tier
            .cmp(&right.tier)
            .then_with(|| right.priority.cmp(&left.priority))
            .then_with(|| left.entry_id.cmp(&right.entry_id))
    });
    dropped.sort_by(|left, right| left.entry_id.cmp(&right.entry_id));

    Ok(TrimOutcome {
        retained,
        dropped,
        required_overflow,
    })
}

/// Fixed order: dedupe, then invalidate stale revisions, then trim to budget.
pub fn run_minimal_pipeline(
    budget: &ContextBudget,
    candidates: Vec<CompilableCandidate>,
) -> Result<PipelineOutcome, PipelineError> {
    check_budget(budget)?;
    let (deduplicated, dropped_duplicates) = deduplicate(candidates)?;
    let (live, invalidated) = invalidate_superseded(deduplicated)?;
    let trimmed = trim_to_budget(budget, live)?;
    Ok(PipelineOutcome {
        retained: trimmed.retained,
        dropped_duplicates,
        invalidated,
        dropped_by_budget: trimmed.dropped,
        required_overflow: trimmed.required_overflow,
    })
}
