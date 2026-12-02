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

fn string_sample(schema: &SchemaNode, salt: usize) -> String {
    let sample = match (schema.pattern, schema.format) {
        (Some(PatternSpec::Sha256HexLower), _) => {
            format!("{:064x}", salt.saturating_add(1))
        }
        (Some(PatternSpec::CanonicalUnsignedDecimal), _) => salt.saturating_add(1).to_string(),
        (_, Some("date-time")) => {
            format!("2026-01-{:02}T00:00:00Z", salt % 28 + 1)
        }
        _ if salt == 0 => "fixture".to_owned(),
        _ => format!("fixture{salt}"),
    };

    let min = schema.min_length.unwrap_or(0);
    let max = schema.max_length.unwrap_or(usize::MAX);

    if sample.chars().count() > max {
        return sample.chars().take(max).collect();
    }

    if sample.chars().count() < min {
        let mut result = sample;
        while result.chars().count() < min {
            result.push('x');
        }
        return result;
    }

    sample
}

fn collect_required(schema: &'static SchemaNode, object: &mut Map<String, Value>) {
    for field in schema.required {
        if object.contains_key(*field) {
            continue;
        }

        let value = property_schema(schema, field)
            .map_or_else(|| Value::String("fixture".to_owned()), sample_value);

        object.insert((*field).to_owned(), value);
    }

    for child in schema.all_of {
        collect_required(child, object);
    }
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

fn schema_type_matches(schema: &SchemaNode, value: &Value) -> bool {
    schema.types.is_empty()
        || schema.types.iter().any(|kind| match *kind {
            "null" => value.is_null(),
            "object" => value.is_object(),
            "array" => value.is_array(),
            "string" => value.is_string(),
            "integer" => value.as_i64().is_some() || value.as_u64().is_some(),
            "number" => value.is_number(),
            "boolean" => value.is_boolean(),
            _ => false,
        })
}

fn schema_pattern_matches(pattern: PatternSpec, value: &str) -> bool {
    match pattern {
        PatternSpec::Sha256HexLower => {
            value.len() == 64
                && value
                    .bytes()
                    .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
        }
        PatternSpec::CanonicalUnsignedDecimal => {
            value == "0"
                || (!value.is_empty()
                    && value.as_bytes()[0].is_ascii_digit()
                    && value.as_bytes()[0] != b'0'
                    && value.bytes().all(|byte| byte.is_ascii_digit()))
        }
    }
}

fn schema_value_matches(schema: &SchemaNode, value: &Value) -> bool {
    if !schema_type_matches(schema, value) {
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

    if let Some(string) = value.as_str() {
        if schema
            .min_length
            .is_some_and(|minimum| string.chars().count() < minimum)
            || schema
                .max_length
                .is_some_and(|maximum| string.chars().count() > maximum)
        {
            return false;
        }

        if schema
            .pattern
            .is_some_and(|pattern| !schema_pattern_matches(pattern, string))
        {
            return false;
        }

        if schema.format == Some("date-time") && string != "2026-01-01T00:00:00Z" {
            return false;
        }
    }

    if let Some(number) = value.as_i64() {
        if schema.minimum.is_some_and(|minimum| number < minimum)
            || schema.maximum.is_some_and(|maximum| number > maximum)
        {
            return false;
        }
    } else if value.is_number() && (schema.minimum.is_some() || schema.maximum.is_some()) {
        return false;
    }

    if let Some(array) = value.as_array() {
        if schema
            .min_items
            .is_some_and(|minimum| array.len() < minimum)
            || schema
                .max_items
                .is_some_and(|maximum| array.len() > maximum)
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
            if !array.iter().all(|item| schema_value_matches(items, item)) {
                return false;
            }
        }
    }

    if let Some(object) = value.as_object() {
        if !schema
            .required
            .iter()
            .all(|field| object.contains_key(*field))
        {
            return false;
        }

        for property in schema.properties {
            if let Some(child) = object.get(property.name) {
                if !schema_value_matches(property.schema, child) {
                    return false;
                }
            }
        }

        for key in object.keys() {
            if schema
                .properties
                .iter()
                .any(|property| property.name == key)
            {
                continue;
            }

            match schema.additional_properties {
                AdditionalProperties::Unspecified | AdditionalProperties::Bool(true) => {}
                AdditionalProperties::Bool(false) => return false,
                AdditionalProperties::Schema(child) => {
                    if !schema_value_matches(child, &object[key]) {
                        return false;
                    }
                }
            }
        }
    }

    if !schema
        .all_of
        .iter()
        .all(|child| schema_value_matches(child, value))
    {
        return false;
    }

    // oneOf must match exactly one alternative. A candidate is accepted only
    // when the currently sampled alternative matches and the total number of
    // matching alternatives is exactly one.
    if !schema.one_of.is_empty() {
        let successful_count = schema
            .one_of
            .iter()
            .filter(|child| schema_value_matches(child, value))
            .count();

        if successful_count != 1 {
            return false;
        }
    }

    if schema
        .not_schema
        .is_some_and(|child| schema_value_matches(child, value))
    {
        return false;
    }

    if let Some(if_then) = schema.if_then {
        if schema_value_matches(if_then.if_schema, value)
            && !schema_value_matches(if_then.then_schema, value)
        {
            return false;
        }
    }

    if let Some(object) = value.as_object() {
        for key in object.keys() {
            let locally_evaluated = schema
                .properties
                .iter()
                .any(|property| property.name == key);

            let additional_evaluated = match schema.additional_properties {
                AdditionalProperties::Unspecified => false,
                AdditionalProperties::Bool(true) => true,
                AdditionalProperties::Bool(false) => false,
                AdditionalProperties::Schema(child) => schema_value_matches(child, &object[key]),
            };

            if !locally_evaluated && !additional_evaluated {
                match schema.unevaluated_properties {
                    AdditionalProperties::Unspecified | AdditionalProperties::Bool(true) => {}
                    AdditionalProperties::Bool(false) => return false,
                    AdditionalProperties::Schema(child) => {
                        if !schema_value_matches(child, &object[key]) {
                            return false;
                        }
                    }
                }
            }
        }
    }

    true
}

fn sample_value_with_salt(schema: &'static SchemaNode, salt: usize) -> Value {
    if let Some(literal) = schema.const_json {
        return json_literal(literal);
    }

    if let Some(first) = schema.enum_json.first() {
        return json_literal(first);
    }

    if !schema.one_of.is_empty() {
        for &alternative in schema.one_of {
            let candidate = sample_value(alternative);

            let successful_count = schema
                .one_of
                .iter()
                .filter(|child| schema_value_matches(child, &candidate))
                .count();

            // Check both conditions explicitly:
            // 1. The candidate matches this alternative.
            // 2. It matches exactly one alternative in the complete oneOf.
            //
            // `alternative` and the iterator elements are references to
            // SchemaNode, so structural validation is preferable to pointer
            // comparison and does not depend on reference nesting.
            if successful_count == 1 && schema_value_matches(alternative, &candidate) {
                return candidate;
            }
        }

        panic!("no uniquely matching oneOf fixture alternative");
    }

    if schema.types.contains(&"array") {
        let count = schema.min_items.unwrap_or(0);
        let mut items = Vec::with_capacity(count);

        if let Some(item_schema) = schema.items {
            for index in 0..count {
                let item = if schema.unique_items {
                    sample_value_with_salt(item_schema, index)
                } else {
                    sample_value(item_schema)
                };

                items.push(item);
            }
        } else {
            items.resize(count, Value::Null);
        }

        return Value::Array(items);
    }

    if schema.types.contains(&"object")
        || !schema.properties.is_empty()
        || !schema.all_of.is_empty()
        || !schema.required.is_empty()
    {
        let mut object = Map::new();
        collect_required(schema, &mut object);

        if let Some(if_then) = schema.if_then {
            let candidate = Value::Object(object.clone());

            if schema_value_matches(if_then.if_schema, &candidate) {
                for field in if_then.then_schema.required {
                    if object.contains_key(*field) {
                        continue;
                    }

                    let value = property_schema(schema, field)
                        .map_or_else(|| Value::String("fixture".to_owned()), sample_value);

                    object.insert((*field).to_owned(), value);
                }
            }
        }

        return Value::Object(object);
    }

    if schema.types.contains(&"integer") {
        let minimum = schema.minimum.unwrap_or(0);
        let maximum = schema.maximum.unwrap_or(i64::MAX);
        return Value::from(minimum.clamp(i64::MIN, maximum));
    }

    if schema.types.contains(&"number") {
        let minimum = schema.minimum.unwrap_or(0);
        let maximum = schema.maximum.unwrap_or(i64::MAX);
        return Value::from(minimum.clamp(i64::MIN, maximum));
    }

    if schema.types.contains(&"boolean") {
        return Value::Bool(false);
    }

    if schema.types.contains(&"null") {
        return Value::Null;
    }

    Value::String(string_sample(schema, salt))
}

// The schema tree is the contract: derive values from its constraints rather
// than using field-name-specific fixture values.
fn sample_value(schema: &'static SchemaNode) -> Value {
    sample_value_with_salt(schema, 0)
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
                if object.contains_key(*field) {
                    continue;
                }

                let value = property_schema(spec.schema, field)
                    .map_or_else(|| Value::String("fixture".to_owned()), sample_value);

                object.insert((*field).to_owned(), value);
                changed = true;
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
