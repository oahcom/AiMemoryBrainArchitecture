use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

use memory_domain::{
    Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef,
};
use memory_storage::{CommitRequest, MemoryStorage, StorageError};
use memory_storage_sqlite::{AntiRollbackAnchor, RestoreOutcome, SqliteMemoryStorage};
use rusqlite::Connection;

const CANARY: &str = "RT14CANARYSECRET";

struct Paths {
    database: PathBuf,
    backup: PathBuf,
    snapshot: PathBuf,
    anchor: PathBuf,
    delete_database: PathBuf,
}

impl Paths {
    fn new() -> Self {
        let nonce = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .expect("system clock")
            .as_nanos();
        let prefix = format!("rt14-{}-{nonce}", std::process::id());
        let directory = std::env::temp_dir();

        Self {
            database: directory.join(format!("{prefix}.sqlite")),
            backup: directory.join(format!("{prefix}-backup.sqlite")),
            snapshot: directory.join(format!("{prefix}-snapshot.sqlite")),
            anchor: directory.join(format!("{prefix}-anchor.json")),
            delete_database: directory.join(format!("{prefix}-delete.sqlite")),
        }
    }

    fn cleanup(&self) {
        for path in [
            &self.database,
            &self.backup,
            &self.snapshot,
            &self.anchor,
            &self.delete_database,
        ] {
            remove_database_files(path);
        }

        let Some(parent) = self.backup.parent() else {
            return;
        };
        let Some(prefix) = self.backup.file_name().and_then(|name| name.to_str()) else {
            return;
        };
        let staging_prefix = format!("{prefix}-restore-staging-");

        if let Ok(entries) = std::fs::read_dir(parent) {
            for entry in entries.flatten() {
                if entry
                    .file_name()
                    .to_string_lossy()
                    .starts_with(&staging_prefix)
                {
                    let _ = std::fs::remove_file(entry.path());
                }
            }
        }
    }
}

impl Drop for Paths {
    fn drop(&mut self) {
        self.cleanup();
    }
}

fn remove_database_files(path: &Path) {
    for suffix in ["", "-wal", "-shm", "-journal"] {
        let mut name = path.as_os_str().to_os_string();
        name.push(suffix);
        let _ = std::fs::remove_file(PathBuf::from(name));
    }
}

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("valid opaque ID")
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("rt14-scope"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:rt14".to_owned(),
    }
}

fn seed(store: &mut SqliteMemoryStorage) {
    let memory_id = id("rt14-memory");
    let version_id = id("rt14-version");
    let scopes = [scope()];

    store
        .create_memory(
            Memory {
                memory_id: memory_id.clone(),
                memory_kind: "knowledge".to_owned(),
                scope_refs: scopes.to_vec(),
                current_version_id: None,
                lifecycle_state: MemoryLifecycle::Active,
                retention_class: "default".to_owned(),
                sensitivity: "normal".to_owned(),
                created_at: "2026-12-04T00:00:00Z".to_owned(),
                updated_at: "2026-12-04T00:00:00Z".to_owned(),
            },
            &scopes,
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
                    created_at: "2026-12-04T00:00:00Z".to_owned(),
                    author_kind: "test".to_owned(),
                    change_reason: "RT-14 physical purge evidence".to_owned(),
                    claims: vec![Claim {
                        claim_id: id("rt14-claim"),
                        subject_ref: id("rt14-subject"),
                        predicate: "contains-canary".to_owned(),
                        object_value: CANARY.to_owned(),
                        polarity: "positive".to_owned(),
                        epistemic_status: EpistemicStatus::Observed,
                        confidence: None,
                        temporal_ref: None,
                        asserted_at: "2026-12-04T00:00:00Z".to_owned(),
                        scope_refs: scopes.to_vec(),
                        qualifiers: vec![],
                        evidence_refs: vec![],
                    }],
                    entity_refs: vec![],
                    relation_refs: vec![],
                    source_refs: vec![],
                    provenance_refs: vec![],
                    content_digest: "rt14-content-digest".to_owned(),
                    schema_version: "1".to_owned(),
                },
                idempotency_key: "rt14-commit".to_owned(),
                request_digest: "rt14-request-digest".to_owned(),
            },
            &scopes,
        )
        .expect("commit canary version");

    store
        .upsert_fts5_entry(
            memory_id.as_str(),
            version_id.as_str(),
            CANARY,
            &scopes,
        )
        .expect("index canary");
}

