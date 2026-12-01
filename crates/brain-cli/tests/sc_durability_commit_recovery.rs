//! Produces reproducible evidence for SC-04/SC-05; it does not establish
//! SC-04/SC-05 PASS - statuses remain EVIDENCE_REQUIRED pending owner acceptance.

use memory_domain::{
    Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef,
};
use memory_storage::{CommitRequest, CommitSequence, MemoryStorage};
use memory_storage_sqlite::SqliteMemoryStorage;
use sha2::{Digest, Sha256};
use std::fs;
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

fn opaque(v: &str) -> OpaqueId {
    OpaqueId::new(v.to_string()).expect("valid opaque ID")
}

fn scope(v: &str) -> ScopeRef {
    ScopeRef { scope_id: opaque(v), scope_kind: ScopeKind::User, namespace_key: v.into() }
}

fn digest(v: &str) -> String {
    format!("sha256:{:x}", Sha256::digest(v.as_bytes()))
}

fn memory(id: &OpaqueId, s: &ScopeRef) -> Memory {
    let now = "2026-11-30T00:00:00Z".to_string();
    Memory {
        memory_id: id.clone(), memory_kind: "fact".into(), scope_refs: vec![s.clone()],
        current_version_id: None, lifecycle_state: MemoryLifecycle::Active,
        retention_class: "standard".into(), sensitivity: "normal".into(),
        created_at: now.clone(), updated_at: now,
    }
}

fn version(
    id: &OpaqueId, vid: &OpaqueId, n: u64, parent: Option<OpaqueId>, s: &ScopeRef, text: &str,
) -> MemoryVersion {
    let now = "2026-11-30T00:00:00Z".to_string();
    let src = opaque(&format!("source-{}", vid.as_str()));
    MemoryVersion {
        memory_version_id: vid.clone(), memory_id: id.clone(), version_number: n,
        parent_version_id: parent, created_at: now.clone(), author_kind: "user".into(),
        change_reason: "test".into(),
        claims: vec![Claim {
            claim_id: opaque(&format!("claim-{}", vid.as_str())), subject_ref: id.clone(),
            predicate: "p".into(), object_value: text.into(), polarity: "positive".into(),
            epistemic_status: EpistemicStatus::Reported, confidence: Some("high".into()),
            temporal_ref: None, asserted_at: now, scope_refs: vec![s.clone()], qualifiers: vec![],
            evidence_refs: vec![src.clone()],
        }],
        entity_refs: vec![], relation_refs: vec![], source_refs: vec![src],
        provenance_refs: vec![], content_digest: digest(text), schema_version: "1".into(),
    }
}

fn open(path: &Path) -> SqliteMemoryStorage {
    SqliteMemoryStorage::open(path).expect("open SQLite storage")
}

fn commit_n(
    db: &mut SqliteMemoryStorage, id: &OpaqueId, s: &ScopeRef, n: u64,
    parent: Option<OpaqueId>, text: &str,
) -> memory_storage::CommitReceipt {
    let vid = opaque(&format!("{}-version-{}", id.as_str(), n));
    if n == 1 {
        db.create_memory(memory(id, s), std::slice::from_ref(s)).expect("create memory");
    }
    db.commit_version(
        CommitRequest {
            memory_id: id.clone(), expected_current_version: parent.clone(),
            new_version: version(id, &vid, n, parent, s, text),
            idempotency_key: format!("idem-{}", vid.as_str()), request_digest: digest(text),
        },
        std::slice::from_ref(s),
    ).expect("commit version")
}

fn assert_version(
    db: &SqliteMemoryStorage, id: &OpaqueId, s: &ScopeRef, n: u64,
    parent: Option<OpaqueId>, payload: &str,
) {
    let vid = opaque(&format!("{}-version-{}", id.as_str(), n));
    let v = db.read_version(id, &vid, std::slice::from_ref(s))
        .expect("read version").expect("version must exist");
    assert_eq!(v.version_number, n);
    assert_eq!(v.parent_version_id, parent);
    assert_eq!(v.claims[0].object_value, payload);
}

fn temp_path(label: &str) -> PathBuf {
    let nonce = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
    std::env::temp_dir().join(format!("sc-durability-{}-{}-{}.sqlite", label, std::process::id(), nonce))
}

fn cleanup(path: &Path) {
    let _ = fs::remove_file(path);
    let _ = fs::remove_file(PathBuf::from(format!("{}-wal", path.display())));
    let _ = fs::remove_file(PathBuf::from(format!("{}-shm", path.display())));
}

fn crash_child(test: &str, flag: &str, path_flag: &str, path: &Path) {
    let status = std::process::Command::new(std::env::current_exe().unwrap())
        .arg("--exact").arg(test).arg("--nocapture")
        .env(flag, "1").env(path_flag, path).status().expect("run crash child");
    assert!(!status.success(), "crash child unexpectedly exited successfully");
}

