//! Recursive validator for the Unified COC/JF-10 schema 1.2.17.
//! The authoritative JSON Schema is embedded at compile time.

#[path = "unified_1_2_17_specs.rs"]
pub mod specs;

use serde_json::{Map, Value};
use std::{error::Error, fmt};

const SCHEMA_JSON: &str = include_str!(
    "../../../08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json"
);

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Unified1217ValidationReport {
    pub spec: &'static specs::BranchSpec,
    pub conditionals_total: usize,
    pub conditionals_evaluated: usize,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Unified1217ValidatedMessage {
    pub branch: &'static specs::BranchSpec,
    pub value: serde_json::Value,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum Unified1217Error {
    RootNotObject,
    MissingDiscriminator,
    DiscriminatorNotString,
    UnknownDiscriminator(String),
    MissingRequiredField {
        message_type: &'static str,
        field: &'static str,
    },
    ConstMismatch {
        field: &'static str,
        expected: &'static str,
        actual: String,
    },
    EnumMismatch {
        field: &'static str,
        allowed: &'static [&'static str],
        actual: String,
    },
    UndeclaredField {
        field: String,
    },
    ForbiddenFieldPresent {
        field: &'static str,
    },
    SchemaViolation {
        keyword: String,
        instance_path: String,
        schema_path: String,
        message: String,
    },
}

impl fmt::Display for Unified1217Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::RootNotObject => write!(f, "root value must be an object"),
            Self::MissingDiscriminator => write!(f, "missing message_type"),
            Self::DiscriminatorNotString => write!(f, "message_type must be a string"),
            Self::UnknownDiscriminator(value) => write!(f, "unknown message_type: {value}"),
            Self::MissingRequiredField {
                message_type,
                field,
            } => write!(f, "{message_type}: missing required field {field}"),
            Self::ConstMismatch {
                field,
                expected,
                actual,
            } => write!(f, "{field}: expected constant {expected}, got {actual}"),
            Self::EnumMismatch {
                field,
                allowed,
                actual,
            } => write!(f, "{field}: value {actual} is not in {allowed:?}"),
            Self::UndeclaredField { field } => write!(f, "undeclared field {field}"),
            Self::ForbiddenFieldPresent { field } => {
                write!(f, "forbidden field {field} is present")
            }
            Self::SchemaViolation {
                keyword,
                instance_path,
                schema_path,
                message,
            } => write!(
                f,
                "{keyword} at {instance_path} ({schema_path}): {message}"
            ),
        }
    }
}

impl Error for Unified1217Error {}

fn missing(
    spec: &'static specs::BranchSpec,
    field: &'static str,
) -> Unified1217Error {
    Unified1217Error::MissingRequiredField {
        message_type: spec.message_type,
        field,
    }
}

fn trigger_matches(trigger: specs::Trigger, value: Option<&Value>) -> bool {
    match (trigger, value) {
        (specs::Trigger::Const(expected), Some(value)) => {
            value.as_str() == Some(expected)
        }
        (specs::Trigger::Enum(allowed), Some(value)) => value
            .as_str()
            .is_some_and(|actual| allowed.contains(&actual)),
        (specs::Trigger::IsNull, Some(value)) => value.is_null(),
        (specs::Trigger::IsString, Some(value)) => value.is_string(),
        _ => false,
    }
}

fn schema() -> &'static Value {
    static SCHEMA: std::sync::OnceLock<Value> = std::sync::OnceLock::new();
    SCHEMA.get_or_init(|| {
        serde_json::from_str(SCHEMA_JSON)
            .expect("embedded BMCP 1.2.17 schema must be valid JSON")
    })
}

/// Decode a URI-fragment JSON Pointer according to RFC 6901.
/// The leading '#' is deliberately removed before pointer traversal.
fn resolve_ref<'a>(root: &'a Value, reference: &str) -> Option<&'a Value> {
    let fragment = reference.strip_prefix('#')?;
    if fragment.is_empty() {
        return Some(root);
    }
    if !fragment.starts_with('/') {
        return None;
    }

    let decoded: Result<Vec<String>, ()> = fragment[1..]
        .split('/')
        .map(|part| {
            let mut result = String::new();
            let mut chars = part.chars();
            while let Some(ch) = chars.next() {
                if ch == '~' {
                    match chars.next() {
                        Some('0') => result.push('~'),
                        Some('1') => result.push('/'),
                        _ => return Err(()),
                    }
                } else {
                    result.push(ch);
                }
            }
            Ok(result)
        })
        .collect();

    let decoded = decoded.ok()?;
    let mut current = root;
    for segment in decoded {
        current = match current {
            Value::Object(object) => object.get(&segment)?,
            Value::Array(array) => array.get(segment.parse::<usize>().ok()?)?,
            _ => return None,
        };
    }
    Some(current)
}

