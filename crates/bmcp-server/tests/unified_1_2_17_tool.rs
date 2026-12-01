use bmcp_protocol::unified_1_2_17::specs::{
    AdditionalProperties, BranchSpec, PatternSpec, SchemaNode, Trigger, BRANCHES,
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
        4
    } else if !schema.enum_json.is_empty() {
        3
    } else if schema.pattern.is_some() || schema.format.is_some() {
        2
    } else if !schema.one_of.is_empty() {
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
    let mut sample = match (schema.pattern, schema.format) {
        (Some(PatternSpec::Sha256HexLower), _) => "a".repeat(64),
        (Some(PatternSpec::CanonicalUnsignedDecimal), _) => "1".to_owned(),
        (_, Some("date-time")) => "2026-01-01T00:00:00Z".to_owned(),
        _ => "fixture".to_owned(),
    };

    if let Some(min) = schema.min_length {
        if sample.chars().count() < min {
            sample.extend(std::iter::repeat_n('x', min - sample.chars().count()));
        }
    }

    if let Some(max) = schema.max_length {
        if sample.chars().count() > max {
            sample = sample.chars().take(max).collect();
        }
    }

    sample
}

fn sample_distinct(schema: &'static SchemaNode, index: usize) -> Value {
    let value = sample_value(schema);

    if index == 0 || schema.const_json.is_some() || !schema.enum_json.is_empty() {
        return value;
    }

    match value {
        Value::String(mut text) => {
            if schema.pattern.is_none() && schema.format.is_none() {
                text.push_str(&format!("_{index}"));
                if let Some(max) = schema.max_length {
                    text = text.chars().take(max).collect();
                }
            }
            Value::String(text)
        }
        Value::Object(mut object) => {
            for property in schema.properties {
                if let Some(Value::String(text)) = object.get_mut(property.name) {
                    if property.schema.pattern.is_none()
                        && property.schema.format.is_none()
                        && property.schema.const_json.is_none()
                        && property.schema.enum_json.is_empty()
                    {
                        text.push_str(&format!("_{index}"));
                        if let Some(max) = property.schema.max_length {
                            *text = text.chars().take(max).collect();
                        }
                        break;
                    }
                }
            }
            Value::Object(object)
        }
        other => other,
    }
}

fn collect_required(schema: &'static SchemaNode, object: &mut Map<String, Value>) {
    for field in schema.required {
        if object.contains_key(*field) {
            continue;
        }

        if let Some(property) = property_schema(schema, field) {
            object.insert((*field).to_owned(), sample_value(property));
        }
    }

    for child in schema.all_of {
        collect_required(child, object);
    }

    if let Some(if_then) = schema.if_then {
        let candidate = Value::Object(object.clone());
        if schema_matches(if_then.if_schema, &candidate) {
            collect_required(if_then.then_schema, object);
        }
    }
}

