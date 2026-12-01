use bmcp_protocol::parse_dispatch;
use bmcp_protocol::unified_1_2_17::{
    specs::{BranchSpec, Node, NodeKind, ObjectSpec, Trigger, BRANCHES, DEFS, ENVELOPE},
    Unified1217Error,
};
use bmcp_protocol::{DispatchError, DispatchMessage, DispatchValidationState};
use serde_json::{json, Map, Value};

fn set_string(object: &mut Map<String, Value>, field: &str, value: &str) {
    object.insert(field.to_owned(), Value::String(value.to_owned()));
}

fn object_spec(node: &'static Node) -> &'static ObjectSpec {
    match node.kind {
        NodeKind::Object(spec) => spec,
        _ => panic!("generated branch schema node must be an object"),
    }
}

fn property_node(spec: &'static ObjectSpec, field: &str) -> Option<&'static Node> {
    spec.properties
        .iter()
        .find_map(|(name, node)| (*name == field).then_some(*node))
}

fn sample_value(node: &'static Node) -> Value {
    match node.kind {
        NodeKind::Any => json!("fixture"),
        NodeKind::Const(value) => json!(value),
        NodeKind::Enum(allowed) => json!(allowed[0]),
        NodeKind::String {
            pattern,
            format,
            min_length,
            ..
        }
        | NodeKind::NullableString {
            pattern,
            format,
            min_length,
            ..
        } => {
            let value = match (pattern, format) {
                (Some(bmcp_protocol::unified_1_2_17::specs::PatternKind::Sha256LowerHex), _) => {
                    "0".repeat(64)
                }
                (
                    Some(bmcp_protocol::unified_1_2_17::specs::PatternKind::NonNegativeDecimal),
                    _,
                ) => "0".to_owned(),
                (_, Some(bmcp_protocol::unified_1_2_17::specs::FormatKind::DateTime)) => {
                    "2026-12-01T00:00:00Z".to_owned()
                }
                _ => "x".to_owned(),
            };
            let minimum = min_length.unwrap_or(0);
            Value::String(if value.len() < minimum {
                format!("{}{}", value, "x".repeat(minimum - value.len()))
            } else {
                value
            })
        }
        NodeKind::Integer { minimum } => json!(minimum.unwrap_or(0)),
        NodeKind::Boolean => json!(false),
        NodeKind::Null => Value::Null,
        NodeKind::Array {
            items, min_items, ..
        } => {
            let length = min_items.unwrap_or(0);
            let mut values = Vec::with_capacity(length);
            for _ in 0..length {
                values.push(items.map_or_else(|| json!("fixture"), sample_value));
            }
            Value::Array(values)
        }
        NodeKind::Object(spec) => {
            let mut object = Map::new();
            for field in spec.required {
                let value =
                    property_node(spec, field).map_or_else(|| json!("fixture"), sample_value);
                object.insert((*field).to_owned(), value);
            }
            Value::Object(object)
        }
        NodeKind::OneOf(alternatives) => sample_value(alternatives[0]),
        NodeKind::Ref(name) => {
            let definition = DEFS
                .iter()
                .find_map(|(definition_name, definition)| {
                    (*definition_name == name).then_some(*definition)
                })
                .unwrap_or_else(|| panic!("generated schema reference {name} must resolve"));
            sample_value(definition)
        }
    }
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

fn minimal_valid_message(spec: &BranchSpec) -> Value {
    let envelope = object_spec(ENVELOPE);
    let body = object_spec(spec.body);
    let mut object = Map::new();

    for field in envelope.required {
        let value = property_node(envelope, field).map_or_else(|| json!("fixture"), sample_value);
        object.insert((*field).to_owned(), value);
    }

    for field in body.required {
        let value = property_node(body, field).map_or_else(|| json!("fixture"), sample_value);
        object.insert((*field).to_owned(), value);
    }

    object.insert("message_type".to_owned(), json!(spec.message_type));

    for (field, expected) in spec.envelope_consts {
        set_string(&mut object, field, expected);
    }

    for (field, allowed) in spec.enums {
        object.insert((*field).to_owned(), json!(allowed[0]));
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
                    let value = property_node(body, field)
                        .or_else(|| property_node(envelope, field))
                        .map_or_else(|| json!("fixture"), sample_value);
                    object.insert((*field).to_owned(), value);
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
