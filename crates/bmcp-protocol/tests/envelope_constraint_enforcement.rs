use bmcp_protocol::unified_1_2_17::{
    specs::{self, FieldConstraint, StringPattern},
    validate_unified_1_2_17_envelope, Unified1217Error,
};
use serde_json::{json, Map, Value};
use std::{collections::BTreeMap, fs, path::Path};

fn schema() -> Value {
    let path = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json");
    serde_json::from_str(&fs::read_to_string(path).unwrap()).unwrap()
}

fn branch<'a>(schema: &'a Value, message_type: &str) -> &'a Value {
    schema["oneOf"]
        .as_array()
        .unwrap()
        .iter()
        .find(|branch| branch["allOf"][1]["properties"]["message_type"]["const"] == message_type)
        .unwrap_or_else(|| panic!("schema branch not found: {message_type}"))
}

fn branch_property<'a>(schema: &'a Value, message_type: &str, field: &str) -> &'a Value {
    branch(schema, message_type)["allOf"]
        .as_array()
        .unwrap()
        .iter()
        .skip(1)
        .find_map(|part| part["properties"].get(field))
        .unwrap_or_else(|| panic!("{message_type}: schema property not found: {field}"))
}

fn value_for(property: &Value, schema: &Value) -> Value {
    if let Some(reference) = property.get("$ref").and_then(Value::as_str) {
        let name = reference.strip_prefix("#/$defs/").unwrap();
        return value_for(&schema["$defs"][name], schema);
    }

    if let Some(value) = property.get("const") {
        return value.clone();
    }

    if let Some(values) = property.get("enum").and_then(Value::as_array) {
        return values[0].clone();
    }

    if let Some(pattern) = property.get("pattern").and_then(Value::as_str) {
        return match pattern {
            "^[0-9a-f]{64}$" => json!("0".repeat(64)),
            "^(0|[1-9][0-9]*)$" => json!("0"),
            other => panic!("unsupported fixture pattern: {other}"),
        };
    }

    if let Some(variants) = property.get("oneOf").and_then(Value::as_array) {
        return value_for(&variants[0], schema);
    }

    match property.get("type") {
        Some(Value::String(kind)) if kind == "string" => json!("x"),
        Some(Value::String(kind)) if kind == "integer" => json!(0),
        Some(Value::String(kind)) if kind == "array" => {
            let minimum = property["minItems"].as_u64().unwrap_or(0) as usize;
            let item_schema = property.get("items").unwrap_or(&Value::Null);
            Value::Array(
                (0..minimum)
                    .map(|_| value_for(item_schema, schema))
                    .collect(),
            )
        }
        Some(Value::String(kind)) if kind == "object" => {
            let properties = property.get("properties").and_then(Value::as_object);
            let mut object = Map::new();
            if let Some(required) = property.get("required").and_then(Value::as_array) {
                for field in required {
                    let field = field.as_str().unwrap();
                    let field_schema = &properties.unwrap()[field];
                    object.insert(field.to_owned(), value_for(field_schema, schema));
                }
            }
            Value::Object(object)
        }
        Some(Value::Array(kinds))
            if kinds.iter().any(|kind| kind.as_str() == Some("string"))
                && kinds.iter().any(Value::is_null) =>
        {
            json!("x")
        }
        Some(Value::Array(kinds)) if kinds.iter().any(|kind| kind.as_str() == Some("integer")) => {
            json!(0)
        }
        Some(Value::Array(kinds)) if kinds.iter().any(|kind| kind.as_str() == Some("array")) => {
            json!([])
        }
        Some(Value::Array(kinds)) if kinds.iter().any(|kind| kind.as_str() == Some("object")) => {
            json!({})
        }
        _ => json!("x"),
    }
}

