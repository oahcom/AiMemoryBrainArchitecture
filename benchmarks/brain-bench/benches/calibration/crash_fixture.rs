//! Independent child-process SIGKILL fixture for NT-10.8 `process-crash recovery` (Issue #2699 OQ-6).

use super::{benchmark_scope, next_id, write_fixture, TemporaryDatabase};
use memory_domain::OpaqueId;
use memory_storage_sqlite::{RecoveryProfile, SqliteMemoryStorage};
use memory_store::MemoryStore;
use rusqlite::{Connection, OpenFlags};
use std::io::{BufRead, BufReader, Write};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::time::{Duration, Instant};

const DB_ENV: &str = "BRAIN_BENCH_NT10_CRASH_CHILD_DB";
const MEM_ENV: &str = "BRAIN_BENCH_NT10_CRASH_CHILD_MEMORY";
const READY: &str = "READY:";

pub fn maybe_run_crash_child() -> Option<i32> {
    let db = std::env::var_os(DB_ENV)?;
    let mem = std::env::var(MEM_ENV).ok().filter(|s| !s.is_empty())?;
    match run_child(PathBuf::from(db), &mem) {
        Ok(()) => Some(0),
        Err(e) => {
            eprintln!("process-crash child failed: {e}");
            Some(1)
        }
    }
}

fn ro_open(path: &Path) -> Result<Connection, String> {
    let flags = OpenFlags::SQLITE_OPEN_READ_ONLY | OpenFlags::SQLITE_OPEN_NO_MUTEX;
    Connection::open_with_flags(path, flags).map_err(|e| format!("probe open: {e}"))
}

fn run_child(db: PathBuf, mem: &str) -> Result<(), String> {
    let mut store =
        MemoryStore::new(SqliteMemoryStorage::open(&db).map_err(|e| format!("open: {e:?}"))?);
    write_fixture(&mut store, mem, &benchmark_scope())?;
    let conn = ro_open(&db)?;
    let mut stmt = conn
        .prepare("SELECT commit_sequence FROM commit_log ORDER BY commit_sequence ASC")
        .map_err(|e| format!("{e}"))?;
    let seqs: Vec<u64> = stmt
        .query_map([], |r| r.get::<_, i64>(0))
        .map_err(|e| format!("{e}"))?
        .map(|r| {
            r.map_err(|e| format!("{e}"))
                .and_then(|v| u64::try_from(v).map_err(|_| format!("bad seq {v}")))
        })
        .collect::<Result<_, _>>()?;
    if seqs.is_empty() {
        return Err("commit_log empty".into());
    }
    let uncommitted = Connection::open(&db).map_err(|e| format!("conn: {e}"))?;
    uncommitted
        .execute_batch("BEGIN IMMEDIATE;")
        .map_err(|e| format!("BEGIN IMMEDIATE: {e}"))?;
    println!(
        "{READY}{}",
        seqs.iter()
            .map(u64::to_string)
            .collect::<Vec<_>>()
            .join(",")
    );
    std::io::stdout()
        .flush()
        .map_err(|e| format!("flush: {e}"))?;
    loop {
        std::thread::sleep(Duration::from_secs(60));
        std::hint::black_box((&store, &uncommitted));
    }
}

pub fn run_process_crash_recovery_once() -> Result<Duration, String> {
    run_process_crash_recovery_with_args(&[])
}

pub fn run_process_crash_recovery_with_args(args: &[&str]) -> Result<Duration, String> {
    let db = TemporaryDatabase::new("process-crash-recovery");
    let mem = next_id("process-crash");
    let mut child = Command::new(std::env::current_exe().map_err(|e| format!("{e}"))?)
        .args(args)
        .env(DB_ENV, db.path())
        .env(MEM_ENV, &mem)
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| format!("spawn: {e}"))?;
    let mut reader = BufReader::new(child.stdout.take().ok_or("no stdout")?);
    let mut line = String::new();
    let expected: Vec<u64> = loop {
        line.clear();
        if reader
            .read_line(&mut line)
            .map_err(|e| format!("read READY: {e}"))?
            == 0
        {
            let _ = child.kill();
            let out = child.wait_with_output().map_err(|e| format!("wait: {e}"))?;
            return Err(format!(
                "child exited early ({}): {}",
                out.status,
                String::from_utf8_lossy(&out.stderr).trim()
            ));
        }
        if let Some(rest) = line.trim().strip_prefix(READY) {
            break rest
                .split(',')
                .filter(|s| !s.is_empty())
                .map(|s| s.parse::<u64>().map_err(|e| format!("parse {s:?}: {e}")))
                .collect::<Result<_, _>>()?;
        }
    };
    if expected.is_empty() {
        let _ = child.kill();
        let _ = child.wait();
        return Err("empty seqs".into());
    }
    child.kill().map_err(|e| format!("SIGKILL: {e}"))?;
    if child.wait().map_err(|e| format!("wait: {e}"))?.success() {
        return Err("child exited cleanly".into());
    }

    let started = Instant::now();
    let mut storage = db.open_storage()?;
    let report = storage
        .reconcile_recovery(&expected, RecoveryProfile::strict_local())
        .map_err(|e| format!("{e:?}"))?;
    if !report.profile_satisfied
        || !report.lost_committed_sequences.is_empty()
        || report.recovered_sequences != expected
    {
        return Err(format!("recovery mismatch: {report:?}"));
    }
    let store = MemoryStore::new(storage);
    let id = OpaqueId::new(mem).map_err(|e| format!("{e:?}"))?;
    if store
        .read_current(&id, std::slice::from_ref(&benchmark_scope()))
        .map_err(|e| format!("{e:?}"))?
        .is_none()
    {
        return Err("committed memory missing after SIGKILL".into());
    }
    let elapsed = started.elapsed();
    let integrity: String = ro_open(db.path())?
        .query_row("PRAGMA integrity_check", [], |r| r.get(0))
        .map_err(|e| format!("{e}"))?;
    if integrity != "ok" {
        return Err(format!("integrity_check failed: {integrity}"));
    }
    Ok(elapsed)
}
