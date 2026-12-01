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

fn schema_envelope_consts(schema: &Value) -> BTreeMap<String, String> {
    common_properties(schema)
        .iter()
        .filter_map(|(field, property)| {
            property
                .get("const")
                .and_then(Value::as_str)
                .map(|value| (field.clone(), value.to_owned()))
        })
        .collect()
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

fn value_for(schema: &Value, property: &Value) -> Value {
    fn synthesize(root: &Value, node: &Value, pointer: &str) -> Value {
        if let Some(reference) = node.get("$ref").and_then(Value::as_str) {
            let Some(name) = reference.strip_prefix("#/$defs/") else {
                panic!("unsupported or non-local $ref {reference:?} at {pointer}");
            };
            let Some(definition) = root["$defs"].get(name) else {
                panic!("unresolved $ref {reference:?} at {pointer}");
            };
            return synthesize(root, definition, &format!("#/$defs/{name}"));
        }

        if let Some(alternatives) = node.get("oneOf").and_then(Value::as_array) {
            let Some(first) = alternatives.first() else {
                panic!("empty oneOf at {pointer}");
            };
            return synthesize(root, first, &format!("{pointer}/oneOf/0"));
        }

        if let Some(value) = node.get("const") {
            return value.clone();
        }

        if let Some(values) = node.get("enum").and_then(Value::as_array) {
            let Some(first) = values.first() else {
                panic!("empty enum at {pointer}");
            };
            return first.clone();
        }

        if let Some(pattern) = node.get("pattern").and_then(Value::as_str) {
            return match pattern {
                "^[0-9a-f]{64}$" => Value::String("0".repeat(64)),
                "^(0|[1-9][0-9]*)$" => Value::String("0".to_owned()),
                other => panic!("no fixture value rule for pattern {other:?} at {pointer}"),
            };
        }

        if node.get("format").and_then(Value::as_str) == Some("date-time") {
            return json!("2026-12-01T00:00:00Z");
        }

        let kind = match node.get("type") {
            Some(Value::String(kind)) => Some(kind.as_str()),
            Some(Value::Array(kinds)) => {
                if kinds.iter().any(|kind| kind.as_str() == Some("string")) {
                    Some("string")
                } else if kinds.iter().any(|kind| kind.as_str() == Some("integer")) {
                    Some("integer")
                } else if kinds.iter().any(|kind| kind.as_str() == Some("array")) {
                    Some("array")
                } else if kinds.iter().any(|kind| kind.as_str() == Some("object")) {
                    Some("object")
                } else if kinds.iter().any(Value::is_null) {
                    Some("null")
                } else {
                    panic!("unsupported type array {kinds:?} at {pointer}");
                }
            }
            Some(other) => panic!("unsupported type declaration {other} at {pointer}"),
            None if node.get("properties").is_some()
                || node.get("required").is_some()
                || node.get("allOf").is_some() =>
            {
                Some("object")
            }
            None => None,
        };

        match kind {
            Some("string") => {
                let minimum = node.get("minLength").and_then(Value::as_u64).unwrap_or(1) as usize;
                Value::String("x".repeat(minimum.max(1)))
            }
            Some("integer") => {
                let minimum = node.get("minimum").and_then(Value::as_i64).unwrap_or(0);
                json!(minimum)
            }
            Some("array") => {
                let minimum = node.get("minItems").and_then(Value::as_u64).unwrap_or(0) as usize;
                let Some(items) = node.get("items") else {
                    return Value::Array(Vec::new());
                };
                Value::Array(
                    (0..minimum)
                        .map(|index| synthesize(root, items, &format!("{pointer}/items[{index}]")))
                        .collect(),
                )
            }
            Some("object") => {
                let mut object = Map::new();
                if let Some(required) = node.get("required").and_then(Value::as_array) {
                    let empty_properties = Map::new();
                    let properties = match node.get("properties").and_then(Value::as_object) {
                        Some(properties) => properties,
                        None if required.is_empty() => &empty_properties,
                        None => {
                            panic!("required fields have no properties object at {pointer}");
                        }
                    };

                    for field in required {
                        let Some(field) = field.as_str() else {
                            panic!("non-string required field at {pointer}");
                        };
                        let Some(property_schema) = properties.get(field) else {
                            panic!("required field {field:?} has no property schema at {pointer}");
                        };
                        object.insert(
                            field.to_owned(),
                            synthesize(
                                root,
                                property_schema,
                                &format!("{pointer}/properties/{field}"),
                            ),
                        );
                    }
                }
                Value::Object(object)
            }
            Some("null") => Value::Null,
            None => panic!(
                "cannot synthesize schema node without a supported type at {pointer}: {node}"
            ),
            Some(other) => panic!("unsupported schema type {other:?} at {pointer}"),
        }
    }

    synthesize(schema, property, "#")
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
    schema: &Value,
    then_node: &Value,
    object: &mut Map<String, Value>,
    properties: &BTreeMap<String, &Value>,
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
                object.insert(field.to_owned(), value_for(schema, property));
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
            apply_then(schema, item, object, properties);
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
        object.insert(field, value_for(schema, property));
    }

    let conditions = schema_conditions(branch);
    for _ in 0..=conditions.len() {
        let before = object.clone();
        for condition in &conditions {
            let if_node = schema_if_node(branch, &condition.path);
            if trigger_matches_schema(if_node, &object) {
                let then_node = schema_then_node(branch, &condition.path);
                apply_then(schema, then_node, &mut object, &properties);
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
fn common_envelope_consts_are_enforced() {
    let schema = schema();
    let expected = schema_envelope_consts(&schema);

    assert_eq!(expected.len(), 5);

    assert_eq!(
        expected.get("schema_artifact_revision").map(String::as_str),
        Some(bmcp_protocol::BMCP_SCHEMA_ARTIFACT_REVISION)
    );
    assert_eq!(
        expected.get("schema_version").map(String::as_str),
        Some(bmcp_protocol::BMCP_WIRE_SCHEMA_VERSION)
    );

    for (field, expected_value) in &expected {
        for spec in specs::BRANCHES {
            let actual = spec
                .envelope_consts
                .iter()
                .find(|(name, _)| *name == field)
                .map(|(_, value)| (*value).to_owned());

            assert_eq!(
                actual.as_deref(),
                Some(expected_value.as_str()),
                "{}: generated envelope const differs for {}",
                spec.message_type,
                field
            );

            let mut message = minimal_object(
                &schema,
                branches(&schema)
                    .iter()
                    .find(|branch| schema_message_type(branch) == spec.message_type)
                    .expect("schema branch exists"),
            );

            message[field] = json!("deliberately-wrong-envelope-const");

            assert!(
                matches!(
                    validate_unified_1_2_17_envelope(&message),
                    Err(Unified1217Error::ConstMismatch {
                        field: actual_field,
                        expected: actual_expected,
                        ..
                    }) if actual_field == field.as_str()
                        && actual_expected == expected_value.as_str()
                ),
                "{}: validator accepted wrong envelope const {}",
                spec.message_type,
                field
            );
        }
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

        let expected_envelope_consts = schema_envelope_consts(&schema);
        let actual_envelope_consts: BTreeMap<String, String> = spec
            .envelope_consts
            .iter()
            .map(|(field, value)| ((*field).to_owned(), (*value).to_owned()))
            .collect();

        assert_eq!(
            expected_envelope_consts, actual_envelope_consts,
            "{message_type}: envelope_consts differ"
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

fn wire_fixture(kind: &str, name: &str) -> Value {
    let path = concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../08-bmcp-protocol/tests/conformance/unified_1_2_17/fixtures/"
    )
    .to_owned()
        + kind
        + "/"
        + name
        + ".json";

    let absolute = Path::new(&path).canonicalize().unwrap_or_else(|_| {
        let path = Path::new(&path);
        if path.is_absolute() {
            path.to_path_buf()
        } else {
            std::env::current_dir()
                .unwrap_or_else(|error| panic!("cannot resolve current directory: {error}"))
                .join(path)
        }
    });

    let contents = fs::read_to_string(&path)
        .unwrap_or_else(|error| panic!("cannot read wire fixture {}: {error}", absolute.display()));

    serde_json::from_str(&contents)
        .unwrap_or_else(|error| panic!("cannot parse wire fixture {}: {error}", absolute.display()))
}

#[test]
fn wire_fixture_rejects_neg_wire_schema_version_drift() {
    let name = "neg_wire_schema_version_drift";
    let value = wire_fixture("invalid", name);
    let result = validate_unified_1_2_17_envelope(&value);
    assert!(
        result.is_err(),
        "fixture {name} was unexpectedly accepted; result={result:?}"
    );
}

#[test]
fn wire_fixture_rejects_neg_schema_id_not_bmcp_unified() {
    let name = "neg_schema_id_not_bmcp_unified";
    let value = wire_fixture("invalid", name);
    let result = validate_unified_1_2_17_envelope(&value);
    assert!(
        result.is_err(),
        "fixture {name} was unexpectedly accepted; result={result:?}"
    );
}

#[test]
fn wire_fixture_rejects_neg_owner_authority_not_in_enum() {
    let name = "neg_owner_authority_not_in_enum";
    let value = wire_fixture("invalid", name);
    let result = validate_unified_1_2_17_envelope(&value);
    assert!(
        result.is_err(),
        "fixture {name} was unexpectedly accepted; result={result:?}"
    );
}

#[test]
fn wire_fixture_rejects_neg_payload_digest_uppercase_hex() {
    let name = "neg_payload_digest_uppercase_hex";
    let value = wire_fixture("invalid", name);
    let result = validate_unified_1_2_17_envelope(&value);
    assert!(
        result.is_err(),
        "fixture {name} was unexpectedly accepted; result={result:?}"
    );
}

#[test]
fn wire_fixture_rejects_neg_created_at_not_a_string() {
    let name = "neg_created_at_not_a_string";
    let value = wire_fixture("invalid", name);
    let result = validate_unified_1_2_17_envelope(&value);
    assert!(
        result.is_err(),
        "fixture {name} was unexpectedly accepted; result={result:?}"
    );
}

#[test]
fn wire_fixture_rejects_neg_snapshot_negative_request_count() {
    let name = "neg_snapshot_negative_request_count";
    let value = wire_fixture("invalid", name);
    let result = validate_unified_1_2_17_envelope(&value);
    assert!(
        result.is_err(),
        "fixture {name} was unexpectedly accepted; result={result:?}"
    );
}

#[test]
fn wire_fixture_rejects_neg_snapshot_closed_world_extra_property() {
    let name = "neg_snapshot_closed_world_extra_property";
    let value = wire_fixture("invalid", name);
    let result = validate_unified_1_2_17_envelope(&value);
    assert!(
        result.is_err(),
        "fixture {name} was unexpectedly accepted; result={result:?}"
    );
}

#[test]
fn wire_fixture_rejects_neg_batch_missing_owner_snapshot_c() {
    let name = "neg_batch_missing_owner_snapshot_c";
    let value = wire_fixture("invalid", name);
    let result = validate_unified_1_2_17_envelope(&value);
    assert!(
        result.is_err(),
        "fixture {name} was unexpectedly accepted; result={result:?}"
    );
}

#[test]
fn wire_fixture_rejects_neg_i_snapshot_legacy_inventory_alias() {
    let name = "neg_i_snapshot_legacy_inventory_alias";
    let value = wire_fixture("invalid", name);
    let result = validate_unified_1_2_17_envelope(&value);
    assert!(
        result.is_err(),
        "fixture {name} was unexpectedly accepted; result={result:?}"
    );
}

#[test]
fn wire_fixture_rejects_neg_reconciliation_members_not_array() {
    let name = "neg_reconciliation_members_not_array";
    let value = wire_fixture("invalid", name);
    let result = validate_unified_1_2_17_envelope(&value);
    assert!(
        result.is_err(),
        "fixture {name} was unexpectedly accepted; result={result:?}"
    );
}

#[test]
fn wire_fixtures_accept_all_valid_conformance_cases() {
    let names = [
        "coc_recovery_cutoff_batch",
        "participant_set_reconciliation",
        "owner_local_pending_gate",
        "owner_local_gate_release_i",
        "recovery_epoch_completed",
        "jf10_prepare_intent_registered",
        "jf10_prepared_participant_registered",
        "jf10_i_terminal_decision_observed",
        "jf10_storage_participant_resolved",
        "jf10_bridge_reconciliation_recorded",
        "c_provider_outcome_recorded",
    ];

    for name in names {
        let value = wire_fixture("valid", name);
        let result = validate_unified_1_2_17_envelope(&value);
        assert!(
            result.is_ok(),
            "valid fixture {name} was unexpectedly rejected; result={result:?}"
        );
    }
}
