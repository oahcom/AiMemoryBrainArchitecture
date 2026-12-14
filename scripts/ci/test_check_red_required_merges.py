
from __future__ import annotations

import base64
import datetime as dt
import http.client
import json
import os
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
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


def inventory(
    contexts: list[str],
    start: str = "2026-11-01T00:00:00Z",
    end: str | None = None,
) -> detector.RequiredContextInventory:
    return detector.RequiredContextInventory(
        effective_from=detector.parse_timestamp(start),
        effective_until=(
            None if end is None else detector.parse_timestamp(end)
        ),
        contexts=tuple(contexts),
    )


def encoded_contents(payload: object, *, kind: str = "file") -> dict:
    raw = json.dumps(payload).encode("utf-8")
    return {
        "type": kind,
        "encoding": "base64",
        "content": base64.b64encode(raw).decode("ascii"),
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

    def test_parse_preserves_output_summary_marker(self):
        summary = "AI-GATE-INPUT-SHA256: " + "a" * 64
        run = detector.CheckRun.from_api(
            api_run(10, name="Session Evidence", output_summary=summary)
        )
        self.assertEqual(run.output_summary, summary)
        self.assertEqual(detector.input_identity(run), "a" * 64)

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
        duplicate_summary = (
            "AI-GATE-INPUT-SHA256: " + self.INPUT_A + "\n"
            "AI-GATE-INPUT-SHA256: " + self.INPUT_B + "\n"
        )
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

    def test_success_supersedes_failure_for_same_verified_input(self):
        marker = "AI-GATE-INPUT-SHA256: " + self.INPUT_A
        runs = [
            api_run(10, name="Session Evidence", conclusion="failure",
                    output_summary=marker),
            api_run(11, name="Session Evidence", conclusion="success",
                    output_summary=marker),
        ]
        events = self.collect(runs, contexts=["Session Evidence"])
        self.assertEqual(len(events), 1)
        self.assertTrue(events[0].same_verified_input)

    def test_success_does_not_supersede_failure_for_different_input(self):
        runs = [
            api_run(10, name="Session Evidence", conclusion="failure",
                    output_summary="AI-GATE-INPUT-SHA256: " + self.INPUT_A),
            api_run(11, name="Session Evidence", conclusion="success",
                    output_summary="AI-GATE-INPUT-SHA256: " + self.INPUT_B),
        ]
        events = self.collect(runs, contexts=["Session Evidence"])
        self.assertEqual(len(events), 1)
        self.assertFalse(events[0].same_verified_input)

    def test_historical_runs_without_input_marker_do_not_supersede(self):
        runs = [
            api_run(10, name="Session Evidence", conclusion="failure"),
            api_run(11, name="Session Evidence", conclusion="success"),
        ]
        events = self.collect(runs, contexts=["Session Evidence"])
        self.assertEqual(len(events), 1)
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
            side_effect=[
                rate_limited(),
                rate_limited(),
                rate_limited(),
                Response(),
            ],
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

    def test_required_contexts_404_returns_none(self):
        api = detector.GitHubAPI("token")
        error = urllib.error.HTTPError(
            "https://api.github.com/test",
            404,
            "Not Found",
            {},
            None,
        )
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=error,
        ):
            self.assertIsNone(
                api.request(
                    "https://api.github.com/test",
                    allow_not_found=True,
                )
            )

    def test_required_contexts_403_rate_limit_is_incomplete(self):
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

        with mock.patch(
            "urllib.request.urlopen",
            side_effect=[rate_limited()] * 4,
        ), mock.patch("check_red_required_merges.time.sleep"):
            with self.assertRaises(detector.Incomplete):
                api.request(
                    "https://api.github.com/test",
                    allow_not_found=True,
                )

    def test_required_contexts_5xx_is_incomplete(self):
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
        ), mock.patch("check_red_required_merges.time.sleep"):
            with self.assertRaises(detector.Incomplete):
                api.request(
                    "https://api.github.com/test",
                    allow_not_found=True,
                )

    def test_inventory_non_base64_is_incomplete(self):
        api = detector.GitHubAPI("token")
        api.request = mock.Mock(
            return_value={
                "type": "file",
                "encoding": "utf-8",
                "content": "{}",
            }
        )
        with self.assertRaises(detector.Incomplete):
            api.required_contexts_at("inventory.json", MERGE_SHA)

    def test_inventory_non_utf8_is_incomplete(self):
        api = detector.GitHubAPI("token")
        api.request = mock.Mock(
            return_value={
                "type": "file",
                "encoding": "base64",
                "content": base64.b64encode(b"\xff").decode("ascii"),
            }
        )
        with self.assertRaises(detector.Incomplete):
            api.required_contexts_at("inventory.json", MERGE_SHA)

    def test_inventory_non_json_is_incomplete(self):
        api = detector.GitHubAPI("token")
        api.request = mock.Mock(
            return_value={
                "type": "file",
                "encoding": "base64",
                "content": base64.b64encode(b"not-json").decode("ascii"),
            }
        )
        with self.assertRaises(detector.Incomplete):
            api.required_contexts_at("inventory.json", MERGE_SHA)

    def test_inventory_non_file_type_is_incomplete(self):
        api = detector.GitHubAPI("token")
        api.request = mock.Mock(
            return_value={
                "type": "dir",
                "encoding": "base64",
                "content": "",
            }
        )
        with self.assertRaises(detector.Incomplete):
            api.required_contexts_at("inventory.json", MERGE_SHA)

    def test_custom_inventory_path_is_url_encoded_and_forwarded(self):
        api = detector.GitHubAPI("token")
        path = "config dir/required #contexts.json"
        api.request = mock.Mock(return_value=encoded_contents({
            "contexts": ["context-one"],
        }))

        result = api.required_contexts_at(path, MERGE_SHA)

        self.assertEqual(len(result), 1)
        requested_url = api.request.call_args.args[0]
        parsed = urllib.parse.urlparse(requested_url)
        self.assertIn(
            "/contents/config%20dir/required%20%23contexts.json",
            parsed.path,
        )
        self.assertEqual(
            urllib.parse.parse_qs(parsed.query)["ref"],
            [MERGE_SHA],
        )
        self.assertTrue(api.request.call_args.kwargs["allow_not_found"])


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
        self.addCleanup(
            lambda: os.path.exists(handle.name) and os.unlink(handle.name)
        )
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

    def test_merge_before_all_inventories_is_incomplete(self):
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
        with self.assertRaises(detector.Incomplete):
            detector.required_contexts_for_merge(inventories, merged_at)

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

    def test_parser_preserves_each_inventory_interval_without_union(self):
        payload = {
            "schema_version": "1",
            "inventories": [
                {
                    "effective_from": "2026-11-01T00:00:00Z",
                    "effective_until": "2026-11-15T00:00:00Z",
                    "contexts": ["first", "shared"],
                },
                {
                    "effective_from": "2026-11-15T00:00:00Z",
                    "effective_until": None,
                    "contexts": ["second", "shared"],
                },
            ],
        }
        parsed = detector._parse_inventory_payload(payload)
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0].contexts, ("first", "shared"))
        self.assertEqual(parsed[1].contexts, ("second", "shared"))
        self.assertEqual(
            detector.isoformat_z(parsed[0].effective_from),
            "2026-11-01T00:00:00Z",
        )
        self.assertEqual(
            detector.isoformat_z(parsed[0].effective_until),
            "2026-11-15T00:00:00Z",
        )

    def test_inventory_interval_with_no_match_is_incomplete(self):
        inventories = (
            inventory(["old"], "2026-11-01T00:00:00Z",
                      "2026-11-10T00:00:00Z"),
        )
        with self.assertRaises(detector.Incomplete):
            detector.required_contexts_for_merge(
                inventories,
                detector.parse_timestamp("2026-11-20T00:00:00Z"),
            )

    def test_inventory_interval_with_multiple_matches_is_incomplete(self):
        inventories = (
            inventory(["one"], "2026-11-01T00:00:00Z"),
            inventory(["two"], "2026-11-10T00:00:00Z"),
        )
        with self.assertRaises(detector.Incomplete):
            detector.required_contexts_for_merge(
                inventories,
                detector.parse_timestamp("2026-11-20T00:00:00Z"),
            )

    def test_contents_api_returns_complete_interval_tuple(self):
        api = detector.GitHubAPI("token")
        api.request = mock.Mock(
            return_value=encoded_contents({
                "schema_version": "1",
                "inventories": [
                    {
                        "effective_from": "2026-11-01T00:00:00Z",
                        "effective_until": "2026-11-15T00:00:00Z",
                        "contexts": ["first"],
                    },
                    {
                        "effective_from": "2026-11-15T00:00:00Z",
                        "effective_until": None,
                        "contexts": ["second"],
                    },
                ],
            })
        )
        result = api.required_contexts_at("inventory.json", MERGE_SHA)
        self.assertIsInstance(result, tuple)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0].contexts, ("first",))
        self.assertEqual(result[1].contexts, ("second",))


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

    def test_main_caches_inventory_once_per_merge_sha(self):
        second = dict(
            pull(),
            number=1620,
            head={"sha": "b" * 40},
        )
        api_instance = mock.Mock()
        api_instance.filtered_out_of_window = 0
        api_instance.merged_pull_requests.return_value = [pull(), second]
        api_instance.required_contexts_at.return_value = (
            inventory(["required"]),
        )
        api_instance.check_runs_for_head.return_value = [
            api_run(1, name="required", conclusion="success")
        ]

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            delete=False,
        ) as baseline_file:
            baseline_path = baseline_file.name

        self.addCleanup(
            lambda: os.path.exists(baseline_path) and os.unlink(baseline_path)
        )

        with mock.patch.object(
            detector,
            "GitHubAPI",
            return_value=api_instance,
        ), mock.patch.dict(os.environ, {"GITHUB_TOKEN": "token"}), mock.patch(
            "sys.stdout"
        ):
            result = detector.main([
                "--baseline", baseline_path,
                "--since", "2026-11-01T00:00:00Z",
                "--until", "2026-12-01T00:00:00Z",
            ])

        self.assertEqual(result, 0)
        api_instance.required_contexts_at.assert_called_once_with(
            detector.DEFAULT_REQUIRED_CONTEXTS,
            MERGE_SHA,
        )
        self.assertEqual(api_instance.check_runs_for_head.call_count, 2)

    def test_main_404_is_unrecorded_and_does_not_skip_other_prs(self):
        second = dict(
            pull(),
            number=1621,
            merge_commit_sha="c" * 40,
            head={"sha": "d" * 40},
            merged_at="2026-11-29T07:00:00Z",
        )
        api_instance = mock.Mock()
        api_instance.filtered_out_of_window = 0
        api_instance.merged_pull_requests.return_value = [pull(), second]
        api_instance.required_contexts_at.side_effect = [
            None,
            (inventory(["required"]),),
        ]
        api_instance.check_runs_for_head.return_value = [
            api_run(2, name="required", conclusion="failure")
        ]

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            delete=False,
        ) as baseline_file:
            baseline_path = baseline_file.name

        self.addCleanup(
            lambda: os.path.exists(baseline_path) and os.unlink(baseline_path)
        )

        output = __import__("io").StringIO()
        with mock.patch.object(
            detector,
            "GitHubAPI",
            return_value=api_instance,
        ), mock.patch.dict(os.environ, {"GITHUB_TOKEN": "token"}), mock.patch(
            "sys.stdout", output
        ):
            result = detector.main([
                "--baseline", baseline_path,
                "--since", "2026-11-01T00:00:00Z",
                "--until", "2026-12-01T00:00:00Z",
            ])

        self.assertEqual(result, 1)
        self.assertIn("REQUIRED_CONTEXT_INVENTORY unrecorded", output.getvalue())
        self.assertIn("required failure", output.getvalue())
        self.assertEqual(api_instance.required_contexts_at.call_count, 2)
        self.assertEqual(api_instance.check_runs_for_head.call_count, 1)

    def test_main_uses_19_and_22_context_intervals_for_their_own_merges(self):
        old_pull = dict(
            pull(),
            number=1701,
            merge_commit_sha="1" * 40,
            merged_at="2026-11-30T12:00:00Z",
        )
        new_pull = dict(
            pull(),
            number=1702,
            merge_commit_sha="2" * 40,
            head={"sha": "3" * 40},
            merged_at="2026-12-01T03:00:00Z",
        )
        old_contexts = [f"old-{index}" for index in range(18)]
        old_contexts.append("required common")
        new_contexts = list(old_contexts) + ["Merge group coverage", "new-22"]
        self.assertEqual(len(old_contexts), 19)
        self.assertEqual(len(new_contexts), 21)

        # The inventory sizes are deliberately asserted as 19 and 22 below;
        # add a second new context to the later snapshot.
        new_contexts.append("new-22-extra")
        self.assertEqual(len(new_contexts), 22)

        api_instance = mock.Mock()
        api_instance.filtered_out_of_window = 0
        api_instance.merged_pull_requests.return_value = [old_pull, new_pull]
        api_instance.required_contexts_at.side_effect = [
            (inventory(old_contexts),),
            (inventory(new_contexts),),
        ]
        api_instance.check_runs_for_head.return_value = [
            api_run(10, name="required common", conclusion="success")
        ]

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            delete=False,
        ) as baseline_file:
            baseline_path = baseline_file.name

        self.addCleanup(
            lambda: os.path.exists(baseline_path) and os.unlink(baseline_path)
        )

        output = __import__("io").StringIO()
        with mock.patch.object(
            detector,
            "GitHubAPI",
            return_value=api_instance,
        ), mock.patch.dict(os.environ, {"GITHUB_TOKEN": "token"}), mock.patch(
            "sys.stdout", output
        ):
            result = detector.main([
                "--baseline", baseline_path,
                "--since", "2026-11-01T00:00:00Z",
                "--until", "2026-12-02T00:00:00Z",
            ])

        rendered = output.getvalue()
        # MISSING is observational only and does not contribute to the ratchet.
        self.assertEqual(result, 0)
        self.assertNotIn(
            f"RED_REQUIRED_MERGE {old_pull['merge_commit_sha']} "
            "Merge group coverage",
            rendered,
        )
        self.assertIn(
            f"RED_REQUIRED_MERGE {new_pull['merge_commit_sha']} "
            "Merge group coverage MISSING",
            rendered,
        )


