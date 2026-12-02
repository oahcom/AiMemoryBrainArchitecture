// Fixture contains_mismatches intentionally preserves the baseline lookup semantics:
// expected.json keys include ".json", while fixture_name uses file_stem, so this
// metric does not guard rejection reasons; the Python conformance test guards those.
// ponytail: Future negative fixtures require only raising MIN_* lower bounds and adding their stems to REQUIRED_REJECTIONS; keep the structure unchanged.

use std::collections::{BTreeMap, BTreeSet};
use std::fs;
use std::path::{Path, PathBuf};

use bmcp_protocol::unified_1_2_17::{validate_unified_1_2_17_envelope, Unified1217Error};
use bmcp_protocol::{parse_dispatch, DispatchError};
use serde_json::{json, Value};

const FIXTURE_ROOT: &str = concat!(
    env!("CARGO_MANIFEST_DIR"),
    "/../../08-bmcp-protocol/tests/conformance/unified_1_2_17/fixtures"
);

const MIN_VALID_OK: usize = 11;
const MIN_REJECTED: usize = 19;

const REQUIRED_REJECTIONS: [&str; 19] = [
    "neg_batch_missing_owner_snapshot_c",
    "neg_created_at_not_a_string",
    "neg_i_snapshot_legacy_inventory_alias",
    "neg_missing_message_type",
    "neg_owner_authority_not_in_enum",
    "neg_payload_digest_uppercase_hex",
    "neg_provider_handoff_accepted_without_receipt",
    "neg_provider_handoff_without_origin_receipt",
    "neg_provider_null_coc_intent_without_absence_reason",
    "neg_reconciliation_members_not_array",
    "neg_release_missing_high_waters_digest",
    "neg_release_missing_owner_snapshot_ref",
    "neg_schema_id_not_bmcp_unified",
    "neg_snapshot_closed_world_extra_property",
    "neg_snapshot_negative_request_count",
    "neg_storage_resolution_outcome_not_in_enum",
    "neg_terminal_commit_without_receipt_consumption",
    "neg_terminal_outcome_not_in_enum",
    "neg_wire_schema_version_drift",
];

#[derive(Debug)]
struct FixtureReport {
    valid_ok: usize,
    valid_bad: Vec<String>,
    rejected: BTreeSet<String>,
    accepted: Vec<String>,
    contains_mismatches: usize,
    expected_invalid_names: BTreeSet<String>,
}

fn read_json(path: &Path) -> Value {
    let contents = fs::read_to_string(path)
        .unwrap_or_else(|error| panic!("failed to read {}: {error}", path.display()));

    serde_json::from_str(&contents)
        .unwrap_or_else(|error| panic!("failed to parse {}: {error}", path.display()))
}

fn json_files(directory: &Path) -> Vec<PathBuf> {
    let entries = fs::read_dir(directory).unwrap_or_else(|error| {
        panic!("failed to read directory {}: {error}", directory.display())
    });

    let mut paths = Vec::new();

    for entry in entries {
        let entry = entry.unwrap_or_else(|error| {
            panic!("failed to read entry in {}: {error}", directory.display())
        });

        let path = entry.path();

        if path
            .extension()
            .is_some_and(|extension| extension == "json")
        {
            paths.push(path);
        }
    }

    paths.sort();
    paths
}

fn fixture_name(path: &Path) -> String {
    path.file_stem()
        .and_then(|stem| stem.to_str())
        .unwrap_or_else(|| panic!("invalid fixture filename: {}", path.display()))
        .to_owned()
}

fn expected_message_contains(expected: &Value) -> BTreeMap<String, String> {
    let mut result = BTreeMap::new();

    let Some(invalid) = expected.get("invalid").and_then(Value::as_object) else {
        panic!("expected.json must contain an invalid object");
    };

    for (name, metadata) in invalid {
        if let Some(message) = metadata
            .get("message_contains")
            .and_then(Value::as_str)
            .filter(|message| !message.is_empty())
        {
            result.insert(name.clone(), message.to_owned());
        }
    }

    result
}

fn validate_fixture(category: &str, name: &str) -> Result<(), String> {
    let path = Path::new(FIXTURE_ROOT)
        .join(category)
        .join(format!("{name}.json"));

    let value = read_json(&path);

    match category {
        "valid" => validate_unified_1_2_17_envelope(&value)
            .map(|_| ())
            .map_err(|error| error.to_string()),

        "invalid" => match validate_unified_1_2_17_envelope(&value) {
            Ok(_) => Ok(()),
            Err(error) => Err(error.to_string()),
        },

        _ => Err(format!("unknown fixture category: {category}")),
    }
}