fn minimal_message(schema: &Value, message_type: &str) -> Value {
    let selected = branch(schema, message_type);
    let mut properties = BTreeMap::new();

    for (name, property) in schema["$defs"]["commonEnvelope"]["properties"]
        .as_object()
        .unwrap()
    {
        properties.insert(name.clone(), property.clone());
    }

    for part in selected["allOf"].as_array().unwrap().iter().skip(1) {
        if let Some(entries) = part["properties"].as_object() {
            for (name, property) in entries {
                properties.insert(name.clone(), property.clone());
            }
        }
    }

    let mut object = Map::new();

    for part in selected["allOf"].as_array().unwrap() {
        if let Some(required) = part["required"].as_array() {
            for field in required {
                let field = field.as_str().unwrap();
                if !object.contains_key(field) {
                    object.insert(field.to_owned(), value_for(&properties[field], schema));
                }
            }
        }
    }

    for field in schema["$defs"]["commonEnvelope"]["required"]
        .as_array()
        .unwrap()
    {
        let field = field.as_str().unwrap();
        if !object.contains_key(field) {
            object.insert(field.to_owned(), value_for(&properties[field], schema));
        }
    }

    for condition in collect_conditions(selected) {
        let if_node = &condition["if"];
        let then_node = &condition["then"];
        let Some(if_properties) = if_node["properties"].as_object() else {
            continue;
        };
        let matches = if_properties.iter().all(|(field, rule)| {
            let Some(actual) = object.get(field) else {
                return false;
            };
            if let Some(expected) = rule.get("const") {
                return actual == expected;
            }
            if let Some(values) = rule.get("enum").and_then(Value::as_array) {
                return values.contains(actual);
            }
            match rule["type"].as_str() {
                Some("null") => actual.is_null(),
                Some("string") => actual.is_string(),
                _ => true,
            }
        });
        if matches {
            if let Some(required) = then_node["required"].as_array() {
                for field in required {
                    let field = field.as_str().unwrap();
                    if !object.contains_key(field) {
                        object.insert(field.to_owned(), value_for(&properties[field], schema));
                    }
                }
            }
            if let Some(entries) = then_node["properties"].as_object() {
                for (field, rule) in entries {
                    if let Some(value) = rule.get("const") {
                        object.insert(field.clone(), value.clone());
                    }
                }
            }
        }
    }

    Value::Object(object)
}

fn collect_conditions(node: &Value) -> Vec<Value> {
    fn visit(node: &Value, output: &mut Vec<Value>) {
        if node.get("if").is_some() && node.get("then").is_some() {
            output.push(node.clone());
        }
        if let Some(children) = node.get("allOf").and_then(Value::as_array) {
            for child in children {
                visit(child, output);
            }
        }
    }

    let mut output = Vec::new();
    visit(node, &mut output);
    output
}

fn validate(message: &Value) -> Result<&'static specs::BranchSpec, Unified1217Error> {
    validate_unified_1_2_17_envelope(message)
}

fn assert_constraint(message: &Value, expected: impl FnOnce(&Unified1217Error) -> bool) {
    let error = validate(message).unwrap_err();
    assert!(expected(&error), "unexpected error: {error:?}");
}

fn assert_valid(message: &Value) {
    validate(message).unwrap();
}

#[test]
fn owner_snapshots_requires_all_owner_keys() {
    let schema = schema();
    let mut invalid = minimal_message(&schema, "COC_RECOVERY_CUTOFF_BATCH");
    invalid["owner_snapshots"] = json!({});

    assert_constraint(&invalid, |error| {
        matches!(
            error,
            Unified1217Error::ObjectRequiredViolation {
                field: "owner_snapshots",
                missing: "I"
            }
        )
    });

    let mut valid = minimal_message(&schema, "COC_RECOVERY_CUTOFF_BATCH");
    assert_valid(&valid);

    valid["owner_snapshots"]["I"] = json!({});
    assert_constraint(&valid, |error| {
        matches!(
            error,
            Unified1217Error::NestedObjectRequiredViolation {
                field: "owner_snapshots",
                key: "I",
                missing: "owner"
            }
        )
    });
}

#[test]
fn owner_snapshot_roots_requires_all_owner_keys() {
    let schema = schema();
    let mut invalid = minimal_message(&schema, "PARTICIPANT_SET_RECONCILIATION");
    invalid["owner_snapshot_roots"] = json!({});

    assert_constraint(&invalid, |error| {
        matches!(
            error,
            Unified1217Error::ObjectRequiredViolation {
                field: "owner_snapshot_roots",
                missing: "I"
            }
        )
    });

    let mut valid = minimal_message(&schema, "PARTICIPANT_SET_RECONCILIATION");
    valid["owner_snapshot_roots"] = value_for(
        branch_property(
            &schema,
            "PARTICIPANT_SET_RECONCILIATION",
            "owner_snapshot_roots",
        ),
        &schema,
    );
    assert_valid(&valid);
}

