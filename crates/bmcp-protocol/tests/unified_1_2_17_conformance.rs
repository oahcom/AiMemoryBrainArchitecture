use serde_json::{json, Map, Value};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    path::Path,
};

use bmcp_protocol::unified_1_2_17::{
    specs::{self, Trigger},
    validate_unified_1_2_17_envelope, validate_unified_1_2_17_envelope_report, Unified1217Error,
};

#[derive(Clone, Debug, Eq, PartialEq)]
enum ExpectedTrigger {
    Const(String),
    Enum(Vec<String>),
    IsNull,
    IsString,
}

#[derive(Clone, Debug, Eq, PartialEq)]
struct ExpectedCondition {
    path: String,
    field: String,
    trigger: ExpectedTrigger,
    then_required: Vec<String>,
    then_forbidden: Vec<String>,
    then_consts: Vec<(String, String)>,
}

fn schema_path() -> std::path::PathBuf {
    Path::new(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json"
    ))
    .to_path_buf()
}

fn schema() -> Value {
    let path = schema_path();
    let absolute = path.canonicalize().unwrap_or_else(|_| {
        if path.is_absolute() {
            path.clone()
        } else {
            std::env::current_dir()
                .unwrap_or_else(|error| panic!("cannot resolve current directory: {error}"))
                .join(&path)
        }
    });
    let contents = fs::read_to_string(&path)
        .unwrap_or_else(|error| panic!("cannot read schema {}: {error}", absolute.display()));
    serde_json::from_str(&contents)
        .unwrap_or_else(|error| panic!("cannot parse schema {}: {error}", absolute.display()))
}

fn definitions(schema: &Value) -> &Map<String, Value> {
    schema["$defs"]
        .as_object()
        .unwrap_or_else(|| panic!("schema $defs is not an object"))
}

fn branches(schema: &Value) -> &[Value] {
    schema["oneOf"]
        .as_array()
        .unwrap_or_else(|| panic!("schema oneOf is not an array"))
}

fn schema_message_type(branch: &Value) -> String {
    branch["allOf"][1]["properties"]["message_type"]["const"]
        .as_str()
        .unwrap_or_else(|| panic!("branch allOf[1] has no message_type const"))
        .to_owned()
}

fn inline_schemas(branch: &Value) -> Vec<&Value> {
    let mut result = Vec::new();
    if let Some(items) = branch["allOf"].as_array() {
        for item in items.iter().skip(1) {
            result.push(item);
        }
    }
    result
}

fn collect_required(node: &Value, output: &mut BTreeSet<String>) {
    if let Some(fields) = node["required"].as_array() {
        for field in fields {
            if let Some(field) = field.as_str() {
                output.insert(field.to_owned());
            }
        }
    }
    for keyword in ["allOf", "anyOf", "oneOf"] {
        if let Some(items) = node[keyword].as_array() {
            for item in items {
                collect_required(item, output);
            }
        }
    }
}

fn collect_refs(node: &Value, output: &mut Vec<String>) {
    if let Some(reference) = node.get("$ref").and_then(Value::as_str) {
        output.push(reference.to_owned());
    }
    if let Some(object) = node.as_object() {
        for value in object.values() {
            collect_refs(value, output);
        }
    } else if let Some(items) = node.as_array() {
        for item in items {
            collect_refs(item, output);
        }
    }
}

fn common_properties(schema: &Value) -> &Map<String, Value> {
    definitions(schema)["commonEnvelope"]["properties"]
        .as_object()
        .unwrap_or_else(|| panic!("commonEnvelope.properties is not an object"))
}

fn properties_for<'a>(schema: &'a Value, branch: &'a Value) -> BTreeMap<String, &'a Value> {
    let mut result = BTreeMap::new();
    for (name, value) in common_properties(schema) {
        result.insert(name.clone(), value);
    }
    for inline in inline_schemas(branch) {
        if let Some(properties) = inline["properties"].as_object() {
            for (name, value) in properties {
                result.insert(name.clone(), value);
            }
        }
    }
    result
}

fn required_for(schema: &Value, branch: &Value) -> BTreeSet<String> {
    let mut result = BTreeSet::new();
    if let Some(required) = definitions(schema)["commonEnvelope"]["required"].as_array() {
        for field in required {
            if let Some(field) = field.as_str() {
                result.insert(field.to_owned());
            }
        }
    }
    for inline in inline_schemas(branch) {
        collect_required(inline, &mut result);
    }
    result
}

