use bmcp_protocol::idempotency::{
    IdempotencyIdentity, IdempotencyNamespace, ReceiptIntegrity, ReceiptIssuer, RequestDigest,
};
use bmcp_server::handle_request_body;
use bmcp_server::idempotency::{
    AdmissionDisposition, AdmissionRequest, IdempotencyLedger, ReplayRejected,
};
use serde_json::{json, Value};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::Arc;

fn request(
    authority: &str,
    tenant: &str,
    operation: &str,
    key: &str,
    digest: &str,
    attempt: &str,
) -> AdmissionRequest {
    AdmissionRequest {
        protocol_domain: "bmcp".to_owned(),
        namespace: IdempotencyNamespace {
            authority_ref: authority.to_owned(),
            tenant_or_scope_ref: tenant.to_owned(),
            operation_kind: operation.to_owned(),
            key_profile: "opaque-key-v1".to_owned(),
            idempotency_key: key.to_owned(),
        },
        request_digest: RequestDigest {
            profile: "open-digest-profile".to_owned(),
            value: digest.to_owned(),
        },
        final_request_boundary_ref: "boundary-001".to_owned(),
        attempt_id: attempt.to_owned(),
        receipt_id: format!("receipt-{attempt}"),
        logical_operation_id: "logical-operation-001".to_owned(),
        admitted_at: "2026-12-01T10:00:00Z".to_owned(),
        issuer: ReceiptIssuer {
            authority_ref: "h-authority".to_owned(),
            key_ref: "h-key-ref".to_owned(),
        },
        integrity: ReceiptIntegrity {
            profile: "open-integrity-profile".to_owned(),
            digest: "opaque-integrity-value".to_owned(),
            proof_ref: "proof-ref-001".to_owned(),
        },
    }
}

fn identity(request: &AdmissionRequest) -> IdempotencyIdentity {
    IdempotencyIdentity {
        protocol_domain: request.protocol_domain.clone(),
        namespace: request.namespace.clone(),
    }
}

#[test]
fn same_identity_and_digest_replays_without_second_effect() {
    let ledger = IdempotencyLedger::new();
    let effects = Arc::new(AtomicUsize::new(0));

    let first_effects = Arc::clone(&effects);
    let first = ledger.admit(
        request(
            "authority-a",
            "tenant-a",
            "write",
            "key-a",
            "digest-a",
            "attempt-1",
        ),
        move || {
            first_effects.fetch_add(1, Ordering::SeqCst);
            Ok(())
        },
    );
    assert!(first.is_ok());

    let second_effects = Arc::clone(&effects);
    let second = ledger.admit(
        request(
            "authority-a",
            "tenant-a",
            "write",
            "key-a",
            "digest-a",
            "attempt-2",
        ),
        move || {
            second_effects.fetch_add(1, Ordering::SeqCst);
            Ok(())
        },
    );
    assert!(second.is_ok());

    if let (Ok(first), Ok(second)) = (first, second) {
        assert_eq!(first.disposition, AdmissionDisposition::New);
        assert_eq!(second.disposition, AdmissionDisposition::Duplicate);
        assert_eq!(first.logical_operation_id, second.logical_operation_id);
        assert_eq!(
            first.receipt.first_attempt_id,
            second.receipt.first_attempt_id
        );
        assert_eq!(second.receipt.observed_attempt_id, "attempt-2");
        assert_eq!(first.attempt_observations, 1);
        assert_eq!(second.attempt_observations, 2);
    }

    assert_eq!(effects.load(Ordering::SeqCst), 1);
}

#[test]
fn different_digest_conflicts_without_mutating_admitted_receipt() {
    let ledger = IdempotencyLedger::new();
    let effects = AtomicUsize::new(0);

    let first_effects = &effects;
    let first = ledger.admit(
        request(
            "authority-a",
            "tenant-a",
            "write",
            "key-a",
            "digest-a",
            "attempt-1",
        ),
        || {
            first_effects.fetch_add(1, Ordering::SeqCst);
            Ok(())
        },
    );
    assert!(first.is_ok());

    let original = first.as_ref().ok().map(|outcome| outcome.receipt.clone());
    let second = ledger.admit(
        request(
            "authority-a",
            "tenant-a",
            "write",
            "key-a",
            "digest-b",
            "attempt-2",
        ),
        || {
            effects.fetch_add(1, Ordering::SeqCst);
            Ok(())
        },
    );

    assert!(matches!(second, Err(ReplayRejected::Conflict { .. })));
    assert_eq!(effects.load(Ordering::SeqCst), 1);

    let lookup_identity = IdempotencyIdentity {
        protocol_domain: "bmcp".to_owned(),
        namespace: IdempotencyNamespace {
            authority_ref: "authority-a".to_owned(),
            tenant_or_scope_ref: "tenant-a".to_owned(),
            operation_kind: "write".to_owned(),
            key_profile: "opaque-key-v1".to_owned(),
            idempotency_key: "key-a".to_owned(),
        },
    };

    assert_eq!(ledger.lookup(&lookup_identity), original);
}

#[test]
fn same_key_in_different_namespaces_admits_independently() {
    let ledger = IdempotencyLedger::new();
    let effects = AtomicUsize::new(0);

    let cases = [
        ("authority-a", "tenant-a", "write"),
        ("authority-b", "tenant-a", "write"),
        ("authority-a", "tenant-b", "write"),
        ("authority-a", "tenant-a", "delete"),
    ];

    for (index, (authority, tenant, operation)) in cases.into_iter().enumerate() {
        let attempt = format!("attempt-{index}");
        let outcome = ledger.admit(
            request(
                authority,
                tenant,
                operation,
                "same-raw-key",
                "same-digest",
                &attempt,
            ),
            || {
                effects.fetch_add(1, Ordering::SeqCst);
                Ok(())
            },
        );

        assert!(outcome.is_ok());
        if let Ok(outcome) = outcome {
            assert_eq!(outcome.disposition, AdmissionDisposition::New);
        }
    }

    assert_eq!(effects.load(Ordering::SeqCst), 4);
}

