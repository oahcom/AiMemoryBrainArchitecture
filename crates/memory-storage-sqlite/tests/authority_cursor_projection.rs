//! Storage consumes D Authority values instead of minting them locally
//! (#2181 / NT-01 / Owner Ruling U-05).
//!
//! Each assertion drives the public `MemoryStorage` surface and inspects the
//! database through a second connection, so it observes what actually landed on
//! disk rather than what the adapter claims.

use std::path::PathBuf;

use memory_domain::{
    Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef,
};
use memory_storage::{CommitRequest, MemoryStorage, StorageError};
use memory_storage_sqlite::authority::{DAuthorityPort, SqliteDAuthority, INITIAL_PERMISSION_EPOCH};
use memory_storage_sqlite::SqliteMemoryStorage;
use rusqlite::Connection;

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

impl Fixture {
    fn reader(&self) -> Connection {
        Connection::open(&self.path).expect("open read connection")
    }
}

fn fixture(label: &str) -> Fixture {
    let nonce = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .unwrap()
        .as_nanos();
    let path = std::env::temp_dir().join(format!(
        "authority-cursor-{label}-{}-{nonce}.sqlite",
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

fn version(memory_id: &str, version_id: &str, number: u64, parent: Option<&str>) -> MemoryVersion {
    MemoryVersion {
        memory_version_id: id(version_id),
        memory_id: id(memory_id),
        version_number: number,
        parent_version_id: parent.map(id),
        created_at: "now".into(),
        author_kind: "test".into(),
        change_reason: "test".into(),
        claims: vec![Claim {
            claim_id: id(&format!("claim-{version_id}")),
            subject_ref: id("subject-1"),
            predicate: "notes".into(),
            object_value: format!("value-{version_id}"),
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

fn commit(
    store: &mut SqliteMemoryStorage,
    memory_id: &str,
    version_id: &str,
    number: u64,
    parent: Option<&str>,
) -> Result<memory_storage::CommitReceipt, StorageError> {
    store.commit_version(
        CommitRequest {
            memory_id: id(memory_id),
            expected_current_version: parent.map(id),
            new_version: version(memory_id, version_id, number, parent),
            idempotency_key: format!("{version_id}-op"),
            request_digest: format!("{version_id}-digest"),
        },
        &[scope()],
    )
}

fn count(connection: &Connection, sql: &str) -> i64 {
    connection.query_row(sql, [], |row| row.get(0)).unwrap()
}

/// The commit sequence is the value D Authority allocated, not
/// `MAX(commit_log.commit_sequence) + 1`.
#[test]
fn commit_uses_authority_cursor_and_equals_authority_value() {
    let mut fx = fixture("commit-authority");
    fx.store.create_memory(memory("m1"), &[scope()]).unwrap();

    let first = commit(&mut fx.store, "m1", "v1", 1, None).unwrap();
    let second = commit(&mut fx.store, "m1", "v2", 2, Some("v1")).unwrap();

    assert_eq!(first.commit_sequence.0, 1);
    assert_eq!(second.commit_sequence.0, 2);

    let authority: i64 = fx
        .reader()
        .query_row(
            "SELECT max_d_commit_cursor FROM canonical_commit_authority WHERE singleton = 1",
            [],
            |row| row.get(0),
        )
        .unwrap();
    assert_eq!(
        authority, 2,
        "the last receipt must equal the D cursor it consumed"
    );
}

/// No D commit authority => the commit fails closed and writes nothing.
#[test]
fn commit_fails_closed_without_commit_authority() {
    let mut fx = fixture("commit-absent");
    fx.store.create_memory(memory("m1"), &[scope()]).unwrap();

    fx.reader()
        .execute("DELETE FROM canonical_commit_authority", [])
        .unwrap();

    let error = commit(&mut fx.store, "m1", "v1", 1, None).unwrap_err();
    assert_eq!(error, StorageError::InvalidSchema);

    let reader = fx.reader();
    assert_eq!(count(&reader, "SELECT COUNT(*) FROM commit_log"), 0);
    assert_eq!(count(&reader, "SELECT COUNT(*) FROM versions"), 0);
    let current: Option<String> = reader
        .query_row(
            "SELECT current_version_id FROM memories WHERE memory_id = 'm1'",
            [],
            |row| row.get(0),
        )
        .unwrap();
    assert_eq!(current, None, "no version pointer may be advanced");
}

/// The forget projection carries the D-issued generation, byte for byte.
#[test]
fn forget_projects_authority_generation() {
    let mut fx = fixture("forget-authority");
    fx.store.create_memory(memory("m1"), &[scope()]).unwrap();
    commit(&mut fx.store, "m1", "v1", 1, None).unwrap();

    let sequence = fx
        .store
        .forget_memory(&id("m1"), "reason-forget", &[scope()])
        .unwrap();

    let reader = fx.reader();
    let (generation, cursor): (i64, i64) = reader
        .query_row(
            "SELECT d_fence_generation, d_commit_cursor
             FROM authoritative_canonical_fences
             WHERE target_kind = 'Memory' AND target_id = 'm1'",
            [],
            |row| Ok((row.get(0)?, row.get(1)?)),
        )
        .unwrap();
    assert_eq!(
        sequence, generation,
        "the returned fence sequence must be the D generation"
    );
    assert_eq!(cursor, 1, "the fence is recorded against the D cursor");

    let projected: i64 = reader
        .query_row(
            "SELECT fence_sequence FROM canonical_forget_fences
             WHERE target_kind = 'Memory' AND target_id = 'm1'",
            [],
            |row| row.get(0),
        )
        .unwrap();
    assert_eq!(
        projected, generation,
        "the storage projection must not re-number the authority value"
    );
    assert_ne!(
        projected,
        count(&reader, "SELECT COUNT(*) FROM commit_log") + 1,
        "the value must not be a local MAX+1"
    );
}

/// No D commit authority => forget fails closed and writes nothing.
#[test]
fn forget_fails_closed_without_commit_authority() {
    let mut fx = fixture("forget-absent");
    fx.store.create_memory(memory("m1"), &[scope()]).unwrap();

    fx.reader()
        .execute("DELETE FROM canonical_commit_authority", [])
        .unwrap();

    let error = fx
        .store
        .forget_memory(&id("m1"), "reason-forget", &[scope()])
        .unwrap_err();
    assert_eq!(error, StorageError::InvalidSchema);

    let reader = fx.reader();
    assert_eq!(
        count(&reader, "SELECT COUNT(*) FROM canonical_forget_fences"),
        0
    );
    assert_eq!(
        count(
            &reader,
            "SELECT COUNT(*) FROM authoritative_canonical_fences"
        ),
        0
    );
    let lifecycle: String = reader
        .query_row(
            "SELECT memory_json FROM memories WHERE memory_id = 'm1'",
            [],
            |row| row.get(0),
        )
        .unwrap();
    assert!(
        lifecycle.contains("Active"),
        "a rejected forget must not flip the lifecycle"
    );
}

/// Existing commit-log rows keep their sequences and values across a forget.
#[test]
fn legacy_commit_log_rows_survive_forget() {
    let mut fx = fixture("legacy-rows");
    fx.store.create_memory(memory("m1"), &[scope()]).unwrap();
    commit(&mut fx.store, "m1", "v1", 1, None).unwrap();
    commit(&mut fx.store, "m1", "v2", 2, Some("v1")).unwrap();

    let before: Vec<(i64, String, String)> = {
        let reader = fx.reader();
        let mut statement = reader
            .prepare("SELECT commit_sequence, memory_id, version_id FROM commit_log ORDER BY 1")
            .unwrap();
        statement
            .query_map([], |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)))
            .unwrap()
            .collect::<Result<Vec<_>, _>>()
            .unwrap()
    };

    fx.store
        .forget_version(&id("m1"), &id("v2"), "reason-version", &[scope()])
        .unwrap();

    let after: Vec<(i64, String, String)> = {
        let reader = fx.reader();
        let mut statement = reader
            .prepare("SELECT commit_sequence, memory_id, version_id FROM commit_log ORDER BY 1")
            .unwrap();
        statement
            .query_map([], |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)))
            .unwrap()
            .collect::<Result<Vec<_>, _>>()
            .unwrap()
    };

    assert_eq!(before, after, "forget must never rewrite commit_log rows");
}

/// A D cursor that collides with a legacy commit row rolls the whole unit of
/// work back, including the cursor allocation.
#[test]
fn commit_sequence_collision_rolls_back_everything() {
    let mut fx = fixture("collision");
    fx.store.create_memory(memory("m1"), &[scope()]).unwrap();
    commit(&mut fx.store, "m1", "v1", 1, None).unwrap();

    fx.reader()
        .execute(
            "UPDATE canonical_commit_authority SET max_d_commit_cursor = 0 WHERE singleton = 1",
            [],
        )
        .unwrap();

    let error = commit(&mut fx.store, "m1", "v2", 2, Some("v1")).unwrap_err();
    assert_eq!(
        error,
        StorageError::InvalidReference,
        "the colliding sequence is rejected by the versions UNIQUE constraint"
    );

    let reader = fx.reader();
    assert_eq!(
        count(&reader, "SELECT COUNT(*) FROM commit_log"),
        1,
        "the legacy row stays the only commit row"
    );
    assert_eq!(count(&reader, "SELECT COUNT(*) FROM versions"), 1);
    let current: Option<String> = reader
        .query_row(
            "SELECT current_version_id FROM memories WHERE memory_id = 'm1'",
            [],
            |row| row.get(0),
        )
        .unwrap();
    assert_eq!(current.as_deref(), Some("v1"));
    let cursor: i64 = reader
        .query_row(
            "SELECT max_d_commit_cursor FROM canonical_commit_authority WHERE singleton = 1",
            [],
            |row| row.get(0),
        )
        .unwrap();
    assert_eq!(
        cursor, 0,
        "the cursor allocation must roll back with the work"
    );
}

/// Cursor zero means "no canonical commit yet": a fence recorded at zero is a
/// valid row but is never served as an issued cursor.
#[test]
fn zero_cursor_fence_is_never_an_issued_cursor() {
    let mut fx = fixture("zero-cursor");
    fx.store.create_memory(memory("m1"), &[scope()]).unwrap();

    // Forgetting before any commit records the fence at cursor zero.
    fx.store
        .forget_memory(&id("m1"), "reason-zero", &[scope()])
        .unwrap();

    let reader = fx.reader();
    let stored: i64 = reader
        .query_row(
            "SELECT d_commit_cursor FROM authoritative_canonical_fences
             WHERE target_kind = 'Memory' AND target_id = 'm1'",
            [],
            |row| row.get(0),
        )
        .unwrap();
    assert_eq!(stored, 0, "the fixture must persist a zero-cursor fence");

    assert_eq!(
        SqliteDAuthority.read_canonical_commit_cursor(&reader).unwrap(),
        0,
        "a zero-cursor fence must be treated as absent, not as issued"
    );
    assert_eq!(
        fx.store.max_canonical_commit_cursor().unwrap(),
        0,
        "the public authority read must agree"
    );

    // A later real commit + fence is not shadowed by the zero-cursor row.
    fx.store.create_memory(memory("m2"), &[scope()]).unwrap();
    commit(&mut fx.store, "m2", "v2", 1, None).unwrap();
    fx.store
        .forget_memory(&id("m2"), "reason-zero-2", &[scope()])
        .unwrap();
    let reader = fx.reader();
    assert_eq!(
        SqliteDAuthority.read_canonical_commit_cursor(&reader).unwrap(),
        1,
        "the positive fence cursor must win over the zero-cursor row"
    );

    // The projection gate refuses to serve a projection claiming cursor zero.
    let error = fx
        .store
        .rebuild_projection_from_authority("zero-projection", 0, 1, "digest", &[scope()])
        .unwrap_err();
    assert_eq!(
        error,
        StorageError::StaleVersion,
        "cursor zero must never be accepted as an issued authority value"
    );
}

/// A fence below the initial I permission epoch fails closed; it is never
/// raised with `max(watermark, 1)`.
#[test]
fn fence_below_initial_permission_epoch_fails_closed() {
    assert_eq!(INITIAL_PERMISSION_EPOCH, 1);

    let mut fx = fixture("epoch-floor");
    fx.store.create_memory(memory("m1"), &[scope()]).unwrap();
    commit(&mut fx.store, "m1", "v1", 1, None).unwrap();

    fx.reader()
        .execute(
            "UPDATE canonical_authority_watermarks
             SET max_i_permission_epoch = 0 WHERE singleton = 1",
            [],
        )
        .unwrap();

    let error = fx
        .store
        .forget_memory(&id("m1"), "reason-epoch", &[scope()])
        .unwrap_err();
    assert_eq!(error, StorageError::InvalidSchema);

    let reader = fx.reader();
    assert_eq!(
        count(&reader, "SELECT COUNT(*) FROM canonical_forget_fences"),
        0,
        "a rejected fence must not be projected"
    );
    assert_eq!(
        count(&reader, "SELECT COUNT(*) FROM authoritative_canonical_fences"),
        0,
        "a rejected fence must not be recorded as authority"
    );

    // Raising the watermark back to the named floor makes the same call work.
    reader
        .execute(
            "UPDATE canonical_authority_watermarks
             SET max_i_permission_epoch = 1 WHERE singleton = 1",
            [],
        )
        .unwrap();
    let sequence = fx
        .store
        .forget_memory(&id("m1"), "reason-epoch", &[scope()])
        .unwrap();
    assert_eq!(sequence, 1);
}