fn value_for(property: &Value, schema: &Value) -> Value {
    if let Some(reference) = property.get("$ref").and_then(Value::as_str) {
        let name = reference
            .strip_prefix("#/$defs/")
            .unwrap_or_else(|| panic!("unsupported fixture reference {reference}"));
        assert!(
            !name.contains('/'),
            "unsupported nested reference {reference}"
        );
        return value_for(
            definitions(schema)
                .get(name)
                .unwrap_or_else(|| panic!("missing fixture definition {name}")),
            schema,
        );
    }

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

    if let Some(variants) = property.get("oneOf").and_then(Value::as_array) {
        return value_for(
            variants
                .first()
                .unwrap_or_else(|| panic!("empty oneOf: {property}")),
            schema,
        );
    }

    match property.get("type") {
        Some(Value::String(kind)) if kind == "string" => json!("x"),
        Some(Value::String(kind)) if kind == "integer" => json!(0),
        Some(Value::String(kind)) if kind == "array" => {
            let minimum = property
                .get("minItems")
                .and_then(Value::as_u64)
                .unwrap_or(0);
            let items = property.get("items").unwrap_or(&Value::Null);
            Value::Array((0..minimum).map(|_| value_for(items, schema)).collect())
        }
        Some(Value::String(kind)) if kind == "object" => {
            let mut object = Map::new();
            let properties = property.get("properties").and_then(Value::as_object);
            if let Some(required) = property.get("required").and_then(Value::as_array) {
                for field in required {
                    let field = field.as_str().unwrap();
                    let field_schema = properties
                        .and_then(|properties| properties.get(field))
                        .unwrap_or_else(|| {
                            panic!("required fixture field {field} has no property schema")
                        });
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

fn trigger_matches_schema(if_node: &Value, object: &Map<String, Value>) -> bool {
    let Some(properties) = if_node["properties"].as_object() else {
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

fn apply_then(
    then_node: &Value,
    object: &mut Map<String, Value>,
    properties: &BTreeMap<String, &Value>,
    schema: &Value,
) {
    if let Some(required) = then_node["required"].as_array() {
        for field in required {
            let Some(field) = field.as_str() else {
                continue;
            };
            if !object.contains_key(field) {
                let property = properties.get(field).unwrap_or_else(|| {
                    panic!("conditional required field {field} has no property schema")
                });
                object.insert(field.to_owned(), value_for(property, schema));
            }
        }
    }
    if let Some(then_properties) = then_node["properties"].as_object() {
        for (field, constraint) in then_properties {
            if let Some(value) = constraint.get("const") {
                object.insert(field.clone(), value.clone());
            }
        }
    }
    if let Some(items) = then_node["allOf"].as_array() {
        for item in items {
            apply_then(item, object, properties, schema);
        }
    }
}

fn minimal_object(schema: &Value, branch: &Value) -> Value {
    let properties = properties_for(schema, branch);
    let required = required_for(schema, branch);
    let mut object = Map::new();
    for field in required {
        let property = properties
            .get(&field)
            .unwrap_or_else(|| panic!("required field {field} has no property schema"));
        object.insert(field, value_for(property, schema));
    }

    let conditions = schema_conditions(branch);
    for _ in 0..=conditions.len() {
        let before = object.clone();
        for condition in &conditions {
            let if_node = schema_if_node(branch, &condition.path);
            if trigger_matches_schema(if_node, &object) {
                let then_node = schema_then_node(branch, &condition.path);
                apply_then(then_node, &mut object, &properties, schema);
            }
        }
        if before == object {
            break;
        }
    }
    Value::Object(object)
}

fn sorted(values: impl IntoIterator<Item = String>) -> Vec<String> {
    let mut result: Vec<_> = values.into_iter().collect();
    result.sort();
    result
}

fn inline_properties(branch: &Value) -> BTreeMap<String, Value> {
    let mut result = BTreeMap::new();
    for inline in inline_schemas(branch) {
        if let Some(properties) = inline["properties"].as_object() {
            for (field, property) in properties {
                result.insert(field.clone(), property.clone());
            }
        }
    }
    result
}

fn schema_enums(branch: &Value) -> BTreeMap<String, Vec<String>> {
    let mut result = BTreeMap::new();
    for (field, property) in inline_properties(branch) {
        if field == "message_type" {
            continue;
        }
        if let Some(value) = property.get("const").and_then(Value::as_str) {
            result.insert(field, vec![value.to_owned()]);
        } else if let Some(values) = property.get("enum").and_then(Value::as_array) {
            result.insert(
                field,
                values
                    .iter()
                    .filter_map(Value::as_str)
                    .map(str::to_owned)
                    .collect(),
            );
        }
    }
    result
}

fn schema_trigger(if_node: &Value) -> (String, ExpectedTrigger) {
    let properties = if_node["properties"]
        .as_object()
        .unwrap_or_else(|| panic!("conditional if has no properties object"));
    assert_eq!(
        properties.len(),
        1,
        "conditional if must constrain exactly one property: {if_node}"
    );
    let (field, constraint) = properties
        .iter()
        .next()
        .unwrap_or_else(|| panic!("conditional if has no property constraint"));

    if let Some(value) = constraint.get("const") {
        return (
            field.clone(),
            ExpectedTrigger::Const(
                value
                    .as_str()
                    .unwrap_or_else(|| panic!("conditional const is not a string: {value}"))
                    .to_owned(),
            ),
        );
    }
    if let Some(values) = constraint.get("enum").and_then(Value::as_array) {
        return (
            field.clone(),
            ExpectedTrigger::Enum(
                values
                    .iter()
                    .map(|value| {
                        value
                            .as_str()
                            .unwrap_or_else(|| panic!("conditional enum value is not a string"))
                            .to_owned()
                    })
                    .collect(),
            ),
        );
    }
    match constraint.get("type").and_then(Value::as_str) {
        Some("null") => (field.clone(), ExpectedTrigger::IsNull),
        Some("string") => (field.clone(), ExpectedTrigger::IsString),
        other => panic!("unsupported conditional trigger type: {other:?}"),
    }
}

fn collect_then_constraints(
    then_node: &Value,
    required: &mut Vec<String>,
    forbidden: &mut Vec<String>,
    consts: &mut Vec<(String, String)>,
) {
    if let Some(fields) = then_node["required"].as_array() {
        required.extend(fields.iter().filter_map(Value::as_str).map(str::to_owned));
    }
    if let Some(fields) = then_node["not"]["required"].as_array() {
        forbidden.extend(fields.iter().filter_map(Value::as_str).map(str::to_owned));
    }
    if let Some(properties) = then_node["properties"].as_object() {
        for (field, property) in properties {
            if let Some(value) = property.get("const").and_then(Value::as_str) {
                consts.push((field.clone(), value.to_owned()));
            }
        }
    }
    if let Some(items) = then_node["allOf"].as_array() {
        for item in items {
            collect_then_constraints(item, required, forbidden, consts);
        }
    }
}

fn collect_schema_conditions(node: &Value, path: &str, output: &mut Vec<ExpectedCondition>) {
    if let (Some(if_node), Some(then_node)) = (node.get("if"), node.get("then")) {
        let (field, trigger) = schema_trigger(if_node);
        let mut then_required = Vec::new();
        let mut then_forbidden = Vec::new();
        let mut then_consts = Vec::new();
        collect_then_constraints(
            then_node,
            &mut then_required,
            &mut then_forbidden,
            &mut then_consts,
        );
        output.push(ExpectedCondition {
            path: path.to_owned(),
            field,
            trigger,
            then_required,
            then_forbidden,
            then_consts,
        });
    }

    if let Some(items) = node["allOf"].as_array() {
        for (index, item) in items.iter().enumerate() {
            let child_path = if path.is_empty() {
                format!("allOf/{index}")
            } else {
                format!("{path}/allOf/{index}")
            };
            collect_schema_conditions(item, &child_path, output);
        }
    }
}

fn schema_conditions(branch: &Value) -> Vec<ExpectedCondition> {
    let mut result = Vec::new();
    collect_schema_conditions(branch, "", &mut result);
    result
}

type DefRequiredExpectation = (&'static str, &'static str, &'static [&'static str]);
type DefConditionExpectation = (
    &'static str,
    &'static str,
    &'static str,
    &'static str,
    &'static [&'static str],
    &'static [&'static str],
);

/// Explicit, independently maintained projection of every reachable $defs
/// required array. JSON pointers are relative to the definition root.
const DEFS_REQUIRED_EXPECTATIONS: &[DefRequiredExpectation] = &[
    (
        "commonEnvelope",
        "",
        &[
            "schema_id",
            "schema_artifact_revision",
            "schema_version",
            "message_type",
            "message_id",
            "message_nonce",
            "audience",
            "sender_authority_ref",
            "sender_subject_ref",
            "issuer_ref",
            "subject_ref",
            "owner_authority",
            "owner_record_ref",
            "causal_order_profile_ref",
            "causal_order_coordinator_ref",
            "causal_order_domain_ref",
            "canonicalization_profile_id",
            "digest_algorithm",
            "payload_digest",
            "integrity_proof_ref",
            "channel_binding_proof_ref",
            "key_id_ref",
            "key_version",
            "signature",
            "created_at",
        ],
    ),
    (
        "ownerSnapshot",
        "",
        &[
            "owner",
            "owner_gate_ref",
            "owner_gate_generation",
            "scope_generation_ref",
            "request_high_water",
            "request_count",
            "request_set_digest",
            "owner_snapshot_attestation_ref",
            "anti_rollback_anchor_ref",
            "owner_ledger_root",
            "admission_high_water",
            "admission_count",
            "admission_set_digest",
            "request_ledger_root",
            "admission_ledger_root",
            "owner_specific_high_waters",
            "owner_snapshot_attestation_digest",
            "owner_specific_high_waters_digest",
        ],
    ),
    ("ownerSnapshot", "/allOf/0/if", &["owner"]),
    (
        "ownerSnapshot",
        "/allOf/0/then/properties/owner_specific_high_waters",
        &[
            "receipt_issue_high_water",
            "receipt_consume_high_water",
            "producer_domain_inventory_epoch_ref",
            "registry_snapshot_digest",
            "relevant_entry_set_root",
        ],
    ),
    ("ownerSnapshot", "/allOf/1/if", &["owner"]),
    (
        "ownerSnapshot",
        "/allOf/1/then/properties/owner_specific_high_waters",
        &[
            "producer_registration_high_water",
            "work_item_high_water",
            "attempt_high_water",
            "barrier_generation",
            "barrier_root",
        ],
    ),
    ("ownerSnapshot", "/allOf/2/if", &["owner"]),
    (
        "ownerSnapshot",
        "/allOf/2/then/properties/owner_specific_high_waters",
        &[
            "reservation_high_water",
            "provider_attempt_high_water",
            "provider_outcome_high_water",
        ],
    ),
    (
        "ownerAdmissionBinding",
        "",
        &[
            "owner_kind",
            "owner_admission_ref",
            "owner_entry_ref",
            "owner_ledger_ref",
            "owner_ledger_version",
            "owner_local_sequence",
            "owner_high_water",
            "owner_entry_digest",
            "owner_ledger_root",
            "owner_snapshot_ref",
            "owner_snapshot_digest",
            "owner_snapshot_attestation_ref",
            "owner_snapshot_attestation_digest",
            "operation_digest",
            "scope_binding_digest",
            "coc_participant_intent_ref",
            "owner_snapshot_membership_proof_ref",
            "owner_snapshot_membership_proof_digest",
        ],
    ),
    (
        "ownerLocalAdmissionMember",
        "",
        &[
            "member_kind",
            "owner_kind",
            "owner_admission_ref",
            "owner_entry_ref",
            "owner_entry_kind",
            "owner_ledger_ref",
            "owner_ledger_version",
            "owner_local_sequence",
            "owner_high_water",
            "owner_entry_digest",
            "owner_ledger_root",
            "owner_snapshot_ref",
            "owner_snapshot_digest",
            "owner_snapshot_attestation_ref",
            "owner_snapshot_attestation_digest",
            "operation_identity_ref",
            "operation_digest",
            "request_digest",
            "scope_binding_digest",
            "admission_state",
            "effect_boundary",
            "coc_participant_intent_ref",
            "coc_absence_reason",
            "owner_snapshot_membership_proof_ref",
            "owner_snapshot_membership_proof_digest",
        ],
    ),
    (
        "ownerSnapshotRoot",
        "",
        &[
            "owner_snapshot_ref",
            "owner_snapshot_digest",
            "owner_snapshot_attestation_ref",
            "owner_snapshot_attestation_digest",
            "owner_gate_generation",
            "scope_generation_ref",
            "request_high_water",
            "admission_high_water",
            "request_ledger_root",
            "admission_ledger_root",
            "owner_ledger_root",
            "anti_rollback_anchor_ref",
            "owner_specific_high_waters_digest",
        ],
    ),
    ("ownerSnapshotRoots", "", &["I", "D", "C"]),
    (
        "cocParticipantMember",
        "",
        &[
            "participant_intent_ref",
            "transaction_ref",
            "request_digest",
            "owner_boundary_ref",
            "policy_domain_ref",
            "participant_tuple_digest",
            "participant_owner",
            "member_kind",
            "owner_admission_bindings",
        ],
    ),
    (
        "ownerSpecificHighWatersI",
        "",
        &[
            "receipt_issue_high_water",
            "receipt_consume_high_water",
            "permission_epoch",
            "producer_domain_inventory_epoch_ref",
            "registry_snapshot_digest",
            "relevant_entry_set_root",
        ],
    ),
    (
        "ownerSpecificHighWatersD",
        "",
        &[
            "producer_registration_high_water",
            "work_item_high_water",
            "attempt_high_water",
            "barrier_generation",
            "barrier_root",
            "forget_fence_generation_high_water",
            "dependency_closure_cursor",
            "dependency_closure_root",
        ],
    ),
    (
        "ownerSpecificHighWatersC",
        "",
        &[
            "reservation_high_water",
            "provider_attempt_high_water",
            "provider_outcome_high_water",
            "provider_idempotency_namespace_ref",
            "final_request_boundary_generation",
        ],
    ),
];

/// Explicit ownerSnapshot conditional projection.
/// Trigger representation is "const:<value>".
const DEFS_CONDITION_EXPECTATIONS: &[DefConditionExpectation] = &[
    (
        "ownerSnapshot",
        "/allOf/0",
        "owner",
        "const:I",
        &[
            "owner_specific_high_waters.receipt_issue_high_water",
            "owner_specific_high_waters.receipt_consume_high_water",
            "owner_specific_high_waters.producer_domain_inventory_epoch_ref",
            "owner_specific_high_waters.registry_snapshot_digest",
            "owner_specific_high_waters.relevant_entry_set_root",
        ],
        &[],
    ),
    (
        "ownerSnapshot",
        "/allOf/1",
        "owner",
        "const:D",
        &[
            "owner_specific_high_waters.producer_registration_high_water",
            "owner_specific_high_waters.work_item_high_water",
            "owner_specific_high_waters.attempt_high_water",
            "owner_specific_high_waters.barrier_generation",
            "owner_specific_high_waters.barrier_root",
        ],
        &[],
    ),
    (
        "ownerSnapshot",
        "/allOf/2",
        "owner",
        "const:C",
        &[
            "owner_specific_high_waters.reservation_high_water",
            "owner_specific_high_waters.provider_attempt_high_water",
            "owner_specific_high_waters.provider_outcome_high_water",
        ],
        &[],
    ),
];

#[derive(Clone, Debug, Eq, PartialEq)]
struct ActualDefCondition {
    field: String,
    trigger: String,
    then_required: BTreeSet<String>,
    then_forbidden: BTreeSet<String>,
}

fn json_pointer_child(parent: &str, child: &str) -> String {
    let escaped = child.replace('~', "~0").replace('/', "~1");
    format!("{parent}/{escaped}")
}

/// Collect every $ref below a node, including references inside properties,
/// arrays, conditionals and arbitrary nested objects.
fn collect_refs_deep(node: &Value, output: &mut BTreeSet<String>) {
    match node {
        Value::Object(object) => {
            if let Some(reference) = object.get("$ref").and_then(Value::as_str) {
                output.insert(reference.to_owned());
            }
            for value in object.values() {
                collect_refs_deep(value, output);
            }
        }
        Value::Array(items) => {
            for item in items {
                collect_refs_deep(item, output);
            }
        }
        _ => {}
    }
}

/// Resolve the transitive local-$ref closure reachable from oneOf.
/// A definition is expanded only once, so cyclic references terminate.
fn reachable_defs(schema: &Value) -> BTreeSet<String> {
    let defs = definitions(schema);
    let mut reachable = BTreeSet::new();
    let mut pending = BTreeSet::new();

    let mut initial_refs = BTreeSet::new();
    for branch in branches(schema) {
        collect_refs_deep(branch, &mut initial_refs);
    }
    pending.extend(initial_refs);

    while let Some(reference) = pending.pop_first() {
        let name = reference
            .strip_prefix("#/$defs/")
            .unwrap_or_else(|| panic!("unsupported or non-local schema reference: {reference:?}"));

        assert!(
            !name.is_empty() && !name.contains('/'),
            "invalid local $defs reference: {reference:?}"
        );

        if !reachable.insert(name.to_owned()) {
            continue;
        }

        let definition = defs.get(name).unwrap_or_else(|| {
            panic!("unresolved $ref {reference:?}; missing $defs definition {name:?}")
        });

        let mut nested_refs = BTreeSet::new();
        collect_refs_deep(definition, &mut nested_refs);
        pending.extend(nested_refs);
    }

    reachable
}

/// Collect required arrays at every depth, retaining their definition-local
/// JSON pointers. This deliberately traverses all keywords and properties.
fn collect_def_required(
    node: &Value,
    pointer: &str,
    output: &mut BTreeMap<String, BTreeSet<String>>,
) {
    if let Some(fields) = node.get("required").and_then(Value::as_array) {
        let entry = output.entry(pointer.to_owned()).or_default();
        for field in fields {
            let field = field.as_str().unwrap_or_else(|| {
                panic!("non-string required field at definition pointer {pointer:?}")
            });
            entry.insert(field.to_owned());
        }
    }

    match node {
        Value::Object(object) => {
            for (key, value) in object {
                let child_pointer = json_pointer_child(pointer, key);
                collect_def_required(value, &child_pointer, output);
            }
        }
        Value::Array(items) => {
            for (index, item) in items.iter().enumerate() {
                let child_pointer = json_pointer_child(pointer, &index.to_string());
                collect_def_required(item, &child_pointer, output);
            }
        }
        _ => {}
    }
}

/// Collect required fields below a conditional then-node. Property nesting
/// becomes dotted field paths, e.g. owner_specific_high_waters.inventory_epoch_ref.
fn collect_nested_then_required(
    node: &Value,
    property_prefix: &str,
    output: &mut BTreeSet<String>,
) {
    if let Some(fields) = node.get("required").and_then(Value::as_array) {
        for field in fields {
            let field = field
                .as_str()
                .unwrap_or_else(|| panic!("non-string conditional required field: {field}"));
            let qualified = if property_prefix.is_empty() {
                field.to_owned()
            } else {
                format!("{property_prefix}.{field}")
            };
            output.insert(qualified);
        }
    }

    if let Some(properties) = node.get("properties").and_then(Value::as_object) {
        for (field, property) in properties {
            let prefix = if property_prefix.is_empty() {
                field.clone()
            } else {
                format!("{property_prefix}.{field}")
            };
            collect_nested_then_required(property, &prefix, output);
        }
    }

    if let Some(items) = node.get("allOf").and_then(Value::as_array) {
        for item in items {
            collect_nested_then_required(item, property_prefix, output);
        }
    }
}

/// Collect forbidden fields below a conditional then-node.
fn collect_nested_then_forbidden(
    node: &Value,
    property_prefix: &str,
    output: &mut BTreeSet<String>,
) {
    if let Some(fields) = node
        .get("not")
        .and_then(|not_node| not_node.get("required"))
        .and_then(Value::as_array)
    {
        for field in fields {
            let field = field
                .as_str()
                .unwrap_or_else(|| panic!("non-string conditional forbidden field: {field}"));
            let qualified = if property_prefix.is_empty() {
                field.to_owned()
            } else {
                format!("{property_prefix}.{field}")
            };
            output.insert(qualified);
        }
    }

    if let Some(properties) = node.get("properties").and_then(Value::as_object) {
        for (field, property) in properties {
            let prefix = if property_prefix.is_empty() {
                field.clone()
            } else {
                format!("{property_prefix}.{field}")
            };
            collect_nested_then_forbidden(property, &prefix, output);
        }
    }

    if let Some(items) = node.get("allOf").and_then(Value::as_array) {
        for item in items {
            collect_nested_then_forbidden(item, property_prefix, output);
        }
    }
}

fn actual_def_trigger(if_node: &Value, def_name: &str, pointer: &str) -> (String, String) {
    let properties = if_node
        .get("properties")
        .and_then(Value::as_object)
        .unwrap_or_else(|| {
            panic!("$defs {def_name} {pointer}: conditional if has no properties object")
        });

    assert_eq!(
        properties.len(),
        1,
        "$defs {def_name} {pointer}: expected exactly one trigger property, got {:?}",
        properties.keys().collect::<Vec<_>>()
    );

    let (field, constraint) = properties.iter().next().unwrap();

    let trigger = if let Some(value) = constraint.get("const") {
        let value = value.as_str().unwrap_or_else(|| {
            panic!("$defs {def_name} {pointer}: trigger const is not a string: {value}")
        });
        format!("const:{value}")
    } else if let Some(values) = constraint.get("enum").and_then(Value::as_array) {
        let values: Vec<&str> = values
            .iter()
            .map(|value| {
                value.as_str().unwrap_or_else(|| {
                    panic!("$defs {def_name} {pointer}: trigger enum contains non-string value")
                })
            })
            .collect();
        format!("enum:{}", values.join(","))
    } else {
        match constraint.get("type").and_then(Value::as_str) {
            Some("null") => "is-null".to_owned(),
            Some("string") => "is-string".to_owned(),
            other => panic!("$defs {def_name} {pointer}: unsupported trigger type {other:?}"),
        }
    };

    (field.clone(), trigger)
}

/// Recursively collect every if/then pair and preserve its definition-local
/// JSON pointer.
fn collect_def_conditions(
    node: &Value,
    pointer: &str,
    def_name: &str,
    output: &mut BTreeMap<String, ActualDefCondition>,
) {
    if let (Some(if_node), Some(then_node)) = (node.get("if"), node.get("then")) {
        let (field, trigger) = actual_def_trigger(if_node, def_name, pointer);
        let mut then_required = BTreeSet::new();
        let mut then_forbidden = BTreeSet::new();

        collect_nested_then_required(then_node, "", &mut then_required);
        collect_nested_then_forbidden(then_node, "", &mut then_forbidden);

        output.insert(
            pointer.to_owned(),
            ActualDefCondition {
                field,
                trigger,
                then_required,
                then_forbidden,
            },
        );
    }

    match node {
        Value::Object(object) => {
            for (key, value) in object {
                let child_pointer = json_pointer_child(pointer, key);
                collect_def_conditions(value, &child_pointer, def_name, output);
            }
        }
        Value::Array(items) => {
            for (index, item) in items.iter().enumerate() {
                let child_pointer = json_pointer_child(pointer, &index.to_string());
                collect_def_conditions(item, &child_pointer, def_name, output);
            }
        }
        _ => {}
    }
}

fn string_set(values: &[&str]) -> BTreeSet<String> {
    values.iter().map(|value| (*value).to_owned()).collect()
}

fn assert_def_field_set(
    def_name: &str,
    pointer: &str,
    expected: &BTreeSet<String>,
    actual: &BTreeSet<String>,
) {
    let missing: Vec<&String> = expected.difference(actual).collect();
    let extra: Vec<&String> = actual.difference(expected).collect();

    assert!(
        missing.is_empty() && extra.is_empty(),
        "$defs {def_name} {pointer}: required fields differ; missing={missing:?}; extra={extra:?}"
    );
}

fn assert_def_condition_fields(
    def_name: &str,
    pointer: &str,
    label: &str,
    expected: &BTreeSet<String>,
    actual: &BTreeSet<String>,
) {
    let missing: Vec<&String> = expected.difference(actual).collect();
    let extra: Vec<&String> = actual.difference(expected).collect();

    assert!(
        missing.is_empty() && extra.is_empty(),
        "$defs {def_name} {pointer}: conditional {label} differs; missing={missing:?}; extra={extra:?}"
    );
}

fn all_table_fields() -> BTreeSet<String> {
    let mut fields = BTreeSet::new();

    for spec in specs::BRANCHES {
        fields.extend(
            spec.envelope_required
                .iter()
                .map(|field| (*field).to_owned()),
        );
        fields.extend(spec.branch_required.iter().map(|field| (*field).to_owned()));
        fields.extend(spec.declared.iter().map(|field| (*field).to_owned()));

        for condition in spec.conditions {
            fields.insert(condition.field.to_owned());
            fields.extend(
                condition
                    .then_required
                    .iter()
                    .map(|field| (*field).to_owned()),
            );
            fields.extend(
                condition
                    .then_forbidden
                    .iter()
                    .map(|field| (*field).to_owned()),
            );
            fields.extend(
                condition
                    .then_consts
                    .iter()
                    .map(|(field, _)| (*field).to_owned()),
            );
        }
    }

    fields
}

fn table_conditions(spec: &specs::BranchSpec) -> Vec<ExpectedCondition> {
    spec.conditions
        .iter()
        .map(|condition| ExpectedCondition {
            path: condition.path.to_owned(),
            field: condition.field.to_owned(),
            trigger: match condition.trigger {
                Trigger::Const(value) => ExpectedTrigger::Const(value.to_owned()),
                Trigger::Enum(values) => {
                    ExpectedTrigger::Enum(values.iter().map(|value| (*value).to_owned()).collect())
                }
                Trigger::IsNull => ExpectedTrigger::IsNull,
                Trigger::IsString => ExpectedTrigger::IsString,
            },
            then_required: condition
                .then_required
                .iter()
                .map(|field| (*field).to_owned())
                .collect(),
            then_forbidden: condition
                .then_forbidden
                .iter()
                .map(|field| (*field).to_owned())
                .collect(),
            then_consts: condition
                .then_consts
                .iter()
                .map(|(field, value)| ((*field).to_owned(), (*value).to_owned()))
                .collect(),
        })
        .collect()
}

fn schema_if_node<'a>(branch: &'a Value, path: &str) -> &'a Value {
    let node = schema_node_at_path(branch, path);
    node.get("if")
        .unwrap_or_else(|| panic!("schema conditional path {path:?} has no if node"))
}

fn schema_then_node<'a>(branch: &'a Value, path: &str) -> &'a Value {
    let node = schema_node_at_path(branch, path);
    node.get("then")
        .unwrap_or_else(|| panic!("schema conditional path {path:?} has no then node"))
}

