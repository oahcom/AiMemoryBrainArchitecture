//! Memory projection stages and deterministic stage classification.
//!
//! ProjectionStage is independent of ContextTier. It represents the S0-S3
//! projection dimension and does not modify existing budget or selection
//! behavior.

use serde::{Deserialize, Serialize};

/// Memory projection stage.
#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub enum ProjectionStage {
    /// Minimal projection.
    S0,
    /// Low-detail projection.
    S1,
    /// Intermediate projection.
    S2,
    /// Full-detail projection.
    S3,
}

impl ProjectionStage {
    fn promote(self) -> Self {
        match self {
            Self::S0 => Self::S1,
            Self::S1 => Self::S2,
            Self::S2 => Self::S3,
            Self::S3 => Self::S3,
        }
    }

    fn demote(self) -> Self {
        match self {
            Self::S0 => Self::S0,
            Self::S1 => Self::S0,
            Self::S2 => Self::S1,
            Self::S3 => Self::S2,
        }
    }
}

/// Read-only signals used to classify a projection stage.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ProjectionInputs {
    /// Currently active projection stage.
    pub current_stage: ProjectionStage,
    /// Number of consecutive steps moving in the same direction.
    pub consecutive_same_direction_steps: u32,
    /// Number of currently unresolved disagreements.
    pub unresolved_disagreements: u32,
    /// Whether a new entity or symbol jump has been observed.
    pub new_entity_or_symbol_jump: bool,
}

/// Configurable projection classification thresholds.
///
/// All thresholds remain experimental parameters until local replay
/// evaluation establishes suitable values.
#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct ProjectionThresholds {
    /// Consecutive same-direction steps required for promotion.
    /// [待实测校准]
    pub promote_after_steps: u32,
    /// Unresolved disagreements required for demotion.
    /// [待实测校准]
    pub demote_at_disagreements: u32,
}

/// Classifies the next projection stage deterministically.
///
/// Classification precedence:
/// 1. A new entity or symbol jump selects S0.
/// 2. Reaching the disagreement threshold demotes one stage.
/// 3. Reaching the promotion threshold promotes one stage.
/// 4. Otherwise, the current stage is retained.
///
/// Threshold comparisons use `>=`, so equality belongs to the
/// corresponding transition boundary.
pub fn classify(inputs: ProjectionInputs, thresholds: ProjectionThresholds) -> ProjectionStage {
    if inputs.new_entity_or_symbol_jump {
        return ProjectionStage::S0;
    }

    if inputs.unresolved_disagreements >= thresholds.demote_at_disagreements {
        return inputs.current_stage.demote();
    }

    if inputs.consecutive_same_direction_steps >= thresholds.promote_after_steps {
        return inputs.current_stage.promote();
    }

    inputs.current_stage
}

#[cfg(test)]
mod tests {
    use super::*;

    fn thresholds() -> ProjectionThresholds {
        ProjectionThresholds {
            promote_after_steps: 3,
            demote_at_disagreements: 2,
        }
    }

    fn inputs(
        stage: ProjectionStage,
        steps: u32,
        disagreements: u32,
        jump: bool,
    ) -> ProjectionInputs {
        ProjectionInputs {
            current_stage: stage,
            consecutive_same_direction_steps: steps,
            unresolved_disagreements: disagreements,
            new_entity_or_symbol_jump: jump,
        }
    }

    #[test]
    fn classification_is_deterministic() {
        let input = inputs(ProjectionStage::S1, 3, 0, false);
        let first = classify(input, thresholds());
        let second = classify(input, thresholds());

        assert_eq!(first, second);
        assert_eq!(first, ProjectionStage::S2);
    }

    #[test]
    fn promotion_threshold_includes_equality() {
        assert_eq!(
            classify(inputs(ProjectionStage::S1, 3, 0, false), thresholds()),
            ProjectionStage::S2
        );
    }

    #[test]
    fn promotion_does_not_occur_below_threshold() {
        assert_eq!(
            classify(inputs(ProjectionStage::S1, 2, 0, false), thresholds()),
            ProjectionStage::S1
        );
    }

    #[test]
    fn demotion_threshold_includes_equality() {
        assert_eq!(
            classify(inputs(ProjectionStage::S2, 0, 2, false), thresholds()),
            ProjectionStage::S1
        );
    }

    #[test]
    fn entity_jump_takes_precedence() {
        assert_eq!(
            classify(inputs(ProjectionStage::S3, 10, 0, true), thresholds()),
            ProjectionStage::S0
        );
    }

    #[test]
    fn stages_remain_within_bounds() {
        assert_eq!(
            classify(inputs(ProjectionStage::S3, 10, 0, false), thresholds()),
            ProjectionStage::S3
        );

        assert_eq!(
            classify(inputs(ProjectionStage::S0, 0, 10, false), thresholds()),
            ProjectionStage::S0
        );
    }
}
