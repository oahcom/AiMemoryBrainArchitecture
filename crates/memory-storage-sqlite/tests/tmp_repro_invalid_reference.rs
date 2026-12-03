//! TEMPORARY lane M20-BENCH-PANIC repro. Never commit.
//!
//! Mirrors `benchmarks/brain-bench/benches/calibration/mod.rs::write_fixture` and
//! `nt10.rs::multi_tenant_scan` exactly:
//!   * one fresh temp sqlite file per sample
//!   * 16 tenant scopes
//!   * create_memory + commit_version per tenant
//!   * memory ids from one process-global atomic sequence
//!
//! On the first create_memory error it dumps the full input, the DB state and
//! re-runs the raw INSERT on a second connection to surface the real SQLite
//! error that `StorageError::InvalidReference` is masking.

use std::sync::atomic::{AtomicU64, Ordering};

use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::{CommitRequest, MemoryStorage};
use memory_storage_sqlite::SqliteMemoryStorage;
use rusqlite::Connection;

const FIXED_TIMESTAMP: &str = "2026-12-01T00:00:00Z";
const FIXED_DIGEST: &str =
    "sha256:ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad";
const TENANT_COUNT: usize = 16;

static NEXT_ID: AtomicU64 = AtomicU64::new(0);

fn next_seq() -> u64 {
    NEXT_ID.fetch_add(1, Ordering::Relaxed)
}

fn next_id(prefix: &str) -> String {
    format!("{prefix}-{}", next_seq())
}

fn scope_for_tenant(tenant: &str) -> ScopeRef {
    ScopeRef {
        scope_id: OpaqueId::new(format!("scope-{tenant}")).expect("valid scope identity"),
        scope_kind: ScopeKind::User,
        namespace_key: tenant.to_owned(),
    }
}

fn database_path(label: &str) -> std::path::PathBuf {
    std::env::temp_dir().join(format!(
        "aimb-repro-{}-{label}-{}.sqlite",
        std::process::id(),
        next_seq(),
    ))
}