fn pointer(path: &str, segment: &str) -> String {
    let escaped = segment.replace('~', "~0").replace('/', "~1");
    format!("{path}/{escaped}")
}

fn violation(
    keyword: &str,
    path: &str,
    schema_path: &str,
    message: impl Into<String>,
) -> Unified1217Error {
    Unified1217Error::SchemaViolation {
        keyword: keyword.to_owned(),
        instance_path: if path.is_empty() {
            String::new()
        } else {
            path.to_owned()
        },
        schema_path: schema_path.to_owned(),
        message: message.into(),
    }
}

fn type_matches(expected: &Value, actual: &Value) -> bool {
    let matches_one = |kind: &str| match kind {
        "null" => actual.is_null(),
        "object" => actual.is_object(),
        "array" => actual.is_array(),
        "string" => actual.is_string(),
        "integer" => actual.as_i64().is_some() || actual.as_u64().is_some(),
        "number" => actual.is_number(),
        "boolean" => actual.is_boolean(),
        _ => false,
    };

    match expected {
        Value::String(kind) => matches_one(kind),
        Value::Array(kinds) => kinds
            .iter()
            .filter_map(Value::as_str)
            .any(matches_one),
        _ => true,
    }
}

fn pattern_matches(pattern: &str, value: &str) -> bool {
    match pattern {
        "^[0-9a-f]{64}$" => {
            value.len() == 64
                && value
                    .bytes()
                    .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        }
        "^(0|[1-9][0-9]*)$" => {
            value == "0"
                || (!value.is_empty()
                    && !value.starts_with('0')
                    && value.bytes().all(|b| b.is_ascii_digit()))
        }
        _ => false,
    }
}

fn date_time_matches(value: &str) -> bool {
    let bytes = value.as_bytes();
    if bytes.len() < 20
        || bytes.get(4) != Some(&b'-')
        || bytes.get(7) != Some(&b'-')
        || bytes.get(10) != Some(&b'T')
        || bytes.get(13) != Some(&b':')
        || bytes.get(16) != Some(&b':')
    {
        return false;
    }

    let number = |start: usize, end: usize| -> Option<u32> {
        value.get(start..end)?.parse().ok()
    };

    let (Some(year), Some(month), Some(day), Some(hour), Some(minute), Some(second)) = (
        number(0, 4),
        number(5, 7),
        number(8, 10),
        number(11, 13),
        number(14, 16),
        number(17, 19),
    ) else {
        return false;
    };

    if year == 0
        || !(1..=12).contains(&month)
        || !(1..=31).contains(&day)
        || hour > 23
        || minute > 59
        || second > 60
    {
        return false;
    }

    let mut index = 19;
    if bytes.get(index) == Some(&b'.') {
        index += 1;
        let start = index;
        while bytes.get(index).is_some_and(u8::is_ascii_digit) {
            index += 1;
        }
        if index == start {
            return false;
        }
    }

    match bytes.get(index) {
        Some(b'Z') => index += 1,
        Some(b'+') | Some(b'-') => {
            if bytes.len() < index + 6
                || bytes.get(index + 3) != Some(&b':')
                || !value[index + 1..index + 3]
                    .bytes()
                    .all(|b| b.is_ascii_digit())
                || !value[index + 4..index + 6]
                    .bytes()
                    .all(|b| b.is_ascii_digit())
            {
                return false;
            }
            let offset_hour = number(index + 1, index + 3).unwrap_or(99);
            let offset_minute = number(index + 4, index + 6).unwrap_or(99);
            if offset_hour > 23 || offset_minute > 59 {
                return false;
            }
            index += 6;
        }
        _ => return false,
    }

    index == bytes.len()
}

