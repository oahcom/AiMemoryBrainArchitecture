//! `brain compile --store` must write a memory database a *different process*
//! can open (#860).
//!
//! `compile` was the only verb that wrote a memory and it deleted that memory's
//! database on exit, so `forget` — which requires a database that already holds
//! committed memory — had no CLI producer at all. The only way to make a
//! database `forget` could operate on was to call the library from a test.
//!
//! Three properties, each asserted against real processes:
//!
//! 1. `compile_store_is_opened_by_a_separate_forget_process` — process A writes
//!    a caller-chosen path; process B (`brain forget`) reads memory from it, and
//!    the test process reads the compiled Claim's own text back out of the file.
//! 2. `compile_without_store_leaves_no_database_behind` — the default stays
//!    process-scoped, so the flag did not turn every run into a leak.
//! 3. `a_failed_compile_leaves_no_readable_store_of_its_own` — a run that fails
//!    before storage is opened creates no file at all; a run that fails after
//!    opening an existing store adds nothing observable to it.

use memory_domain::{Memory, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
use memory_storage_sqlite::SqliteMemoryStorage;
use memory_store::MemoryStore;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Output, Stdio};
use std::sync::atomic::{AtomicU64, Ordering};

/// Identifiers come from `crates/brain-cli/fixtures/event.json`. The Claim text
/// asserted below is that fixture's payload, so a store that only *exists* is
/// not enough — its content must be the compiled one.
const MEMORY_ID: &str = "memory-demo-001";
const VERSION_ID: &str = "memory-version-demo-001";
const CLAIM_PREDICATE: &str = "uses";
const CLAIM_OBJECT: &str = "a governed memory context";

static NEXT_TEST_ID: AtomicU64 = AtomicU64::new(0);

struct TestDirectory {
    path: PathBuf,
}

impl TestDirectory {
    fn new() -> Self {
        let id = NEXT_TEST_ID.fetch_add(1, Ordering::Relaxed);
        let path = std::env::temp_dir().join(format!(
            "brain-cli-compile-store-{}-{id}",
            std::process::id()
        ));
        fs::create_dir_all(&path).expect("create test directory");
        Self { path }
    }

    fn store_path(&self) -> PathBuf {
        self.path.join("memory.sqlite")
    }

    fn output_path(&self) -> PathBuf {
        self.path.join("context.json")
    }

    /// The fixture's own scope, serialized in the shape `brain forget --scope`
    /// reads: a JSON array of ScopeRef.
    fn scope_path(&self) -> PathBuf {
        let path = self.path.join("scope.json");
        fs::write(
            &path,
            serde_json::to_vec(&vec![scope()]).expect("serialize scope"),
        )
        .expect("write scope fixture");
        path
    }

    fn fixture_path() -> PathBuf {
        PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("fixtures")
            .join("event.json")
    }
}

impl Drop for TestDirectory {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.path);
    }
}

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("test identifiers are non-empty")
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("scope-demo"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:demo".into(),
    }
}

fn compile(directory: &TestDirectory, store: Option<&Path>) -> Output {
    let mut command = Command::new(env!("CARGO_BIN_EXE_brain"));
    command
        .arg("compile")
        .arg("--input")
        .arg(TestDirectory::fixture_path())
        .arg("--out")
        .arg(directory.output_path());
    if let Some(path) = store {
        command.arg("--store").arg(path);
    }
    command.output().expect("execute brain compile")
}

fn forget(store: &Path, scope_path: &Path) -> Output {
    Command::new(env!("CARGO_BIN_EXE_brain"))
        .arg("forget")
        .arg("--store")
        .arg(store)
        .arg("--scope")
        .arg(scope_path)
        .arg("--forget")
        .arg(MEMORY_ID)
        .arg("--forget-reason")
        .arg("sha256:compile-store-test")
        .output()
        .expect("execute brain forget")
}

fn read_revision(store_path: &Path) -> Option<MemoryVersion> {
    let store = MemoryStore::new(SqliteMemoryStorage::open(store_path).expect("open store"));
    store
        .read_revision(&id(MEMORY_ID), &id(VERSION_ID), &[scope()])
        .expect("read revision succeeds")
}