fn schema_node_at_path<'a>(branch: &'a Value, path: &str) -> &'a Value {
    let mut node = branch;
    if path.is_empty() {
        return node;
    }
    let segments: Vec<&str> = path.split('/').collect();
    let mut cursor = 0;
    while cursor < segments.len() {
        let keyword = segments[cursor];
        let index = segments
            .get(cursor + 1)
            .unwrap_or_else(|| panic!("schema path {path:?} ends after {keyword:?}"));
        assert_eq!(
            keyword, "allOf",
            "unsupported schema path segment {keyword:?} in {path:?}"
        );
        let index: usize = index
            .parse()
            .unwrap_or_else(|error| panic!("invalid index {index:?} in {path:?}: {error}"));
        node = node["allOf"]
            .get(index)
            .unwrap_or_else(|| panic!("schema path {path:?} does not resolve"));
        cursor += 2;
    }
    node
}

fn error_for_missing(
    result: Result<&'static specs::BranchSpec, Unified1217Error>,
    message_type: &str,
    field: &str,
) {
    match result {
        Err(Unified1217Error::MissingRequiredField {
            message_type: actual_message_type,
            field: actual_field,
        }) => {
            assert_eq!(actual_message_type, message_type);
            assert_eq!(actual_field, field);
        }
        other => panic!(
            "expected MissingRequiredField {{ message_type: {message_type:?}, field: {field:?} }}, got {other:?}"
        ),
    }
}

