//! Runtime retrieval contracts with distinct, non-interchangeable cursors.
//!
//! ```compile_fail
//! use memory_runtime::{ForgetFenceCursor, PermissionEpoch};
//! let fence = ForgetFenceCursor(7);
//! let epoch = PermissionEpoch(7);
//! assert_eq!(fence, epoch);
//! ```

use std::collections::BTreeSet;

#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct CanonicalCommitCursor(pub u64);
#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct AggregateRevision(pub u64);
#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct LifecycleEventCursor(pub u64);
#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct ForgetFenceCursor(pub u64);
#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct PermissionEpoch(pub u64);

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct IndexWatermark {
    pub partition_id: String,
    pub applied_through: CanonicalCommitCursor,
    pub has_gap: bool,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct RetrievalScopeFilter {
    pub trusted_scopes: Vec<String>,
    pub principal_id: String,
    pub required_cursor: CanonicalCommitCursor,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct CandidateRecord {
    pub memory_id: String,
    pub version_id: String,
    pub scope_id: String,
    pub canonical_cursor: CanonicalCommitCursor,
    pub forget_fence_cursor: Option<ForgetFenceCursor>,
    pub permission_epoch: PermissionEpoch,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum SuppressionAuthorityState {
    Current {
        active_fence_cursor: ForgetFenceCursor,
        fenced_memory_ids: Vec<String>,
        current_permission_epoch: PermissionEpoch,
    },
    Unknown,
}

#[derive(Clone, Debug, Default, Eq, PartialEq)]
pub struct SuppressionCheckpoint {
    pub suppressed_memory_ids: BTreeSet<String>,
    pub observed_fence_cursor: Option<ForgetFenceCursor>,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct CandidateBatch {
    pub candidates: Vec<CandidateRecord>,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct CheckedBatch {
    pub candidates: Vec<CandidateRecord>,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum RuntimeSuppressionError {
    EmptyPrincipal,
    EmptyTrustedScopes,
    IndexGap,
    IndexStale,
    AuthorityIndeterminate,
    CursorRegression,
}

pub fn candidate_generation(
    filter: &RetrievalScopeFilter,
    watermark: &IndexWatermark,
    raw_candidates: &[CandidateRecord],
) -> Result<CandidateBatch, RuntimeSuppressionError> {
    if filter.principal_id.trim().is_empty() {
        return Err(RuntimeSuppressionError::EmptyPrincipal);
    }
    if filter.trusted_scopes.is_empty() {
        return Err(RuntimeSuppressionError::EmptyTrustedScopes);
    }
    if watermark.has_gap {
        return Err(RuntimeSuppressionError::IndexGap);
    }
    if watermark.applied_through < filter.required_cursor {
        return Err(RuntimeSuppressionError::IndexStale);
    }

    let scopes: BTreeSet<&str> = filter.trusted_scopes.iter().map(String::as_str).collect();
    let mut seen = BTreeSet::new();
    let candidates = raw_candidates
        .iter()
        .filter(|candidate| scopes.contains(candidate.scope_id.as_str()))
        .filter(|candidate| {
            seen.insert((candidate.memory_id.as_str(), candidate.version_id.as_str()))
        })
        .cloned()
        .collect();

    Ok(CandidateBatch { candidates })
}

pub fn apply_suppression_checkpoint(
    batch: CandidateBatch,
    checkpoint: &mut SuppressionCheckpoint,
    authority: &SuppressionAuthorityState,
) -> Result<CheckedBatch, RuntimeSuppressionError> {
    let SuppressionAuthorityState::Current {
        active_fence_cursor,
        fenced_memory_ids,
        current_permission_epoch,
    } = authority
    else {
        return Err(RuntimeSuppressionError::AuthorityIndeterminate);
    };

    if checkpoint
        .observed_fence_cursor
        .is_some_and(|observed| *active_fence_cursor < observed)
    {
        return Err(RuntimeSuppressionError::CursorRegression);
    }

    checkpoint.observed_fence_cursor = Some(*active_fence_cursor);
    let fenced: BTreeSet<&str> = fenced_memory_ids.iter().map(String::as_str).collect();

    let candidates = batch
        .candidates
        .into_iter()
        .filter(|candidate| {
            let suppressed = fenced.contains(candidate.memory_id.as_str())
                || checkpoint
                    .suppressed_memory_ids
                    .contains(&candidate.memory_id)
                || candidate.permission_epoch != *current_permission_epoch;
            if suppressed {
                checkpoint
                    .suppressed_memory_ids
                    .insert(candidate.memory_id.clone());
            }
            !suppressed
        })
        .collect();

    Ok(CheckedBatch { candidates })
}

pub fn emit_results(
    checked: CheckedBatch,
    checkpoint: &SuppressionCheckpoint,
    final_authority: &SuppressionAuthorityState,
) -> Result<Vec<CandidateRecord>, RuntimeSuppressionError> {
    let SuppressionAuthorityState::Current {
        active_fence_cursor,
        fenced_memory_ids,
        current_permission_epoch,
    } = final_authority
    else {
        return Err(RuntimeSuppressionError::AuthorityIndeterminate);
    };

    if checkpoint
        .observed_fence_cursor
        .is_some_and(|observed| *active_fence_cursor < observed)
    {
        return Err(RuntimeSuppressionError::CursorRegression);
    }

    let fenced: BTreeSet<&str> = fenced_memory_ids.iter().map(String::as_str).collect();

    Ok(checked
        .candidates
        .into_iter()
        .filter(|candidate| {
            !checkpoint
                .suppressed_memory_ids
                .contains(&candidate.memory_id)
                && !fenced.contains(candidate.memory_id.as_str())
                && candidate.permission_epoch == *current_permission_epoch
        })
        .collect())
}

pub mod verified_read;
pub use verified_read::*;
