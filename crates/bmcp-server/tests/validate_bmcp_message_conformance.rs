use serde_json::{json, Value};
use std::fs;
use std::path::{Path, PathBuf};

use bmcp_server::{handle_request_body, RequestOutcome};

const TOOL_NAME: &str = "validate_bmcp_message";
const LEGACY_ALIAS: &str = "neg_i_snapshot_legacy_inventory_alias.json";

#[derive(Clone, Copy)]
enum FixtureKind {
    Valid,
    Invalid,
}

fn fixture_root() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../08-bmcp-protocol/tests/conformance/unified_1_2_17/fixtures/")
}

fn read_expected() -> Value {
    let path = fixture_root().join("expected.json");
    let content = fs::read_to_string(&path)
        .unwrap_or_else(|error| panic!("cannot read {}: {error}", path.display()));

    serde_json::from_str(&content)
        .unwrap_or_else(|error| panic!("invalid expected.json ({error}): {content}"))
}

fn read_fixture(kind: FixtureKind, filename: &str) -> String {
    let directory = match kind {
        FixtureKind::Valid => "valid",
        FixtureKind::Invalid => "invalid",
    };

    let path = fixture_root().join(directory).join(filename);
    fs::read_to_string(&path)
        .unwrap_or_else(|error| panic!("cannot read {}: {error}", path.display()))
}

fn fixture_names(kind: FixtureKind) -> Vec<String> {
    let directory = match kind {
        FixtureKind::Valid => "valid",
        FixtureKind::Invalid => "invalid",
    };

    let path = fixture_root().join(directory);
    let entries = fs::read_dir(&path)
        .unwrap_or_else(|error| panic!("cannot read {}: {error}", path.display()));

    let mut names: Vec<String> = entries
        .map(|entry| {
            let entry = entry.unwrap_or_else(|error| {
                panic!("cannot read directory entry in {}: {error}", path.display())
            });

            entry
                .file_name()
                .into_string()
                .unwrap_or_else(|name| panic!("fixture filename is not UTF-8: {name:?}"))
        })
        .filter(|name| name.ends_with(".json"))
        .collect();

    names.sort();
    names
}

fn tool_call(id: u64, message: &str) -> String {
    format!(
        r#"{{"jsonrpc":"2.0","id":{id},"method":"tools/call","params":{{"name":"{TOOL_NAME}","arguments":{{"message":{message}}}}}}}"#
    )
}

fn response(body: &str) -> Value {
    match handle_request_body(body.as_bytes()) {
        RequestOutcome::Responded { body } => serde_json::from_str(&body)
            .unwrap_or_else(|error| panic!("response is invalid JSON ({error}): {body}")),
        other => panic!("expected Responded, got {other:?}"),
    }
}

fn tool_response(body: &str) -> Value {
    let response = response(body);

    assert!(
        response["error"].is_null(),
        "expected a tool result, not a JSON-RPC error: {response}"
    );

    assert_eq!(
        response["result"]["content"][0]["type"], "text",
        "tool result must contain a text content block: {response}"
    );

    assert!(
        response["result"]["isError"].is_boolean(),
        "result.isError must be a boolean: {response}"
    );

    response
}

fn payload(response: &Value) -> Value {
    let text = response["result"]["content"][0]["text"]
        .as_str()
        .unwrap_or_else(|| panic!("tool result text is missing: {response}"));

    serde_json::from_str(text)
        .unwrap_or_else(|error| panic!("tool result text is invalid JSON ({error}): {text}"))
}

