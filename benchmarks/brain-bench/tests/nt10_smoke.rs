//! NT-10 smoke coverage: invariants only, no latency assertions.
//!
//! The nine-scenario catalogue lives in `benches/nt10.rs`. That bench is a
//! calibration harness (100 samples per scenario, `harness = false`); it is the
//! wrong place to assert correctness. This target re-runs the same scenarios
//! with tiny parameters and asserts only behavioural invariants, so
//! `cargo test --workspace --all-targets` can observe NT-10 in CI.
//!
//! Deliberately excluded here:
//! - T1 online Forget latency (`nt10/t1_online_forget_latency`): latency is a
//!   calibration concern, asserted in CI it becomes a machine-dependent gate.
//! - T2 physical cleanup latency: no production cleanup scheduler/receipt.
//! - Power-loss/crash recovery: no crash-injection harness.
//!
//! Determinism: every fixture id derives from `SEED` plus a literal suffix.
//! There is no RNG, no clock read and no sleep/poll in this file.
//!
//! Naming contract: every case is prefixed `rt_20_`. `scripts/ci/rt_gates.json`
//! names this file as RT-20 evidence, and `check_rt_gates.py --run` proves the
//! gate from the `test rt_20_* ... ok` lines libtest prints.

use std::fs;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Barrier};

use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::StorageError;
use memory_storage_sqlite::SqliteMemoryStorage;
use memory_store::{MemoryStore, MemoryStoreError, RevisionWrite};

/// Fixed seed for fixture identities. Not a tunable: changing it only renames
/// fixtures, never changes an assertion.
const SEED: &str = "nt10-smoke";

const FIXED_TIMESTAMP: &str = "2026-12-01T00:00:00Z";

const FIXED_DIGEST: &str =
    "sha256:ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad";

/// Readers in the concurrent Forget+Read smoke. 3 keeps the race short without
/// turning the target into a soak test.
const CONCURRENT_READS: usize = 3;

/// Foreign scopes in the oversized-scope smoke. Large enough to dwarf the
/// owner's single scope, small enough to stay cheap.
const FOREIGN_SCOPE_COUNT: usize = 256;

/// Rows written before the WAL checkpoint smoke.
const WAL_FIXTURE_COUNT: usize = 32;

// -----------------------------------------------------------------------------
// Temporary database
// -----------------------------------------------------------------------------

struct TempDb {
    path: PathBuf,
}

impl TempDb {
    fn new(label: &str) -> Self {
        let path =
            std::env::temp_dir().join(format!("aimb-{SEED}-{}-{label}.sqlite", std::process::id()));

        Self { path }
    }

    fn open(&self) -> SqliteMemoryStorage {
        SqliteMemoryStorage::open(&self.path).expect("open smoke database")
    }

    fn store(&self) -> MemoryStore<SqliteMemoryStorage> {
        MemoryStore::new(self.open())
    }

    /// Size of `<db>-wal` in bytes; 0 when the sidecar is absent.
    fn wal_len(&self) -> u64 {
        sidecar(&self.path, "-wal")
            .metadata()
            .map(|meta| meta.len())
            .unwrap_or(0)
    }
}

impl Drop for TempDb {
    fn drop(&mut self) {
        let _ = fs::remove_file(&self.path);
        let _ = fs::remove_file(sidecar(&self.path, "-wal"));
        let _ = fs::remove_file(sidecar(&self.path, "-shm"));
    }
}

fn sidecar(path: &Path, suffix: &str) -> PathBuf {
    let mut name = path.as_os_str().to_os_string();
    name.push(suffix);
    PathBuf::from(name)
}

// -----------------------------------------------------------------------------
// Fixtures
// -----------------------------------------------------------------------------

fn scope_for(tenant: &str) -> ScopeRef {
    ScopeRef {
        scope_id: OpaqueId::new(format!("scope-{tenant}")).expect("valid scope id"),
        scope_kind: ScopeKind::User,
        namespace_key: tenant.to_owned(),
    }
}

fn fixture_id(name: &str) -> OpaqueId {
    OpaqueId::new(format!("{SEED}-{name}")).expect("valid fixture id")
}

