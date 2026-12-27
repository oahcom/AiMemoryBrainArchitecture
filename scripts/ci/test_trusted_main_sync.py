#!/usr/bin/env python3
"""Real-git and gate-integration unit tests for scripts/ci/trusted_main_sync.py."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ci import pr_issue_lifecycle, trusted_main_sync


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def _commit_file(repo: Path, relpath: str, content: str, message: str) -> str:
    target = repo / relpath
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    _git(repo, "add", relpath)
    _git(repo, "commit", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


def _make_payload(
    *,
    base_ref: str = "release/2026-12-27",
    head_ref: str = "sync/main-to-release-2026-12-27",
    base_sha: str,
    head_sha: str,
    author: str = "oahcom0831-design",
    head_repo: str = "oahcom/AiMemoryBrainArchitecture",
    base_repo: str = "oahcom/AiMemoryBrainArchitecture",
    labels: list[dict[str, str]] | None = None,
    body: str = "chore(release-train): sync main into release/2026-12-27",
) -> dict[str, object]:
    return {
        "action": "opened",
        "pull_request": {
            "number": 4999,
            "body": body,
            "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/4999",
            "labels": labels or [],
            "user": {"login": author},
            "base": {
                "ref": base_ref,
                "sha": base_sha,
                "repo": {"full_name": base_repo},
            },
            "head": {
                "ref": head_ref,
                "sha": head_sha,
                "repo": {"full_name": head_repo},
            },
        },
    }


class TrustedMainSyncTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name) / "repo"
        self.repo.mkdir()
        _git(self.repo, "init", "-b", "main")
        _git(self.repo, "config", "user.name", "Test User")
        _git(self.repo, "config", "user.email", "test@example.com")

        self.root_sha = _commit_file(self.repo, "README.md", "root\n", "root commit")
        # Create release/2026-12-27 with its own commit.
        _git(self.repo, "checkout", "-b", "release/2026-12-27")
        self.release_sha = _commit_file(
            self.repo, "release-only.txt", "release change\n", "release commit"
        )
        # Advance main with a new commit and pin refs/remotes/origin/main to it.
        _git(self.repo, "checkout", "main")
        self.main_sha = _commit_file(
            self.repo, "main-only.txt", "main change\n", "main commit"
        )
        _git(self.repo, "update-ref", "refs/remotes/origin/main", self.main_sha)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_positive_direct_main_ancestor_exempted(self) -> None:
        payload = _make_payload(base_sha=self.release_sha, head_sha=self.main_sha)
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            payload,
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
        )
        self.assertTrue(dec.exempt, dec.reason)
        self.assertEqual(dec.proof_code, "EXEMPT_MAIN_ANCESTOR")

    def test_positive_clean_two_parent_merge_exempted(self) -> None:
        _git(self.repo, "checkout", "-b", "sync/main-to-release-2026-12-27", self.release_sha)
        _git(self.repo, "merge", "--no-ff", "-m", "sync main into release", self.main_sha)
        merge_sha = _git(self.repo, "rev-parse", "HEAD")

        payload = _make_payload(base_sha=self.release_sha, head_sha=merge_sha)
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            payload,
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=lambda _sha: {
                "author": {"login": "oahcom0831-design"},
                "committer": {"login": "web-flow"},
            },
        )
        self.assertTrue(dec.exempt, dec.reason)
        self.assertEqual(dec.proof_code, "EXEMPT_CLEAN_MAIN_MERGE")

    def test_negative_extra_gate_wiring_commit_blocked(self) -> None:
        # Reproduce PR #4870: matching branch name + trusted author, but adds gate-wiring.txt edit.
        _git(self.repo, "checkout", "-b", "sync/main-to-release-2026-12-27", self.main_sha)
        extra_sha = _commit_file(
            self.repo,
            "scripts/ci/baselines/gate-wiring.txt",
            "extra unauthorized line\n",
            "chore: touch gate-wiring.txt",
        )
        payload = _make_payload(base_sha=self.release_sha, head_sha=extra_sha)
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            payload,
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=lambda _sha: {
                "author": {"login": "oahcom"},
                "committer": {"login": "oahcom"},
            },
        )
        self.assertFalse(dec.exempt)
        self.assertEqual(dec.proof_code, "DENY_EXTRA_FILE_CHANGES")

    def test_negative_evil_merge_with_extra_file_blocked(self) -> None:
        _git(self.repo, "checkout", "-b", "sync/main-to-release-2026-12-27", self.release_sha)
        _git(self.repo, "merge", "--no-commit", "--no-ff", self.main_sha)
        extra = self.repo / "scripts/ci/baselines/gate-wiring.txt"
        extra.parent.mkdir(parents=True, exist_ok=True)
        extra.write_text("smuggled in merge commit\n", encoding="utf-8")
        _git(self.repo, "add", "scripts/ci/baselines/gate-wiring.txt")
        _git(self.repo, "commit", "-m", "evil merge with extra edit")
        evil_sha = _git(self.repo, "rev-parse", "HEAD")

        payload = _make_payload(base_sha=self.release_sha, head_sha=evil_sha)
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            payload,
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=lambda _sha: {
                "author": {"login": "oahcom"},
                "committer": {"login": "oahcom"},
            },
        )
        self.assertFalse(dec.exempt)
        self.assertEqual(dec.proof_code, "DENY_EXTRA_FILE_CHANGES")

    def test_negative_fork_base_head_and_untrusted_identities_blocked(self) -> None:
        # Fork PR
        fork_dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(
                base_sha=self.release_sha,
                head_sha=self.main_sha,
                head_repo="attacker/AiMemoryBrainArchitecture",
            ),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
        )
        self.assertFalse(fork_dec.exempt)
        self.assertEqual(fork_dec.proof_code, "DENY_NOT_SAME_REPO")

        # Non-release base branch
        main_base_dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(
                base_ref="main",
                base_sha=self.release_sha,
                head_sha=self.main_sha,
            ),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
        )
        self.assertFalse(main_base_dec.exempt)
        self.assertEqual(main_base_dec.proof_code, "DENY_BASE_REF")

        # Invalid calendar date in release base
        bad_date_dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(
                base_ref="release/2026-02-30",
                base_sha=self.release_sha,
                head_sha=self.main_sha,
            ),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
        )
        self.assertFalse(bad_date_dec.exempt)
        self.assertEqual(bad_date_dec.proof_code, "DENY_BASE_REF")

        # Normal feature head branch
        feat_head_dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(
                head_ref="feat/normal-pr",
                base_sha=self.release_sha,
                head_sha=self.main_sha,
            ),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
        )
        self.assertFalse(feat_head_dec.exempt)
        self.assertEqual(feat_head_dec.proof_code, "DENY_HEAD_REF")

        # Untrusted PR author
        untrusted_pr_dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(
                author="random-external-dev",
                base_sha=self.release_sha,
                head_sha=self.main_sha,
            ),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
        )
        self.assertFalse(untrusted_pr_dec.exempt)
        self.assertEqual(untrusted_pr_dec.proof_code, "DENY_UNTRUSTED_PR_AUTHOR")

        # Non-pull_request event
        push_dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=self.release_sha, head_sha=self.main_sha),
            event_name="pull_request_target",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
        )
        self.assertFalse(push_dec.exempt)
        self.assertEqual(push_dec.proof_code, "DENY_EVENT_NAME")

    def test_negative_untrusted_or_unverifiable_merge_committer_blocked(self) -> None:
        _git(self.repo, "checkout", "-b", "sync/main-to-release-2026-12-27", self.release_sha)
        _git(self.repo, "merge", "--no-ff", "-m", "sync main", self.main_sha)
        merge_sha = _git(self.repo, "rev-parse", "HEAD")
        payload = _make_payload(base_sha=self.release_sha, head_sha=merge_sha)

        untrusted_dec = trusted_main_sync.evaluate_trusted_main_sync(
            payload,
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=lambda _sha: {
                "author": {"login": "oahcom0831-design"},
                "committer": {"login": "untrusted-bot"},
            },
        )
        self.assertFalse(untrusted_dec.exempt)
        self.assertEqual(untrusted_dec.proof_code, "DENY_UNTRUSTED_COMMIT_IDENTITY")

        no_token_dec = trusted_main_sync.evaluate_trusted_main_sync(
            payload,
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            github_token="",
        )
        self.assertFalse(no_token_dec.exempt)
        self.assertEqual(no_token_dec.proof_code, "DENY_UNVERIFIABLE_COMMITTER")

    def test_pr_issue_lifecycle_validate_only_integration(self) -> None:
        event_file = self.repo / "event.json"

        # 1. Positive: 5-proof zero-diff sync PR without no-issue-required label passes.
        event_file.write_text(
            json.dumps(_make_payload(base_sha=self.release_sha, head_sha=self.main_sha)),
            encoding="utf-8",
        )
        with mock.patch.dict(
            os.environ,
            {
                "GITHUB_EVENT_NAME": "pull_request",
                "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
            },
            clear=False,
        ):
            rc = pr_issue_lifecycle.main(
                [
                    "--event-path",
                    str(event_file),
                    "--validate-only",
                    "--repo",
                    "oahcom/AiMemoryBrainArchitecture",
                    "--repo-root",
                    str(self.repo),
                ]
            )
        self.assertEqual(rc, 0)

        # 2. Negative: sync PR with extra gate-wiring.txt file fails closed.
        _git(self.repo, "checkout", "-b", "sync/main-to-release-2026-12-27", self.main_sha)
        extra_sha = _commit_file(
            self.repo, "scripts/ci/baselines/gate-wiring.txt", "extra\n", "extra change"
        )
        event_file.write_text(
            json.dumps(_make_payload(base_sha=self.release_sha, head_sha=extra_sha)),
            encoding="utf-8",
        )
        with mock.patch.dict(
            os.environ,
            {
                "GITHUB_EVENT_NAME": "pull_request",
                "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
            },
            clear=False,
        ):
            rc = pr_issue_lifecycle.main(
                [
                    "--event-path",
                    str(event_file),
                    "--validate-only",
                    "--repo",
                    "oahcom/AiMemoryBrainArchitecture",
                    "--repo-root",
                    str(self.repo),
                ]
            )
        self.assertEqual(rc, 1)

        # 3. Negative (zero regression): normal business PR without issue ref fails.
        event_file.write_text(
            json.dumps(
                _make_payload(
                    head_ref="feat/business-change",
                    base_sha=self.release_sha,
                    head_sha=self.main_sha,
                )
            ),
            encoding="utf-8",
        )
        with mock.patch.dict(
            os.environ,
            {
                "GITHUB_EVENT_NAME": "pull_request",
                "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
            },
            clear=False,
        ):
            rc = pr_issue_lifecycle.main(
                [
                    "--event-path",
                    str(event_file),
                    "--validate-only",
                    "--repo",
                    "oahcom/AiMemoryBrainArchitecture",
                    "--repo-root",
                    str(self.repo),
                ]
            )
        self.assertEqual(rc, 1)

        # 4. Negative (zero regression): conflicting no-issue-required + Closes #4891 still fails.
        event_file.write_text(
            json.dumps(
                _make_payload(
                    base_sha=self.release_sha,
                    head_sha=self.main_sha,
                    labels=[{"name": "no-issue-required"}],
                    body="Closes #4891",
                )
            ),
            encoding="utf-8",
        )
        with mock.patch.dict(
            os.environ,
            {
                "GITHUB_EVENT_NAME": "pull_request",
                "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
            },
            clear=False,
        ):
            rc = pr_issue_lifecycle.main(
                [
                    "--event-path",
                    str(event_file),
                    "--validate-only",
                    "--repo",
                    "oahcom/AiMemoryBrainArchitecture",
                    "--repo-root",
                    str(self.repo),
                ]
            )
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