#[test]
fn failed_effect_leaves_no_admission_and_can_be_retried() {
    let ledger = IdempotencyLedger::new();
    let effects = AtomicUsize::new(0);
    let first_request = request(
        "authority-a",
        "tenant-a",
        "write",
        "key-fail",
        "digest-fail",
        "attempt-1",
    );
    let first_identity = identity(&first_request);

    let failed = ledger.admit(first_request, || {
        effects.fetch_add(1, Ordering::SeqCst);
        Err("effect outcome unknown".to_owned())
    });

    assert_eq!(
        failed,
        Err(ReplayRejected::Rejected(
            "effect outcome unknown".to_owned()
        ))
    );
    assert_eq!(effects.load(Ordering::SeqCst), 1);
    assert_eq!(ledger.lookup(&first_identity), None);

    let retried = ledger.admit(
        request(
            "authority-a",
            "tenant-a",
            "write",
            "key-fail",
            "digest-fail",
            "attempt-2",
        ),
        || {
            effects.fetch_add(1, Ordering::SeqCst);
            Ok(())
        },
    );

    assert!(retried.is_ok());
    if let Ok(retried) = retried {
        assert_eq!(retried.disposition, AdmissionDisposition::New);
    }
    assert_eq!(effects.load(Ordering::SeqCst), 2);
}

#[test]
fn crypto_verification_entry_rejects_without_effect_or_admission() {
    let ledger = IdempotencyLedger::new();
    let effects = AtomicUsize::new(0);
    let admission = request(
        "authority-a",
        "tenant-a",
        "write",
        "key-crypto",
        "digest-crypto",
        "attempt-1",
    );
    let admission_identity = identity(&admission);

    let result = ledger.admit_with_integrity_check(admission, || {
        effects.fetch_add(1, Ordering::SeqCst);
        Ok(())
    });

    assert_eq!(
        result,
        Err(ReplayRejected::Rejected("crypto profile OPEN".to_owned()))
    );
    assert_eq!(effects.load(Ordering::SeqCst), 0);
    assert_eq!(ledger.lookup(&admission_identity), None);
}

fn json_rpc_admission(attempt: &str) -> String {
    let arguments = json!({
        "protocol_domain": "bmcp",
        "namespace": {
            "authority_ref": "json-rpc-authority",
            "tenant_or_scope_ref": "json-rpc-tenant",
            "operation_kind": "memory.write",
            "key_profile": "opaque-key-v1",
            "idempotency_key": "json-rpc-replay-key"
        },
        "request_digest": {
            "profile": "open-digest-profile",
            "value": "same-json-rpc-digest"
        },
        "final_request_boundary_ref": "json-rpc-boundary",
        "attempt_id": attempt,
        "receipt_id": format!("json-rpc-receipt-{attempt}"),
        "logical_operation_id": "json-rpc-logical-operation",
        "admitted_at": "2026-12-01T10:00:00Z",
        "issuer": {
            "authority_ref": "h-authority",
            "key_ref": "h-key-ref"
        },
        "integrity": {
            "profile": "open-integrity-profile",
            "digest": "opaque-integrity-value",
            "proof_ref": "proof-ref-json-rpc"
        }
    });

    json!({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "admit_idempotent_operation",
            "arguments": arguments
        }
    })
    .to_string()
}

fn tool_text(outcome: &bmcp_server::RequestOutcome) -> Option<Value> {
    let body = match outcome {
        bmcp_server::RequestOutcome::Responded { body } => body,
        _ => return None,
    };
    let envelope: Value = serde_json::from_str(body).ok()?;
    let text = envelope.pointer("/result/content/0/text")?.as_str()?;
    serde_json::from_str(text).ok()
}

#[test]
fn json_rpc_tool_admits_then_replays_and_preserves_existing_tools() {
    let first_request = json_rpc_admission("json-attempt-1");
    let second_request = json_rpc_admission("json-attempt-2");

    let first = handle_request_body(first_request.as_bytes());
    let second = handle_request_body(second_request.as_bytes());

    let first_payload = tool_text(&first);
    let second_payload = tool_text(&second);

    assert_eq!(
        first_payload
            .as_ref()
            .and_then(|payload| payload.get("disposition"))
            .and_then(Value::as_str),
        Some("NEW")
    );
    assert_eq!(
        second_payload
            .as_ref()
            .and_then(|payload| payload.get("disposition"))
            .and_then(Value::as_str),
        Some("DUPLICATE")
    );

    let list_request = br#"{"jsonrpc":"2.0","id":2,"method":"tools/list"}"#;
    let listed = handle_request_body(list_request);
    let list_body = match listed {
        bmcp_server::RequestOutcome::Responded { body } => body,
        other => panic!("tools/list did not respond: {other:?}"),
    };
    let list_value: Value =
        serde_json::from_str(&list_body).expect("tools/list response must be valid JSON");
    let tools = list_value
        .pointer("/result/tools")
        .and_then(Value::as_array);

    assert!(tools.is_some());
    if let Some(tools) = tools {
        let names: Vec<&str> = tools
            .iter()
            .filter_map(|tool| tool.get("name").and_then(Value::as_str))
            .collect();
        assert!(names.contains(&"validate_applied_delivery_evidence"));
        assert!(names.contains(&"digest_applied_delivery_evidence"));
        assert!(names.contains(&"admit_idempotent_operation"));
    }
}