fn schema_matches(schema: &SchemaNode, value: &Value) -> bool {
    if !schema.types.is_empty()
        && !schema.types.iter().any(|kind| match *kind {
            "null" => value.is_null(),
            "object" => value.is_object(),
            "array" => value.is_array(),
            "string" => value.is_string(),
            "integer" => value.as_i64().is_some() || value.as_u64().is_some(),
            "number" => value.is_number(),
            "boolean" => value.is_boolean(),
            _ => false,
        })
    {
        return false;
    }

    if let Some(expected) = schema.const_json {
        if *value != json_literal(expected) {
            return false;
        }
    }

    if !schema.enum_json.is_empty()
        && !schema
            .enum_json
            .iter()
            .any(|item| *value == json_literal(item))
    {
        return false;
    }

    if let Some(text) = value.as_str() {
        if schema
            .min_length
            .is_some_and(|min| text.chars().count() < min)
            || schema
                .max_length
                .is_some_and(|max| text.chars().count() > max)
        {
            return false;
        }

        if let Some(pattern) = schema.pattern {
            let valid = match pattern {
                PatternSpec::Sha256HexLower => {
                    text.len() == 64
                        && text
                            .bytes()
                            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
                }
                PatternSpec::CanonicalUnsignedDecimal => {
                    text == "0"
                        || (!text.is_empty()
                            && text.as_bytes()[0].is_ascii_digit()
                            && text.as_bytes()[0] != b'0'
                            && text.bytes().all(|byte| byte.is_ascii_digit()))
                }
            };

            if !valid {
                return false;
            }
        }

        if schema.format == Some("date-time") && text != "2026-01-01T00:00:00Z" {
            return false;
        }
    }

    if let Some(number) = value.as_i64() {
        if schema.minimum.is_some_and(|min| number < min)
            || schema.maximum.is_some_and(|max| number > max)
        {
            return false;
        }
    } else if value.is_number() && (schema.minimum.is_some() || schema.maximum.is_some()) {
        return false;
    }

    if let Some(array) = value.as_array() {
        if schema.min_items.is_some_and(|min| array.len() < min)
            || schema.max_items.is_some_and(|max| array.len() > max)
        {
            return false;
        }

        if schema.unique_items {
            for (index, item) in array.iter().enumerate() {
                if array[..index].contains(item) {
                    return false;
                }
            }
        }

        if let Some(items) = schema.items {
            if !array.iter().all(|item| schema_matches(items, item)) {
                return false;
            }
        }
    }

    let mut evaluated = std::collections::HashSet::new();

    if let Some(object) = value.as_object() {
        if schema
            .required
            .iter()
            .any(|field| !object.contains_key(*field))
        {
            return false;
        }

        for property in schema.properties {
            if let Some(child) = object.get(property.name) {
                if !schema_matches(property.schema, child) {
                    return false;
                }
                evaluated.insert(property.name.to_owned());
            }
        }

        for (key, child) in object {
            if evaluated.contains(key) {
                continue;
            }

            match schema.additional_properties {
                AdditionalProperties::Unspecified => {}
                AdditionalProperties::Bool(false) => {
                    return false;
                }
                AdditionalProperties::Bool(true) => {
                    evaluated.insert(key.clone());
                }
                AdditionalProperties::Schema(child_schema) => {
                    if !schema_matches(child_schema, child) {
                        return false;
                    }
                    evaluated.insert(key.clone());
                }
            }
        }
    }

    for child in schema.all_of {
        if !schema_matches(child, value) {
            return false;
        }
    }

    if !schema.one_of.is_empty() {
        let successful = schema
            .one_of
            .iter()
            .filter(|child| schema_matches(child, value))
            .count();

        if successful != 1 {
            return false;
        }
    }

    if schema
        .not_schema
        .is_some_and(|child| schema_matches(child, value))
    {
        return false;
    }

    if let Some(if_then) = schema.if_then {
        if schema_matches(if_then.if_schema, value) && !schema_matches(if_then.then_schema, value) {
            return false;
        }
    }

    if let Some(object) = value.as_object() {
        for (key, child) in object {
            if evaluated.contains(key) {
                continue;
            }

            match schema.unevaluated_properties {
                AdditionalProperties::Unspecified => {}
                AdditionalProperties::Bool(false) => {
                    return false;
                }
                AdditionalProperties::Bool(true) => {}
                AdditionalProperties::Schema(child_schema) => {
                    if !schema_matches(child_schema, child) {
                        return false;
                    }
                }
            }
        }
    }

    true
}

// Generate a candidate for oneOf only when it matches exactly one alternative.
fn sample_one_of(schema: &'static SchemaNode) -> Value {
    for alternative in schema.one_of {
        let candidate = sample_value(alternative);

        let successful = schema
            .one_of
            .iter()
            .filter(|child| schema_matches(child, &candidate))
            .count();

        if successful == 1 {
            return candidate;
        }
    }

    for alternative in schema.one_of {
        for candidate in alternative.enum_json {
            let value = json_literal(candidate);
            let successful = schema
                .one_of
                .iter()
                .filter(|child| schema_matches(child, &value))
                .count();

            if successful == 1 {
                return value;
            }
        }

        if let Some(constant) = alternative.const_json {
            let value = json_literal(constant);
            let successful = schema
                .one_of
                .iter()
                .filter(|child| schema_matches(child, &value))
                .count();

            if successful == 1 {
                return value;
            }
        }
    }

    panic!("oneOf schema has no uniquely sampleable alternative");
}

// The schema tree is the contract: derive values recursively from its constraints.
fn sample_value(schema: &'static SchemaNode) -> Value {
    if let Some(literal) = schema.const_json {
        return json_literal(literal);
    }

    if let Some(first) = schema.enum_json.first() {
        return json_literal(first);
    }

    if !schema.one_of.is_empty() {
        return sample_one_of(schema);
    }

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
        let items = schema.items;

        let values = (0..count)
            .map(|index| {
                items.map_or(Value::Null, |item_schema| {
                    sample_distinct(item_schema, index)
                })
            })
            .collect();

        return Value::Array(values);
    }

    if schema.types.contains(&"integer") || schema.types.contains(&"number") {
        let minimum = schema.minimum.unwrap_or(0).max(0);
        let maximum = schema.maximum.unwrap_or(i64::MAX);

        return Value::from(minimum.min(maximum));
    }

    if schema.types.contains(&"boolean") {
        return Value::Bool(false);
    }

    if schema.types.contains(&"null") {
        return Value::Null;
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

        if let Some(schema) = property_schema(spec.schema, field) {
            object.insert((*field).to_owned(), sample_value(schema));
        }
    }

    set_string(&mut object, "message_type", spec.message_type);

    for (field, expected) in spec.envelope_consts {
        set_string(&mut object, field, expected);
    }

    for (field, allowed) in spec.enums {
        if let Some(first) = allowed.first() {
            set_string(&mut object, field, first);
        }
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
                    if let Some(schema) = property_schema(spec.schema, field) {
                        object.insert((*field).to_owned(), sample_value(schema));
                        changed = true;
                    }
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
