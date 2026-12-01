from __future__ import annotations

import datetime as dt
import http.client
import json
import os
import tempfile
import unittest
import urllib.error
from unittest import mock

import check_red_required_merges as detector


MERGED_AT = "2026-11-29T06:13:33Z"
COMPLETED_AT = "2026-11-29T06:03:28Z"
HEAD_SHA = "a36ed99939f414cd7e85cdb19799b0f3c2c2c649"
MERGE_SHA = "87e83795dbef99dff98a0d48d6fed28e3a768578"


def api_run(
    run_id: int,
    *,
    name: str = "Work Item manifest schema (read-only baseline)",
    conclusion: str = "success",
    completed_at: str | None = COMPLETED_AT,
    started_at: str | None = "2026-11-29T06:02:58Z",
    status: str = "completed",
    output_summary: str | None = None,
) -> dict:
    return {
        "id": run_id,
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "started_at": started_at,
        "completed_at": completed_at,
        "output": (
            None
            if output_summary is None
            else {"summary": output_summary}
        ),
    }


def pull() -> dict:
    return {
        "number": 1619,
        "merge_commit_sha": MERGE_SHA,
        "head": {"sha": HEAD_SHA},
        "merged_at": MERGED_AT,
    }


class TimestampTests(unittest.TestCase):
    def test_parse_utc_z(self):
        self.assertEqual(
            detector.parse_timestamp("2026-11-29T06:13:33Z").tzinfo,
            dt.timezone.utc,
        )

    def test_parse_offset(self):
        value = detector.parse_timestamp("2026-11-29T14:13:33+08:00")
        self.assertEqual(value, detector.parse_timestamp(MERGED_AT))

    def test_reject_invalid_timestamp(self):
        with self.assertRaises(detector.Incomplete):
            detector.parse_timestamp("not-a-time")

    def test_reject_timestamp_without_timezone(self):
        with self.assertRaises(detector.Incomplete):
            detector.parse_timestamp("2026-11-29T06:13:33")

    def test_format_timestamp_utc(self):
        self.assertEqual(
            detector.isoformat_z(detector.parse_timestamp(MERGED_AT)),
            MERGED_AT,
        )


class CheckRunParsingTests(unittest.TestCase):
    def test_parse_valid_check_run(self):
        run = detector.CheckRun.from_api(api_run(10))
        self.assertEqual(run.run_id, 10)
        self.assertEqual(
            run.name,
            "Work Item manifest schema (read-only baseline)",
        )

    def test_reject_missing_id(self):
        item = api_run(10)
        del item["id"]
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(item)

    def test_reject_non_integer_id(self):
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(api_run("10"))

    def test_reject_non_string_name(self):
        item = api_run(10)
        item["name"] = None
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(item)

    def test_reject_non_string_status(self):
        item = api_run(10)
        item["status"] = None
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(item)

    def test_reject_non_string_conclusion(self):
        item = api_run(10)
        item["conclusion"] = 1
        with self.assertRaises(detector.Incomplete):
            detector.CheckRun.from_api(item)


