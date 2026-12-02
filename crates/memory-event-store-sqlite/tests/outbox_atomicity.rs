//! Outbox atomicity and failure-mode tests.
//!
//! Invariants and their relationship to the implemented design:
//!
//! 1. Enqueue atomicity: PROVEN. `accept_with_payload` inserts into
//!    `accepted_events`, `event_payloads`, and `compile_outbox` inside one
//!    `BEGIN IMMEDIATE` transaction. An injected outbox insertion failure
//!    must roll back all three writes.
//!
//! 2. Exclusive claiming: DESIGN GAP. `compile_outbox` has no status,
//!    claimed_at, lease, or claim operation. `pending_compile_intents`
//!    returns read-only snapshots. Two readers can therefore observe the
//!    same intent. This test proves the absence of claiming semantics.
//!
//! 3. Idempotent acknowledgement: DESIGN GAP. There is no acknowledgement
//!    API, delivery state, or delivery ledger. Acceptance idempotency is
//!    tested separately and must not be mistaken for acknowledgement
//!    idempotency.
//!
//! 4. Crash recovery: PARTIALLY PROVEN. A committed, unconsumed intent
//!    survives process termination and database reopening. Reclaim after
//!    lease expiration cannot be tested because leases and claims do not
//!    exist.
//!
//! 5. Monotonic ordering: PROVEN for the implemented physical ordering.
//!    Outbox row identifiers and accepted-event row identifiers increase
//!    across committed appends. Replaying an accepted event does not create
//!    another outbox row. These identifiers are physical SQLite row IDs,
//!    not D-issued logical cursors.
//!
//! No production semantics are modified by these tests.

use memory_domain::{OpaqueId, ScopeKind, ScopeRef};
use memory_event_store::{EventClassification, EventEnvelope, EventStoreError};
use memory_event_store_sqlite::{PayloadEventStoreExt, SqliteEventStore};
use rusqlite::Connection;
use sha2::{Digest, Sha256};
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::{Arc, Barrier};
use std::time::{SystemTime, UNIX_EPOCH};

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).unwrap()
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("resilience-scope"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:resilience-scope".into(),
    }
}

fn digest(bytes: &[u8]) -> String {
    format!("sha256:{:x}", Sha256::digest(bytes))
}

fn envelope(key: &str, bytes: &[u8]) -> EventEnvelope {
    EventEnvelope {
        event_kind: "observation".into(),
        source_type: "resilience-test".into(),
        source_id: id("resilience-source"),
        producer_actor_ref: id("resilience-actor"),
        scope_refs: vec![scope()],
        event_time: None,
        payload_ref: format!("payload://{key}"),
        payload_digest: digest(bytes),
        classification: EventClassification::Observed,
        idempotency_key: key.into(),
        retention_class: "default".into(),
        correlation_id: id("resilience-correlation"),
    }
}

fn db_path(label: &str) -> PathBuf {
    let nonce = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap()
        .as_nanos();

    std::env::temp_dir().join(format!(
        "outbox-atomicity-{label}-{}-{nonce}.sqlite",
        std::process::id()
    ))
}

fn cleanup(path: &Path) {
    let _ = std::fs::remove_file(path);
    let _ = std::fs::remove_file(path.with_extension("sqlite-wal"));
    let _ = std::fs::remove_file(path.with_extension("sqlite-shm"));
}

fn table_count(connection: &Connection, table: &str) -> i64 {
    match table {
        "accepted_events" | "event_payloads" | "compile_outbox" => {}
        _ => panic!("unexpected table name"),
    }

    connection
        .query_row(&format!("SELECT COUNT(*) FROM {table}"), [], |row| {
            row.get(0)
        })
        .unwrap()
}

fn numeric_row(value: impl std::fmt::Display) -> i64 {
    value.to_string().parse::<i64>().unwrap()
}

#[test]
fn outbox_enqueue_and_business_commit_are_atomic() {
    let path = db_path("enqueue-rollback");

    let mut store = SqliteEventStore::open(&path).unwrap();

    // Reject the outbox insertion after the accepted-event and payload
    // insertions have executed inside the same transaction.
    let connection = Connection::open(&path).unwrap();

    connection
        .execute_batch(
            "CREATE TRIGGER reject_compile_outbox
             BEFORE INSERT ON compile_outbox
             BEGIN
                 SELECT RAISE(ABORT, 'injected outbox insertion failure');
             END;",
        )
        .unwrap();

    drop(connection);

    assert_eq!(
        store.accept_with_payload(
            envelope("outbox-rollback-key", b"outbox-rollback-payload"),
            b"outbox-rollback-payload",
            &[scope()],
        ),
        Err(EventStoreError::TransactionUnavailable)
    );

    drop(store);

    let connection = Connection::open(&path).unwrap();

    let accepted = table_count(&connection, "accepted_events");
    let payloads = table_count(&connection, "event_payloads");
    let outbox = table_count(&connection, "compile_outbox");

    assert_eq!((accepted, payloads, outbox), (0, 0, 0));

    drop(connection);
    cleanup(&path);
}

