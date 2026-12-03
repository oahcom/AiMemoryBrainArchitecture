//! Independent cache policy and orthogonal context configuration.
//!
//! Cache policy controls provider-facing context layout independently of
//! projection stages, thinking history, and forget or authorization
//! currentness. Balanced is the default policy.
//!
//! Tool-loop triggering remains enabled. Its frequency is controlled through
//! cooldown steps, not through a disabled policy.
//!
//! This module does not change existing context budget or selection semantics.

use serde::{Deserialize, Serialize};

use super::memory_projection::ProjectionThresholds;

/// Provider-facing cache policy.
#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub enum CachePolicy {
    /// Stable prefix before the provider cache breakpoint, with bounded
    /// post-breakpoint simplification and reordering.
    Balanced,
    /// Preserve cache stability and allow only tail rotation.
    HighCache,
    /// Allow unrestricted manipulation of the full context.
    LowCache,
}

impl Default for CachePolicy {
    /// Returns HighCache as the default cache policy.
    fn default() -> Self {
        Self::HighCache
    }
}

/// Permitted post-breakpoint reordering behavior.
#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub enum ReorderAllowance {
    /// No reordering is permitted.
    None,
    /// Reordering is permitted within a finite implementation-defined bound.
    Finite,
    /// Unrestricted reordering is permitted.
    Unrestricted,
}

/// Data describing the layout constraints of a cache policy.
#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct CacheLayout {
    /// Whether the prefix before the cache breakpoint must remain stable.
    pub stable_prefix_required: bool,
    /// Whether only tail rotation is permitted.
    pub tail_rotation_only: bool,
    /// Whether post-breakpoint simplification is permitted.
    pub post_breakpoint_simplification: bool,
    /// Permitted post-breakpoint reordering.
    pub post_breakpoint_reordering: ReorderAllowance,
}

impl CachePolicy {
    /// Returns the layout constraints associated with this policy.
    pub fn layout(&self) -> CacheLayout {
        match self {
            Self::Balanced => CacheLayout {
                stable_prefix_required: true,
                tail_rotation_only: false,
                post_breakpoint_simplification: true,
                post_breakpoint_reordering: ReorderAllowance::Finite,
            },
            Self::HighCache => CacheLayout {
                stable_prefix_required: true,
                tail_rotation_only: true,
                post_breakpoint_simplification: false,
                post_breakpoint_reordering: ReorderAllowance::None,
            },
            Self::LowCache => CacheLayout {
                stable_prefix_required: false,
                tail_rotation_only: false,
                post_breakpoint_simplification: true,
                post_breakpoint_reordering: ReorderAllowance::Unrestricted,
            },
        }
    }
}

/// Events that can trigger tool-loop execution.
#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub enum ToolLoopTrigger {
    /// Reasoning direction has shifted.
    ReasoningDirectionShift,
    /// The working hypothesis has changed.
    WorkingHypothesisChanged,
    /// A new entity or symbol jump has occurred.
    NewEntityOrSymbolJump,
    /// A consecutive error block has been observed.
    ConsecutiveErrorBlock,
}

/// Tool-loop execution policy.
///
/// The only policy variant is Enabled. Trigger frequency is controlled
/// exclusively by its configurable cooldown.
#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub enum ToolLoopPolicy {
    /// Enables configured tool-loop triggers with the specified cooldown.
    Enabled {
        /// Number of steps between eligible trigger executions.
        /// [待实测校准]
        cooldown_steps: u32,
    },
}

impl ToolLoopPolicy {
    /// Returns the supported trigger set.
    ///
    /// Trigger selection is centralized here so callers use the same
    /// trigger definitions.
    pub fn triggers(&self) -> &'static [ToolLoopTrigger] {
        const TRIGGERS: &[ToolLoopTrigger] = &[
            ToolLoopTrigger::ReasoningDirectionShift,
            ToolLoopTrigger::WorkingHypothesisChanged,
            ToolLoopTrigger::NewEntityOrSymbolJump,
            ToolLoopTrigger::ConsecutiveErrorBlock,
        ];

        TRIGGERS
    }

    /// Returns the configured cooldown in steps.
    pub fn cooldown_steps(&self) -> u32 {
        match self {
            Self::Enabled { cooldown_steps } => *cooldown_steps,
        }
    }
}

/// Configuration for orthogonal context objects.
///
/// Experimental values are configurable and are not considered frozen
/// until local replay evaluation has been completed.
#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
pub struct OrthogonalConfig {
    /// Maximum number of thinking views retained in the K window.
    ///
    /// Must be supplied by the caller; no uncalibrated default is provided.
    /// [待实测校准]
    pub thinking_window_k: usize,

    /// Number of steps used for tool-loop cooldown.
    /// [待实测校准]
    pub cooldown_steps: u32,

    /// Configurable projection stage classification thresholds.
    /// [待实测校准]
    ///
    /// Serialized as `stage_thresholds`. The retired field name
    /// `s0_s3_thresholds` is still accepted on deserialization only; it is
    /// never written back.
    #[serde(alias = "s0_s3_thresholds")]
    pub stage_thresholds: ProjectionThresholds,

    /// Provider-facing cache policy.
    /// Default: Balanced.
    pub cache_policy: CachePolicy,

    /// Tool-loop triggering policy.
    /// Default: Enabled with the configured cooldown.
    pub tool_loop_policy: ToolLoopPolicy,
}

