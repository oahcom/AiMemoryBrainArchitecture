#!/usr/bin/env python3
"""Regression tests for the D-only Fence/Cursor issuance gate."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).with_name("check_fence_issuer.py")
sys.path.insert(0, str(SCRIPT.parent))

import check_fence_issuer  # noqa: E402
from check_fence_issuer import detect_shapes, self_test  # noqa: E402


def run_gate(
    root: Path,
    *arguments: str,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--root",
            str(root),
            *arguments,
        ],
        capture_output=True,
        text=True,
        check=False,
    )


def write_fixture(
    root: Path,
    relative: str,
    content: str,
) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def test_readonly_max_upsert_assertion_and_comments(
    tmp_path: Path,
) -> None:
    write_fixture(
        tmp_path,
        "crates/example/src/lib.rs",
        """
fn read_watermark() {
    let sql = "SELECT COALESCE(MAX(fence_sequence), 0) FROM fences";
}

fn upsert() {
    let sql = "UPDATE tasks SET fence_sequence = MAX(tasks.fence_sequence, excluded.fence_sequence)";
}

fn assertion() {
    assert!("SELECT MAX(fence_sequence) + 1 must never happen");
    assert_eq!(value, "SELECT MAX(commit_sequence) + 1");
}

// SELECT COALESCE(MAX(fence_sequence), 0) + 1 FROM fences
""",
    )

    result = run_gate(tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "PASSED" in result.stdout
    assert "0 allowlist occurrence(s) applied" in result.stdout


def test_cfg_test_module_and_increment_are_exempt(
    tmp_path: Path,
) -> None:
    write_fixture(
        tmp_path,
        "crates/example/src/lib.rs",
        """
#[cfg(test)]
mod tests {
    fn fake_storage() {
        self.next_fence_sequence += 1;
        let sql = "SELECT COALESCE(MAX(fence_sequence), 0) + 1 FROM fences";
    }
}

fn production() {
    let sql = "SELECT COALESCE(MAX(fence_sequence), 0) FROM fences";
}
""",
    )

    result = run_gate(tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr


def test_cfg_test_single_line_use_is_exempt(
    tmp_path: Path,
) -> None:
    write_fixture(
        tmp_path,
        "crates/example/src/lib.rs",
        """
#[cfg(test)] use crate::next_fence_sequence;

fn production() {
    let sql = "SELECT COALESCE(MAX(fence_sequence), 0) FROM fences";
}
""",
    )

    result = run_gate(tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr


def test_tests_directory_is_exempt(tmp_path: Path) -> None:
    write_fixture(
        tmp_path,
        "crates/example/tests/issuance.rs",
        """
fn test_helper() {
    let sql = "SELECT COALESCE(MAX(fence_sequence), 0) + 1 FROM fences";
}
""",
    )

    result = run_gate(tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr


def test_new_single_line_sql_issuer_fails(
    tmp_path: Path,
) -> None:
    relative = "crates/example/src/new_issuer.rs"

    write_fixture(
        tmp_path,
        relative,
        """
fn issue() {
    let sql = "SELECT COALESCE(MAX(fence_sequence), 0) + 1 FROM fences";
}
""",
    )

    result = run_gate(tmp_path)

    assert result.returncode == 1
    assert f"{relative}:3: max_plus_one_fence" in result.stdout


def test_real_query_row_single_line_regression(
    tmp_path: Path,
) -> None:
    relative = "crates/example/src/query.rs"

    write_fixture(
        tmp_path,
        relative,
        """
fn f() { let _ = conn.query_row("SELECT COALESCE(MAX(commit_sequence), 0) + 1 FROM commit_log", [], |r| r.get(0)); }
""",
    )

    result = run_gate(tmp_path)

    assert result.returncode == 1
    assert f"{relative}:2: max_plus_one_commit" in result.stdout


def test_multiline_sql_is_detected(
    tmp_path: Path,
) -> None:
    relative = "crates/example/src/multiline.rs"

    write_fixture(
        tmp_path,
        relative,
        """
