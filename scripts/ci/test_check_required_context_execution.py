#!/usr/bin/env python3
"""Offline behavioral tests for check_required_context_execution.

Every test is hermetic: GraphQL is faked at the callable boundary and the HTTP
transport is faked at `urlopen`, so nothing touches the network.
"""

from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, call, patch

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

NOW = datetime(2026, 11, 27, 12, 0, 0, tzinfo=timezone.utc)


def iso(value):
    return value.astimezone(timezone.utc).isoformat().replace(
        "+00:00", "Z"
    )


def repo_contexts():
    """The real declaration in this checkout, so CLI tests match the doc."""
    doc = Path(checker.__file__).resolve().parents[2] / checker.DOC_PATH

    try:
        return checker.declared_contexts(doc.read_text(encoding="utf-8"))
    except Exception:
        return list(CONTEXTS)


def make_run(
    name,
    status="COMPLETED",
    conclusion="SUCCESS",
    started_at="2026-11-27T10:00:00Z",
    run_id=1,
    app_id=None,
    typename="CheckRun",
):
    run = {
        "__typename": typename,
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "startedAt": started_at,
        "databaseId": run_id,
    }

    if app_id is not None:
        run["checkSuite"] = {"app": {"databaseId": app_id}}

    return run


def context_page(nodes, has_next=False, end_cursor=None):
    return {
        "nodes": nodes,
        "pageInfo": {"hasNextPage": has_next, "endCursor": end_cursor},
    }


class PR:
    """A controllable GraphQL `pullRequest` node."""

    UNSPECIFIED = object()

    def __init__(
        self,
        number,
        head="a" * 40,
        mergeable="MERGEABLE",
        age=30,
        runs=None,
        pages=None,
        merge_oid="b" * 40,
        merge_parents=None,
        merge=True,
        updated_age=UNSPECIFIED,
        committed_age=UNSPECIFIED,
        commit_oid=None,
        commit=True,
        now=NOW,
    ):
        self.number = number
        self.head = head
        self.mergeable = mergeable
        self.age = age
        self.runs = runs if runs is not None else []
        self.pages = pages
        self.merge_oid = merge_oid
        self.merge_parents = (
            merge_parents
            if merge_parents is not None
            else ["c" * 40, head]
        )
        self.merge = merge
        self.updated_age = (
            age if updated_age is PR.UNSPECIFIED else updated_age
        )
        self.committed_age = (
            age if committed_age is PR.UNSPECIFIED else committed_age
        )
        self.commit_oid = commit_oid
        self.commit = commit
        self.now = now

    def page(self, cursor):
        if self.pages is not None:
            container = self.pages[cursor]
        else:
            container = context_page(self.runs)

        if self.commit:
            committed = (
                None
                if self.committed_age is None
                else iso(self.now - timedelta(seconds=self.committed_age))
            )
            commits = [{
                "commit": {
                    "oid": self.commit_oid or self.head,
                    "committedDate": committed,
                    "statusCheckRollup": {"contexts": container},
                }
            }]
        else:
            commits = []

        return {
            "number": self.number,
            "headRefOid": self.head,
            "mergeable": self.mergeable,
            "updatedAt": iso(
                self.now - timedelta(seconds=self.updated_age)
            ),
            "headRef": {
                "target": {
                    "committedDate": (
                        None
                        if self.committed_age is None
                        else iso(
                            self.now
                            - timedelta(seconds=self.committed_age)
                        )
                    )
                }
            },
            "commits": {"nodes": commits},
        }

    def merge_ref(self):
        if not self.merge:
            return None

        return {
            "oid": self.merge_oid,
            "parents": {
                "nodes": [{"oid": parent} for parent in self.merge_parents]
            },
        }


class FakeGraphQL:
    """Fake GraphQL callable that distinguishes the two queries by text."""

    def __init__(self):
        self.open_pages = [
            {
                "nodes": [],
                "pageInfo": {"hasNextPage": False, "endCursor": None},
            }
        ]
        self.prs = {}
        self.sequence = {}
        self.raw_prs = {}
        self.open_error = None
        self.calls = []
        self.queries = 0

    def __call__(self, query, variables):
        self.queries += 1
        self.calls.append((query, dict(variables)))

        if "pullRequests(states: OPEN" in query:
            if self.open_error is not None:
                raise self.open_error

            cursor = variables.get("cursor")
            index = 0 if cursor is None else int(cursor)
            return {"repository": {"pullRequests": self.open_pages[index]}}

        number = variables["number"]

        if number in self.raw_prs:
            return {"repository": {"pullRequest": self.raw_prs[number]}}

        spec = self.prs.get(number)
        merge_ref = spec.merge_ref() if spec is not None else None
        queue = self.sequence.get(number)

        if queue:
            item = queue.pop(0)
            node = (
                item["repository"]["pullRequest"]
                if isinstance(item, dict) and "repository" in item
                else item
            )
            return {
                "repository": {"pullRequest": node, "mergeRef": merge_ref}
            }

        return {
            "repository": {
                "pullRequest": spec.page(variables.get("cursor")),
                "mergeRef": merge_ref,
            }
        }


