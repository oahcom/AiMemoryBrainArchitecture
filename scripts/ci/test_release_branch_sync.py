"""Offline regression tests for release branch synchronization."""
from __future__ import annotations

import logging
import unittest
from datetime import datetime, timezone
from unittest import mock

from scripts.ci import release_branch_sync as sync
from scripts.ci import release_train as rt


REPO = "oahcom/AiMemoryBrainArchitecture"
BRANCH = "release/2026-12-05"
MAIN = "a" * 40
OLD = "b" * 40


class FakeAPI:
    def __init__(
        self, *,
        branch_sha=OLD,
        compare_status="ahead",
        ahead=2,
        behind=0,
        locked=False,
        failures=None,
    ):
        self.branch_sha = branch_sha
        self.compare_status = compare_status
        self.ahead = ahead
        self.behind = behind
        self.locked = locked
        self.failures = failures or {}
        self.calls = []
        self.compare_calls = 0

    def path(self, suffix):
        return "/repos/{}/{}".format(REPO, suffix)

    def request(self, method, path, payload=None):
        self.calls.append((method, path, payload))

        failure = self.failures.get((method, path))
        if failure:
            raise failure

        if method == "GET" and "/git/ref/heads/" in path:
            return {"object": {"sha": self.branch_sha}}

        if method == "GET" and path.endswith("/protection"):
            return {
                "lock_branch": {"enabled": self.locked}
            }

        if method == "GET" and "/compare/" in path:
            self.compare_calls += 1
            return {
                "status": self.compare_status,
                "ahead_by": self.ahead,
                "behind_by": self.behind,
            }

        if method == "PATCH":
            self.branch_sha = payload["sha"]
            return {"ref": "refs/heads/" + BRANCH}

        raise AssertionError((method, path, payload))

    def get_tag(self, tag):
        if tag == "v2026.12.05" and self.failures.get("tag_missing"):
            raise sync.GitHubAPIError(404, "Not Found")
        if self.failures.get("tag_exists"):
            return {"ref": "refs/tags/" + tag}
        raise sync.GitHubAPIError(404, "Not Found")


