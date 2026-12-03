#!/usr/bin/env python3
"""Unit tests for GOV-DOC-001 input binding and rate-limit handling."""

from __future__ import annotations

import email.utils
import io
import json
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from unittest import mock

from bind_gov_doc_001_input import (
    BindingError,
    CHECK_RUN_NAME,
    GitHubAPI,
    HTTP_MAX_RETRIES,
    SECONDARY_RATE_LIMIT_MIN_DELAY,
)


REPOSITORY = "example/project"
API_URL = "https://api.github.com"
HEAD_SHA = "a" * 40
CHECK_RUN_ID = 12345
RUN_ID = "67890"
RUN_ATTEMPT = "2"
CHECK_RUN_URL = (
    f"{API_URL}/repos/{REPOSITORY}/check-runs/{CHECK_RUN_ID}"
)


def make_api():
    return GitHubAPI(
        "test-token",
        REPOSITORY,
        API_URL,
    )


def http_error(status, headers=None, body=None):
    return urllib.error.HTTPError(
        url=API_URL,
        code=status,
        msg="test error",
        hdrs=headers or {},
        fp=io.BytesIO(
            (body or '{"message":"test"}').encode("utf-8")
        ),
    )


def json_response(document, headers=None):
    response = mock.MagicMock()
    response.read.return_value = json.dumps(
        document
    ).encode("utf-8")
    response.headers.items.return_value = list(
        (headers or {}).items()
    )
    response.__enter__.return_value = response
    response.__exit__.return_value = False
    return response


def jobs_response(*jobs):
    return {"jobs": list(jobs)}


def current_job(
    url=CHECK_RUN_URL,
    name=CHECK_RUN_NAME,
):
    return {
        "name": name,
        "check_run_url": url,
    }


def check_run_response(
    run_id=CHECK_RUN_ID,
    head_sha=HEAD_SHA,
    name=CHECK_RUN_NAME,
    summary="Existing summary",
    output=None,
):
    if output is None:
        output = {"summary": summary}

    return {
        "id": run_id,
        "head_sha": head_sha,
        "name": name,
        "output": output,
    }


