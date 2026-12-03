use memory_context::orthogonal::cache_policy::CachePolicy;
use memory_domain::conversation::{
    AssistantMessage, AssistantSegment, ConversationTurn, ToolCall, ToolExchange, ToolResult,
    UserMessage,
};
use memory_wire_adapter::{
    render_conversation, render_turn, rotate_tail, CacheBreakpoint, ContentDigest,
    ConversationHistory, HostStateReadBack, HostStateVisibility, RegionPhase, RegionStage,
    WireRole,
};
use serde_json::json;

fn text_turn(user: &str, assistant: &str) -> ConversationTurn {
    ConversationTurn::new(
        UserMessage::new(user.to_owned()),
        AssistantMessage::new(vec![AssistantSegment::Text(assistant.to_owned())]),
    )
}

fn tool_turn() -> ConversationTurn {
    let call = ToolCall::new("c1".to_owned(), "echo".to_owned(), json!({"x": 1})).unwrap();
    let result = ToolResult::new("c1".to_owned(), json!("ok")).unwrap();
    let exchange = ToolExchange::new(call, result).unwrap();
    ConversationTurn::new(
        UserMessage::new("run echo".to_owned()),
        AssistantMessage::new(vec![AssistantSegment::ToolExchange(exchange)]),
    )
}

fn digest() -> ContentDigest {
    ContentDigest::new(format!("sha256:{}", "a".repeat(64))).unwrap()
}

fn breakpoint(policy: CachePolicy) -> CacheBreakpoint {
    CacheBreakpoint::new("provider", "model", digest(), digest(), policy).unwrap()
}

#[test]
fn tool_exchange_renders_as_adjacent_assistant_then_tool() {
    let messages = render_turn(&tool_turn());
    assert_eq!(messages.len(), 3, "user + tool call + tool result");
    assert_eq!(messages[0].role(), WireRole::User);
    assert_eq!(messages[1].role(), WireRole::Assistant);
    assert_eq!(messages[1].tool_call_id(), Some("c1"));
    assert_eq!(messages[2].role(), WireRole::Tool);
    assert_eq!(messages[2].tool_call_id(), Some("c1"));
}

#[test]
fn host_state_is_a_side_channel_not_a_message() {
    let host = HostStateReadBack::new(
        "turn-1",
        HostStateVisibility::Visible,
        Some("cursor at 42".to_owned()),
    )
    .unwrap();
    let history = ConversationHistory::new(vec![text_turn("hi", "hello")]);
    let rendered = render_conversation(
        &history,
        Some(host),
        CachePolicy::Balanced,
        Some(breakpoint(CachePolicy::Balanced)),
    );
    assert_eq!(rendered.host_state().unwrap().turn_id(), "turn-1");
    assert!(rendered.messages().iter().all(|message| {
        message.role() != WireRole::Assistant || message.content() != "cursor at 42"
    }));
}

#[test]
fn cache_policies_render_identical_message_ordering() {
    let history = ConversationHistory::new(vec![text_turn("a", "1"), tool_turn()]);

    let high = render_conversation(
        &history,
        None,
        CachePolicy::HighCache,
        Some(breakpoint(CachePolicy::HighCache)),
    );
    let balanced = render_conversation(
        &history,
        None,
        CachePolicy::Balanced,
        Some(breakpoint(CachePolicy::Balanced)),
    );
    let low = render_conversation(
        &history,
        None,
        CachePolicy::LowCache,
        Some(breakpoint(CachePolicy::LowCache)),
    );

    assert_eq!(high.ordering_key(), balanced.ordering_key());
    assert_eq!(balanced.ordering_key(), low.ordering_key());
    assert!(high.cache_breakpoint().is_some());
    assert!(balanced.cache_breakpoint().is_some());
    assert!(low.cache_breakpoint().is_none());
}

#[test]
fn rotation_keeps_whole_turns_and_tool_pairing() {
    let history = ConversationHistory::new(vec![
        text_turn("u1", "a1"),
        tool_turn(),
        text_turn("u3", "a3"),
    ]);
    let rotated = rotate_tail(&history, 2);
    assert_eq!(rotated.len(), 2);
    assert_eq!(rotated.turns()[0], history.turns()[1]);

    let rendered = render_turn(&rotated.turns()[0]);
    let call = rendered
        .iter()
        .position(|message| message.role() == WireRole::Assistant);
    let result = rendered
        .iter()
        .position(|message| message.role() == WireRole::Tool);
    assert_eq!(result, call.map(|index| index + 1));
}

#[test]
fn region_order_is_frozen_and_structural_stages_are_not_messages() {
    assert_eq!(RegionStage::ALL.len(), 10);
    for (index, stage) in RegionStage::ALL.iter().enumerate() {
        assert_eq!(stage.index(), index);
    }
    assert_eq!(
        RegionStage::CacheBreakpoint.phase(),
        RegionPhase::Structural
    );
    assert!(RegionStage::CacheBreakpoint.is_structural());
    assert!(RegionStage::HostStateReadBack.is_structural());
    assert!(!RegionStage::ConversationHistory.is_structural());
}

#[test]
fn digests_and_breakpoints_reject_forged_payloads() {
    assert!(ContentDigest::new("sha256:zz").is_err());
    assert!(ContentDigest::new("md5:00").is_err());
    assert!(CacheBreakpoint::new("", "model", digest(), digest(), CachePolicy::Balanced).is_err());
    assert!(
        HostStateReadBack::new("t", HostStateVisibility::Hidden, Some("leak".to_owned())).is_err()
    );
}
