use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Output};
use std::sync::atomic::{AtomicU64, Ordering};

/// Without `--canonical-commit` the run keeps the legacy pending reference, so
/// `canonical_commit_confirmed` stays false and the gate blocks (GAP-12 §6.5).
const BLOCKED_NOTICE: &str = "compiler stage blocked: publication not authorized; \
     blocking flag: canonical_commit_confirmed; false flags: [canonical_commit_confirmed, \
     publication_participant_admitted, protected_visibility_authorized]";

/// With a durable dev-baseline record the validator confirms the commit, so that
/// flag drops out of the false list; the gate then suppresses because GAP-13
/// still has no issuer for the remaining two flags.
const SUPPRESSED_NOTICE: &str = "compiler stage suppressed: publication not authorized; \
     blocking flag: publication_participant_admitted; false flags: [\
     publication_participant_admitted, protected_visibility_authorized]";

static NEXT_TEST_ID: AtomicU64 = AtomicU64::new(0);

struct TestDirectory {
    path: PathBuf,
}

impl TestDirectory {
    fn new() -> Self {
        let id = NEXT_TEST_ID.fetch_add(1, Ordering::Relaxed);
        let path = std::env::temp_dir().join(format!(
            "brain-cli-canonical-commit-{}-{id}",
            std::process::id()
        ));
        fs::create_dir_all(&path).expect("create test directory");
        Self { path }
    }

    fn output_path(&self) -> PathBuf {
        self.path.join("context.json")
    }

