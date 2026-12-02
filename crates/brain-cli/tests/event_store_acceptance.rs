use memory_event_store::{EventStore, ProcessingState};
use memory_event_store_sqlite::SqliteEventStore;
use serde_json::Value;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Output};
use std::sync::atomic::{AtomicU64, Ordering};

static NEXT_ID: AtomicU64 = AtomicU64::new(0);

struct TestDirectory {
    path: PathBuf,
}

impl TestDirectory {
    fn new() -> Self {
        let id = NEXT_ID.fetch_add(1, Ordering::Relaxed);
        let path = std::env::temp_dir().join(format!(
            "brain-event-store-test-{}-{id}",
            std::process::id()
        ));

        fs::create_dir_all(&path).expect("create test directory");
        Self { path }
    }

    fn fixture() -> PathBuf {
        PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("fixtures")
            .join("event.json")
    }

    fn output(&self) -> PathBuf {
        self.path.join("context.json")
    }

    fn event_database(&self) -> PathBuf {
        self.path.join("event-store-idempotent.sqlite")
    }

    fn input_with_empty_scope(&self) -> PathBuf {
        let mut input: Value =
            serde_json::from_slice(&fs::read(Self::fixture()).expect("read fixture"))
                .expect("parse fixture");

        input["event"]["scope_refs"] = Value::Array(Vec::new());

        let path = self.path.join("empty-scope.json");
        fs::write(
            &path,
            serde_json::to_vec_pretty(&input).expect("serialize modified fixture"),
        )
        .expect("write modified fixture");

        path
    }
}

impl Drop for TestDirectory {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.path);
    }
}

fn execute(input: &Path, output: &Path, event_database: Option<&Path>) -> Output {
    let mut command = Command::new(env!("CARGO_BIN_EXE_brain"));

    command
        .arg("compile")
        .arg("--input")
        .arg(input)
        .arg("--out")
        .arg(output)
        .arg("--verbose");

    if let Some(database) = event_database {
        command.arg("--event-store").arg(database);
    }

    command.output().expect("spawn brain CLI")
}

/// The Owner ruling of 2026-11-22 made compile results deliberately ephemeral:
/// `run_compiler_stage` gets `storage_path` and `admission_path` from
/// `TemporaryDatabase`, which deletes both in `Drop`, so the only durable
/// artifact a compile leaves behind is the accepted event and its outbox row.
///
/// This test pins the part of that contract that is observable from outside the
/// binary. If someone starts persisting a result without being asked, the
/// outbox count or the snapshot will move, and the change has to be argued for
/// instead of slipping in. (`--store` names where the memory database lives and
/// is not a durable compile result: this test does not pass it.)
///
/// ponytail: this checks the outbox and the output, not the schema. A table
/// named something unexpected would pass. Checking `sqlite_master` would mean
/// adding `rusqlite` as a `brain-cli` dev-dependency to read a file this crate
/// does not otherwise open; when a durable result actually appears, that is the
/// moment to pay for it, not now.
#[test]
fn compile_leaves_no_durable_result_behind() {
    let directory = TestDirectory::new();
    let input = TestDirectory::fixture();
    let database = directory.event_database();
    let first = directory.output();
    let second = directory.path.join("context-second.json");

    assert_success(&execute(&input, &first, Some(&database)));

    let store = SqliteEventStore::open(&database).expect("open event store");
    let intents_after_first = store
        .pending_compile_intents()
        .expect("read pending compile intents");
    drop(store);

    assert_success(&execute(&input, &second, Some(&database)));

    let store = SqliteEventStore::open(&database).expect("open event store");
    let intents_after_second = store
        .pending_compile_intents()
        .expect("read pending compile intents");
    drop(store);

    // A second compile must not enqueue a second intent. `compile_outbox.event_row`
    // is UNIQUE, so a growing count would mean someone added a second row per
    // attempt, which is the first half of "a compile result became durable".
    assert_eq!(
        intents_after_first.len(),
        1,
        "one accepted event must produce exactly one compile intent"
    );
    assert_eq!(
        intents_after_second.len(),
        1,
        "a re-run must re-read the same intent, not enqueue another"
    );

    // And both runs must agree. They can only agree if neither wrote a result
    // the other one read.
    assert_eq!(
        fs::read(&first).expect("read first snapshot"),
        fs::read(&second).expect("read second snapshot"),
        "two runs of the same event must produce the same snapshot"
    );
}

