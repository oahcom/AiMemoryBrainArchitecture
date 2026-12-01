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

    def test_cli_all_open_preserves_full_audit_and_exit_aggregation(self):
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

    # ------------------------------------------------------------------
    # App binding: a same-named context from another App is not execution.
    # ------------------------------------------------------------------

    def test_expected_app_id_accepts_runs_from_that_app(self):
        self.runs = [dict(run, app={"id": 15368}) for run in self.runs]

        result = self.evaluate(expected_app_id=15368)

        self.assertEqual(result["verdict"], "EXECUTED")
        self.assertEqual(result["missing"], [])

    def test_same_named_context_from_another_app_is_not_execution(self):
        self.runs = [dict(run, app={"id": 15368}) for run in self.runs]
        self.runs[0] = dict(self.runs[0], app={"id": 999})

        result = self.evaluate(expected_app_id=15368)

        self.assertNotEqual(result["verdict"], "EXECUTED")
        self.assertEqual(result["missing"], [CONTEXTS[0]])
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 2)

    def test_run_without_an_app_object_is_not_execution(self):
        result = self.evaluate(expected_app_id=15368)

        self.assertNotEqual(result["verdict"], "EXECUTED")
        self.assertEqual(len(result["missing"]), len(CONTEXTS))


class AppBindingTests(unittest.TestCase):
    """The App binding is trusted repository config, never caller input."""

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)

    def tearDown(self):
        self.tempdir.cleanup()

    def write_config(self, payload):
        path = self.root / checker.APP_ID_CONFIG_PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")

    def test_trusted_config_app_id_is_read(self):
        self.write_config({checker.APP_ID_CONFIG_KEY: 15368})

        self.assertEqual(checker.configured_app_id(self.root), 15368)

    def test_missing_config_is_incomplete(self):
        with self.assertRaises(checker.IncompleteError):
            checker.configured_app_id(self.root)

    def test_malformed_config_values_are_incomplete(self):
        for value in (None, 0, -1, "15368", True, 15368.5):
            self.write_config({checker.APP_ID_CONFIG_KEY: value})

            with self.assertRaises(checker.IncompleteError):
                checker.configured_app_id(self.root)

    def test_missing_trusted_config_fails_closed(self):
        with (
            patch.object(
                checker, "APP_ID_CONFIG_PATH", Path("absent-config.json")
            ),
            patch("sys.stderr", new_callable=io.StringIO),
            patch.object(checker, "evaluate_pr") as evaluate_pr,
        ):
            status = checker.main(["--pr", "1469", "--require-app-id"])

        self.assertEqual(status, 2)
        evaluate_pr.assert_not_called()

    def test_conflicting_caller_app_id_cannot_override_the_trusted_value(self):
        with (
            patch.object(checker, "configured_app_id", return_value=15368),
            patch("sys.stderr", new_callable=io.StringIO),
            patch.object(checker, "evaluate_pr") as evaluate_pr,
        ):
            status = checker.main([
                "--pr",
                "1469",
                "--require-app-id",
                "--expected-app-id",
                "999",
            ])

        self.assertEqual(status, 2)
        evaluate_pr.assert_not_called()

    def test_trusted_app_id_reaches_the_evaluator(self):
        captured = {}

        def fake_evaluate_pr(pr, **kwargs):
            captured.update(kwargs)
            return checker._result(
                "EXECUTED",
                head_sha="a" * 40,
                mergeable_state="clean",
            )

        with (
            patch.object(checker, "configured_app_id", return_value=15368),
            patch.object(
                checker, "evaluate_pr", side_effect=fake_evaluate_pr
            ),
            patch("sys.stdout", new_callable=io.StringIO),
        ):
            status = checker.main([
                "--pr",
                "1469",
                "--require-app-id",
                "--json",
            ])

        self.assertEqual(status, 0)
        self.assertEqual(captured["expected_app_id"], 15368)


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
    """`--all-open` aggregates every listed pull request into one exit code.

    A repository-wide audit that finds a failing, absent, stale or incomplete
    pull request is not a successful audit. Only a listing whose every pull
    request is EXECUTED exits 0; an unlistable listing exits 2.
    """

    def test_per_pull_request_verdicts_are_reported_and_aggregated(self):
        verdicts = [
            {
                "verdict": "FAILED",
                "head_sha": "a" * 40,
                "mergeable_state": "dirty",
            },
            {
                "verdict": "ABSENT",
                "head_sha": "b" * 40,
                "mergeable_state": "clean",
            },
        ]

        with patch.object(
            checker, "open_pull_requests", return_value=[11, 12]
        ), patch.object(
            checker, "evaluate_pr", side_effect=verdicts
        ), patch.dict(
            "os.environ", {"GITHUB_TOKEN": "test-token"}
        ):
            status = checker.main(["--all-open"])

        self.assertEqual(status, 1)

    def test_all_not_yet_scheduled_does_not_pass(self):
        def evaluate_pr(pr, **kwargs):
            return checker._result(
                "INCOMPLETE",
                head_sha="a" * 40,
                mergeable_state="clean",
                reason="not-yet-scheduled",
            )

        with patch.object(
            checker, "open_pull_requests", return_value=[11, 12]
        ), patch.object(
            checker, "evaluate_pr", side_effect=evaluate_pr
        ), patch.dict(
            "os.environ", {"GITHUB_TOKEN": "test-token"}
        ):
            status = checker.main(["--all-open"])

        self.assertEqual(status, 2)

    def test_api_error_incomplete_is_not_a_pass(self):
        def evaluate_pr(pr, **kwargs):
            return checker._result(
                "INCOMPLETE",
                head_sha="a" * 40,
                mergeable_state="clean",
                reason="api-error",
                error="HTTP 403",
            )

        with patch.object(
            checker, "open_pull_requests", return_value=[11]
        ), patch.object(
            checker, "evaluate_pr", side_effect=evaluate_pr
        ), patch.dict(
            "os.environ", {"GITHUB_TOKEN": "test-token"}
        ):
            status = checker.main(["--all-open"])

        self.assertEqual(status, 2)

    def test_settleable_incomplete_gets_one_bounded_second_pass(self):
        verdicts = [
            checker._result(
                "INCOMPLETE",
                head_sha="a" * 40,
                mergeable_state="clean",
                reason="not-yet-scheduled",
            ),
            checker._result(
                "EXECUTED",
                head_sha="a" * 40,
                mergeable_state="clean",
            ),
        ]

        with patch.object(
            checker, "open_pull_requests", return_value=[11]
        ), patch.object(
            checker, "evaluate_pr", side_effect=verdicts
        ), patch.object(
            checker, "time"
        ) as time_module, patch.dict(
            "os.environ", {"GITHUB_TOKEN": "test-token"}
        ):
            time_module.sleep = Mock()
            status = checker.main(
                ["--all-open", "--all-open-wait-seconds", "60"]
            )

        self.assertEqual(status, 0)
        self.assertEqual(time_module.sleep.call_count, 1)
        self.assertEqual(time_module.sleep.call_args.args, (60.0,))

    def test_unlistable_open_pull_requests_is_incomplete(self):
        with patch.object(
            checker,
            "open_pull_requests",
            side_effect=RuntimeError("pagination failed"),
        ), patch.dict("os.environ", {"GITHUB_TOKEN": "test-token"}):
            status = checker.main(["--all-open"])

        self.assertEqual(status, 2)


