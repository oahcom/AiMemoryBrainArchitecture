//! Real-compilation probe harness shared by the RT-04 and RT-17 tests.
//!
//! A negative case here is a snippet handed to `rustc` against the workspace's
//! just-built rlibs. The test fails if the snippet compiles, so "the type is
//! unforgeable" is proven by the compiler, not by a comment.

#![allow(dead_code)]

use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::OnceLock;

fn artifact_dirs() -> &'static [PathBuf] {
    static DIRS: OnceLock<Vec<PathBuf>> = OnceLock::new();

    DIRS.get_or_init(|| {
        let root = std::env::var_os("CARGO_TARGET_DIR")
            .map(PathBuf::from)
            .or_else(|| {
                std::env::current_exe().ok().and_then(|exe| {
                    exe.ancestors()
                        .find(|path| {
                            matches!(
                                path.file_name().and_then(|name| name.to_str()),
                                Some("debug" | "release")
                            )
                        })
                        .and_then(Path::parent)
                        .map(Path::to_path_buf)
                })
            })
            .unwrap_or_else(|| Path::new(env!("CARGO_MANIFEST_DIR")).join("../../target"));
        let mut found = Vec::new();
        let mut stack = vec![root];

        while let Some(dir) = stack.pop() {
            let Ok(entries) = std::fs::read_dir(&dir) else {
                continue;
            };
            let mut has_artifact = false;
            for entry in entries.flatten() {
                let path = entry.path();
                if path.is_dir() {
                    stack.push(path);
                } else if path.extension().is_some_and(|ext| {
                    matches!(
                        ext.to_str(),
                        Some("rlib" | "rmeta" | "dll" | "so" | "dylib")
                    )
                }) {
                    has_artifact = true;
                }
            }
            if has_artifact {
                found.push(dir);
            }
        }

        found
    })
}

/// One directory holding every rlib the workspace produced.
///
/// Rustc resolves a crate's transitive dependencies by exact metadata hash, so
/// every rlib is copied (several feature variants may share a crate name) and
/// only the `--extern` roots are pinned by path.
fn staging_dir() -> &'static PathBuf {
    static STAGING: OnceLock<PathBuf> = OnceLock::new();

    STAGING.get_or_init(|| {
        let dir = std::env::temp_dir().join(format!("rt-probe-{}", std::process::id()));
        std::fs::create_dir_all(&dir).expect("create staging dir");

        for source in artifact_dirs()
            .iter()
            .flat_map(|dir| std::fs::read_dir(dir).into_iter().flatten().flatten())
            .map(|entry| entry.path())
            .filter(|path| {
                path.extension().is_some_and(|ext| {
                    matches!(
                        ext.to_str(),
                        Some("rlib" | "rmeta" | "dll" | "so" | "dylib")
                    )
                })
            })
        {
            let target = dir.join(source.file_name().expect("rlib file name"));
            let _ = std::fs::copy(&source, target);
        }

        dir
    })
}

/// Newest rlib for `krate` on the staging path.
fn rlib_for(krate: &str) -> Option<PathBuf> {
    let prefix = format!("lib{krate}-");
    std::fs::read_dir(staging_dir())
        .ok()?
        .flatten()
        .map(|entry| entry.path())
        .filter(|path| {
            path.file_name()
                .and_then(|name| name.to_str())
                .is_some_and(|name| name.starts_with(&prefix) && name.ends_with(".rlib"))
        })
        .max_by_key(|path| {
            std::fs::metadata(path)
                .and_then(|meta| meta.modified())
                .ok()
        })
}

/// Compiles `source` with `externs` injected as `--extern` roots.
pub fn compile(source: &str, externs: &[&str]) -> Result<(), String> {
    static SEQ: AtomicUsize = AtomicUsize::new(0);

    let dir = std::env::temp_dir().join(format!(
        "rt-probe-src-{}-{}",
        std::process::id(),
        SEQ.fetch_add(1, Ordering::Relaxed)
    ));
    std::fs::create_dir_all(&dir).expect("create temp dir");
    let source_path = dir.join("snippet.rs");
    std::fs::write(&source_path, source).expect("write snippet");

    let mut command = Command::new(std::env::var("RUSTC").unwrap_or_else(|_| "rustc".to_owned()));
    command
        .arg("--edition=2021")
        .arg("--crate-type=lib")
        .arg("--emit=metadata")
        .arg("-L")
        .arg(staging_dir());

    for krate in externs {
        match rlib_for(krate) {
            Some(path) => {
                command
                    .arg("--extern")
                    .arg(format!("{krate}={}", path.display()));
            }
            None => {
                let _ = std::fs::remove_dir_all(&dir);
                return Err(format!("missing rlib for `{krate}`; build it first"));
            }
        }
    }

    let output = command
        .arg("-o")
        .arg(dir.join("snippet.rmeta"))
        .arg(&source_path)
        .output()
        .expect("run rustc");

    let _ = std::fs::remove_dir_all(&dir);

    if output.status.success() {
        Ok(())
    } else {
        Err(String::from_utf8_lossy(&output.stderr).into_owned())
    }
}

pub fn rejects(source: &str, externs: &[&str]) {
    assert!(
        compile(source, externs).is_err(),
        "snippet must not compile but did:\n{source}"
    );
}

pub fn accepts(source: &str, externs: &[&str]) {
    if let Err(stderr) = compile(source, externs) {
        panic!("snippet must compile but did not:\n{source}\n{stderr}");
    }
}

/// Guards the harness itself: a green probe suite must not mean `rustc` never
/// ran, so every suite asserts one positive and one negative snippet first.
pub fn self_check(externs: &[&str]) {
    accepts("pub fn ok() -> u64 { 1 }\n", externs);
    rejects("pub fn broken() -> u64 { missing_symbol() }\n", externs);
}
