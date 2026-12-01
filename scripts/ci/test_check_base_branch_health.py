#!/usr/bin/env python3
"""Offline unit tests for the base branch health gate."""

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from unittest.mock import patch

import check_base_branch_health as health


BASE_SHA = "ada32fbb74a113f61e650b9b4dd8dbc87afd7968"
TODAY = "2026-12-01"


def make_run(
    name: str = "Example check",
    status: str = "completed",
    conclusion: str | None = "success",
    completed_at: str | None = "2026-12-01T06:00:21Z",
) -> dict:
    return {
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "completed_at": completed_at,
    }


def make_payload(runs: list[dict]) -> dict:
    return {
        "total_count": len(runs),
        "check_runs": runs,
    }


class BaseBranchHealthTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.allowlist = os.path.join(
            self.tempdir.name,
            "allowlist.yaml",
        )

    def write_allowlist(self, content: str) -> None:
        with open(self.allowlist, "w", encoding="utf-8") as handle:
            handle.write(content)

    def empty_allowlist(self) -> None:
        self.write_allowlist("entries: []\n")

    def entry(
        self,
        context: str = "Example check",
        expires_on: str = "2026-12-01",
    ) -> str:
        return (
            "entries:\n"
            f'  - context: "{context}"\n'
            '    reason: "Tracked repayment; PR #1970"\n'
            '    work_item_id: "AID-2026-514"\n'
            f'    expires_on: "{expires_on}"\n'
        )

    def payload_file(self, payload: object) -> str:
        path = os.path.join(
            self.tempdir.name,
            "check-runs.json",
        )
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle)
        return path

    def invoke(
        self,
        runs: list[dict] | None = None,
        payload: object | None = None,
        extra: list[str] | None = None,
        fetcher=None,
    ) -> tuple[int, str]:
        args = [
            "--base-sha",
            BASE_SHA,
            "--allowlist",
            self.allowlist,
            "--today",
            TODAY,
        ]

        if payload is not None:
            args.extend([
                "--check-runs-file",
                self.payload_file(payload),
            ])
        elif runs is not None:
            args.extend([
                "--check-runs-file",
                self.payload_file(make_payload(runs)),
            ])
        elif extra:
            args.extend(extra)

        output = io.StringIO()

        with (
            patch.object(
                health,
                "HTTP_FETCHER",
                fetcher,
            ),
            contextlib.redirect_stdout(output),
        ):
            code = health.main(args)

        return code, output.getvalue()

    def test_complete_red_returns_violation_one(self) -> None:
        self.empty_allowlist()

        code, output = self.invoke([
            make_run(conclusion="failure"),
        ])

        self.assertEqual(code, 1)
        self.assertEqual(
            output,
            "UNHEALTHY_BASE failure Example check "
            "2026-12-01T06:00:21Z\n"
            f"BASE_BRANCH_HEALTH VIOLATION 1 {BASE_SHA}\n",
        )
        self.assertNotIn("INCOMPLETE", output)
        self.assertNotIn("PASS", output)

    def test_http_403_rate_limit_returns_incomplete_two(self) -> None:
        self.empty_allowlist()

        def fetcher(url, headers, context, timeout):
            return 403, b"API rate limit exceeded"

        code, output = self.invoke(fetcher=fetcher)

        self.assertEqual(code, 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "API_RATE_LIMIT HTTP_403\n",
        )

    def test_connection_failure_returns_incomplete_two(self) -> None:
        self.empty_allowlist()

        def fetcher(url, headers, context, timeout):
            raise ConnectionError("connection refused")

        code, output = self.invoke(fetcher=fetcher)

        self.assertEqual(code, 2)
        self.assertIn(
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "API_CONNECTION_ERROR",
            output,
        )
        self.assertNotIn("VIOLATION", output)
        self.assertNotIn("PASS", output)

    def test_unparsable_api_response_returns_incomplete_two(self) -> None:
        self.empty_allowlist()

        def fetcher(url, headers, context, timeout):
            return 200, b"{not-json"

        code, output = self.invoke(fetcher=fetcher)

        self.assertEqual(code, 2)
        self.assertTrue(
            output.startswith(
                "BASE_BRANCH_HEALTH INCOMPLETE API_UNPARSEABLE"
            )
        )

    def test_empty_api_result_returns_incomplete_two(self) -> None:
        self.empty_allowlist()

        def fetcher(url, headers, context, timeout):
            return 200, b'{"total_count":0,"check_runs":[]}'

        code, output = self.invoke(fetcher=fetcher)

        self.assertEqual(code, 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "CHECK_RUNS_EMPTY total_count=0\n",
        )

    def test_truncated_api_result_returns_incomplete_two(self) -> None:
        self.empty_allowlist()

        def fetcher(url, headers, context, timeout):
            return 200, (
                b'{"total_count":2,"check_runs":['
                b'{"name":"One","status":"completed",'
                b'"conclusion":"success"}]}'
            )

        code, output = self.invoke(fetcher=fetcher)

        self.assertEqual(code, 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "CHECK_RUNS_TRUNCATED total_count=2_returned=1\n",
        )
        self.assertNotIn("PASS", output)
        self.assertNotIn("VIOLATION", output)

    def test_restored_quota_but_still_truncated_returns_two(self) -> None:
        self.empty_allowlist()
        calls = []

        def fetcher(url, headers, context, timeout):
            calls.append(url)
            return 200, (
                b'{"total_count":3,"check_runs":['
                b'{"name":"One","status":"completed",'
                b'"conclusion":"success"},'
                b'{"name":"Two","status":"completed",'
                b'"conclusion":"success"}]}'
            )

        code, output = self.invoke(fetcher=fetcher)

        self.assertEqual(code, 2)
        self.assertEqual(len(calls), 1)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "CHECK_RUNS_TRUNCATED total_count=3_returned=2\n",
        )

    def test_complete_green_returns_pass_zero(self) -> None:
        self.empty_allowlist()

        code, output = self.invoke([
            make_run(),
            make_run("Another check"),
        ])

        self.assertEqual(code, 0)
        self.assertEqual(
            output,
            f"BASE_BRANCH_HEALTH PASS 0 {BASE_SHA}\n",
        )

    def test_unexpired_exemption_returns_pass_zero(self) -> None:
        self.write_allowlist(self.entry(expires_on=TODAY))

        code, output = self.invoke([
            make_run(conclusion="failure"),
        ])

        self.assertEqual(code, 0)
        self.assertEqual(
            output,
            "UNHEALTHY_BASE failure Example check "
            "2026-12-01T06:00:21Z\n"
            "EXEMPTED_BASE Example check 2026-12-01\n"
            f"BASE_BRANCH_HEALTH PASS 0 {BASE_SHA}\n",
        )

    def test_expired_exemption_returns_violation_one(self) -> None:
        self.write_allowlist(
            self.entry(expires_on="2026-11-30")
        )

        code, output = self.invoke([
            make_run(conclusion="failure"),
        ])

        self.assertEqual(code, 1)
        self.assertIn(
            "EXPIRED_BASE_HEALTH_EXEMPTION "
            "Example check 2026-11-30\n",
            output,
        )
        self.assertTrue(
            output.endswith(
                f"BASE_BRANCH_HEALTH VIOLATION 1 {BASE_SHA}\n"
            )
        )

    def test_stale_exemption_returns_violation_one(self) -> None:
        self.write_allowlist(
            self.entry(context="No longer red")
        )

        code, output = self.invoke([
            make_run(),
        ])

        self.assertEqual(code, 1)
        self.assertEqual(
            output,
            "STALE_BASE_HEALTH_EXEMPTION "
            "No longer red 2026-12-01\n"
            f"BASE_BRANCH_HEALTH VIOLATION 1 {BASE_SHA}\n",
        )

    def test_self_context_and_pending_runs_are_not_red_evidence(
        self,
    ) -> None:
        self.empty_allowlist()

        code, output = self.invoke([
            make_run(
                name="Base branch health",
                status="in_progress",
                conclusion=None,
                completed_at=None,
            ),
            make_run(
                name="Repository hygiene (hard gate)",
                status="queued",
                conclusion=None,
                completed_at=None,
            ),
            make_run(name="Completed healthy check"),
        ])

        self.assertEqual(code, 0)
        self.assertEqual(
            output,
            f"BASE_BRANCH_HEALTH PASS 0 {BASE_SHA}\n",
        )

    def test_no_completed_nonself_runs_returns_incomplete(
        self,
    ) -> None:
        self.empty_allowlist()

        code, output = self.invoke([
            make_run(
                name="Base branch health",
                status="in_progress",
                conclusion=None,
            ),
            make_run(
                name="Pending check",
                status="queued",
                conclusion=None,
            ),
        ])

        self.assertEqual(code, 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "NO_COMPLETED_BASE_RUNS\n",
        )

    def test_missing_total_count_returns_incomplete(self) -> None:
        self.empty_allowlist()

        code, output = self.invoke(
            payload={
                "check_runs": [make_run()],
            },
        )

        self.assertEqual(code, 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "CHECK_RUNS_INVALID total_count_missing_or_invalid\n",
        )

    def test_non_list_check_runs_returns_incomplete(self) -> None:
        self.empty_allowlist()

        code, output = self.invoke(
            payload={
                "total_count": 1,
                "check_runs": {},
            },
        )

        self.assertEqual(code, 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "CHECK_RUNS_INVALID check_runs_must_be_list\n",
        )

    def test_bare_list_offline_payload_returns_incomplete(self) -> None:
        self.empty_allowlist()

        code, output = self.invoke(
            payload=[make_run()],
        )

        self.assertEqual(code, 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "CHECK_RUNS_INVALID payload_must_be_object\n",
        )

    def test_http_401_returns_incomplete(self) -> None:
        self.empty_allowlist()

        def fetcher(url, headers, context, timeout):
            return 401, b"Unauthorized"

        code, output = self.invoke(fetcher=fetcher)

        self.assertEqual(code, 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "API_HTTP_ERROR HTTP_401\n",
        )

    def test_invalid_allowlist_returns_incomplete(self) -> None:
        self.write_allowlist(
            'entries:\n'
            '  - context: "Example check"\n'
            '    work_item_id: "AID-2026-514"\n'
            '    expires_on: "2026-12-01"\n'
        )

        code, output = self.invoke([
            make_run(),
        ])

        self.assertEqual(code, 2)
        self.assertTrue(
            output.startswith(
                "BASE_BRANCH_HEALTH INCOMPLETE ALLOWLIST_INVALID"
            )
        )
        self.assertNotIn("PASS", output)
        self.assertNotIn("VIOLATION", output)


if __name__ == "__main__":
    unittest.main()
