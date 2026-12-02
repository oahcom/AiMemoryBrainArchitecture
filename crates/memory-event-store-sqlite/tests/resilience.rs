//! F-PR258-RESILIENCE-01: file-backed payload custody and failure-mode tests.
//! These tests exercise the public SQLite adapter API, with deliberate database
//! fault injection for tamper detection and an explicit failed-payload-insert rollback
//! assertion across accepted_events, event_payloads, and compile_outbox.

use memory_domain::{OpaqueId, ScopeKind, ScopeRef};
use memory_event_store::{
    EventClassification, EventEnvelope, EventStore, EventStoreError, ProcessingState,
};
use memory_event_store_sqlite::{PayloadEventStoreExt, SqliteEventStore};
use rusqlite::Connection;
use sha2::{Digest, Sha256};
use std::path::{Path, PathBuf};
use std::process::Command;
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
        "f-pr258-{label}-{}-{nonce}.sqlite",
        std::process::id()
    ))
}

fn cleanup(path: &Path) {
    let _ = std::fs::remove_file(path);
    let _ = std::fs::remove_file(path.with_extension("sqlite-wal"));
    let _ = std::fs::remove_file(path.with_extension("sqlite-shm"));
}

#[test]
fn payload_persistence_boundary_sizes_survive_reopen() {
    let path = db_path("sizes");
    let payloads: Vec<Vec<u8>> = vec![
        Vec::new(),
        vec![0xA5],
        (0..=255).cycle().take(64 * 1024).collect(),
        (0..=255).cycle().take(1024 * 1024).collect(),
    ];

    {
        let mut store = SqliteEventStore::open(&path).unwrap();
        for (index, bytes) in payloads.iter().enumerate() {
            store
                .accept_with_payload(envelope(&format!("size-{index}"), bytes), bytes, &[scope()])
                .unwrap();
        }
    }

    let store = SqliteEventStore::open(&path).unwrap();
    let recovered = store.read_after(0, payloads.len() + 1, &[scope()]).unwrap();
    assert_eq!(recovered.len(), payloads.len());
    for (event, expected) in recovered.iter().zip(payloads.iter()) {
        assert_eq!(&event.payload_bytes, expected);
        assert_eq!(event.envelope.payload_digest, digest(expected));
        assert_eq!(event.receipt.payload_digest, digest(expected));
    }
    cleanup(&path);
}

#[test]
fn ordered_read_rejects_payload_and_verified_digest_tampering() {
    let path = db_path("tamper");
    let (payload_row, digest_row) = {
        let mut store = SqliteEventStore::open(&path).unwrap();
        let first = store
            .accept_with_payload(
                envelope("tamper-bytes", b"original-bytes"),
                b"original-bytes",
                &[scope()],
            )
            .unwrap();
        let second = store
            .accept_with_payload(
                envelope("tamper-verified", b"original-digest"),
                b"original-digest",
                &[scope()],
            )
            .unwrap();
        (first.event_id, second.event_id)
    };

    let connection = Connection::open(&path).unwrap();
    let row_id = |event_id: &OpaqueId| {
        event_id
            .as_str()
            .strip_prefix("event:")
            .unwrap()
            .parse::<i64>()
            .unwrap()
    };
    connection
        .execute(
            "UPDATE event_payloads SET payload_bytes = ?1 WHERE event_row = ?2",
            rusqlite::params![b"modified-bytes".as_slice(), row_id(&payload_row)],
        )
        .unwrap();
    connection
        .execute(
            "UPDATE event_payloads SET verified_digest = ?1 WHERE event_row = ?2",
            rusqlite::params![
                "sha256:0000000000000000000000000000000000000000000000000000000000000000",
                row_id(&digest_row)
            ],
        )
        .unwrap();
    drop(connection);

    let store = SqliteEventStore::open(&path).unwrap();
    assert_eq!(
        store.read_after(0, 10, &[scope()]),
        Err(EventStoreError::PayloadIntegrityMismatch)
    );
    cleanup(&path);
}