fn write_fixture(
    store: &mut SqliteMemoryStorage,
    memory_id: &str,
    scope: &ScopeRef,
) -> Result<OpaqueId, String> {
    let id = OpaqueId::new(memory_id).map_err(|e| format!("invalid memory identity: {e:?}"))?;
    let version_id = OpaqueId::new(format!("version-{memory_id}"))
        .map_err(|e| format!("invalid version identity: {e:?}"))?;

    let memory = Memory {
        memory_id: id.clone(),
        memory_kind: "fact".to_owned(),
        scope_refs: vec![scope.clone()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "standard".to_owned(),
        sensitivity: "normal".to_owned(),
        created_at: FIXED_TIMESTAMP.to_owned(),
        updated_at: FIXED_TIMESTAMP.to_owned(),
    };

    let revision = MemoryVersion {
        memory_version_id: version_id,
        memory_id: id.clone(),
        version_number: 1,
        parent_version_id: None,
        created_at: FIXED_TIMESTAMP.to_owned(),
        author_kind: "benchmark".to_owned(),
        change_reason: "initial".to_owned(),
        claims: Vec::new(),
        entity_refs: Vec::new(),
        relation_refs: Vec::new(),
        source_refs: Vec::new(),
        provenance_refs: Vec::new(),
        content_digest: FIXED_DIGEST.to_owned(),
        schema_version: "1".to_owned(),
    };

    store
        .create_memory(memory, std::slice::from_ref(scope))
        .map_err(|e| format!("create_memory failed: {e:?}"))?;

    store
        .commit_version(
            CommitRequest {
                memory_id: id.clone(),
                expected_current_version: None,
                new_version: revision,
                idempotency_key: format!("revision-{memory_id}"),
                request_digest: FIXED_DIGEST.to_owned(),
            },
            std::slice::from_ref(scope),
        )
        .map_err(|e| format!("commit_version failed: {e:?}"))?;

    Ok(id)
}

fn dump_state(path: &std::path::Path, memory_id: &str, scope: &ScopeRef) {
    println!("  db_path           = {}", path.display());
    println!("  db_exists         = {}", path.exists());
    for suffix in ["", "-wal", "-shm"] {
        let mut p = path.as_os_str().to_os_string();
        p.push(suffix);
        let p = std::path::PathBuf::from(p);
        println!(
            "  {:<4} exists={} len={:?}",
            if suffix.is_empty() { "db" } else { suffix },
            p.exists(),
            std::fs::metadata(&p).map(|m| m.len()).ok()
        );
    }
    println!("  memory_id         = {memory_id}");
    println!("  scope             = {:?}", scope);

    match Connection::open(path) {
        Ok(conn) => {
            let check: Result<String, _> =
                conn.query_row("PRAGMA quick_check", [], |r| r.get(0));
            println!("  quick_check       = {check:?}");
            let count: Result<i64, _> =
                conn.query_row("SELECT COUNT(*) FROM memories", [], |r| r.get(0));
            println!("  memories_rows     = {count:?}");
            // Replay the exact INSERT that storage maps to InvalidReference.
            let retry = conn.execute(
                "INSERT INTO memories(memory_id, scope_json, current_version_id, memory_json)
                 VALUES (?1, ?2, NULL, ?3)",
                rusqlite::params![memory_id, "[]", "{}"],
            );
            println!("  raw_insert_retry  = {retry:?}");
        }
        Err(error) => println!("  second_open       = Err({error:?})"),
    }
}

/// Mechanism proof: the bench names its temp DB with `std::process::id()` and a
/// process-local counter, and names its rows with the *same* counter. If a run
/// dies (or Windows refuses the delete because a handle is still open — see the
/// `aimb-nt10-68592-forget-index-4098.sqlite` leftover) the file survives. A
/// later bench process that gets the same PID walks the identical sequence, so
/// it re-inserts ids the leftover file already holds → PRIMARY KEY violation,
/// which `create_memory` reports as `Storage(InvalidReference)`.
#[test]
fn leftover_db_from_same_pid_gives_invalid_reference() {
    let path = std::env::temp_dir().join(format!(
        "aimb-repro-leftover-{}-tenant-scan.sqlite",
        std::process::id()
    ));
    for suffix in ["", "-wal", "-shm"] {
        let mut p = path.as_os_str().to_os_string();
        p.push(suffix);
        let _ = std::fs::remove_file(std::path::PathBuf::from(p));
    }

    // "First process": sample at sequence 0 writes 16 tenants.
    let scope0 = scope_for_tenant("tenant-0");
    {
        let mut store = SqliteMemoryStorage::open(&path).unwrap();
        for index in 0..TENANT_COUNT {
            let scope = scope_for_tenant(&format!("tenant-{index}"));
            let memory_name = next_id(&format!("tenant-{index}"));
            write_fixture(&mut store, &memory_name, &scope).expect("first process must succeed");
        }
    } // connection closed, but the file is intentionally NOT removed

    // "Second process with the recycled pid": the counter restarts at 0, so the
    // very first tenant reuses the id the leftover file already contains.
    NEXT_ID.store(0, Ordering::Relaxed);
    let memory_name = next_id("tenant-0");
    println!("replayed memory_id = {memory_name}");
    let mut store = SqliteMemoryStorage::open(&path).unwrap();
    let result = write_fixture(&mut store, &memory_name, &scope0);
    println!("replayed create_memory = {result:?}");

    // Same statement, second connection: show what storage is hiding.
    let conn = Connection::open(&path).unwrap();
    let raw = conn.execute(
        "INSERT INTO memories(memory_id, scope_json, current_version_id, memory_json)
         VALUES (?1, ?2, NULL, ?3)",
        rusqlite::params![memory_name, "[]", "{}"],
    );
    println!("raw INSERT            = {raw:?}");

    drop(store);
    let _ = std::fs::remove_file(&path);

    assert!(
        matches!(result, Err(ref e) if e.contains("InvalidReference")),
        "expected Storage(InvalidReference), got {result:?}"
    );
}

#[test]
fn minimal_panic_on_stale_db() {
    // Minimal panic-bearing form: same fixture parameters as
    // `multi_tenant_scan`, but the sqlite file is the one a previous run left
    // behind at the same (pid, label, sequence) path.
    let path = std::env::temp_dir().join(format!(
        "aimb-repro-minimal-{}-tenant-scan.sqlite",
        std::process::id()
    ));
    let _ = std::fs::remove_file(&path);

    NEXT_ID.store(0, Ordering::Relaxed);

    // First "run": sample 0 writes 16 tenants and the file is not removed.
    {
        let mut store = SqliteMemoryStorage::open(&path).unwrap();
        for index in 0..TENANT_COUNT {
            let scope = scope_for_tenant(&format!("tenant-{index}"));
            let memory_name = next_id(&format!("tenant-{index}"));
            write_fixture(&mut store, &memory_name, &scope).unwrap();
        }
    }

    // Second "run": counter restarts, same path, same ids.
    NEXT_ID.store(0, Ordering::Relaxed);
    let mut store = SqliteMemoryStorage::open(&path).unwrap();
    for index in 0..TENANT_COUNT {
        let scope = scope_for_tenant(&format!("tenant-{index}"));
        let memory_name = next_id(&format!("tenant-{index}"));
        println!("sample 0 tenant {index}: trying memory_id={memory_name}");
        write_fixture(&mut store, &memory_name, &scope).unwrap_or_else(|error| {
            panic!("nt10/multi_tenant_scan failed: sample 0 failed: {error}")
        });
    }
}

#[test]
fn repro_multi_tenant_scan_invalid_reference() {
    let outer_iterations: usize = std::env::var("REPRO_OUTER")
        .ok()
        .and_then(|v| v.parse().ok())
        .unwrap_or(200);

    let mut total_creates = 0usize;

    for outer in 0..outer_iterations {
        let path = database_path("tenant-scan");
        let scopes: Vec<ScopeRef> = (0..TENANT_COUNT)
            .map(|i| scope_for_tenant(&format!("tenant-{i}")))
            .collect();

        let mut store = match SqliteMemoryStorage::open(&path) {
            Ok(store) => store,
            Err(error) => {
                println!("outer {outer}: open failed: {error:?} path={}", path.display());
                continue;
            }
        };

        for (index, scope) in scopes.iter().enumerate() {
            let memory_name = next_id(&format!("tenant-{index}"));
            total_creates += 1;
            match write_fixture(&mut store, &memory_name, scope) {
                Ok(_) => {}
                Err(error) => {
                    println!("\n!!! FAILURE outer={outer} tenant={index} creates_so_far={total_creates}");
                    println!("  error             = {error}");
                    dump_state(&path, &memory_name, scope);
                    panic!("reproduced: {error}");
                }
            }
        }

        drop(store);
        let _ = std::fs::remove_file(&path);
        for suffix in ["-wal", "-shm"] {
            let mut p = path.as_os_str().to_os_string();
            p.push(suffix);
            let _ = std::fs::remove_file(std::path::PathBuf::from(p));
        }

        if outer % 25 == 0 {
            println!("outer {outer}: ok, total_creates={total_creates}");
        }
    }

    println!("no failure after {outer_iterations} outer iterations ({total_creates} create_memory calls)");
}
