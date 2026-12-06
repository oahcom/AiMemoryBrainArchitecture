use memory_storage::StorageError;
use memory_storage_sqlite::{AnchorAuthKey, AntiRollbackAnchor, SqliteMemoryStorage};
use rusqlite::Connection;
use serde_json::Value;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

const CANARY: &str = "RT14_PHYSICAL_PURGE_CANARY_SECRET";

struct TestPaths {
    root: PathBuf,
}

impl TestPaths {
    fn new() -> Self {
        let nonce = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .expect("system clock")
            .as_nanos();
        let root =
            std::env::temp_dir().join(format!("rt14-anchor-auth-{}-{nonce}", std::process::id()));
        fs::create_dir_all(&root).expect("create test directory");
        Self { root }
    }

    fn path(&self, name: &str) -> PathBuf {
        self.root.join(name)
    }
}

impl Drop for TestPaths {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.root);
    }
}

fn key() -> AnchorAuthKey {
    AnchorAuthKey::new([0x5a; 32]).expect("valid test key")
}

fn wrong_key() -> AnchorAuthKey {
    AnchorAuthKey::new([0xa5; 32]).expect("valid alternate key")
}

fn anchor() -> AntiRollbackAnchor {
    AntiRollbackAnchor {
        anchor_id: "rt14-auth-anchor".into(),
        d_fence_generation: 4,
        i_permission_epoch: 7,
        d_commit_cursor: 11,
    }
}

fn write_authenticated(path: &Path, value: &AntiRollbackAnchor) {
    SqliteMemoryStorage::write_authenticated_anti_rollback_anchor(path, value, &key())
        .expect("write authenticated anchor");
}

fn build_valid_backup(database: &Path, backup: &Path, anchor: &AntiRollbackAnchor) {
    let store = SqliteMemoryStorage::open(database).expect("open candidate database");
    {
        let connection = Connection::open(database).expect("open candidate connection");
        SqliteMemoryStorage::init_restore_anchor_schema(&connection)
            .expect("initialize restore binding schema");
        connection
            .execute(
                "UPDATE canonical_authority_watermarks
                 SET max_d_fence_generation = ?1,
                     max_i_permission_epoch = ?2
                 WHERE singleton = 1",
                rusqlite::params![
                    anchor.d_fence_generation as i64,
                    anchor.i_permission_epoch as i64
                ],
            )
            .expect("set candidate authority watermarks");
        connection
            .execute(
                "UPDATE canonical_commit_authority
                 SET max_d_commit_cursor = ?1 WHERE singleton = 1",
                [anchor.d_commit_cursor as i64],
            )
            .expect("set candidate commit cursor");
        connection
            .execute_batch(
                "CREATE TABLE purge_canary_probe (payload TEXT NOT NULL);
                 INSERT INTO purge_canary_probe(payload) VALUES
                    ('RT14_PHYSICAL_PURGE_CANARY_SECRET');
                 PRAGMA wal_checkpoint(TRUNCATE);",
            )
            .expect("insert backup canary and checkpoint");
    }

    let mut binding_store = store;
    binding_store
        .bind_restore_anchor(anchor)
        .expect("bind candidate restore anchor");
    drop(binding_store);

    let connection = Connection::open(database).expect("open checkpointed candidate");
    connection
        .execute_batch("PRAGMA wal_checkpoint(TRUNCATE);")
        .expect("checkpoint candidate database");
    drop(connection);

    fs::copy(database, backup).expect("copy candidate backup");
}