#[test]
fn generated_table_matches_schema_for_all_branches() {
    let schema = schema();
    let schema_types: BTreeSet<String> =
        branches(&schema).iter().map(schema_message_type).collect();
    let table_types: BTreeSet<String> = specs::BRANCHES
        .iter()
        .map(|spec| spec.message_type.to_owned())
        .collect();
    assert_eq!(
        schema_types.difference(&table_types).collect::<Vec<_>>(),
        Vec::<&String>::new(),
        "schema-only message_type values"
    );
    assert_eq!(
        table_types.difference(&schema_types).collect::<Vec<_>>(),
        Vec::<&String>::new(),
        "table-only message_type values"
    );
    assert_eq!(schema_types.len(), 11);
    assert_eq!(specs::BRANCHES.len(), 11);

    let common_required: Vec<String> = definitions(&schema)["commonEnvelope"]["required"]
        .as_array()
        .unwrap_or_else(|| panic!("commonEnvelope.required is not an array"))
        .iter()
        .map(|value| {
            value
                .as_str()
                .unwrap_or_else(|| panic!("non-string common required field"))
                .to_owned()
        })
        .collect();

    for branch in branches(&schema) {
        let message_type = schema_message_type(branch);
        let spec = specs::BRANCHES
            .iter()
            .find(|spec| spec.message_type == message_type)
            .unwrap_or_else(|| panic!("no generated spec for {message_type}"));

        assert_eq!(
            spec.envelope_required
                .iter()
                .map(|field| (*field).to_owned())
                .collect::<Vec<_>>(),
            common_required,
            "{message_type}: envelope_required differs, including order"
        );

        let mut schema_branch_required = BTreeSet::new();
        for inline in inline_schemas(branch) {
            collect_required(inline, &mut schema_branch_required);
        }
        let table_branch_required: BTreeSet<String> = spec
            .branch_required
            .iter()
            .map(|field| (*field).to_owned())
            .collect();
        assert_eq!(
            sorted(schema_branch_required),
            sorted(table_branch_required),
            "{message_type}: branch_required differs"
        );

        let mut schema_declared: BTreeSet<String> =
            common_properties(&schema).keys().cloned().collect();
        for inline in inline_schemas(branch) {
            if let Some(properties) = inline["properties"].as_object() {
                schema_declared.extend(properties.keys().cloned());
            }
        }
        let table_declared: BTreeSet<String> = spec
            .declared
            .iter()
            .map(|field| (*field).to_owned())
            .collect();
        assert_eq!(
            sorted(schema_declared),
            sorted(table_declared),
            "{message_type}: declared differs"
        );

        let expected_enums = schema_enums(branch);
        let actual_enums: BTreeMap<String, Vec<String>> = spec
            .enums
            .iter()
            .map(|(field, allowed)| {
                (
                    (*field).to_owned(),
                    allowed.iter().map(|value| (*value).to_owned()).collect(),
                )
            })
            .collect();
        assert_eq!(expected_enums, actual_enums, "{message_type}: enums differ");

        let expected_conditions = schema_conditions(branch);
        let actual_conditions = table_conditions(spec);
        assert_eq!(
            actual_conditions, expected_conditions,
            "{message_type}: conditionals differ in path, content, order, or multiplicity\n\
             table: {actual_conditions:#?}\n\
             schema: {expected_conditions:#?}"
        );
    }

    let expected_paths = [
        (7, vec!["allOf/2"]),
        (8, vec!["allOf/2", "allOf/3"]),
        (
            10,
            vec![
                "allOf/1/allOf/0",
                "allOf/1/allOf/1",
                "allOf/1/allOf/2",
                "allOf/1/allOf/3",
                "allOf/2",
                "allOf/3",
                "allOf/4",
                "allOf/5",
                "allOf/6",
                "allOf/7",
                "allOf/8",
                "allOf/9",
            ],
        ),
    ];
    for (index, expected) in expected_paths {
        let actual: Vec<String> = schema_conditions(&branches(&schema)[index])
            .into_iter()
            .map(|condition| condition.path)
            .collect();
        assert_eq!(
            actual,
            expected.into_iter().map(str::to_owned).collect::<Vec<_>>(),
            "unexpected conditional paths in /oneOf/{index}"
        );
    }
    for (index, branch) in branches(&schema).iter().enumerate() {
        if ![7, 8, 10].contains(&index) {
            assert!(
                schema_conditions(branch).is_empty(),
                "/oneOf/{index} unexpectedly contains conditionals"
            );
        }
    }
}

