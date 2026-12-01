use bmcp_server::RequestOutcome;
use serde_json::Value;

const VALID_EVIDENCE: &str = r#"{"schema_artifact_revision":"1.0.0","message_type":"APPLIED_DELIVERY_EVIDENCE_RECORDED","issuer_ref":"issuer","sender_authority_ref":"authority","sender_subject_ref":"subject","audience":"audience","message_id":"message","message_nonce":"nonce","signing_sequence_namespace_ref":"namespace","signing_record_sequence":"1","signature_profile_id":"profile","key_id_ref":"key","key_version":"1","adapter_instance_ref":"adapter-instance","runtime_session_ref":"runtime-session","delivery_id":"delivery","delivery_attempt_id":"attempt","inference_request_id":"inference","final_request_boundary_id":"boundary","adapter_capability_epoch":"1","evidence_kind":"APPLIED_CONTEXT_OBSERVED","evidence_tier":"TIER_2","adapter_ref":"adapter","runtime_instance_ref":"runtime","context_id":"context","context_version":"v1","materialized_context_version":"v1","final_request_boundary_type":"final","managed_region_id":"region","managed_region_revision":"1","managed_region_inventory_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","managed_region_coverage":"PARTIAL","managed_region_digest":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","digest_profile":"p0","evidence_issuer_ref":"evidence-issuer","evidence_schema_version":"1.0.0","submission_observed_at":"2026-01-01T12:30:45Z","correlation_ref":"correlation","causation_ref":"causation","audit_ref":"audit","c_submit_outcome_ref":"submit","c_outcome_record_ref":"record","c_outcome_record_sequence":"2","c_outcome_payload_digest":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","payload_digest":"1554fe033d057e297281fee1f748b70cd20d2e2bdee7e92d52621bfe7d79a478","signature":"signature","integrity_proof_ref":"proof"}"#;

fn responded(body: &str) -> String {
    match bmcp_server::handle_request_body(body.as_bytes()) {
        RequestOutcome::Responded { body } => body,
        other => panic!("expected Responded, got: {other:?}; request: {body}"),
    }
}

fn response_json(body: &str) -> Value {
    serde_json::from_str(body)
        .unwrap_or_else(|error| panic!("response is not valid JSON ({error}): {body}"))
}

fn tool_call(id: u64, tool: &str, evidence: &str) -> String {
    let tool_name = serde_json::to_string(tool)
        .unwrap_or_else(|error| panic!("failed to serialize tool name ({error}): {tool}"));

    format!(
        r#"{{"jsonrpc":"2.0","id":{id},"method":"tools/call","params":{{"name":{tool_name},"arguments":{{"evidence":{evidence}}}}}}}"#
    )
}

fn tool_text_json(response: &Value) -> Value {
    let text = response
        .get("result")
        .and_then(|result| result.get("content"))
        .and_then(Value::as_array)
        .and_then(|content| content.first())
        .and_then(|item| item.get("text"))
        .and_then(Value::as_str)
        .unwrap_or_else(|| panic!("response does not contain result.content[0].text: {response}"));

    serde_json::from_str(text)
        .unwrap_or_else(|error| panic!("inner tool text is not valid JSON ({error}): {text}; response: {response}"))
}

fn is_hex64(value: &str) -> bool {
    value.len() == 64
        && value
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
}

/// Verifies initialization and discovery of the delivery evidence tools.
/// Checks protocol metadata, JSON-RPC identifiers, and required input schemas.
#[test]
fn initialize_then_tools_list_exposes_the_delivery_evidence_validator() {
    let initialize_request =
        r#"{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}"#;
    let initialize_body = responded(initialize_request);
    let initialize = response_json(&initialize_body);

    assert_eq!(
        initialize.get("jsonrpc").and_then(Value::as_str),
        Some("2.0"),
        "initialize must return JSON-RPC 2.0; response: {initialize_body}"
    );
    assert_eq!(
        initialize.get("id"),
        Some(&serde_json::json!(1)),
        "initialize must echo id 1; response: {initialize_body}"
    );

    let protocol_version = initialize
        .pointer("/result/protocolVersion")
        .and_then(Value::as_str);

    assert!(
        protocol_version.is_some_and(|version| !version.is_empty()),
        "initialize must return a non-empty protocolVersion; response: {initialize_body}"
    );

    assert_eq!(
        initialize.pointer("/result/serverInfo/name").and_then(Value::as_str),
        Some("bmcp-server"),
        "initialize must identify bmcp-server; response: {initialize_body}"
    );

    assert!(
        initialize.pointer("/result/capabilities/tools").is_some(),
        "initialize must expose tools capabilities; response: {initialize_body}"
    );

    let list_request =
        r#"{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}"#;
    let list_body = responded(list_request);
    let list = response_json(&list_body);

    assert_eq!(
        list.get("jsonrpc").and_then(Value::as_str),
        Some("2.0"),
        "tools/list must return JSON-RPC 2.0; response: {list_body}"
    );
    assert_eq!(
        list.get("id"),
        Some(&serde_json::json!(2)),
        "tools/list must echo id 2; response: {list_body}"
    );

    let tools = list
        .pointer("/result/tools")
        .and_then(Value::as_array)
        .unwrap_or_else(|| panic!("tools/list result.tools must be an array; response: {list_body}"));

    assert!(
        tools.iter().all(|tool| {
            tool.get("name").and_then(Value::as_str).is_some()
                && tool.get("inputSchema").is_some_and(Value::is_object)
        }),
        "every listed tool must have a string name and object inputSchema; response: {list_body}"
    );

    let validator = tools
        .iter()
        .find(|tool| {
            tool.get("name").and_then(Value::as_str)
                == Some("validate_applied_delivery_evidence")
        })
        .unwrap_or_else(|| {
            panic!("tools/list must expose validate_applied_delivery_evidence; response: {list_body}")
        });

    assert_eq!(
        validator.pointer("/inputSchema/required"),
        Some(&serde_json::json!(["evidence"])),
        "validator must require evidence; response: {list_body}"
    );

    assert!(
        tools.iter().any(|tool| {
            tool.get("name").and_then(Value::as_str)
                == Some("digest_applied_delivery_evidence")
        }),
        "tools/list must expose digest_applied_delivery_evidence; response: {list_body}"
    );
}

