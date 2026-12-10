#!/usr/bin/env python3
"""Regression tests for exact-SHA orphan & malformed claim-ref exemptions."""
from __future__ import annotations

import os
import io
import contextlib
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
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

    def test_orphan_pinned_aid_cannot_be_allocated_even_with_matching_b_owner(
        self,
    ) -> None:
        """An exact-SHA orphan ref establishes no A authority regardless of B."""
        aid = "AID-2027-215"
        with tempfile.TemporaryDirectory() as temp:
            repo = _init_repo(Path(temp))
            base = _commit_file(repo, "README.md", "base\n", "base")
            manifest = (
                f"work_item_id: {aid}\n"
                "status: DRAFT\n"
            )
            head = _commit_file(
                repo,
                f"14-ai-development/work-items/{aid}/manifest.yaml",
                manifest,
                "introduce orphan-pinned aid",
            )
            orphan_sha = base
            _git(repo, "update-ref", f"refs/heads/aid-claims/{aid}", orphan_sha)
            baseline_path = repo / checker.ORPHAN_BASELINE
            baseline_path.parent.mkdir(parents=True, exist_ok=True)
            baseline_path.write_text(f"{aid} {orphan_sha}\n", encoding="utf-8")

            b_claims = [
                {
                    "work_item_id": aid,
                    "status": "CLAIMED",
                    "repository": "oahcom/AiMemoryBrainArchitecture",
                    "pull_request": 42,
                    "owner_work_item": aid,
                    "claimed_at": "2026-12-10T10:41:11Z",
                    "updated_at": "2026-12-10T10:41:11Z",
                    "reservation": {
                        "method": "migration",
                        "ref": f"refs/heads/aid-claims/{aid}",
                        "ref_commit_sha": orphan_sha,
                    },
                }
            ]
            output = io.StringIO()
            previous = Path.cwd()
            os.chdir(repo)
            try:
                with (
                    contextlib.redirect_stdout(output),
                    unittest.mock.patch.object(
                        checker,
                        "load_authoritative_registry",
                        return_value=(b_claims, "test-registry"),
                    ),
                    unittest.mock.patch.object(
                        checker,
                        "list_aid_claim_refs",
                        return_value={aid: orphan_sha},
                    ),
                    unittest.mock.patch.object(
                        checker, "fetch_aid_claim_refs"
                    ),
                    unittest.mock.patch.object(
                        checker, "list_aid_event_refs", return_value={}
                    ),
                    unittest.mock.patch.object(
                        checker, "fetch_aid_event_refs"
                    ),
                    unittest.mock.patch.object(
                        checker,
                        "read_aid_claim_events",
                        return_value=({}, []),
                    ),
                ):
                    rc = checker.check(
                        base,
                        head,
                        pull_request=42,
                        repository="oahcom/AiMemoryBrainArchitecture",
                        registry_ref="test-registry",
                        remote="origin",
                    )
            finally:
                os.chdir(previous)

            rendered = output.getvalue()
            self.assertEqual(rc, 1, rendered)
            self.assertIn(f"WORK_ITEM_ID_ALREADY_RESERVED {aid}", rendered)
            self.assertIn("no A-side allocation authority", rendered)


if __name__ == "__main__":
    unittest.main(verbosity=2)