class LatestRunSelectionTests(unittest.TestCase):
    def setUp(self):
        self.merged_at = detector.parse_timestamp(MERGED_AT)
        self.context = "Work Item manifest schema (read-only baseline)"

    def test_select_single_completed_run(self):
        selected = detector.select_latest_runs(
            [detector.CheckRun.from_api(api_run(1))],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 1)

    def test_ignore_in_progress_run(self):
        selected = detector.select_latest_runs(
            [
                detector.CheckRun.from_api(
                    api_run(1, status="in_progress", conclusion=None)
                )
            ],
            self.merged_at,
        )
        self.assertNotIn(self.context, selected)

    def test_completed_run_without_completed_at_is_incomplete(self):
        with self.assertRaises(detector.Incomplete):
            detector.select_latest_runs(
                [detector.CheckRun.from_api(api_run(1, completed_at=None))],
                self.merged_at,
            )

    def test_ignore_run_completed_after_merge(self):
        selected = detector.select_latest_runs(
            [
                detector.CheckRun.from_api(
                    api_run(1, completed_at="2026-11-29T06:14:00Z")
                )
            ],
            self.merged_at,
        )
        self.assertNotIn(self.context, selected)

    def test_accept_run_completed_exactly_at_merge(self):
        selected = detector.select_latest_runs(
            [detector.CheckRun.from_api(api_run(1, completed_at=MERGED_AT))],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 1)

    def test_choose_latest_completed_timestamp(self):
        older = api_run(1, completed_at="2026-11-29T06:00:00Z")
        newer = api_run(2, completed_at="2026-11-29T06:01:00Z")
        selected = detector.select_latest_runs(
            [
                detector.CheckRun.from_api(older),
                detector.CheckRun.from_api(newer),
            ],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 2)

    def test_same_latest_timestamp_same_conclusion_chooses_highest_id(self):
        lower_id = detector.CheckRun.from_api(api_run(141248808570))
        higher_id = detector.CheckRun.from_api(api_run(141251583087))
        selected = detector.select_latest_runs(
            [lower_id, higher_id],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 141251583087)
        self.assertEqual(selected[self.context].conclusion, "success")

    def test_same_latest_timestamp_same_conclusion_order_independent(self):
        low = detector.CheckRun.from_api(api_run(100))
        high = detector.CheckRun.from_api(api_run(200))
        first = detector.select_latest_runs([low, high], self.merged_at)
        second = detector.select_latest_runs([high, low], self.merged_at)
        self.assertEqual(first[self.context].run_id, 200)
        self.assertEqual(second[self.context].run_id, 200)

    def test_same_latest_timestamp_different_conclusions_is_incomplete(self):
        success = detector.CheckRun.from_api(
            api_run(100, conclusion="success")
        )
        failure = detector.CheckRun.from_api(
            api_run(200, conclusion="failure")
        )
        with self.assertRaises(detector.Incomplete):
            detector.select_latest_runs([success, failure], self.merged_at)

    def test_different_conclusion_at_older_timestamp_does_not_make_ambiguous(self):
        older_failure = detector.CheckRun.from_api(
            api_run(
                100,
                conclusion="failure",
                completed_at="2026-11-29T06:00:00Z",
            )
        )
        latest_success = detector.CheckRun.from_api(
            api_run(200, conclusion="success", completed_at=COMPLETED_AT)
        )
        selected = detector.select_latest_runs(
            [older_failure, latest_success],
            self.merged_at,
        )
        self.assertEqual(selected[self.context].run_id, 200)
        self.assertEqual(selected[self.context].conclusion, "success")

    def test_completed_run_without_conclusion_is_incomplete(self):
        with self.assertRaises(detector.Incomplete):
            detector.select_latest_runs(
                [detector.CheckRun.from_api(api_run(1, conclusion=None))],
                self.merged_at,
            )

    def test_equal_timestamp_failure_and_success_is_ambiguous(self):
        green = detector.CheckRun.from_api(
            api_run(141248808570, conclusion="success")
        )
        red = detector.CheckRun.from_api(
            api_run(141251583087, conclusion="failure")
        )
        with self.assertRaises(detector.Incomplete):
            detector.select_latest_runs([green, red], self.merged_at)


class FindingTests(unittest.TestCase):
    def test_pull_fields_use_head_sha_and_merge_sha(self):
        number, merge_sha, head_sha, merged_at = detector._pr_fields(pull())
        self.assertEqual(number, 1619)
        self.assertEqual(merge_sha, MERGE_SHA)
        self.assertEqual(head_sha, HEAD_SHA)
        self.assertEqual(detector.isoformat_z(merged_at), MERGED_AT)

    def test_reject_invalid_merge_sha(self):
        item = pull()
        item["merge_commit_sha"] = "bad"
        with self.assertRaises(detector.Incomplete):
            detector._pr_fields(item)

    def test_reject_invalid_head_sha(self):
        item = pull()
        item["head"]["sha"] = "bad"
        with self.assertRaises(detector.Incomplete):
            detector._pr_fields(item)

    def test_missing_required_context_becomes_missing_finding(self):
        findings = detector.findings_for_pull(
            pull(),
            [],
            ["required context"],
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].conclusion, "MISSING")
        self.assertEqual(findings[0].completed_at, "MISSING")

    def test_successful_context_has_no_finding(self):
        findings = detector.findings_for_pull(
            pull(),
            [api_run(1, name="required context", conclusion="success")],
            ["required context"],
        )
        self.assertEqual(findings, [])

    def test_failed_context_has_finding(self):
        findings = detector.findings_for_pull(
            pull(),
            [api_run(1, name="required context", conclusion="failure")],
            ["required context"],
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].conclusion, "failure")

    def test_post_merge_success_does_not_override_pre_merge_failure(self):
        findings = detector.findings_for_pull(
            pull(),
            [
                api_run(
                    1,
                    name="required context",
                    conclusion="failure",
                    completed_at="2026-11-29T06:00:00Z",
                ),
                api_run(
                    2,
                    name="required context",
                    conclusion="success",
                    completed_at="2026-11-29T06:14:00Z",
                ),
            ],
            ["required context"],
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].conclusion, "failure")

    def test_finding_identity_uses_merge_sha_context_conclusion(self):
        finding = detector.Finding(
            merge_sha=MERGE_SHA,
            head_sha=HEAD_SHA,
            context="required context",
            conclusion="failure",
            completed_at=COMPLETED_AT,
            merged_at=MERGED_AT,
        )
        self.assertEqual(
            finding.as_failure().key.subject,
            (MERGE_SHA, "required context", "failure"),
        )

    def test_render_preserves_context_text(self):
        finding = detector.Finding(
            merge_sha=MERGE_SHA,
            head_sha=HEAD_SHA,
            context="context with spaces",
            conclusion="failure",
            completed_at=COMPLETED_AT,
            merged_at=MERGED_AT,
        )
        self.assertEqual(
            finding.render(),
            f"RED_REQUIRED_MERGE {MERGE_SHA} context with spaces "
            f"failure {COMPLETED_AT} {MERGED_AT}",
        )