#[test]
fn owner_snapshot_roots_rejects_non_object_type() {
    let schema = schema();
    let mut invalid = minimal_message(&schema, "PARTICIPANT_SET_RECONCILIATION");
    invalid["owner_snapshot_roots"] = json!("not-an-object");

    assert_constraint(&invalid, |error| {
        matches!(
            error,
            Unified1217Error::FieldNotObject {
                field: "owner_snapshot_roots"
            }
        )
    });
}

#[test]
fn owner_release_refs_enforces_minimum_items() {
    let schema = schema();
    let mut invalid = minimal_message(&schema, "RECOVERY_EPOCH_COMPLETED");
    invalid["owner_release_refs"] = json!([]);

    assert_constraint(&invalid, |error| {
        matches!(
            error,
            Unified1217Error::ArrayMinItemsViolation {
                field: "owner_release_refs",
                minimum: 3,
                actual: 0
            }
        )
    });

    let mut valid = minimal_message(&schema, "RECOVERY_EPOCH_COMPLETED");
    valid["owner_release_refs"] = json!(["a", "b", "c"]);
    assert_valid(&valid);
}

#[test]
fn sha256_pattern_is_enforced() {
    let schema = schema();

    for invalid_digest in ["sha256:zz", "x"] {
        let mut invalid = minimal_message(&schema, "COC_RECOVERY_CUTOFF_BATCH");
        invalid["manifest_content_digest"] = json!(invalid_digest);

        assert_constraint(&invalid, |error| {
            matches!(
                error,
                Unified1217Error::StringPatternViolation {
                    field: "manifest_content_digest",
                    pattern: StringPattern::LowerHex64,
                    ..
                }
            )
        });
    }

    let mut valid = minimal_message(&schema, "COC_RECOVERY_CUTOFF_BATCH");
    valid["manifest_content_digest"] = json!("a".repeat(64));
    assert_valid(&valid);
}

#[test]
fn manifest_members_requires_a_known_variant_discriminator() {
    let schema = schema();

    let mut missing = minimal_message(&schema, "PARTICIPANT_SET_RECONCILIATION");
    missing["manifest_members"] = json!([{}]);

    assert_constraint(&missing, |error| {
        matches!(
            error,
            Unified1217Error::ArrayItemDiscriminatorViolation {
                field: "manifest_members",
                index: 0,
                discriminator: "member_kind",
                ..
            }
        )
    });

    let mut bogus = minimal_message(&schema, "PARTICIPANT_SET_RECONCILIATION");
    bogus["manifest_members"] = json!([{"member_kind": "BOGUS"}]);

    assert_constraint(&bogus, |error| {
        matches!(
            error,
            Unified1217Error::ArrayItemDiscriminatorViolation {
                field: "manifest_members",
                index: 0,
                discriminator: "member_kind",
                ..
            }
        )
    });

    let mut participant = minimal_message(&schema, "PARTICIPANT_SET_RECONCILIATION");
    participant["manifest_members"] = json!([{"member_kind": "COC_PARTICIPANT"}]);
    assert_valid(&participant);

    let mut admission = minimal_message(&schema, "PARTICIPANT_SET_RECONCILIATION");
    admission["manifest_members"] = json!([{"member_kind": "OWNER_LOCAL_ADMISSION"}]);
    assert_valid(&admission);
}

#[test]
fn all_generated_constraint_shapes_are_represented() {
    let mut observed = [false; 5];

    for branch in specs::BRANCHES {
        for constraint in branch.field_constraints {
            match constraint {
                FieldConstraint::ObjectRequired { .. } => observed[0] = true,
                FieldConstraint::NestedObjectRequired { .. } => observed[1] = true,
                FieldConstraint::ArrayMinItems { .. } => observed[2] = true,
                FieldConstraint::StringPattern { .. } => observed[3] = true,
                FieldConstraint::ArrayItemDiscriminator { .. } => observed[4] = true,
            }
        }
    }

    assert_eq!(observed, [true; 5]);
}
