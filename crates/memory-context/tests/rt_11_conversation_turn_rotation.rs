use memory_context::orthogonal::cache_policy::{CachePolicy, ReorderAllowance};
use memory_domain::conversation::{
    AssistantMessage, AssistantSegment, ConversationTurn, ToolCall, ToolExchange, ToolResult,
    UserMessage,
};

fn turn(id: &str) -> ConversationTurn {
    let call_id = format!("call-{id}");
    let call = ToolCall::new(
        call_id.clone(),
        "lookup".to_owned(),
        serde_json::json!({"turn": id}),
    )
    .expect("valid tool call");
    let result =
        ToolResult::new(call_id, serde_json::json!({"found": id})).expect("valid tool result");
    let exchange = ToolExchange::new(call, result).expect("paired exchange");

    ConversationTurn::new(
        UserMessage::new(format!("user-{id}")),
        AssistantMessage::new(vec![
            AssistantSegment::Text(format!("assistant-{id}")),
            AssistantSegment::ToolExchange(exchange),
        ]),
    )
}

fn assert_turns_are_integral(turns: &[ConversationTurn]) {
    for turn in turns {
        let exchanges: Vec<_> = turn
            .assistant()
            .segments()
            .iter()
            .filter_map(|segment| match segment {
                AssistantSegment::ToolExchange(exchange) => Some(exchange),
                AssistantSegment::Text(_) => None,
            })
            .collect();

        assert!(!exchanges.is_empty());
        for exchange in exchanges {
            assert_eq!(exchange.call().call_id(), exchange.result().call_id());
            assert_eq!(exchange.call().tool_name(), "lookup");
        }
    }
}

#[test]
fn rt11_high_cache_layout_allows_only_tail_rotation() {
    let layout = CachePolicy::HighCache.layout();

    assert!(layout.stable_prefix_required);
    assert!(layout.tail_rotation_only);
    assert!(!layout.post_breakpoint_simplification);
    assert_eq!(layout.post_breakpoint_reordering, ReorderAllowance::None);
}

#[test]
fn rt11_tail_rotation_moves_whole_turns_and_preserves_stable_prefix() {
    let mut turns = vec![turn("0"), turn("1"), turn("2"), turn("3")];
    let stable_prefix = turns[..2].to_vec();
    let original_tail = turns[2..].to_vec();

    // Rotate only complete turns in the mutable tail.
    let mut tail = turns.split_off(2);
    tail.rotate_right(1);
    turns.extend(tail);

    assert_eq!(&turns[..2], stable_prefix.as_slice());
    assert_eq!(turns[2], original_tail[1]);
    assert_eq!(turns[3], original_tail[0]);
    assert_turns_are_integral(&turns);
}

#[test]
fn rt11_tail_eviction_drops_one_whole_turn_without_damaging_others() {
    let mut turns = vec![turn("0"), turn("1"), turn("2")];
    let stable_prefix = turns[..2].to_vec();
    let evicted = turns.pop().expect("tail turn exists");

    assert_eq!(evicted.user().content(), "user-2");
    assert_eq!(evicted.assistant().segments().len(), 2);
    assert_turns_are_integral(&turns);
    assert_eq!(turns, stable_prefix);
}
