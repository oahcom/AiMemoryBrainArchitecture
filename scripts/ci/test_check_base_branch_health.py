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
CURRENT_RUN_ID = "142606401273"


def make_run(
    name: str = "Example check",
    status: str = "completed",
    conclusion: str | None = "success",
    completed_at: str | None = "2026-12-01T06:00:21Z",
    details_url: str | None = None,
    run_id: int | None = 1,
) -> dict:
    run = {
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "completed_at": completed_at,
    }
    if run_id is not None:
        run["id"] = run_id
    if details_url is not None:
        run["details_url"] = details_url
    return run


def api_response(runs: list[dict]) -> tuple[int, bytes]:
    return 200, json.dumps({
        "total_count": len(runs),
        "check_runs": runs,
    }).encode("utf-8")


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
        expires_on: str = TODAY,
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
        run_id: str | None = None,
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
        environment = {}
        if run_id is not None:
            environment["GITHUB_RUN_ID"] = run_id

        with (
            patch.dict(os.environ, environment, clear=False),
            patch.object(health, "HTTP_FETCHER", fetcher),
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

    def test_in_progress_is_incomplete_not_unhealthy(self) -> None:
        self.empty_allowlist()
        run = make_run(
            status="in_progress",
            conclusion=None,
            completed_at=None,
        )
        code, output = self.invoke([run])

        self.assertEqual(code, 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "CHECK_RUNS_NOT_COMPLETED offline_pending_status\n",
        )
        self.assertNotIn("UNHEALTHY_BASE", output)
        self.assertNotIn("BASE_BRANCH_HEALTH VIOLATION", output)

    def test_queued_is_incomplete_in_offline_mode(self) -> None:
        self.empty_allowlist()
        run = make_run(
            status="queued",
            conclusion=None,
            completed_at=None,
        )

        code, output = self.invoke([run])

        self.assertEqual(code, 2)
        self.assertIn("INCOMPLETE", output)
        self.assertNotIn("VIOLATION", output)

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
        self.write_allowlist(self.entry())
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
        self.assertIn("BASE_BRANCH_HEALTH INCOMPLETE", output)
        self.assertNotIn("BASE_BRANCH_HEALTH VIOLATION", output)

    def test_http_401_is_incomplete(self) -> None:
        self.empty_allowlist()

        def fetcher(url, headers, context, timeout):
            return 401, b"Unauthorized"

        code, output = self.invoke(fetcher=fetcher)

        self.assertEqual(code, 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "HTTP_STATUS_INVALID 401\n",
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
            "RATE_LIMITED after_retries\n",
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
        self.assertIn("BASE_BRANCH_HEALTH INCOMPLETE", output)
        self.assertNotIn("BASE_BRANCH_HEALTH PASS", output)

    def test_empty_observation_from_api_is_incomplete(self) -> None:
        self.empty_allowlist()

        def fetcher(url, headers, context, timeout):
            return api_response([])

        code, output = self.invoke(fetcher=fetcher)

        self.assertEqual(code, 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "CHECK_RUNS_EMPTY total_count=0\n",
        )

    def test_truncated_observation_is_incomplete(self) -> None:
        self.empty_allowlist()
        path = self.payload_file({
            "total_count": 3,
            "check_runs": [make_run()],
        })

        code, output = self.invoke(
            extra=["--check-runs-file", path, "--offline"],
        )

        self.assertEqual(code, 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "CHECK_RUNS_TRUNCATED total_count=3_returned=1\n",
        )

    def test_payload_without_total_count_is_incomplete(self) -> None:
        self.empty_allowlist()
        path = self.payload_file({"check_runs": [make_run()]})

        code, output = self.invoke(
            extra=["--check-runs-file", path, "--offline"],
        )

        self.assertEqual(code, 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "CHECK_RUNS_INVALID total_count_missing_or_invalid\n",
        )

    def test_unparseable_payload_is_incomplete(self) -> None:
        self.empty_allowlist()
        path = os.path.join(self.tempdir.name, "broken.json")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write('{"check_runs": [')

        code, output = self.invoke(
            extra=["--check-runs-file", path, "--offline"],
        )

        self.assertEqual(code, 2)
        self.assertTrue(output.startswith(
            "BASE_BRANCH_HEALTH INCOMPLETE CHECK_RUNS_UNPARSEABLE "
        ))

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
            "BASE_SHA_UNRESOLVED\n",
        )

    def test_own_run_is_excluded_by_exact_run_id(self) -> None:
        self.empty_allowlist()

        own_run = make_run(
            name="Base branch health",
            conclusion="failure",
            details_url=(
                "https://github.com/oahcom/AiMemoryBrainArchitecture/"
                "actions/runs/142606401273/job/123456"
            ),
        )

        other_run = make_run(
            name="Other check",
            conclusion="failure",
            details_url=(
                "https://github.com/oahcom/AiMemoryBrainArchitecture/"
                "actions/runs/999999/job/123456"
            ),
        )

        code, output = self.invoke(
            [own_run, other_run],
            run_id=CURRENT_RUN_ID,
        )

        self.assertEqual(code, 1)
        self.assertNotIn("Base branch health", output)
        self.assertIn("UNHEALTHY_BASE failure Other check", output)
        self.assertTrue(output.endswith(
            f"BASE_BRANCH_HEALTH VIOLATION 1 {BASE_SHA}\n"
        ))

    def test_own_run_exclusion_does_not_use_name_matching(self) -> None:
        self.empty_allowlist()

        same_name_other_run = make_run(
            name="Base branch health",
            conclusion="failure",
            details_url=(
                "https://github.com/oahcom/AiMemoryBrainArchitecture/"
                "actions/runs/999999/job/123456"
            ),
        )

        code, output = self.invoke(
            [same_name_other_run],
            run_id=CURRENT_RUN_ID,
        )

        self.assertEqual(code, 1)
        self.assertIn("UNHEALTHY_BASE failure Base branch health", output)

    def test_own_run_exclusion_requires_exact_run_id(self) -> None:
        self.empty_allowlist()

        prefix_collision = make_run(
            conclusion="failure",
            details_url=(
                "https://github.com/oahcom/AiMemoryBrainArchitecture/"
                "actions/runs/1426064012730/job/123456"
            ),
        )

        code, output = self.invoke(
            [prefix_collision],
            run_id=CURRENT_RUN_ID,
        )

        self.assertEqual(code, 1)
        self.assertIn("UNHEALTHY_BASE failure Example check", output)

    def test_queued_run_is_polled_until_completed(self) -> None:
        self.empty_allowlist()
        calls = []
        sleeps = []

        queued = make_run(
            status="queued",
            conclusion=None,
            completed_at=None,
        )
        completed = make_run(conclusion="success")

        responses = [
            [queued],
            [completed],
        ]

        def fetcher(url, headers, context, timeout):
            calls.append(url)
            return api_response(responses.pop(0))

        def sleep(seconds):
            sleeps.append(seconds)

        code, output = self.invoke(
            fetcher=fetcher,
            sleep=sleep,
        )

        self.assertEqual(code, 0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(sleeps, [15])
        self.assertEqual(
            output,
            f"BASE_BRANCH_HEALTH PASS 0 {BASE_SHA}\n",
        )

    def test_polled_completed_failure_is_a_violation(self) -> None:
        self.empty_allowlist()

        queued = make_run(
            status="in_progress",
            conclusion=None,
            completed_at=None,
        )
        completed = make_run(conclusion="failure")
        responses = [[queued], [completed]]
        sleeps = []

        def fetcher(url, headers, context, timeout):
            return api_response(responses.pop(0))

        code, output = self.invoke(
            fetcher=fetcher,
            sleep=sleeps.append,
        )

        self.assertEqual(code, 1)
        self.assertEqual(sleeps, [15])
        self.assertIn("UNHEALTHY_BASE failure Example check", output)
        self.assertIn("BASE_BRANCH_HEALTH VIOLATION 1", output)

    def test_wait_timeout_returns_incomplete(self) -> None:
        self.empty_allowlist()
        calls = []
        sleeps = []

        pending = make_run(
            status="in_progress",
            conclusion=None,
            completed_at=None,
        )

        def fetcher(url, headers, context, timeout):
            calls.append(url)
            return api_response([pending])

        code, output = self.invoke(
            fetcher=fetcher,
            sleep=sleeps.append,
            extra=[
                "--base-sha",
                BASE_SHA,
                "--allowlist",
                self.allowlist,
                "--today",
                TODAY,
                "--wait-seconds",
                "30",
            ],
        )

        self.assertEqual(code, 2)
        self.assertEqual(len(calls), 3)
        self.assertEqual(sleeps, [15, 15])
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "CHECK_RUNS_NOT_COMPLETED wait_budget_exhausted_30s\n",
        )
        self.assertNotIn("UNHEALTHY_BASE", output)
        self.assertNotIn("VIOLATION", output)

    def test_zero_wait_budget_does_not_sleep_or_repoll(self) -> None:
        self.empty_allowlist()
        calls = []
        sleeps = []

        pending = make_run(
            status="queued",
            conclusion=None,
            completed_at=None,
        )

        def fetcher(url, headers, context, timeout):
            calls.append(url)
            return api_response([pending])

        code, output = self.invoke(
            fetcher=fetcher,
            sleep=sleeps.append,
            extra=[
                "--base-sha",
                BASE_SHA,
                "--allowlist",
                self.allowlist,
                "--today",
                TODAY,
                "--wait-seconds",
                "0",
            ],
        )

        self.assertEqual(code, 2)
        self.assertEqual(len(calls), 1)
        self.assertEqual(sleeps, [])
        self.assertIn("INCOMPLETE", output)
        self.assertNotIn("VIOLATION", output)

    def test_negative_wait_budget_is_incomplete(self) -> None:
        self.empty_allowlist()

        code, output = self.invoke(
            extra=[
                "--base-sha",
                BASE_SHA,
                "--allowlist",
                self.allowlist,
                "--wait-seconds",
                "-1",
            ],
        )

        self.assertEqual(code, 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "WAIT_SECONDS_INVALID negative\n",
        )

    def test_offline_pending_run_never_sleeps(self) -> None:
        self.empty_allowlist()
        sleeps = []

        code, output = self.invoke(
            [
                make_run(
                    status="waiting",
                    conclusion=None,
                    completed_at=None,
                )
            ],
            sleep=sleeps.append,
        )

        self.assertEqual(code, 2)
        self.assertEqual(sleeps, [])
        self.assertIn("INCOMPLETE", output)
        self.assertNotIn("VIOLATION", output)

    def test_self_run_is_excluded_before_offline_evaluation(self) -> None:
        self.empty_allowlist()

        own_run = make_run(
            status="in_progress",
            conclusion=None,
            completed_at=None,
            details_url=(
                "https://github.com/oahcom/AiMemoryBrainArchitecture/"
                "actions/runs/142606401273/job/123456"
            ),
        )

        code, output = self.invoke(
            [own_run],
            run_id=CURRENT_RUN_ID,
        )

        self.assertEqual(code, 0)
        self.assertEqual(
            output,
            f"BASE_BRANCH_HEALTH PASS 0 {BASE_SHA}\n",
        )

    def test_paginated_check_runs_across_multiple_pages_passes(self) -> None:
        self.empty_allowlist()
        calls = []
        page_one = [make_run(f"Check {i}", run_id=i + 1) for i in range(100)]
        page_two = [
            make_run(f"Check {i}", run_id=i + 1) for i in range(100, 125)
        ]

        def fetcher(url, headers, context, timeout):
            calls.append(url)
            if url.endswith("&page=1"):
                return 200, json.dumps({
                    "total_count": 125,
                    "check_runs": page_one,
                }).encode("utf-8")
            if url.endswith("&page=2"):
                return 200, json.dumps({
                    "total_count": 125,
                    "check_runs": page_two,
                }).encode("utf-8")
            raise AssertionError(f"unexpected page url: {url}")

        code, output = self.invoke(fetcher=fetcher)

        self.assertEqual(code, 0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(
            output,
            f"BASE_BRANCH_HEALTH PASS 0 {BASE_SHA}\n",
        )

    def test_paginated_check_runs_stops_short_is_incomplete(self) -> None:
        self.empty_allowlist()
        calls = []

        def fetcher(url, headers, context, timeout):
            calls.append(url)
            if url.endswith("&page=1"):
                return 200, json.dumps({
                    "total_count": 125,
                    "check_runs": [
                        make_run(f"Check {i}", run_id=i + 1)
                        for i in range(100)
                    ],
                }).encode("utf-8")
            return 200, json.dumps({
                "total_count": 125,
                "check_runs": [],
            }).encode("utf-8")

        code, output = self.invoke(fetcher=fetcher)

        self.assertEqual(code, 2)
        self.assertEqual(len(calls), 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "CHECK_RUNS_TRUNCATED total_count=125_returned=100\n",
        )

    def test_paginated_check_runs_total_count_drift_is_incomplete(self) -> None:
        self.empty_allowlist()
        calls = []

        def fetcher(url, headers, context, timeout):
            calls.append(url)
            if url.endswith("&page=1"):
                return 200, json.dumps({
                    "total_count": 300,
                    "check_runs": [
                        make_run(f"Check {i}", run_id=i + 1)
                        for i in range(100)
                    ],
                }).encode("utf-8")
            return 200, json.dumps({
                "total_count": 200,
                "check_runs": [
                    make_run(f"Check {i}", run_id=i + 1)
                    for i in range(100, 200)
                ],
            }).encode("utf-8")

        code, output = self.invoke(fetcher=fetcher)

        self.assertEqual(code, 2)
        self.assertEqual(len(calls), 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "CHECK_RUNS_TRUNCATED total_count_changed_300_to_200\n",
        )

    def test_paginated_check_runs_duplicate_id_across_pages_is_incomplete(self) -> None:
        self.empty_allowlist()
        calls = []
        page_one = [{**make_run(f"Check {i}"), "id": i + 1} for i in range(100)]
        page_two = [{**make_run(f"Check {i}"), "id": i + 1} for i in range(99, 124)]

        def fetcher(url, headers, context, timeout):
            calls.append(url)
            if url.endswith("&page=1"):
                return 200, json.dumps({
                    "total_count": 125,
                    "check_runs": page_one,
                }).encode("utf-8")
            return 200, json.dumps({
                "total_count": 125,
                "check_runs": page_two,
            }).encode("utf-8")

        code, output = self.invoke(fetcher=fetcher)

        self.assertEqual(code, 2)
        self.assertEqual(len(calls), 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "CHECK_RUNS_TRUNCATED duplicate_check_run_id=100\n",
        )

    def test_paginated_check_runs_missing_id_is_incomplete(self) -> None:
        self.empty_allowlist()
        run_without_id = make_run("Green check", run_id=None)

        def fetcher(url, headers, context, timeout):
            return api_response([run_without_id])

        code, output = self.invoke(fetcher=fetcher)

        self.assertEqual(code, 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "CHECK_RUNS_INVALID check_run_id_missing_or_invalid\n",
        )
        self.assertNotIn("BASE_BRANCH_HEALTH PASS", output)

    def test_paginated_check_runs_invalid_and_bool_ids_are_incomplete(self) -> None:
        self.empty_allowlist()
        invalid_ids = [None, True, False, "123", 0, -5, 1.5, [], {}]

        for bad_id in invalid_ids:
            with self.subTest(bad_id=bad_id):
                bad_run = {**make_run("Green check"), "id": bad_id}

                def fetcher(url, headers, context, timeout, run=bad_run):
                    return api_response([run])

                code, output = self.invoke(fetcher=fetcher)

                self.assertEqual(code, 2)
                self.assertEqual(
                    output,
                    "BASE_BRANCH_HEALTH INCOMPLETE "
                    "CHECK_RUNS_INVALID check_run_id_missing_or_invalid\n",
                )
                self.assertNotIn("BASE_BRANCH_HEALTH PASS", output)

    def test_paginated_check_runs_duplicate_id_within_page_is_incomplete(self) -> None:
        self.empty_allowlist()
        runs = [
            make_run("Check A", run_id=42),
            make_run("Check B", run_id=42),
        ]

        def fetcher(url, headers, context, timeout):
            return api_response(runs)

        code, output = self.invoke(fetcher=fetcher)

        self.assertEqual(code, 2)
        self.assertEqual(
            output,
            "BASE_BRANCH_HEALTH INCOMPLETE "
            "CHECK_RUNS_TRUNCATED duplicate_check_run_id=42\n",
        )
        self.assertNotIn("BASE_BRANCH_HEALTH PASS", output)


class CheckedInAllowlistTests(unittest.TestCase):
    """The checked-in register must never exempt a required context."""

    HERE = os.path.dirname(os.path.abspath(__file__))

    def test_register_never_exempts_a_required_context(self) -> None:
        entries, error = health._load_allowlist(
            os.path.join(self.HERE, "config", "base-health-allowlist.yaml")
        )
        self.assertIsNone(error)

        with open(
            os.path.join(self.HERE, "config", "main-required-contexts.json"),
            encoding="utf-8",
        ) as handle:
            inventory = json.load(handle)

        required = {
            context
            for item in inventory["inventories"]
            for context in item["contexts"]
        }
        contexts = [entry["context"] for entry in entries]

        self.assertEqual(set(contexts) & required, set())
        self.assertEqual(len(contexts), len(set(contexts)))


if __name__ == "__main__":
    unittest.main()
