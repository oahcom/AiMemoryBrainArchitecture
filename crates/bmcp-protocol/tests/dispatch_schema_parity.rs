//! Executable bidirectional contract between the unified COC/JF10 schema and
//! Rust dispatch.
//!
//! A. Schema-to-Rust: recursively collect every message_type const in the
//!    schema, pin the complete expected set, construct a schema-derived
//!    minimal valid envelope for every branch, and require parse_dispatch
//!    to accept it with an identical message_type(). Discriminator-only
//!    payloads must be rejected with InvalidUnified1217(MissingRequiredField),
//!    pinning the envelope-validation contract introduced by #2057.
//! B. Rust-to-schema: explicitly pin the discriminators accepted by Rust but
//!    absent from the schema. EXTRA_ACCEPTED is an intentional allowance for
//!    structurally unvalidated dispatch variants, not an accidental omission.
//!    EXTRA_PAYLOAD_REQUIRED separately pins variants that require valid
//!    payloads and therefore reject minimal messages. The three sets must
//!    account for exactly all 22 dispatch arms.
//! C. Unknown types: require an unknown discriminator to produce
//!    UnknownMessageType rather than entering any successful dispatch branch.
//! D. Malformed roots: pin the concrete errors for missing, non-string,
//!    null, and non-object message_type inputs.

use std::collections::{BTreeMap, BTreeSet};
use std::path::PathBuf;

use bmcp_protocol::{parse_dispatch, unified_1_2_17::specs, DispatchError};
use serde_json::{json, Map, Value};

const EXPECTED_SCHEMA_CONSTS: [&str; 11] = [
    "COC_RECOVERY_CUTOFF_BATCH",
    "PARTICIPANT_SET_RECONCILIATION",
    "OWNER_LOCAL_PENDING_GATE",
    "OWNER_LOCAL_GATE_RELEASE",
    "RECOVERY_EPOCH_COMPLETED",
    "JF10_PREPARE_INTENT_REGISTERED",
    "JF10_PREPARED_PARTICIPANT_REGISTERED",
    "JF10_I_TERMINAL_DECISION_OBSERVED",
    "JF10_STORAGE_PARTICIPANT_RESOLVED",
    "JF10_BRIDGE_RECONCILIATION_RECORDED",
    "C_PROVIDER_OUTCOME_RECORDED",
];

const EXTRA_ACCEPTED: [&str; 9] = [
    "COC_PARTICIPANT_MANIFEST",
    "I_JF10_TERMINAL_DECISION_OBSERVED",
    "OWNER_ADMISSION_ENTRY",
    "OWNER_ADMISSION_SNAPSHOT_ATTESTATION",
    "OWNER_GATE_RELEASE_ATTESTATION",
    "RECOVERY_CUTOFF_BATCH",
    "RECOVERY_JOIN_PROOF",
    "STORAGE_JF10_PARTICIPANT_RESOLVED",
    "Storage.StorageResolutionProof",
];

const EXTRA_ACCEPTED_COUNT: usize = 9;

const EXTRA_PAYLOAD_REQUIRED: [&str; 2] = [
    "APPLIED_DELIVERY_EVIDENCE_RECORDED",
    "Storage.PreparedParticipantReceipt",
];

const EXTRA_PAYLOAD_REQUIRED_COUNT: usize = 2;

const DISPATCH_ARM_COUNT: usize = 22;

fn dispatch_one(mt: &str) -> Result<bmcp_protocol::DispatchMessage, DispatchError> {
    let raw = format!(r#"{{"message_type":"{}"}}"#, mt);
    parse_dispatch(raw.as_bytes())
}

fn schema_path() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json")
}

fn read_schema() -> Value {
    let path = schema_path();
    let contents = std::fs::read_to_string(&path)
        .unwrap_or_else(|error| panic!("read {}: {error}", path.display()));

    serde_json::from_str(&contents)
        .unwrap_or_else(|error| panic!("parse {}: {error}", path.display()))
}

fn definitions(schema: &Value) -> &Map<String, Value> {
    schema["$defs"]
        .as_object()
        .unwrap_or_else(|| panic!("schema $defs is not an object"))
}

fn collect_message_type_consts(value: &Value, out: &mut BTreeSet<String>) {
    match value {
        Value::Object(map) => {
            if let Some(message_type) = map
                .get("properties")
                .and_then(Value::as_object)
                .and_then(|properties| properties.get("message_type"))
                .and_then(Value::as_object)
                .and_then(|message_type| message_type.get("const"))
                .and_then(Value::as_str)
            {
                out.insert(message_type.to_owned());
            }

            for child in map.values() {
                collect_message_type_consts(child, out);
            }
        }
        Value::Array(items) => {
            for child in items {
                collect_message_type_consts(child, out);
            }
        }
        _ => {}
    }
}

