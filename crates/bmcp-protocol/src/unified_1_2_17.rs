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
    FieldNotObject {
        field: &'static str,
    },
    NestedFieldNotObject {
        field: &'static str,
        key: &'static str,
    },
    FieldNotArray {
        field: &'static str,
    },
    FieldNotString {
        field: &'static str,
    },
    ObjectRequiredViolation {
        field: &'static str,
        missing: &'static str,
    },
    NestedObjectRequiredViolation {
        field: &'static str,
        key: &'static str,
        missing: &'static str,
    },
    ArrayMinItemsViolation {
        field: &'static str,
        minimum: usize,
        actual: usize,
    },
    StringPatternViolation {
        field: &'static str,
        pattern: specs::StringPattern,
        actual: String,
    },
    ArrayItemDiscriminatorViolation {
        field: &'static str,
        index: usize,
        discriminator: &'static str,
        allowed: &'static [&'static str],
        actual: String,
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
            Self::FieldNotObject { field } => {
                write!(f, "{field}: value must be an object")
            }
            Self::NestedFieldNotObject { field, key } => {
                write!(f, "{field}.{key}: value must be an object")
            }
            Self::FieldNotArray { field } => {
                write!(f, "{field}: value must be an array")
            }
            Self::FieldNotString { field } => {
                write!(f, "{field}: value must be a string")
            }
            Self::ObjectRequiredViolation { field, missing } => {
                write!(f, "{field}: object is missing required key {missing}")
            }
            Self::NestedObjectRequiredViolation {
                field,
                key,
                missing,
            } => {
                write!(f, "{field}.{key}: object is missing required key {missing}")
            }
            Self::ArrayMinItemsViolation {
                field,
                minimum,
                actual,
            } => {
                write!(
                    f,
                    "{field}: requires at least {minimum} items, got {actual}"
                )
            }
            Self::StringPatternViolation {
                field,
                pattern,
                actual,
            } => {
                write!(f, "{field}: value {actual:?} does not match {pattern:?}")
            }
            Self::ArrayItemDiscriminatorViolation {
                field,
                index,
                discriminator,
                allowed,
                actual,
            } => {
                write!(
                    f,
                    "{field}[{index}].{discriminator}: value {actual:?} is not one of {allowed:?}"
                )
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

fn is_sha256(value: &str) -> bool {
    value.len() == 64
        && value
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
}

fn pattern_matches(pattern: specs::StringPattern, value: &str) -> bool {
    match pattern {
        specs::StringPattern::LowerHex64 => is_sha256(value),
    }
}

fn validate_field_constraints(
    spec: &'static specs::BranchSpec,
    object: &serde_json::Map<String, Value>,
) -> Result<(), Unified1217Error> {
    for constraint in spec.field_constraints {
        match *constraint {
            specs::FieldConstraint::ObjectRequired { field, required } => {
                let Some(value) = object.get(field) else {
                    continue;
                };
                let Some(nested) = value.as_object() else {
                    return Err(Unified1217Error::FieldNotObject { field });
                };
                for required_field in required {
                    if !nested.contains_key(*required_field) {
                        return Err(Unified1217Error::ObjectRequiredViolation {
                            field,
                            missing: required_field,
                        });
                    }
                }
            }
            specs::FieldConstraint::NestedObjectRequired {
                field,
                key,
                required,
            } => {
                let Some(value) = object.get(field) else {
                    continue;
                };
                let Some(nested) = value.as_object() else {
                    return Err(Unified1217Error::FieldNotObject { field });
                };
                let Some(child_value) = nested.get(key) else {
                    continue;
                };
                let Some(child) = child_value.as_object() else {
                    return Err(Unified1217Error::NestedFieldNotObject { field, key });
                };
                for required_field in required {
                    if !child.contains_key(*required_field) {
                        return Err(Unified1217Error::NestedObjectRequiredViolation {
                            field,
                            key,
                            missing: required_field,
                        });
                    }
                }
            }
            specs::FieldConstraint::ArrayMinItems { field, minimum } => {
                let Some(value) = object.get(field) else {
                    continue;
                };
                let Some(items) = value.as_array() else {
                    return Err(Unified1217Error::FieldNotArray { field });
                };
                if items.len() < minimum {
                    return Err(Unified1217Error::ArrayMinItemsViolation {
                        field,
                        minimum,
                        actual: items.len(),
                    });
                }
            }
            specs::FieldConstraint::StringPattern { field, pattern } => {
                let Some(value) = object.get(field) else {
                    continue;
                };
                let Some(actual) = value.as_str() else {
                    return Err(Unified1217Error::FieldNotString { field });
                };
                if !pattern_matches(pattern, actual) {
                    return Err(Unified1217Error::StringPatternViolation {
                        field,
                        pattern,
                        actual: actual.to_owned(),
                    });
                }
            }
            specs::FieldConstraint::ArrayItemDiscriminator {
                field,
                discriminator,
                allowed,
            } => {
                let Some(value) = object.get(field) else {
                    continue;
                };
                let Some(items) = value.as_array() else {
                    continue;
                };
                for (index, item) in items.iter().enumerate() {
                    let Some(item_object) = item.as_object() else {
                        return Err(Unified1217Error::ArrayItemDiscriminatorViolation {
                            field,
                            index,
                            discriminator,
                            allowed,
                            actual: item.to_string(),
                        });
                    };
                    let actual = item_object
                        .get(discriminator)
                        .and_then(Value::as_str)
                        .unwrap_or("");
                    if !allowed.contains(&actual) {
                        return Err(Unified1217Error::ArrayItemDiscriminatorViolation {
                            field,
                            index,
                            discriminator,
                            allowed,
                            actual: actual.to_owned(),
                        });
                    }
                }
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

    for field in spec.envelope_required.iter().chain(spec.branch_required) {
        if !object.contains_key(*field) {
            return Err(missing(spec, field));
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

    validate_field_constraints(spec, object)?;

    Ok(Unified1217ValidationReport {
        spec,
        conditionals_total: spec.conditions.len(),
        conditionals_evaluated: spec.conditions.len(),
    })
}
