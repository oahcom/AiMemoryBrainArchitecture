use bmcp_protocol::unified_1_2_17::{
    validate_unified_1_2_17_envelope, Unified1217Error,
};
use serde_json::{json, Value};
use std::{fs, path::PathBuf};

fn fixture_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join(
        "../../08-bmcp-protocol/tests/conformance/unified_1_2_17/fixtures",
    )
}

fn read_json(path: PathBuf) -> Value {
    let contents = fs::read_to_string(&path)
        .unwrap_or_else(|error| panic!("cannot read {}: {error}", path.display()));
    serde_json::from_str(&contents)
        .unwrap_or_else(|error| panic!("invalid JSON {}: {error}", path.display()))
}

#[test]
fn every_authoritative_invalid_fixture_is_rejected() {
    let root = fixture_root();
    let expected = read_json(root.join("expected.json"));
    let invalid = expected["invalid"]
        .as_object()
        .expect("expected.json invalid must be an object");

    assert_eq!(invalid.len(), 20);

    for filename in invalid.keys() {
        let value = read_json(root.join("invalid").join(filename));
        let result = validate_unified_1_2_17_envelope(&value);

        assert!(
            result.is_err(),
            "Rust validator accepted invalid fixture {filename}: {value}"
        );
    }
}

#[test]
fn legacy_inventory_alias_is_rejected_by_nested_required() {
    let root = fixture_root();
    let value = read_json(
        root.join("invalid")
            .join("neg_i_snapshot_legacy_inventory_alias.json"),
    );

    match validate_unified_1_2_17_envelope(&value) {
        Err(Unified1217Error::SchemaViolation {
            keyword,
            instance_path,
            ..
        }) => {
            assert_eq!(keyword, "required");
            assert!(
                instance_path.contains("/owner_snapshots/I/owner_specific_high_waters"),
                "unexpected nested required path: {instance_path}"
            );
        }
        other => panic!(
            "legacy inventory alias must fail nested required validation, got {other:?}"
        ),
    }
}

#[test]
fn owner_specific_high_waters_rejects_leaf_additional_property() {
    let root = fixture_root();
    let mut value = read_json(
        root.join("valid")
            .join("coc_recovery_cutoff_batch.json"),
    );

    let leaf = value
        .get_mut("owner_snapshots")
        .and_then(Value::as_object_mut)
        .and_then(|snapshots| snapshots.get_mut("I"))
        .and_then(Value::as_object_mut)
        .and_then(|snapshot| snapshot.get_mut("owner_specific_high_waters"))
        .and_then(Value::as_object_mut)
        .expect("valid fixture must contain I owner-specific high-waters object");

    leaf.insert("zz_leaf_probe".to_owned(), json!("x"));

    match validate_unified_1_2_17_envelope(&value) {
        Err(Unified1217Error::SchemaViolation {
            keyword,
            instance_path,
            ..
        }) => {
            assert_eq!(keyword, "additionalProperties");
            assert!(
                instance_path.ends_with("/owner_specific_high_waters"),
                "additionalProperties must fail at the leaf object, got {instance_path}"
            );
        }
        other => panic!(
            "owner_specific_high_waters accepted zz_leaf_probe: {other:?}"
        ),
    }
}

#[test]
fn nested_minimum_is_enforced() {
    let root = fixture_root();
    let mut value = read_json(
        root.join("valid")
            .join("coc_recovery_cutoff_batch.json"),
    );

    value["owner_snapshots"]["D"]["request_count"] = json!(-1);

    assert!(matches!(
        validate_unified_1_2_17_envelope(&value),
        Err(Unified1217Error::SchemaViolation {
            keyword,
            ..
        }) if keyword == "minimum"
    ));
}

#[test]
fn nested_required_is_enforced_for_owner_snapshots() {
    let root = fixture_root();
    let mut value = read_json(
        root.join("valid")
            .join("coc_recovery_cutoff_batch.json"),
    );

    value["owner_snapshots"]
        .as_object_mut()
        .expect("owner_snapshots object")
        .remove("C");

    assert!(matches!(
        validate_unified_1_2_17_envelope(&value),
        Err(Unified1217Error::SchemaViolation {
            keyword,
            ..
        }) if keyword == "required"
    ));
}

#[test]
fn nested_manifest_items_one_of_is_enforced() {
    let root = fixture_root();
    let mut value = read_json(
        root.join("valid")
            .join("participant_set_reconciliation.json"),
    );

    value["manifest_members"] = json!("not-an-array");

    assert!(matches!(
        validate_unified_1_2_17_envelope(&value),
        Err(Unified1217Error::SchemaViolation {
            keyword,
            ..
        }) if keyword == "type"
    ));
}

#[test]
fn nested_owner_high_waters_one_of_is_enforced() {
    let root = fixture_root();
    let mut value = read_json(
        root.join("valid")
            .join("coc_recovery_cutoff_batch.json"),
    );

    value["owner_snapshots"]["I"]["owner_specific_high_waters"] =
        json!({"unexpected": "value"});

    assert!(validate_unified_1_2_17_envelope(&value).is_err());
}

#[test]
fn nested_digest_pattern_is_enforced() {
    let root = fixture_root();
    let mut value = read_json(
        root.join("valid")
            .join("coc_recovery_cutoff_batch.json"),
    );

    value["owner_snapshots"]["I"]["owner_specific_high_waters"]
        ["registry_snapshot_digest"] = json!("A".repeat(64));

    assert!(validate_unified_1_2_17_envelope(&value).is_err());
}

#[test]
fn nested_array_minimum_and_uniqueness_are_enforced() {
    let root = fixture_root();
    let mut value = read_json(
        root.join("valid")
            .join("participant_set_reconciliation.json"),
    );

    value["manifest_members"] = json!([{}, {}]);

    assert!(validate_unified_1_2_17_envelope(&value).is_err());
}