#[test]
fn sc_04_commit_receipt_never_precedes_durable_flush() {
    if std::env::var_os("SC04_COMMIT_CHILD").is_some() {
        let path = PathBuf::from(std::env::var_os("SC04_COMMIT_PATH").unwrap());
        let id = opaque("sc04-memory");
        let s = scope("sc04-user");
        let mut db = open(&path);
        assert_eq!(commit_n(&mut db, &id, &s, 1, None, "sc04-durable-commit-payload").commit_sequence, CommitSequence(1));
        std::process::abort();
    }
    if std::env::var_os("SC04_INIT_CHILD").is_some() {
        let path = PathBuf::from(std::env::var_os("SC04_INIT_PATH").unwrap());
        let _db = open(&path);
        std::process::abort();
    }

    let path = temp_path("sc04-committed");
    let id = opaque("sc04-memory");
    let vid = opaque("sc04-memory-version-1");
    let s = scope("sc04-user");
    let payload = "sc04-durable-commit-payload";
    crash_child("sc_04_commit_receipt_never_precedes_durable_flush", "SC04_COMMIT_CHILD", "SC04_COMMIT_PATH", &path);

    let db = open(&path);
    let v = db.read_version(&id, &vid, std::slice::from_ref(&s))
        .expect("read committed version").expect("committed version survives crash");
    assert_eq!(v.claims[0].object_value, payload);
    let current = db.read_current(&id, std::slice::from_ref(&s)).expect("read current");
    assert!(current.is_some());
    assert_eq!(current.unwrap().claims[0].object_value, payload);
    let page = db.list_changes(None, std::slice::from_ref(&s), 10).unwrap();
    assert_eq!(page.records.len(), 1);
    assert_eq!(page.records[0].commit_sequence, CommitSequence(1));
    assert_eq!(page.records[0].version_id, vid);
    assert_eq!(page.next_cursor, Some(CommitSequence(1)));
    drop(db);
    cleanup(&path);

    let control = temp_path("sc04-before-commit");
    crash_child("sc_04_commit_receipt_never_precedes_durable_flush", "SC04_INIT_CHILD", "SC04_INIT_PATH", &control);
    let db = open(&control);
    assert!(matches!(db.read_version(&id, &vid, std::slice::from_ref(&s)), Ok(None)));
    assert!(matches!(db.read_current(&id, std::slice::from_ref(&s)), Ok(None)));
    let empty = db.list_changes(None, std::slice::from_ref(&s), 10).unwrap();
    assert!(empty.records.is_empty());
    assert_eq!(empty.next_cursor, None);
    drop(db);
    cleanup(&control);
}

#[test]
fn sc_05_restart_recovery_replays_contiguous_committed_prefix() {
    if std::env::var_os("SC05_CRASH_CHILD").is_some() {
        let path = PathBuf::from(std::env::var_os("SC05_CRASH_PATH").unwrap());
        let id = opaque("sc05-memory");
        let s = scope("sc05-user");
        let mut db = open(&path);
        let mut parent = None;
        for n in 1..=5 {
            let payload = format!("sc05-committed-payload-{}", n);
            assert_eq!(commit_n(&mut db, &id, &s, n, parent.clone(), &payload).commit_sequence, CommitSequence(n));
            parent = Some(opaque(&format!("sc05-memory-version-{}", n)));
        }
        std::process::abort();
    }

    let path = temp_path("sc05-recovery");
    let id = opaque("sc05-memory");
    let s = scope("sc05-user");
    crash_child("sc_05_restart_recovery_replays_contiguous_committed_prefix", "SC05_CRASH_CHILD", "SC05_CRASH_PATH", &path);

    let mut db = open(&path);
    let mut parent = None;
    for n in 1..=5 {
        let payload = format!("sc05-committed-payload-{}", n);
        assert_version(&db, &id, &s, n, parent.clone(), &payload);
        parent = Some(opaque(&format!("sc05-memory-version-{}", n)));
    }

    let page = db.list_changes(None, std::slice::from_ref(&s), 10).unwrap();
    assert_eq!(page.records.len(), 5);
    for (i, record) in page.records.iter().enumerate() {
        assert_eq!(record.commit_sequence, CommitSequence(i as u64 + 1));
    }
    assert_eq!(page.next_cursor, Some(CommitSequence(5)));

    let continuation = db.list_changes(Some(CommitSequence(2)), std::slice::from_ref(&s), 10).unwrap();
    assert_eq!(continuation.records.len(), 3);
    for (i, record) in continuation.records.iter().enumerate() {
        assert_eq!(record.commit_sequence, CommitSequence(i as u64 + 3));
    }
    assert_eq!(continuation.next_cursor, Some(CommitSequence(5)));

    let payload = "sc05-committed-payload-6";
    assert_eq!(commit_n(&mut db, &id, &s, 6, parent, payload).commit_sequence, CommitSequence(6));
    assert_version(&db, &id, &s, 6, Some(opaque("sc05-memory-version-5")), payload);

    let final_page = db.list_changes(None, std::slice::from_ref(&s), 10).unwrap();
    assert_eq!(final_page.records.len(), 6);
    for (i, record) in final_page.records.iter().enumerate() {
        assert_eq!(record.commit_sequence, CommitSequence(i as u64 + 1));
    }
    assert_eq!(final_page.next_cursor, Some(CommitSequence(6)));
    drop(db);
    cleanup(&path);
}
