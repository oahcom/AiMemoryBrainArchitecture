//! Real-compilation probe harness shared by the RT-04 and RT-17 tests.
//!
//! A negative case here is a snippet handed to `rustc` against the workspace's
//! just-built rlibs. The test fails if the snippet compiles, so "the type is
//! unforgeable" is proven by the compiler, not by a comment.
//!
//! ## Why the rlib choice is not just "the newest file"
//!
//! One Cargo target directory holds several feature variants of the same
//! crate (`memory-runtime`/`memory-authorization` are built with and without
//! `test-fixtures` by different test targets). Two things follow:
//!
//! * the variant timestamps of the *staged copies* are useless: `fs::copy`
//!   rewrites the modification time on some platforms and keeps it on others,
//!   so ordering by the copy is order-of-iteration dependent;
//! * picking each crate independently can pair a `memory-runtime` built
//!   against one `memory-authorization` with the other one, which rustc
//!   rejects as "multiple different versions of crate".
//!
//! So the source modification time is used only as a *candidate ordering hint*
//! and the actual admission condition is a compile probe of the fixture
//! entrance that the snippets below rely on. No combination passes the probe
//! means a hard failure, never a silent fallback.

#![allow(dead_code)]

use std::collections::BTreeMap;
use std::ffi::OsString;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::OnceLock;
use std::time::SystemTime;

/// Upper bound on the number of candidate combinations probed. Exceeding it is
/// a hard failure: an unbounded search would turn a broken target tree into a
/// slow one instead of a loud one.
const MAX_COMBINATIONS: usize = 64;

/// The single snippet that gates candidate admission.
///
/// It must cover every cross-crate fixture entrance the probes in this file
/// use, because a variant that satisfies one of them but not the other is
/// exactly the failure mode this harness has to reject.
const ADMISSION_PROBE: &str = "\
pub fn probe_authorization() -> Result<memory_authorization::AuthorizationEvidence, memory_authorization::AuthorizationEvidenceError> {
    memory_authorization::issue_for_test(
        \"probe\",
        \"probe-tenant\",
        vec![memory_domain::ScopeRef {
            scope_id: memory_domain::OpaqueId::new(\"probe-scope\").unwrap(),
            scope_kind: memory_domain::ScopeKind::User,
            namespace_key: \"user\".to_owned(),
        }],
        memory_authorization::AuthorizationOperation::MemoryReadVersion,
        memory_authorization::PermissionEpoch::new(1),
    )
}
pub fn probe_fence() -> Result<memory_runtime::ForgetFenceEvidence, memory_runtime::ForgetFenceEvidenceError> {
    memory_runtime::issue_fence_for_test(
        memory_authorization::AuthorizationResourceRef::new(\"probe\").unwrap(),
        memory_authorization::forget_fence::FenceOperation::Read,
        memory_authorization::PermissionEpoch::new(1),
        1,
    )
}
";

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

/// One staged rlib variant plus the metadata used to order it.
#[derive(Clone, Debug)]
struct Candidate {
    name: OsString,
    source_mtime: Option<SystemTime>,
}

/// Candidate ordering: source modification time descending, then file name
/// ascending. The name tie-break is what makes equal timestamps deterministic;
/// the input order (and therefore `read_dir` order) never matters.
fn order_candidates(candidates: &mut [Candidate]) {
    candidates.sort_by(|left, right| {
        right
            .source_mtime
            .cmp(&left.source_mtime)
            .then_with(|| left.name.cmp(&right.name))
    });
}

struct Staging {
    dir: PathBuf,
    by_crate: BTreeMap<String, Vec<Candidate>>,
}

fn crate_of(file_name: &str) -> Option<String> {
    let stem = file_name.strip_prefix("lib")?;
    let stem = stem.strip_suffix(".rlib")?;
    let (krate, _hash) = stem.rsplit_once('-')?;

    Some(krate.to_owned())
}

/// Copies every workspace artifact into one directory and indexes the rlib
/// candidates per crate.
///
/// Every rlib is copied (several feature variants may share a crate name) and
/// only the `--extern` roots are pinned by path; rustc resolves a crate's
/// transitive dependencies by exact metadata hash against `-L <staging>`.
fn staging() -> &'static Staging {
    static STAGING: OnceLock<Staging> = OnceLock::new();

    STAGING.get_or_init(|| {
        let dir = std::env::temp_dir().join(format!("rt-probe-{}", std::process::id()));
        std::fs::create_dir_all(&dir).expect("create staging dir");

        let mut by_crate: BTreeMap<String, Vec<Candidate>> = BTreeMap::new();
        let mut seen: BTreeMap<String, ()> = BTreeMap::new();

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
            let file_name = source.file_name().expect("rlib file name").to_owned();
            let staged = dir.join(&file_name);
            let _ = std::fs::copy(&source, &staged);

            let Some(krate) = file_name.to_str().and_then(crate_of) else {
                continue;
            };

            let key = file_name.to_string_lossy().into_owned();
            if seen.insert(key, ()).is_some() {
                continue;
            }

            let source_mtime = std::fs::metadata(&source)
                .and_then(|meta| meta.modified())
                .ok();
            by_crate.entry(krate).or_default().push(Candidate {
                name: file_name,
                source_mtime,
            });
        }

        for candidates in by_crate.values_mut() {
            order_candidates(candidates);
        }

        Staging { dir, by_crate }
    })
}