fn read_memory(store_path: &Path) -> Option<Memory> {
    let store = MemoryStore::new(SqliteMemoryStorage::open(store_path).expect("open store"));
    store
        .read_memory(&id(MEMORY_ID), &[scope()])
        .expect("read memory succeeds")
}

/// The acceptance condition for #860, in three real processes: this test's own
/// process only observes; the two actors are `brain` invocations.
#[test]
fn compile_store_is_opened_by_a_separate_forget_process() {
    let directory = TestDirectory::new();
    let store_path = directory.store_path();

    // Process 1: compile, naming the path it wants the memory to live at.
    let compile_output = compile(&directory, Some(&store_path));
    assert_eq!(
        compile_output.status.code(),
        Some(0),
        "compile --store must exit 0:\n{}",
        String::from_utf8_lossy(&compile_output.stderr)
    );
    assert!(
        store_path.is_file(),
        "compile --store must leave the memory database at the caller-chosen path {}",
        store_path.display()
    );

    // The content, read out of that file: a database that exists but holds no
    // compiled Claim would satisfy `Path::is_file` and prove nothing.
    let compiled = read_revision(&store_path).unwrap_or_else(|| {
        panic!(
            "the store at {} must contain the compiled revision {VERSION_ID}",
            store_path.display()
        )
    });
    let claim = compiled
        .claims
        .first()
        .expect("the compiled revision must carry the fixture Claim");
    assert_eq!(claim.predicate, CLAIM_PREDICATE);
    assert_eq!(claim.object_value, CLAIM_OBJECT);

    // Process 2: a separate invocation forgets through the same path. This is
    // the verb that had no CLI producer: it exits 0 only if the file still
    // exists and already holds this memory.
    let scope_path = directory.scope_path();
    assert!(
        store_path.is_file(),
        "the store must still exist between the two invocations"
    );
    let forget_output = forget(&store_path, &scope_path);
    let stdout = String::from_utf8_lossy(&forget_output.stdout);
    assert_eq!(
        forget_output.status.code(),
        Some(0),
        "a second process must be able to forget what the first compiled:\n{}",
        String::from_utf8_lossy(&forget_output.stderr)
    );
    assert!(
        stdout.contains("forget applied: target=Memory memory=memory-demo-001 fence_sequence="),
        "the second process must confirm the memory it read:\n{stdout}"
    );

    // And the fence the second process wrote governs the compiled memory: the
    // read gate now hides it, which is only possible because both processes
    // touched the same database.
    assert_eq!(
        read_revision(&store_path),
        None,
        "a forgotten compiled memory must read as None through the same gate"
    );
    assert_eq!(read_memory(&store_path), None);
}

/// The flag must not turn every run into a leak: without `--store`, the
/// database keeps its process-scoped default and is removed on exit.
#[test]
fn compile_without_store_leaves_no_database_behind() {
    let directory = TestDirectory::new();

    // `TemporaryDatabase::new("storage")` names its file after the *child's*
    // pid, so the pid is captured before waiting and the path is checked for
    // absence both before and after. A leftover from an earlier process that
    // reused this pid would make the before-check fail rather than let the
    // after-check pass for the wrong reason.
    let child = Command::new(env!("CARGO_BIN_EXE_brain"))
        .arg("compile")
        .arg("--input")
        .arg(TestDirectory::fixture_path())
        .arg("--out")
        .arg(directory.output_path())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .expect("spawn brain compile");
    let pid = child.id();
    let base = std::env::temp_dir().join(format!("brain-cli-storage-{pid}.sqlite"));
    assert!(
        !base.exists(),
        "the default database path {} must not pre-exist this run, else the \
         cleanup assertion below could pass for the wrong reason",
        base.display()
    );
    let output = child.wait_with_output().expect("wait for brain compile");

    assert_eq!(
        output.status.code(),
        Some(0),
        "compile without --store must still succeed:\n{}",
        String::from_utf8_lossy(&output.stderr)
    );

    assert!(
        !base.exists(),
        "the default memory database must be removed when the process exits, but {} survived",
        base.display()
    );
    for extension in ["sqlite-wal", "sqlite-shm"] {
        let sidecar = base.with_extension(extension);
        assert!(
            !sidecar.exists(),
            "the default run must not leave {} behind",
            sidecar.display()
        );
    }
}

