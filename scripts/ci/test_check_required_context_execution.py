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

    def test_in_progress_run_is_incomplete(self):
        name = self.contexts[3]
        self.runs[3] = make_run(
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
        missing = self.contexts[5]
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
            runs=list(self.runs) + [{"status": "COMPLETED"}],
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


class MergeWitnessTests(AuditTestCase):

    def test_fresh_merge_commit_keeps_executed(self):
        result = self.evaluate_pr()

        self.assertEqual(result["verdict"], "EXECUTED")
        self.assertEqual(result["merge_ref_fresh"], True)
        self.assertEqual(result["merge_sha"], "b" * 40)
        self.assertEqual(result["merge_ref_head_sha"], "a" * 40)

    def test_stale_merge_commit_blocks_even_when_head_is_green(self):
        self.fake.prs[1469] = PR(
            1469,
            runs=self.runs,
            merge_parents=["c" * 40, "d" * 40],
            now=self.current_time,
        )

        result = self.evaluate_pr()

        self.assertEqual(result["verdict"], "MERGE_REF_STALE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)
        self.assertEqual(result["merge_ref_fresh"], False)
        self.assertEqual(result["reason"], "merge-ref-unsynchronised")
        self.assertEqual(result["stale"], self.contexts)

    def test_mergeable_flag_is_not_accepted_as_witness(self):
        # mergeable=MERGEABLE says nothing about which head the merge result
        # was built from; only the second parent is witness evidence.
        self.fake.prs[1469] = PR(
            1469,
            mergeable="MERGEABLE",
            runs=self.runs,
            merge_parents=["c" * 40, "d" * 40],
            now=self.current_time,
        )

        result = self.evaluate_pr()

        self.assertNotEqual(result["verdict"], "EXECUTED")
        self.assertEqual(result["verdict"], "MERGE_REF_STALE")

    def test_absent_merge_commit_blocks_as_unavailable(self):
        self.fake.prs[1469] = PR(
            1469, runs=self.runs, merge=False, now=self.current_time
        )

        result = self.evaluate_pr()

        self.assertEqual(result["verdict"], "MERGE_REF_UNAVAILABLE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)
        self.assertIsNone(result["merge_ref_fresh"])
        self.assertIn("merge", result["error"])

    def test_single_parent_merge_commit_is_stale(self):
        self.fake.prs[1469] = PR(
            1469,
            runs=self.runs,
            merge_parents=["c" * 40],
            now=self.current_time,
        )

        result = self.evaluate_pr()

        self.assertEqual(result["verdict"], "MERGE_REF_STALE")
        self.assertEqual(result["merge_ref_fresh"], False)

    def test_unreadable_second_parent_is_unavailable(self):
        self.fake.prs[1469] = PR(
            1469,
            runs=self.runs,
            merge_parents=["c" * 40, None],
            now=self.current_time,
        )

        result = self.evaluate_pr()

        self.assertEqual(result["verdict"], "MERGE_REF_UNAVAILABLE")
        self.assertIsNone(result["merge_ref_fresh"])

    def test_dirty_head_keeps_stale_and_reports_witness(self):
        self.fake.prs[1469] = PR(
            1469,
            mergeable="CONFLICTING",
            runs=[],
            merge=False,
            now=self.current_time,
        )

        result = self.evaluate_pr()

        self.assertEqual(result["verdict"], "STALE")
        self.assertIsNone(result["merge_ref_fresh"])

    def test_without_require_test_merge_witness_does_not_change_verdict(self):
        self.fake.prs[1469] = PR(
            1469,
            runs=self.runs,
            merge_parents=["c" * 40, "d" * 40],
            now=self.current_time,
        )

        result = self.evaluate()

        self.assertEqual(result["verdict"], "EXECUTED")
        self.assertEqual(result["merge_ref_fresh"], False)


class GraphQLClientTests(unittest.TestCase):

    def make_client(self, responses, **kwargs):
        calls = []

        def transport(query, variables, token):
            calls.append((query, variables, token))
            item = responses.pop(0)

            if isinstance(item, Exception):
                raise item

            return item

        client = checker.GraphQLClient(
            "test-token",
            transport=transport,
            sleep=kwargs.pop("sleep", Mock()),
            clock=kwargs.pop("clock", lambda: 1000.0),
            **kwargs,
        )
        return client, calls

    def test_primary_rate_limit_honours_reset_and_terminates(self):
        sleep = Mock()
        client, calls = self.make_client(
            [
                (
                    403,
                    {
                        "x-ratelimit-remaining": "0",
                        "x-ratelimit-reset": "1003",
                    },
                    {"message": "API rate limit exceeded"},
                ),
                (
                    403,
                    {
                        "x-ratelimit-remaining": "0",
                        "x-ratelimit-reset": "1003",
                    },
                    {"message": "API rate limit exceeded"},
                ),
            ],
            sleep=sleep,
            max_attempts=2,
        )

        with self.assertRaises(checker.IncompleteError) as ctx:
            client("query Q { rateLimit { remaining } }", {})

        self.assertEqual(sleep.call_args_list, [call(3.0)])
        self.assertEqual(len(calls), 2)
        self.assertIn("gave up", str(ctx.exception))

    def test_rate_limit_reset_beyond_bound_fails_fast(self):
        sleep = Mock()
        client, calls = self.make_client(
            [
                (
                    403,
                    {
                        "x-ratelimit-remaining": "0",
                        "x-ratelimit-reset": "4000",
                    },
                    {"message": "API rate limit exceeded"},
                ),
            ],
            sleep=sleep,
            max_attempts=3,
            max_wait=60.0,
        )

        with self.assertRaises(checker.IncompleteError) as ctx:
            client("query Q { rateLimit { remaining } }", {})

        self.assertEqual(len(calls), 1)
        sleep.assert_not_called()
        self.assertIn("bounded", str(ctx.exception))

    def test_secondary_rate_limit_honours_retry_after(self):
        sleep = Mock()
        client, _ = self.make_client(
            [
                (
                    403,
                    {"retry-after": "7"},
                    {"message": "You have exceeded a secondary rate limit"},
                ),
                (200, {}, {"data": {"ok": 1}}),
            ],
            sleep=sleep,
        )

        self.assertEqual(client("query Q { x }", {}), {"ok": 1})
        self.assertEqual(sleep.call_args_list, [call(7.0)])

    def test_transient_500_is_retried_with_bounded_backoff(self):
        sleep = Mock()
        client, calls = self.make_client(
            [
                (503, {}, None),
                (200, {}, {"data": {"ok": 2}}),
            ],
            sleep=sleep,
            retry_delay=1.5,
        )

        self.assertEqual(client("query Q { x }", {}), {"ok": 2})
        self.assertEqual(len(calls), 2)
        self.assertEqual(sleep.call_args_list, [call(1.5)])

    def test_retries_exhausted_is_incomplete(self):
        client, calls = self.make_client(
            [(502, {}, None), (502, {}, None), (502, {}, None)],
            max_attempts=3,
            retry_delay=0.0,
        )

        with self.assertRaises(checker.IncompleteError) as ctx:
            client("query Q { x }", {})

        self.assertEqual(len(calls), 3)
        self.assertIn("502", str(ctx.exception))

    def test_graphql_errors_are_incomplete_not_retried(self):
        client, calls = self.make_client(
            [
                (
                    200,
                    {},
                    {
                        "errors": [
                            {
                                "type": "FORBIDDEN",
                                "message": "Resource not accessible",
                            }
                        ]
                    },
                )
            ]
        )

        with self.assertRaises(checker.IncompleteError) as ctx:
            client("query Q { x }", {})

        self.assertEqual(len(calls), 1)
        self.assertIn("Resource not accessible", str(ctx.exception))

    def test_rate_limited_error_in_payload_is_retried(self):
        sleep = Mock()
        client, calls = self.make_client(
            [
                (
                    200,
                    {},
                    {
                        "errors": [
                            {
                                "type": "RATE_LIMITED",
                                "message": "API rate limit exceeded",
                            }
                        ]
                    },
                ),
                (200, {}, {"data": {"ok": 3}}),
            ],
            sleep=sleep,
        )

        self.assertEqual(client("query Q { x }", {}), {"ok": 3})
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(sleep.call_args_list), 1)

    def test_missing_data_object_is_incomplete(self):
        client, calls = self.make_client([(200, {}, {"data": None})])

        with self.assertRaises(checker.IncompleteError) as ctx:
            client("query Q { x }", {})

        self.assertEqual(len(calls), 1)
        self.assertIn("data object", str(ctx.exception))

    def test_non_object_payload_is_incomplete(self):
        client, _ = self.make_client([(200, {}, ["not", "an", "object"])])

        with self.assertRaises(checker.IncompleteError) as ctx:
            client("query Q { x }", {})

        self.assertIn("JSON object", str(ctx.exception))

    def test_http_403_without_rate_limit_is_not_retried(self):
        client, calls = self.make_client(
            [(403, {}, {"message": "Resource not accessible by token"})]
        )

        with self.assertRaises(checker.IncompleteError) as ctx:
            client("query Q { x }", {})

        self.assertEqual(len(calls), 1)
        self.assertIn("403", str(ctx.exception))

    def test_transport_posts_bearer_query_to_graphql_endpoint(self):
        with patch.object(
            checker.urllib.request,
            "urlopen",
            return_value=FakeResponse({"data": {"ok": 1}}),
        ) as mocked:
            client = checker.GraphQLClient("secret-token")
            self.assertEqual(client("query Q { x }", {"a": 1}), {"ok": 1})

        request = mocked.call_args[0][0]
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(
            request.full_url, "https://api.github.com/graphql"
        )
        self.assertEqual(
            request.headers.get("Authorization"), "Bearer secret-token"
        )
        self.assertEqual(
            json.loads(request.data.decode("utf-8")),
            {"query": "query Q { x }", "variables": {"a": 1}},
        )

    def test_http_error_body_is_parsed_for_the_retry_decision(self):
        error = urllib.error.HTTPError(
            "https://api.github.com/graphql",
            403,
            "Forbidden",
            {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1001"},
            io.BytesIO(b'{"message": "API rate limit exceeded"}'),
        )
        sleep = Mock()

        with patch.object(
            checker.urllib.request, "urlopen", side_effect=error
        ):
            client = checker.GraphQLClient(
                "secret-token", sleep=sleep, clock=lambda: 1000.0,
                max_attempts=2,
            )
            with self.assertRaises(checker.IncompleteError):
                client("query Q { x }", {})

        self.assertEqual(sleep.call_args_list, [call(1.0)])


class CommandLineTests(AuditTestCase):

    def run_main(self, argv):
        with patch.dict(
            os.environ, {"GITHUB_TOKEN": "test-token"}, clear=False
        ), patch.object(
            checker, "GraphQLClient", side_effect=lambda *a, **k: self.fake
        ):
            return checker.main(argv)

    def green(self, number, head="a" * 40):
        return PR(
            number,
            head=head,
            runs=[
                make_run(name, run_id=index + 1)
                for index, name in enumerate(self.contexts)
            ],
            now=self.current_time,
        )

    def test_single_pr_mode_is_unchanged(self):
        buffer = io.StringIO()

        with redirect_stdout(buffer):
            code = self.run_main(["--pr", "1469", "--json"])

        payload = json.loads(buffer.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(payload["verdict"], "EXECUTED")
        self.assertEqual(payload["head_sha"], "a" * 40)

    def test_single_pr_mode_reports_incomplete_as_exit_2(self):
        self.fake.prs[1469] = PR(
            1469, mergeable="UNKNOWN", now=self.current_time
        )

        with redirect_stdout(io.StringIO()):
            code = self.run_main(
                ["--pr", "1469", "--retries", "0", "--json"]
            )

        self.assertEqual(code, 2)

    def test_all_open_readiness_failure_exits_1(self):
        failing = self.green(12)
        failing.runs[0] = make_run(self.contexts[0], conclusion="FAILURE")
        self.fake.open_pages = [{
            "nodes": [{"number": 11}, {"number": 12}],
            "pageInfo": {"hasNextPage": False, "endCursor": None},
        }]
        self.fake.prs[11] = self.green(11)
        self.fake.prs[12] = failing

        with redirect_stdout(io.StringIO()):
            code = self.run_main(
                [
                    "--all-open", "--require-test-merge", "--json",
                    "--max-workers", "1", "--retry-delay", "0",
                ]
            )

        self.assertEqual(code, 1)

    def test_all_open_audit_integrity_failure_exits_2(self):
        self.fake.open_pages = [{
            "nodes": [{"number": 11}, {"number": 12}],
            "pageInfo": {"hasNextPage": False, "endCursor": None},
        }]
        self.fake.prs[11] = self.green(11)
        self.fake.prs[12] = PR(
            12, mergeable="UNKNOWN", now=self.current_time
        )

        with redirect_stdout(io.StringIO()):
            code = self.run_main(
                [
                    "--all-open", "--require-test-merge", "--json",
                    "--max-workers", "1", "--retries", "0",
                    "--retry-delay", "0",
                ]
            )

        self.assertEqual(code, 2)

    def test_all_open_listing_failure_exits_2(self):
        self.fake.open_error = checker.IncompleteError("HTTP 403")

        with redirect_stdout(io.StringIO()):
            code = self.run_main(["--all-open"])

        self.assertEqual(code, 2)

    def test_all_open_keeps_independent_verdicts_bound_to_each_pr(self):
        self.fake.open_pages = [{
            "nodes": [{"number": 11}, {"number": 12}],
            "pageInfo": {"hasNextPage": False, "endCursor": None},
        }]
        self.fake.prs[11] = self.green(11, head="a" * 40)
        self.fake.prs[12] = PR(
            12,
            head="e" * 40,
            runs=[
                make_run(name, run_id=index + 1)
                for index, name in enumerate(self.contexts)
            ],
            merge_parents=["c" * 40, "a" * 40],
            now=self.current_time,
        )

        buffer = io.StringIO()

        with redirect_stdout(buffer):
            code = self.run_main(
                [
                    "--all-open", "--require-test-merge", "--json",
                    "--max-workers", "2", "--retry-delay", "0",
                ]
            )

        results = json.loads(buffer.getvalue())
        self.assertEqual(code, 1)
        self.assertEqual([item["pr"] for item in results], [11, 12])
        self.assertEqual(results[0]["verdict"], "EXECUTED")
        self.assertEqual(results[0]["head_sha"], "a" * 40)
        self.assertEqual(results[1]["verdict"], "MERGE_REF_STALE")
        self.assertEqual(results[1]["head_sha"], "e" * 40)
        self.assertEqual(results[1]["merge_ref_head_sha"], "a" * 40)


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



class GraphQLClientResilienceAndConcurrencyTests(unittest.TestCase):
    """Regression tests for transient transport retries and thread-safe state."""

    def test_transient_transport_errors_retry_and_recover(self):
        import http.client
        import urllib.error

        attempts = iter(
            [
                urllib.error.URLError("temporary DNS failure"),
                http.client.IncompleteRead(b"partial"),
                (
                    200,
                    {},
                    {
                        "data": {
                            "ok": True,
                            "rateLimit": {"remaining": 4999, "cost": 1},
                        }
                    },
                ),
            ]
        )
        sleeps: list[float] = []

        def fake_transport(query, variables, token):
            item = next(attempts)
            if isinstance(item, BaseException):
                raise item
            return item

        client = checker.GraphQLClient(
            token="test-token",
            transport=fake_transport,
            sleep=sleeps.append,
            max_attempts=3,
            retry_delay=1.5,
            max_wait=30.0,
        )

        data = client.execute("query { ok }", {})

        self.assertEqual(data["ok"], True)
        self.assertEqual(client.requests, 3)
        self.assertEqual(sleeps, [1.5, 3.0])

    def test_transient_transport_error_exhausts_retries_fail_closed(self):
        sleeps: list[float] = []

        def always_timeout(query, variables, token):
            raise TimeoutError("read timed out")

        client = checker.GraphQLClient(
            token="test-token",
            transport=always_timeout,
            sleep=sleeps.append,
            max_attempts=3,
            retry_delay=1.0,
            max_wait=30.0,
        )

        with self.assertRaises(checker.IncompleteError) as ctx:
            client.execute("query { ok }", {})

        self.assertIn("transport failed after 3 attempt(s)", str(ctx.exception))
        self.assertEqual(client.requests, 3)
        self.assertEqual(sleeps, [1.0, 2.0])

    def test_concurrent_execute_preserves_request_count_and_rate_limit(self):
        from concurrent.futures import ThreadPoolExecutor

        def fake_transport(query, variables, token):
            return (
                200,
                {},
                {
                    "data": {
                        "n": variables["n"],
                        "rateLimit": {"remaining": 5000 - variables["n"]},
                    }
                },
            )

        client = checker.GraphQLClient(
            token="test-token",
            transport=fake_transport,
            max_attempts=1,
        )

        total = 64
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(
                pool.map(lambda i: client.execute("q", {"n": i}), range(total))
            )

        self.assertEqual(len(results), total)
        self.assertEqual(client.requests, total)
        self.assertIsInstance(client.last_rate_limit, dict)
        self.assertIn("remaining", client.last_rate_limit)

if __name__ == "__main__":
    unittest.main()
