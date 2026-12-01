//! Produces reproducible evidence for SC-01/SC-02/SC-03. It does not establish PASS — those rows remain DOCUMENTED_ONLY pending Owner acceptance.
//! Assertions cover externally observable public read APIs, not direct SQLite table inspection.
//! This crate has no rusqlite dev-dependency and neither SQLite adapter exposes raw SQL access.
//! Consequently, fault-injection triggers cannot be created without adding dependencies or changing production APIs.

use std::path::{Path, PathBuf};
use std::process::Command;
use std::time::{SystemTime, UNIX_EPOCH};
use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::{CommitRequest, CommitSequence, MemoryStorage, PrepareRequest, PublicationState, StorageError};
use memory_storage_sqlite::SqliteMemoryStorage;

fn id(v: &str) -> OpaqueId { OpaqueId::new(v).expect("test identifiers are non-empty") }
fn scope() -> ScopeRef {
    ScopeRef { scope_id: id("scope-sc-atomicity"), scope_kind: ScopeKind::User, namespace_key: "user:sc-atomicity".into() }
}
fn memory() -> Memory {
    Memory {
        memory_id: id("m1"), memory_kind: "semantic".into(), scope_refs: vec![scope()],
        current_version_id: None, lifecycle_state: MemoryLifecycle::Active,
        retention_class: "default".into(), sensitivity: "normal".into(),
        created_at: "2026-12-01T00:00:00Z".into(), updated_at: "2026-12-01T00:00:00Z".into(),
    }
}
fn revision(v: &str, n: u64, parent: Option<&str>) -> MemoryVersion {
    MemoryVersion {
        memory_version_id: id(v), memory_id: id("m1"), version_number: n,
        parent_version_id: parent.map(id), created_at: "2026-12-01T00:00:00Z".into(),
        author_kind: "sc-atomicity".into(), change_reason: format!("revision {n}"),
        claims: vec![], entity_refs: vec![], relation_refs: vec![], source_refs: vec![],
        provenance_refs: vec![], content_digest: format!("sha256:{v}"), schema_version: "1".into(),
    }
}
fn temp_db_path(label: &str) -> PathBuf {
    let nanos = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
    std::env::temp_dir().join(format!("scmatrix_sc_{label}_{}_{}.sqlite", std::process::id(), nanos))
}
fn cleanup_db(path: &Path) {
    let _ = std::fs::remove_file(path);
    for suffix in ["-wal", "-shm"] {
        let mut sidecar = path.as_os_str().to_os_string();
        sidecar.push(suffix);
        let _ = std::fs::remove_file(PathBuf::from(sidecar));
    }
}
fn assert_write_set_visible(
    db: &impl MemoryStorage, version: &str, number: u64,
    content_digest: &str, request_digest: &str, key: &str,
    receipt: &memory_storage::CommitReceipt, previous: Option<CommitSequence>, prefix: &str,
) {
    let m = id("m1");
    let v = id(version);
    let s = [scope()];
    let stored = db.read_version(&m, &v, &s);
    assert!(stored.as_ref().is_ok_and(|x| x.as_ref().is_some_and(|x|
        x.memory_version_id == v && x.version_number == number && x.content_digest == content_digest)),
        "{prefix}: item=immutable_version missing or payload mismatch");

    let owner = db.read_memory(&m, &s);
    assert!(owner.as_ref().is_ok_and(|x| x.as_ref().is_some_and(|x| x.current_version_id.as_ref() == Some(&v))),
        "{prefix}: item=cas_pointer memory pointer missing or mismatched");
    let current = db.read_current(&m, &s);
    assert!(current.as_ref().is_ok_and(|x| x.as_ref().is_some_and(|x| x.memory_version_id == v)),
        "{prefix}: item=cas_pointer current version missing or mismatched");

    let changes = db.list_changes(previous, &s, 32);
    assert!(changes.as_ref().is_ok_and(|p| p.records.iter().any(|r|
        r.memory_id == m && r.version_id == v && r.commit_sequence == receipt.commit_sequence)),
        "{prefix}: item=owner_cursor missing or sequence mismatch");

    let resolved = db.resolve_idempotency(key, request_digest, &s);
    assert!(resolved.as_ref().is_ok_and(|x| x.as_ref() == Some(receipt)),
        "{prefix}: item=idempotency_result missing or receipt mismatch");

    let outbox = db.list_changes(None, &s, 32);
    assert!(outbox.as_ref().is_ok_and(|p| p.records.len() == 1 && p.records.iter().filter(|r|
        r.memory_id == m && r.version_id == v).count() == 1),
        "{prefix}: item=owner_outbox missing, duplicated, or unexpected records");

    assert!(receipt.memory_id == m && receipt.resulting_version_id == v
        && receipt.idempotency_key == key
        && changes.as_ref().is_ok_and(|p| p.records.iter().any(|r|
            r.commit_sequence == receipt.commit_sequence)),
        "{prefix}: item=receipt fields inconsistent with committed write set");
}
fn assert_write_set_absent(
    db: &impl MemoryStorage, version: &str, key: &str, request_digest: &str, prefix: &str,
) {
    let m = id("m1");
    let v = id(version);
    let s = [scope()];

    let stored = db.read_version(&m, &v, &s);
    assert!(stored.as_ref().is_ok_and(|x| x.is_none()),
        "{prefix}: item=immutable_version leaked");

    let owner = db.read_memory(&m, &s);
    assert!(owner.as_ref().is_ok_and(|x| x.as_ref().is_some_and(|x| x.current_version_id.is_none())),
        "{prefix}: item=cas_pointer memory pointer leaked");
    let current = db.read_current(&m, &s);
    assert!(current.as_ref().is_ok_and(|x| x.is_none()),
        "{prefix}: item=cas_pointer current version leaked");

    let changes = db.list_changes(None, &s, 32);
    assert!(changes.as_ref().is_ok_and(|p| !p.records.iter().any(|r|
        r.memory_id == m && r.version_id == v)),
        "{prefix}: item=owner_cursor leaked");

    let resolved = db.resolve_idempotency(key, request_digest, &s);
    assert!(resolved.as_ref().is_ok_and(|x| x.is_none()),
        "{prefix}: item=idempotency_result leaked");

    let outbox = db.list_changes(None, &s, 32);
    assert!(outbox.as_ref().is_ok_and(|p| !p.records.iter().any(|r|
        r.memory_id == m && r.version_id == v)),
        "{prefix}: item=owner_outbox leaked");

    assert!(db.resolve_idempotency(key, request_digest, &s).as_ref().is_ok_and(|x| x.is_none()),
        "{prefix}: item=receipt leaked a successful receipt");
}

