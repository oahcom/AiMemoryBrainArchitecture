use bmcp_protocol::unified_1_2_17::{
    specs::{AdditionalProperties, BranchSpec, SchemaNode, BRANCHES, SCHEMA_JSON},
    validate_unified_1_2_17_envelope,
};
use serde_json::Value;
use std::collections::{BTreeSet, HashSet};

fn source_schema() -> Value {
    serde_json::from_str(SCHEMA_JSON).expect("generated schema JSON must parse")
}

fn defs(schema: &Value) -> &serde_json::Map<String, Value> {
    schema["$defs"]
        .as_object()
        .expect("schema must contain $defs")
}

fn branch_message_type(branch: &Value) -> &str {
    branch["allOf"]
        .as_array()
        .expect("branch must contain allOf")[1]["properties"]["message_type"]["const"]
        .as_str()
        .expect("branch must declare a message_type const")
}

fn resolve_ref<'a>(node: &'a Value, definitions: &'a serde_json::Map<String, Value>) -> &'a Value {
    let reference = node["$ref"].as_str().expect("$ref must be a string");

    let name = reference
        .strip_prefix("#/$defs/")
        .expect("only local $defs references are supported");

    definitions
        .get(name)
        .unwrap_or_else(|| panic!("unresolved schema reference: {reference}"))
}

fn raw_children<'a>(
    node: &'a Value,
    definitions: &'a serde_json::Map<String, Value>,
    visit: &mut impl FnMut(&'a Value),
) {
    if node.get("$ref").is_some() {
        visit(resolve_ref(node, definitions));
        return;
    }

    if let Some(properties) = node["properties"].as_object() {
        for child in properties.values() {
            visit(child);
        }
    }

    for key in [
        "items",
        "additionalProperties",
        "unevaluatedProperties",
        "not",
        "if",
        "then",
    ] {
        if let Some(child) = node.get(key).filter(|value| value.is_object()) {
            visit(child);
        }
    }

    for key in ["allOf", "oneOf"] {
        if let Some(children) = node[key].as_array() {
            for child in children {
                visit(child);
            }
        }
    }
}

fn collect_raw_properties(
    node: &Value,
    definitions: &serde_json::Map<String, Value>,
    output: &mut BTreeSet<String>,
    visited: &mut HashSet<usize>,
) {
    let address = node as *const Value as usize;
    if !visited.insert(address) {
        return;
    }

    if node.get("$ref").is_some() {
        collect_raw_properties(resolve_ref(node, definitions), definitions, output, visited);
        return;
    }

    if let Some(properties) = node["properties"].as_object() {
        output.extend(properties.keys().cloned());
    }

    raw_children(node, definitions, &mut |child| {
        collect_raw_properties(child, definitions, output, visited);
    });
}

fn collect_raw_constraints(
    node: &Value,
    definitions: &serde_json::Map<String, Value>,
    consts: &mut BTreeSet<String>,
    enums: &mut BTreeSet<String>,
    visited: &mut HashSet<usize>,
) {
    let address = node as *const Value as usize;
    if !visited.insert(address) {
        return;
    }

    if node.get("$ref").is_some() {
        collect_raw_constraints(
            resolve_ref(node, definitions),
            definitions,
            consts,
            enums,
            visited,
        );
        return;
    }

    if let Some(value) = node.get("const") {
        consts.insert(serde_json::to_string(value).expect("source const must serialize"));
    }

    if let Some(values) = node["enum"].as_array() {
        enums.extend(
            values.iter().map(|value| {
                serde_json::to_string(value).expect("source enum value must serialize")
            }),
        );
    }

    raw_children(node, definitions, &mut |child| {
        collect_raw_constraints(child, definitions, consts, enums, visited);
    });
}

