//! Layer 2 Provider Wire Adapter (V3 `#2183` / `#2184`).
//!
//! Maps the frozen semantic Region order onto provider-facing messages while
//! preserving:
//!
//! - alternating `User`/`Assistant` roles,
//! - complete `ToolCall`/`ToolResult` pairing,
//! - turn-bound `HostStateReadBack` as a side channel, never an Assistant turn,
//! - `CacheBreakpoint` as structural metadata, never a fake chat message.
//!
//! Cache policy only moves the structural cache breakpoint; it never rewrites
//! or reorders the messages, so `HighCache`, `Balanced` and `LowCache` render
//! semantically identical conversations.
//!
//! This crate deliberately stops before transport. No provider SDK, no wire
//! serialization format, no calibrated thresholds. Provider cache thresholds
//! and window sizes stay in Adapter Capability tables and remain
//! `[待实测校准]`; none are hard-coded here.

pub mod cache_breakpoint;
pub mod history;
pub mod host_state;
pub mod policy;
pub mod region;
pub mod rotation;
pub mod wire;

pub use cache_breakpoint::{CacheBreakpoint, CacheBreakpointError, ContentDigest};
// The three turn/tool contracts are owned by `memory-domain`; the adapter only
// consumes them, so they are re-exported instead of redefined.
pub use memory_domain::conversation::{ConversationTurn, ToolCall, ToolResult};
pub use history::ConversationHistory;
pub use host_state::{HostStateError, HostStateReadBack, HostStateVisibility};
pub use policy::{render_conversation, RenderedConversation};
pub use region::{RegionPhase, RegionStage};
pub use rotation::rotate_tail;
pub use wire::{render_history, render_turn, ProviderMessage, WireRole};
