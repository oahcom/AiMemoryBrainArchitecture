use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Output};
use std::sync::atomic::{AtomicU64, Ordering};

const BLOCKED_NOTICE: &str = "compiler stage blocked: publication not authorized; \
     blocking flag: canonical_commit_confirmed; false flags: [canonical_commit_confirmed, \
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

fn execute_compile(output_path: &Path) -> Output {
    Command::new(env!("CARGO_BIN_EXE_brain"))
        .arg("compile")
        .arg("--input")
        .arg(TestDirectory::fixture_path())
        .arg("--out")
        .arg(output_path)
        .output()
        .expect("execute brain binary")
}

fn assert_notice(output: &Output, output_path: &Path) {
    assert_eq!(
        output.status.code(),
        Some(0),
        "brain compile must exit 0; stderr:\n{}",
        String::from_utf8_lossy(&output.stderr)
    );

    let stderr = String::from_utf8_lossy(&output.stderr);

    assert_eq!(
        stderr
            .lines()
            .filter(|line| *line == BLOCKED_NOTICE)
            .count(),
        1,
        "expected exactly one notice line; stderr:\n{stderr}"
    );

    let sidecar = fs::read_to_string(TestDirectory::sidecar_path(output_path))
        .expect("read compiler status sidecar");

    assert_eq!(sidecar, format!("{BLOCKED_NOTICE}\n"));
}

#[test]
fn compiler_uses_pending_d_reference_and_blocks_publication() {
    let directory = TestDirectory::new();
    let output_path = directory.output_path();
    let output = execute_compile(&output_path);

    assert_notice(&output, &output_path);
}
