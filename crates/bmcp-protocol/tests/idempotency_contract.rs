use bmcp_protocol::idempotency::{
    ensure_immutable_fields_unchanged, IdempotencyError, IdempotencyIdentity, IdempotencyNamespace,
    IdempotencyReceipt, ReceiptDisposition, ReceiptState, RECEIPT_SCHEMA,
};
use serde_json::{json, Value};

fn valid_receipt() -> Value {
    json!({
        "receipt_schema": RECEIPT_SCHEMA,
        "receipt_id": "receipt-001",
        "protocol_domain": "bmcp",
        "namespace": {
            "authority_ref": "authority-001",
            "tenant_or_scope_ref": "tenant-001",
            "operation_kind": "memory.write",
            "key_profile": "opaque-key-v1",
            "idempotency_key": "client-key-001"
        },
        "logical_operation_id": "logical-operation-001",
        "request_digest": {
            "profile": "open-request-digest-profile",
            "value": "opaque-request-digest"
        },
        "final_request_boundary_ref": "boundary-001",
        "first_attempt_id": "attempt-001",
        "observed_attempt_id": "attempt-001",
        "receipt_state": "PENDING",
        "disposition": "NEW",
        "admitted_at": "2026-12-01T10:00:00Z",
        "terminal_at": null,
        "domain_commit_ref": null,
        "c_outcome_ref": null,
        "applied_attestation_ref": null,
        "issuer": {
            "authority_ref": "h-authority",
            "key_ref": "h-key-ref"
        },
        "integrity": {
            "profile": "open-integrity-profile",
            "digest": "opaque-receipt-digest",
            "proof_ref": "proof-ref-001"
        }
    })
}

fn parse_value(value: &Value) -> Result<IdempotencyReceipt, IdempotencyError> {
    let encoded = serde_json::to_string(value)
        .map_err(|error| IdempotencyError::InvalidJson(error.to_string()))?;
    IdempotencyReceipt::parse_strict(&encoded)
}

fn identity(authority: &str, tenant: &str, operation: &str, profile: &str) -> IdempotencyIdentity {
    IdempotencyIdentity {
        protocol_domain: "bmcp".to_owned(),
        namespace: IdempotencyNamespace {
            authority_ref: authority.to_owned(),
            tenant_or_scope_ref: tenant.to_owned(),
            operation_kind: operation.to_owned(),
            key_profile: profile.to_owned(),
            idempotency_key: "same-raw-key".to_owned(),
        },
    }
}

#[test]
fn parses_complete_pending_receipt() {
    let parsed = parse_value(&valid_receipt());

    assert!(parsed.is_ok());
    if let Ok(receipt) = parsed {
        assert_eq!(receipt.receipt_state, ReceiptState::Pending);
        assert_eq!(receipt.disposition, ReceiptDisposition::New);
        assert_eq!(receipt.terminal_at, None);
    }
}

#[test]
fn requires_every_receipt_contract_field() {
    let required_paths = [
        "/receipt_schema",
        "/receipt_id",
        "/protocol_domain",
        "/namespace/authority_ref",
        "/namespace/tenant_or_scope_ref",
        "/namespace/operation_kind",
        "/namespace/key_profile",
        "/namespace/idempotency_key",
        "/logical_operation_id",
        "/request_digest/profile",
        "/request_digest/value",
        "/final_request_boundary_ref",
        "/first_attempt_id",
        "/observed_attempt_id",
        "/receipt_state",
        "/disposition",
        "/admitted_at",
        "/terminal_at",
        "/domain_commit_ref",
        "/c_outcome_ref",
        "/applied_attestation_ref",
        "/issuer/authority_ref",
        "/issuer/key_ref",
        "/integrity/profile",
        "/integrity/digest",
        "/integrity/proof_ref",
    ];
    let receipt = valid_receipt();

    for path in required_paths {
        assert!(
            receipt.pointer(path).is_some(),
            "missing contract field at {path}"
        );
    }

    assert!(parse_value(&receipt).is_ok());
}

