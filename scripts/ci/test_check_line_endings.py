#!/usr/bin/env python3
"""Unit and CLI tests for scripts/ci/check_line_endings.py."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

CI_DIR = Path(__file__).resolve().parent
if str(CI_DIR) not in sys.path:
    sys.path.insert(0, str(CI_DIR))

import check_line_endings as cle

CHECKER = CI_DIR / "check_line_endings.py"


def _git(repo: Path, *args: str, input_bytes: bytes | None = None) -> bytes:
    proc = subprocess.run(
        ["git", *args],
        cwd=repo,
        input=input_bytes,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )
    return proc.stdout


def _init_repo(repo: Path) -> Path:
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, "init", "-q")
    return repo


def _commit_files(repo: Path, files: dict[str, bytes]) -> None:
    for rel, data in files.items():
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    _git(repo, "-c", "core.autocrlf=false", "add", "-A")
    _git(
        repo,
        "-c", "user.email=ci-test@example.invalid",
        "-c", "user.name=CI Test",
        "commit", "-q", "-m", "fixture",
    )


def _commit_raw_blob(repo: Path, rel: str, data: bytes) -> bytes:
    oid = _git(repo, "hash-object", "-w", "--stdin", input_bytes=data).strip()
    _git(
        repo,
        "update-index",
        "--add",
        "--cacheinfo",
        f"100644,{oid.decode('ascii')},{rel}",
    )
    _git(
        repo,
        "-c", "user.email=ci-test@example.invalid",
        "-c", "user.name=CI Test",
        "commit", "-q", "-m", f"raw blob {rel}",
    )
    return oid


def _run_cli(cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CHECKER)],
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )


# --- Pure helper unit tests ---


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        (b"", False),
        (b"plain ascii text\nsecond line\n", False),
        (b"\x00leading nul", True),
        (b"a" * (cle.BINARY_SNIFF_BYTES - 1) + b"\x00", True),
        (b"a" * cle.BINARY_SNIFF_BYTES + b"\x00", False),
    ],
    ids=[
        "empty",
        "plain_text",
        "leading_nul",
        "nul_at_7999",
        "nul_at_8000",
    ],
)
def test_looks_binary_sniff_boundary(payload: bytes, expected: bool) -> None:
    assert cle.looks_binary(payload) is expected


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        (b"", 0),
        (b"\n", 1),
        (b"single unterminated", 1),
        (b"single terminated\n", 1),
        (b"one\ntwo\n", 2),
        (b"one\ntwo", 2),
        (b"one\r\ntwo\r\nthree", 3),
    ],
)
def test_line_count_variants(payload: bytes, expected: int) -> None:
    assert cle.line_count(payload) == expected


def test_error_writes_github_annotation_to_stderr(
    capsys: pytest.CaptureFixture[str],
) -> None:
    cle.error("sample failure")
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "::error::sample failure\n"


# --- Direct Git plumbing unit tests on real temp repositories ---


def test_run_git_success_and_inspection_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _init_repo(tmp_path / "repo")
    monkeypatch.chdir(repo)
    assert cle.run_git(["rev-parse", "--is-inside-work-tree"]).strip() == b"true"

    non_repo = tmp_path / "not_a_repo"
    non_repo.mkdir()
    monkeypatch.chdir(non_repo)
    with pytest.raises(cle.InspectionError, match=r"git ls-tree -r -z HEAD failed"):
        cle.run_git(["ls-tree", "-r", "-z", "HEAD"])


def test_committed_blobs_attribute_values_and_blob_contents(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _init_repo(tmp_path / "repo")
    _commit_files(
        repo,
        {
            ".gitattributes": (
                b"exempt.txt -text\n"
                b"asset.bin binary\n"
                b"auto.md text=auto\n"
            ),
            "exempt.txt": b"keep\r\ncrlf\r\n",
            "asset.bin": b"\x00\x01\x02",
            "auto.md": b"hello\n",
            "nested/file with spaces.txt": b"",
        },
    )
    monkeypatch.chdir(repo)

    assert cle.attribute_values([], b"text") == {}
    assert cle.blob_contents([]) == {}

    entries = cle.committed_blobs()
    by_path = {path: oid for oid, path in entries}
    assert set(by_path) == {
        b".gitattributes",
        b"exempt.txt",
        b"asset.bin",
        b"auto.md",
        b"nested/file with spaces.txt",
    }

    paths = list(by_path.keys())
    text_attrs = cle.attribute_values(paths, b"text")
    binary_attrs = cle.attribute_values(paths, b"binary")
    assert text_attrs[b"exempt.txt"] == b"unset"
    assert text_attrs[b"auto.md"] == b"auto"
    assert text_attrs[b"nested/file with spaces.txt"] == b"unspecified"
    assert binary_attrs[b"asset.bin"] == b"set"
    assert binary_attrs[b"auto.md"] == b"unspecified"

    contents = cle.blob_contents(list(by_path.values()))
    assert contents[by_path[b"asset.bin"]] == b"\x00\x01\x02"
    assert contents[by_path[b"nested/file with spaces.txt"]] == b""
    assert contents[by_path[b"auto.md"]] == b"hello\n"


# --- End-to-end CLI and main() tests on real temp repositories ---


def test_cli_lf_only_and_lone_cr_pass(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path / "repo")
    _commit_files(
        repo,
        {
            "a.py": b"print('ok')\n",
            "b.txt": b"lone\rcarriage\rreturn\n",
            "empty.txt": b"",
        },
    )
    res = _run_cli(repo)
    assert res.returncode == 0
    assert res.stderr == ""
    assert (
        "Line-ending check: 3 files inspected, 0 binary skipped, 0 violations."
        in res.stdout
    )


def test_cli_crlf_failure_reports_counts_and_multiple_files(
    tmp_path: Path,
) -> None:
    repo = _init_repo(tmp_path / "repo")
    _commit_files(
        repo,
        {
            "clean.txt": b"ok\n",
            "bad1.txt": b"a\r\nb\r\nc",
            "dir/bad2.md": b"x\ny\r\nz\n",
        },
    )
    res = _run_cli(repo)
    assert res.returncode == 1
    assert (
        "::error::CRLF line endings in committed file 'bad1.txt': "
        "2 CRLF sequences, 3 total lines" in res.stderr
    )
    assert (
        "::error::CRLF line endings in committed file 'dir/bad2.md': "
        "1 CRLF sequences, 3 total lines" in res.stderr
    )
    assert (
        "Line-ending check: 3 files inspected, 0 binary skipped, 2 violations."
        in res.stdout
    )


def test_cli_ignores_working_tree_and_staged_crlf(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path / "repo")
    _commit_files(repo, {"tracked.txt": b"clean\n"})

    # Dirty working tree with CRLF on tracked file.
    (repo / "tracked.txt").write_bytes(b"dirty\r\nworking\r\n")
    # Staged (uncommitted) CRLF file.
    (repo / "staged.txt").write_bytes(b"staged\r\ncrlf\r\n")
    _git(repo, "-c", "core.autocrlf=false", "add", "staged.txt")

    res = _run_cli(repo)
    assert res.returncode == 0
    assert res.stderr == ""
    assert "1 files inspected, 0 binary skipped, 0 violations." in res.stdout


def test_cli_duplicate_blob_oids_checked_for_every_path(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path / "repo")
    shared = b"dup\r\ncontent\r\n"
    _commit_files(repo, {"copy1.txt": shared, "copy2.txt": shared})

    res = _run_cli(repo)
    assert res.returncode == 1
    assert "committed file 'copy1.txt'" in res.stderr
    assert "committed file 'copy2.txt'" in res.stderr
    assert "2 files inspected, 0 binary skipped, 2 violations." in res.stdout


def test_cli_binary_sniff_boundary_and_gitattributes_exemptions(
    tmp_path: Path,
) -> None:
    repo = _init_repo(tmp_path / "repo")
    _commit_files(
        repo,
        {
            ".gitattributes": (
                b"exempt.dat -text\n"
                b"binattr.dat binary\n"
                b"binattr.dat text=auto\n"
            ),
            "clean.txt": b"ok\n",
            "binary_early_nul.bin": b"hdr\x00\r\nbody\r\n",
            "exempt.dat": b"exempt\r\n",
            "binattr.dat": b"ok\n",
        },
    )
    # Force a raw CRLF blob under binattr.dat despite text=auto override.
    _commit_raw_blob(repo, "binattr.dat", b"raw\r\ncrlf\r\n")

    res = _run_cli(repo)
    assert res.returncode == 0
    assert res.stderr == ""
    assert "2 files inspected, 1 binary skipped, 0 violations." in res.stdout

    # Now add a blob whose first NUL is at offset 8000 (past BINARY_SNIFF_BYTES).
    late_nul = b"x" * cle.BINARY_SNIFF_BYTES + b"\x00\r\n"
    _commit_raw_blob(repo, "late_nul.txt", late_nul)
    res_late = _run_cli(repo)
    assert res_late.returncode == 1
    assert "committed file 'late_nul.txt'" in res_late.stderr


def test_cli_exit_code_2_edge_cases(tmp_path: Path) -> None:
    # 1. Non-git directory.
    non_git = tmp_path / "non_git"
    non_git.mkdir()
    res_non_git = _run_cli(non_git)
    assert res_non_git.returncode == 2
    assert "::error::line-ending inspection incomplete:" in res_non_git.stderr

    # 2. Unborn HEAD (initialized repo with no commits).
    unborn = _init_repo(tmp_path / "unborn")
    res_unborn = _run_cli(unborn)
    assert res_unborn.returncode == 2
    assert "::error::line-ending inspection incomplete:" in res_unborn.stderr

    # 3. Empty HEAD tree (commit with zero blobs).
    empty_tree = _init_repo(tmp_path / "empty_tree")
    _git(
        empty_tree,
        "-c", "user.email=ci-test@example.invalid",
        "-c", "user.name=CI Test",
        "commit", "-q", "--allow-empty", "-m", "empty",
    )
    res_empty = _run_cli(empty_tree)
    assert res_empty.returncode == 2
    assert "HEAD tree contains no blobs to inspect" in res_empty.stderr

    # 4. All-binary repository (zero text blobs inspected).
    all_bin = _init_repo(tmp_path / "all_bin")
    _commit_files(all_bin, {"only.bin": b"\x00\x01\r\n"})
    res_bin = _run_cli(all_bin)
    assert res_bin.returncode == 2
    assert "no text blobs were inspected" in res_bin.stderr


def test_main_direct_return_codes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo = _init_repo(tmp_path / "direct")
    _commit_files(repo, {"ok.txt": b"clean\n"})
    monkeypatch.chdir(repo)
    assert cle.main() == 0
    assert "0 violations." in capsys.readouterr().out

    _commit_raw_blob(repo, "ok.txt", b"broken\r\n")
    assert cle.main() == 1
    assert "::error::CRLF line endings in committed file 'ok.txt'" in (
        capsys.readouterr().err
    )
