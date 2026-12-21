#!/usr/bin/env python3
"""Tests for the read-only GitHub Issue closure audit."""

from __future__ import annotations

import http.client
import io
import json
import re
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

import yaml

from check_issue_closure_audit import (
    MAX_ISSUE_LIST_PAGES,
    PER_PAGE,
    AuditState,
    FixtureClient,
    GitHubClient,
    PermanentAuditError,
    RetryableAuditError,
    StaleGenerationError,
    _event_generation,
    _next_page_url,
    _parse_link_header,
    _validate_repo,
    audit_issue,
    main,
)


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "ci" / "check_issue_closure_audit.py"
WORKFLOW = ROOT / ".github" / "workflows" / "issue-closure-audit.yml"


def make_issue(
    number: int = 42,
    *,
    state: str = "closed",
    closed_at: str = "2026-12-03T12:00:00Z",
) -> dict:
    return {
        "number": number,
        "state": state,
        "closed_at": closed_at,
        "title": "Fixture issue",
    }


def make_closed_event(
    event_id: int = 1001,
    *,
    created_at: str = "2026-12-03T12:00:00Z",
    actor_id: int = 7,
) -> dict:
    return {
        "id": event_id,
        "event": "closed",
        "created_at": created_at,
        "actor": {
            "id": actor_id,
            "login": "fixture-actor",
        },
    }


def make_fixture(
    *,
    issue: dict | None = None,
    events: list[dict] | None = None,
    recheck_issue: dict | None = None,
    recheck_events: list[dict] | None = None,
) -> dict:
    initial_issue = issue or make_issue()
    initial_events = events if events is not None else [make_closed_event()]
    fixture = {
        "issue": initial_issue,
        "timeline_pages": [initial_events],
    }
    if recheck_issue is not None:
        fixture["recheck_issue"] = recheck_issue
    if recheck_events is not None:
        fixture["recheck_timeline_pages"] = [recheck_events]
    return fixture


