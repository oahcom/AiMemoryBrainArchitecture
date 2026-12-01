//! Produces reproducible evidence for SC-07/SC-08/SC-11 only. It does not establish PASS — those rows remain DOCUMENTED_ONLY pending Owner acceptance.

use std::path::PathBuf;
use std::time::{SystemTime, UNIX_EPOCH};

use memory_domain::{Memory, MemoryLifecycle, OpaqueId, ScopeKind, ScopeRef};
use memory_event_store::{
    AcceptedReceipt, EventClassification, EventEnvelope, EventStore, EventStoreError,
    ProcessingState,
};
use memory_event_store_sqlite::{PayloadEventStoreExt, SqliteEventStore};
use memory_storage::{MemoryStorage, StorageError};
use memory_storage_sqlite::{
    AuthoritativeCanonicalFence, CanonicalFenceTargetKind, SqliteMemoryStorage,
};
use sha2::{Digest, Sha256};

fn opaque(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("valid opaque id")
}

fn scope(namespace_key: &str) -> ScopeRef {
    ScopeRef {
        scope_id: opaque(namespace_key),
        scope_kind: ScopeKind::User,
        namespace_key: namespace_key.to_owned(),
    }
}

fn digest(payload: &[u8]) -> String {
    format!("sha256:{:x}", Sha256::digest(payload))
}

fn envelope(actor: &str, key: &str, digest: &str) -> EventEnvelope {
    EventEnvelope {
        event_kind: "memory.fact.observed".to_owned(),
        source_type: "sc-test".to_owned(),
        source_id: opaque("source:sc-test"),
        producer_actor_ref: opaque(actor),
        scope_refs: vec![scope("user:sc-test")],
        event_time: None,
        payload_ref: "payload:sc-test".to_owned(),
        payload_digest: digest.to_owned(),
        classification: EventClassification::Observed,
        idempotency_key: key.to_owned(),
        retention_class: "standard".to_owned(),
        correlation_id: opaque("correlation:sc-test"),
    }
}

fn create_memory(storage: &mut SqliteMemoryStorage, id: &str, namespace: &str) {
    let scope_ref = scope(namespace);
    let now = "2026-11-30T00:00:00Z".to_owned();
    storage.create_memory(
        Memory {
            memory_id: opaque(id),
            memory_kind: "fact".to_owned(),
            scope_refs: vec![scope_ref.clone()],
            current_version_id: None,
            lifecycle_state: MemoryLifecycle::Active,
            retention_class: "standard".to_owned(),
            sensitivity: "normal".to_owned(),
            created_at: now.clone(),
            updated_at: now,
        },
        std::slice::from_ref(&scope_ref),
    ).expect("create memory");
}

struct TemporarySqliteFile {
    path: PathBuf,
}

impl TemporarySqliteFile {
    fn new(label: &str) -> Self {
        let nanos = SystemTime::now().duration_since(UNIX_EPOCH)
            .expect("system time after UNIX epoch").as_nanos();
        Self {
            path: std::env::temp_dir().join(format!(
                "aimb-{label}-{}-{nanos}.sqlite", std::process::id()
            )),
        }
    }

    fn path(&self) -> &PathBuf {
        &self.path
    }
}

impl Drop for TemporarySqliteFile {
    fn drop(&mut self) {
        let _ = std::fs::remove_file(&self.path);
        let _ = std::fs::remove_file(PathBuf::from(format!("{}-wal", self.path.display())));
        let _ = std::fs::remove_file(PathBuf::from(format!("{}-shm", self.path.display())));
    }
}