fn collect_evaluated_properties(
    root: &Value,
    node: &Value,
    output: &mut std::collections::BTreeSet<String>,
    depth: usize,
) {
    if depth > 32 {
        return;
    }
    if let Some(properties) = node.get("properties").and_then(Value::as_object) {
        output.extend(properties.keys().cloned());
    }
    if let Some(reference) = node.get("$ref").and_then(Value::as_str) {
        if let Some(target) = resolve_ref(root, reference) {
            collect_evaluated_properties(root, target, output, depth + 1);
        }
    }
    if let Some(items) = node.get("allOf").and_then(Value::as_array) {
        for item in items {
            collect_evaluated_properties(root, item, output, depth + 1);
        }
    }
}

/// Recursive implementation of the keywords actually used by the embedded
/// schema. `root_schema` is the complete document, not the selected branch.
fn validate_node(
    root_schema: &Value,
    node: &Value,
    instance: &Value,
    instance_path: &str,
    schema_path: &str,
    depth: usize,
) -> Result<(), Unified1217Error> {
    if depth > 64 {
        return Err(violation(
            "$ref",
            instance_path,
            schema_path,
            "maximum schema recursion depth exceeded",
        ));
    }

    if let Some(reference) = node.get("$ref").and_then(Value::as_str) {
        let target = resolve_ref(root_schema, reference).ok_or_else(|| {
            violation(
                "$ref",
                instance_path,
                schema_path,
                format!("unresolved reference {reference}"),
            )
        })?;
        validate_node(
            root_schema,
            target,
            instance,
            instance_path,
            reference,
            depth + 1,
        )?;
    }

    if let Some(expected) = node.get("type") {
        if !type_matches(expected, instance) {
            return Err(violation(
                "type",
                instance_path,
                &format!("{schema_path}/type"),
                format!("expected {expected}, got {}", instance_type(instance)),
            ));
        }
    }

    if let Some(expected) = node.get("const") {
        if instance != expected {
            return Err(violation(
                "const",
                instance_path,
                &format!("{schema_path}/const"),
                format!("expected {expected}, got {instance}"),
            ));
        }
    }

    if let Some(allowed) = node.get("enum").and_then(Value::as_array) {
        if !allowed.contains(instance) {
            return Err(violation(
                "enum",
                instance_path,
                &format!("{schema_path}/enum"),
                format!("value {instance} is not in {allowed:?}"),
            ));
        }
    }

    if let Some(required) = node.get("required").and_then(Value::as_array) {
        if let Some(object) = instance.as_object() {
            for field in required.iter().filter_map(Value::as_str) {
                if !object.contains_key(field) {
                    return Err(violation(
                        "required",
                        instance_path,
                        &format!("{schema_path}/required"),
                        format!("missing required property '{field}'"),
                    ));
                }
            }
        }
    }

    if let Some(object) = instance.as_object() {
        if let Some(properties) = node.get("properties").and_then(Value::as_object) {
            for (field, property_schema) in properties {
                if let Some(value) = object.get(field) {
                    validate_node(
                        root_schema,
                        property_schema,
                        value,
                        &pointer(instance_path, field),
                        &format!("{schema_path}/properties/{field}"),
                        depth + 1,
                    )?;
                }
            }
        }

        if node.get("additionalProperties") == Some(&Value::Bool(false)) {
            let declared = node
                .get("properties")
                .and_then(Value::as_object);
            for field in object.keys() {
                if !declared.is_some_and(|properties| properties.contains_key(field)) {
                    return Err(violation(
                        "additionalProperties",
                        instance_path,
                        &format!("{schema_path}/additionalProperties"),
                        format!("additional property '{field}' is not allowed"),
                    ));
                }
            }
        }
    }

    if let Some(items) = instance.as_array() {
        if let Some(minimum) = node.get("minItems").and_then(Value::as_u64) {
            if items.len() < minimum as usize {
                return Err(violation(
                    "minItems",
                    instance_path,
                    &format!("{schema_path}/minItems"),
                    format!("array has {} items; minimum is {minimum}", items.len()),
                ));
            }
        }

        if node.get("uniqueItems") == Some(&Value::Bool(true)) {
            for index in 0..items.len() {
                if items[..index].contains(&items[index]) {
                    return Err(violation(
                        "uniqueItems",
                        instance_path,
                        &format!("{schema_path}/uniqueItems"),
                        format!("duplicate array item at index {index}"),
                    ));
                }
            }
        }

        if let Some(item_schema) = node.get("items") {
            for (index, item) in items.iter().enumerate() {
                validate_node(
                    root_schema,
                    item_schema,
                    item,
                    &pointer(instance_path, &index.to_string()),
                    &format!("{schema_path}/items"),
                    depth + 1,
                )?;
            }
        }
    }

    if let Some(value) = instance.as_str() {
        if let Some(minimum) = node.get("minLength").and_then(Value::as_u64) {
            if value.chars().count() < minimum as usize {
                return Err(violation(
                    "minLength",
                    instance_path,
                    &format!("{schema_path}/minLength"),
                    format!("string is shorter than {minimum}"),
                ));
            }
        }
        if let Some(maximum) = node.get("maxLength").and_then(Value::as_u64) {
            if value.chars().count() > maximum as usize {
                return Err(violation(
                    "maxLength",
                    instance_path,
                    &format!("{schema_path}/maxLength"),
                    format!("string is longer than {maximum}"),
                ));
            }
        }
        if let Some(pattern) = node.get("pattern").and_then(Value::as_str) {
            if !pattern_matches(pattern, value) {
                return Err(violation(
                    "pattern",
                    instance_path,
                    &format!("{schema_path}/pattern"),
                    format!("string does not match {pattern}"),
                ));
            }
        }
        if node.get("format").and_then(Value::as_str) == Some("date-time")
            && !date_time_matches(value)
        {
            return Err(violation(
                "format",
                instance_path,
                &format!("{schema_path}/format"),
                "value is not an RFC 3339 date-time",
            ));
        }
    }

    if let Some(number) = instance.as_f64() {
        if let Some(minimum) = node.get("minimum").and_then(Value::as_f64) {
            if number < minimum {
                return Err(violation(
                    "minimum",
                    instance_path,
                    &format!("{schema_path}/minimum"),
                    format!("{number} is less than the minimum {minimum}"),
                ));
            }
        }
    }

    if let Some(all_of) = node.get("allOf").and_then(Value::as_array) {
        for (index, child) in all_of.iter().enumerate() {
            validate_node(
                root_schema,
                child,
                instance,
                instance_path,
                &format!("{schema_path}/allOf/{index}"),
                depth + 1,
            )?;
        }
    }

    if let Some(one_of) = node.get("oneOf").and_then(Value::as_array) {
        let mut successes = 0usize;
        let mut first_error = None;
        for (index, child) in one_of.iter().enumerate() {
            match validate_node(
                root_schema,
                child,
                instance,
                instance_path,
                &format!("{schema_path}/oneOf/{index}"),
                depth + 1,
            ) {
                Ok(()) => successes += 1,
                Err(error) => {
                    if first_error.is_none() {
                        first_error = Some(error);
                    }
                }
            }
        }
        if successes != 1 {
            return Err(first_error.unwrap_or_else(|| {
                violation(
                    "oneOf",
                    instance_path,
                    &format!("{schema_path}/oneOf"),
                    format!("expected exactly one matching branch, got {successes}"),
                )
            }));
        }
    }

    if let Some(condition) = node.get("if") {
        if validate_node(
            root_schema,
            condition,
            instance,
            instance_path,
            &format!("{schema_path}/if"),
            depth + 1,
        )
        .is_ok()
        {
            if let Some(then_node) = node.get("then") {
                validate_node(
                    root_schema,
                    then_node,
                    instance,
                    instance_path,
                    &format!("{schema_path}/then"),
                    depth + 1,
                )?;
            }
        } else if let Some(else_node) = node.get("else") {
            validate_node(
                root_schema,
                else_node,
                instance,
                instance_path,
                &format!("{schema_path}/else"),
                depth + 1,
            )?;
        }
    }

    if let Some(not_node) = node.get("not") {
        if validate_node(
            root_schema,
            not_node,
            instance,
            instance_path,
            &format!("{schema_path}/not"),
            depth + 1,
        )
        .is_ok()
        {
            return Err(violation(
                "not",
                instance_path,
                &format!("{schema_path}/not"),
                "instance matched a forbidden schema",
            ));
        }
    }

    // In this schema, root-level unevaluatedProperties is the union of
    // properties contributed by commonEnvelope and the inline branch schemas.
    if node.get("unevaluatedProperties") == Some(&Value::Bool(false)) {
        if let Some(object) = instance.as_object() {
            let mut evaluated = std::collections::BTreeSet::new();
            collect_evaluated_properties(root_schema, node, &mut evaluated, 0);
            for field in object.keys() {
                if !evaluated.contains(field) {
                    return Err(violation(
                        "unevaluatedProperties",
                        instance_path,
                        &format!("{schema_path}/unevaluatedProperties"),
                        format!("property '{field}' was not evaluated"),
                    ));
                }
            }
        }
    }

    Ok(())
}

