#!/usr/bin/env python3
"""Unit tests for PR context resolution.

All GitHub API interactions are replaced with an injected fetcher.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from unittest import mock

import pr_context


HEAD_SHA = "a" * 40
BASE_SHA = "b" * 40
PR_BASE_SHA = "c" * 40


class PrContextTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.event_path = os.path.join(
            self.tempdir.name,
            "event.json",
        )

        self.env = {
            "GITHUB_EVENT_PATH": self.event_path,
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
            "GITHUB_TOKEN": "test-token",
        }

        self.environment = mock.patch.dict(
            os.environ,
            self.env,
            clear=True,
        )
        self.environment.start()

        self.fetch_calls = []
        self.sleep_calls = []
        self.responses = []

        self.fetcher_patch = mock.patch.object(
            pr_context,
            "HTTP_FETCHER",
            self.fake_fetcher,
        )
        self.sleep_patch = mock.patch.object(
            pr_context,
            "SLEEP",
            self.fake_sleep,
        )

        self.fetcher_patch.start()
        self.sleep_patch.start()

    def tearDown(self) -> None:
        self.sleep_patch.stop()
        self.fetcher_patch.stop()
        self.environment.stop()
        self.tempdir.cleanup()

    def write_payload(self, payload: dict) -> None:
        with open(
            self.event_path,
            "w",
            encoding="utf-8",
        ) as handle:
            json.dump(payload, handle)

    def set_merge_group(self) -> None:
        os.environ["GITHUB_EVENT_NAME"] = "merge_group"

    def fake_fetcher(
        self,
        url,
        headers,
        context,
        timeout,
    ):
        self.fetch_calls.append(
            (url, headers, context, timeout)
        )

        if not self.responses:
            raise AssertionError("unexpected HTTP fetch")

        return self.responses.pop(0)

    def fake_sleep(self, seconds: int) -> None:
        self.sleep_calls.append(seconds)

    def associated_pull(
        self,
        number: int = 123,
        body: str = "documentation changes",
        head_sha: str = HEAD_SHA,
        base_sha: str = PR_BASE_SHA,
        merge_commit_sha: str | None = None,
    ) -> dict:
        return {
            "number": number,
            "body": body,
            "merge_commit_sha": merge_commit_sha,
            "base": {
                "sha": base_sha,
            },
            "head": {
                "sha": head_sha,
            },
        }

    def response(self, status: int, value) -> tuple[int, bytes]:
        if isinstance(value, bytes):
            raw = value
        else:
            raw = json.dumps(value).encode("utf-8")

        return status, raw

    def test_pull_request_uses_injected_and_payload_values_without_http(
        self,
    ) -> None:
        payload = {
            "pull_request": {
                "number": 123,
                "body": "payload body",
                "base": {"sha": BASE_SHA},
                "head": {"sha": HEAD_SHA},
            }
        }

        self.write_payload(payload)

        # The injected values take priority independently.
        os.environ["PR_NUMBER"] = "456"
        os.environ["PR_BODY"] = "injected body"
        os.environ["HEAD_SHA"] = "e" * 40

        injected_result = pr_context.resolve_context()

        self.assertEqual(
            injected_result,
            {
                "PR_NUMBER": "456",
                "PR_BODY": "injected body",
                "BASE_SHA": BASE_SHA,
                "HEAD_SHA": "e" * 40,
            },
        )

        # Without injected values, the event payload supplies all four.
        for field in (
            "PR_NUMBER",
            "PR_BODY",
            "BASE_SHA",
            "HEAD_SHA",
        ):
            os.environ.pop(field, None)

        payload_result = pr_context.resolve_context()

        self.assertEqual(
            payload_result,
            {
                "PR_NUMBER": "123",
                "PR_BODY": "payload body",
                "BASE_SHA": BASE_SHA,
                "HEAD_SHA": HEAD_SHA,
            },
        )

        self.assertEqual(len(self.fetch_calls), 0)

    def test_merge_group_resolves_associated_pull_request(self) -> None:
        self.set_merge_group()

        self.write_payload(
            {
                "merge_group": {
                    "base_sha": BASE_SHA,
                    "head_sha": HEAD_SHA,
                }
            }
        )

        self.responses = [
            self.response(
                200,
                [
                    self.associated_pull(
                        number=123,
                        body="queue member body",
                    )
                ],
            )
        ]

        result = pr_context.resolve_context()

        self.assertEqual(
            result,
            {
                "PR_NUMBER": "123",
                "PR_BODY": "queue member body",
                "BASE_SHA": BASE_SHA,
                "HEAD_SHA": HEAD_SHA,
            },
        )

        self.assertEqual(len(self.fetch_calls), 1)
        self.assertIn(
            f"/commits/{HEAD_SHA}/pulls",
            self.fetch_calls[0][0],
        )

    def test_zero_associated_pulls_fails_closed(self) -> None:
        self.set_merge_group()

        self.write_payload(
            {
                "merge_group": {
                    "base_sha": BASE_SHA,
                    "head_sha": HEAD_SHA,
                }
            }
        )

        self.responses = [
            self.response(200, [])
        ]

        with self.assertRaises(pr_context.PrContextError):
            pr_context.resolve_context()

        # The CLI must expose the failure as exit 2.
        stderr = io.StringIO()

        with contextlib.redirect_stderr(stderr):
            self.assertEqual(
                pr_context.main(["--json"]),
                2,
            )

        self.assertIn("::error::", stderr.getvalue())

    def test_multiple_unmatched_associated_pulls_fail_closed(
        self,
    ) -> None:
        self.set_merge_group()

        self.write_payload(
            {
                "merge_group": {
                    "base_sha": BASE_SHA,
                    "head_sha": HEAD_SHA,
                }
            }
        )

        self.responses = [
            self.response(
                200,
                [
                    self.associated_pull(
                        number=123,
                        head_sha="1" * 40,
                        merge_commit_sha="2" * 40,
                    ),
                    self.associated_pull(
                        number=456,
                        head_sha="3" * 40,
                        merge_commit_sha="4" * 40,
                    ),
                ],
            )
        ]

        with self.assertRaises(pr_context.PrContextError):
            pr_context.resolve_context()

    def test_http_401_fails_closed(self) -> None:
        self.set_merge_group()

        self.write_payload(
            {
                "merge_group": {
                    "base_sha": BASE_SHA,
                    "head_sha": HEAD_SHA,
                }
            }
        )

        self.responses = [
            self.response(
                401,
                {"message": "Bad credentials"},
            )
        ]

        with self.assertRaises(pr_context.PrContextError):
            pr_context.resolve_context()

        self.assertEqual(len(self.fetch_calls), 1)
        self.assertEqual(self.sleep_calls, [])

    def test_rate_limit_retries_three_times_then_fails(self) -> None:
        self.set_merge_group()

        self.write_payload(
            {
                "merge_group": {
                    "base_sha": BASE_SHA,
                    "head_sha": HEAD_SHA,
                }
            }
        )

        rate_limited = self.response(
            403,
            {"message": "API rate limit exceeded"},
        )

        self.responses = [
            rate_limited,
            rate_limited,
            rate_limited,
            rate_limited,
        ]

        with self.assertRaises(pr_context.PrContextError):
            pr_context.resolve_context()

        self.assertEqual(
            self.sleep_calls,
            [5, 15, 45],
        )
        self.assertEqual(len(self.fetch_calls), 4)

    def test_empty_body_is_valid_when_pull_request_exists(self) -> None:
        self.set_merge_group()

        self.write_payload(
            {
                "merge_group": {
                    "base_sha": BASE_SHA,
                    "head_sha": HEAD_SHA,
                }
            }
        )

        self.responses = [
            self.response(
                200,
                [
                    self.associated_pull(
                        number=789,
                        body="",
                    )
                ],
            )
        ]

        result = pr_context.resolve_context()

        self.assertEqual(result["PR_NUMBER"], "789")
        self.assertEqual(result["PR_BODY"], "")
        self.assertEqual(result["BASE_SHA"], BASE_SHA)
        self.assertEqual(result["HEAD_SHA"], HEAD_SHA)

        # An empty body is valid only because an associated PR was found.
        self.assertEqual(len(self.fetch_calls), 1)

    def test_pull_request_live_pr_fetches_live_body(self) -> None:
        self.write_payload(
            {
                "pull_request": {
                    "number": 123,
                    "body": "stale-body",
                    "base": {"sha": BASE_SHA},
                    "head": {"sha": HEAD_SHA},
                }
            }
        )
        self.responses = [
            self.response(
                200,
                self.associated_pull(number=123, body="live-body"),
            )
        ]
        os.environ["PR_BODY"] = "stale-env-body"

        result = pr_context.resolve_context(live_pr=True)

        self.assertEqual(result["PR_BODY"], "live-body")
        self.assertEqual(len(self.fetch_calls), 1)

    def test_pull_request_live_pr_fails_closed_on_api_error(self) -> None:
        self.write_payload(
            {
                "pull_request": {
                    "number": 123,
                    "body": "stale-body",
                    "base": {"sha": BASE_SHA},
                    "head": {"sha": HEAD_SHA},
                }
            }
        )
        self.responses = [
            self.response(404, {"message": "not found"})
        ]

        with self.assertRaises(pr_context.PrContextError):
            pr_context.resolve_context(live_pr=True)


if __name__ == "__main__":
    unittest.main()
