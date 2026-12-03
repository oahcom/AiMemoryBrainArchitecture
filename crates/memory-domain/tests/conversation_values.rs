//! Slice 1 acceptance: conversation primitives and enforced tool pairing.

use memory_domain::conversation::{
    AssistantMessage, AssistantSegment, ConversationRole, ConversationTurn, ToolCall, ToolExchange,
    ToolExchangeError, ToolResult, UserMessage,
};
use serde_json::json;

fn call(call_id: &str) -> ToolCall {
    ToolCall::new(call_id.to_owned(), "search".to_owned(), json!({"q": "x"})).expect("valid call")
}

fn result(call_id: &str) -> ToolResult {
    ToolResult::new(call_id.to_owned(), json!({"hits": 1})).expect("valid result")
}

#[test]
fn turn_is_structured_as_user_then_assistant() {
    assert_ne!(ConversationRole::User, ConversationRole::Assistant);

    let turn = ConversationTurn::new(
        UserMessage::new("ask".to_owned()),
        AssistantMessage::new(vec![AssistantSegment::Text("answer".to_owned())]),
    );

    assert_eq!(turn.user().content(), "ask");
    assert_eq!(
        turn.assistant().segments(),
        [AssistantSegment::Text("answer".to_owned())]
    );
}

#[test]
fn matching_call_ids_pair() {
    let exchange = ToolExchange::new(call("call-a"), result("call-a")).expect("paired");

    assert_eq!(
        (exchange.call().call_id(), exchange.result().call_id()),
        ("call-a", "call-a")
    );
}

#[test]
fn mismatched_call_ids_are_rejected() {
    let error = ToolExchange::new(call("call-a"), result("call-b")).expect_err("must reject");

    assert_eq!(
        error,
        ToolExchangeError::CallIdMismatch {
            expected: "call-a".to_owned(),
            actual: "call-b".to_owned(),
        }
    );
}

#[test]
fn empty_identifiers_and_tool_names_are_rejected() {
    let empty_id = String::new();
    assert_eq!(
        ToolCall::new(empty_id.clone(), "search".to_owned(), json!({})),
        Err(ToolExchangeError::EmptyCallId)
    );
    assert_eq!(
        ToolResult::new(empty_id, json!({})),
        Err(ToolExchangeError::EmptyCallId)
    );
    assert_eq!(
        ToolCall::new("call-a".to_owned(), String::new(), json!({})),
        Err(ToolExchangeError::EmptyToolName)
    );
}

#[test]
fn deserialization_cannot_bypass_pairing() {
    let mismatched = r#"{
        "call": {"call_id": "call-a", "tool_name": "search", "arguments": {}},
        "result": {"call_id": "call-b", "output": {}}
    }"#;

    let parsed: Result<ToolExchange, _> = serde_json::from_str(mismatched);

    assert!(parsed.is_err());
}

#[test]
fn paired_exchange_round_trips() {
    let exchange = ToolExchange::new(call("call-a"), result("call-a")).expect("paired");

    let serialized = serde_json::to_string(&exchange).expect("serialization must succeed");
    let restored: ToolExchange =
        serde_json::from_str(&serialized).expect("deserialization must succeed");

    assert_eq!(restored, exchange);
}

#[test]
fn turn_round_trips_with_tool_exchange() {
    let exchange = ToolExchange::new(call("call-a"), result("call-a")).expect("paired");
    let segments = vec![
        AssistantSegment::Text("thinking".to_owned()),
        AssistantSegment::ToolExchange(exchange),
    ];
    let turn = ConversationTurn::new(
        UserMessage::new("ask".to_owned()),
        AssistantMessage::new(segments),
    );

    let serialized = serde_json::to_string(&turn).expect("serialization must succeed");
    let restored: ConversationTurn =
        serde_json::from_str(&serialized).expect("deserialization must succeed");

    assert_eq!(restored, turn);
}

#[test]
fn turn_deserialization_rejects_mismatched_tool_exchange() {
    let broken = r#"{
        "user": {"content": "ask"},
        "assistant": {"segments": [{"ToolExchange": {
            "call": {"call_id": "call-a", "tool_name": "search", "arguments": {}},
            "result": {"call_id": "call-b", "output": {}}
        }}]}
    }"#;

    let parsed: Result<ConversationTurn, _> = serde_json::from_str(broken);

    assert!(parsed.is_err());
}