class AuditGenerationTestCase(unittest.TestCase):
    def test_stable_closed_generation_is_verified(self):
        client = FixtureClient(make_fixture())
        result = audit_issue(client, "owner/repo", 42)

        self.assertEqual(result.state, AuditState.AUDIT_VERIFIED)
        self.assertEqual(result.verdict, "VERIFIED")
        self.assertFalse(result.stale_generation)
        self.assertEqual(
            result.closure_generation,
            {
                "latest_closed_event_id": 1001,
                "issue_closed_at": "2026-12-03T12:00:00.000000Z",
                "closed_at": "2026-12-03T12:00:00.000000Z",
                "actor_id": 7,
            },
        )
        self.assertEqual(
            result.state_history,
            [
                "OBSERVED_CLOSED",
                "CLOSURE_GENERATION_IDENTIFIED",
                "AUDIT_PENDING",
                "AUDIT_VERIFIED",
            ],
        )
        self.assertEqual(client.phase_calls[42], 2)
        self.assertEqual(client.timeline_calls[42], 2)

    def test_issue_reopened_during_audit_is_stale_not_verified(self):
        fixture = make_fixture(
            recheck_issue=make_issue(state="open", closed_at=None),
        )
        result = audit_issue(FixtureClient(fixture), "owner/repo", 42)

        self.assertEqual(result.state, AuditState.AUDIT_PENDING)
        self.assertEqual(result.verdict, "STALE_GENERATION")
        self.assertTrue(result.stale_generation)
        self.assertNotEqual(result.state, AuditState.AUDIT_VERIFIED)

    def test_changed_closure_timestamp_is_stale(self):
        fixture = make_fixture(
            recheck_issue=make_issue(
                closed_at="2026-12-03T13:00:00Z",
            ),
            recheck_events=[
                make_closed_event(
                    event_id=1002,
                    created_at="2026-12-03T13:00:00Z",
                )
            ],
        )
        result = audit_issue(FixtureClient(fixture), "owner/repo", 42)

        self.assertEqual(result.verdict, "STALE_GENERATION")
        self.assertTrue(result.stale_generation)
        self.assertEqual(
            result.start_generation["closed_at"],
            "2026-12-03T12:00:00.000000Z",
        )
        self.assertEqual(
            result.end_generation["closed_at"],
            "2026-12-03T13:00:00.000000Z",
        )
        self.assertEqual(
            result.start_generation["issue_closed_at"],
            "2026-12-03T12:00:00.000000Z",
        )
        self.assertEqual(
            result.end_generation["issue_closed_at"],
            "2026-12-03T13:00:00.000000Z",
        )

    def test_same_timestamp_but_new_event_id_is_stale(self):
        fixture = make_fixture(
            recheck_events=[
                make_closed_event(event_id=2002),
            ],
        )
        result = audit_issue(FixtureClient(fixture), "owner/repo", 42)

        self.assertEqual(result.verdict, "STALE_GENERATION")
        self.assertNotEqual(
            result.start_generation["latest_closed_event_id"],
            result.end_generation["latest_closed_event_id"],
        )

    def test_same_timestamp_but_new_actor_is_stale(self):
        fixture = make_fixture(
            recheck_events=[
                make_closed_event(actor_id=99),
            ],
        )
        result = audit_issue(FixtureClient(fixture), "owner/repo", 42)

        self.assertEqual(result.verdict, "STALE_GENERATION")
        self.assertNotEqual(
            result.start_generation["actor_id"],
            result.end_generation["actor_id"],
        )

    def test_issue_not_closed_fails_permanently(self):
        fixture = make_fixture(issue=make_issue(state="open", closed_at=None))
        result = audit_issue(FixtureClient(fixture), "owner/repo", 42)

        self.assertEqual(result.state, AuditState.AUDIT_PERMANENT_FAILURE)
        self.assertEqual(result.verdict, "PERMANENT_FAILURE")
        self.assertFalse(result.stale_generation)

    def test_missing_closed_event_fails_permanently(self):
        fixture = make_fixture(events=[])
        result = audit_issue(FixtureClient(fixture), "owner/repo", 42)

        self.assertEqual(result.state, AuditState.AUDIT_PERMANENT_FAILURE)
        self.assertIn("no closed event", result.error)

    def test_issue_closed_at_one_second_before_latest_event_is_verified(self):
        fixture = make_fixture(
            issue=make_issue(closed_at="2026-12-03T12:00:00Z"),
            events=[
                make_closed_event(
                    created_at="2026-12-03T12:00:01Z",
                )
            ],
        )
        result = audit_issue(FixtureClient(fixture), "owner/repo", 42)

        self.assertEqual(result.state, AuditState.AUDIT_VERIFIED)
        self.assertEqual(result.verdict, "VERIFIED")
        self.assertEqual(
            result.closure_generation["issue_closed_at"],
            "2026-12-03T12:00:00.000000Z",
        )
        self.assertEqual(
            result.closure_generation["closed_at"],
            "2026-12-03T12:00:01.000000Z",
        )

    def test_multiple_closed_events_keep_issue_closed_at_and_select_latest(self):
        fixture = make_fixture(
            issue=make_issue(closed_at="2026-12-03T11:15:28Z"),
            events=[
                make_closed_event(
                    event_id=38078555678,
                    created_at="2026-12-03T11:15:29Z",
                ),
                make_closed_event(
                    event_id=38081882863,
                    created_at="2026-12-03T11:50:54Z",
                ),
            ],
        )
        result = audit_issue(FixtureClient(fixture), "owner/repo", 42)

        self.assertEqual(result.state, AuditState.AUDIT_VERIFIED)
        self.assertEqual(result.verdict, "VERIFIED")
        self.assertEqual(
            result.closure_generation["latest_closed_event_id"],
            38081882863,
        )
        self.assertEqual(
            result.closure_generation["issue_closed_at"],
            "2026-12-03T11:15:28.000000Z",
        )
        self.assertEqual(
            result.closure_generation["closed_at"],
            "2026-12-03T11:50:54.000000Z",
        )

    def test_reopened_event_after_latest_closed_event_fails_permanently(self):
        fixture = make_fixture(
            events=[
                make_closed_event(
                    created_at="2026-12-03T12:00:00Z",
                ),
                {
                    "event": "reopened",
                    "created_at": "2026-12-03T12:00:01Z",
                },
            ],
        )
        result = audit_issue(FixtureClient(fixture), "owner/repo", 42)

        self.assertEqual(result.state, AuditState.AUDIT_PERMANENT_FAILURE)
        self.assertEqual(result.verdict, "PERMANENT_FAILURE")
        self.assertIn("reopened event", result.error)

    def test_latest_closed_event_is_selected_by_timestamp(self):
        events = [
            make_closed_event(
                event_id=1002,
                created_at="2026-12-03T12:00:00Z",
            ),
            make_closed_event(
                event_id=1001,
                created_at="2026-12-03T11:00:00Z",
            ),
        ]
        result = audit_issue(
            FixtureClient(make_fixture(events=events)),
            "owner/repo",
            42,
        )

        self.assertEqual(result.state, AuditState.AUDIT_VERIFIED)
        self.assertEqual(
            result.closure_generation["latest_closed_event_id"],
            1002,
        )

    def test_ambiguous_latest_closed_events_fail_closed(self):
        fixture = make_fixture(
            events=[
                make_closed_event(event_id=1001),
                make_closed_event(event_id=1002),
            ],
        )
        result = audit_issue(FixtureClient(fixture), "owner/repo", 42)

        self.assertEqual(result.state, AuditState.AUDIT_PERMANENT_FAILURE)
        self.assertIn("ambiguous", result.error)

    def test_missing_actor_id_fails_closed(self):
        event = make_closed_event()
        event["actor"] = {"login": "missing-id"}
        result = audit_issue(
            FixtureClient(make_fixture(events=[event])),
            "owner/repo",
            42,
        )

        self.assertEqual(result.state, AuditState.AUDIT_PERMANENT_FAILURE)
        self.assertIn("actor is missing id", result.error)

    def test_missing_event_id_fails_closed(self):
        event = make_closed_event()
        event.pop("id")
        result = audit_issue(
            FixtureClient(make_fixture(events=[event])),
            "owner/repo",
            42,
        )

        self.assertEqual(result.state, AuditState.AUDIT_PERMANENT_FAILURE)
        self.assertIn("missing a valid id", result.error)

    def test_cross_referenced_event_without_id_preserves_closure_generation(self):
        cross_reference = {
            "event": "cross-referenced",
            "source": {"issue": {"number": 99}},
        }
        result = audit_issue(
            FixtureClient(
                make_fixture(events=[cross_reference, make_closed_event()])
            ),
            "owner/repo",
            42,
        )

        self.assertEqual(result.state, AuditState.AUDIT_VERIFIED)
        self.assertEqual(
            result.closure_generation["latest_closed_event_id"],
            1001,
        )

    def test_missing_event_timestamp_fails_closed(self):
        event = make_closed_event()
        event.pop("created_at")
        result = audit_issue(
            FixtureClient(make_fixture(events=[event])),
            "owner/repo",
            42,
        )

        self.assertEqual(result.state, AuditState.AUDIT_PERMANENT_FAILURE)
        self.assertIn("created_at", result.error)

    def test_timezone_is_required_for_timestamps(self):
        issue = make_issue(closed_at="2026-12-03T12:00:00")
        result = audit_issue(
            FixtureClient(make_fixture(issue=issue)),
            "owner/repo",
            42,
        )

        self.assertEqual(result.state, AuditState.AUDIT_PERMANENT_FAILURE)
        self.assertIn("no timezone", result.error)

    def test_duplicate_event_ids_are_deduplicated(self):
        event = make_closed_event()
        fixture = make_fixture(events=[event, dict(event)])
        result = audit_issue(FixtureClient(fixture), "owner/repo", 42)

        self.assertEqual(result.state, AuditState.AUDIT_VERIFIED)
        self.assertEqual(result.duplicate_events_skipped, 2)
        self.assertEqual(result.events_seen, 4)

    def test_retryable_transport_failure_is_classified(self):
        fixture = make_fixture()
        fixture["simulate_error"] = "network_unreachable"
        result = audit_issue(FixtureClient(fixture), "owner/repo", 42)

        self.assertEqual(result.state, AuditState.AUDIT_RETRYABLE_FAILURE)
        self.assertEqual(result.verdict, "RETRYABLE_FAILURE")

    def test_permanent_missing_issue_failure_is_classified(self):
        fixture = make_fixture()
        fixture["simulate_error"] = "missing_issue"
        result = audit_issue(FixtureClient(fixture), "owner/repo", 42)

        self.assertEqual(result.state, AuditState.AUDIT_PERMANENT_FAILURE)
        self.assertEqual(result.verdict, "PERMANENT_FAILURE")

    def test_final_observation_transport_failure_is_retryable(self):
        fixture = make_fixture()
        fixture["simulate_error"] = {"final": "timeout"}
        result = audit_issue(FixtureClient(fixture), "owner/repo", 42)

        self.assertEqual(result.state, AuditState.AUDIT_RETRYABLE_FAILURE)
        self.assertEqual(result.verdict, "RETRYABLE_FAILURE")
        self.assertEqual(result.pages_fetched, 1)

    def test_reconcile_filters_pull_requests_and_open_issues(self):
        fixture = make_fixture()
        fixture["issues"] = [
            make_issue(number=42),
            {
                **make_issue(number=43),
                "pull_request": {"url": "https://api.github.com/example"},
            },
            make_issue(number=44, state="open", closed_at=None),
        ]
        client = FixtureClient(fixture)

        issues = client.list_closed_issues("owner/repo", 10)

        self.assertEqual([issue["number"] for issue in issues], [42])


