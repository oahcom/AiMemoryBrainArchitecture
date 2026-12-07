#!/usr/bin/env python3
"""Regression tests for GitHub CLI retry and pagination completeness."""
from __future__ import annotations

import json
import subprocess
import unittest
from unittest.mock import patch

from scripts.ci import release_train
from scripts.ci.release_github_resilience import (
    flatten_paginated_check_runs,
    flatten_paginated_items,
    run_command_with_retries,
)


def completed(args, returncode=0, stdout="", stderr=""):
    return subprocess.CompletedProcess(
        args=args,
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
    )


class ReleaseGitHubResilienceTests(unittest.TestCase):
    def setUp(self):
        self.cli = release_train.GitHubCLI("oahcom/AiMemoryBrainArchitecture")

    def test_write_gh_commands_never_retry_transient_http_failures(self):
        write_commands = [
            ["gh", "api", "-X", "POST", "repos/example/repo/issues"],
            ["gh", "api", "-X", "PATCH", "repos/example/repo"],
            ["gh", "api", "--method", "DELETE", "repos/example/repo"],
            ["gh", "api", "repos/example/repo", "--input", "-"],
            ["gh", "api", "repos/example/repo", "-f", "body=hi"],
            ["gh", "api", "repos/example/repo", "--raw-field", "k=v"],
            ["gh", "pr", "edit", "123", "--title", "updated"],
            ["gh", "issue", "comment", "123", "--body", "comment"],
            ["gh", "release", "create", "v1.0.0"],
        ]
        failures = [
            (502, "Bad Gateway"),
            (503, "Service Unavailable"),
            (429, "Too Many Requests"),
            (403, "Secondary Rate Limit exceeded"),
        ]

        for command in write_commands:
            for status, detail in failures:
                with self.subTest(command=command, status=status):
                    calls = []
                    sleeps = []

                    def runner(args, **kwargs):
                        calls.append(list(args))
                        return completed(
                            args,
                            1,
                            stderr=f"HTTP {status}: {detail}",
                        )

                    with self.assertRaises(RuntimeError):
                        run_command_with_retries(
                            command,
                            runner=runner,
                            sleep=sleeps.append,
                        )

                    self.assertEqual(len(calls), 1)
                    self.assertEqual(sleeps, [])

    def test_read_only_gh_commands_still_retry(self):
        commands = [
            ["gh", "pr", "view", "123"],
            ["gh", "pr", "list"],
            ["gh", "api", "-X", "GET", "repos/example/repo"],
        ]
        for command in commands:
            for status in (503, 429):
                with self.subTest(command=command, status=status):
                    calls = []
                    sleeps = []

                    def runner(args, **kwargs):
                        calls.append(list(args))
                        if len(calls) == 1:
                            return completed(
                                args, 1,
                                stderr=f"HTTP {status}: transient",
                            )
                        return completed(args, stdout="ok")

                    result = run_command_with_retries(
                        command,
                        runner=runner,
                        sleep=sleeps.append,
                    )
                    self.assertEqual(result, "ok")
                    self.assertEqual(len(calls), 2)
                    self.assertEqual(len(sleeps), 1)

    def test_allow_retry_explicitly_overrides_command_policy(self):
        command = ["gh", "pr", "comment", "123", "--body", "once"]

        calls = []
        sleeps = []

        def retry_runner(args, **kwargs):
            calls.append(list(args))
            if len(calls) == 1:
                return completed(args, 1, stderr="HTTP 503: transient")
            return completed(args, stdout="ok")

        result = run_command_with_retries(
            command,
            runner=retry_runner,
            sleep=sleeps.append,
            allow_retry=True,
        )
        self.assertEqual(result, "ok")
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(sleeps), 1)

        calls.clear()
        sleeps.clear()

        def no_retry_runner(args, **kwargs):
            calls.append(list(args))
            return completed(args, 1, stderr="HTTP 503: transient")

        with self.assertRaises(RuntimeError):
            run_command_with_retries(
                ["gh", "api", "-X", "GET", "repos/example/repo"],
                runner=no_retry_runner,
                sleep=sleeps.append,
                allow_retry=False,
            )
        self.assertEqual(len(calls), 1)
        self.assertEqual(sleeps, [])

    def test_allow_retry_rejects_non_boolean_values(self):
        with self.assertRaises(TypeError):
            run_command_with_retries(
                ["gh", "api"],
                runner=lambda args, **kwargs: completed(args),
                allow_retry=1,
            )

    def test_check_runs_merge_250_items_across_three_pages(self):
        pages = [
            {"check_runs": [{"id": n} for n in range(1, 101)]},
            {"check_runs": [{"id": n} for n in range(101, 201)]},
            {"check_runs": [{"id": n} for n in range(201, 251)]},
        ]

        with patch.object(
            self.cli,
            "_run",
            return_value=json.dumps(pages),
        ) as run:
            result = self.cli.get_check_runs("a" * 40)

        self.assertEqual(len(result), 250)
        self.assertEqual(result[0]["id"], 1)
        self.assertEqual(result[-1]["id"], 250)

        args = run.call_args.args[0]
        self.assertEqual(args[0:3], ["gh", "api", "--paginate"])
        self.assertIn("--slurp", args)
        self.assertIn(
            "repos/oahcom/AiMemoryBrainArchitecture/commits/"
            + "a" * 40
            + "/check-runs?per_page=100",
            args,
        )

    def test_check_runs_single_page_compatibility(self):
        raw = json.dumps({
            "check_runs": [{"id": 1}, {"id": 2}],
        })
        self.assertEqual(
            flatten_paginated_check_runs(raw),
            [{"id": 1}, {"id": 2}],
        )

    def test_issue_comments_flatten_150_items_across_two_pages(self):
        comments = [
            {"id": n, "body": f"review evidence {n}"}
            for n in range(1, 151)
        ]
        raw = json.dumps([
            comments[:100],
            comments[100:],
        ])

        with patch.object(self.cli, "_run", return_value=raw) as run:
            result = self.cli.list_issue_comments(123)

        self.assertEqual(len(result), 150)
        self.assertEqual(result[-1]["id"], 150)
        self.assertEqual(
            result[-1]["body"],
            "review evidence 150",
        )

        args = run.call_args.args[0]
        self.assertIn("--paginate", args)
        self.assertIn("--slurp", args)
        self.assertIn(
            "repos/oahcom/AiMemoryBrainArchitecture/"
            "issues/123/comments?per_page=100",
            args,
        )

    def test_get_pr_metadata_replaces_truncated_graphql_comments(self):
        graphql_comments = [
            {"body": f"graphql comment {n}"}
            for n in range(100)
        ]
        complete_comments = [
            {"id": n, "body": f"review evidence {n}"}
            for n in range(1, 151)
        ]
        paginated = json.dumps([
            complete_comments[:100],
            complete_comments[100:],
        ])
        metadata = {
            "number": 123,
            "title": "test",
            "comments": graphql_comments,
        }

        with patch.object(
            self.cli,
            "_run",
            side_effect=[json.dumps(metadata), paginated],
        ) as run:
            result = self.cli.get_pr_metadata(123)

        self.assertEqual(len(result["comments"]), 150)
        self.assertEqual(result["comments"][-1]["id"], 150)
        self.assertEqual(
            result["comments"][-1]["body"],
            "review evidence 150",
        )
        self.assertEqual(run.call_count, 2)

    def test_get_pr_metadata_does_not_fetch_comments_below_limit(self):
        metadata = {
            "number": 123,
            "comments": [{"body": f"comment {n}"} for n in range(99)],
        }

        with patch.object(
            self.cli,
            "_run",
            return_value=json.dumps(metadata),
        ) as run:
            result = self.cli.get_pr_metadata(123)

        self.assertEqual(len(result["comments"]), 99)
        self.assertEqual(run.call_count, 1)

    def test_list_ready_prs_retains_comment_150(self):
        graphql_comments = [
            {"body": f"graphql comment {n}"}
            for n in range(100)
        ]
        complete_comments = [
            {"id": n, "body": f"review evidence {n}"}
            for n in range(1, 151)
        ]

        item = {
            "number": 456,
            "title": "ready PR",
            "headRefOid": "b" * 40,
            "createdAt": "2026-12-06T00:00:00Z",
            "isDraft": False,
            "labels": [{"name": "ready-for-release"}],
            "statusCheckRollup": [],
            "comments": graphql_comments,
            "baseRefName": "main",
        }

        # release/2026-12-07 enriches each PR via `gh pr view`; the truncated
        # GraphQL comments arrive in that second payload and must be refilled.
        details = {
            "headRefOid": "b" * 40,
            "statusCheckRollup": [],
            "comments": graphql_comments,
        }

        with patch.object(
            self.cli,
            "_run",
            side_effect=[
                json.dumps([item]),
                json.dumps(details),
                json.dumps([
                    complete_comments[:100],
                    complete_comments[100:],
                ]),
            ],
        ) as run:
            result = self.cli.list_ready_prs()

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].number, 456)
        self.assertEqual(len(result[0].comments), 150)
        self.assertEqual(
            result[0].comments[-1],
            "review evidence 150",
        )
        self.assertEqual(run.call_count, 3)

    def test_retry_after_three_seconds_on_http_429(self):
        failures = []
        sleeps = []

        def runner(args, **kwargs):
            failures.append(list(args))
            if len(failures) == 1:
                return completed(
                    args,
                    1,
                    stderr="HTTP 429 Too Many Requests\nRetry-After: 3",
                )
            return completed(args, stdout='{"ok": true}')

        result = run_command_with_retries(
            ["gh", "api", "repos/example/repo"],
            runner=runner,
            sleep=sleeps.append,
        )

        self.assertEqual(result, '{"ok": true}')
        self.assertEqual(len(failures), 2)
        self.assertEqual(sleeps, [3.0])

    def test_secondary_rate_limit_and_http_503_recover(self):
        calls = []
        sleeps = []

        responses = [
            completed(
                ["gh", "api"],
                1,
                stderr="HTTP 403: Secondary Rate Limit exceeded",
            ),
            completed(
                ["gh", "api"],
                1,
                stderr="HTTP 503: Service Unavailable",
            ),
            completed(
                ["gh", "api"],
                0,
                stdout='{"ok": true}',
            ),
        ]

        def runner(args, **kwargs):
            calls.append(list(args))
            return responses.pop(0)

        with patch.object(
            release_train.subprocess,
            "run",
            side_effect=runner,
        ), patch.object(
            release_train.time,
            "sleep",
            side_effect=sleeps.append,
        ):
            result = self.cli._run(["gh", "api"])

        self.assertEqual(result, '{"ok": true}')
        self.assertEqual(len(calls), 3)
        self.assertEqual(sleeps, [1.0, 4.0])

    def test_http_503_exhaustion_fails_closed(self):
        calls = []
        sleeps = []

        def runner(args, **kwargs):
            calls.append(list(args))
            return completed(
                args,
                1,
                stderr="HTTP 503: Service Unavailable",
            )

        with patch.object(
            release_train.subprocess,
            "run",
            side_effect=runner,
        ), patch.object(
            release_train.time,
            "sleep",
            side_effect=sleeps.append,
        ):
            with self.assertRaisesRegex(
                RuntimeError,
                "bounded retry policy",
            ):
                self.cli._run(["gh", "api"])

        self.assertEqual(len(calls), 4)
        self.assertEqual(sleeps, [1.0, 4.0, 16.0])

    def test_permission_http_403_fails_immediately(self):
        calls = []
        sleeps = []

        def runner(args, **kwargs):
            calls.append(list(args))
            return completed(
                args,
                1,
                stderr=(
                    "HTTP 403: Resource not accessible by integration"
                ),
            )

        with patch.object(
            release_train.subprocess,
            "run",
            side_effect=runner,
        ), patch.object(
            release_train.time,
            "sleep",
            side_effect=sleeps.append,
        ):
            with self.assertRaises(RuntimeError):
                self.cli._run(["gh", "api"])

        self.assertEqual(len(calls), 1)
        self.assertEqual(sleeps, [])

    def test_non_gh_command_is_not_retried(self):
        calls = []
        sleeps = []

        def runner(args, **kwargs):
            calls.append(list(args))
            return completed(
                args,
                1,
                stderr="HTTP 503: Service Unavailable",
            )

        with self.assertRaises(RuntimeError):
            run_command_with_retries(
                ["git", "status"],
                runner=runner,
                sleep=sleeps.append,
            )

        self.assertEqual(len(calls), 1)
        self.assertEqual(sleeps, [])

    def test_paginated_items_reject_malformed_payloads(self):
        with self.assertRaises(ValueError):
            flatten_paginated_items('{"not": "an array"}')

        with self.assertRaises(ValueError):
            flatten_paginated_items('[1, 2, 3]')

        with self.assertRaises(ValueError):
            flatten_paginated_check_runs('["not an object"]')


if __name__ == "__main__":
    unittest.main()
