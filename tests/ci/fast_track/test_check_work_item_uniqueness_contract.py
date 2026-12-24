#!/usr/bin/env python3
"""Unit and CLI tests for scripts/ci/check_work_item_uniqueness.py."""
from __future__ import annotations

from contextlib import contextmanager, redirect_stdout
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]
_CI_DIR = str(REPO_ROOT / "scripts" / "ci")
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

import check_work_item_uniqueness as checker  # noqa: E402

SCRIPT_PATH = REPO_ROOT / "scripts" / "ci" / "check_work_item_uniqueness.py"
ROOT = checker.ROOT
DEFAULT_REGISTRY = checker.DEFAULT_REGISTRY
REPOSITORY = "oahcom/AiMemoryBrainArchitecture"


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True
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


def _run_check(repo: Path, *args, **kwargs) -> tuple[int, str]:
    buf = io.StringIO()
    with _use_git_repo(repo), redirect_stdout(buf):
        rc = checker.check(*args, **kwargs)
    return rc, buf.getvalue()


class CheckWorkItemUniquenessContractTests(unittest.TestCase):
    def test_valid_work_item_id_accepts_canonical_ids(self) -> None:
        for value in ("AID-2026-001", "AID-2026-1234", "FIX-2026-A", "FIX-2026-CI-01"):
            with self.subTest(value=value):
                self.assertIs(checker.valid_work_item_id(value), True)

    def test_valid_work_item_id_rejects_malformed_values(self) -> None:
        invalid_values = (
            None, 123, "", "AID-2026-12", "AID-2026-12345",
            "aid-2026-001", "FIX-2026-", "FIX-2026-lower", "AID-2026-001\n",
        )
        for value in invalid_values:
            with self.subTest(value=value):
                self.assertIs(checker.valid_work_item_id(value), False)

    def test_record_identity_supported_shapes(self) -> None:
        self.assertEqual(
            checker.record_identity({"work_item_id": "AID-2026-010"}),
            ("AID-2026-010", None),
        )
        self.assertEqual(
            checker.record_identity({"aid": "AID-2026-011"}),
            ("AID-2026-011", None),
        )
        self.assertEqual(
            checker.record_identity({"work_item_id": "FIX-2026-NET-1", "aid": "FIX-2026-NET-1"}),
            ("FIX-2026-NET-1", None),
        )
        self.assertEqual(
            checker.record_identity(
                {
                    "record_type": "STAGE_0_WORK_ITEM_REGISTRATION",
                    "work_item": {
                        "proposed_id": "AID-2026-1024",
                        "identifier_status": "coordinator_verified_unique_see_identifier_evidence",
                    },
                }
            ),
            ("AID-2026-1024", None),
        )

    def test_record_identity_rejects_missing_invalid_conflicting_and_unauthorized(self) -> None:
        wid, reason = checker.record_identity({"title": "no id"})
        self.assertIsNone(wid)
        self.assertIn("no supported work-item identity field", reason or "")

        wid, reason = checker.record_identity({"work_item_id": "BAD-ID"})
        self.assertIsNone(wid)
        self.assertIn("not a valid work-item id", reason or "")

        wid, reason = checker.record_identity({"work_item_id": "AID-2026-001", "aid": "AID-2026-002"})
        self.assertIsNone(wid)
        self.assertIn("conflicting work-item identity", reason or "")

        wid, reason = checker.record_identity({"work_item": {"proposed_id": "AID-2026-003"}})
        self.assertIsNone(wid)
        self.assertIn("identifier_status is missing", reason or "")

        wid, reason = checker.record_identity(
            {
                "record_type": "OTHER_TYPE",
                "work_item": {
                    "proposed_id": "AID-2026-004",
                    "identifier_status": "coordinator_verified_unique_see_identifier_evidence",
                },
            }
        )
        self.assertIsNone(wid)
        self.assertIn("record_type must be", reason or "")

    def test_unique_ids_pass_including_4_digit_aid_and_fix(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = Path(tmp_dir) / "repo"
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
            rc, out = _run_check(repo, base, head)

        self.assertEqual(rc, 0)
        self.assertIn("WORK-ITEM UNIQUENESS: PASS", out)
        self.assertIn("introduced=2", out)
        self.assertIn("shared=1", out)

    def test_shared_id_modify_and_delete_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = Path(tmp_dir) / "repo"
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
            rc, out = _run_check(repo, base, head)

        self.assertEqual(rc, 0)
        self.assertIn("WORK-ITEM UNIQUENESS: PASS", out)

    def test_duplicate_work_item_id_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = Path(tmp_dir) / "repo"
            base = _init_repo(repo)
            _commit_file(
                repo, f"{ROOT}/AID-2026-301/manifest.yaml", "work_item_id: AID-2026-301\n", "first 301"
            )
            head = _commit_file(
                repo, f"{ROOT}/AID-2026-302/manifest.yaml", "work_item_id: AID-2026-301\n", "dup 301"
            )
            rc, out = _run_check(repo, base, head)

        self.assertEqual(rc, 1)
        self.assertIn("DUPLICATE_WORK_ITEM_ID AID-2026-301", out)
        self.assertIn("WORK_ITEM_PATH_ID_MISMATCH", out)
        self.assertIn("WORK-ITEM UNIQUENESS: VIOLATION", out)

    def test_missing_id_and_path_id_mismatch_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = Path(tmp_dir) / "repo"
            base = _init_repo(repo)
            _commit_file(
                repo, f"{ROOT}/AID-2026-401/manifest.yaml", "title: missing id\n", "missing id"
            )
            head = _commit_file(
                repo, f"{ROOT}/AID-2026-402/manifest.yaml", "work_item_id: AID-2026-499\n", "mismatch"
            )
            rc, out = _run_check(repo, base, head)

        self.assertEqual(rc, 1)
        self.assertIn("WORK_ITEM_ID_MISSING", out)
        self.assertIn("WORK_ITEM_PATH_ID_MISMATCH", out)

    def test_unparseable_or_non_mapping_manifest_returns_incomplete(self) -> None:
        for bad_yaml in ("work_item_id: [unterminated\n", "- item1\n- item2\n"):
            with self.subTest(bad_yaml=bad_yaml):
                with tempfile.TemporaryDirectory() as tmp_dir:
                    repo = Path(tmp_dir) / "repo"
                    base = _init_repo(repo)
                    head = _commit_file(
                        repo, f"{ROOT}/AID-2026-450/manifest.yaml", bad_yaml, "bad yaml"
                    )
                    rc, out = _run_check(repo, base, head)

                self.assertEqual(rc, 2)
                self.assertIn("WORK-ITEM UNIQUENESS: INCOMPLETE", out)

    def test_non_canonical_paths_ignored_by_build_id_map(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = Path(tmp_dir) / "repo"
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
            rc, _ = _run_check(repo, base, head)

        self.assertEqual(id_map, {"AID-2026-501": {f"{ROOT}/AID-2026-501/manifest.yaml"}})
        self.assertEqual(problems, [])
        self.assertEqual(rc, 0)

    def test_in_tree_claim_ledger_blocks_other_pr_and_allows_own_pr(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = Path(tmp_dir) / "repo"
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
            rc_other, out_other = _run_check(repo, base, head, pull_request=200, repository=REPOSITORY)
            rc_own, out_own = _run_check(repo, base, head, pull_request=100, repository=REPOSITORY)

        self.assertEqual(rc_other, 1)
        self.assertIn("already CLAIMED in the claim ledger by pull request 100", out_other)
        self.assertEqual(rc_own, 0)
        self.assertIn("WORK-ITEM UNIQUENESS: PASS", out_own)

    def test_candidate_introduced_in_tree_ledger_rejected_as_incomplete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = Path(tmp_dir) / "repo"
            base = _init_repo(repo)
            head = _commit_file(
                repo, DEFAULT_REGISTRY, "schema_version: 1\nclaims: []\n", "candidate adds ledger"
            )
            rc, out = _run_check(repo, base, head)

        self.assertEqual(rc, 2)
        self.assertIn("WORK-ITEM UNIQUENESS: INCOMPLETE", out)

    def test_malformed_base_ledger_schema_version_returns_incomplete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = Path(tmp_dir) / "repo"
            _init_repo(repo)
            base = _commit_file(
                repo, DEFAULT_REGISTRY, "schema_version: 99\nclaims: []\n", "bad schema"
            )
            rc, out = _run_check(repo, base, base)

        self.assertEqual(rc, 2)
        self.assertIn("schema_version: 1", out)

    def test_cli_subprocess_pass_and_duplicate_violation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = Path(tmp_dir) / "repo"
            base = _init_repo(repo)
            ok_head = _commit_file(
                repo, f"{ROOT}/AID-2026-701/manifest.yaml", "work_item_id: AID-2026-701\n", "unique"
            )
            dup_head = _commit_file(
                repo, f"{ROOT}/AID-2026-702/manifest.yaml", "work_item_id: AID-2026-701\n", "duplicate"
            )
            ok_proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "--base", base, "--head", ok_head],
                cwd=str(repo), capture_output=True, text=True, check=False,
            )
            dup_proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "--base", base, "--head", dup_head],
                cwd=str(repo), capture_output=True, text=True, check=False,
            )

        self.assertEqual(ok_proc.returncode, 0)
        self.assertIn("WORK-ITEM UNIQUENESS: PASS", ok_proc.stdout)
        self.assertEqual(dup_proc.returncode, 1)
        self.assertIn("DUPLICATE_WORK_ITEM_ID AID-2026-701", dup_proc.stdout)

    def test_cli_boundary_and_argument_validation(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc_missing_head = checker.main(["--base", "HEAD"])
        self.assertEqual(rc_missing_head, 2)
        self.assertIn("missing required ref(s): --head", buf.getvalue())

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc_missing_base = checker.main(["--head", "HEAD"])
        self.assertEqual(rc_missing_base, 2)
        self.assertIn("missing required ref(s): --base", buf.getvalue())

        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = Path(tmp_dir) / "repo"
            _init_repo(repo)
            base = _commit_file(
                repo, DEFAULT_REGISTRY, "schema_version: 1\nclaims: []\n", "ledger"
            )

            rc, out = _run_check(repo, base, base, pull_request=42)
            self.assertEqual(rc, 2)
            self.assertIn("--pull-request requires --repository", out)

            rc, out = _run_check(repo, base, "nonexistent-ref-xyz")
            self.assertEqual(rc, 2)
            self.assertIn("WORK-ITEM UNIQUENESS: INCOMPLETE", out)

            rc, out = _run_check(repo, base, base, registry_ref=base, remote=None)
            self.assertEqual(rc, 2)
            self.assertIn("authoritative mode requires --remote", out)


if __name__ == "__main__":
    unittest.main()
