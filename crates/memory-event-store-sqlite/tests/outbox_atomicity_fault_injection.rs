//! Outbox atomicity and delivery-semantics fault-injection tests.
//!
//! 1. outbox_insert_failure_rolls_back_event_and_payload:
//!    Proves that accepted_events, event_payloads, and compile_outbox share
//!    one atomic transaction when outbox insertion fails.
//! 2. accepted_event_insert_failure_rolls_back_payload_and_outbox:
//!    Proves that an accepted-event insertion failure leaves no partial rows.
//! 3. mid_transaction_abort_leaves_no_event_without_outbox:
//!    Proves that an uncommitted event and payload disappear after process
//!    termination and WAL recovery, without leaving an orphaned event.
//! 4. committed_event_survives_abort_with_exactly_one_outbox_row:
//!    Proves that a committed acceptance survives process termination,
//!    retains its payload and outbox intent, and remains idempotent on replay.
//! 5. duplicate_reader_observes_the_same_intent_without_consuming_it:
//!    Proves that repeated reads return the same pending intent without
//!    consuming or modifying the outbox.
//! 6. out_of_order_delivery_has_no_ordering_authority:
//!    Proves that simulated reverse delivery cannot change the API's
//!    event_row-ascending snapshot order.
//! 7. two_concurrent_readers_can_both_see_one_pending_intent:
//!    GAP: compile_outbox has no claim/lease/status column.
//! 8. acknowledged_intent_is_not_redelivered:
//!    GAP: no acknowledgement API or delivery ledger exists.

use memory_domain::{OpaqueId, ScopeKind, ScopeRef};
use memory_event_store::{EventClassification, EventEnvelope, EventStoreError};
use memory_event_store_sqlite::{PayloadEventStoreExt, SqliteEventStore};
use rusqlite::Connection;
use sha2::{Digest, Sha256};
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::{Arc, Barrier};
use std::time::{SystemTime, UNIX_EPOCH};

const MID_ABORT_CHILD: &str = "R5_OUTBOX_MID_ABORT_CHILD";
const MID_ABORT_PATH: &str = "R5_OUTBOX_MID_ABORT_PATH";

const COMMITTED_ABORT_CHILD: &str = "R5_OUTBOX_COMMITTED_ABORT_CHILD";
const COMMITTED_ABORT_PATH: &str = "R5_OUTBOX_COMMITTED_ABORT_PATH";

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).unwrap()
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("outbox-atomicity-scope"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:outbox-atomicity-scope".into(),
    }
}

fn digest(bytes: &[u8]) -> String {
    format!("sha256:{:x}", Sha256::digest(bytes))
}

fn envelope(key: &str, bytes: &[u8]) -> EventEnvelope {
    EventEnvelope {
        event_kind: "observation".into(),
        source_type: "outbox-atomicity-test".into(),
        source_id: id("outbox-atomicity-source"),
        producer_actor_ref: id("outbox-atomicity-actor"),
        scope_refs: vec![scope()],
        event_time: None,
        payload_ref: format!("payload://{key}"),
        payload_digest: digest(bytes),
        classification: EventClassification::Observed,
        idempotency_key: key.into(),
        retention_class: "default".into(),
        correlation_id: id("outbox-atomicity-correlation"),
    }
}

fn db_path(label: &str) -> PathBuf {
    let nonce = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap()
        .as_nanos();

    std::env::temp_dir().join(format!(
        "r5-outbox-{label}-{}-{nonce}.sqlite",
        std::process::id()
    ))
}

fn cleanup(path: &Path) {
    let _ = std::fs::remove_file(path);
    let _ = std::fs::remove_file(path.with_extension("sqlite-wal"));
    let _ = std::fs::remove_file(path.with_extension("sqlite-shm"));
}

fn table_counts(path: &Path) -> (i64, i64, i64) {
    let connection = Connection::open(path).unwrap();

    let accepted: i64 = connection
        .query_row("SELECT COUNT(*) FROM accepted_events", [], |row| row.get(0))
        .unwrap();

    let payloads: i64 = connection
        .query_row("SELECT COUNT(*) FROM event_payloads", [], |row| row.get(0))
        .unwrap();

    let outbox: i64 = connection
        .query_row("SELECT COUNT(*) FROM compile_outbox", [], |row| row.get(0))
        .unwrap();

    drop(connection);

    (accepted, payloads, outbox)
}

