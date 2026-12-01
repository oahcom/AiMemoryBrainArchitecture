//! Table-driven validator for the Unified COC/JF-10 schema 1.2.17 envelope.
//! Branch constraints and structural schemas are sourced exclusively from
//! the generated `specs` table.

#[path = "unified_1_2_17_specs.rs"]
pub mod specs;

use serde_json::Value;
use std::{error::Error, fmt};

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Unified1217ValidationReport {
    pub spec: &'static specs::BranchSpec,
    pub conditionals_total: usize,
    pub conditionals_evaluated: usize,
}

/// A message that passed the unified 1.2.17 envelope validator, together with
/// the branch spec that accepted it and the original root object.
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
    TypeMismatch {
        path: String,
        expected: &'static str,
    },
    ConstMismatchAt {
        path: String,
        expected: &'static str,
    },
    EnumMismatchAt {
        path: String,
        allowed: &'static [&'static str],
    },
    PatternMismatch {
        path: String,
        expected: &'static str,
    },
    FormatMismatch {
        path: String,
        expected: &'static str,
    },
    BelowMinimum {
        path: String,
        minimum: i64,
    },
    ShorterThan {
        path: String,
        minimum: usize,
    },
    LongerThan {
        path: String,
        maximum: usize,
    },
    NestedMissingRequired {
        path: String,
        field: &'static str,
    },
    NestedUndeclared {
        path: String,
        field: String,
    },
    NoOneOfMatch {
        path: String,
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
            } => {
                write!(f, "{message_type}: missing required field {field}")
            }
            Self::ConstMismatch {
                field,
                expected,
                actual,
            } => {
                write!(f, "{field}: expected constant {expected}, got {actual}")
            }
            Self::EnumMismatch {
                field,
                allowed,
                actual,
            } => {
                write!(f, "{field}: value {actual} is not in {allowed:?}")
            }
            Self::UndeclaredField { field } => write!(f, "undeclared field {field}"),
            Self::ForbiddenFieldPresent { field } => {
                write!(f, "forbidden field {field} is present")
            }
            Self::TypeMismatch { path, expected } => {
                write!(f, "{}: expected {expected}", display_path(path))
            }
            Self::ConstMismatchAt { path, expected } => {
                write!(f, "{}: expected constant {expected}", display_path(path))
            }
            Self::EnumMismatchAt { path, allowed } => {
                write!(f, "{}: value is not in {allowed:?}", display_path(path))
            }
            Self::PatternMismatch { path, expected } => {
                write!(
                    f,
                    "{}: value does not match pattern {expected}",
                    display_path(path)
                )
            }
            Self::FormatMismatch { path, expected } => {
                write!(
                    f,
                    "{}: value does not match format {expected}",
                    display_path(path)
                )
            }
            Self::BelowMinimum { path, minimum } => {
                write!(
                    f,
                    "{}: value is below minimum {minimum}",
                    display_path(path)
                )
            }
            Self::ShorterThan { path, minimum } => {
                write!(
                    f,
                    "{}: string is shorter than minimum length {minimum}",
                    display_path(path)
                )
            }
            Self::LongerThan { path, maximum } => {
                write!(
                    f,
                    "{}: string is longer than maximum length {maximum}",
                    display_path(path)
                )
            }
            Self::NestedMissingRequired { path, field } => {
                write!(f, "{}: missing required field {field}", display_path(path))
            }
            Self::NestedUndeclared { path, field } => {
                write!(f, "{}: undeclared field {field}", display_path(path))
            }
            Self::NoOneOfMatch { path } => {
                write!(
                    f,
                    "{}: value does not match exactly one oneOf alternative",
                    display_path(path)
                )
            }
        }
    }
}

impl Error for Unified1217Error {}

fn display_path(path: &str) -> String {
    if path.is_empty() {
        "<root>".to_owned()
    } else {
        path.to_owned()
    }
}

fn missing(spec: &'static specs::BranchSpec, field: &'static str) -> Unified1217Error {
    Unified1217Error::MissingRequiredField {
        message_type: spec.message_type,
        field,
    }
}

fn trigger_matches(trigger: specs::Trigger, value: Option<&Value>) -> bool {
    match (trigger, value) {
        (specs::Trigger::Const(expected), Some(value)) => value.as_str() == Some(expected),
        (specs::Trigger::Enum(allowed), Some(value)) => value
            .as_str()
            .is_some_and(|actual| allowed.contains(&actual)),
        (specs::Trigger::IsNull, Some(value)) => value.is_null(),
        (specs::Trigger::IsString, Some(value)) => value.is_string(),
        _ => false,
    }
}

fn is_sha256_lower_hex(value: &str) -> bool {
    value.len() == 64
        && value
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
}

fn is_non_negative_decimal(value: &str) -> bool {
    !value.is_empty()
        && value.bytes().all(|byte| byte.is_ascii_digit())
        && (value == "0" || !value.starts_with('0'))
}