class RateLimitRetryTests(unittest.TestCase):
    def setUp(self):
        self.api = make_api()

    def test_primary_limit_remaining_zero_is_not_retried(self):
        error = http_error(
            403,
            {"X-RateLimit-Remaining": "0"},
            '{"message":"API rate limit exceeded for installation"}',
        )

        with mock.patch(
            "bind_gov_doc_001_input.urllib.request.urlopen",
            side_effect=error,
        ) as urlopen, mock.patch(
            "bind_gov_doc_001_input.time.sleep"
        ) as sleep:
            with self.assertRaisesRegex(
                BindingError,
                "HTTP 403",
            ):
                self.api.request(
                    "GET",
                    "/repos/example/project",
                )

        self.assertEqual(urlopen.call_count, 1)
        sleep.assert_not_called()

    def test_ordinary_permission_403_is_not_retried(self):
        error = http_error(
            403,
            {"X-RateLimit-Remaining": "5000"},
            '{"message":"Resource not accessible by integration"}',
        )

        with mock.patch(
            "bind_gov_doc_001_input.urllib.request.urlopen",
            side_effect=error,
        ) as urlopen, mock.patch(
            "bind_gov_doc_001_input.time.sleep"
        ) as sleep:
            with self.assertRaisesRegex(
                BindingError,
                "HTTP 403",
            ):
                self.api.request(
                    "GET",
                    "/repos/example/project",
                )

        self.assertEqual(urlopen.call_count, 1)
        sleep.assert_not_called()

    def test_ordinary_permission_403_with_retry_after_is_not_retried(self):
        error = http_error(
            403,
            {
                "X-RateLimit-Remaining": "5000",
                "Retry-After": "7",
            },
            '{"message":"Resource not accessible by integration"}',
        )

        with mock.patch(
            "bind_gov_doc_001_input.urllib.request.urlopen",
            side_effect=error,
        ) as urlopen, mock.patch(
            "bind_gov_doc_001_input.time.sleep"
        ) as sleep:
            with self.assertRaisesRegex(
                BindingError,
                "HTTP 403",
            ):
                self.api.request(
                    "GET",
                    "/repos/example/project",
                )

        self.assertEqual(urlopen.call_count, 1)
        sleep.assert_not_called()

    def test_generic_rate_limit_wording_is_not_secondary_403(self):
        error = http_error(
            403,
            {"X-RateLimit-Remaining": "5000"},
            '{"message":"API rate limit exceeded for installation"}',
        )

        with mock.patch(
            "bind_gov_doc_001_input.urllib.request.urlopen",
            side_effect=error,
        ) as urlopen, mock.patch(
            "bind_gov_doc_001_input.time.sleep"
        ) as sleep:
            with self.assertRaisesRegex(
                BindingError,
                "HTTP 403",
            ):
                self.api.request(
                    "GET",
                    "/repos/example/project",
                )

        self.assertEqual(urlopen.call_count, 1)
        sleep.assert_not_called()

    def test_secondary_403_respects_retry_after(self):
        error = http_error(
            403,
            {
                "X-RateLimit-Remaining": "100",
                "Retry-After": "7",
            },
            '{"message":"You have exceeded a secondary rate limit."}',
        )

        success = json_response({"ok": True})

        with mock.patch(
            "bind_gov_doc_001_input.urllib.request.urlopen",
            side_effect=[error, success],
        ) as urlopen, mock.patch(
            "bind_gov_doc_001_input.time.sleep"
        ) as sleep:
            result, _ = self.api.request(
                "GET",
                "/repos/example/project",
            )

        self.assertEqual(result, {"ok": True})
        self.assertEqual(urlopen.call_count, 2)
        sleep.assert_called_once_with(7.0)

    def test_secondary_403_without_retry_after_waits_at_least_60_seconds(self):
        error = http_error(
            403,
            {"X-RateLimit-Remaining": "100"},
            '{"message":"You have exceeded a secondary rate limit."}',
        )

        success = json_response({"ok": True})

        with mock.patch(
            "bind_gov_doc_001_input.urllib.request.urlopen",
            side_effect=[error, success],
        ) as urlopen, mock.patch(
            "bind_gov_doc_001_input.time.sleep"
        ) as sleep:
            self.api.request(
                "GET",
                "/repos/example/project",
            )

        self.assertEqual(urlopen.call_count, 2)

        delay = sleep.call_args.args[0]

        self.assertGreaterEqual(delay, 60.0)
        self.assertEqual(
            delay,
            SECONDARY_RATE_LIMIT_MIN_DELAY,
        )

    def test_429_respects_retry_after(self):
        error = http_error(
            429,
            {"Retry-After": "12"},
            '{"message":"rate limit exceeded"}',
        )

        success = json_response({"ok": True})

        with mock.patch(
            "bind_gov_doc_001_input.urllib.request.urlopen",
            side_effect=[error, success],
        ) as urlopen, mock.patch(
            "bind_gov_doc_001_input.time.sleep"
        ) as sleep:
            result, _ = self.api.request(
                "GET",
                "/repos/example/project",
            )

        self.assertEqual(result, {"ok": True})
        self.assertEqual(urlopen.call_count, 2)
        sleep.assert_called_once_with(12.0)

    def test_http_date_retry_after_is_supported(self):
        future = (
            datetime.now(timezone.utc)
            + timedelta(seconds=90)
        )

        retry_after = email.utils.format_datetime(
            future,
            usegmt=True,
        )

        headers = {
            "X-RateLimit-Remaining": "100",
            "Retry-After": retry_after,
        }

        delay = GitHubAPI._rate_limit_retry_delay(
            403,
            headers,
            '{"message":"secondary rate limit"}',
        )

        self.assertIsNotNone(delay)
        self.assertGreater(delay, 0)
        self.assertLessEqual(delay, 91)

    def test_retry_count_is_bounded_to_one(self):
        error = http_error(
            429,
            {"Retry-After": "0"},
            '{"message":"rate limit exceeded"}',
        )

        with mock.patch(
            "bind_gov_doc_001_input.urllib.request.urlopen",
            side_effect=error,
        ) as urlopen, mock.patch(
            "bind_gov_doc_001_input.time.sleep"
        ):
            with self.assertRaises(BindingError):
                self.api.request(
                    "GET",
                    "/repos/example/project",
                )

        self.assertEqual(
            urlopen.call_count,
            HTTP_MAX_RETRIES + 1,
        )


