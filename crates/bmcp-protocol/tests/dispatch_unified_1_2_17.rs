use bmcp_protocol::parse_dispatch;
use bmcp_protocol::unified_1_2_17::{
    specs::{BranchSpec, Trigger, BRANCHES, DECLARED_TYPES, ENVELOPE_FIELDS},
    Unified1217Error,
};
use bmcp_protocol::{DispatchError, DispatchMessage, DispatchValidationState};
use serde_json::{json, Map, Value};

fn set_string(object: &mut Map<String, Value>, field: &str, value: &str) {
    object.insert(field.to_owned(), Value::String(value.to_owned()));
}

fn trigger_matches(trigger: &Trigger, value: &Value) -> bool {
    match trigger {
        Trigger::Const(expected) => value.as_str() == Some(expected),
        Trigger::Enum(allowed) => value
            .as_str()
            .is_some_and(|actual| allowed.contains(&actual)),
        Trigger::IsNull => value.is_null(),
        Trigger::IsString => value.is_string(),
    }
}

fn pattern_sample(pattern: &str) -> &'static str {
    match pattern {
        "^[0-9a-f]{64}$" => {
            "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        }
        "^(0|[1-9][0-9]*)$" => "1",
        _ => panic!("unsupported envelope pattern in test fixture: {pattern}"),
    }
}

fn minimal_valid_message(spec: &BranchSpec) -> Value {
    let mut object = Map::new();

    for field in spec
        .envelope_required
        .iter()
        .chain(spec.branch_required.iter())
    {
        set_string(&mut object, field, "fixture");
    }

    set_string(&mut object, "message_type", spec.message_type);

    for (field, allowed) in spec.enums {
        set_string(&mut object, field, allowed[0]);
    }

    for rule in ENVELOPE_FIELDS {
        if let Some(allowed) = rule.allowed {
            if let Some(first) = allowed.first() {
                set_string(&mut object, rule.field, first);
            }
        }
    }

    loop {
        let mut changed = false;

        for condition in spec.conditions {
            let trigger_value = object.get(condition.field).cloned().unwrap_or(Value::Null);

            if !trigger_matches(&condition.trigger, &trigger_value) {
                continue;
            }

            for field in condition.then_required {
                if !object.contains_key(*field) {
                    set_string(&mut object, field, "fixture");
                    changed = true;
                }
            }

            for field in condition.then_forbidden {
                if object.remove(*field).is_some() {
                    changed = true;
                }
            }

            for (field, expected) in condition.then_consts {
                let expected_value = Value::String((*expected).to_owned());
                if object.get(*field) != Some(&expected_value) {
                    object.insert((*field).to_owned(), expected_value);
                    changed = true;
                }
            }
        }

        if !changed {
            break;
        }
    }

    for rule in ENVELOPE_FIELDS {
        if let Some(expected) = rule.const_value {
            set_string(&mut object, rule.field, expected);
        }

        if let Some(expected) = rule.type_name {
            match expected {
                "string" => {
                    if !object
                        .get(rule.field)
                        .is_some_and(Value::is_string)
                    {
                        set_string(&mut object, rule.field, "fixture");
                    }
                }
                other => panic!(
                    "unsupported envelope field type in test fixture: {} = {other}",
                    rule.field
                ),
            }
        }

        if let Some(pattern) = rule.pattern {
            set_string(&mut object, rule.field, pattern_sample(pattern));
        }
    }

    for (field, value_type, nullable) in DECLARED_TYPES {
        if !spec.declared.contains(field) {
            continue;
        }

        let valid = object.get(*field).is_some_and(|value| {
            match (*value_type, value) {
                ("object", Value::Object(_)) => true,
                ("array", Value::Array(_)) => true,
                ("string", Value::String(_)) => true,
                ("integer", Value::Number(n)) => n.is_i64(),
                ("number", Value::Number(_)) => true,
                ("boolean", Value::Bool(_)) => true,
                ("null", Value::Null) => true,
                (_, Value::Null) if *nullable => true,
                _ => false,
            }
        });

        if !valid {
            let sample = match *value_type {
                "object" => json!({}),
                "array" => json!([]),
                "string" => json!("fixture"),
                "integer" | "number" => json!(0),
                "boolean" => json!(false),
                "null" => Value::Null,
                _ => json!("fixture"),
            };
            object.insert((*field).to_owned(), sample);
        }
    }

    // The branch discriminator must remain authoritative after envelope rules.
    set_string(&mut object, "message_type", spec.message_type);

    Value::Object(object)
}

fn branch(message_type: &str) -> &'static BranchSpec {
    BRANCHES
        .iter()
        .find(|spec| spec.message_type == message_type)
        .expect("branch must exist in unified 1.2.17 specs")
}

fn dispatch_error(value: &Value) -> DispatchError {
    let raw = serde_json::to_vec(value).unwrap();
    parse_dispatch(&raw).expect_err("message must be rejected")
}

