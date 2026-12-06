"""Unit tests for daytime release integration branch helpers (#2802)."""
from __future__ import annotations

import unittest
from unittest import mock
from datetime import datetime, timezone
import json
import subprocess
import tempfile
from pathlib import Path

from scripts.ci import release_train as rt
from scripts.ci.release_train_integration import (
    audit_integrated_commits,
    build_integration_protection_payload,
    extract_pr_numbers_from_commits,
    fetch_release_branch,
    initialize_staging_branch,
    replay_verified_commits,
    retarget_open_prs,
    should_keep_release_branch_locked,
)


class IntegrationProtectionTests(unittest.TestCase):
    def test_protection_payload_has_all_required_guards(self) -> None:
        checks = ["check-a", "check-b", "check-c", "check-d", "check-e", "check-f"]
        payload = build_integration_protection_payload(checks)
        self.assertEqual(payload["required_status_checks"], {
            "strict": True,
            "checks": [{"context": name, "app_id": 15368} for name in checks],
        })
        self.assertTrue(payload["enforce_admins"])
        self.assertTrue(payload["required_linear_history"])
        self.assertFalse(payload["allow_force_pushes"])
        self.assertFalse(payload["allow_deletions"])
        self.assertFalse(payload["lock_branch"])
        self.assertTrue(build_integration_protection_payload(checks, locked=True)["lock_branch"])

    def test_empty_required_checks_rejected(self) -> None:
        with self.assertRaises(ValueError):
            build_integration_protection_payload([])

    def test_extract_pr_numbers_preserves_commit_order(self) -> None:
        self.assertEqual(
            extract_pr_numbers_from_commits([
                "fix one (#12)",
                "docs (#34) and cherry-pick (#35)",
                "no PR reference",
                "fix: resolve bug (#2816) (#2820)",
                "fix trailing whitespace (#48) ",
                "fix trailing tab (#49)\t",
            ]),
            [12, 35, 2820, 48, 49],
        )

    def test_extract_pr_numbers_rejects_non_terminal_references(self) -> None:
        self.assertEqual(
            extract_pr_numbers_from_commits([
                "fix (#2816) unrelated text",
                "fix (#2816) and more text (#2820) trailing",
                "fix without PR reference",
                "fix (#0)",
                "fix (#-12)",
                "fix (#12x)",
            ]),
            [],
        )

    def test_extract_pr_numbers_accepts_only_terminal_pr_reference(self) -> None:
        self.assertEqual(
            extract_pr_numbers_from_commits([
                "fix: resolve bug (#2816) (#2820)  ",
                "fix: resolve bug (#2816)",
                "fix: resolve bug (#2816) trailing text",
            ]),
            [2820, 2816],
        )

    def test_audit_integrated_commits_is_fail_closed_and_preserves_order(self) -> None:
        commits = [
            {"sha": "a" * 40, "subject": "first (#12)"},
            {"sha": "b" * 40, "subject": "second (#13)"},
            {"sha": "c" * 40, "subject": "unreferenced merge"},
        ]
        fetched = []

        def fetch(number):
            fetched.append(number)
            if number == 13:
                raise RuntimeError("PR unavailable")
            return {
                "number": number, "head": "head-sha",
                "mergeCommit": {"oid": "a" * 40},
            }

        verified, unverified = audit_integrated_commits(
            commits, fetch, lambda meta: (meta["number"] == 12, "2/2 evidence missing"),
        )
        self.assertEqual(fetched, [12, 13])
        self.assertEqual([item["pr_number"] for item in verified], [12])
        self.assertEqual([item["pr_number"] for item in unverified], [13, None])
        self.assertIn("PR unavailable", unverified[0]["reason"])

    def test_audit_rejects_commit_that_does_not_match_pr_squash_sha(self) -> None:
        commits = [{"sha": "a" * 40, "subject": "tampered content (#14)"}]
        verified, unverified = audit_integrated_commits(
            commits,
            lambda _number: {"number": 14, "mergeCommit": {"oid": "b" * 40}},
            lambda _meta: True,
        )
        self.assertEqual(verified, [])
        self.assertIn("does not match", unverified[0]["reason"])

    def test_should_keep_only_promoted_today_locked(self) -> None:
        today, nxt = "release/2026-12-05", "release/2026-12-06"
        self.assertFalse(should_keep_release_branch_locked(today, today_branch=today, next_branch=nxt))
        self.assertTrue(should_keep_release_branch_locked(
            today, today_branch=today, next_branch=nxt, promoted_today=True,
        ))
        self.assertFalse(should_keep_release_branch_locked(
            nxt, today_branch=today, next_branch=nxt, promoted_today=True,
        ))

    def test_retarget_open_prs_updates_each_open_pr(self) -> None:
        class FakeGitHub:
            def __init__(self):
                self.updated = []

            def list_open_prs_by_base(self, base):
                self.base = base
                return [{"number": 10}, {"number": 11}]

            def retarget_pr_base(self, number, new_base):
                self.updated.append((number, new_base))

        gh = FakeGitHub()
        self.assertEqual(retarget_open_prs(gh, "release/old", "release/new"), [10, 11])
        self.assertEqual(gh.base, "release/old")
        self.assertEqual(gh.updated, [(10, "release/new"), (11, "release/new")])

    def test_retarget_same_base_is_noop(self) -> None:
        class FakeGitHub:
            def list_open_prs_by_base(self, _base):
                raise AssertionError("same-base retarget must not list PRs")

        self.assertEqual(retarget_open_prs(FakeGitHub(), "main", "main"), [])

    def test_github_cli_reconciles_release_protection_with_canonical_payload(self) -> None:
        gh = rt.GitHubCLI("oahcom/AiMemoryBrainArchitecture")
        checks = ["one", "two", "three", "four", "five", "six"]
        with mock.patch.object(rt.GitHubCLI, "_run") as run:
            gh.reconcile_integration_release_protection("release/2026-12-05", checks, locked=True)
        args = run.call_args.args[0]
        payload = json.loads(run.call_args.kwargs["input_text"])
        self.assertTrue(any("branches/release%2F2026-12-05/protection" in arg for arg in args))
        self.assertEqual(payload, build_integration_protection_payload(checks, locked=True))

    def test_github_cli_lists_and_retargets_open_prs(self) -> None:
        gh = rt.GitHubCLI("oahcom/AiMemoryBrainArchitecture")
        with mock.patch.object(rt.GitHubCLI, "_run", return_value='[{"number": 21}]') as run:
            self.assertEqual(gh.list_open_prs_by_base("release/old"), [{"number": 21}])
            self.assertIn("--base", run.call_args.args[0])
        with mock.patch.object(rt.GitHubCLI, "_run") as run:
            gh.retarget_pr_base(21, "release/new")
        self.assertEqual(run.call_args.args[0][-2:], ["--base", "release/new"])

    def test_branch_exists_queries_github_during_dry_run(self) -> None:
        gh = rt.GitHubCLI("oahcom/AiMemoryBrainArchitecture", dry_run=True)
        success = mock.Mock(returncode=0, stdout="{}", stderr="")
        with mock.patch.object(rt.subprocess, "run", return_value=success) as run:
            self.assertTrue(gh.branch_exists("release/2026-12-05"))
        run.assert_called_once_with(
            [
                "gh", "api",
                "repos/oahcom/AiMemoryBrainArchitecture/git/ref/heads/release/2026-12-05",
            ],
            text=True, capture_output=True,
        )

    def test_github_cli_tag_and_branch_existence_are_not_found_aware(self) -> None:
        gh = rt.GitHubCLI("oahcom/AiMemoryBrainArchitecture")
        with mock.patch.object(rt.subprocess, "run", return_value=mock.Mock(returncode=0, stdout="{}", stderr="")):
            self.assertTrue(gh.tag_exists("v2026.12.05"))
            self.assertTrue(gh.branch_exists("release/2026-12-05"))
        missing = mock.Mock(returncode=1, stdout="", stderr="HTTP 404 Not Found")
        with mock.patch.object(rt.subprocess, "run", return_value=missing):
            self.assertFalse(gh.tag_exists("v2026.12.06"))
            self.assertFalse(gh.branch_exists("release/2026-12-06"))