    fn sidecar_path(output_path: &Path) -> PathBuf {
        let mut name = output_path.as_os_str().to_os_string();
        name.push(".compiler-status");
        PathBuf::from(name)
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

fn execute_compile(output_path: &Path, issue_canonical_commit: bool) -> Output {
    let mut command = Command::new(env!("CARGO_BIN_EXE_brain"));
    command
        .arg("compile")
        .arg("--input")
        .arg(TestDirectory::fixture_path())
        .arg("--out")
        .arg(output_path);
    if issue_canonical_commit {
        command.arg("--canonical-commit");
    }
    command.output().expect("execute brain binary")
}

fn assert_notice(output: &Output, output_path: &Path, expected: &str) {
    assert_eq!(
        output.status.code(),
        Some(0),
        "brain compile must exit 0; stderr:\n{}",
        String::from_utf8_lossy(&output.stderr)
    );
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert_eq!(
        stderr.lines().filter(|line| *line == expected).count(),
        1,
        "expected exactly one notice line; stderr:\n{stderr}"
    );
    let sidecar = fs::read_to_string(TestDirectory::sidecar_path(output_path))
        .expect("read compiler status sidecar");
    assert_eq!(sidecar, format!("{expected}\n"));
}

#[test]
fn pending_reference_still_blocks_publication() {
    let directory = TestDirectory::new();
    let output_path = directory.output_path();
    let output = execute_compile(&output_path, false);
    assert_notice(&output, &output_path, BLOCKED_NOTICE);
}

#[test]
fn an_issued_canonical_commit_record_confirms_the_commit_and_still_suppresses() {
    let directory = TestDirectory::new();
    let output_path = directory.output_path();
    let output = execute_compile(&output_path, true);
    assert_notice(&output, &output_path, SUPPRESSED_NOTICE);
}

// ---- SC evidence merge (verbatim from refs/remotes/sc/<N>) ----

mod sc_atomicity_linearization {
    //! Produces reproducible evidence for SC-01/SC-02/SC-03. It does not establish PASS — those rows remain DOCUMENTED_ONLY pending Owner acceptance.
    //! Assertions cover externally observable public read APIs, not direct SQLite table inspection.
    //! This crate has no rusqlite dev-dependency and neither SQLite adapter exposes raw SQL access.
    //! Consequently, fault-injection triggers cannot be created without adding dependencies or changing production APIs.

    use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
    use memory_storage::{
        CommitRequest, CommitSequence, MemoryStorage, PrepareRequest, PublicationState,
        StorageError,
    };
    use memory_storage_sqlite::SqliteMemoryStorage;
    use std::path::{Path, PathBuf};
    use std::process::Command;
    use std::time::{SystemTime, UNIX_EPOCH};

    fn id(v: &str) -> OpaqueId {
        OpaqueId::new(v).expect("test identifiers are non-empty")
    }
    fn scope() -> ScopeRef {
        ScopeRef {
            scope_id: id("scope-sc-atomicity"),
            scope_kind: ScopeKind::User,
            namespace_key: "user:sc-atomicity".into(),
        }
    }
    fn memory() -> Memory {
        Memory {
            memory_id: id("m1"),
            memory_kind: "semantic".into(),
            scope_refs: vec![scope()],
            current_version_id: None,
            lifecycle_state: MemoryLifecycle::Active,
            retention_class: "default".into(),
            sensitivity: "normal".into(),
            created_at: "2026-12-01T00:00:00Z".into(),
            updated_at: "2026-12-01T00:00:00Z".into(),
        }
    }
    fn revision(v: &str, n: u64, parent: Option<&str>) -> MemoryVersion {
        MemoryVersion {
            memory_version_id: id(v),
            memory_id: id("m1"),
            version_number: n,
            parent_version_id: parent.map(id),
            created_at: "2026-12-01T00:00:00Z".into(),
            author_kind: "sc-atomicity".into(),
            change_reason: format!("revision {n}"),
            claims: vec![],
            entity_refs: vec![],
            relation_refs: vec![],
            source_refs: vec![],
            provenance_refs: vec![],
            content_digest: format!("sha256:{v}"),
            schema_version: "1".into(),
        }
    }
    fn temp_db_path(label: &str) -> PathBuf {
        let nanos = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        std::env::temp_dir().join(format!(
            "scmatrix_sc_{label}_{}_{}.sqlite",
            std::process::id(),
            nanos
        ))
    }
    fn cleanup_db(path: &Path) {
        let _ = std::fs::remove_file(path);
        for suffix in ["-wal", "-shm"] {
            let mut sidecar = path.as_os_str().to_os_string();
            sidecar.push(suffix);
            let _ = std::fs::remove_file(PathBuf::from(sidecar));
        }
    }
    struct WriteSet<'a> {
        version: &'a str,
        number: u64,
        content_digest: &'a str,
        request_digest: &'a str,
        key: &'a str,
        receipt: &'a memory_storage::CommitReceipt,
        previous: Option<CommitSequence>,
        prefix: &'a str,
    }
    fn assert_write_set_visible(db: &impl MemoryStorage, ws: WriteSet<'_>) {
        let WriteSet {
            version,
            number,
            content_digest,
            request_digest,
            key,
            receipt,
            previous,
            prefix,
        } = ws;
        let m = id("m1");
        let v = id(version);
        let s = [scope()];
        let stored = db.read_version(&m, &v, &s);
        assert!(
            stored
                .as_ref()
                .is_ok_and(|x| x.as_ref().is_some_and(|x| x.memory_version_id == v
                    && x.version_number == number
                    && x.content_digest == content_digest)),
            "{prefix}: item=immutable_version missing or payload mismatch"
        );

        let owner = db.read_memory(&m, &s);
        assert!(
            owner.as_ref().is_ok_and(|x| x
                .as_ref()
                .is_some_and(|x| x.current_version_id.as_ref() == Some(&v))),
            "{prefix}: item=cas_pointer memory pointer missing or mismatched"
        );
        let current = db.read_current(&m, &s);
        assert!(
            current
                .as_ref()
                .is_ok_and(|x| x.as_ref().is_some_and(|x| x.memory_version_id == v)),
            "{prefix}: item=cas_pointer current version missing or mismatched"
        );

        let changes = db.list_changes(previous, &s, 32);
        assert!(
            changes
                .as_ref()
                .is_ok_and(|p| p.records.iter().any(|r| r.memory_id == m
                    && r.version_id == v
                    && r.commit_sequence == receipt.commit_sequence)),
            "{prefix}: item=owner_cursor missing or sequence mismatch"
        );

        let resolved = db.resolve_idempotency(key, request_digest, &s);
        assert!(
            resolved.as_ref().is_ok_and(|x| x.as_ref() == Some(receipt)),
            "{prefix}: item=idempotency_result missing or receipt mismatch"
        );

        let outbox = db.list_changes(None, &s, 32);
        assert!(
            outbox.as_ref().is_ok_and(|p| p.records.len() == 1
                && p.records
                    .iter()
                    .filter(|r| r.memory_id == m && r.version_id == v)
                    .count()
                    == 1),
            "{prefix}: item=owner_outbox missing, duplicated, or unexpected records"
        );

        assert!(
            receipt.memory_id == m
                && receipt.resulting_version_id == v
                && receipt.idempotency_key == key
                && changes.as_ref().is_ok_and(|p| p
                    .records
                    .iter()
                    .any(|r| r.commit_sequence == receipt.commit_sequence)),
            "{prefix}: item=receipt fields inconsistent with committed write set"
        );
    }
    fn assert_write_set_absent(
        db: &impl MemoryStorage,
        version: &str,
        key: &str,
        request_digest: &str,
        prefix: &str,
    ) {
        let m = id("m1");
        let v = id(version);
        let s = [scope()];

        let stored = db.read_version(&m, &v, &s);
        assert!(
            stored.as_ref().is_ok_and(|x| x.is_none()),
            "{prefix}: item=immutable_version leaked"
        );

        let owner = db.read_memory(&m, &s);
        assert!(
            owner
                .as_ref()
                .is_ok_and(|x| x.as_ref().is_some_and(|x| x.current_version_id.is_none())),
            "{prefix}: item=cas_pointer memory pointer leaked"
        );
        let current = db.read_current(&m, &s);
        assert!(
            current.as_ref().is_ok_and(|x| x.is_none()),
            "{prefix}: item=cas_pointer current version leaked"
        );

        let changes = db.list_changes(None, &s, 32);
        assert!(
            changes.as_ref().is_ok_and(|p| !p
                .records
                .iter()
                .any(|r| r.memory_id == m && r.version_id == v)),
            "{prefix}: item=owner_cursor leaked"
        );

        let resolved = db.resolve_idempotency(key, request_digest, &s);
        assert!(
            resolved.as_ref().is_ok_and(|x| x.is_none()),
            "{prefix}: item=idempotency_result leaked"
        );

        let outbox = db.list_changes(None, &s, 32);
        assert!(
            outbox.as_ref().is_ok_and(|p| !p
                .records
                .iter()
                .any(|r| r.memory_id == m && r.version_id == v)),
            "{prefix}: item=owner_outbox leaked"
        );

        assert!(
            db.resolve_idempotency(key, request_digest, &s)
                .as_ref()
                .is_ok_and(|x| x.is_none()),
            "{prefix}: item=receipt leaked a successful receipt"
        );
    }
    #[test]
    fn sc_01_write_set_commits_atomically_or_not_at_all() {
        let path = temp_db_path("sc01");
        let result = std::panic::catch_unwind(|| {
            let mut db = SqliteMemoryStorage::open(&path).expect("SC-01: open database");
            db.create_memory(memory(), &[scope()])
                .expect("SC-01: create memory");
            let receipt = db
                .commit_version(
                    CommitRequest {
                        memory_id: id("m1"),
                        expected_current_version: None,
                        new_version: revision("v1", 1, None),
                        idempotency_key: "sc01-commit-v1".into(),
                        request_digest: "sc01-digest-v1".into(),
                    },
                    &[scope()],
                )
                .expect("SC-01: commit version");

            assert_eq!(
                receipt.commit_sequence,
                CommitSequence(1),
                "SC-01 missing/mismatch: item=receipt initial sequence"
            );
            assert_write_set_visible(
                &db,
                WriteSet {
                    version: "v1",
                    number: 1,
                    content_digest: "sha256:v1",
                    request_digest: "sc01-digest-v1",
                    key: "sc01-commit-v1",
                    receipt: &receipt,
                    previous: None,
                    prefix: "SC-01 missing/mismatch",
                },
            );

            let page = db
                .list_changes(None, &[scope()], 32)
                .expect("SC-01: list changes");
            assert_eq!(
                page.records.len(),
                1,
                "SC-01 missing/mismatch: item=owner_outbox expected one record"
            );
            assert_eq!(
                page.next_cursor,
                Some(receipt.commit_sequence),
                "SC-01 missing/mismatch: item=owner_cursor next_cursor mismatch"
            );
        });
        cleanup_db(&path);
        if let Err(error) = result {
            std::panic::resume_unwind(error);
        }
    }
    #[test]
    fn sc_02_abort_leaks_no_partial_write_or_success_receipt() {
        let path = temp_db_path("sc02");
        let result = std::panic::catch_unwind(|| {
            let mut db = SqliteMemoryStorage::open(&path).expect("SC-02: open database");
            db.create_memory(memory(), &[scope()])
                .expect("SC-02: create memory");

            let conflict = db.commit_version(
                CommitRequest {
                    memory_id: id("m1"),
                    expected_current_version: Some(id("v-never-existed")),
                    new_version: revision("v1", 1, None),
                    idempotency_key: "sc02-conflict".into(),
                    request_digest: "d".into(),
                },
                &[scope()],
            );
            assert!(
                matches!(conflict, Err(StorageError::StaleVersion)),
                "SC-02: item=cas_pointer expected StaleVersion"
            );
            assert_write_set_absent(&db, "v1", "sc02-conflict", "d", "SC-02 leak");

            assert_eq!(
                db.resolve_idempotency("sc02-conflict", "d", &[scope()])
                    .expect("SC-02: resolve conflict"),
                None,
                "SC-02 leak: item=idempotency_result conflict receipt"
            );

            let prepared = db.prepare_version(
                PrepareRequest {
                    memory_id: id("m1"),
                    expected_current_version: None,
                    new_version: revision("v2", 1, None),
                    idempotency_key: "sc02-prepare".into(),
                    request_digest: "sc02-prepare-digest".into(),
                    publication_id: "sc02-pub".into(),
                    generation: 1,
                },
                &[scope()],
            );
            assert!(prepared.is_ok(), "SC-02: item=receipt prepare failed");
            assert_eq!(
                db.publication_state("sc02-pub", &[scope()])
                    .expect("SC-02: publication state"),
                Some(PublicationState::PreparedHidden),
                "SC-02: item=publication_state preparation not durable"
            );
            assert_write_set_absent(
                &db,
                "v2",
                "sc02-prepare",
                "sc02-prepare-digest",
                "SC-02 leak",
            );

            let aborted = db.publish_prepared("sc02-pub", Some(id("v-stale")), &[scope()]);
            assert!(
                matches!(aborted, Err(StorageError::StaleVersion)),
                "SC-02: item=cas_pointer stale publication did not abort"
            );
            assert_write_set_absent(
                &db,
                "v2",
                "sc02-prepare",
                "sc02-prepare-digest",
                "SC-02 leak",
            );
            assert_eq!(
                db.publication_state("sc02-pub", &[scope()])
                    .expect("SC-02: publication state after abort"),
                Some(PublicationState::PreparedHidden),
                "SC-02: item=publication_state changed after abort"
            );

            let receipt = db
                .publish_prepared("sc02-pub", None, &[scope()])
                .expect("SC-02: retry publication");
            assert_write_set_visible(
                &db,
                WriteSet {
                    version: "v2",
                    number: 1,
                    content_digest: "sha256:v2",
                    request_digest: "sc02-prepare-digest",
                    key: "sc02-prepare",
                    receipt: &receipt,
                    previous: None,
                    prefix: "SC-02 retry",
                },
            );
            assert_eq!(
                db.publication_state("sc02-pub", &[scope()])
                    .expect("SC-02: published state"),
                Some(PublicationState::Published),
                "SC-02: item=publication_state successful retry not Published"
            );
        });
        cleanup_db(&path);
        if let Err(error) = result {
            std::panic::resume_unwind(error);
        }
    }
    #[test]
    fn sc_03_linearization_point_is_durable_commit_not_response() {
        let role = std::env::var("SC03_ROLE");
        if let Ok(role) = role {
            let path = std::env::var("SC03_PATH").expect("SC-03 child: missing path");
            let mut db = SqliteMemoryStorage::open(&path).expect("SC-03 child: open database");
            match role.as_str() {
                "prepare" => {
                    db.prepare_version(
                        PrepareRequest {
                            memory_id: id("m1"),
                            expected_current_version: None,
                            new_version: revision("v1", 1, None),
                            idempotency_key: "sc03-prepare".into(),
                            request_digest: "sc03-prepare-digest".into(),
                            publication_id: "sc03-pub".into(),
                            generation: 1,
                        },
                        &[scope()],
                    )
                    .expect("SC-03 child: prepare");
                    std::process::abort();
                }
                "commit" => {
                    db.commit_version(
                        CommitRequest {
                            memory_id: id("m1"),
                            expected_current_version: None,
                            new_version: revision("v1", 1, None),
                            idempotency_key: "sc03-commit".into(),
                            request_digest: "sc03-digest".into(),
                        },
                        &[scope()],
                    )
                    .expect("SC-03 child: commit");
                    std::process::abort();
                }
                other => panic!("SC-03 child: unexpected role {other}"),
            }
        }

        let prepare_path = temp_db_path("sc03-prepare");
        let prepare_result = std::panic::catch_unwind(|| {
            let mut db =
                SqliteMemoryStorage::open(&prepare_path).expect("SC-03 prepare: open database");
            db.create_memory(memory(), &[scope()])
                .expect("SC-03 prepare: create memory");
            let status = Command::new(std::env::current_exe().unwrap())
            .arg("--exact")
            .arg("sc_atomicity_linearization::sc_03_linearization_point_is_durable_commit_not_response")
            .arg("--nocapture").env("SC03_ROLE", "prepare").env("SC03_PATH", &prepare_path)
            .status().expect("SC-03 prepare: spawn child");
            assert!(
                !status.success(),
                "SC-03 prepare-as-commit: item=process_termination child did not abort"
            );
            drop(db);
            let db =
                SqliteMemoryStorage::open(&prepare_path).expect("SC-03 prepare: reopen database");
            assert_write_set_absent(
                &db,
                "v1",
                "sc03-prepare",
                "sc03-prepare-digest",
                "SC-03 prepare-as-commit",
            );
            assert_eq!(
                db.publication_state("sc03-pub", &[scope()])
                    .expect("SC-03 prepare: inspect durable state"),
                Some(PublicationState::PreparedHidden),
                "SC-03 prepare-as-commit: item=publication_state preparation missing"
            );
        });
        cleanup_db(&prepare_path);
        if let Err(error) = prepare_result {
            std::panic::resume_unwind(error);
        }

        let commit_path = temp_db_path("sc03-commit");
        let commit_result = std::panic::catch_unwind(|| {
            let mut db =
                SqliteMemoryStorage::open(&commit_path).expect("SC-03 commit: open database");
            db.create_memory(memory(), &[scope()])
                .expect("SC-03 commit: create memory");
            let status = Command::new(std::env::current_exe().unwrap())
            .arg("--exact")
            .arg("sc_atomicity_linearization::sc_03_linearization_point_is_durable_commit_not_response")
            .arg("--nocapture").env("SC03_ROLE", "commit").env("SC03_PATH", &commit_path)
            .status().expect("SC-03 commit: spawn child");
            assert!(
                !status.success(),
                "SC-03 commit-not-durable: item=process_termination child did not abort"
            );
            drop(db);
            let db =
                SqliteMemoryStorage::open(&commit_path).expect("SC-03 commit: reopen database");
            let receipt = memory_storage::CommitReceipt {
                memory_id: id("m1"),
                resulting_version_id: id("v1"),
                commit_sequence: CommitSequence(1),
                idempotency_key: "sc03-commit".into(),
            };
            assert_write_set_visible(
                &db,
                WriteSet {
                    version: "v1",
                    number: 1,
                    content_digest: "sha256:v1",
                    request_digest: "sc03-digest",
                    key: "sc03-commit",
                    receipt: &receipt,
                    previous: None,
                    prefix: "SC-03 commit-not-durable",
                },
            );
        });
        cleanup_db(&commit_path);
        if let Err(error) = commit_result {
            std::panic::resume_unwind(error);
        }
    }
}

mod sc_isolation_and_domain_boundary {
    //! Produces reproducible evidence for SC-09/SC-14/SC-15. It does not establish PASS —
    //! those rows remain DOCUMENTED_ONLY pending Owner acceptance.