class ReleaseBranchSyncTests(unittest.TestCase):
    def run_sync(self, api, **kwargs):
        return sync.sync_release_branch_to_main(
            REPO, BRANCH, MAIN, client=api, **kwargs
        )

    def patches(self, api):
        return [c for c in api.calls if c[0] == "PATCH"]

    def test_identical_does_not_patch(self):
        api = FakeAPI(branch_sha=MAIN)
        result = self.run_sync(api)
        self.assertEqual(result["status"], "identical")
        self.assertFalse(result["updated"])
        self.assertEqual(self.patches(api), [])

    def test_strict_ancestor_fast_forwards_with_force_false(self):
        api = FakeAPI()
        result = self.run_sync(api)
        self.assertEqual(result["status"], "fast_forwarded")
        self.assertTrue(result["updated"])
        self.assertEqual(len(self.patches(api)), 1)
        method, path, payload = self.patches(api)[0]
        self.assertEqual(method, "PATCH")
        self.assertTrue(path.endswith("/git/refs/heads/release%2F2026-12-05"))
        self.assertEqual(payload, {"sha": MAIN, "force": False})

    def test_branch_ahead_of_main_is_preserved(self):
        api = FakeAPI(compare_status="behind", ahead=0, behind=3)
        result = self.run_sync(api)
        self.assertEqual(result["status"], "branch_ahead_of_main")
        self.assertFalse(result["updated"])
        self.assertEqual(self.patches(api), [])

    def test_divergence_logs_and_returns_structured_warning(self):
        api = FakeAPI(compare_status="diverged", ahead=2, behind=3)
        with self.assertLogs(sync.LOG, level="WARNING"):
            result = self.run_sync(api)
        self.assertEqual(result["status"], "diverged")
        self.assertFalse(result["updated"])
        self.assertTrue(result["warning"])
        self.assertEqual(self.patches(api), [])

    def test_nonzero_behind_with_ahead_is_diverged(self):
        api = FakeAPI(compare_status="ahead", ahead=2, behind=1)
        with self.assertLogs(sync.LOG, level="WARNING"):
            result = self.run_sync(api)
        self.assertEqual(result["status"], "diverged")
        self.assertEqual(self.patches(api), [])

    def test_missing_branch_returns_branch_not_found(self):
        class Missing(FakeAPI):
            def request(self, method, path, payload=None):
                if method == "GET" and "/git/ref/heads/" in path:
                    raise sync.GitHubAPIError(404, "Not Found")
                return super().request(method, path, payload)

        api = Missing()
        result = self.run_sync(api)
        self.assertEqual(result["status"], "branch_not_found")
        self.assertEqual(self.patches(api), [])

    def test_compare_404_returns_branch_not_found(self):
        class MissingCompare(FakeAPI):
            def request(self, method, path, payload=None):
                if method == "GET" and "/compare/" in path:
                    raise sync.GitHubAPIError(404, "Not Found")
                return super().request(method, path, payload)

        api = MissingCompare()
        result = self.run_sync(api)
        self.assertEqual(result["status"], "branch_not_found")
        self.assertEqual(self.patches(api), [])

    def test_explicit_lock_skips_all_api_writes(self):
        api = FakeAPI()
        result = self.run_sync(api, locked=True)
        self.assertEqual(result["status"], "locked_branch_skip")
        self.assertEqual(api.calls, [])

    def test_protection_lock_skips_patch(self):
        api = FakeAPI(locked=True)
        result = self.run_sync(api)
        self.assertEqual(result["status"], "locked_branch_skip")
        self.assertEqual(self.patches(api), [])

    def test_dry_run_never_patches(self):
        api = FakeAPI()
        result = self.run_sync(api, dry_run=True)
        self.assertEqual(result["status"], "dry_run")
        self.assertFalse(result["updated"])
        self.assertEqual(self.patches(api), [])

    def test_server_error_propagates(self):
        class Broken(FakeAPI):
            def request(self, method, path, payload=None):
                if method == "GET" and "/git/ref/heads/" in path:
                    raise sync.GitHubAPIError(500, "Internal Server Error")
                return super().request(method, path, payload)

        with self.assertRaises(sync.GitHubAPIError):
            self.run_sync(Broken())

    def test_network_error_propagates(self):
        class Broken(FakeAPI):
            def request(self, method, path, payload=None):
                raise sync.GitHubAPIError(None, "connection refused")

        with self.assertRaises(sync.GitHubAPIError):
            self.run_sync(Broken())

    def test_unexpected_compare_response_fails_closed(self):
        api = FakeAPI(compare_status="unknown", ahead=1, behind=0)
        with self.assertRaises(sync.GitHubAPIError):
            self.run_sync(api)
        self.assertEqual(self.patches(api), [])

    def test_concurrent_branch_movement_prevents_patch(self):
        class Moving(FakeAPI):
            def __init__(self):
                super().__init__()
                self.branch_reads = 0

            def request(self, method, path, payload=None):
                if method == "GET" and "/git/ref/heads/" in path:
                    self.branch_reads += 1
                    sha = OLD if self.branch_reads == 1 else "c" * 40
                    self.calls.append((method, path, payload))
                    return {"object": {"sha": sha}}
                return super().request(method, path, payload)

        api = Moving()
        with self.assertLogs(sync.LOG, level="WARNING"):
            result = self.run_sync(api)
        self.assertEqual(result["status"], "concurrent_update")
        self.assertEqual(self.patches(api), [])