class TimelinePaginationTestCase(unittest.TestCase):
    def test_link_header_parses_next_and_last(self):
        header = (
            '<https://api.github.com/repos/o/r/issues/1/timeline?page=2>; rel="next", '
            '<https://api.github.com/repos/o/r/issues/1/timeline?page=5>; rel="last"'
        )
        links = _parse_link_header(header)

        self.assertEqual(links["next"].split("page=")[-1], "2")
        self.assertEqual(links["last"].split("page=")[-1], "5")

    def test_same_origin_accepts_explicit_default_port(self):
        client = GitHubClient(token="test-token")
        self.assertEqual(
            client._validate_next_page_url(
                "https://api.github.com:443/repos/o/r/issues?page=2"
            ),
            "https://api.github.com:443/repos/o/r/issues?page=2",
        )

    def test_timeline_skips_non_closed_event_without_id(self):
        client = GitHubClient(token="test-token")
        responses = [
            (
                [
                    {"event": "cross-referenced", "source": {}},
                    make_closed_event(),
                ],
                None,
            )
        ]

        with patch.object(client, "_request", side_effect=responses):
            evidence = client.get_timeline("owner/repo", 42)

        self.assertEqual(len(evidence.events), 2)
        self.assertEqual(evidence.events_seen, 2)
        self.assertEqual(evidence.duplicate_events_skipped, 0)

    def test_timeline_rejects_non_integer_closed_event_id(self):
        client = GitHubClient(token="test-token")
        with patch.object(
            client,
            "_request",
            return_value=([{"id": "123", "event": "closed"}], None),
        ):
            with self.assertRaises(PermanentAuditError):
                client.get_timeline("owner/repo", 42)

    def test_next_page_url_returns_none_without_next_relation(self):
        self.assertIsNone(
            _next_page_url(
                '<https://api.github.com/example?page=5>; rel="last"'
            )
        )

    def test_timeline_fetches_all_linked_pages(self):
        pages = [
            [make_closed_event(event_id=1001)],
            [make_closed_event(event_id=1002)],
        ]
        client = GitHubClient(token="test-token")
        responses = [
            (pages[0], '<https://api.github.com/timeline?page=2>; rel="next"'),
            (pages[1], None),
        ]

        with patch.object(client, "_request", side_effect=responses) as request:
            evidence = client.get_timeline("owner/repo", 42)

        self.assertEqual(request.call_count, 2)
        self.assertEqual(evidence.pages_fetched, 2)
        self.assertEqual(evidence.events_seen, 2)
        self.assertEqual(len(evidence.events), 2)

    def test_full_page_without_link_header_requests_next_page(self):
        full_page = [
            {
                "id": index,
                "event": "commented",
                "created_at": "2026-12-03T10:00:00Z",
            }
            for index in range(100)
        ]
        client = GitHubClient(token="test-token")
        responses = [
            (full_page, None),
            ([], None),
        ]

        with patch.object(client, "_request", side_effect=responses) as request:
            evidence = client.get_timeline("owner/repo", 42)

        self.assertEqual(request.call_count, 2)
        self.assertEqual(evidence.pages_fetched, 2)
        self.assertEqual(evidence.events_seen, 100)

    def test_timeline_rejects_non_array_response(self):
        client = GitHubClient(token="test-token")
        with patch.object(client, "_request", return_value=({"bad": "shape"}, None)):
            with self.assertRaises(RetryableAuditError):
                client.get_timeline("owner/repo", 42)

    def test_timeline_rejects_event_without_id(self):
        client = GitHubClient(token="test-token")
        with patch.object(
            client,
            "_request",
            return_value=([{"event": "closed"}], None),
        ):
            with self.assertRaises(PermanentAuditError):
                client.get_timeline("owner/repo", 42)

    def test_timeline_deduplicates_repeated_ids_across_pages(self):
        event = make_closed_event()
        client = GitHubClient(token="test-token")
        responses = [
            ([event], '<https://api.github.com/timeline?page=2>; rel="next"'),
            ([dict(event)], None),
        ]

        with patch.object(client, "_request", side_effect=responses):
            evidence = client.get_timeline("owner/repo", 42)

        self.assertEqual(evidence.events_seen, 2)
        self.assertEqual(evidence.duplicate_events_skipped, 1)
        self.assertEqual(len(evidence.events), 1)

    def test_timeline_rejects_cross_origin_next_link_before_second_request(self):
        client = GitHubClient(token="sensitive-test-token")
        response = (
            [make_closed_event()],
            '<https://attacker.example/steal?page=2>; rel="next"',
        )

        with patch.object(client, "_request", return_value=response) as request:
            with self.assertRaises(PermanentAuditError):
                client.get_timeline("owner/repo", 42)

        self.assertEqual(request.call_count, 1)

    def test_closed_issue_list_uses_fixed_page_size_of_100(self):
        client = GitHubClient(token="test-token")
        first_page = [
            {
                "number": index,
                "state": "closed",
                "pull_request": {"url": "https://api.github.com/pulls/1"},
            }
            for index in range(97)
        ] + [
            {"number": 98, "state": "closed"},
            {"number": 99, "state": "closed"},
            {"number": 100, "state": "closed"},
        ]
        second_page = [{"number": 101, "state": "closed"}]
        responses = [
            (
                first_page,
                '<https://api.github.com/repos/o/r/issues?page=2>; rel="next"',
            ),
            (second_page, None),
        ]

        with patch.object(client, "_request", side_effect=responses) as request:
            issues = client.list_closed_issues("owner/repo", 4)

        self.assertEqual([issue["number"] for issue in issues], [98, 99, 100, 101])
        self.assertIn("per_page=100", request.call_args_list[0].args[0])
        self.assertEqual(request.call_count, 2)

    def test_closed_issue_list_stops_after_maximum_page_count(self):
        client = GitHubClient(token="test-token")
        full_page = [
            {
                "number": index,
                "state": "closed",
                "pull_request": {"url": "https://api.github.com/pulls/1"},
            }
            for index in range(PER_PAGE)
        ]
        responses = [
            (
                full_page,
                f'<https://api.github.com/repos/o/r/issues?page={page + 1}>; rel="next"',
            )
            for page in range(MAX_ISSUE_LIST_PAGES)
        ]

        with patch.object(client, "_request", side_effect=responses) as request:
            issues = client.list_closed_issues("owner/repo", 10)

        self.assertEqual(issues, [])
        self.assertEqual(request.call_count, MAX_ISSUE_LIST_PAGES)

    def test_closed_issue_list_rejects_cross_origin_next_link_before_second_request(self):
        client = GitHubClient(token="sensitive-test-token")
        full_page = [
            {
                "number": index,
                "state": "closed",
                "pull_request": {"url": "https://api.github.com/pulls/1"},
            }
            for index in range(PER_PAGE)
        ]
        response = (
            full_page,
            '<https://attacker.example/steal?page=2>; rel="next"',
        )

        with patch.object(client, "_request", return_value=response) as request:
            with self.assertRaises(PermanentAuditError):
                client.list_closed_issues("owner/repo", 10)

        self.assertEqual(request.call_count, 1)