fn issue() {
    let sql = "SELECT COALESCE(MAX(fence_sequence), 0) + 1
        FROM canonical_forget_fences";
}
""",
    )

    result = run_gate(tmp_path)

    assert result.returncode == 1
    assert f"{relative}:3: max_plus_one_fence" in result.stdout


def test_same_file_same_shape_count_increase_fails(
    tmp_path: Path,
) -> None:
    relative = "crates/memory-storage-sqlite/src/lib.rs"

    path = write_fixture(
        tmp_path,
        relative,
        """
fn first() {
    let sql = "SELECT COALESCE(MAX(fence_sequence), 0) + 1 FROM fences";
}
""",
    )

    result = run_gate(tmp_path)

    assert result.returncode == 1
    assert f"{relative}:3: max_plus_one_fence" in result.stdout


def test_definition_is_not_counted_as_call() -> None:
    findings = detect_shapes(
        "crates/example/src/lib.rs",
        "fn next_fence_sequence() {}",
    )

    assert findings == [
        (1, "next_fence_sequence_definition"),
    ]


def test_call_is_detected_without_definition_false_positive() -> None:
    findings = detect_shapes(
        "crates/example/src/lib.rs",
        "Self::next_fence_sequence(&tx)?;",
    )

    assert findings == [
        (1, "next_fence_sequence_call"),
    ]


def test_assertion_and_diagnostic_macros_are_exempt() -> None:
    lines = (
        'assert!("SELECT MAX(fence_sequence) + 1");\n'
        'assert_eq!(value, "SELECT MAX(commit_sequence) + 1");\n'
        'assert_ne!(value, "SELECT MAX(d_commit_cursor) + 1");\n'
        'debug_assert!("SELECT MAX(d_fence_generation) + 1");\n'
        'panic!("SELECT MAX(fence_sequence) + 1");\n'
    )

    findings = detect_shapes(
        "crates/example/src/lib.rs",
        lines,
    )

    assert not any(
        shape.startswith("max_plus_one")
        for _, shape in findings
    )


def test_self_test_checks_rust_wrapped_sql() -> None:
    assert self_test()

    result = run_gate(Path.cwd(), "--self-test")

    assert result.returncode == 0
    assert "Fence/Cursor self-test PASSED" in result.stdout


@pytest.fixture
def isolated_root(tmp_path: Path) -> Path:
    return tmp_path


def test_stale_allowlist_entry_fails_in_process(
    isolated_root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    relative = "crates/example/src/lib.rs"

    write_fixture(
        isolated_root,
        relative,
        """
fn read_watermark() {
    let sql = "SELECT COALESCE(MAX(fence_sequence), 0) FROM fences";
}
""",
    )

    monkeypatch.setattr(
        check_fence_issuer,
        "ALLOWLIST",
        (
            {
                "file": relative,
                "shape": "max_plus_one_fence",
                "expected_count": 2,
                "reason": "Regression test for stale allowlist detection",
            },
        ),
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            str(SCRIPT),
            "--root",
            str(isolated_root),
        ],
    )

    result = check_fence_issuer.main()
    output = capsys.readouterr()

    assert result == 1
    assert "stale allowlist entry" in output.out
    assert "expected 2, found 0" in output.out
    assert "1 stale allowlist entry(ies) must be deleted" in output.out


def test_empty_allowlist_and_no_issuance_passes_in_process(
    isolated_root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    write_fixture(
        isolated_root,
        "crates/example/src/lib.rs",
        """
fn read_watermark() {
    let sql = "SELECT COALESCE(MAX(fence_sequence), 0) FROM fences";
}
""",
    )

    monkeypatch.setattr(check_fence_issuer, "ALLOWLIST", ())
    monkeypatch.setattr(
        sys,
        "argv",
        [
            str(SCRIPT),
            "--root",
            str(isolated_root),
        ],
    )

    result = check_fence_issuer.main()
    output = capsys.readouterr()

    assert result == 0
    assert "PASSED" in output.out
    assert "0 allowlist occurrence(s) applied" in output.out
    assert "0 stale allowlist entry(ies)" in output.out