class SupersessionTests(unittest.TestCase):
    CONTEXT = "required context"
    INPUT_A = "a" * 64
    INPUT_B = "b" * 64

    def summary(self, identity: str) -> str:
        return f"Gate completed\nAI-GATE-INPUT-SHA256: {identity}\n"

    def collect(self, runs, contexts=None, pull_item=None):
        return detector.supersession_findings_for_pull(
            pull() if pull_item is None else pull_item,
            runs,
            [self.CONTEXT] if contexts is None else contexts,
        )

    def test_failure_then_success_reports_supersession(self):
        events = self.collect(
            [
                api_run(
                    1,
                    name=self.CONTEXT,
                    conclusion="failure",
                    completed_at="2026-11-29T06:00:00Z",
                    output_summary=self.summary(self.INPUT_A),
                ),
                api_run(
                    2,
                    name=self.CONTEXT,
                    conclusion="success",
                    completed_at="2026-11-29T06:01:00Z",
                    output_summary=self.summary(self.INPUT_A),
                ),
            ]
        )
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].earlier_run_id, 1)
        self.assertEqual(events[0].later_run_id, 2)
        self.assertTrue(events[0].same_verified_input)
        self.assertIn("REQUIRED_CONTEXT_SUPERSESSION", events[0].render())

    def test_multiple_failures_each_pair_with_first_later_success(self):
        events = self.collect(
            [
                api_run(
                    1,
                    name=self.CONTEXT,
                    conclusion="failure",
                    completed_at="2026-11-29T06:00:00Z",
                ),
                api_run(
                    2,
                    name=self.CONTEXT,
                    conclusion="failure",
                    completed_at="2026-11-29T06:01:00Z",
                ),
                api_run(
                    3,
                    name=self.CONTEXT,
                    conclusion="success",
                    completed_at="2026-11-29T06:02:00Z",
                ),
                api_run(
                    4,
                    name=self.CONTEXT,
                    conclusion="success",
                    completed_at="2026-11-29T06:03:00Z",
                ),
            ]
        )
        self.assertEqual(
            [(event.earlier_run_id, event.later_run_id) for event in events],
            [(1, 3), (2, 3)],
        )

    def test_success_then_failure_still_produces_red_finding(self):
        runs = [
            api_run(
                1,
                name=self.CONTEXT,
                conclusion="success",
                completed_at="2026-11-29T06:00:00Z",
            ),
            api_run(
                2,
                name=self.CONTEXT,
                conclusion="failure",
                completed_at="2026-11-29T06:01:00Z",
            ),
        ]
        self.assertEqual(self.collect(runs), [])
        findings = detector.findings_for_pull(
            pull(),
            runs,
            [self.CONTEXT],
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].conclusion, "failure")

    def test_repeated_successes_without_failure_create_no_event(self):
        events = self.collect(
            [
                api_run(
                    1,
                    name=self.CONTEXT,
                    conclusion="success",
                    completed_at="2026-11-29T06:00:00Z",
                    output_summary=self.summary(self.INPUT_A),
                ),
                api_run(
                    2,
                    name=self.CONTEXT,
                    conclusion="success",
                    completed_at="2026-11-29T06:01:00Z",
                    output_summary=self.summary(self.INPUT_A),
                ),
            ]
        )
        self.assertEqual(events, [])

    def test_different_input_identity_is_not_verified_satisfaction(self):
        events = self.collect(
            [
                api_run(
                    1,
                    name=self.CONTEXT,
                    conclusion="failure",
                    completed_at="2026-11-29T06:00:00Z",
                    output_summary=self.summary(self.INPUT_A),
                ),
                api_run(
                    2,
                    name=self.CONTEXT,
                    conclusion="success",
                    completed_at="2026-11-29T06:01:00Z",
                    output_summary=self.summary(self.INPUT_B),
                ),
            ]
        )
        self.assertEqual(len(events), 1)
        self.assertFalse(events[0].same_verified_input)
        self.assertNotEqual(
            events[0].earlier_input_identity,
            events[0].later_input_identity,
        )

    def test_missing_conclusion_is_incomplete(self):
        with self.assertRaises(detector.Incomplete):
            self.collect(
                [
                    api_run(
                        1,
                        name=self.CONTEXT,
                        conclusion=None,
                    )
                ]
            )

    def test_missing_completed_at_is_incomplete(self):
        with self.assertRaises(detector.Incomplete):
            self.collect(
                [
                    api_run(
                        1,
                        name=self.CONTEXT,
                        conclusion="failure",
                        completed_at=None,
                    )
                ]
            )

    def test_duplicate_input_identity_markers_are_incomplete(self):
        duplicate_summary = "AI-GATE-INPUT-SHA256: " + self.INPUT_A + "\nAI-GATE-INPUT-SHA256: " + self.INPUT_B + "\n"
        with self.assertRaises(detector.Incomplete):
            self.collect(
                [
                    api_run(
                        1,
                        name=self.CONTEXT,
                        conclusion="failure",
                        completed_at="2026-11-29T06:03:00Z",
                        output_summary=duplicate_summary,
                    ),
                    api_run(
                        2,
                        name=self.CONTEXT,
                        conclusion="success",
                        completed_at="2026-11-29T06:04:00Z",
                        output_summary=self.summary(self.INPUT_A),
                    ),
                ]
            )

    def test_malformed_input_identity_marker_is_incomplete(self):
        with self.assertRaises(detector.Incomplete):
            self.collect(
                [
                    api_run(
                        1,
                        name=self.CONTEXT,
                        conclusion="failure",
                        output_summary="AI-GATE-INPUT-SHA256: invalid",
                    ),
                    api_run(
                        2,
                        name=self.CONTEXT,
                        conclusion="success",
                        completed_at="2026-11-29T06:04:00Z",
                    ),
                ]
            )

    def test_pr_1728_history_has_unavailable_input_identity(self):
        historical_pull = pull()
        historical_pull["merged_at"] = "2026-11-30T06:23:12Z"
        events = detector.supersession_findings_for_pull(
            historical_pull,
            [
                api_run(
                    141669727043,
                    name="GOV-DOC-001 structural checks",
                    conclusion="failure",
                    completed_at="2026-11-30T06:18:58Z",
                ),
                api_run(
                    141670018348,
                    name="GOV-DOC-001 structural checks",
                    conclusion="success",
                    completed_at="2026-11-30T06:19:20Z",
                ),
                api_run(
                    141669727305,
                    name="Session Evidence",
                    conclusion="success",
                    completed_at="2026-11-30T06:18:55Z",
                ),
                api_run(
                    141670036518,
                    name="Session Evidence",
                    conclusion="success",
                    completed_at="2026-11-30T06:19:17Z",
                ),
            ],
            [
                "GOV-DOC-001 structural checks",
                "Session Evidence",
            ],
        )
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].context, "GOV-DOC-001 structural checks")
        self.assertEqual(events[0].earlier_input_identity, "UNAVAILABLE")
        self.assertEqual(events[0].later_input_identity, "UNAVAILABLE")
        self.assertFalse(events[0].same_verified_input)