class HttpClientContractTestCase(unittest.TestCase):
    def test_request_object_is_explicitly_get_only(self):
        client = GitHubClient(token="test-token")
        with patch("check_issue_closure_audit.urllib.request.urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value = b"{}"
            urlopen.return_value.__enter__.return_value.headers.get.return_value = None
            client._request("https://api.github.com/example")

        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_method(), "GET")

    def test_incomplete_read_is_retryable_and_cli_exits_two(self):
        client = GitHubClient(token="test-token")
        incomplete = http.client.IncompleteRead(b"partial response", 100)

        with patch(
            "check_issue_closure_audit.urllib.request.urlopen",
            side_effect=incomplete,
        ), patch("check_issue_closure_audit.time.sleep"):
            result = audit_issue(client, "owner/repo", 42)

        self.assertEqual(result.state, AuditState.AUDIT_RETRYABLE_FAILURE)

        with patch(
            "check_issue_closure_audit.urllib.request.urlopen",
            side_effect=http.client.IncompleteRead(b"partial response", 100),
        ), patch("check_issue_closure_audit.time.sleep"):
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
        with patch(
            "check_issue_closure_audit.urllib.request.urlopen",
            side_effect=error,
        ), patch("check_issue_closure_audit.time.sleep"):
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
        with patch(
            "check_issue_closure_audit.urllib.request.urlopen",
            side_effect=error,
        ), patch("check_issue_closure_audit.time.sleep"):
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
        with patch(
            "check_issue_closure_audit.urllib.request.urlopen",
            side_effect=error,
        ):
            with self.assertRaises(PermanentAuditError):
                client._request("https://api.github.com/example")

    def test_http_500_is_retryable(self):
        client = GitHubClient(token="test-token")
        error = __import__("urllib.error").error.HTTPError(
            "https://api.github.com/example",
            500,
            "server error",
            {},
            None,
        )
        with patch(
            "check_issue_closure_audit.urllib.request.urlopen",
            side_effect=error,
        ), patch("check_issue_closure_audit.time.sleep"):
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