fn receipt_id(stderr: &str) -> String {
    stderr
        .lines()
        .find_map(|line| line.strip_prefix("accepted receipt: "))
        .and_then(|value| value.split_whitespace().next())
        .expect("accepted receipt must appear in verbose stderr")
        .to_owned()
}

fn assert_success(output: &Output) {
    assert_eq!(
        output.status.code(),
        Some(0),
        "CLI should succeed:\n{}",
        String::from_utf8_lossy(&output.stderr)
    );
}

fn assert_snapshot(output_path: &Path) {
    let bytes = fs::read(output_path).expect("read context snapshot");
    let snapshot: Value = serde_json::from_slice(&bytes).expect("parse context snapshot");

    assert_eq!(snapshot["identity"]["context_id"], "context-demo-001");

    assert_eq!(snapshot["entries"].as_array().map(Vec::len), Some(1));

    let rendered = snapshot["entries"][0]["rendered_content"]
        .as_str()
        .expect("rendered_content must be a string");

    assert!(
        rendered.contains("uses"),
        "rendered Claim must retain its predicate: {rendered}"
    );

    assert!(
        rendered.contains("a governed memory context"),
        "rendered Claim must retain its object: {rendered}"
    );

    let mut sidecar = output_path.as_os_str().to_os_string();
    sidecar.push(".compiler-status");
    let sidecar = PathBuf::from(sidecar);

    let status = fs::read_to_string(sidecar).expect("read compiler sidecar");

    assert!(
        status.starts_with("compiler stage blocked:"),
        "publication must remain blocked:\n{status}"
    );
}

#[test]
fn normal_input_is_accepted_and_receipt_is_visible_without_changing_snapshot() {
    let directory = TestDirectory::new();
    let output_path = directory.output();

    let result = execute(&TestDirectory::fixture(), &output_path, None);

    assert_success(&result);

    let stderr = String::from_utf8_lossy(&result.stderr);
    assert!(
        stderr.contains("accepted receipt: receipt:"),
        "verbose output must contain the durable receipt:\n{stderr}"
    );

    assert_snapshot(&output_path);
}

