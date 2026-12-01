// Produces reproducible evidence for SC-09/SC-14/SC-15. It does not establish PASS —
// those rows remain DOCUMENTED_ONLY pending Owner acceptance.

use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
use memory_event_store::{EventClassification, EventEnvelope, EventStore, ProcessingState};
use memory_event_store_sqlite::{PayloadEventStoreExt, SqliteEventStore};
use memory_storage::StorageError::{self, InvalidSchema, StaleVersion};
use memory_storage::{CommitReceipt, CommitRequest, MemoryStorage, PrepareRequest};
use memory_storage_sqlite::SqliteMemoryStorage;
use sha2::{Digest, Sha256};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Barrier};
use std::thread;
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

fn request(mid: &str, expected: Option<OpaqueId>, v: MemoryVersion, key: &str) -> CommitRequest {
    CommitRequest {
        memory_id: id(mid),
        expected_current_version: expected,
        new_version: v,
        idempotency_key: key.into(),
        request_digest: format!("digest-{key}"),
    }
}

fn commit_v1<S: MemoryStorage>(db: &mut S, mid: &str, vid: &str, s: &ScopeRef) -> CommitReceipt {
    let sc = std::slice::from_ref(s);
    db.create_memory(memory(mid, s), sc).unwrap();
    db.commit_version(
        request(mid, None, version(mid, vid, 1, None), &format!("op-{vid}")),
        sc,
    )
    .unwrap()
}