#[test]
fn sc_01_write_set_commits_atomically_or_not_at_all() {
    let path = temp_db_path("sc01");
    let result = std::panic::catch_unwind(|| {
        let mut db = SqliteMemoryStorage::open(&path).expect("SC-01: open database");
        db.create_memory(memory(), &[scope()]).expect("SC-01: create memory");
        let receipt = db.commit_version(CommitRequest {
            memory_id: id("m1"), expected_current_version: None,
            new_version: revision("v1", 1, None),
            idempotency_key: "sc01-commit-v1".into(), request_digest: "sc01-digest-v1".into(),
        }, &[scope()]).expect("SC-01: commit version");

        assert_eq!(receipt.commit_sequence, CommitSequence(1),
            "SC-01 missing/mismatch: item=receipt initial sequence");
        assert_write_set_visible(&db, "v1", 1, "sha256:v1", "sc01-digest-v1",
            "sc01-commit-v1", &receipt, None, "SC-01 missing/mismatch");

        let page = db.list_changes(None, &[scope()], 32).expect("SC-01: list changes");
        assert_eq!(page.records.len(), 1,
            "SC-01 missing/mismatch: item=owner_outbox expected one record");
        assert_eq!(page.next_cursor, Some(receipt.commit_sequence),
            "SC-01 missing/mismatch: item=owner_cursor next_cursor mismatch");
    });
    cleanup_db(&path);
    if let Err(error) = result { std::panic::resume_unwind(error); }
}

#[test]
fn sc_02_abort_leaks_no_partial_write_or_success_receipt() {
    let path = temp_db_path("sc02");
    let result = std::panic::catch_unwind(|| {
        let mut db = SqliteMemoryStorage::open(&path).expect("SC-02: open database");
        db.create_memory(memory(), &[scope()]).expect("SC-02: create memory");

        let conflict = db.commit_version(CommitRequest {
            memory_id: id("m1"), expected_current_version: Some(id("v-never-existed")),
            new_version: revision("v1", 1, None),
            idempotency_key: "sc02-conflict".into(), request_digest: "d".into(),
        }, &[scope()]);
        assert!(matches!(conflict, Err(StorageError::StaleVersion)),
            "SC-02: item=cas_pointer expected StaleVersion");
        assert_write_set_absent(&db, "v1", "sc02-conflict", "d", "SC-02 leak");

        assert_eq!(db.resolve_idempotency("sc02-conflict", "d", &[scope()])
            .expect("SC-02: resolve conflict"), None,
            "SC-02 leak: item=idempotency_result conflict receipt");

        let prepared = db.prepare_version(PrepareRequest {
            memory_id: id("m1"), expected_current_version: None,
            new_version: revision("v2", 1, None),
            idempotency_key: "sc02-prepare".into(),
            request_digest: "sc02-prepare-digest".into(),
            publication_id: "sc02-pub".into(), generation: 1,
        }, &[scope()]);
        assert!(prepared.is_ok(), "SC-02: item=receipt prepare failed");
        assert_eq!(db.publication_state("sc02-pub", &[scope()])
            .expect("SC-02: publication state"), Some(PublicationState::PreparedHidden),
            "SC-02: item=publication_state preparation not durable");
        assert_write_set_absent(&db, "v2", "sc02-prepare", "sc02-prepare-digest", "SC-02 leak");

        let aborted = db.publish_prepared("sc02-pub", Some(id("v-stale")), &[scope()]);
        assert!(matches!(aborted, Err(StorageError::StaleVersion)),
            "SC-02: item=cas_pointer stale publication did not abort");
        assert_write_set_absent(&db, "v2", "sc02-prepare", "sc02-prepare-digest", "SC-02 leak");
        assert_eq!(db.publication_state("sc02-pub", &[scope()])
            .expect("SC-02: publication state after abort"), Some(PublicationState::PreparedHidden),
            "SC-02: item=publication_state changed after abort");

        let receipt = db.publish_prepared("sc02-pub", None, &[scope()])
            .expect("SC-02: retry publication");
        assert_write_set_visible(&db, "v2", 1, "sha256:v2", "sc02-prepare-digest",
            "sc02-prepare", &receipt, None, "SC-02 retry");
        assert_eq!(db.publication_state("sc02-pub", &[scope()])
            .expect("SC-02: published state"), Some(PublicationState::Published),
            "SC-02: item=publication_state successful retry not Published");
    });
    cleanup_db(&path);
    if let Err(error) = result { std::panic::resume_unwind(error); }
}

