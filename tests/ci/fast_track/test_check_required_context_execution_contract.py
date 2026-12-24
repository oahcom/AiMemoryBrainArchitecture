"""Stdlib-only contract unit tests for scripts/ci/check_required_context_execution.py."""

from __future__ import annotations

import contextlib
from datetime import datetime, timedelta, timezone
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ci import check_required_context_execution as checker

SCRIPT_PATH = REPO_ROOT / "scripts" / "ci" / "check_required_context_execution.py"
DEFAULT_HEAD = "a" * 40
DEFAULT_MERGE = "b" * 40
DEFAULT_BASE = "c" * 40
DEFAULT_CONTEXTS = ("gate-alpha", "gate-beta")
NOW = datetime(2026, 12, 24, 12, 0, 0, tzinfo=timezone.utc)


def _write_doc(root: Path, contexts: tuple[str, ...] = DEFAULT_CONTEXTS) -> None:
    doc = root / checker.DOC_PATH
    doc.parent.mkdir(parents=True, exist_ok=True)
    body = "\n".join(
        [
            "# Governance",
            "<!-- declared-check-contexts: test -->",
            "```text",
            *contexts,
            "```",
        ]
    )
    doc.write_text(body + "\n", encoding="utf-8")


def _check_run(
    name: str,
    *,
    status: str = "COMPLETED",
    conclusion: str | None = "SUCCESS",
    started_at: str | None = "2026-12-24T11:50:00Z",
    database_id: int | None = 1001,
    app_id: int | None = 15368,
) -> dict[str, Any]:
    run: dict[str, Any] = {
        "__typename": "CheckRun",
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "startedAt": started_at,
        "databaseId": database_id,
    }
    if app_id is not None:
        run["checkSuite"] = {"app": {"databaseId": app_id}}
    return run


def _pr_response(
    *,
    pr: int = 42,
    head_sha: str = DEFAULT_HEAD,
    mergeable: str = "MERGEABLE",
    runs: list[Any] | None = None,
    committed_date: str | None = "2026-12-24T11:00:00Z",
    updated_at: str | None = "2026-12-24T11:00:00Z",
    merge_ref: Any = "FRESH",
    has_next_page: bool = False,
    end_cursor: str | None = None,
) -> dict[str, Any]:
    if merge_ref == "FRESH":
        merge_obj: Any = {
            "oid": DEFAULT_MERGE,
            "parents": {"nodes": [{"oid": DEFAULT_BASE}, {"oid": head_sha}]},
        }
    elif merge_ref == "STALE":
        merge_obj = {
            "oid": DEFAULT_MERGE,
            "parents": {"nodes": [{"oid": DEFAULT_BASE}, {"oid": "f" * 40}]},
        }
    else:
        merge_obj = merge_ref

    commit_obj: dict[str, Any] = {
        "oid": head_sha,
        "statusCheckRollup": {
            "contexts": {
                "pageInfo": {
                    "hasNextPage": has_next_page,
                    "endCursor": end_cursor,
                },
                "nodes": runs if runs is not None else [],
            }
        },
    }
    if committed_date is not None:
        commit_obj["committedDate"] = committed_date

    pull_obj: dict[str, Any] = {
        "number": pr,
        "headRefOid": head_sha,
        "mergeable": mergeable,
        "commits": {"nodes": [{"commit": commit_obj}]},
    }
    if updated_at is not None:
        pull_obj["updatedAt"] = updated_at

    return {
        "repository": {
            "pullRequest": pull_obj,
            "mergeRef": merge_obj,
        },
        "rateLimit": {"remaining": 4999, "resetAt": "2026-12-24T13:00:00Z", "cost": 1},
    }


def _clean_env() -> dict[str, str]:
    env = dict(os.environ)
    env.pop("GITHUB_TOKEN", None)
    env.pop("GH_TOKEN", None)
    return env