#[test]
fn repeated_processes_reuse_receipt_and_create_only_one_compile_intent() {
    let directory = TestDirectory::new();
    let input = TestDirectory::fixture();
    let database = directory.event_database();

    let first_output = directory.path.join("first-context.json");
    let second_output = directory.path.join("second-context.json");

    // Process 1: accept the fixture event and persist its compile intent.
    let first = execute(&input, &first_output, Some(&database));
    assert_success(&first);

    let first_receipt = receipt_id(&String::from_utf8_lossy(&first.stderr));

    // Read the durable outbox state before the retry.
    let first_snapshot = {
        let store =
            SqliteEventStore::open(&database).expect("reopen EventStore after first process");
        store
            .pending_compile_intents()
            .expect("read compile outbox after first process")
    };

    assert_eq!(
        first_snapshot.len(),
        1,
        "first process must create exactly one compile intent"
    );

    // Process 2: retry the same fixture against the same persistent database.
    let second = execute(&input, &second_output, Some(&database));
    assert_success(&second);

    let second_receipt = receipt_id(&String::from_utf8_lossy(&second.stderr));

    // Reopen the database and read the outbox again after the retry.
    let store =
        SqliteEventStore::open(&database).expect("reopen persistent EventStore after retry");
    let second_snapshot = store
        .pending_compile_intents()
        .expect("read compile outbox after retry");

    assert_eq!(
        second_snapshot.len(),
        1,
        "retry must not create a duplicate compile intent"
    );

    // Receipt identity must be reused across independent processes.
    assert_eq!(first_receipt, second_receipt);

    let first_intent = &first_snapshot[0];
    let second_intent = &second_snapshot[0];

    // The accepted work must be a compile intent with the exact fixture payload.
    assert_eq!(first_intent.intent_kind(), "compile");
    assert_eq!(
        first_intent.payload_bytes(),
        b"The project uses a governed memory context."
    );

    // Acceptance is durable, but compilation has not been acknowledged.
    assert_eq!(
        first_intent.receipt().processing_state,
        ProcessingState::Pending
    );

    // Both persisted row identities must remain stable across the retry.
    assert_eq!(first_intent.outbox_row(), second_intent.outbox_row());
    assert_eq!(first_intent.event_row(), second_intent.event_row());

    // The receipt and payload must remain unchanged across the retry.
    assert_eq!(first_intent.receipt(), second_intent.receipt());
    assert_eq!(first_intent.payload_bytes(), second_intent.payload_bytes());

    // EventStore status must agree with the persisted receipt.
    let status = store
        .status(
            &second_intent.receipt().event_id,
            &second_intent.envelope().scope_refs,
        )
        .expect("read EventStore status for accepted event");

    assert_eq!(status, Some((*second_intent.receipt()).clone()));

    // Both processes must produce valid snapshots with an observable compiler block.
    assert_snapshot(&first_output);
    assert_snapshot(&second_output);
}

#[test]
fn empty_scope_is_rejected_before_any_output_is_written() {
    let directory = TestDirectory::new();
    let input = directory.input_with_empty_scope();
    let output_path = directory.output();

    let result = execute(&input, &output_path, None);

    assert_ne!(
        result.status.code(),
        Some(0),
        "empty scope must fail acceptance"
    );

    let stderr = String::from_utf8_lossy(&result.stderr);

    assert!(
        stderr.contains("event-store accept failed:"),
        "stderr must identify the EventStore rejection:\n{stderr}"
    );

    assert!(
        stderr.contains("ScopeMismatch"),
        "empty scope should be rejected by EventStore scope validation:\n{stderr}"
    );

    assert!(
        !output_path.exists(),
        "failed acceptance must not write a ContextSnapshot"
    );
}

// ---- SC evidence merge (verbatim from refs/remotes/sc/<N>) ----

mod sc_receipt_and_fence_authority {
    //! Produces reproducible evidence for SC-07/SC-08/SC-11 only. It does not establish PASS — those rows remain DOCUMENTED_ONLY pending Owner acceptance.