/// A failed compile must not leave a store that a later process reads as a
/// valid memory database of its own.
///
/// Two failure points, two post-conditions:
/// - before storage is opened: no file is created at all (asserted as absent);
/// - after an existing store is opened: the file keeps exactly the content the
///   earlier run committed and gains nothing from the failed run, so a later
///   reader sees the same single revision rather than an empty workspace.
#[test]
fn a_failed_compile_leaves_no_readable_store_of_its_own() {
    let directory = TestDirectory::new();

    // Failure point 1: the input cannot be read, so storage is never opened.
    let unopened = directory.path.join("never-opened.sqlite");
    let output = Command::new(env!("CARGO_BIN_EXE_brain"))
        .arg("compile")
        .arg("--input")
        .arg(directory.path.join("absent-input.json"))
        .arg("--out")
        .arg(directory.output_path())
        .arg("--store")
        .arg(&unopened)
        .output()
        .expect("execute brain compile");
    assert_eq!(
        output.status.code(),
        Some(1),
        "an unreadable input must exit non-zero"
    );
    assert!(
        !unopened.exists(),
        "a compile that never reached storage must not create the --store file {}",
        unopened.display()
    );

    // Failure point 2: the store exists and already holds this memory, so the
    // second compile fails at create_memory rather than at open.
    let store_path = directory.store_path();
    let first = compile(&directory, Some(&store_path));
    assert_eq!(
        first.status.code(),
        Some(0),
        "the first compile must succeed:\n{}",
        String::from_utf8_lossy(&first.stderr)
    );
    let second = compile(&directory, Some(&store_path));
    assert_eq!(
        second.status.code(),
        Some(1),
        "re-compiling the same memory into the same store must fail"
    );
    assert!(
        String::from_utf8_lossy(&second.stderr).contains("create_memory failed"),
        "the failure must be the duplicate memory, not a storage error:\n{}",
        String::from_utf8_lossy(&second.stderr)
    );

    // The post-condition: the file still describes the first run's memory and
    // nothing else. An empty-but-valid database would read as `None` here.
    let survived = read_revision(&store_path)
        .expect("the store must still hold the revision the successful compile committed");
    assert_eq!(
        survived
            .claims
            .first()
            .map(|claim| claim.object_value.as_str()),
        Some(CLAIM_OBJECT),
        "the surviving revision must be the compiled one, not a blank row"
    );
    assert!(
        read_memory(&store_path).is_some(),
        "the memory metadata the successful compile wrote must survive the failed run"
    );
}

// ---- SC evidence merge (verbatim from refs/remotes/sc/<N>) ----

mod sc_durability_commit_recovery {
    //! Produces reproducible evidence for SC-04/SC-05; it does not establish
    //! SC-04/SC-05 PASS - statuses remain EVIDENCE_REQUIRED pending owner acceptance.