fn instance_type(value: &Value) -> &'static str {
    match value {
        Value::Null => "null",
        Value::Bool(_) => "boolean",
        Value::Number(number) if number.is_i64() || number.is_u64() => "integer",
        Value::Number(_) => "number",
        Value::String(_) => "string",
        Value::Array(_) => "array",
        Value::Object(_) => "object",
    }
}

fn root_legacy_checks(
    object: &Map<String, Value>,
    spec: &'static specs::BranchSpec,
) -> Result<(), Unified1217Error> {
    for field in spec.envelope_required.iter().chain(spec.branch_required) {
        if !object.contains_key(*field) {
            return Err(missing(spec, field));
        }
    }

    for (field, expected) in spec.envelope_consts {
        if object.get(*field).and_then(Value::as_str) != Some(*expected) {
            let actual = object
                .get(*field)
                .map(Value::to_string)
                .unwrap_or_else(|| "<missing>".to_owned());
            return Err(Unified1217Error::ConstMismatch {
                field,
                expected,
                actual,
            });
        }
    }

    for (field, allowed) in spec.enums {
        let actual = object.get(*field).and_then(Value::as_str).unwrap_or("");
        if !allowed.contains(&actual) {
            return Err(Unified1217Error::EnumMismatch {
                field,
                allowed,
                actual: actual.to_owned(),
            });
        }
    }

    for field in object.keys() {
        if !spec.declared.contains(&field.as_str()) {
            return Err(Unified1217Error::UndeclaredField {
                field: field.clone(),
            });
        }
    }

    for condition in spec.conditions {
        if !trigger_matches(condition.trigger, object.get(condition.field)) {
            continue;
        }
        for field in condition.then_required {
            if !object.contains_key(*field) {
                return Err(missing(spec, field));
            }
        }
        for field in condition.then_forbidden {
            if object.contains_key(*field) {
                return Err(Unified1217Error::ForbiddenFieldPresent { field });
            }
        }
        for (field, expected) in condition.then_consts {
            if object.get(*field).and_then(Value::as_str) != Some(*expected) {
                let actual = object
                    .get(*field)
                    .map(Value::to_string)
                    .unwrap_or_else(|| "<missing>".to_owned());
                return Err(Unified1217Error::ConstMismatch {
                    field,
                    expected,
                    actual,
                });
            }
        }
    }

    Ok(())
}

