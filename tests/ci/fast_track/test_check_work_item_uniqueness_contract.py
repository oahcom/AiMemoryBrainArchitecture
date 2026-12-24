#!/usr/bin/env python3
"""CLI contract tests for scripts/ci/check_work_item_uniqueness.py."""
from __future__ import annotations

from pathlib import Path
import subprocess
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT_PATH = REPO_ROOT / "scripts" / "ci" / "check_work_item_uniqueness.py"
ROOT = "14-ai-development/work-items"
DEFAULT_REGISTRY = f"{ROOT}/registry/work-item-claims.yaml"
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


def _run_cli(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["python3", str(SCRIPT_PATH), *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=False,
    )


class CheckWorkItemUniquenessContractTests(unittest.TestCase):
    def test_unique_ids_pass_including_4_digit_aid_and_fix(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = Path(tmp_dir) / "repo"
            _init_repo(repo)
            base = _commit_file(
                repo,
                f"{ROOT}/AID-2026-101/manifest.yaml",
                "work_item_id: AID-2026-101\n",
                "base item",
            )
            _commit_file(
                repo,
                f"{ROOT}/AID-2026-1002/manifest.yaml",
                "work_item_id: AID-2026-1002\n",
                "4-digit aid",
            )
            _commit_file(
                repo,
                f"{ROOT}/FIX-2026-A/manifest.yaml",
                "work_item_id: FIX-2026-A\n",
                "short fix item",
            )
            head = _commit_file(
                repo,
                f"{ROOT}/FIX-2026-CI-01/manifest.yml",
                "work_item_id: FIX-2026-CI-01\n",
                "fix item",
            )
            proc = _run_cli(repo, "--base", base, "--head", head)

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("WORK-ITEM UNIQUENESS: PASS", proc.stdout)
        self.assertIn("introduced=3", proc.stdout)
        self.assertIn("shared=1", proc.stdout)

    def test_supported_identity_shapes_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = Path(tmp_dir) / "repo"
            base = _init_repo(repo)
            _commit_file(
                repo,
                f"{ROOT}/AID-2026-011/manifest.yaml",
                "aid: AID-2026-011\n",
                "legacy aid field",
            )
            _commit_file(
                repo,
                f"{ROOT}/FIX-2026-NET-1/manifest.yaml",
                "work_item_id: FIX-2026-NET-1\naid: FIX-2026-NET-1\n",
                "matching work_item_id and aid",
            )
            head = _commit_file(
                repo,
                f"{ROOT}/AID-2026-1024/manifest.yaml",
                (
                    "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
                    "work_item:\n"
                    "  proposed_id: AID-2026-1024\n"
                    "  identifier_status: coordinator_verified_unique_see_identifier_evidence\n"
                ),
                "stage 0 nested proposed_id",
            )
            proc = _run_cli(repo, "--base", base, "--head", head)

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("WORK-ITEM UNIQUENESS: PASS", proc.stdout)
        self.assertIn("introduced=3", proc.stdout)

    def test_invalid_conflicting_and_unauthorized_identity_shapes_fail(self) -> None:
        cases = (
            (
                "missing_id",
                "title: no id\n",
                "no supported work-item identity field",
            ),
            (
                "bad_id_format",
                "work_item_id: BAD-ID\n",
                "not a valid work-item id",
            ),
            (
                "lowercase_aid",
                "work_item_id: aid-2026-001\n",
                "not a valid work-item id",
            ),
            (
                "conflicting_fields",
                "work_item_id: AID-2026-001\naid: AID-2026-002\n",
                "conflicting work-item identity",
            ),
            (
                "missing_identifier_status",
                "work_item:\n  proposed_id: AID-2026-003\n",
                "identifier_status is missing",
            ),
            (
                "wrong_record_type",
                (
                    "record_type: OTHER_TYPE\n"
                    "work_item:\n"
                    "  proposed_id: AID-2026-004\n"
                    "  identifier_status: coordinator_verified_unique_see_identifier_evidence\n"
                ),
                "record_type must be",
            ),
        )
        for label, yaml_body, expected_msg in cases:
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as tmp_dir:
                    repo = Path(tmp_dir) / "repo"
                    base = _init_repo(repo)
                    head = _commit_file(
                        repo,
                        f"{ROOT}/AID-2026-001/manifest.yaml",
                        yaml_body,
                        label,
                    )
                    proc = _run_cli(repo, "--base", base, "--head", head)

                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertIn("WORK_ITEM_ID_MISSING", proc.stdout)
                self.assertIn(expected_msg, proc.stdout)
                self.assertIn("WORK-ITEM UNIQUENESS: VIOLATION", proc.stdout)

    def test_shared_id_modify_and_delete_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = Path(tmp_dir) / "repo"
            _init_repo(repo)
            _commit_file(
                repo,
                f"{ROOT}/AID-2026-201/manifest.yaml",
                "work_item_id: AID-2026-201\n",
                "add 201",
            )
            base = _commit_file(
                repo,
                f"{ROOT}/AID-2026-202/manifest.yaml",
                "work_item_id: AID-2026-202\n",
                "add 202",
            )
            _commit_file(
                repo,
                f"{ROOT}/AID-2026-201/manifest.yaml",
                "work_item_id: AID-2026-201\nstatus: updated\n",
                "modify 201",
            )
            head = _delete_file(repo, f"{ROOT}/AID-2026-202/manifest.yaml", "delete 202")
            proc = _run_cli(repo, "--base", base, "--head", head)

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("WORK-ITEM UNIQUENESS: PASS", proc.stdout)

    def test_duplicate_work_item_id_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = Path(tmp_dir) / "repo"
            base = _init_repo(repo)
            _commit_file(
                repo,
                f"{ROOT}/AID-2026-301/manifest.yaml",
                "work_item_id: AID-2026-301\n",
                "first 301",
            )
            head = _commit_file(
                repo,
                f"{ROOT}/AID-2026-302/manifest.yaml",
                "work_item_id: AID-2026-301\n",
                "dup 301",
            )
            proc = _run_cli(repo, "--base", base, "--head", head)

        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("DUPLICATE_WORK_ITEM_ID AID-2026-301", proc.stdout)
        self.assertIn("WORK_ITEM_PATH_ID_MISMATCH", proc.stdout)
        self.assertIn("WORK-ITEM UNIQUENESS: VIOLATION", proc.stdout)

    def test_missing_id_and_path_id_mismatch_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = Path(tmp_dir) / "repo"
            base = _init_repo(repo)
            _commit_file(
                repo,
                f"{ROOT}/AID-2026-401/manifest.yaml",
                "title: missing id\n",
                "missing id",
            )
            head = _commit_file(
                repo,
                f"{ROOT}/AID-2026-402/manifest.yaml",
                "work_item_id: AID-2026-499\n",
                "mismatch",
            )
            proc = _run_cli(repo, "--base", base, "--head", head)

        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("WORK_ITEM_ID_MISSING", proc.stdout)
        self.assertIn("WORK_ITEM_PATH_ID_MISMATCH", proc.stdout)

    def test_unparseable_or_non_mapping_manifest_returns_incomplete(self) -> None:
        for bad_yaml in ("work_item_id: [unterminated\n", "- item1\n- item2\n"):
            with self.subTest(bad_yaml=bad_yaml):
                with tempfile.TemporaryDirectory() as tmp_dir:
                    repo = Path(tmp_dir) / "repo"
                    base = _init_repo(repo)
                    head = _commit_file(
                        repo,
                        f"{ROOT}/AID-2026-450/manifest.yaml",
                        bad_yaml,
                        "bad yaml",
                    )
                    proc = _run_cli(repo, "--base", base, "--head", head)

                self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
                self.assertIn("WORK-ITEM UNIQUENESS: INCOMPLETE", proc.stdout)

    def test_non_canonical_paths_ignored(self) -> None:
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
                repo,
                f"{ROOT}/AID-2026-501/manifest.yaml",
                "work_item_id: AID-2026-501\n",
                "canonical",
            )
            proc = _run_cli(repo, "--base", base, "--head", head)

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("WORK-ITEM UNIQUENESS: PASS", proc.stdout)
        self.assertIn("introduced=1", proc.stdout)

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
                repo,
                f"{ROOT}/AID-2026-601/manifest.yaml",
                "work_item_id: AID-2026-601\n",
                "add 601",
            )
            other_proc = _run_cli(
                repo,
                "--base",
                base,
                "--head",
                head,
                "--pull-request",
                "200",
                "--repository",
                REPOSITORY,
            )
            own_proc = _run_cli(
                repo,
                "--base",
                base,
                "--head",
                head,
                "--pull-request",
                "100",
                "--repository",
                REPOSITORY,
            )

        self.assertEqual(other_proc.returncode, 1, other_proc.stdout + other_proc.stderr)
        self.assertIn(
            "already CLAIMED in the claim ledger by pull request 100",
            other_proc.stdout,
        )
        self.assertEqual(own_proc.returncode, 0, own_proc.stdout + own_proc.stderr)
        self.assertIn("WORK-ITEM UNIQUENESS: PASS", own_proc.stdout)

    def test_candidate_introduced_in_tree_ledger_rejected_as_incomplete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = Path(tmp_dir) / "repo"
            base = _init_repo(repo)
            head = _commit_file(
                repo,
                DEFAULT_REGISTRY,
                "schema_version: 1\nclaims: []\n",
                "candidate adds ledger",
            )
            proc = _run_cli(repo, "--base", base, "--head", head)

        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("WORK-ITEM UNIQUENESS: INCOMPLETE", proc.stdout)

    def test_malformed_base_ledger_schema_version_returns_incomplete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = Path(tmp_dir) / "repo"
            _init_repo(repo)
            base = _commit_file(
                repo,
                DEFAULT_REGISTRY,
                "schema_version: 99\nclaims: []\n",
                "bad schema",
            )
            proc = _run_cli(repo, "--base", base, "--head", base)

        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("schema_version: 1", proc.stdout)

    def test_cli_boundary_and_argument_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = Path(tmp_dir) / "repo"
            _init_repo(repo)
            base = _commit_file(
                repo,
                DEFAULT_REGISTRY,
                "schema_version: 1\nclaims: []\n",
                "ledger",
            )

            missing_head = _run_cli(repo, "--base", base)
            self.assertEqual(missing_head.returncode, 2)
            self.assertIn("missing required ref(s): --head", missing_head.stdout)

            missing_base = _run_cli(repo, "--head", base)
            self.assertEqual(missing_base.returncode, 2)
            self.assertIn("missing required ref(s): --base", missing_base.stdout)

            pr_no_repo = _run_cli(repo, "--base", base, "--head", base, "--pull-request", "42")
            self.assertEqual(pr_no_repo.returncode, 2)
            self.assertIn("--pull-request requires --repository", pr_no_repo.stdout)

            bad_ref = _run_cli(repo, "--base", base, "--head", "nonexistent-ref-xyz")
            self.assertEqual(bad_ref.returncode, 2)
            self.assertIn("WORK-ITEM UNIQUENESS: INCOMPLETE", bad_ref.stdout)

            auth_no_remote = _run_cli(
                repo, "--base", base, "--head", base, "--registry-ref", base
            )
            self.assertEqual(auth_no_remote.returncode, 2)
            self.assertIn("authoritative mode requires --remote", auth_no_remote.stdout)


if __name__ == "__main__":
    unittest.main()