class IntegrationWatchdogTests(unittest.TestCase):
    def test_watchdog_keeps_main_locked_but_today_and_next_writable_before_promotion(self) -> None:
        now = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)
        today, nxt = rt.daily_release_branches(now)
        calls = []
        fake = mock.Mock()
        fake.tag_exists.return_value = False
        fake.branch_exists.return_value = True
        fake.reconcile_main_protection.side_effect = lambda checks, locked=True: calls.append(("main", locked))
        fake.reconcile_integration_release_protection.side_effect = (
            lambda branch, checks, locked=False: calls.append((branch, locked))
        )
        with mock.patch.object(rt, "GitHubCLI", return_value=fake), \
             mock.patch.object(rt, "load_required_checks", return_value=("required",)):
            result = rt.ensure_branch_locks("oahcom/AiMemoryBrainArchitecture", now=now)
        self.assertEqual(calls, [("main", True), (today, False), (nxt, False)])
        self.assertEqual(result["locked_branches"], ["main"])

    def test_watchdog_archives_today_only_when_daily_tag_exists(self) -> None:
        now = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)
        today, nxt = rt.daily_release_branches(now)
        calls = []
        fake = mock.Mock()
        fake.tag_exists.return_value = True
        fake.branch_exists.return_value = True
        fake.reconcile_main_protection.return_value = None
        fake.reconcile_integration_release_protection.side_effect = (
            lambda branch, checks, locked=False: calls.append((branch, locked))
        )
        with mock.patch.object(rt, "GitHubCLI", return_value=fake), \
             mock.patch.object(rt, "load_required_checks", return_value=("required",)):
            result = rt.ensure_branch_locks("oahcom/AiMemoryBrainArchitecture", now=now)
        self.assertEqual(calls, [(today, True), (nxt, False)])
        self.assertEqual(result["locked_branches"], ["main", today])


class ReleaseTrainLockLifecycleTests(unittest.TestCase):
    def test_dry_run_scans_existing_today_branch_without_freezing_it(self) -> None:
        today, nxt = "release/2026-12-05", "release/2026-12-06"
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "session.sqlite3"
            db.touch()
            gh = mock.Mock()
            gh.branch_exists.return_value = True
            gh.list_ready_prs.return_value = []

            with (
                mock.patch.object(rt, "daily_release_branches", return_value=(today, nxt)),
                mock.patch.object(rt, "daily_release_tag", return_value="v2026.12.05"),
                mock.patch.object(rt, "GitHubCLI", return_value=gh),
                mock.patch.object(rt, "make_sqlite_session_verifier", return_value=mock.Mock()),
                mock.patch.object(rt, "load_required_checks", return_value=("required-check",)),
            ):
                result = rt.run_release_train(
                    "oahcom/AiMemoryBrainArchitecture",
                    dry_run=True,
                    lock_file=str(Path(td) / "release-train.lock"),
                    require_review_evidence=False,
                    session_db=str(db),
                )

            self.assertEqual(result["mode"], "dry_run")
            gh.branch_exists.assert_called_once_with(today)
            gh.list_ready_prs.assert_called_once_with(today_branch=today)
            gh.reconcile_integration_release_protection.assert_not_called()

    def test_noop_rerun_keeps_already_released_today_branch_locked(self) -> None:
        today, nxt = "release/2026-12-05", "release/2026-12-06"
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bare = root / "origin.git"
            work = root / "work"
            work.mkdir()

            def git(cwd: Path, *args: str) -> str:
                proc = subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True)
                if proc.returncode:
                    raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
                return proc.stdout.strip()

            git(root, "init", "--bare", str(bare))
            git(work, "init", "-b", "main")
            git(work, "config", "user.name", "Test")
            git(work, "config", "user.email", "test@example.invalid")
            (work / "base.txt").write_text("base\n")
            git(work, "add", ".")
            git(work, "commit", "-m", "base")
            git(work, "remote", "add", "origin", str(bare))
            git(work, "push", "origin", "main")
            git(work, "branch", today)
            git(work, "push", "origin", today)

            db = root / "session.sqlite3"
            db.touch()
            protection_calls = []

            def record_protection(branch, _checks, *, locked=False):
                protection_calls.append((branch, locked))

            real_run = rt.GitHubCLI._run

            def local_remote_run(self_gh, args, *, input_text=None, cwd=None, env=None, timeout=None):
                rewritten = [str(bare) if str(arg).startswith("https://github.com/") else arg for arg in args]
                return real_run(self_gh, rewritten, input_text=input_text, cwd=cwd, env=env, timeout=timeout)

            with (
                mock.patch.object(rt, "daily_release_branches", return_value=(today, nxt)),
                mock.patch.object(rt, "daily_release_tag", return_value="v2026.12.05"),
                mock.patch.object(rt, "make_sqlite_session_verifier", return_value=mock.Mock()),
                mock.patch.object(rt, "load_required_checks", return_value=("required-check",)),
                mock.patch.object(rt.ra, "load_release_owners_from_git", return_value={}),
                mock.patch.object(rt.GitHubCLI, "_run", new=local_remote_run),
                mock.patch.object(rt.GitHubCLI, "branch_exists", return_value=True),
                mock.patch.object(rt.GitHubCLI, "tag_exists", return_value=True),
                mock.patch.object(rt.GitHubCLI, "list_ready_prs", return_value=[]),
                mock.patch.object(rt.GitHubCLI, "set_branch_lock", return_value=None),
                mock.patch.object(rt.GitHubCLI, "reconcile_main_protection", return_value=None),
                mock.patch.object(rt.GitHubCLI, "reconcile_integration_release_protection", side_effect=record_protection),
                mock.patch.object(rt.GitHubCLI, "ensure_branch", return_value=None),
            ):
                result = rt.run_release_train(
                    "oahcom/AiMemoryBrainArchitecture",
                    dry_run=False,
                    lock_file=str(root / "release-train.lock"),
                    require_review_evidence=False,
                    session_db=str(db),
                )

            self.assertFalse(result["promoted"])
            self.assertIn((today, True), protection_calls)
            self.assertNotIn((today, False), protection_calls)
            self.assertIn((nxt, False), protection_calls)


class StrictVerdictRegressionTests(unittest.TestCase):
    def test_accepts_realistic_approve_with_natural_language_conclusion(self) -> None:
        reply = (
            '<badge color="success">APPROVE</badge>\n\n'
            "**Conclusion: No confirmed P0 or P1 blocking findings remain "
            "in the requested restore-gate implementation at the exact target commit.**\n\n"
            "Final Verdict: APPROVE\n"
        )
        self.assertEqual(rt.parse_strict_final_verdict(reply), (True, "ok"))

    def test_rejects_conclusion_reject(self) -> None:
        self.assertFalse(rt.parse_strict_final_verdict("Conclusion: REJECT\nFinal Verdict: APPROVE")[0])

    def test_rejects_conclusion_reject_with_details(self) -> None:
        self.assertFalse(
            rt.parse_strict_final_verdict("Conclusion: REJECT - missing tests\nFinal Verdict: APPROVE")[0]
        )

    def test_rejects_status_reject_and_block_with_details(self) -> None:
        self.assertFalse(rt.parse_strict_final_verdict("Status: REJECT\nFinal Verdict: APPROVE")[0])
        self.assertFalse(rt.parse_strict_final_verdict("Status: BLOCK: security issue\nFinal Verdict: APPROVE")[0])

    def test_rejects_decision_changes_requested(self) -> None:
        self.assertFalse(rt.parse_strict_final_verdict("Decision: CHANGES_REQUESTED\nFinal Verdict: APPROVE")[0])

    def test_rejects_conflicting_final_verdict(self) -> None:
        self.assertFalse(rt.parse_strict_final_verdict("Status: APPROVE\n\n**Final Verdict**: REJECT")[0])

    def test_rejects_natural_language_without_explicit_verdict(self) -> None:
        self.assertFalse(
            rt.parse_strict_final_verdict("The implementation looks good and has no blocking findings.")[0]
        )

    def test_rejects_standalone_negative_token(self) -> None:
        self.assertFalse(rt.parse_strict_final_verdict("APPROVE\nREJECT\nFinal Verdict: APPROVE")[0])

    def test_rejects_global_conditional_conflict(self) -> None:
        self.assertFalse(
            rt.parse_strict_final_verdict("Final Verdict: APPROVE\nThere are changes_requested issues.")[0]
        )

    def test_rejects_negative_summary_phrases_and_chinese_prefixes(self) -> None:
        summaries = [
            "Conclusion: Changes requested",
            "Status: Needs changes",
            "Decision: Rejected",
            "Status: Blocked",
            "Conclusion: Failed",
            "Conclusion: Not approved",
            "结论: 拒绝",
            "结论：驳回",
            "结论: 不通过",
            "结论: 不予通过",
            "结论: 不批准",
            "结论: 需修改",
            "结论: 需要修改",
        ]
        for summary in summaries:
            with self.subTest(summary=summary):
                self.assertFalse(
                    rt.parse_strict_final_verdict(
                        f"{summary}\nFinal Verdict: APPROVE"
                    )[0]
                )

    def test_negative_prefix_parser_does_not_match_ordinary_word_prefixes(self) -> None:
        for summary in (
            "Conclusion: No confirmed P0 or P1 blocking findings remain",
            "Conclusion: Blockbuster coverage is excellent",
            "Conclusion: Failure-free operation was observed",
        ):
            with self.subTest(summary=summary):
                self.assertEqual(
                    rt.parse_strict_final_verdict(
                        f"{summary}\nFinal Verdict: APPROVE"
                    ),
                    (True, "ok"),
                )