    use memory_domain::{
        Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind,
        ScopeRef,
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
        ScopeRef {
            scope_id: opaque(v),
            scope_kind: ScopeKind::User,
            namespace_key: v.into(),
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
    fn assert_version(
        db: &SqliteMemoryStorage,
        id: &OpaqueId,
        s: &ScopeRef,
        n: u64,
        parent: Option<OpaqueId>,
        payload: &str,
    ) {
        let vid = opaque(&format!("{}-version-{}", id.as_str(), n));
        let v = db
            .read_version(id, &vid, std::slice::from_ref(s))
            .expect("read version")
            .expect("version must exist");
        assert_eq!(v.version_number, n);
        assert_eq!(v.parent_version_id, parent);
        assert_eq!(v.claims[0].object_value, payload);
    }
    fn temp_path(label: &str) -> PathBuf {
        let nonce = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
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
        assert!(
            !status.success(),
            "crash child unexpectedly exited successfully"
        );
    }
    #[test]
    fn sc_04_commit_receipt_never_precedes_durable_flush() {
        if std::env::var_os("SC04_COMMIT_CHILD").is_some() {
            let path = PathBuf::from(std::env::var_os("SC04_COMMIT_PATH").unwrap());
            let id = opaque("sc04-memory");
            let s = scope("sc04-user");
            let mut db = open(&path);
            assert_eq!(
                commit_n(&mut db, &id, &s, 1, None, "sc04-durable-commit-payload").commit_sequence,
                CommitSequence(1)
            );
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
        crash_child(
            "sc_durability_commit_recovery::sc_04_commit_receipt_never_precedes_durable_flush",
            "SC04_COMMIT_CHILD",
            "SC04_COMMIT_PATH",
            &path,
        );

        let db = open(&path);
        let v = db
            .read_version(&id, &vid, std::slice::from_ref(&s))
            .expect("read committed version")
            .expect("committed version survives crash");
        assert_eq!(v.claims[0].object_value, payload);
        let current = db
            .read_current(&id, std::slice::from_ref(&s))
            .expect("read current");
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
        crash_child(
            "sc_durability_commit_recovery::sc_04_commit_receipt_never_precedes_durable_flush",
            "SC04_INIT_CHILD",
            "SC04_INIT_PATH",
            &control,
        );
        let db = open(&control);
        assert!(matches!(
            db.read_version(&id, &vid, std::slice::from_ref(&s)),
            Ok(None)
        ));
        assert!(matches!(
            db.read_current(&id, std::slice::from_ref(&s)),
            Ok(None)
        ));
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
                assert_eq!(
                    commit_n(&mut db, &id, &s, n, parent.clone(), &payload).commit_sequence,
                    CommitSequence(n)
                );
                parent = Some(opaque(&format!("sc05-memory-version-{}", n)));
            }
            std::process::abort();
        }

        let path = temp_path("sc05-recovery");
        let id = opaque("sc05-memory");
        let s = scope("sc05-user");
        crash_child("sc_durability_commit_recovery::sc_05_restart_recovery_replays_contiguous_committed_prefix", "SC05_CRASH_CHILD", "SC05_CRASH_PATH", &path);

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

        let continuation = db
            .list_changes(Some(CommitSequence(2)), std::slice::from_ref(&s), 10)
            .unwrap();
        assert_eq!(continuation.records.len(), 3);
        for (i, record) in continuation.records.iter().enumerate() {
            assert_eq!(record.commit_sequence, CommitSequence(i as u64 + 3));
        }
        assert_eq!(continuation.next_cursor, Some(CommitSequence(5)));

        let payload = "sc05-committed-payload-6";
        assert_eq!(
            commit_n(&mut db, &id, &s, 6, parent, payload).commit_sequence,
            CommitSequence(6)
        );
        assert_version(
            &db,
            &id,
            &s,
            6,
            Some(opaque("sc05-memory-version-5")),
            payload,
        );

        let final_page = db.list_changes(None, std::slice::from_ref(&s), 10).unwrap();
        assert_eq!(final_page.records.len(), 6);
        for (i, record) in final_page.records.iter().enumerate() {
            assert_eq!(record.commit_sequence, CommitSequence(i as u64 + 1));
        }
        assert_eq!(final_page.next_cursor, Some(CommitSequence(6)));
        drop(db);
        cleanup(&path);
    }
}

mod sc_durability_torn_write {
    //! Produces reproducible evidence for SC-06; it does not establish
    //! SC-06 PASS - statuses remain EVIDENCE_REQUIRED pending owner acceptance.