#[test]
fn minimum_schema_fixtures_validate_and_report_all_conditionals() {
    let schema = schema();
    for branch in branches(&schema) {
        let message_type = schema_message_type(branch);
        let fixture = minimal_object(&schema, branch);
        let expected_conditions = schema_conditions(branch).len();
        let report = validate_unified_1_2_17_envelope_report(&fixture).unwrap_or_else(|error| {
            panic!("{message_type}: generated minimum fixture rejected: {error}; fixture={fixture}")
        });
        assert_eq!(report.spec.message_type, message_type);
        assert_eq!(
            report.conditionals_total, expected_conditions,
            "{message_type}"
        );
        assert_eq!(
            report.conditionals_evaluated, expected_conditions,
            "{message_type}"
        );
    }
}

#[test]
fn discriminator_only_payload_fails_on_first_envelope_requirement() {
    let schema = schema();
    let required = definitions(&schema)["commonEnvelope"]["required"]
        .as_array()
        .unwrap_or_else(|| panic!("commonEnvelope.required missing"));
    assert_eq!(required.first().and_then(Value::as_str), Some("schema_id"));
    for spec in specs::BRANCHES {
        let fixture = json!({"message_type": spec.message_type});
        error_for_missing(
            validate_unified_1_2_17_envelope(&fixture),
            spec.message_type,
            spec.envelope_required[0],
        );
    }
}

