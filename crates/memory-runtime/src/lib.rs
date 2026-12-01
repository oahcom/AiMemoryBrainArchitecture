// added lines: src 131, tests 131, manifests 10, total 272
// 最终返回抑制游标

use memory_domain::MemoryRef;

/// Describes whether the latest authority ordering can be established.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum FinalAuthorityState {
    /// The supplied references are blocked at this final-return checkpoint.
    Current {
        /// References that current authority prevents from being disclosed.
        blocked_memory_refs: Vec<MemoryRef>,
    },
    /// Authority ordering is unavailable; disclosure must fail closed.
    Unavailable,
}

/// Holds candidates immediately after candidate generation.
///
/// This stage cannot be emitted: [`emit_results`] accepts only an
/// [`EmissionCursor`].
///
/// ```compile_fail
/// use memory_domain::MemoryRef;
/// use memory_runtime::{candidate_generation, emit_results};
/// let candidate = MemoryRef::new("m-1").unwrap();
/// let cursor = candidate_generation(&[candidate]);
/// let _ = emit_results(cursor);
/// ```
pub struct CandidateCursor {
    candidates: Vec<MemoryRef>,
}

/// Holds only candidates that survived a suppression checkpoint.
///
/// Suppressed references are retained as audit state and are never restored
/// by a later checkpoint, even if a later authority snapshot no longer blocks
/// them.
pub struct EmissionCursor {
    candidates: Vec<MemoryRef>,
    suppressed_memory_refs: Vec<MemoryRef>,
}

/// Starts the retrieval cursor at the candidate-generation boundary.
///
/// Candidate order and duplicates are preserved.
pub fn candidate_generation(candidates: &[MemoryRef]) -> CandidateCursor {
    CandidateCursor {
        candidates: candidates.to_vec(),
    }
}

/// Applies the mandatory suppression checkpoint after candidate generation.
///
/// The returned cursor is the only cursor accepted by [`emit_results`].
pub fn apply_suppression_checkpoint(
    cursor: CandidateCursor,
    authority: &FinalAuthorityState,
) -> EmissionCursor {
    let (candidates, suppressed_memory_refs) = suppress(cursor.candidates, Vec::new(), authority);
    EmissionCursor {
        candidates,
        suppressed_memory_refs,
    }
}

impl EmissionCursor {
    /// Reapplies the checkpoint without restoring any previously suppressed reference.
    ///
    /// Reapplying the same authority state is idempotent.
    pub fn reapply_checkpoint(self, authority: &FinalAuthorityState) -> Self {
        let (candidates, suppressed_memory_refs) =
            suppress(self.candidates, self.suppressed_memory_refs, authority);
        Self {
            candidates,
            suppressed_memory_refs,
        }
    }

    /// Returns the unique references suppressed during this cursor's lifetime.
    pub fn suppressed_memory_refs(&self) -> &[MemoryRef] {
        &self.suppressed_memory_refs
    }
}

/// Emits the final result after the required suppression checkpoint.
///
/// Consumes the cursor so its checked state cannot be reused or bypassed.
pub fn emit_results(cursor: EmissionCursor) -> Vec<MemoryRef> {
    cursor.candidates
}

/// Applies final-return suppression directly to a candidate slice.
///
/// This compatibility helper preserves candidate order and duplicates.
pub fn final_return_checkpoint(
    candidates: &[MemoryRef],
    authority: &FinalAuthorityState,
) -> Vec<MemoryRef> {
    suppress(candidates.to_vec(), Vec::new(), authority).0
}

fn suppress(
    candidates: Vec<MemoryRef>,
    mut suppressed: Vec<MemoryRef>,
    authority: &FinalAuthorityState,
) -> (Vec<MemoryRef>, Vec<MemoryRef>) {
    let remaining = match authority {
        FinalAuthorityState::Current {
            blocked_memory_refs,
        } => candidates
            .into_iter()
            .filter(|candidate| {
                if blocked_memory_refs
                    .iter()
                    .any(|blocked| blocked == candidate)
                {
                    if !suppressed.iter().any(|item| item == candidate) {
                        suppressed.push(candidate.clone());
                    }
                    false
                } else {
                    true
                }
            })
            .collect(),
        FinalAuthorityState::Unavailable => {
            for candidate in candidates {
                if !suppressed.iter().any(|item| item == &candidate) {
                    suppressed.push(candidate);
                }
            }
            Vec::new()
        }
    };
    (remaining, suppressed)
}