class ConcurrencyCacheAndRetryTests(unittest.TestCase):
    def test_required_contexts_at_caches_by_repo_path_and_merge_sha(self):
        api = detector.GitHubAPI("token", "oahcom/AiMemoryBrainArchitecture")
        encoded = base64.b64encode(
            json.dumps({"contexts": ["audit"]}).encode("utf-8")
        ).decode("ascii")
        payload = {"type": "file", "encoding": "base64", "content": encoded}
        with mock.patch.object(
            api, "request", return_value=payload
        ) as mock_req:
            first = api.required_contexts_at(
                "scripts/ci/config/main-required-contexts.json", MERGE_SHA
            )
            second = api.required_contexts_at(
                "scripts/ci/config/main-required-contexts.json", MERGE_SHA
            )

        self.assertEqual(first, second)
        self.assertEqual(mock_req.call_count, 1)

    def test_request_retries_429_honoring_retry_after(self):
        api = detector.GitHubAPI("token", "oahcom/AiMemoryBrainArchitecture")
        err_429 = urllib.error.HTTPError(
            "https://api.github.com/example",
            429,
            "Too Many Requests",
            {"Retry-After": "2"},
            None,
        )
        ok = mock.MagicMock()
        ok.__enter__.return_value.read.return_value = b'{"ok": true}'

        with mock.patch.object(
            detector.urllib.request, "urlopen", side_effect=[err_429, ok]
        ), mock.patch.object(detector.time, "sleep") as sleep:
            result = api.request("https://api.github.com/example")

        self.assertEqual(result, {"ok": True})
        sleep.assert_called_once_with(2.0)

    def test_merged_pull_requests_fetches_details_concurrently_in_order(self):
        api = detector.GitHubAPI(
            "token", "oahcom/AiMemoryBrainArchitecture", max_workers=4
        )
        search_items = [{"number": 10}, {"number": 11}, {"number": 12}]
        details = {
            10: {
                "number": 10,
                "merge_commit_sha": "1" * 40,
                "head": {"sha": "a" * 40},
                "merged_at": "2026-11-29T06:00:00Z",
            },
            11: {
                "number": 11,
                "merge_commit_sha": "2" * 40,
                "head": {"sha": "b" * 40},
                "merged_at": "2026-11-29T07:00:00Z",
            },
            12: {
                "number": 12,
                "merge_commit_sha": "3" * 40,
                "head": {"sha": "c" * 40},
                "merged_at": "2026-11-29T08:00:00Z",
            },
        }
        with mock.patch.object(
            api, "paginated", return_value=search_items
        ), mock.patch.object(
            api,
            "_fetch_pull_detail",
            side_effect=lambda number: details[number],
        ):
            pulls = api.merged_pull_requests(
                dt.datetime(2026, 11, 29, 0, 0, tzinfo=dt.timezone.utc),
                dt.datetime(2026, 11, 30, 0, 0, tzinfo=dt.timezone.utc),
                limit=10,
            )

        self.assertEqual([p["number"] for p in pulls], [10, 11, 12])

    def test_request_fails_fast_when_primary_rate_limit_reset_exceeds_max_delay(
        self,
    ):
        api = detector.GitHubAPI("token", "oahcom/AiMemoryBrainArchitecture")
        far_reset = str(int(time.time()) + 3600)
        err_403 = urllib.error.HTTPError(
            "https://api.github.com/example",
            403,
            "Forbidden",
            {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": far_reset},
            None,
        )
        with mock.patch.object(
            detector.urllib.request, "urlopen", side_effect=[err_403]
        ) as urlopen, mock.patch.object(detector.time, "sleep") as sleep:
            with self.assertRaises(detector.Incomplete) as ctx:
                api.request("https://api.github.com/example")

        self.assertEqual(urlopen.call_count, 1)
        sleep.assert_not_called()
        self.assertIn("exceeds cap", str(ctx.exception))

    def test_shared_rate_limit_gate_delays_other_workers_before_request(self):
        api = detector.GitHubAPI("token", "oahcom/AiMemoryBrainArchitecture")
        events: list[str] = []
        ok = mock.MagicMock()
        ok.__enter__.return_value.read.return_value = b'{"ok": true}'

        def fake_sleep(seconds: float) -> None:
            events.append(f"sleep:{seconds > 0}")

        def fake_urlopen(req, timeout=None):
            events.append("urlopen")
            return ok

        api._record_rate_limit_backoff(5.0)
        with mock.patch.object(
            detector.time, "sleep", side_effect=fake_sleep
        ), mock.patch.object(
            detector.urllib.request, "urlopen", side_effect=fake_urlopen
        ):
            result = api.request("https://api.github.com/example")

        self.assertEqual(result, {"ok": True})
        self.assertEqual(events, ["sleep:True", "urlopen"])

    def test_short_retry_after_does_not_bypass_longer_shared_rate_limit_gate(
        self,
    ):
        api = detector.GitHubAPI("token", "oahcom/AiMemoryBrainArchitecture")
        clock = [1000.0]
        sleeps: list[float] = []
        request_times: list[float] = []
        ok = mock.MagicMock()
        ok.__enter__.return_value.read.return_value = b'{"ok": true}'

        def fake_monotonic() -> float:
            return clock[0]

        def fake_sleep(seconds: float) -> None:
            sleeps.append(seconds)
            clock[0] += seconds

        def fake_urlopen(req, timeout=None):
            request_times.append(clock[0])
            if len(request_times) == 1:
                # Another worker records a 45s global cooldown while this
                # request is in flight, then this worker receives a shorter
                # Retry-After: 5.
                api._record_rate_limit_backoff(45.0)
                raise urllib.error.HTTPError(
                    "https://api.github.com/example",
                    429,
                    "Too Many Requests",
                    {"Retry-After": "5"},
                    None,
                )
            return ok

        with mock.patch.object(
            detector.time, "monotonic", side_effect=fake_monotonic
        ), mock.patch.object(
            detector.time, "sleep", side_effect=fake_sleep
        ), mock.patch.object(
            detector.urllib.request, "urlopen", side_effect=fake_urlopen
        ):
            result = api.request("https://api.github.com/example")

        self.assertEqual(result, {"ok": True})
        self.assertEqual(sleeps, [45.0])
        self.assertEqual(request_times, [1000.0, 1045.0])

    def test_main_concurrent_stage_cancels_pending_futures_on_incomplete(self):
        pulls = [
            dict(
                pull(),
                number=2000 + idx,
                merge_commit_sha=f"{idx:040x}",
                head={"sha": f"{idx + 100:040x}"},
            )
            for idx in range(6)
        ]
        started = threading.Event()
        release_blocker = threading.Event()
        called: list[str] = []
        called_lock = threading.Lock()

        def fake_required_contexts_at(_path: str, merge_sha: str):
            with called_lock:
                called.append(merge_sha)
            if merge_sha == pulls[0]["merge_commit_sha"]:
                started.set()
                release_blocker.wait(timeout=2.0)
                return (inventory(["required"]),)
            if merge_sha == pulls[1]["merge_commit_sha"]:
                started.wait(timeout=2.0)
                raise detector.Incomplete("simulated rate limit failure")
            return (inventory(["required"]),)

        api_instance = mock.Mock()
        api_instance.max_workers = 2
        api_instance.filtered_out_of_window = 0
        api_instance.merged_pull_requests.return_value = pulls
        api_instance.required_contexts_at.side_effect = fake_required_contexts_at

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            delete=False,
        ) as baseline_file:
            baseline_path = baseline_file.name
        self.addCleanup(
            lambda: os.path.exists(baseline_path) and os.unlink(baseline_path)
        )

        stderr = __import__("io").StringIO()
        try:
            with mock.patch.object(
                detector, "GitHubAPI", return_value=api_instance
            ), mock.patch.dict(
                os.environ, {"GITHUB_TOKEN": "token"}
            ), mock.patch("sys.stderr", stderr):
                exit_code = detector.main([
                    "--baseline", baseline_path,
                    "--since", "2026-11-01T00:00:00Z",
                    "--until", "2026-12-01T00:00:00Z",
                ])
        finally:
            release_blocker.set()

        self.assertEqual(exit_code, 2)
        self.assertIn("simulated rate limit failure", stderr.getvalue())
        self.assertLess(len(called), len(pulls))