#[test]
fn sc_07_receipt_distinguishes_committed_aborted_unknown() {
    let scope_ref = scope("user:sc-test");
    // The receipt model has five processing states: Pending, Suppressed,
    // Processing, Compiled, and DeadLetter. It has no Committed variant.
    let mut store = SqliteEventStore::in_memory().expect("open in-memory event store");
    let payload = b"sc07-payload";
    let accepted = envelope("actor-sc07", "gid-sc07-success", &digest(payload));
    let receipt = store.accept_with_payload(
        accepted.clone(), payload, &[scope_ref.clone()],
    ).expect("accept valid envelope with payload");

    assert!(!receipt.accepted_at.is_empty());
    assert!(!receipt.payload_digest.is_empty());
    assert_eq!(receipt.payload_digest, accepted.payload_digest);
    assert_eq!(receipt.processing_state, ProcessingState::Pending);
    let receipt_json = serde_json::to_value(&receipt).expect("serialize accepted receipt");
    let object = receipt_json.as_object().expect("receipt serializes as JSON object");
    let mut keys: Vec<String> = object.keys().cloned().collect();
    keys.sort();
    assert_eq!(keys, vec![
        "accepted_at", "event_id", "payload_digest", "processing_state", "receipt_id",
    ]);
    assert_eq!(receipt_json["event_id"], "event:1");
    assert_eq!(receipt_json["receipt_id"], "receipt:1");
    let serialized = serde_json::to_string(&receipt).expect("serialize receipt text");
    assert!(!serialized.contains("Committed"));
    assert!(!serialized.contains("committed"));
    assert!(!serialized.contains("owner"));
    assert!(!serialized.contains("Owner"));
    assert_eq!(store.pending_compile_intents().expect("read compile intents").len(), 1);
    assert_eq!(
        store.read_after(0, 100, &[scope_ref.clone()])
            .expect("read successful stored events").len(),
        1
    );

    let mut aborted = SqliteEventStore::in_memory().expect("open rejected-acceptance store");
    let invalid = envelope("actor-sc07", "gid-sc07-empty", "");
    assert_eq!(
        aborted.accept(invalid, &[scope_ref.clone()]),
        Err(EventStoreError::InvalidEnvelope)
    );
    let mismatch_payload = b"sc07-mismatch-payload";
    let mismatched = envelope("actor-sc07", "gid-sc07-mismatch", "sha256:incorrect-digest");
    assert_eq!(
        aborted.accept_with_payload(mismatched, mismatch_payload, &[scope_ref.clone()]),
        Err(EventStoreError::PayloadIntegrityMismatch)
    );
    assert_eq!(
        aborted.pending_compile_intents().expect("read rejected compile intents").len(),
        0
    );
    assert_eq!(
        aborted.read_after(0, 100, &[scope_ref.clone()])
            .expect("read rejected stored events").len(),
        0
    );
    let valid_payload = b"sc07-after-rejection";
    let valid = envelope("actor-sc07", "gid-sc07-after-rejection", &digest(valid_payload));
    aborted.accept_with_payload(valid, valid_payload, &[scope_ref.clone()])
        .expect("accept valid envelope after rejected attempts");
    assert_eq!(
        aborted.pending_compile_intents().expect("read successful compile intents").len(),
        1
    );

    let unknown_id = opaque("event:999");
    assert_eq!(store.status(&unknown_id, &[scope_ref.clone()])
        .expect("query unknown event status"), None);
    assert_eq!(
        store.replay(&unknown_id, &[scope_ref]),
        Err(EventStoreError::NotFoundOrNotVisible)
    );
}

#[test]
fn sc_08_same_digest_replays_same_receipt_conflicting_digest_conflicts() {
    let scope_ref = scope("user:sc-test");
    let mut store = SqliteEventStore::in_memory().expect("open in-memory event store");
    let payload = b"sc08-payload";
    let original = envelope("actor-sc08", "gid-sc08", &digest(payload));
    let mut receipts: Vec<AcceptedReceipt> = Vec::new();
    for _ in 0..3 {
        receipts.push(store.accept_with_payload(
            original.clone(), payload, &[scope_ref.clone()],
        ).expect("accept identical payload"));
    }
    let first = receipts[0].clone();
    assert!(receipts.iter().all(|r| r == &receipts[0]));
    let status = store.status(&first.event_id, &[scope_ref.clone()])
        .expect("query accepted event status").expect("accepted event has a receipt");
    assert_eq!(status, first);
    let replayed = store.replay(&first.event_id, &[scope_ref.clone()])
        .expect("replay accepted event");
    assert_eq!(replayed, first);
    let intents = store.pending_compile_intents().expect("read pending compile intents");
    assert_eq!(intents.len(), 1);
    assert_eq!(intents[0].receipt(), &first);

    let conflicting_payload = b"sc08-conflicting-payload";
    let conflicting = envelope("actor-sc08", "gid-sc08", &digest(conflicting_payload));
    assert_eq!(
        store.accept_with_payload(conflicting, conflicting_payload, &[scope_ref.clone()]),
        Err(EventStoreError::IdempotencyConflict)
    );
    assert_eq!(store.pending_compile_intents().expect("read intents after conflict").len(), 1);
    assert_eq!(
        store.read_after(0, 100, &[scope_ref.clone()])
            .expect("read stored events after conflict").len(),
        1
    );
    let status_after_conflict = store.status(&first.event_id, &[scope_ref])
        .expect("query original event after conflict").expect("original receipt remains visible");
    assert_eq!(status_after_conflict, first);
}