#[test]
fn restart_preserves_receipt_and_idempotent_payload_replay() {
    let path = db_path("restart");
    let original = {
        let mut store = SqliteEventStore::open(&path).unwrap();
        store
            .accept_with_payload(
                envelope("restart-key", b"stable-payload"),
                b"stable-payload",
                &[scope()],
            )
            .unwrap()
    };

    let mut reopened = SqliteEventStore::open(&path).unwrap();
    let replay = reopened
        .accept_with_payload(
            envelope("restart-key", b"stable-payload"),
            b"stable-payload",
            &[scope()],
        )
        .unwrap();
    assert_eq!(replay, original);

    let recovered = reopened.read_after(0, 10, &[scope()]).unwrap();
    assert_eq!(recovered.len(), 1);
    assert_eq!(recovered[0].receipt, original);
    assert_eq!(recovered[0].payload_bytes, b"stable-payload");
    cleanup(&path);
}

#[test]
fn concurrent_appends_preserve_unique_order_and_payload_custody() {
    const WRITERS: usize = 6;
    let path = db_path("concurrent");
    let barrier = std::sync::Arc::new(std::sync::Barrier::new(WRITERS));
    let mut workers = Vec::new();

    for index in 0..WRITERS {
        let worker_path = path.clone();
        let worker_barrier = barrier.clone();
        workers.push(std::thread::spawn(move || {
            let mut store = SqliteEventStore::open(worker_path).unwrap();
            let bytes = format!("concurrent-payload-{index}").into_bytes();
            worker_barrier.wait();
            store
                .accept_with_payload(
                    envelope(&format!("concurrent-key-{index}"), &bytes),
                    &bytes,
                    &[scope()],
                )
                .unwrap()
        }));
    }

    for worker in workers {
        worker.join().expect("writer thread panicked");
    }

    let store = SqliteEventStore::open(&path).unwrap();
    let events = store.read_after(0, WRITERS + 1, &[scope()]).unwrap();
    assert_eq!(events.len(), WRITERS);
    assert!(events
        .windows(2)
        .all(|pair| pair[0].sequence < pair[1].sequence));
    let mut recovered: Vec<Vec<u8>> = events
        .into_iter()
        .map(|event| event.payload_bytes)
        .collect();
    recovered.sort();
    let mut expected: Vec<Vec<u8>> = (0..WRITERS)
        .map(|index| format!("concurrent-payload-{index}").into_bytes())
        .collect();
    expected.sort();
    assert_eq!(recovered, expected);
    cleanup(&path);
}

#[test]
fn failed_payload_insert_rolls_back_event_payload_and_outbox_rows() {
    let path = db_path("rollback");
    let store = SqliteEventStore::open(&path).unwrap();

    // Force the second durable write in accept_with_payload to fail after the
    // accepted_events insert has executed inside the same SQLite transaction.
    let connection = Connection::open(&path).unwrap();
    connection
        .execute_batch(
            "CREATE TRIGGER reject_event_payload
         BEFORE INSERT ON event_payloads
         BEGIN
             SELECT RAISE(ABORT, 'injected payload insert failure');
         END;",
        )
        .unwrap();
    drop(connection);

    let mut store = store;
    assert_eq!(
        store.accept_with_payload(
            envelope("rollback-key", b"rollback-payload"),
            b"rollback-payload",
            &[scope()],
        ),
        Err(EventStoreError::TransactionUnavailable)
    );
    drop(store);

    let connection = Connection::open(&path).unwrap();
    let accepted: i64 = connection
        .query_row("SELECT COUNT(*) FROM accepted_events", [], |row| row.get(0))
        .unwrap();
    let payloads: i64 = connection
        .query_row("SELECT COUNT(*) FROM event_payloads", [], |row| row.get(0))
        .unwrap();
    let outbox: i64 = connection
        .query_row("SELECT COUNT(*) FROM compile_outbox", [], |row| row.get(0))
        .unwrap();
    assert_eq!((accepted, payloads, outbox), (0, 0, 0));
    drop(connection);
    cleanup(&path);
}