/// A complete v1 revision, byte-identical on every call so an idempotent
/// replay is genuinely the same intent.
fn revision_v1(memory_id: &OpaqueId) -> RevisionWrite {
    RevisionWrite {
        memory_id: memory_id.clone(),
        expected_current_version: None,
        revision: MemoryVersion {
            memory_version_id: OpaqueId::new(format!("version-{}", memory_id.as_str()))
                .expect("valid version id"),
            memory_id: memory_id.clone(),
            version_number: 1,
            parent_version_id: None,
            created_at: FIXED_TIMESTAMP.to_owned(),
            author_kind: "smoke".to_owned(),
            change_reason: "initial".to_owned(),
            claims: Vec::new(),
            entity_refs: Vec::new(),
            relation_refs: Vec::new(),
            source_refs: Vec::new(),
            provenance_refs: Vec::new(),
            content_digest: FIXED_DIGEST.to_owned(),
            schema_version: "1".to_owned(),
        },
        idempotency_key: format!("revision-{}", memory_id.as_str()),
        request_digest: FIXED_DIGEST.to_owned(),
    }
}

fn create_fixture(
    store: &mut MemoryStore<SqliteMemoryStorage>,
    name: &str,
    scope: &ScopeRef,
) -> OpaqueId {
    let id = fixture_id(name);

    store
        .create_memory(
            Memory {
                memory_id: id.clone(),
                memory_kind: "fact".to_owned(),
                scope_refs: vec![scope.clone()],
                current_version_id: None,
                lifecycle_state: MemoryLifecycle::Active,
                retention_class: "standard".to_owned(),
                sensitivity: "normal".to_owned(),
                created_at: FIXED_TIMESTAMP.to_owned(),
                updated_at: FIXED_TIMESTAMP.to_owned(),
            },
            std::slice::from_ref(scope),
        )
        .expect("create_memory");

    store
        .write_revision(revision_v1(&id), std::slice::from_ref(scope))
        .expect("write initial revision");

    id
}

// -----------------------------------------------------------------------------
// NT-10.1 Concurrent Forget + Read
// -----------------------------------------------------------------------------

#[test]
fn rt_20_concurrent_forget_read_never_resurrects() {
    let db = TempDb::new("forget-read");
    let scope = scope_for("benchmark-user");

    let mut setup = db.store();
    let id = create_fixture(&mut setup, "forget-read", &scope);
    drop(setup);

    let barrier = Arc::new(Barrier::new(2));

    let reader_path = db.path.clone();
    let reader_id = id.clone();
    let reader_scope = scope.clone();
    let reader_barrier = barrier.clone();
    let reader = std::thread::spawn(move || {
        let storage = SqliteMemoryStorage::open(&reader_path).expect("reader open");
        let store = MemoryStore::new(storage);

        reader_barrier.wait();

        let mut seen = 0usize;
        for _ in 0..CONCURRENT_READS {
            match store.read_current(&reader_id, std::slice::from_ref(&reader_scope)) {
                Ok(Some(_)) | Ok(None) => seen += 1,
                Err(error) => return Err(format!("concurrent read errored: {error:?}")),
            }
        }

        Ok(seen)
    });

    let forget_path = db.path.clone();
    let forget_id = id.clone();
    let forget_scope = scope.clone();
    let forget_barrier = barrier.clone();
    let forget = std::thread::spawn(move || {
        let storage = SqliteMemoryStorage::open(&forget_path).expect("forget open");
        let mut store = MemoryStore::new(storage);

        forget_barrier.wait();

        store
            .forget_memory(
                &forget_id,
                FIXED_DIGEST,
                std::slice::from_ref(&forget_scope),
            )
            .map(|_| ())
            .map_err(|error| format!("forget errored: {error:?}"))
    });

    assert_eq!(
        reader.join().expect("reader joined").expect("reader ok"),
        CONCURRENT_READS
    );
    forget.join().expect("forget joined").expect("forget ok");

    // Invariant: once Forget has completed, a fresh read must not resurrect the
    // revision. Absence and forgotten-ness are indistinguishable by design.
    let verify = db.store();
    assert!(
        verify
            .read_current(&id, std::slice::from_ref(&scope))
            .expect("final read")
            .is_none(),
        "forgotten memory was visible after Forget completed"
    );
}

// -----------------------------------------------------------------------------
// NT-10.2 Concurrent Forget + Index
// -----------------------------------------------------------------------------