#[test]
fn sc_11_storage_projection_carries_d_exact_cursor_without_local_sequence() {
    let temporary = TemporarySqliteFile::new("sc11");
    let scope_ref = scope("user:sc11");
    let mut storage = SqliteMemoryStorage::open(temporary.path())
        .expect("open temporary SQLite memory storage");
    create_memory(&mut storage, "m-sc11", "user:sc11");

    let original = AuthoritativeCanonicalFence {
        target_kind: CanonicalFenceTargetKind::Memory,
        target_id: opaque("m-sc11"),
        memory_id: opaque("m-sc11"),
        d_fence_generation: 7,
        d_commit_cursor: 4_242_424,
        i_permission_epoch: 2,
        reason_digest: "sha256:sc11-forget".to_owned(),
    };
    let expected = memory_storage_sqlite::CanonicalAuthorityWatermarks {
        max_d_fence_generation: 7,
        max_i_permission_epoch: 2,
    };
    let applied = storage.apply_authoritative_forget_fence(
        &original, &[scope_ref.clone()],
    ).expect("apply authoritative D projection");
    assert_eq!(applied, expected);
    assert_eq!(
        storage.canonical_authority_watermarks()
            .expect("read canonical authority watermarks"),
        expected
    );

    let conflicting_cursor = AuthoritativeCanonicalFence {
        d_commit_cursor: 4_242_425,
        ..original.clone()
    };
    assert_eq!(
        storage.apply_authoritative_forget_fence(&conflicting_cursor, &[scope_ref.clone()]),
        Err(StorageError::IdempotencyConflict)
    );
    let reapplied = storage.apply_authoritative_forget_fence(
        &original, &[scope_ref.clone()],
    ).expect("reapply identical authoritative projection");
    assert_eq!(reapplied, expected);
    assert_eq!(
        storage.canonical_authority_watermarks()
            .expect("read watermarks after reapplication"),
        expected
    );

    create_memory(&mut storage, "m-sc11-low", "user:sc11");
    let stale_target = AuthoritativeCanonicalFence {
        target_kind: CanonicalFenceTargetKind::Memory,
        target_id: opaque("m-sc11-low"),
        memory_id: opaque("m-sc11-low"),
        d_fence_generation: 6,
        d_commit_cursor: 4_242_426,
        i_permission_epoch: 2,
        reason_digest: "sha256:sc11-low".to_owned(),
    };
    assert_eq!(
        storage.apply_authoritative_forget_fence(&stale_target, &[scope_ref.clone()]),
        Err(StorageError::StaleVersion)
    );

    let local_sequence = storage.forget_memory(
        &opaque("m-sc11"), "sha256:sc11-local", &[scope_ref.clone()],
    ).expect("forget already authoritatively fenced memory");
    assert_eq!(local_sequence, 1);
    let repeated = storage.forget_memory(
        &opaque("m-sc11"), "sha256:sc11-local", &[scope_ref],
    ).expect("repeat local forget");
    assert_eq!(repeated, 1);

    // sc_11 does not pass: memory-storage-sqlite advances fence sequence locally via next_fence_sequence()/forget_fence.next_seq.
}
