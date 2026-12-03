from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from email.message import Message
from pathlib import Path
from unittest.mock import patch

import bind_gov_doc_001_input as binding


class FakeGitHubAPI:
    def __init__(
        self,
        summary: str = "",
        live_body: str = "body used by gate",
        fail_patch: bool = False,
        check_run_found: bool = True,
        stale_reads: int = 0,
    ):
        self.summary = summary
        self.pre_patch_summary = summary
        self.stale_reads = stale_reads
        self.live_body = live_body
        self.fail_patch = fail_patch
        self.check_run_found = check_run_found
        self.patched_summary = None

    def find_current_check_run(self, head_sha, run_id, run_attempt, check_name):
        if not self.check_run_found:
            raise binding.BindingError("current Check Run not found")
        return 12345, self.summary

    def patch_check_run_summary(self, check_run_id, summary):
        if self.fail_patch:
            raise binding.BindingError("mock Check Run summary PATCH failure")
        self.patched_summary = summary
        self.summary = summary

    def get_check_run_summary(self, check_run_id):
        if self.stale_reads:
            self.stale_reads -= 1
            return self.pre_patch_summary
        return self.summary

    def get_pull_body(self, pull_number):
        return self.live_body


class FakeHTTPResponse:
    def __init__(self, body, headers=None):
        self.body = body
        self.headers = headers or Message()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return self.body


