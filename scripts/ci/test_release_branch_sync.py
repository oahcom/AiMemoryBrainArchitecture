"""Offline regression tests for release branch synchronization."""
from __future__ import annotations

import io
import json
import logging
import unittest
import urllib.error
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

    def get_branch(self, branch):
        self.calls.append((
            "GET",
            self.path("git/ref/heads/" + branch),
            None,
        ))
        return {"object": {"sha": MAIN}}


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

    def test_concurrent_fast_forward_to_main_returns_identical(self):
        class ConcurrentFastForward(FakeAPI):
            def __init__(self):
                super().__init__()
                self.branch_reads = 0

            def request(self, method, path, payload=None):
                if method == "GET" and "/git/ref/heads/" in path:
                    self.branch_reads += 1
                    self.calls.append((method, path, payload))
                    return {
                        "object": {
                            "sha": OLD if self.branch_reads == 1 else MAIN
                        }
                    }
                return super().request(method, path, payload)

        api = ConcurrentFastForward()
        result = self.run_sync(api)
        self.assertEqual(result["status"], "identical")
        self.assertFalse(result["updated"])
        self.assertEqual(self.patches(api), [])

    def test_second_compare_identical_returns_identical(self):
        class IdenticalOnSecondCompare(FakeAPI):
            def request(self, method, path, payload=None):
                if method == "GET" and "/compare/" in path:
                    self.compare_calls += 1
                    self.calls.append((method, path, payload))
                    if self.compare_calls == 2:
                        return {
                            "status": "identical",
                            "ahead_by": 0,
                            "behind_by": 0,
                        }
                    return {
                        "status": "ahead",
                        "ahead_by": 2,
                        "behind_by": 0,
                    }
                return super().request(method, path, payload)

        api = IdenticalOnSecondCompare()
        result = self.run_sync(api)
        self.assertEqual(result["status"], "identical")
        self.assertFalse(result["updated"])
        self.assertEqual(self.patches(api), [])

    def test_patch_required_status_check_422_returns_pending(self):
        class RequiredChecksPending(FakeAPI):
            def request(self, method, path, payload=None):
                if method == "PATCH":
                    raise sync.GitHubAPIError(
                        422, "Required status check is expected."
                    )
                return super().request(method, path, payload)

        api = RequiredChecksPending()
        with self.assertLogs(sync.LOG, level="WARNING"):
            result = self.run_sync(api)

        self.assertEqual(result["status"], "pending_required_checks")
        self.assertFalse(result["updated"])
        self.assertEqual(result["ahead_by"], 2)
        self.assertEqual(result["behind_by"], 0)

    def test_other_422_remains_fail_closed(self):
        class Other422(FakeAPI):
            def request(self, method, path, payload=None):
                if method == "PATCH":
                    raise sync.GitHubAPIError(422, "Validation Failed")
                return super().request(method, path, payload)

        with self.assertRaises(sync.GitHubAPIError):
            self.run_sync(Other422())

    def test_patch_403_remains_fail_closed(self):
        class Forbidden(FakeAPI):
            def request(self, method, path, payload=None):
                if method == "PATCH":
                    raise sync.GitHubAPIError(403, "Resource not accessible")
                return super().request(method, path, payload)

        with self.assertRaises(sync.GitHubAPIError):
            self.run_sync(Forbidden())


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
                if tag == "v2026.12.05":
                    return {"ref": "refs/tags/" + tag}
                raise sync.GitHubAPIError(404, "Not Found")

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

    def test_explicit_branch_checks_its_own_archive_tag(self):
        class ArchivedExplicit(FakeAPI):
            def get_tag(self, tag):
                if tag == "v2026.12.06":
                    return {"ref": "refs/tags/" + tag}
                raise sync.GitHubAPIError(404, "Not Found")

        api = ArchivedExplicit()
        results = sync.sync_active_release_branches_to_main(
            REPO, MAIN,
            client=api,
            branches=["release/2026-12-06"],
            now=datetime(2026, 12, 5, 12, tzinfo=timezone.utc),
        )
        self.assertEqual(
            results[0]["status"], "archived_branch_skip"
        )
        self.assertEqual(
            [call for call in api.calls if call[0] == "PATCH"],
            [],
        )

    def test_invalid_explicit_date_branch_is_rejected(self):
        api = FakeAPI()
        for branch in (
            "release/2026-2-05",
            "release/2026-02-30",
            "release/2026-12-05-extra",
            "release/2026-12-05/",
            "main",
        ):
            with self.subTest(branch=branch):
                with self.assertRaises(ValueError):
                    sync.sync_active_release_branches_to_main(
                        REPO, MAIN,
                        client=api,
                        branches=[branch],
                    )

    def test_non_404_archive_lookup_error_propagates(self):
        class BrokenTag(FakeAPI):
            def get_tag(self, tag):
                raise sync.GitHubAPIError(403, "Forbidden")

        with self.assertRaises(sync.GitHubAPIError):
            sync.sync_active_release_branches_to_main(
                REPO, MAIN,
                client=BrokenTag(),
                branches=[BRANCH],
            )

    def test_cli_main_sha_does_not_use_github_sha_environment(self):
        api = FakeAPI(branch_sha=MAIN)
        with mock.patch.object(sync, "GitHubAPI", return_value=api), \
             mock.patch.dict(
                 "os.environ", {"GITHUB_SHA": "c" * 40}
             ), \
             mock.patch("sys.stdout"):
            code = sync.main(["--repo", REPO, "--branch", BRANCH])

        self.assertEqual(code, 0)
        self.assertTrue(any(
            c[0] == "GET" and c[1].endswith("/git/ref/heads/main")
            for c in api.calls
        ))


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

    def test_watchdog_protection_runs_even_when_sync_fails(self):
        now = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)
        today, nxt = rt.daily_release_branches(now)
        fake = mock.Mock()
        fake.tag_exists.return_value = False
        fake.branch_exists.return_value = True
        fake.sync_release_branch_to_main.side_effect = RuntimeError(
            "simulated sync failure"
        )
        fake.reconcile_main_protection.return_value = None
        fake.reconcile_integration_release_protection.return_value = None

        with mock.patch.object(rt, "GitHubCLI", return_value=fake), \
             mock.patch.object(
                 rt, "load_required_checks", return_value=("required",)
             ):
            with self.assertRaisesRegex(
                RuntimeError, "simulated sync failure"
            ):
                rt.ensure_branch_locks(REPO, now=now)

        self.assertEqual(
            fake.reconcile_integration_release_protection.call_args_list,
            [
                mock.call(today, ("required",), locked=False),
                mock.call(nxt, ("required",), locked=False),
            ],
        )

    def test_watchdog_pending_checks_are_not_failures(self):
        now = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)
        today, nxt = rt.daily_release_branches(now)
        fake = mock.Mock()
        fake.tag_exists.return_value = False
        fake.branch_exists.return_value = True
        fake.sync_release_branch_to_main.side_effect = [
            {
                "branch": today,
                "status": "pending_required_checks",
                "updated": False,
            },
            {
                "branch": nxt,
                "status": "identical",
                "updated": False,
            },
        ]
        fake.reconcile_main_protection.return_value = None
        fake.reconcile_integration_release_protection.return_value = None

        with mock.patch.object(rt, "GitHubCLI", return_value=fake), \
             mock.patch.object(
                 rt, "load_required_checks", return_value=("required",)
             ), \
             mock.patch("sys.stderr"):
            result = rt.ensure_branch_locks(REPO, now=now)

        self.assertEqual(result["status"], "reconciled")
        self.assertEqual(
            [item["status"] for item in result["branch_sync"]],
            ["pending_required_checks", "identical"],
        )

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