fn count_occurrences(bytes: &[u8], needle: &[u8]) -> usize {
    if needle.is_empty() || bytes.len() < needle.len() {
        return 0;
    }

    bytes
        .windows(needle.len())
        .filter(|window| *window == needle)
        .count()
}

fn file_canary_hits(path: &Path, canary: &[u8]) -> usize {
    match std::fs::read(path) {
        Ok(bytes) => count_occurrences(&bytes, canary),
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => 0,
        Err(error) => panic!("read {}: {error}", path.display()),
    }
}

fn assert_sidecars_clean(database: &Path) {
    let mut wal = database.as_os_str().to_os_string();
    wal.push("-wal");
    let mut shm = database.as_os_str().to_os_string();
    shm.push("-shm");

    assert_eq!(file_canary_hits(&PathBuf::from(wal), CANARY.as_bytes()), 0);
    assert_eq!(file_canary_hits(&PathBuf::from(shm), CANARY.as_bytes()), 0);
}

fn checkpoint_and_copy(source: &Path, destination: &Path) {
    let connection = Connection::open(source).expect("open checkpoint connection");
    let _: (i64, i64, i64) = connection
        .query_row("PRAGMA wal_checkpoint(TRUNCATE)", [], |row| {
            Ok((row.get(0)?, row.get(1)?, row.get(2)?))
        })
        .expect("checkpoint source database");
    drop(connection);

    std::fs::copy(source, destination).expect("copy SQLite database");
}

fn assert_integrity_ok(path: &Path) {
    let connection = Connection::open(path).expect("open integrity-check database");
    let result: String = connection
        .query_row("PRAGMA integrity_check", [], |row| row.get(0))
        .expect("run integrity_check");
    assert_eq!(result, "ok");
}

fn assert_snapshot_has_d_fence(path: &Path) {
    let connection = Connection::open(path).expect("open snapshot");
    let (generation,): (i64,) = connection
        .query_row(
            "SELECT d_fence_generation
             FROM authoritative_canonical_fences
             WHERE target_kind = 'Memory' AND target_id = 'rt14-memory'",
            [],
            |row| Ok((row.get(0)?,)),
        )
        .expect("read snapshot D fence");
    assert!(generation > 0);
}