class PaginationTests(unittest.TestCase):
    def api(self):
        return detector.GitHubAPI("token")

    def test_total_count_is_lower_bound_not_exact_count(self):
        api = self.api()
        api.request = mock.Mock(
            return_value={
                "total_count": 1,
                "check_runs": [api_run(1)],
            }
        )
        result = api.paginated("https://example.test/check-runs")
        self.assertEqual(len(result), 1)

    def test_received_greater_than_total_count_is_allowed(self):
        api = self.api()
        api.request = mock.Mock(
            return_value={
                "total_count": 1,
                "check_runs": [api_run(1), api_run(2)],
            }
        )
        result = api.paginated("https://example.test/check-runs")
        self.assertEqual(len(result), 2)

    def test_received_less_than_total_count_is_incomplete(self):
        api = self.api()
        api.request = mock.Mock(
            return_value={
                "total_count": 3,
                "check_runs": [api_run(1)],
            }
        )
        with self.assertRaises(detector.Incomplete):
            api.paginated("https://example.test/check-runs")

    def test_three_pages_stop_on_short_third_page(self):
        api = self.api()
        pages = [
            {
                "total_count": 2 * detector.PER_PAGE + 1,
                "check_runs": [
                    api_run(index + 1)
                    for index in range(detector.PER_PAGE)
                ],
            },
            {
                "total_count": 2 * detector.PER_PAGE + 1,
                "check_runs": [
                    api_run(detector.PER_PAGE + index + 1)
                    for index in range(detector.PER_PAGE)
                ],
            },
            {
                "total_count": 2 * detector.PER_PAGE + 1,
                "check_runs": [api_run(2 * detector.PER_PAGE + 1)],
            },
        ]
        api.request = mock.Mock(side_effect=pages)
        result = api.paginated("https://example.test/check-runs")
        self.assertEqual(
            [item["id"] for item in result],
            list(range(1, 2 * detector.PER_PAGE + 2)),
        )
        self.assertEqual(api.request.call_count, 3)

    def test_empty_page_terminates_pagination(self):
        api = self.api()
        api.request = mock.Mock(
            side_effect=[
                {"total_count": 0, "check_runs": []},
            ]
        )
        self.assertEqual(
            api.paginated("https://example.test/check-runs"),
            [],
        )

    def test_malformed_collection_is_incomplete(self):
        api = self.api()
        api.request = mock.Mock(return_value={"total_count": 0})
        with self.assertRaises(detector.Incomplete):
            api.paginated("https://example.test/check-runs")

    def test_malformed_total_count_is_incomplete(self):
        api = self.api()
        api.request = mock.Mock(
            return_value={"total_count": "1", "check_runs": []}
        )
        with self.assertRaises(detector.Incomplete):
            api.paginated("https://example.test/check-runs")