class CliAndOutputTestCase(unittest.TestCase):
    def test_repo_validation_accepts_owner_repository(self):
        self.assertEqual(_validate_repo("owner/repo"), "owner/repo")

    def test_repo_validation_rejects_malformed_values(self):
        for value in ("", "owner", "owner/repo/extra", "../repo", "owner repo"):
            with self.subTest(value=value):
                with self.assertRaises(PermanentAuditError):
                    _validate_repo(value)

    def test_cli_writes_structured_json_and_summary(self):
        fixture = make_fixture()
        with tempfile.TemporaryDirectory() as directory:
            fixture_path = Path(directory) / "fixture.json"
            output_path = Path(directory) / "summary.json"
            summary_path = Path(directory) / "step-summary.md"
            fixture_path.write_text(json.dumps(fixture), encoding="utf-8")

            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--repo",
                    "owner/repo",
                    "--issue-number",
                    "42",
                    "--fixture",
                    str(fixture_path),
                    "--output-json",
                    str(output_path),
                    "--step-summary",
                    str(summary_path),
                ],
                cwd=ROOT,
                text=True,
                capture_output=True,
                check=False,
            )

            self.assertEqual(completed.returncode, 0, completed.stderr)
            output = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertTrue(output["read_only"])
            self.assertEqual(output["totals"]["verified"], 1)
            self.assertIn("AUDIT_VERIFIED", output_path.read_text(encoding="utf-8"))
            self.assertIn("Issue Closure Audit", summary_path.read_text(encoding="utf-8"))

    def test_cli_returns_retryable_exit_code(self):
        fixture = make_fixture()
        fixture["simulate_error"] = "network"
        with tempfile.TemporaryDirectory() as directory:
            fixture_path = Path(directory) / "fixture.json"
            fixture_path.write_text(json.dumps(fixture), encoding="utf-8")

            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--repo",
                    "owner/repo",
                    "--issue-number",
                    "42",
                    "--fixture",
                    str(fixture_path),
                ],
                cwd=ROOT,
                text=True,
                capture_output=True,
                check=False,
            )

        self.assertEqual(completed.returncode, 2)

    def test_cli_requires_audit_target(self):
        completed = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--repo",
                "owner/repo",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )

        self.assertEqual(completed.returncode, 1)
        self.assertIn("specify --issue-number", completed.stderr)


