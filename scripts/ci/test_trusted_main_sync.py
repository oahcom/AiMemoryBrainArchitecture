#!/usr/bin/env python3
"""Real-git and gate-integration unit tests for scripts/ci/trusted_main_sync.py."""

from __future__ import annotations

import json
import contextlib
import importlib.util
import io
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

from scripts.ci import (
    check_pr_size_guard,
    check_release_pr_owner_gate,
    pr_issue_lifecycle,
    trusted_main_sync,
)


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


def _tree_of_merge(repo: Path, base: str, main: str, *, merge_base: str | None = None) -> str:
    args = ["merge-tree", "--write-tree"]
    if merge_base:
        args.append(f"--merge-base={merge_base}")
    args.extend([base, main])
    return _git(repo, *args).splitlines()[0].strip()


def _commit_linear_sync(
    repo: Path,
    *,
    base_sha: str,
    tree_sha: str,
    trailer_sha: str,
    subject: str = "chore(release-train): sync main into release/2026-12-27",
) -> str:
    message = f"{subject}\n\nSynced-Main-SHA: {trailer_sha}\n"
    return _git(repo, "commit-tree", tree_sha, "-p", base_sha, "-m", message)


def _make_payload(
    *,
    base_ref: str = "release/2026-12-27",
    head_ref: str = "sync/main-to-release-2026-12-27",
    base_sha: str,
    head_sha: str,
    author: str = "oahcom",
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
                "author": {"login": "oahcom"},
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
                "author": {"login": "oahcom"},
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

    def test_default_trusted_logins_match_owner_gate_and_env_override(self) -> None:
        self.assertEqual(
            trusted_main_sync.DEFAULT_TRUSTED_LOGINS,
            check_release_pr_owner_gate.DEFAULT_TRUSTED_LOGINS,
        )
        self.assertNotIn("oahcom0831-design", trusted_main_sync.DEFAULT_TRUSTED_LOGINS)
        with mock.patch.dict(os.environ, {"AIMBA_OWNER_GATE_TRUSTED_LOGINS": ""}, clear=False):
            dec_denied = trusted_main_sync.evaluate_trusted_main_sync(
                _make_payload(
                    author="oahcom0831-design",
                    base_sha=self.release_sha,
                    head_sha=self.main_sha,
                ),
                event_name="pull_request",
                repository="oahcom/AiMemoryBrainArchitecture",
                repo_root=str(self.repo),
            )
            self.assertFalse(dec_denied.exempt)
            self.assertEqual(dec_denied.proof_code, "DENY_UNTRUSTED_PR_AUTHOR")
        with mock.patch.dict(
            os.environ, {"AIMBA_OWNER_GATE_TRUSTED_LOGINS": "oahcom0831-design"}, clear=False
        ):
            dec_allowed = trusted_main_sync.evaluate_trusted_main_sync(
                _make_payload(
                    author="oahcom0831-design",
                    base_sha=self.release_sha,
                    head_sha=self.main_sha,
                ),
                event_name="pull_request",
                repository="oahcom/AiMemoryBrainArchitecture",
                repo_root=str(self.repo),
            )
            self.assertTrue(dec_allowed.exempt, dec_allowed.reason)

    def test_resolve_trusted_logins_explicit_narrowing_vs_default_env(self) -> None:
        with mock.patch.dict(
            os.environ, {"AIMBA_OWNER_GATE_TRUSTED_LOGINS": "env-bot"}, clear=False
        ):
            # Unspecified (None) merges DEFAULT_TRUSTED_LOGINS and env logins.
            default_resolved = trusted_main_sync.resolve_trusted_logins(None)
            self.assertTrue(trusted_main_sync.DEFAULT_TRUSTED_LOGINS.issubset(default_resolved))
            self.assertIn("env-bot", default_resolved)

            # Explicitly narrowed allowlist MUST NOT silently merge defaults or env logins.
            narrowed = trusted_main_sync.resolve_trusted_logins(frozenset({" Only-Bot "}))
            self.assertEqual(narrowed, frozenset({"only-bot"}))
            self.assertEqual(trusted_main_sync.resolve_trusted_logins(frozenset()), frozenset())

            # End-to-end: default author 'oahcom' and env author 'env-bot' are denied when excluded.
            for excluded_author in ("oahcom", "env-bot"):
                with self.subTest(author=excluded_author):
                    dec_denied = trusted_main_sync.evaluate_trusted_main_sync(
                        _make_payload(
                            author=excluded_author,
                            base_sha=self.release_sha,
                            head_sha=self.main_sha,
                        ),
                        event_name="pull_request",
                        repository="oahcom/AiMemoryBrainArchitecture",
                        repo_root=str(self.repo),
                        trusted_logins=frozenset({"only-bot"}),
                    )
                    self.assertFalse(dec_denied.exempt)
                    self.assertEqual(dec_denied.proof_code, "DENY_UNTRUSTED_PR_AUTHOR")

            dec_ok = trusted_main_sync.evaluate_trusted_main_sync(
                _make_payload(
                    author="only-bot",
                    base_sha=self.release_sha,
                    head_sha=self.main_sha,
                ),
                event_name="pull_request",
                repository="oahcom/AiMemoryBrainArchitecture",
                repo_root=str(self.repo),
                trusted_logins=frozenset({"only-bot"}),
            )
            self.assertTrue(dec_ok.exempt, dec_ok.reason)

    def test_negative_cross_day_base_and_head_date_mismatch_rejected(self) -> None:
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(
                base_ref="release/2026-12-27",
                head_ref="sync/main-to-release-2026-12-26",
                base_sha=self.release_sha,
                head_sha=self.main_sha,
            ),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
        )
        self.assertFalse(dec.exempt)
        self.assertEqual(dec.proof_code, "DENY_DATE_MISMATCH")

    def test_negative_shallow_clone_fails_closed(self) -> None:
        shallow_repo = Path(self._tmp.name) / "shallow_clone"
        subprocess.run(
            ["git", "clone", "--depth=1", f"file://{self.repo}", str(shallow_repo)],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(_git(shallow_repo, "rev-parse", "--is-shallow-repository"), "true")
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=self.release_sha, head_sha=self.main_sha),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(shallow_repo),
        )
        self.assertFalse(dec.exempt)
        self.assertEqual(dec.proof_code, "DENY_SHALLOW_OR_BAD_REPO")

    def test_pr_issue_lifecycle_non_validate_only_exempt_and_forged_blocked(self) -> None:
        event_file = self.repo / "sync_event.json"
        # 1. Pure 5-proof sync PR without label or issue ref exits 0 without touching GitHub Issues API.
        event_file.write_text(
            json.dumps(_make_payload(base_sha=self.release_sha, head_sha=self.main_sha)),
            encoding="utf-8",
        )
        with (
            mock.patch.dict(
                os.environ,
                {
                    "GITHUB_EVENT_NAME": "pull_request",
                    "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
                    "GITHUB_TOKEN": "test-token",
                    "AIMBA_OWNER_GATE_TRUSTED_LOGINS": "",
                },
                clear=False,
            ),
            mock.patch.object(
                pr_issue_lifecycle,
                "LifecycleSyncEngine",
                side_effect=AssertionError("LifecycleSyncEngine must not run for exempted sync PR"),
            ),
        ):
            rc_ok = pr_issue_lifecycle.main(
                [
                    "--event-path",
                    str(event_file),
                    "--repo",
                    "oahcom/AiMemoryBrainArchitecture",
                    "--repo-root",
                    str(self.repo),
                ]
            )
        self.assertEqual(rc_ok, 0)

        # 2. Forged sync PR smuggling gate-wiring.txt is blocked (exit 1).
        _git(self.repo, "checkout", "-b", "sync/main-to-release-2026-12-27", self.main_sha)
        extra_sha = _commit_file(
            self.repo, "scripts/ci/baselines/gate-wiring.txt", "extra\n", "extra change"
        )
        event_file.write_text(
            json.dumps(_make_payload(base_sha=self.release_sha, head_sha=extra_sha)),
            encoding="utf-8",
        )
        with (
            mock.patch.dict(
                os.environ,
                {
                    "GITHUB_EVENT_NAME": "pull_request",
                    "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
                    "GITHUB_TOKEN": "test-token",
                    "AIMBA_OWNER_GATE_TRUSTED_LOGINS": "",
                },
                clear=False,
            ),
            mock.patch.object(
                trusted_main_sync,
                "_fetch_github_commit",
                return_value={"author": {"login": "oahcom"}, "committer": {"login": "oahcom"}},
            ),
        ):
            rc_bad = pr_issue_lifecycle.main(
                [
                    "--event-path",
                    str(event_file),
                    "--repo",
                    "oahcom/AiMemoryBrainArchitecture",
                    "--repo-root",
                    str(self.repo),
                ]
            )
        self.assertEqual(rc_bad, 1)

    def test_pr_size_guard_blocks_forged_sync_branch_name_only(self) -> None:
        _git(self.repo, "checkout", "-b", "sync/main-to-release-2026-12-27", self.release_sha)
        for i in range(52):
            p = self.repo / f"src/f_{i:02d}.py"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(f"v = {i}\n", encoding="utf-8")
        _git(self.repo, "add", "-A")
        _git(self.repo, "commit", "-m", "forged oversized sync")
        forged_sha = _git(self.repo, "rev-parse", "HEAD")

        rc, msg = check_pr_size_guard.evaluate_pr_size(
            base=self.release_sha,
            head=forged_sha,
            head_ref="sync/main-to-release-2026-12-27",
            base_ref="release/2026-12-27",
            repo_root=self.repo,
        )
        self.assertEqual(rc, 1, msg)
        self.assertIn("exceeds limit", msg)

    def test_owner_gate_blocks_sync_pr_smuggling_gate_wiring(self) -> None:
        # Clean zero-diff sync PR is exempted.
        clean_payload = _make_payload(base_sha=self.release_sha, head_sha=self.main_sha)
        event_file = self.repo / "owner_event.json"
        event_file.write_text(json.dumps(clean_payload), encoding="utf-8")
        clean_ev = check_release_pr_owner_gate.parse_event(str(event_file))
        skipped = check_release_pr_owner_gate.check_skip(
            clean_ev,
            check_release_pr_owner_gate.DEFAULT_TRUSTED_LOGINS,
            repo_root=self.repo,
            github_token="test-token",
        )
        self.assertIsNotNone(skipped)
        assert skipped is not None
        self.assertEqual(skipped[0], 0)

        # Smuggling scripts/ci/baselines/gate-wiring.txt must NOT be exempted.
        _git(self.repo, "checkout", "-b", "sync/main-to-release-2026-12-27", self.main_sha)
        extra_sha = _commit_file(
            self.repo,
            "scripts/ci/baselines/gate-wiring.txt",
            "smuggled\n",
            "smuggle gate-wiring",
        )
        bad_payload = _make_payload(base_sha=self.release_sha, head_sha=extra_sha)
        event_file.write_text(json.dumps(bad_payload), encoding="utf-8")
        bad_ev = check_release_pr_owner_gate.parse_event(str(event_file))
        skipped_bad = check_release_pr_owner_gate.check_skip(
            bad_ev,
            check_release_pr_owner_gate.DEFAULT_TRUSTED_LOGINS,
            repo_root=self.repo,
            github_token="test-token",
            commit_fetcher=lambda _sha: {
                "author": {"login": "oahcom"},
                "committer": {"login": "oahcom"},
            },
        )
        self.assertIsNone(skipped_bad)

    def test_check_bilingual_docs_trusted_main_sync_exempt_end_to_end(self) -> None:
        script_path = REPO_ROOT / "scripts" / "check_bilingual_docs.py"
        spec = importlib.util.spec_from_file_location("check_bilingual_docs_e2e", script_path)
        assert spec is not None and spec.loader is not None
        gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gate)

        def _run_bilingual(
            repo: Path, base: str, head: str, *, exempt_flag: bool, pr_body: str = ""
        ) -> tuple[int, str]:
            bl = repo / "scripts" / "bilingual-baseline.txt"
            ci_bl = repo / "scripts" / "ci" / "baselines" / "bilingual-docs.txt"
            bl.parent.mkdir(parents=True, exist_ok=True)
            ci_bl.parent.mkdir(parents=True, exist_ok=True)
            bl.write_text("", encoding="utf-8")
            ci_bl.write_text("", encoding="utf-8")
            out_buf, err_buf = io.StringIO(), io.StringIO()
            argv = ["check_bilingual_docs.py"] + (
                ["--trusted-main-sync-exempt"] if exempt_flag else []
            )
            env = {
                "GITHUB_EVENT_NAME": "pull_request",
                "BASE_SHA": base,
                "HEAD_SHA": head,
                "PR_BODY": pr_body,
            }
            with (
                mock.patch.object(gate, "ROOT", repo),
                mock.patch.object(gate, "BASELINE_PATH", bl),
                mock.patch.object(gate, "CI_BASELINE_PATH", ci_bl),
                mock.patch.object(gate, "check_prompt_library", return_value=[]),
                mock.patch.object(gate, "check_embedded_registration_history", return_value=[]),
                mock.patch.object(sys, "argv", argv),
                mock.patch.dict(os.environ, env, clear=False),
                contextlib.redirect_stdout(out_buf),
                contextlib.redirect_stderr(err_buf),
            ):
                rc = gate.main()
            return rc, out_buf.getvalue() + err_buf.getvalue()

        b_repo = Path(self._tmp.name) / "bilingual_repo"
        b_repo.mkdir()
        _git(b_repo, "init", "-b", "main")
        _git(b_repo, "config", "user.name", "Test User")
        _git(b_repo, "config", "user.email", "test@example.com")
        base_sha = _commit_file(b_repo, "README.md", "# seed\n", "seed")

        # 1. Empty diff passes with --trusted-main-sync-exempt, fails without it.
        rc_empty_ok, out_empty_ok = _run_bilingual(b_repo, base_sha, base_sha, exempt_flag=True)
        self.assertEqual(rc_empty_ok, 0, out_empty_ok)
        self.assertIn("TRUSTED_MAIN_SYNC_EXEMPT", out_empty_ok)
        rc_empty_fail, out_empty_fail = _run_bilingual(b_repo, base_sha, base_sha, exempt_flag=False)
        self.assertEqual(rc_empty_fail, 2, out_empty_fail)
        self.assertIn("NOT_APPLICABLE", out_empty_fail)

        # 2. Non-empty paired bilingual doc change without PR-body manifest passes when exempt, fails otherwise.
        for rel, text in (
            ("00-governance/sync-doc.md", "# Source\n"),
            ("docs/en/00-governance/sync-doc.md", "# EN\n"),
            ("docs/zh-CN/00-governance/sync-doc.md", "# ZH\n"),
        ):
            p = b_repo / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        _git(b_repo, "add", "-A")
        _git(b_repo, "commit", "-m", "add paired docs")
        paired_sha = _git(b_repo, "rev-parse", "HEAD")
        rc_paired_ok, out_paired_ok = _run_bilingual(b_repo, base_sha, paired_sha, exempt_flag=True)
        self.assertEqual(rc_paired_ok, 0, out_paired_ok)
        rc_paired_fail, _ = _run_bilingual(b_repo, base_sha, paired_sha, exempt_flag=False)
        self.assertEqual(rc_paired_fail, 1)

        # 3. Adding a new unpaired bilingual gap is STILL blocked even with --trusted-main-sync-exempt.
        gap_sha = _commit_file(b_repo, "00-governance/unpaired-gap.md", "# Gap\n", "add gap")
        rc_gap, out_gap = _run_bilingual(b_repo, paired_sha, gap_sha, exempt_flag=True)
        self.assertEqual(rc_gap, 2, out_gap)
        self.assertIn("New bilingual gap outside frozen baseline", out_gap)


    def test_positive_single_parent_linear_sync_trailer_exempted(self) -> None:
        expected_tree = _tree_of_merge(self.repo, self.release_sha, self.main_sha)
        head_sha = _commit_linear_sync(
            self.repo,
            base_sha=self.release_sha,
            tree_sha=expected_tree,
            trailer_sha=self.main_sha,
        )
        payload = _make_payload(base_sha=self.release_sha, head_sha=head_sha)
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
        self.assertTrue(dec.exempt, dec.reason)
        self.assertEqual(dec.proof_code, "EXEMPT_TRUSTED_LINEAR_SYNC")
        self.assertIn("single-parent train sync", dec.reason)

    def test_positive_single_parent_incremental_sync_uses_previous_trusted_trailer(self) -> None:
        first_tree = _tree_of_merge(self.repo, self.release_sha, self.main_sha)
        prev_marker = _commit_linear_sync(
            self.repo,
            base_sha=self.release_sha,
            tree_sha=first_tree,
            trailer_sha=self.main_sha,
        )
        _git(self.repo, "checkout", "-b", "release/2026-12-27-next", prev_marker)
        release_tip = _commit_file(self.repo, "release-next.txt", "release next\n", "release next")
        _git(self.repo, "checkout", "main")
        main_next = _commit_file(self.repo, "main-next.txt", "main next\n", "main next")
        _git(self.repo, "update-ref", "refs/remotes/origin/main", main_next)

        expected_tree = _tree_of_merge(
            self.repo, release_tip, main_next, merge_base=self.main_sha
        )
        head_sha = _commit_linear_sync(
            self.repo,
            base_sha=release_tip,
            tree_sha=expected_tree,
            trailer_sha=main_next,
        )
        payload = _make_payload(base_sha=release_tip, head_sha=head_sha)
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
        self.assertTrue(dec.exempt, dec.reason)
        self.assertEqual(dec.proof_code, "EXEMPT_TRUSTED_LINEAR_SYNC")
        self.assertIn(f"merge-base={self.main_sha[:12]}", dec.reason)

    def test_negative_single_parent_linear_sync_tampered_tree_blocked(self) -> None:
        _git(self.repo, "checkout", "-b", "forged-tree", self.main_sha)
        forged = _commit_file(
            self.repo,
            "scripts/ci/baselines/gate-wiring.txt",
            "smuggled in linear sync\n",
            "forged extra change",
        )
        forged_tree = _git(self.repo, "rev-parse", f"{forged}^{{tree}}")
        head_sha = _commit_linear_sync(
            self.repo,
            base_sha=self.release_sha,
            tree_sha=forged_tree,
            trailer_sha=self.main_sha,
        )
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=self.release_sha, head_sha=head_sha),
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
        self.assertIn("differs from clean incremental merge-tree", dec.reason)

    def test_negative_single_parent_linear_sync_trailer_mismatch_blocked(self) -> None:
        expected_tree = _tree_of_merge(self.repo, self.release_sha, self.main_sha)
        trusted = lambda _sha: {
            "author": {"login": "oahcom"},
            "committer": {"login": "oahcom"},
        }

        # Trailer pointing at a commit that is not an ancestor of origin/main.
        wrong_target = _commit_linear_sync(
            self.repo,
            base_sha=self.release_sha,
            tree_sha=expected_tree,
            trailer_sha=self.release_sha,
        )
        dec_not_main = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=self.release_sha, head_sha=wrong_target),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=trusted,
        )
        self.assertFalse(dec_not_main.exempt)
        self.assertEqual(dec_not_main.proof_code, "DENY_EXTRA_FILE_CHANGES")
        self.assertIn("is not an ancestor of", dec_not_main.reason)

        # Conflicting duplicate trailers must fail closed.
        dup_msg = (
            "chore(release-train): sync main into release/2026-12-27\n\n"
            f"Synced-Main-SHA: {self.main_sha}\n"
            f"Synced-Main-SHA: {self.release_sha}\n"
        )
        duplicate = _git(
            self.repo, "commit-tree", expected_tree, "-p", self.release_sha, "-m", dup_msg
        )
        dec_dup = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=self.release_sha, head_sha=duplicate),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=trusted,
        )
        self.assertFalse(dec_dup.exempt)
        self.assertEqual(dec_dup.proof_code, "DENY_EXTRA_FILE_CHANGES")

        # Missing trailer must fail closed.
        missing = _git(
            self.repo,
            "commit-tree",
            expected_tree,
            "-p",
            self.release_sha,
            "-m",
            "chore(release-train): sync main into release/2026-12-27",
        )
        dec_missing = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=self.release_sha, head_sha=missing),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=trusted,
        )
        self.assertFalse(dec_missing.exempt)
        self.assertEqual(dec_missing.proof_code, "DENY_EXTRA_FILE_CHANGES")

    def test_negative_single_parent_linear_sync_untrusted_identity_blocked(self) -> None:
        expected_tree = _tree_of_merge(self.repo, self.release_sha, self.main_sha)
        head_sha = _commit_linear_sync(
            self.repo,
            base_sha=self.release_sha,
            tree_sha=expected_tree,
            trailer_sha=self.main_sha,
        )
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=self.release_sha, head_sha=head_sha),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=lambda _sha: {
                "author": {"login": "regular-collaborator"},
                "committer": {"login": "oahcom"},
            },
        )
        self.assertFalse(dec.exempt)
        self.assertEqual(dec.proof_code, "DENY_UNTRUSTED_COMMIT_IDENTITY")

    def test_negative_single_parent_linear_sync_shallow_clone_fails_closed(self) -> None:
        expected_tree = _tree_of_merge(self.repo, self.release_sha, self.main_sha)
        head_sha = _commit_linear_sync(
            self.repo,
            base_sha=self.release_sha,
            tree_sha=expected_tree,
            trailer_sha=self.main_sha,
        )
        shallow_repo = Path(self._tmp.name) / "shallow_linear_sync"
        subprocess.run(
            ["git", "clone", "--depth=1", f"file://{self.repo}", str(shallow_repo)],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(_git(shallow_repo, "rev-parse", "--is-shallow-repository"), "true")
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=self.release_sha, head_sha=head_sha),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(shallow_repo),
            commit_fetcher=lambda _sha: {
                "author": {"login": "oahcom"},
                "committer": {"login": "oahcom"},
            },
        )
        self.assertFalse(dec.exempt)
        self.assertEqual(dec.proof_code, "DENY_SHALLOW_OR_BAD_REPO")

    def _make_conflict_divergence(self) -> tuple[str, str]:
        """Create an add/add conflict: release and main add docs/conflict.md differently."""
        _git(self.repo, "checkout", "release/2026-12-27")
        release_tip = _commit_file(
            self.repo, "docs/conflict.md", "release (ours) version\n", "release side conflict file"
        )
        _git(self.repo, "checkout", "main")
        main_tip = _commit_file(
            self.repo, "docs/conflict.md", "main (theirs) version\n", "main side conflict file"
        )
        _git(self.repo, "update-ref", "refs/remotes/origin/main", main_tip)
        return release_tip, main_tip

    def test_positive_single_parent_ours_resolved_conflict_exempted(self) -> None:
        release_tip, main_tip = self._make_conflict_divergence()
        merge_proc = subprocess.run(
            ["git", "-C", str(self.repo), "merge-tree", "--write-tree", release_tip, main_tip],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(merge_proc.returncode, 1, merge_proc.stdout + merge_proc.stderr)
        self.assertIn("CONFLICT", merge_proc.stdout + merge_proc.stderr)

        base_tree = _git(self.repo, "rev-parse", f"{release_tip}^{{tree}}")
        ours_tree = _git(
            self.repo, "merge-tree", "--write-tree", "-X", "ours", release_tip, main_tip
        ).splitlines()[0].strip()
        self.assertNotEqual(ours_tree, base_tree)
        head_sha = _commit_linear_sync(
            self.repo,
            base_sha=release_tip,
            tree_sha=ours_tree,
            trailer_sha=main_tip,
        )
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=release_tip, head_sha=head_sha),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=lambda _sha: {
                "author": {"login": "oahcom"},
                "committer": {"login": "oahcom"},
            },
        )
        self.assertTrue(dec.exempt, dec.reason)
        self.assertEqual(dec.proof_code, "EXEMPT_TRUSTED_LINEAR_SYNC_OURS_CONFLICT")
        self.assertIn("ours-resolution of 1 conflicted path", dec.reason)
        self.assertIn("equals deterministic --ours tree", dec.reason)

    def test_negative_single_parent_ours_conflict_extra_file_blocked(self) -> None:
        release_tip, main_tip = self._make_conflict_divergence()
        _git(self.repo, "checkout", "-b", "forged-ours-tree", release_tip)
        forged = _commit_file(
            self.repo,
            "scripts/ci/baselines/gate-wiring.txt",
            "smuggled in ours-conflict sync\n",
            "forged extra change",
        )
        forged_tree = _git(self.repo, "rev-parse", f"{forged}^{{tree}}")
        head_sha = _commit_linear_sync(
            self.repo,
            base_sha=release_tip,
            tree_sha=forged_tree,
            trailer_sha=main_tip,
        )
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=release_tip, head_sha=head_sha),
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
        self.assertIn("does not equal deterministic --ours tree", dec.reason)
        self.assertIn("cannot bypass non-conflicting main changes", dec.reason)

    def test_positive_single_parent_ours_conflict_equals_base_without_other_main_changes(self) -> None:
        conflict_repo = Path(self._tmp.name) / "conflict_only_repo"
        conflict_repo.mkdir()
        _git(conflict_repo, "init", "-b", "main")
        _git(conflict_repo, "config", "user.name", "Test User")
        _git(conflict_repo, "config", "user.email", "test@example.com")
        _commit_file(conflict_repo, "README.md", "root\n", "root")
        _git(conflict_repo, "checkout", "-b", "release/2026-12-27")
        release_tip = _commit_file(
            conflict_repo, "docs/conflict.md", "release version\n", "release conflict"
        )
        _git(conflict_repo, "checkout", "main")
        main_tip = _commit_file(
            conflict_repo, "docs/conflict.md", "main version\n", "main conflict"
        )
        _git(conflict_repo, "update-ref", "refs/remotes/origin/main", main_tip)
        base_tree = _git(conflict_repo, "rev-parse", f"{release_tip}^{{tree}}")
        head_sha = _commit_linear_sync(
            conflict_repo,
            base_sha=release_tip,
            tree_sha=base_tree,
            trailer_sha=main_tip,
        )
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=release_tip, head_sha=head_sha),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(conflict_repo),
            commit_fetcher=lambda _sha: {
                "author": {"login": "oahcom"},
                "committer": {"login": "oahcom"},
            },
        )
        self.assertTrue(dec.exempt, dec.reason)
        self.assertEqual(dec.proof_code, "EXEMPT_TRUSTED_LINEAR_SYNC_OURS_CONFLICT")
        self.assertIn("ours-resolution of 1 conflicted path", dec.reason)
        self.assertIn("equals base tree", dec.reason)

    def test_negative_single_parent_ours_conflict_forged_trailer_blocked(self) -> None:
        release_tip, _main_tip = self._make_conflict_divergence()
        base_tree = _git(self.repo, "rev-parse", f"{release_tip}^{{tree}}")
        head_sha = _commit_linear_sync(
            self.repo,
            base_sha=release_tip,
            tree_sha=base_tree,
            trailer_sha=release_tip,
        )
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=release_tip, head_sha=head_sha),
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
        self.assertIn("is not an ancestor of", dec.reason)

    def test_negative_single_parent_base_tree_when_merge_clean_blocked(self) -> None:
        _git(self.repo, "checkout", "main")
        main_tip = _commit_file(
            self.repo, "main-extra.txt", "main extra\n", "main extra change"
        )
        _git(self.repo, "update-ref", "refs/remotes/origin/main", main_tip)
        base_tree = _git(self.repo, "rev-parse", f"{self.release_sha}^{{tree}}")
        head_sha = _commit_linear_sync(
            self.repo,
            base_sha=self.release_sha,
            tree_sha=base_tree,
            trailer_sha=main_tip,
        )
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=self.release_sha, head_sha=head_sha),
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
        self.assertIn("differs from clean incremental merge-tree", dec.reason)

    def test_negative_stale_main_ancestor_snapshot_rejected(self) -> None:
        # Path A: old main ancestor (main later advanced) must not pass by ancestry alone.
        _git(self.repo, "checkout", "main")
        newer_main = _commit_file(
            self.repo, "main-second.txt", "second main\n", "second main commit"
        )
        _git(self.repo, "update-ref", "refs/remotes/origin/main", newer_main)
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=self.release_sha, head_sha=self.main_sha),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
        )
        self.assertFalse(dec.exempt)
        self.assertEqual(dec.proof_code, "DENY_STALE_MAIN_SNAPSHOT")
        self.assertIn("stale main snapshot", dec.reason)
        self.assertIn("current base/main merge-tree", dec.reason)

    def test_negative_stale_main_ancestor_tree_diff_masked_by_base_rejected(self) -> None:
        # Path A: even if merging old main into base happens to equal the current
        # base/main merge-tree, the head tree must still match current main.
        _git(self.repo, "checkout", "release/2026-12-27")
        base_tip = _commit_file(
            self.repo, "main-only.txt", "main change\n", "base independently adds same file"
        )
        _git(self.repo, "checkout", "main")
        _git(self.repo, "rm", "main-only.txt")
        _git(self.repo, "commit", "-m", "revert main-only on main")
        newer_main = _git(self.repo, "rev-parse", "HEAD")
        _git(self.repo, "update-ref", "refs/remotes/origin/main", newer_main)
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=base_tip, head_sha=self.main_sha),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
        )
        self.assertFalse(dec.exempt)
        self.assertEqual(dec.proof_code, "DENY_STALE_MAIN_SNAPSHOT")
        self.assertIn("differs from current main tree", dec.reason)

    def test_negative_stale_two_parent_merge_snapshot_rejected(self) -> None:
        # Path B: clean mechanical merge of old base/main snapshots is stale once main moves.
        _git(self.repo, "checkout", "-b", "sync/main-to-release-2026-12-27", self.release_sha)
        _git(self.repo, "merge", "--no-ff", "-m", "stale sync merge", self.main_sha)
        stale_merge = _git(self.repo, "rev-parse", "HEAD")
        _git(self.repo, "checkout", "main")
        newer_main = _commit_file(
            self.repo, "main-second.txt", "second main\n", "second main commit"
        )
        _git(self.repo, "update-ref", "refs/remotes/origin/main", newer_main)
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=self.release_sha, head_sha=stale_merge),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=lambda _sha: {
                "author": {"login": "oahcom"},
                "committer": {"login": "oahcom"},
            },
        )
        self.assertFalse(dec.exempt)
        self.assertEqual(dec.proof_code, "DENY_STALE_MAIN_SNAPSHOT")
        self.assertIn("stale base/main snapshot", dec.reason)

    def test_negative_stale_single_parent_snapshot_rejected(self) -> None:
        # Path C: old Synced-Main-SHA snapshot tree must not pass against current main.
        _git(self.repo, "checkout", "main")
        newer_main = _commit_file(
            self.repo, "main-second.txt", "second main\n", "second main commit"
        )
        _git(self.repo, "update-ref", "refs/remotes/origin/main", newer_main)
        stale_tree = _tree_of_merge(self.repo, self.release_sha, self.main_sha)
        head_sha = _commit_linear_sync(
            self.repo,
            base_sha=self.release_sha,
            tree_sha=stale_tree,
            trailer_sha=self.main_sha,
        )
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=self.release_sha, head_sha=head_sha),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=lambda _sha: {
                "author": {"login": "oahcom"},
                "committer": {"login": "oahcom"},
            },
        )
        self.assertFalse(dec.exempt)
        self.assertEqual(dec.proof_code, "DENY_STALE_MAIN_SNAPSHOT")
        self.assertIn("stale Synced-Main-SHA", dec.reason)

    def test_positive_single_parent_snapshot_matches_current_main_with_ancestor_trailer(self) -> None:
        _git(self.repo, "checkout", "main")
        newer_main = _commit_file(
            self.repo, "main-second.txt", "second main\n", "second main commit"
        )
        _git(self.repo, "update-ref", "refs/remotes/origin/main", newer_main)
        current_tree = _tree_of_merge(self.repo, self.release_sha, newer_main)
        head_sha = _commit_linear_sync(
            self.repo,
            base_sha=self.release_sha,
            tree_sha=current_tree,
            trailer_sha=self.main_sha,
        )
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=self.release_sha, head_sha=head_sha),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=lambda _sha: {
                "author": {"login": "oahcom"},
                "committer": {"login": "oahcom"},
            },
        )
        self.assertTrue(dec.exempt, dec.reason)
        self.assertEqual(dec.proof_code, "EXEMPT_TRUSTED_LINEAR_SYNC")
        self.assertIn("matches clean incremental merge-tree", dec.reason)

    def _make_prior_single_parent_sync_with_release_edit(self) -> tuple[str, str]:
        """Create base history: release -> single-parent sync -> release edits synced file."""
        s0_tree = _tree_of_merge(self.repo, self.release_sha, self.main_sha)
        s0 = _commit_linear_sync(
            self.repo,
            base_sha=self.release_sha,
            tree_sha=s0_tree,
            trailer_sha=self.main_sha,
        )
        _git(self.repo, "checkout", "-b", "release-with-prior-sync", s0)
        base_tip = _commit_file(
            self.repo,
            "main-only.txt",
            "release edit after prior sync\n",
            "release edits synced file after prior sync",
        )
        return base_tip, self.main_sha

    def test_positive_incremental_sync_after_prior_sync_main_adds_other_file(self) -> None:
        base_tip, prev = self._make_prior_single_parent_sync_with_release_edit()
        _git(self.repo, "checkout", "main")
        newer_main = _commit_file(
            self.repo, "main-second.txt", "second main\n", "main adds another file"
        )
        _git(self.repo, "update-ref", "refs/remotes/origin/main", newer_main)

        # Without --merge-base=prev the default DAG merge-base falsely conflicts
        # on the file introduced by the previous single-parent sync.
        default_proc = subprocess.run(
            ["git", "-C", str(self.repo), "merge-tree", "--write-tree", base_tip, newer_main],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(default_proc.returncode, 0, default_proc.stdout + default_proc.stderr)

        expected_tree = _tree_of_merge(self.repo, base_tip, newer_main, merge_base=prev)
        head_sha = _commit_linear_sync(
            self.repo,
            base_sha=base_tip,
            tree_sha=expected_tree,
            trailer_sha=newer_main,
        )
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=base_tip, head_sha=head_sha),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=lambda _sha: {
                "author": {"login": "oahcom"},
                "committer": {"login": "oahcom"},
            },
        )
        self.assertTrue(dec.exempt, dec.reason)
        self.assertEqual(dec.proof_code, "EXEMPT_TRUSTED_LINEAR_SYNC")
        self.assertIn(f"merge-base={prev[:12]}", dec.reason)

    def test_negative_stale_incremental_snapshot_rejected_after_prior_sync(self) -> None:
        base_tip, prev = self._make_prior_single_parent_sync_with_release_edit()
        _git(self.repo, "checkout", "main")
        newer_main = _commit_file(
            self.repo, "main-second.txt", "second main\n", "main adds another file"
        )
        _git(self.repo, "update-ref", "refs/remotes/origin/main", newer_main)
        stale_tree = _git(self.repo, "rev-parse", f"{base_tip}^{{tree}}")
        stale_head = _commit_linear_sync(
            self.repo,
            base_sha=base_tip,
            tree_sha=stale_tree,
            trailer_sha=prev,
        )
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=base_tip, head_sha=stale_head),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=lambda _sha: {
                "author": {"login": "oahcom"},
                "committer": {"login": "oahcom"},
            },
        )
        self.assertFalse(dec.exempt)
        self.assertEqual(dec.proof_code, "DENY_STALE_MAIN_SNAPSHOT")
        self.assertIn("stale Synced-Main-SHA", dec.reason)

    def test_incremental_same_file_conflict_prev_merge_base_and_base_tree_bypass(self) -> None:
        base_tip, prev = self._make_prior_single_parent_sync_with_release_edit()
        _git(self.repo, "checkout", "main")
        (self.repo / "main-only.txt").write_text("main edit conflicts\n", encoding="utf-8")
        (self.repo / "main-second.txt").write_text("second main\n", encoding="utf-8")
        _git(self.repo, "add", "-A")
        _git(self.repo, "commit", "-m", "main edits synced file and adds another file")
        newer_main = _git(self.repo, "rev-parse", "HEAD")
        _git(self.repo, "update-ref", "refs/remotes/origin/main", newer_main)
        fetcher = lambda _sha: {
            "author": {"login": "oahcom"},
            "committer": {"login": "oahcom"},
        }

        incremental = subprocess.run(
            [
                "git", "-C", str(self.repo), "merge-tree", "--write-tree",
                f"--merge-base={prev}", base_tip, newer_main,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(incremental.returncode, 1, incremental.stdout + incremental.stderr)
        ours_proc = subprocess.run(
            [
                "git", "-C", str(self.repo), "merge-tree", "--write-tree",
                f"--merge-base={prev}", "-X", "ours", base_tip, newer_main,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(ours_proc.returncode, 0, ours_proc.stdout + ours_proc.stderr)
        ours_tree = ours_proc.stdout.splitlines()[0].strip()
        base_tree = _git(self.repo, "rev-parse", f"{base_tip}^{{tree}}")
        self.assertNotEqual(ours_tree, base_tree)
        self.assertIn("main-second.txt", _git(self.repo, "ls-tree", "-r", "--name-only", ours_tree).splitlines())

        good_head = _commit_linear_sync(
            self.repo,
            base_sha=base_tip,
            tree_sha=ours_tree,
            trailer_sha=newer_main,
        )
        dec_ok = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=base_tip, head_sha=good_head),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=fetcher,
        )
        self.assertTrue(dec_ok.exempt, dec_ok.reason)
        self.assertEqual(dec_ok.proof_code, "EXEMPT_TRUSTED_LINEAR_SYNC_OURS_CONFLICT")
        self.assertIn("ours-resolution of 1 conflicted path", dec_ok.reason)
        self.assertIn("equals deterministic --ours tree", dec_ok.reason)
        self.assertIn(f"merge-base={prev[:12]}", dec_ok.reason)

        bypass_head = _commit_linear_sync(
            self.repo,
            base_sha=base_tip,
            tree_sha=base_tree,
            trailer_sha=newer_main,
        )
        dec_bypass = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=base_tip, head_sha=bypass_head),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=fetcher,
        )
        self.assertFalse(dec_bypass.exempt)
        self.assertEqual(dec_bypass.proof_code, "DENY_EXTRA_FILE_CHANGES")
        self.assertIn("does not equal deterministic --ours tree", dec_bypass.reason)
        self.assertIn("cannot bypass non-conflicting main changes", dec_bypass.reason)

        stale_head = _commit_linear_sync(
            self.repo,
            base_sha=base_tip,
            tree_sha=base_tree,
            trailer_sha=prev,
        )
        dec_stale = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=base_tip, head_sha=stale_head),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=fetcher,
        )
        self.assertFalse(dec_stale.exempt)
        self.assertEqual(dec_stale.proof_code, "DENY_STALE_MAIN_SNAPSHOT")

    def test_positive_incremental_same_file_conflict_only_accepts_ours_base_tree(self) -> None:
        base_tip, prev = self._make_prior_single_parent_sync_with_release_edit()
        _git(self.repo, "checkout", "main")
        (self.repo / "main-only.txt").write_text("main edit conflicts\n", encoding="utf-8")
        _git(self.repo, "add", "main-only.txt")
        _git(self.repo, "commit", "-m", "main edits same synced file")
        newer_main = _git(self.repo, "rev-parse", "HEAD")
        _git(self.repo, "update-ref", "refs/remotes/origin/main", newer_main)
        incremental = subprocess.run(
            [
                "git", "-C", str(self.repo), "merge-tree", "--write-tree",
                f"--merge-base={prev}", base_tip, newer_main,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(incremental.returncode, 1, incremental.stdout + incremental.stderr)
        ours_proc = subprocess.run(
            [
                "git", "-C", str(self.repo), "merge-tree", "--write-tree",
                f"--merge-base={prev}", "-X", "ours", base_tip, newer_main,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(ours_proc.returncode, 0, ours_proc.stdout + ours_proc.stderr)
        ours_tree = ours_proc.stdout.splitlines()[0].strip()
        base_tree = _git(self.repo, "rev-parse", f"{base_tip}^{{tree}}")
        self.assertEqual(ours_tree, base_tree)
        head_sha = _commit_linear_sync(
            self.repo,
            base_sha=base_tip,
            tree_sha=base_tree,
            trailer_sha=newer_main,
        )
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=base_tip, head_sha=head_sha),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=lambda _sha: {
                "author": {"login": "oahcom"},
                "committer": {"login": "oahcom"},
            },
        )
        self.assertTrue(dec.exempt, dec.reason)
        self.assertEqual(dec.proof_code, "EXEMPT_TRUSTED_LINEAR_SYNC_OURS_CONFLICT")
        self.assertIn("ours-resolution of 1 conflicted path", dec.reason)
        self.assertIn("equals base tree", dec.reason)
        self.assertIn(f"merge-base={prev[:12]}", dec.reason)

    def test_positive_single_parent_ours_conflict_with_ancestor_trailer_accepted(self) -> None:
        release_tip, main_tip = self._make_conflict_divergence()
        _git(self.repo, "checkout", "main")
        newer_main = _commit_file(
            self.repo, "main-after-conflict.txt", "after conflict\n", "main after conflict"
        )
        _git(self.repo, "update-ref", "refs/remotes/origin/main", newer_main)
        base_tree = _git(self.repo, "rev-parse", f"{release_tip}^{{tree}}")
        ours_tree = _git(
            self.repo, "merge-tree", "--write-tree", "-X", "ours", release_tip, newer_main
        ).splitlines()[0].strip()
        self.assertNotEqual(ours_tree, base_tree)
        head_sha = _commit_linear_sync(
            self.repo,
            base_sha=release_tip,
            tree_sha=ours_tree,
            trailer_sha=main_tip,
        )
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=release_tip, head_sha=head_sha),
            event_name="pull_request",
            repository="oahcom/AiMemoryBrainArchitecture",
            repo_root=str(self.repo),
            commit_fetcher=lambda _sha: {
                "author": {"login": "oahcom"},
                "committer": {"login": "oahcom"},
            },
        )
        self.assertTrue(dec.exempt, dec.reason)
        self.assertEqual(dec.proof_code, "EXEMPT_TRUSTED_LINEAR_SYNC_OURS_CONFLICT")
        self.assertIn("ours-resolution of 1 conflicted path", dec.reason)
        self.assertIn("equals deterministic --ours tree", dec.reason)

    def test_negative_single_parent_ours_conflict_base_tree_cannot_bypass_new_main_change(self) -> None:
        release_tip, _main_tip = self._make_conflict_divergence()
        _git(self.repo, "checkout", "main")
        newer_main = _commit_file(
            self.repo, "main-after-conflict.txt", "after conflict\n", "main after conflict"
        )
        _git(self.repo, "update-ref", "refs/remotes/origin/main", newer_main)
        base_tree = _git(self.repo, "rev-parse", f"{release_tip}^{{tree}}")
        bypass_head = _commit_linear_sync(
            self.repo,
            base_sha=release_tip,
            tree_sha=base_tree,
            trailer_sha=newer_main,
        )
        dec = trusted_main_sync.evaluate_trusted_main_sync(
            _make_payload(base_sha=release_tip, head_sha=bypass_head),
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
        self.assertIn("does not equal deterministic --ours tree", dec.reason)
        self.assertIn("cannot bypass non-conflicting main changes", dec.reason)

    def test_gov_doc_001_uses_trusted_base_trusted_main_sync_copy(self) -> None:
        step = (REPO_ROOT / "scripts" / "ci" / "run_gov_doc_001_step.sh").read_text(
            encoding="utf-8"
        )
        # The trusted copy must live outside the repo worktree (DM-14 census).
        self.assertNotIn("_trusted_base", step)
        self.assertIn('TRUSTED_SYNC_DIR="$(mktemp -d "${RUNNER_TEMP:-/tmp}/trusted-main-sync.XXXXXX")"', step)
        self.assertIn("trap 'rm -rf \"$TRUSTED_SYNC_DIR\"' EXIT", step)
        self.assertIn('git show "${BASE_SHA}:scripts/ci/trusted_main_sync.py"', step)
        self.assertIn('git show "${BASE_SHA}:scripts/ci/markdown_strip.py"', step)
        self.assertIn('env -u PYTHONPATH python3 "$TRUSTED_SYNC_SCRIPT"', step)
        self.assertNotIn("python3 scripts/ci/trusted_main_sync.py", step)


if __name__ == "__main__":
    unittest.main()
