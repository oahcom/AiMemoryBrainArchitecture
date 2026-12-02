use bmcp_protocol::unified_1_2_17::specs::{BranchSpec, Trigger, BRANCHES};
use bmcp_server::{handle_request_body, RequestOutcome};
use serde_json::{json, Map, Value};

fn set_string(object: &mut Map<String, Value>, field: &str, value: &str) {
    object.insert(field.to_owned(), Value::String(value.to_owned()));
}

fn trigger_matches(trigger: &Trigger, value: &Value) -> bool {
    match trigger {
        Trigger::Const(expected) => value.as_str() == Some(expected),
        Trigger::Enum(allowed) => value
            .as_str()
            .is_some_and(|actual| allowed.contains(&actual)),
        Trigger::IsNull => value.is_null(),
        Trigger::IsString => value.is_string(),
    }
}

fn minimal_valid_message(spec: &BranchSpec) -> Value {
    let mut object = Map::new();

    for field in spec
        .envelope_required
        .iter()
        .chain(spec.branch_required.iter())
    {
        set_string(&mut object, field, "fixture");
    }

    set_string(&mut object, "message_type", spec.message_type);

    for (field, expected) in spec.envelope_consts {
        set_string(&mut object, field, expected);
    }

    for (field, allowed) in spec.enums {
        set_string(&mut object, field, allowed[0]);
    }

    loop {
        let mut changed = false;

        for condition in spec.conditions {
            let trigger_value = object.get(condition.field).cloned().unwrap_or(Value::Null);

            if !trigger_matches(&condition.trigger, &trigger_value) {
                continue;
            }

            for field in condition.then_required {
                if !object.contains_key(*field) {
                    set_string(&mut object, field, "fixture");
                    changed = true;
                }
            }

            for field in condition.then_forbidden {
                if object.remove(*field).is_some() {
                    changed = true;
                }
            }

            for (field, expected) in condition.then_consts {
                let expected_value = Value::String((*expected).to_owned());
                if object.get(*field) != Some(&expected_value) {
                    object.insert((*field).to_owned(), expected_value);
                    changed = true;
                }
            }
        }

        if !changed {
            break;
        }
    }

    Value::Object(object)
}

fn responded(body: &str) -> String {
    match handle_request_body(body.as_bytes()) {
        RequestOutcome::Responded { body } => body,
        other => panic!("expected Responded, got: {other:?}"),
    }
}

fn response_json(body: &str) -> Value {
    serde_json::from_str(body)
        .unwrap_or_else(|error| panic!("response is not valid JSON ({error}): {body}"))
}

fn tool_result_json(body: &str) -> Value {
    let response = response_json(body);

    assert!(
        response.get("error").is_none(),
        "expected a tool result, got a JSON-RPC error: {response}"
    );

    assert_eq!(
        response["result"]["content"][0]["type"], "text",
        "tool result must contain a text content block: {response}"
    );

    assert!(
        response["result"]["isError"].is_boolean(),
        "result.isError must be a JSON boolean: {response}"
    );

    response
}

fn tool_payload(response: &Value) -> Value {
    let text = response["result"]["content"][0]["text"]
        .as_str()
        .expect("content[0].text must be a string");

    serde_json::from_str(text)
        .unwrap_or_else(|error| panic!("tool text is not valid inner JSON ({error}): {text:?}"))
}

fn envelope_tool_call(id: u64, envelope: &Value) -> String {
    serde_json::to_string(&json!({
        "jsonrpc": "2.0",
        "id": id,
        "method": "tools/call",
        "params": {
            "name": "validate_unified_1_2_17_envelope",
            "arguments": {
                "envelope": envelope
            }
        }
    }))
    .expect("tool request must serialize")
}

#[test]
fn tools_list_exposes_unified_envelope_validator() {
    let body = responded(r#"{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}"#);
    let response = response_json(&body);
    let tools = response["result"]["tools"]
        .as_array()
        .expect("tools must be an array");

    let tool = tools
        .iter()
        .find(|tool| tool["name"] == "validate_unified_1_2_17_envelope")
        .expect("unified envelope validator must be listed");

    assert_eq!(
        tool["inputSchema"],
        json!({
            "type": "object",
            "properties": {
                "envelope": {
                    "type": "object"
                }
            },
            "required": ["envelope"]
        })
    );
}

#[test]
fn unified_envelope_tool_accepts_valid_message() {
    let spec = BRANCHES
        .iter()
        .find(|spec| spec.message_type == "COC_RECOVERY_CUTOFF_BATCH")
        .expect("COC_RECOVERY_CUTOFF_BATCH branch must exist");

    // The canonical valid COC_RECOVERY_CUTOFF_BATCH envelope lives in the
    // conformance fixtures and is the one the schema suite already accepts.
    // A synthesized field-by-field copy cannot stay format-valid as the
    // schema tightens, and this test is about ingress, not about synthesis.
    let envelope: Value = serde_json::from_str(include_str!(
        "../../../08-bmcp-protocol/tests/conformance/unified_1_2_17/fixtures/valid/coc_recovery_cutoff_batch.json"
    ))
    .expect("canonical valid fixture must parse");
    assert_eq!(envelope["message_type"], spec.message_type);
    let body = responded(&envelope_tool_call(2, &envelope));
    let response = tool_result_json(&body);
    let payload = tool_payload(&response);

    assert_eq!(response["result"]["isError"], false);
    assert_eq!(payload["valid"], true);
    assert_eq!(payload["message_type"], spec.message_type);

    let total = payload["conditionals_total"]
        .as_u64()
        .expect("conditionals_total must be an unsigned integer");

    let evaluated = payload["conditionals_evaluated"]
        .as_u64()
        .expect("conditionals_evaluated must be an unsigned integer");

    assert_eq!(total, evaluated);
}

#[test]
fn unified_envelope_tool_rejects_unknown_message_type() {
    let envelope = json!({
        "message_type": "NOT_A_MESSAGE_TYPE"
    });

    let body = responded(&envelope_tool_call(3, &envelope));
    let response = tool_result_json(&body);
    let payload = tool_payload(&response);

    assert_eq!(response["result"]["isError"], true);
    assert_eq!(payload["valid"], false);

    assert!(
        payload["error"]
            .as_str()
            .is_some_and(|error| error.contains("unknown message_type")),
        "expected unknown message_type error: {payload}"
    );
}

#[test]
fn unified_envelope_tool_rejects_missing_branch_required_field() {
    let spec = BRANCHES
        .iter()
        .find(|spec| spec.message_type == "COC_RECOVERY_CUTOFF_BATCH")
        .expect("COC_RECOVERY_CUTOFF_BATCH branch must exist");

    let missing_field = spec
        .branch_required
        .first()
        .expect("branch must have a required field");

    let mut envelope = minimal_valid_message(spec);

    envelope
        .as_object_mut()
        .expect("minimal message must be an object")
        .remove(*missing_field);

    let body = responded(&envelope_tool_call(4, &envelope));
    let response = tool_result_json(&body);
    let payload = tool_payload(&response);

    assert_eq!(response["result"]["isError"], true);
    assert_eq!(payload["valid"], false);

    assert!(
        payload["error"]
            .as_str()
            .is_some_and(|error| error.contains(missing_field)),
        "expected missing-field error containing {missing_field}: {payload}"
    );
}
