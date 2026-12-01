//! JSON-RPC 2.0 envelope conformance for the BMCP server.
//!
//! The server used to answer notifications (which have no `id`) and to drop
//! malformed bodies without a response. Both make a caller unable to tell a
//! protocol error from a hung server, so each rule below is pinned by a test.

use bmcp_server::{handle_request_body, RequestOutcome, RunningServer, ServerConfig};
use std::io::{Read, Write};
use std::net::TcpStream;

fn responded(body: &str) -> String {
    match handle_request_body(body.as_bytes()) {
        RequestOutcome::Responded { body } => body,
        other => panic!("expected a response for {body}, got {other:?}"),
    }
}

fn response_json(body: &str) -> serde_json::Value {
    serde_json::from_str(body).expect("server responses must be valid JSON")
}

#[test]
fn notification_is_never_answered_over_the_wire() {
    let server = RunningServer::start(ServerConfig::new("127.0.0.1:0")).expect("start server");

    let mut stream = TcpStream::connect(server.local_addr()).expect("connect");
    stream
        .write_all(b"{\"jsonrpc\":\"2.0\",\"method\":\"notifications/initialized\"}\n")
        .expect("write notification");
    stream
        .shutdown(std::net::Shutdown::Write)
        .expect("half-close");

    let mut response = String::new();
    stream
        .read_to_string(&mut response)
        .expect("read until the server closes the connection");

    assert!(
        response.is_empty(),
        "a notification must not be answered, got: {response}"
    );
}

#[test]
fn every_notification_shape_stays_silent() {
    for body in [
        r#"{"jsonrpc":"2.0","method":"notifications/initialized"}"#,
        r#"{"jsonrpc":"2.0","method":"notifications/cancelled","params":{"requestId":1}}"#,
        r#"{"jsonrpc":"2.0","method":"no/such/method"}"#,
        r#"{"jsonrpc":"2.0","method":"tools/call","params":{"name":"digest_applied_delivery_evidence","arguments":{}}}"#,
    ] {
        assert_eq!(
            handle_request_body(body.as_bytes()),
            RequestOutcome::Notification,
            "expected silence for {body}"
        );
    }
}

#[test]
fn malformed_json_is_a_parse_error_not_a_dropped_connection() {
    for body in ["{not json", "[]", "{\"jsonrpc\":\"2.0\",\"id\":1,}"] {
        let response = response_json(&responded(body));

        assert_eq!(response["jsonrpc"], "2.0");
        assert_eq!(response["error"]["code"], -32700, "body: {body}");
        assert!(
            response["id"].is_null(),
            "parse errors carry a null id: {body}"
        );
        assert!(response.get("result").is_none(), "body: {body}");
    }
}

#[test]
fn a_request_without_a_method_is_an_invalid_request() {
    let response = response_json(&responded(r#"{"jsonrpc":"2.0","id":7}"#));

    assert_eq!(response["error"]["code"], -32600);
    assert_eq!(response["id"], 7, "the id must be echoed back");
}

#[test]
fn ping_answers_with_an_empty_result() {
    for id in ["8", "\"keepalive\""] {
        let body = format!("{{\"jsonrpc\":\"2.0\",\"id\":{id},\"method\":\"ping\"}}");
        let response = response_json(&responded(&body));

        assert_eq!(response["id"].to_string(), id);
        assert_eq!(response["result"], serde_json::json!({}));
        assert!(response.get("error").is_none());
    }
}

#[test]
fn initialize_echoes_the_supported_protocol_version() {
    let response = response_json(&responded(
        r#"{"jsonrpc":"2.0","id":9,"method":"initialize","params":{"protocolVersion":"2025-06-18"}}"#,
    ));

    assert_eq!(response["result"]["protocolVersion"], "2025-06-18");
    assert_eq!(
        response["result"]["capabilities"]["tools"]["listChanged"],
        false
    );
}

#[test]
fn initialize_downgrades_an_unknown_protocol_version() {
    for params in [
        r#"{"protocolVersion":"1999-01-01"}"#,
        r#"{"protocolVersion":42}"#,
        "{}",
    ] {
        let body = format!(
            "{{\"jsonrpc\":\"2.0\",\"id\":10,\"method\":\"initialize\",\"params\":{params}}}"
        );
        let response = response_json(&responded(&body));

        assert_eq!(
            response["result"]["protocolVersion"], "2024-11-05",
            "params: {params}"
        );
    }
}