class TransportTests(unittest.TestCase):
    def test_incomplete_read_is_wrapped_as_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=http.client.IncompleteRead(b'{"partial":', 10),
        ), mock.patch("check_red_required_merges.time.sleep") as sleep:
            with self.assertRaises(detector.Incomplete) as raised:
                api.request("https://api.github.com/test")
        self.assertIsInstance(raised.exception, detector.Incomplete)
        self.assertEqual(sleep.call_args_list, [mock.call(1), mock.call(2)])

    def test_connection_reset_is_wrapped_as_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=ConnectionResetError("reset"),
        ), mock.patch("check_red_required_merges.time.sleep"):
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

    def test_timeout_is_wrapped_as_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=TimeoutError("timed out"),
        ), mock.patch("check_red_required_merges.time.sleep"):
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

    def test_ssl_error_is_wrapped_as_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=detector.ssl.SSLError("TLS error"),
        ), mock.patch("check_red_required_merges.time.sleep"):
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

    def test_transport_failure_retries_three_times_then_incomplete(self):
        api = detector.GitHubAPI("token")
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=ConnectionResetError("reset"),
        ) as urlopen, mock.patch(
            "check_red_required_merges.time.sleep"
        ) as sleep:
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

        self.assertEqual(urlopen.call_count, 3)
        self.assertEqual(sleep.call_args_list, [mock.call(1), mock.call(2)])

    def test_http_401_is_not_retried(self):
        api = detector.GitHubAPI("token")
        error = urllib.error.HTTPError(
            "https://api.github.com/test",
            401,
            "Unauthorized",
            {},
            None,
        )
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=error,
        ) as urlopen, mock.patch(
            "check_red_required_merges.time.sleep"
        ) as sleep:
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

        self.assertEqual(urlopen.call_count, 1)
        sleep.assert_not_called()

    def test_http_5xx_is_retried_three_times(self):
        api = detector.GitHubAPI("token")

        def server_error():
            return urllib.error.HTTPError(
                "https://api.github.com/test",
                503,
                "Service Unavailable",
                {},
                None,
            )

        with mock.patch(
            "urllib.request.urlopen",
            side_effect=[server_error(), server_error(), server_error()],
        ) as urlopen, mock.patch(
            "check_red_required_merges.time.sleep"
        ) as sleep:
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

        self.assertEqual(urlopen.call_count, 3)
        self.assertEqual(sleep.call_args_list, [mock.call(1), mock.call(2)])

    def test_http_403_rate_limit_retries_three_times_then_succeeds(self):
        api = detector.GitHubAPI("token")

        def rate_limited():
            return urllib.error.HTTPError(
                "https://api.github.com/test",
                403,
                "Forbidden",
                {},
                __import__("io").BytesIO(
                    b'{"message":"API rate limit exceeded"}'
                ),
            )

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return b'{"ok": true}'

        with mock.patch(
            "urllib.request.urlopen",
            side_effect=[rate_limited(), rate_limited(), rate_limited(), Response()],
        ) as urlopen, mock.patch(
            "check_red_required_merges.time.sleep"
        ) as sleep:
            self.assertEqual(
                api.request("https://api.github.com/test"),
                {"ok": True},
            )

        self.assertEqual(urlopen.call_count, 4)
        self.assertEqual(
            sleep.call_args_list,
            [mock.call(5), mock.call(15), mock.call(45)],
        )

    def test_http_403_without_rate_limit_is_not_retried(self):
        api = detector.GitHubAPI("token")
        error = urllib.error.HTTPError(
            "https://api.github.com/test",
            403,
            "Forbidden",
            {},
            __import__("io").BytesIO(b'{"message":"Resource not accessible"}'),
        )
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=error,
        ) as urlopen, mock.patch(
            "check_red_required_merges.time.sleep"
        ) as sleep:
            with self.assertRaises(detector.Incomplete):
                api.request("https://api.github.com/test")

        self.assertEqual(urlopen.call_count, 1)
        sleep.assert_not_called()


