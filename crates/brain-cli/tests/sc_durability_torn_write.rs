//! Produces reproducible evidence for SC-06; it does not establish
//! SC-06 PASS - statuses remain EVIDENCE_REQUIRED pending owner acceptance.

use memory_domain::{
    Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef,
};
use memory_storage::{CommitRequest, CommitSequence, MemoryStorage, StorageError};
use memory_storage_sqlite::SqliteMemoryStorage;
use sha2::{Digest, Sha256};
use std::fs;
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

fn opaque(v: &str) -> OpaqueId {
    OpaqueId::new(v.to_string()).expect("valid opaque ID")
}

fn scope(v: &str) -> ScopeRef {
    ScopeRef {
        scope_id: opaque(v),
        scope_kind: ScopeKind::User,
        namespace_key: v.to_string(),
    }
}

fn digest(v: &str) -> String {
    format!("sha256:{:x}", Sha256::digest(v.as_bytes()))
}

fn memory(id: &OpaqueId, s: &ScopeRef) -> Memory {
    let now = "2026-11-30T00:00:00Z".to_string();
    Memory {
        memory_id: id.clone(),
        memory_kind: "fact".into(),
        scope_refs: vec![s.clone()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "standard".into(),
        sensitivity: "normal".into(),
        created_at: now.clone(),
        updated_at: now,
    }
}

fn version(
    id: &OpaqueId,
    vid: &OpaqueId,
    n: u64,
    parent: Option<OpaqueId>,
    s: &ScopeRef,
    text: &str,
) -> MemoryVersion {
    let now = "2026-11-30T00:00:00Z".to_string();
    let src = opaque(&format!("source-{}", vid.as_str()));
    MemoryVersion {
        memory_version_id: vid.clone(),
        memory_id: id.clone(),
        version_number: n,
        parent_version_id: parent,
        created_at: now.clone(),
        author_kind: "user".into(),
        change_reason: "test".into(),
        claims: vec![Claim {
            claim_id: opaque(&format!("claim-{}", vid.as_str())),
            subject_ref: id.clone(),
            predicate: "p".into(),
            object_value: text.into(),
            polarity: "positive".into(),
            epistemic_status: EpistemicStatus::Reported,
            confidence: Some("high".into()),
            temporal_ref: None,
            asserted_at: now,
            scope_refs: vec![s.clone()],
            qualifiers: vec![],
            evidence_refs: vec![src.clone()],
        }],
        entity_refs: vec![],
        relation_refs: vec![],
        source_refs: vec![src],
        provenance_refs: vec![],
        content_digest: digest(text),
        schema_version: "1".into(),
    }
}

fn open(path: &Path) -> SqliteMemoryStorage {
    SqliteMemoryStorage::open(path).expect("open SQLite storage")
}

fn commit_n(
    db: &mut SqliteMemoryStorage,
    id: &OpaqueId,
    s: &ScopeRef,
    n: u64,
    parent: Option<OpaqueId>,
    text: &str,
) -> memory_storage::CommitReceipt {
    let vid = opaque(&format!("{}-version-{}", id.as_str(), n));
    if n == 1 {
        db.create_memory(memory(id, s), std::slice::from_ref(s))
            .expect("create memory");
    }
    db.commit_version(
        CommitRequest {
            memory_id: id.clone(),
            expected_current_version: parent.clone(),
            new_version: version(id, &vid, n, parent, s, text),
            idempotency_key: format!("idem-{}", vid.as_str()),
            request_digest: digest(text),
        },
        std::slice::from_ref(s),
    )
    .expect("commit version")
}

fn temp_path(label: &str) -> PathBuf {
    let nonce = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
    std::env::temp_dir().join(format!(
        "sc-durability-{}-{}-{}.sqlite",
        label,
        std::process::id(),
        nonce
    ))
}

fn cleanup(path: &Path) {
    let _ = fs::remove_file(path);
    let _ = fs::remove_file(PathBuf::from(format!("{}-wal", path.display())));
    let _ = fs::remove_file(PathBuf::from(format!("{}-shm", path.display())));
}

fn crash_child(test: &str, flag: &str, path_flag: &str, path: &Path) {
    let status = std::process::Command::new(std::env::current_exe().unwrap())
        .arg("--exact")
        .arg(test)
        .arg("--nocapture")
        .env(flag, "1")
        .env(path_flag, path)
        .status()
        .expect("run crash child");
    assert!(!status.success(), "crash child unexpectedly exited successfully");
}

#[test]
fn sc_06_torn_payload_row_fails_closed() {
    let path = temp_path("sc06-torn");
    let id = opaque("sc06-torn-memory");
    let vid = opaque("sc06-torn-memory-version-1");
    let s = scope("sc06-torn-user");
    let marker = b"sc06-torn-marker-9f3c";

    {
        let mut db = open(&path);
        assert_eq!(
            commit_n(&mut db, &id, &s, 1, None, "sc06-torn-marker-9f3c")
                .commit_sequence,
            CommitSequence(1)
        );
    }

    // Equal-length in-place corruption simulates torn/tampered payload bytes; no truncation or direct SQLite page editing.
    let mut bytes = fs::read(&path).expect("read database");
    let positions: Vec<usize> = bytes
        .windows(marker.len())
        .enumerate()
        .filter_map(|(i, w)| (w == marker).then_some(i))
        .collect();
    assert_eq!(positions.len(), 1, "marker occurrences; database length: {}", bytes.len());
    let p = positions[0];
    bytes[p..p + 3].copy_from_slice(&[0xFF, 0xFE, 0xFD]);
    assert_eq!(bytes.len(), fs::metadata(&path).unwrap().len() as usize);
    fs::write(&path, &bytes).expect("write corrupted database");

    let db = open(&path);
    let result = db.read_version(&id, &vid, std::slice::from_ref(&s));
    assert!(matches!(
        result,
        Err(StorageError::InvalidSchema) | Err(StorageError::TransactionUnavailable)
    ));
    let result = db.read_current(&id, std::slice::from_ref(&s));
    assert!(matches!(
        result,
        Err(StorageError::InvalidSchema) | Err(StorageError::TransactionUnavailable)
    ));
    drop(db);
    cleanup(&path);
}

#[test]
fn sc_06_uncompleted_transaction_invisible_after_reopen() {
    if std::env::var_os("SC06_UNCOMPLETED_CHILD").is_some() {
        let path = PathBuf::from(std::env::var_os("SC06_UNCOMPLETED_PATH").unwrap());
        let id = opaque("sc06-uncompleted-memory");
        let s = scope("sc06-uncompleted-user");
        let mut db = open(&path);
        assert_eq!(
            commit_n(&mut db, &id, &s, 1, None, "sc06-first-committed-payload")
                .commit_sequence,
            CommitSequence(1)
        );
        let second = CommitRequest {
            memory_id: id.clone(),
            expected_current_version: Some(opaque("never-current")),
            new_version: version(
                &id,
                &opaque("sc06-uncompleted-memory-version-2"),
                2,
                Some(opaque("sc06-uncompleted-memory-version-1")),
                &s,
                "sc06-second-uncompleted-payload",
            ),
            idempotency_key: "idem-sc06-uncompleted-version-2".into(),
            request_digest: digest("sc06-second-uncompleted-payload"),
        };
        assert!(matches!(
            db.commit_version(second, std::slice::from_ref(&s)),
            Err(StorageError::StaleVersion)
        ));
        std::process::abort();
    }

    let path = temp_path("sc06-uncompleted");
    let id = opaque("sc06-uncompleted-memory");
    let first = opaque("sc06-uncompleted-memory-version-1");
    let second = opaque("sc06-uncompleted-memory-version-2");
    let s = scope("sc06-uncompleted-user");

    crash_child(
        "sc_06_uncompleted_transaction_invisible_after_reopen",
        "SC06_UNCOMPLETED_CHILD",
        "SC06_UNCOMPLETED_PATH",
        &path,
    );

    let db = open(&path);
    let v = db
        .read_version(&id, &first, std::slice::from_ref(&s))
        .expect("read first version")
        .expect("first version visible");
    assert_eq!(v.version_number, 1);
    assert_eq!(v.parent_version_id, None);
    assert_eq!(v.claims[0].object_value, "sc06-first-committed-payload");
    assert!(matches!(
        db.read_version(&id, &second, std::slice::from_ref(&s)),
        Ok(None)
    ));
    let current = db
        .read_current(&id, std::slice::from_ref(&s))
        .expect("read current")
        .expect("first version remains current");
    assert_eq!(current.memory_version_id, first);

    let page = db.list_changes(None, std::slice::from_ref(&s), 10).unwrap();
    assert_eq!(page.records.len(), 1);
    assert_eq!(page.records[0].commit_sequence, CommitSequence(1));
    assert_eq!(page.records[0].memory_id, id);
    assert_eq!(page.records[0].version_id, first);
    assert!(!page.records.iter().any(|r| r.version_id == second));
    assert_eq!(page.next_cursor, Some(CommitSequence(1)));
    drop(db);
    cleanup(&path);
}