fn decimal_pair(bytes: &[u8], start: usize) -> Option<u32> {
    let first = *bytes.get(start)?;
    let second = *bytes.get(start + 1)?;
    if !first.is_ascii_digit() || !second.is_ascii_digit() {
        return None;
    }
    Some(u32::from(first - b'0') * 10 + u32::from(second - b'0'))
}

fn is_date_time(value: &str) -> bool {
    let bytes = value.as_bytes();
    if bytes.len() < 20 {
        return false;
    }

    if bytes.get(4) != Some(&b'-')
        || bytes.get(7) != Some(&b'-')
        || bytes.get(10) != Some(&b'T')
        || bytes.get(13) != Some(&b':')
        || bytes.get(16) != Some(&b':')
    {
        return false;
    }

    let Some(year) = bytes
        .get(0..4)
        .and_then(|part| std::str::from_utf8(part).ok())
        .and_then(|part| part.parse::<u32>().ok())
    else {
        return false;
    };

    let Some(month) = decimal_pair(bytes, 5) else {
        return false;
    };
    let Some(day) = decimal_pair(bytes, 8) else {
        return false;
    };
    let Some(hour) = decimal_pair(bytes, 11) else {
        return false;
    };
    let Some(minute) = decimal_pair(bytes, 14) else {
        return false;
    };
    let Some(second) = decimal_pair(bytes, 17) else {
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

    let mut cursor = 19;
    if bytes.get(cursor) == Some(&b'.') {
        cursor += 1;
        let fraction_start = cursor;
        while bytes.get(cursor).is_some_and(u8::is_ascii_digit) {
            cursor += 1;
        }
        let fraction_length = cursor - fraction_start;
        if !(1..=9).contains(&fraction_length) {
            return false;
        }
    }

    match bytes.get(cursor) {
        Some(b'Z') => cursor += 1,
        Some(b'+') | Some(b'-') => {
            cursor += 1;
            let Some(offset_hour) = decimal_pair(bytes, cursor) else {
                return false;
            };
            cursor += 2;
            if bytes.get(cursor) != Some(&b':') {
                return false;
            }
            cursor += 1;
            let Some(offset_minute) = decimal_pair(bytes, cursor) else {
                return false;
            };
            cursor += 2;
            if offset_hour > 23 || offset_minute > 59 {
                return false;
            }
        }
        _ => return false,
    }

    cursor == bytes.len()
}

fn child_path(parent: &str, field: &str) -> String {
    if parent.is_empty() {
        field.to_owned()
    } else {
        format!("{parent}.{field}")
    }
}

fn index_path(parent: &str, index: usize) -> String {
    format!("{parent}[{index}]")
}

fn validate_string(
    value: &str,
    path: &str,
    pattern: Option<specs::PatternKind>,
    format: Option<specs::FormatKind>,
    min_length: Option<usize>,
    max_length: Option<usize>,
) -> Result<(), Unified1217Error> {
    if let Some(pattern) = pattern {
        let valid = match pattern {
            specs::PatternKind::Sha256LowerHex => is_sha256_lower_hex(value),
            specs::PatternKind::NonNegativeDecimal => is_non_negative_decimal(value),
        };
        if !valid {
            let expected = match pattern {
                specs::PatternKind::Sha256LowerHex => "^[0-9a-f]{64}$",
                specs::PatternKind::NonNegativeDecimal => "^(0|[1-9][0-9]*)$",
            };
            return Err(Unified1217Error::PatternMismatch {
                path: path.to_owned(),
                expected,
            });
        }
    }

    if let Some(format) = format {
        let valid = match format {
            specs::FormatKind::DateTime => is_date_time(value),
        };
        if !valid {
            let expected = match format {
                specs::FormatKind::DateTime => "date-time",
            };
            return Err(Unified1217Error::FormatMismatch {
                path: path.to_owned(),
                expected,
            });
        }
    }

    let length = value.chars().count();
    if let Some(minimum) = min_length {
        if length < minimum {
            return Err(Unified1217Error::ShorterThan {
                path: path.to_owned(),
                minimum,
            });
        }
    }

    if let Some(maximum) = max_length {
        if length > maximum {
            return Err(Unified1217Error::LongerThan {
                path: path.to_owned(),
                maximum,
            });
        }
    }

    Ok(())
}

fn validate_node(
    node: &'static specs::Node,
    value: &Value,
    path: &str,
) -> Result<(), Unified1217Error> {
    match node.kind {
        specs::NodeKind::Any => Ok(()),

        specs::NodeKind::Const(expected) => {
            let actual = value
                .as_str()
                .ok_or_else(|| Unified1217Error::TypeMismatch {
                    path: path.to_owned(),
                    expected: "string",
                })?;
            if actual != expected {
                return Err(Unified1217Error::ConstMismatchAt {
                    path: path.to_owned(),
                    expected,
                });
            }
            Ok(())
        }

        specs::NodeKind::Enum(allowed) => {
            let actual = value
                .as_str()
                .ok_or_else(|| Unified1217Error::TypeMismatch {
                    path: path.to_owned(),
                    expected: "string",
                })?;
            if !allowed.contains(&actual) {
                return Err(Unified1217Error::EnumMismatchAt {
                    path: path.to_owned(),
                    allowed,
                });
            }
            Ok(())
        }

        specs::NodeKind::String {
            pattern,
            format,
            min_length,
            max_length,
        } => {
            let actual = value
                .as_str()
                .ok_or_else(|| Unified1217Error::TypeMismatch {
                    path: path.to_owned(),
                    expected: "string",
                })?;
            validate_string(actual, path, pattern, format, min_length, max_length)
        }

        specs::NodeKind::NullableString {
            pattern,
            format,
            min_length,
            max_length,
        } => {
            if value.is_null() {
                return Ok(());
            }
            let actual = value
                .as_str()
                .ok_or_else(|| Unified1217Error::TypeMismatch {
                    path: path.to_owned(),
                    expected: "string|null",
                })?;
            validate_string(actual, path, pattern, format, min_length, max_length)
        }

        specs::NodeKind::Integer { minimum } => {
            let actual = value
                .as_i64()
                .ok_or_else(|| Unified1217Error::TypeMismatch {
                    path: path.to_owned(),
                    expected: "integer",
                })?;
            if let Some(minimum) = minimum {
                if actual < minimum {
                    return Err(Unified1217Error::BelowMinimum {
                        path: path.to_owned(),
                        minimum,
                    });
                }
            }
            Ok(())
        }

        specs::NodeKind::Boolean => {
            if value.is_boolean() {
                Ok(())
            } else {
                Err(Unified1217Error::TypeMismatch {
                    path: path.to_owned(),
                    expected: "boolean",
                })
            }
        }

        specs::NodeKind::Null => {
            if value.is_null() {
                Ok(())
            } else {
                Err(Unified1217Error::TypeMismatch {
                    path: path.to_owned(),
                    expected: "null",
                })
            }
        }

        specs::NodeKind::Array {
            items,
            min_items,
            unique_items,
        } => {
            let values = value
                .as_array()
                .ok_or_else(|| Unified1217Error::TypeMismatch {
                    path: path.to_owned(),
                    expected: "array",
                })?;

            if let Some(minimum) = min_items {
                if values.len() < minimum {
                    return Err(Unified1217Error::ShorterThan {
                        path: path.to_owned(),
                        minimum,
                    });
                }
            }

            if let Some(item_node) = items {
                for (index, item) in values.iter().enumerate() {
                    validate_node(item_node, item, &index_path(path, index))?;
                }
            }

            if unique_items {
                for index in 0..values.len() {
                    for other in (index + 1)..values.len() {
                        if values[index] == values[other] {
                            return Err(Unified1217Error::TypeMismatch {
                                path: path.to_owned(),
                                expected: "unique array items",
                            });
                        }
                    }
                }
            }

            Ok(())
        }

        specs::NodeKind::Object(object_spec) => {
            let object = value
                .as_object()
                .ok_or_else(|| Unified1217Error::TypeMismatch {
                    path: path.to_owned(),
                    expected: "object",
                })?;

            for field in object_spec.required {
                if !object.contains_key(*field) {
                    return Err(Unified1217Error::NestedMissingRequired {
                        path: path.to_owned(),
                        field,
                    });
                }
            }

            for (field, actual) in object {
                if let Some((_, property_node)) = object_spec
                    .properties
                    .iter()
                    .find(|(name, _)| *name == field)
                {
                    validate_node(property_node, actual, &child_path(path, field))?;
                } else if object_spec.closed {
                    return Err(Unified1217Error::NestedUndeclared {
                        path: path.to_owned(),
                        field: field.clone(),
                    });
                }
            }

            for condition in object_spec.ifs {
                if !trigger_matches(condition.trigger, object.get(condition.field)) {
                    continue;
                }

                for field in condition.then_required {
                    if !object.contains_key(*field) {
                        return Err(Unified1217Error::NestedMissingRequired {
                            path: path.to_owned(),
                            field,
                        });
                    }
                }

                for field in condition.then_forbidden {
                    if object.contains_key(*field) {
                        return Err(Unified1217Error::NestedUndeclared {
                            path: path.to_owned(),
                            field: (*field).to_owned(),
                        });
                    }
                }
            }

            Ok(())
        }

        specs::NodeKind::OneOf(alternatives) => {
            let mut matches = 0usize;
            for alternative in alternatives {
                if validate_node(alternative, value, path).is_ok() {
                    matches += 1;
                }
            }

            if matches == 1 {
                Ok(())
            } else {
                Err(Unified1217Error::NoOneOfMatch {
                    path: path.to_owned(),
                })
            }
        }

        specs::NodeKind::Ref(name) => {
            let referenced = specs::DEFS
                .iter()
                .find(|(definition_name, _)| *definition_name == name)
                .map(|(_, definition)| *definition)
                .unwrap_or_else(|| panic!("unresolved $defs ref {name}"));
            validate_node(referenced, value, path)
        }
    }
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

    validate_node(specs::ENVELOPE, value, "")?;
    validate_node(spec.body, value, "")?;

    Ok(Unified1217ValidationReport {
        spec,
        conditionals_total: spec.conditions.len(),
        conditionals_evaluated: spec.conditions.len(),
    })
}