class CliTests(unittest.TestCase):
    def test_repo_alias_and_workflow_cli_arguments_are_accepted(self):
        args = detector.build_parser().parse_args(
            [
                "--repo",
                "oahcom/AiMemoryBrainArchitecture",
                "--since",
                "2026-11-28T00:00:00Z",
                "--limit",
                "200",
                "--baseline",
                "scripts/ci/baselines/red-required-merges.txt",
                "--format",
                "text",
            ]
        )
        self.assertEqual(args.repository, "oahcom/AiMemoryBrainArchitecture")
        self.assertEqual(args.since, "2026-11-28T00:00:00Z")
        self.assertEqual(args.limit, 200)
        self.assertEqual(args.format, "text")

    def test_repository_alias_is_accepted(self):
        args = detector.build_parser().parse_args(
            ["--repository", "example/project"]
        )
        self.assertEqual(args.repository, "example/project")

    def test_cli_defaults_match_workflow_contract(self):
        args = detector.build_parser().parse_args([])
        self.assertEqual(args.repository, detector.DEFAULT_REPOSITORY)
        self.assertEqual(args.limit, 200)
        self.assertEqual(args.baseline, detector.DEFAULT_BASELINE)
        self.assertEqual(
            args.required_contexts,
            detector.DEFAULT_REQUIRED_CONTEXTS,
        )
        self.assertEqual(args.format, "text")
        self.assertEqual(args.token_env, "GITHUB_TOKEN")

    def test_limit_must_be_at_least_one(self):
        with self.assertRaises(SystemExit) as raised:
            detector.build_parser().parse_args(["--limit", "0"])
        self.assertEqual(raised.exception.code, 2)

    def test_limit_must_be_an_integer(self):
        with self.assertRaises(SystemExit) as raised:
            detector.build_parser().parse_args(["--limit", "many"])
        self.assertEqual(raised.exception.code, 2)

    def test_since_takes_precedence_over_days(self):
        args = detector.build_parser().parse_args(
            ["--since", "2026-11-28T00:00:00Z", "--days", "2"]
        )
        until = detector.parse_timestamp("2026-11-29T00:00:00Z")
        since = (
            detector.parse_timestamp(args.since)
            if args.since
            else until - dt.timedelta(days=args.days)
        )
        self.assertEqual(
            since,
            detector.parse_timestamp("2026-11-28T00:00:00Z"),
        )

    def test_format_schema_is_accepted(self):
        args = detector.build_parser().parse_args(["--format", "schema"])
        self.assertEqual(args.format, "schema")


class RequiredContextInventoryTests(unittest.TestCase):
    def write_inventory(self, payload):
        handle = tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            suffix=".json",
            delete=False,
        )
        with handle:
            json.dump(payload, handle)
        self.addCleanup(lambda: os.path.exists(handle.name) and os.unlink(handle.name))
        return handle.name

    def load(self, payload):
        return detector._required_contexts(self.write_inventory(payload))

    def test_effective_dated_inventory_is_selected_for_merge_timestamp(self):
        inventories = self.load(
            {
                "schema_version": "1",
                "inventories": [
                    {
                        "effective_from": "2026-11-28T00:00:00Z",
                        "effective_until": "2026-12-01T00:00:00Z",
                        "contexts": ["context-current"],
                    }
                ],
            }
        )
        selected = detector.required_contexts_for_merge(
            inventories,
            detector.parse_timestamp("2026-11-29T06:13:33Z"),
        )
        self.assertEqual(selected, ("context-current",))

    def test_non_overlapping_intervals_select_second_inventory(self):
        inventories = self.load(
            {
                "schema_version": "1",
                "inventories": [
                    {
                        "effective_from": "2026-11-01T00:00:00Z",
                        "effective_until": "2026-11-15T00:00:00Z",
                        "contexts": ["context-first"],
                    },
                    {
                        "effective_from": "2026-11-15T00:00:00Z",
                        "effective_until": "2026-12-01T00:00:00Z",
                        "contexts": ["context-second"],
                    },
                ],
            }
        )
        selected = detector.required_contexts_for_merge(
            inventories,
            detector.parse_timestamp("2026-11-20T00:00:00Z"),
        )
        self.assertEqual(selected, ("context-second",))

    def test_merge_before_all_inventories_marks_union_missing(self):
        inventories = self.load(
            {
                "schema_version": "1",
                "inventories": [
                    {
                        "effective_from": "2026-11-28T00:00:00Z",
                        "effective_until": None,
                        "contexts": ["context-new", "context-shared"],
                    },
                    {
                        "effective_from": "2026-12-01T00:00:00Z",
                        "effective_until": None,
                        "contexts": ["context-future", "context-shared"],
                    },
                ],
            }
        )
        merged_at = detector.parse_timestamp("2026-11-01T00:00:00Z")
        selected = detector.required_contexts_for_merge(inventories, merged_at)
        self.assertEqual(
            selected,
            ("context-new", "context-shared", "context-future"),
        )

        findings = detector.findings_for_pull(pull(), [], selected)
        self.assertEqual(
            [finding.context for finding in findings],
            ["context-new", "context-shared", "context-future"],
        )
        self.assertTrue(
            all(finding.conclusion == "MISSING" for finding in findings)
        )

    def test_null_effective_until_is_open_ended(self):
        inventories = self.load(
            {
                "schema_version": "1",
                "inventories": [
                    {
                        "effective_from": "2026-11-28T00:00:00Z",
                        "effective_until": None,
                        "contexts": ["open-ended-context"],
                    }
                ],
            }
        )
        selected = detector.required_contexts_for_merge(
            inventories,
            detector.parse_timestamp("2030-01-01T00:00:00Z"),
        )
        self.assertEqual(selected, ("open-ended-context",))

    def test_overlapping_intervals_are_incomplete(self):
        inventories = self.load(
            {
                "schema_version": "1",
                "inventories": [
                    {
                        "effective_from": "2026-11-01T00:00:00Z",
                        "effective_until": "2026-12-01T00:00:00Z",
                        "contexts": ["context-first"],
                    },
                    {
                        "effective_from": "2026-11-15T00:00:00Z",
                        "effective_until": None,
                        "contexts": ["context-second"],
                    },
                ],
            }
        )
        with self.assertRaises(detector.Incomplete):
            detector.required_contexts_for_merge(
                inventories,
                detector.parse_timestamp("2026-11-20T00:00:00Z"),
            )

    def test_legacy_flat_contexts_inventory_remains_compatible(self):
        inventories = self.load(
            {
                "contexts": ["legacy-one", "legacy-two"],
            }
        )
        selected = detector.required_contexts_for_merge(
            inventories,
            detector.parse_timestamp("2026-11-29T00:00:00Z"),
        )
        self.assertEqual(selected, ("legacy-one", "legacy-two"))

    def test_duplicate_contexts_are_incomplete(self):
        with self.assertRaises(detector.Incomplete):
            self.load(
                {
                    "schema_version": "1",
                    "inventories": [
                        {
                            "effective_from": "2026-11-01T00:00:00Z",
                            "effective_until": None,
                            "contexts": ["duplicate", "duplicate"],
                        }
                    ],
                }
            )

    def test_empty_contexts_are_incomplete(self):
        with self.assertRaises(detector.Incomplete):
            self.load(
                {
                    "schema_version": "1",
                    "inventories": [
                        {
                            "effective_from": "2026-11-01T00:00:00Z",
                            "effective_until": None,
                            "contexts": [],
                        }
                    ],
                }
            )