#[test]
fn rejects_unknown_fields_at_root_and_nested_levels() {
    let mut root_unknown = valid_receipt();
    root_unknown["unregistered"] = json!("value");

    let mut namespace_unknown = valid_receipt();
    namespace_unknown["namespace"]["unregistered"] = json!("value");

    let mut digest_unknown = valid_receipt();
    digest_unknown["request_digest"]["unregistered"] = json!("value");

    let mut issuer_unknown = valid_receipt();
    issuer_unknown["issuer"]["unregistered"] = json!("value");

    let mut integrity_unknown = valid_receipt();
    integrity_unknown["integrity"]["unregistered"] = json!("value");

    assert!(parse_value(&root_unknown).is_err());
    assert!(parse_value(&namespace_unknown).is_err());
    assert!(parse_value(&digest_unknown).is_err());
    assert!(parse_value(&issuer_unknown).is_err());
    assert!(parse_value(&integrity_unknown).is_err());
}

#[test]
fn rejects_missing_required_nested_fields() {
    let mut missing_namespace_member = valid_receipt();
    if let Some(namespace) = missing_namespace_member
        .get_mut("namespace")
        .and_then(Value::as_object_mut)
    {
        namespace.remove("authority_ref");
    }

    let mut missing_digest_member = valid_receipt();
    if let Some(digest) = missing_digest_member
        .get_mut("request_digest")
        .and_then(Value::as_object_mut)
    {
        digest.remove("profile");
    }

    let mut missing_issuer_member = valid_receipt();
    if let Some(issuer) = missing_issuer_member
        .get_mut("issuer")
        .and_then(Value::as_object_mut)
    {
        issuer.remove("key_ref");
    }

    let mut missing_integrity_member = valid_receipt();
    if let Some(integrity) = missing_integrity_member
        .get_mut("integrity")
        .and_then(Value::as_object_mut)
    {
        integrity.remove("proof_ref");
    }

    assert!(parse_value(&missing_namespace_member).is_err());
    assert!(parse_value(&missing_digest_member).is_err());
    assert!(parse_value(&missing_issuer_member).is_err());
    assert!(parse_value(&missing_integrity_member).is_err());
}

#[test]
fn rejects_empty_required_and_present_optional_references() {
    let mut empty_key = valid_receipt();
    empty_key["namespace"]["idempotency_key"] = json!(" ");

    let mut empty_digest = valid_receipt();
    empty_digest["request_digest"]["value"] = json!("");

    let mut empty_optional_ref = valid_receipt();
    empty_optional_ref["domain_commit_ref"] = json!("");

    assert!(parse_value(&empty_key).is_err());
    assert!(parse_value(&empty_digest).is_err());
    assert!(parse_value(&empty_optional_ref).is_err());
}

#[test]
fn enforces_pending_and_terminal_timestamp_relationship() {
    let mut pending_with_terminal = valid_receipt();
    pending_with_terminal["terminal_at"] = json!("2026-12-01T10:01:00Z");

    let mut succeeded_without_terminal = valid_receipt();
    succeeded_without_terminal["receipt_state"] = json!("SUCCEEDED");

    let mut failed_without_terminal = valid_receipt();
    failed_without_terminal["receipt_state"] = json!("FAILED");

    let mut succeeded_with_terminal = valid_receipt();
    succeeded_with_terminal["receipt_state"] = json!("SUCCEEDED");
    succeeded_with_terminal["terminal_at"] = json!("2026-12-01T10:01:00Z");

    assert!(parse_value(&pending_with_terminal).is_err());
    assert!(parse_value(&succeeded_without_terminal).is_err());
    assert!(parse_value(&failed_without_terminal).is_err());
    assert!(parse_value(&succeeded_with_terminal).is_ok());
}

#[test]
fn rejects_unknown_schema_and_invalid_enum_values() {
    let mut wrong_schema = valid_receipt();
    wrong_schema["receipt_schema"] = json!("h-idempotency-receipt/9.9");

    let mut wrong_state = valid_receipt();
    wrong_state["receipt_state"] = json!("UNKNOWN");

    let mut wrong_disposition = valid_receipt();
    wrong_disposition["disposition"] = json!("RETRY");

    assert!(parse_value(&wrong_schema).is_err());
    assert!(parse_value(&wrong_state).is_err());
    assert!(parse_value(&wrong_disposition).is_err());
}