    use memory_domain::{OpaqueId, ScopeKind, ScopeRef};
    use memory_event_store::{
        AcceptedReceipt, EventClassification, EventEnvelope, EventStore, EventStoreError,
        ProcessingState,
    };
    use memory_event_store_sqlite::{PayloadEventStoreExt, SqliteEventStore};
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
    #[test]
    fn sc_07_receipt_distinguishes_committed_aborted_unknown() {
        let scope_ref = scope("user:sc-test");
        // The receipt model has five processing states: Pending, Suppressed,
        // Processing, Compiled, and DeadLetter. It has no Committed variant.
        let mut store = SqliteEventStore::in_memory().expect("open in-memory event store");
        let payload = b"sc07-payload";
        let accepted = envelope("actor-sc07", "gid-sc07-success", &digest(payload));
        let receipt = store
            .accept_with_payload(accepted.clone(), payload, std::slice::from_ref(&scope_ref))
            .expect("accept valid envelope with payload");

        assert!(!receipt.accepted_at.is_empty());
        assert!(!receipt.payload_digest.is_empty());
        assert_eq!(receipt.payload_digest, accepted.payload_digest);
        assert_eq!(receipt.processing_state, ProcessingState::Pending);
        let receipt_json = serde_json::to_value(&receipt).expect("serialize accepted receipt");
        let object = receipt_json
            .as_object()
            .expect("receipt serializes as JSON object");
        let mut keys: Vec<String> = object.keys().cloned().collect();
        keys.sort();
        assert_eq!(
            keys,
            vec![
                "accepted_at",
                "event_id",
                "payload_digest",
                "processing_state",
                "receipt_id",
            ]
        );
        assert_eq!(receipt_json["event_id"], "event:1");
        assert_eq!(receipt_json["receipt_id"], "receipt:1");
        let serialized = serde_json::to_string(&receipt).expect("serialize receipt text");
        assert!(!serialized.contains("Committed"));
        assert!(!serialized.contains("committed"));
        assert!(!serialized.contains("owner"));
        assert!(!serialized.contains("Owner"));
        assert_eq!(
            store
                .pending_compile_intents()
                .expect("read compile intents")
                .len(),
            1
        );
        assert_eq!(
            store
                .read_after(0, 100, std::slice::from_ref(&scope_ref))
                .expect("read successful stored events")
                .len(),
            1
        );

        let mut aborted = SqliteEventStore::in_memory().expect("open rejected-acceptance store");
        let invalid = envelope("actor-sc07", "gid-sc07-empty", "");
        assert_eq!(
            aborted.accept(invalid, std::slice::from_ref(&scope_ref)),
            Err(EventStoreError::InvalidEnvelope)
        );
        let mismatch_payload = b"sc07-mismatch-payload";
        let mismatched = envelope("actor-sc07", "gid-sc07-mismatch", "sha256:incorrect-digest");
        assert_eq!(
            aborted.accept_with_payload(
                mismatched,
                mismatch_payload,
                std::slice::from_ref(&scope_ref)
            ),
            Err(EventStoreError::PayloadIntegrityMismatch)
        );
        assert_eq!(
            aborted
                .pending_compile_intents()
                .expect("read rejected compile intents")
                .len(),
            0
        );
        assert_eq!(
            aborted
                .read_after(0, 100, std::slice::from_ref(&scope_ref))
                .expect("read rejected stored events")
                .len(),
            0
        );
        let valid_payload = b"sc07-after-rejection";
        let valid = envelope(
            "actor-sc07",
            "gid-sc07-after-rejection",
            &digest(valid_payload),
        );
        aborted
            .accept_with_payload(valid, valid_payload, std::slice::from_ref(&scope_ref))
            .expect("accept valid envelope after rejected attempts");
        assert_eq!(
            aborted
                .pending_compile_intents()
                .expect("read successful compile intents")
                .len(),
            1
        );

        let unknown_id = opaque("event:999");
        assert_eq!(
            store
                .status(&unknown_id, std::slice::from_ref(&scope_ref))
                .expect("query unknown event status"),
            None
        );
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
            receipts.push(
                store
                    .accept_with_payload(
                        original.clone(),
                        payload,
                        std::slice::from_ref(&scope_ref),
                    )
                    .expect("accept identical payload"),
            );
        }
        let first = receipts[0].clone();
        assert!(receipts.iter().all(|r| r == &receipts[0]));
        let status = store
            .status(&first.event_id, std::slice::from_ref(&scope_ref))
            .expect("query accepted event status")
            .expect("accepted event has a receipt");
        assert_eq!(status, first);
        let replayed = store
            .replay(&first.event_id, std::slice::from_ref(&scope_ref))
            .expect("replay accepted event");
        assert_eq!(replayed, first);
        let intents = store
            .pending_compile_intents()
            .expect("read pending compile intents");
        assert_eq!(intents.len(), 1);
        assert_eq!(intents[0].receipt(), &first);