class ReleaseTrainLockLifecycleRegressionTests(unittest.TestCase):
    """Regression tests for frozen today-branch and staging cleanup."""

    TODAY = "release/2026-12-05"
    NEXT = "release/2026-12-06"
    TAG = "v2026.12.05"
    REPO = "oahcom/AiMemoryBrainArchitecture"

    def _git(self, cwd: Path, *args: str) -> str:
        proc = subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True)
        if proc.returncode:
            raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
        return proc.stdout.strip()

    def _repository(self, root: Path, *, integrated: bool = True):
        bare = root / "origin.git"
        work = root / "work"
        work.mkdir()

        self._git(root, "init", "--bare", str(bare))
        self._git(work, "init", "-b", "main")
        self._git(work, "config", "user.name", "Test")
        self._git(work, "config", "user.email", "test@example.invalid")

        (work / "base.txt").write_text("base\n")
        self._git(work, "add", ".")
        self._git(work, "commit", "-m", "base")
        self._git(work, "remote", "add", "origin", str(bare))
        self._git(work, "push", "origin", "main")

        self._git(work, "checkout", "-b", self.TODAY)
        commit_sha = None
        if integrated:
            (work / "integrated.txt").write_text("integrated payload\n")
            self._git(work, "add", ".")
            self._git(work, "commit", "-m", "integrated change (#101)")
            commit_sha = self._git(work, "rev-parse", "HEAD")
        self._git(work, "push", "origin", self.TODAY)
        return bare, work, commit_sha

    def _run_train(
        self,
        root: Path,
        bare: Path,
        *,
        list_ready_prs_side_effect=None,
        audit_side_effect=None,
        ci_side_effect=None,
        tag_exists=False,
        protection_side_effect=None,
        protection_calls=None,
        remote_calls=None,
        staging_cleanup_failures=0,
        promote=False,
        fail_today_push=False,
        approved=True,
    ):
        db = root / "session.sqlite3"
        db.touch()
        if protection_calls is None:
            protection_calls = []
        remote_calls = remote_calls if remote_calls is not None else []
        real_run = rt.GitHubCLI._run

        def local_remote_run(self_gh, args, *, input_text=None, cwd=None, env=None, timeout=None):
            rewritten = [str(bare) if str(arg).startswith("https://github.com/") else arg for arg in args]
            return real_run(self_gh, rewritten, input_text=input_text, cwd=cwd, env=env, timeout=timeout)

        real_git_remote = rt.GitHubCLI._git_remote

        def record_git_remote(self_gh, args, *, cwd=None, timeout=None):
            nonlocal staging_cleanup_failures
            remote_calls.append(list(args))
            if (
                fail_today_push
                and len(args) >= 3
                and args[0:2] == ["push", "origin"]
                and str(args[-1]).endswith(f":refs/heads/{self.TODAY}")
            ):
                raise RuntimeError("simulated today-branch push failure (502)")
            if (
                staging_cleanup_failures > 0
                and len(args) >= 3
                and args[0:2] == ["push", "origin"]
                and str(args[-1]).startswith(":refs/heads/release-staging/")
            ):
                staging_cleanup_failures -= 1
                raise RuntimeError("simulated staging cleanup failure")
            return real_git_remote(self_gh, args, cwd=cwd, timeout=timeout)

        def record_protection(branch, checks, *, locked=False):
            protection_calls.append((branch, locked))
            if protection_side_effect is not None:
                return protection_side_effect(branch, checks, locked=locked)
            return None

        patches = [
            mock.patch.object(rt, "daily_release_branches", return_value=(self.TODAY, self.NEXT)),
            mock.patch.object(rt, "daily_release_tag", return_value=self.TAG),
            mock.patch.object(rt, "make_sqlite_session_verifier", return_value=mock.Mock()),
            mock.patch.object(rt, "load_required_checks", return_value=("required-check",)),
            mock.patch.object(rt.GitHubCLI, "_run", new=local_remote_run),
            mock.patch.object(rt.GitHubCLI, "_git_remote", new=record_git_remote),
            mock.patch.object(rt.GitHubCLI, "branch_exists", return_value=True),
            mock.patch.object(rt.GitHubCLI, "tag_exists", return_value=tag_exists),
            mock.patch.object(rt.GitHubCLI, "reconcile_integration_release_protection", side_effect=record_protection),
            mock.patch.object(rt.GitHubCLI, "reconcile_main_protection", return_value=None),
            mock.patch.object(rt.GitHubCLI, "set_branch_lock", return_value=None),
            mock.patch.object(rt.GitHubCLI, "ensure_branch", return_value=None),
        ]
        if list_ready_prs_side_effect is not None:
            patches.append(mock.patch.object(rt.GitHubCLI, "list_ready_prs", side_effect=list_ready_prs_side_effect))
        else:
            patches.append(mock.patch.object(rt.GitHubCLI, "list_ready_prs", return_value=[]))
        if audit_side_effect is not None:
            patches.append(mock.patch.object(rt, "audit_integrated_commits", side_effect=audit_side_effect))
        if ci_side_effect is not None:
            patches.append(mock.patch.object(rt, "wait_for_required_checks", side_effect=ci_side_effect))
        if promote:
            patches.extend([
                mock.patch.object(rt.ra, "load_release_owners_from_git", return_value={}),
                mock.patch.object(
                    rt.ra,
                    "resolve_impacted_owners",
                    return_value=(set(), "test-owner"),
                ),
                mock.patch.object(
                    rt.ra,
                    "verify_all_owner_approvals",
                    return_value=mock.Mock(approved=approved, approvals=[], rejected_prs=[]),
                ),
                mock.patch.object(rt.GitHubCLI, "brief_unlock", return_value=mock.MagicMock()),
                mock.patch.object(rt.GitHubCLI, "create_github_release", return_value=self.TAG),
                mock.patch.object(rt, "retarget_open_prs", return_value=[]),
            ])

        try:
            for patcher in patches:
                patcher.start()
            result = rt.run_release_train(
                self.REPO,
                dry_run=False,
                lock_file=str(root / "release-train.lock"),
                require_review_evidence=False,
                session_db=str(db),
            )
            return result, protection_calls, remote_calls
        finally:
            for patcher in reversed(patches):
                patcher.stop()

    def test_audit_failure_unlocks_today_branch_without_deleting_unpushed_staging(self) -> None:
        with tempfile.TemporaryDirectory(prefix="release-audit-cleanup-") as tmp:
            root = Path(tmp)
            bare, _work, _commit_sha = self._repository(root, integrated=True)

            def failed_audit(*_args, **_kwargs):
                return [], [{"pr_number": 101, "reason": "2/2 evidence missing"}]

            protection_calls = []
            remote_calls = []
            with self.assertRaisesRegex(RuntimeError, "integration-branch evidence audit failed"):
                self._run_train(
                    root,
                    bare,
                    audit_side_effect=failed_audit,
                    protection_calls=protection_calls,
                    remote_calls=remote_calls,
                )

            self.assertIn((self.TODAY, True), protection_calls)
            self.assertIn((self.TODAY, False), protection_calls)
            deletions = [
                args for args in remote_calls
                if len(args) >= 3
                and args[0:2] == ["push", "origin"]
                and str(args[-1]).startswith(":refs/heads/release-staging/")
            ]
            self.assertEqual(deletions, [])

    def test_replay_ci_failure_unlocks_today_branch_and_deletes_pushed_staging(self) -> None:
        with tempfile.TemporaryDirectory(prefix="release-replay-cleanup-") as tmp:
            root = Path(tmp)
            bare, _work, commit_sha = self._repository(root, integrated=True)
            self.assertIsNotNone(commit_sha)
            verified_item = {
                "commit": {"sha": commit_sha, "subject": "integrated change (#101)"},
                "pr_number": 101,
                "pr_meta": {
                    "number": 101,
                    "title": "Integrated change",
                    "headRefOid": "a" * 40,
                    "createdAt": "2026-12-05T00:00:00Z",
                    "mergedAt": "2026-12-05T00:00:00Z",
                    "labels": [],
                    "statusCheckRollup": [],
                    "comments": [],
                },
            }
            protection_calls = []
            remote_calls = []
            with self.assertRaisesRegex(RuntimeError, "failed required checks"):
                self._run_train(
                    root,
                    bare,
                    audit_side_effect=lambda *_a, **_kw: ([verified_item], []),
                    ci_side_effect=lambda *_a, **_kw: (False, ["ci-failed"]),
                    protection_calls=protection_calls,
                    remote_calls=remote_calls,
                )

            self.assertIn((self.TODAY, True), protection_calls)
            self.assertIn((self.TODAY, False), protection_calls)
            staging_ref = "refs/heads/release-staging/2026-12-05"
            proc = subprocess.run(["git", "show-ref", "--verify", staging_ref], cwd=bare, text=True, capture_output=True)
            self.assertNotEqual(proc.returncode, 0, "remote staging branch must be deleted after replay CI failure")
            deletions = [
                args for args in remote_calls
                if len(args) >= 3 and args[0:2] == ["push", "origin"] and args[-1] == f":{staging_ref}"
            ]
            self.assertTrue(deletions, "staging deletion must be pushed to the local bare origin")

    def test_list_ready_prs_failure_unlocks_today_branch(self) -> None:
        with tempfile.TemporaryDirectory(prefix="release-list-prs-failure-") as tmp:
            root = Path(tmp)
            bare, _work, _commit_sha = self._repository(root, integrated=False)
            protection_calls = []
            with self.assertRaisesRegex(RuntimeError, "gh down"):
                self._run_train(
                    root,
                    bare,
                    list_ready_prs_side_effect=RuntimeError("gh down"),
                    protection_calls=protection_calls,
                )
            self.assertIn((self.TODAY, True), protection_calls)
            self.assertIn((self.TODAY, False), protection_calls)

    def test_cleanup_failure_does_not_mask_original_exception(self) -> None:
        with tempfile.TemporaryDirectory(prefix="release-cleanup-exception-") as tmp:
            root = Path(tmp)
            bare, _work, _commit_sha = self._repository(root, integrated=False)

            def protection_failure(branch, checks, *, locked=False):
                if branch == self.TODAY and not locked:
                    raise RuntimeError("cleanup boom")
                return None

            with self.assertRaisesRegex(RuntimeError, "^primary boom$"):
                self._run_train(
                    root,
                    bare,
                    list_ready_prs_side_effect=RuntimeError("primary boom"),
                    protection_side_effect=protection_failure,
                )

    def test_promoted_release_keeps_today_branch_locked(self) -> None:
        with tempfile.TemporaryDirectory(prefix="release-archived-branch-") as tmp:
            root = Path(tmp)
            bare, _work, _commit_sha = self._repository(root, integrated=False)
            protection_calls = []
            with self.assertRaisesRegex(RuntimeError, "gh down"):
                self._run_train(
                    root,
                    bare,
                    list_ready_prs_side_effect=RuntimeError("gh down"),
                    tag_exists=True,
                    protection_calls=protection_calls,
                )
            self.assertIn((self.TODAY, True), protection_calls)
            self.assertNotIn((self.TODAY, False), protection_calls)

    def test_phase2_checkpoint_prevents_unlock_after_official_push_failure(self) -> None:
        with tempfile.TemporaryDirectory(prefix="release-phase2-checkpoint-") as tmp:
            root = Path(tmp)
            bare, _work, commit_sha = self._repository(root, integrated=True)
            self.assertIsNotNone(commit_sha)
            verified_item = {
                "commit": {"sha": commit_sha, "subject": "integrated change (#101)"},
                "pr_number": 101,
                "pr_meta": {
                    "number": 101,
                    "title": "Integrated change",
                    "headRefOid": "a" * 40,
                    "createdAt": "2026-12-05T00:00:00Z",
                    "mergedAt": "2026-12-05T00:00:00Z",
                    "labels": [],
                    "statusCheckRollup": [],
                    "comments": [],
                },
            }
            lock_path = root / "release-train.lock"
            protection_calls = []
            with self.assertRaisesRegex(RuntimeError, "today-branch push failure"):
                self._run_train(
                    root,
                    bare,
                    audit_side_effect=lambda *_a, **_kw: ([verified_item], []),
                    ci_side_effect=lambda *_a, **_kw: (True, []),
                    protection_calls=protection_calls,
                    promote=True,
                    fail_today_push=True,
                )

            self.assertTrue(rt._tx_checkpoint_path(lock_path).is_file())
            self.assertIn((self.TODAY, True), protection_calls)
            self.assertNotIn((self.TODAY, False), protection_calls)

    def test_cross_day_pending_recovery_unlocks_current_today_branch(self) -> None:
        today, nxt = self.TODAY, self.NEXT
        previous_day_tx = {
            "today_branch": "release/2026-12-04",
            "next_branch": today,
            "tag_base": "v2026.12.04",
            "main_before": "b" * 40,
            "target_sha": "a" * 40,
            "release_notes": "recovered previous-day release",
        }
        with tempfile.TemporaryDirectory(prefix="release-cross-day-recovery-") as tmp:
            root = Path(tmp)
            db = root / "session.sqlite3"
            db.touch()
            protection_calls = []
            gh = mock.Mock()
            gh.branch_exists.return_value = True
            gh.tag_exists.return_value = False
            gh.list_ready_prs.return_value = []
            gh._run.side_effect = ["a" * 40, "a" * 40]
            gh.reconcile_integration_release_protection.side_effect = (
                lambda branch, _checks, locked=False: protection_calls.append((branch, locked))
            )

            with (
                mock.patch.object(rt, "daily_release_branches", return_value=(today, nxt)),
                mock.patch.object(rt, "daily_release_tag", return_value="v2026.12.05"),
                mock.patch.object(rt, "GitHubCLI", return_value=gh),
                mock.patch.object(rt, "make_sqlite_session_verifier", return_value=mock.Mock()),
                mock.patch.object(rt, "load_required_checks", return_value=("required-check",)),
                mock.patch.object(rt, "_load_tx_checkpoint", return_value=previous_day_tx),
                mock.patch.object(rt, "_clear_tx_checkpoint"),
                mock.patch.object(rt, "retarget_open_prs", return_value=[]),
            ):
                result = rt.run_release_train(
                    self.REPO,
                    dry_run=False,
                    lock_file=str(root / "release-train.lock"),
                    require_review_evidence=False,
                    session_db=str(db),
                )

            self.assertEqual(result["mode"], "recovered_phase2")
            self.assertEqual(result["today_branch"], "release/2026-12-04")
            self.assertIn((today, True), protection_calls)
            self.assertIn((today, False), protection_calls)

    def test_staging_cleanup_retries_after_first_delete_failure(self) -> None:
        with tempfile.TemporaryDirectory(prefix="release-staging-cleanup-retry-") as tmp:
            root = Path(tmp)
            bare, _work, commit_sha = self._repository(root, integrated=True)
            self.assertIsNotNone(commit_sha)
            verified_item = {
                "commit": {"sha": commit_sha, "subject": "integrated change (#101)"},
                "pr_number": 101,
                "pr_meta": {
                    "number": 101,
                    "title": "Integrated change",
                    "headRefOid": "a" * 40,
                    "createdAt": "2026-12-05T00:00:00Z",
                    "mergedAt": "2026-12-05T00:00:00Z",
                    "labels": [],
                    "statusCheckRollup": [],
                    "comments": [],
                },
            }
            remote_calls = []
            self._run_train(
                root,
                bare,
                audit_side_effect=lambda *_a, **_kw: ([verified_item], []),
                ci_side_effect=lambda *_a, **_kw: (True, []),
                remote_calls=remote_calls,
                staging_cleanup_failures=1,
                promote=True,
                approved=False,
            )

            staging_ref = "refs/heads/release-staging/2026-12-05"
            deletions = [
                args for args in remote_calls
                if len(args) >= 3
                and args[0:2] == ["push", "origin"]
                and args[-1] == f":{staging_ref}"
            ]
            self.assertEqual(len(deletions), 2)
            proc = subprocess.run(
                ["git", "show-ref", "--verify", staging_ref],
                cwd=bare,
                text=True,
                capture_output=True,
            )
            self.assertNotEqual(
                proc.returncode,
                0,
                "the ExitStack retry must delete the remote staging branch",
            )