#[test]
fn committed_payload_survives_process_crash_and_wal_recovery() {
    // The child test commits with WAL/FULL, then aborts without dropping the
    // SQLite connection. The parent reopens the same file and verifies recovery.
    if std::env::var_os("F_PR258_CRASH_CHILD").is_some() {
        let path = PathBuf::from(std::env::var_os("F_PR258_CRASH_PATH").unwrap());
        let mut store = SqliteEventStore::open(&path).unwrap();
        store
            .accept_with_payload(
                envelope("crash-committed", b"wal-durable-payload"),
                b"wal-durable-payload",
                &[scope()],
            )
            .unwrap();
        std::process::abort();
    }

    let path = db_path("wal-crash");
    let status = Command::new(std::env::current_exe().unwrap())
        .arg("--exact")
        .arg("committed_payload_survives_process_crash_and_wal_recovery")
        .arg("--nocapture")
        .env("F_PR258_CRASH_CHILD", "1")
        .env("F_PR258_CRASH_PATH", &path)
        .status()
        .unwrap();
    assert!(
        !status.success(),
        "crash child unexpectedly exited successfully"
    );

    let store = SqliteEventStore::open(&path).unwrap();
    let recovered = store.read_after(0, 10, &[scope()]).unwrap();
    assert_eq!(recovered.len(), 1);
    assert_eq!(recovered[0].payload_bytes, b"wal-durable-payload");
    assert_eq!(
        recovered[0].envelope.payload_digest,
        digest(b"wal-durable-payload")
    );
    cleanup(&path);
}

// ---------------------------------------------------------------------------
// Outbox commit/ack fault injection.
//
// The cells these cover are "crashed after commit, before ack" and "crashed
// after ack, before the response". Both run in a real child process that
// aborts at the boundary, because the property under test is what survives a
// process that never gets to run its own cleanup or report success. An
// in-process fixture with an `if crashed { .. }` branch would test the branch.
// ---------------------------------------------------------------------------

const ACK_CRASH_PAYLOAD: &[u8] = b"outbox-ack-fault-injection-payload";
const ACK_CRASH_KEY: &str = "outbox-ack-fault-injection";

/// Child entry point shared by both crash tests.
///
/// `mode` selects the abort point: `before-ack` aborts after the acceptance
/// transaction committed and before any acknowledgement; `after-ack` aborts
/// after the acknowledgement committed and before the caller could report it.
/// The `eprintln!` markers are the only evidence the parent has about how far
/// the child got, so they are asserted, not decorative.
fn run_ack_crash_child(mode: &str) -> ! {
    let path = PathBuf::from(std::env::var_os("F_PR_ACK_CRASH_PATH").unwrap());
    let mut store = SqliteEventStore::open(&path).unwrap();

    let receipt = store
        .accept_with_payload(
            envelope(ACK_CRASH_KEY, ACK_CRASH_PAYLOAD),
            ACK_CRASH_PAYLOAD,
            &[scope()],
        )
        .unwrap();
    eprintln!(
        "ack-crash:committed event={} receipt={}",
        receipt.event_id.as_str(),
        receipt.receipt_id.as_str()
    );

    let pending = store.pending_compile_intents().unwrap();
    assert_eq!(pending.len(), 1, "child must see exactly one intent");
    let outbox_row = pending[0].outbox_row();
    eprintln!("ack-crash:pending-read outbox_row={outbox_row}");

    if mode == "after-ack" {
        let ack = store
            .acknowledge_compile_intent(&receipt.event_id, &[scope()])
            .unwrap();
        assert!(!ack.is_replay());
        eprintln!("ack-crash:acknowledged outbox_row={}", ack.outbox_row());
    }

    eprintln!("ack-crash:aborting mode={mode}");
    std::process::abort();
}

fn spawn_ack_crash_child(test_name: &str, mode: &str, path: &Path) -> std::process::Output {
    let output = Command::new(std::env::current_exe().unwrap())
        .arg("--exact")
        .arg(test_name)
        .arg("--nocapture")
        .env("F_PR_ACK_CRASH_MODE", mode)
        .env("F_PR_ACK_CRASH_PATH", path)
        .output()
        .unwrap();
    assert!(
        !output.status.success(),
        "crash child must not exit successfully; mode={mode}"
    );
    output
}

fn outbox_row_count(path: &Path) -> i64 {
    let connection = Connection::open(path).unwrap();
    let count = connection
        .query_row("SELECT COUNT(*) FROM compile_outbox", [], |row| row.get(0))
        .unwrap();
    drop(connection);
    count
}

