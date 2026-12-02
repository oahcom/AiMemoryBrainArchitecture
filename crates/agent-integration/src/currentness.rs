//! Delivery-side ForgetFence currentness carrier.
//!
//! This module provides a deterministic, standard-library-only representation
//! of a ForgetFence generation reference and its currentness evidence.
//!
//! It does not own ForgetFence authority, perform persistence, access clocks,
//! or independently establish the authoritative current generation.
//! The caller must supply the current authoritative `FenceRef`.
//!
//! A witness is accepted only when its authority and scope match the supplied
//! current fence and its observed generation equals the current generation.
//! Cross-authority observations and observations from a future generation are
//! indeterminate and must never be treated as current.
//!
//! This module deliberately does not modify delivery lifecycle records,
//! applied attestations, or existing delivery payloads.

use std::fmt;

use crate::AdapterError;

/// Maximum permitted length of an authority or scope reference.
pub const FENCE_REF_MAX_LEN: usize = 128;

/// Maximum permitted length of a currentness evidence reference.
pub const EVIDENCE_REF_MAX_LEN: usize = 256;

/// A totally ordered ForgetFence generation.
///
/// Generations use `u64` representation. Ordering is ordinary numeric
/// ordering; generation advancement never wraps around.
#[derive(Clone, Copy, Debug, Default, Eq, PartialEq, Ord, PartialOrd, Hash)]
pub struct FenceGeneration(u64);

impl FenceGeneration {
    /// Construct a generation from its numeric representation.
    pub const fn new(value: u64) -> Self {
        Self(value)
    }

    /// Return the numeric generation.
    pub const fn get(self) -> u64 {
        self.0
    }

    /// Advance by one, saturating at `u64::MAX`.
    ///
    /// Saturation prevents generation wraparound from making an older
    /// generation appear current.
    pub const fn saturating_next(self) -> Self {
        Self(self.0.saturating_add(1))
    }
}

impl fmt::Display for FenceGeneration {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(formatter, "{}", self.0)
    }
}

/// An authoritative ForgetFence reference.
///
/// Authority and scope identify the domain in which generation comparisons
/// are meaningful. A generation from another authority or scope cannot be
/// classified as stale or current.
#[derive(Clone, Debug, Eq, PartialEq, Ord, PartialOrd, Hash)]
pub struct FenceRef {
    pub authority_ref: String,
    pub scope_ref: String,
    pub generation: FenceGeneration,
}

impl FenceRef {
    /// Construct and validate an authoritative fence reference.
    pub fn new(
        authority_ref: impl Into<String>,
        scope_ref: impl Into<String>,
        generation: FenceGeneration,
    ) -> Result<Self, AdapterError> {
        let authority_ref = authority_ref.into();
        let scope_ref = scope_ref.into();

        validate_reference(&authority_ref, "authority_ref", FENCE_REF_MAX_LEN)?;

        validate_reference(&scope_ref, "scope_ref", FENCE_REF_MAX_LEN)?;

        Ok(Self {
            authority_ref,
            scope_ref,
            generation,
        })
    }
}

/// Evidence that a particular fence generation was observed.
///
/// `fence` identifies the authority and scope to which the observation
/// belongs. `observed_at_generation` records the generation actually
/// observed. `evidence_ref` identifies the evidence supporting that
/// observation.
#[derive(Clone, Debug, Eq, PartialEq, Ord, PartialOrd)]
pub struct CurrentnessWitness {
    pub fence: FenceRef,
    pub observed_at_generation: FenceGeneration,
    pub evidence_ref: String,
}

impl CurrentnessWitness {
    /// Construct a witness and validate its evidence reference.
    pub fn new(
        fence: FenceRef,
        observed_at_generation: FenceGeneration,
        evidence_ref: impl Into<String>,
    ) -> Result<Self, AdapterError> {
        let evidence_ref = evidence_ref.into();

        validate_reference(&evidence_ref, "evidence_ref", EVIDENCE_REF_MAX_LEN)?;

        Ok(Self {
            fence,
            observed_at_generation,
            evidence_ref,
        })
    }

