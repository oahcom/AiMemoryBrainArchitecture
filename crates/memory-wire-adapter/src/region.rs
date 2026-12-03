//! The ten frozen Brain semantic regions, in fixed order (`#2183`).

use serde::{Deserialize, Serialize};

/// Region stage order is a frozen contract: never reorder, merge, or drop.
#[derive(Serialize, Deserialize, Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub enum RegionStage {
    SystemDeveloper,
    StableMemoryAnchors,
    CacheBreakpoint,
    MemoryProjection,
    ZoneBRecall,
    ThinkingWindow,
    HostStateReadBack,
    ConversationHistory,
    CurrentUserRequest,
    FinalResponseConstraints,
}

/// Where a region sits relative to the cache breakpoint.
#[derive(Serialize, Deserialize, Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub enum RegionPhase {
    /// Stable prefix before the provider cache breakpoint.
    StablePrefix,
    /// Structural metadata, not a message.
    Structural,
    /// Post-breakpoint, may move between turns.
    PostBreakpoint,
    /// Turn-bound host state; never historical Assistant output.
    TurnBound,
}

impl RegionStage {
    /// The frozen order. A stage change must not permute this array.
    pub const ALL: [RegionStage; 10] = [
        RegionStage::SystemDeveloper,
        RegionStage::StableMemoryAnchors,
        RegionStage::CacheBreakpoint,
        RegionStage::MemoryProjection,
        RegionStage::ZoneBRecall,
        RegionStage::ThinkingWindow,
        RegionStage::HostStateReadBack,
        RegionStage::ConversationHistory,
        RegionStage::CurrentUserRequest,
        RegionStage::FinalResponseConstraints,
    ];

    pub const fn index(self) -> usize {
        match self {
            RegionStage::SystemDeveloper => 0,
            RegionStage::StableMemoryAnchors => 1,
            RegionStage::CacheBreakpoint => 2,
            RegionStage::MemoryProjection => 3,
            RegionStage::ZoneBRecall => 4,
            RegionStage::ThinkingWindow => 5,
            RegionStage::HostStateReadBack => 6,
            RegionStage::ConversationHistory => 7,
            RegionStage::CurrentUserRequest => 8,
            RegionStage::FinalResponseConstraints => 9,
        }
    }

    pub const fn phase(self) -> RegionPhase {
        match self {
            RegionStage::SystemDeveloper
            | RegionStage::StableMemoryAnchors
            | RegionStage::MemoryProjection => RegionPhase::StablePrefix,
            RegionStage::CacheBreakpoint => RegionPhase::Structural,
            RegionStage::ZoneBRecall
            | RegionStage::ThinkingWindow
            | RegionStage::ConversationHistory
            | RegionStage::CurrentUserRequest
            | RegionStage::FinalResponseConstraints => RegionPhase::PostBreakpoint,
            RegionStage::HostStateReadBack => RegionPhase::TurnBound,
        }
    }

    /// Structural stages never become chat messages.
    pub const fn is_structural(self) -> bool {
        matches!(
            self,
            RegionStage::CacheBreakpoint | RegionStage::HostStateReadBack
        )
    }
}