class WorkflowContractTestCase(unittest.TestCase):
    def test_workflow_is_valid_yaml_and_read_only(self):
        data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        self.assertIsInstance(data, dict)

        # PyYAML's YAML 1.1 loader treats the key "on" as boolean True.
        triggers = data.get("on", data.get(True))
        self.assertIsInstance(triggers, dict)
        self.assertIn("issues", triggers)
        self.assertIn("schedule", triggers)
        self.assertIn("workflow_dispatch", triggers)

        permissions = data.get("permissions", {})
        self.assertEqual(permissions, {"contents": "read", "issues": "read"})

        job_permissions = data["jobs"]["audit"]["permissions"]
        self.assertEqual(
            job_permissions,
            {"contents": "read", "issues": "write"},
        )

    def test_workflow_runs_tests_before_audit(self):
        data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        steps = data["jobs"]["audit"]["steps"]
        names = [step.get("name", "") for step in steps]

        self.assertIn("Self-test", names)
        self.assertIn("Run issue closure audit", names)
        self.assertLess(
            names.index("Self-test"),
            names.index("Run issue closure audit"),
        )

    def test_workflow_scopes_write_permissions_to_issues_only(self):
        source = WORKFLOW.read_text(encoding="utf-8")
        self.assertNotRegex(
            source,
            r"(?im)^\s*(contents|pull-requests)\s*:\s*write\s*$",
        )
        self.assertIn("--enforce", source)

    def test_workflow_references_only_existing_repository_paths(self):
        source = WORKFLOW.read_text(encoding="utf-8")
        paths = re.findall(
            r"(?:python3\s+)?((?:scripts/ci/)[A-Za-z0-9_./-]+\.py)",
            source,
        )

        self.assertTrue(paths)
        for relative_path in paths:
            with self.subTest(path=relative_path):
                self.assertTrue((ROOT / relative_path).is_file())




