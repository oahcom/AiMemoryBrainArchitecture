"""Offline tests for merge-group candidate resolution."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import shlex
import sys
import tempfile
import unittest
from unittest import mock

from scripts.governance.merge_group import candidate
from tests.merge_group import fixtures as fx
import subprocess
from pathlib import Path
from scripts.governance.merge_group import candidate_isolation


class CandidatePrefixTests(unittest.TestCase):
    def setUp(self):
        self.base = fx.BASE_SHA
        self.candidate_sha = fx.CANDIDATE_SHA

    def _ancestry(self, relations):
        def check(ancestor, descendant, repository=None):
            key = (ancestor, descendant)
            if key not in relations:
                self.fail(f"unexpected ancestry query: {key!r}")
            return relations[key]
        return check

    def _valid_relations(self):
        return {
            (self.base, self.candidate_sha): True,
            (fx.HEAD_1, self.base): False,
            (fx.HEAD_1, self.candidate_sha): True,
            (fx.HEAD_2, self.base): False,
            (fx.HEAD_2, self.candidate_sha): True,
            (fx.HEAD_3, self.base): False,
            (fx.HEAD_3, self.candidate_sha): True,
        }

    def test_base_is_ancestor_of_candidate(self):
        """B 鈮?C.

        Input: Compare API establishes B 鈮?C; H1/H2 are not in B and
        both are ancestors of C.
        Expected error: none.
        Expected exit: 0 at resolver layer.
        Assertion: both prefix members are returned in queue order.
        """
        with mock.patch.object(
            candidate,
            "_git_is_ancestor",
            side_effect=self._ancestry(self._valid_relations()),
        ):
            result = candidate._resolve_members(
                fx.valid_prefix(),
                102,
                self.base,
                self.candidate_sha,
            )

        self.assertEqual([101, 102], [item["number"] for item in result])

    def test_base_not_ancestor_of_candidate_is_violation(self):
        """B 鈰?C.

        Input: Compare API says B is not an ancestor of C.
        Expected error: BASE_NOT_IN_CANDIDATE.
        Expected exit: 1.
        Assertion: CandidateViolation is raised, not incomplete.
        """
        relations = {(self.base, self.candidate_sha): False}
        with mock.patch.object(
            candidate,
            "_git_is_ancestor",
            side_effect=self._ancestry(relations),
        ):
            with self.assertRaisesRegex(
                candidate.CandidateViolation,
                "BASE_NOT_IN_CANDIDATE",
            ):
                candidate._resolve_members(
                    fx.valid_prefix(),
                    102,
                    self.base,
                    self.candidate_sha,
                )

    def test_member_head_is_ancestor_of_candidate(self):
        """H_i 鈮?C.

        Input: B 鈮?C, H_i 鈰?B, and H_i 鈮?C.
        Expected error: none.
        Expected exit: 0 at resolver layer.
        Assertion: the member is accepted into the candidate prefix.
        """
        relations = {
            (self.base, self.candidate_sha): True,
            (fx.HEAD_1, self.base): False,
            (fx.HEAD_1, self.candidate_sha): True,
        }
        with mock.patch.object(
            candidate,
            "_git_is_ancestor",
            side_effect=self._ancestry(relations),
        ):
            result = candidate._resolve_members(
                [fx.entry(1, 101, fx.HEAD_1)],
                101,
                self.base,
                self.candidate_sha,
            )
        self.assertEqual([101], [item["number"] for item in result])

    def test_member_head_not_ancestor_of_candidate_is_violation(self):
        """H_i 鈰?C.

        Input: B 鈮?C; H_i is not in B and not an ancestor of C.
        Expected error: PR_HEAD_NOT_IN_CANDIDATE.
        Expected exit: 1.
        Assertion: offending PR number appears in the error.
        """
        relations = {
            (self.base, self.candidate_sha): True,
            (fx.HEAD_1, self.base): False,
            (fx.HEAD_1, self.candidate_sha): False,
        }
        with mock.patch.object(
            candidate,
            "_git_is_ancestor",
            side_effect=self._ancestry(relations),
        ):
            with self.assertRaisesRegex(
                candidate.CandidateViolation,
                "PR_HEAD_NOT_IN_CANDIDATE.*#101",
            ):
                candidate._resolve_members(
                    [fx.entry(1, 101, fx.HEAD_1)],
                    101,
                    self.base,
                    self.candidate_sha,
                )

    def test_head_already_in_base_is_violation(self):
        """H_i 鈮?B is a confirmed no-increment violation.

        Input: B 鈮?C and H_i is already an ancestor of B.
        Expected error: PR_HEAD_ALREADY_IN_BASE.
        Expected exit: 1.
        Assertion: CandidateViolation, not QueueMembershipIncomplete.
        """
        relations = {
            (self.base, self.candidate_sha): True,
            (fx.HEAD_1, self.base): True,
        }
        with mock.patch.object(
            candidate,
            "_git_is_ancestor",
            side_effect=self._ancestry(relations),
        ):
            with self.assertRaisesRegex(
                candidate.CandidateViolation,
                "PR_HEAD_ALREADY_IN_BASE.*#101",
            ):
                candidate._resolve_members(
                    [fx.entry(1, 101, fx.HEAD_1)],
                    101,
                    self.base,
                    self.candidate_sha,
                )

    def test_missing_pull_request_in_prefix_is_incomplete(self):
        """A non-tail prefix entry has no pullRequest.

        Input: position 1 has pullRequest=null; tail #102 is at position 2.
        Expected error: QUEUE_MEMBERSHIP_INCOMPLETE.
        Expected exit: 2.
        Assertion: malformed prefix member is not silently skipped.
        """
        nodes = [
            {
                "position": 1,
                "pullRequest": None,
                "headCommit": {"oid": fx.HEAD_1},
            },
            fx.entry(2, 102, fx.HEAD_2),
        ]
        with self.assertRaisesRegex(
            candidate.QueueMembershipIncomplete,
            "prefix entry has no pullRequest",
        ):
            candidate._resolve_members(
                nodes, 102, self.base, self.candidate_sha
            )

    def test_head_commit_must_match_head_ref_oid(self):
        """headCommit.oid must equal pullRequest.headRefOid.

        Input: queue headCommit differs from PR headRefOid.
        Expected error: QUEUE_MEMBERSHIP_INCOMPLETE.
        Expected exit: 2.
        Assertion: identity mismatch is not treated as an ancestry violation.
        """
        nodes = [
            fx.entry(1, 101, fx.HEAD_1, candidate_sha=fx.HEAD_2)
        ]
        with self.assertRaisesRegex(
            candidate.QueueMembershipIncomplete,
            "identity changed",
        ):
            candidate._resolve_members(
                nodes, 101, self.base, self.candidate_sha
            )

    def test_empty_queue_is_incomplete(self):
        """Queue entries are empty.

        Input: nodes=[].
        Expected error: QUEUE_MEMBERSHIP_INCOMPLETE.
        Expected exit: 2.
        Assertion: empty queue is not accepted as an empty candidate.
        """
        with self.assertRaisesRegex(
            candidate.QueueMembershipIncomplete,
            "entries are empty",
        ):
            candidate._resolve_members(
                [], 101, self.base, self.candidate_sha
            )

    def test_tail_pr_absent_is_incomplete(self):
        """Tail PR does not appear in the queue.

        Input: queue has #101, tail marker identifies #102.
        Expected error: QUEUE_MEMBERSHIP_INCOMPLETE.
        Expected exit: 2.
        Assertion: tail lookup fails closed.
        """
        with self.assertRaisesRegex(
            candidate.QueueMembershipIncomplete,
            "tail PR #102 matched 0",
        ):
            candidate._resolve_members(
                [fx.entry(1, 101, fx.HEAD_1)],
                102,
                self.base,
                self.candidate_sha,
            )

    def test_duplicate_tail_pr_is_incomplete(self):
        """Tail PR must match exactly one entry.

        Input: two entries both identify tail PR #101.
        Expected error: QUEUE_MEMBERSHIP_INCOMPLETE.
        Expected exit: 2.
        Assertion: ambiguous tail mapping is rejected.
        """
        nodes = [
            fx.entry(1, 101, fx.HEAD_1),
            fx.entry(2, 101, fx.HEAD_2),
        ]
        with self.assertRaisesRegex(
            candidate.QueueMembershipIncomplete,
            "tail PR #101 matched 2",
        ):
            candidate._resolve_members(
                nodes, 101, self.base, self.candidate_sha
            )

    def test_duplicate_pr_inside_prefix_is_incomplete(self):
        """PR numbers must be unique across the entire prefix.

        Input: positions 1 and 2 both identify #100; position 3 is tail #101.
        Expected error: QUEUE_MEMBERSHIP_INCOMPLETE.
        Expected exit: 2.
        Assertion: duplicate PR number is reported after unique tail mapping.
        """
        nodes = [
            fx.entry(1, 100, fx.HEAD_1),
            fx.entry(2, 100, fx.HEAD_2),
            fx.entry(3, 101, fx.HEAD_3),
        ]
        with self.assertRaisesRegex(
            candidate.QueueMembershipIncomplete,
            "duplicate PR number",
        ):
            candidate._resolve_members(
                nodes, 101, self.base, self.candidate_sha
            )

    def test_only_positions_at_or_before_tail_are_members(self):
        """The tail position defines the candidate prefix boundary.

        Input: positions 1, 2, 3; tail #102 is at position 2.
        Expected error: none.
        Expected exit: 0 at resolver layer.
        Assertion: position 3 is excluded; members are #101 and #102.
        """
        relations = self._valid_relations()
        with mock.patch.object(
            candidate,
            "_git_is_ancestor",
            side_effect=self._ancestry(relations),
        ):
            result = candidate._resolve_members(
                fx.valid_prefix(),
                102,
                self.base,
                self.candidate_sha,
            )
        self.assertEqual([101, 102], [item["number"] for item in result])

    def test_graphql_pagination_reads_second_page_and_repeats_snapshot(self):
        """Both complete snapshots must read every page.

        Input: each snapshot has page 1 (hasNextPage=true) and page 2.
        Expected error: none.
        Expected exit: 0 at snapshot layer.
        Assertion: four GraphQL calls; second page contributes tail #102.
        """
        responses = fx.two_page_graphql_sequence()
        with mock.patch.object(
            candidate,
            "_graphql",
            side_effect=responses,
        ) as graphql:
            entries = candidate._stable_queue_snapshot(
                "token", "owner", "repo", "main"
            )

        self.assertEqual(4, graphql.call_count)
        self.assertEqual(
            [101, 102],
            [item["pullRequest"]["number"] for item in entries],
        )

    def test_first_page_only_cannot_find_tail(self):
        """A response limited to page one cannot establish the tail.

        Input: one complete page containing only #101; tail is #102.
        Expected error: QUEUE_MEMBERSHIP_INCOMPLETE.
        Expected exit: 2.
        Assertion: resolver refuses the partial membership.
        """
        responses = fx.one_page_graphql_sequence(
            [fx.entry(1, 101, fx.HEAD_1)]
        )
        with mock.patch.object(
            candidate,
            "_graphql",
            side_effect=responses,
        ):
            entries = candidate._stable_queue_snapshot(
                "token", "owner", "repo", "main"
            )

        with self.assertRaisesRegex(
            candidate.QueueMembershipIncomplete,
            "tail PR #102 matched 0",
        ):
            candidate._resolve_members(
                entries, 102, self.base, self.candidate_sha
            )

    def test_pagination_without_end_cursor_is_incomplete(self):
        """hasNextPage=true requires a usable endCursor.

        Input: first page says hasNextPage=true but endCursor is null.
        Expected error: QUEUE_MEMBERSHIP_INCOMPLETE.
        Expected exit: 2.
        Assertion: pagination is not treated as complete.
        """
        page = fx.graphql_page(
            [fx.entry(1, 101, fx.HEAD_1)],
            has_next=True,
            cursor=None,
        )
        with mock.patch.object(
            candidate, "_graphql", return_value=page
        ):
            with self.assertRaisesRegex(
                candidate.QueueMembershipIncomplete,
                "without endCursor",
            ):
                candidate._queue_snapshot("token", "owner", "repo", "main")

    def test_changed_queue_snapshot_is_incomplete(self):
        """Queue changes between the two complete snapshots.

        Input: same position/PR number, but head identity changes.
        Expected error: QUEUE_MEMBERSHIP_INCOMPLETE.
        Expected exit: 2.
        Assertion: a snapshot race is not reported as member violation.
        """
        first = [fx.entry(1, 101, fx.HEAD_1)]
        second = [fx.entry(1, 101, fx.HEAD_2)]
        with mock.patch.object(
            candidate,
            "_queue_snapshot",
            side_effect=[first, second],
        ):
            with self.assertRaisesRegex(
                candidate.QueueMembershipIncomplete,
                "changed between snapshots",
            ):
                candidate._stable_queue_snapshot(
                    "token", "owner", "repo", "main"
                )

    def test_compare_api_reports_ancestor(self):
        """Compare API proves ancestor relation.

        Input: behind_by=0 and merge_base_commit.sha equals ancestor.
        Expected error: none.
        Expected exit: boolean True.
        Assertion: both Compare API fields are consumed.
        """
        response = fx.compare_response(fx.HEAD_1, behind_by=0)
        with mock.patch.dict(
            os.environ,
            {"GITHUB_REPOSITORY": "owner/repo", "GITHUB_TOKEN": "token"},
        ):
            with mock.patch.object(
                candidate, "_request_json", return_value=response
            ) as request:
                result = candidate._git_is_ancestor(
                    fx.HEAD_1, fx.CANDIDATE_SHA
                )

        self.assertTrue(result)
        self.assertIn(
            f"/repos/owner/repo/compare/{fx.HEAD_1}...{fx.CANDIDATE_SHA}",
            request.call_args.args[0],
        )

    def test_compare_api_reports_non_ancestor(self):
        """Compare API proves a is not an ancestor of b.

        Input: behind_by is positive.
        Expected error: none.
        Expected exit: boolean False.
        Assertion: no local git command is invoked.
        """
        response = fx.compare_response(
            fx.HEAD_1,
            behind_by=2,
            merge_base_sha=fx.HEAD_2,
        )
        with mock.patch.dict(
            os.environ,
            {"GITHUB_REPOSITORY": "owner/repo", "GITHUB_TOKEN": "token"},
        ):
            with mock.patch.object(
                candidate, "_request_json", return_value=response
            ):
                with mock.patch.object(candidate.subprocess, "run") as run:
                    result = candidate._git_is_ancestor(
                        fx.HEAD_1, fx.CANDIDATE_SHA
                    )

        self.assertFalse(result)
        run.assert_not_called()

    def test_compare_api_incomplete_response_is_git_graph_incomplete(self):
        """Compare response missing merge base is incomplete.

        Input: behind_by exists but merge_base_commit.sha is absent.
        Expected error: GIT_GRAPH_INCOMPLETE.
        Expected exit: 2.
        Assertion: missing ancestry evidence does not become False.
        """
        with mock.patch.dict(
            os.environ,
            {"GITHUB_REPOSITORY": "owner/repo", "GITHUB_TOKEN": "token"},
        ):
            with mock.patch.object(
                candidate,
                "_request_json",
                return_value={"behind_by": 0},
            ):
                with self.assertRaisesRegex(
                    candidate.GitGraphIncomplete,
                    "GIT_GRAPH_INCOMPLETE",
                ):
                    candidate._git_is_ancestor(
                        fx.HEAD_1, fx.CANDIDATE_SHA
                    )

    def test_compare_api_failure_is_git_graph_incomplete(self):
        """Compare API transport failure is incomplete.

        Input: _request_json raises an API error.
        Expected error: GIT_GRAPH_INCOMPLETE.
        Expected exit: 2.
        Assertion: API failure is not a candidate violation.
        """
        with mock.patch.dict(
            os.environ,
            {"GITHUB_REPOSITORY": "owner/repo", "GITHUB_TOKEN": "token"},
        ):
            with mock.patch.object(
                candidate,
                "_request_json",
                side_effect=OSError("network unavailable"),
            ):
                with self.assertRaisesRegex(
                    candidate.GitGraphIncomplete,
                    "GIT_GRAPH_INCOMPLETE",
                ):
                    candidate._git_is_ancestor(
                        fx.HEAD_1, fx.CANDIDATE_SHA
                    )


class ExecCommandTests(unittest.TestCase):
    def test_shlex_preserves_quoted_argument_cross_platform(self):
        def _fake_run_isolated(*args, **kwargs):
            cmd = kwargs["command"] if "command" in kwargs else args[0]
            source_env = kwargs.get("source_env") if "source_env" in kwargs else (args[4] if len(args) > 4 else {})
            return subprocess.run(
                cmd,
                env={**os.environ, **(source_env or {})},
                check=False,
            )

        with mock.patch.object(candidate_isolation, "run_isolated_candidate", side_effect=_fake_run_isolated):
            """A quoted command argument works with the active Python executable.

            Input: sys.executable plus a quoted -c program and output path.
            Expected error: none.
            Expected exit: 0.
            Assertion: shlex preserves the executable path and one code argument.
            """
            with tempfile.TemporaryDirectory() as directory:
                output_path = os.path.join(directory, "value.txt")
                code = (
                    "import os; "
                    "open(os.environ['OUT'], 'w', encoding='utf-8').write('two words')"
                )
                command = (
                    shlex.quote(sys.executable)
                    + " -c "
                    + shlex.quote(code)
                )
                member = {"number": 101, "body": "body one"}

                with mock.patch.dict(os.environ, {"OUT": output_path}):
                    result = candidate._exec_members(command, [member], repo_dir=Path("."), base_sha="base123", head_sha="head456")

                self.assertEqual(0, result)
                with open(output_path, encoding="utf-8") as stream:
                    self.assertEqual("two words", stream.read())

    def test_empty_command_returns_two(self):
        with mock.patch.object(candidate_isolation, "run_isolated_candidate") as mock_run:
            rc = candidate._exec_members(
                "   ",
                [{"number": 1, "body": "hello"}],
                repo_dir=Path("."),
                base_sha="base123",
                head_sha="head456",
            )
        self.assertEqual(rc, 2)
        mock_run.assert_not_called()

    def test_exit_zero_is_success(self):
        with mock.patch.object(
            candidate_isolation,
            "run_isolated_candidate",
            return_value=subprocess.CompletedProcess(args=[], returncode=0),
        ):
            rc = candidate._exec_members(
                "echo ok",
                [{"number": 1, "body": "hello"}],
                repo_dir=Path("."),
                base_sha="base123",
                head_sha="head456",
            )
        self.assertEqual(rc, 0)

    def test_exit_one_is_violation(self):
        with mock.patch.object(
            candidate_isolation,
            "run_isolated_candidate",
            return_value=subprocess.CompletedProcess(args=[], returncode=1),
        ):
            rc = candidate._exec_members(
                "echo fail",
                [{"number": 1, "body": "hello"}],
                repo_dir=Path("."),
                base_sha="base123",
                head_sha="head456",
            )
        self.assertEqual(rc, 1)

    def test_other_exit_code_is_incomplete(self):
        with mock.patch.object(
            candidate_isolation,
            "run_isolated_candidate",
            return_value=subprocess.CompletedProcess(args=[], returncode=3),
        ):
            rc = candidate._exec_members(
                "echo err",
                [{"number": 1, "body": "hello"}],
                repo_dir=Path("."),
                base_sha="base123",
                head_sha="head456",
            )
        self.assertEqual(rc, 2)

    def test_member_body_is_bound_per_invocation(self):
        seen_envs = []

        def _capture(*args, **kwargs):
            source_env = kwargs.get("source_env") if "source_env" in kwargs else args[4]
            seen_envs.append(dict(source_env))
            return subprocess.CompletedProcess(args=[], returncode=0)

        members = [
            {"number": 101, "body": "first body"},
            {"number": 202, "body": "second body"},
        ]
        with mock.patch.object(
            candidate_isolation,
            "run_isolated_candidate",
            side_effect=_capture,
        ):
            rc = candidate._exec_members(
                "echo check",
                members,
                repo_dir=Path("."),
                base_sha="base123",
                head_sha="head456",
            )
        self.assertEqual(rc, 0)
        self.assertEqual(
            seen_envs,
            [
                {"PR_NUMBER": "101", "PR_BODY": "first body"},
                {"PR_NUMBER": "202", "PR_BODY": "second body"},
            ],
        )

    def test_missing_isolation_context_returns_two(self):
        with mock.patch.object(candidate_isolation, "run_isolated_candidate") as mock_run:
            rc_two_arg = candidate._exec_members(
                "echo ok",
                [{"number": 1, "body": "hello"}],
            )
            rc_empty_repo = candidate._exec_members(
                "echo ok",
                [{"number": 1, "body": "hello"}],
                repo_dir="",
                base_sha="base123",
                head_sha="head456",
            )
            rc_empty_base = candidate._exec_members(
                "echo ok",
                [{"number": 1, "body": "hello"}],
                repo_dir=Path("."),
                base_sha="",
                head_sha="head456",
            )
            rc_empty_head = candidate._exec_members(
                "echo ok",
                [{"number": 1, "body": "hello"}],
                repo_dir=Path("."),
                base_sha="base123",
                head_sha="",
            )
        self.assertEqual(rc_two_arg, 2)
        self.assertEqual(rc_empty_repo, 2)
        self.assertEqual(rc_empty_base, 2)
        self.assertEqual(rc_empty_head, 2)
        mock_run.assert_not_called()

    def test_null_member_body_normalizes_to_empty_string(self):
        seen_envs = []

        def _capture(*args, **kwargs):
            source_env = kwargs.get("source_env") if "source_env" in kwargs else args[4]
            seen_envs.append(dict(source_env))
            return subprocess.CompletedProcess(args=[], returncode=0)

        members = [
            {"number": 7, "body": None},
            {"number": None, "body": None},
            {"number": None, "pr_number": 123, "body": "ok"},
        ]
        with mock.patch.object(
            candidate_isolation,
            "run_isolated_candidate",
            side_effect=_capture,
        ):
            rc = candidate._exec_members(
                "echo check",
                members,
                repo_dir=Path("."),
                base_sha="base123",
                head_sha="head456",
            )
        self.assertEqual(rc, 0)
        self.assertEqual(
            seen_envs,
            [
                {"PR_NUMBER": "7", "PR_BODY": ""},
                {"PR_NUMBER": "", "PR_BODY": ""},
                {"PR_NUMBER": "123", "PR_BODY": "ok"},
            ],
        )


class MergeGroupRunIdentityTests(unittest.TestCase):
    """The run environment and every member PR must match the queue record."""

    HEAD_REF = (
        "refs/heads/gh-readonly-queue/main/pr-102-" + fx.CANDIDATE_SHA
    )

    def setUp(self):
        self.directory = tempfile.mkdtemp()
        self.output = os.path.join(self.directory, "members.json")

    def _relations(self):
        return {
            (fx.BASE_SHA, fx.CANDIDATE_SHA): True,
            (fx.HEAD_1, fx.BASE_SHA): False,
            (fx.HEAD_1, fx.CANDIDATE_SHA): True,
            (fx.HEAD_2, fx.BASE_SHA): False,
            (fx.HEAD_2, fx.CANDIDATE_SHA): True,
        }

    def _pr(self, number, head_sha, **overrides):
        response = {
            "number": number,
            "state": "open",
            "base": {"ref": "main"},
            "head": {"sha": head_sha},
            "body": f"body for #{number}",
        }
        response.update(overrides)
        return response

    def _environment(self, **overrides):
        environment = {
            "GITHUB_TOKEN": "token",
            "GITHUB_REPOSITORY": "owner/repo",
            "GITHUB_SHA": fx.CANDIDATE_SHA,
            "GITHUB_REF": self.HEAD_REF,
            "MERGE_GROUP_BASE_SHA": fx.BASE_SHA,
            "MERGE_GROUP_HEAD_SHA": fx.CANDIDATE_SHA,
            "MERGE_GROUP_BASE_REF": "refs/heads/main",
            "MERGE_GROUP_HEAD_REF": self.HEAD_REF,
        }
        environment.update(overrides)
        return environment

    def _run(self, environment=None, pr_responses=None, graphql=None):
        environment = environment or self._environment()
        pr_responses = pr_responses or {
            101: self._pr(101, fx.HEAD_1),
            102: self._pr(102, fx.HEAD_2),
        }
        pages = graphql or fx.one_page_graphql_sequence(
            [fx.entry(1, 101, fx.HEAD_1), fx.entry(2, 102, fx.HEAD_2)]
        )
        relations = self._relations()

        def request_json(url, token):
            return pr_responses[int(url.rsplit("/", 1)[-1])]

        def is_ancestor(ancestor, descendant, repository=None):
            return relations[(ancestor, descendant)]

        with mock.patch.dict(os.environ, environment, clear=False):
            with mock.patch.object(
                candidate, "_graphql", side_effect=pages
            ) as graphql_mock:
                with mock.patch.object(
                    candidate, "_git_is_ancestor", side_effect=is_ancestor
                ):
                    with mock.patch.object(
                        candidate, "_request_json", side_effect=request_json
                    ):
                        stderr = io.StringIO()
                        with contextlib.redirect_stderr(stderr):
                            code = candidate.main(["--output", self.output])

        document = None
        if os.path.exists(self.output):
            with open(self.output, "r", encoding="utf-8") as stream:
                document = json.load(stream)
        return code, stderr.getvalue(), document, graphql_mock

    def test_candidate_run_writes_every_member_with_digest(self):
        """输入：2 个成员的完整队列，运行环境与事件一致。
        期望错误码：无；期望退出码：0。
        断言点：document 记录 base_ref 与逐 PR 的 head_sha/body_sha256；
        GraphQL 查询按目标分支（main）限定。
        """
        code, stderr, document, graphql_mock = self._run()

        self.assertEqual(0, code, stderr)
        self.assertEqual("main", document["base_ref"])
        self.assertEqual(self.HEAD_REF, document["head_ref"])
        self.assertEqual([101, 102], [m["number"] for m in document["members"]])
        self.assertEqual(
            [fx.HEAD_1, fx.HEAD_2],
            [m["head_sha"] for m in document["members"]],
        )
        self.assertEqual(
            hashlib.sha256(b"body for #101").hexdigest(),
            document["members"][0]["body_sha256"],
        )
        self.assertEqual("main", document["members"][1]["base_ref"])
        self.assertEqual("open", document["members"][1]["state"])

        variables = graphql_mock.call_args_list[0].args[2]
        self.assertEqual("main", variables["branch"])
        self.assertIn("mergeQueue(branch: $branch)", candidate._QUERY)

    def test_github_sha_not_equal_candidate_is_incomplete(self):
        """输入：GITHUB_SHA 与 merge_group.head_sha 不同。
        期望错误码：QUEUE_MEMBERSHIP_INCOMPLETE；期望退出码：2。
        断言点：不产出成员文件，输出带 INCOMPLETE 前缀。
        """
        code, stderr, document, _ = self._run(
            environment=self._environment(GITHUB_SHA=fx.HEAD_1)
        )

        self.assertEqual(2, code)
        self.assertIsNone(document)
        self.assertIn("INCOMPLETE:", stderr)
        self.assertIn("GITHUB_SHA does not equal", stderr)

    def test_github_ref_not_equal_head_ref_is_incomplete(self):
        """输入：GITHUB_REF 与 merge_group.head_ref 不同。
        期望错误码：QUEUE_MEMBERSHIP_INCOMPLETE；期望退出码：2。
        断言点：运行环境不一致时不得判定候选。
        """
        code, stderr, _, _ = self._run(
            environment=self._environment(
                GITHUB_REF=(
                    "refs/heads/gh-readonly-queue/main/pr-101-" + fx.HEAD_1
                )
            )
        )

        self.assertEqual(2, code)
        self.assertIn("GITHUB_REF does not equal", stderr)

    def test_missing_base_ref_is_incomplete(self):
        """输入：merge_group.base_ref 缺失。
        期望错误码：QUEUE_MEMBERSHIP_INCOMPLETE；期望退出码：2。
        断言点：无法确定目标分支时不查询队列。
        """
        code, stderr, _, graphql_mock = self._run(
            environment=self._environment(MERGE_GROUP_BASE_REF="")
        )

        self.assertEqual(2, code)
        self.assertIn("MERGE_GROUP_BASE_REF is missing", stderr)
        self.assertEqual(0, graphql_mock.call_count)

    def test_closed_member_is_incomplete(self):
        """输入：队列记录的 PR 已关闭。
        期望错误码：QUEUE_MEMBERSHIP_INCOMPLETE；期望退出码：2。
        断言点：关闭的 PR 无法证明属于候选。
        """
        code, stderr, _, _ = self._run(
            pr_responses={
                101: self._pr(101, fx.HEAD_1),
                102: self._pr(102, fx.HEAD_2, state="closed"),
            }
        )

        self.assertEqual(2, code)
        self.assertIn("PR #102 is no longer open", stderr)

    def test_member_base_ref_mismatch_is_violation(self):
        """输入：成员 PR 的目标分支不是 merge_group.base_ref。
        期望错误码：PR_BASE_MISMATCH；期望退出码：1。
        断言点：确认的 base 不符是 VIOLATION，不是 INCOMPLETE。
        """
        code, stderr, _, _ = self._run(
            pr_responses={
                101: self._pr(101, fx.HEAD_1),
                102: self._pr(102, fx.HEAD_2, base={"ref": "release/1.x"}),
            }
        )

        self.assertEqual(1, code)
        self.assertIn("VIOLATION:", stderr)
        self.assertIn("PR_BASE_MISMATCH", stderr)

    def test_member_head_moved_after_snapshot_is_incomplete(self):
        """输入：PR API 的 head 与队列 headRefOid 不同。
        期望错误码：QUEUE_MEMBERSHIP_INCOMPLETE；期望退出码：2。
        断言点：队列记录无法对应到当前 PR。
        """
        code, stderr, _, _ = self._run(
            pr_responses={
                101: self._pr(101, fx.HEAD_1),
                102: self._pr(102, fx.HEAD_3),
            }
        )

        self.assertEqual(2, code)
        self.assertIn("head changed after the queue snapshot", stderr)

    def test_unreadable_member_body_is_incomplete(self):
        """输入：PR body 为 null。
        期望错误码：QUEUE_MEMBERSHIP_INCOMPLETE；期望退出码：2。
        断言点：不得用空 body 顶替缺失 body。
        """
        code, stderr, _, _ = self._run(
            pr_responses={
                101: self._pr(101, fx.HEAD_1),
                102: self._pr(102, fx.HEAD_2, body=None),
            }
        )

        self.assertEqual(2, code)
        self.assertIn("body is unreadable", stderr)


if __name__ == "__main__":
    unittest.main()
