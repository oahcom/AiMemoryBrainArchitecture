use memory_event_store_sqlite::forget_fence::{ForgetFence, ForgetFenceError};
use rusqlite::{params, Connection};
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{mpsc, Arc, Barrier};
use std::thread;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

fn temp(name: &str) -> PathBuf {
    // The counter, not the clock, is what makes the name unique: the Windows
    // tick is coarse enough for two tests to read the same nanos. Unique per
    // process only; two processes sharing a temp dir still collide -- swap in
    // `tempfile::TempDir` if that ever matters.
    static COUNTER: AtomicU64 = AtomicU64::new(0);
    let seq = COUNTER.fetch_add(1, Ordering::Relaxed);
    let n = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap()
        .as_nanos();
    std::env::temp_dir().join(format!(
        "forget-fence-it-{name}-{}-{n}-{seq}",
        std::process::id()
    ))
}
fn schema(path: &Path) {
    let db = Connection::open(path).unwrap();
    db.execute_batch(
        "PRAGMA foreign_keys=ON;
         CREATE TABLE accepted_events(event_row INTEGER PRIMARY KEY,scope_json TEXT NOT NULL,idempotency_key TEXT NOT NULL);
         CREATE TABLE event_payloads(event_row INTEGER PRIMARY KEY REFERENCES accepted_events(event_row) ON DELETE RESTRICT,payload_bytes BLOB NOT NULL);
         CREATE TABLE compile_outbox(event_row INTEGER PRIMARY KEY REFERENCES accepted_events(event_row) ON DELETE RESTRICT,intent_kind TEXT NOT NULL);"
    ).unwrap();
}
fn event(db: &Connection, key: &str, namespace: &str) {
    let scope =
        serde_json::json!([{"scope_id":"scope-id","scope_kind":"User","namespace_key":namespace}])
            .to_string();
    db.execute(
        "INSERT INTO accepted_events(scope_json,idempotency_key) VALUES(?1,?2)",
        params![scope, key],
    )
    .unwrap();
    let id = db.last_insert_rowid();
    db.execute(
        "INSERT INTO event_payloads VALUES(?1,?2)",
        params![id, b"payload".as_slice()],
    )
    .unwrap();
    db.execute("INSERT INTO compile_outbox VALUES(?1,'compile')", [id])
        .unwrap();
}
fn fixture() -> (PathBuf, PathBuf, PathBuf, ForgetFence) {
    let root = temp("fixture");
    fs::create_dir_all(&root).unwrap();
    let live = root.join("live.sqlite");
    let backup = root.join("backup.sqlite");
    let fence_path = root.join("fence.sqlite");
    schema(&live);
    {
        let db = Connection::open(&live).unwrap();
        event(&db, "alice", "user:alice");
        event(&db, "bob", "user:bob");
    }
    fs::copy(&live, &backup).unwrap();
    let fence = ForgetFence::open(&fence_path).unwrap();
    (live, backup, fence_path, fence)
}
fn counts(path: &Path) -> (i64, i64, i64) {
    let db = Connection::open(path).unwrap();
    (
        db.query_row("SELECT COUNT(*) FROM accepted_events", [], |r| r.get(0))
            .unwrap(),
        db.query_row("SELECT COUNT(*) FROM event_payloads", [], |r| r.get(0))
            .unwrap(),
        db.query_row("SELECT COUNT(*) FROM compile_outbox", [], |r| r.get(0))
            .unwrap(),
    )
}

#[test]
fn restore_anti_resurrection_and_preserves_other_scope() {
    let (live, backup, _, fence) = fixture();
    let first = fence.record_forget("user:alice", "sha256:forget").unwrap();
    assert_eq!(
        fence.record_forget("user:alice", "sha256:forget").unwrap(),
        first
    );
    assert_eq!(fence.restore_backup(&backup, &live).unwrap(), 1);
    assert_eq!(counts(&live), (1, 1, 1));
    let db = Connection::open(&live).unwrap();
    assert_eq!(
        db.query_row("SELECT idempotency_key FROM accepted_events", [], |r| {
            r.get::<_, String>(0)
        })
        .unwrap(),
        "bob"
    );
    assert_eq!(
        db.query_row("PRAGMA integrity_check", [], |r| r.get::<_, String>(0))
            .unwrap(),
        "ok"
    );
}

#[test]
fn missing_or_corrupt_fence_fails_closed() {
    let (live, backup, fence_path, _) = fixture();
    let missing = ForgetFence::open_existing(temp("missing.sqlite"));
    assert!(matches!(missing, Err(ForgetFenceError::InvalidFence(_))));
    let corrupt_path = temp("corrupt.sqlite");
    Connection::open(&corrupt_path).unwrap().close().unwrap();
    assert!(ForgetFence::open_existing(&corrupt_path).is_err());
    assert_eq!(counts(&live), (2, 2, 2));
    let valid = ForgetFence::open_existing(&fence_path).unwrap();
    assert!(valid.restore_backup(&backup, &live).is_ok());
}

