use bmcp_protocol::unified_1_2_17::{validate_unified_1_2_17_envelope, Unified1217Error};
use serde_json::{json, Value};
use std::{fs, path::PathBuf};

fn fixture_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../08-bmcp-protocol/tests/conformance/unified_1_2_17/fixtures")
}

fn read_json(path: PathBuf) -> Value {
    let contents = fs::read_to_string(&path)
        .unwrap_or_else(|error| panic!("cannot read {}: {error}", path.display()));
    serde_json::from_str(&contents)
        .unwrap_or_else(|error| panic!("invalid JSON {}: {error}", path.display()))
}

fn assert_schema_violation_at(value: &Value, expected_keyword: &str, expected_path: &str) {
    match validate_unified_1_2_17_envelope(value) {
        Err(Unified1217Error::SchemaViolation { path, keyword }) => {
            assert_eq!(keyword, expected_keyword);
            assert_eq!(path, expected_path);
        }
        other => panic!(
            "expected SchemaViolation keyword={expected_keyword} at path \
             {expected_path}, got {other:?}"
        ),
    }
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
fn legacy_inventory_alias_is_rejected_by_nested_one_of() {
    let root = fixture_root();
    let value = read_json(
        root.join("invalid")
            .join("neg_i_snapshot_legacy_inventory_alias.json"),
    );

    match validate_unified_1_2_17_envelope(&value) {
        Err(Unified1217Error::SchemaViolation { path, keyword }) => {
            assert_eq!(keyword, "oneOf");
            assert!(
                path.contains("owner_snapshots.I.owner_specific_high_waters"),
                "unexpected nested oneOf path: {path}"
            );
        }
        other => {
            panic!("legacy inventory alias must fail nested oneOf validation, got {other:?}")
        }
    }
}

#[test]
fn owner_specific_high_waters_rejects_leaf_additional_property() {
    let root = fixture_root();
    let mut value = read_json(root.join("valid").join("coc_recovery_cutoff_batch.json"));

    let leaf = value
        .get_mut("owner_snapshots")
        .and_then(Value::as_object_mut)
        .and_then(|snapshots| snapshots.get_mut("I"))
        .and_then(Value::as_object_mut)
        .and_then(|snapshot| snapshot.get_mut("owner_specific_high_waters"))
        .and_then(Value::as_object_mut)
        .expect("valid fixture must contain I owner-specific high-waters object");

    leaf.insert("zz_leaf_probe".to_owned(), json!("x"));

    assert_schema_violation_at(
        &value,
        "oneOf",
        "owner_snapshots.I.owner_specific_high_waters",
    );
}

#[test]
fn prefix_rejects_leaf_additional_property() {
    let root = fixture_root();
    let mut value = read_json(root.join("valid").join("coc_recovery_cutoff_batch.json"));

    let prefix = value
        .get_mut("prefix")
        .and_then(Value::as_object_mut)
        .expect("valid fixture must contain prefix object");

    prefix.insert("zz_prefix_probe".to_owned(), json!("x"));

    assert_schema_violation_at(&value, "additionalProperties", "prefix.zz_prefix_probe");
}

#[test]
fn nested_minimum_is_enforced() {
    let root = fixture_root();
    let mut value = read_json(root.join("valid").join("coc_recovery_cutoff_batch.json"));

    value["owner_snapshots"]["D"]["request_count"] = json!(-1);

    assert_schema_violation_at(&value, "minimum", "owner_snapshots.D.request_count");
}

#[test]
fn nested_required_is_enforced_for_owner_snapshots() {
    let root = fixture_root();
    let mut value = read_json(root.join("valid").join("coc_recovery_cutoff_batch.json"));

    value["owner_snapshots"]
        .as_object_mut()
        .expect("owner_snapshots object")
        .remove("C");

    assert_schema_violation_at(&value, "required", "owner_snapshots.C");
}

#[test]
fn nested_manifest_items_one_of_is_enforced() {
    let root = fixture_root();
    let mut value = read_json(
        root.join("valid")
            .join("participant_set_reconciliation.json"),
    );

    value["manifest_members"] = json!("not-an-array");

    assert_schema_violation_at(&value, "type", "manifest_members");
}

#[test]
fn nested_owner_high_waters_one_of_is_enforced() {
    let root = fixture_root();
    let mut value = read_json(root.join("valid").join("coc_recovery_cutoff_batch.json"));

    value["owner_snapshots"]["I"]["owner_specific_high_waters"] = json!({"unexpected": "value"});

    assert_schema_violation_at(
        &value,
        "oneOf",
        "owner_snapshots.I.owner_specific_high_waters",
    );
}

#[test]
fn nested_digest_pattern_is_enforced() {
    let root = fixture_root();
    let mut value = read_json(root.join("valid").join("coc_recovery_cutoff_batch.json"));

    value["owner_snapshots"]["I"]["owner_specific_high_waters"]["registry_snapshot_digest"] =
        json!("A".repeat(64));

    assert_schema_violation_at(
        &value,
        "oneOf",
        "owner_snapshots.I.owner_specific_high_waters",
    );
}

#[test]
fn nested_array_minimum_and_uniqueness_are_enforced() {
    let root = fixture_root();
    let mut value = read_json(
        root.join("valid")
            .join("participant_set_reconciliation.json"),
    );

    value["manifest_members"] = json!([{}, {"zz": 1}]);

    assert_schema_violation_at(&value, "oneOf", "manifest_members.0");
}

#[test]
fn owner_snapshot_i_then_requires_i_high_waters() {
    let root = fixture_root();
    let mut value = read_json(root.join("valid").join("coc_recovery_cutoff_batch.json"));

    value["owner_snapshots"]["I"]["owner"] = json!("D");

    assert_schema_violation_at(&value, "if/then", "owner_snapshots.I");
}

#[test]
fn owner_snapshot_d_then_requires_d_high_waters() {
    let root = fixture_root();
    let mut value = read_json(root.join("valid").join("coc_recovery_cutoff_batch.json"));

    value["owner_snapshots"]["D"]["owner"] = json!("C");

    assert_schema_violation_at(&value, "if/then", "owner_snapshots.D");
}

#[test]
fn owner_snapshot_c_then_requires_c_high_waters() {
    let root = fixture_root();
    let mut value = read_json(root.join("valid").join("coc_recovery_cutoff_batch.json"));

    value["owner_snapshots"]["C"]["owner"] = json!("I");

    assert_schema_violation_at(&value, "if/then", "owner_snapshots.C");
}

#[test]
fn date_time_format_is_enforced() {
    let root = fixture_root();
    let mut value = read_json(root.join("valid").join("coc_recovery_cutoff_batch.json"));

    value["created_at"] = json!("not-a-date");

    assert_schema_violation_at(&value, "format", "created_at");
}

#[test]
fn reference_min_length_is_enforced() {
    let root = fixture_root();
    let mut value = read_json(root.join("valid").join("coc_recovery_cutoff_batch.json"));

    value["sender_authority_ref"] = json!("");

    assert_schema_violation_at(&value, "minLength", "sender_authority_ref");
}

#[test]
fn reference_max_length_is_enforced() {
    let root = fixture_root();
    let mut value = read_json(root.join("valid").join("coc_recovery_cutoff_batch.json"));

    value["sender_authority_ref"] = json!("x".repeat(513));

    assert_schema_violation_at(&value, "maxLength", "sender_authority_ref");
}

#[test]
fn owner_release_refs_min_items_is_enforced() {
    let root = fixture_root();
    let mut value = read_json(root.join("valid").join("recovery_epoch_completed.json"));

    value["owner_release_refs"] = json!(["COC:record:43", "COC:record:44"]);

    assert_schema_violation_at(&value, "minItems", "owner_release_refs");
}

#[test]
fn manifest_members_unique_items_is_enforced() {
    let root = fixture_root();
    let mut value = read_json(
        root.join("valid")
            .join("participant_set_reconciliation.json"),
    );

    let member = json!({
        "participant_intent_ref": "COC:participant-intent:1",
        "transaction_ref": "COC:transaction:1",
        "request_digest": "a".repeat(64),
        "owner_boundary_ref": "COC:owner-boundary:1",
        "policy_domain_ref": "COC:policy-domain:1",
        "participant_tuple_digest": "b".repeat(64),
        "participant_owner": "C",
        "member_kind": "COC_PARTICIPANT",
        "owner_admission_bindings": []
    });

    value["manifest_members"] = json!([member.clone(), member]);

    assert_schema_violation_at(&value, "uniqueItems", "manifest_members");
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
        "oneOf",
        "owner_snapshots.I.owner_specific_high_waters",
    );
}