    /// Evaluate this witness against an authoritative current fence.
    ///
    /// The result is:
    ///
    /// - `Unknown` when authority or scope differs.
    /// - `Current` when the observed generation equals the current generation.
    /// - `Stale` when the observed generation precedes the current generation.
    /// - `Unknown` when the observed generation is in the future.
    ///
    /// This function does not independently establish the authoritative
    /// current generation.
    pub fn evaluate(&self, current: &FenceRef) -> CurrentnessVerdict {
        if self.fence.authority_ref != current.authority_ref
            || self.fence.scope_ref != current.scope_ref
        {
            return CurrentnessVerdict::Unknown;
        }

        match self.observed_at_generation.cmp(&current.generation) {
            std::cmp::Ordering::Equal => CurrentnessVerdict::Current,
            std::cmp::Ordering::Less => CurrentnessVerdict::Stale {
                observed: self.observed_at_generation,
                current: current.generation,
            },
            std::cmp::Ordering::Greater => CurrentnessVerdict::Unknown,
        }
    }
}

/// The result of evaluating a currentness witness.
#[derive(Clone, Copy, Debug, Eq, PartialEq, Ord, PartialOrd)]
pub enum CurrentnessVerdict {
    /// The observed generation matches the supplied current generation.
    Current,

    /// The observed generation is older than the supplied current generation.
    Stale {
        observed: FenceGeneration,
        current: FenceGeneration,
    },

    /// Currentness cannot be established.
    ///
    /// This includes authority/scope mismatches and future observations.
    Unknown,
}

/// Require a witness to be current before delivery-side application.
///
/// Both `Stale` and `Unknown` are rejected. This function does not replace
/// or override the authoritative ForgetFence decision.
pub fn require_current(
    witness: &CurrentnessWitness,
    current: &FenceRef,
) -> Result<(), AdapterError> {
    match witness.evaluate(current) {
        CurrentnessVerdict::Current => Ok(()),
        CurrentnessVerdict::Stale { observed, current } => {
            Err(AdapterError::ForgetFenceNotCurrent {
                observed_generation: observed.get(),
                current_generation: current.get(),
            })
        }
        CurrentnessVerdict::Unknown => Err(AdapterError::ForgetFenceNotCurrent {
            observed_generation: witness.observed_at_generation.get(),
            current_generation: current.generation.get(),
        }),
    }
}