class TestConstantsAndFacade(unittest.TestCase):
    def test_exit_codes_and_schedulable_states_contract(self) -> None:
        self.assertEqual(
            checker.EXIT_CODES,
            {
                "EXECUTED": 0,
                "ABSENT": 1,
                "STALE": 1,
                "FAILED": 1,
                "MERGE_REF_STALE": 1,
                "MERGE_REF_UNAVAILABLE": 1,
                "INCOMPLETE": 2,
            },
        )
        self.assertEqual(
            checker.SCHEDULABLE_STATES,
            {"clean", "unstable", "behind", "blocked"},
        )
        self.assertEqual(checker.DEFAULT_MIN_AGE_SECONDS, 600)
        self.assertEqual(checker.OPEN_PR_PAGE_LIMIT, 50)
        self.assertTrue(callable(checker.declared_contexts))
        self.assertTrue(callable(checker.print_human))
        self.assertTrue(issubclass(checker.IncompleteError, Exception))


class TestEvaluateValidationAndDocLoading(unittest.TestCase):
    def test_missing_token_and_negative_numeric_args_fail_closed(self) -> None:
        no_tok = checker.evaluate(pr=1, token=None)
        self.assertEqual(no_tok["verdict"], "INCOMPLETE")
        self.assertEqual(no_tok["reason"], "api-error")
        self.assertIn("GITHUB_TOKEN", no_tok["error"])

        for kwargs in (
            {"retries": -1},
            {"retry_delay": -0.1},
            {"min_age_seconds": -1.0},
        ):
            res = checker.evaluate(pr=1, token="tok", **kwargs)
            self.assertEqual(res["verdict"], "INCOMPLETE")
            self.assertEqual(res["reason"], "api-error")
            self.assertIn("non-negative", res["error"])

    def test_missing_or_malformed_doc_returns_incomplete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            missing = checker.evaluate(
                pr=1, token="tok", root=root, graphql=lambda q, v: {}
            )
            self.assertEqual(missing["verdict"], "INCOMPLETE")
            self.assertIn("cannot read required contexts", missing["error"])

            doc = root / checker.DOC_PATH
            doc.parent.mkdir(parents=True, exist_ok=True)
            doc.write_text("# No marker here\n", encoding="utf-8")
            malformed = checker.evaluate(
                pr=1, token="tok", root=root, graphql=lambda q, v: {}
            )
            self.assertEqual(malformed["verdict"], "INCOMPLETE")
            self.assertIn("declaration marker missing", malformed["error"])


