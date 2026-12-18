#!/usr/bin/env python3
"""Zero-mock real-git unit tests for scripts/ci/check_supersedes_code_conservation.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import check_supersedes_code_conservation as gate


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )
    return proc.stdout.strip()


def _commit_files(
    repo: Path,
    files: dict[str, str],
    message: str,
) -> str:
    for rel, content in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "--allow-empty", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


class SupersedesCodeConservationTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="aimba-supersedes-test-")
        self.repo = Path(self._tmp.name) / "repo"
        self.repo.mkdir()
        _git(self.repo, "init", "-b", "main")
        _git(self.repo, "config", "user.name", "Test User")
        _git(self.repo, "config", "user.email", "test@example.com")
        self.main_base = _commit_files(
            self.repo,
            {
                "README.md": "# AIMBA\n",
                "scripts/ci/existing.py": "VALUE = 1\n",
            },
            "chore: initial main",
        )
        _git(self.repo, "update-ref", "refs/remotes/origin/main", self.main_base)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _sync_origin_main(self, sha: str) -> None:
        _git(self.repo, "update-ref", "refs/remotes/origin/main", sha)

    def test_1_normal_pr_without_supersedes_fast_passes(self) -> None:
        """Scenario 1: Normal PR without supersedes_commits passes immediately."""
        _git(self.repo, "checkout", "-b", "release/2026-12-18", "main")
        base_sha = _git(self.repo, "rev-parse", "HEAD")
        _git(self.repo, "checkout", "-b", "feat/normal-pr")
        head_sha = _commit_files(
            self.repo,
            {"scripts/ci/helper.py": "def ok(): return True\n"},
            "feat: normal change",
        )
        body = (
            "## Summary\n\nNormal PR with code example:\n"
            "```text\nsupersedes_commits: deadbeef1234\n```\n"
        )
        result = gate.evaluate_supersedes_conservation(
            repo_root=self.repo,
            base_ref="release/2026-12-18",
            base_sha=base_sha,
            head_sha=head_sha,
            pr_body=body,
        )
        self.assertTrue(result.ok, msg=result.errors)
        self.assertEqual(result.declared_commits, ())

    def test_2_pure_report_shell_pr_fails_closed(self) -> None:
        """Scenario 2: Pure report shell PR (#4309/#4313/#4314 pattern) fails closed."""
        _git(self.repo, "checkout", "-b", "ejected/old-feature", "main")
        old_sha = _commit_files(
            self.repo,
            {
                ".github/workflows/pr-gate.yml": "name: PR Gate\n",
                "scripts/ci/important_gate.py": "print('real code')\n",
                "14-ai-development/reports/old-note.md": "note\n",
            },
            "feat: real workflow and gate code",
        )

        _git(self.repo, "checkout", "-b", "release/2026-12-18", "main")
        base_sha = _git(self.repo, "rev-parse", "HEAD")
        _git(self.repo, "checkout", "-b", "docs/shell-reconciliation")
        head_sha = _commit_files(
            self.repo,
            {
                "14-ai-development/reports/reconcile.md": "report only\n",
                "docs/en/14-ai-development/reports/reconcile.md": "report only\n",
                "docs/zh-CN/14-ai-development/reports/reconcile.md": "仅报告\n",
            },
            "docs: shell reconciliation report",
        )

        body = f"<!-- aimba-supersedes-commit: {old_sha} -->\n"
        result = gate.evaluate_supersedes_conservation(
            repo_root=self.repo,
            base_ref="release/2026-12-18",
            base_sha=base_sha,
            head_sha=head_sha,
            pr_body=body,
        )
        self.assertFalse(result.ok)
        joined = "\n".join(result.errors)
        self.assertIn("CODE_CONSERVATION_VIOLATION", joined)
        self.assertIn(".github/workflows/pr-gate.yml", joined)
        self.assertIn("scripts/ci/important_gate.py", joined)
        self.assertNotIn("14-ai-development/reports/old-note.md", joined)

    def test_3_release_branch_ancestor_zero_diff_trap_fails_closed(self) -> None:
        """Scenario 3: old_sha is ancestor of release/*, not on main, with unlanded code -> FAIL-CLOSED."""
        _git(self.repo, "checkout", "-b", "release/2026-12-18", "main")
        old_sha = _commit_files(
            self.repo,
            {
                "scripts/ci/test_bmcp_contract.py": "def test_ok(): pass\n",
                "08-bmcp-protocol/contract.md": "# Contract\n",
            },
            "feat: landed on release only, not on main",
        )
        base_sha = _git(self.repo, "rev-parse", "HEAD")

        _git(self.repo, "checkout", "-b", "fix/supersedes-trap")
        # Even if PR modifies one file or only adds reports, old_sha is on release/*
        # and not on origin/main, so superseding it on release/* is a 0-diff replay trap.
        head_sha = _commit_files(
            self.repo,
            {
                "14-ai-development/reports/trap-reconcile.md": "report\n",
            },
            f"docs: reconcile\n\nAimba-Supersedes-Commit: {old_sha}",
        )

        result = gate.evaluate_supersedes_conservation(
            repo_root=self.repo,
            base_ref="release/2026-12-18",
            base_sha=base_sha,
            head_sha=head_sha,
            pr_body="",
        )
        self.assertFalse(result.ok)
        joined = "\n".join(result.errors)
        self.assertIn("RELEASE_ANCESTOR_ZERO_DIFF_TRAP", joined)
        self.assertIn("scripts/ci/test_bmcp_contract.py", joined)
        self.assertIn("08-bmcp-protocol/contract.md", joined)

    def test_4_legal_supersedes_all_substantive_files_equivalent_in_main_passes(self) -> None:
        """Scenario 4: All substantive files from old_sha exist equivalently on origin/main -> PASS."""
        _git(self.repo, "checkout", "-b", "release/2026-12-18", "main")
        old_sha = _commit_files(
            self.repo,
            {
                "scripts/ci/existing.py": "VALUE = 2\n",
                "docs/guide.md": "# Guide v2\n",
                "14-ai-development/work-items/AID-2027-001/manifest.yaml": "id: AID-2027-001\n",
            },
            "feat: change later absorbed into main",
        )
        release_base = _git(self.repo, "rev-parse", "HEAD")

        # Simulate main hotfix absorbing the exact substantive changes (plus an extra line).
        _git(self.repo, "checkout", "main")
        new_main = _commit_files(
            self.repo,
            {
                "scripts/ci/existing.py": "VALUE = 2\nEXTRA = True\n",
                "docs/guide.md": "# Guide v2\n",
            },
            "fix: hotfix on main absorbing substantive changes",
        )
        self._sync_origin_main(new_main)

        _git(self.repo, "checkout", "-b", "docs/legal-reconcile", release_base)
        head_sha = _commit_files(
            self.repo,
            {"14-ai-development/reports/legal.md": "absorbed on main\n"},
            "docs: legal reconciliation",
        )

        result = gate.evaluate_supersedes_conservation(
            repo_root=self.repo,
            base_ref="release/2026-12-18",
            base_sha=release_base,
            head_sha=head_sha,
            pr_body=f"supersedes_commits: {old_sha}\n",
        )
        self.assertTrue(result.ok, msg=result.errors)
        self.assertEqual(result.declared_commits, (old_sha,))

    def test_5_legal_supersedes_missing_files_carried_in_pr_diff_passes(self) -> None:
        """Scenario 5: Missing substantive files explicitly carried in current PR diff -> PASS."""
        _git(self.repo, "checkout", "-b", "ejected/pr-branch", "main")
        old_sha = _commit_files(
            self.repo,
            {
                "scripts/ci/new_gate.py": "def check(): return 0\n",
                "tests/test_new_gate.py": "def test_it(): assert True\n",
                "14-ai-development/reports/old.md": "old report\n",
            },
            "feat: ejected commit",
        )

        _git(self.repo, "checkout", "-b", "release/2026-12-18", "main")
        base_sha = _git(self.repo, "rev-parse", "HEAD")
        _git(self.repo, "checkout", "-b", "fix/carry-forward")
        head_sha = _commit_files(
            self.repo,
            {
                "scripts/ci/new_gate.py": "def check(): return 0  # rebased\n",
                "tests/test_new_gate.py": "def test_it(): assert True\n",
            },
            "fix: rebased replacement carrying all substantive files",
        )

        result = gate.evaluate_supersedes_conservation(
            repo_root=self.repo,
            base_ref="release/2026-12-18",
            base_sha=base_sha,
            head_sha=head_sha,
            pr_body=f"supersedes_commits: {old_sha}\n",
        )
        self.assertTrue(result.ok, msg=result.errors)
        self.assertEqual(result.declared_commits, (old_sha,))

    def test_6_unresolvable_or_invalid_old_sha_fails_closed(self) -> None:
        """Scenario 6: Unresolvable or malformed old_sha fails closed."""
        _git(self.repo, "checkout", "-b", "release/2026-12-18", "main")
        base_sha = _git(self.repo, "rev-parse", "HEAD")
        _git(self.repo, "checkout", "-b", "fix/bad-sha")
        head_sha = _commit_files(
            self.repo,
            {"scripts/ci/noop.py": "pass\n"},
            "fix: noop",
        )

        missing_sha = "deadbeef" * 5
        res_missing = gate.evaluate_supersedes_conservation(
            repo_root=self.repo,
            base_ref="release/2026-12-18",
            base_sha=base_sha,
            head_sha=head_sha,
            pr_body=f"supersedes_commits: {missing_sha}\n",
        )
        self.assertFalse(res_missing.ok)
        self.assertIn("UNRESOLVABLE_SUPERSEDES_COMMIT", "\n".join(res_missing.errors))

        res_malformed = gate.evaluate_supersedes_conservation(
            repo_root=self.repo,
            base_ref="release/2026-12-18",
            base_sha=base_sha,
            head_sha=head_sha,
            pr_body="supersedes_commits: not-a-sha\n",
        )
        self.assertFalse(res_malformed.ok)
        self.assertIn("Invalid supersedes commit SHA token", "\n".join(res_malformed.errors))

    def test_cli_event_path_integration(self) -> None:
        """Verify CLI --event-path mode works end-to-end."""
        _git(self.repo, "checkout", "-b", "release/2026-12-18", "main")
        base_sha = _git(self.repo, "rev-parse", "HEAD")
        _git(self.repo, "checkout", "-b", "feat/cli-check")
        head_sha = _commit_files(self.repo, {"scripts/ci/x.py": "x = 1\n"}, "feat: x")

        event_file = self.repo / ".event.json"
        event_file.write_text(
            json.dumps(
                {
                    "pull_request": {
                        "base": {"ref": "release/2026-12-18", "sha": base_sha},
                        "head": {"sha": head_sha},
                        "body": "Normal PR without supersedes declaration.",
                    }
                }
            ),
            encoding="utf-8",
        )
        rc = gate.main(["--repo-root", str(self.repo), "--event-path", str(event_file)])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
