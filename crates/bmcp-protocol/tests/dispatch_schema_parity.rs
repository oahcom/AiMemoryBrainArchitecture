//! Executable bidirectional contract between the unified COC/JF10 schema and
//! Rust dispatch.
//!
//! A. Schema-to-Rust: recursively collect every message_type const in the
//!    schema, pin the complete expected set, and require every discriminator
//!    to be accepted by parse_dispatch with an identical message_type().
//! B. Rust-to-schema: explicitly pin the discriminators accepted by Rust but
//!    absent from the schema. EXTRA_ACCEPTED is an intentional allowance for
//!    structurally unvalidated dispatch variants, not an accidental omission.
//!    EXTRA_PAYLOAD_REQUIRED separately pins variants that require valid
//!    payloads and therefore reject minimal messages. The three sets must
//!    account for exactly all 22 dispatch arms.
//! C. Unknown types: require an unknown discriminator to produce
//!    UnknownMessageType rather than entering any successful dispatch branch.
//! D. Malformed roots: pin the concrete errors for missing, non-string,
//!    null, and non-object message_type inputs.

use std::collections::BTreeSet;
use std::path::PathBuf;

use bmcp_protocol::{parse_dispatch, DispatchError};
use serde_json::Value;

const EXPECTED_SCHEMA_CONSTS: [&str; 11] = [
    "COC_RECOVERY_CUTOFF_BATCH",
    "PARTICIPANT_SET_RECONCILIATION",
    "OWNER_LOCAL_PENDING_GATE",
    "OWNER_LOCAL_GATE_RELEASE",
    "RECOVERY_EPOCH_COMPLETED",
    "JF10_PREPARE_INTENT_REGISTERED",
    "JF10_PREPARED_PARTICIPANT_REGISTERED",
    "JF10_I_TERMINAL_DECISION_OBSERVED",
    "JF10_STORAGE_PARTICIPANT_RESOLVED",
    "JF10_BRIDGE_RECONCILIATION_RECORDED",
    "C_PROVIDER_OUTCOME_RECORDED",
];

const EXTRA_ACCEPTED: [&str; 9] = [
    "COC_PARTICIPANT_MANIFEST",
    "I_JF10_TERMINAL_DECISION_OBSERVED",
    "OWNER_ADMISSION_ENTRY",
    "OWNER_ADMISSION_SNAPSHOT_ATTESTATION",
    "OWNER_GATE_RELEASE_ATTESTATION",
    "RECOVERY_CUTOFF_BATCH",
    "RECOVERY_JOIN_PROOF",
    "STORAGE_JF10_PARTICIPANT_RESOLVED",
    "Storage.StorageResolutionProof",
];

const EXTRA_ACCEPTED_COUNT: usize = 9;

const EXTRA_PAYLOAD_REQUIRED: [&str; 2] = [
    "APPLIED_DELIVERY_EVIDENCE_RECORDED",
    "Storage.PreparedParticipantReceipt",
];

const EXTRA_PAYLOAD_REQUIRED_COUNT: usize = 2;

const DISPATCH_ARM_COUNT: usize = 22;

fn dispatch_one(mt: &str) -> Result<bmcp_protocol::DispatchMessage, DispatchError> {
    let raw = format!(r#"{{"message_type":"{}"}}"#, mt);
    parse_dispatch(raw.as_bytes())
}

fn schema_path() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json")
}

fn collect_message_type_consts(value: &Value, out: &mut BTreeSet<String>) {
    match value {
        Value::Object(map) => {
            if let Some(message_type) = map
                .get("properties")
                .and_then(Value::as_object)
                .and_then(|properties| properties.get("message_type"))
                .and_then(Value::as_object)
                .and_then(|message_type| message_type.get("const"))
                .and_then(Value::as_str)
            {
                out.insert(message_type.to_owned());
            }

            for child in map.values() {
                collect_message_type_consts(child, out);
            }
        }
        Value::Array(items) => {
            for child in items {
                collect_message_type_consts(child, out);
            }
        }
        _ => {}
    }
}

fn load_schema_consts() -> BTreeSet<String> {
    let path = schema_path();
    let contents = std::fs::read_to_string(&path)
        .unwrap_or_else(|error| panic!("read {}: {error}", path.display()));

    let schema: Value = serde_json::from_str(&contents)
        .unwrap_or_else(|error| panic!("parse {}: {error}", path.display()));

    let mut consts = BTreeSet::new();
    collect_message_type_consts(&schema, &mut consts);
    consts
}

fn expected_schema_consts() -> BTreeSet<String> {
    EXPECTED_SCHEMA_CONSTS
        .iter()
        .map(|message_type| (*message_type).to_owned())
        .collect()
}