fn assert_validated(spec: &'static BranchSpec) {
    let value = minimal_valid_message(spec);
    let raw = serde_json::to_vec(&value).unwrap();

    let message = parse_dispatch(&raw).expect("valid unified message");

    assert_eq!(message.message_type(), spec.message_type);
    assert_eq!(
        message.validation_state(),
        DispatchValidationState::SemanticallyValidated
    );
    assert!(!message.is_structurally_unvalidated());

    match message {
        DispatchMessage::Unified1217Validated(validated) => {
            assert_eq!(validated.branch.message_type, spec.message_type);
            assert_eq!(validated.value, value);
        }
        other => panic!("expected unified validated variant, got {other:?}"),
    }
}

#[test]
fn all_eleven_unified_branches_validate() {
    assert_eq!(BRANCHES.len(), 11);

    for spec in BRANCHES {
        assert_validated(spec);
    }
}

#[test]
fn discriminator_only_unified_message_is_rejected() {
    let error = dispatch_error(&serde_json::json!({
        "message_type": "COC_RECOVERY_CUTOFF_BATCH"
    }));

    assert!(matches!(error, DispatchError::InvalidUnified1217(_)));
}

#[test]
fn missing_payload_digest_is_reported() {
    let spec = branch("COC_RECOVERY_CUTOFF_BATCH");
    let mut value = minimal_valid_message(spec);

    value.as_object_mut().unwrap().remove("payload_digest");

    let error = dispatch_error(&value);

    match error {
        DispatchError::InvalidUnified1217(Unified1217Error::MissingRequiredField {
            field, ..
        }) => assert_eq!(field, "payload_digest"),
        other => panic!("expected missing payload_digest error, got {other:?}"),
    }
}

#[test]
fn commit_won_requires_receipt_consumption_proof() {
    let spec = branch("JF10_I_TERMINAL_DECISION_OBSERVED");
    let mut value = minimal_valid_message(spec);

    value
        .as_object_mut()
        .unwrap()
        .remove("receipt_consumption_proof_ref");

    let error = dispatch_error(&value);

    assert!(matches!(
        error,
        DispatchError::InvalidUnified1217(Unified1217Error::MissingRequiredField {
            field: "receipt_consumption_proof_ref",
            ..
        })
    ));
}

#[test]
fn committed_rejects_non_publication_proof() {
    let spec = branch("JF10_STORAGE_PARTICIPANT_RESOLVED");
    let mut value = minimal_valid_message(spec);

    let object = value.as_object_mut().unwrap();
    object.insert(
        "storage_resolution_outcome".to_owned(),
        Value::String("COMMITTED".to_owned()),
    );
    object.insert(
        "publication_receipt_ref".to_owned(),
        Value::String("fixture".to_owned()),
    );
    object.insert(
        "non_publication_proof_ref".to_owned(),
        Value::String("fixture".to_owned()),
    );

    let error = dispatch_error(&value);

    assert!(matches!(
        error,
        DispatchError::InvalidUnified1217(Unified1217Error::ForbiddenFieldPresent {
            field: "non_publication_proof_ref"
        })
    ));
}

#[test]
fn not_invoked_rejects_provider_receipt() {
    let spec = branch("C_PROVIDER_OUTCOME_RECORDED");
    let mut value = minimal_valid_message(spec);

    let object = value.as_object_mut().unwrap();
    object.insert(
        "provider_outcome".to_owned(),
        Value::String("NOT_INVOKED".to_owned()),
    );
    object.insert(
        "provider_receipt_ref".to_owned(),
        Value::String("fixture".to_owned()),
    );
    object.insert(
        "not_invoked_proof_ref".to_owned(),
        Value::String("fixture".to_owned()),
    );

    let error = dispatch_error(&value);

    assert!(matches!(
        error,
        DispatchError::InvalidUnified1217(Unified1217Error::ForbiddenFieldPresent {
            field: "provider_receipt_ref"
        })
    ));
}

fn assert_root_discriminator_only(message_type: &str) {
    let value = serde_json::json!({
        "message_type": message_type,
        "envelope": {
            "preserved": true
        }
    });

    let raw = serde_json::to_vec(&value).unwrap();
    let message = parse_dispatch(&raw).expect("legacy dispatch should succeed");

    assert_eq!(message.message_type(), message_type);
    assert_eq!(
        message.validation_state(),
        DispatchValidationState::RootDiscriminatorOnly
    );
    assert!(message.is_structurally_unvalidated());
}

#[test]
fn legacy_coc_participant_manifest_remains_unvalidated() {
    assert_root_discriminator_only("COC_PARTICIPANT_MANIFEST");
}

#[test]
fn legacy_i_jf10_terminal_decision_remains_unvalidated() {
    assert_root_discriminator_only("I_JF10_TERMINAL_DECISION_OBSERVED");
}

#[test]
fn legacy_storage_resolution_proof_remains_unvalidated() {
    assert_root_discriminator_only("Storage.StorageResolutionProof");
}
