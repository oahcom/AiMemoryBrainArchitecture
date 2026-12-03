//! RT-13: a blocked T2 maintenance checkpoint must be reportable, not silent.
//!
//! `PRAGMA wal_checkpoint(TRUNCATE)` reports contention as a status tuple
//! `(busy, log, checkpointed)`; it does not raise an SQL error. A long-lived
//! reader holding a WAL snapshot therefore turns a failed WAL truncation into
//! `busy = 1` — and a caller that drops the tuple reports success anyway.

use std::path::{Path, PathBuf};
use std::time::Duration;

use memory_domain::{
    Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef,
};
use memory_storage::{CommitRequest, MemoryStorage, StorageError};
use memory_storage_sqlite::forget::WalCheckpointCounters;
use memory_storage_sqlite::SqliteMemoryStorage;

struct Fixture {
    store: SqliteMemoryStorage,
    path: PathBuf,
}

impl Drop for Fixture {
    fn drop(&mut self) {
        for suffix in ["", "-wal", "-shm"] {
            let mut name = self.path.as_os_str().to_os_string();
            name.push(suffix);
            let _ = std::fs::remove_file(PathBuf::from(name));
        }
    }
}

fn fixture(label: &str) -> Fixture {
    let nonce = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .unwrap()
        .as_nanos();
    let path = std::env::temp_dir().join(format!(
        "rt13-contention-{label}-{}-{nonce}.sqlite",
        std::process::id()
    ));
    let store = SqliteMemoryStorage::open(&path).expect("open store");
    Fixture { store, path }
}

/// A second connection that holds a read transaction open, pinning a WAL
/// snapshot. `Drop` releases it so a retry can succeed.
struct LongReader {
    connection: rusqlite::Connection,
}

impl LongReader {
    fn hold(path: &Path) -> Self {
        let connection = rusqlite::Connection::open(path).expect("open reader connection");
        connection
            .busy_timeout(Duration::from_millis(100))
            .expect("reader busy timeout");
        connection
            .execute_batch("BEGIN;")
            .expect("begin reader transaction");
        let seen: i64 = connection
            .query_row("SELECT COUNT(*) FROM memories", [], |row| row.get(0))
            .expect("take reader snapshot");
        assert!(seen >= 1, "reader must observe the seeded memory");
        Self { connection }
    }
}

impl Drop for LongReader {
    fn drop(&mut self) {
        let _ = self.connection.execute_batch("COMMIT;");
    }
}

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).unwrap()
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("s1"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:s1".into(),
    }
}

fn seed(store: &mut SqliteMemoryStorage, memory_id: &str, canary: &str) {
    let memory_id = id(memory_id);
    let version_id = id(&format!("{}-v1", memory_id.as_str()));

    store
        .create_memory(
            Memory {
                memory_id: memory_id.clone(),
                memory_kind: "knowledge".into(),
                scope_refs: vec![scope()],
                current_version_id: None,
                lifecycle_state: MemoryLifecycle::Active,
                retention_class: "default".into(),
                sensitivity: "normal".into(),
                created_at: "now".into(),
                updated_at: "now".into(),
            },
            &[scope()],
        )
        .expect("create memory");

    store
        .commit_version(
            CommitRequest {
                memory_id: memory_id.clone(),
                expected_current_version: None,
                new_version: MemoryVersion {
                    memory_version_id: version_id.clone(),
                    memory_id: memory_id.clone(),
                    version_number: 1,
                    parent_version_id: None,
                    created_at: "now".into(),
                    author_kind: "test".into(),
                    change_reason: "rt13".into(),
                    claims: vec![Claim {
                        claim_id: id("claim-rt13"),
                        subject_ref: id("subject-1"),
                        predicate: "notes".into(),
                        object_value: canary.to_owned(),
                        polarity: "positive".into(),
                        epistemic_status: EpistemicStatus::Observed,
                        confidence: None,
                        temporal_ref: None,
                        asserted_at: "now".into(),
                        scope_refs: vec![scope()],
                        qualifiers: vec![],
                        evidence_refs: vec![],
                    }],
                    entity_refs: vec![],
                    relation_refs: vec![],
                    source_refs: vec![],
                    provenance_refs: vec![],
                    content_digest: "digest-rt13".into(),
                    schema_version: "1".into(),
                },
                idempotency_key: format!("{}-op1", memory_id.as_str()),
                request_digest: format!("{}-d1", memory_id.as_str()),
            },
            &[scope()],
        )
        .expect("commit version");

    store
        .upsert_fts5_entry(memory_id.as_str(), version_id.as_str(), canary, &[scope()])
        .expect("index fts5 entry");
}