#[test]
fn sc_03_linearization_point_is_durable_commit_not_response() {
    let role = std::env::var("SC03_ROLE");
    if let Ok(role) = role {
        let path = std::env::var("SC03_PATH").expect("SC-03 child: missing path");
        let mut db = SqliteMemoryStorage::open(&path).expect("SC-03 child: open database");
        match role.as_str() {
            "prepare" => {
                db.prepare_version(PrepareRequest {
                    memory_id: id("m1"), expected_current_version: None,
                    new_version: revision("v1", 1, None),
                    idempotency_key: "sc03-prepare".into(),
                    request_digest: "sc03-prepare-digest".into(),
                    publication_id: "sc03-pub".into(), generation: 1,
                }, &[scope()]).expect("SC-03 child: prepare");
                std::process::abort();
            }
            "commit" => {
                db.commit_version(CommitRequest {
                    memory_id: id("m1"), expected_current_version: None,
                    new_version: revision("v1", 1, None),
                    idempotency_key: "sc03-commit".into(),
                    request_digest: "sc03-digest".into(),
                }, &[scope()]).expect("SC-03 child: commit");
                std::process::abort();
            }
            other => panic!("SC-03 child: unexpected role {other}"),
        }
    }

    let prepare_path = temp_db_path("sc03-prepare");
    let prepare_result = std::panic::catch_unwind(|| {
        let mut db = SqliteMemoryStorage::open(&prepare_path)
            .expect("SC-03 prepare: open database");
        db.create_memory(memory(), &[scope()]).expect("SC-03 prepare: create memory");
        let status = Command::new(std::env::current_exe().unwrap())
            .arg("--exact").arg("sc_03_linearization_point_is_durable_commit_not_response")
            .arg("--nocapture").env("SC03_ROLE", "prepare").env("SC03_PATH", &prepare_path)
            .status().expect("SC-03 prepare: spawn child");
        assert!(!status.success(),
            "SC-03 prepare-as-commit: item=process_termination child did not abort");
        drop(db);
        let db = SqliteMemoryStorage::open(&prepare_path)
            .expect("SC-03 prepare: reopen database");
        assert_write_set_absent(&db, "v1", "sc03-prepare", "sc03-prepare-digest",
            "SC-03 prepare-as-commit");
        assert_eq!(db.publication_state("sc03-pub", &[scope()])
            .expect("SC-03 prepare: inspect durable state"), Some(PublicationState::PreparedHidden),
            "SC-03 prepare-as-commit: item=publication_state preparation missing");
    });
    cleanup_db(&prepare_path);
    if let Err(error) = prepare_result { std::panic::resume_unwind(error); }

    let commit_path = temp_db_path("sc03-commit");
    let commit_result = std::panic::catch_unwind(|| {
        let mut db = SqliteMemoryStorage::open(&commit_path)
            .expect("SC-03 commit: open database");
        db.create_memory(memory(), &[scope()]).expect("SC-03 commit: create memory");
        let status = Command::new(std::env::current_exe().unwrap())
            .arg("--exact").arg("sc_03_linearization_point_is_durable_commit_not_response")
            .arg("--nocapture").env("SC03_ROLE", "commit").env("SC03_PATH", &commit_path)
            .status().expect("SC-03 commit: spawn child");
        assert!(!status.success(),
            "SC-03 commit-not-durable: item=process_termination child did not abort");
        drop(db);
        let db = SqliteMemoryStorage::open(&commit_path)
            .expect("SC-03 commit: reopen database");
        let receipt = memory_storage::CommitReceipt {
            memory_id: id("m1"), resulting_version_id: id("v1"),
            commit_sequence: CommitSequence(1), idempotency_key: "sc03-commit".into(),
        };
        assert_write_set_visible(&db, "v1", 1, "sha256:v1", "sc03-digest",
            "sc03-commit", &receipt, None, "SC-03 commit-not-durable");
    });
    cleanup_db(&commit_path);
    if let Err(error) = commit_result { std::panic::resume_unwind(error); }
}