#[test]
fn outbox_claiming_is_not_exclusive_without_claim_state() {
    let path = db_path("claim-gap");

    {
        let mut store = SqliteEventStore::open(&path).unwrap();

        store
            .accept_with_payload(
                envelope("claim-gap-key", b"claim-gap-payload"),
                b"claim-gap-payload",
                &[scope()],
            )
            .unwrap();
    }

    // TODO(outbox-atomicity-gap): compile_outbox has no status or claimed_at
    // column, and the adapter exposes no claim operation. Consequently,
    // BEGIN IMMEDIATE/CAS claiming semantics cannot be exercised.
    //
    // Each reader opens its own SQLite connection, as required because
    // SqliteEventStore owns a non-Sync rusqlite Connection.
    let barrier = Arc::new(Barrier::new(2));

    let (first, second) = std::thread::scope(|threads| {
        let first_path = path.clone();
        let first_barrier = Arc::clone(&barrier);

        let first_reader = threads.spawn(move || {
            let store = SqliteEventStore::open(&first_path).unwrap();

            first_barrier.wait();

            store.pending_compile_intents().unwrap()
        });

        let second_path = path.clone();
        let second_barrier = Arc::clone(&barrier);

        let second_reader = threads.spawn(move || {
            let store = SqliteEventStore::open(&second_path).unwrap();

            second_barrier.wait();

            store.pending_compile_intents().unwrap()
        });

        (first_reader.join().unwrap(), second_reader.join().unwrap())
    });

    assert_eq!(first.len(), 1);
    assert_eq!(second.len(), 1);

    // Both readers observe the same durable intent. This is a read-only
    // snapshot, not an exclusive claim.
    assert_eq!(first, second);
    assert_eq!(first[0].intent_kind(), "compile");
    assert_eq!(first[0].payload_bytes(), b"claim-gap-payload");

    cleanup(&path);
}

#[test]
fn outbox_acknowledgement_idempotency_is_not_implemented() {
    let path = db_path("ack-gap");

    let mut store = SqliteEventStore::open(&path).unwrap();

    let original = store
        .accept_with_payload(
            envelope("ack-gap-key", b"ack-gap-payload"),
            b"ack-gap-payload",
            &[scope()],
        )
        .unwrap();

    let initial = store.pending_compile_intents().unwrap();

    assert_eq!(initial.len(), 1);

    // Replaying the same accepted event returns its original receipt.
    let replay = store
        .accept_with_payload(
            envelope("ack-gap-key", b"ack-gap-payload"),
            b"ack-gap-payload",
            &[scope()],
        )
        .unwrap();

    assert_eq!(replay, original);

    // Reading the pending intent again does not consume or mark it.
    let repeated = store.pending_compile_intents().unwrap();

    assert_eq!(repeated, initial);
    assert_eq!(repeated.len(), 1);

    // Verify that acceptance replay did not create another outbox row.
    let connection = Connection::open(&path).unwrap();

    assert_eq!(table_count(&connection, "accepted_events"), 1);
    assert_eq!(table_count(&connection, "event_payloads"), 1);
    assert_eq!(table_count(&connection, "compile_outbox"), 1);

    // TODO(outbox-atomicity-gap): there is no ack API, delivered state,
    // delivery ledger, or delivery record. The test above proves acceptance
    // idempotency and persistent read-only snapshots only. It cannot prove
    // repeated acknowledgement idempotency or exactly-once delivery.

    drop(connection);
    drop(store);
    cleanup(&path);
}