#[test]
fn crypto_checks_return_explicit_unsupported_errors() {
    let parsed = parse_value(&valid_receipt());

    assert!(parsed.is_ok());
    if let Ok(receipt) = parsed {
        assert!(matches!(
            receipt.verify_integrity(),
            Err(IdempotencyError::Unsupported(_))
        ));
        assert!(matches!(
            receipt.verify_issuer(),
            Err(IdempotencyError::Unsupported(_))
        ));
    }
}

#[test]
fn same_raw_key_in_different_authority_is_a_different_identity() {
    let base = identity("authority-a", "tenant-a", "write", "profile-v1");
    let variants = [
        identity("authority-b", "tenant-a", "write", "profile-v1"),
        identity("authority-a", "tenant-b", "write", "profile-v1"),
        identity("authority-a", "tenant-a", "delete", "profile-v1"),
        identity("authority-a", "tenant-a", "write", "profile-v2"),
    ];

    let base_encoded = base.encode();
    assert!(base_encoded.is_ok());

    for variant in variants {
        let encoded = variant.encode();
        assert!(encoded.is_ok());
        assert_ne!(base, variant);
        assert_ne!(base_encoded, encoded);
    }
}

#[test]
fn ambiguous_component_split_does_not_collide() {
    let left = IdempotencyIdentity {
        protocol_domain: "bmcp".to_owned(),
        namespace: IdempotencyNamespace {
            authority_ref: "a".to_owned(),
            tenant_or_scope_ref: "bc".to_owned(),
            operation_kind: "write".to_owned(),
            key_profile: "profile-v1".to_owned(),
            idempotency_key: "key".to_owned(),
        },
    };
    let right = IdempotencyIdentity {
        protocol_domain: "bmcp".to_owned(),
        namespace: IdempotencyNamespace {
            authority_ref: "ab".to_owned(),
            tenant_or_scope_ref: "c".to_owned(),
            operation_kind: "write".to_owned(),
            key_profile: "profile-v1".to_owned(),
            idempotency_key: "key".to_owned(),
        },
    };

    assert_ne!(left, right);
    assert_ne!(left.encode(), right.encode());
}

#[test]
fn cross_namespace_receipts_are_not_interchangeable() {
    let first = parse_value(&valid_receipt());
    let mut second_value = valid_receipt();
    second_value["namespace"]["authority_ref"] = json!("another-authority");
    let second = parse_value(&second_value);

    assert!(first.is_ok());
    assert!(second.is_ok());
    if let (Ok(first), Ok(second)) = (first, second) {
        assert_eq!(
            first.namespace.idempotency_key,
            second.namespace.idempotency_key
        );
        assert_ne!(first.identity(), second.identity());
    }
}

#[test]
fn immutable_fields_reject_rewrites_but_allow_attempt_observations() {
    let admitted = parse_value(&valid_receipt());
    assert!(admitted.is_ok());

    if let Ok(admitted) = admitted {
        let mut observation = admitted.clone();
        observation.observed_attempt_id = "attempt-002".to_owned();

        assert!(ensure_immutable_fields_unchanged(&admitted, &observation).is_ok());

        let mut changed_operation = admitted.clone();
        changed_operation.logical_operation_id = "different-operation".to_owned();
        assert!(matches!(
            ensure_immutable_fields_unchanged(&admitted, &changed_operation),
            Err(IdempotencyError::ImmutableFieldChanged(
                "logical_operation_id"
            ))
        ));

        let mut changed_digest = admitted.clone();
        changed_digest.request_digest.value = "different-digest".to_owned();
        assert!(matches!(
            ensure_immutable_fields_unchanged(&admitted, &changed_digest),
            Err(IdempotencyError::ImmutableFieldChanged("request_digest"))
        ));

        let mut changed_attempt = admitted.clone();
        changed_attempt.first_attempt_id = "attempt-replaced".to_owned();
        assert!(matches!(
            ensure_immutable_fields_unchanged(&admitted, &changed_attempt),
            Err(IdempotencyError::ImmutableFieldChanged("first_attempt_id"))
        ));
    }
}
