//! Table-driven validator for the Unified COC/JF-10 schema 1.2.17 envelope.
//! Branch constraints are sourced exclusively from the generated `specs` table.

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
    FieldTypeMismatch {
        field: &'static str,
        expected: &'static str,
        actual: &'static str,
    },
    PatternMismatch {
        field: &'static str,
        pattern: &'static str,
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
            Self::FieldTypeMismatch {
                field,
                expected,
                actual,
            } => {
                write!(
                    f,
                    "{field}: expected JSON type {expected}, got {actual}"
                )
            }
            Self::PatternMismatch {
                field,
                pattern,
                actual,
            } => {
                write!(
                    f,
                    "{field}: value {actual} does not satisfy pattern {pattern}"
                )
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
        }
    }
}

impl Error for Unified1217Error {}

fn missing(spec: &'static specs::BranchSpec, field: &'static str) -> Unified1217Error {
    Unified1217Error::MissingRequiredField {
        message_type: spec.message_type,
        field,
    }
}

fn json_type_name(value: &Value) -> &'static str {
    match value {
        Value::Null => "null",
        Value::Bool(_) => "boolean",
        Value::Number(_) => "number",
        Value::String(_) => "string",
        Value::Array(_) => "array",
        Value::Object(_) => "object",
    }
}

/// Returns whether a value satisfies a schema pattern.
///
/// Only explicitly implemented schema patterns are accepted. Unknown pattern
/// forms fail closed and reject the message rather than silently skipping
/// validation. This boundary ensures that adding a new schema pattern requires
/// an explicit implementation here before messages using it can be accepted.
fn pattern_matches(pattern: &str, value: &str) -> bool {
    match pattern {
        "^[0-9a-f]{64}$" => is_lower_hex_64(value),
        "^(0|[1-9][0-9]*)$" => is_canonical_unsigned_decimal(value),
        _ => false,
    }
}

fn is_lower_hex_64(value: &str) -> bool {
    value.len() == 64
        && value
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
}

fn is_canonical_unsigned_decimal(value: &str) -> bool {
    !value.is_empty()
        && value.bytes().all(|byte| byte.is_ascii_digit())
        && (value == "0" || !value.starts_with('0'))
}

fn validate_envelope_fields(
    object: &serde_json::Map<String, Value>,
) -> Result<(), Unified1217Error> {
    for rule in specs::ENVELOPE_FIELDS {
        let Some(value) = object.get(rule.field) else {
            continue;
        };

        if let Some(expected) = rule.const_value {
            if value.as_str() != Some(expected) {
                return Err(Unified1217Error::ConstMismatch {
                    field: rule.field,
                    expected,
                    actual: value.to_string(),
                });
            }
        }

        if let Some(expected) = rule.type_name {
            let matches = match expected {
                "string" => value.is_string(),
                _ => false,
            };

            if !matches {
                return Err(Unified1217Error::FieldTypeMismatch {
                    field: rule.field,
                    expected,
                    actual: json_type_name(value),
                });
            }
        }

        if let Some(pattern) = rule.pattern {
            let actual = value.as_str().unwrap_or("");

            if !pattern_matches(pattern, actual) {
                return Err(Unified1217Error::PatternMismatch {
                    field: rule.field,
                    pattern,
                    actual: value.to_string(),
                });
            }
        }

        if let Some(allowed) = rule.allowed {
            let matches = value
                .as_str()
                .is_some_and(|actual| allowed.contains(&actual));

            if !matches {
                return Err(Unified1217Error::EnumMismatch {
                    field: rule.field,
                    allowed,
                    actual: value.to_string(),
                });
            }
        }
    }

    Ok(())
}

fn validate_declared_types(
    object: &serde_json::Map<String, Value>,
) -> Result<(), Unified1217Error> {
    for (field, expected, nullable) in specs::DECLARED_TYPES {
        let Some(value) = object.get(*field) else {
            continue;
        };

        if *nullable && value.is_null() {
            continue;
        }

        let matches = match *expected {
            "array" => value.is_array(),
            "object" => value.is_object(),
            "integer" => value
                .as_f64()
                .is_some_and(|number| number.fract() == 0.0),
            "boolean" => value.is_boolean(),
            _ => false,
        };

        if !matches {
            return Err(Unified1217Error::FieldTypeMismatch {
                field,
                expected,
                actual: json_type_name(value),
            });
        }
    }

    Ok(())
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

    validate_envelope_fields(object)?;

    validate_declared_types(object)?;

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

    Ok(Unified1217ValidationReport {
        spec,
        conditionals_total: spec.conditions.len(),
        conditionals_evaluated: spec.conditions.len(),
    })
}