fn wal_len(path: &Path) -> u64 {
    let mut name = path.as_os_str().to_os_string();
    name.push("-wal");
    std::fs::metadata(PathBuf::from(name))
        .map(|meta| meta.len())
        .unwrap_or(0)
}

fn task_state(fx: &Fixture, memory_id: &OpaqueId) -> Option<String> {
    fx.store
        .pending_forget_cleanup()
        .unwrap()
        .into_iter()
        .find(|task| task.memory_id == memory_id.as_str())
        .map(|task| task.state)
}

#[test]
fn t2_checkpoint_blocked_by_long_reader_reports_busy() {
    let mut fx = fixture("busy");
    let canary = "CANARY-RT13-BUSY-4a71c2";
    let memory_id = id("rt13-busy-memory");
    seed(&mut fx.store, memory_id.as_str(), canary);

    let reader = LongReader::hold(&fx.path);

    fx.store
        .forget_t1(&memory_id, "reason-rt13-busy", &[scope()])
        .expect("forget_t1");

    let error = fx
        .store
        .forget_t2(&memory_id, canary.as_bytes())
        .expect_err("T2 must reject a blocked WAL TRUNCATE checkpoint");

    assert!(
        matches!(
            error,
            StorageError::WalCheckpointBusy { busy } if busy > 0
        ),
        "expected WalCheckpointBusy with busy > 0, got: {error:?}"
    );

    assert_eq!(
        task_state(&fx, &memory_id).as_deref(),
        Some("pending"),
        "blocked T2 must leave its cleanup task pending"
    );
    assert!(
        wal_len(&fx.path) > 0,
        "a blocked truncate must leave a non-empty WAL"
    );

    drop(reader);
}

#[test]
fn t2_checkpoint_success_reports_truncated_wal() {
    let mut fx = fixture("success");
    let canary = "CANARY-RT13-SUCCESS-91be";
    let memory_id = id("rt13-success-memory");
    seed(&mut fx.store, memory_id.as_str(), canary);

    fx.store
        .forget_t1(&memory_id, "reason-rt13-success", &[scope()])
        .expect("forget_t1");

    let outcome = fx
        .store
        .forget_t2(&memory_id, canary.as_bytes())
        .expect("T2 must succeed without WAL readers");

    assert_eq!(outcome.canary_hits, 0, "{outcome:?}");
    assert_eq!(outcome.cleanup_state, "done", "{outcome:?}");
    assert_eq!(
        fx.store.checkpoint_wal_truncate().unwrap(),
        WalCheckpointCounters {
            log_frames: 0,
            checkpointed_frames: 0,
        },
        "a completed TRUNCATE leaves no frames behind"
    );
    assert_eq!(wal_len(&fx.path), 0, "the WAL file must be truncated");
}

#[test]
fn t2_checkpoint_succeeds_after_reader_releases() {
    let mut fx = fixture("retry");
    let canary = "CANARY-RT13-RETRY-77d0";
    let memory_id = id("rt13-retry-memory");
    seed(&mut fx.store, memory_id.as_str(), canary);

    let reader = LongReader::hold(&fx.path);

    fx.store
        .forget_t1(&memory_id, "reason-rt13-retry", &[scope()])
        .expect("forget_t1");

    let blocked = fx.store.forget_t2(&memory_id, canary.as_bytes());
    assert!(
        matches!(blocked, Err(StorageError::WalCheckpointBusy { .. })),
        "blocked T2 must fail with the busy variant: {blocked:?}"
    );

    drop(reader);

    let outcome = fx
        .store
        .forget_t2(&memory_id, canary.as_bytes())
        .expect("T2 must succeed after the reader releases its snapshot");

    assert_eq!(outcome.canary_hits, 0, "{outcome:?}");
    assert_eq!(outcome.cleanup_state, "done", "{outcome:?}");
    assert_eq!(task_state(&fx, &memory_id), None, "task must be cleared");
}
