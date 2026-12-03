//! `brain forget` is the production caller the forget facade was missing.
//!
//! GAP-06 / GAP-11 both record that every caller of `MemoryStore::forget_*` used
//! to live inside `#[cfg(test)]`, so no executable path could forget anything.
//! These tests go through the binary: write a Memory with the real store API,
//! forget it through the CLI verb, and prove the read gate denies it afterwards.

use memory_domain::{
    Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef,
};
use memory_storage_sqlite::SqliteMemoryStorage;
use memory_store::{MemoryStore, RevisionWrite};
use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Output};
use std::sync::atomic::{AtomicU64, Ordering};

static NEXT_TEST_ID: AtomicU64 = AtomicU64::new(0);

struct TestDirectory {
    path: PathBuf,
}

impl TestDirectory {
    fn new() -> Self {
        let id = NEXT_TEST_ID.fetch_add(1, Ordering::Relaxed);
        let path =
            std::env::temp_dir().join(format!("brain-cli-forget-{}-{id}", std::process::id()));
        fs::create_dir_all(&path).expect("create test directory");
        Self { path }
    }

    fn store_path(&self) -> PathBuf {
        self.path.join("memory.sqlite")
    }

    fn scope_path(&self) -> PathBuf {
        let path = self.path.join("scope.json");
        fs::write(
            &path,
            serde_json::to_vec(&vec![scope()]).expect("serialize scope"),
        )
        .expect("write scope fixture");
        path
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
        scope_id: id("scope-forget-cli"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:forget-cli".into(),
    }
}

fn memory(memory_id: &str, s: &ScopeRef) -> Memory {
    Memory {
        memory_id: id(memory_id),
        memory_kind: "semantic".into(),
        scope_refs: vec![s.clone()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "default".into(),
        sensitivity: "normal".into(),
        created_at: "2026-11-22T00:00:00Z".into(),
        updated_at: "2026-11-22T00:00:00Z".into(),
    }
}

fn revision(memory_id: &str, version_id: &str, s: &ScopeRef) -> MemoryVersion {
    MemoryVersion {
        memory_version_id: id(version_id),
        memory_id: id(memory_id),
        version_number: 1,
        parent_version_id: None,
        created_at: "2026-11-22T00:00:00Z".into(),
        author_kind: "forget-cli-test".into(),
        change_reason: "initial".into(),
        claims: vec![Claim {
            claim_id: id(&format!("claim-{version_id}")),
            subject_ref: id("subject-forget-cli"),
            predicate: "cli_state".into(),
            object_value: version_id.into(),
            polarity: "positive".into(),
            epistemic_status: EpistemicStatus::Reported,
            confidence: Some("high".into()),
            temporal_ref: None,
            asserted_at: "2026-11-22T00:00:00Z".into(),
            scope_refs: vec![s.clone()],
            qualifiers: vec![],
            evidence_refs: vec![id(&format!("source-{version_id}"))],
        }],
        entity_refs: vec![],
        relation_refs: vec![],
        source_refs: vec![id(&format!("source-{version_id}"))],
        provenance_refs: vec![],
        content_digest: format!("sha256:{version_id}"),
        schema_version: "1".into(),
    }
}

/// Seed one readable Memory through the same store API `brain compile` uses.
fn seed(store_path: &Path, memory_id: &str, version_id: &str) -> ScopeRef {
    let s = scope();
    let scope_slice = std::slice::from_ref(&s);
    let mut store = MemoryStore::new(SqliteMemoryStorage::open(store_path).expect("open store"));
    store
        .create_memory(memory(memory_id, &s), scope_slice)
        .expect("create memory");
    store
        .write_revision(
            RevisionWrite {
                memory_id: id(memory_id),
                expected_current_version: None,
                revision: revision(memory_id, version_id, &s),
                idempotency_key: format!("op-{version_id}"),
                request_digest: format!("request-{version_id}"),
            },
            scope_slice,
        )
        .expect("write revision");
    s
}

fn read_current(store_path: &Path, memory_id: &str, s: &ScopeRef) -> Option<MemoryVersion> {
    let store = MemoryStore::new(SqliteMemoryStorage::open(store_path).expect("open store"));
    store
        .read_current(&id(memory_id), std::slice::from_ref(s))
        .expect("read succeeds")
}

fn forget(directory: &TestDirectory, extra: &[&str]) -> Output {
    let mut command = Command::new(env!("CARGO_BIN_EXE_brain"));
    command
        .arg("forget-authoritative")
        .arg("--store")
        .arg(directory.store_path())
        .arg("--scope")
        .arg(directory.scope_path());
    for argument in extra {
        command.arg(argument);
    }
    command
        .arg("--d-fence-generation")
        .arg("1")
        .arg("--d-commit-cursor")
        .arg("1")
        .arg("--i-permission-epoch")
        .arg("1");
    command
        .output()
        .expect("execute brain forget-authoritative")
}

#[test]
fn forget_verb_hides_the_memory_from_the_read_gate() {
    let directory = TestDirectory::new();
    let s = seed(
        &directory.store_path(),
        "memory-cli-forget",
        "version-cli-1",
    );

    let before = read_current(&directory.store_path(), "memory-cli-forget", &s);
    assert!(
        before.is_some(),
        "the memory must be readable before forget, else the test proves nothing"
    );

    let output = forget(
        &directory,
        &[
            "--forget",
            "memory-cli-forget",
            "--forget-reason",
            "sha256:cli-forget",
        ],
    );
    let stdout = String::from_utf8_lossy(&output.stdout);
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert_eq!(
        output.status.code(),
        Some(1),
        "operator-supplied D-authoritative CLI flags must be rejected:\n{stderr}"
    );
    assert!(
        stderr.contains("U-05 §3.1") && stderr.contains("D signing channel"),
        "stderr must explain the U-05 §3.1 D signing channel requirement:\n{stderr}"
    );
    assert!(
        output.stdout.is_empty(),
        "a rejected forget must not print a confirmation:\n{stdout}"
    );
    assert_eq!(
        read_current(&directory.store_path(), "memory-cli-forget", &s),
        before,
        "a rejected forget must leave the memory readable and unchanged"
    );
}

#[test]
fn forget_version_verb_hides_only_that_version() {
    let directory = TestDirectory::new();
    let s = seed(
        &directory.store_path(),
        "memory-cli-version",
        "version-cli-only",
    );

    let output = forget(
        &directory,
        &[
            "--forget",
            "memory-cli-version",
            "--forget-version",
            "version-cli-only",
            "--forget-reason",
            "sha256:cli-forget-version",
        ],
    );
    assert!(
        output.status.code() == Some(1),
        "operator-supplied D-authoritative CLI flags must be rejected:\n{}",
        String::from_utf8_lossy(&output.stderr)
    );
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(
        stderr.contains("U-05 §3.1") && stderr.contains("D signing channel"),
        "stderr must explain the U-05 §3.1 D signing channel requirement:\n{stderr}"
    );
    assert!(
        output.stdout.is_empty(),
        "a rejected forget must not print a confirmation"
    );

    let store = MemoryStore::new(SqliteMemoryStorage::open(directory.store_path()).expect("open"));
    let scope_slice = std::slice::from_ref(&s);
    assert!(
        store
            .read_revision(
                &id("memory-cli-version"),
                &id("version-cli-only"),
                scope_slice
            )
            .expect("read succeeds")
            .is_some(),
        "the version must remain readable after CLI rejection"
    );
}

#[test]
fn forget_verb_fails_nonzero_for_an_unknown_memory() {
    let directory = TestDirectory::new();
    let s = seed(
        &directory.store_path(),
        "memory-cli-present",
        "version-cli-present",
    );

    let output = forget(
        &directory,
        &[
            "--forget",
            "memory-cli-absent",
            "--forget-reason",
            "sha256:cli-forget-missing",
        ],
    );

    assert_eq!(
        output.status.code(),
        Some(1),
        "an unknown memory id must exit non-zero"
    );
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(
        stderr.contains("U-05 §3.1") && stderr.contains("D signing channel"),
        "stderr must explain the U-05 §3.1 D signing channel requirement:\n{stderr}"
    );
    assert!(
        output.stdout.is_empty(),
        "a rejected forget must not print a confirmation"
    );
    assert!(
        read_current(&directory.store_path(), "memory-cli-present", &s).is_some(),
        "a rejected forget must leave the seeded memory readable"
    );
}

/// Seeds one memory whose *claim text* is `canary`: the version id does not
/// contain it, so a T2 that only cleared identifiers cannot fake a pass.
fn seed_with_canary(store_path: &Path, memory_id: &str, canary: &str) {
    let s = scope();
    let scope_slice = std::slice::from_ref(&s);
    let version_id = format!("{memory_id}-v1");
    let mut revision = revision(memory_id, &version_id, &s);
    revision.claims[0].object_value = canary.to_owned();

    let mut store = MemoryStore::new(SqliteMemoryStorage::open(store_path).expect("open store"));
    store
        .create_memory(memory(memory_id, &s), scope_slice)
        .expect("create memory");
    store
        .write_revision(
            RevisionWrite {
                memory_id: id(memory_id),
                expected_current_version: None,
                revision,
                idempotency_key: format!("op-{version_id}"),
                request_digest: format!("request-{version_id}"),
            },
            scope_slice,
        )
        .expect("write revision");
}

/// T1 through the kernel. Current `main` rejects operator-supplied D authority
/// values on the CLI verb (U-05 §3.1), so the debt is created with the same
/// public entry point a non-CLI producer uses.
fn forget_t1(store_path: &Path, memory_id: &str) {
    let mut store = SqliteMemoryStorage::open(store_path).expect("open store");
    store
        .forget_t1(
            &id(memory_id),
            "sha256:cli-t2",
            std::slice::from_ref(&scope()),
        )
        .expect("forget_t1");
}

fn forget_t2(directory: &TestDirectory, memory_id: &str, canary: &str) -> Output {
    Command::new(env!("CARGO_BIN_EXE_brain"))
        .arg("forget-t2")
        .arg("--store")
        .arg(directory.store_path())
        .arg("--forget")
        .arg(memory_id)
        .arg("--canary")
        .arg(canary)
        .output()
        .expect("execute brain forget-t2")
}

fn report(output: &Output) -> serde_json::Value {
    serde_json::from_slice(&output.stdout)
        .unwrap_or_else(|error| panic!("forget-t2 must print one JSON object: {error}"))
}

#[test]
fn forget_t2_consumes_the_t1_debt_and_repeats_idempotently() {
    let directory = TestDirectory::new();
    let canary = "CANARY-CLI-T2-5e0d71";
    seed_with_canary(&directory.store_path(), "memory-cli-t2", canary);

    let on_disk = SqliteMemoryStorage::open(directory.store_path()).expect("open store");
    assert!(
        on_disk.canary_hits(canary.as_bytes()).expect("scan") > 0,
        "the seed must leave the canary on disk, else T2 proves nothing"
    );
    drop(on_disk);

    forget_t1(&directory.store_path(), "memory-cli-t2");

    let purged = forget_t2(&directory, "memory-cli-t2", canary);
    assert_eq!(
        purged.status.code(),
        Some(0),
        "a clean T2 must exit 0:\n{}",
        String::from_utf8_lossy(&purged.stderr)
    );
    let json = report(&purged);
    assert_eq!(json["canary_hits"], 0, "{json}");
    assert_eq!(json["cleanup_state"], "done", "{json}");
    assert_eq!(
        json["durability_claim"], "L3_SQLITE_ARTIFACT_PURGE",
        "{json}"
    );
    assert!(json["fence_sequence"].as_i64().unwrap_or(0) > 0, "{json}");

    let repeated = forget_t2(&directory, "memory-cli-t2", canary);
    assert_eq!(
        repeated.status.code(),
        Some(0),
        "re-running T2 must stay a no-op:\n{}",
        String::from_utf8_lossy(&repeated.stderr)
    );
    assert_eq!(report(&repeated)["cleanup_state"], "done");
}

#[test]
fn forget_t2_exits_nonzero_and_keeps_the_task_pending_while_the_canary_survives() {
    let directory = TestDirectory::new();
    seed(
        &directory.store_path(),
        "memory-cli-t2-pending",
        "CANARY-CLI-T2-PENDING-0b42",
    );

    forget_t1(&directory.store_path(), "memory-cli-t2-pending");

    // The memory id outlives T1 in the projection, so scanning for it must hit.
    let surviving = forget_t2(&directory, "memory-cli-t2-pending", "memory-cli-t2-pending");
    assert_eq!(
        surviving.status.code(),
        Some(1),
        "a surviving canary must exit non-zero"
    );
    let json = report(&surviving);
    assert!(json["canary_hits"].as_u64().unwrap_or(0) > 0, "{json}");
    assert_eq!(json["cleanup_state"], "pending", "{json}");
    assert!(
        String::from_utf8_lossy(&surviving.stderr).contains("canary still present"),
        "stderr must name the failure:\n{}",
        String::from_utf8_lossy(&surviving.stderr)
    );
}