#[test]
fn schema_consts_all_dispatch() {
    let schema_consts = load_schema_consts();
    let expected = expected_schema_consts();

    let missing_in_schema: Vec<_> = expected.difference(&schema_consts).collect();
    let unexpected_in_schema: Vec<_> = schema_consts.difference(&expected).collect();

    assert_eq!(
        schema_consts.len(),
        EXPECTED_SCHEMA_CONSTS.len(),
        "schema message_type const count mismatch: expected {}, got {}; \
         missing_in_schema={missing_in_schema:?}; \
         unexpected_in_schema={unexpected_in_schema:?}",
        EXPECTED_SCHEMA_CONSTS.len(),
        schema_consts.len(),
    );

    assert_eq!(
        schema_consts, expected,
        "schema discriminator set differs from the pinned contract; \
         missing_in_schema={missing_in_schema:?}; \
         unexpected_in_schema={unexpected_in_schema:?}",
    );

    let mut failures = Vec::new();

    for mt in &schema_consts {
        match dispatch_one(mt) {
            Ok(message) => {
                let got = message.message_type();

                if got != mt {
                    failures.push(format!("{mt}: message_type() returned {got:?}"));
                }
            }
            Err(error) => {
                failures.push(format!(
                    "{mt}: parse_dispatch rejected minimal payload: {error:?}"
                ));
            }
        }
    }

    assert!(
        failures.is_empty(),
        "schema-to-dispatch parity failed: {} failure(s) across {} schema const(s):\n{}",
        failures.len(),
        schema_consts.len(),
        failures.join("\n"),
    );
}

#[test]
fn rust_superset_allowlist_is_pinned() {
    let schema_consts = load_schema_consts();

    assert_eq!(
        EXTRA_ACCEPTED.len(),
        EXTRA_ACCEPTED_COUNT,
        "EXTRA_ACCEPTED allowlist count changed",
    );

    assert_eq!(
        EXTRA_PAYLOAD_REQUIRED.len(),
        EXTRA_PAYLOAD_REQUIRED_COUNT,
        "EXTRA_PAYLOAD_REQUIRED allowlist count changed",
    );

    let mut failures = Vec::new();

    for mt in EXTRA_ACCEPTED {
        if schema_consts.contains(mt) {
            failures.push(format!(
                "{mt}: EXTRA_ACCEPTED entry unexpectedly exists in schema"
            ));
        }

        match dispatch_one(mt) {
            Ok(message) => {
                let got = message.message_type();

                if got != mt {
                    failures.push(format!("{mt}: message_type() returned {got:?}"));
                }
            }
            Err(error) => {
                failures.push(format!(
                    "{mt}: expected successful minimal dispatch, got {error:?}"
                ));
            }
        }
    }

    for mt in EXTRA_PAYLOAD_REQUIRED {
        if schema_consts.contains(mt) {
            failures.push(format!(
                "{mt}: EXTRA_PAYLOAD_REQUIRED entry unexpectedly exists in schema"
            ));
        }

        let actual = dispatch_one(mt);

        let expected_error = match mt {
            "APPLIED_DELIVERY_EVIDENCE_RECORDED" => {
                matches!(actual, Err(DispatchError::InvalidEvidence(_)))
            }
            "Storage.PreparedParticipantReceipt" => {
                matches!(actual, Err(DispatchError::InvalidStorageReceipt(_)))
            }
            _ => false,
        };

        if !expected_error {
            failures.push(format!(
                "{mt}: expected its payload-validation error, got {actual:?}"
            ));
        }
    }

    let accounted_arms = EXTRA_ACCEPTED.len() + EXTRA_PAYLOAD_REQUIRED.len() + schema_consts.len();

    if accounted_arms != DISPATCH_ARM_COUNT {
        failures.push(format!(
            "dispatch arm count mismatch: expected {DISPATCH_ARM_COUNT}, \
             got {accounted_arms} (EXTRA_ACCEPTED={}, \
             EXTRA_PAYLOAD_REQUIRED={}, schema_consts={})",
            EXTRA_ACCEPTED.len(),
            EXTRA_PAYLOAD_REQUIRED.len(),
            schema_consts.len(),
        ));
    }

    assert!(
        failures.is_empty(),
        "Rust-to-schema superset contract failed: {} failure(s):\n{}",
        failures.len(),
        failures.join("\n"),
    );
}

#[test]
fn unknown_message_type_is_rejected() {
    const UNKNOWN: &str = "NOT_A_REAL_TYPE";

    let actual = dispatch_one(UNKNOWN);

    let correctly_rejected = match &actual {
        Err(DispatchError::UnknownMessageType(message_type)) => message_type == UNKNOWN,
        _ => false,
    };

    assert!(
        correctly_rejected,
        "unknown discriminator must produce \
         UnknownMessageType({UNKNOWN:?}), not a successful dispatch or another error; \
         actual={actual:?}",
    );
}

#[test]
fn malformed_root_is_rejected() {
    let cases: [(&str, &str); 4] = [
        ("{}", "MissingMessageType"),
        (r#"{"message_type":123}"#, "MessageTypeNotString"),
        (r#"{"message_type":null}"#, "MessageTypeNotString"),
        ("[]", "RootNotObject"),
    ];

    for (raw, expected) in cases {
        let actual = parse_dispatch(raw.as_bytes());

        let correctly_rejected = match expected {
            "MissingMessageType" => matches!(&actual, Err(DispatchError::MissingMessageType)),
            "MessageTypeNotString" => matches!(&actual, Err(DispatchError::MessageTypeNotString)),
            "RootNotObject" => matches!(&actual, Err(DispatchError::RootNotObject)),
            _ => false,
        };

        assert!(
            correctly_rejected,
            "malformed input {raw:?}: expected {expected}, got {actual:?}",
        );
    }
}