#[test]
fn rt_20_concurrent_forget_index_rejects_post_forget_indexing() {
    let db = TempDb::new("forget-index");
    let scope = scope_for("benchmark-user");
    let id = fixture_id("forget-index");
    let version_id = format!("version-{}", id.as_str());

    let mut setup = db.store();
    create_fixture(&mut setup, "forget-index", &scope);
    let mut setup_storage = setup.into_storage();
    setup_storage
        .upsert_fts5_entry(
            id.as_str(),
            &version_id,
            "smoke indexed document",
            std::slice::from_ref(&scope),
        )
        .expect("initial index");
    drop(setup_storage);

    let barrier = Arc::new(Barrier::new(2));

    let forget_path = db.path.clone();
    let forget_id = id.clone();
    let forget_scope = scope.clone();
    let forget_barrier = barrier.clone();
    let forget = std::thread::spawn(move || {
        let storage = SqliteMemoryStorage::open(&forget_path).expect("forget open");
        let mut store = MemoryStore::new(storage);
        forget_barrier.wait();
        store
            .forget_memory(
                &forget_id,
                FIXED_DIGEST,
                std::slice::from_ref(&forget_scope),
            )
            .map(|_| ())
            .map_err(|error| format!("concurrent forget errored: {error:?}"))
    });

    let index_path = db.path.clone();
    let index_id = id.clone();
    let index_scope = scope.clone();
    let index_version = version_id.clone();
    let index_barrier = barrier.clone();
    let index = std::thread::spawn(move || {
        let mut storage = SqliteMemoryStorage::open(&index_path).expect("index open");
        index_barrier.wait();
        match storage.upsert_fts5_entry(
            index_id.as_str(),
            &index_version,
            "concurrent indexing attempt",
            std::slice::from_ref(&index_scope),
        ) {
            // Either the index wins the race or Forget has already fenced it;
            // both are legitimate. Anything else is a real failure.
            Ok(_) | Err(StorageError::Forgotten) => Ok(()),
            Err(error) => Err(format!("concurrent index errored: {error:?}")),
        }
    });

    forget.join().expect("forget joined").expect("forget ok");
    index.join().expect("index joined").expect("index ok");

    // Invariant: after Forget completed, re-indexing the memory must be
    // rejected as Forgotten. A successful index would make the forgotten
    // content searchable again.
    let mut verify = db.open();
    let result = verify.upsert_fts5_entry(
        id.as_str(),
        &version_id,
        "attempted resurrection after Forget",
        std::slice::from_ref(&scope),
    );

    assert!(
        matches!(result, Err(StorageError::Forgotten)),
        "post-Forget indexing was not rejected as Forgotten: {result:?}"
    );
}

// -----------------------------------------------------------------------------
// NT-10.3 Multi-tenant scan isolation
// -----------------------------------------------------------------------------

#[test]
fn rt_20_multi_tenant_scan_excludes_foreign_ids() {
    let db = TempDb::new("tenant-scan");
    let tenants = ["tenant-a", "tenant-b", "tenant-c"];

    let mut store = db.store();
    let mut owners: Vec<(ScopeRef, Vec<OpaqueId>)> = Vec::new();

    for tenant in tenants {
        let scope = scope_for(tenant);
        let ids = (0..2)
            .map(|index| create_fixture(&mut store, &format!("{tenant}-{index}"), &scope))
            .collect::<Vec<_>>();
        owners.push((scope, ids));
    }

    for (scope, ids) in &owners {
        let page = store
            .list_changes(None, std::slice::from_ref(scope), 100)
            .expect("tenant scan");

        assert!(
            !page.records.is_empty(),
            "tenant {} scanned an empty page: the scan is not exercising visibility",
            scope.namespace_key
        );

        for record in &page.records {
            assert!(
                ids.contains(&record.memory_id),
                "tenant {} scan leaked a foreign memory id {}",
                scope.namespace_key,
                record.memory_id.as_str()
            );
        }
    }
}

// -----------------------------------------------------------------------------
// NT-10.4 Oversized scope
// -----------------------------------------------------------------------------

#[test]
fn rt_20_oversized_foreign_scope_is_rejected_without_side_effects() {
    let db = TempDb::new("huge-scope");
    let owner = scope_for("benchmark-user");

    let mut store = db.store();
    let id = create_fixture(&mut store, "huge-scope", &owner);

    let changes_before = store
        .list_changes(None, std::slice::from_ref(&owner), 100)
        .expect("baseline scan")
        .records
        .len();

    // A scope set far larger than the owner's, none of which intersects the
    // owning scope. The write must be refused, and the refusal must not leave a
    // commit, receipt or visibility change behind.
    let mut foreign = (0..FOREIGN_SCOPE_COUNT)
        .map(|index| scope_for(&format!("oversized-{index}")))
        .collect::<Vec<_>>();
    foreign.shrink_to_fit();

    let rejected = store.write_revision(revision_v1(&id), &foreign);

    assert!(
        matches!(
            rejected,
            Err(MemoryStoreError::Storage(StorageError::ScopeMismatch))
        ),
        "oversized foreign scope was not rejected with ScopeMismatch: {rejected:?}"
    );

    let changes_after = store
        .list_changes(None, std::slice::from_ref(&owner), 100)
        .expect("post-rejection scan")
        .records
        .len();

    assert_eq!(
        changes_before, changes_after,
        "rejected write left a new change-log record behind"
    );

    assert!(
        store
            .read_current(&id, std::slice::from_ref(&owner))
            .expect("owner read")
            .is_some(),
        "owner visibility was damaged by the rejected request"
    );

    // The same oversized set is fail-closed on the read path: no owner scope,
    // no visibility.
    assert!(
        store
            .read_current(&id, &foreign)
            .expect("foreign read")
            .is_none(),
        "oversized foreign scope read leaked the owner's memory"
    );
}

