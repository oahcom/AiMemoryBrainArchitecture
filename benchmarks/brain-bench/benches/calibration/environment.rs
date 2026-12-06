use std::path::PathBuf;
use std::process::Command;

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
    pub model_id: Option<String>,
    pub model_revision: Option<String>,
    pub target_dir: PathBuf,
    pub profile: String,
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

    let model_id = std::env::var("AIMB_BENCH_MODEL_ID")
        .ok()
        .filter(|value| !value.trim().is_empty());
    let model_revision = std::env::var("AIMB_BENCH_MODEL_REVISION")
        .ok()
        .filter(|value| !value.trim().is_empty());

    EnvironmentFingerprint {
        os: std::env::consts::OS.to_owned(),
        arch: std::env::consts::ARCH.to_owned(),
        cpu_count,
        rustc_version,
        sqlite_version: Some(rusqlite::version().to_owned()),
        model_id,
        model_revision,
        target_dir,
        profile,
    }
}