pub fn validate_unified_1_2_17_envelope(
    value: &Value,
) -> Result<&'static specs::BranchSpec, Unified1217Error> {
    validate_unified_1_2_17_envelope_report(value).map(|report| report.spec)
}

pub fn validate_unified_1_2_17_envelope_report(
    value: &Value,
) -> Result<Unified1217ValidationReport, Unified1217Error> {
    let object = value.as_object().ok_or(Unified1217Error::RootNotObject)?;
    let discriminator = object
        .get("message_type")
        .ok_or(Unified1217Error::MissingDiscriminator)?
        .as_str()
        .ok_or(Unified1217Error::DiscriminatorNotString)?;

    let spec = specs::BRANCHES
        .iter()
        .find(|branch| branch.message_type == discriminator)
        .ok_or_else(|| Unified1217Error::UnknownDiscriminator(discriminator.to_owned()))?;

    // Preserve the exact legacy public error variants and their precedence.
    root_legacy_checks(object, spec)?;

    let document = schema();
    let branches = document["oneOf"]
        .as_array()
        .expect("schema root oneOf must be an array");

    let branch_schema = branches
        .iter()
        .find(|branch| {
            branch["allOf"][1]["properties"]["message_type"]["const"]
                .as_str()
                == Some(discriminator)
        })
        .ok_or_else(|| {
            violation(
                "oneOf",
                "",
                "/oneOf",
                format!("no schema branch for {discriminator}"),
            )
        })?;

    validate_node(
        document,
        branch_schema,
        value,
        "",
        "/oneOf",
        0,
    )?;

    Ok(Unified1217ValidationReport {
        spec,
        conditionals_total: spec.conditions.len(),
        conditionals_evaluated: spec.conditions.len(),
    })
}