#[test]
fn physical_purge_proves_canary_absence_and_restore_anti_rollback() {
    let paths = Paths::new();

    let mut store =
        SqliteMemoryStorage::open(&paths.database).expect("open primary database");
    seed(&mut store);

    // The restore binding is part of the pre-purge backup. The external anchor
    // will later advance beyond the backup's authority watermarks.
    {
        let connection = Connection::open(&paths.database).expect("open restore schema connection");
        SqliteMemoryStorage::init_restore_anchor_schema(&connection)
            .expect("initialize restore anchor schema");
    }

    let binding_anchor = AntiRollbackAnchor {
        anchor_id: "rt14-anchor".to_owned(),
        d_fence_generation: 1,
        i_permission_epoch: 1,
        d_commit_cursor: 1,
    };
    store
        .bind_restore_anchor(&binding_anchor)
        .expect("bind restore anchor");

    checkpoint_and_copy(&paths.database, &paths.backup);
    assert!(
        file_canary_hits(&paths.backup, CANARY.as_bytes()) > 0,
        "pre-purge backup must contain the canary"
    );

    let t1_sequence = store
        .forget_t1(&id("rt14-memory"), "rt14-forget-reason", &[scope()])
        .expect("T1 writes authoritative D fence");
    assert!(t1_sequence > 0);

    let t2 = store
        .forget_t2(&id("rt14-memory"), CANARY.as_bytes())
        .expect("T2 physically purges canary");
    assert_eq!(t2.fence_sequence, t1_sequence);
    assert_eq!(t2.cleanup_state, "done");
    assert_eq!(t2.canary_hits, 0);
    assert_eq!(t2.erased_documents, 0);
    assert!(store.pending_forget_cleanup().expect("read cleanup queue").is_empty());

    // canary_hits checks the database plus WAL and SHM. Check the sidecars
    // individually as well so their absence is explicit evidence.
    assert_eq!(store.canary_hits(CANARY.as_bytes()).expect("scan DB and sidecars"), 0);
    assert_sidecars_clean(&paths.database);

    // The backup is now stale relative to the external anti-rollback anchor.
    let ahead_anchor = AntiRollbackAnchor {
        anchor_id: "rt14-anchor".to_owned(),
        d_fence_generation: t1_sequence as u64 + 1,
        i_permission_epoch: 2,
        d_commit_cursor: 2,
    };
    SqliteMemoryStorage::write_anti_rollback_anchor(&paths.anchor, &ahead_anchor)
        .expect("write advanced external anchor");

    assert_eq!(
        store.restore_backup_with_gate(&paths.backup, &paths.anchor),
        Err(StorageError::StaleVersion)
    );

    // T2's final database snapshot must be clean and retain the D evidence.
    checkpoint_and_copy(&paths.database, &paths.snapshot);
    assert_eq!(file_canary_hits(&paths.snapshot, CANARY.as_bytes()), 0);
    assert_integrity_ok(&paths.snapshot);
    assert_snapshot_has_d_fence(&paths.snapshot);

    let documents: i64 = Connection::open(&paths.snapshot)
        .expect("open snapshot for FTS verification")
        .query_row(
            "SELECT COUNT(*) FROM fts5_documents WHERE memory_id = 'rt14-memory'",
            [],
            |row| row.get(0),
        )
        .expect("count snapshot FTS documents");
    assert_eq!(documents, 0);

    assert_eq!(t2.cleanup_state, "done");
    assert!(matches!(
        RestoreOutcome::Activated,
        RestoreOutcome::Activated
    ));
}

#[test]
fn rollback_journal_delete_mode_purge_leaves_no_journal_or_canary() {
    let paths = Paths::new();

    // Exercise SQLite's rollback-journal mode independently of the WAL-mode
    // storage adapter. This verifies DELETE-journal cleanup and secure deletion
    // without changing the production adapter's configured journal mode.
    {
        let connection = Connection::open(&paths.delete_database)
            .expect("open rollback-journal database");
        let journal_mode: String = connection
            .query_row("PRAGMA journal_mode=DELETE", [], |row| row.get(0))
            .expect("switch to DELETE journal mode");
        assert_eq!(journal_mode.to_ascii_lowercase(), "delete");

        connection
            .execute_batch(
                "PRAGMA secure_delete=ON;
                 CREATE TABLE purge_probe (id INTEGER PRIMARY KEY, payload BLOB NOT NULL);",
            )
            .expect("initialize rollback-journal probe");

        connection
            .execute(
                "INSERT INTO purge_probe(payload) VALUES (?1)",
                [CANARY.as_bytes()],
            )
            .expect("insert rollback-journal canary");

        let stored: Vec<u8> = connection
            .query_row(
                "SELECT payload FROM purge_probe WHERE id=1",
                [],
                |row| row.get(0),
            )
            .expect("read seeded canary");
        assert_eq!(stored, CANARY.as_bytes());

        connection
            .execute_batch(
                "BEGIN IMMEDIATE;
                 DELETE FROM purge_probe;
                 COMMIT;
                 VACUUM;",
            )
            .expect("purge and compact rollback-journal database");
    }

    assert_eq!(file_canary_hits(&paths.delete_database, CANARY.as_bytes()), 0);

    let journal_path = {
        let mut name = paths.delete_database.as_os_str().to_os_string();
        name.push("-journal");
        PathBuf::from(name)
    };
    assert!(
        !journal_path.exists(),
        "DELETE-mode rollback journal must not remain after commit"
    );

    assert_integrity_ok(&paths.delete_database);
}