#[test]
fn malformed_scope_refuses_activation_without_partial_change() {
    let (live, backup, _, fence) = fixture();
    let db = Connection::open(&backup).unwrap();
    db.execute(
        "UPDATE accepted_events SET scope_json='not-json' WHERE idempotency_key='alice'",
        [],
    )
    .unwrap();
    assert!(matches!(
        fence.restore_backup(&backup, &live),
        Err(ForgetFenceError::InvalidScope(_))
    ));
    assert_eq!(counts(&live), (2, 2, 2));
}

#[test]
fn crash_after_fence_commit_is_retried_without_resurrection() {
    let (live, backup, _, fence) = fixture();
    fence.record_forget("user:alice", "sha256:forget").unwrap();
    assert_eq!(counts(&live), (2, 2, 2)); // crash before live purge
    assert_eq!(fence.restore_backup(&backup, &live).unwrap(), 1);
    assert_eq!(counts(&live), (1, 1, 1));
}

#[test]
fn concurrent_forget_waits_for_restore_snapshot_lock() {
    let (_, _, fence_path, fence) = fixture();

    // Reverse case: with no restore snapshot lock held, the very same write
    // succeeds and is durable. Without it, a `record_forget` that returned a
    // permanent error -- or an idempotent no-op that reports a sequence without
    // writing a row -- would satisfy every assertion below.
    assert_eq!(
        fence.record_forget("user:alice", "sha256:before").unwrap(),
        1
    );

    // The restore snapshot lock: the same IMMEDIATE transaction `restore_backup`
    // holds from preflight through activation.
    let lock = Connection::open(&fence_path).unwrap();
    lock.execute_batch("BEGIN IMMEDIATE").unwrap();

    // Positive assertion while the lock is held: the statement `record_forget`
    // issues first is refused, and SQLite names the reason. Asserting the
    // reason code -- not "nothing arrived within 150ms" -- is what makes this
    // non-vacuous: a slow scheduler cannot turn it green, a store that silently
    // accepts the write cannot turn it red-then-pass.
    let probe = Connection::open(&fence_path).unwrap();
    probe.busy_timeout(Duration::ZERO).unwrap();
    match probe.execute_batch("BEGIN IMMEDIATE") {
        Err(rusqlite::Error::SqliteFailure(error, _)) => assert_eq!(
            error.code,
            rusqlite::ErrorCode::DatabaseBusy,
            "the snapshot lock must refuse the fence write with SQLITE_BUSY, got {error:?}"
        ),
        other => panic!("the held snapshot lock must refuse the fence write, got {other:?}"),
    }

    // And nothing but the pre-lock fence is durable while the guard is up.
    let committed: i64 = lock
        .query_row("SELECT COUNT(*) FROM forget_fence", [], |r| r.get(0))
        .unwrap();
    assert_eq!(committed, 1, "only the pre-lock fence may be durable");

    let worker_fence = fence.clone();
    let (tx, rx) = mpsc::channel();
    let barrier = Arc::new(Barrier::new(2));
    let worker_barrier = barrier.clone();
    let worker = thread::spawn(move || {
        worker_barrier.wait();
        tx.send(worker_fence.record_forget("user:bob", "sha256:concurrent"))
            .unwrap();
    });
    barrier.wait();
    lock.execute_batch("ROLLBACK").unwrap();
    let seq = rx
        .recv_timeout(Duration::from_secs(5))
        .expect("the queued forget must finish once the snapshot lock is released")
        .expect("the queued forget must be applied, not rejected by the released lock");
    assert_eq!(
        seq,
        1 + committed,
        "the queued fence takes the next sequence"
    );
    worker.join().unwrap();

    // The released write is durable, not a reported-without-writing sequence,
    // and it advanced the allocator exactly once.
    let db = Connection::open(&fence_path).unwrap();
    let (row_seq, digest): (i64, String) = db
        .query_row(
            "SELECT fence_seq,reason_digest FROM forget_fence WHERE namespace_key='user:bob'",
            [],
            |r| Ok((r.get(0)?, r.get(1)?)),
        )
        .expect("the queued fence row must exist after the lock is released");
    assert_eq!((row_seq, digest.as_str()), (2, "sha256:concurrent"));
    let next: i64 = db
        .query_row(
            "SELECT next_seq FROM fence_meta WHERE singleton=1",
            [],
            |r| r.get(0),
        )
        .unwrap();
    assert_eq!(
        next, 3,
        "the allocator must advance once per committed fence"
    );
}