fn collect_report() -> FixtureReport {
    let root = Path::new(FIXTURE_ROOT);
    let valid_dir = root.join("valid");
    let invalid_dir = root.join("invalid");
    let expected = read_json(&root.join("expected.json"));
    let message_contains = expected_message_contains(&expected);

    let mut valid_ok = 0usize;
    let mut valid_bad = Vec::new();

    for path in json_files(&valid_dir) {
        let name = fixture_name(&path);

        match validate_fixture("valid", &name) {
            Ok(()) => valid_ok += 1,
            Err(error) => valid_bad.push(format!("{name}: {error}")),
        }
    }

    let mut rejected = BTreeSet::new();
    let mut accepted = Vec::new();
    let mut contains_mismatches = 0usize;

    for path in json_files(&invalid_dir) {
        let name = fixture_name(&path);

        match validate_fixture("invalid", &name) {
            Ok(()) => accepted.push(name),
            Err(error) => {
                rejected.insert(name.clone());

                // Intentionally preserve the baseline file_stem lookup.
                // expected_message_contains retains keys ending in ".json".
                if let Some(expected_message) = message_contains.get(&name) {
                    if !error.contains(expected_message) {
                        contains_mismatches += 1;
                    }
                }
            }
        }
    }

    let invalid = expected["invalid"]
        .as_object()
        .unwrap_or_else(|| panic!("expected.json invalid must be an object"));

    let expected_invalid_names = invalid
        .keys()
        .map(|name| {
            name.strip_suffix(".json")
                .unwrap_or_else(|| panic!("invalid expected fixture key: {name}"))
                .to_owned()
        })
        .collect();

    FixtureReport {
        valid_ok,
        valid_bad,
        rejected,
        accepted,
        contains_mismatches,
        expected_invalid_names,
    }
}

#[test]
fn fixtures_report() {
    let report = collect_report();

    println!("VALID ok={} bad={:?}", report.valid_ok, report.valid_bad);
    println!(
        "INVALID rejected={} accepted={}",
        report.rejected.len(),
        report.accepted.len()
    );
    println!("CONTAINS mismatches={}", report.contains_mismatches);

    assert!(
        report.valid_ok >= MIN_VALID_OK,
        "valid fixtures below minimum: ok={}, minimum={}, valid_bad={:?}",
        report.valid_ok,
        MIN_VALID_OK,
        report.valid_bad
    );

    assert!(
        report.valid_bad.is_empty(),
        "valid fixtures failed: {:?}",
        report.valid_bad
    );

    assert!(
        report.rejected.len() >= MIN_REJECTED,
        "rejected fixtures below minimum: rejected={}, minimum={}, accepted={:?}",
        report.rejected.len(),
        MIN_REJECTED,
        report.accepted
    );

    assert!(
        report.accepted.is_empty(),
        "invalid fixtures unexpectedly accepted: {:?}",
        report.accepted
    );

    assert_eq!(
        report.contains_mismatches, 0,
        "message_contains mismatches: {}",
        report.contains_mismatches
    );

    for name in REQUIRED_REJECTIONS {
        assert!(
            report.rejected.contains(name),
            "required negative fixture was not rejected: {name}"
        );
    }

    let required_names: BTreeSet<String> = REQUIRED_REJECTIONS
        .iter()
        .map(|name| (*name).to_owned())
        .collect();

    let missing_from_required: Vec<String> = report
        .expected_invalid_names
        .difference(&required_names)
        .cloned()
        .collect();

    let absent_from_expected: Vec<String> = required_names
        .difference(&report.expected_invalid_names)
        .cloned()
        .collect();

    assert!(
        missing_from_required.is_empty() && absent_from_expected.is_empty(),
        "REQUIRED_REJECTIONS and expected.json invalid keys differ: \
         missing_from_required={missing_from_required:?}, \
         absent_from_expected={absent_from_expected:?}"
    );
}

#[test]
fn unknown_message_type_is_a_message_error_not_a_method_error() {
    // -32601 is generated only by bmcp-server's method fallback.
    // The wire-layer assertion is fixed at:
    // crates/bmcp-server/tests/unified_1_2_17_tool.rs::unified_envelope_tool_rejects_unknown_message_type

    let raw = br#"{"message_type":"NOT_A_MESSAGE_TYPE"}"#;

    match parse_dispatch(raw) {
        Err(DispatchError::UnknownMessageType(value)) => {
            assert_eq!(value, "NOT_A_MESSAGE_TYPE");
        }
        other => panic!("expected DispatchError::UnknownMessageType, got {other:?}"),
    }

    let value = json!({
        "message_type": "NOT_A_MESSAGE_TYPE"
    });

    match validate_unified_1_2_17_envelope(&value) {
        Err(Unified1217Error::UnknownDiscriminator(value)) => {
            assert_eq!(value, "NOT_A_MESSAGE_TYPE");
        }
        other => panic!("expected Unified1217Error::UnknownDiscriminator, got {other:?}"),
    }
}
