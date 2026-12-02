use bmcp_protocol::strict_json::{parse_strict, StrictJsonError};
use serde_json::json;

#[test]
fn rt17_protocol_envelope_preserves_direct_untrusted_taint() {
    let raw = br#"{
        "message_id": "message-001",
        "content": "untrusted input",
        "taint": {
            "untrusted_source": true,
            "derived_from_untrusted": false
        }
    }"#;

    let parsed = parse_strict(raw).expect("valid envelope must parse");

    assert_eq!(parsed["message_id"], "message-001");
    assert_eq!(parsed["taint"]["untrusted_source"], true);
    assert_eq!(parsed["taint"]["derived_from_untrusted"], false);
}

#[test]
fn rt17_protocol_envelope_preserves_derived_taint() {
    let raw = br#"{
        "message_id": "message-002",
        "content": "summary",
        "taint": {
            "untrusted_source": false,
            "derived_from_untrusted": true
        }
    }"#;

    let parsed = parse_strict(raw).expect("valid envelope must parse");

    assert_eq!(parsed["taint"]["untrusted_source"], false);
    assert_eq!(parsed["taint"]["derived_from_untrusted"], true);
}

#[test]
fn rt17_protocol_envelope_preserves_both_taint_bits() {
    let raw = br#"{
        "message_id": "message-003",
        "content": "derived from an untrusted source",
        "taint": {
            "untrusted_source": true,
            "derived_from_untrusted": true
        }
    }"#;

    let parsed = parse_strict(raw).expect("valid envelope must parse");

    assert_eq!(
        parsed["taint"],
        json!({
            "untrusted_source": true,
            "derived_from_untrusted": true
        })
    );
}

#[test]
fn rt17_protocol_envelope_does_not_accept_duplicate_taint_keys() {
    let raw = br#"{
        "message_id": "message-004",
        "taint": {
            "untrusted_source": false,
            "untrusted_source": true,
            "derived_from_untrusted": false
        }
    }"#;

    assert!(matches!(
        parse_strict(raw),
        Err(StrictJsonError::DuplicateKey { .. })
    ));
}

#[test]
fn rt17_protocol_envelope_rejects_trailing_data_after_taint_payload() {
    let raw = br#"{
        "message_id": "message-005",
        "taint": {
            "untrusted_source": true,
            "derived_from_untrusted": false
        }
    } trailing"#;

    assert_eq!(parse_strict(raw), Err(StrictJsonError::TrailingCharacters));
}