#[test]
fn deleting_payload_digest_fails_for_every_branch() {
    let schema = schema();
    for branch in branches(&schema) {
        let message_type = schema_message_type(branch);
        let mut fixture = minimal_object(&schema, branch);
        fixture
            .as_object_mut()
            .expect("fixture object")
            .remove("payload_digest");
        let spec = specs::BRANCHES
            .iter()
            .find(|spec| spec.message_type == message_type)
            .unwrap_or_else(|| panic!("no generated spec for {message_type}"));
        let field = spec
            .envelope_required
            .iter()
            .find(|field| **field == "payload_digest")
            .copied()
            .unwrap_or_else(|| panic!("{message_type}: payload_digest absent from envelope table"));
        error_for_missing(
            validate_unified_1_2_17_envelope(&fixture),
            spec.message_type,
            field,
        );
    }
}

#[test]
fn deleting_each_required_field_fails_for_every_branch() {
    let schema = schema();
    for branch in branches(&schema) {
        let message_type = schema_message_type(branch);
        let spec = specs::BRANCHES
            .iter()
            .find(|spec| spec.message_type == message_type)
            .unwrap_or_else(|| panic!("no generated spec for {message_type}"));
        let required = required_for(&schema, branch);
        for field in required {
            let mut fixture = minimal_object(&schema, branch);
            fixture
                .as_object_mut()
                .expect("fixture object")
                .remove(&field);
            if field == "message_type" {
                assert_eq!(
                    validate_unified_1_2_17_envelope(&fixture),
                    Err(Unified1217Error::MissingDiscriminator),
                    "{message_type}: deleting discriminator"
                );
            } else {
                let expected_field = spec
                    .envelope_required
                    .iter()
                    .chain(spec.branch_required.iter())
                    .chain(
                        spec.conditions
                            .iter()
                            .flat_map(|condition| condition.then_required.iter()),
                    )
                    .find(|candidate| **candidate == field)
                    .copied()
                    .unwrap_or_else(|| {
                        panic!("{message_type}: required field {field} absent from table")
                    });
                error_for_missing(
                    validate_unified_1_2_17_envelope(&fixture),
                    spec.message_type,
                    expected_field,
                );
            }
        }
    }
}

#[test]
fn undeclared_field_is_rejected() {
    let schema = schema();
    for branch in branches(&schema) {
        let message_type = schema_message_type(branch);
        let mut fixture = minimal_object(&schema, branch);
        fixture
            .as_object_mut()
            .expect("fixture object")
            .insert("zz_undeclared_probe".to_owned(), json!("x"));
        assert_eq!(
            validate_unified_1_2_17_envelope(&fixture),
            Err(Unified1217Error::UndeclaredField {
                field: "zz_undeclared_probe".to_owned()
            }),
            "{message_type}"
        );
    }
}

#[test]
fn discriminator_errors_are_distinct_and_non_panicking() {
    assert_eq!(
        validate_unified_1_2_17_envelope(&json!({})),
        Err(Unified1217Error::MissingDiscriminator)
    );
    assert_eq!(
        validate_unified_1_2_17_envelope(&json!({"message_type": 7})),
        Err(Unified1217Error::DiscriminatorNotString)
    );
    assert_eq!(
        validate_unified_1_2_17_envelope(&json!({"message_type": "UNKNOWN"})),
        Err(Unified1217Error::UnknownDiscriminator("UNKNOWN".to_owned()))
    );
    assert_eq!(
        validate_unified_1_2_17_envelope(&json!(null)),
        Err(Unified1217Error::RootNotObject)
    );
}

#[test]
fn one_of_three_release_type_enum_is_enforced() {
    let schema = schema();
    let branch = &branches(&schema)[3];
    let mut fixture = minimal_object(&schema, branch);
    fixture["release_type"] = json!("NOT_THE_RELEASE_TYPE");
    assert!(matches!(
        validate_unified_1_2_17_envelope(&fixture),
        Err(Unified1217Error::EnumMismatch {
            field: "release_type",
            ..
        })
    ));
}