impl OrthogonalConfig {
    /// Creates an orthogonal context configuration from explicitly supplied
    /// experimental parameters.
    ///
    /// Every `[待实测校准]` runtime parameter is mandatory: no uncalibrated
    /// numeric default is provided. Supplying values is a calibration decision
    /// made by the caller, not by this crate.
    pub fn new(
        thinking_window_k: usize,
        cooldown_steps: u32,
        stage_thresholds: ProjectionThresholds,
    ) -> Self {
        Self {
            thinking_window_k,
            cooldown_steps,
            stage_thresholds,
            cache_policy: CachePolicy::default(),
            tool_loop_policy: ToolLoopPolicy::Enabled { cooldown_steps },
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn assert_exhaustive(policy: &ToolLoopPolicy) {
        match policy {
            ToolLoopPolicy::Enabled { .. } => {}
        }
    }

    #[test]
    fn high_cache_is_the_default_cache_policy() {
        assert_eq!(CachePolicy::default(), CachePolicy::HighCache);
    }

    #[test]
    fn balanced_layout_preserves_prefix_and_allows_finite_reordering() {
        let layout = CachePolicy::Balanced.layout();

        assert!(layout.stable_prefix_required);
        assert!(!layout.tail_rotation_only);
        assert!(layout.post_breakpoint_simplification);
        assert_eq!(layout.post_breakpoint_reordering, ReorderAllowance::Finite);
    }

    #[test]
    fn high_cache_layout_only_allows_tail_rotation() {
        let layout = CachePolicy::HighCache.layout();

        assert!(layout.stable_prefix_required);
        assert!(layout.tail_rotation_only);
        assert!(!layout.post_breakpoint_simplification);
        assert_eq!(layout.post_breakpoint_reordering, ReorderAllowance::None);
    }

    #[test]
    fn low_cache_layout_allows_full_context_manipulation() {
        let layout = CachePolicy::LowCache.layout();

        assert!(!layout.stable_prefix_required);
        assert!(!layout.tail_rotation_only);
        assert!(layout.post_breakpoint_simplification);
        assert_eq!(
            layout.post_breakpoint_reordering,
            ReorderAllowance::Unrestricted
        );
    }

    #[test]
    fn tool_loop_policy_is_exhaustive_and_enabled() {
        let policy = ToolLoopPolicy::Enabled { cooldown_steps: 3 };

        assert_exhaustive(&policy);
        assert_eq!(policy.cooldown_steps(), 3);
        assert_eq!(policy.triggers().len(), 4);
    }

    #[test]
    fn disabled_tool_loop_variant_is_rejected_by_serde() {
        let disabled = serde_json::from_str::<ToolLoopPolicy>(r#"{"Disabled":null}"#);

        assert!(disabled.is_err());
    }

    #[test]
    fn enabled_tool_loop_policy_round_trips() {
        let policy = ToolLoopPolicy::Enabled { cooldown_steps: 5 };

        let serialized = serde_json::to_string(&policy).expect("serialization must succeed");

        let restored: ToolLoopPolicy =
            serde_json::from_str(&serialized).expect("deserialization must succeed");

        assert_eq!(restored, policy);
    }

    #[test]
    fn orthogonal_config_requires_explicit_calibration_parameters() {
        let thresholds = ProjectionThresholds {
            promote_after_steps: 3,
            demote_at_disagreements: 2,
        };
        let config = OrthogonalConfig::new(3, 3, thresholds);

        assert_eq!(config.thinking_window_k, 3);
        assert_eq!(config.cooldown_steps, 3);
        assert_eq!(config.stage_thresholds, thresholds);
        assert_eq!(config.cache_policy, CachePolicy::HighCache);

        match config.tool_loop_policy {
            ToolLoopPolicy::Enabled { cooldown_steps } => {
                assert_eq!(cooldown_steps, config.cooldown_steps);
            }
        }
    }

    #[test]
    fn orthogonal_config_preserves_explicit_parameters() {
        let thresholds = ProjectionThresholds {
            promote_after_steps: 7,
            demote_at_disagreements: 4,
        };

        let config = OrthogonalConfig::new(9, 6, thresholds);

        assert_eq!(config.thinking_window_k, 9);
        assert_eq!(config.cooldown_steps, 6);
        assert_eq!(config.stage_thresholds, thresholds);
        assert_eq!(
            config.tool_loop_policy,
            ToolLoopPolicy::Enabled { cooldown_steps: 6 }
        );
    }

    #[test]
    fn orthogonal_config_round_trips() {
        let config = OrthogonalConfig::new(
            3,
            3,
            ProjectionThresholds {
                promote_after_steps: 3,
                demote_at_disagreements: 2,
            },
        );

        let serialized = serde_json::to_string(&config).expect("serialization must succeed");

        let restored: OrthogonalConfig =
            serde_json::from_str(&serialized).expect("deserialization must succeed");

        assert_eq!(restored, config);
    }

    #[test]
    fn legacy_threshold_field_name_is_accepted_on_deserialization_only() {
        let legacy = concat!(
            r#"{"thinking_window_k":3,"cooldown_steps":3,"s0_s3_thresholds":"#,
            r#"{"promote_after_steps":3,"demote_at_disagreements":2},"#,
            r#""cache_policy":"Balanced","tool_loop_policy":{"Enabled":{"cooldown_steps":3}}}"#,
        );

        let config: OrthogonalConfig =
            serde_json::from_str(legacy).expect("legacy field name must decode");
        let thresholds = ProjectionThresholds {
            promote_after_steps: 3,
            demote_at_disagreements: 2,
        };

        assert_eq!(config.stage_thresholds, thresholds);

        let serialized = serde_json::to_string(&config).expect("serialization must succeed");

        assert!(serialized.contains("\"stage_thresholds\""));
        assert!(!serialized.contains("s0_s3_thresholds"));
    }
}
