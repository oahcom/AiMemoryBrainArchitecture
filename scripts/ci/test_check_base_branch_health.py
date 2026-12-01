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


class BaseBranchHealthTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.allowlist = os.path.join(self.tempdir.name, "allowlist.yaml")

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
            '    reason: "Tracked repayment"\n'
            '    work_item_id: "AID-2026-514"\n'
            f'    expires_on: "{expires_on}"\n'
        )

    def payload_file(self, payload: object) -> str:
        path = os.path.join(self.tempdir.name, "check-runs.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle)
        return path

    def invoke(
        self,
        runs: list[dict] | None = None,
        extra: list[str] | None = None,
        fetcher=None,
        sleep=None,
    ) -> tuple[int, str]:
        args = [
            "--base-sha",
            BASE_SHA,
            "--allowlist",
            self.allowlist,
            "--today",
            TODAY,
        ]

        if runs is not None:
            args.extend([
                "--check-runs-file",
                self.payload_file({
                    "total_count": len(runs),
                    "check_runs": runs,
                }),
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
            patch.object(
                health,
                "SLEEP",
                sleep or (lambda _: None),
            ),
            contextlib.redirect_stdout(output),
        ):
            code = health.main(args)

        return code, output.getvalue()

    def test_all_green_passes(self) -> None:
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

    def test_failure_is_unhealthy(self) -> None:
        self.empty_allowlist()
        run = make_run(conclusion="failure")
        code, output = self.invoke([run])

        self.assertEqual(code, 1)
        self.assertEqual(
            output,
            "UNHEALTHY_BASE failure Example check "
            "2026-12-01T06:00:21Z\n"
            f"BASE_BRANCH_HEALTH VIOLATION 1 {BASE_SHA}\n",
        )

    def test_self_context_does_not_participate_in_health_evaluation(self) -> None:
        self.empty_allowlist()
        code, output = self.invoke([
            make_run(
                name="Base branch health",
                conclusion="failure",
            ),
            make_run("Another check"),
        ])

        self.assertEqual(code, 0)
        self.assertEqual(
            output,
            f"BASE_BRANCH_HEALTH PASS 0 {BASE_SHA}\n",
        )

    def test_in_progress_is_unhealthy(self) -> None:
        self.empty_allowlist()
        run = make_run(
            status="in_progress",
            conclusion=None,
            completed_at=None,
        )
        code, output = self.invoke([
            run,
            make_run("Completed check"),
        ])

        self.assertEqual(code, 0)
        self.assertEqual(
            output,
            f"BASE_BRANCH_HEALTH PASS 0 {BASE_SHA}\n",
        )

    def test_no_completed_runs_is_incomplete(self) -> None:
        self.empty_allowlist()
        code, output = self.invoke([
            make_run(
                status="in_progress",
                conclusion=None,
                completed_at=None,
            ),
            make_run(
                name="Base branch health",
                status="in_progress",
                conclusion=None,
                completed_at=None,
            ),
        ])

        self.assertEqual(code, 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "no completed non-self check runs are available\n",
        )

    def test_neutral_and_skipped_are_healthy(self) -> None:
        self.empty_allowlist()
        code, output = self.invoke([
            make_run(conclusion="neutral"),
            make_run("Skipped check", conclusion="skipped"),
        ])

        self.assertEqual(code, 0)
        self.assertEqual(
            output,
            f"BASE_BRANCH_HEALTH PASS 0 {BASE_SHA}\n",
        )

    def test_undeclared_red_with_empty_allowlist(self) -> None:
        self.empty_allowlist()
        code, output = self.invoke([
            make_run(conclusion="failure"),
        ])

        self.assertEqual(code, 1)
        self.assertIn(
            "UNHEALTHY_BASE failure Example check "
            "2026-12-01T06:00:21Z\n",
            output,
        )
        self.assertTrue(
            output.endswith(
                f"BASE_BRANCH_HEALTH VIOLATION 1 {BASE_SHA}\n"
            )
        )

    def test_unexpired_exemption_is_inclusive(self) -> None:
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

    def test_expired_exemption_is_a_violation(self) -> None:
        self.write_allowlist(self.entry(expires_on="2026-11-30"))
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

    def test_stale_exemption_is_a_violation(self) -> None:
        self.write_allowlist(self.entry(context="No longer red"))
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

    def test_missing_required_field_and_bad_date_are_incomplete(self) -> None:
        self.write_allowlist(
            'entries:\n'
            '  - context: "Example check"\n'
            '    work_item_id: "AID-2026-514"\n'
            '    expires_on: "2026-12-01"\n'
        )
        code, output = self.invoke([
            make_run(conclusion="failure"),
        ])

        self.assertEqual(code, 2)
        self.assertIn("BASE_BRANCH_HEALTH INCOMPLETE", output)
        self.assertTrue(output.endswith("\n"))

        self.write_allowlist(
            self.entry(expires_on="2026/12/01")
        )
        code, output = self.invoke([
            make_run(conclusion="failure"),
        ])

        self.assertEqual(code, 2)
        self.assertIn(
            "BASE_BRANCH_HEALTH INCOMPLETE",
            output,
        )
        self.assertNotIn("BASE_BRANCH_HEALTH VIOLATION", output)

    def test_http_401_is_incomplete(self) -> None:
        self.empty_allowlist()

        def fetcher(url, headers, context, timeout):
            return 401, b"Unauthorized"

        code, output = self.invoke(
            fetcher=fetcher,
        )

        self.assertEqual(code, 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "GitHub API returned HTTP 401\n",
        )

    def test_rate_limit_retries_with_expected_backoff(self) -> None:
        self.empty_allowlist()
        calls = []
        sleeps = []

        def fetcher(url, headers, context, timeout):
            calls.append(url)
            return 403, b"API rate limit exceeded"

        def sleep(seconds):
            sleeps.append(seconds)

        code, output = self.invoke(
            fetcher=fetcher,
            sleep=sleep,
        )

        self.assertEqual(code, 2)
        self.assertEqual(len(calls), 4)
        self.assertEqual(sleeps, [5, 15, 45])
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "GitHub API rate limit exceeded after retries\n",
        )

    def test_check_runs_file_without_check_runs_is_incomplete(self) -> None:
        self.empty_allowlist()
        path = self.payload_file({"total_count": 0})

        code, output = self.invoke(
            extra=[
                "--check-runs-file",
                path,
                "--offline",
            ],
        )

        self.assertEqual(code, 2)
        self.assertIn(
            "BASE_BRANCH_HEALTH INCOMPLETE",
            output,
        )
        self.assertNotIn("BASE_BRANCH_HEALTH PASS", output)

    def test_missing_base_sha_is_incomplete(self) -> None:
        self.empty_allowlist()

        with (
            patch.dict(os.environ, {}, clear=True),
            patch.object(health, "HTTP_FETCHER", None),
        ):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = health.main([
                    "--allowlist",
                    self.allowlist,
                    "--offline",
                ])

        self.assertEqual(code, 2)
        self.assertEqual(
            output.getvalue(),
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "base SHA could not be resolved\n",
        )


if __name__ == "__main__":
    unittest.main()