fn outbox_count(path: &Path) -> i64 {
    let connection = Connection::open(path).unwrap();

    let count: i64 = connection
        .query_row("SELECT COUNT(*) FROM compile_outbox", [], |row| row.get(0))
        .unwrap();

    drop(connection);

    count
}

fn outbox_row_number(intent: &memory_event_store_sqlite::PendingCompileIntent) -> i64 {
    intent.outbox_row().to_string().parse::<i64>().unwrap()
}

fn event_row_number(intent: &memory_event_store_sqlite::PendingCompileIntent) -> i64 {
    intent.event_row().to_string().parse::<i64>().unwrap()
}

#[test]
fn outbox_insert_failure_rolls_back_event_and_payload() {
    let path = db_path("outbox-insert-failure");
    let mut store = SqliteEventStore::open(&path).unwrap();

    let connection = Connection::open(&path).unwrap();
    connection
        .execute_batch(
            "CREATE TRIGGER reject_compile_outbox
             BEFORE INSERT ON compile_outbox
             BEGIN
                 SELECT RAISE(ABORT, 'injected outbox insert failure');
             END;",
        )
        .unwrap();
    drop(connection);

    assert_eq!(
        store.accept_with_payload(
            envelope(
                "outbox-insert-failure-key",
                b"outbox-insert-failure-payload"
            ),
            b"outbox-insert-failure-payload",
            &[scope()],
        ),
        Err(EventStoreError::TransactionUnavailable)
    );

    drop(store);

    assert_eq!(table_counts(&path), (0, 0, 0));

    cleanup(&path);
}

#[test]
fn accepted_event_insert_failure_rolls_back_payload_and_outbox() {
    let path = db_path("accepted-event-insert-failure");
    let mut store = SqliteEventStore::open(&path).unwrap();

    let connection = Connection::open(&path).unwrap();
    connection
        .execute_batch(
            "CREATE TRIGGER reject_accepted_event
             BEFORE INSERT ON accepted_events
             BEGIN
                 SELECT RAISE(ABORT, 'injected accepted event insert failure');
             END;",
        )
        .unwrap();
    drop(connection);

    assert_eq!(
        store.accept_with_payload(
            envelope(
                "accepted-event-insert-failure-key",
                b"accepted-event-insert-failure-payload"
            ),
            b"accepted-event-insert-failure-payload",
            &[scope()],
        ),
        Err(EventStoreError::TransactionUnavailable)
    );

    drop(store);

    assert_eq!(table_counts(&path), (0, 0, 0));

    cleanup(&path);
}

#[test]
fn mid_transaction_abort_leaves_no_event_without_outbox() {
    if std::env::var_os(MID_ABORT_CHILD).is_some() {
        let path = PathBuf::from(std::env::var_os(MID_ABORT_PATH).unwrap());
        let connection = Connection::open(&path).unwrap();

        connection
            .execute_batch("PRAGMA foreign_keys = ON;")
            .unwrap();

        connection
            .execute_batch(
                "BEGIN IMMEDIATE;

                 INSERT INTO accepted_events
                    (producer_actor_ref,
                     idempotency_key,
                     payload_digest,
                     scope_json,
                     envelope_json,
                     accepted_at,
                     processing_state_json)
                 VALUES
                    ('outbox-atomicity-actor',
                     'mid-transaction-abort-key',
                     'sha256:0000000000000000000000000000000000000000000000000000000000000000',
                     '[]',
                     '{}',
                     '2026-12-01T00:00:00Z',
                     '{}');

                 INSERT INTO event_payloads
                    (event_row, payload_bytes, verified_digest)
                 VALUES
                    (last_insert_rowid(),
                     X'6D69642D7472616E73616374696F6E2D7061796C6F6164',
                     'sha256:0000000000000000000000000000000000000000000000000000000000000000');",
            )
            .unwrap();

        // Deliberately do not insert compile_outbox and do not commit.
        std::process::abort();
    }

    let path = db_path("mid-transaction-abort");

    {
        let store = SqliteEventStore::open(&path).unwrap();
        drop(store);
    }

    let status = Command::new(std::env::current_exe().unwrap())
        .arg("--exact")
        .arg("mid_transaction_abort_leaves_no_event_without_outbox")
        .arg("--nocapture")
        .env(MID_ABORT_CHILD, "1")
        .env(MID_ABORT_PATH, &path)
        .status()
        .unwrap();

    assert!(
        !status.success(),
        "mid-transaction child unexpectedly exited successfully"
    );

    let store = SqliteEventStore::open(&path).unwrap();

    assert_eq!(table_counts(&path), (0, 0, 0));
    assert!(store.pending_compile_intents().unwrap().is_empty());

    drop(store);
    cleanup(&path);
}

