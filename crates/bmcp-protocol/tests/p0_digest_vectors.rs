//! These expected digests were each computed independently with the Python
//! reference `08-bmcp-protocol/validators/applied_delivery_evidence_validator.py`
//! using `canonical_p0_bytes()` followed by SHA-256. That reference uses
//! `json.dumps(build_h_p0(env), ensure_ascii=False, sort_keys=True, separators=(",", ":"))`.
//! These vectors assert canonicalization bytes, not schema validity:
//! the digest function does not type-check fields.

use bmcp_protocol::digest::p0_digest_of_value;
use serde_json::Value;

const VECTORS: &[(&str, &str, &str)] = &[
    (
        "full_envelope_ascii_baseline",
        "{\"schema_artifact_revision\": \"1.0.0\", \"message_type\": \"APPLIED_DELIVERY_EVIDENCE_RECORDED\", \"issuer_ref\": \"issuer\", \"sender_authority_ref\": \"authority\", \"sender_subject_ref\": \"subject\", \"audience\": \"audience\", \"message_id\": \"message\", \"message_nonce\": \"nonce\", \"signing_sequence_namespace_ref\": \"namespace\", \"signing_record_sequence\": \"1\", \"signature_profile_id\": \"profile\", \"key_id_ref\": \"key\", \"key_version\": \"1\", \"adapter_instance_ref\": \"adapter-instance\", \"runtime_session_ref\": \"runtime-session\", \"delivery_id\": \"delivery\", \"delivery_attempt_id\": \"attempt\", \"inference_request_id\": \"inference\", \"final_request_boundary_id\": \"boundary\", \"adapter_capability_epoch\": \"1\", \"evidence_kind\": \"APPLIED_CONTEXT_OBSERVED\", \"evidence_tier\": \"TIER_2\", \"adapter_ref\": \"adapter\", \"runtime_instance_ref\": \"runtime\", \"context_id\": \"context\", \"context_version\": \"v1\", \"materialized_context_version\": \"v1\", \"final_request_boundary_type\": \"final\", \"managed_region_id\": \"region\", \"managed_region_revision\": \"1\", \"managed_region_inventory_digest\": \"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\", \"managed_region_coverage\": \"PARTIAL\", \"managed_region_digest\": \"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\", \"digest_profile\": \"p0\", \"evidence_issuer_ref\": \"evidence-issuer\", \"evidence_schema_version\": \"1.0.0\", \"submission_observed_at\": \"2026-01-01T12:30:45Z\", \"correlation_ref\": \"correlation\", \"causation_ref\": \"causation\", \"audit_ref\": \"audit\", \"c_submit_outcome_ref\": \"submit\", \"c_outcome_record_ref\": \"record\", \"c_outcome_record_sequence\": \"2\", \"c_outcome_payload_digest\": \"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc\", \"payload_digest\": \"0000000000000000000000000000000000000000000000000000000000000000\", \"signature\": \"signature\", \"integrity_proof_ref\": \"proof\"}",
        "1554fe033d057e297281fee1f748b70cd20d2e2bdee7e92d52621bfe7d79a478",
    ),
    (
        "non_ascii_cjk",
        "{\"audience\": \"审计范围-中文\", \"issuer_ref\": \"发布机构\", \"context_id\": \"上下文-001\"}",
        "d2f17acdb2eef5cad6ad9bd9b96c854f2e1be5919b1843952d01d98145f981a2",
    ),
    (
        "non_ascii_emoji_non_bmp",
        "{\"message_id\": \"msg-🙂-🚀-𐐷\", \"audience\": \"emoji\"}",
        "6efb2c1315995f5a4755113703ac918315e6136de26d6b932e568f5eed8686f7",
    ),
    (
        "escaped_quote_and_backslash",
        "{\"message_nonce\": \"a\\\"b\\\\c\\\\\\\\d\\\\\\\"e\", \"audience\": \"esc\"}",
        "499df9bd9abfc2a99c34db990fda907b90335fa08e845d568c7d1663bb50cd1c",
    ),
    (
        "control_characters",
        "{\"audit_ref\": \"l1\\nl2\\tl3\\rl4\\bl5\\fl6\\u0001l7\\u001fl8\", \"audience\": \"ctl\"}",
        "5e929987c898569a6f63c5f604f2a6d3316c8c45f6e0945ab939209d81ec4b54",
    ),
    (
        "empty_string_fields",
        "{\"signature_profile_id\": \"\", \"audience\": \"\", \"message_id\": \"m\"}",
        "7fa81abe52cfc83bab16b8b06b3f3431b43696f82290f7f4181ce339993fe6f4",
    ),
    (
        "nested_object_and_array",
        "{\"correlation_ref\": {\"z\": 1, \"a\": [{\"y\": null, \"x\": false}, 2, 3]}, \"audience\": \"nest\"}",
        "49a97af2f622c9e9aac8def01f0ac70d9d977e75470afcf7626fa0eb4455426f",
    ),
    (
        "key_order_alpha",
        "{\"audience\":\"same-content\",\"message_id\":\"order\",\"context_id\":\"k\"}",
        "ad311b93cee1f4827747d2fed9841863d7a0c48b727c2518b23923d97dc91169",
    ),
    (
        "key_order_reversed",
        "{\"context_id\":\"k\",\"message_id\":\"order\",\"audience\":\"same-content\"}",
        "ad311b93cee1f4827747d2fed9841863d7a0c48b727c2518b23923d97dc91169",
    ),
    (
        "integers_within_i64",
        "{\"managed_region_revision\": 9007199254740991, \"key_version\": -42, \"signing_record_sequence\": 0, \"c_outcome_record_sequence\": 9223372036854775807, \"audience\": \"int\"}",
        "812dfffc973f443f68cbdbb2b0585f22a9e6582d9a52dbc8c304998707a82069",
    ),
    (
        "bool_null_mixed",
        "{\"context_version\": true, \"materialized_context_version\": null, \"final_request_boundary_type\": false, \"audience\": \"bools\"}",
        "13a56b75219e6276dd9aa810f719f51bd58cf89e67b88ccab44ed4398d9e4492",
    ),
];