    use memory_domain::{
        Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind,
        ScopeRef,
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
        let nonce = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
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
        assert!(
            !status.success(),
            "crash child unexpectedly exited successfully"
        );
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
                commit_n(&mut db, &id, &s, 1, None, "sc06-torn-marker-9f3c").commit_sequence,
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
        assert_eq!(
            positions.len(),
            1,
            "marker occurrences; database length: {}",
            bytes.len()
        );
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
                commit_n(&mut db, &id, &s, 1, None, "sc06-first-committed-payload").commit_sequence,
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
            "sc_durability_torn_write::sc_06_uncompleted_transaction_invisible_after_reopen",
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
}

mod sc_visibility_state_boundary {
    //! SC visibility and state-boundary evidence tests.
    //! Produces reproducible evidence for SC-10 (single-process read-your-writes only) and SC-16; multi-replica convergence is NOT proven here and SC-10 remains EVIDENCE_REQUIRED.
    //! Contract §8: SC-10 is EVIDENCE_REQUIRED; SC-16 is DOCUMENTED_ONLY. §9: "Passing unit tests … MUST NOT close these checks."
    //! This file does NOT claim PASS or close any check; it produces reproducible slice-level evidence only.
    //! `git grep -i "replica\|rpo\|rto" -- "crates/**/*.rs"` has zero matches: no replica/replication code exists, so replica applied-position/current-Fence-before-serving cannot be proven here.
    //! Failed commits use existing API conflicts (`StaleVersion` / `IdempotencyConflict`), not SQLite triggers: brain-cli has no rusqlite dependency. Evidence covers four-path visibility and successful retry, NOT byte-level SQLite rollback.

    use memory_domain::{
        Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind,
        ScopeRef,
    };
    use memory_storage::{ChangeRecord, CommitRequest, MemoryStorage, StorageError};
    use memory_storage_sqlite::SqliteMemoryStorage;
    use std::{
        fs,
        path::PathBuf,
        sync::atomic::{AtomicU64, Ordering},
    };

