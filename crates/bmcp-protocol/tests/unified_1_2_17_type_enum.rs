use bmcp_protocol::unified_1_2_17::{
    validate_unified_1_2_17_envelope,
    Unified1217Error,
};
use serde_json::Value;
use std::fs;

const INVALID_FIXTURES: &str = concat!(
    env!("CARGO_MANIFEST_DIR"),
    "/../../08-bmcp-protocol/tests/conformance/unified_1_2_17/fixtures/invalid/"
);

fn read_fixture(name: &str) -> Value {
    let path = format!("{INVALID_FIXTURES}{name}");
    let contents = fs::read_to_string(path).expect("read invalid fixture");
    serde_json::from_str(&contents).expect("parse invalid fixture")
}

#[test]
fn g2_negative_fixtures_are_rejected() {
    let owner_authority =
        read_fixture("neg_owner_authority_not_in_enum.json");

    match validate_unified_1_2_17_envelope(&owner_authority) {
        Err(Unified1217Error::EnumMismatch {
            field,
            allowed,
            ..
        }) => {
            assert_eq!(field, "owner_authority");
            assert_eq!(
                allowed,
                &["COC", "I", "D", "C", "STORAGE", "H"]
            );
        }
        other => panic!(
            "expected owner_authority EnumMismatch, got {other:?}"
        ),
    }

    let manifest_members =
        read_fixture("neg_reconciliation_members_not_array.json");

    assert_eq!(
        validate_unified_1_2_17_envelope(&manifest_members),
        Err(Unified1217Error::FieldTypeMismatch {
            field: "manifest_members",
            expected: "array",
            actual: "object",
        })
    );
}