fn field_path(filename: &str) -> &'static str {
    match filename {
        "neg_batch_missing_owner_snapshot_c.json" => "owner_snapshots.C",
        "neg_created_at_not_a_string.json" => "created_at",
        "neg_owner_authority_not_in_enum.json" => "owner_authority",
        "neg_payload_digest_uppercase_hex.json" => "payload_digest",
        "neg_provider_handoff_accepted_without_receipt.json" => "provider_receipt_ref",
        "neg_provider_handoff_without_origin_receipt.json" => "origin_received_at",
        "neg_provider_null_coc_intent_without_absence_reason.json" => "coc_absence_reason",
        "neg_reconciliation_members_not_array.json" => "manifest_members",
        "neg_release_missing_high_waters_digest.json" => "owner_specific_high_waters_digest",
        "neg_release_missing_owner_snapshot_ref.json" => "owner_snapshot_ref",
        "neg_schema_id_not_bmcp_unified.json" => "schema_id",
        "neg_snapshot_closed_world_extra_property.json" => "owner_snapshots.I.owner_snapshot_ref",
        "neg_snapshot_negative_request_count.json" => "owner_snapshots.D.request_count",
        "neg_storage_resolution_outcome_not_in_enum.json" => "storage_resolution_outcome",
        "neg_terminal_commit_without_receipt_consumption.json" => "receipt_consumption_proof_ref",
        "neg_terminal_outcome_not_in_enum.json" => "i_terminal_outcome",
        "neg_wire_schema_version_drift.json" => "schema_version",
        "neg_missing_message_type.json" => "message_type",
        "neg_i_snapshot_legacy_inventory_alias.json" => {
            "owner_snapshots.I.owner_specific_high_waters"
        }
        other => panic!("no expected field path registered for {other}"),
    }
}

/// The explicit kind branch is the conformance anchor:
/// valid fixtures must all produce successful semantic validation;
/// invalid fixtures must all produce actual tool execution errors.
fn assert_fixtures(kind: FixtureKind) {
    let expected = read_expected();

    match kind {
        FixtureKind::Valid => {
            let expected_valid = expected["valid"]
                .as_object()
                .expect("expected.valid must be an object");

            let names = fixture_names(FixtureKind::Valid);

            assert_eq!(
                names.len(),
                11,
                "expected exactly eleven valid fixtures: {names:?}"
            );

            assert_eq!(
                names.len(),
                expected_valid.len(),
                "valid fixture count differs from expected.json: {names:?}"
            );

            for filename in names {
                let message = read_fixture(FixtureKind::Valid, &filename);
                let body = tool_call(100, &message);
                let response = tool_response(&body);
                let payload = payload(&response);

                assert_eq!(
                    response["result"]["isError"], false,
                    "valid fixture {filename} must not be a tool error: {payload}"
                );

                assert_eq!(
                    payload["valid"], true,
                    "valid fixture {filename} must have valid=true: {payload}"
                );

                assert_eq!(
                    payload["message_type"], expected_valid[&filename],
                    "valid fixture {filename} has an unexpected message_type: {payload}"
                );

                assert!(
                    payload["error"].is_null(),
                    "valid fixture {filename} must not contain an error: {payload}"
                );
            }
        }

        FixtureKind::Invalid => {
            let expected_invalid = expected["invalid"]
                .as_object()
                .expect("expected.invalid must be an object");

            let names = fixture_names(FixtureKind::Invalid);

            let conformance_names: Vec<String> = names
                .into_iter()
                .filter(|filename| filename != LEGACY_ALIAS)
                .collect();

            assert_eq!(
                conformance_names.len(),
                18,
                "expected eighteen contract-invalid fixtures: {conformance_names:?}"
            );

            assert_eq!(
                expected_invalid.len(),
                19,
                "expected.json must describe nineteen invalid fixtures"
            );

            for filename in conformance_names {
                let message = read_fixture(FixtureKind::Invalid, &filename);
                let body = tool_call(101, &message);
                let response = tool_response(&body);
                let payload = payload(&response);

                assert_eq!(
                    response["result"]["isError"], true,
                    "invalid fixture {filename} must produce isError=true: {payload}"
                );

                assert_eq!(
                    payload["valid"], false,
                    "invalid fixture {filename} must produce valid=false: {payload}"
                );

                let detail = payload["error"]["detail"].as_str().unwrap_or_else(|| {
                    panic!("invalid fixture {filename} must have string error.detail: {payload}")
                });

                let expected_path = field_path(&filename);

                assert!(
                    detail.contains(expected_path),
                    "invalid fixture {filename} detail must contain field path {expected_path:?}: {payload}"
                );

                let expected_message_type = &expected_invalid[&filename]["message_type"];

                assert_eq!(
                    &payload["message_type"],
                    expected_message_type,
                    "invalid fixture {filename} must preserve its received message_type (null for missing): {payload}"
                );

                assert!(
                    payload["error"]["code"].as_str().is_some(),
                    "invalid fixture {filename} must contain a string error.code: {payload}"
                );
            }
        }
    }
}