class ActiveBranchDiscoveryTests(unittest.TestCase):
    def test_cst_today_and_tomorrow(self):
        now = datetime(2026, 12, 5, 16, tzinfo=timezone.utc)
        self.assertEqual(
            sync._today_branches(now),
            ["release/2026-12-06", "release/2026-12-07"],
        )

    def test_archived_today_is_skipped(self):
        class Archived(FakeAPI):
            def get_tag(self, tag):
                return {"ref": "refs/tags/" + tag}

        api = Archived()
        results = sync.sync_active_release_branches_to_main(
            REPO, MAIN, client=api,
            branches=[BRANCH, "release/2026-12-06"],
            now=datetime(2026, 12, 5, 4, tzinfo=timezone.utc),
        )
        self.assertEqual(results[0]["status"], "archived_branch_skip")
        self.assertNotEqual(results[1]["status"], "archived_branch_skip")

    def test_cli_explicit_branch_uses_archive_safe_discovery(self):
        api = FakeAPI()
        with mock.patch.object(sync, "GitHubAPI", return_value=api):
            with mock.patch("sys.stdout"):
                code = sync.main([
                    "--repo", REPO,
                    "--main-sha", MAIN,
                    "--branch", BRANCH,
                    "--json",
                ])
        self.assertEqual(code, 0)
        self.assertTrue(any(
            c[0] == "PATCH" for c in api.calls
        ))

    def test_cli_rejects_invalid_branch(self):
        api = FakeAPI()
        with mock.patch.object(sync, "GitHubAPI", return_value=api):
            with mock.patch("sys.stderr"):
                code = sync.main([
                    "--repo", REPO,
                    "--main-sha", MAIN,
                    "--branch", "main",
                    "--json",
                ])
        self.assertEqual(code, 2)


class ReleaseTrainIntegrationTests(unittest.TestCase):
    def test_watchdog_calls_sync_for_unlocked_branches(self):
        now = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)
        today, nxt = rt.daily_release_branches(now)
        fake = mock.Mock()
        fake.tag_exists.return_value = False
        fake.branch_exists.return_value = True
        fake.sync_release_branch_to_main.side_effect = lambda branch, **kw: {
            "branch": branch, "status": "identical", "updated": False,
        }
        fake.reconcile_main_protection.return_value = None
        fake.reconcile_integration_release_protection.return_value = None

        with mock.patch.object(rt, "GitHubCLI", return_value=fake), \
             mock.patch.object(rt, "load_required_checks", return_value=("required",)):
            result = rt.ensure_branch_locks(REPO, now=now)

        self.assertEqual(
            fake.sync_release_branch_to_main.call_args_list,
            [
                mock.call(today, locked=False),
                mock.call(nxt, locked=False),
            ],
        )
        self.assertEqual(len(result["branch_sync"]), 2)
        self.assertEqual(result["locked_branches"], ["main"])

    def test_watchdog_never_syncs_archived_today(self):
        now = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)
        today, nxt = rt.daily_release_branches(now)
        fake = mock.Mock()
        fake.tag_exists.return_value = True
        fake.branch_exists.return_value = True
        fake.sync_release_branch_to_main.return_value = {
            "status": "identical", "updated": False,
        }

        with mock.patch.object(rt, "GitHubCLI", return_value=fake), \
             mock.patch.object(rt, "load_required_checks", return_value=("required",)):
            result = rt.ensure_branch_locks(REPO, now=now)

        fake.sync_release_branch_to_main.assert_called_once_with(
            nxt, locked=False,
        )
        self.assertEqual(result["locked_branches"], ["main", today])

    def test_ensure_branch_creates_missing_branch(self):
        gh = rt.GitHubCLI(REPO)
        with mock.patch.object(gh, "branch_exists", return_value=False), \
             mock.patch.object(gh, "_run") as run:
            gh.ensure_branch(BRANCH, MAIN)
        run.assert_called_once()
        self.assertIn("POST", run.call_args.args[0])

    def test_ensure_branch_syncs_existing_branch(self):
        gh = rt.GitHubCLI(REPO)
        with mock.patch.object(gh, "branch_exists", return_value=True), \
             mock.patch.object(
                 gh, "sync_release_branch_to_main",
                 return_value={"status": "identical"},
             ) as sync_call:
            gh.ensure_branch(BRANCH, MAIN)
        sync_call.assert_called_once_with(BRANCH, main_sha=MAIN)

    def test_ensure_branch_dry_run_does_not_mutate(self):
        gh = rt.GitHubCLI(REPO, dry_run=True)
        with mock.patch.object(gh, "branch_exists") as exists:
            gh.ensure_branch(BRANCH, MAIN)
        exists.assert_not_called()


if __name__ == "__main__":
    unittest.main()
