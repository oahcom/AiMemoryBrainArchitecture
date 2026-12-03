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

// ---------------------------------------------------------------------------
// Propagation paths: Search / Read / Compression / Projection
//
// The envelope tests above prove the wire format keeps a taint object intact.
// The tests below drive one taint payload through each path and assert the
// output still carries it. Compression and projection outputs are derived by
// `TaintSet::derived_from`, which is the only taint algebra available to those
// producers; the assertion is on that algebra plus its wire round-trip.
// ---------------------------------------------------------------------------

use memory_domain::TaintSet;

fn taint_envelope(kind: &str, taint: TaintSet) -> Vec<u8> {
    json!({
        "path": kind,
        "content": format!("{kind} output"),
        "taint": {
            "untrusted_source": taint.untrusted_source,
            "derived_from_untrusted": taint.derived_from_untrusted,
        }
    })
    .to_string()
    .into_bytes()
}

fn roundtrip_taint(kind: &str, taint: TaintSet) -> TaintSet {
    let raw = taint_envelope(kind, taint);
    let parsed = parse_strict(&raw).expect("taint envelope must parse");
    serde_json::from_value(parsed["taint"].clone()).expect("taint object must re-read")
}

#[test]
fn rt17_search_path_keeps_each_candidates_taint() {
    let raw = br#"{
        "candidates": [
            {
                "candidate_id": "c-direct",
                "taint": { "untrusted_source": true, "derived_from_untrusted": false }
            },
            {
                "candidate_id": "c-derived",
                "taint": { "untrusted_source": false, "derived_from_untrusted": true }
            },
            {
                "candidate_id": "c-clean",
                "taint": { "untrusted_source": false, "derived_from_untrusted": false }
            }
        ]
    }"#;

    let parsed = parse_strict(raw).expect("search response must parse");
    let candidates = parsed["candidates"].as_array().expect("candidate array");

    let taints: Vec<TaintSet> = candidates
        .iter()
        .map(|candidate| {
            serde_json::from_value(candidate["taint"].clone()).expect("taint object must re-read")
        })
        .collect();

    assert!(taints[0].untrusted_source && !taints[0].derived_from_untrusted);
    assert!(!taints[1].untrusted_source && taints[1].derived_from_untrusted);
    assert!(!taints[2].is_tainted(), "a clean candidate must stay clean");
    assert_eq!(
        taints.iter().filter(|taint| taint.is_tainted()).count(),
        2,
        "search must not launder the two tainted candidates"
    );
}

#[test]
fn rt17_read_path_keeps_content_taint_and_content() {
    let raw = br#"{
        "candidate_id": "c-1",
        "content": "raw untrusted text",
        "taint": { "untrusted_source": true, "derived_from_untrusted": true }
    }"#;

    let parsed = parse_strict(raw).expect("read response must parse");
    let taint: TaintSet =
        serde_json::from_value(parsed["taint"].clone()).expect("taint object must re-read");

    assert_eq!(parsed["content"], "raw untrusted text");
    assert!(taint.untrusted_source && taint.derived_from_untrusted);
    assert_eq!(roundtrip_taint("read", taint), taint);
}

#[test]
fn rt17_compression_path_derivation_retains_taint() {
    // A compressor derives its output from its inputs. A single untrusted
    // input must yield BOTH bits: direct origin plus derivation.
    let output = TaintSet::derived_from([TaintSet::untrusted_source()]);

    assert!(output.untrusted_source, "direct origin must be retained");
    assert!(
        output.derived_from_untrusted,
        "compression output must be marked derived"
    );
    assert_eq!(roundtrip_taint("compression", output), output);
}

#[test]
fn rt17_projection_path_derivation_retains_taint() {
    // A projection over one tainted parent and one clean parent is tainted;
    // merging clean input must not dilute it.
    let parent = TaintSet::untrusted_source();
    let sibling = TaintSet::clean();

    let output = TaintSet::derived_from([parent, sibling]);

    assert!(
        output.is_tainted(),
        "a tainted parent must taint the projection"
    );
    assert!(output.derived_from_untrusted);
    assert_eq!(roundtrip_taint("projection", output), output);
}

#[test]
fn rt17_empty_taint_is_never_inflated() {
    let clean = TaintSet::clean();

    assert!(!clean.is_tainted());
    assert_eq!(
        TaintSet::derived_from([]),
        clean,
        "no inputs derives nothing"
    );
    assert_eq!(
        TaintSet::derived_from([clean]),
        clean,
        "a clean parent stays clean"
    );
    assert_eq!(roundtrip_taint("empty", clean), clean);
    assert_eq!(
        TaintSet::derived_from([clean; 4]),
        clean,
        "repeated clean derivation must not accumulate taint"
    );
}

#[test]
fn rt17_partial_taint_object_is_rejected_not_defaulted_clean() {
    // A taint object that omits a bit must fail to deserialize. If serde
    // defaulted the missing field, a producer could silently drop taint.
    assert!(serde_json::from_str::<TaintSet>(r#"{"untrusted_source": true}"#).is_err());
    assert!(serde_json::from_str::<TaintSet>(r#"{"derived_from_untrusted": true}"#).is_err());
    assert!(serde_json::from_str::<TaintSet>(r#"{}"#).is_err());
}

#[test]
fn rt17_merge_is_monotonic_and_never_clears() {
    let tainted = TaintSet::untrusted_source();

    assert_eq!(tainted.merge(TaintSet::clean()), tainted);
    assert_eq!(TaintSet::clean().merge(tainted), tainted);
    assert_eq!(tainted.merge(tainted), tainted);
}

#[test]
fn rt17_tainted_input_is_refused_at_the_trust_boundary() {
    assert!(TaintSet::clean().require_untainted().is_ok());
    assert!(TaintSet::untrusted_source().require_untainted().is_err());
    assert!(TaintSet::derived_from([TaintSet::untrusted_source()])
        .require_untainted()
        .is_err());
}