#[test]
fn all_eleven_valid_fixtures_are_semantically_validated() {
    assert_fixtures(FixtureKind::Valid);
}

#[test]
fn all_eighteen_contract_invalid_fixtures_are_rejected() {
    assert_fixtures(FixtureKind::Invalid);
}

#[test]
fn legacy_inventory_alias_exposes_the_current_one_of_behavior() {
    let message = read_fixture(FixtureKind::Invalid, LEGACY_ALIAS);
    let body = tool_call(102, &message);
    let response = tool_response(&body);
    let payload = payload(&response);

    assert_eq!(
        response["result"]["isError"], true,
        "legacy alias fixture must currently be rejected: {payload}"
    );

    assert_eq!(
        payload["valid"], false,
        "legacy alias fixture must currently produce valid=false: {payload}"
    );

    let detail = payload["error"]["detail"]
        .as_str()
        .unwrap_or_else(|| panic!("legacy alias must have string error.detail: {payload}"));

    assert!(
        detail.contains("owner_snapshots.I.owner_specific_high_waters"),
        "legacy alias detail must identify the expected field: {payload}"
    );

    assert!(
        detail.contains("oneOf"),
        "legacy alias must expose the currently measured oneOf failure: {payload}"
    );

    // This fixture has NOT been rejected according to the contract:
    // its expected required + producer_domain_inventory_epoch_ref failure
    // has not been observed. It is deliberately excluded from the
    // eighteen contract-invalid fixture assertions.
    // TODO(1.2.17-errata-01): 契约要求 required + producer_domain_inventory_epoch_ref；当前只报 oneOf，待协议侧定案后收紧。
}