fn load_schema_consts_from(schema: &Value) -> BTreeSet<String> {
    let mut consts = BTreeSet::new();
    collect_message_type_consts(schema, &mut consts);
    consts
}

fn load_schema_consts() -> BTreeSet<String> {
    load_schema_consts_from(&read_schema())
}

fn expected_schema_consts() -> BTreeSet<String> {
    EXPECTED_SCHEMA_CONSTS
        .iter()
        .map(|message_type| (*message_type).to_owned())
        .collect()
}

fn common_properties(schema: &Value) -> &Map<String, Value> {
    definitions(schema)["commonEnvelope"]["properties"]
        .as_object()
        .unwrap_or_else(|| panic!("commonEnvelope.properties is not an object"))
}

fn properties_for(schema: &Value, branch: &Value) -> BTreeMap<String, Value> {
    let mut result = BTreeMap::new();

    for (name, value) in common_properties(schema) {
        result.insert(name.clone(), value.clone());
    }

    let inline = branch["allOf"]
        .as_array()
        .unwrap_or_else(|| panic!("branch allOf is not an array"));

    for part in inline.iter().skip(1) {
        if let Some(properties) = part.get("properties").and_then(Value::as_object) {
            for (name, value) in properties {
                result.insert(name.clone(), value.clone());
            }
        }
    }

    result
}

fn required_for(schema: &Value, branch: &Value) -> BTreeSet<String> {
    let mut result = BTreeSet::new();

    let common_required = definitions(schema)["commonEnvelope"]["required"]
        .as_array()
        .unwrap_or_else(|| panic!("commonEnvelope.required is not an array"));

    for field in common_required {
        if let Some(field) = field.as_str() {
            result.insert(field.to_owned());
        }
    }

    let inline = branch["allOf"]
        .as_array()
        .unwrap_or_else(|| panic!("branch allOf is not an array"));

    for part in inline.iter().skip(1) {
        if let Some(required) = part.get("required").and_then(Value::as_array) {
            for field in required {
                if let Some(field) = field.as_str() {
                    result.insert(field.to_owned());
                }
            }
        }
    }

    result
}

fn value_for(property: &Value) -> Value {
    if let Some(value) = property.get("const") {
        return value.clone();
    }

    if let Some(values) = property.get("enum").and_then(Value::as_array) {
        return values
            .first()
            .cloned()
            .unwrap_or_else(|| panic!("empty enum in property schema {property}"));
    }

    if let Some(pattern) = property.get("pattern").and_then(Value::as_str) {
        return match pattern {
            "^[0-9a-f]{64}$" => Value::String("0".repeat(64)),
            "^(0|[1-9][0-9]*)$" => Value::String("0".to_owned()),
            other => panic!("fixture has no value rule for pattern {other:?}"),
        };
    }

    match property.get("type") {
        Some(Value::String(kind)) if kind == "string" => json!("x"),
        Some(Value::String(kind)) if kind == "integer" => json!(0),
        Some(Value::String(kind)) if kind == "array" => json!([]),
        Some(Value::String(kind)) if kind == "object" => json!({}),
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

fn trigger_matches(if_node: &Value, object: &Map<String, Value>) -> bool {
    let Some(properties) = if_node.get("properties").and_then(Value::as_object) else {
        return false;
    };

    properties.iter().all(|(field, constraint)| {
        let Some(actual) = object.get(field) else {
            return false;
        };

        if let Some(expected) = constraint.get("const") {
            return actual == expected;
        }

        if let Some(allowed) = constraint.get("enum").and_then(Value::as_array) {
            return allowed.contains(actual);
        }

        match constraint.get("type") {
            Some(Value::String(kind)) if kind == "null" => actual.is_null(),
            Some(Value::String(kind)) if kind == "string" => actual.is_string(),
            _ => true,
        }
    })
}

fn apply_conditionals(
    node: &Value,
    object: &mut Map<String, Value>,
    properties: &BTreeMap<String, Value>,
) {
    if let (Some(if_node), Some(then_node)) = (node.get("if"), node.get("then")) {
        if trigger_matches(if_node, object) {
            if let Some(required) = then_node.get("required").and_then(Value::as_array) {
                for field in required {
                    let Some(field) = field.as_str() else {
                        continue;
                    };

                    if !object.contains_key(field) {
                        let property = properties.get(field).unwrap_or_else(|| {
                            panic!("conditional required field {field} has no property schema")
                        });
                        object.insert(field.to_owned(), value_for(property));
                    }
                }
            }

            if let Some(then_properties) = then_node.get("properties").and_then(Value::as_object) {
                for (field, constraint) in then_properties {
                    if let Some(value) = constraint.get("const") {
                        object.insert(field.clone(), value.clone());
                    }
                }
            }
        }
    }

    if let Some(children) = node.get("allOf").and_then(Value::as_array) {
        for child in children {
            apply_conditionals(child, object, properties);
        }
    }
}

fn apply_top_level_enums(branch: &Value, object: &mut Map<String, Value>) {
    let inline = branch["allOf"]
        .as_array()
        .unwrap_or_else(|| panic!("branch allOf is not an array"));

    for part in inline.iter().skip(1) {
        let Some(properties) = part.get("properties").and_then(Value::as_object) else {
            continue;
        };

        for (field, property) in properties {
            if field == "message_type" {
                continue;
            }

            if property.get("const").is_some() || property.get("enum").is_some() {
                object.insert(field.clone(), value_for(property));
            }
        }
    }
}

fn ensure_object_field<'a>(
    object: &'a mut Map<String, Value>,
    field: &str,
) -> &'a mut Map<String, Value> {
    let value = object.entry(field.to_owned()).or_insert_with(|| json!({}));

    if !value.is_object() {
        *value = json!({});
    }

    value
        .as_object_mut()
        .unwrap_or_else(|| panic!("fixture field {field} could not be made an object"))
}