const LONG_STRING_EXPECTED: &str =
    "d288d39167a04d2fa4a2776ca6d03b98940ad9ee04b7ed4ef51d4f870fad08f8";

#[test]
fn p0_digest_matches_python_reference_vectors() {
    for (name, json_text, expected) in VECTORS {
        let value = serde_json::from_str::<Value>(json_text)
            .unwrap_or_else(|err| panic!("vector `{name}` failed to parse: {err:?}"));
        let actual = p0_digest_of_value(&value)
            .unwrap_or_else(|err| panic!("vector `{name}` failed to digest: {err:?}"));
        assert_eq!(
            actual, *expected,
            "vector `{name}` diverged from the Python reference"
        );
    }

    let long_text = format!(
        "{{\"delivery_id\": \"{}\", \"audience\": \"long\"}}",
        "0123456789".repeat(120)
    );
    assert_eq!("0123456789".repeat(120).chars().count(), 1200);

    let value = serde_json::from_str::<Value>(&long_text).unwrap();
    let actual = p0_digest_of_value(&value).unwrap();
    assert_eq!(
        actual, LONG_STRING_EXPECTED,
        "vector `long_string_1200_ascii` diverged from the Python reference"
    );
}

#[test]
fn p0_digest_is_key_order_independent() {
    let alpha = VECTORS
        .iter()
        .find(|(name, _, _)| *name == "key_order_alpha")
        .unwrap();
    let reversed = VECTORS
        .iter()
        .find(|(name, _, _)| *name == "key_order_reversed")
        .unwrap();

    let alpha_value = serde_json::from_str::<Value>(alpha.1).unwrap();
    let reversed_value = serde_json::from_str::<Value>(reversed.1).unwrap();

    let alpha_digest = p0_digest_of_value(&alpha_value).unwrap();
    let reversed_digest = p0_digest_of_value(&reversed_value).unwrap();

    assert_eq!(alpha_digest, reversed_digest);
    assert_eq!(alpha_digest, alpha.2);
    assert_eq!(reversed_digest, reversed.2);
}
