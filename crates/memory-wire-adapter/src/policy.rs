//! Cache-policy-equivalent rendering (`NT-09`).
//!
//! Policy never rewrites or reorders messages. It only decides whether the
//! structural cache breakpoint is emitted, so all three policies produce one
//! identical conversation ordering. Authorization, forget visibility, canonical
//! data and trust/taint are upstream facts this layer neither reads nor mutates,
//! so equality of the rendered messages is equality of those invariants here.

use memory_context::orthogonal::cache_policy::CachePolicy;

use crate::cache_breakpoint::CacheBreakpoint;
use crate::history::ConversationHistory;
use crate::host_state::HostStateReadBack;
use crate::wire::{render_history, ProviderMessage, WireRole};

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct RenderedConversation {
    messages: Vec<ProviderMessage>,
    host_state: Option<HostStateReadBack>,
    cache_breakpoint: Option<CacheBreakpoint>,
}

impl RenderedConversation {
    pub fn messages(&self) -> &[ProviderMessage] {
        &self.messages
    }

    /// Turn-bound host state, kept apart from `messages` on purpose.
    pub fn host_state(&self) -> Option<&HostStateReadBack> {
        self.host_state.as_ref()
    }

    pub fn cache_breakpoint(&self) -> Option<&CacheBreakpoint> {
        self.cache_breakpoint.as_ref()
    }

    /// Provider-independent conversation ordering. Two renders with the same
    /// key are semantically the same conversation.
    pub fn ordering_key(&self) -> Vec<(WireRole, String)> {
        self.messages
            .iter()
            .map(|message| (message.role(), message.content().to_owned()))
            .collect()
    }
}

/// Render one conversation under a cache policy.
///
/// `breakpoint` is the structural metadata to carry for prefix-caching
/// policies. `LowCache` requires no pinned prefix and therefore emits none.
pub fn render_conversation(
    history: &ConversationHistory,
    host_state: Option<HostStateReadBack>,
    policy: CachePolicy,
    breakpoint: Option<CacheBreakpoint>,
) -> RenderedConversation {
    let messages = render_history(history.turns());
    let cache_breakpoint = match policy {
        CachePolicy::LowCache => None,
        CachePolicy::Balanced | CachePolicy::HighCache => breakpoint,
    };
    RenderedConversation {
        messages,
        host_state,
        cache_breakpoint,
    }
}