#[test]
fn outbox_committed_intent_survives_process_crash() {
    const CHILD_ENV: &str = "OUTBOX_ATOMICITY_CRASH_CHILD";
    const PATH_ENV: &str = "OUTBOX_ATOMICITY_CRASH_PATH";

    // Child process: commit an intent and terminate abruptly without
    // explicitly dropping the store or performing cleanup.
    if std::env::var_os(CHILD_ENV).is_some() {
        let path = PathBuf::from(std::env::var_os(PATH_ENV).unwrap());

        let mut store = SqliteEventStore::open(&path).unwrap();

        store
            .accept_with_payload(
                envelope("crash-recovery-key", b"crash-recovery-payload"),
                b"crash-recovery-payload",
                &[scope()],
            )
            .unwrap();

        std::process::abort();
    }

    let path = db_path("crash-recovery");

    let status = Command::new(std::env::current_exe().unwrap())
        .arg("--exact")
        .arg("outbox_committed_intent_survives_process_crash")
        .arg("--nocapture")
        .env(CHILD_ENV, "1")
        .env(PATH_ENV, &path)
        .status()
        .unwrap();

    assert!(
        !status.success(),
        "crash child unexpectedly exited successfully"
    );

    // Parent process: reopen the database and verify the committed intent
    // and payload remain available.
    let store = SqliteEventStore::open(&path).unwrap();

    let recovered = store.pending_compile_intents().unwrap();

    assert_eq!(recovered.len(), 1);
    assert_eq!(recovered[0].intent_kind(), "compile");
    assert_eq!(
        recovered[0].envelope().idempotency_key,
        "crash-recovery-key"
    );
    assert_eq!(recovered[0].payload_bytes(), b"crash-recovery-payload");
    assert_eq!(
        recovered[0].receipt().payload_digest,
        digest(b"crash-recovery-payload")
    );

    // Reading after restart remains non-consuming.
    let repeated = store.pending_compile_intents().unwrap();

    assert_eq!(repeated, recovered);

    // TODO(outbox-atomicity-gap): the committed intent survives process
    // termination, but there is no claim, lease, claimed_at, or expiry
    // mechanism. Recovery through expiration and re-claim cannot be proven
    // because those operations do not exist in the current design.

    drop(store);
    cleanup(&path);
}

#[test]
fn outbox_order_and_cursor_are_monotonic_across_retries() {
    let path = db_path("monotonic-order");

    let mut store = SqliteEventStore::open(&path).unwrap();

    let first = store
        .accept_with_payload(
            envelope("monotonic-key-1", b"monotonic-payload-1"),
            b"monotonic-payload-1",
            &[scope()],
        )
        .unwrap();

    let second = store
        .accept_with_payload(
            envelope("monotonic-key-2", b"monotonic-payload-2"),
            b"monotonic-payload-2",
            &[scope()],
        )
        .unwrap();

    let third = store
        .accept_with_payload(
            envelope("monotonic-key-3", b"monotonic-payload-3"),
            b"monotonic-payload-3",
            &[scope()],
        )
        .unwrap();

    // Retry an earlier accepted event. It must return the original receipt
    // and must not allocate another accepted-event or outbox row.
    let retry = store
        .accept_with_payload(
            envelope("monotonic-key-1", b"monotonic-payload-1"),
            b"monotonic-payload-1",
            &[scope()],
        )
        .unwrap();

    assert_eq!(retry, first);

    let intents = store.pending_compile_intents().unwrap();

    assert_eq!(intents.len(), 3);

    let outbox_rows: Vec<i64> = intents
        .iter()
        .map(|intent| numeric_row(intent.outbox_row()))
        .collect();

    let event_rows: Vec<i64> = intents
        .iter()
        .map(|intent| numeric_row(intent.event_row()))
        .collect();

    // Physical row identifiers must increase in the same order as the
    // accepted events returned by the append operations.
    assert!(outbox_rows.windows(2).all(|pair| pair[0] < pair[1]));
    assert!(event_rows.windows(2).all(|pair| pair[0] < pair[1]));

    assert_eq!(intents[0].receipt(), &first);
    assert_eq!(intents[1].receipt(), &second);
    assert_eq!(intents[2].receipt(), &third);

    // A retry must not create an additional outbox entry or move the
    // existing entry backwards in the ordered snapshot.
    let repeated = store.pending_compile_intents().unwrap();

    assert_eq!(repeated, intents);

    // The event-store read cursor is the accepted-event sequence.
    // Verify that its ordered pagination is also strictly increasing.
    let first_page = store.read_after(0, 1, &[scope()]).unwrap();

    assert_eq!(first_page.len(), 1);
    assert_eq!(first_page[0].receipt, first);

    let second_page = store
        .read_after(first_page[0].sequence, 1, &[scope()])
        .unwrap();

    assert_eq!(second_page.len(), 1);
    assert_eq!(second_page[0].receipt, second);
    assert!(second_page[0].sequence > first_page[0].sequence);

    let third_page = store
        .read_after(second_page[0].sequence, 1, &[scope()])
        .unwrap();

    assert_eq!(third_page.len(), 1);
    assert_eq!(third_page[0].receipt, third);
    assert!(third_page[0].sequence > second_page[0].sequence);

    assert!(store
        .read_after(third_page[0].sequence, 1, &[scope()])
        .unwrap()
        .is_empty());

    // TODO(outbox-atomicity-gap): these are physical SQLite row IDs and
    // accepted-event read sequences. No independent logical outbox stream
    // cursor or delivery-retry cursor is implemented.

    drop(store);
    cleanup(&path);
}