    use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
    use memory_storage::StorageError::{self, InvalidSchema, StaleVersion};
    use memory_storage::{CommitReceipt, CommitRequest, MemoryStorage, PrepareRequest};
    use memory_storage_sqlite::SqliteMemoryStorage;
    use std::path::{Path, PathBuf};
    use std::sync::{Arc, Barrier};
    use std::thread;
    use std::time::{SystemTime, UNIX_EPOCH};

    fn id(v: impl Into<String>) -> OpaqueId {
        OpaqueId::new(v).unwrap()
    }
    fn scope() -> ScopeRef {
        ScopeRef {
            scope_id: id("scope-test"),
            scope_kind: ScopeKind::User,
            namespace_key: "namespace-test".into(),
        }
    }
    fn memory(mid: &str, s: &ScopeRef) -> Memory {
        Memory {
            memory_id: id(mid),
            memory_kind: "fact".into(),
            scope_refs: vec![s.clone()],
            current_version_id: None,
            lifecycle_state: MemoryLifecycle::Candidate,
            retention_class: "standard".into(),
            sensitivity: "normal".into(),
            created_at: "2026-01-01T00:00:00Z".into(),
            updated_at: "2026-01-01T00:00:00Z".into(),
        }
    }
    fn version(mid: &str, vid: &str, n: u64, parent: Option<OpaqueId>) -> MemoryVersion {
        MemoryVersion {
            memory_version_id: id(vid),
            memory_id: id(mid),
            version_number: n,
            parent_version_id: parent,
            content_digest: format!("content-{vid}"),
            created_at: "2026-01-01T00:00:00Z".into(),
            author_kind: "test".into(),
            change_reason: "test".into(),
            claims: vec![],
            entity_refs: vec![],
            relation_refs: vec![],
            source_refs: vec![],
            provenance_refs: vec![],
            schema_version: "1.0".into(),
        }
    }
    fn request(
        mid: &str,
        expected: Option<OpaqueId>,
        v: MemoryVersion,
        key: &str,
    ) -> CommitRequest {
        CommitRequest {
            memory_id: id(mid),
            expected_current_version: expected,
            new_version: v,
            idempotency_key: key.into(),
            request_digest: format!("digest-{key}"),
        }
    }
    fn commit_v1<S: MemoryStorage>(
        db: &mut S,
        mid: &str,
        vid: &str,
        s: &ScopeRef,
    ) -> CommitReceipt {
        let sc = std::slice::from_ref(s);
        db.create_memory(memory(mid, s), sc).unwrap();
        db.commit_version(
            request(mid, None, version(mid, vid, 1, None), &format!("op-{vid}")),
            sc,
        )
        .unwrap()
    }
    fn cas_writer(
        path: PathBuf,
        mid: String,
        round: usize,
        tag: &'static str,
        gate: Arc<Barrier>,
    ) -> Result<CommitReceipt, StorageError> {
        let mut db = SqliteMemoryStorage::open(&path).unwrap();
        let base = id(format!("v-base-{round}"));
        let v = version(&mid, &format!("v-{tag}-{round}"), 2, Some(base.clone()));
        let req = request(&mid, Some(base), v, &format!("cas-{tag}-{round}"));
        gate.wait();
        db.commit_version(req, std::slice::from_ref(&scope()))
    }
    fn temp_db_path(prefix: &str) -> PathBuf {
        let n = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        std::env::temp_dir().join(format!("{prefix}-{}-{n}.sqlite", std::process::id()))
    }
    fn remove_db_files(path: &Path) {
        let _ = std::fs::remove_file(path);
        for suffix in ["-wal", "-shm"] {
            let mut name = path.as_os_str().to_os_string();
            name.push(suffix);
            let _ = std::fs::remove_file(PathBuf::from(name));
        }
    }
    fn sc14_storage() {
        let s = scope();
        let sc = std::slice::from_ref(&s);
        let mut db = SqliteMemoryStorage::in_memory().unwrap();
        let supplied = version("m-14", "v-14", 1, None);
        let receipt = commit_v1(&mut db, "m-14", "v-14", &s);
        assert_eq!(receipt.memory_id.as_str(), "m-14", "SC-14 memory");
        assert_eq!(
            receipt.resulting_version_id.as_str(),
            "v-14",
            "SC-14 version"
        );
        assert_eq!(receipt.idempotency_key, "op-v-14", "SC-14 key");
        assert_eq!(
            db.read_current(&id("m-14"), sc).unwrap().unwrap(),
            supplied,
            "SC-14 current",
        );

        let page = db.list_changes(None, sc, 100).unwrap();
        assert_eq!(page.records.len(), 1, "SC-14 changes");
        let change = &page.records[0];
        assert_eq!(
            change.version_id, receipt.resulting_version_id,
            "SC-14 change v"
        );
        assert_eq!(change.memory_id, receipt.memory_id, "SC-14 change m");
        assert_eq!(
            change.commit_sequence, receipt.commit_sequence,
            "SC-14 sequence"
        );
        assert_eq!(
            page.next_cursor,
            Some(receipt.commit_sequence),
            "SC-14 cursor"
        );
        let resolved = db
            .resolve_idempotency("op-v-14", "digest-op-v-14", sc)
            .unwrap()
            .unwrap();
        assert_eq!(resolved, receipt, "SC-14 resolved");

        db.create_memory(memory("m-empty-key", &s), sc).unwrap();
        db.create_memory(memory("m-empty-digest", &s), sc).unwrap();
        let bad_key = db.commit_version(
            request(
                "m-empty-key",
                None,
                version("m-empty-key", "v-empty-key", 1, None),
                "",
            ),
            sc,
        );
        let mut digest_req = request(
            "m-empty-digest",
            None,
            version("m-empty-digest", "v-empty-digest", 1, None),
            "key",
        );
        digest_req.request_digest.clear();
        let bad_digest = db.commit_version(digest_req, sc);
        let stale = db.commit_version(
            request(
                "m-14",
                None,
                version("m-14", "v-stale", 2, Some(id("v-14"))),
                "stale-key",
            ),
            sc,
        );
        let bad_pub = db.prepare_version(
            PrepareRequest {
                memory_id: id("m-14"),
                expected_current_version: Some(id("v-14")),
                new_version: version("m-14", "v-prepared", 2, Some(id("v-14"))),
                idempotency_key: "prepare-key".into(),
                request_digest: "digest-prepare-key".into(),
                publication_id: String::new(),
                generation: 1,
            },
            sc,
        );
        let got = [
            bad_key.unwrap_err(),
            bad_digest.unwrap_err(),
            stale.unwrap_err(),
            bad_pub.unwrap_err(),
        ];
        assert_eq!(
            got,
            [InvalidSchema, InvalidSchema, StaleVersion, InvalidSchema],
            "SC-14 rejects",
        );

        assert!(
            db.read_current(&id("m-empty-key"), sc).unwrap().is_none(),
            "SC-14 no current"
        );
        let changes = db.list_changes(None, sc, 100).unwrap();
        assert!(
            !changes
                .records
                .iter()
                .any(|r| r.memory_id.as_str() == "m-empty-key"),
            "SC-14 no change"
        );
        assert!(
            db.resolve_idempotency("", "digest-", sc).unwrap().is_none(),
            "SC-14 no receipt"
        );
        assert_eq!(
            db.read_current(&id("m-14"), sc).unwrap().unwrap(),
            supplied,
            "SC-14 stale same",
        );
        assert!(
            db.publication_state("", sc).unwrap().is_none(),
            "SC-14 no pub"
        );
    }
    #[test]
    fn sc_09_conflicting_cas_writes_serialize_or_conflict_deterministically() {
        let path = temp_db_path("sc-09-cas");
        let s = scope();
        let sc = std::slice::from_ref(&s);
        let mut main = SqliteMemoryStorage::open(&path).unwrap();
        let mut earliest = None;

        for round in 0..20 {
            let mid = format!("m-cas-{round}");
            let base = format!("v-base-{round}");
            let br = commit_v1(&mut main, &mid, &base, &s);
            assert_eq!(br.resulting_version_id.as_str(), base, "SC-09 base");
            if earliest.is_none() {
                earliest = Some((mid.clone(), id(&base)));
            }

            let gate = Arc::new(Barrier::new(2));
            let a = {
                let (p, m, b) = (path.clone(), mid.clone(), Arc::clone(&gate));
                thread::spawn(move || cas_writer(p, m, round, "a", b))
            };
            let b = {
                let (p, m, b) = (path.clone(), mid.clone(), Arc::clone(&gate));
                thread::spawn(move || cas_writer(p, m, round, "b", b))
            };
            let ra = a.join().unwrap();
            let rb = b.join().unwrap();
            let oks = usize::from(ra.is_ok()) + usize::from(rb.is_ok());
            assert_eq!(oks, 1, "SC-09 one wins");
            match (&ra, &rb) {
                (Ok(_), Err(e)) | (Err(e), Ok(_)) => {
                    assert_eq!(e, &StaleVersion, "SC-09 loser");
                }
                _ => panic!("SC-09 winner/loser"),
            }
            let win = ra.as_ref().ok().or(rb.as_ref().ok()).unwrap();
            let wid = win.resulting_version_id.as_str();
            let aid = format!("v-a-{round}");
            let bid = format!("v-b-{round}");
            assert!(wid == aid || wid == bid, "SC-09 winner id");
            let cur = main.read_current(&id(&mid), sc).unwrap().unwrap();
            assert_eq!(cur.memory_version_id.as_str(), wid, "SC-09 current");
        }

        let (mid, old) = earliest.unwrap();
        let v = version(&mid, "v-old-expectation", 2, Some(old.clone()));
        let stale = main.commit_version(request(&mid, Some(old), v, "old-expectation-key"), sc);
        assert_eq!(stale.unwrap_err(), StaleVersion, "SC-09 old base");
        drop(main);
        remove_db_files(&path);
    }
    #[test]
    fn sc_14_storage_persists_only_supplied_cursor_and_identity() {
        sc14_storage();
    }
}