fn apply_field_constraints(
    object: &mut Map<String, Value>,
    constraints: &[specs::FieldConstraint],
) {
    use specs::FieldConstraint;

    // First establish the top-level shapes and required members. This ensures
    // that later nested-object construction preserves requirements already
    // imposed on the same field.
    for constraint in constraints {
        match constraint {
            FieldConstraint::ObjectRequired { field, required } => {
                let nested = ensure_object_field(object, field);

                for name in *required {
                    nested
                        .entry((*name).to_owned())
                        .or_insert_with(|| json!("x"));
                }
            }
            FieldConstraint::ArrayMinItems { field, minimum } => {
                let value = object
                    .entry((*field).to_owned())
                    .or_insert_with(|| json!([]));

                if !value.is_array() {
                    *value = json!([]);
                }

                let items = value
                    .as_array_mut()
                    .unwrap_or_else(|| panic!("fixture field {field} could not be made an array"));

                while items.len() < *minimum {
                    items.push(json!({}));
                }
            }
            FieldConstraint::StringPattern { field, pattern } => {
                let value = match pattern {
                    specs::StringPattern::LowerHex64 => "0".repeat(64),
                };

                object.insert((*field).to_owned(), Value::String(value));
            }
            FieldConstraint::NestedObjectRequired { .. }
            | FieldConstraint::ArrayItemDiscriminator { .. } => {}
        }
    }

    // Nested requirements are applied after top-level object requirements,
    // so a nested insertion cannot discard required members of the parent.
    for constraint in constraints {
        if let FieldConstraint::NestedObjectRequired {
            field,
            key,
            required,
        } = constraint
        {
            let parent = ensure_object_field(object, field);
            let nested_value = parent.entry((*key).to_owned()).or_insert_with(|| json!({}));

            if !nested_value.is_object() {
                *nested_value = json!({});
            }

            let nested = nested_value.as_object_mut().unwrap_or_else(|| {
                panic!("fixture field {field}[{key}] could not be made an object")
            });

            for name in *required {
                nested
                    .entry((*name).to_owned())
                    .or_insert_with(|| json!("x"));
            }
        }
    }

    // Populate discriminator-bearing array items last. This also covers
    // elements introduced to satisfy ArrayMinItems.
    for constraint in constraints {
        if let FieldConstraint::ArrayItemDiscriminator {
            field,
            discriminator,
            allowed,
        } = constraint
        {
            let allowed_value = allowed
                .first()
                .unwrap_or_else(|| panic!("empty discriminator allowlist for field {field}"));

            let value = object
                .entry((*field).to_owned())
                .or_insert_with(|| json!([]));

            if !value.is_array() {
                *value = json!([]);
            }

            let items = value
                .as_array_mut()
                .unwrap_or_else(|| panic!("fixture field {field} could not be made an array"));

            for item in items {
                if !item.is_object() {
                    *item = json!({});
                }

                let item_object = item.as_object_mut().unwrap_or_else(|| {
                    panic!("fixture array item in field {field} could not be made an object")
                });

                let valid_discriminator = item_object
                    .get(*discriminator)
                    .and_then(Value::as_str)
                    .is_some_and(|actual| allowed.contains(&actual));

                if !valid_discriminator {
                    item_object.insert(
                        (*discriminator).to_owned(),
                        Value::String((*allowed_value).to_owned()),
                    );
                }
            }
        }
    }
}