class WorkflowClassificationTests(unittest.TestCase):
    """The workflow must classify INCOMPLETE by reason, never as a pass."""

    def setUp(self):
        self.text = (
            Path(__file__).resolve().parents[2]
            / ".github/workflows/required-context-audit.yml"
        ).read_text(encoding="utf-8")
        self.retry_line = next(
            line
            for line in self.text.splitlines()
            if "not-yet-scheduled|pending|unknown-state" in line
        )

    def test_incomplete_is_never_reported_as_a_notice(self):
        self.assertNotIn("::notice::", self.text)

    def test_api_error_is_not_retried_and_never_exits_zero(self):
        self.assertNotIn("api-error", self.retry_line)
        self.assertNotIn("exit 0", self.retry_line)

    def test_failure_path_exits_with_the_audit_status(self):
        self.assertIn('exit "$audit_status"', self.text)
        self.assertIn("::error::", self.text)

    def test_app_id_comes_from_controlled_config_on_both_paths(self):
        script_lines = [
            line
            for line in self.text.splitlines()
            if not line.lstrip().startswith("#")
        ]

        self.assertEqual(
            sum("--require-app-id" in line for line in script_lines), 2
        )
        self.assertNotIn("--expected-app-id", self.text)


if __name__ == "__main__":
    unittest.main()