#[test]
fn one_of_ten_owner_authority_const_is_enforced() {
    let schema = schema();
    let branch = &branches(&schema)[10];
    let mut fixture = minimal_object(&schema, branch);
    fixture["owner_authority"] = json!("I");
    assert!(matches!(
        validate_unified_1_2_17_envelope(&fixture),
        Err(Unified1217Error::ConstMismatch {
            field: "owner_authority",
            expected: "C",
            ..
        })
    ));
}

#[test]
fn one_of_ten_origin_received_at_is_required() {
    let schema = schema();
    let branch = &branches(&schema)[10];
    let mut fixture = minimal_object(&schema, branch);
    fixture
        .as_object_mut()
        .expect("fixture object")
        .remove("origin_received_at");
    error_for_missing(
        validate_unified_1_2_17_envelope(&fixture),
        &schema_message_type(branch),
        "origin_received_at",
    );
}

#[test]
fn one_of_ten_not_invoked_forbids_provider_receipt() {
    let schema = schema();
    let branch = &branches(&schema)[10];
    let mut fixture = minimal_object(&schema, branch);
    fixture["provider_outcome"] = json!("NOT_INVOKED");
    fixture["not_invoked_proof_ref"] = json!("x");
    fixture["provider_receipt_ref"] = json!("x");
    assert_eq!(
        validate_unified_1_2_17_envelope(&fixture),
        Err(Unified1217Error::ForbiddenFieldPresent {
            field: "provider_receipt_ref"
        })
    );
}

#[test]
fn branch_eight_committed_requires_publication_receipt() {
    let schema = schema();
    let branch = &branches(&schema)[8];
    let mut fixture = minimal_object(&schema, branch);
    fixture["storage_resolution_outcome"] = json!("COMMITTED");
    fixture
        .as_object_mut()
        .expect("fixture object")
        .remove("publication_receipt_ref");
    let message_type = schema_message_type(branch);
    let spec = specs::BRANCHES
        .iter()
        .find(|spec| spec.message_type == message_type)
        .unwrap_or_else(|| panic!("no generated spec for {message_type}"));
    let field = spec
        .conditions
        .iter()
        .flat_map(|condition| condition.then_required.iter())
        .find(|field| **field == "publication_receipt_ref")
        .copied()
        .unwrap_or_else(|| panic!("publication_receipt_ref absent from conditional table"));
    error_for_missing(
        validate_unified_1_2_17_envelope(&fixture),
        spec.message_type,
        field,
    );
}

#[test]
fn branch_eight_committed_forbids_non_publication_proof() {
    let schema = schema();
    let branch = &branches(&schema)[8];
    let mut fixture = minimal_object(&schema, branch);
    fixture["storage_resolution_outcome"] = json!("COMMITTED");
    fixture["publication_receipt_ref"] = json!("x");
    fixture["non_publication_proof_ref"] = json!("x");
    assert_eq!(
        validate_unified_1_2_17_envelope(&fixture),
        Err(Unified1217Error::ForbiddenFieldPresent {
            field: "non_publication_proof_ref"
        })
    );
}

#[test]
fn branch_seven_commit_won_requires_receipt_consumption_proof() {
    let schema = schema();
    let branch = &branches(&schema)[7];
    let mut fixture = minimal_object(&schema, branch);
    fixture["i_terminal_outcome"] = json!("COMMIT_WON");
    fixture
        .as_object_mut()
        .expect("fixture object")
        .remove("receipt_consumption_proof_ref");
    let message_type = schema_message_type(branch);
    let spec = specs::BRANCHES
        .iter()
        .find(|spec| spec.message_type == message_type)
        .unwrap_or_else(|| panic!("no generated spec for {message_type}"));
    let field = spec
        .conditions
        .iter()
        .flat_map(|condition| condition.then_required.iter())
        .find(|field| **field == "receipt_consumption_proof_ref")
        .copied()
        .unwrap_or_else(|| panic!("receipt_consumption_proof_ref absent from conditional table"));
    error_for_missing(
        validate_unified_1_2_17_envelope(&fixture),
        spec.message_type,
        field,
    );
}

#[test]
fn every_schema_ref_is_local_and_resolves() {
    let schema = schema();
    let definitions = definitions(&schema);
    let mut references = Vec::new();
    collect_refs(&schema, &mut references);
    assert!(!references.is_empty(), "schema contains no $ref values");
    for reference in &references {
        assert!(
            reference.starts_with("#/$defs/"),
            "non-local or non-$defs reference: {reference:?}"
        );
        let name = &reference["#/$defs/".len()..];
        assert!(
            definitions.contains_key(name),
            "unresolved schema ref {reference:?}; definition name {name:?}"
        );
    }
    assert!(
        references
            .iter()
            .filter(|reference| reference.as_str() == "#/$defs/commonEnvelope")
            .count()
            >= 11,
        "commonEnvelope reference count is below 11"
    );
    assert!(
        references.len() >= 11,
        "total schema reference count is below 11"
    );

    for (index, branch) in branches(&schema).iter().enumerate() {
        assert_eq!(
            branch["allOf"][0],
            json!({"$ref": "#/$defs/commonEnvelope"}),
            "{} does not reference commonEnvelope at allOf[0]",
            schema_message_type(branch)
        );
        assert!(index < 11, "unexpected branch index {index}");
    }
}