fn minimal_schema_payload(
    schema: &Value,
    branch: &Value,
    branch_spec: &specs::BranchSpec,
) -> Value {
    let properties = properties_for(schema, branch);
    let required = required_for(schema, branch);

    let mut object = Map::new();

    for field in required {
        let property = properties
            .get(&field)
            .unwrap_or_else(|| panic!("required field {field} has no property schema"));
        object.insert(field, value_for(property));
    }

    // The dispatch validator checks every declared top-level enum/const,
    // including optional properties.
    apply_top_level_enums(branch, &mut object);

    // Conditional requirements are applied until no additional fields are
    // introduced. This also handles conditions triggered by earlier
    // conditional insertions.
    let conditions = branch["allOf"]
        .as_array()
        .unwrap_or_else(|| panic!("branch allOf is not an array"));

    for _ in 0..=conditions.len() {
        let before = object.clone();

        apply_conditionals(branch, &mut object, &properties);

        if before == object {
            break;
        }
    }

    // Schema-derived values are filled first. The generated branch table is
    // then the authoritative source for additional executable constraints.
    apply_field_constraints(&mut object, branch_spec.field_constraints);

    Value::Object(object)
}

#[test]
fn schema_consts_all_dispatch() {
    let schema = read_schema();
    let schema_consts = load_schema_consts_from(&schema);
    let expected = expected_schema_consts();

    let missing_in_schema: Vec<_> = expected.difference(&schema_consts).collect();
    let unexpected_in_schema: Vec<_> = schema_consts.difference(&expected).collect();

    assert_eq!(
        schema_consts.len(),
        EXPECTED_SCHEMA_CONSTS.len(),
        "schema message_type const count mismatch: expected {}, got {}; \
         missing_in_schema={missing_in_schema:?}; \
         unexpected_in_schema={unexpected_in_schema:?}",
        EXPECTED_SCHEMA_CONSTS.len(),
        schema_consts.len(),
    );

    assert_eq!(
        schema_consts, expected,
        "schema discriminator set differs from the pinned contract; \
         missing_in_schema={missing_in_schema:?}; \
         unexpected_in_schema={unexpected_in_schema:?}",
    );

    let branches = schema["oneOf"]
        .as_array()
        .unwrap_or_else(|| panic!("schema oneOf is not an array"));

    let mut failures = Vec::new();

    for branch in branches {
        let message_type = branch["allOf"][1]["properties"]["message_type"]["const"]
            .as_str()
            .unwrap_or_else(|| panic!("branch message_type const is not a string"));

        let branch_spec = specs::BRANCHES
            .iter()
            .find(|spec| spec.message_type == message_type)
            .unwrap_or_else(|| panic!("no generated BranchSpec for {message_type}"));

        let payload = minimal_schema_payload(&schema, branch, branch_spec);
        let raw = serde_json::to_vec(&payload)
            .unwrap_or_else(|error| panic!("serialize {message_type} fixture: {error}"));

        match parse_dispatch(&raw) {
            Ok(message) => {
                let got = message.message_type();

                if got != message_type {
                    failures.push(format!(
                        "{message_type}: expected message_type() {message_type:?}, got {got:?}"
                    ));
                }
            }
            Err(error) => {
                failures.push(format!(
                    "{message_type}: parse_dispatch rejected schema-derived minimal valid \
                     envelope: {error:?}; payload={payload}"
                ));
            }
        }
    }

    // #2057 contract: a discriminator alone is not a valid unified envelope.
    // The first required envelope field is schema_id for every schema branch.
    for mt in &schema_consts {
        let actual = dispatch_one(mt);

        let correctly_rejected = match &actual {
            Err(DispatchError::InvalidUnified1217(
                bmcp_protocol::unified_1_2_17::Unified1217Error::MissingRequiredField {
                    message_type,
                    field,
                },
            )) => *message_type == mt.as_str() && *field == "schema_id",
            _ => false,
        };

        if !correctly_rejected {
            failures.push(format!(
                "{mt}: discriminator-only payload must fail with \
                 MissingRequiredField(message_type={mt:?}, field=\"schema_id\"), \
                 actual={actual:?}"
            ));
        }
    }

    assert!(
        failures.is_empty(),
        "schema-to-dispatch parity failed: {} failure(s) across {} schema const(s):\n{}",
        failures.len(),
        schema_consts.len(),
        failures.join("\n"),
    );
}