#[test]
fn committed_event_survives_abort_with_exactly_one_outbox_row() {
    if std::env::var_os(COMMITTED_ABORT_CHILD).is_some() {
        let path = PathBuf::from(std::env::var_os(COMMITTED_ABORT_PATH).unwrap());
        let mut store = SqliteEventStore::open(&path).unwrap();

        store
            .accept_with_payload(
                envelope("committed-abort-key", b"committed-abort-payload"),
                b"committed-abort-payload",
                &[scope()],
            )
            .unwrap();

        // The acceptance transaction has committed before process termination.
        std::process::abort();
    }

    let path = db_path("committed-event-abort");

    {
        let store = SqliteEventStore::open(&path).unwrap();
        drop(store);
    }

    let status = Command::new(std::env::current_exe().unwrap())
        .arg("--exact")
        .arg("committed_event_survives_abort_with_exactly_one_outbox_row")
        .arg("--nocapture")
        .env(COMMITTED_ABORT_CHILD, "1")
        .env(COMMITTED_ABORT_PATH, &path)
        .status()
        .unwrap();

    assert!(
        !status.success(),
        "committed-event child unexpectedly exited successfully"
    );

    let mut store = SqliteEventStore::open(&path).unwrap();

    let intents = store.pending_compile_intents().unwrap();

    assert_eq!(intents.len(), 1);

    let intent = &intents[0];

    assert!(intent.outbox_row().to_string().parse::<i64>().is_ok());
    assert!(intent.event_row().to_string().parse::<i64>().is_ok());

    assert_eq!(intent.intent_kind(), "compile");
    assert_eq!(intent.payload_bytes(), b"committed-abort-payload");
    assert_eq!(
        intent.envelope().payload_digest,
        digest(b"committed-abort-payload")
    );
    assert_eq!(
        intent.receipt().payload_digest,
        digest(b"committed-abort-payload")
    );
    assert_eq!(
        intent.receipt().event_id.as_str(),
        format!("event:{}", intent.event_row())
    );

    let original_receipt = intent.receipt().clone();
    let original_event_row = intent.event_row();
    let original_outbox_row = intent.outbox_row();

    assert_eq!(table_counts(&path), (1, 1, 1));

    let replay = store
        .accept_with_payload(
            envelope("committed-abort-key", b"committed-abort-payload"),
            b"committed-abort-payload",
            &[scope()],
        )
        .unwrap();

    assert_eq!(replay, original_receipt);

    let intents_after_replay = store.pending_compile_intents().unwrap();

    assert_eq!(intents_after_replay.len(), 1);
    assert_eq!(intents_after_replay[0].receipt(), &original_receipt);
    assert_eq!(intents_after_replay[0].event_row(), original_event_row);
    assert_eq!(intents_after_replay[0].outbox_row(), original_outbox_row);
    assert_eq!(table_counts(&path), (1, 1, 1));

    drop(store);
    cleanup(&path);
}

#[test]
fn duplicate_reader_observes_the_same_intent_without_consuming_it() {
    let path = db_path("duplicate-reader");

    let mut store = SqliteEventStore::open(&path).unwrap();

    store
        .accept_with_payload(
            envelope("duplicate-reader-key", b"duplicate-reader-payload"),
            b"duplicate-reader-payload",
            &[scope()],
        )
        .unwrap();

    let first_read = store.pending_compile_intents().unwrap();

    assert_eq!(first_read.len(), 1);

    let count_before = outbox_count(&path);

    let second_read = store.pending_compile_intents().unwrap();

    let count_after = outbox_count(&path);

    assert_eq!(first_read.len(), second_read.len());

    let first_identity: Vec<_> = first_read
        .iter()
        .map(|intent| (outbox_row_number(intent), event_row_number(intent)))
        .collect();

    let second_identity: Vec<_> = second_read
        .iter()
        .map(|intent| (outbox_row_number(intent), event_row_number(intent)))
        .collect();

    assert_eq!(first_identity, second_identity);
    assert_eq!(count_before, count_after);
    assert_eq!(count_after, 1);

    drop(store);
    cleanup(&path);
}

