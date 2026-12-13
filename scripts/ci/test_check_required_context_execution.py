#!/usr/bin/env python3
"""Offline behavioral tests for check_required_context_execution."""

from __future__ import annotations

import io
import http.client
import json
import os
import tempfile
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, patch

import check_required_context_execution as checker


CONTEXTS = [
    "GOV-DOC-001 structural checks",
    "Branch freshness vs base",
    "audit",
    "GOV-DOC-002 metadata checks",
    "BMCP protocol index (hard gate)",
    "BMCP conformance suite (hard gate)",
    "Schema non-empty audit (hard gate)",
    "Bilingual docs coverage (ratchet)",
    "Rust clippy (hard gate)",
    "Repository hygiene (hard gate)",
    "Rust format (hard gate)",
    "Rust doctests (hard gate)",
    "Session Evidence",
    "Session Evidence self-test (base)",
    "Session Evidence self-test (head)",
    "rust-workspace-test",
]


def iso(value):
    return value.astimezone(timezone.utc).isoformat().replace(
        "+00:00", "Z"
    )


def make_run(
    name,
    status="completed",
    conclusion="success",
    started_at="2026-11-27T10:00:00Z",
    run_id=1,
):
    return {
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "started_at": started_at,
        "id": run_id,
    }


class RequiredContextExecutionTests(unittest.TestCase):

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)

        doc = self.root / checker.DOC_PATH
        doc.parent.mkdir(parents=True)
        doc.write_text(
            "<!-- declared-check-contexts: test -->\n"
            "```text\n"
            + "\n".join(CONTEXTS)
            + "\n```\n",
            encoding="utf-8",
        )

        self.current_time = datetime(
            2026, 11, 27, 12, 0, 0, tzinfo=timezone.utc
        )

        self.pr = {
            "head": {"sha": "a" * 40},
            "mergeable_state": "clean",
            "draft": False,
            "updated_at": iso(
                self.current_time - timedelta(seconds=30)
            ),
        }

        self.commit_data = {
            "commit": {
                "committer": {
                    "date": iso(
                        self.current_time - timedelta(seconds=30)
                    )
                }
            }
        }

        self.runs = [
            make_run(name, run_id=i + 1)
            for i, name in enumerate(CONTEXTS)
        ]

        self.calls = []
        self.sleep = Mock()

        def api_get(path, token):
            self.calls.append(path)

            if "/pulls/" in path:
                return dict(self.pr)

            if "/check-runs?" in path:
                return {"check_runs": list(self.runs)}

            if "/commits/" in path:
                return dict(self.commit_data)

            raise AssertionError(f"Unexpected API path: {path}")

        self.api_get = api_get

    def tearDown(self):
        self.tempdir.cleanup()

    def evaluate(self, **kwargs):
        options = {
            "pr": 1469,
            "repo": "oahcom/AiMemoryBrainArchitecture",
            "token": "test-token",
            "root": self.root,
            "api_get": self.api_get,
            "sleep": self.sleep,
            "retries": 5,
            "retry_delay": 0,
            "min_age_seconds": 600,
            "now": lambda: self.current_time,
        }
        options.update(kwargs)
        return checker.evaluate(**options)

    def test_all_green_is_executed(self):
        result = self.evaluate()

        self.assertEqual(result["verdict"], "EXECUTED")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 0)
        self.assertEqual(len(result["checks"]), 16)
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["failed"], [])
        self.assertEqual(result["pending"], [])

    def test_one_missing_context_is_not_yet_scheduled(self):
        missing_context = CONTEXTS[5]
        self.runs = [
            run for run in self.runs
            if run["name"] != missing_context
        ]

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 2)
        self.assertEqual(result["missing"], [missing_context])
        self.assertEqual(result["reason"], "not-yet-scheduled")
        self.assertEqual(result["head_age_seconds"], 30)
        self.assertEqual(
            result["head_age_source"],
            "commit.committer.date",
        )

    def test_dirty_head_is_stale_even_if_all_runs_are_green(self):
        self.pr["mergeable_state"] = "dirty"

        result = self.evaluate()

        self.assertEqual(result["verdict"], "STALE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)
        self.assertEqual(result["stale"], CONTEXTS)
        self.assertEqual(result["missing"], [])
        self.assertNotIn(
            "check-runs?",
            "\n".join(self.calls),
        )

    def test_unknown_after_retries_is_incomplete(self):
        self.pr["mergeable_state"] = "unknown"

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 2)
        self.assertEqual(result["retries_used"], 5)
        self.assertEqual(len(self.calls), 6)
        self.assertEqual(self.sleep.call_count, 5)
        self.assertEqual(result["mergeable_state"], "unknown")
        self.assertEqual(result["reason"], "unknown-state")

    def test_latest_run_is_selected_by_started_at_not_list_order(self):
        name = CONTEXTS[0]

        old_failure = make_run(
            name,
            conclusion="failure",
            started_at="2026-11-27T09:00:00Z",
            run_id=100,
        )
        new_success = make_run(
            name,
            conclusion="success",
            started_at="2026-11-27T11:00:00Z",
            run_id=101,
        )

        # Deliberately put the older failure last.
        self.runs.extend([new_success, old_failure])

        result = self.evaluate()

        self.assertEqual(result["verdict"], "EXECUTED")
        selected = next(
            item for item in result["checks"]
            if item["name"] == name
        )
        self.assertEqual(selected["run_id"], 101)
        self.assertEqual(selected["conclusion"], "success")

    def test_api_exception_is_incomplete_not_absent(self):
        def failing_api(path, token):
            raise OSError("simulated network failure")

        result = self.evaluate(api_get=failing_api)

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 2)
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["reason"], "api-error")
        self.assertIn("simulated network failure", result["error"])

    def test_in_progress_run_is_incomplete(self):
        name = CONTEXTS[3]
        self.runs = [
            (
                make_run(
                    run["name"],
                    status="in_progress",
                    conclusion=None,
                    started_at=run["started_at"],
                    run_id=run["id"],
                )
                if run["name"] == name
                else run
            )
            for run in self.runs
        ]

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(result["pending"], [name])
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["reason"], "pending")

    def test_completed_failure_is_failed_not_absent(self):
        name = CONTEXTS[7]
        self.runs = [
            (
                make_run(
                    run["name"],
                    conclusion="failure",
                    started_at=run["started_at"],
                    run_id=run["id"],
                )
                if run["name"] == name
                else run
            )
            for run in self.runs
        ]

        result = self.evaluate()

        self.assertEqual(result["verdict"], "FAILED")
        self.assertEqual(result["failed"], [name])
        self.assertEqual(result["missing"], [])
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)

    def test_missing_token_is_incomplete_without_api_call(self):
        result = self.evaluate(token=None)

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 2)
        self.assertEqual(result["calls"] if "calls" in result else [], [])
        self.assertEqual(self.calls, [])
        self.assertEqual(result["reason"], "api-error")

    def test_declaration_parse_failure_is_incomplete(self):
        doc = self.root / checker.DOC_PATH
        doc.write_text("no declaration here\n", encoding="utf-8")

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 2)
        self.assertEqual(self.calls, [])

    def test_head_change_during_unknown_retry_is_incomplete(self):
        responses = [
            {
                "head": {"sha": "a" * 40},
                "mergeable_state": "unknown",
            },
            {
                "head": {"sha": "b" * 40},
                "mergeable_state": "clean",
            },
        ]

        def changing_api(path, token):
            return responses.pop(0)

        result = self.evaluate(api_get=changing_api)

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertIn("head changed", result["error"])

    def test_missing_run_old_head_is_absent(self):
        missing_context = CONTEXTS[2]
        self.runs = [
            run for run in self.runs
            if run["name"] != missing_context
        ]

        self.commit_data["commit"]["committer"]["date"] = iso(
            self.current_time - timedelta(seconds=1200)
        )

        result = self.evaluate()

        self.assertEqual(result["verdict"], "ABSENT")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)
        self.assertEqual(result["missing"], [missing_context])
        self.assertEqual(result["head_age_seconds"], 1200)
        self.assertIsNone(result["reason"])

    def test_missing_run_dirty_head_remains_stale(self):
        self.pr["mergeable_state"] = "dirty"
        self.runs = []

        result = self.evaluate()

        self.assertEqual(result["verdict"], "STALE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["stale"], CONTEXTS)

    def test_commit_failure_falls_back_to_pull_updated_at(self):
        missing_context = CONTEXTS[4]
        self.runs = [
            run for run in self.runs
            if run["name"] != missing_context
        ]

        self.pr["updated_at"] = iso(
            self.current_time - timedelta(seconds=30)
        )

        def api_get(path, token):
            self.calls.append(path)

            if "/pulls/" in path:
                return dict(self.pr)

            if "/check-runs?" in path:
                return {"check_runs": list(self.runs)}

            if "/commits/" in path:
                raise OSError("commit endpoint unavailable")

            raise AssertionError(f"Unexpected API path: {path}")

        result = self.evaluate(api_get=api_get)

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(result["reason"], "not-yet-scheduled")
        self.assertEqual(result["head_age_source"], "pull.updated_at")
        self.assertEqual(result["head_age_seconds"], 30)

    def test_unreadable_commit_date_falls_back_to_updated_at(self):
        missing_context = CONTEXTS[4]
        self.runs = [
            run for run in self.runs
            if run["name"] != missing_context
        ]

        self.commit_data = {
            "commit": {
                "committer": {
                    "date": None
                }
            }
        }

        result = self.evaluate()

        self.assertEqual(result["head_age_source"], "pull.updated_at")
        self.assertEqual(result["head_age_seconds"], 30)
        self.assertEqual(result["reason"], "not-yet-scheduled")

    def test_skipped_conclusion_is_rejected_not_success(self):
        # N3: a skipped job reports Success to branch protection, so the
        # auditor must reject it explicitly rather than inherit that verdict.
        self.runs[0] = make_run(CONTEXTS[0], conclusion="skipped")

        result = self.evaluate()

        self.assertEqual(result["verdict"], "FAILED")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)
        self.assertIn(CONTEXTS[0], result["failed"])

    def test_neutral_conclusion_is_rejected_not_success(self):
        self.runs[1] = make_run(CONTEXTS[1], conclusion="neutral")

        result = self.evaluate()

        self.assertEqual(result["verdict"], "FAILED")
        self.assertIn(CONTEXTS[1], result["failed"])

    def _merge_api(self, second_parent, ref_error=None):
        """Wrap the default stub with refs/pull/N/merge resolution."""

        def api_get(path, token):
            self.calls.append(path)

            if "/git/ref/pull/" in path:
                if ref_error is not None:
                    raise ref_error

                return {"object": {"sha": "b" * 40}}

            if path.endswith("/commits/" + "b" * 40):
                parents = [{"sha": "c" * 40}]

                if second_parent is not None:
                    parents.append({"sha": second_parent})

                return {"parents": parents}

            return self.api_get(path, token)

        return api_get

    def evaluate_pr(self, **kwargs):
        options = {
            "pr": 1469,
            "repo": "oahcom/AiMemoryBrainArchitecture",
            "token": "test-token",
            "root": self.root,
            "api_get": self._merge_api(self.pr["head"]["sha"]),
            "sleep": self.sleep,
            "retries": 5,
            "retry_delay": 0,
            "min_age_seconds": 600,
            "now": lambda: self.current_time,
            "require_test_merge": True,
        }
        options.update(kwargs)
        return checker.evaluate_pr(**options)

    def test_fresh_merge_ref_keeps_executed(self):
        # N7: every context executed and the merge ref witnesses the head.
        result = self.evaluate_pr()

        self.assertEqual(result["verdict"], "EXECUTED")
        self.assertEqual(result["merge_ref_fresh"], True)
        self.assertEqual(result["merge_sha"], "b" * 40)
        self.assertEqual(
            result["merge_ref_head_sha"], self.pr["head"]["sha"]
        )

    def test_stale_merge_ref_blocks_even_when_head_is_green(self):
        # N8: 19 successes on the head are not evidence that the current merge
        # result was tested; a merge ref pinned to an older head blocks.
        result = self.evaluate_pr(
            api_get=self._merge_api("d" * 40)
        )

        self.assertEqual(result["verdict"], "MERGE_REF_STALE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)
        self.assertEqual(result["merge_ref_fresh"], False)
        self.assertEqual(result["reason"], "merge-ref-unsynchronised")
        self.assertEqual(result["stale"], CONTEXTS)

    def test_stale_merge_ref_on_dirty_head_reports_conflict(self):
        self.pr["mergeable_state"] = "dirty"

        result = self.evaluate_pr(
            api_get=self._merge_api("d" * 40)
        )

        # The dirty head is already STALE; the witness names the cause.
        self.assertEqual(result["verdict"], "STALE")
        self.assertEqual(result["merge_ref_fresh"], False)

    def test_unavailable_merge_ref_blocks(self):
        # N9: no refs/pull/N/merge at all.
        result = self.evaluate_pr(
            api_get=self._merge_api(None, ref_error=OSError("404"))
        )

        self.assertEqual(result["verdict"], "MERGE_REF_UNAVAILABLE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)
        self.assertIsNone(result["merge_ref_fresh"])

    def test_merge_commit_without_two_parents_is_stale(self):
        result = self.evaluate_pr(api_get=self._merge_api(None))

        self.assertEqual(result["verdict"], "MERGE_REF_STALE")
        self.assertEqual(result["merge_ref_fresh"], False)

    def test_all_open_lists_every_page(self):
        pages = {
            1: [{"number": 1}, {"number": 2}, {"number": "3"}, {"not_number": 4}],
        }

        def api_get(path, token):
            page = int(path.rsplit("page=", 1)[1])
            return pages.get(page, [])

        numbers = checker.open_pull_requests(
            repo="oahcom/AiMemoryBrainArchitecture",
            token="test-token",
            api_get=api_get,
        )

        self.assertEqual(numbers, [1, 2])

    def test_api_get_list_accepts_json_array(self):
        payload = [{"number": 1}, {"number": 2}]
        response = io.BytesIO(json.dumps(payload).encode())

        with patch.object(
            checker.urllib.request, "urlopen", return_value=response
        ):
            self.assertEqual(
                checker._api_get_list("repos/x/y/pulls", "token"), payload
            )

    def test_api_get_list_rejects_json_object(self):
        response = io.BytesIO(json.dumps({"number": 1}).encode())

        with patch.object(
            checker.urllib.request, "urlopen", return_value=response
        ):
            with self.assertRaises(checker.IncompleteError) as ctx:
                checker._api_get_list("repos/x/y/pulls", "token")

        self.assertIn(
            "GitHub API returned a non-list payload", str(ctx.exception)
        )

    def test_api_get_object_rejects_json_array(self):
        response = io.BytesIO(json.dumps([{"number": 1}]).encode())

        with patch.object(
            checker.urllib.request, "urlopen", return_value=response
        ):
            with self.assertRaises(checker.IncompleteError) as ctx:
                checker._api_get_object("repos/x/y", "token")

        self.assertIn(
            "GitHub API returned a non-object payload", str(ctx.exception)
        )

    def test_open_pull_requests_uses_real_http_array_response(self):
        payload = [{"number": 1766}, {"number": 1767}]
        response = io.BytesIO(json.dumps(payload).encode())
        response.status = 200

        with patch.object(
            checker.urllib.request, "urlopen", return_value=response
        ) as urlopen:
            numbers = checker.open_pull_requests(
                repo="oahcom/AiMemoryBrainArchitecture",
                token="test-token",
            )

        self.assertEqual(numbers, [1766, 1767])
        self.assertIn("page=1", urlopen.call_args.args[0].full_url)

    def test_open_pull_requests_http_error_has_bounded_diagnostics(self):
        path = (
            "repos/oahcom/AiMemoryBrainArchitecture/"
            "pulls?state=open&per_page=100&page=1"
        )
        body = ("permission denied " * 40).encode()
        error = urllib.error.HTTPError(
            "https://api.github.com/" + path,
            403,
            "Forbidden",
            {},
            io.BytesIO(body),
        )

        with patch.object(
            checker.urllib.request, "urlopen", side_effect=error
        ):
            with self.assertRaises(checker.IncompleteError) as ctx:
                checker.open_pull_requests(
                    repo="oahcom/AiMemoryBrainArchitecture",
                    token="test-token",
                )

        message = str(ctx.exception)
        self.assertIn("HTTP 403", message)
        self.assertIn(path, message)
        self.assertIn("page=1", message)
        excerpt = message.split("body=", 1)[1].strip("'")
        self.assertLessEqual(len(excerpt), 203)
        self.assertNotIn("PASS", message)
        self.assertNotIn("ABSENT", message)

    def test_object_endpoint_array_error_has_path_status_and_excerpt(self):
        path = "repos/oahcom/AiMemoryBrainArchitecture/pulls/1766"
        payload = [{"number": 1766}]
        response = io.BytesIO(json.dumps(payload).encode())
        response.status = 200

        with patch.object(
            checker.urllib.request, "urlopen", return_value=response
        ):
            with self.assertRaises(checker.IncompleteError) as ctx:
                checker._api_get_object(path, "test-token")

        message = str(ctx.exception)
        self.assertIn("non-object payload", message)
        self.assertIn(path, message)
        self.assertIn("HTTP 200", message)
        self.assertIn(json.dumps(payload), message)

    # ------------------------------------------------------------------
    # Scope-selection regressions for PR A.
    # These tests patch all API-facing functions and never access network.
    # ------------------------------------------------------------------

    def test_cli_single_pr_does_not_list_or_audit_other_prs(self):
        evaluated_prs = []

        def fake_evaluate_pr(pr, **kwargs):
            evaluated_prs.append(pr)
            return {
                "verdict": "EXECUTED",
                "head_sha": "a" * 40,
                "mergeable_state": "clean",
                "merge_sha": "b" * 40,
                "merge_ref_head_sha": "a" * 40,
                "merge_ref_fresh": True,
                "missing": [],
                "failed": [],
                "pending": [],
                "stale": [],
                "retries_used": 0,
                "checks": [],
                "head_age_seconds": None,
                "head_age_source": None,
                "reason": None,
                "error": None,
            }

        with (
            patch.object(
                checker,
                "open_pull_requests",
                side_effect=AssertionError(
                    "single-PR mode must not list open pull requests"
                ),
            ) as list_open,
            patch.object(
                checker,
                "evaluate_pr",
                side_effect=fake_evaluate_pr,
            ) as evaluate_pr,
            patch("sys.stdout", new_callable=io.StringIO),
        ):
            exit_code = checker.main([
                "--pr",
                "1469",
                "--require-test-merge",
                "--json",
            ])

        self.assertEqual(exit_code, 0)
        list_open.assert_not_called()
        evaluate_pr.assert_called_once()

        args, kwargs = evaluate_pr.call_args

        self.assertEqual(args, ())
        self.assertEqual(kwargs["pr"], 1469)
        self.assertEqual(kwargs["require_test_merge"], True)
        self.assertEqual(evaluated_prs, [1469])

    def test_cli_all_open_exits_with_worst_verdict(self):
        # The repository-wide audit reports per-pull-request verdicts; it does
        # not turn one unhealthy pull request into a repository failure. Only
        # unavailable global evidence (the listing itself) exits non-zero.
        verdicts = {
            10: "EXECUTED",
            11: "ABSENT",
            12: "INCOMPLETE",
        }

        def evaluate_pr(pr, **kwargs):
            return checker._result(
                verdicts[pr],
                head_sha=(str(pr) * 40)[:40],
                mergeable_state="clean",
            )

        with (
            patch.dict(os.environ, {"GH_TOKEN": "test-token"}),
            patch.object(
                checker,
                "open_pull_requests",
                return_value=[10, 11, 12],
            ) as list_open,
            patch.object(
                checker,
                "evaluate_pr",
                side_effect=evaluate_pr,
            ) as evaluate_many,
        ):
            exit_code = checker.main(["--all-open", "--json"])

        self.assertEqual(exit_code, 2)
        list_open.assert_called_once_with(
            repo=checker.DEFAULT_REPO,
            token="test-token",
        )
        self.assertEqual(
            [call.kwargs["pr"] for call in evaluate_many.call_args_list],
            [10, 11, 12],
        )
        self.assertTrue(
            all(
                call.kwargs["require_test_merge"] is False
                for call in evaluate_many.call_args_list
            )
        )

    def test_cli_all_open_audits_each_listed_pr(self):
        numbers = [101, 202, 303]
        audited = []

        def evaluate_pr(pr, **kwargs):
            audited.append(pr)
            return checker._result(
                "EXECUTED",
                head_sha="a" * 40,
                mergeable_state="clean",
            )

        with (
            patch.dict(os.environ, {"GH_TOKEN": "test-token"}),
            patch.object(
                checker,
                "open_pull_requests",
                return_value=numbers,
            ),
            patch.object(
                checker,
                "evaluate_pr",
                side_effect=evaluate_pr,
            ),
        ):
            exit_code = checker.main(["--all-open", "--json"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(audited, numbers)

    def test_cli_rejects_mutually_exclusive_scope_arguments(self):
        with self.assertRaises(SystemExit) as ctx:
            checker.main(["--pr", "1469", "--all-open"])

        self.assertEqual(ctx.exception.code, 2)


class ApiTransportRetryTests(unittest.TestCase):
    """A truncated body is a transport fault, not a verdict."""

    def test_truncated_body_is_retried_before_it_is_incomplete(self):
        payload = [{"number": 1766}]
        response = io.BytesIO(json.dumps(payload).encode())
        response.status = 200

        with patch.object(
            checker.urllib.request,
            "urlopen",
            side_effect=[
                http.client.IncompleteRead(b"partial"),
                response,
            ],
        ), patch.object(checker.time, "sleep") as sleep:
            result = checker._api_get_list("repos/x/y/pulls", "token")

        self.assertEqual(result, payload)
        self.assertEqual(sleep.call_count, 1)

    def test_exhausted_truncated_bodies_are_incomplete(self):
        error = http.client.IncompleteRead(b"partial")

        with patch.object(
            checker.urllib.request, "urlopen", side_effect=error
        ), patch.object(checker.time, "sleep"):
            with self.assertRaises(checker.IncompleteError) as ctx:
                checker._api_get_list("repos/x/y/pulls", "token")

        message = str(ctx.exception)
        self.assertIn("transport truncated", message)
        self.assertIn(
            f"attempts={checker.API_TRANSPORT_ATTEMPTS}", message
        )


class AllOpenAggregationTests(unittest.TestCase):
    def run_all_open(self, verdicts):
        def evaluate_pr(pr, **kwargs):
            return checker._result(
                verdicts[pr],
                head_sha=(str(pr) * 40)[:40],
                mergeable_state="clean",
            )

        with (
            patch.dict(os.environ, {"GH_TOKEN": "test-token"}),
            patch.object(
                checker,
                "open_pull_requests",
                return_value=list(verdicts),
            ),
            patch.object(
                checker,
                "evaluate_pr",
                side_effect=evaluate_pr,
            ),
        ):
            return checker.main(["--all-open", "--json"])

    def test_all_executed_returns_zero(self):
        self.assertEqual(
            self.run_all_open({10: "EXECUTED", 11: "EXECUTED"}),
            0,
        )

    def test_executed_and_absent_returns_one(self):
        self.assertEqual(
            self.run_all_open({10: "EXECUTED", 11: "ABSENT"}),
            1,
        )

    def test_executed_absent_and_incomplete_returns_two(self):
        self.assertEqual(
            self.run_all_open(
                {
                    10: "EXECUTED",
                    11: "ABSENT",
                    12: "INCOMPLETE",
                }
            ),
            2,
        )

    def test_require_app_id_loads_config_and_passes_it_to_evaluate_pr(self):
        with (
            patch.dict(os.environ, {"GH_TOKEN": "test-token"}),
            patch.object(
                checker,
                "evaluate_pr",
                return_value=checker._result(
                    "EXECUTED",
                    head_sha="a" * 40,
                    mergeable_state="clean",
                ),
            ) as evaluate,
        ):
            exit_code = checker.main(
                ["--pr", "10", "--require-app-id", "--json"]
            )

        self.assertEqual(exit_code, 0)
        self.assertEqual(
            evaluate.call_args.kwargs["expected_app_id"],
            15368,
        )

    def test_require_app_id_fails_when_config_has_no_expected_app_id(self):
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            config_path = checker.Path(directory) / "config.json"
            config_path.write_text(
                json.dumps(
                    {
                        "schema_version": "1",
                        "inventories": [
                            {
                                "effective_until": None,
                                "contexts": [],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            with (
                patch.object(
                    checker,
                    "REQUIRED_CONTEXTS_CONFIG_PATH",
                    config_path,
                ),
                patch.object(checker, "evaluate_pr") as evaluate,
            ):
                exit_code = checker.main(
                    ["--pr", "10", "--require-app-id", "--json"]
                )

        self.assertEqual(exit_code, 2)
        evaluate.assert_not_called()

    def test_require_app_id_fails_when_cli_value_contradicts_config(self):
        with patch.object(checker, "evaluate_pr") as evaluate:
            exit_code = checker.main(
                [
                    "--pr",
                    "10",
                    "--require-app-id",
                    "--expected-app-id",
                    "99999",
                    "--json",
                ]
            )

        self.assertEqual(exit_code, 2)
        evaluate.assert_not_called()


class WorkflowSecurityHardeningTests(unittest.TestCase):
    REPO_ROOT = Path(__file__).resolve().parents[2]
    WORKFLOWS_DIR = REPO_ROOT / ".github" / "workflows"

    def test_required_context_execution_permissions_and_no_input_injection(self):
        wf = (self.WORKFLOWS_DIR / "required-context-execution.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("\npermissions:\n", wf)
        self.assertIn("  contents: read\n", wf)
        self.assertIn("  pull-requests: read\n", wf)
        self.assertIn("  checks: read\n", wf)
        self.assertNotIn(": write", wf)
        self.assertIn("INPUT_PR: ${{ inputs.pr }}", wf)
        # Ensure inputs.pr is never interpolated directly inside run: blocks.
        in_run = False
        run_indent = 0
        for line in wf.splitlines():
            stripped = line.lstrip()
            indent = len(line) - len(stripped)
            if stripped.startswith("run:"):
                self.assertNotIn("${{ inputs.pr }}", stripped)
                in_run = stripped.endswith("|") or stripped.endswith(">")
                run_indent = indent
                continue
            if in_run:
                if stripped and indent <= run_indent:
                    in_run = False
                else:
                    self.assertNotIn("${{ inputs.pr }}", line)

    def test_required_context_execution_pr_guard_positive_and_adversarial(self):
        import os
        import subprocess

        wf = (self.WORKFLOWS_DIR / "required-context-execution.yml").read_text(
            encoding="utf-8"
        )
        guard_line = next(
            (
                line.strip()
                for line in wf.splitlines()
                if '[[ "$INPUT_PR" =~' in line
            ),
            None,
        )
        self.assertIsNotNone(guard_line, "INPUT_PR regex guard missing")

        # Positive case
        env = dict(os.environ, INPUT_PR="4158")
        ok = subprocess.run(
            ["bash", "-euo", "pipefail", "-c", guard_line],
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(ok.returncode, 0, msg=ok.stdout + ok.stderr)

        # Adversarial / injection negative cases
        for payload in (
            "4158; echo INJECTED",
            "$(id)",
            "`id`",
            "4158 && echo INJECTED",
            "0",
            "-42",
            "",
            "abc",
            "4158\n123",
        ):
            with self.subTest(payload=payload):
                env = dict(os.environ, INPUT_PR=payload)
                res = subprocess.run(
                    ["bash", "-euo", "pipefail", "-c", guard_line],
                    env=env,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(res.returncode, 2)
                self.assertNotIn("INJECTED", res.stdout + res.stderr)

    def test_active_workflows_pin_persist_credentials_false(self):
        expected_false_workflows = (
            "abr-forget-cross-owner-model.yml",
            "base-branch-health.yml",
            "fast-track-train-verify.yml",
            "issue-closure-audit.yml",
            "main-audits-and-models.yml",
            "protection-fingerprint.yml",
            "red-required-merges.yml",
            "required-context-audit.yml",
            "required-context-drift.yml",
            "required-context-execution.yml",
            "runner-admission-policy.yml",
        )
        for name in expected_false_workflows:
            lines = (self.WORKFLOWS_DIR / name).read_text(encoding="utf-8").splitlines()
            checkout_indices = [
                i for i, line in enumerate(lines) if "uses: actions/checkout@" in line
            ]
            self.assertGreater(len(checkout_indices), 0, f"no checkout found in {name}")
            for idx in checkout_indices:
                window = "\n".join(lines[idx : idx + 8])
                self.assertIn(
                    "persist-credentials: false",
                    window,
                    f"{name}:{idx + 1} must set persist-credentials: false",
                )

        baseline = (self.WORKFLOWS_DIR / "baseline-digest.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("persist-credentials: true", baseline)


if __name__ == "__main__":
    unittest.main()