fn staging_dir() -> &'static Path {
    &staging().dir
}

fn stage_dir_for(source: &Path, dir: &Path) -> PathBuf {
    dir.join(source.file_name().expect("staged file name"))
}

/// Compiles `source` with the given `--extern` roots; `-L` always points at the
/// staging directory so transitive dependencies resolve by metadata hash.
fn compile_with(
    source: &str,
    externs: &BTreeMap<String, PathBuf>,
    tag: &str,
) -> Result<(), String> {
    static SEQ: AtomicUsize = AtomicUsize::new(0);

    let dir = std::env::temp_dir().join(format!(
        "rt-probe-src-{}-{}-{}",
        std::process::id(),
        tag,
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

    for (krate, path) in externs {
        command
            .arg("--extern")
            .arg(format!("{krate}={}", path.display()));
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

fn extern_map(indices: &BTreeMap<String, usize>) -> BTreeMap<String, PathBuf> {
    let staging = staging();
    let mut externs = BTreeMap::new();

    for (krate, candidates) in &staging.by_crate {
        let index = indices.get(krate).copied().unwrap_or(0);
        let candidate = candidates
            .get(index)
            .unwrap_or_else(|| panic!("no candidate #{index} for `{krate}`"));
        externs.insert(
            krate.clone(),
            stage_dir_for(Path::new(&candidate.name), &staging.dir),
        );
    }

    externs
}

/// Resolves one `--extern` set whose feature combination actually satisfies the
/// admission probe.
///
/// Candidate order is only a preference: the compile probe decides. When no
/// combination compiles, this panics with the last probe error instead of
/// continuing with a set that is known to be incoherent.
fn resolve_externs() -> &'static BTreeMap<String, PathBuf> {
    static RESOLVED: OnceLock<BTreeMap<String, PathBuf>> = OnceLock::new();

    RESOLVED.get_or_init(|| {
        let staging = staging();
        let ambiguous: Vec<&String> = staging
            .by_crate
            .iter()
            .filter(|(_, candidates)| candidates.len() > 1)
            .map(|(krate, _)| krate)
            .collect();

        let combinations: usize = ambiguous
            .iter()
            .map(|krate| staging.by_crate[*krate].len())
            .product::<usize>()
            .max(1);

        assert!(
            combinations <= MAX_COMBINATIONS,
            "{} candidate combinations exceed the {MAX_COMBINATIONS} probe limit; refusing to guess",
            combinations
        );

        let mut indices: BTreeMap<String, usize> =
            staging.by_crate.keys().map(|krate| (krate.clone(), 0)).collect();
        let mut last_error = String::from("no candidate combination was probed");

        for _ in 0..combinations {
            let externs = extern_map(&indices);

            match compile_with(ADMISSION_PROBE, &externs, "admission") {
                Ok(()) => return externs,
                Err(stderr) => last_error = stderr,
            }

            // Mixed-radix advance with the first ambiguous crate varying
            // fastest. Every combination is reachable and the order is fixed.
            for krate in &ambiguous {
                let len = staging.by_crate[*krate].len();
                let slot = indices.get_mut(*krate).expect("index slot");
                *slot += 1;
                if *slot < len {
                    break;
                }
                *slot = 0;
            }
        }

        let inventory: Vec<String> = staging
            .by_crate
            .iter()
            .map(|(krate, candidates)| {
                let names: Vec<String> = candidates
                    .iter()
                    .map(|candidate| candidate.name.to_string_lossy().into_owned())
                    .collect();
                format!("{krate}: [{}]", names.join(", "))
            })
            .collect();

        panic!(
            "no rlib candidate combination satisfies the fixture admission probe; \
             refusing to run snippets against an incoherent target tree.\n\
             candidates: {}\n\
             last probe error:\n{}",
            inventory.join("; "),
            last_error
        );
    })
}

/// Returns the admitted rlib for `krate`.
fn rlib_for(krate: &str) -> Option<PathBuf> {
    resolve_externs().get(krate).cloned()
}

/// Compiles `source` with `externs` injected as `--extern` roots.
pub fn compile(source: &str, externs: &[&str]) -> Result<(), String> {
    let mut resolved = BTreeMap::new();

    for krate in externs {
        match rlib_for(krate) {
            Some(path) => {
                resolved.insert((*krate).to_owned(), path);
            }
            None => {
                return Err(format!("missing rlib for `{krate}`; build it first"));
            }
        }
    }

    compile_with(source, &resolved, "snippet")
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

#[cfg(test)]
mod candidate_order {
    use super::*;
    use std::time::Duration;

    fn candidate(name: &str, seconds: u64) -> Candidate {
        Candidate {
            name: OsString::from(name),
            source_mtime: Some(SystemTime::UNIX_EPOCH + Duration::from_secs(seconds)),
        }
    }

    /// The choice must not depend on iteration order: reversing the input has
    /// to produce the same order, because `read_dir` order is not a contract.
    #[test]
    fn ordering_is_independent_of_input_order() {
        let forward = {
            let mut v = vec![
                candidate("libk-a.rlib", 10),
                candidate("libk-b.rlib", 30),
                candidate("libk-c.rlib", 20),
            ];
            order_candidates(&mut v);
            v
        };
        let reversed = {
            let mut v = vec![
                candidate("libk-c.rlib", 20),
                candidate("libk-b.rlib", 30),
                candidate("libk-a.rlib", 10),
            ];
            order_candidates(&mut v);
            v
        };

        let names = |v: &[Candidate]| -> Vec<String> {
            v.iter()
                .map(|c| c.name.to_string_lossy().into_owned())
                .collect()
        };

        assert_eq!(names(&forward), names(&reversed));
        assert_eq!(
            names(&forward),
            vec!["libk-b.rlib", "libk-c.rlib", "libk-a.rlib"]
        );
    }

    /// Equal timestamps (or missing ones) must still order deterministically.
    #[test]
    fn ordering_breaks_ties_by_file_name() {
        let mut v = vec![
            candidate("libk-z.rlib", 5),
            Candidate {
                name: OsString::from("libk-m.rlib"),
                source_mtime: None,
            },
            candidate("libk-a.rlib", 5),
        ];
        order_candidates(&mut v);

        let names: Vec<String> = v
            .iter()
            .map(|c| c.name.to_string_lossy().into_owned())
            .collect();

        assert_eq!(names, vec!["libk-a.rlib", "libk-z.rlib", "libk-m.rlib"]);
    }

    /// The admitted combination must itself satisfy the admission probe; if it
    /// did not, `resolve_externs` would have panicked instead of picking.
    #[test]
    fn admitted_externs_satisfy_the_fixture_probe() {
        let externs = resolve_externs();

        assert!(
            externs.contains_key("memory_runtime"),
            "memory_runtime must be admitted: {:?}",
            externs.keys().collect::<Vec<_>>()
        );
        assert!(
            externs.contains_key("memory_authorization"),
            "memory_authorization must be admitted: {:?}",
            externs.keys().collect::<Vec<_>>()
        );

        compile_with(ADMISSION_PROBE, externs, "recheck")
            .expect("admitted externs must compile the fixture probe");
    }
}