        let conflicting_payload = b"sc08-conflicting-payload";
        let conflicting = envelope("actor-sc08", "gid-sc08", &digest(conflicting_payload));
        assert_eq!(
            store.accept_with_payload(
                conflicting,
                conflicting_payload,
                std::slice::from_ref(&scope_ref)
            ),
            Err(EventStoreError::IdempotencyConflict)
        );
        assert_eq!(
            store
                .pending_compile_intents()
                .expect("read intents after conflict")
                .len(),
            1
        );
        assert_eq!(
            store
                .read_after(0, 100, std::slice::from_ref(&scope_ref))
                .expect("read stored events after conflict")
                .len(),
            1
        );
        let status_after_conflict = store
            .status(&first.event_id, &[scope_ref])
            .expect("query original event after conflict")
            .expect("original receipt remains visible");
        assert_eq!(status_after_conflict, first);
    }
}

mod sc_isolation_and_domain_boundary {
    //! Produces reproducible evidence for SC-09/SC-14/SC-15. It does not establish PASS —
    //! those rows remain DOCUMENTED_ONLY pending Owner acceptance.

    use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
    use memory_event_store::{EventClassification, EventEnvelope, EventStore, ProcessingState};
    use memory_event_store_sqlite::{PayloadEventStoreExt, SqliteEventStore};
    use memory_storage::{CommitReceipt, CommitRequest, MemoryStorage};
    use memory_storage_sqlite::SqliteMemoryStorage;
    use sha2::{Digest, Sha256};
    use std::path::{Path, PathBuf};
    use std::time::{SystemTime, UNIX_EPOCH};