class LocalGitReplayTests(unittest.TestCase):
    def _git(self, cwd: Path, *args: str) -> subprocess.CompletedProcess:
        command = ["git"]
        if args and args[0] in {"cherry-pick", "commit"}:
            command.extend([
                "-c", "user.name=aimba-release-train",
                "-c", "user.email=release-train@aimba.local",
            ])
        return subprocess.run([*command, *args], cwd=cwd, text=True, capture_output=True)

    def _ok(self, cwd: Path, *args: str) -> str:
        proc = self._git(cwd, *args)
        if proc.returncode:
            raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
        return proc.stdout.strip()

    def _repository(self, root: Path, *, conflict: bool):
        work = root / "work"
        bare = root / "origin.git"
        work.mkdir()
        self._ok(root, "init", "--bare", str(bare))
        self._ok(work, "init", "-b", "main")
        self._ok(work, "config", "user.name", "Test")
        self._ok(work, "config", "user.email", "test@example.invalid")
        (work / "shared.txt").write_text("base\n")
        (work / "conflict.txt").write_text("base\n")
        self._ok(work, "add", ".")
        self._ok(work, "commit", "-m", "base")
        base = self._ok(work, "rev-parse", "HEAD")
        self._ok(work, "remote", "add", "origin", str(bare))
        self._ok(work, "push", "-u", "origin", "main")
        self._ok(work, "checkout", "-b", "release/2026-12-05")
        (work / "conflict.txt").write_text("release version\n" if conflict else "base\n")
        if conflict:
            self._ok(work, "add", "conflict.txt")
            self._ok(work, "commit", "-m", "release conflicting change (#101)")
            conflict_sha = self._ok(work, "rev-parse", "HEAD")
        else:
            conflict_sha = None
        (work / "clean.txt").write_text("release payload\n")
        self._ok(work, "add", "clean.txt")
        self._ok(work, "commit", "-m", "release clean change (#102)")
        clean_sha = self._ok(work, "rev-parse", "HEAD")
        self._ok(work, "push", "origin", "release/2026-12-05")
        self._ok(work, "checkout", "main")
        (work / "hotfix.txt").write_text("emergency hotfix\n")
        if conflict:
            (work / "conflict.txt").write_text("main hotfix version\n")
        self._ok(work, "add", ".")
        self._ok(work, "commit", "-m", "main emergency hotfix")
        main_sha = self._ok(work, "rev-parse", "HEAD")
        self._ok(work, "push", "origin", "main")
        clone = root / "clone"
        self._ok(root, "clone", "--no-tags", "--single-branch", "--branch", "main", str(bare), str(clone))
        return work, bare, clone, base, main_sha, conflict_sha, clean_sha

    def test_single_branch_clone_fetches_explicit_release_refspec(self) -> None:
        with tempfile.TemporaryDirectory(prefix="release-fetch-test-") as tmp:
            root = Path(tmp)
            _work, _bare, clone, _base, _main, _conflict, _clean = self._repository(root, conflict=False)
            sha = fetch_release_branch(
                lambda refspec: self._ok(clone, "fetch", "origin", refspec),
                lambda ref: self._ok(clone, "rev-parse", "--verify", ref),
                "release/2026-12-05",
            )
            self.assertEqual(sha, self._ok(clone, "rev-parse", "refs/remotes/origin/release/2026-12-05"))
            self.assertEqual(self._ok(clone, "rev-parse", "--is-shallow-repository"), "false")

    def test_release_branch_already_ancestor_of_main_has_no_preintegrated_commits(self) -> None:
        with tempfile.TemporaryDirectory(prefix="release-already-promoted-") as tmp:
            root = Path(tmp)
            work = root / "work"
            bare = root / "origin.git"
            work.mkdir()
            self._ok(root, "init", "--bare", str(bare))
            self._ok(work, "init", "-b", "main")
            self._ok(work, "config", "user.name", "Test")
            self._ok(work, "config", "user.email", "test@example.invalid")
            (work / "base.txt").write_text("base\n")
            self._ok(work, "add", ".")
            self._ok(work, "commit", "-m", "base")
            self._ok(work, "remote", "add", "origin", str(bare))
            self._ok(work, "push", "-u", "origin", "main")
            self._ok(work, "branch", "release/2026-12-05")
            self._ok(work, "push", "origin", "release/2026-12-05")
            (work / "main-only.txt").write_text("main advancement\n")
            self._ok(work, "add", ".")
            self._ok(work, "commit", "-m", "main advanced after release branch creation")
            main_sha = self._ok(work, "rev-parse", "HEAD")
            self._ok(work, "push", "origin", "main")
            clone = root / "clone"
            self._ok(root, "clone", "--no-tags", "--single-branch", "--branch", "main", str(bare), str(clone))
            self._ok(clone, "fetch", "origin", "refs/heads/release/2026-12-05:refs/remotes/origin/release/2026-12-05")
            release_sha = self._ok(clone, "rev-parse", "--verify", "refs/remotes/origin/release/2026-12-05")
            commits = self._ok(clone, "rev-list", "--reverse", f"{main_sha}..refs/remotes/origin/release/2026-12-05")
            self.assertEqual(commits, "")
            self.assertEqual(self._ok(clone, "merge-base", "--is-ancestor", release_sha, main_sha), "")

            staging_sha, replayed, ejected = initialize_staging_branch(
                "release-staging/2026-12-05", main_sha, [],
                lambda args: self._git(clone, *args),
            )
            self.assertEqual(staging_sha, main_sha)
            self.assertEqual(replayed, [])
            self.assertEqual(ejected, [])
            self.assertEqual(self._ok(clone, "rev-parse", "HEAD"), main_sha)
            self.assertEqual(self._ok(clone, "log", "-1", "--format=%s"), "main advanced after release branch creation")
            self.assertEqual((clone / "main-only.txt").read_text(), "main advancement\n")

    def test_main_hotfix_and_release_commit_replay_cleanly(self) -> None:
        with tempfile.TemporaryDirectory(prefix="release-replay-clean-") as tmp:
            root = Path(tmp)
            _work, _bare, clone, _base, main_sha, _conflict, clean_sha = self._repository(root, conflict=False)
            self._ok(clone, "checkout", "-b", "release-staging/2026-12-05", main_sha)
            verified = [{"commit": {"sha": clean_sha}, "pr_number": 102}]
            replayed, ejected = replay_verified_commits(
                verified, lambda args: self._git(clone, *args),
            )
            self.assertEqual([item["pr_number"] for item in replayed], [102])
            self.assertEqual(ejected, [])
            self.assertEqual((clone / "hotfix.txt").read_text(), "emergency hotfix\n")
            self.assertEqual((clone / "clean.txt").read_text(), "release payload\n")
            self.assertEqual(self._ok(clone, "merge-base", "--is-ancestor", main_sha, "HEAD"), "")

    def test_cherry_pick_conflict_aborts_and_later_verified_commit_survives(self) -> None:
        with tempfile.TemporaryDirectory(prefix="release-replay-conflict-") as tmp:
            root = Path(tmp)
            _work, _bare, clone, _base, main_sha, conflict_sha, clean_sha = self._repository(root, conflict=True)
            self._ok(clone, "checkout", "-b", "release-staging/2026-12-05", main_sha)
            verified = [
                {"commit": {"sha": conflict_sha}, "pr_number": 101},
                {"commit": {"sha": clean_sha}, "pr_number": 102},
            ]
            replayed, ejected = replay_verified_commits(
                verified, lambda args: self._git(clone, *args),
            )
            self.assertEqual([item["pr_number"] for item in replayed], [102])
            self.assertEqual(ejected, [{
                "number": 101,
                "commit": conflict_sha,
                "reason": "cherry_pick_conflict_after_main_hotfix",
            }])
            self.assertEqual((clone / "conflict.txt").read_text(), "main hotfix version\n")
            self.assertEqual((clone / "hotfix.txt").read_text(), "emergency hotfix\n")
            self.assertEqual((clone / "clean.txt").read_text(), "release payload\n")
            self.assertEqual(self._ok(clone, "status", "--porcelain"), "")