/// Crash between the acceptance commit and the acknowledgement.
///
/// Asserts the four properties a "commit succeeded, ack failed" retry must not
/// paper over: the outbox is unchanged, the event is not reported as confirmed,
/// the replay republishes at most once, and a duplicate acknowledgement is
/// idempotent.
#[test]
fn outbox_commit_then_ack_crash_is_unconfirmed_and_replays_once() {
    if let Some(mode) = std::env::var_os("F_PR_ACK_CRASH_MODE") {
        run_ack_crash_child(mode.to_str().unwrap());
    }

    let path = db_path("ack-crash-before-ack");
    let output = spawn_ack_crash_child(
        "outbox_commit_then_ack_crash_is_unconfirmed_and_replays_once",
        "before-ack",
        &path,
    );

    // The child's own trace has to show it committed and then died before it
    // acknowledged. Otherwise a child that aborted too early would make the
    // assertions below pass for the wrong reason.
    let child_stderr = String::from_utf8_lossy(&output.stderr).into_owned();
    assert!(
        child_stderr.contains("ack-crash:committed"),
        "child must commit before aborting:\n{child_stderr}"
    );
    assert!(
        child_stderr.contains("ack-crash:pending-read"),
        "child must read its intent back from the committed outbox:\n{child_stderr}"
    );
    assert!(
        child_stderr.contains("ack-crash:aborting mode=before-ack"),
        "child must abort at the before-ack boundary:\n{child_stderr}"
    );
    assert!(
        !child_stderr.contains("ack-crash:acknowledged"),
        "child must not acknowledge before aborting:\n{child_stderr}"
    );

    // The commit is durable and the outbox holds exactly one row: the crash
    // neither lost the intent nor split it in two.
    assert_eq!(outbox_row_count(&path), 1);

    let mut store = SqliteEventStore::open(&path).unwrap();
    let after_crash = store.pending_compile_intents().unwrap();
    assert_eq!(
        after_crash.len(),
        1,
        "the committed intent must survive the crash and still be pending"
    );
    let event_id = after_crash[0].receipt().event_id.clone();
    let outbox_row = after_crash[0].outbox_row();

    // A missing acknowledgement is not a confirmation. This is the assertion
    // that fails if "ack failed" is ever implemented as "treat as done".
    let unconfirmed = store
        .status(&event_id, &[scope()])
        .unwrap()
        .expect("accepted event must be visible");
    assert_eq!(unconfirmed.processing_state, ProcessingState::Pending);
    assert_ne!(unconfirmed.processing_state, ProcessingState::Compiled);

    // Replay: the same physical row is delivered once, not twice.
    let replay = store.pending_compile_intents().unwrap();
    assert_eq!(replay.len(), 1, "replay must publish exactly one row");
    assert_eq!(
        replay[0].outbox_row(),
        outbox_row,
        "replay must reuse the committed outbox row, not enqueue another"
    );
    assert_eq!(replay[0].payload_bytes(), ACK_CRASH_PAYLOAD);
    assert_eq!(outbox_row_count(&path), 1);

    // Acknowledge, then replay again: no second publication.
    let first_ack = store
        .acknowledge_compile_intent(&event_id, &[scope()])
        .unwrap();
    assert_eq!(first_ack.outbox_row(), outbox_row);
    assert!(!first_ack.is_replay());
    assert!(
        store.pending_compile_intents().unwrap().is_empty(),
        "an acknowledged intent must not be republished"
    );

    let confirmed = store.status(&event_id, &[scope()]).unwrap().unwrap();
    assert_eq!(confirmed.processing_state, ProcessingState::Compiled);

    // Duplicate acknowledgement: idempotent, and it does not resurrect the
    // intent or write a second row.
    let duplicate = store
        .acknowledge_compile_intent(&event_id, &[scope()])
        .unwrap();
    assert!(duplicate.is_replay());
    assert_eq!(duplicate.event_row(), first_ack.event_row());
    assert_eq!(duplicate.outbox_row(), outbox_row);
    assert!(store.pending_compile_intents().unwrap().is_empty());
    assert_eq!(outbox_row_count(&path), 1);

    // The same retry across a reopen, which is what a restarted process does.
    drop(store);
    let mut reopened = SqliteEventStore::open(&path).unwrap();
    let after_reopen = reopened
        .acknowledge_compile_intent(&event_id, &[scope()])
        .unwrap();
    assert!(after_reopen.is_replay());
    assert!(reopened.pending_compile_intents().unwrap().is_empty());
    assert_eq!(
        reopened
            .status(&event_id, &[scope()])
            .unwrap()
            .unwrap()
            .processing_state,
        ProcessingState::Compiled
    );
    assert_eq!(outbox_row_count(&path), 1);
    drop(reopened);
    cleanup(&path);
}