class GitHubCLIRealCallChainTests(unittest.TestCase):
    """Exercise the real GitHubCLI -> GitHubAPI -> sync implementation."""

    def setUp(self):
        self.transport_calls = []
        self.main_sha = "a" * 40
        self.branch_sha = "b" * 40

    @staticmethod
    def response(payload):
        response = mock.MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = json.dumps(payload).encode("utf-8")
        return response

    def transport(self, patch_error=None):
        def request(req, timeout=20):
            method = req.get_method()
            url = req.full_url
            self.transport_calls.append((method, url))

            if method == "GET" and url.endswith("/git/ref/heads/main"):
                return self.response({
                    "object": {"sha": self.main_sha}
                })

            if method == "GET" and "/git/ref/heads/release" in url:
                return self.response({
                    "object": {"sha": self.branch_sha}
                })

            if method == "GET" and url.endswith("/protection"):
                raise urllib.error.HTTPError(
                    url, 404, "Not Found", {}, io.BytesIO(b"")
                )

            if method == "GET" and "/compare/" in url:
                return self.response({
                    "status": "ahead",
                    "ahead_by": 2,
                    "behind_by": 0,
                })

            if method == "PATCH":
                if patch_error is not None:
                    body = json.dumps({
                        "message": patch_error[1]
                    }).encode("utf-8")
                    raise urllib.error.HTTPError(
                        url, patch_error[0], "GitHub API Error",
                        {}, io.BytesIO(body),
                    )
                return self.response({"updated": True})

            raise AssertionError((method, url))

        return request

    def invoke(self, *, main_sha=MAIN, patch_error=None):
        gh = rt.GitHubCLI(REPO, dry_run=False)
        with mock.patch.dict(
            "os.environ", {"GH_TOKEN": "offline-test-token"}
        ), mock.patch(
            "urllib.request.urlopen",
            side_effect=self.transport(patch_error),
        ):
            return gh.sync_release_branch_to_main(
                BRANCH, main_sha=main_sha,
            )

    def test_real_cli_call_chain_fast_forwards(self):
        result = self.invoke()

        self.assertEqual(result["status"], "fast_forwarded")
        self.assertTrue(result["updated"])
        patches = [
            call for call in self.transport_calls
            if call[0] == "PATCH"
        ]
        self.assertEqual(len(patches), 1)

    def test_real_cli_call_chain_reads_main_when_sha_missing(self):
        result = self.invoke(main_sha=None)

        self.assertEqual(result["status"], "fast_forwarded")
        self.assertTrue(any(
            method == "GET" and url.endswith("/git/ref/heads/main")
            for method, url in self.transport_calls
        ))

    def test_real_cli_call_chain_required_checks_422_is_pending(self):
        with self.assertLogs(sync.LOG, level="WARNING"):
            result = self.invoke(
                patch_error=(
                    422, "Required status check is expected."
                )
            )

        self.assertEqual(result["status"], "pending_required_checks")
        self.assertFalse(result["updated"])

    def test_real_cli_call_chain_403_fails_closed(self):
        with self.assertRaises(sync.GitHubAPIError) as caught:
            self.invoke(
                patch_error=(403, "Resource not accessible")
            )

        self.assertEqual(caught.exception.status, 403)


if __name__ == "__main__":
    unittest.main()
