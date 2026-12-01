//! Admission request integrity regression tests.
//!
//! These tests ensure caller-supplied idempotency strings cannot make
//! different request payloads appear to be identical.

#![cfg(feature = "sqlite")]

use memory_compiler::admission::{AdmissionError, AdmissionLedger, ProducerRegistrationRequest};
use memory_domain::{CanonicalCommitRef, OpaqueId, ScopeKind, ScopeRef};
use memory_event_store_sqlite::SqliteAdmissionLedger;

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).unwrap()
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("scope-1"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:scope-1".into(),
    }
}

fn producer() -> ProducerRegistrationRequest {
    ProducerRegistrationRequest {
        producer_work_item_id: id("work-1"),
        producer_class: "compiler".into(),
        producer_identity: id("producer-identity"),
        source_refs: vec![id("event-A")],
        source_lineage_digest: "lineage-event-A".into(),
        scope_refs: vec![scope()],
        operation_id: id("operation-1"),
        correlation_id: id("correlation-1"),
        causation_id: Some(id("cause-1")),
        admission_canonical_commit_cursor: None,
        canonical_commit_ref: CanonicalCommitRef::pending_d(),
        observed_fence_cursor: id("fence-0"),
        permission_epoch: id("permission-epoch-1"),
        request_digest: "caller-supplied-digest".into(),
        producer_schema_version: "v1".into(),
    }
}

fn registered_store() -> AdmissionLedger<SqliteAdmissionLedger> {
    let mut ledger = AdmissionLedger::new(SqliteAdmissionLedger::in_memory().unwrap());

    ledger
        .register_producer(&id("producer-identity"), "registry-digest")
        .unwrap();

    ledger
}

#[test]
fn same_key_with_different_payload_is_rejected() {
    let mut ledger = registered_store();

    let first = producer();
    let first_receipt = ledger.register_producer_work(first).unwrap();

    let mut changed = producer();
    changed.source_refs = vec![id("event-B")];
    changed.source_lineage_digest = "lineage-event-B".into();

    assert!(matches!(
        ledger.register_producer_work(changed),
        Err(AdmissionError::IdempotencyConflict)
    ));

    assert_eq!(ledger.producer_ledger_count().unwrap(), 1);

    let stored = ledger
        .producer_receipt(&id("work-1"), &id("producer-identity"))
        .unwrap();

    assert_eq!(stored, first_receipt);
}

#[test]
fn same_key_with_same_payload_is_idempotent() {
    let mut ledger = registered_store();

    let request = producer();
    let first = ledger.register_producer_work(request.clone()).unwrap();
    let second = ledger.register_producer_work(request).unwrap();

    assert_eq!(first, second);
    assert_eq!(ledger.producer_ledger_count().unwrap(), 1);
}

#[test]
fn identical_request_produces_identical_digest() {
    let request = producer();

    let first = AdmissionLedger::<SqliteAdmissionLedger>::request_digest(&request).unwrap();
    let second = AdmissionLedger::<SqliteAdmissionLedger>::request_digest(&request).unwrap();

    assert_eq!(first, second);
    assert_eq!(first.len(), 64);
}

#[test]
fn empty_digest_is_rejected() {
    let mut ledger = registered_store();

    let mut request = producer();
    request.request_digest.clear();

    assert!(matches!(
        ledger.register_producer_work(request),
        Err(AdmissionError::InvalidInput(_))
    ));

    assert_eq!(ledger.producer_ledger_count().unwrap(), 0);
}

#[test]
fn oversized_request_is_rejected() {
    let mut ledger = registered_store();

    let mut request = producer();
    request.producer_class = "x".repeat(1024 * 1024 + 1);

    assert!(matches!(
        ledger.register_producer_work(request),
        Err(AdmissionError::InvalidInput(_))
    ));

    assert_eq!(ledger.producer_ledger_count().unwrap(), 0);
}

#[test]
fn oversized_caller_digest_is_rejected() {
    let mut ledger = registered_store();

    let mut request = producer();
    request.request_digest = "d".repeat(4097);

    assert!(matches!(
        ledger.register_producer_work(request),
        Err(AdmissionError::InvalidInput(_))
    ));

    assert_eq!(ledger.producer_ledger_count().unwrap(), 0);
}