class TestNarrativeConflictAndPrePushGuard(unittest.TestCase):
    def test_mid_sentence_conditional_approval_in_conclusion_is_rejected(self):
        reply = (
            "Conclusion: This PR is conditionally approved pending follow-up.\n"
            "Final Verdict: APPROVE\n"
        )
        ok, reason = rt.parse_strict_final_verdict(reply)
        self.assertFalse(ok)
        self.assertTrue(reason)

    def test_mid_sentence_blocked_by_in_status_is_rejected(self):
        reply = (
            "Status: currently blocked by missing migration test.\n"
            "Final Verdict: APPROVE\n"
        )
        ok, reason = rt.parse_strict_final_verdict(reply)
        self.assertFalse(ok)
        self.assertTrue(reason)

    def test_mid_sentence_rejects_verb_in_conclusion_is_rejected(self):
        reply = (
            "Final Verdict: APPROVE\n\n"
            "Conclusion: The reviewer rejects this design because the security evidence is insufficient.\n"
        )
        ok, reason = rt.parse_strict_final_verdict(reply)
        self.assertFalse(ok)
        self.assertTrue(reason)

    def test_approve_with_conditions_in_conclusion_is_rejected(self):
        reply = (
            "Conclusion: Approved with conditions — must fix migration first.\n"
            "Final Verdict: APPROVE\n"
        )
        ok, reason = rt.parse_strict_final_verdict(reply)
        self.assertFalse(ok)
        self.assertTrue(reason)

    def test_unlabelled_reviewer_rejects_in_body_is_rejected(self):
        reply = (
            "Final Verdict: APPROVE\n\n"
            "The reviewer rejects this design because the security evidence is insufficient.\n"
        )
        ok, reason = rt.parse_strict_final_verdict(reply)
        self.assertFalse(ok)
        self.assertTrue(reason)

    def test_conditional_approve_if_in_conclusion_is_rejected(self):
        reply = (
            "Conclusion: I approve this PR if the migration test is added.\n"
            "Final Verdict: APPROVE\n"
        )
        ok, reason = rt.parse_strict_final_verdict(reply)
        self.assertFalse(ok)
        self.assertTrue(reason)

    def test_technical_rejected_word_in_body_does_not_false_negative(self):
        reply = (
            "Verified that invalid symlinks are rejected by O_NOFOLLOW.\n"
            "Final Verdict: APPROVE\n"
        )
        ok, reason = rt.parse_strict_final_verdict(reply)
        self.assertTrue(ok, reason)

    def test_technical_rejected_word_in_conclusion_does_not_false_negative(self):
        reply = (
            "Conclusion: Verified that invalid symlinks are rejected by O_NOFOLLOW.\n"
            "Final Verdict: APPROVE\n"
        )
        ok, reason = rt.parse_strict_final_verdict(reply)
        self.assertTrue(ok, reason)

    def test_unlabelled_conditional_approve_if_variants_are_rejected(self):
        cases = (
            "I approve this PR if tests pass.\nFinal Verdict: APPROVE\n",
            "We approve this PR if the migration is complete.\nFinal Verdict: APPROVE\n",
            "This review approves the change if all checks pass.\nFinal Verdict: APPROVE\n",
            "The reviewer approved this PR if the follow-up is completed.\nFinal Verdict: APPROVE\n",
        )
        for reply in cases:
            with self.subTest(reply=reply):
                ok, reason = rt.parse_strict_final_verdict(reply)
                self.assertFalse(ok)
                self.assertTrue(reason)

    def test_unlabelled_requests_changes_and_blocked_by_are_rejected(self):
        cases = (
            "This review requests changes before merge.\nFinal Verdict: APPROVE\n",
            "Release is blocked by missing migration rollback test.\nFinal Verdict: APPROVE\n",
        )
        for reply in cases:
            with self.subTest(reply=reply):
                ok, reason = rt.parse_strict_final_verdict(reply)
                self.assertFalse(ok)
                self.assertTrue(reason)

    def test_f1a_approve_with_intervening_words_and_conditions(self):
        try:
            from scripts.ci.release_train import _GLOBAL_CONFLICT_RE
        except ImportError:
            from release_train import _GLOBAL_CONFLICT_RE

        for sample in (
            "I approve this PR with conditions.",
            "We approved the release with changes.",
            "Approving this candidate with caveats pending follow-up.",
        ):
            self.assertIsNotNone(
                _GLOBAL_CONFLICT_RE.search(sample),
                f"expected F1a conflict match for: {sample!r}",
            )

        self.assertIsNone(
            _GLOBAL_CONFLICT_RE.search("I approve this PR. Tested with conditions in staging."),
            "sentence boundary should prevent cross-sentence false positive",
        )

    def test_f1b_reviewer_rejection_variants_and_technical_prose_no_fp(self):
        try:
            from scripts.ci.release_train import _GLOBAL_CONFLICT_RE
        except ImportError:
            from release_train import _GLOBAL_CONFLICT_RE

        for sample in (
            "The reviewer has rejected this PR due to missing tests.",
            "Reviewers reject this proposal until gates pass.",
            "A reviewer rejects this release.",
            "Reviewer 2 rejected the change.",
            "Reviewer #2 has rejected this PR.",
            "We must reject this release candidate.",
        ):
            self.assertIsNotNone(
                _GLOBAL_CONFLICT_RE.search(sample),
                f"expected F1b conflict match for: {sample!r}",
            )

        for benign in (
            "Conclusion: Verified that invalid symlinks are rejected by O_NOFOLLOW.",
            "Verified that invalid symlinks are rejected by O_NOFOLLOW.",
            "Reviewers verified that invalid symlinks are rejected by O_NOFOLLOW.",
        ):
            self.assertIsNone(
                _GLOBAL_CONFLICT_RE.search(benign),
                f"unexpected false positive on technical prose: {benign!r}",
            )

    def test_f1a_approval_noun_with_conditions_and_if(self):
        try:
            from scripts.ci.release_train import _GLOBAL_CONFLICT_RE
        except ImportError:
            from release_train import _GLOBAL_CONFLICT_RE

        for sample in (
            "Approval was granted with conditions.",
            "Approval granted if tests pass.",
        ):
            self.assertIsNotNone(
                _GLOBAL_CONFLICT_RE.search(sample),
                f"expected noun-form conditional approval match for: {sample!r}",
            )

        for benign in (
            "Approval was granted. Tested with conditions in staging.",
            "Conclusion: Verified that invalid symlinks are rejected by O_NOFOLLOW.",
        ):
            self.assertIsNone(
                _GLOBAL_CONFLICT_RE.search(benign),
                f"unexpected false positive: {benign!r}",
            )

    def test_p1_negative_approval_noun_forms(self):
        try:
            from scripts.ci.release_train import (
                _GLOBAL_CONFLICT_RE,
                parse_strict_final_verdict,
            )
        except ImportError:
            from release_train import (
                _GLOBAL_CONFLICT_RE,
                parse_strict_final_verdict,
            )

        for sample in (
            "Conclusion: No approval is granted until the missing rollback test is added.",
            "Approval is not granted because the required evidence is missing.",
            "Approval was withheld pending evidence.",
        ):
            self.assertIsNotNone(
                _GLOBAL_CONFLICT_RE.search(sample),
                f"expected negative approval conflict match for: {sample!r}",
            )
            ok, reason = parse_strict_final_verdict(f"{sample}\n\nFinal Verdict: APPROVE")
            self.assertFalse(
                ok,
                f"parse_strict_final_verdict should reject: {sample!r} (got ok={ok}, reason={reason!r})",
            )

        for benign in (
            "Approval was granted. Missing test is not granted exemption.",
            "Approval was granted. Tested with conditions in staging.",
            "Conclusion: Verified that invalid symlinks are rejected by O_NOFOLLOW.",
        ):
            self.assertIsNone(
                _GLOBAL_CONFLICT_RE.search(benign),
                f"unexpected false positive on benign prose: {benign!r}",
            )
            ok, reason = parse_strict_final_verdict(f"{benign}\n\nFinal Verdict: APPROVE")
            self.assertTrue(
                ok,
                f"parse_strict_final_verdict should allow benign prose: {benign!r} (got reason={reason!r})",
            )

    def test_p1_sentence_punctuation_and_perfect_passive_approval(self):
        try:
            from scripts.ci.release_train import (
                _GLOBAL_CONFLICT_RE,
                parse_strict_final_verdict,
            )
        except ImportError:
            from release_train import (
                _GLOBAL_CONFLICT_RE,
                parse_strict_final_verdict,
            )

        for sample in (
            "Approval has not been granted pending evidence.",
            "Approval has not been issued yet.",
        ):
            self.assertIsNotNone(
                _GLOBAL_CONFLICT_RE.search(sample),
                f"expected perfect-passive negative approval match for: {sample!r}",
            )
            ok, reason = parse_strict_final_verdict(f"{sample}\n\nFinal Verdict: APPROVE")
            self.assertFalse(
                ok,
                f"parse_strict_final_verdict should reject: {sample!r} (got ok={ok}, reason={reason!r})",
            )

        for benign in (
            "I approve this PR! Tested with conditions in staging.",
            "Did we approve? Tested with conditions in staging.",
            "Approval was granted! Missing test is not granted exemption.",
            "Approval was granted? Missing test is not granted exemption.",
        ):
            self.assertIsNone(
                _GLOBAL_CONFLICT_RE.search(benign),
                f"sentence punctuation should prevent cross-sentence false positive: {benign!r}",
            )
            ok, reason = parse_strict_final_verdict(f"{benign}\n\nFinal Verdict: APPROVE")
            self.assertTrue(
                ok,
                f"parse_strict_final_verdict should allow benign prose: {benign!r} (got reason={reason!r})",
            )

    def test_p1a_failed_staging_push_preserves_preexisting_remote_branch(self):
        import contextlib
        import pathlib
        import re
        import subprocess
        import tempfile

        rt_path = pathlib.Path(__file__).resolve().with_name("release_train.py")
        rt_src = rt_path.read_text(encoding="utf-8")

        # Verify all staging push sites set pushed=True strictly AFTER gh._git_remote push succeeds.
        before_re = re.compile(
            r'^[ \t]+staging_state\["pushed"\] = True\n'
            r'[ \t]+gh\._git_remote\(\["push",\s*"--force",\s*"origin",',
            re.MULTILINE,
        )
        after_re = re.compile(
            r'^[ \t]+gh\._git_remote\(\["push",\s*"--force",\s*"origin",[^\n]+\],\s*cwd=tmpdir\)\n'
            r'[ \t]+staging_state\["pushed"\] = True\n',
            re.MULTILINE,
        )
        self.assertEqual(
            len(before_re.findall(rt_src)),
            0,
            "staging_state['pushed'] = True must never precede gh._git_remote push",
        )
        self.assertGreaterEqual(
            len(after_re.findall(rt_src)),
            5,
            "expected at least 5 staging push sites marking pushed=True after push succeeds",
        )

        # End-to-end bare-remote simulation: pre-existing staging branch must survive a failed push.
        with tempfile.TemporaryDirectory() as td:
            origin = pathlib.Path(td) / "origin.git"
            work = pathlib.Path(td) / "work"
            subprocess.run(["git", "init", "--bare", str(origin)], check=True, capture_output=True)
            subprocess.run(["git", "clone", str(origin), str(work)], check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=work, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=work, check=True)
            (work / "README.md").write_text("seed\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=work, check=True)
            subprocess.run(["git", "commit", "-m", "seed"], cwd=work, check=True)
            subprocess.run(
                ["git", "push", "origin", "HEAD:refs/heads/staging-existing"],
                cwd=work,
                check=True,
                capture_output=True,
            )

            staging_state = {"pushed": False}
            deleted_calls = []

            def _cleanup_staging_branch():
                if not staging_state["pushed"]:
                    return
                deleted_calls.append("staging-existing")
                subprocess.run(
                    ["git", "push", "origin", ":refs/heads/staging-existing"],
                    cwd=work,
                    check=True,
                    capture_output=True,
                )

            with self.assertRaises(RuntimeError):
                with contextlib.ExitStack() as staging_cleanup:
                    staging_cleanup.callback(_cleanup_staging_branch)
                    raise RuntimeError("simulated forced push failure")
                    staging_state["pushed"] = True  # pragma: no cover

            self.assertEqual(deleted_calls, [])
            verify = subprocess.run(
                ["git", "--git-dir", str(origin), "show-ref", "--verify", "refs/heads/staging-existing"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(verify.returncode, 0, "pre-existing remote staging branch was unexpectedly deleted")

    def test_p1b_negative_approval_contractions_and_adverbs(self):
        try:
            from scripts.ci.release_train import (
                _GLOBAL_CONFLICT_RE,
                parse_strict_final_verdict,
            )
        except ImportError:
            from release_train import (
                _GLOBAL_CONFLICT_RE,
                parse_strict_final_verdict,
            )

        for sample in (
            "Approval hasn't been granted.",
            "Approval hasn't been issued.",
            "Approval wasn't granted.",
            "Approval has not yet been granted.",
            "Approval has never been granted.",
            "Approval was never granted.",
            "Approval is not currently granted.",
        ):
            self.assertIsNotNone(
                _GLOBAL_CONFLICT_RE.search(sample),
                f"expected negative approval conflict match for: {sample!r}",
            )
            ok, reason = parse_strict_final_verdict(f"{sample}\n\nFinal Verdict: APPROVE")
            self.assertFalse(
                ok,
                f"parse_strict_final_verdict should reject: {sample!r} (got ok={ok}, reason={reason!r})",
            )

        for benign in (
            "Approval was granted. Missing test hasn't been granted exemption.",
            "Approval was granted! Missing test was never granted exemption.",
            "Approval was granted? Missing test is not currently granted exemption.",
            "Conclusion: Verified that invalid symlinks are rejected by O_NOFOLLOW.",
        ):
            self.assertIsNone(
                _GLOBAL_CONFLICT_RE.search(benign),
                f"unexpected false positive on benign prose: {benign!r}",
            )
            ok, reason = parse_strict_final_verdict(f"{benign}\n\nFinal Verdict: APPROVE")
            self.assertTrue(
                ok,
                f"parse_strict_final_verdict should allow benign prose: {benign!r} (got reason={reason!r})",
            )

    def test_p1_negative_approval_general_adverbs(self):
        try:
            from scripts.ci.release_train import (
                _GLOBAL_CONFLICT_RE,
                parse_strict_final_verdict,
            )
        except ImportError:
            from release_train import (
                _GLOBAL_CONFLICT_RE,
                parse_strict_final_verdict,
            )

        for sample in (
            "Approval wasn't ever granted.",
            "Approval has not actually been granted.",
            "Approval has not yet formally been granted.",
            "Approval won't be granted.",
            "Approval hasn't been granted.",
            "Approval is denied.",
            "Approval was refused.",
            "Approval was withheld.",
            "Approval is revoked.",
        ):
            self.assertIsNotNone(
                _GLOBAL_CONFLICT_RE.search(sample),
                f"expected negative approval conflict match for: {sample!r}",
            )
            ok, reason = parse_strict_final_verdict(f"{sample}\n\nFinal Verdict: APPROVE")
            self.assertFalse(
                ok,
                f"parse_strict_final_verdict should reject: {sample!r} (got ok={ok}, reason={reason!r})",
            )

        for benign in (
            "Approval was granted. Missing test is not granted exemption.",
            "Approval was granted! Missing test is not granted exemption.",
            "The change was not reverted. Approval was granted.",
            "Conclusion: Verified that invalid symlinks are rejected by O_NOFOLLOW.",
        ):
            self.assertIsNone(
                _GLOBAL_CONFLICT_RE.search(benign),
                f"unexpected false positive on benign prose: {benign!r}",
            )
            ok, reason = parse_strict_final_verdict(f"{benign}\n\nFinal Verdict: APPROVE")
            self.assertTrue(
                ok,
                f"parse_strict_final_verdict should allow benign prose: {benign!r} (got reason={reason!r})",
            )



class Phase2BoundedConcurrencyRegressionTests(unittest.TestCase):
    def test_resolve_owner_concurrency_precedence_and_fail_closed(self) -> None:
        import os
        from unittest import mock
        import scripts.ci.release_train as rt

        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("AIMBA_OWNER_CONCURRENCY", None)
            self.assertEqual(rt._resolve_owner_concurrency(None), 4)
            os.environ["AIMBA_OWNER_CONCURRENCY"] = "6"
            self.assertEqual(rt._resolve_owner_concurrency(None), 6)
            self.assertEqual(rt._resolve_owner_concurrency(2), 2)

            for bad in (0, -1, 17, True, False, "3"):
                with self.assertRaises(ValueError):
                    rt._resolve_owner_concurrency(bad)  # type: ignore[arg-type]

            for bad_env in ("0", "-2", "17", "abc", "2.5"):
                os.environ["AIMBA_OWNER_CONCURRENCY"] = bad_env
                with self.assertRaises(ValueError):
                    rt._resolve_owner_concurrency(None)

    def test_dispatch_chatgpt_owner_eval_extra_env_isolated(self) -> None:
        import os
        from unittest import mock
        import subprocess
        import scripts.ci.release_approval as ra

        captured_kwargs: dict[str, object] = {}

        def fake_run(cmd, **kwargs):
            captured_kwargs.clear()
            captured_kwargs.update(kwargs)
            return subprocess.CompletedProcess(
                cmd, 0, stdout="APPROVED", stderr="verified_conversation_id=11111111-1111-4111-8111-111111111111\n"
            )

        os.environ.pop("AIMBA_ACCOUNT_SLOT", None)
        with mock.patch.object(ra.subprocess, "run", side_effect=fake_run):
            out, sid = ra.dispatch_chatgpt_owner_eval_with_session(
                ["echo", "hi"],
                "prompt",
                require_session_id=True,
                extra_env={"AIMBA_ACCOUNT_SLOT": "3"},
            )
        self.assertEqual((out, sid), ("APPROVED", "11111111-1111-4111-8111-111111111111"))
        self.assertIn("env", captured_kwargs)
        self.assertEqual(captured_kwargs["env"]["AIMBA_ACCOUNT_SLOT"], "3")  # type: ignore[index]
        self.assertNotIn("AIMBA_ACCOUNT_SLOT", os.environ)

        with mock.patch.object(ra.subprocess, "run", side_effect=fake_run):
            ra.dispatch_chatgpt_owner_eval_with_session(
                ["echo", "hi"],
                "prompt",
                require_session_id=True,
            )
        self.assertNotIn("env", captured_kwargs)

    def test_stage1_out_of_order_completion_preserves_deterministic_order(self) -> None:
        import time
        import scripts.ci.release_train as rt

        owners = ["B", "C", "D", "E", "F"]
        tasks = [(oid, idx, f"prompt-{oid}", f"sha-{oid}") for idx, oid in enumerate(owners)]
        delays = {"B": 0.10, "C": 0.08, "D": 0.06, "E": 0.04, "F": 0.01}
        seen_slots: dict[str, str] = {}

        def fake_dispatch(eval_argv, prompt, *, require_session_id=True, extra_env=None):
            oid = prompt.split("-")[1]
            time.sleep(delays[oid])
            seen_slots[oid] = (extra_env or {}).get("AIMBA_ACCOUNT_SLOT", "")
            return f"reply-{oid}", f"sid-{oid}"

        serial = rt._dispatch_stage1_module_owners(
            tasks, ["eval"], owner_concurrency=1, dispatch_fn=fake_dispatch
        )
        parallel = rt._dispatch_stage1_module_owners(
            tasks, ["eval"], owner_concurrency=4, dispatch_fn=fake_dispatch
        )
        self.assertEqual([o["owner"] for o in parallel], owners)
        self.assertEqual(parallel, serial)
        self.assertEqual(seen_slots, {oid: str(idx) for idx, oid in enumerate(owners)})

    def test_stage1_bounded_concurrency_and_single_owner_exception_isolation(self) -> None:
        import threading
        import time
        import scripts.ci.release_train as rt

        owners = ["B", "C", "D", "E", "F", "G"]
        tasks = [(oid, idx, f"prompt-{oid}", f"sha-{oid}") for idx, oid in enumerate(owners)]
        lock = threading.Lock()
        active = {"cur": 0, "peak": 0}

        def fake_dispatch(eval_argv, prompt, *, require_session_id=True, extra_env=None):
            oid = prompt.split("-")[1]
            with lock:
                active["cur"] += 1
                active["peak"] = max(active["peak"], active["cur"])
            try:
                time.sleep(0.05)
                if oid == "D":
                    raise RuntimeError("boom-on-D")
                return f"reply-{oid}", f"sid-{oid}"
            finally:
                with lock:
                    active["cur"] -= 1

        outcomes = rt._dispatch_stage1_module_owners(
            tasks, ["eval"], owner_concurrency=2, dispatch_fn=fake_dispatch
        )
        self.assertEqual([o["owner"] for o in outcomes], owners)
        self.assertLessEqual(active["peak"], 2)
        self.assertGreaterEqual(active["peak"], 2)
        by_owner = {o["owner"]: o for o in outcomes}
        self.assertFalse(by_owner["D"]["ok"])
        self.assertIn("RuntimeError: boom-on-D", by_owner["D"]["error"])
        for oid in ("B", "C", "E", "F", "G"):
            self.assertTrue(by_owner[oid]["ok"])
            self.assertEqual(by_owner[oid]["session_id"], f"sid-{oid}")

        # Legacy mock compatibility: dispatch_fn without extra_env kwarg
        def legacy_dispatch(eval_argv, prompt, *, require_session_id=True):
            return f"legacy-{prompt}", "sid-legacy"

        legacy_outcomes = rt._dispatch_stage1_module_owners(
            tasks[:2], ["eval"], owner_concurrency=2, dispatch_fn=legacy_dispatch
        )
        self.assertTrue(all(o["ok"] for o in legacy_outcomes))
        self.assertEqual([o["owner"] for o in legacy_outcomes], ["B", "C"])


if __name__ == "__main__":
    unittest.main()