class GitHubAPIRequestTests(unittest.TestCase):
    def make_api(self):
        return binding.GitHubAPI(
            token="test-token",
            repository="oahcom/AiMemoryBrainArchitecture",
            api_url="https://api.github.com",
        )

    def make_http_error(self, status, body, headers=None):
        response_headers = Message()
        for name, value in (headers or {}).items():
            response_headers[name] = value

        return urllib.error.HTTPError(
            url="https://api.github.com/test",
            code=status,
            msg="mock failure",
            hdrs=response_headers,
            fp=io.BytesIO(body),
        )

    def test_403_is_retried_and_eventually_succeeds(self):
        api = self.make_api()
        forbidden = self.make_http_error(
            403,
            b'{"message":"temporary secondary rate limit"}',
            {
                "X-RateLimit-Limit": "5000",
                "X-RateLimit-Remaining": "4999",
                "X-RateLimit-Reset": "123456",
                "X-RateLimit-Resource": "core",
            },
        )
        success = FakeHTTPResponse(b'{"ok":true}')

        with patch.object(
            binding.urllib.request,
            "urlopen",
            side_effect=[forbidden, success],
        ) as mocked_urlopen:
            with patch.object(binding.time, "sleep") as mocked_sleep:
                result, _ = api.request("GET", "/test")

        self.assertEqual(result, {"ok": True})
        self.assertEqual(mocked_urlopen.call_count, 2)
        mocked_sleep.assert_called_once_with(1.0)

    def test_429_uses_exponential_backoff_and_fails_closed(self):
        api = self.make_api()
        errors = [
            self.make_http_error(
                429,
                b'{"message":"rate limit exceeded"}',
                {
                    "X-RateLimit-Limit": "5000",
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": "123456",
                    "X-RateLimit-Resource": "core",
                    "Retry-After": "5",
                },
            )
            for _ in range(binding.HTTP_MAX_RETRIES + 1)
        ]

        with patch.object(
            binding.urllib.request,
            "urlopen",
            side_effect=errors,
        ) as mocked_urlopen:
            with patch.object(binding.time, "sleep") as mocked_sleep:
                with self.assertRaises(binding.BindingError) as context:
                    api.request("GET", "/test")

        self.assertEqual(
            mocked_urlopen.call_count,
            binding.HTTP_MAX_RETRIES + 1,
        )
        self.assertEqual(
            [call.args[0] for call in mocked_sleep.call_args_list],
            [1.0, 4.0, 16.0],
        )

        message = str(context.exception)
        self.assertIn("HTTP 429", message)
        self.assertIn("rate limit exceeded", message)
        self.assertIn("X-RateLimit-Limit", message)
        self.assertIn("X-RateLimit-Remaining", message)
        self.assertIn("X-RateLimit-Reset", message)
        self.assertIn("X-RateLimit-Resource", message)
        self.assertIn("Retry-After", message)
        self.assertIn("exhausted 3 retries", message)

    def test_403_exhaustion_includes_bounded_response_body(self):
        api = self.make_api()
        body = b"x" * 1024
        errors = [
            self.make_http_error(403, body)
            for _ in range(binding.HTTP_MAX_RETRIES + 1)
        ]

        with patch.object(
            binding.urllib.request,
            "urlopen",
            side_effect=errors,
        ):
            with patch.object(binding.time, "sleep"):
                with self.assertRaises(binding.BindingError) as context:
                    api.request("GET", "/test")

        message = str(context.exception)
        self.assertIn("HTTP 403", message)
        self.assertIn("exhausted 3 retries", message)
        self.assertIn("x" * binding.HTTP_DIAGNOSTIC_BODY_BYTES, message)
        self.assertNotIn("x" * (binding.HTTP_DIAGNOSTIC_BODY_BYTES + 1), message)

    def test_non_retryable_http_error_fails_without_retry(self):
        api = self.make_api()
        error = self.make_http_error(
            404,
            b'{"message":"Not Found"}',
        )

        with patch.object(
            binding.urllib.request,
            "urlopen",
            side_effect=error,
        ) as mocked_urlopen:
            with patch.object(binding.time, "sleep") as mocked_sleep:
                with self.assertRaises(binding.BindingError) as context:
                    api.request("GET", "/test")

        self.assertEqual(mocked_urlopen.call_count, 1)
        mocked_sleep.assert_not_called()
        self.assertIn("HTTP 404", str(context.exception))

    def test_exhausted_quota_raises_rate_limit_exhausted(self):
        api = self.make_api()
        errors = [
            self.make_http_error(403, b'{"message":"API rate limit exceeded"}')
            for _ in range(binding.HTTP_MAX_RETRIES + 1)
        ]

        with patch.object(
            binding.urllib.request,
            "urlopen",
            side_effect=errors,
        ):
            with patch.object(binding.time, "sleep"):
                with self.assertRaises(binding.RateLimitExhausted) as context:
                    api.request("GET", "/test")

        self.assertIn("quota exhausted", str(context.exception))

    def test_get_pull_body_prefers_graphql(self):
        api = self.make_api()
        graphql = FakeHTTPResponse(
            b'{"data":{"repository":{"pullRequest":{"body":"from graphql"}}}}'
        )

        with patch.object(
            binding.urllib.request,
            "urlopen",
            side_effect=[graphql],
        ) as mocked_urlopen:
            with patch.object(binding.time, "sleep"):
                body = api.get_pull_body(7)

        self.assertEqual(body, "from graphql")
        self.assertEqual(mocked_urlopen.call_count, 1)
        requested = mocked_urlopen.call_args_list[0].args[0]
        self.assertTrue(requested.full_url.endswith("/graphql"))

    def test_get_pull_body_falls_back_to_rest_on_graphql_errors(self):
        api = self.make_api()
        graphql = FakeHTTPResponse(b'{"errors":[{"message":"unsupported"}]}')
        rest = FakeHTTPResponse(b'{"body":"from rest"}')

        with patch.object(
            binding.urllib.request,
            "urlopen",
            side_effect=[graphql, rest],
        ) as mocked_urlopen:
            with patch.object(binding.time, "sleep"):
                body = api.get_pull_body(7)

        self.assertEqual(body, "from rest")
        self.assertEqual(mocked_urlopen.call_count, 2)
        requested = mocked_urlopen.call_args_list[1].args[0]
        self.assertIn("/pulls/7", requested.full_url)

    def test_check_run_lookup_omits_server_side_check_name_filter(self):
        api = self.make_api()
        requested_paths = []

        def fake_request(method, path, payload=None):
            requested_paths.append((method, path))

            if "/commits/" in path and "/check-runs" in path:
                return (
                    {
                        "check_runs": [
                            {
                                "id": 12345,
                                "name": binding.CHECK_RUN_NAME,
                                "head_sha": "a" * 40,
                                "output": {"summary": "existing summary"},
                            },
                            {
                                "id": 99999,
                                "name": "Another check",
                                "head_sha": "a" * 40,
                                "output": {"summary": "unrelated"},
                            },
                        ]
                    },
                    {},
                )

            if "/actions/runs/" in path:
                return (
                    {
                        "jobs": [
                            {
                                "name": binding.CHECK_RUN_NAME,
                                "check_run_url": (
                                    "https://api.github.com/repos/"
                                    "oahcom/AiMemoryBrainArchitecture/"
                                    "check-runs/12345"
                                ),
                            }
                        ]
                    },
                    {},
                )

            raise AssertionError(f"unexpected request: {method} {path}")

        with patch.object(api, "request", side_effect=fake_request):
            check_run_id, summary = api.find_current_check_run(
                head_sha="a" * 40,
                run_id="987654",
                run_attempt="1",
                check_name=binding.CHECK_RUN_NAME,
            )

        self.assertEqual(check_run_id, 12345)
        self.assertEqual(summary, "existing summary")
        self.assertEqual(len(requested_paths), 2)

        check_run_path = requested_paths[0][1]
        self.assertIn("/commits/" + "a" * 40 + "/check-runs", check_run_path)
        self.assertIn("per_page=100", check_run_path)
        self.assertNotIn("check_name=", check_run_path)

    def test_check_run_lookup_filters_by_identity_after_pagination(self):
        api = self.make_api()
        requested_paths = []

        first_page_path = (
            "/repos/oahcom/AiMemoryBrainArchitecture/commits/"
            + "a" * 40
            + "/check-runs?per_page=100"
        )
        second_page_url = (
            "https://api.github.com/repos/"
            "oahcom/AiMemoryBrainArchitecture/commits/"
            + "a" * 40
            + "/check-runs?per_page=100&page=2"
        )

        def fake_request(method, path, payload=None):
            requested_paths.append(path)

            if path == first_page_path:
                return (
                    {
                        "check_runs": [
                            {
                                "id": 99999,
                                "name": binding.CHECK_RUN_NAME,
                                "head_sha": "b" * 40,
                                "output": {"summary": "wrong SHA"},
                            }
                        ]
                    },
                    {
                        "Link": (
                            f'<{second_page_url}>; rel="next", '
                            '<https://api.github.com/last>; rel="last"'
                        )
                    },
                )

            if path.endswith("page=2"):
                return (
                    {
                        "check_runs": [
                            {
                                "id": 12345,
                                "name": binding.CHECK_RUN_NAME,
                                "head_sha": "a" * 40,
                                "output": {"summary": "correct summary"},
                            },
                            {
                                "id": 88888,
                                "name": "Unrelated check",
                                "head_sha": "a" * 40,
                                "output": {"summary": "wrong name"},
                            },
                        ]
                    },
                    {},
                )

            if "/actions/runs/" in path:
                return (
                    {
                        "jobs": [
                            {
                                "name": binding.CHECK_RUN_NAME,
                                "check_run_url": (
                                    "https://api.github.com/repos/"
                                    "oahcom/AiMemoryBrainArchitecture/"
                                    "check-runs/12345"
                                ),
                            }
                        ]
                    },
                    {},
                )

            raise AssertionError(f"unexpected request: {method} {path}")

        with patch.object(api, "request", side_effect=fake_request):
            check_run_id, summary = api.find_current_check_run(
                head_sha="a" * 40,
                run_id="987654",
                run_attempt="1",
                check_name=binding.CHECK_RUN_NAME,
            )

        self.assertEqual(check_run_id, 12345)
        self.assertEqual(summary, "correct summary")
        self.assertEqual(len(requested_paths), 3)
        self.assertEqual(requested_paths[0], first_page_path)
        self.assertEqual(requested_paths[1], second_page_url.removeprefix(
            "https://api.github.com"
        ))
        self.assertIn("/actions/runs/987654/attempts/1/jobs", requested_paths[2])

    def test_check_run_lookup_rejects_non_unique_current_job(self):
        api = self.make_api()

        def fake_request(method, path, payload=None):
            if "/commits/" in path:
                return (
                    {
                        "check_runs": [
                            {
                                "id": 12345,
                                "name": binding.CHECK_RUN_NAME,
                                "head_sha": "a" * 40,
                                "output": {"summary": ""},
                            }
                        ]
                    },
                    {},
                )

            return (
                {
                    "jobs": [
                        {
                            "name": binding.CHECK_RUN_NAME,
                            "check_run_url": (
                                "https://api.github.com/check-runs/12345"
                            ),
                        },
                        {
                            "name": binding.CHECK_RUN_NAME,
                            "check_run_url": (
                                "https://api.github.com/check-runs/12345"
                            ),
                        },
                    ]
                },
                {},
            )

        with patch.object(api, "request", side_effect=fake_request):
            with self.assertRaises(binding.BindingError):
                api.find_current_check_run(
                    "a" * 40,
                    "987654",
                    "1",
                    binding.CHECK_RUN_NAME,
                )

    def test_check_run_lookup_rejects_pagination_origin_escape(self):
        api = self.make_api()

        def fake_request(method, path, payload=None):
            return (
                {"check_runs": []},
                {
                    "Link": (
                        '<https://attacker.example/check-runs?page=2>; rel="next"'
                    )
                },
            )

        with patch.object(api, "request", side_effect=fake_request):
            with self.assertRaises(binding.BindingError):
                api.find_current_check_run(
                    "a" * 40,
                    "987654",
                    "1",
                    binding.CHECK_RUN_NAME,
                )

    def test_check_run_lookup_rejects_repeated_pagination_url(self):
        api = self.make_api()
        repeated_url = (
            "https://api.github.com/repos/"
            "oahcom/AiMemoryBrainArchitecture/commits/"
            + "a" * 40
            + "/check-runs?per_page=100"
        )

        def fake_request(method, path, payload=None):
            return (
                {"check_runs": []},
                {"Link": f'<{repeated_url}>; rel="next"'},
            )

        with patch.object(api, "request", side_effect=fake_request):
            with self.assertRaises(binding.BindingError):
                api.find_current_check_run(
                    "a" * 40,
                    "987654",
                    "1",
                    binding.CHECK_RUN_NAME,
                )