class FakeResponse:
    def __init__(self, payload, status=200, headers=None):
        self.status = status
        self.headers = headers or {}
        self._buffer = io.BytesIO(json.dumps(payload).encode("utf-8"))

    def read(self):
        return self._buffer.read()

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False


class AuditTestCase(unittest.TestCase):

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.contexts = repo_contexts()

        doc = self.root / checker.DOC_PATH
        doc.parent.mkdir(parents=True)
        doc.write_text(
            "<!-- declared-check-contexts: test -->\n"
            "```text\n"
            + "\n".join(self.contexts)
            + "\n```\n",
            encoding="utf-8",
        )

        self.current_time = NOW
        self.runs = [
            make_run(name, run_id=index + 1)
            for index, name in enumerate(self.contexts)
        ]
        self.fake = FakeGraphQL()
        self.fake.prs[1469] = PR(1469, runs=self.runs, now=self.current_time)
        self.sleep = Mock()

    def tearDown(self):
        self.tempdir.cleanup()

    def set_runs(self, runs):
        """Replace the check-run set and keep the fake PR in sync."""
        self.runs = list(runs)
        self.fake.prs[1469].runs = self.runs
        return self.runs

    def evaluate(self, **kwargs):
        options = {
            "pr": 1469,
            "repo": "oahcom/AiMemoryBrainArchitecture",
            "token": "test-token",
            "root": self.root,
            "graphql": self.fake,
            "sleep": self.sleep,
            "retries": 5,
            "retry_delay": 0,
            "min_age_seconds": 600,
            "now": lambda: self.current_time,
        }
        options.update(kwargs)
        return checker.evaluate(**options)

    def evaluate_pr(self, **kwargs):
        options = {
            "pr": 1469,
            "repo": "oahcom/AiMemoryBrainArchitecture",
            "token": "test-token",
            "root": self.root,
            "graphql": self.fake,
            "sleep": self.sleep,
            "retries": 5,
            "retry_delay": 0,
            "min_age_seconds": 600,
            "now": lambda: self.current_time,
            "require_test_merge": True,
        }
        options.update(kwargs)
        return checker.evaluate_pr(**options)