class WindowAndRatchetTests(unittest.TestCase):
    def test_out_of_window_pull_is_filtered_and_counted(self):
        api = detector.GitHubAPI("token")
        api.paginated = mock.Mock(return_value=[{"number": 1}, {"number": 2}])
        inside = pull()
        outside = dict(pull(), number=2, merged_at="2026-11-24T21:09:15Z")
        api.request = mock.Mock(side_effect=[inside, outside])

        since = detector.parse_timestamp("2026-11-29T06:00:00Z")
        until = detector.parse_timestamp("2026-11-29T07:00:00Z")
        result = api.merged_pull_requests(since, until)

        self.assertEqual(result, [inside])
        self.assertEqual(api.filtered_out_of_window, 1)

    def test_missing_baseline_failure_does_not_create_new_ratchet_item(self):
        missing = detector.Finding(
            merge_sha=MERGE_SHA,
            head_sha=HEAD_SHA,
            context="context absent",
            conclusion="MISSING",
            completed_at="MISSING",
            merged_at=MERGED_AT,
        )
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            delete=False,
        ) as handle:
            handle.write(missing.render() + "\n")
            path = handle.name
        self.addCleanup(lambda: os.path.exists(path) and os.unlink(path))

        baseline = detector.load_baseline(path)
        self.assertEqual(len(baseline), 1)
        red_baseline = [
            failure
            for failure in baseline
            if failure.key.subject[2] != "MISSING"
        ]
        new = detector.compare_failure_sets(
            red_baseline,
            [],
        )
        self.assertEqual(new, [])