class ActiveEnforcementTestCase(unittest.TestCase):
    def _base_fixture(self, **overrides):
        fixture = {
            "issue": {
                "number": 2692,
                "state": "closed",
                "closed_at": "2026-12-04T06:00:00Z",
                "labels": [],
            },
            "timeline_pages": [
                [
                    {
                        "id": 777001,
                        "event": "closed",
                        "created_at": "2026-12-04T06:00:00Z",
                        "actor": {"id": 42},
                    }
                ]
            ],
        }
        fixture.update(overrides)
        return fixture

    def test_enforce_reopens_issue_without_evidence(self):
        client = FixtureClient(self._base_fixture())
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "ENFORCED_REOPENED")
        self.assertEqual(result.enforcement_action, "REOPENED_MISSING_EVIDENCE")
        self.assertEqual(client.reopened_issues, [2692])
        self.assertEqual(client.added_labels, [(2692, ["closure-audit-reopened"])])
        self.assertEqual(len(client.comments), 1)
        self.assertIn("aimba-closure-audit:gen=777001", client.comments[0]["body"])

    def test_enforce_keeps_closed_when_commit_evidence_present(self):
        fixture = self._base_fixture(
            compare_statuses={"abc123def456": "ahead"},
            timeline_pages=[
                [
                    {
                        "id": 777002,
                        "event": "closed",
                        "created_at": "2026-12-04T06:00:00Z",
                        "actor": {"id": 42},
                        "commit_id": "abc123def456",
                    }
                ]
            ]
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "VERIFIED")
        self.assertEqual(result.enforcement_action, "ENFORCE_EVIDENCE_OK")
        self.assertEqual(result.evidence_status, "EVIDENCE_COMMIT_IN_MAIN:abc123def456")
        self.assertEqual(client.reopened_issues, [])

    def test_enforce_reopens_when_commit_not_in_main(self):
        fixture = self._base_fixture(
            compare_statuses={"deadbeef0001": "behind"},
            timeline_pages=[
                [
                    {
                        "id": 777010,
                        "event": "closed",
                        "created_at": "2026-12-12T01:00:00Z",
                        "actor": {"id": 42},
                        "commit_id": "deadbeef0001",
                    }
                ]
            ],
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "ENFORCED_REOPENED")
        self.assertEqual(result.enforcement_action, "REOPENED_MISSING_EVIDENCE")
        self.assertEqual(result.evidence_status, "COMMIT_NOT_IN_MAIN:deadbeef0001")
        self.assertEqual(client.reopened_issues, [2692])
        self.assertIn("non-`main` branch", client.comments[0]["body"])

    def test_enforce_reopens_when_pr_merged_only_to_release_branch(self):
        fixture = self._base_fixture(
            pull_requests={
                "3940": {
                    "number": 3940,
                    "state": "closed",
                    "merged_at": "2026-12-12T01:00:00Z",
                    "base": {"ref": "release/2026-12-12"},
                    "merge_commit_sha": "relsha123456",
                }
            },
            compare_statuses={"relsha123456": "behind"},
            timeline_pages=[
                [
                    {
                        "event": "cross-referenced",
                        "source": {
                            "issue": {
                                "number": 3940,
                                "state": "closed",
                                "pull_request": {
                                    "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/3940",
                                    "merged_at": "2026-12-12T01:00:00Z",
                                },
                            }
                        },
                    },
                    {
                        "id": 777011,
                        "event": "closed",
                        "created_at": "2026-12-12T01:00:05Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "ENFORCED_REOPENED")
        self.assertEqual(result.enforcement_action, "REOPENED_MISSING_EVIDENCE")
        self.assertEqual(
            result.evidence_status,
            "PR_MERGED_TO_NON_MAIN_ONLY:#3940->release/2026-12-12",
        )
        self.assertEqual(client.reopened_issues, [2692])
        self.assertIn("PR_MERGED_TO_NON_MAIN_ONLY:#3940->release/2026-12-12", client.comments[0]["body"])

    def test_enforce_reopens_when_connected_pr_merged_only_to_release_branch(self):
        fixture = self._base_fixture(
            pull_requests={
                "3941": {
                    "number": 3941,
                    "state": "closed",
                    "merged_at": "2026-12-12T01:00:00Z",
                    "base": {"ref": "release/2026-12-12"},
                    "merge_commit_sha": "relsha999999",
                }
            },
            compare_statuses={"relsha999999": "diverged"},
            timeline_pages=[
                [
                    {
                        "id": 777012,
                        "event": "connected",
                        "source": {
                            "issue": {
                                "number": 3941,
                                "pull_request": {
                                    "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/3941",
                                },
                            }
                        },
                    },
                    {
                        "id": 777013,
                        "event": "closed",
                        "created_at": "2026-12-12T01:00:05Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "ENFORCED_REOPENED")
        self.assertEqual(
            result.evidence_status,
            "PR_MERGED_TO_NON_MAIN_ONLY:#3941->release/2026-12-12",
        )
        self.assertEqual(client.reopened_issues, [2692])

    def test_enforce_keeps_closed_when_pr_merged_directly_to_main(self):
        fixture = self._base_fixture(
            pull_requests={
                "3950": {
                    "number": 3950,
                    "state": "closed",
                    "merged_at": "2026-12-12T02:00:00Z",
                    "base": {"ref": "main"},
                    "merge_commit_sha": "mainsha12345",
                }
            },
            timeline_pages=[
                [
                    {
                        "event": "cross-referenced",
                        "source": {
                            "issue": {
                                "number": 3950,
                                "state": "closed",
                                "pull_request": {
                                    "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/3950",
                                    "merged_at": "2026-12-12T02:00:00Z",
                                },
                            }
                        },
                    },
                    {
                        "id": 777014,
                        "event": "closed",
                        "created_at": "2026-12-12T02:00:05Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "VERIFIED")
        self.assertEqual(result.enforcement_action, "ENFORCE_EVIDENCE_OK")
        self.assertEqual(result.evidence_status, "EVIDENCE_PR_MERGED_TO_MAIN:#3950")
        self.assertEqual(client.reopened_issues, [])

    def test_enforce_keeps_closed_when_release_pr_merge_commit_promoted_to_main(self):
        fixture = self._base_fixture(
            pull_requests={
                "3951": {
                    "number": 3951,
                    "state": "closed",
                    "merged_at": "2026-12-12T02:00:00Z",
                    "base": {"ref": "release/2026-12-12"},
                    "merge_commit_sha": "promotedsha99",
                }
            },
            compare_statuses={"promotedsha99": "identical"},
            timeline_pages=[
                [
                    {
                        "event": "cross-referenced",
                        "source": {
                            "issue": {
                                "number": 3951,
                                "state": "closed",
                                "pull_request": {
                                    "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/3951",
                                    "merged_at": "2026-12-12T02:00:00Z",
                                },
                            }
                        },
                    },
                    {
                        "id": 777015,
                        "event": "closed",
                        "created_at": "2026-12-12T02:00:05Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "VERIFIED")
        self.assertEqual(result.enforcement_action, "ENFORCE_EVIDENCE_OK")
        self.assertEqual(
            result.evidence_status,
            "EVIDENCE_PR_PROMOTED_TO_MAIN:#3951:promotedsha9",
        )
        self.assertEqual(client.reopened_issues, [])

    def test_enforce_reopens_when_cross_referenced_pr_is_closed_but_unmerged(self):
        fixture = self._base_fixture(
            timeline_pages=[
                [
                    {
                        "event": "cross-referenced",
                        "source": {
                            "issue": {
                                "number": 3960,
                                "state": "closed",
                                "pull_request": {
                                    "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/3960",
                                    "merged_at": None,
                                },
                            }
                        },
                    },
                    {
                        "id": 777016,
                        "event": "closed",
                        "created_at": "2026-12-12T02:10:00Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "ENFORCED_REOPENED")
        self.assertEqual(result.enforcement_action, "REOPENED_MISSING_EVIDENCE")
        self.assertEqual(result.evidence_status, "PR_NOT_MERGED:#3960")
        self.assertEqual(client.reopened_issues, [2692])

    def test_enforce_reopens_when_cross_repo_pr_snippet_collides_with_local_pr_number(
        self,
    ):
        for url_field, url_value in (
            ("url", "https://api.github.com/repos/other-org/other-repo/pulls/3950"),
            ("html_url", "https://github.com/other-org/other-repo/pull/3950"),
        ):
            with self.subTest(url_field=url_field):
                fixture = self._base_fixture(
                    pull_requests={
                        "3950": {
                            "number": 3950,
                            "state": "closed",
                            "merged_at": "2026-12-12T02:00:00Z",
                            "base": {"ref": "main"},
                            "merge_commit_sha": "mainsha12345",
                        }
                    },
                    timeline_pages=[
                        [
                            {
                                "event": "cross-referenced",
                                "source": {
                                    "issue": {
                                        "number": 3950,
                                        "state": "closed",
                                        "pull_request": {
                                            url_field: url_value,
                                            "merged_at": "2026-12-12T02:00:00Z",
                                        },
                                    }
                                },
                            },
                            {
                                "id": 777016,
                                "event": "closed",
                                "created_at": "2026-12-12T02:00:05Z",
                                "actor": {"id": 42},
                            },
                        ]
                    ],
                )
                client = FixtureClient(fixture)
                result = audit_issue(
                    client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
                )
                self.assertEqual(result.verdict, "ENFORCED_REOPENED")
                self.assertEqual(result.enforcement_action, "REOPENED_MISSING_EVIDENCE")
                self.assertEqual(result.evidence_status, "MISSING_CLOSURE_EVIDENCE")
                self.assertEqual(client.reopened_issues, [2692])

    def test_github_client_compare_commit_to_main_and_not_found(self):
        client = GitHubClient(token="test-token")
        with patch.object(client, "_request", return_value=({"status": "ahead"}, None)) as req:
            self.assertEqual(
                client.compare_commit_to_main("oahcom/AiMemoryBrainArchitecture", "abc123"),
                "ahead",
            )
        self.assertEqual(
            req.call_args.args[0],
            "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/compare/abc123...main",
        )

        with patch.object(
            client,
            "_request",
            side_effect=PermanentAuditError("GitHub API HTTP 404: Not Found"),
        ):
            self.assertEqual(
                client.compare_commit_to_main("oahcom/AiMemoryBrainArchitecture", "missing000"),
                "not_found",
            )

    def test_enforce_keeps_closed_when_waiver_label_present(self):
        fixture = self._base_fixture()
        fixture["issue"]["labels"] = [{"name": "closure-waived"}]
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "VERIFIED")
        self.assertEqual(result.enforcement_action, "ENFORCE_WAIVED")
        self.assertEqual(client.reopened_issues, [])

    def test_enforce_is_idempotent_for_same_generation(self):
        fixture = self._base_fixture(
            comments=[
                {"id": 100, "body": "<!-- aimba-closure-audit:gen=777001 -->"}
            ]
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "VERIFIED")
        self.assertEqual(result.enforcement_action, "SKIPPED_ALREADY_ENFORCED")
        self.assertEqual(client.reopened_issues, [])
        self.assertEqual(len(client.comments), 1)

    def test_enforce_aborts_when_stale_before_write(self):
        fixture = self._base_fixture(
            pre_write_issue={
                "number": 2692,
                "state": "open",
                "closed_at": None,
            }
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "STALE_GENERATION")
        self.assertTrue(result.stale_generation)
        self.assertEqual(client.reopened_issues, [])
        self.assertEqual(client.comments, [])

    def test_enforce_rolls_back_marker_comment_when_reopen_fails(self):
        fixture = self._base_fixture(simulate_error={"reopen": "http_503"})
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "RETRYABLE_FAILURE")
        self.assertEqual(client.reopened_issues, [])
        self.assertEqual(len(client.deleted_comment_ids), 1)
        self.assertEqual(client.comments, [])


if __name__ == "__main__":
    unittest.main()