class InputBindingTests(unittest.TestCase):
    def write_candidate_output(self, path, body="queue member body"):
        document = {
            "repository": "oahcom/AiMemoryBrainArchitecture",
            "tail_pr": 1728,
            "base_ref": "main",
            "head_ref": "gh-readonly-queue/main/pr-1728-test",
            "base_sha": "c" * 40,
            "candidate_sha": "d" * 40,
            "members": [
                {
                    "position": 1,
                    "number": 1728,
                    "head_sha": "a" * 40,
                    "state": "open",
                    "base_ref": "main",
                    "body": body,
                    "body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
                }
            ],
        }
        path.write_text(json.dumps(document), encoding="utf-8")
        return document

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.path = Path(self.tempdir.name) / "gov-doc-001-input.json"
        self.snapshot = {
            "body_sha256": hashlib.sha256(
                b"body used by gate"
            ).hexdigest(),
            "head_sha": "a" * 40,
            "pr_number": 1728,
            "check_run_name": binding.CHECK_RUN_NAME,
        }
        self.path.write_text(json.dumps(self.snapshot), encoding="utf-8")
        self.env = {
            "RUNNER_TEMP": self.tempdir.name,
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_RUN_ID": "987654",
            "GITHUB_RUN_ATTEMPT": "1",
        }

    def test_digest_is_sha256_of_exact_utf8_body(self):
        body = "Bilingual manifest: 瀹屾暣\n"
        expected = hashlib.sha256(body.encode("utf-8")).hexdigest()
        self.assertEqual(binding.body_digest(body), expected)

    def test_body_change_after_capture_is_nonzero(self):
        api = FakeGitHubAPI(live_body="changed body")
        with patch.dict(os.environ, self.env, clear=False):
            with self.assertRaises(binding.BodyChanged):
                binding.finalize(api)

    def test_summary_write_failure_is_nonzero(self):
        api = FakeGitHubAPI(fail_patch=True)
        with patch.dict(os.environ, self.env, clear=False):
            with self.assertRaises(binding.BindingError):
                binding.finalize(api)

    def test_check_run_not_found_is_nonzero(self):
        api = FakeGitHubAPI(check_run_found=False)
        with patch.dict(os.environ, self.env, clear=False):
            with self.assertRaises(binding.BindingError):
                binding.finalize(api)

    def test_duplicate_marker_is_rejected(self):
        summary = (
            "AI-GATE-INPUT-SHA256: " + "a" * 64 + "\n"
            "AI-GATE-INPUT-SHA256: " + "b" * 64 + "\n"
        )
        with self.assertRaises(binding.BindingError):
            binding.marker_digest(summary)

    def test_malformed_marker_is_rejected(self):
        summary = "AI-GATE-INPUT-SHA256: " + "A" * 64
        with self.assertRaises(binding.BindingError):
            binding.marker_digest(summary)

    def test_success_patches_and_verifies_summary_marker(self):
        api = FakeGitHubAPI()
        with patch.dict(os.environ, self.env, clear=False):
            self.assertEqual(binding.finalize(api), 0)

        expected = self.snapshot["body_sha256"]
        self.assertEqual(
            binding.marker_digest(api.patched_summary),
            expected,
        )
        self.assertIn(binding.MARKER + " " + expected, api.patched_summary)

    def test_lagging_summary_read_is_retried(self):
        api = FakeGitHubAPI(stale_reads=3)
        with patch.dict(os.environ, self.env, clear=False):
            with patch.object(binding, "VERIFY_DELAY_SECONDS", 0):
                self.assertEqual(binding.finalize(api), 0)

        self.assertEqual(
            binding.marker_digest(api.patched_summary),
            self.snapshot["body_sha256"],
        )

    def test_summary_that_never_shows_the_marker_is_nonzero(self):
        api = FakeGitHubAPI(stale_reads=99)
        with patch.dict(os.environ, self.env, clear=False):
            with patch.object(binding, "VERIFY_DELAY_SECONDS", 0):
                with self.assertRaises(binding.BindingError):
                    binding.finalize(api)

    def test_merge_group_capture_snapshots_queue_digest(self):
        with tempfile.TemporaryDirectory() as tempdir:
            output = Path(tempdir) / "merge-group-capture.json"
            env = {
                "RUNNER_TEMP": tempdir,
                "GITHUB_EVENT_NAME": "merge_group",
                "MERGE_GROUP_HEAD_SHA": "d" * 40,
            }

            def fake_candidate(path):
                self.write_candidate_output(path)

            with patch.dict(os.environ, env, clear=True):
                with patch.object(binding, "run_candidate", side_effect=fake_candidate):
                    self.assertEqual(binding.capture(), 0)

            snapshot = json.loads(
                (Path(tempdir) / "gov-doc-001-input.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(snapshot["event_name"], "merge_group")
            self.assertEqual(
                snapshot["queue_sha256"],
                binding.queue_digest_from_file(output),
            )
            self.assertEqual(snapshot["head_sha"], "d" * 40)

    def test_merge_group_candidate_resolution_failure_is_nonzero(self):
        with tempfile.TemporaryDirectory() as tempdir:
            env = {
                "RUNNER_TEMP": tempdir,
                "GITHUB_EVENT_NAME": "merge_group",
                "MERGE_GROUP_HEAD_SHA": "d" * 40,
            }
            with patch.dict(os.environ, env, clear=True):
                with patch.object(
                    binding,
                    "run_candidate",
                    side_effect=binding.BindingError("mock queue resolution failure"),
                ):
                    with self.assertRaises(binding.BindingError):
                        binding.capture()

    def test_merge_group_finalize_binds_gate_and_fresh_queue(self):
        with tempfile.TemporaryDirectory() as tempdir:
            runner_temp = Path(tempdir)
            capture_output = runner_temp / "merge-group-capture.json"
            gate_output = runner_temp / "merge-group-members.json"
            fresh_output = runner_temp / "merge-group-finalize.json"

            self.write_candidate_output(capture_output)
            self.write_candidate_output(gate_output)
            expected_digest = binding.queue_digest_from_file(capture_output)

            snapshot = {
                "event_name": "merge_group",
                "queue_sha256": expected_digest,
                "head_sha": "d" * 40,
                "check_run_name": binding.CHECK_RUN_NAME,
            }
            (runner_temp / "gov-doc-001-input.json").write_text(
                json.dumps(snapshot),
                encoding="utf-8",
            )

            env = {
                "RUNNER_TEMP": tempdir,
                "GITHUB_EVENT_NAME": "merge_group",
                "GITHUB_RUN_ID": "987654",
                "GITHUB_RUN_ATTEMPT": "1",
                "MERGE_GROUP_HEAD_SHA": "d" * 40,
            }

            def fake_candidate(path):
                self.write_candidate_output(path)

            api = FakeGitHubAPI()
            with patch.dict(os.environ, env, clear=True):
                with patch.object(binding, "run_candidate", side_effect=fake_candidate):
                    self.assertEqual(binding.finalize(api), 0)

            self.assertEqual(
                binding.marker_digest(api.patched_summary),
                expected_digest,
            )
            self.assertTrue(fresh_output.is_file())

    def test_merge_group_finalize_rejects_changed_fresh_queue(self):
        with tempfile.TemporaryDirectory() as tempdir:
            runner_temp = Path(tempdir)
            capture_output = runner_temp / "merge-group-capture.json"
            gate_output = runner_temp / "merge-group-members.json"

            self.write_candidate_output(capture_output, body="original body")
            self.write_candidate_output(gate_output, body="original body")
            expected_digest = binding.queue_digest_from_file(capture_output)

            snapshot = {
                "event_name": "merge_group",
                "queue_sha256": expected_digest,
                "head_sha": "d" * 40,
                "check_run_name": binding.CHECK_RUN_NAME,
            }
            (runner_temp / "gov-doc-001-input.json").write_text(
                json.dumps(snapshot),
                encoding="utf-8",
            )

            env = {
                "RUNNER_TEMP": tempdir,
                "GITHUB_EVENT_NAME": "merge_group",
                "GITHUB_RUN_ID": "987654",
                "GITHUB_RUN_ATTEMPT": "1",
                "MERGE_GROUP_HEAD_SHA": "d" * 40,
            }

            def changed_candidate(path):
                self.write_candidate_output(path, body="changed body")

            api = FakeGitHubAPI()
            with patch.dict(os.environ, env, clear=True):
                with patch.object(
                    binding,
                    "run_candidate",
                    side_effect=changed_candidate,
                ):
                    with self.assertRaises(binding.BodyChanged):
                        binding.finalize(api)

    def test_merge_group_finalize_rejects_gate_queue_mismatch(self):
        with tempfile.TemporaryDirectory() as tempdir:
            runner_temp = Path(tempdir)
            capture_output = runner_temp / "merge-group-capture.json"
            gate_output = runner_temp / "merge-group-members.json"

            self.write_candidate_output(capture_output, body="captured body")
            self.write_candidate_output(gate_output, body="gate used another body")
            expected_digest = binding.queue_digest_from_file(capture_output)

            snapshot = {
                "event_name": "merge_group",
                "queue_sha256": expected_digest,
                "head_sha": "d" * 40,
                "check_run_name": binding.CHECK_RUN_NAME,
            }
            (runner_temp / "gov-doc-001-input.json").write_text(
                json.dumps(snapshot),
                encoding="utf-8",
            )

            env = {
                "RUNNER_TEMP": tempdir,
                "GITHUB_EVENT_NAME": "merge_group",
                "GITHUB_RUN_ID": "987654",
                "GITHUB_RUN_ATTEMPT": "1",
                "MERGE_GROUP_HEAD_SHA": "d" * 40,
            }

            def unchanged_candidate(path):
                self.write_candidate_output(path, body="captured body")

            api = FakeGitHubAPI()
            with patch.dict(os.environ, env, clear=True):
                with patch.object(
                    binding,
                    "run_candidate",
                    side_effect=unchanged_candidate,
                ):
                    with self.assertRaises(binding.BodyChanged):
                        binding.finalize(api)


class CaptureTests(unittest.TestCase):
    def test_capture_writes_digest_snapshot(self):
        with tempfile.TemporaryDirectory() as tempdir:
            env = {
                "RUNNER_TEMP": tempdir,
                "GITHUB_EVENT_NAME": "pull_request",
                "PR_BODY": "exact body",
                "PR_NUMBER": "1728",
                "HEAD_SHA": "b" * 40,
            }
            with patch.dict(os.environ, env, clear=True):
                self.assertEqual(binding.capture(), 0)

            snapshot = json.loads(
                (Path(tempdir) / "gov-doc-001-input.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(
                snapshot["body_sha256"],
                hashlib.sha256(b"exact body").hexdigest(),
            )
            self.assertEqual(snapshot["head_sha"], "b" * 40)
            self.assertEqual(snapshot["pr_number"], 1728)

    def test_merge_group_capture_without_head_sha_is_fail_closed(self):
        with patch.dict(
            os.environ,
            {"GITHUB_EVENT_NAME": "merge_group"},
            clear=True,
        ):
            with self.assertRaises(binding.BindingError):
                binding.capture()


class MainExitCodeTests(unittest.TestCase):
    """`main()` exit codes separate environment faults from gate verdicts."""

    BODY = "body used by gate"
    SHA = "a" * 40

    def run_finalize(self, tempdir, urlopen, api=None, attempt="1"):
        snapshot = {
            "event_name": "pull_request",
            "body_sha256": hashlib.sha256(self.BODY.encode("utf-8")).hexdigest(),
            "head_sha": self.SHA,
            "pr_number": 1728,
            "check_run_name": binding.CHECK_RUN_NAME,
        }
        (Path(tempdir) / "gov-doc-001-input.json").write_text(
            json.dumps(snapshot),
            encoding="utf-8",
        )
        env = {
            "RUNNER_TEMP": tempdir,
            "GITHUB_STEP_SUMMARY": str(Path(tempdir) / "step-summary.md"),
            "GITHUB_TOKEN": "test-token",
            "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_RUN_ID": "987654",
            "GITHUB_RUN_ATTEMPT": attempt,
        }
        stdout = io.StringIO()
        stderr = io.StringIO()

        with patch.dict(os.environ, env, clear=True):
            with patch.object(sys, "argv", ["bind_gov_doc_001_input.py", "finalize"]):
                with patch.object(binding.urllib.request, "urlopen", side_effect=urlopen):
                    with patch.object(binding.time, "sleep"):
                        with contextlib.redirect_stdout(stdout):
                            with contextlib.redirect_stderr(stderr):
                                if api is None:
                                    rc = binding.main()
                                else:
                                    with patch.object(binding, "GitHubAPI", return_value=api):
                                        rc = binding.main()

        return rc, stdout.getvalue(), stderr.getvalue()

    def test_installation_403_does_not_fail_the_required_check(self):
        calls = []

        def fake_urlopen(request, timeout=30):
            calls.append(request.full_url)

            if "/check-runs?" in request.full_url:
                raise urllib.error.HTTPError(
                    request.full_url,
                    403,
                    "Forbidden",
                    Message(),
                    io.BytesIO(b'{"message":"API rate limit exceeded for installation"}'),
                )

            if request.full_url.endswith("/graphql"):
                return FakeHTTPResponse(
                    json.dumps(
                        {
                            "data": {
                                "repository": {"pullRequest": {"body": self.BODY}}
                            }
                        }
                    ).encode("utf-8")
                )

            raise AssertionError(f"unexpected request: {request.full_url}")

        with tempfile.TemporaryDirectory() as tempdir:
            rc, stdout, stderr = self.run_finalize(tempdir, fake_urlopen)
            summary = (Path(tempdir) / "step-summary.md").read_text(encoding="utf-8")

        self.assertEqual(rc, 0)
        self.assertEqual(
            sum("/check-runs?" in url for url in calls),
            binding.HTTP_MAX_RETRIES + 1,
        )
        self.assertTrue(any(url.endswith("/graphql") for url in calls))
        self.assertIn("GOV_DOC_001_INPUT_VALIDATED_BINDING_UNAVAILABLE", stdout)
        self.assertNotIn("GOV_DOC_001_INPUT_BOUND", stdout)
        self.assertIn("::warning::", stderr)
        self.assertIn("NOT BOUND", summary)
        self.assertIn("installation", summary)

    def test_generic_check_runs_403_stays_fatal(self):
        def fake_urlopen(request, timeout=30):
            if "/check-runs?" in request.full_url:
                raise urllib.error.HTTPError(
                    request.full_url,
                    403,
                    "Forbidden",
                    Message(),
                    io.BytesIO(b'{"message":"Resource not accessible by integration"}'),
                )

            raise AssertionError(f"unexpected request: {request.full_url}")

        with tempfile.TemporaryDirectory() as tempdir:
            rc, stdout, _ = self.run_finalize(tempdir, fake_urlopen)

        self.assertEqual(rc, 2)
        self.assertNotIn("GOV_DOC_001_INPUT_BOUND", stdout)

    def test_changed_body_after_capture_still_exits_3(self):
        api = FakeGitHubAPI(live_body="changed after capture")

        def no_network(request, timeout=30):
            raise AssertionError(f"unexpected request: {request.full_url}")

        with tempfile.TemporaryDirectory() as tempdir:
            rc, stdout, stderr = self.run_finalize(tempdir, no_network, api=api)

        self.assertEqual(rc, 3)
        self.assertIn("PR body changed", stderr)
        self.assertNotIn("GOV_DOC_001_INPUT_BOUND", stdout)

    def test_rerun_with_unchanged_live_body_still_binds(self):
        api = FakeGitHubAPI(live_body=self.BODY)

        def no_network(request, timeout=30):
            raise AssertionError(f"unexpected request: {request.full_url}")

        with tempfile.TemporaryDirectory() as tempdir:
            rc, stdout, stderr = self.run_finalize(
                tempdir,
                no_network,
                api=api,
                attempt="2",
            )

        self.assertEqual(rc, 0)
        self.assertIn("GOV_DOC_001_INPUT_BOUND", stdout)
        self.assertNotIn("PR body changed", stderr)

    def test_rerun_with_changed_live_body_still_exits_3(self):
        api = FakeGitHubAPI(live_body="changed after capture on rerun")

        def no_network(request, timeout=30):
            raise AssertionError(f"unexpected request: {request.full_url}")

        with tempfile.TemporaryDirectory() as tempdir:
            rc, stdout, stderr = self.run_finalize(
                tempdir,
                no_network,
                api=api,
                attempt="2",
            )

        self.assertEqual(rc, 3)
        self.assertIn("PR body changed", stderr)
        self.assertNotIn("GOV_DOC_001_INPUT_BOUND", stdout)


if __name__ == "__main__":
    unittest.main()