// -----------------------------------------------------------------------------
// NT-10.5 WAL growth under checkpoint
// -----------------------------------------------------------------------------

#[test]
fn rt_20_wal_checkpoint_truncate_reclaims_growth() {
    let db = TempDb::new("wal-growth");
    let scope = scope_for("benchmark-user");

    // Keep one connection open for the whole scenario: SQLite deletes the WAL
    // on the last connection close, which would erase the observation.
    let mut store = db.store();

    for index in 0..WAL_FIXTURE_COUNT {
        create_fixture(&mut store, &format!("wal-{index}"), &scope);
    }

    let wal_before = db.wal_len();
    assert!(
        wal_before > 0,
        "WAL did not grow after {WAL_FIXTURE_COUNT} committed fixtures; \
         the scenario is not observing write-ahead logging"
    );

    // TRUNCATE semantics: the WAL is reset to zero bytes. This is a mode
    // contract, not a ratio threshold. If a platform ever violates it, record
    // the observed byte count here and calibrate, do not invent a magic ratio.
    // [待实测校准] no numeric threshold is asserted beyond the TRUNCATE contract.
    let checkpoint = checkpoint_truncate(&db.path);
    assert_eq!(
        checkpoint, 0,
        "wal_checkpoint(TRUNCATE) reported busy={checkpoint}"
    );

    let wal_after = db.wal_len();
    assert_eq!(
        wal_after, 0,
        "wal_checkpoint(TRUNCATE) left {wal_after} bytes in the WAL (before: {wal_before})"
    );
}

/// Runs `PRAGMA wal_checkpoint(TRUNCATE)` on the smoke database and returns the
/// SQLite busy status (0 means the checkpoint ran).
fn checkpoint_truncate(path: &Path) -> i64 {
    let connection = rusqlite::Connection::open(path).expect("checkpoint connection");

    connection
        .query_row("PRAGMA wal_checkpoint(TRUNCATE)", [], |row| row.get(0))
        .expect("wal_checkpoint(TRUNCATE)")
}

// -----------------------------------------------------------------------------
// NT-10.9 Idempotent retry
// -----------------------------------------------------------------------------

#[test]
fn rt_20_replayed_intent_has_one_visible_state() {
    let db = TempDb::new("idempotent-retry");
    let scope = scope_for("benchmark-user");

    let mut store = db.store();
    let id = create_fixture(&mut store, "idempotent", &scope);

    // Replaying the identical RevisionWrite must return the original receipt,
    // not mint a second commit.
    let first = store
        .write_revision(revision_v1(&id), std::slice::from_ref(&scope))
        .expect("replay of the original intent");
    let replay = store
        .write_revision(revision_v1(&id), std::slice::from_ref(&scope))
        .expect("second replay of the original intent");

    assert_eq!(
        first.commit_sequence, replay.commit_sequence,
        "idempotent replay minted a second commit sequence"
    );

    let page = store
        .list_changes(None, std::slice::from_ref(&scope), 100)
        .expect("scan after replay");

    let visible_copies = page
        .records
        .iter()
        .filter(|record| record.memory_id == id)
        .count();

    assert_eq!(
        visible_copies, 1,
        "replayed intent produced {visible_copies} visible change records"
    );

    // The same rule on the Forget path: retrying the same intent must return
    // the same fence sequence, and visibility must end forgotten.
    let first_fence = store
        .forget_memory(&id, FIXED_DIGEST, std::slice::from_ref(&scope))
        .expect("first Forget");
    let replayed_fence = store
        .forget_memory(&id, FIXED_DIGEST, std::slice::from_ref(&scope))
        .expect("retried Forget");

    assert_eq!(
        first_fence, replayed_fence,
        "retried Forget advanced to a new fence sequence"
    );

    assert!(
        store
            .read_current(&id, std::slice::from_ref(&scope))
            .expect("post-Forget read")
            .is_none(),
        "retried Forget left the memory visible"
    );
}
