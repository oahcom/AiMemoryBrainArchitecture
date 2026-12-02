use memory_domain::CanonicalFenceTargetKind;
use memory_event_store_sqlite::authoritative_fence::{
    AuthoritativeForgetFence, AuthoritativeTargetFenceProjection, D_AUTHORITY_ISSUER,
};
use std::path::PathBuf;
use std::process::Command;
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::{SystemTime, UNIX_EPOCH};

static NEXT_TEST_ID: AtomicU64 = AtomicU64::new(0);

fn temp_path(name: &str) -> PathBuf {
    let id = NEXT_TEST_ID.fetch_add(1, Ordering::Relaxed);
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .expect("system clock")
        .as_nanos();

    std::env::temp_dir().join(format!(
        "brain-cli-d-authority-{name}-{}-{nanos}-{id}.sqlite",
        std::process::id()
    ))
}

fn write_target_projection(
    fence: &AuthoritativeForgetFence,
    target_kind: CanonicalFenceTargetKind,
    target_id: &str,
    namespace_key: &str,
) {
    fence
        .apply_target_projection(&AuthoritativeTargetFenceProjection {
            target_kind,
            target_id: target_id.to_owned(),
            namespace_key: namespace_key.to_owned(),
            issuer: D_AUTHORITY_ISSUER.to_owned(),
            d_fence_generation: 5,
            d_commit_cursor: 100,
            i_permission_epoch: 3,
            reason_digest: format!("sha256:{target_id}"),
        })
        .expect("write D target projection");
}

fn invoke_forget(
    store_path: &std::path::Path,
    target_flag: &str,
    target_id: &str,
) -> std::process::Output {
    Command::new(env!("CARGO_BIN_EXE_brain"))
        .args([
            "forget-authoritative",
            "--store",
            store_path.to_str().expect("authority store path"),
            target_flag,
            target_id,
        ])
        .output()
        .expect("invoke brain CLI")
}

#[test]
fn target_memory_and_version_flags_read_their_own_d_target_rows() {
    let store_path = temp_path("target-rows");

    let fence = AuthoritativeForgetFence::open(&store_path).expect("open authority store");

    write_target_projection(
        &fence,
        CanonicalFenceTargetKind::Memory,
        "memory-001",
        "user:alice",
    );

    write_target_projection(
        &fence,
        CanonicalFenceTargetKind::Version,
        "version-001",
        "user:alice",
    );

    drop(fence);

    let memory_output = invoke_forget(&store_path, "--forget", "memory-001");

    assert!(
        memory_output.status.success(),
        "Memory target lookup failed: {}",
        String::from_utf8_lossy(&memory_output.stderr)
    );

    let memory_stdout = String::from_utf8_lossy(&memory_output.stdout);
    assert!(memory_stdout.contains("target=Memory"), "{memory_stdout}");
    assert!(
        memory_stdout.contains("target_id=memory-001"),
        "{memory_stdout}"
    );
    assert!(
        memory_stdout.contains("fence_generation=5"),
        "{memory_stdout}"
    );
    assert!(
        memory_stdout.contains("commit_cursor=100"),
        "{memory_stdout}"
    );
    assert!(
        memory_stdout.contains("permission_epoch=3"),
        "{memory_stdout}"
    );

    let version_output = invoke_forget(&store_path, "--forget-version", "version-001");

    assert!(
        version_output.status.success(),
        "Version target lookup failed: {}",
        String::from_utf8_lossy(&version_output.stderr)
    );

    let version_stdout = String::from_utf8_lossy(&version_output.stdout);
    assert!(
        version_stdout.contains("target=Version"),
        "{version_stdout}"
    );
    assert!(
        version_stdout.contains("target_id=version-001"),
        "{version_stdout}"
    );
    assert!(
        version_stdout.contains("fence_generation=5"),
        "{version_stdout}"
    );
    assert!(
        version_stdout.contains("commit_cursor=100"),
        "{version_stdout}"
    );
    assert!(
        version_stdout.contains("permission_epoch=3"),
        "{version_stdout}"
    );

    let _ = std::fs::remove_file(&store_path);
    let _ = std::fs::remove_file(format!("{}-wal", store_path.display()));
    let _ = std::fs::remove_file(format!("{}-shm", store_path.display()));
}

#[test]
fn absent_target_projection_fails_closed_with_read_only_phase_one_message() {
    let empty_store_path = temp_path("empty-target-table");

    // Opening creates the schema but intentionally writes no namespace or
    // target projection rows.
    let fence =
        AuthoritativeForgetFence::open(&empty_store_path).expect("create empty authority store");
    drop(fence);

    let output = invoke_forget(&empty_store_path, "--forget", "missing-memory");

    assert!(
        !output.status.success(),
        "missing target projection must fail closed"
    );

    let stderr = String::from_utf8_lossy(&output.stderr);

    assert!(
        stderr.contains(
            "D_AUTHORITY_ISSUANCE_UNAVAILABLE: Phase-1 provides read-only D authority access."
        ),
        "missing D authority must report the Phase-1 read-only boundary:\n{stderr}"
    );

    assert!(
        stderr.contains("No authoritative forget operation was committed."),
        "missing D authority must state that no forget was committed:\n{stderr}"
    );

    let _ = std::fs::remove_file(&empty_store_path);
    let _ = std::fs::remove_file(format!("{}-wal", empty_store_path.display()));
    let _ = std::fs::remove_file(format!("{}-shm", empty_store_path.display()));
}

#[test]
fn d_authority_watermark_arguments_are_rejected_individually() {
    let store_path = temp_path("reject-forged-watermarks");

    for forbidden_flag in [
        "--d-fence-generation",
        "--d-commit-cursor",
        "--i-permission-epoch",
    ] {
        let output = Command::new(env!("CARGO_BIN_EXE_brain"))
            .args(["forget-authoritative", forbidden_flag, "1"])
            .output()
            .expect("invoke brain CLI with forbidden authority input");

        assert!(
            !output.status.success(),
            "{forbidden_flag} must be rejected"
        );

        let stderr = String::from_utf8_lossy(&output.stderr);

        assert!(
            stderr.contains("unknown argument"),
            "{forbidden_flag} must fail as an unknown argument:\n{stderr}"
        );
    }

    let _ = std::fs::remove_file(&store_path);
}
