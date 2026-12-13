from __future__ import annotations

import contextlib
import email.utils
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from email.message import Message
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))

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
        self.find_calls = []

    def find_current_check_run(self, head_sha, run_id, run_attempt, check_name):
        self.find_calls.append((head_sha, run_id, run_attempt, check_name))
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


def make_http_error(status, body, headers=None):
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


class GitHubAPIRequestTests(unittest.TestCase):
    def make_api(self):
        return binding.GitHubAPI(
            token="test-token",
            repository="oahcom/AiMemoryBrainArchitecture",
            api_url="https://api.github.com",
        )

    def make_http_error(self, status, body, headers=None):
        return make_http_error(status, body, headers)

    def test_secondary_limit_is_retried_after_retry_after(self):
        api = self.make_api()
        forbidden = self.make_http_error(
            403,
            b'{"message":"You have exceeded a secondary rate limit."}',
            {
                "X-RateLimit-Limit": "5000",
                "X-RateLimit-Remaining": "4999",
                "X-RateLimit-Reset": "123456",
                "X-RateLimit-Resource": "core",
                "Retry-After": "12",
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
        mocked_sleep.assert_called_once_with(12.0)

    def test_retries_are_bounded_to_one(self):
        api = self.make_api()
        errors = [
            self.make_http_error(
                429,
                b'{"message":"rate limit exceeded"}',
                {
                    "X-RateLimit-Remaining": "1",
                    "Retry-After": "0",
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
                with self.assertRaises(binding.RateLimitExhausted) as context:
                    api.request("GET", "/test")

        self.assertEqual(
            mocked_urlopen.call_count,
            binding.HTTP_MAX_RETRIES + 1,
        )
        self.assertEqual(
            [call.args[0] for call in mocked_sleep.call_args_list],
            [0.0],
        )
        message = str(context.exception)
        self.assertIn("quota exhausted", message)
        self.assertIn("exhausted 1 retries", message)

    def test_exhausted_primary_limit_is_not_retried(self):
        api = self.make_api()
        error = self.make_http_error(
            429,
            b'{"message":"API rate limit exceeded"}',
            {
                "X-RateLimit-Limit": "5000",
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": "123456",
                "X-RateLimit-Resource": "core",
                "Retry-After": "5",
            },
        )

        with patch.object(
            binding.urllib.request,
            "urlopen",
            side_effect=error,
        ) as mocked_urlopen:
            with patch.object(binding.time, "sleep") as mocked_sleep:
                with self.assertRaises(binding.RateLimitExhausted) as context:
                    api.request("GET", "/test")

        self.assertEqual(mocked_urlopen.call_count, 1)
        mocked_sleep.assert_not_called()
        self.assertIn("quota exhausted", str(context.exception))
        self.assertIn("X-RateLimit-Remaining", str(context.exception))

    def test_permission_403_is_not_retried_and_not_called_quota(self):
        api = self.make_api()
        error = self.make_http_error(
            403,
            b'{"message":"Resource not accessible by integration"}',
            {
                "X-RateLimit-Remaining": "4999",
                "Retry-After": "30",
            },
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
        self.assertNotIsInstance(context.exception, binding.RateLimitExhausted)
        message = str(context.exception)
        self.assertIn("HTTP 403", message)
        self.assertIn("Resource not accessible by integration", message)
        self.assertIn("not safely retryable", message)
        self.assertNotIn("quota exhausted", message)

    def test_permission_403_includes_bounded_response_body(self):
        api = self.make_api()
        body = b"x" * 1024
        error = self.make_http_error(403, body)

        with patch.object(
            binding.urllib.request,
            "urlopen",
            side_effect=error,
        ):
            with patch.object(binding.time, "sleep"):
                with self.assertRaises(binding.BindingError) as context:
                    api.request("GET", "/test")

        message = str(context.exception)
        self.assertIn("HTTP 403", message)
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
        error = self.make_http_error(403, b'{"message":"API rate limit exceeded"}')

        with patch.object(
            binding.urllib.request,
            "urlopen",
            side_effect=error,
        ) as mocked_urlopen:
            with patch.object(binding.time, "sleep"):
                with self.assertRaises(binding.RateLimitExhausted) as context:
                    api.request("GET", "/test")

        self.assertEqual(mocked_urlopen.call_count, 1)
        self.assertIn("quota exhausted", str(context.exception))

    def test_installation_throttle_on_check_run_discovery_is_environment(self):
        api = self.make_api()
        error = self.make_http_error(
            403,
            b'{"message":"API rate limit exceeded for installation ID 42"}',
        )

        with patch.object(binding.urllib.request, "urlopen", side_effect=error):
            with patch.object(binding.time, "sleep"):
                with self.assertRaises(binding.BindingEnvironmentUnavailable):
                    api.request(
                        "GET",
                        "/repos/oahcom/AiMemoryBrainArchitecture/check-runs/12345",
                    )

    def test_installation_throttle_outside_discovery_stays_fatal(self):
        api = self.make_api()
        error = self.make_http_error(
            403,
            b'{"message":"API rate limit exceeded for installation ID 42"}',
        )

        with patch.object(binding.urllib.request, "urlopen", side_effect=error):
            with patch.object(binding.time, "sleep"):
                with self.assertRaises(binding.RateLimitExhausted):
                    api.request("GET", "/repos/oahcom/AiMemoryBrainArchitecture/pulls/7")

    # The decision that a 403/429 may be waited out, and for how long.

    def delay(self, status, headers=None, body=""):
        return binding.GitHubAPI._rate_limit_retry_delay(
            status,
            headers or {},
            body,
        )

    def test_secondary_limit_honours_retry_after(self):
        self.assertEqual(
            self.delay(
                403,
                {"X-RateLimit-Remaining": "4999", "Retry-After": "30"},
                '{"message":"You have exceeded a secondary rate limit."}',
            ),
            30.0,
        )

    def test_secondary_limit_without_retry_after_uses_the_floor(self):
        self.assertEqual(
            self.delay(
                403,
                {"X-RateLimit-Remaining": "4999"},
                '{"message":"abuse detection mechanism"}',
            ),
            binding.SECONDARY_RATE_LIMIT_MIN_DELAY,
        )

    def test_permission_403_is_not_a_rate_limit(self):
        self.assertIsNone(
            self.delay(
                403,
                {"X-RateLimit-Remaining": "4999", "Retry-After": "30"},
                '{"message":"Resource not accessible by integration"}',
            )
        )

    def test_generic_rate_limit_wording_on_403_is_not_enough(self):
        self.assertIsNone(
            self.delay(
                403,
                {"X-RateLimit-Remaining": "4999", "Retry-After": "30"},
                '{"message":"API rate limit exceeded"}',
            )
        )

    def test_primary_exhaustion_is_terminal(self):
        self.assertIsNone(
            self.delay(
                429,
                {"X-RateLimit-Remaining": "0", "Retry-After": "5"},
                '{"message":"API rate limit exceeded"}',
            )
        )

    def test_429_is_retryable_without_retry_after(self):
        self.assertEqual(
            self.delay(429, {"X-RateLimit-Remaining": "17"}, '{"message":"slow down"}'),
            binding.SECONDARY_RATE_LIMIT_MIN_DELAY,
        )

    def test_http_date_retry_after_is_supported(self):
        retry_after = email.utils.format_datetime(
            datetime.now(timezone.utc) + timedelta(seconds=90),
            usegmt=True,
        )
        delay = self.delay(
            403,
            {"X-RateLimit-Remaining": "100", "Retry-After": retry_after},
            '{"message":"secondary rate limit"}',
        )

        self.assertIsNotNone(delay)
        self.assertGreater(delay, 0)
        self.assertLessEqual(delay, 91)

    def test_unparseable_retry_after_falls_back_to_the_floor(self):
        self.assertEqual(
            self.delay(
                429,
                {"X-RateLimit-Remaining": "9", "Retry-After": "soon"},
                "",
            ),
            binding.SECONDARY_RATE_LIMIT_MIN_DELAY,
        )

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

    def test_check_run_lookup_uses_the_job_url_check_run_path(self):
        api = self.make_api()
        requested_paths = []
        job_url = (
            "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/"
            "check-runs/12345"
        )

        def fake_request(method, path, payload=None):
            requested_paths.append(path)
            if "/actions/runs/" in path:
                return (
                    {
                        "jobs": [
                            {
                                "name": binding.CHECK_RUN_NAME,
                                "check_run_url": job_url,
                            }
                        ]
                    },
                    {},
                )
            if path == "/repos/oahcom/AiMemoryBrainArchitecture/check-runs/12345":
                return (
                    {
                        "id": 12345,
                        "name": binding.CHECK_RUN_NAME,
                        "head_sha": "a" * 40,
                        "output": {"summary": "existing summary"},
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

        self.assertEqual((check_run_id, summary), (12345, "existing summary"))
        self.assertEqual(
            requested_paths,
            [
                "/repos/oahcom/AiMemoryBrainArchitecture/actions/runs/987654"
                "/attempts/1/jobs?per_page=100",
                "/repos/oahcom/AiMemoryBrainArchitecture/check-runs/12345",
            ],
        )
        self.assertFalse(any("/commits/" in path for path in requested_paths))

    def test_check_run_lookup_rejects_non_unique_current_job(self):
        api = self.make_api()
        job_url = (
            "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/"
            "check-runs/12345"
        )

        def fake_request(method, path, payload=None):
            return (
                {
                    "jobs": [
                        {"name": binding.CHECK_RUN_NAME, "check_run_url": job_url},
                        {"name": binding.CHECK_RUN_NAME, "check_run_url": job_url},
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

    def test_check_run_lookup_rejects_cross_repository_url(self):
        api = self.make_api()
        requested_paths = []

        def fake_request(method, path, payload=None):
            requested_paths.append(path)
            return (
                {
                    "jobs": [
                        {
                            "name": binding.CHECK_RUN_NAME,
                            "check_run_url": (
                                "https://api.github.com/repos/attacker/other/"
                                "check-runs/12345"
                            ),
                        }
                    ]
                },
                {},
            )

        with patch.object(api, "request", side_effect=fake_request):
            with self.assertRaisesRegex(binding.BindingError, "repository"):
                api.find_current_check_run(
                    "a" * 40,
                    "987654",
                    "1",
                    binding.CHECK_RUN_NAME,
                )

        self.assertEqual(len(requested_paths), 1)

    def check_run_response(self, **overrides):
        document = {
            "id": 12345,
            "name": binding.CHECK_RUN_NAME,
            "head_sha": "a" * 40,
            "output": {"summary": "existing summary"},
        }
        document.update(overrides)
        return document

    def lookup_with(self, check_run):
        api = self.make_api()

        def fake_request(method, path, payload=None):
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
            return check_run, {}

        with patch.object(api, "request", side_effect=fake_request):
            return api.find_current_check_run(
                "a" * 40,
                "987654",
                "1",
                binding.CHECK_RUN_NAME,
            )

    def test_check_run_lookup_rejects_returned_id_mismatch(self):
        with self.assertRaisesRegex(binding.BindingError, "ID differs"):
            self.lookup_with(self.check_run_response(id=54321))

    def test_check_run_lookup_rejects_head_sha_mismatch(self):
        with self.assertRaisesRegex(binding.BindingError, "head_sha"):
            self.lookup_with(self.check_run_response(head_sha="b" * 40))

    def test_check_run_lookup_rejects_name_mismatch(self):
        with self.assertRaisesRegex(binding.BindingError, "name"):
            self.lookup_with(self.check_run_response(name="Another check"))

    def test_check_run_lookup_rejects_missing_summary_type(self):
        with self.assertRaisesRegex(binding.BindingError, "summary"):
            self.lookup_with(self.check_run_response(output={"summary": 7}))


class HttpErrorDetailsTests(unittest.TestCase):
    """The failure detail that lets 401/403/404/429/5xx be told apart."""

    def details(self, status, body=b"", headers=None):
        return binding.GitHubAPI._http_error_details(
            make_http_error(status, body, headers)
        )

    def test_each_status_yields_a_distinguishable_diagnostic(self):
        diagnostics = {}
        for status in (401, 403, 404, 429, 500):
            _, _, diagnostics[status] = self.details(
                status, b'{"message":"failure %d"}' % status
            )

        for status, diagnostic in diagnostics.items():
            self.assertTrue(diagnostic.startswith(f"HTTP {status};"))
            self.assertIn(f'"message":"failure {status}"', diagnostic)
        self.assertEqual(len(set(diagnostics.values())), 5)

    def test_body_and_raw_headers_are_returned(self):
        body, headers, diagnostic = self.details(
            429,
            b'{"message":"rate limit exceeded"}',
            {
                "X-RateLimit-Remaining": "0",
                "Retry-After": "7",
            },
        )

        self.assertEqual(body, '{"message":"rate limit exceeded"}')
        self.assertEqual(headers["X-RateLimit-Remaining"], "0")
        self.assertEqual(headers["Retry-After"], "7")
        self.assertIn('"Retry-After": "7"', diagnostic)
        self.assertIn('"X-RateLimit-Remaining": "0"', diagnostic)

    def test_absent_headers_are_named_not_silently_empty(self):
        _, headers, diagnostic = self.details(404, b'{"message":"Not Found"}')

        self.assertEqual(headers["Retry-After"], "")
        self.assertIn('"Retry-After": "<absent>"', diagnostic)
        self.assertIn('"X-RateLimit-Limit": "<absent>"', diagnostic)

    def test_empty_404_body_still_fails_closed_with_a_reason(self):
        body, headers, diagnostic = self.details(404, b"")

        self.assertEqual(body, "")
        self.assertEqual(headers["Retry-After"], "")
        self.assertIn("HTTP 404", diagnostic)
        self.assertIn("body[0:512]=''", diagnostic)
        self.assertIn('"Retry-After": "<absent>"', diagnostic)


if __name__ == "__main__":
    unittest.main()