    static NEXT_TEMP_DIR: AtomicU64 = AtomicU64::new(0);
    struct TestDirectory(PathBuf);
    impl TestDirectory {
        fn new(name: &str) -> Self {
            let n = NEXT_TEMP_DIR.fetch_add(1, Ordering::Relaxed);
            let path = std::env::temp_dir()
                .join(format!("brain-cli-sc-{name}-{}-{n}", std::process::id()));
            fs::create_dir_all(&path).expect("temporary directory creation");
            Self(path)
        }
        fn database_path(&self) -> PathBuf {
            self.0.join("memory.sqlite")
        }
    }
    impl Drop for TestDirectory {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.0);
        }
    }
    fn opaque_id(s: &str) -> OpaqueId {
        OpaqueId::new(s).expect("valid test identifier")
    }
    fn test_scope() -> ScopeRef {
        ScopeRef {
            scope_id: opaque_id("scope-sc-visibility"),
            scope_kind: ScopeKind::User,
            namespace_key: "sc-visibility-tests".into(),
        }
    }
    fn test_memory(id: &OpaqueId, scope: &ScopeRef) -> Memory {
        Memory {
            memory_id: id.clone(),
            memory_kind: "fact".into(),
            scope_refs: vec![scope.clone()],
            current_version_id: None,
            lifecycle_state: MemoryLifecycle::Active,
            retention_class: "standard".into(),
            sensitivity: "normal".into(),
            created_at: "2026-12-01T00:00:00Z".into(),
            updated_at: "2026-12-01T00:00:00Z".into(),
        }
    }
    fn test_version(
        id: &OpaqueId,
        vid: &OpaqueId,
        number: u64,
        parent: Option<OpaqueId>,
        scope: &ScopeRef,
    ) -> MemoryVersion {
        MemoryVersion {
            memory_version_id: vid.clone(),
            memory_id: id.clone(),
            version_number: number,
            parent_version_id: parent,
            created_at: "2026-12-01T00:00:00Z".into(),
            author_kind: "test".into(),
            change_reason: format!("SC visibility version {number}"),
            claims: vec![Claim {
                claim_id: opaque_id(&format!("claim-sc-{number}")),
                subject_ref: opaque_id("subject-sc-visibility"),
                predicate: "test.visibility".into(),
                object_value: format!("value-{number}"),
                polarity: "positive".into(),
                epistemic_status: EpistemicStatus::Reported,
                confidence: None,
                temporal_ref: None,
                asserted_at: "2026-12-01T00:00:00Z".into(),
                scope_refs: vec![scope.clone()],
                qualifiers: vec![],
                evidence_refs: vec![],
            }],
            entity_refs: vec![],
            relation_refs: vec![],
            source_refs: vec![],
            provenance_refs: vec![],
            content_digest: format!("digest-content-{number}"),
            schema_version: "1".into(),
        }
    }
    fn commit_request(
        id: &OpaqueId,
        expected: Option<OpaqueId>,
        version: MemoryVersion,
        key: &str,
        digest: &str,
    ) -> CommitRequest {
        CommitRequest {
            memory_id: id.clone(),
            expected_current_version: expected,
            new_version: version,
            idempotency_key: key.into(),
            request_digest: digest.into(),
        }
    }
    fn create_test_memory(store: &mut SqliteMemoryStorage, id: &OpaqueId, scope: &ScopeRef) {
        store
            .create_memory(test_memory(id, scope), std::slice::from_ref(scope))
            .expect("create_memory");
    }
    fn assert_current_is(
        store: &SqliteMemoryStorage,
        id: &OpaqueId,
        scope: &ScopeRef,
        expected: Option<&OpaqueId>,
    ) {
        let actual = store
            .read_current(id, std::slice::from_ref(scope))
            .expect("read_current")
            .map(|v| v.memory_version_id);
        assert_eq!(
            actual.as_ref(),
            expected,
            "read_current expected {:?}, actual {:?} (path: read_current)",
            expected,
            actual
        );
    }
    fn assert_memory_current_is(
        store: &SqliteMemoryStorage,
        id: &OpaqueId,
        scope: &ScopeRef,
        expected: Option<&OpaqueId>,
    ) {
        let actual = store
            .read_memory(id, std::slice::from_ref(scope))
            .expect("read_memory")
            .and_then(|m| m.current_version_id);
        assert_eq!(
            actual.as_ref(),
            expected,
            "read_memory expected current {:?}, actual {:?} (path: read_memory)",
            expected,
            actual
        );
    }
    fn assert_version_visibility(
        store: &SqliteMemoryStorage,
        id: &OpaqueId,
        vid: &OpaqueId,
        scope: &ScopeRef,
        visible: bool,
    ) {
        let actual = store
            .read_version(id, vid, std::slice::from_ref(scope))
            .expect("read_version")
            .is_some();
        assert_eq!(
            actual, visible,
            "read_version expected visibility {:?} for {:?}, actual {:?} (path: read_version)",
            visible, vid, actual
        );
    }
    fn change_records(store: &SqliteMemoryStorage, scope: &ScopeRef) -> Vec<ChangeRecord> {
        store
            .list_changes(None, std::slice::from_ref(scope), 100)
            .expect("list_changes")
            .records
    }
    #[test]
    fn sc_10_read_your_writes_across_every_authoritative_read_path() {
        let dir = TestDirectory::new("ryw");
        let path = dir.database_path();
        let scope = test_scope();
        let id = opaque_id("memory-sc10-ryw");
        let v1 = opaque_id("version-sc10-ryw-v1");
        let mut writer = SqliteMemoryStorage::open(&path).expect("writer open");
        create_test_memory(&mut writer, &id, &scope);
        let receipt = writer
            .commit_version(
                commit_request(
                    &id,
                    None,
                    test_version(&id, &v1, 1, None, &scope),
                    "sc10-ryw-v1",
                    "digest-sc10-ryw-v1",
                ),
                std::slice::from_ref(&scope),
            )
            .expect("v1 commit");
        // A second connection verifies persisted visibility, not writer-local state.
        let reader = SqliteMemoryStorage::open(&path).expect("independent reader open");
        assert_current_is(&reader, &id, &scope, Some(&v1));
        assert_memory_current_is(&reader, &id, &scope, Some(&v1));
        assert_version_visibility(&reader, &id, &v1, &scope, true);
        let records = change_records(&reader, &scope);
        assert_eq!(
            records.len(),
            1,
            "list_changes expected 1 record, actual {} (path: list_changes)",
            records.len()
        );
        assert_eq!(
            records[0].version_id, v1,
            "list_changes expected v1, actual {:?} (path: list_changes)",
            records[0].version_id
        );
        assert_eq!(
            records[0].commit_sequence, receipt.commit_sequence,
            "list_changes expected receipt sequence {:?}, actual {:?} (path: list_changes)",
            receipt.commit_sequence, records[0].commit_sequence
        );
    }
    #[test]
    fn sc_10_aborted_commit_leaves_no_visible_state() {
        let dir = TestDirectory::new("aborted");
        let path = dir.database_path();
        let scope = test_scope();
        let id = opaque_id("memory-sc10-aborted");
        let v1 = opaque_id("version-sc10-aborted-v1");
        let v2 = opaque_id("version-sc10-aborted-v2");
        let v3 = opaque_id("version-sc10-aborted-v3");
        let mut writer = SqliteMemoryStorage::open(&path).expect("writer open");
        create_test_memory(&mut writer, &id, &scope);
        writer
            .commit_version(
                commit_request(
                    &id,
                    None,
                    test_version(&id, &v1, 1, None, &scope),
                    "sc10-aborted-v1",
                    "digest-sc10-aborted-v1",
                ),
                std::slice::from_ref(&scope),
            )
            .expect("baseline v1 commit");

        // Failure A: stale expected-current fence; failure B: conflicting reused idempotency key.
        let stale = writer.commit_version(
            commit_request(
                &id,
                None,
                test_version(&id, &v2, 2, Some(v1.clone()), &scope),
                "sc10-aborted-v2",
                "digest-sc10-aborted-v2",
            ),
            std::slice::from_ref(&scope),
        );
        assert_eq!(
            stale,
            Err(StorageError::StaleVersion),
            "fence injection must return StaleVersion"
        );
        let conflict = writer.commit_version(
            commit_request(
                &id,
                Some(v1.clone()),
                test_version(&id, &v3, 3, Some(v1.clone()), &scope),
                "sc10-aborted-v1",
                "digest-sc10-aborted-v1-conflict",
            ),
            std::slice::from_ref(&scope),
        );
        assert_eq!(
            conflict,
            Err(StorageError::IdempotencyConflict),
            "idempotency injection must return IdempotencyConflict"
        );

        // Fresh connection verifies neither failed operation left visible state.
        let reader = SqliteMemoryStorage::open(&path).expect("post-failure reader open");
        assert_current_is(&reader, &id, &scope, Some(&v1));
        assert_memory_current_is(&reader, &id, &scope, Some(&v1));
        assert_version_visibility(&reader, &id, &v2, &scope, false);
        assert_version_visibility(&reader, &id, &v3, &scope, false);
        let records = change_records(&reader, &scope);
        assert_eq!(
            records.len(),
            1,
            "list_changes expected baseline only, actual {} (path: list_changes)",
            records.len()
        );
        assert!(
            records
                .iter()
                .all(|r| r.version_id != v2 && r.version_id != v3),
            "list_changes must exclude failed v2/v3 (path: list_changes)"
        );
        drop(reader);

        // Retry identical v2 key, digest and contents; only the expected fence changes.
        let retry = writer
            .commit_version(
                commit_request(
                    &id,
                    Some(v1.clone()),
                    test_version(&id, &v2, 2, Some(v1.clone()), &scope),
                    "sc10-aborted-v2",
                    "digest-sc10-aborted-v2",
                ),
                std::slice::from_ref(&scope),
            )
            .expect("corrected v2 retry");
        assert_eq!(
            retry.resulting_version_id, v2,
            "retry receipt must identify v2"
        );
        let retry_reader = SqliteMemoryStorage::open(&path).expect("post-retry reader open");
        assert_current_is(&retry_reader, &id, &scope, Some(&v2));
        assert_memory_current_is(&retry_reader, &id, &scope, Some(&v2));
        assert_version_visibility(&retry_reader, &id, &v2, &scope, true);
        let records = change_records(&retry_reader, &scope);
        assert_eq!(
            records.len(),
            2,
            "list_changes expected 2 records, actual {} (path: list_changes)",
            records.len()
        );
        assert!(
            records
                .iter()
                .any(|r| r.version_id == v2 && r.commit_sequence == retry.commit_sequence),
            "list_changes must expose retried v2 with receipt sequence (path: list_changes)"
        );
    }
}