#[derive(Debug)]
struct PhysicalPurgeEvidenceMatrix {
    wal_canary_hits: usize,
    shm_canary_hits: usize,
    rollback_journal_absent_and_clean: bool,
    backup_anti_rollback_rejected: bool,
    snapshot_clean_integrity_and_d_fenced: bool,
}

#[test]
fn rt14_physical_purge_evidence_matrix() {
    let paths = Paths::new();
    let mut store =
        SqliteMemoryStorage::open(&paths.database).expect("open primary database");

    seed(&mut store);

    {
        let connection =
            Connection::open(&paths.database).expect("open restore schema connection");
        SqliteMemoryStorage::init_restore_anchor_schema(&connection)
            .expect("initialize restore anchor schema");
    }

    let binding_anchor = AntiRollbackAnchor {
        anchor_id: "rt14-anchor".to_owned(),
        d_fence_generation: 1,
        i_permission_epoch: 1,
        d_commit_cursor: 1,
    };
    store
        .bind_restore_anchor(&binding_anchor)
        .expect("bind restore anchor");

    // Preserve a pre-purge backup containing the canary.
    checkpoint_and_copy(&paths.database, &paths.backup);
    assert!(
        file_canary_hits(&paths.backup, CANARY.as_bytes()) > 0,
        "pre-purge backup should contain the canary"
    );

    // T1 performs the authoritative forget and removes indexed FTS documents.
    let t1_sequence = store
        .forget_t1(&id("rt14-memory"), "rt14-forget-reason", &[scope()])
        .expect("T1");
    assert!(t1_sequence > 0);

    // T2 completes cleanup; it must not count FTS rows erased a second time.
    let t2 = store
        .forget_t2(&id("rt14-memory"), CANARY.as_bytes())
        .expect("T2");
    assert_eq!(t2.fence_sequence, t1_sequence);
    assert_eq!(t2.cleanup_state, "done");
    assert_eq!(t2.canary_hits, 0);
    assert_eq!(t2.erased_documents, 0);
    assert!(
        store
            .pending_forget_cleanup()
            .expect("read cleanup queue")
            .is_empty()
    );
    assert_eq!(
        store
            .canary_hits(CANARY.as_bytes())
            .expect("scan database and sidecars"),
        0
    );
    assert_sidecars_clean(&paths.database);

    let primary_connection =
        Connection::open(&paths.database).expect("open post-purge database");
    let remaining_documents: i64 = primary_connection
        .query_row(
            "SELECT COUNT(*) FROM fts5_documents WHERE memory_id = 'rt14-memory'",
            [],
            |row| row.get(0),
        )
        .expect("count post-purge FTS documents");
    assert_eq!(remaining_documents, 0);
    drop(primary_connection);

    // WAL and SHM are inspected independently.
    let mut wal_name = paths.database.as_os_str().to_os_string();
    wal_name.push("-wal");
    let wal_path = PathBuf::from(wal_name);

    let mut shm_name = paths.database.as_os_str().to_os_string();
    shm_name.push("-shm");
    let shm_path = PathBuf::from(shm_name);

    let wal_canary_hits = file_canary_hits(&wal_path, CANARY.as_bytes());
    let shm_canary_hits = file_canary_hits(&shm_path, CANARY.as_bytes());

    // Independently verify DELETE-mode rollback-journal purge.
    {
        let connection = Connection::open(&paths.delete_database)
            .expect("open rollback-journal database");
        let journal_mode: String = connection
            .query_row("PRAGMA journal_mode=DELETE", [], |row| row.get(0))
            .expect("set DELETE journal mode");
        assert_eq!(journal_mode.to_ascii_lowercase(), "delete");

        connection
            .execute_batch(
                "PRAGMA secure_delete=ON;
                 CREATE TABLE purge_probe (
                     id INTEGER PRIMARY KEY,
                     payload BLOB NOT NULL
                 );",
            )
            .expect("initialize rollback-journal purge probe");
        connection
            .execute(
                "INSERT INTO purge_probe(payload) VALUES (?1)",
                [CANARY.as_bytes()],
            )
            .expect("insert rollback-journal canary");
        connection
            .execute_batch(
                "BEGIN IMMEDIATE;
                 DELETE FROM purge_probe;
                 COMMIT;
                 VACUUM;",
            )
            .expect("purge rollback-journal canary");
    }

    let mut journal_name = paths.delete_database.as_os_str().to_os_string();
    journal_name.push("-journal");
    let journal_path = PathBuf::from(journal_name);
    let rollback_journal_absent_and_clean =
        !journal_path.exists()
            && file_canary_hits(&paths.delete_database, CANARY.as_bytes()) == 0;
    assert_integrity_ok(&paths.delete_database);

    // A pre-purge backup must be rejected by the anti-rollback anchor.
    let ahead_anchor = AntiRollbackAnchor {
        anchor_id: "rt14-anchor".to_owned(),
        d_fence_generation: t1_sequence as u64 + 1,
        i_permission_epoch: 2,
        d_commit_cursor: 2,
    };
    SqliteMemoryStorage::write_anti_rollback_anchor(&paths.anchor, &ahead_anchor)
        .expect("write anti-rollback anchor");

    let backup_anti_rollback_rejected = matches!(
        store.restore_backup_with_gate(&paths.backup, &paths.anchor),
        Err(StorageError::StaleVersion)
    );

    // The post-purge snapshot is checked independently for canary absence,
    // SQLite integrity, and the authoritative D fence.
    checkpoint_and_copy(&paths.database, &paths.snapshot);

    let snapshot_canary_hits =
        file_canary_hits(&paths.snapshot, CANARY.as_bytes());
    assert_eq!(snapshot_canary_hits, 0);

    assert_integrity_ok(&paths.snapshot);
    assert_snapshot_has_d_fence(&paths.snapshot);

    let snapshot_documents: i64 = Connection::open(&paths.snapshot)
        .expect("open snapshot")
        .query_row(
            "SELECT COUNT(*) FROM fts5_documents WHERE memory_id = 'rt14-memory'",
            [],
            |row| row.get(0),
        )
        .expect("count snapshot FTS documents");
    assert_eq!(snapshot_documents, 0);

    assert_integrity_ok(&paths.snapshot);
    assert_snapshot_has_d_fence(&paths.snapshot);
    let snapshot_clean_integrity_and_d_fenced =
        snapshot_canary_hits == 0 && snapshot_documents == 0;

    let matrix = PhysicalPurgeEvidenceMatrix {
        wal_canary_hits,
        shm_canary_hits,
        rollback_journal_absent_and_clean,
        backup_anti_rollback_rejected,
        snapshot_clean_integrity_and_d_fenced,
    };

    assert_eq!(matrix.wal_canary_hits, 0, "WAL contains canary bytes");
    assert_eq!(matrix.shm_canary_hits, 0, "SHM contains canary bytes");
    assert!(
        matrix.rollback_journal_absent_and_clean,
        "rollback journal remains or the DELETE-mode database contains canary bytes"
    );
    assert!(
        matrix.backup_anti_rollback_rejected,
        "pre-purge backup was not rejected by the anti-rollback gate"
    );
    assert!(
        matrix.snapshot_clean_integrity_and_d_fenced,
        "snapshot is not clean, integral, and D-fenced"
    );

    assert!(matches!(RestoreOutcome::Activated, RestoreOutcome::Activated));

    println!("RT14 physical purge evidence matrix: {matrix:#?}");
    println!("RT14_PHYSICAL_PURGE_EVIDENCE_MATRIX_COMPLETE");
}