fn assert_schema_violation_at(
    value: &Value,
    expected_keyword: &str,
    expected_path_suffix: &str,
) {
    match validate_unified_1_2_17_envelope(value) {
        Err(Unified1217Error::SchemaViolation {
            keyword,
            instance_path,
            ..
        }) => {
            assert_eq!(keyword, expected_keyword);
            assert!(
                instance_path.ends_with(expected_path_suffix),
                "expected instance path suffix {expected_path_suffix}, got {instance_path}"
            );
        }
        other => panic!(
            "expected SchemaViolation keyword={expected_keyword} at path suffix \
             {expected_path_suffix}, got {other:?}"
        ),
    }
}

#[test]
fn owner_snapshot_i_then_requires_i_high_waters() {
    let root = fixture_root();
    let mut value = read_json(
        root.join("valid")
            .join("coc_recovery_cutoff_batch.json"),
    );

    value["owner_snapshots"]["I"]["owner"] = json!("D");

    assert_schema_violation_at(
        &value,
        "required",
        "/owner_snapshots/I/owner_specific_high_waters",
    );
}

#[test]
fn owner_snapshot_d_then_requires_d_high_waters() {
    let root = fixture_root();
    let mut value = read_json(
        root.join("valid")
            .join("coc_recovery_cutoff_batch.json"),
    );

    value["owner_snapshots"]["D"]["owner"] = json!("C");

    assert_schema_violation_at(
        &value,
        "required",
        "/owner_snapshots/D/owner_specific_high_waters",
    );
}

#[test]
fn owner_snapshot_c_then_requires_c_high_waters() {
    let root = fixture_root();
    let mut value = read_json(
        root.join("valid")
            .join("coc_recovery_cutoff_batch.json"),
    );

    value["owner_snapshots"]["C"]["owner"] = json!("I");

    assert_schema_violation_at(
        &value,
        "required",
        "/owner_snapshots/C/owner_specific_high_waters",
    );
}

#[test]
fn date_time_format_is_enforced() {
    let root = fixture_root();
    let mut value = read_json(
        root.join("valid")
            .join("coc_recovery_cutoff_batch.json"),
    );

    value["created_at"] = json!("not-a-date");

    assert_schema_violation_at(&value, "format", "/created_at");
}

#[test]
fn reference_min_length_is_enforced() {
    let root = fixture_root();
    let mut value = read_json(
        root.join("valid")
            .join("coc_recovery_cutoff_batch.json"),
    );

    value["sender_authority_ref"] = json!("");

    assert_schema_violation_at(&value, "minLength", "/sender_authority_ref");
}

#[test]
fn reference_max_length_is_enforced() {
    let root = fixture_root();
    let mut value = read_json(
        root.join("valid")
            .join("coc_recovery_cutoff_batch.json"),
    );

    value["sender_authority_ref"] = json!("x".repeat(513));

    assert_schema_violation_at(&value, "maxLength", "/sender_authority_ref");
}

#[test]
fn owner_release_refs_min_items_is_enforced() {
    let root = fixture_root();
    let mut value = read_json(
        root.join("valid")
            .join("recovery_epoch_completed.json"),
    );

    value["owner_release_refs"] = json!([
        "COC:record:43",
        "COC:record:44"
    ]);

    assert_schema_violation_at(&value, "minItems", "/owner_release_refs");
}

#[test]
fn owner_admission_bindings_unique_items_is_enforced() {
    let root = fixture_root();
    let mut value = read_json(
        root.join("valid")
            .join("participant_set_reconciliation.json"),
    );

    let digest = "a".repeat(64);
    let binding = json!({
        "owner_kind": "I",
        "owner_admission_ref": "I:admission:1",
        "owner_entry_ref": "I:entry:1",
        "owner_ledger_ref": "I:ledger:1",
        "owner_ledger_version": "I:ledger-version:1",
        "owner_local_sequence": "I:sequence:1",
        "owner_high_water": "I:high-water:1",
        "owner_entry_digest": digest,
        "owner_ledger_root": "b".repeat(64),
        "owner_snapshot_ref": "I:snapshot:1",
        "owner_snapshot_digest": "c".repeat(64),
        "owner_snapshot_attestation_ref": "I:attestation:1",
        "owner_snapshot_attestation_digest": "d".repeat(64),
        "operation_digest": "e".repeat(64),
        "scope_binding_digest": "f".repeat(64),
        "coc_participant_intent_ref": "COC:participant-intent:1",
        "owner_snapshot_membership_proof_ref": "I:membership-proof:1",
        "owner_snapshot_membership_proof_digest": "1".repeat(64)
    });

    let participant = json!({
        "participant_intent_ref": "COC:participant-intent:1",
        "transaction_ref": "transaction:1",
        "request_digest": "2".repeat(64),
        "owner_boundary_ref": "I:boundary:1",
        "policy_domain_ref": "policy-domain:main",
        "participant_tuple_digest": "3".repeat(64),
        "participant_owner": "I",
        "member_kind": "COC_PARTICIPANT",
        "owner_admission_bindings": [
            binding.clone(),
            binding
        ]
    });

    value["manifest_members"] = json!([participant]);

    assert_schema_violation_at(
        &value,
        "uniqueItems",
        "/manifest_members/0/owner_admission_bindings",
    );
}

#[test]
fn authoritative_owner_high_waters_leaf_extra_property_fixture_is_rejected() {
    let root = fixture_root();
    let value = read_json(
        root.join("invalid")
            .join("neg_owner_high_waters_leaf_extra_property.json"),
    );

    assert_schema_violation_at(
        &value,
        "additionalProperties",
        "/owner_snapshots/I/owner_specific_high_waters",
    );
}
