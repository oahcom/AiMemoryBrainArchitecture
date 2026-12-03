//! RT-13: T2 maintenance must retry cleanly when blocked by long-running
//! readers.
//!
//! `PRAGMA wal_checkpoint(TRUNCATE)` reports reader contention as `busy = 1`
//! in its status tuple, not as an SQL error. Dropping that tuple marked the
//! cleanup task `done` while the forgotten bytes were still in the WAL.
//!
//! V3 `#2182` (`BR-04`): "Long-reader blocking triggers retry/alert without
//! rolling back T1."

use std::path::{Path, PathBuf};
use std::time::{Duration, Instant};

use memory_domain::{
    Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef,
};
use memory_storage::{CommitRequest, MemoryStorage, StorageError};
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

/// A second connection that pins a WAL snapshot. `Drop` releases it so a
/// retry can succeed.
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

fn memory(memory_id: &str) -> Memory {
    Memory {
        memory_id: id(memory_id),
        memory_kind: "knowledge".into(),
        scope_refs: vec![scope()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "default".into(),
        sensitivity: "normal".into(),
        created_at: "now".into(),
        updated_at: "now".into(),
    }
}

fn version(memory_id: &str, version_id: &str, object_value: &str) -> MemoryVersion {
    MemoryVersion {
        memory_version_id: id(version_id),
        memory_id: id(memory_id),
        version_number: 1,
        parent_version_id: None,
        created_at: "now".into(),
        author_kind: "test".into(),
        change_reason: "rt13".into(),
        claims: vec![Claim {
            claim_id: id(&format!("claim-{version_id}")),
            subject_ref: id("subject-1"),
            predicate: "notes".into(),
            object_value: object_value.to_owned(),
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
        content_digest: format!("digest-{version_id}"),
        schema_version: "1".into(),
    }
}

fn seed(fx: &mut Fixture, memory_id: &str, canary: &str) -> OpaqueId {
    let memory_id = id(memory_id);
    let version_id = id(&format!("{}-v1", memory_id.as_str()));

    fx.store
        .create_memory(memory(memory_id.as_str()), &[scope()])
        .expect("create memory");
    fx.store
        .commit_version(
            CommitRequest {
                memory_id: memory_id.clone(),
                expected_current_version: None,
                new_version: version(memory_id.as_str(), version_id.as_str(), canary),
                idempotency_key: format!("{}-op1", memory_id.as_str()),
                request_digest: format!("{}-d1", memory_id.as_str()),
            },
            &[scope()],
        )
        .expect("commit version");
    fx.store
        .upsert_fts5_entry(memory_id.as_str(), version_id.as_str(), canary, &[scope()])
        .expect("index fts5 entry");

    memory_id
}

#[test]
fn t2_checkpoint_blocked_by_long_reader_stays_pending_then_completes() {
    let mut fx = fixture("busy");
    let canary = "CANARY-RT13-BUSY-4a71c2";
    let memory_id = seed(&mut fx, "rt13-busy", canary);

    // Extra memories so T1 can be timed while the reader still holds.
    let mut latency_ids = Vec::new();
    for index in 0..3 {
        let name = format!("rt13-latency-{index}");
        latency_ids.push(seed(
            &mut fx,
            &name,
            &format!("CANARY-RT13-LAT-{index}-aa11"),
        ));
    }

    let reader = LongReader::hold(&fx.path);

    fx.store
        .forget_t1(&memory_id, "reason-rt13", &[scope()])
        .expect("forget_t1");

    // 1. A blocked checkpoint is retried and then reported, never silently
    //    marked done.
    let error = fx
        .store
        .forget_t2(&memory_id, canary.as_bytes())
        .expect_err("a checkpoint blocked by a long reader must not report success");
    match error {
        StorageError::WriteLockBusy { attempts, .. } => assert!(
            attempts >= 2,
            "T2 must retry before giving up, saw {attempts} attempt(s)"
        ),
        other => panic!("expected StorageError::WriteLockBusy, got {other:?}"),
    }

    assert!(
        fx.store
            .pending_forget_cleanup()
            .unwrap()
            .iter()
            .any(|task| task.memory_id == memory_id.as_str() && task.state == "pending"),
        "a blocked T2 must leave its cleanup task pending"
    );

    // 2. T1 is not dragged by the T2 retry budget: the same contention still
    //    lets a foreground Forget finish in millisecond scale.
    let mut samples = Vec::new();
    for latency_id in &latency_ids {
        let started = Instant::now();
        fx.store
            .forget_t1(latency_id, "reason-rt13-lat", &[scope()])
            .expect("forget_t1 under contention");
        samples.push(started.elapsed().as_secs_f64() * 1000.0);
    }
    samples.sort_by(|left, right| left.total_cmp(right));
    let median = samples[samples.len() / 2];
    // ponytail: same 50 ms Windows-CI ceiling as the T1 latency test.
    assert!(
        median < 50.0,
        "T1 median under a long reader was {median:.3} ms; samples: {samples:?}"
    );

    // 3. Once the reader releases, T2 completes and the debt is gone.
    drop(reader);

    let outcome = fx
        .store
        .forget_t2(&memory_id, canary.as_bytes())
        .expect("T2 must succeed after the reader releases");
    assert_eq!(
        outcome.canary_hits, 0,
        "T2 left {outcome:?}; zero canary hits is the only passing value"
    );
    assert!(
        fx.store
            .pending_forget_cleanup()
            .unwrap()
            .iter()
            .all(|task| task.memory_id != memory_id.as_str()),
        "a successful retry must clear the cleanup debt"
    );
}
