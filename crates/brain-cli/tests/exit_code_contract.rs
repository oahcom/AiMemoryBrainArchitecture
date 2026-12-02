use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Output};

#[repr(i32)]
enum ExitCode {
    // Mirror of the private enum in src/main.rs.
    // Changes to either definition must be synchronized.
    Success = 0,
    UsageOrRuntimeError = 1,
}

struct TempDir {
    path: PathBuf,
}

impl TempDir {
    fn new() -> Self {
        let path = std::env::temp_dir().join(format!(
            "brain-cli-exit-code-contract-{}",
            std::process::id()
        ));

        fs::create_dir_all(&path).expect("create temporary directory");

        Self { path }
    }

    fn path(&self) -> &Path {
        &self.path
    }
}

impl Drop for TempDir {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.path);
    }
}

fn run_brain(args: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_brain"))
        .args(args)
        .output()
        .expect("execute brain binary")
}

fn stderr_message(output: &Output) -> String {
    String::from_utf8_lossy(&output.stderr).into_owned()
}

fn assert_exit_code(output: &Output, expected: i32, context: &str) {
    assert_eq!(
        output.status.code(),
        Some(expected),
        "{context}; stderr: {}",
        stderr_message(output)
    );
}

#[test]
fn exit_code_enum_matches_documented_contract() {
    assert_eq!(ExitCode::Success as i32, 0);
    assert_eq!(ExitCode::UsageOrRuntimeError as i32, 1);
}

#[test]
fn unknown_subcommand_exits_with_usage_or_runtime_error() {
    let output = run_brain(&["bogus"]);

    assert_exit_code(
        &output,
        ExitCode::UsageOrRuntimeError as i32,
        "unknown subcommand must exit with code 1",
    );

    assert!(
        !output.stderr.is_empty(),
        "unknown subcommand should report an error on stderr"
    );
}

#[test]
fn compile_missing_required_input_exits_with_usage_or_runtime_error() {
    let output = run_brain(&["compile"]);

    assert_exit_code(
        &output,
        ExitCode::UsageOrRuntimeError as i32,
        "compile without --input must exit with code 1",
    );

    assert!(
        !output.stderr.is_empty(),
        "missing --input should report an error on stderr"
    );
}

#[test]
fn compile_input_without_value_exits_with_usage_or_runtime_error() {
    let output = run_brain(&["compile", "--input"]);

    assert_exit_code(
        &output,
        ExitCode::UsageOrRuntimeError as i32,
        "compile --input without a value must exit with code 1",
    );

    assert!(
        !output.stderr.is_empty(),
        "missing --input value should report an error on stderr"
    );
}

#[test]
fn compile_success_exits_with_zero() {
    let manifest_dir = PathBuf::from(env!("CARGO_MANIFEST_DIR"));
    let fixture = manifest_dir.join("fixtures").join("event.json");

    assert!(
        fixture.is_file(),
        "compile fixture does not exist: {}",
        fixture.display()
    );

    let temp_dir = TempDir::new();
    let output_path = temp_dir.path().join("compiled-output.json");

    let fixture_arg = fixture.to_string_lossy().into_owned();
    let output_arg = output_path.to_string_lossy().into_owned();

    let output = run_brain(&["compile", "--input", &fixture_arg, "--out", &output_arg]);

    assert_exit_code(
        &output,
        ExitCode::Success as i32,
        "successful compile must exit with code 0",
    );

    assert!(
        output_path.exists(),
        "successful compile should produce the output file; stderr: {}",
        stderr_message(&output)
    );
}