/// Validate a nonempty, bounded, control-character-free reference.
fn validate_reference(
    value: &str,
    field: &'static str,
    max_len: usize,
) -> Result<(), AdapterError> {
    if value.trim().is_empty() {
        return Err(AdapterError::InvalidCurrentnessWitness {
            field,
            reason: "must not be empty",
        });
    }

    if value.len() > max_len {
        return Err(AdapterError::InvalidCurrentnessWitness {
            field,
            reason: "exceeds maximum byte length",
        });
    }

    if value.chars().any(char::is_control) {
        return Err(AdapterError::InvalidCurrentnessWitness {
            field,
            reason: "contains a control character",
        });
    }

    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fence(generation: u64) -> FenceRef {
        FenceRef::new("authority-A", "scope-A", FenceGeneration::new(generation))
            .expect("valid fence")
    }

    fn witness(observed: u64, fence_generation: u64) -> CurrentnessWitness {
        CurrentnessWitness::new(
            fence(fence_generation),
            FenceGeneration::new(observed),
            "evidence-001",
        )
        .expect("valid witness")
    }

    #[test]
    fn constructs_valid_fence_and_witness() {
        let fence = fence(10);
        let witness =
            CurrentnessWitness::new(fence.clone(), FenceGeneration::new(10), "evidence-001")
                .expect("valid witness");

        assert_eq!(witness.fence, fence);
        assert_eq!(witness.observed_at_generation.get(), 10);
        assert_eq!(witness.evidence_ref, "evidence-001");
    }

    #[test]
    fn rejects_empty_authority_reference() {
        let result = FenceRef::new("", "scope-A", FenceGeneration::new(1));

        assert_eq!(
            result,
            Err(AdapterError::InvalidCurrentnessWitness {
                field: "authority_ref",
                reason: "must not be empty",
            })
        );
    }

    #[test]
    fn rejects_whitespace_only_scope_reference() {
        let result = FenceRef::new("authority-A", " \t ", FenceGeneration::new(1));

        assert_eq!(
            result,
            Err(AdapterError::InvalidCurrentnessWitness {
                field: "scope_ref",
                reason: "must not be empty",
            })
        );
    }

    #[test]
    fn rejects_overlong_authority_reference() {
        let authority = "a".repeat(FENCE_REF_MAX_LEN + 1);

        let result = FenceRef::new(authority, "scope-A", FenceGeneration::new(1));

        assert_eq!(
            result,
            Err(AdapterError::InvalidCurrentnessWitness {
                field: "authority_ref",
                reason: "exceeds maximum byte length",
            })
        );
    }

    #[test]
    fn rejects_overlong_scope_reference() {
        let scope = "s".repeat(FENCE_REF_MAX_LEN + 1);

        let result = FenceRef::new("authority-A", scope, FenceGeneration::new(1));

        assert_eq!(
            result,
            Err(AdapterError::InvalidCurrentnessWitness {
                field: "scope_ref",
                reason: "exceeds maximum byte length",
            })
        );
    }

    #[test]
    fn rejects_control_characters_in_fence_reference() {
        let result = FenceRef::new("authority\nA", "scope-A", FenceGeneration::new(1));

        assert_eq!(
            result,
            Err(AdapterError::InvalidCurrentnessWitness {
                field: "authority_ref",
                reason: "contains a control character",
            })
        );
    }

    #[test]
    fn rejects_empty_evidence_reference() {
        let result = CurrentnessWitness::new(fence(1), FenceGeneration::new(1), "");

        assert_eq!(
            result,
            Err(AdapterError::InvalidCurrentnessWitness {
                field: "evidence_ref",
                reason: "must not be empty",
            })
        );
    }

    #[test]
    fn rejects_overlong_evidence_reference() {
        let evidence = "e".repeat(EVIDENCE_REF_MAX_LEN + 1);

        let result = CurrentnessWitness::new(fence(1), FenceGeneration::new(1), evidence);

        assert_eq!(
            result,
            Err(AdapterError::InvalidCurrentnessWitness {
                field: "evidence_ref",
                reason: "exceeds maximum byte length",
            })
        );
    }

    #[test]
    fn rejects_control_characters_in_evidence_reference() {
        let result =
            CurrentnessWitness::new(fence(1), FenceGeneration::new(1), "evidence\u{0007}001");

        assert_eq!(
            result,
            Err(AdapterError::InvalidCurrentnessWitness {
                field: "evidence_ref",
                reason: "contains a control character",
            })
        );
    }

    #[test]
    fn same_generation_is_current() {
        assert_eq!(
            witness(10, 10).evaluate(&fence(10)),
            CurrentnessVerdict::Current
        );
    }

    #[test]
    fn older_generation_is_stale() {
        assert_eq!(
            witness(9, 9).evaluate(&fence(10)),
            CurrentnessVerdict::Stale {
                observed: FenceGeneration::new(9),
                current: FenceGeneration::new(10),
            }
        );
    }

    #[test]
    fn different_authority_is_unknown() {
        let witness = witness(10, 10);
        let current =
            FenceRef::new("authority-B", "scope-A", FenceGeneration::new(10)).expect("valid fence");

        assert_eq!(witness.evaluate(&current), CurrentnessVerdict::Unknown);
    }

    #[test]
    fn different_scope_is_unknown() {
        let witness = witness(10, 10);
        let current =
            FenceRef::new("authority-A", "scope-B", FenceGeneration::new(10)).expect("valid fence");

        assert_eq!(witness.evaluate(&current), CurrentnessVerdict::Unknown);
    }

    #[test]
    fn future_generation_is_unknown() {
        assert_eq!(
            witness(11, 11).evaluate(&fence(10)),
            CurrentnessVerdict::Unknown
        );
    }

    #[test]
    fn require_current_accepts_current_witness() {
        let witness = witness(10, 10);

        assert_eq!(require_current(&witness, &fence(10)), Ok(()));
    }

    #[test]
    fn require_current_rejects_stale_witness() {
        let witness = witness(9, 9);

        assert_eq!(
            require_current(&witness, &fence(10)),
            Err(AdapterError::ForgetFenceNotCurrent {
                observed_generation: 9,
                current_generation: 10,
            })
        );
    }

    #[test]
    fn require_current_rejects_unknown_witness() {
        let witness = witness(10, 10);
        let current =
            FenceRef::new("authority-B", "scope-A", FenceGeneration::new(10)).expect("valid fence");

        assert_eq!(
            require_current(&witness, &current),
            Err(AdapterError::ForgetFenceNotCurrent {
                observed_generation: 10,
                current_generation: 10,
            })
        );
    }

    #[test]
    fn generation_saturates_at_u64_max() {
        let maximum = FenceGeneration::new(u64::MAX);

        assert_eq!(maximum.saturating_next(), maximum);
        assert_eq!(maximum.get(), u64::MAX);
        assert_eq!(maximum.to_string(), u64::MAX.to_string());
    }

    #[test]
    fn generation_advances_without_wrapping() {
        let generation = FenceGeneration::new(u64::MAX - 1);

        assert_eq!(generation.saturating_next(), FenceGeneration::new(u64::MAX));
        assert!(FenceGeneration::new(1) < FenceGeneration::new(2));
    }
}
