#!/usr/bin/env python3
"""Shared offline test fixtures for test_check_required_context_execution*.

Split from scripts/ci/test_check_required_context_execution.py to keep each
module under the 1,000-line repository hygiene limit with zero assertion
weakening.
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock

_CI_DIR = str(Path(__file__).resolve().parent)
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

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