class EvaluationTests(AuditTestCase):

    def test_all_green_is_executed(self):
        result = self.evaluate()

        self.assertEqual(result["verdict"], "EXECUTED")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 0)
        self.assertEqual(len(result["checks"]), len(self.contexts))
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["failed"], [])
        self.assertEqual(result["pending"], [])
        self.assertEqual(result["merge_ref_fresh"], True)
        self.assertEqual(self.fake.queries, 1)
        self.assertEqual(
            self.fake.calls[0][1]["mergeRef"], "refs/pull/1469/merge"
        )

    def test_latest_run_is_selected_by_started_at_not_list_order(self):
        name = self.contexts[0]

        self.runs.extend([
            make_run(
                name,
                conclusion="SUCCESS",
                started_at="2026-11-27T11:00:00Z",
                run_id=101,
            ),
            make_run(
                name,
                conclusion="FAILURE",
                started_at="2026-11-27T09:00:00Z",
                run_id=100,
            ),
        ])

        result = self.evaluate()

        self.assertEqual(result["verdict"], "EXECUTED")
        selected = next(
            item for item in result["checks"] if item["name"] == name
        )
        self.assertEqual(selected["run_id"], 101)
        self.assertEqual(selected["conclusion"], "success")

    def test_queued_null_started_at_overrides_older_completed_success(self):
        name = self.contexts[0]
        old_success = make_run(
            name,
            status="COMPLETED",
            conclusion="SUCCESS",
            started_at="2026-11-27T11:00:00Z",
            run_id=201,
        )
        new_queued = make_run(
            name,
            status="QUEUED",
            conclusion=None,
            started_at=None,
            run_id=202,
        )
        new_queued["startedAt"] = None
        for pair in ([old_success, new_queued], [new_queued, old_success]):
            self.runs[:] = [r for r in self.runs if r.get("name") != name] + pair
            result = self.evaluate()
            self.assertEqual(result["verdict"], "INCOMPLETE")
            self.assertEqual(result["pending"], [name])

    def test_equal_started_at_breaks_tie_by_database_id_order_independently(self):
        name = self.contexts[0]
        ts = "2026-11-27T11:00:00Z"
        older_success = make_run(
            name, status="COMPLETED", conclusion="SUCCESS", started_at=ts, run_id=301
        )
        newer_failure = make_run(
            name, status="COMPLETED", conclusion="FAILURE", started_at=ts, run_id=302
        )
        for pair in ([older_success, newer_failure], [newer_failure, older_success]):
            self.runs[:] = [r for r in self.runs if r.get("name") != name] + pair
            result = self.evaluate()
            self.assertEqual(result["verdict"], "FAILED")
            self.assertEqual(result["failed"], [name])

        older_failure = make_run(
            name, status="COMPLETED", conclusion="FAILURE", started_at=ts, run_id=401
        )
        newer_success = make_run(
            name, status="COMPLETED", conclusion="SUCCESS", started_at=ts, run_id=402
        )
        for pair in ([older_failure, newer_success], [newer_success, older_failure]):
            self.runs[:] = [r for r in self.runs if r.get("name") != name] + pair
            result = self.evaluate()
            self.assertEqual(result["verdict"], "EXECUTED")
            self.assertEqual(result["failed"], [])

    def test_equal_started_at_and_missing_database_id_fails_closed(self):
        name = self.contexts[0]
        ts = "2026-11-27T11:00:00Z"
        run_success = make_run(
            name, status="COMPLETED", conclusion="SUCCESS", started_at=ts, run_id=None
        )
        run_failure = make_run(
            name, status="COMPLETED", conclusion="FAILURE", started_at=ts, run_id=None
        )
        for pair in ([run_success, run_failure], [run_failure, run_success]):
            self.runs[:] = [r for r in self.runs if r.get("name") != name] + pair
            result = self.evaluate()
            self.assertEqual(result["verdict"], "FAILED")
            self.assertEqual(result["failed"], [name])

    def test_invalid_database_id_is_incomplete(self):
        name = self.contexts[0]
        for bad_id in ("not-an-int", True):
            bad_run = make_run(name, run_id=bad_id)
            self.runs[:] = [r for r in self.runs if r.get("name") != name] + [bad_run]
            result = self.evaluate()
            self.assertEqual(result["verdict"], "INCOMPLETE")

    def test_in_progress_run_is_incomplete(self):
        name = self.contexts[1]
        self.runs[1] = make_run(
            name, status="IN_PROGRESS", conclusion=None
        )

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(result["pending"], [name])
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["reason"], "pending")

    def test_completed_failure_is_failed_not_absent(self):
        name = self.contexts[-1]
        self.runs[-1] = make_run(name, conclusion="FAILURE")

        result = self.evaluate()

        self.assertEqual(result["verdict"], "FAILED")
        self.assertEqual(result["failed"], [name])
        self.assertEqual(result["missing"], [])
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)

    def test_skipped_conclusion_is_rejected_not_success(self):
        # A skipped job reports Success to branch protection, so the auditor
        # must reject it explicitly rather than inherit that verdict.
        self.runs[0] = make_run(self.contexts[0], conclusion="SKIPPED")

        result = self.evaluate()

        self.assertEqual(result["verdict"], "FAILED")
        self.assertIn(self.contexts[0], result["failed"])

    def test_neutral_conclusion_is_rejected_not_success(self):
        self.runs[1] = make_run(self.contexts[1], conclusion="NEUTRAL")

        result = self.evaluate()

        self.assertEqual(result["verdict"], "FAILED")
        self.assertIn(self.contexts[1], result["failed"])

    def test_missing_context_young_head_is_not_yet_scheduled(self):
        missing = self.contexts[-1]
        self.set_runs(
            run for run in self.runs if run["name"] != missing
        )

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 2)
        self.assertEqual(result["missing"], [missing])
        self.assertEqual(result["reason"], "not-yet-scheduled")
        self.assertEqual(result["head_age_seconds"], 30)
        self.assertEqual(
            result["head_age_source"], "commit.committedDate"
        )

    def test_missing_run_old_head_is_absent(self):
        missing = self.contexts[2]
        self.set_runs(
            run for run in self.runs if run["name"] != missing
        )
        self.fake.prs[1469] = PR(
            1469, runs=self.runs, age=1200, now=self.current_time
        )

        result = self.evaluate()

        self.assertEqual(result["verdict"], "ABSENT")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)
        self.assertEqual(result["missing"], [missing])
        self.assertEqual(result["head_age_seconds"], 1200)
        self.assertIsNone(result["reason"])

    def test_dirty_head_is_stale_without_reading_checks(self):
        self.fake.prs[1469] = PR(
            1469, mergeable="CONFLICTING", runs=[], now=self.current_time
        )

        result = self.evaluate()

        self.assertEqual(result["verdict"], "STALE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)
        self.assertEqual(result["stale"], self.contexts)
        self.assertEqual(result["missing"], [])
        self.assertEqual(self.fake.queries, 1)

    def test_unknown_after_retries_is_incomplete(self):
        self.fake.prs[1469] = PR(
            1469, mergeable="UNKNOWN", runs=self.runs, now=self.current_time
        )

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(result["retries_used"], 5)
        self.assertEqual(self.fake.queries, 6)
        self.assertEqual(self.sleep.call_count, 5)
        self.assertEqual(result["mergeable_state"], "unknown")
        self.assertEqual(result["reason"], "unknown-state")

    def test_head_change_during_unknown_retry_is_incomplete(self):
        self.fake.sequence[1469] = [
            PR(1469, mergeable="UNKNOWN", now=self.current_time).page(None),
            PR(
                1469,
                head="b" * 40,
                mergeable="MERGEABLE",
                now=self.current_time,
            ).page(None),
        ]

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertIn("head changed", result["error"])

    def test_missing_token_is_incomplete_without_api_call(self):
        result = self.evaluate(token=None, graphql=None)

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 2)
        self.assertEqual(self.fake.queries, 0)
        self.assertEqual(result["reason"], "api-error")

    def test_declaration_parse_failure_is_incomplete(self):
        doc = self.root / checker.DOC_PATH
        doc.write_text("no declaration here\n", encoding="utf-8")

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 2)
        self.assertEqual(self.fake.queries, 0)

    def test_unreadable_commit_date_falls_back_to_updated_at(self):
        self.fake.prs[1469] = PR(
            1469,
            runs=self.runs[:-1],
            committed_age=None,
            updated_age=30,
            now=self.current_time,
        )

        result = self.evaluate()

        self.assertEqual(result["head_age_source"], "pull.updatedAt")
        self.assertEqual(result["head_age_seconds"], 30)
        self.assertEqual(result["reason"], "not-yet-scheduled")

    def test_unparseable_timestamps_are_incomplete(self):
        self.fake.prs[1469] = PR(
            1469,
            runs=self.runs[:-1],
            committed_age=None,
            now=self.current_time,
        )
        node = self.fake.prs[1469].page(None)
        node["commits"]["nodes"][0]["commit"]["committedDate"] = "not-a-date"
        node["updatedAt"] = "also-not-a-date"
        node["headRef"] = None
        self.fake.raw_prs[1469] = node

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(result["reason"], "api-error")
        self.assertIn("head age", result["error"])

    def test_check_run_evidence_bound_to_other_oid_is_incomplete(self):
        self.fake.prs[1469] = PR(
            1469,
            runs=self.runs,
            commit_oid="f" * 40,
            now=self.current_time,
        )

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertIn("bound to", result["error"])

    def test_pull_payload_bound_to_other_number_is_incomplete(self):
        node = PR(999, runs=self.runs, now=self.current_time).page(None)
        self.fake.raw_prs[1469] = node

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertIn("bound to", result["error"])

    def test_missing_head_sha_is_incomplete(self):
        node = PR(1469, runs=self.runs, now=self.current_time).page(None)
        node["headRefOid"] = None
        self.fake.raw_prs[1469] = node

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertIn("headRefOid", result["error"])

    def test_unknown_mergeable_value_is_incomplete(self):
        self.fake.prs[1469] = PR(
            1469, mergeable="SOMETHING_ELSE", now=self.current_time
        )

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertIn("mergeable", result["error"])

    def test_api_exception_is_incomplete_not_absent(self):
        def exploding(query, variables):
            raise OSError("simulated network failure")

        result = self.evaluate(graphql=exploding)

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(result["reason"], "api-error")
        self.assertIn("simulated network failure", result["error"])

    def test_contexts_not_a_list_is_incomplete(self):
        self.fake.prs[1469] = PR(
            1469,
            pages={
                None: {
                    "nodes": {"not": "a list"},
                    "pageInfo": {"hasNextPage": False, "endCursor": None},
                }
            },
            now=self.current_time,
        )

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertIn("not a list", result["error"])

    def test_non_object_check_run_is_incomplete(self):
        self.fake.prs[1469] = PR(
            1469,
            runs=list(self.runs) + ["not-a-check-run"],
            now=self.current_time,
        )

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertIn("non-object", result["error"])

    def test_check_run_without_name_is_incomplete(self):
        self.fake.prs[1469] = PR(
            1469,
            runs=list(self.runs) + [{"__typename": "CheckRun", "status": "COMPLETED"}],
            now=self.current_time,
        )

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertIn("name", result["error"])

    def test_unknown_status_context_type_is_incomplete(self):
        self.fake.prs[1469] = PR(
            1469,
            runs=list(self.runs) + [{
                "__typename": "DeploymentStatus",
                "name": "deploy",
                "status": "COMPLETED",
                "conclusion": "SUCCESS",
            }],
            now=self.current_time,
        )

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertIn("DeploymentStatus", result["error"])

    def test_missing_typename_is_incomplete(self):
        for bad_run in (
            {
                "name": "missing-typename-key",
                "status": "COMPLETED",
                "conclusion": "SUCCESS",
            },
            {
                "__typename": None,
                "name": "null-typename",
                "status": "COMPLETED",
                "conclusion": "SUCCESS",
            },
        ):
            with self.subTest(bad_run=bad_run):
                self.fake.prs[1469] = PR(
                    1469,
                    runs=list(self.runs) + [bad_run],
                    now=self.current_time,
                )

                result = self.evaluate()

                self.assertEqual(result["verdict"], "INCOMPLETE")
                self.assertIn("unexpected status context type None", result["error"])

    def test_declared_contexts_error_branches_raise_incomplete_with_doc_path(self):
        cases = (
            ("missing marker", "no marker here\n"),
            ("missing opening fence", "<!-- declared-check-contexts -->\nno fence\n"),
            ("empty fence", "<!-- declared-check-contexts -->\n```\n```\n"),
            (
                "duplicate contexts",
                "<!-- declared-check-contexts -->\n```\nctx-a\nctx-a\n```\n",
            ),
        )
        for label, doc_text in cases:
            with self.subTest(label=label):
                with self.assertRaises(checker.IncompleteError) as ctx:
                    checker.declared_contexts(doc_text)
                self.assertIn(str(checker.DOC_PATH), str(ctx.exception))

    def test_print_human_writes_error_to_stderr(self):
        import io
        from contextlib import redirect_stderr, redirect_stdout

        out, err = io.StringIO(), io.StringIO()
        result = checker._result("INCOMPLETE", error="boom-detail")
        with redirect_stdout(out), redirect_stderr(err):
            checker.print_human(result)
        self.assertIn("Error: boom-detail", err.getvalue())

    def test_legacy_status_context_is_ignored(self):
        self.fake.prs[1469] = PR(
            1469,
            runs=list(self.runs) + [{
                "__typename": "StatusContext",
                "context": "continuous-integration/legacy",
                "state": "SUCCESS",
            }],
            now=self.current_time,
        )

        result = self.evaluate()

        self.assertEqual(result["verdict"], "EXECUTED")

    def test_expected_app_id_filters_foreign_runs(self):
        self.fake.prs[1469] = PR(
            1469,
            runs=[
                make_run(run["name"], run_id=run["databaseId"], app_id=1)
                for run in self.runs
            ],
            now=self.current_time,
        )

        result = self.evaluate(expected_app_id=999)

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(result["missing"], self.contexts)
        self.assertEqual(result["reason"], "not-yet-scheduled")

    def test_expected_app_id_accepts_matching_runs(self):
        self.fake.prs[1469] = PR(
            1469,
            runs=[
                make_run(run["name"], run_id=run["databaseId"], app_id=42)
                for run in self.runs
            ],
            now=self.current_time,
        )

        result = self.evaluate(expected_app_id=42)

        self.assertEqual(result["verdict"], "EXECUTED")


