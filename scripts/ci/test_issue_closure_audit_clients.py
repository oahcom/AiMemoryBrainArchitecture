#!/usr/bin/env python3
"""HTTP client contract tests for the GitHub Issue closure audit."""

from __future__ import annotations

import http.client
import io
import json
import time
import unittest
import urllib.error
from unittest.mock import patch

try:
    from scripts.ci import check_issue_closure_audit as _audit_mod
except ImportError:
    import check_issue_closure_audit as _audit_mod

MAX_ISSUE_LIST_PAGES = _audit_mod.MAX_ISSUE_LIST_PAGES
PER_PAGE = _audit_mod.PER_PAGE
AuditState = _audit_mod.AuditState
GitHubClient = _audit_mod.GitHubClient
PermanentAuditError = _audit_mod.PermanentAuditError
RetryableAuditError = _audit_mod.RetryableAuditError
_next_page_url = _audit_mod._next_page_url
_parse_link_header = _audit_mod._parse_link_header
audit_issue = _audit_mod.audit_issue
main = _audit_mod.main


class HttpClientContractTestCase(unittest.TestCase):
    def test_request_object_is_explicitly_get_only(self):
        client = GitHubClient(token="test-token")
        with patch.object(_audit_mod.urllib.request, "urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value = b"{}"
            urlopen.return_value.__enter__.return_value.headers.get.return_value = None
            client._request("https://api.github.com/example")

        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_method(), "GET")

    def test_incomplete_read_is_retryable_and_cli_exits_two(self):
        client = GitHubClient(token="test-token")
        incomplete = http.client.IncompleteRead(b"partial response", 100)

        with patch.object(
            _audit_mod.urllib.request,
            "urlopen",
            side_effect=incomplete,
        ), patch("issue_closure_audit_clients.time.sleep"):
            result = audit_issue(client, "owner/repo", 42)

        self.assertEqual(result.state, AuditState.AUDIT_RETRYABLE_FAILURE)

        with patch.object(
            _audit_mod.urllib.request,
            "urlopen",
            side_effect=http.client.IncompleteRead(b"partial response", 100),
        ), patch("issue_closure_audit_clients.time.sleep"):
            self.assertEqual(
                main(["--repo", "owner/repo", "--issue-number", "42"]),
                2,
            )

    def test_http_429_is_retryable(self):
        client = GitHubClient(token="test-token")
        error = __import__("urllib.error").error.HTTPError(
            "https://api.github.com/example",
            429,
            "rate limited",
            {},
            None,
        )
        with patch.object(
            _audit_mod.urllib.request,
            "urlopen",
            side_effect=error,
        ), patch("issue_closure_audit_clients.time.sleep"):
            with self.assertRaises(RetryableAuditError):
                client._request("https://api.github.com/example")

    def test_http_403_is_retryable(self):
        client = GitHubClient(token="test-token")
        error = __import__("urllib.error").error.HTTPError(
            "https://api.github.com/example",
            403,
            "rate limited",
            {},
            None,
        )
        with patch.object(
            _audit_mod.urllib.request,
            "urlopen",
            side_effect=error,
        ):
            with self.assertRaises(RetryableAuditError):
                client._request("https://api.github.com/example")

    def test_http_401_is_retryable(self):
        client = GitHubClient(token="test-token")
        error = __import__("urllib.error").error.HTTPError(
            "https://api.github.com/example",
            401,
            "unauthorized",
            {},
            None,
        )
        with patch.object(
            _audit_mod.urllib.request,
            "urlopen",
            side_effect=error,
        ), patch("issue_closure_audit_clients.time.sleep"):
            with self.assertRaises(RetryableAuditError):
                client._request("https://api.github.com/example")

    def test_http_404_is_permanent(self):
        client = GitHubClient(token="test-token")
        error = __import__("urllib.error").error.HTTPError(
            "https://api.github.com/example",
            404,
            "not found",
            {},
            None,
        )
        with patch.object(
            _audit_mod.urllib.request,
            "urlopen",
            side_effect=error,
        ):
            with self.assertRaises(PermanentAuditError):
                client._request("https://api.github.com/example")

    def test_http_422_is_permanent(self):
        client = GitHubClient(token="test-token")
        error = __import__("urllib.error").error.HTTPError(
            "https://api.github.com/example",
            422,
            "unprocessable entity",
            {},
            None,
        )
        with patch.object(
            _audit_mod.urllib.request,
            "urlopen",
            side_effect=error,
        ):
            with self.assertRaises(PermanentAuditError):
                client._request("https://api.github.com/example")

    def test_list_comments_follows_next_url_on_short_page(self):
        client = GitHubClient(token="test-token")
        page2_url = (
            "https://api.github.com/repos/owner/repo/issues/42/comments"
            "?per_page=100&page=2"
        )
        responses = [
            ([{"id": 1, "body": "first"}], f'<{page2_url}>; rel="next"'),
            ([{"id": 2, "body": "<!-- aimba-closure-audit:gen=777001 -->"}], None),
        ]
        with patch.object(client, "_request", side_effect=responses) as req:
            comments = client.list_comments("owner/repo", 42)
        self.assertEqual([c["id"] for c in comments], [1, 2])
        self.assertEqual(req.call_count, 2)
        self.assertEqual(req.call_args_list[1].args[0], page2_url)

    def test_list_comments_fails_closed_when_exceeding_max_pages(self):
        client = GitHubClient(token="test-token")

        def _always_next(url, method="GET", body=None):
            del method, body
            page = int(url.rsplit("page=", 1)[-1])
            next_url = (
                f"https://api.github.com/repos/owner/repo/issues/42/comments"
                f"?per_page=100&page={page + 1}"
            )
            return ([{"id": page, "body": f"comment {page}"}], f'<{next_url}>; rel="next"')

        with patch.object(client, "_request", side_effect=_always_next) as req:
            with self.assertRaises(RetryableAuditError) as ctx:
                client.list_comments("owner/repo", 42)
        self.assertIn("pagination exceeded", str(ctx.exception))
        self.assertEqual(req.call_count, 20)

    def test_http_500_is_retryable(self):
        client = GitHubClient(token="test-token")
        error = __import__("urllib.error").error.HTTPError(
            "https://api.github.com/example",
            500,
            "server error",
            {},
            None,
        )
        with patch.object(
            _audit_mod.urllib.request,
            "urlopen",
            side_effect=error,
        ), patch("issue_closure_audit_clients.time.sleep"):
            with self.assertRaises(RetryableAuditError):
                client._request("https://api.github.com/example")

    def test_http_429_honors_retry_after_and_succeeds(self):
        sleeps: list[float] = []
        client = GitHubClient(token="test-token", sleep=sleeps.append)
        error = __import__("urllib.error").error.HTTPError(
            "https://api.github.com/example",
            429,
            "rate limited",
            {"Retry-After": "3"},
            None,
        )
        ok = unittest.mock.MagicMock()
        ok.__enter__.return_value.read.return_value = b'{"ok": true}'
        ok.__enter__.return_value.headers.get.return_value = None

        with patch(
            "check_issue_closure_audit.urllib.request.urlopen",
            side_effect=[error, ok],
        ):
            payload, _ = client._request("https://api.github.com/example")

        self.assertEqual(payload, {"ok": True})
        self.assertEqual(sleeps, [3.0])

    def test_http_403_and_503_retry_with_exponential_backoff(self):
        sleeps: list[float] = []
        client = GitHubClient(token="test-token", base_delay=1.0, sleep=sleeps.append)
        err_403 = __import__("urllib.error").error.HTTPError(
            "https://api.github.com/example",
            403,
            "API rate limit exceeded",
            {},
            None,
        )
        err_503 = __import__("urllib.error").error.HTTPError(
            "https://api.github.com/example",
            503,
            "service unavailable",
            {},
            None,
        )
        ok = unittest.mock.MagicMock()
        ok.__enter__.return_value.read.return_value = b'{"ok": true}'
        ok.__enter__.return_value.headers.get.return_value = None

        with patch(
            "check_issue_closure_audit.urllib.request.urlopen",
            side_effect=[err_403, err_503, ok],
        ):
            payload, _ = client._request("https://api.github.com/example")

        self.assertEqual(payload, {"ok": True})
        self.assertEqual(sleeps, [1.0, 2.0])

    def test_list_closed_issues_uses_search_api_and_extracts_items(self):
        client = GitHubClient(token="test-token")
        search_payload = {
            "total_count": 2,
            "items": [
                {"number": 10, "state": "closed"},
                {"number": 11, "state": "closed"},
            ],
        }
        with patch.object(
            client, "_request", return_value=(search_payload, None)
        ) as request:
            issues = client.list_closed_issues("owner/repo", 10)

        self.assertEqual([i["number"] for i in issues], [10, 11])
        self.assertIn("/search/issues", request.call_args.args[0])
        self.assertIn("is:issue", request.call_args.args[0])
        self.assertEqual(request.call_count, 1)

    def test_non_idempotent_writes_do_not_retry_on_5xx(self):
        for method in ("POST", "DELETE", "PATCH"):
            with self.subTest(method=method):
                sleeps: list[float] = []
                client = GitHubClient(
                    token="test-token", max_retries=3, sleep=sleeps.append
                )
                err = __import__("urllib.error").error.HTTPError(
                    "https://api.github.com/example",
                    503,
                    "service unavailable",
                    {},
                    None,
                )
                with patch(
                    "check_issue_closure_audit.urllib.request.urlopen",
                    side_effect=err,
                ) as urlopen:
                    with self.assertRaises(RetryableAuditError):
                        client._request(
                            "https://api.github.com/example",
                            method=method,
                            body={"body": "x"} if method != "DELETE" else None,
                        )
                self.assertEqual(urlopen.call_count, 1)
                self.assertEqual(sleeps, [])

    def test_non_idempotent_writes_do_not_retry_on_timeout(self):
        for method in ("POST", "DELETE"):
            with self.subTest(method=method):
                sleeps: list[float] = []
                client = GitHubClient(
                    token="test-token", max_retries=3, sleep=sleeps.append
                )
                with patch(
                    "check_issue_closure_audit.urllib.request.urlopen",
                    side_effect=TimeoutError("timed out"),
                ) as urlopen:
                    with self.assertRaises(RetryableAuditError):
                        client._request(
                            "https://api.github.com/example",
                            method=method,
                            body={"body": "x"} if method == "POST" else None,
                        )
                self.assertEqual(urlopen.call_count, 1)
                self.assertEqual(sleeps, [])

    def test_list_closed_issues_falls_back_on_incomplete_results(self):
        client = GitHubClient(token="test-token")
        search_payload = {
            "total_count": 2,
            "incomplete_results": True,
            "items": [{"number": 10, "state": "closed"}],
        }
        fallback_payload = [
            {"number": 20, "state": "closed"},
            {"number": 21, "state": "closed"},
        ]
        with patch.object(
            client,
            "_request",
            side_effect=[(search_payload, None), (fallback_payload, None)],
        ) as request:
            issues = client.list_closed_issues("owner/repo", 10)

        self.assertEqual([i["number"] for i in issues], [20, 21])
        self.assertEqual(request.call_count, 2)
        self.assertIn("/search/issues", request.call_args_list[0].args[0])
        self.assertIn("/repos/owner/repo/issues", request.call_args_list[1].args[0])

    def test_list_closed_issues_falls_back_on_search_errors_and_rate_limits(self):
        for exc in (
            RetryableAuditError("GitHub API HTTP 403: rate limit"),
            RetryableAuditError("GitHub API HTTP 429: too many requests"),
            PermanentAuditError("GitHub API HTTP 404: not found"),
            PermanentAuditError("GitHub API HTTP 422: validation failed"),
        ):
            with self.subTest(error=str(exc)):
                client = GitHubClient(token="test-token")
                fallback_payload = [{"number": 30, "state": "closed"}]
                with patch.object(
                    client,
                    "_request",
                    side_effect=[exc, (fallback_payload, None)],
                ) as request:
                    issues = client.list_closed_issues("owner/repo", 5)

                self.assertEqual([i["number"] for i in issues], [30])
                self.assertEqual(request.call_count, 2)
                self.assertIn("/search/issues", request.call_args_list[0].args[0])
                self.assertIn(
                    "/repos/owner/repo/issues", request.call_args_list[1].args[0]
                )

    def test_list_closed_issues_falls_back_when_search_hits_1000_cap(self):
        client = GitHubClient(token="test-token")
        search_pages = [
            (
                {
                    "total_count": 1500,
                    "incomplete_results": False,
                    "items": [
                        {
                            "number": page * PER_PAGE + idx,
                            "state": "closed",
                            "pull_request": {"url": "https://api.github.com/pulls/1"},
                        }
                        for idx in range(PER_PAGE)
                    ],
                },
                f'<https://api.github.com/search/issues?page={page + 1}>; rel="next"',
            )
            for page in range(1, 11)
        ]
        fallback_payload = [{"number": 9999, "state": "closed"}]
        with patch.object(
            client,
            "_request",
            side_effect=search_pages + [(fallback_payload, None)],
        ) as request:
            issues = client.list_closed_issues("owner/repo", 5)

        self.assertEqual([i["number"] for i in issues], [9999])
        self.assertEqual(request.call_count, 11)
        self.assertIn(
            "/repos/owner/repo/issues", request.call_args_list[-1].args[0]
        )

    def test_request_fails_fast_when_primary_rate_limit_reset_exceeds_max_delay(
        self,
    ):
        sleeps: list[float] = []
        client = GitHubClient(
            token="test-token",
            max_retries=3,
            max_delay=60.0,
            sleep=sleeps.append,
        )
        far_reset = str(int(time.time()) + 3600)
        err = urllib.error.HTTPError(
            "https://api.github.com/repos/owner/repo/issues/1",
            403,
            "Forbidden",
            {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": far_reset},
            io.BytesIO(b'{"message": "API rate limit exceeded"}'),
        )
        with patch("urllib.request.urlopen", side_effect=[err]) as urlopen:
            with self.assertRaises(RetryableAuditError) as ctx:
                client.get_issue("owner/repo", 1)
        self.assertEqual(urlopen.call_count, 1)
        self.assertEqual(sleeps, [])
        self.assertIn("exceeds max_delay", str(ctx.exception))

    def test_list_closed_issues_falls_back_on_search_5xx_and_transport_timeout(
        self,
    ):
        for exc in (
            RetryableAuditError("GitHub API HTTP 500: internal error"),
            RetryableAuditError("GitHub API HTTP 502: bad gateway"),
            RetryableAuditError("GitHub API HTTP 503: service unavailable"),
            RetryableAuditError("GitHub API HTTP 504: gateway timeout"),
            RetryableAuditError("GitHub API transport failure: timed out"),
        ):
            with self.subTest(error=str(exc)):
                client = GitHubClient(token="test-token")
                fallback_payload = [{"number": 42, "state": "closed"}]
                with patch.object(
                    client,
                    "_request",
                    side_effect=[exc, (fallback_payload, None)],
                ) as request:
                    issues = client.list_closed_issues("owner/repo", 5)

                self.assertEqual([i["number"] for i in issues], [42])
                self.assertEqual(request.call_count, 2)
                self.assertIn("/search/issues", request.call_args_list[0].args[0])
                self.assertIn(
                    "/repos/owner/repo/issues", request.call_args_list[1].args[0]
                )

    def test_list_closed_issues_preserves_1000_search_results_and_deduplicates_fallback(
        self,
    ):
        client = GitHubClient(token="test-token")
        search_pages = [
            (
                {
                    "total_count": 1500,
                    "incomplete_results": False,
                    "items": [
                        {
                            "number": (page - 1) * PER_PAGE + idx + 1,
                            "state": "closed",
                        }
                        for idx in range(PER_PAGE)
                    ],
                },
                f'<https://api.github.com/search/issues?page={page + 1}>; rel="next"',
            )
            for page in range(1, 11)
        ]
        fallback_payload = [
            {"number": 999, "state": "closed"},
            {"number": 1000, "state": "closed"},
            {"number": 1001, "state": "closed"},
            {"number": 1002, "state": "closed"},
            {"number": 1003, "state": "closed"},
            {"number": 1004, "state": "closed"},
            {"number": 1005, "state": "closed"},
            {"number": 1006, "state": "closed"},
        ]
        with patch.object(
            client,
            "_request",
            side_effect=search_pages + [(fallback_payload, None)],
        ) as request:
            issues = client.list_closed_issues("owner/repo", 1005)

        numbers = [i["number"] for i in issues]
        self.assertEqual(len(numbers), 1005)
        self.assertEqual(numbers, list(range(1, 1006)))
        self.assertEqual(request.call_count, 11)
        self.assertIn(
            "/repos/owner/repo/issues", request.call_args_list[-1].args[0]
        )

if __name__ == "__main__":
    unittest.main()
