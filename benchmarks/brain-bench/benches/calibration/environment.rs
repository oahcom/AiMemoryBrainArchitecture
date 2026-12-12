use rusqlite::{Connection, OpenFlags};
use std::path::{Path, PathBuf};
use std::process::Command;

/// SQLite runtime diagnostics via dev-dependency `rusqlite` (Issue #2699 OQ-2).
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SqliteRuntimeProbe {
    pub version: String,
    pub compile_options: Vec<String>,
    pub journal_mode: Option<String>,
    pub synchronous: Option<i64>,
    pub foreign_keys: Option<i64>,
    pub busy_timeout: Option<i64>,
    pub secure_delete: Option<i64>,
    pub wal_autocheckpoint: Option<i64>,
}

/// Best-effort description of the environment in which a calibration run executes.
///
/// Fields that cannot be detected are represented by `None` or a conservative
/// fallback value. This fingerprint is diagnostic metadata, not a host attestation.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct EnvironmentFingerprint {
    pub os: String,
    pub arch: String,
    pub cpu_count: Option<usize>,
    pub rustc_version: Option<String>,
    pub sqlite_version: Option<String>,
    pub sqlite_probe: Option<SqliteRuntimeProbe>,
    pub target_dir: PathBuf,
    pub profile: String,
}

pub fn probe_sqlite(path: Option<&Path>) -> Option<SqliteRuntimeProbe> {
    let conn = match path {
        Some(p) => Connection::open_with_flags(
            p,
            OpenFlags::SQLITE_OPEN_READ_ONLY | OpenFlags::SQLITE_OPEN_NO_MUTEX,
        )
        .ok()?,
        None => Connection::open_in_memory().ok()?,
    };
    let version = conn
        .query_row("SELECT sqlite_version()", [], |r| r.get::<_, String>(0))
        .unwrap_or_else(|_| rusqlite::version().to_owned());
    let compile_options = conn
        .prepare("PRAGMA compile_options")
        .ok()
        .and_then(|mut s| {
            s.query_map([], |r| r.get::<_, String>(0))
                .ok()
                .map(|rows| rows.filter_map(Result::ok).collect())
        })
        .unwrap_or_default();
    let qs = |p: &str| conn.query_row(p, [], |r| r.get::<_, String>(0)).ok();
    let qi = |p: &str| conn.query_row(p, [], |r| r.get::<_, i64>(0)).ok();
    Some(SqliteRuntimeProbe {
        version,
        compile_options,
        journal_mode: qs("PRAGMA journal_mode"),
        synchronous: qi("PRAGMA synchronous"),
        foreign_keys: qi("PRAGMA foreign_keys"),
        busy_timeout: qi("PRAGMA busy_timeout"),
        secure_delete: qi("PRAGMA secure_delete"),
        wal_autocheckpoint: qi("PRAGMA wal_autocheckpoint"),
    })
}

/// Captures available environment metadata without making capture failures fatal.
pub fn capture() -> EnvironmentFingerprint {
    let cpu_count = std::thread::available_parallelism().ok().map(usize::from);

    let rustc_version = Command::new("rustc")
        .arg("--version")
        .output()
        .ok()
        .filter(|output| output.status.success())
        .and_then(|output| String::from_utf8(output.stdout).ok())
        .map(|version| version.trim().to_owned())
        .filter(|version| !version.is_empty());

    let target_dir = std::env::var_os("CARGO_TARGET_DIR")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("target"));

    let profile = std::env::var("PROFILE")
        .ok()
        .or_else(|| option_env!("PROFILE").map(str::to_owned))
        .filter(|value| !value.trim().is_empty())
        .unwrap_or_else(|| "unknown".to_owned());

    let sqlite_probe = probe_sqlite(None);
    let sqlite_version = sqlite_probe
        .as_ref()
        .map(|p| p.version.clone())
        .or_else(|| Some(rusqlite::version().to_owned()));

    EnvironmentFingerprint {
        os: std::env::consts::OS.to_owned(),
        arch: std::env::consts::ARCH.to_owned(),
        cpu_count,
        rustc_version,
        sqlite_version,
        sqlite_probe,
        target_dir,
        profile,
    }
}