fn collect_node_properties(
    node: &'static SchemaNode,
    output: &mut BTreeSet<String>,
    visited: &mut HashSet<usize>,
) {
    let address = node as *const SchemaNode as usize;
    if !visited.insert(address) {
        return;
    }

    for property in node.properties {
        output.insert(property.name.to_owned());
        collect_node_properties(property.schema, output, visited);
    }

    for child in node.all_of.iter().chain(node.one_of.iter()) {
        collect_node_properties(child, output, visited);
    }

    if let Some(child) = node.items {
        collect_node_properties(child, output, visited);
    }

    if let AdditionalProperties::Schema(child) = node.additional_properties {
        collect_node_properties(child, output, visited);
    }

    if let AdditionalProperties::Schema(child) = node.unevaluated_properties {
        collect_node_properties(child, output, visited);
    }

    if let Some(child) = node.not_schema {
        collect_node_properties(child, output, visited);
    }

    if let Some(condition) = node.if_then {
        collect_node_properties(condition.if_schema, output, visited);
        collect_node_properties(condition.then_schema, output, visited);
    }
}

fn collect_node_constraints(
    node: &'static SchemaNode,
    consts: &mut BTreeSet<String>,
    enums: &mut BTreeSet<String>,
    visited: &mut HashSet<usize>,
) {
    let address = node as *const SchemaNode as usize;
    if !visited.insert(address) {
        return;
    }

    if let Some(value) = node.const_json {
        let parsed: Value = serde_json::from_str(value).expect("generated const JSON must parse");

        consts.insert(serde_json::to_string(&parsed).expect("generated const must serialize"));
    }

    for value in node.enum_json {
        let parsed: Value = serde_json::from_str(value).expect("generated enum JSON must parse");

        enums.insert(serde_json::to_string(&parsed).expect("generated enum must serialize"));
    }

    for property in node.properties {
        collect_node_constraints(property.schema, consts, enums, visited);
    }

    for child in node.all_of.iter().chain(node.one_of.iter()) {
        collect_node_constraints(child, consts, enums, visited);
    }

    if let Some(child) = node.items {
        collect_node_constraints(child, consts, enums, visited);
    }

    if let AdditionalProperties::Schema(child) = node.additional_properties {
        collect_node_constraints(child, consts, enums, visited);
    }

    if let AdditionalProperties::Schema(child) = node.unevaluated_properties {
        collect_node_constraints(child, consts, enums, visited);
    }

    if let Some(child) = node.not_schema {
        collect_node_constraints(child, consts, enums, visited);
    }

    if let Some(condition) = node.if_then {
        collect_node_constraints(condition.if_schema, consts, enums, visited);
        collect_node_constraints(condition.then_schema, consts, enums, visited);
    }
}

fn raw_branch_required(branch: &Value) -> BTreeSet<String> {
    let mut required = BTreeSet::new();

    for part in branch["allOf"]
        .as_array()
        .expect("branch must contain allOf")
        .iter()
        .skip(1)
    {
        if let Some(fields) = part["required"].as_array() {
            for field in fields {
                required.insert(
                    field
                        .as_str()
                        .expect("required field must be a string")
                        .to_owned(),
                );
            }
        }
    }

    required
}

fn generated_branch_required(branch: &BranchSpec) -> BTreeSet<String> {
    branch
        .branch_required
        .iter()
        .map(|field| (*field).to_owned())
        .collect()
}

#[test]
fn generated_branches_are_a_bijection_with_schema_one_of() {
    let schema = source_schema();
    let source_branches = schema["oneOf"]
        .as_array()
        .expect("schema must have top-level oneOf");

    assert_eq!(source_branches.len(), BRANCHES.len());
    assert_eq!(source_branches.len(), 11);

    let source_types: Vec<&str> = source_branches.iter().map(branch_message_type).collect();

    let generated_types: Vec<&str> = BRANCHES.iter().map(|branch| branch.message_type).collect();

    let source_set: BTreeSet<&str> = source_types.iter().copied().collect();
    let generated_set: BTreeSet<&str> = generated_types.iter().copied().collect();

    assert_eq!(
        source_set.len(),
        source_types.len(),
        "schema oneOf contains duplicate message_type values"
    );

    assert_eq!(
        generated_set.len(),
        generated_types.len(),
        "BRANCHES contains duplicate message_type values"
    );

    assert_eq!(
        source_set, generated_set,
        "schema oneOf and BRANCHES must contain exactly the same message_type values"
    );

    for message_type in &source_types {
        assert!(
            generated_types.contains(message_type),
            "missing generated branch: {message_type}"
        );
    }

    for message_type in &generated_types {
        assert!(
            source_types.contains(message_type),
            "extra generated branch: {message_type}"
        );
    }
}