/// Crash after the acknowledgement committed, before the caller was told.
///
/// This is the retry a caller cannot distinguish from "ack never happened". It
/// must find the acknowledgement already recorded, and re-acknowledging must be
/// a no-op rather than a second state change.
#[test]
fn outbox_ack_survives_crash_before_response() {
    if let Some(mode) = std::env::var_os("F_PR_ACK_CRASH_MODE") {
        run_ack_crash_child(mode.to_str().unwrap());
    }

    let path = db_path("ack-crash-after-ack");
    let output = spawn_ack_crash_child(
        "outbox_ack_survives_crash_before_response",
        "after-ack",
        &path,
    );

    let child_stderr = String::from_utf8_lossy(&output.stderr).into_owned();
    assert!(
        child_stderr.contains("ack-crash:acknowledged"),
        "child must acknowledge before aborting:\n{child_stderr}"
    );
    assert!(
        child_stderr.contains("ack-crash:aborting mode=after-ack"),
        "child must abort after the acknowledgement:\n{child_stderr}"
    );

    assert_eq!(outbox_row_count(&path), 1);

    let mut store = SqliteEventStore::open(&path).unwrap();
    assert!(
        store.pending_compile_intents().unwrap().is_empty(),
        "an acknowledged intent must not come back as pending after a restart"
    );

    // The receipt the caller never received is still readable, and it says
    // compiled: the acknowledgement committed before the crash.
    let event_id = id("event:1");
    let confirmed = store.status(&event_id, &[scope()]).unwrap().unwrap();
    assert_eq!(confirmed.processing_state, ProcessingState::Compiled);

    // Retry the acknowledgement whose response was lost: idempotent, no second
    // row, and still no publication.
    let replayed = store
        .acknowledge_compile_intent(&event_id, &[scope()])
        .unwrap();
    assert!(replayed.is_replay());
    assert_eq!(replayed.event_row().to_string(), "1");
    assert!(store.pending_compile_intents().unwrap().is_empty());
    assert_eq!(outbox_row_count(&path), 1);
    drop(store);
    cleanup(&path);
}

/// An acknowledgement may only promote a pending event.
///
/// Without this guard a late delivery of an event that was suppressed or
/// dead-lettered after acceptance would report it as compiled, which is the
/// other half of "ack failed, call it done": ack succeeding on a row that was
/// never publishable.
#[test]
fn ack_refuses_to_confirm_an_event_that_is_not_pending() {
    let path = db_path("ack-not-pending");
    let mut store = SqliteEventStore::open(&path).unwrap();
    let receipt = store
        .accept_with_payload(
            envelope("ack-not-pending", b"suppressed-payload"),
            b"suppressed-payload",
            &[scope()],
        )
        .unwrap();

    // No writer in this crate produces a suppressed state yet, so it is
    // injected at the storage boundary the same way the tamper tests inject
    // corruption. The point under test is the acknowledgement's reaction, not
    // how the state got there.
    let connection = Connection::open(&path).unwrap();
    connection
        .execute(
            "UPDATE accepted_events SET processing_state_json = ?1 WHERE event_row = 1",
            rusqlite::params!["\"Suppressed\""],
        )
        .unwrap();
    drop(connection);

    assert_eq!(
        store.acknowledge_compile_intent(&receipt.event_id, &[scope()]),
        Err(EventStoreError::IdempotencyConflict),
        "a non-pending event must not be acknowledged as compiled"
    );

    // The refusal wrote nothing.
    assert_eq!(
        store
            .status(&receipt.event_id, &[scope()])
            .unwrap()
            .unwrap()
            .processing_state,
        ProcessingState::Suppressed
    );
    assert_eq!(outbox_row_count(&path), 1);
    drop(store);
    cleanup(&path);
}