class MainRequiredContextHistoryTests(unittest.TestCase):
    FIRST_BOUNDARY = "2026-11-30T19:03:29Z"
    SECOND_BOUNDARY = "2026-12-01T05:25:23Z"

    COVERAGE_CONTEXT = "Merge group coverage"
    PAYLOAD_CONTEXT = "Merge group payload dependencies"

    def load_main_inventory(self):
        path = os.path.join(
            os.path.dirname(__file__),
            "config",
            "main-required-contexts.json",
        )
        return detector._required_contexts(path)

    def test_main_inventory_has_three_contiguous_intervals(self):
        inventories = self.load_main_inventory()

        self.assertEqual(len(inventories), 3)

        self.assertEqual(
            inventories[0].effective_until,
            inventories[1].effective_from,
        )
        self.assertEqual(
            inventories[1].effective_until,
            inventories[2].effective_from,
        )

        for inventory in inventories:
            self.assertEqual(
                inventory.effective_from.tzinfo,
                dt.timezone.utc,
            )
            if inventory.effective_until is not None:
                self.assertEqual(
                    inventory.effective_until.tzinfo,
                    dt.timezone.utc,
                )

    def test_main_inventory_has_exact_transition_boundaries(self):
        inventories = self.load_main_inventory()

        self.assertEqual(
            detector.isoformat_z(inventories[0].effective_until),
            self.FIRST_BOUNDARY,
        )
        self.assertEqual(
            detector.isoformat_z(inventories[1].effective_from),
            self.FIRST_BOUNDARY,
        )
        self.assertEqual(
            detector.isoformat_z(inventories[1].effective_until),
            self.SECOND_BOUNDARY,
        )
        self.assertEqual(
            detector.isoformat_z(inventories[2].effective_from),
            self.SECOND_BOUNDARY,
        )
        self.assertIsNone(inventories[2].effective_until)

    def test_main_inventory_has_19_22_and_23_contexts(self):
        inventories = self.load_main_inventory()

        self.assertEqual(
            [len(item.contexts) for item in inventories],
            [19, 22, 23],
        )

    def test_historical_merges_select_the_19_context_inventory(self):
        inventories = self.load_main_inventory()

        historical_merges = [
            "2026-11-30T16:31:22Z",
            "2026-11-30T16:36:30Z",
            "2026-11-30T17:35:00Z",
        ]

        for timestamp in historical_merges:
            with self.subTest(merged_at=timestamp):
                contexts = detector.required_contexts_for_merge(
                    inventories,
                    detector.parse_timestamp(timestamp),
                )

                self.assertEqual(len(contexts), 19)
                self.assertNotIn(self.COVERAGE_CONTEXT, contexts)
                self.assertNotIn(self.PAYLOAD_CONTEXT, contexts)

    def test_first_boundary_is_half_open(self):
        inventories = self.load_main_inventory()

        immediately_before = detector.required_contexts_for_merge(
            inventories,
            detector.parse_timestamp("2026-11-30T19:03:28Z"),
        )
        exactly_at_boundary = detector.required_contexts_for_merge(
            inventories,
            detector.parse_timestamp(self.FIRST_BOUNDARY),
        )

        self.assertEqual(len(immediately_before), 19)
        self.assertNotIn(self.COVERAGE_CONTEXT, immediately_before)

        self.assertEqual(len(exactly_at_boundary), 22)
        self.assertIn(self.COVERAGE_CONTEXT, exactly_at_boundary)
        self.assertNotIn(self.PAYLOAD_CONTEXT, exactly_at_boundary)

    def test_coverage_is_required_during_the_22_context_period(self):
        inventories = self.load_main_inventory()

        contexts = detector.required_contexts_for_merge(
            inventories,
            detector.parse_timestamp("2026-11-30T20:52:23Z"),
        )

        self.assertEqual(len(contexts), 22)
        self.assertIn(self.COVERAGE_CONTEXT, contexts)
        self.assertNotIn(self.PAYLOAD_CONTEXT, contexts)

    def test_second_boundary_is_half_open(self):
        inventories = self.load_main_inventory()

        immediately_before = detector.required_contexts_for_merge(
            inventories,
            detector.parse_timestamp("2026-12-01T05:25:22Z"),
        )
        exactly_at_boundary = detector.required_contexts_for_merge(
            inventories,
            detector.parse_timestamp(self.SECOND_BOUNDARY),
        )

        self.assertEqual(len(immediately_before), 22)
        self.assertNotIn(self.PAYLOAD_CONTEXT, immediately_before)

        self.assertEqual(len(exactly_at_boundary), 23)
        self.assertIn(self.COVERAGE_CONTEXT, exactly_at_boundary)
        self.assertIn(self.PAYLOAD_CONTEXT, exactly_at_boundary)

    def test_current_inventory_remains_open_ended(self):
        inventories = self.load_main_inventory()

        contexts = detector.required_contexts_for_merge(
            inventories,
            detector.parse_timestamp("2030-01-01T00:00:00Z"),
        )

        self.assertEqual(len(contexts), 23)
        self.assertIn(self.COVERAGE_CONTEXT, contexts)
        self.assertIn(self.PAYLOAD_CONTEXT, contexts)

    def test_historical_coverage_failure_is_not_a_required_context_finding(self):
        inventories = self.load_main_inventory()

        for merged_at in (
            "2026-11-30T16:31:22Z",
            "2026-11-30T16:36:30Z",
            "2026-11-30T17:35:00Z",
        ):
            with self.subTest(merged_at=merged_at):
                contexts = detector.required_contexts_for_merge(
                    inventories,
                    detector.parse_timestamp(merged_at),
                )

                findings = detector.findings_for_pull(
                    dict(pull(), merged_at=merged_at),
                    [
                        api_run(
                            100,
                            name=self.COVERAGE_CONTEXT,
                            conclusion="failure",
                            completed_at="2026-11-30T16:30:00Z",
                        )
                    ],
                    contexts,
                )

                self.assertFalse(
                    any(
                        finding.context == self.COVERAGE_CONTEXT
                        for finding in findings
                    )
                )


if __name__ == "__main__":
    unittest.main()
