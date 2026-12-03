use memory_domain::{
    Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef,
};
use memory_storage::{CommitRequest, MemoryStorage};
use memory_storage_sqlite::forget::{RetrievalMode, LEXICAL_FALLBACK_MAX_LIMIT};
use memory_storage_sqlite::fts5::{Fts5ConsistencyMode, Fts5SearchRequest};
use memory_storage_sqlite::SqliteMemoryStorage;

struct Fixture {
    store: SqliteMemoryStorage,
    path: std::path::PathBuf,
}

impl Drop for Fixture {
    fn drop(&mut self) {
        for suffix in ["", "-wal", "-shm"] {
            let mut name = self.path.as_os_str().to_os_string();
            name.push(suffix);
            let _ = std::fs::remove_file(std::path::PathBuf::from(name));
        }
    }
}

fn fixture(label: &str) -> Fixture {
    let nonce = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .unwrap()
        .as_nanos();
    let path = std::env::temp_dir().join(format!(
        "forget-t1t2-{label}-{}-{nonce}.sqlite",
        std::process::id()
    ));
    let store = SqliteMemoryStorage::open(&path).expect("open store");
    Fixture { store, path }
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
        change_reason: "test".into(),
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

fn request(query: &str, limit: usize) -> Fts5SearchRequest {
    Fts5SearchRequest {
        partition_id: "partition-a".into(),
        query: query.to_owned(),
        limit,
        consistency: Fts5ConsistencyMode::Strict,
    }
}

/// Seeds one memory + version + FTS5 row carrying `canary` and returns the ids.
fn seed(fx: &mut Fixture, memory_id: &str, canary: &str) -> (OpaqueId, OpaqueId) {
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

    (memory_id, version_id)
}

#[test]
fn t1_fences_projects_and_enqueues_without_reclaiming() {
    let mut fx = fixture("t1-defer");
    let canary = "CANARY-T1-DEFER-0f3a9c";
    let (memory_id, _) = seed(&mut fx, "t1-memory", canary);

    let before = fx.store.canary_hits(canary.as_bytes()).unwrap();
    assert!(
        before > 0,
        "seed must leave the canary on disk; got {before}"
    );

    let sequence = fx
        .store
        .forget_t1(&memory_id, "reason-t1", &[scope()])
        .expect("forget_t1");
    assert!(sequence > 0);

    // T1 is a visibility change, not a reclaim: the bytes are still there.
    let after = fx.store.canary_hits(canary.as_bytes()).unwrap();
    assert!(
        after > 0,
        "T1 must not reclaim bytes; canary hits dropped to {after}"
    );
    eprintln!("t1_canary_hits_before={before} after={after}");

    // ... and the cleanup debt is durable.
    let pending = fx.store.pending_forget_cleanup().unwrap();
    assert!(
        pending
            .iter()
            .any(|task| task.memory_id == memory_id.as_str() && task.state == "pending"),
        "T1 must enqueue a pending cleanup task, got {pending:?}"
    );

    // Projection: the memory reads as gone.
    assert!(fx
        .store
        .read_current(&memory_id, &[scope()])
        .unwrap()
        .is_none());
}

#[test]
fn t1_median_latency_is_millisecond_scale() {
    let mut fx = fixture("t1-latency");
    let mut samples = Vec::new();

    for index in 0..15 {
        let memory_id = format!("t1-latency-{index}");
        seed(&mut fx, &memory_id, &format!("CANARY-T1-LAT-{index}-aa11"));

        let started = std::time::Instant::now();
        let memory_id = id(&memory_id);
        fx.store
            .forget_t1(&memory_id, "reason-lat", &[scope()])
            .expect("forget_t1");
        samples.push(started.elapsed().as_secs_f64() * 1000.0);
    }

    samples.sort_by(|left, right| left.total_cmp(right));
    let median = samples[samples.len() / 2];

    // ponytail: 50 ms is a generous Windows-CI ceiling. Tighten once the
    // pipeline reports real numbers.
    assert!(
        median < 50.0,
        "T1 median was {median:.3} ms; samples: {samples:?}"
    );
    eprintln!("t1_median_ms={median:.3} samples={samples:?}");
}

#[test]
fn t2_reclaims_canary_across_db_wal_and_shm() {
    let mut fx = fixture("t2-reclaim");
    let canary = "CANARY-T2-RECLAIM-7b1e44";
    let (memory_id, _) = seed(&mut fx, "t2-memory", canary);

    fx.store
        .forget_t1(&memory_id, "reason-t2", &[scope()])
        .expect("forget_t1");

    let outcome = fx
        .store
        .forget_t2(&memory_id, canary.as_bytes())
        .expect("forget_t2");

    assert_eq!(
        outcome.canary_hits, 0,
        "T2 left {outcome:?}; zero canary hits is the only passing value"
    );
    assert!(
        outcome.erased_documents == 0,
        "T1 already erased the FTS documents; T2 must report no new erasures: {outcome:?}"
    );
    assert_eq!(
        fx.store.fts5_indexed_match_count("CANARY").unwrap(),
        0,
        "the index still answers for a token of the forgotten payload"
    );
    eprintln!(
        "t2_canary_hits={} erased_documents={}",
        outcome.canary_hits, outcome.erased_documents
    );

    assert!(
        fx.store
            .pending_forget_cleanup()
            .unwrap()
            .iter()
            .all(|task| task.memory_id != memory_id.as_str()),
        "T2 must clear the cleanup debt"
    );
}

#[test]
fn t2_without_t1_is_rejected() {
    let mut fx = fixture("t2-no-t1");
    let canary = "CANARY-T2-NOT-FENCED-cc02";
    let (memory_id, _) = seed(&mut fx, "t2-unfenced", canary);

    let outcome = fx.store.forget_t2(&memory_id, canary.as_bytes());

    assert!(
        outcome.is_err(),
        "T2 must refuse to run without a T1 fence, got {outcome:?}"
    );
    assert!(
        fx.store.canary_hits(canary.as_bytes()).unwrap() > 0,
        "a refused T2 must not erase anything"
    );
}

#[test]
fn default_retrieval_is_the_bounded_fail_closed_lexical_fallback() {
    let mut fx = fixture("retrieval-default");

    for index in 0..(LEXICAL_FALLBACK_MAX_LIMIT + 10) {
        seed(
            &mut fx,
            &format!("lex-{index}"),
            &format!("lexfallbackprobe payload {index}"),
        );
    }

    assert_eq!(RetrievalMode::default(), RetrievalMode::LexicalFallback);

    let response = fx
        .store
        .retrieve(
            RetrievalMode::default(),
            &request("lexfallbackprobe", 1000),
            &[scope()],
        )
        .expect("default retrieval never fails");

    assert_eq!(
        response.hits.len(),
        LEXICAL_FALLBACK_MAX_LIMIT,
        "the fallback must clamp to its bound"
    );

    // Fail-closed: an invalid scope set yields nothing rather than everything.
    let empty = fx
        .store
        .retrieve(
            RetrievalMode::default(),
            &request("lexfallbackprobe", 10),
            &[],
        )
        .expect("default retrieval never fails");
    assert!(empty.hits.is_empty(), "empty scopes must fail closed");
}

#[test]
fn t2_marks_done_only_after_the_canary_scan_is_empty() {
    let mut fx = fixture("t2-done-order");
    let canary = "CANARY-T2-DONE-ORDER-4d21";
    let (memory_id, _) = seed(&mut fx, "t2-done-order", canary);

    fx.store
        .forget_t1(&memory_id, "reason-t2-order", &[scope()])
        .expect("forget_t1");

    // A canary that survives T1 (the memory id is still projected) must leave
    // the debt owed: `done` is a claim about the bytes, not about the attempt.
    let outcome = fx
        .store
        .forget_t2(&memory_id, memory_id.as_str().as_bytes())
        .expect("forget_t2 runs");
    assert!(
        outcome.canary_hits > 0,
        "the probe must be found, else this test proves nothing: {outcome:?}"
    );
    assert_eq!(
        task_state(&fx, &memory_id).as_deref(),
        Some("pending"),
        "a non-zero canary hit must not mark the task done"
    );

    let outcome = fx
        .store
        .forget_t2(&memory_id, canary.as_bytes())
        .expect("retry with the real canary");
    assert_eq!(outcome.canary_hits, 0, "T2 left bytes behind: {outcome:?}");
    assert_eq!(
        task_state(&fx, &memory_id).as_deref(),
        Some("done"),
        "a clean scan must mark the task done"
    );
}

#[test]
fn t2_keeps_the_task_pending_while_a_reader_pins_the_old_bytes() {
    let mut fx = fixture("t2-long-reader");
    let canary = "CANARY-T2-LONG-READER-91c4";
    let (memory_id, _) = seed(&mut fx, "t2-long-reader", canary);

    fx.store
        .forget_t1(&memory_id, "reason-long-reader", &[scope()])
        .expect("forget_t1");

    let reader = rusqlite::Connection::open(&fx.path).expect("open reader");
    reader
        .busy_timeout(std::time::Duration::from_millis(250))
        .expect("set busy timeout");
    reader
        .execute_batch("BEGIN; SELECT COUNT(*) FROM memories;")
        .expect("hold a read snapshot");

    let blocked = fx.store.forget_t2(&memory_id, canary.as_bytes());
    let incomplete = match &blocked {
        Err(_) => true,
        Ok(outcome) => outcome.canary_hits > 0,
    };
    assert!(
        incomplete,
        "T2 must not report success while a reader pins the old bytes: {blocked:?}"
    );
    assert_eq!(
        task_state(&fx, &memory_id).as_deref(),
        Some("pending"),
        "a blocked T2 must leave the debt owed"
    );

    reader
        .execute_batch("ROLLBACK")
        .expect("release the reader");
    drop(reader);

    let outcome = fx
        .store
        .forget_t2(&memory_id, canary.as_bytes())
        .expect("retry after the reader releases");
    assert_eq!(outcome.canary_hits, 0, "retry left bytes: {outcome:?}");
    assert_eq!(
        task_state(&fx, &memory_id).as_deref(),
        Some("done"),
        "the retry must clear the debt"
    );
}

fn task_state(fx: &Fixture, memory_id: &OpaqueId) -> Option<String> {
    fx.store
        .forget_cleanup_task(memory_id)
        .expect("read cleanup task")
        .map(|task| task.state)
}

#[test]
fn t1_without_d_authority_singleton_fails_closed_and_writes_nothing() {
    let mut fx = fixture("t1-no-d-authority");
    let (memory_id, _) = seed(
        &mut fx,
        "t1-no-d-authority-memory",
        "CANARY-T1-NO-D-AUTHORITY",
    );

    // Establish a nonzero legacy sequence belonging to another target.
    {
        let conn = rusqlite::Connection::open(&fx.path).expect("open raw connection");
        conn.busy_timeout(std::time::Duration::from_secs(5))
            .expect("set busy timeout");

        conn.execute(
            "INSERT INTO canonical_forget_fences
                (target_kind, target_id, fence_sequence, reason_digest, recorded_at)
             VALUES ('Memory', ?1, 7, ?2, ?3)",
            rusqlite::params![
                "legacy-other-target",
                "legacy-reason",
                "2026-12-02T00:00:00Z"
            ],
        )
        .expect("insert unrelated legacy fence");

        // Remove the D cursor singleton: no D authority to record against.
        conn.execute(
            "DELETE FROM canonical_commit_authority WHERE singleton = 1",
            [],
        )
        .expect("remove D commit authority");
    }

    // No D authority singleton must mean no forget operation, even though a
    // legacy fence sequence is available: storage reads neither source.
    let result = fx
        .store
        .forget_t1(&memory_id, "reason-no-d-authority", &[scope()]);

    assert_eq!(
        result,
        Err(memory_storage::StorageError::InvalidSchema),
        "forget_t1 must fail closed without the D authority singleton; got {result:?}"
    );

    // The failed transaction must not create either fence row.
    {
        let conn = rusqlite::Connection::open(&fx.path).expect("open verification connection");
        conn.busy_timeout(std::time::Duration::from_secs(5))
            .expect("set busy timeout");

        let authoritative: i64 = conn
            .query_row(
                "SELECT COUNT(*)
                 FROM authoritative_canonical_fences
                 WHERE target_kind = 'Memory' AND target_id = ?1",
                rusqlite::params![memory_id.as_str()],
                |row| row.get(0),
            )
            .expect("count authoritative fences");

        let legacy: i64 = conn
            .query_row(
                "SELECT COUNT(*)
                 FROM canonical_forget_fences
                 WHERE target_kind = 'Memory' AND target_id = ?1",
                rusqlite::params![memory_id.as_str()],
                |row| row.get(0),
            )
            .expect("count legacy fences");

        assert_eq!(authoritative, 0, "failed T1 must not write a D fence");
        assert_eq!(legacy, 0, "failed T1 must not write a legacy fence");
    }
}

#[test]
fn t1_uses_d_authority_values_not_legacy_max_plus_one() {
    let mut fx = fixture("t1-d-authority-values");
    let (memory_id, _) = seed(
        &mut fx,
        "t1-d-authority-values-memory",
        "CANARY-T1-D-AUTHORITY-VALUES",
    );

    // Establish a legacy maximum of 7 and independent D authority values.
    // The D-issued generation is 501 and the cursor comes from
    // `canonical_commit_authority`, not from the legacy sequence.
    {
        let conn = rusqlite::Connection::open(&fx.path).expect("open raw connection");
        conn.busy_timeout(std::time::Duration::from_secs(5))
            .expect("set busy timeout");

        conn.execute(
            "INSERT INTO canonical_forget_fences
                (target_kind, target_id, fence_sequence, reason_digest, recorded_at)
             VALUES ('Memory', ?1, 7, ?2, ?3)",
            rusqlite::params![
                "legacy-other-target",
                "legacy-reason",
                "2026-12-02T00:00:00Z"
            ],
        )
        .expect("insert unrelated legacy fence");

        conn.execute(
            "UPDATE canonical_authority_watermarks
             SET max_d_fence_generation = 500,
                 max_i_permission_epoch = 3
             WHERE singleton = 1",
            [],
        )
        .expect("set D authority watermarks");

        conn.execute(
            "UPDATE canonical_commit_authority
             SET max_d_commit_cursor = 1
             WHERE singleton = 1",
            [],
        )
        .expect("set D commit cursor");

        let legacy_max: i64 = conn
            .query_row(
                "SELECT MAX(fence_sequence) FROM canonical_forget_fences",
                [],
                |row| row.get(0),
            )
            .expect("read legacy maximum");

        assert_eq!(legacy_max, 7);
    }

    let result = fx
        .store
        .forget_t1(&memory_id, "reason-d-authority-values", &[scope()]);

    assert!(
        result.is_ok(),
        "forget_t1 must succeed with a D authority singleton; got {result:?}"
    );
    assert_eq!(
        result.unwrap(),
        501,
        "the returned value is the D generation"
    );

    // Inspect the actual persisted authoritative values.
    {
        let conn = rusqlite::Connection::open(&fx.path)
            .expect("open authoritative verification connection");
        conn.busy_timeout(std::time::Duration::from_secs(5))
            .expect("set busy timeout");

        let (generation, cursor, epoch): (i64, i64, i64) = conn
            .query_row(
                "SELECT d_fence_generation,
                        d_commit_cursor,
                        i_permission_epoch
                 FROM authoritative_canonical_fences
                 WHERE target_kind = 'Memory' AND target_id = ?1",
                rusqlite::params![memory_id.as_str()],
                |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)),
            )
            .expect("read authoritative fence");

        assert_eq!(
            (generation, cursor, epoch),
            (501, 1, 3),
            "D values must come from D authority, not legacy sequence"
        );

        assert_ne!(
            generation, 8,
            "D fence generation must not equal legacy MAX(fence_sequence) + 1"
        );

        let legacy: i64 = conn
            .query_row(
                "SELECT COUNT(*)
                 FROM canonical_forget_fences
                 WHERE target_kind = 'Memory' AND target_id = ?1",
                rusqlite::params![memory_id.as_str()],
                |row| row.get(0),
            )
            .expect("count legacy fences");

        assert_eq!(
            legacy, 0,
            "forget_t1 must not write the legacy canonical_forget_fences projection"
        );
    }
}