class PaginationTests(AuditTestCase):

    def test_check_run_pagination_collects_every_page(self):
        half = len(self.contexts) // 2
        first = list(self.runs[:half])
        second = list(self.runs[half:])
        self.fake.prs[1469] = PR(
            1469,
            pages={
                None: context_page(first, True, "cursor-1"),
                "cursor-1": context_page(second, False, None),
            },
            now=self.current_time,
        )

        result = self.evaluate()

        self.assertEqual(result["verdict"], "EXECUTED")
        self.assertEqual(
            [check["name"] for check in result["checks"]],
            self.contexts,
        )
        self.assertEqual(self.fake.queries, 2)

    def test_pagination_without_cursor_is_incomplete(self):
        self.fake.prs[1469] = PR(
            1469,
            pages={
                None: context_page(list(self.runs), True, None),
            },
            now=self.current_time,
        )

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertIn("endCursor", result["error"])
        self.assertNotEqual(result["verdict"], "EXECUTED")

    def test_pagination_without_page_info_is_incomplete(self):
        self.fake.prs[1469] = PR(
            1469,
            pages={None: {"nodes": list(self.runs)}},
            now=self.current_time,
        )

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertIn("pageInfo", result["error"])

    def test_check_run_pagination_limit_is_incomplete(self):
        endless = {
            None: context_page(list(self.runs), True, "cursor-1"),
            "cursor-1": context_page(list(self.runs), True, "cursor-2"),
        }
        self.fake.prs[1469] = PR(
            1469, pages=endless, now=self.current_time
        )

        with patch.object(checker, "CHECK_RUNS_PAGE_LIMIT", 1):
            result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertIn("pagination exceeded", result["error"])

    def test_open_pull_requests_keeps_every_number_across_pages(self):
        self.fake.open_pages = [
            {
                "nodes": [{"number": 11}, {"number": 12}],
                "pageInfo": {"hasNextPage": True, "endCursor": "1"},
            },
            {
                "nodes": [{"number": 13}],
                "pageInfo": {"hasNextPage": False, "endCursor": None},
            },
        ]

        numbers = checker.open_pull_requests(
            repo="oahcom/AiMemoryBrainArchitecture",
            token="test-token",
            graphql=self.fake,
        )

        self.assertEqual(numbers, [11, 12, 13])
        self.assertEqual(self.fake.queries, 2)

    def test_open_pull_requests_without_cursor_is_incomplete(self):
        self.fake.open_pages = [
            {
                "nodes": [{"number": 11}],
                "pageInfo": {"hasNextPage": True, "endCursor": None},
            },
        ]

        with self.assertRaises(checker.IncompleteError) as ctx:
            checker.open_pull_requests(
                repo="oahcom/AiMemoryBrainArchitecture",
                token="test-token",
                graphql=self.fake,
            )

        self.assertIn("endCursor", str(ctx.exception))

    def test_open_pull_requests_invalid_node_is_incomplete(self):
        self.fake.open_pages = [
            {
                "nodes": [{"number": "11"}],
                "pageInfo": {"hasNextPage": False, "endCursor": None},
            },
        ]

        with self.assertRaises(checker.IncompleteError) as ctx:
            checker.open_pull_requests(
                repo="oahcom/AiMemoryBrainArchitecture",
                token="test-token",
                graphql=self.fake,
            )

        self.assertIn("valid number", str(ctx.exception))

    def test_open_pull_requests_duplicate_is_incomplete(self):
        self.fake.open_pages = [
            {
                "nodes": [{"number": 11}, {"number": 12}],
                "pageInfo": {"hasNextPage": True, "endCursor": "1"},
            },
            {
                "nodes": [{"number": 11}],
                "pageInfo": {"hasNextPage": False, "endCursor": None},
            },
        ]

        with self.assertRaises(checker.IncompleteError) as ctx:
            checker.open_pull_requests(
                repo="oahcom/AiMemoryBrainArchitecture",
                token="test-token",
                graphql=self.fake,
            )

        self.assertIn("duplicates", str(ctx.exception))

    def test_open_pull_requests_page_limit_is_incomplete(self):
        self.fake.open_pages = [
            {
                "nodes": [{"number": 11 + index}],
                "pageInfo": {"hasNextPage": True, "endCursor": str(index + 1)},
            }
            for index in range(3)
        ]

        with patch.object(checker, "OPEN_PR_PAGE_LIMIT", 2):
            with self.assertRaises(checker.IncompleteError) as ctx:
                checker.open_pull_requests(
                    repo="oahcom/AiMemoryBrainArchitecture",
                    token="test-token",
                    graphql=self.fake,
                )

        self.assertIn("exceeded", str(ctx.exception))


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