class CurrentCheckRunTests(unittest.TestCase):
    def setUp(self):
        self.api = make_api()

    def mock_attempt(self, jobs, check_run):
        return mock.patch.object(
            self.api,
            "request",
            side_effect=[
                (jobs, {}),
                (check_run, {}),
            ],
        )

    def test_cross_repository_check_run_url_fails_closed(self):
        foreign_url = (
            f"{API_URL}/repos/attacker/other/"
            f"check-runs/{CHECK_RUN_ID}"
        )

        with mock.patch.object(
            self.api,
            "request",
            return_value=(
                jobs_response(current_job(foreign_url)),
                {},
            ),
        ) as request:
            with self.assertRaisesRegex(
                BindingError,
                "repository",
            ):
                self.api.find_current_check_run(
                    HEAD_SHA,
                    RUN_ID,
                    RUN_ATTEMPT,
                    CHECK_RUN_NAME,
                )

        self.assertEqual(request.call_count, 1)

    def test_check_run_head_sha_mismatch_fails_closed(self):
        wrong_sha = "b" * 40

        with self.mock_attempt(
            jobs_response(current_job()),
            check_run_response(head_sha=wrong_sha),
        ) as request:
            with self.assertRaisesRegex(
                BindingError,
                "head_sha",
            ):
                self.api.find_current_check_run(
                    HEAD_SHA,
                    RUN_ID,
                    RUN_ATTEMPT,
                    CHECK_RUN_NAME,
                )

        self.assertEqual(request.call_count, 2)

    def test_multiple_same_name_jobs_fail_closed(self):
        jobs = jobs_response(
            current_job(),
            current_job(
                f"{API_URL}/repos/{REPOSITORY}/check-runs/12346"
            ),
        )

        with mock.patch.object(
            self.api,
            "request",
            return_value=(jobs, {}),
        ) as request:
            with self.assertRaisesRegex(
                BindingError,
                "exactly one",
            ):
                self.api.find_current_check_run(
                    HEAD_SHA,
                    RUN_ID,
                    RUN_ATTEMPT,
                    CHECK_RUN_NAME,
                )

        self.assertEqual(request.call_count, 1)

    def test_normal_current_attempt_reads_only_exact_check_run(self):
        summary = "Existing summary"
        check_run = check_run_response(summary=summary)

        with self.mock_attempt(
            jobs_response(current_job()),
            check_run,
        ) as request:
            check_run_id, actual_summary = (
                self.api.find_current_check_run(
                    HEAD_SHA,
                    RUN_ID,
                    RUN_ATTEMPT,
                    CHECK_RUN_NAME,
                )
            )

        self.assertEqual(check_run_id, CHECK_RUN_ID)
        self.assertEqual(actual_summary, summary)
        self.assertEqual(request.call_count, 2)

        first_call = request.call_args_list[0]
        second_call = request.call_args_list[1]

        self.assertEqual(
            first_call.args[1],
            f"/repos/{REPOSITORY}/actions/runs/{RUN_ID}"
            f"/attempts/{RUN_ATTEMPT}/jobs?per_page=100",
        )

        self.assertEqual(
            second_call.args[1],
            f"/repos/{REPOSITORY}/check-runs/{CHECK_RUN_ID}",
        )

        self.assertNotIn(
            "/commits/",
            second_call.args[1],
        )

    def test_check_run_name_mismatch_fails_closed(self):
        with self.mock_attempt(
            jobs_response(current_job()),
            check_run_response(name="Other check"),
        ):
            with self.assertRaisesRegex(
                BindingError,
                "name",
            ):
                self.api.find_current_check_run(
                    HEAD_SHA,
                    RUN_ID,
                    RUN_ATTEMPT,
                    CHECK_RUN_NAME,
                )

    def test_check_run_response_id_mismatch_fails_closed(self):
        with self.mock_attempt(
            jobs_response(current_job()),
            check_run_response(run_id=CHECK_RUN_ID + 1),
        ):
            with self.assertRaisesRegex(
                BindingError,
                "response ID",
            ):
                self.api.find_current_check_run(
                    HEAD_SHA,
                    RUN_ID,
                    RUN_ATTEMPT,
                    CHECK_RUN_NAME,
                )

    def test_non_string_summary_fails_closed(self):
        with self.mock_attempt(
            jobs_response(current_job()),
            check_run_response(
                output={"summary": 123}
            ),
        ):
            with self.assertRaisesRegex(
                BindingError,
                "summary",
            ):
                self.api.find_current_check_run(
                    HEAD_SHA,
                    RUN_ID,
                    RUN_ATTEMPT,
                    CHECK_RUN_NAME,
                )

    def test_check_run_url_with_foreign_origin_fails_closed(self):
        foreign_url = (
            "https://attacker.example/"
            f"repos/{REPOSITORY}/check-runs/{CHECK_RUN_ID}"
        )

        with mock.patch.object(
            self.api,
            "request",
            return_value=(
                jobs_response(current_job(foreign_url)),
                {},
            ),
        ) as request:
            with self.assertRaisesRegex(
                BindingError,
                "origin",
            ):
                self.api.find_current_check_run(
                    HEAD_SHA,
                    RUN_ID,
                    RUN_ATTEMPT,
                    CHECK_RUN_NAME,
                )

        self.assertEqual(request.call_count, 1)


if __name__ == "__main__":
    unittest.main()
