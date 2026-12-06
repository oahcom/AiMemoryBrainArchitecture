use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::{CommitRequest, MemoryStorage, StorageError};
use memory_storage_sqlite::{
    AntiRollbackAnchor, CanonicalFenceTargetKind, RestoreOutcome, SqliteMemoryStorage,
};
use rusqlite::Connection;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

static NEXT: AtomicU64 = AtomicU64::new(0);

const CANARY: &[u8] = b"SC13-LIVE-ONLY-CANARY-9f6a3b21";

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

fn memory() -> Memory {
    Memory {
        memory_id: id("m1"),
        memory_kind: "knowledge".into(),
        scope_refs: vec![scope()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Candidate,
        retention_class: "default".into(),
        sensitivity: "normal".into(),
        created_at: "now".into(),
        updated_at: "now".into(),
    }
}

fn version() -> MemoryVersion {
    MemoryVersion {
        memory_version_id: id("v1"),
        memory_id: id("m1"),
        version_number: 1,
        parent_version_id: None,
        created_at: "now".into(),
        author_kind: "test".into(),
        change_reason: "create".into(),
        claims: vec![],
        entity_refs: vec![],
        relation_refs: vec![],
        source_refs: vec![],
        provenance_refs: vec![],
        content_digest: "digest-v1".into(),
        schema_version: "1".into(),
    }
}

fn path(label: &str) -> PathBuf {
    std::env::temp_dir().join(format!(
        "sc13-{label}-{}-{}.sqlite",
        std::process::id(),
        NEXT.fetch_add(1, Ordering::SeqCst)
    ))
}

fn anchor_file(label: &str) -> PathBuf {
    std::env::temp_dir().join(format!(
        "sc13-{label}-{}-{}.anchor",
        std::process::id(),
        NEXT.fetch_add(1, Ordering::SeqCst)
    ))
}

fn open_store(db: &Path) -> SqliteMemoryStorage {
    {
        let connection = Connection::open(db).unwrap();
        SqliteMemoryStorage::init_restore_anchor_schema(&connection).unwrap();
    }
    SqliteMemoryStorage::open(db).unwrap()
}

fn cleanup(path: &Path) {
    let _ = std::fs::remove_file(path);
    let _ = std::fs::remove_file(format!("{}-wal", path.display()));
    let _ = std::fs::remove_file(format!("{}-shm", path.display()));
}

fn copy_closed(source: &Path, destination: &Path) {
    std::fs::copy(source, destination).unwrap();
    let _ = std::fs::remove_file(format!("{}-wal", destination.display()));
    let _ = std::fs::remove_file(format!("{}-shm", destination.display()));
}

fn commit_one(store: &mut SqliteMemoryStorage) {
    store.create_memory(memory(), &[scope()]).unwrap();
    store
        .commit_version(
            CommitRequest {
                memory_id: id("m1"),
                expected_current_version: None,
                new_version: version(),
                idempotency_key: "op-v1".into(),
                request_digest: "request-v1".into(),
            },
            &[scope()],
        )
        .unwrap();
}

fn initial_anchor() -> AntiRollbackAnchor {
    AntiRollbackAnchor {
        anchor_id: "anchor-1".into(),
        d_fence_generation: 1,
        i_permission_epoch: 1,
        d_commit_cursor: 1,
    }
}

fn current_anchor() -> AntiRollbackAnchor {
    AntiRollbackAnchor {
        anchor_id: "anchor-1".into(),
        d_fence_generation: 1,
        i_permission_epoch: 1,
        d_commit_cursor: 1,
    }
}

fn apply_fence(db: &Path) {
    let auth_conn = rusqlite::Connection::open(db).unwrap();
    memory_storage_sqlite::authority::DAuthorityPort::advance_fence_for_target(
        &memory_storage_sqlite::authority::SqliteDAuthority,
        &auth_conn,
        &memory_storage_sqlite::authority::AdvanceFenceRequest {
            target_kind: CanonicalFenceTargetKind::Memory,
            target_id: id("m1"),
            memory_id: id("m1"),
            reason_digest: "forget-reason".into(),
        },
    )
    .unwrap();
}

fn setup_current_database(db: &Path) {
    let mut store = open_store(db);
    commit_one(&mut store);
    store.bind_restore_anchor(&initial_anchor()).unwrap();
    apply_fence(db);
    store.bind_restore_anchor(&current_anchor()).unwrap();
}

fn assert_no_restore_artifacts(db: &Path) {
    let file_name = db.file_name().unwrap().to_string_lossy().to_string();
    let prefix = format!("{file_name}-restore-");

    for entry in std::fs::read_dir(db.parent().unwrap()).unwrap() {
        let entry = entry.unwrap();
        let name = entry.file_name().to_string_lossy().to_string();
        assert!(
            !name.starts_with(&prefix),
            "restore artifact remains: {name}"
        );
    }
}

fn plant_live_canary(db: &Path) {
    let connection = Connection::open(db).unwrap();
    connection
        .execute_batch("CREATE TABLE sc13_live_only_canary (value BLOB NOT NULL);")
        .unwrap();
    connection
        .execute(
            "INSERT INTO sc13_live_only_canary(value) VALUES (?1)",
            [CANARY],
        )
        .unwrap();
}

fn raise_live_authority(db: &Path, dimension: &str, value: i64) {
    let connection = Connection::open(db).unwrap();
    match dimension {
        "d_generation" => {
            connection
                .execute(
                    "UPDATE canonical_authority_watermarks
                     SET max_d_fence_generation=?1 WHERE singleton=1",
                    [value],
                )
                .unwrap();
        }
        "d_cursor" => {
            connection
                .execute(
                    "UPDATE canonical_commit_authority
                     SET max_d_commit_cursor=?1 WHERE singleton=1",
                    [value],
                )
                .unwrap();
        }
        "i_epoch" => {
            connection
                .execute(
                    "UPDATE canonical_authority_watermarks
                     SET max_i_permission_epoch=?1 WHERE singleton=1",
                    [value],
                )
                .unwrap();
        }
        _ => panic!("unknown authority dimension"),
    }
}

#[test]
fn pre_fence_backup_cannot_resurrect_forgotten_data() {
    let db = path("live");
    let backup = path("backup");
    let anchor_path = anchor_file("current");

    {
        let mut store = open_store(&db);
        commit_one(&mut store);
        store.bind_restore_anchor(&initial_anchor()).unwrap();
    }

    copy_closed(&db, &backup);

    let mut store = open_store(&db);
    apply_fence(&db);
    store.bind_restore_anchor(&current_anchor()).unwrap();
    SqliteMemoryStorage::write_anti_rollback_anchor(&anchor_path, &current_anchor()).unwrap();

    let watermarks_before = store.canonical_authority_watermarks().unwrap();

    assert_eq!(
        store.restore_backup_with_gate(&backup, &anchor_path),
        Err(StorageError::StaleVersion)
    );
    assert_eq!(
        store.canonical_authority_watermarks().unwrap(),
        watermarks_before
    );
    assert!(store.read_current(&id("m1"), &[scope()]).unwrap().is_none());

    drop(store);
    cleanup(&db);
    cleanup(&backup);
    cleanup(&anchor_path);
}

#[test]
fn restore_rejects_missing_or_foreign_anchor() {
    let db = path("bound-candidate");
    let unbound_db = path("unbound-candidate");
    let backup = path("bound-backup");
    let unbound_backup = path("unbound-backup");
    let missing = anchor_file("missing");
    let foreign = anchor_file("foreign");

    {
        let mut store = open_store(&db);
        commit_one(&mut store);
        store.bind_restore_anchor(&initial_anchor()).unwrap();
    }
    copy_closed(&db, &backup);

    {
        let mut store = open_store(&unbound_db);
        commit_one(&mut store);
    }
    copy_closed(&unbound_db, &unbound_backup);

    let mut live = open_store(&db);

    assert_eq!(
        live.restore_backup_with_gate(&backup, &missing),
        Err(StorageError::InvalidSchema)
    );

    let foreign_anchor = AntiRollbackAnchor {
        anchor_id: "different-anchor".into(),
        ..initial_anchor()
    };
    SqliteMemoryStorage::write_anti_rollback_anchor(&foreign, &foreign_anchor).unwrap();

    assert_eq!(
        live.restore_backup_with_gate(&backup, &foreign),
        Err(StorageError::InvalidSchema)
    );

    assert_eq!(
        live.restore_backup_with_gate(&unbound_backup, &foreign),
        Err(StorageError::InvalidSchema)
    );

    drop(live);
    cleanup(&db);
    cleanup(&unbound_db);
    cleanup(&backup);
    cleanup(&unbound_backup);
    cleanup(&missing);
    cleanup(&foreign);
}

#[test]
fn restore_of_matching_backup_activates_and_preserves_watermarks() {
    let db = path("live-match");
    let backup = path("backup-current");
    let anchor_path = anchor_file("matching");

    setup_current_database(&db);
    copy_closed(&db, &backup);
    SqliteMemoryStorage::write_anti_rollback_anchor(&anchor_path, &current_anchor()).unwrap();

    let mut live = open_store(&db);
    assert_eq!(
        live.restore_backup_with_gate(&backup, &anchor_path),
        Ok(RestoreOutcome::Activated)
    );

    let watermarks = live.canonical_authority_watermarks().unwrap();
    assert_eq!(watermarks.max_d_fence_generation, 1);
    assert_eq!(watermarks.max_i_permission_epoch, 1);
    assert_eq!(
        live.restore_anchor_binding().unwrap().unwrap().anchor_id,
        "anchor-1"
    );
    assert!(live.read_current(&id("m1"), &[scope()]).unwrap().is_none());

    drop(live);
    cleanup(&db);
    cleanup(&backup);
    cleanup(&anchor_path);
}

#[test]
fn rejected_restore_leaves_live_database_unchanged() {
    let db = path("live-rejected");
    let backup = path("backup-rejected");
    let anchor_path = anchor_file("rejected");

    {
        let mut store = open_store(&db);
        commit_one(&mut store);
        store.bind_restore_anchor(&initial_anchor()).unwrap();
    }
    copy_closed(&db, &backup);

    let mut live = open_store(&db);
    apply_fence(&db);
    live.bind_restore_anchor(&current_anchor()).unwrap();
    SqliteMemoryStorage::write_anti_rollback_anchor(&anchor_path, &current_anchor()).unwrap();

    let watermarks_before = live.canonical_authority_watermarks().unwrap();
    let binding_before = live.restore_anchor_binding().unwrap();
    let visible_before = live.read_current(&id("m1"), &[scope()]).unwrap();

    assert_eq!(
        live.restore_backup_with_gate(&backup, &anchor_path),
        Err(StorageError::StaleVersion)
    );

    assert_eq!(
        live.canonical_authority_watermarks().unwrap(),
        watermarks_before
    );
    assert_eq!(live.restore_anchor_binding().unwrap(), binding_before);
    assert_eq!(
        live.read_current(&id("m1"), &[scope()]).unwrap(),
        visible_before
    );

    drop(live);
    cleanup(&db);
    cleanup(&backup);
    cleanup(&anchor_path);
}

#[test]
fn same_anchor_id_with_stale_d_commit_cursor_is_rejected() {
    let db = path("stale-anchor-cursor-live");
    let candidate = path("stale-anchor-cursor-candidate");
    let backup = path("stale-anchor-cursor-backup");
    let anchor_path = anchor_file("stale-anchor-cursor");

    setup_current_database(&candidate);
    copy_closed(&candidate, &backup);
    setup_current_database(&db);

    let anchor = AntiRollbackAnchor {
        d_commit_cursor: 2,
        ..current_anchor()
    };
    SqliteMemoryStorage::write_anti_rollback_anchor(&anchor_path, &anchor).unwrap();

    let before = std::fs::read(&db).unwrap();
    let mut live = open_store(&db);

    assert_eq!(
        live.restore_backup_with_gate(&backup, &anchor_path),
        Err(StorageError::StaleVersion)
    );
    assert_eq!(std::fs::read(&db).unwrap(), before);

    drop(live);
    cleanup(&db);
    cleanup(&candidate);
    cleanup(&backup);
    cleanup(&anchor_path);
}

#[test]
fn d_fence_generation_regression_is_rejected() {
    let db = path("generation-regression-live");
    let candidate = path("generation-regression-candidate");
    let backup = path("generation-regression-backup");
    let anchor_path = anchor_file("generation-regression");

    setup_current_database(&candidate);
    copy_closed(&candidate, &backup);
    setup_current_database(&db);
    raise_live_authority(&db, "d_generation", 2);

    SqliteMemoryStorage::write_anti_rollback_anchor(&anchor_path, &current_anchor()).unwrap();
    let mut live = open_store(&db);

    assert_eq!(
        live.restore_backup_with_gate(&backup, &anchor_path),
        Err(StorageError::StaleVersion)
    );
    assert_eq!(
        live.canonical_authority_watermarks()
            .unwrap()
            .max_d_fence_generation,
        2
    );

    drop(live);
    cleanup(&db);
    cleanup(&candidate);
    cleanup(&backup);
    cleanup(&anchor_path);
}

#[test]
fn d_commit_cursor_regression_is_rejected() {
    let db = path("cursor-regression-live");
    let candidate = path("cursor-regression-candidate");
    let backup = path("cursor-regression-backup");
    let anchor_path = anchor_file("cursor-regression");

    setup_current_database(&candidate);
    copy_closed(&candidate, &backup);
    setup_current_database(&db);
    raise_live_authority(&db, "d_cursor", 2);

    SqliteMemoryStorage::write_anti_rollback_anchor(&anchor_path, &current_anchor()).unwrap();
    let mut live = open_store(&db);

    assert_eq!(
        live.restore_backup_with_gate(&backup, &anchor_path),
        Err(StorageError::StaleVersion)
    );
    assert_eq!(live.canonical_commit_cursor().unwrap(), 2);

    drop(live);
    cleanup(&db);
    cleanup(&candidate);
    cleanup(&backup);
    cleanup(&anchor_path);
}

#[test]
fn i_permission_epoch_regression_is_rejected() {
    let db = path("epoch-regression-live");
    let candidate = path("epoch-regression-candidate");
    let backup = path("epoch-regression-backup");
    let anchor_path = anchor_file("epoch-regression");

    setup_current_database(&candidate);
    copy_closed(&candidate, &backup);
    setup_current_database(&db);
    raise_live_authority(&db, "i_epoch", 2);

    SqliteMemoryStorage::write_anti_rollback_anchor(&anchor_path, &current_anchor()).unwrap();
    let mut live = open_store(&db);

    assert_eq!(
        live.restore_backup_with_gate(&backup, &anchor_path),
        Err(StorageError::StaleVersion)
    );
    assert_eq!(
        live.canonical_authority_watermarks()
            .unwrap()
            .max_i_permission_epoch,
        2
    );

    drop(live);
    cleanup(&db);
    cleanup(&candidate);
    cleanup(&backup);
    cleanup(&anchor_path);
}

#[test]
fn restore_activation_replaces_live_file_and_clears_stale_sidecars() {
    let db = path("activation-file-live");
    let candidate = path("activation-file-candidate");
    let backup = path("activation-file-backup");
    let anchor_path = anchor_file("activation-file");

    setup_current_database(&candidate);
    copy_closed(&candidate, &backup);
    setup_current_database(&db);
    plant_live_canary(&db);

    let mut live = open_store(&db);
    assert!(live.canary_hits(CANARY).unwrap() > 0);

    SqliteMemoryStorage::write_anti_rollback_anchor(&anchor_path, &current_anchor()).unwrap();

    assert_eq!(
        live.restore_backup_with_gate(&backup, &anchor_path),
        Ok(RestoreOutcome::Activated)
    );

    assert_eq!(live.canary_hits(CANARY).unwrap(), 0);
    assert!(live.read_current(&id("m1"), &[scope()]).unwrap().is_none());

    for suffix in ["-wal", "-shm"] {
        let sidecar = PathBuf::from(format!("{}{}", db.display(), suffix));
        if sidecar.exists() {
            let bytes = std::fs::read(sidecar).unwrap();
            assert!(
                !bytes.windows(CANARY.len()).any(|window| window == CANARY),
                "stale sidecar still contains the old live canary"
            );
        }
    }

    drop(live);
    assert_no_restore_artifacts(&db);

    cleanup(&db);
    cleanup(&candidate);
    cleanup(&backup);
    cleanup(&anchor_path);
}

#[test]
fn restore_activation_keeps_path_metadata_and_survives_reopen() {
    let db = path("activation-reopen-live");
    let candidate = path("activation-reopen-candidate");
    let backup = path("activation-reopen-backup");
    let anchor_path = anchor_file("activation-reopen");

    setup_current_database(&candidate);
    copy_closed(&candidate, &backup);
    setup_current_database(&db);
    plant_live_canary(&db);

    SqliteMemoryStorage::write_anti_rollback_anchor(&anchor_path, &current_anchor()).unwrap();

    {
        let mut live = open_store(&db);
        assert!(live.canary_hits(CANARY).unwrap() > 0);
        assert_eq!(
            live.restore_backup_with_gate(&backup, &anchor_path),
            Ok(RestoreOutcome::Activated)
        );
        assert_eq!(live.canary_hits(CANARY).unwrap(), 0);
    }

    // Opening the configured live path simulates a process restart. The
    // restored database must be reachable through that path, not a stage file.
    let restarted = open_store(&db);
    assert_eq!(restarted.canary_hits(CANARY).unwrap(), 0);
    assert!(restarted
        .read_current(&id("m1"), &[scope()])
        .unwrap()
        .is_none());
    assert_eq!(
        restarted
            .restore_anchor_binding()
            .unwrap()
            .unwrap()
            .anchor_id,
        "anchor-1"
    );

    drop(restarted);
    assert_no_restore_artifacts(&db);

    cleanup(&db);
    cleanup(&candidate);
    cleanup(&backup);
    cleanup(&anchor_path);
}

#[test]
fn activation_failure_preserves_original_live_database() {
    let db = path("activation-failure-live");
    let candidate = path("activation-failure-candidate");
    let backup = path("activation-failure-backup");
    let anchor_path = anchor_file("activation-failure");

    setup_current_database(&candidate);
    copy_closed(&candidate, &backup);
    setup_current_database(&db);
    plant_live_canary(&db);

    let foreign_anchor = AntiRollbackAnchor {
        anchor_id: "foreign-anchor".into(),
        ..current_anchor()
    };
    SqliteMemoryStorage::write_anti_rollback_anchor(&anchor_path, &foreign_anchor).unwrap();

    let mut live = open_store(&db);
    let bytes_before = std::fs::read(&db).unwrap();
    let watermarks_before = live.canonical_authority_watermarks().unwrap();
    let binding_before = live.restore_anchor_binding().unwrap();
    let visible_before = live.read_current(&id("m1"), &[scope()]).unwrap();
    let canary_before = live.canary_hits(CANARY).unwrap();
    assert!(canary_before > 0);

    // Deterministic failure injection: staging copy and fsync succeed, then
    // candidate validation rejects the foreign anchor before live activation.
    assert_eq!(
        live.restore_backup_with_gate(&backup, &anchor_path),
        Err(StorageError::InvalidSchema)
    );

    assert_eq!(std::fs::read(&db).unwrap(), bytes_before);
    assert_eq!(
        live.canonical_authority_watermarks().unwrap(),
        watermarks_before
    );
    assert_eq!(live.restore_anchor_binding().unwrap(), binding_before);
    assert_eq!(
        live.read_current(&id("m1"), &[scope()]).unwrap(),
        visible_before
    );
    assert_eq!(live.canary_hits(CANARY).unwrap(), canary_before);

    drop(live);
    assert_no_restore_artifacts(&db);

    cleanup(&db);
    cleanup(&candidate);
    cleanup(&backup);
    cleanup(&anchor_path);
}