/// Sends the complete valid evidence fixture through the real JSON-RPC tools/call entry.
/// Verifies the nested JSON result, successful validation, and lowercase SHA-256 digest.
#[test]
fn valid_delivery_evidence_round_trips_through_tools_call() {
    let request = tool_call(
        3,
        "validate_applied_delivery_evidence",
        VALID_EVIDENCE,
    );

    let body = responded(&request);
    let response = response_json(&body);

    assert_eq!(
        response.get("jsonrpc").and_then(Value::as_str),
        Some("2.0"),
        "tools/call must return JSON-RPC 2.0; response: {body}"
    );

    assert_eq!(
        response.get("id"),
        Some(&serde_json::json!(3)),
        "tools/call must echo id 3; response: {body}"
    );

    assert_eq!(
        response.pointer("/result/isError").and_then(Value::as_bool),
        Some(false),
        "valid evidence must not produce a tool error; response: {body}"
    );

    let inner = tool_text_json(&response);

    assert_eq!(
        inner.get("valid").and_then(Value::as_bool),
        Some(true),
        "valid evidence must return valid=true; inner result: {inner}; response: {body}"
    );

    let digest = inner
        .get("digest")
        .and_then(Value::as_str)
        .unwrap_or_else(|| panic!("valid evidence result must contain a string digest; inner result: {inner}; response: {body}"));

    assert!(
        is_hex64(digest),
        "digest must contain exactly 64 lowercase hexadecimal characters; digest: {digest}; response: {body}"
    );
}

/// Removes issuer_ref from the otherwise unchanged valid fixture.
/// Verifies validation failure is returned as tool content, not a JSON-RPC error.
#[test]
fn tampered_delivery_evidence_fails_and_names_the_missing_field() {
    let tampered_evidence = VALID_EVIDENCE.replace(r#""issuer_ref":"issuer","#, "");

    assert_ne!(
        tampered_evidence,
        VALID_EVIDENCE,
        "tampering must actually remove issuer_ref from the fixture"
    );

    let request = tool_call(
        4,
        "validate_applied_delivery_evidence",
        &tampered_evidence,
    );

    let body = responded(&request);
    let response = response_json(&body);

    assert_eq!(
        response.get("jsonrpc").and_then(Value::as_str),
        Some("2.0"),
        "validation failure must still be a JSON-RPC response; response: {body}"
    );

    assert_eq!(
        response.get("id"),
        Some(&serde_json::json!(4)),
        "validation failure must echo id 4; response: {body}"
    );

    assert!(
        response.get("error").is_none(),
        "invalid evidence must not become a JSON-RPC error; response: {body}"
    );

    assert_eq!(
        response.pointer("/result/isError").and_then(Value::as_bool),
        Some(false),
        "validate tool must report validation failures with isError=false; response: {body}"
    );

    let inner = tool_text_json(&response);

    assert_eq!(
        inner.get("valid").and_then(Value::as_bool),
        Some(false),
        "tampered evidence must return valid=false; inner result: {inner}; response: {body}"
    );

    let error = inner
        .get("error")
        .and_then(Value::as_str)
        .unwrap_or_else(|| panic!("invalid evidence result must contain a string error; inner result: {inner}; response: {body}"));

    assert!(
        error.contains("issuer_ref"),
        "validation error must identify missing issuer_ref; error: {error}; response: {body}"
    );
}

/// Runs initialize, tools/list, and a valid tools/call through the real BMCP ingress.
/// Verifies that no request panics and every response is one line of valid JSON only.
#[test]
fn full_flow_emits_json_only_and_never_panics() {
    let requests = [
        r#"{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}"#.to_owned(),
        r#"{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}"#.to_owned(),
        tool_call(
            3,
            "validate_applied_delivery_evidence",
            VALID_EVIDENCE,
        ),
    ];

    for request in &requests {
        let outcome = std::panic::catch_unwind(|| {
            bmcp_server::handle_request_body(request.as_bytes())
        });

        assert!(
            outcome.is_ok(),
            "BMCP ingress must never panic during the full flow; request: {request}"
        );

        let body = match outcome
            .unwrap_or_else(|_| panic!("BMCP ingress panicked; request: {request}"))
        {
            RequestOutcome::Responded { body } => body,
            other => {
                panic!("BMCP ingress must return Responded; got: {other:?}; request: {request}")
            }
        };

        let parsed = serde_json::from_str::<Value>(&body)
            .unwrap_or_else(|error| panic!("response must be valid JSON ({error}); request: {request}; response: {body}"));

        assert!(
            body.starts_with('{') && body.ends_with('}'),
            "response must start with '{{' and end with '}}'; request: {request}; response: {body}"
        );

        assert!(
            !body.contains('\n') && !body.contains('\r'),
            "response must not contain newline or carriage return; request: {request}; response: {body}"
        );

        assert!(
            parsed.is_object(),
            "response must be a JSON object; request: {request}; response: {body}"
        );
    }
}