#[test]
fn t09_authenticated_anchor_round_trip_validation_and_restore() {
    let paths = TestPaths::new();
    let database = paths.path("candidate.sqlite");
    let backup = paths.path("backup.sqlite");
    let live = paths.path("live.sqlite");
    let anchor_path = paths.path("anchor.json");
    let expected = anchor();

    build_valid_backup(&database, &backup, &expected);
    write_authenticated(&anchor_path, &expected);

    assert_eq!(
        SqliteMemoryStorage::read_authenticated_anti_rollback_anchor(&anchor_path, &key())
            .expect("authenticated read"),
        expected
    );

    let binding =
        SqliteMemoryStorage::validate_restore_candidate_with_key(&backup, &anchor_path, &key())
            .expect("authenticated candidate validation");
    assert_eq!(binding.anchor_id, expected.anchor_id);
    assert_eq!(binding.d_fence_generation, expected.d_fence_generation);

    let mut target = SqliteMemoryStorage::open(&live).expect("open live restore target");
    assert_eq!(
        target
            .restore_backup_with_authenticated_gate(&backup, &anchor_path, &key())
            .expect("authenticated restore"),
        memory_storage_sqlite::RestoreOutcome::Activated
    );
}

#[test]
fn t10_tampered_envelope_fields_are_rejected() {
    let paths = TestPaths::new();
    let anchor_path = paths.path("anchor.json");
    write_authenticated(&anchor_path, &anchor());

    let bytes = fs::read(&anchor_path).expect("read envelope");
    let mut value: Value = serde_json::from_slice(&bytes).expect("decode envelope");
    value["anchor"]["d_fence_generation"] = Value::from(999u64);
    fs::write(&anchor_path, serde_json::to_vec(&value).unwrap()).unwrap();

    assert_eq!(
        SqliteMemoryStorage::read_authenticated_anti_rollback_anchor(&anchor_path, &key()),
        Err(StorageError::PermissionDenied)
    );
}

#[test]
fn t11_missing_mac_and_bare_json_are_rejected() {
    let paths = TestPaths::new();
    let anchor_path = paths.path("anchor.json");

    write_authenticated(&anchor_path, &anchor());
    let bytes = fs::read(&anchor_path).unwrap();
    let mut value: Value = serde_json::from_slice(&bytes).unwrap();
    value.as_object_mut().unwrap().remove("mac");
    fs::write(&anchor_path, serde_json::to_vec(&value).unwrap()).unwrap();

    assert_eq!(
        SqliteMemoryStorage::read_authenticated_anti_rollback_anchor(&anchor_path, &key()),
        Err(StorageError::PermissionDenied)
    );

    let bare = paths.path("bare.json");
    fs::write(&bare, serde_json::to_vec(&anchor()).unwrap()).unwrap();
    assert_eq!(
        SqliteMemoryStorage::read_authenticated_anti_rollback_anchor(&bare, &key()),
        Err(StorageError::PermissionDenied)
    );
}

#[test]
fn t12_wrong_key_and_zero_key_are_rejected() {
    let paths = TestPaths::new();
    let anchor_path = paths.path("anchor.json");
    write_authenticated(&anchor_path, &anchor());

    assert_eq!(
        SqliteMemoryStorage::read_authenticated_anti_rollback_anchor(&anchor_path, &wrong_key()),
        Err(StorageError::PermissionDenied)
    );

    assert!(matches!(
        AnchorAuthKey::new([0; 32]),
        Err(StorageError::InvalidSchema)
    ));
}

#[test]
fn t13_legacy_unauthenticated_apis_fail_closed() {
    let paths = TestPaths::new();
    let anchor_path = paths.path("legacy.json");
    let backup = paths.path("legacy-backup.sqlite");
    let value = anchor();

    assert_eq!(
        SqliteMemoryStorage::write_anti_rollback_anchor(&anchor_path, &value),
        Err(StorageError::PermissionDenied)
    );
    assert_eq!(
        SqliteMemoryStorage::read_anti_rollback_anchor(&anchor_path),
        Err(StorageError::PermissionDenied)
    );
    assert_eq!(
        SqliteMemoryStorage::validate_restore_candidate(&backup, &anchor_path),
        Err(StorageError::PermissionDenied)
    );

    let live = paths.path("legacy-live.sqlite");
    let mut target = SqliteMemoryStorage::open(&live).expect("open live database");
    assert_eq!(
        target.restore_backup_with_gate(&backup, &anchor_path),
        Err(StorageError::PermissionDenied)
    );
}