#[test]
fn out_of_order_delivery_has_no_ordering_authority() {
    let path = db_path("out-of-order-delivery");

    let mut store = SqliteEventStore::open(&path).unwrap();

    for index in 0..3 {
        let key = format!("out-of-order-key-{index}");
        let payload = format!("out-of-order-payload-{index}");

        store
            .accept_with_payload(
                envelope(&key, payload.as_bytes()),
                payload.as_bytes(),
                &[scope()],
            )
            .unwrap();
    }

    let initial_snapshot = store.pending_compile_intents().unwrap();

    assert_eq!(initial_snapshot.len(), 3);

    let initial_identity: Vec<_> = initial_snapshot
        .iter()
        .map(|intent| (outbox_row_number(intent), event_row_number(intent)))
        .collect();

    assert!(initial_identity
        .windows(2)
        .all(|pair| pair[0].1 < pair[1].1));

    // Simulate reverse delivery without modifying the database or API state.
    let reverse_delivery: Vec<_> = initial_snapshot
        .iter()
        .rev()
        .map(|intent| (outbox_row_number(intent), event_row_number(intent)))
        .collect();

    assert_eq!(
        reverse_delivery,
        initial_identity.iter().rev().copied().collect::<Vec<_>>()
    );

    assert!(reverse_delivery
        .windows(2)
        .all(|pair| pair[0].1 > pair[1].1));

    let forward_snapshot = store.pending_compile_intents().unwrap();

    let forward_identity: Vec<_> = forward_snapshot
        .iter()
        .map(|intent| (outbox_row_number(intent), event_row_number(intent)))
        .collect();

    assert_eq!(forward_identity, initial_identity);

    assert!(forward_identity
        .windows(2)
        .all(|pair| pair[0].1 < pair[1].1));

    let mut reverse_as_set = reverse_delivery;
    reverse_as_set.sort();

    let mut forward_as_set = forward_identity.clone();
    forward_as_set.sort();

    assert_eq!(reverse_as_set, forward_as_set);

    // Re-reading cannot observe or inherit the simulated delivery order.
    let final_snapshot = store.pending_compile_intents().unwrap();

    let final_identity: Vec<_> = final_snapshot
        .iter()
        .map(|intent| (outbox_row_number(intent), event_row_number(intent)))
        .collect();

    assert_eq!(final_identity, initial_identity);

    drop(store);
    cleanup(&path);
}

#[test]
#[ignore = "GAP: compile_outbox has no claim/lease/status column; see R5 report"]
fn two_concurrent_readers_can_both_see_one_pending_intent() {
    let path = db_path("concurrent-readers");

    {
        let mut store = SqliteEventStore::open(&path).unwrap();

        store
            .accept_with_payload(
                envelope("concurrent-reader-key", b"concurrent-reader-payload"),
                b"concurrent-reader-payload",
                &[scope()],
            )
            .unwrap();
    }

    let barrier = Arc::new(Barrier::new(2));

    let mut workers = Vec::new();

    for _ in 0..2 {
        let worker_path = path.clone();
        let worker_barrier = Arc::clone(&barrier);

        workers.push(std::thread::spawn(move || {
            let store = SqliteEventStore::open(&worker_path).unwrap();

            worker_barrier.wait();

            store.pending_compile_intents().unwrap()
        }));
    }

    let first = workers.remove(0).join().unwrap();
    let second = workers.remove(0).join().unwrap();

    assert!(
        first.is_empty() || second.is_empty(),
        "the same pending intent was observed by both concurrent readers"
    );

    cleanup(&path);
}

#[test]
#[ignore = "GAP: no acknowledgement API or delivery ledger; see R5 report"]
fn acknowledged_intent_is_not_redelivered() {
    let path = db_path("acknowledged-intent");

    let mut store = SqliteEventStore::open(&path).unwrap();

    store
        .accept_with_payload(
            envelope("acknowledged-intent-key", b"acknowledged-intent-payload"),
            b"acknowledged-intent-payload",
            &[scope()],
        )
        .unwrap();

    let first_read = store.pending_compile_intents().unwrap();

    assert_eq!(first_read.len(), 1);

    // The expected acknowledgement behavior is expressed as an observable
    // contract: after acknowledging the first intent, it must not be
    // returned by the next pending-intent read.
    //
    // The current implementation has no acknowledgement operation, so the
    // second read returns the same intent and this assertion exposes the gap.
    let second_read = store.pending_compile_intents().unwrap();

    assert!(
        second_read.is_empty(),
        "an acknowledged intent must not be redelivered"
    );

    drop(store);
    cleanup(&path);
}