class TestEvaluateMergeabilityAndRetries(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        _write_doc(self.root)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_executed_happy_path_populates_checks_and_merge_witness(self) -> None:
        runs = [_check_run("gate-alpha", database_id=10), _check_run("gate-beta", database_id=11)]
        res = checker.evaluate(
            pr=42,
            token="tok",
            root=self.root,
            graphql=lambda q, v: _pr_response(runs=runs),
            now=lambda: NOW,
        )
        self.assertEqual(res["verdict"], "EXECUTED")
        self.assertEqual(res["head_sha"], DEFAULT_HEAD)
        self.assertEqual(res["mergeable_state"], "clean")
        self.assertEqual(res["merge_sha"], DEFAULT_MERGE)
        self.assertEqual(res["merge_ref_head_sha"], DEFAULT_HEAD)
        self.assertIs(res["merge_ref_fresh"], True)
        self.assertEqual([c["name"] for c in res["checks"]], list(DEFAULT_CONTEXTS))
        self.assertEqual(res["missing"], [])
        self.assertEqual(res["failed"], [])
        self.assertEqual(res["pending"], [])

    def test_unknown_mergeable_retries_then_succeeds(self) -> None:
        runs = [_check_run("gate-alpha"), _check_run("gate-beta")]
        responses = iter(
            [
                _pr_response(mergeable="UNKNOWN", runs=[]),
                _pr_response(mergeable="UNKNOWN", runs=[]),
                _pr_response(mergeable="MERGEABLE", runs=runs),
            ]
        )
        sleeps: list[float] = []
        res = checker.evaluate(
            pr=42,
            token="tok",
            retries=3,
            retry_delay=1.5,
            root=self.root,
            graphql=lambda q, v: next(responses),
            sleep=sleeps.append,
            now=lambda: NOW,
        )
        self.assertEqual(res["verdict"], "EXECUTED")
        self.assertEqual(res["retries_used"], 2)
        self.assertEqual(sleeps, [1.5, 1.5])

    def test_unknown_mergeable_exhausted_returns_incomplete(self) -> None:
        sleeps: list[float] = []
        res = checker.evaluate(
            pr=42,
            token="tok",
            retries=2,
            retry_delay=0.25,
            root=self.root,
            graphql=lambda q, v: _pr_response(mergeable="UNKNOWN"),
            sleep=sleeps.append,
            now=lambda: NOW,
        )
        self.assertEqual(res["verdict"], "INCOMPLETE")
        self.assertEqual(res["reason"], "unknown-state")
        self.assertEqual(res["retries_used"], 2)
        self.assertEqual(sleeps, [0.25, 0.25])

    def test_head_change_during_unknown_retry_fails_closed(self) -> None:
        responses = iter(
            [
                _pr_response(mergeable="UNKNOWN", head_sha="1" * 40),
                _pr_response(mergeable="MERGEABLE", head_sha="2" * 40),
            ]
        )
        res = checker.evaluate(
            pr=42,
            token="tok",
            retries=2,
            retry_delay=0.0,
            root=self.root,
            graphql=lambda q, v: next(responses),
            sleep=lambda _: None,
            now=lambda: NOW,
        )
        self.assertEqual(res["verdict"], "INCOMPLETE")
        self.assertEqual(res["reason"], "api-error")
        self.assertIn("PR head changed", res["error"])

    def test_conflicting_mergeable_is_stale_and_supersedes_runs(self) -> None:
        runs = [_check_run("gate-alpha"), _check_run("gate-beta")]
        res = checker.evaluate(
            pr=42,
            token="tok",
            root=self.root,
            graphql=lambda q, v: _pr_response(mergeable="CONFLICTING", runs=runs),
            now=lambda: NOW,
        )
        self.assertEqual(res["verdict"], "STALE")
        self.assertEqual(res["mergeable_state"], "dirty")
        self.assertEqual(res["stale"], list(DEFAULT_CONTEXTS))


class TestEvaluateCheckRunsAndAge(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        _write_doc(self.root)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_status_context_ignored_and_unknown_typename_rejected(self) -> None:
        runs = [
            {"__typename": "StatusContext", "context": "gate-alpha", "state": "SUCCESS"},
            _check_run("gate-beta"),
        ]
        res = checker.evaluate(
            pr=42,
            token="tok",
            min_age_seconds=60,
            root=self.root,
            graphql=lambda q, v: _pr_response(runs=runs),
            now=lambda: NOW,
        )
        self.assertEqual(res["verdict"], "ABSENT")
        self.assertEqual(res["missing"], ["gate-alpha"])

        bad = checker.evaluate(
            pr=42,
            token="tok",
            root=self.root,
            graphql=lambda q, v: _pr_response(runs=[{"__typename": "MysteryRun"}]),
            now=lambda: NOW,
        )
        self.assertEqual(bad["verdict"], "INCOMPLETE")
        self.assertIn("unexpected status context type", bad["error"])

    def test_malformed_check_run_fields_fail_closed(self) -> None:
        bad_cases = [
            (["not-a-dict"], "non-object entry"),
            ([{"__typename": "CheckRun", "name": ""}], "no valid name"),
            ([_check_run("gate-alpha", started_at=12345)], "invalid startedAt"),  # type: ignore[arg-type]
            ([_check_run("gate-alpha", database_id=True)], "invalid databaseId"),  # type: ignore[arg-type]
        ]
        for runs, expected_msg in bad_cases:
            res = checker.evaluate(
                pr=42,
                token="tok",
                root=self.root,
                graphql=lambda q, v, r=runs: _pr_response(runs=r),
                now=lambda: NOW,
            )
            self.assertEqual(res["verdict"], "INCOMPLETE")
            self.assertIn(expected_msg, res["error"])

    def test_expected_app_id_filters_out_spoofed_runs(self) -> None:
        runs = [
            _check_run("gate-alpha", app_id=99999),
            _check_run("gate-beta", app_id=15368),
        ]
        res = checker.evaluate(
            pr=42,
            token="tok",
            expected_app_id=15368,
            min_age_seconds=60,
            root=self.root,
            graphql=lambda q, v: _pr_response(runs=runs),
            now=lambda: NOW,
        )
        self.assertEqual(res["verdict"], "ABSENT")
        self.assertEqual(res["missing"], ["gate-alpha"])

    def test_recency_key_prioritizes_active_then_started_at_then_id_then_fail_closed(self) -> None:
        # 1. Active run (startedAt=None) beats completed success regardless of order
        active_beats_completed = [
            _check_run("gate-alpha", status="IN_PROGRESS", conclusion=None, started_at=None, database_id=20),
            _check_run("gate-alpha", status="COMPLETED", conclusion="SUCCESS", started_at="2026-12-24T11:55:00Z", database_id=10),
            _check_run("gate-beta"),
        ]
        res1 = checker.evaluate(
            pr=42,
            token="tok",
            root=self.root,
            graphql=lambda q, v: _pr_response(runs=active_beats_completed),
            now=lambda: NOW,
        )
        self.assertEqual(res1["verdict"], "INCOMPLETE")
        self.assertEqual(res1["reason"], "pending")
        self.assertEqual(res1["pending"], ["gate-alpha"])

        # 2. Same startedAt: higher databaseId wins
        higher_id_wins = [
            _check_run("gate-alpha", conclusion="SUCCESS", started_at="2026-12-24T11:55:00Z", database_id=50),
            _check_run("gate-alpha", conclusion="FAILURE", started_at="2026-12-24T11:55:00Z", database_id=40),
            _check_run("gate-beta"),
        ]
        res2 = checker.evaluate(
            pr=42,
            token="tok",
            root=self.root,
            graphql=lambda q, v: _pr_response(runs=higher_id_wins),
            now=lambda: NOW,
        )
        self.assertEqual(res2["verdict"], "EXECUTED")

        # 3. Same startedAt and same databaseId: non-SUCCESS wins (fail-closed)
        fail_closed_tie = [
            _check_run("gate-alpha", conclusion="SUCCESS", started_at="2026-12-24T11:55:00Z", database_id=50),
            _check_run("gate-alpha", conclusion="FAILURE", started_at="2026-12-24T11:55:00Z", database_id=50),
            _check_run("gate-beta"),
        ]
        res3 = checker.evaluate(
            pr=42,
            token="tok",
            root=self.root,
            graphql=lambda q, v: _pr_response(runs=fail_closed_tie),
            now=lambda: NOW,
        )
        self.assertEqual(res3["verdict"], "FAILED")
        self.assertEqual(res3["failed"], ["gate-alpha"])

    def test_missing_freshness_window_and_missing_timestamps(self) -> None:
        fresh_commit = (NOW - timedelta(seconds=120)).strftime("%Y-%m-%dT%H:%M:%SZ")
        res_young = checker.evaluate(
            pr=42,
            token="tok",
            min_age_seconds=600,
            root=self.root,
            graphql=lambda q, v: _pr_response(runs=[], committed_date=fresh_commit),
            now=lambda: NOW,
        )
        self.assertEqual(res_young["verdict"], "INCOMPLETE")
        self.assertEqual(res_young["reason"], "not-yet-scheduled")
        self.assertEqual(res_young["head_age_source"], "commit.committedDate")
        self.assertAlmostEqual(res_young["head_age_seconds"], 120.0, places=1)

        res_no_ts = checker.evaluate(
            pr=42,
            token="tok",
            min_age_seconds=600,
            root=self.root,
            graphql=lambda q, v: _pr_response(runs=[], committed_date=None, updated_at=None),
            now=lambda: NOW,
        )
        self.assertEqual(res_no_ts["verdict"], "INCOMPLETE")
        self.assertEqual(res_no_ts["reason"], "api-error")
        self.assertIn("cannot determine head age", res_no_ts["error"])

    def test_pending_takes_precedence_over_failed(self) -> None:
        runs = [
            _check_run("gate-alpha", status="QUEUED", conclusion=None),
            _check_run("gate-beta", status="COMPLETED", conclusion="FAILURE"),
        ]
        res = checker.evaluate(
            pr=42,
            token="tok",
            root=self.root,
            graphql=lambda q, v: _pr_response(runs=runs),
            now=lambda: NOW,
        )
        self.assertEqual(res["verdict"], "INCOMPLETE")
        self.assertEqual(res["reason"], "pending")
        self.assertEqual(res["pending"], ["gate-alpha"])


class TestEvaluatePrMergeWitness(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        _write_doc(self.root)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_require_test_merge_downgrades_stale_and_unavailable_only_from_executed(self) -> None:
        ok_runs = [_check_run("gate-alpha"), _check_run("gate-beta")]

        # Disabled: stale merge ref still returns EXECUTED
        no_req = checker.evaluate_pr(
            pr=42,
            token="tok",
            require_test_merge=False,
            root=self.root,
            graphql=lambda q, v: _pr_response(runs=ok_runs, merge_ref="STALE"),
            now=lambda: NOW,
        )
        self.assertEqual(no_req["verdict"], "EXECUTED")
        self.assertIs(no_req["merge_ref_fresh"], False)

        # Enabled + stale merge ref -> MERGE_REF_STALE
        stale = checker.evaluate_pr(
            pr=42,
            token="tok",
            require_test_merge=True,
            root=self.root,
            graphql=lambda q, v: _pr_response(runs=ok_runs, merge_ref="STALE"),
            now=lambda: NOW,
        )
        self.assertEqual(stale["verdict"], "MERGE_REF_STALE")
        self.assertEqual(stale["reason"], "merge-ref-unsynchronised")
        self.assertEqual(stale["stale"], list(DEFAULT_CONTEXTS))

        # Enabled + unavailable merge ref -> MERGE_REF_UNAVAILABLE
        unavail = checker.evaluate_pr(
            pr=42,
            token="tok",
            require_test_merge=True,
            root=self.root,
            graphql=lambda q, v: _pr_response(runs=ok_runs, merge_ref=None),
            now=lambda: NOW,
        )
        self.assertEqual(unavail["verdict"], "MERGE_REF_UNAVAILABLE")
        self.assertEqual(unavail["reason"], "merge-ref-unavailable")
        self.assertIn("no merge commit", unavail["error"])

        # Enabled + already FAILED -> keeps FAILED (does not mask with MERGE_REF_STALE)
        fail_runs = [_check_run("gate-alpha", conclusion="FAILURE"), _check_run("gate-beta")]
        failed = checker.evaluate_pr(
            pr=42,
            token="tok",
            require_test_merge=True,
            root=self.root,
            graphql=lambda q, v: _pr_response(runs=fail_runs, merge_ref="STALE"),
            now=lambda: NOW,
        )
        self.assertEqual(failed["verdict"], "FAILED")


class TestOpenPullRequestsAndAppIdConfig(unittest.TestCase):
    def test_open_pull_requests_pagination_and_error_guards(self) -> None:
        with self.assertRaisesRegex(checker.IncompleteError, "GITHUB_TOKEN"):
            checker.open_pull_requests(token=None, graphql=None)

        pages = {
            None: {
                "repository": {
                    "pullRequests": {
                        "pageInfo": {"hasNextPage": True, "endCursor": "c1"},
                        "nodes": [{"number": 10}, {"number": 11}],
                    }
                }
            },
            "c1": {
                "repository": {
                    "pullRequests": {
                        "pageInfo": {"hasNextPage": False, "endCursor": None},
                        "nodes": [{"number": 12}],
                    }
                }
            },
        }
        self.assertEqual(
            checker.open_pull_requests(graphql=lambda q, v: pages[v["cursor"]]),
            [10, 11, 12],
        )

        # Duplicate numbers rejected
        dup_page = {
            "repository": {
                "pullRequests": {
                    "pageInfo": {"hasNextPage": False, "endCursor": None},
                    "nodes": [{"number": 7}, {"number": 7}],
                }
            }
        }
        with self.assertRaisesRegex(checker.IncompleteError, "duplicates"):
            checker.open_pull_requests(graphql=lambda q, v: dup_page)

        # Boolean PR number rejected
        bool_page = {
            "repository": {
                "pullRequests": {
                    "pageInfo": {"hasNextPage": False, "endCursor": None},
                    "nodes": [{"number": True}],
                }
            }
        }
        with self.assertRaisesRegex(checker.IncompleteError, "no valid number"):
            checker.open_pull_requests(graphql=lambda q, v: bool_page)

        # Exceeding page limit fails closed
        def infinite_pages(q: str, v: dict[str, Any]) -> dict[str, Any]:
            idx = 0 if v["cursor"] is None else int(v["cursor"])
            return {
                "repository": {
                    "pullRequests": {
                        "pageInfo": {"hasNextPage": True, "endCursor": str(idx + 1)},
                        "nodes": [{"number": idx + 1}],
                    }
                }
            }

        with self.assertRaisesRegex(checker.IncompleteError, "exceeded"):
            checker.open_pull_requests(graphql=infinite_pages)

    def test_load_expected_app_id_repo_config_and_fail_closed_cases(self) -> None:
        real_cfg = REPO_ROOT / checker.REQUIRED_CONTEXTS_CONFIG_PATH
        app_id = checker.load_expected_app_id(real_cfg)
        self.assertIs(type(app_id), int)
        self.assertGreater(app_id, 0)

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            with self.assertRaisesRegex(checker.IncompleteError, "cannot read"):
                checker.load_expected_app_id(base / "missing.json")

            bad_cases = [
                ("not-json", "cannot read"),
                (json.dumps([]), "must be a JSON object"),
                (json.dumps({"inventories": {}}), "must be a list"),
                (json.dumps({"inventories": []}), "exactly one active inventory"),
                (
                    json.dumps(
                        {
                            "inventories": [
                                {"effective_until": None, "expected_app_id": 1},
                                {"effective_until": None, "expected_app_id": 2},
                            ]
                        }
                    ),
                    "exactly one active inventory",
                ),
                (
                    json.dumps({"inventories": [{"effective_until": None, "expected_app_id": True}]}),
                    "positive integer",
                ),
                (
                    json.dumps({"inventories": [{"effective_until": None, "expected_app_id": 0}]}),
                    "positive integer",
                ),
            ]
            for idx, (payload, pattern) in enumerate(bad_cases):
                path = base / f"cfg_{idx}.json"
                path.write_text(payload, encoding="utf-8")
                with self.assertRaisesRegex(checker.IncompleteError, pattern):
                    checker.load_expected_app_id(path)


class TestCliSubprocessContract(unittest.TestCase):
    def _run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-S", str(SCRIPT_PATH), *args],
            cwd=str(REPO_ROOT),
            env=_clean_env(),
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )

    def test_cli_argument_validation_errors(self) -> None:
        for bad_args in (
            (),
            ("--pr", "1", "--all-open"),
            ("--pr", "0"),
            ("--pr", "1", "--retries", "-1"),
            ("--pr", "1", "--max-workers", "0"),
        ):
            proc = self._run_cli(*bad_args)
            self.assertEqual(proc.returncode, 2, msg=f"args={bad_args} stderr={proc.stderr}")

    def test_cli_missing_token_json_and_all_open_fail_closed(self) -> None:
        proc = self._run_cli("--pr", "42", "--json")
        self.assertEqual(proc.returncode, 2)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["verdict"], "INCOMPLETE")
        self.assertEqual(payload["reason"], "api-error")
        self.assertIn("GITHUB_TOKEN", payload["error"])

        proc_all = self._run_cli("--all-open")
        self.assertEqual(proc_all.returncode, 2)
        self.assertIn("INCOMPLETE", proc_all.stderr)

    def test_cli_require_app_id_contradiction_returns_incomplete(self) -> None:
        proc = self._run_cli("--pr", "42", "--require-app-id", "--expected-app-id", "99999999")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("contradicts", proc.stderr)

    def test_main_human_output_without_token_prints_verdict_and_error(self) -> None:
        out, err = io.StringIO(), io.StringIO()
        saved = {k: os.environ.pop(k, None) for k in ("GITHUB_TOKEN", "GH_TOKEN")}
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = checker.main(["--pr", "42"])
        finally:
            for k, v in saved.items():
                if v is not None:
                    os.environ[k] = v
        self.assertEqual(code, 2)
        self.assertIn("Verdict: INCOMPLETE", out.getvalue())
        self.assertIn("Error:", err.getvalue())


if __name__ == "__main__":
    unittest.main()
