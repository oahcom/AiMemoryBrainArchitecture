"""Unit tests for daytime release integration branch helpers (#2802)."""
from __future__ import annotations

import unittest
from unittest import mock
from datetime import datetime, timezone
import json

from scripts.ci import release_train as rt
from scripts.ci.release_train_integration import (
    audit_integrated_commits,
    build_integration_protection_payload,
    extract_pr_numbers_from_commits,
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
                "fix one (#12)", "docs (#34) and cherry-pick (#35)", "no PR reference",
            ]),
            [12, 34, 35],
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


if __name__ == "__main__":
    unittest.main()
