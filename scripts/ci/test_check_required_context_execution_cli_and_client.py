#!/usr/bin/env python3
"""Offline behavioral tests for check_required_context_execution (pagination, merge witness, client, CLI).

Split from test_check_required_context_execution.py to keep each module strictly
under 1000 lines with zero assertion weakening.
"""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, call, patch

_CI_DIR = str(Path(__file__).resolve().parent)
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

import check_required_context_execution as checker
from test_check_required_context_execution import (
    AuditTestCase,
    CONTEXTS,
    FakeGraphQL,
    FakeResponse,
    NOW,
    PR,
    context_page,
    iso,
    make_run,
    repo_contexts,
)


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


if __name__ == "__main__":
    unittest.main()
