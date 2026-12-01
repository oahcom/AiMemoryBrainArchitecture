use bmcp_protocol::unified_1_2_17::specs::{
    BranchSpec, PatternSpec, SchemaNode, Trigger, BRANCHES,
};
use bmcp_server::{handle_request_body, RequestOutcome};
use serde_json::{json, Map, Value};

fn set_string(object: &mut Map<String, Value>, field: &str, value: &str) {
    object.insert(field.to_owned(), Value::String(value.to_owned()));
}

fn json_literal(text: &str) -> Value {
    serde_json::from_str(text).expect("generated table literals are valid JSON")
}

// More constrained wins when the same field appears in several allOf children.
fn constraint_rank(schema: &SchemaNode) -> u8 {
    if schema.const_json.is_some() {
        3
    } else if !schema.enum_json.is_empty() {
        2
    } else if schema.pattern.is_some() || schema.format.is_some() {
        1
    } else {
        0
    }
}

fn property_schema(schema: &'static SchemaNode, field: &str) -> Option<&'static SchemaNode> {
    let candidates = schema
        .properties
        .iter()
        .find(|property| property.name == field)
        .map(|property| property.schema)
        .into_iter()
        .chain(
            schema
                .all_of
                .iter()
                .filter_map(|child| property_schema(child, field)),
        );

    candidates.max_by_key(|candidate| constraint_rank(candidate))
}

fn string_sample(schema: &SchemaNode) -> String {
    let sample = match (schema.pattern, schema.format) {
        (Some(PatternSpec::Sha256HexLower), _) => "a".repeat(64),
        (Some(PatternSpec::CanonicalUnsignedDecimal), _) => "1".to_owned(),
        (_, Some("date-time")) => "2026-01-01T00:00:00Z".to_owned(),
        _ => "fixture".to_owned(),
    };

    match schema.min_length {
        Some(min) if sample.chars().count() < min => sample
            .chars()
            .chain(std::iter::repeat('x'))
            .take(min)
            .collect(),
        _ => sample,
    }
}

fn collect_required(schema: &'static SchemaNode, object: &mut Map<String, Value>) {
    for field in schema.required {
        if object.contains_key(*field) {
            continue;
        }

        // ponytail: undeclared-but-required fields keep the legacy placeholder.
        let value = property_schema(schema, field)
            .map_or_else(|| Value::String("fixture".to_owned()), sample_value);

        object.insert((*field).to_owned(), value);
    }

    for child in schema.all_of {
        collect_required(child, object);
    }
}

// The schema tree is the contract: a fixture that satisfies the branch table
// must also satisfy every recursive constraint (const, enum, pattern, format,
// declared property types), so derive each field from the tree itself.
fn sample_value(schema: &'static SchemaNode) -> Value {
    if let Some(literal) = schema.const_json {
        return json_literal(literal);
    }

    if let Some(first) = schema.enum_json.first() {
        return json_literal(first);
    }

    // ponytail: oneOf alternatives are disjoint by construction; sample the first.
    if let Some(first) = schema.one_of.first() {
        return sample_value(first);
    }

    // ponytail: an allOf-only node with no `type` is an object in this schema.
    if schema.types.contains(&"object")
        || !schema.properties.is_empty()
        || !schema.all_of.is_empty()
        || !schema.required.is_empty()
    {
        let mut object = Map::new();
        collect_required(schema, &mut object);
        return Value::Object(object);
    }

    if schema.types.contains(&"array") {
        let count = schema.min_items.unwrap_or(0);
        let item = schema.items.map_or(Value::Null, sample_value);
        return Value::Array(vec![item; count]);
    }

    if schema.types.contains(&"integer") || schema.types.contains(&"number") {
        return Value::from(schema.minimum.unwrap_or(0).max(0));
    }

    if schema.types.contains(&"boolean") {
        return Value::Bool(false);
    }

    Value::String(string_sample(schema))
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

fn minimal_valid_message(spec: &'static BranchSpec) -> Value {
    let mut object = match sample_value(spec.schema) {
        Value::Object(object) => object,
        other => panic!("branch schema must describe an object, got: {other}"),
    };

    for field in spec
        .envelope_required
        .iter()
        .chain(spec.branch_required.iter())
    {
        if object.contains_key(*field) {
            continue;
        }

        let value = property_schema(spec.schema, field)
            .map_or_else(|| Value::String("fixture".to_owned()), sample_value);

        object.insert((*field).to_owned(), value);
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
                    let value = property_schema(spec.schema, field)
                        .map_or_else(|| Value::String("fixture".to_owned()), sample_value);

                    object.insert((*field).to_owned(), value);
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

    let envelope = minimal_valid_message(spec);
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

// Guards the branch table against the pinned schema tree: if either drifts, the
// fixture for that branch stops validating and this fails on the exact branch.
#[test]
fn every_branch_fixture_satisfies_the_pinned_schema() {
    for spec in BRANCHES {
        let envelope = minimal_valid_message(spec);
        let outcome = bmcp_protocol::unified_1_2_17::validate_unified_1_2_17_envelope(&envelope);

        assert!(
            outcome.is_ok(),
            "{}: fixture must satisfy the 1.2.17 schema: {:?}",
            spec.message_type,
            outcome.err()
        );
    }
}