#[test]
fn reachable_defs_required_and_conditions_match_explicit_projection() {
    let schema = schema();
    let defs = definitions(&schema);
    let reachable = reachable_defs(&schema);

    let expected_defs: BTreeSet<String> = [
        "commonEnvelope",
        "opaqueRef",
        "sha256",
        "ownerSnapshot",
        "ownerAdmissionBinding",
        "ownerLocalAdmissionMember",
        "ownerSnapshotRoot",
        "ownerSnapshotRoots",
        "cocParticipantMember",
        "ownerSpecificHighWatersI",
        "ownerSpecificHighWatersD",
        "ownerSpecificHighWatersC",
    ]
    .into_iter()
    .map(str::to_owned)
    .collect();

    assert_eq!(
        reachable,
        expected_defs,
        "reachable $defs closure differs; missing={:?}; extra={:?}",
        expected_defs.difference(&reachable).collect::<Vec<_>>(),
        reachable.difference(&expected_defs).collect::<Vec<_>>()
    );

    let mut actual_required_by_def = BTreeMap::new();
    let mut actual_conditions_by_def = BTreeMap::new();

    for def_name in &reachable {
        let definition = defs.get(def_name).unwrap_or_else(|| {
            panic!("reachable $defs definition {def_name:?} cannot be resolved")
        });

        let mut required = BTreeMap::new();
        collect_def_required(definition, "", &mut required);
        actual_required_by_def.insert(def_name.clone(), required);

        let mut conditions = BTreeMap::new();
        collect_def_conditions(definition, "", def_name, &mut conditions);
        actual_conditions_by_def.insert(def_name.clone(), conditions);
    }

    let mut expected_required_by_def: BTreeMap<String, BTreeMap<String, BTreeSet<String>>> =
        BTreeMap::new();

    for (def_name, pointer, fields) in DEFS_REQUIRED_EXPECTATIONS {
        let entry = expected_required_by_def
            .entry((*def_name).to_owned())
            .or_default()
            .entry((*pointer).to_owned())
            .or_default();

        for field in *fields {
            assert!(
                entry.insert((*field).to_owned()),
                "duplicate explicit required field in $defs {def_name} {pointer}: {field}"
            );
        }
    }

    for def_name in &reachable {
        let expected = expected_required_by_def
            .get(def_name)
            .cloned()
            .unwrap_or_default();
        let actual = actual_required_by_def
            .get(def_name)
            .cloned()
            .unwrap_or_default();

        let pointers: BTreeSet<String> = expected.keys().chain(actual.keys()).cloned().collect();

        for pointer in pointers {
            let expected_fields = expected.get(&pointer).cloned().unwrap_or_default();
            let actual_fields = actual.get(&pointer).cloned().unwrap_or_default();

            assert_def_field_set(def_name, &pointer, &expected_fields, &actual_fields);
        }
    }

    let mut expected_conditions_by_def: BTreeMap<String, BTreeMap<String, ActualDefCondition>> =
        BTreeMap::new();

    for (def_name, pointer, field, trigger, required, forbidden) in DEFS_CONDITION_EXPECTATIONS {
        let condition = ActualDefCondition {
            field: (*field).to_owned(),
            trigger: (*trigger).to_owned(),
            then_required: string_set(required),
            then_forbidden: string_set(forbidden),
        };

        let previous = expected_conditions_by_def
            .entry((*def_name).to_owned())
            .or_default()
            .insert((*pointer).to_owned(), condition);

        assert!(
            previous.is_none(),
            "duplicate explicit condition in $defs {def_name} {pointer}"
        );
    }

    for def_name in &reachable {
        let expected = expected_conditions_by_def
            .get(def_name)
            .cloned()
            .unwrap_or_default();
        let actual = actual_conditions_by_def
            .get(def_name)
            .cloned()
            .unwrap_or_default();

        let pointers: BTreeSet<String> = expected.keys().chain(actual.keys()).cloned().collect();

        for pointer in pointers {
            let expected_condition = expected.get(&pointer);
            let actual_condition = actual.get(&pointer);

            match (expected_condition, actual_condition) {
                (Some(expected), Some(actual)) => {
                    assert_eq!(
                        expected.field, actual.field,
                        "$defs {def_name} {pointer}: conditional trigger field differs; expected {:?}, actual {:?}",
                        expected.field, actual.field
                    );
                    assert_eq!(
                        expected.trigger, actual.trigger,
                        "$defs {def_name} {pointer}: conditional trigger differs; expected {:?}, actual {:?}",
                        expected.trigger, actual.trigger
                    );

                    assert_def_condition_fields(
                        def_name,
                        &pointer,
                        "then_required",
                        &expected.then_required,
                        &actual.then_required,
                    );

                    assert_def_condition_fields(
                        def_name,
                        &pointer,
                        "then_forbidden",
                        &expected.then_forbidden,
                        &actual.then_forbidden,
                    );
                }
                (Some(_), None) => {
                    panic!("$defs {def_name} {pointer}: expected conditional is missing");
                }
                (None, Some(actual)) => {
                    panic!(
                        "$defs {def_name} {pointer}: unexpected conditional; field={:?}, trigger={:?}, then_required={:?}, then_forbidden={:?}",
                        actual.field,
                        actual.trigger,
                        actual.then_required,
                        actual.then_forbidden
                    );
                }
                (None, None) => unreachable!(),
            }
        }
    }
}

#[test]
fn generated_table_explicitly_does_not_cover_nested_defs_fields() {
    let table_fields = all_table_fields();

    // These are the 37 required-field names that exist in reachable $defs
    // but do not exist anywhere in the generated top-level BranchSpec table.
    const NESTED_ONLY_FIELDS: &[&str] = &[
        "admission_count",
        "admission_high_water",
        "admission_state",
        "attempt_high_water",
        "barrier_generation",
        "barrier_root",
        "dependency_closure_cursor",
        "dependency_closure_root",
        "effect_boundary",
        "final_request_boundary_generation",
        "forget_fence_generation_high_water",
        "member_kind",
        "operation_digest",
        "operation_identity_ref",
        "owner",
        "owner_admission_bindings",
        "owner_entry_digest",
        "owner_entry_kind",
        "owner_entry_ref",
        "owner_snapshot_membership_proof_digest",
        "owner_snapshot_membership_proof_ref",
        "participant_owner",
        "permission_epoch",
        "producer_domain_inventory_epoch_ref",
        "producer_registration_high_water",
        "provider_attempt_high_water",
        "provider_idempotency_namespace_ref",
        "provider_outcome_high_water",
        "receipt_consume_high_water",
        "receipt_issue_high_water",
        "registry_snapshot_digest",
        "relevant_entry_set_root",
        "request_count",
        "request_high_water",
        "reservation_high_water",
        "scope_binding_digest",
        "work_item_high_water",
    ];

    assert_eq!(
        NESTED_ONLY_FIELDS.len(),
        37,
        "nested-only boundary fixture must contain exactly 37 fields"
    );

    for field in NESTED_ONLY_FIELDS {
        assert!(
            !table_fields.contains(*field),
            "generated BranchSpec unexpectedly covers nested $defs field {field:?}; update the documented capability boundary"
        );
    }

    assert!(
        table_fields.contains("owner_snapshots"),
        "expected owner_snapshots to remain a top-level generated field"
    );
}

#[test]
fn nested_owner_snapshots_are_validated() {
    let schema = schema();
    let branch = &branches(&schema)[0];

    assert_eq!(
        schema_message_type(branch),
        "COC_RECOVERY_CUTOFF_BATCH",
        "branch zero must remain COC_RECOVERY_CUTOFF_BATCH"
    );

    let mut fixture = minimal_object(&schema, branch);

    // The former nested-object validation gap is closed by the generated
    // ObjectRequired and NestedObjectRequired constraints for owner_snapshots.
    fixture["owner_snapshots"] = json!({});

    assert!(
        matches!(
            validate_unified_1_2_17_envelope(&fixture),
            Err(Unified1217Error::ObjectRequiredViolation {
                field: "owner_snapshots",
                missing: "I",
            })
        ),
        "an empty owner_snapshots object must be rejected for its missing I entry"
    );

    fixture["owner_snapshots"] = json!({"I": {}});

    assert!(
        matches!(
            validate_unified_1_2_17_envelope(&fixture),
            Err(Unified1217Error::ObjectRequiredViolation {
                field: "owner_snapshots",
                missing: "D",
            })
        ),
        "owner_snapshots with only I must be rejected for its missing D entry"
    );

    fixture["owner_snapshots"] = json!({
        "I": {},
        "D": {},
        "C": {}
    });

    assert!(
        matches!(
            validate_unified_1_2_17_envelope(&fixture),
            Err(Unified1217Error::NestedObjectRequiredViolation {
                field: "owner_snapshots",
                key: "I",
                ..
            })
        ),
        "owner_snapshots with all outer entries but incomplete I must be rejected by nested validation"
    );
}
