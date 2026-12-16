#!/usr/bin/env python3
"""Tests for bounded-window closed-Issue pagination and scheduled reconciliation enforcement."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import yaml

from check_issue_closure_audit import (
    DEFAULT_MAX_ISSUES,
    GitHubClient,
    MAX_ISSUE_LIST_PAGES,
    RetryableAuditError,
    main,
)

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "ci" / "check_issue_closure_audit.py"
WORKFLOW = ROOT / ".github" / "workflows" / "issue-closure-audit.yml"


class IssueClosureReconcileTestCase(unittest.TestCase):
    def test_closed_issue_list_paginates_beyond_default_max_issues_with_since(self):
        client = GitHubClient(token="test-token")
        page1 = [
            {"number": 1000 + i, "state": "closed", "closed_at": "2026-12-11T06:00:00Z"}
            for i in range(100)
        ]
        page2 = [
            {"number": 2000 + i, "state": "closed", "closed_at": "2026-12-11T06:00:00Z"}
            for i in range(50)
        ]
        responses = [
            (
                page1,
                '<https://api.github.com/repos/o/r/issues?state=closed&per_page=100&page=2>; rel="next"',
            ),
            (page2, None),
        ]

        with patch.object(client, "_request", side_effect=responses) as request:
            issues = client.list_closed_issues(
                "owner/repo",
                150,
                since="2026-12-11T00:00:00Z",
            )

        self.assertEqual(len(issues), 150)
        self.assertGreater(len(issues), DEFAULT_MAX_ISSUES)
        self.assertEqual(request.call_count, 2)
        self.assertIn("since=2026-12-11T00%3A00%3A00Z", request.call_args_list[0].args[0])

    def test_closed_issue_list_follows_rel_next_even_when_page_shorter_than_per_page(self):
        client = GitHubClient(token="test-token")
        # Page 1 has fewer items than per_page (100) yet carries Link rel="next".
        page1 = [
            {"number": 1100 + i, "state": "closed", "closed_at": "2026-12-11T06:00:00Z"}
            for i in range(40)
        ]
        page2 = [
            {"number": 2100 + i, "state": "closed", "closed_at": "2026-12-11T06:00:00Z"}
            for i in range(25)
        ]
        responses = [
            (
                page1,
                '<https://api.github.com/repos/o/r/issues?state=closed&per_page=100&page=2>; rel="next"',
            ),
            (page2, None),
        ]

        with patch.object(client, "_request", side_effect=responses) as request:
            issues = client.list_closed_issues(
                "owner/repo",
                150,
                since="2026-12-11T00:00:00Z",
            )

        self.assertEqual(len(issues), 65)
        self.assertEqual(request.call_count, 2)
        self.assertEqual(
            [item["number"] for item in issues],
            [1100 + i for i in range(40)] + [2100 + i for i in range(25)],
        )

    def test_workflow_schedule_reconcile_enforces_with_bounded_window(self):
        data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        triggers = data.get("on", data.get(True))
        self.assertEqual(triggers["schedule"], [{"cron": "23 3 * * *"}])
        self.assertNotIn("concurrency", data)
        self.assertEqual(
            data["jobs"]["audit"]["concurrency"]["group"],
            "${{ github.workflow }}-enforcement",
        )
        self.assertIs(
            data["jobs"]["audit"]["concurrency"]["cancel-in-progress"],
            False,
        )
        self.assertEqual(
            data["jobs"]["unit-tests"]["concurrency"]["group"],
            "${{ github.workflow }}-unit-tests-${{ github.event.pull_request.number || github.ref }}",
        )
        self.assertIs(
            data["jobs"]["unit-tests"]["concurrency"]["cancel-in-progress"],
            True,
        )
        source = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn('elif [[ "$EVENT_NAME" == "schedule" ]]; then', source)
        self.assertIn("--reconcile-closed", source)
        self.assertIn("--enforce", source)
        self.assertIn("--since-hours 48", source)
        self.assertIn("--max-issues 1000", source)

    def test_bounded_since_window_fails_closed_when_max_issues_exceeded(self):
        client = GitHubClient(token="test-token")
        page1 = [
            {"number": 1000 + i, "state": "closed", "closed_at": "2026-12-11T06:00:00Z"}
            for i in range(100)
        ]
        page2 = [
            {"number": 2000 + i, "state": "closed", "closed_at": "2026-12-11T06:00:00Z"}
            for i in range(51)
        ]
        responses = [
            (
                page1,
                '<https://api.github.com/repos/o/r/issues?state=closed&per_page=100&page=2>; rel="next"',
            ),
            (page2, None),
        ]
        with patch.object(client, "_request", side_effect=responses):
            with self.assertRaises(RetryableAuditError):
                client.list_closed_issues(
                    "owner/repo",
                    150,
                    since="2026-12-11T00:00:00Z",
                )

    def test_bounded_since_window_fails_closed_when_max_pages_exhausted(self):
        client = GitHubClient(token="test-token")
        pr_page = [{"number": i, "state": "closed", "pull_request": {}} for i in range(100)]
        responses = [
            (
                pr_page,
                f'<https://api.github.com/repos/o/r/issues?state=closed&per_page=100&page={p + 1}>; rel="next"',
            )
            for p in range(1, MAX_ISSUE_LIST_PAGES + 1)
        ]
        with patch.object(client, "_request", side_effect=responses):
            with self.assertRaises(RetryableAuditError):
                client.list_closed_issues(
                    "owner/repo",
                    1000,
                    since="2026-12-11T00:00:00Z",
                )

    def test_reconcile_closed_with_enforce_via_cli_is_idempotent(self):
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
        fixture["issues"] = [fixture["issue"]]
        with tempfile.TemporaryDirectory() as directory:
            fixture_path = Path(directory) / "fixture.json"
            output_path = Path(directory) / "summary.json"
            fixture_path.write_text(json.dumps(fixture), encoding="utf-8")

            cmd = [
                sys.executable,
                str(SCRIPT),
                "--repo",
                "oahcom/AiMemoryBrainArchitecture",
                "--reconcile-closed",
                "--max-issues",
                "200",
                "--enforce",
                "--fixture",
                str(fixture_path),
                "--output-json",
                str(output_path),
            ]
            completed = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=False)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            output = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertFalse(output["read_only"])
            self.assertEqual(output["totals"]["enforced_reopened"], 1)

            # Crash recovery: marker exists but Issue is still closed -> must still reopen.
            fixture["comments"] = [{"id": 9001, "body": "<!-- aimba-closure-audit:gen=777001 -->"}]
            fixture_path.write_text(json.dumps(fixture), encoding="utf-8")
            completed_recovery = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=False)
            self.assertEqual(completed_recovery.returncode, 0, completed_recovery.stderr)
            output_recovery = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(output_recovery["totals"]["enforced_reopened"], 1)

            # Idempotent skip: marker exists AND live Issue is already open -> skip reopen.
            fixture["pre_write_issue"] = {"number": 2692, "state": "open", "closed_at": None}
            fixture_path.write_text(json.dumps(fixture), encoding="utf-8")
            completed_second = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=False)
            self.assertEqual(completed_second.returncode, 0, completed_second.stderr)
            output_second = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(output_second["totals"]["enforced_reopened"], 0)
            self.assertEqual(output_second["totals"]["verified"], 1)
            self.assertEqual(output_second["results"][0]["enforcement_action"], "SKIPPED_ALREADY_ENFORCED")

    def test_reconcile_closed_with_enforce_reopens_unverified_and_respects_since_hours(self):
        now = datetime.now(timezone.utc)
        recent_ts = (now - timedelta(hours=1)).isoformat(timespec="seconds").replace("+00:00", "Z")
        old_ts = (now - timedelta(hours=48)).isoformat(timespec="seconds").replace("+00:00", "Z")
        fixture = {
            "issues": [
                {"number": 3101, "state": "closed", "closed_at": recent_ts, "updated_at": recent_ts, "labels": []},
                {
                    "number": 3102,
                    "state": "closed",
                    "closed_at": recent_ts,
                    "updated_at": recent_ts,
                    "labels": [{"name": "closure-waived"}],
                },
                {"number": 3103, "state": "closed", "closed_at": old_ts, "updated_at": old_ts, "labels": []},
            ],
            "timelines": {
                "3101": [[{"id": 9101, "event": "closed", "created_at": recent_ts, "actor": {"id": 42}}]],
                "3102": [[{"id": 9102, "event": "closed", "created_at": recent_ts, "actor": {"id": 42}}]],
            },
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            fixture_file = tmp_path / "fixture.json"
            out_file = tmp_path / "out.json"
            fixture_file.write_text(json.dumps(fixture), encoding="utf-8")

            rc = main(
                [
                    "--repo",
                    "oahcom/AiMemoryBrainArchitecture",
                    "--reconcile-closed",
                    "--enforce",
                    "--since-hours",
                    "12",
                    "--max-issues",
                    "200",
                    "--fixture",
                    str(fixture_file),
                    "--output-json",
                    str(out_file),
                ]
            )
            self.assertEqual(rc, 0)
            payload = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertFalse(payload["read_only"])
            self.assertEqual(payload["totals"]["issues_audited"], 2)
            self.assertEqual(payload["totals"]["enforced_reopened"], 1)
            self.assertEqual(payload["totals"]["verified"], 1)
            by_num = {r["issue_number"]: r for r in payload["results"]}
            self.assertEqual(by_num[3101]["verdict"], "ENFORCED_REOPENED")
            self.assertEqual(by_num[3102]["verdict"], "VERIFIED")
            self.assertNotIn(3103, by_num)

    def test_since_window_strictly_filters_by_closed_at_not_updated_at_and_skips_invalid(self):
        now = datetime.now(timezone.utc)
        recent_ts = (now - timedelta(hours=1)).isoformat(timespec="seconds").replace("+00:00", "Z")
        old_closed_ts = (now - timedelta(hours=72)).isoformat(timespec="seconds").replace("+00:00", "Z")
        since_ts = (now - timedelta(hours=12)).isoformat(timespec="seconds").replace("+00:00", "Z")

        # 1. Live GitHubClient.list_closed_issues must skip historically closed issues whose
        # updated_at was bumped by recent comments/label edits, and skip missing/invalid closed_at.
        client = GitHubClient(token="test-token")
        api_page = [
            {"number": 4101, "state": "closed", "closed_at": recent_ts, "updated_at": recent_ts},
            {"number": 4102, "state": "closed", "closed_at": old_closed_ts, "updated_at": recent_ts},
            {"number": 4103, "state": "closed", "updated_at": recent_ts},
            {"number": 4104, "state": "closed", "closed_at": None, "updated_at": recent_ts},
            {"number": 4105, "state": "closed", "closed_at": "", "updated_at": recent_ts},
            {"number": 4106, "state": "closed", "closed_at": "not-a-date", "updated_at": recent_ts},
            {"number": 4107, "state": "closed", "closed_at": "2026-12-12T00:00:00", "updated_at": recent_ts},
        ]
        with patch.object(client, "_request", return_value=(api_page, None)):
            matched = client.list_closed_issues("owner/repo", 100, since=since_ts)
        self.assertEqual([item["number"] for item in matched], [4101])

        # 2. End-to-end reconcile --enforce --since-hours 12 must never audit or reopen those issues.
        fixture = {
            "issues": [
                {"number": 4201, "state": "closed", "closed_at": recent_ts, "updated_at": recent_ts, "labels": []},
                {"number": 4202, "state": "closed", "closed_at": old_closed_ts, "updated_at": recent_ts, "labels": []},
                {"number": 4203, "state": "closed", "updated_at": recent_ts, "labels": []},
                {"number": 4204, "state": "closed", "closed_at": "", "updated_at": recent_ts, "labels": []},
                {"number": 4205, "state": "closed", "closed_at": "invalid-ts", "updated_at": recent_ts, "labels": []},
            ],
            "timelines": {
                "4201": [[{"id": 9201, "event": "closed", "created_at": recent_ts, "actor": {"id": 42}}]],
                "4202": [[{"id": 9202, "event": "closed", "created_at": old_closed_ts, "actor": {"id": 42}}]],
            },
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            fixture_file = tmp_path / "fixture.json"
            out_file = tmp_path / "out.json"
            fixture_file.write_text(json.dumps(fixture), encoding="utf-8")

            rc = main(
                [
                    "--repo",
                    "oahcom/AiMemoryBrainArchitecture",
                    "--reconcile-closed",
                    "--enforce",
                    "--since-hours",
                    "12",
                    "--max-issues",
                    "200",
                    "--fixture",
                    str(fixture_file),
                    "--output-json",
                    str(out_file),
                ]
            )
            self.assertEqual(rc, 0)
            payload = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertEqual(payload["totals"]["issues_audited"], 1)
            self.assertEqual(payload["totals"]["enforced_reopened"], 1)
            audited_nums = [r["issue_number"] for r in payload["results"]]
            self.assertEqual(audited_nums, [4201])
            for skipped in (4202, 4203, 4204, 4205):
                self.assertNotIn(skipped, audited_nums)

    def test_workflow_runs_unit_tests_on_pull_request_without_live_audit(self):
        data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        triggers = data.get("on", data.get(True))
        self.assertIn("pull_request", triggers)
        pr_paths = triggers["pull_request"]["paths"]
        self.assertIn(".github/workflows/issue-closure-audit.yml", pr_paths)
        self.assertIn("scripts/ci/check_issue_closure_audit.py", pr_paths)
        self.assertIn("scripts/ci/issue_closure_reconcile.py", pr_paths)
        self.assertIn("scripts/ci/test_check_issue_closure_audit.py", pr_paths)
        self.assertIn("scripts/ci/test_issue_closure_reconcile.py", pr_paths)

        unit_job = data["jobs"]["unit-tests"]
        self.assertEqual(unit_job["permissions"], {"contents": "read"})
        unit_run = "\n".join(
            step.get("run", "") for step in unit_job["steps"]
        )
        self.assertIn("test_check_issue_closure_audit.py", unit_run)
        self.assertIn("test_issue_closure_reconcile.py", unit_run)

        audit_job = data["jobs"]["audit"]
        self.assertEqual(
            audit_job.get("if"), "github.event_name != 'pull_request'"
        )


if __name__ == "__main__":
    unittest.main()