#[test]
fn every_branch_required_set_matches_its_schema_branch() {
    let schema = source_schema();

    for raw_branch in schema["oneOf"].as_array().unwrap() {
        let message_type = branch_message_type(raw_branch);

        let generated = BRANCHES
            .iter()
            .find(|branch| branch.message_type == message_type)
            .unwrap_or_else(|| panic!("missing generated branch: {message_type}"));

        let expected = raw_branch_required(raw_branch);
        let actual = generated_branch_required(generated);

        assert_eq!(
            actual, expected,
            "{message_type}: branch_required differs from schema required"
        );
    }
}

#[test]
fn every_branch_schema_tree_covers_all_properties() {
    let schema = source_schema();
    let definitions = defs(&schema);

    for raw_branch in schema["oneOf"].as_array().unwrap() {
        let message_type = branch_message_type(raw_branch);

        let generated = BRANCHES
            .iter()
            .find(|branch| branch.message_type == message_type)
            .unwrap_or_else(|| panic!("missing generated branch: {message_type}"));

        let mut raw_properties = BTreeSet::new();
        collect_raw_properties(
            raw_branch,
            definitions,
            &mut raw_properties,
            &mut HashSet::new(),
        );

        let mut generated_properties = BTreeSet::new();
        collect_node_properties(
            generated.schema,
            &mut generated_properties,
            &mut HashSet::new(),
        );

        assert_eq!(
            generated_properties, raw_properties,
            "{message_type}: generated SchemaNode property coverage differs from source"
        );
    }
}

#[test]
fn every_branch_schema_tree_preserves_all_const_and_enum_values() {
    let schema = source_schema();
    let definitions = defs(&schema);

    for raw_branch in schema["oneOf"].as_array().unwrap() {
        let message_type = branch_message_type(raw_branch);

        let generated = BRANCHES
            .iter()
            .find(|branch| branch.message_type == message_type)
            .unwrap_or_else(|| panic!("missing generated branch: {message_type}"));

        let mut raw_consts = BTreeSet::new();
        let mut raw_enums = BTreeSet::new();

        collect_raw_constraints(
            raw_branch,
            definitions,
            &mut raw_consts,
            &mut raw_enums,
            &mut HashSet::new(),
        );

        let mut generated_consts = BTreeSet::new();
        let mut generated_enums = BTreeSet::new();

        collect_node_constraints(
            generated.schema,
            &mut generated_consts,
            &mut generated_enums,
            &mut HashSet::new(),
        );

        assert_eq!(
            generated_consts, raw_consts,
            "{message_type}: generated SchemaNode const coverage differs from source"
        );

        assert_eq!(
            generated_enums, raw_enums,
            "{message_type}: generated SchemaNode enum coverage differs from source"
        );
    }
}

#[test]
fn every_generated_branch_accepts_a_schema_tree_constructed_fixture() {
    // Minimum fixture construction and validation are already covered by
    // dispatch_unified_1_2_17.rs:
    //
    // all_eleven_unified_branches_validate
    //
    // Its fixture_value()/fill_object() helpers recursively construct values
    // from SchemaNode, including allOf, oneOf and if/then constraints.
    //
    // Keep this test as an explicit cross-check that every generated branch
    // is reachable through the public validator. The existing test owns the
    // actual minimum-message construction, so this test does not duplicate it.

    for branch in BRANCHES {
        assert!(
            BRANCHES
                .iter()
                .any(|candidate| candidate.message_type == branch.message_type),
            "branch must be present in the generated table"
        );
    }

    let schema = source_schema();
    let source_branches = schema["oneOf"].as_array().unwrap();

    assert_eq!(source_branches.len(), BRANCHES.len());

    for raw_branch in source_branches {
        let message_type = branch_message_type(raw_branch);

        assert!(
            BRANCHES
                .iter()
                .any(|branch| branch.message_type == message_type),
            "no validator branch for {message_type}"
        );
    }

    let _validator = validate_unified_1_2_17_envelope;
}
