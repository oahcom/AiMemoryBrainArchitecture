use serde_json::Value;
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    path::{Path, PathBuf},
};

use bmcp_protocol::unified_1_2_17::{
    validate_unified_1_2_17_envelope, Unified1217Error,
};

const FIXTURE_ROOT: &str = concat!(
    env!("CARGO_MANIFEST_DIR"),
    "/../../08-bmcp-protocol/tests/conformance/unified_1_2_17/fixtures"
);

const G1_NEGATIVES: [&str; 4] = [
    "neg_schema_id_not_bmcp_unified",
    "neg_wire_schema_version_drift",
    "neg_created_at_not_a_string",
    "neg_payload_digest_uppercase_hex",
];

fn fixture_path(directory: &str, name: &str) -> PathBuf {
    Path::new(FIXTURE_ROOT)
        .join(directory)
        .join(format!("{name}.json"))
}

fn read_json(path: &Path) -> Value {
    let content = fs::read_to_string(path)
        .unwrap_or_else(|error| panic!("failed to read {}: {error}", path.display()));

    serde_json::from_str(&content)
        .unwrap_or_else(|error| panic!("invalid JSON in {}: {error}", path.display()))
}

fn read_fixture(directory: &str, name: &str) -> Value {
    read_json(&fixture_path(directory, name))
}

fn validate_fixture(directory: &str, name: &str) -> Result<(), Unified1217Error> {
    let value = read_fixture(directory, name);
    validate_unified_1_2_17_envelope(&value).map(|_| ())
}

#[test]
fn g1_negative_fixtures_are_rejected() {
    match validate_fixture("invalid", G1_NEGATIVES[0]) {
        Err(Unified1217Error::ConstMismatch {
            field,
            expected,
            ..
        }) => {
            assert_eq!(field, "schema_id");
            assert_eq!(expected, "bmcp.coc-jf10-unified");
        }
        other => panic!("unexpected result for schema_id fixture: {other:?}"),
    }

    match validate_fixture("invalid", G1_NEGATIVES[1]) {
        Err(Unified1217Error::ConstMismatch {
            field,
            expected,
            ..
        }) => {
            assert_eq!(field, "schema_version");
            assert_eq!(expected, "1.3.0");
        }
        other => panic!("unexpected result for schema_version fixture: {other:?}"),
    }

    match validate_fixture("invalid", G1_NEGATIVES[2]) {
        Err(Unified1217Error::FieldTypeMismatch {
            field,
            expected,
            actual,
        }) => {
            assert_eq!(field, "created_at");
            assert_eq!(expected, "string");
            assert_ne!(actual, "string");
        }
        other => panic!("unexpected result for created_at fixture: {other:?}"),
    }

    match validate_fixture("invalid", G1_NEGATIVES[3]) {
        Err(Unified1217Error::PatternMismatch {
            field, pattern, ..
        }) => {
            assert_eq!(field, "payload_digest");
            assert_eq!(pattern, "^[0-9a-f]{64}$");
        }
        other => panic!("unexpected result for payload_digest fixture: {other:?}"),
    }
}

fn json_files(directory: &Path) -> Vec<PathBuf> {
    let entries = fs::read_dir(directory)
        .unwrap_or_else(|error| panic!("failed to read {}: {error}", directory.display()));

    let mut paths: Vec<PathBuf> = entries
        .map(|entry| {
            entry
                .unwrap_or_else(|error| panic!("failed to read directory entry: {error}"))
                .path()
        })
        .filter(|path| {
            path.is_file()
                && path.extension().and_then(|extension| extension.to_str()) == Some("json")
        })
        .collect();

    paths.sort();
    paths
}

fn fixture_name(path: &Path) -> String {
    path.file_stem()
        .and_then(|name| name.to_str())
        .unwrap_or_else(|| panic!("invalid fixture filename: {}", path.display()))
        .to_owned()
}

fn expected_message_contains(expected: &Value) -> BTreeMap<String, String> {
    let mut messages = BTreeMap::new();

    let Some(entries) = expected.get("invalid") else {
        return messages;
    };

    if let Some(items) = entries.as_array() {
        for item in items {
            let Some(name) = item.get("name").and_then(Value::as_str) else {
                continue;
            };

            let Some(message) = item
                .get("message_contains")
                .and_then(Value::as_str)
                .filter(|message| !message.is_empty())
            else {
                continue;
            };

            messages.insert(name.to_owned(), message.to_owned());
        }
    } else if let Some(items) = entries.as_object() {
        for (name, item) in items {
            let Some(message) = item
                .get("message_contains")
                .and_then(Value::as_str)
                .filter(|message| !message.is_empty())
            else {
                continue;
            };

            messages.insert(name.clone(), message.to_owned());
        }
    }

    messages
}

#[test]
fn fixtures_report() {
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
    let mut mismatches = 0usize;

    for path in json_files(&invalid_dir) {
        let name = fixture_name(&path);

        match validate_fixture("invalid", &name) {
            Ok(()) => accepted.push(name),
            Err(error) => {
                rejected.insert(name.clone());

                if let Some(expected_message) = message_contains.get(&name) {
                    if !error.to_string().contains(expected_message) {
                        mismatches += 1;
                    }
                }
            }
        }
    }

    println!("VALID ok={valid_ok} bad={valid_bad:?}");
    println!(
        "INVALID rejected={} accepted={}",
        rejected.len(),
        accepted.len()
    );
    println!("CONTAINS mismatches={mismatches}");

    assert_eq!(
        valid_ok, 11,
        "expected all 11 valid fixtures to pass; failures: {valid_bad:?}"
    );

    for name in G1_NEGATIVES {
        assert!(
            rejected.contains(name),
            "G1 negative fixture was not rejected: {name}"
        );
    }
}
