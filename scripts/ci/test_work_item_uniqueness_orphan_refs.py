#!/usr/bin/env python3
"""Regression tests for exact-SHA orphan & malformed claim-ref exemptions."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_work_item_uniqueness as checker  # noqa: E402


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def _init_repo(root: Path) -> Path:
    repo = root / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "test@example.invalid")
    _git(repo, "config", "user.name", "Test")
    _git(repo, "config", "commit.gpgsign", "false")
    return repo


def _commit_file(repo: Path, relpath: str, content: str, message: str) -> str:
    target = repo / relpath
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    _git(repo, "add", relpath)
    _git(repo, "commit", "-qm", message)
    return _git(repo, "rev-parse", "HEAD")


class MalformedOrphanClaimRefTests(unittest.TestCase):
    """Exact-SHA pinning exempts immutable malformed legacy refs only at tip."""

    AID = "AID-2027-201"

    def _malformed_record_tip(self, repo: Path) -> str:
        relpath = checker.CLAIM_RECORD_TEMPLATE.format(work_item_id=self.AID)
        content = (
            f"work_item_id: {self.AID}\n"
            'claimed_at_utc: "2026-12-10T08:29:53Z"\n'
            "claimed_by: github-actions-or-local-ops\n"
            "branch: docs/pg2-01-3364-bmcp-registry-crosswalk\n"
            "pull_request: 3474\n"
            "status: claimed\n"
        )
        sha = _commit_file(repo, relpath, content, "malformed legacy claim")
        _git(repo, "update-ref", f"refs/heads/aid-claims/{self.AID}", sha)
        return sha

    def _read_with_baseline(
        self, repo: Path, sha: str, baseline: str
    ) -> tuple[dict, list[str]]:
        path = repo / checker.ORPHAN_BASELINE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(baseline, encoding="utf-8")
        previous = Path.cwd()
        os.chdir(repo)
        try:
            return checker.read_aid_claim_records({self.AID: sha})
        finally:
            os.chdir(previous)

    def test_exact_sha_exempts_malformed_historical_record(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = _init_repo(Path(temp))
            sha = self._malformed_record_tip(repo)
            records, problems = self._read_with_baseline(
                repo, sha, f"{self.AID} {sha}\n"
            )
            self.assertEqual(problems, [])
            self.assertEqual(records, {})

    def test_sha_mismatch_on_malformed_record_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = _init_repo(Path(temp))
            sha = self._malformed_record_tip(repo)
            records, problems = self._read_with_baseline(
                repo, sha, f"{self.AID} {'0' * 40}\n"
            )
            self.assertEqual(records, {})
            self.assertTrue(
                any("unknown status 'claimed'" in p for p in problems),
                problems,
            )

    def test_unregistered_malformed_record_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = _init_repo(Path(temp))
            sha = self._malformed_record_tip(repo)
            records, problems = self._read_with_baseline(repo, sha, "")
            self.assertEqual(records, {})
            self.assertTrue(
                any("unknown status 'claimed'" in p for p in problems),
                problems,
            )

    def test_exact_sha_does_not_bypass_unreadable_commit(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = _init_repo(Path(temp))
            _commit_file(repo, "init.txt", "ok\n", "init")
            missing_sha = "1" * 40
            records, problems = self._read_with_baseline(
                repo, missing_sha, f"{self.AID} {missing_sha}\n"
            )
            self.assertEqual(records, {})
            self.assertTrue(
                any("readable commit" in p for p in problems),
                problems,
            )

    def test_exact_sha_exempts_non_carrier_orphan_ref(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = _init_repo(Path(temp))
            sha = _commit_file(repo, "README.md", "pr commit\n", "pr commit")
            _git(repo, "update-ref", "refs/heads/aid-claims/AID-2027-210", sha)
            path = repo / checker.ORPHAN_BASELINE
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"AID-2027-210 {sha}\n", encoding="utf-8")
            previous = Path.cwd()
            os.chdir(repo)
            try:
                records, problems = checker.read_aid_claim_records(
                    {"AID-2027-210": sha}
                )
            finally:
                os.chdir(previous)
            self.assertEqual(problems, [])
            self.assertEqual(records, {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