#[test]
fn rust_superset_allowlist_is_pinned() {
    let schema_consts = load_schema_consts();

    assert_eq!(
        EXTRA_ACCEPTED.len(),
        EXTRA_ACCEPTED_COUNT,
        "EXTRA_ACCEPTED allowlist count changed",
    );

    assert_eq!(
        EXTRA_PAYLOAD_REQUIRED.len(),
        EXTRA_PAYLOAD_REQUIRED_COUNT,
        "EXTRA_PAYLOAD_REQUIRED allowlist count changed",
    );

    let mut failures = Vec::new();

    for mt in EXTRA_ACCEPTED {
        if schema_consts.contains(mt) {
            failures.push(format!(
                "{mt}: EXTRA_ACCEPTED entry unexpectedly exists in schema"
            ));
        }

        match dispatch_one(mt) {
            Ok(message) => {
                let got = message.message_type();

                if got != mt {
                    failures.push(format!("{mt}: message_type() returned {got:?}"));
                }
            }
            Err(error) => {
                failures.push(format!(
                    "{mt}: expected successful minimal dispatch, got {error:?}"
                ));
            }
        }
    }

    for mt in EXTRA_PAYLOAD_REQUIRED {
        if schema_consts.contains(mt) {
            failures.push(format!(
                "{mt}: EXTRA_PAYLOAD_REQUIRED entry unexpectedly exists in schema"
            ));
        }

        let actual = dispatch_one(mt);

        let expected_error = match mt {
            "APPLIED_DELIVERY_EVIDENCE_RECORDED" => {
                matches!(actual, Err(DispatchError::InvalidEvidence(_)))
            }
            "Storage.PreparedParticipantReceipt" => {
                matches!(actual, Err(DispatchError::InvalidStorageReceipt(_)))
            }
            _ => false,
        };

        if !expected_error {
            failures.push(format!(
                "{mt}: expected its payload-validation error, got {actual:?}"
            ));
        }
    }

    let accounted_arms = EXTRA_ACCEPTED.len() + EXTRA_PAYLOAD_REQUIRED.len() + schema_consts.len();

    if accounted_arms != DISPATCH_ARM_COUNT {
        failures.push(format!(
            "dispatch arm count mismatch: expected {DISPATCH_ARM_COUNT}, \
             got {accounted_arms} (EXTRA_ACCEPTED={}, \
             EXTRA_PAYLOAD_REQUIRED={}, schema_consts={})",
            EXTRA_ACCEPTED.len(),
            EXTRA_PAYLOAD_REQUIRED.len(),
            schema_consts.len(),
        ));
    }

    assert!(
        failures.is_empty(),
        "Rust-to-schema superset contract failed: {} failure(s):\n{}",
        failures.len(),
        failures.join("\n"),
    );
}

#[test]
fn unknown_message_type_is_rejected() {
    const UNKNOWN: &str = "NOT_A_REAL_TYPE";

    let actual = dispatch_one(UNKNOWN);

    let correctly_rejected = match &actual {
        Err(DispatchError::UnknownMessageType(message_type)) => message_type == UNKNOWN,
        _ => false,
    };

    assert!(
        correctly_rejected,
        "unknown discriminator must produce \
         UnknownMessageType({UNKNOWN:?}), not a successful dispatch or another error; \
         actual={actual:?}",
    );
}

#[test]
fn malformed_root_is_rejected() {
    let cases: [(&str, &str); 4] = [
        ("{}", "MissingMessageType"),
        (r#"{"message_type":123}"#, "MessageTypeNotString"),
        (r#"{"message_type":null}"#, "MessageTypeNotString"),
        ("[]", "RootNotObject"),
    ];

    for (raw, expected) in cases {
        let actual = parse_dispatch(raw.as_bytes());

        let correctly_rejected = match expected {
            "MissingMessageType" => matches!(&actual, Err(DispatchError::MissingMessageType)),
            "MessageTypeNotString" => {
                matches!(&actual, Err(DispatchError::MessageTypeNotString))
            }
            "RootNotObject" => matches!(&actual, Err(DispatchError::RootNotObject)),
            _ => false,
        };

        assert!(
            correctly_rejected,
            "malformed input {raw:?}: expected {expected}, got {actual:?}",
        );
    }
}
