//! Semantic region -> provider message rendering.
//!
//! A `ToolExchange` always expands into exactly two adjacent messages (the
//! assistant call, then the tool result), so a rotation or slice that works on
//! whole messages can never separate the pair.

use memory_domain::conversation::{AssistantSegment, ConversationTurn, ToolCall, ToolResult};

use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize, Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub enum WireRole {
    System,
    User,
    Assistant,
    Tool,
}

#[derive(Serialize, Deserialize, Clone, Debug, Eq, PartialEq)]
pub struct ProviderMessage {
    role: WireRole,
    content: String,
    tool_call_id: Option<String>,
    tool_name: Option<String>,
}

impl ProviderMessage {
    pub fn system(content: impl Into<String>) -> Self {
        Self::plain(WireRole::System, content)
    }

    pub fn user(content: impl Into<String>) -> Self {
        Self::plain(WireRole::User, content)
    }

    pub fn assistant_text(content: impl Into<String>) -> Self {
        Self::plain(WireRole::Assistant, content)
    }

    fn plain(role: WireRole, content: impl Into<String>) -> Self {
        Self {
            role,
            content: content.into(),
            tool_call_id: None,
            tool_name: None,
        }
    }

    fn tool_call(call: &ToolCall) -> Self {
        Self {
            role: WireRole::Assistant,
            content: call.arguments().to_string(),
            tool_call_id: Some(call.call_id().to_owned()),
            tool_name: Some(call.tool_name().to_owned()),
        }
    }

    fn tool_result(result: &ToolResult) -> Self {
        Self {
            role: WireRole::Tool,
            content: result.output().to_string(),
            tool_call_id: Some(result.call_id().to_owned()),
            tool_name: None,
        }
    }

    pub fn role(&self) -> WireRole {
        self.role
    }

    pub fn content(&self) -> &str {
        &self.content
    }

    pub fn tool_call_id(&self) -> Option<&str> {
        self.tool_call_id.as_deref()
    }

    pub fn tool_name(&self) -> Option<&str> {
        self.tool_name.as_deref()
    }
}

/// Expand one whole turn. User always precedes Assistant; a tool exchange is
/// always emitted as call-then-result.
pub fn render_turn(turn: &ConversationTurn) -> Vec<ProviderMessage> {
    let mut messages = vec![ProviderMessage::user(turn.user().content())];
    for segment in turn.assistant().segments() {
        match segment {
            AssistantSegment::Text(text) => {
                messages.push(ProviderMessage::assistant_text(text.clone()));
            }
            AssistantSegment::ToolExchange(exchange) => {
                messages.push(ProviderMessage::tool_call(exchange.call()));
                messages.push(ProviderMessage::tool_result(exchange.result()));
            }
        }
    }
    messages
}

/// Render history in input order. No sorting, dedup, or stage-dependent rebuild.
pub fn render_history(turns: &[ConversationTurn]) -> Vec<ProviderMessage> {
    turns.iter().flat_map(render_turn).collect()
}
