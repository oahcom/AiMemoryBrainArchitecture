//! DB-clock evidence for memory-storage-sqlite fence timestamps.
//!
//! Both D-authority issuance paths must write the timestamp produced by
//! SQLite itself. A BEFORE INSERT trigger checks exact equality against
//! SQLite's `now` value during the same statement.

use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

use memory_domain::{Memory, MemoryLifecycle, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::MemoryStorage;
use memory_storage_sqlite::authority::{DAuthorityPort, SqliteDAuthority};
use memory_storage_sqlite::{
    AuthoritativeCanonicalFence, CanonicalFenceTargetKind, SqliteMemoryStorage,
};
use rusqlite::{params, Connection};

static NEXT_DB_ID: AtomicU64 = AtomicU64::new(0);

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("valid id")
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("db-clock-scope"),
        scope_kind: ScopeKind::Project,
        namespace_key: "ns-db-clock".into(),
    }
}

fn memory() -> Memory {
    Memory {
        memory_id: id("db-clock-memory"),
        memory_kind: "note".into(),
        scope_refs: vec![scope()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "standard".into(),
        sensitivity: "normal".into(),
        created_at: "2026-12-02T00:00:00Z".into(),
        updated_at: "2026-12-02T00:00:00Z".into(),
    }
}

fn temp_db_path(name: &str) -> PathBuf {
    let nonce = NEXT_DB_ID.fetch_add(1, Ordering::Relaxed);

    std::env::temp_dir().join(format!(
        "memory-storage-sqlite-{name}-{}-{nonce}.sqlite",
        std::process::id()
    ))
}

fn remove_db_files(path: &Path) {
    let _ = std::fs::remove_file(path);

    let wal = PathBuf::from(format!("{}-wal", path.display()));
    let shm = PathBuf::from(format!("{}-shm", path.display()));

    let _ = std::fs::remove_file(wal);
    let _ = std::fs::remove_file(shm);
}

/// Install a database-side assertion.
///
/// SQLite guarantees that multiple uses of 'now' within one sqlite3_step()
/// return the same value. The INSERT and its BEFORE INSERT trigger execute
/// within that statement, so this is an exact comparison, not a time window.
fn install_db_clock_assertion(connection: &Connection) {
    connection
        .execute_batch(
            "CREATE TRIGGER assert_fence_recorded_at_uses_db_clock
             BEFORE INSERT ON authoritative_canonical_fences
             FOR EACH ROW
             WHEN NEW.recorded_at IS NOT
                  strftime('%Y-%m-%dT%H:%M:%fZ','now')
             BEGIN
                 SELECT RAISE(
                     ABORT,
                     'authoritative fence recorded_at is not SQLite DB time'
                 );
             END;",
        )
        .expect("install exact DB-clock assertion trigger");
}

fn read_fence_recorded_at(connection: &Connection, target_id: &str) -> String {
    connection
        .query_row(
            "SELECT recorded_at
             FROM authoritative_canonical_fences
             WHERE target_kind = 'Memory' AND target_id = ?1",
            params![target_id],
            |row| row.get(0),
        )
        .expect("read persisted fence timestamp")
}

fn assert_utc_timestamp(value: &str) {
    assert!(
        value.ends_with('Z'),
        "DB-generated timestamp must end with Z, got {value:?}"
    );

    assert_eq!(
        value.len(),
        24,
        "SQLite timestamp must use YYYY-MM-DDTHH:MM:SS.SSSZ, got {value:?}"
    );

    assert_eq!(
        &value[4..5],
        "-",
        "timestamp must use ISO-8601 date separators: {value:?}"
    );

    assert_eq!(
        &value[10..11],
        "T",
        "timestamp must contain the ISO-8601 date/time separator: {value:?}"
    );
}

#[test]
fn db_clock_is_used_by_advance_fence() {
    let path = temp_db_path("advance-fence");

    {
        let mut store = SqliteMemoryStorage::open(&path).expect("open SQLite storage");

        let observer = Connection::open(&path).expect("open independent observer connection");

        install_db_clock_assertion(&observer);

        let fence = AuthoritativeCanonicalFence {
            target_kind: CanonicalFenceTargetKind::Memory,
            target_id: id("db-clock-a"),
            memory_id: id("db-clock-a"),
            d_fence_generation: 1,
            d_commit_cursor: 10,
            i_permission_epoch: 1,
            reason_digest: "db-clock-a-reason".into(),
        };

        let authority = SqliteDAuthority;

        let mut tx = store.begin_write().expect("begin unit of work");

        authority
            .advance_fence(&mut tx, &fence)
            .expect("advance D fence using DB clock");

        tx.commit().expect("commit D fence");

        let recorded_at = read_fence_recorded_at(&observer, "db-clock-a");

        assert_utc_timestamp(&recorded_at);

        drop(observer);
    }

    remove_db_files(&path);
}

#[test]
fn db_clock_is_used_by_advance_fence_for_target() {
    let path = temp_db_path("advance-fence-for-target");

    {
        let mut store = SqliteMemoryStorage::open(&path).expect("open SQLite storage");

        let observer = Connection::open(&path).expect("open independent observer connection");

        install_db_clock_assertion(&observer);

        let memory_id = id("db-clock-memory");

        store
            .create_memory(memory(), &[scope()])
            .expect("create memory for Forget");

        store
            .forget_memory(&memory_id, "db-clock-b-reason", &[scope()])
            .expect("Forget must issue its D fence");

        let recorded_at = read_fence_recorded_at(&observer, "db-clock-memory");

        assert_utc_timestamp(&recorded_at);

        let requested_at: String = observer
            .query_row(
                "SELECT requested_at
                 FROM forget_cleanup_tasks
                 WHERE memory_id = ?1",
                params![memory_id.as_str()],
                |row| row.get(0),
            )
            .expect("read Forget cleanup requested_at");

        assert_utc_timestamp(&requested_at);

        drop(observer);
    }

    remove_db_files(&path);
}
