#!/usr/bin/env python3
"""Offline behavioral tests for check_required_context_execution."""

from __future__ import annotations

import io
import json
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
            1: [{"number": 1}, {"number": 2}],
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

    def test_real_api_get_accepts_array_for_open_pull_requests(self):
        payload = [{"number": 11}, {"number": 12}]

        class FakeResponse:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return json.dumps(payload).encode("utf-8")

        with patch(
            "check_required_context_execution.urllib.request.urlopen",
            return_value=FakeResponse(),
        ):
            numbers = checker.open_pull_requests(
                repo="oahcom/AiMemoryBrainArchitecture",
                token="test-token",
            )

        self.assertEqual(numbers, [11, 12])

    def test_real_api_get_rejects_array_for_object_endpoint(self):
        class FakeResponse:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return b'[{"number":11}]'

        with patch(
            "check_required_context_execution.urllib.request.urlopen",
            return_value=FakeResponse(),
        ):
            with self.assertRaises(checker.IncompleteError) as raised:
                checker._api_get(
                    "repos/oahcom/AiMemoryBrainArchitecture/pulls/11",
                    "test-token",
                )

        self.assertIn("HTTP 200", str(raised.exception))
        self.assertIn("/pulls/11", str(raised.exception))
        self.assertIn("must be an object", str(raised.exception))

    def test_http_error_includes_status_path_and_bounded_body(self):
        body = b'{"message":"administrator permission required"}'
        error = urllib.error.HTTPError(
            url="https://api.github.com/repos/example/repo/pulls",
            code=403,
            msg="Forbidden",
            hdrs=None,
            fp=io.BytesIO(body),
        )

        with patch(
            "check_required_context_execution.urllib.request.urlopen",
            side_effect=error,
        ):
            with self.assertRaises(checker.IncompleteError) as raised:
                checker.open_pull_requests(
                    repo="example/repo",
                    token="test-token",
                )

        diagnostic = str(raised.exception)
        self.assertIn("HTTP 403", diagnostic)
        self.assertIn("page=1", diagnostic)
        self.assertIn("body=", diagnostic)
        self.assertIn("administrator permission required", diagnostic)
        self.assertLessEqual(
            len(diagnostic.split('body="', 1)[1].split('"', 1)[0]),
            203,
        )
        self.assertNotIn("PASS", diagnostic)
        self.assertNotIn("ABSENT", diagnostic)


if __name__ == "__main__":
    unittest.main()