    fn id(v: impl Into<String>) -> OpaqueId {
        OpaqueId::new(v).unwrap()
    }
    fn scope() -> ScopeRef {
        ScopeRef {
            scope_id: id("scope-test"),
            scope_kind: ScopeKind::User,
            namespace_key: "namespace-test".into(),
        }
    }
    fn memory(mid: &str, s: &ScopeRef) -> Memory {
        Memory {
            memory_id: id(mid),
            memory_kind: "fact".into(),
            scope_refs: vec![s.clone()],
            current_version_id: None,
            lifecycle_state: MemoryLifecycle::Candidate,
            retention_class: "standard".into(),
            sensitivity: "normal".into(),
            created_at: "2026-01-01T00:00:00Z".into(),
            updated_at: "2026-01-01T00:00:00Z".into(),
        }
    }
    fn version(mid: &str, vid: &str, n: u64, parent: Option<OpaqueId>) -> MemoryVersion {
        MemoryVersion {
            memory_version_id: id(vid),
            memory_id: id(mid),
            version_number: n,
            parent_version_id: parent,
            content_digest: format!("content-{vid}"),
            created_at: "2026-01-01T00:00:00Z".into(),
            author_kind: "test".into(),
            change_reason: "test".into(),
            claims: vec![],
            entity_refs: vec![],
            relation_refs: vec![],
            source_refs: vec![],
            provenance_refs: vec![],
            schema_version: "1.0".into(),
        }
    }
    fn request(
        mid: &str,
        expected: Option<OpaqueId>,
        v: MemoryVersion,
        key: &str,
    ) -> CommitRequest {
        CommitRequest {
            memory_id: id(mid),
            expected_current_version: expected,
            new_version: v,
            idempotency_key: key.into(),
            request_digest: format!("digest-{key}"),
        }
    }
    fn commit_v1<S: MemoryStorage>(
        db: &mut S,
        mid: &str,
        vid: &str,
        s: &ScopeRef,
    ) -> CommitReceipt {
        let sc = std::slice::from_ref(s);
        db.create_memory(memory(mid, s), sc).unwrap();
        db.commit_version(
            request(mid, None, version(mid, vid, 1, None), &format!("op-{vid}")),
            sc,
        )
        .unwrap()
    }
    fn temp_db_path(prefix: &str) -> PathBuf {
        let n = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        std::env::temp_dir().join(format!("{prefix}-{}-{n}.sqlite", std::process::id()))
    }
    fn remove_db_files(path: &Path) {
        let _ = std::fs::remove_file(path);
        for suffix in ["-wal", "-shm"] {
            let mut name = path.as_os_str().to_os_string();
            name.push(suffix);
            let _ = std::fs::remove_file(PathBuf::from(name));
        }
    }
    fn sha256_digest(payload: &[u8]) -> String {
        format!("sha256:{:x}", Sha256::digest(payload))
    }
    #[test]
    fn sc_15_compile_acceptance_is_not_promoted_by_storage_commit() {
        let ep = temp_db_path("sc-15-e");
        let dp = temp_db_path("sc-15-d");
        let s = scope();
        let sc = std::slice::from_ref(&s);
        let payload = b"sc-15 accepted payload";
        let digest = sha256_digest(payload);
        let mut events = SqliteEventStore::open(&ep).unwrap();

        assert!(
            events.pending_compile_intents().unwrap().is_empty(),
            "SC-15 empty"
        );
        assert!(
            events.status(&id("event:1"), sc).unwrap().is_none(),
            "SC-15 no status"
        );

        let envelope = EventEnvelope {
            event_kind: "memory_candidate".into(),
            source_type: "test".into(),
            source_id: id("source:15"),
            producer_actor_ref: id("actor:15"),
            scope_refs: vec![s.clone()],
            event_time: None,
            payload_ref: "payload:15".into(),
            payload_digest: digest.clone(),
            classification: EventClassification::Observed,
            idempotency_key: "event-op-15".into(),
            retention_class: "standard".into(),
            correlation_id: id("correlation:15"),
        };
        let receipt = events.accept_with_payload(envelope, payload, sc).unwrap();
        assert_eq!(
            receipt.processing_state,
            ProcessingState::Pending,
            "SC-15 pending"
        );
        let before = events.pending_compile_intents().unwrap();
        assert_eq!(before.len(), 1, "SC-15 one intent");
        assert_eq!(
            (before[0].intent_kind(), before[0].payload_bytes()),
            ("compile", payload.to_vec()),
            "SC-15 intent",
        );
        assert_eq!(before[0].receipt(), &receipt, "SC-15 receipt");

        let status_before = events.status(&receipt.event_id, sc).unwrap();
        let stored_before = events.read_after(0, 10, sc).unwrap();
        let accepted_before = memory_compiler::accepted_event_from(&before[0]).unwrap();
        assert!(accepted_before.compile_intent_durable, "SC-15 durable");
        assert_eq!(
            accepted_before.event_id.0,
            receipt.event_id.as_str(),
            "SC-15 event"
        );

        let mut storage = SqliteMemoryStorage::open(&dp).unwrap();
        let d_receipt = commit_v1(&mut storage, "m-15", "v-15", &s);
        assert_eq!(
            d_receipt.resulting_version_id.as_str(),
            "v-15",
            "SC-15 D commit"
        );

        let after = events.pending_compile_intents().unwrap();
        assert_eq!(after, before, "SC-15 intents same");
        assert_eq!(after.len(), 1, "SC-15 one after");
        let status_after = events.status(&receipt.event_id, sc).unwrap();
        assert_eq!(status_after, status_before, "SC-15 status same");
        assert_eq!(
            status_after.unwrap().processing_state,
            ProcessingState::Pending,
            "SC-15 pending",
        );
        assert_eq!(
            events.read_after(0, 10, sc).unwrap(),
            stored_before,
            "SC-15 read same"
        );
        assert_eq!(
            memory_compiler::accepted_event_from(&after[0]).unwrap(),
            accepted_before,
            "SC-15 accepted same",
        );

        drop(storage);
        drop(events);
        remove_db_files(&ep);
        remove_db_files(&dp);
    }
}