#[test]
fn t14_same_path_anchor_updates_are_monotonic_and_identity_bound() {
    let paths = TestPaths::new();
    let anchor_path = paths.path("monotonic.json");
    let initial = anchor();
    write_authenticated(&anchor_path, &initial);

    for regressed in [
        AntiRollbackAnchor {
            d_fence_generation: initial.d_fence_generation - 1,
            ..initial.clone()
        },
        AntiRollbackAnchor {
            i_permission_epoch: initial.i_permission_epoch - 1,
            ..initial.clone()
        },
        AntiRollbackAnchor {
            d_commit_cursor: initial.d_commit_cursor - 1,
            ..initial.clone()
        },
    ] {
        assert_eq!(
            SqliteMemoryStorage::write_authenticated_anti_rollback_anchor(
                &anchor_path,
                &regressed,
                &key()
            ),
            Err(StorageError::StaleVersion)
        );
    }

    let other_identity = AntiRollbackAnchor {
        anchor_id: "different-anchor".into(),
        ..initial.clone()
    };
    assert_eq!(
        SqliteMemoryStorage::write_authenticated_anti_rollback_anchor(
            &anchor_path,
            &other_identity,
            &key()
        ),
        Err(StorageError::IdempotencyConflict)
    );

    let advanced = AntiRollbackAnchor {
        d_fence_generation: initial.d_fence_generation + 1,
        i_permission_epoch: initial.i_permission_epoch + 1,
        d_commit_cursor: initial.d_commit_cursor + 1,
        ..initial.clone()
    };
    write_authenticated(&anchor_path, &advanced);
    assert_eq!(
        SqliteMemoryStorage::read_authenticated_anti_rollback_anchor(&anchor_path, &key()).unwrap(),
        advanced
    );
}

#[test]
fn t16_t18_restore_gate_does_not_purge_backup_and_physical_purge_removes_files() {
    let paths = TestPaths::new();
    let database = paths.path("candidate.sqlite");
    let backup = paths.path("backup.sqlite");
    let live = paths.path("live.sqlite");
    let anchor_path = paths.path("anchor.json");
    let expected = anchor();

    build_valid_backup(&database, &backup, &expected);
    write_authenticated(&anchor_path, &expected);

    // A wrong key blocks Restore. The original backup must remain untouched.
    let mut target = SqliteMemoryStorage::open(&live).expect("open live target");
    assert_eq!(
        target.restore_backup_with_authenticated_gate(&backup, &anchor_path, &wrong_key()),
        Err(StorageError::PermissionDenied)
    );
    let original = fs::read(&backup).expect("read rejected backup");
    assert!(
        original
            .windows(CANARY.len())
            .any(|window| window == CANARY.as_bytes()),
        "Restore rejection must not be confused with physical backup erasure"
    );

    let mut sidecar_paths = Vec::new();
    for suffix in ["-wal", "-shm", "-journal"] {
        let mut name = backup.as_os_str().to_os_string();
        name.push(suffix);
        let sidecar = PathBuf::from(name);
        fs::write(&sidecar, format!("{CANARY}-{suffix}")).expect("create sidecar canary");
        sidecar_paths.push(sidecar);
    }

    let receipt = SqliteMemoryStorage::physically_purge_backup_file(&backup)
        .expect("physically purge backup and sidecars");

    assert!(receipt.original_file_size > 0);
    assert_eq!(receipt.overwritten_bytes, receipt.original_file_size);
    assert!(receipt.primary_file_removed);
    assert!(receipt.wal_removed);
    assert!(receipt.shm_removed);
    assert!(receipt.journal_removed);
    assert!(!backup.exists());
    assert!(sidecar_paths.iter().all(|path| !path.exists()));
}