fn cas_writer(
    path: PathBuf,
    mid: String,
    round: usize,
    tag: &'static str,
    gate: Arc<Barrier>,
) -> Result<CommitReceipt, StorageError> {
    let mut db = SqliteMemoryStorage::open(&path).unwrap();
    let base = id(format!("v-base-{round}"));
    let v = version(&mid, &format!("v-{tag}-{round}"), 2, Some(base.clone()));
    let req = request(&mid, Some(base), v, &format!("cas-{tag}-{round}"));
    gate.wait();
    db.commit_version(req, std::slice::from_ref(&scope()))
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
fn sc_09_conflicting_cas_writes_serialize_or_conflict_deterministically() {
    let path = temp_db_path("sc-09-cas");
    let s = scope();
    let sc = std::slice::from_ref(&s);
    let mut main = SqliteMemoryStorage::open(&path).unwrap();
    let mut earliest = None;

    for round in 0..20 {
        let mid = format!("m-cas-{round}");
        let base = format!("v-base-{round}");
        let br = commit_v1(&mut main, &mid, &base, &s);
        assert_eq!(br.resulting_version_id.as_str(), base, "SC-09 base");
        if earliest.is_none() {
            earliest = Some((mid.clone(), id(&base)));
        }

        let gate = Arc::new(Barrier::new(2));
        let a = {
            let (p, m, b) = (path.clone(), mid.clone(), Arc::clone(&gate));
            thread::spawn(move || cas_writer(p, m, round, "a", b))
        };
        let b = {
            let (p, m, b) = (path.clone(), mid.clone(), Arc::clone(&gate));
            thread::spawn(move || cas_writer(p, m, round, "b", b))
        };
        let ra = a.join().unwrap();
        let rb = b.join().unwrap();
        let oks = usize::from(ra.is_ok()) + usize::from(rb.is_ok());
        assert_eq!(oks, 1, "SC-09 one wins");
        match (&ra, &rb) {
            (Ok(_), Err(e)) | (Err(e), Ok(_)) => {
                assert_eq!(e, &StaleVersion, "SC-09 loser");
            }
            _ => panic!("SC-09 winner/loser"),
        }
        let win = ra.as_ref().ok().or(rb.as_ref().ok()).unwrap();
        let wid = win.resulting_version_id.as_str();
        let aid = format!("v-a-{round}");
        let bid = format!("v-b-{round}");
        assert!(wid == aid || wid == bid, "SC-09 winner id");
        let cur = main.read_current(&id(&mid), sc).unwrap().unwrap();
        assert_eq!(cur.memory_version_id.as_str(), wid, "SC-09 current");
    }

    let (mid, old) = earliest.unwrap();
    let v = version(&mid, "v-old-expectation", 2, Some(old.clone()));
    let stale = main.commit_version(request(&mid, Some(old), v, "old-expectation-key"), sc);
    assert_eq!(stale.unwrap_err(), StaleVersion, "SC-09 old base");
    drop(main);
    remove_db_files(&path);
}

fn sc14_storage() {
    let s = scope();
    let sc = std::slice::from_ref(&s);
    let mut db = SqliteMemoryStorage::in_memory().unwrap();
    let supplied = version("m-14", "v-14", 1, None);
    let receipt = commit_v1(&mut db, "m-14", "v-14", &s);
    assert_eq!(receipt.memory_id.as_str(), "m-14", "SC-14 memory");
    assert_eq!(
        receipt.resulting_version_id.as_str(),
        "v-14",
        "SC-14 version"
    );
    assert_eq!(receipt.idempotency_key, "op-v-14", "SC-14 key");
    assert_eq!(
        db.read_current(&id("m-14"), sc).unwrap().unwrap(),
        supplied,
        "SC-14 current",
    );

    let page = db.list_changes(None, sc, 100).unwrap();
    assert_eq!(page.records.len(), 1, "SC-14 changes");
    let change = &page.records[0];
    assert_eq!(
        change.version_id, receipt.resulting_version_id,
        "SC-14 change v"
    );
    assert_eq!(change.memory_id, receipt.memory_id, "SC-14 change m");
    assert_eq!(
        change.commit_sequence, receipt.commit_sequence,
        "SC-14 sequence"
    );
    assert_eq!(
        page.next_cursor,
        Some(receipt.commit_sequence),
        "SC-14 cursor"
    );
    let resolved = db
        .resolve_idempotency("op-v-14", "digest-op-v-14", sc)
        .unwrap()
        .unwrap();
    assert_eq!(resolved, receipt, "SC-14 resolved");

    db.create_memory(memory("m-empty-key", &s), sc).unwrap();
    db.create_memory(memory("m-empty-digest", &s), sc).unwrap();
    let bad_key = db.commit_version(
        request(
            "m-empty-key",
            None,
            version("m-empty-key", "v-empty-key", 1, None),
            "",
        ),
        sc,
    );
    let mut digest_req = request(
        "m-empty-digest",
        None,
        version("m-empty-digest", "v-empty-digest", 1, None),
        "key",
    );
    digest_req.request_digest.clear();
    let bad_digest = db.commit_version(digest_req, sc);
    let stale = db.commit_version(
        request(
            "m-14",
            None,
            version("m-14", "v-stale", 2, Some(id("v-14"))),
            "stale-key",
        ),
        sc,
    );
    let bad_pub = db.prepare_version(
        PrepareRequest {
            memory_id: id("m-14"),
            expected_current_version: Some(id("v-14")),
            new_version: version("m-14", "v-prepared", 2, Some(id("v-14"))),
            idempotency_key: "prepare-key".into(),
            request_digest: "digest-prepare-key".into(),
            publication_id: String::new(),
            generation: 1,
        },
        sc,
    );
    let got = [
        bad_key.unwrap_err(),
        bad_digest.unwrap_err(),
        stale.unwrap_err(),
        bad_pub.unwrap_err(),
    ];
    assert_eq!(
        got,
        [InvalidSchema, InvalidSchema, StaleVersion, InvalidSchema],
        "SC-14 rejects",
    );

    assert!(
        db.read_current(&id("m-empty-key"), sc).unwrap().is_none(),
        "SC-14 no current"
    );
    let changes = db.list_changes(None, sc, 100).unwrap();
    assert!(
        !changes
            .records
            .iter()
            .any(|r| r.memory_id.as_str() == "m-empty-key"),
        "SC-14 no change"
    );
    assert!(
        db.resolve_idempotency("", "digest-", sc).unwrap().is_none(),
        "SC-14 no receipt"
    );
    assert_eq!(
        db.read_current(&id("m-14"), sc).unwrap().unwrap(),
        supplied,
        "SC-14 stale same",
    );
    assert!(
        db.publication_state("", sc).unwrap().is_none(),
        "SC-14 no pub"
    );
}

#[test]
fn sc_14_storage_persists_only_supplied_cursor_and_identity() {
    sc14_storage();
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

// ponytail: Single-process local SQLite evidence only; cross-database atomicity is not covered.
