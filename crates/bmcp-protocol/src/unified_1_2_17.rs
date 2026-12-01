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

    Ok(Unified1217ValidationReport {
        spec,
        conditionals_total: spec.conditions.len(),
        conditionals_evaluated: spec.conditions.len(),
    })
}
