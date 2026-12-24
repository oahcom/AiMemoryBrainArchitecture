#!/usr/bin/env python3
"""Unit and CLI tests for scripts/ci/check_work_item_uniqueness.py."""
from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import subprocess
import sys

import pytest

_CI_DIR = str(Path(__file__).resolve().parent)
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

import check_work_item_uniqueness as checker  # noqa: E402

SCRIPT_PATH = Path(__file__).resolve().with_name("check_work_item_uniqueness.py")
ROOT = checker.ROOT
DEFAULT_REGISTRY = checker.DEFAULT_REGISTRY
REPOSITORY = "oahcom/AiMemoryBrainArchitecture"


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def _init_repo(repo: Path) -> str:
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.name", "CI Test")
    _git(repo, "config", "user.email", "ci-test@example.invalid")
    return _commit_file(repo, "README.md", "seed\n", "seed repo")


def _commit_file(repo: Path, rel_path: str, content: str, message: str) -> str:
    target = repo / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8", newline="\n")
    _git(repo, "add", rel_path)
    _git(repo, "commit", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


def _delete_file(repo: Path, rel_path: str, message: str) -> str:
    _git(repo, "rm", rel_path)
    _git(repo, "commit", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


@contextmanager
def _use_git_repo(repo: Path):
    prev_facade = checker._GIT_CWD
    prev_core = checker._core._GIT_CWD
    checker._GIT_CWD = str(repo)
    checker._core._GIT_CWD = str(repo)
    try:
        yield
    finally:
        checker._GIT_CWD = prev_facade
        checker._core._GIT_CWD = prev_core


@pytest.mark.parametrize(
    "value", ["AID-2026-001", "AID-2026-1234", "FIX-2026-A", "FIX-2026-CI-01"]
)
def test_valid_work_item_id_accepts_canonical_ids(value: str) -> None:
    assert checker.valid_work_item_id(value) is True


@pytest.mark.parametrize(
    "value",
    [
        None,
        123,
        "",
        "AID-2026-12",
        "AID-2026-12345",
        "aid-2026-001",
        "FIX-2026-",
        "FIX-2026-lower",
        "AID-2026-001\n",
    ],
)
def test_valid_work_item_id_rejects_malformed_values(value: object) -> None:
    assert checker.valid_work_item_id(value) is False


def test_record_identity_supported_shapes() -> None:
    assert checker.record_identity({"work_item_id": "AID-2026-010"}) == ("AID-2026-010", None)
    assert checker.record_identity({"aid": "AID-2026-011"}) == ("AID-2026-011", None)
    assert checker.record_identity(
        {"work_item_id": "FIX-2026-NET-1", "aid": "FIX-2026-NET-1"}
    ) == ("FIX-2026-NET-1", None)
    assert checker.record_identity(
        {
            "record_type": "STAGE_0_WORK_ITEM_REGISTRATION",
            "work_item": {
                "proposed_id": "AID-2026-1024",
                "identifier_status": "coordinator_verified_unique_see_identifier_evidence",
            },
        }
    ) == ("AID-2026-1024", None)


def test_record_identity_rejects_missing_invalid_conflicting_and_unauthorized() -> None:
    wid, reason = checker.record_identity({"title": "no id"})
    assert wid is None and reason is not None and "no supported work-item identity field" in reason

    wid, reason = checker.record_identity({"work_item_id": "BAD-ID"})
    assert wid is None and reason is not None and "not a valid work-item id" in reason

    wid, reason = checker.record_identity(
        {"work_item_id": "AID-2026-001", "aid": "AID-2026-002"}
    )
    assert wid is None and reason is not None and "conflicting work-item identity" in reason

    wid, reason = checker.record_identity({"work_item": {"proposed_id": "AID-2026-003"}})
    assert wid is None and reason is not None and "identifier_status is missing" in reason

    wid, reason = checker.record_identity(
        {
            "record_type": "OTHER_TYPE",
            "work_item": {
                "proposed_id": "AID-2026-004",
                "identifier_status": "coordinator_verified_unique_see_identifier_evidence",
            },
        }
    )
    assert wid is None and reason is not None and "record_type must be" in reason


def test_unique_ids_pass_including_4_digit_aid_and_fix(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)
    base = _commit_file(
        repo, f"{ROOT}/AID-2026-101/manifest.yaml", "work_item_id: AID-2026-101\n", "base item"
    )
    _commit_file(
        repo, f"{ROOT}/AID-2026-1002/manifest.yaml", "work_item_id: AID-2026-1002\n", "4-digit aid"
    )
    head = _commit_file(
        repo, f"{ROOT}/FIX-2026-CI-01/manifest.yml", "work_item_id: FIX-2026-CI-01\n", "fix item"
    )

    with _use_git_repo(repo):
        rc = checker.check(base, head)

    out = capsys.readouterr().out
    assert rc == 0
    assert "WORK-ITEM UNIQUENESS: PASS" in out
    assert "introduced=2" in out
    assert "shared=1" in out


def test_shared_id_modify_and_delete_pass(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)
    _commit_file(
        repo, f"{ROOT}/AID-2026-201/manifest.yaml", "work_item_id: AID-2026-201\n", "add 201"
    )
    base = _commit_file(
        repo, f"{ROOT}/AID-2026-202/manifest.yaml", "work_item_id: AID-2026-202\n", "add 202"
    )
    _commit_file(
        repo,
        f"{ROOT}/AID-2026-201/manifest.yaml",
        "work_item_id: AID-2026-201\nstatus: updated\n",
        "modify 201",
    )
    head = _delete_file(repo, f"{ROOT}/AID-2026-202/manifest.yaml", "delete 202")

    with _use_git_repo(repo):
        rc = checker.check(base, head)

    assert rc == 0
    assert "WORK-ITEM UNIQUENESS: PASS" in capsys.readouterr().out


def test_duplicate_work_item_id_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / "repo"
    base = _init_repo(repo)
    _commit_file(
        repo, f"{ROOT}/AID-2026-301/manifest.yaml", "work_item_id: AID-2026-301\n", "first 301"
    )
    head = _commit_file(
        repo, f"{ROOT}/AID-2026-302/manifest.yaml", "work_item_id: AID-2026-301\n", "dup 301"
    )

    with _use_git_repo(repo):
        rc = checker.check(base, head)

    out = capsys.readouterr().out
    assert rc == 1
    assert "DUPLICATE_WORK_ITEM_ID AID-2026-301" in out
    assert "WORK_ITEM_PATH_ID_MISMATCH" in out
    assert "WORK-ITEM UNIQUENESS: VIOLATION" in out


def test_missing_id_and_path_id_mismatch_fail(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / "repo"
    base = _init_repo(repo)
    _commit_file(repo, f"{ROOT}/AID-2026-401/manifest.yaml", "title: missing id\n", "missing id")
    head = _commit_file(
        repo, f"{ROOT}/AID-2026-402/manifest.yaml", "work_item_id: AID-2026-499\n", "mismatch"
    )

    with _use_git_repo(repo):
        rc = checker.check(base, head)

    out = capsys.readouterr().out
    assert rc == 1
    assert "WORK_ITEM_ID_MISSING" in out
    assert "WORK_ITEM_PATH_ID_MISMATCH" in out


@pytest.mark.parametrize("bad_yaml", ["work_item_id: [unterminated\n", "- item1\n- item2\n"])
def test_unparseable_or_non_mapping_manifest_returns_incomplete(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], bad_yaml: str
) -> None:
    repo = tmp_path / "repo"
    base = _init_repo(repo)
    head = _commit_file(repo, f"{ROOT}/AID-2026-450/manifest.yaml", bad_yaml, "bad yaml")

    with _use_git_repo(repo):
        rc = checker.check(base, head)

    assert rc == 2
    assert "WORK-ITEM UNIQUENESS: INCOMPLETE" in capsys.readouterr().out


def test_non_canonical_paths_ignored_by_build_id_map(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    base = _init_repo(repo)
    _commit_file(repo, f"{ROOT}/README.md", "ignored\n", "readme")
    _commit_file(repo, f"{ROOT}/NOTES/manifest.yaml", "not: a-record\n", "non-id dir")
    _commit_file(
        repo,
        f"{ROOT}/AID-2026-501/nested/manifest.yaml",
        "work_item_id: AID-2026-501\n",
        "nested path",
    )
    head = _commit_file(
        repo, f"{ROOT}/AID-2026-501/manifest.yaml", "work_item_id: AID-2026-501\n", "canonical"
    )

    with _use_git_repo(repo):
        id_map, problems = checker.build_id_map(head)
        rc = checker.check(base, head)

    assert id_map == {"AID-2026-501": {f"{ROOT}/AID-2026-501/manifest.yaml"}}
    assert problems == []
    assert rc == 0


def test_in_tree_claim_ledger_blocks_other_pr_and_allows_own_pr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)
    ledger_yaml = (
        "schema_version: 1\n"
        "claims:\n"
        "  - work_item_id: AID-2026-601\n"
        "    status: CLAIMED\n"
        "    pull_request: 100\n"
        f"    repository: {REPOSITORY}\n"
    )
    base = _commit_file(repo, DEFAULT_REGISTRY, ledger_yaml, "base ledger")
    head = _commit_file(
        repo, f"{ROOT}/AID-2026-601/manifest.yaml", "work_item_id: AID-2026-601\n", "add 601"
    )

    with _use_git_repo(repo):
        rc_other = checker.check(base, head, pull_request=200, repository=REPOSITORY)
        out_other = capsys.readouterr().out
        rc_own = checker.check(base, head, pull_request=100, repository=REPOSITORY)
        out_own = capsys.readouterr().out

    assert rc_other == 1
    assert "already CLAIMED in the claim ledger by pull request 100" in out_other
    assert rc_own == 0
    assert "WORK-ITEM UNIQUENESS: PASS" in out_own


def test_candidate_introduced_in_tree_ledger_rejected_as_incomplete(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / "repo"
    base = _init_repo(repo)
    head = _commit_file(
        repo, DEFAULT_REGISTRY, "schema_version: 1\nclaims: []\n", "candidate adds ledger"
    )

    with _use_git_repo(repo):
        rc = checker.check(base, head)

    assert rc == 2
    assert "WORK-ITEM UNIQUENESS: INCOMPLETE" in capsys.readouterr().out


def test_malformed_base_ledger_schema_version_returns_incomplete(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / "repo"
    _init_repo(repo)
    base = _commit_file(repo, DEFAULT_REGISTRY, "schema_version: 99\nclaims: []\n", "bad schema")

    with _use_git_repo(repo):
        rc = checker.check(base, base)

    assert rc == 2
    assert "schema_version: 1" in capsys.readouterr().out


def test_cli_subprocess_pass_and_duplicate_violation(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    base = _init_repo(repo)
    ok_head = _commit_file(
        repo, f"{ROOT}/AID-2026-701/manifest.yaml", "work_item_id: AID-2026-701\n", "unique"
    )
    dup_head = _commit_file(
        repo, f"{ROOT}/AID-2026-702/manifest.yaml", "work_item_id: AID-2026-701\n", "duplicate"
    )

    ok_proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--base", base, "--head", ok_head],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=False,
    )
    assert ok_proc.returncode == 0
    assert "WORK-ITEM UNIQUENESS: PASS" in ok_proc.stdout

    dup_proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--base", base, "--head", dup_head],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=False,
    )
    assert dup_proc.returncode == 1
    assert "DUPLICATE_WORK_ITEM_ID AID-2026-701" in dup_proc.stdout


def test_cli_boundary_and_argument_validation(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert checker.main(["--base", "HEAD"]) == 2
    assert "missing required ref(s): --head" in capsys.readouterr().out

    assert checker.main(["--head", "HEAD"]) == 2
    assert "missing required ref(s): --base" in capsys.readouterr().out

    repo = tmp_path / "repo"
    _init_repo(repo)
    base = _commit_file(repo, DEFAULT_REGISTRY, "schema_version: 1\nclaims: []\n", "ledger")

    with _use_git_repo(repo):
        assert checker.check(base, base, pull_request=42) == 2
        assert "--pull-request requires --repository" in capsys.readouterr().out

        assert checker.check(base, "nonexistent-ref-xyz") == 2
        assert "WORK-ITEM UNIQUENESS: INCOMPLETE" in capsys.readouterr().out

        assert checker.check(base, base, registry_ref=base, remote=None) == 2
        assert "authoritative mode requires --remote" in capsys.readouterr().out