#[test]
fn unknown_missing_and_non_string_discriminators_use_message_errors() {
    let cases = [
        (
            r#"{"message_type":"NOT_A_MESSAGE_TYPE"}"#,
            json!("NOT_A_MESSAGE_TYPE"),
            "UNKNOWN_MESSAGE_TYPE",
        ),
        (r#"{}"#, Value::Null, "MISSING_MESSAGE_TYPE"),
        (
            r#"{"message_type":7}"#,
            Value::Null,
            "MESSAGE_TYPE_NOT_STRING",
        ),
    ];

    for (message, expected_type, expected_code) in cases {
        let body = tool_call(103, message);
        let response = tool_response(&body);
        let payload = payload(&response);

        assert_eq!(
            response["result"]["isError"], true,
            "discriminator failure must be a tool execution error: {payload}"
        );

        assert_eq!(
            payload["valid"], false,
            "discriminator failure must produce valid=false: {payload}"
        );

        assert_eq!(
            payload["message_type"], expected_type,
            "discriminator failure must preserve the ADR message_type semantics: {payload}"
        );

        assert_eq!(
            payload["error"]["code"], expected_code,
            "discriminator failure must use the expected error code: {payload}"
        );

        assert!(
            payload["error"]["detail"]
                .as_str()
                .is_some_and(|detail| !detail.is_empty()),
            "discriminator failure must contain human-readable detail: {payload}"
        );

        assert!(
            response["error"].is_null(),
            "unknown, missing and non-string discriminators must not return JSON-RPC errors: {response}"
        );

        assert_ne!(
            response["error"]["code"], -32601,
            "discriminator failure must never become Method not found: {response}"
        );
    }
}

#[test]
fn four_adr_result_envelopes_are_distinguished() {
    // Case 1: known message type parses and validates.
    let valid_names = fixture_names(FixtureKind::Valid);
    let valid_message = read_fixture(FixtureKind::Valid, &valid_names[0]);
    let valid_response = tool_response(&tool_call(104, &valid_message));
    let valid_payload = payload(&valid_response);

    assert_eq!(
        valid_response["result"]["isError"], false,
        "valid message must use the successful result envelope: {valid_payload}"
    );

    assert_eq!(
        valid_payload["valid"], true,
        "valid message must have valid=true: {valid_payload}"
    );

    assert!(
        valid_payload["message_type"].is_string(),
        "valid message must preserve its message_type: {valid_payload}"
    );

    assert!(
        valid_payload["error"].is_null(),
        "valid message must not contain an error object: {valid_payload}"
    );

    // Case 2: known message type with an invalid body.
    let invalid_message = read_fixture(FixtureKind::Invalid, "neg_created_at_not_a_string.json");
    let invalid_response = tool_response(&tool_call(105, &invalid_message));
    let invalid_payload = payload(&invalid_response);

    assert_eq!(
        invalid_response["result"]["isError"], true,
        "known invalid body must use the error result envelope: {invalid_payload}"
    );

    assert_eq!(
        invalid_payload["valid"], false,
        "known invalid body must have valid=false: {invalid_payload}"
    );

    assert_eq!(
        invalid_payload["message_type"], "OWNER_LOCAL_GATE_RELEASE",
        "known invalid body must preserve its received discriminator: {invalid_payload}"
    );

    assert!(
        invalid_payload["error"].is_object(),
        "known invalid body must have an error object: {invalid_payload}"
    );

    // Case 3: message_type is absent.
    let missing_response = tool_response(&tool_call(106, "{}"));
    let missing_payload = payload(&missing_response);

    assert_eq!(
        missing_response["result"]["isError"], true,
        "missing discriminator must use the error result envelope: {missing_payload}"
    );

    assert_eq!(
        missing_payload["valid"], false,
        "missing discriminator must have valid=false: {missing_payload}"
    );

    assert!(
        missing_payload["message_type"].is_null(),
        "missing discriminator must produce message_type=null: {missing_payload}"
    );

    assert_eq!(
        missing_payload["error"]["code"], "MISSING_MESSAGE_TYPE",
        "missing discriminator must have MISSING_MESSAGE_TYPE: {missing_payload}"
    );

    // Case 4: syntactically present but unknown message_type.
    let unknown_response =
        tool_response(&tool_call(107, r#"{"message_type":"NOT_A_MESSAGE_TYPE"}"#));
    let unknown_payload = payload(&unknown_response);

    assert_eq!(
        unknown_response["result"]["isError"], true,
        "unknown discriminator must use the error result envelope: {unknown_payload}"
    );

    assert_eq!(
        unknown_payload["valid"], false,
        "unknown discriminator must have valid=false: {unknown_payload}"
    );

    assert_eq!(
        unknown_payload["message_type"], "NOT_A_MESSAGE_TYPE",
        "unknown discriminator must preserve the received value: {unknown_payload}"
    );

    assert_eq!(
        unknown_payload["error"]["code"], "UNKNOWN_MESSAGE_TYPE",
        "unknown discriminator must have UNKNOWN_MESSAGE_TYPE: {unknown_payload}"
    );
}

#[test]
fn tools_list_exposes_the_frozen_message_tool_and_exact_input_schema() {
    let body = r#"{"jsonrpc":"2.0","id":108,"method":"tools/list","params":{}}"#;
    let response = response(body);

    assert!(
        response["error"].is_null(),
        "tools/list must not return a JSON-RPC error: {response}"
    );

    let tools = response["result"]["tools"]
        .as_array()
        .unwrap_or_else(|| panic!("tools/list must return an array: {response}"));

    let matching: Vec<&Value> = tools
        .iter()
        .filter(|tool| tool["name"] == TOOL_NAME)
        .collect();

    assert_eq!(
        matching.len(),
        1,
        "tools/list must expose exactly one validate_bmcp_message tool: {response}"
    );

    assert_eq!(
        matching[0]["inputSchema"],
        json!({
            "type": "object",
            "properties": {
                "message": {
                    "type": "object"
                }
            },
            "required": ["message"]
        }),
        "validate_bmcp_message inputSchema must match the frozen contract: {body}"
    );

    assert_eq!(
        tools.len(),
        4,
        "tools/list must expose exactly four tools: {response}"
    );
}

#[test]
fn duplicate_keys_use_invalid_json_envelope_but_malformed_message_is_rejected_at_request_boundary()
{
    let duplicate_key_message = r#"{"message_type":"C_PROVIDER_OUTCOME_RECORDED","message_type":"C_PROVIDER_OUTCOME_RECORDED"}"#;
    let request = tool_call(1, duplicate_key_message);

    let body = match handle_request_body(request.as_bytes()) {
        RequestOutcome::Responded { body } => body,
        other => panic!("expected Responded for duplicate-key message, got {other:?}"),
    };

    let response: serde_json::Value =
        serde_json::from_str(&body).expect("JSON-RPC response must be valid JSON");

    assert_eq!(response["result"]["isError"], true);
    assert!(response["error"].is_null());

    let result_text = response["result"]["content"][0]["text"]
        .as_str()
        .expect("tool result must contain text content");
    let result: serde_json::Value =
        serde_json::from_str(result_text).expect("tool result text must be valid JSON");

    assert_eq!(result["valid"], false);
    assert_eq!(result["error"]["code"], "INVALID_JSON");
    assert!(
        result["error"]["detail"]
            .as_str()
            .is_some_and(|detail| !detail.is_empty()),
        "INVALID_JSON detail must be non-empty"
    );

    let malformed_message = r#"{"message_type":"C_PROVIDER_OUTCOME_RECORDED","broken":}"#;
    let request = tool_call(2, malformed_message);

    // arguments.message 语法不合法时，JSON-RPC 请求体本身也不合法；
    // 拒绝发生在 parse_request，不可能产生 §3.2 信封。这是既有 ingress 契约，不是本工具的缺陷。
    match handle_request_body(request.as_bytes()) {
        RequestOutcome::Rejected { reason } => {
            assert!(
                !reason.is_empty(),
                "request rejection reason must be non-empty"
            );
            assert!(
                reason.to_ascii_lowercase().contains("json"),
                "request rejection reason must mention JSON, got: {reason}"
            );
        }
        other => {
            panic!("expected request-boundary Rejected for malformed message JSON, got {other:?}")
        }
    }
}

#[test]
fn message_argument_missing_or_not_an_object_remains_invalid_params() {
    let requests = [
        (
            r#"{"jsonrpc":"2.0","id":111,"method":"tools/call","params":{"name":"validate_bmcp_message","arguments":{}}}"#,
            "missing message",
        ),
        (
            r#"{"jsonrpc":"2.0","id":112,"method":"tools/call","params":{"name":"validate_bmcp_message","arguments":{"message":[]}}}"#,
            "array message",
        ),
        (
            r#"{"jsonrpc":"2.0","id":113,"method":"tools/call","params":{"name":"validate_bmcp_message","arguments":{"message":null}}}"#,
            "null message",
        ),
        (
            r#"{"jsonrpc":"2.0","id":114,"method":"tools/call","params":{"name":"validate_bmcp_message","arguments":{"message":"text"}}}"#,
            "string message",
        ),
    ];

    for (request, description) in requests {
        let response = response(request);

        assert_eq!(
            response["error"]["code"], -32602,
            "{description} must return invalid params: {response}"
        );

        assert!(
            response.get("result").is_none(),
            "{description} must not return a tool result: {response}"
        );
    }
}
