from __future__ import annotations

import base64
import os
import sys
import unittest

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bind_claim_to_pull_request as tool


class FakeApi:
    def __init__(self, claim_record: dict):
        self.repository = "oahcom/AiMemoryBrainArchitecture"
        self.record = claim_record
        self.refs = {}
        self.calls = []
        self.blobs = {}
        self.trees = {}
        self.commits = {}
        self.counter = 0
        self.head_branch = "feat/aid-pr-binding"
        self.base_branch = "main"
        self.default_branch = "main"
        self.pr_body = ""
        self.linked_issues = [12]
        self.issue_exists = True
        self.claim_pull_request_exists = False
        self.pull_request_exists = True
        self.cross_repository = False

        # GraphQL response controls for Issue/PR resolution tests.
        self.issue_not_found_error = False
        self.graphql_errors: list | None = None

    def path(self, suffix):
        return f"/repos/{self.repository}{suffix}"

    def graphql(self, body):
        query = body["query"]
        variables = body["variables"]

        if "ClaimPullRequest" in query:
            return 200, {
                "data": {
                    "repository": {
                        "pullRequest": (
                            {"number": variables["number"]}
                            if self.claim_pull_request_exists else None
                        )
                    }
                }
            }

        repository_data = {
            "defaultBranchRef": (
                {"name": self.default_branch}
                if self.default_branch is not None else None
            ),
            "pullRequest": (
                {
                    "number": variables["pr"],
                    "headRefName": self.head_branch,
                    "baseRefName": self.base_branch,
                    "body": self.pr_body,
                    "isCrossRepository": self.cross_repository,
                    "closingIssuesReferences": {
                        "nodes": [
                            {"number": n} for n in self.linked_issues
                        ]
                    },
                }
                if self.pull_request_exists else None
            ),
            "issue": (
                {"number": variables["issue"]}
                if self.issue_exists and "issue" in variables else None
            ),
        }

        payload = {
            "data": {
                "repository": repository_data,
            }
        }

        if self.graphql_errors is not None:
            payload["errors"] = self.graphql_errors
        elif self.issue_not_found_error and "issue" in variables:
            payload["errors"] = [{
                "type": "NOT_FOUND",
                "path": ["repository", "issue"],
                "locations": [{"line": 10, "column": 5}],
                "message": (
                    "Could not resolve to an Issue with the number of "
                    f"{variables['issue']}."
                ),
            }]

        return 200, payload

    def call(self, method, path, body=None):
        self.calls.append((method, path, body))

        if method == "POST" and path == "/graphql":
            return self.graphql(body)

        if method == "GET" and path == "/user":
            return 200, {"login": "oahcom"}

        if method == "GET" and path.endswith(
            "/git/ref/heads/aid-claims/AID-2026-465"
        ):
            return 200, {"object": {"sha": "a" * 40}}

        if method == "GET" and path.endswith("/git/commits/" + "a" * 40):
            return 200, {"tree": {"sha": "b" * 40}}

        if method == "GET" and path.endswith(
            "/git/trees/" + "b" * 40 + "?recursive=1"
        ):
            raw = yaml.safe_dump(self.record).encode("utf-8")
            self.blobs["c" * 40] = raw
            return 200, {
                "truncated": False,
                "tree": [{
                    "path": "scripts/ci/aid-claims/records/AID-2026-465.yaml",
                    "type": "blob",
                    "sha": "c" * 40,
                }],
            }

        if method == "GET" and path.endswith("/git/blobs/" + "c" * 40):
            return 200, {
                "content": base64.b64encode(self.blobs["c" * 40]).decode()
            }

        if method == "POST":
            self.counter += 1
            sha = f"{self.counter:040x}"

            if path.endswith("/git/blobs"):
                self.blobs[sha] = body
                return 201, {"sha": sha}

            if path.endswith("/git/trees"):
                self.trees[sha] = body
                return 201, {"sha": sha}

            if path.endswith("/git/commits"):
                self.commits[sha] = body
                return 201, {"sha": sha}

            if path.endswith("/git/refs"):
                self.refs[body["ref"]] = body["sha"]
                return 201, {"ref": body["ref"]}

        raise AssertionError((method, path, body))


def claim_record(work_item_id="AID-2026-465", issue_number=None,
                 source_branch="feat/aid-pr-binding"):
    return {
        "schema_version": 1,
        "work_item_id": work_item_id,
        "status": "CLAIMED",
        "claim": {
            "issue_number": issue_number,
            "source_branch": source_branch,
            "pull_request_number": None,
        },
    }


class BindTests(unittest.TestCase):
    def setUp(self):
        self.api = FakeApi(claim_record())

    def test_creates_append_only_pr_bound_event(self):
        result = tool.bind(
            self.api,
            work_item_id="AID-2026-465",
            pull_request=123,
            reason="claim record predates PR",
            event_id="20261130T133045Z-9f2c1a7b40de",
            now="2026-11-30T13:30:45Z",
        )

        self.assertEqual(result["result"], "PR_BOUND")
        self.assertEqual(result["claim_ref_sha"], "a" * 40)
        self.assertEqual(result["event"]["related_pr"], 123)
        self.assertEqual(result["event"]["claim_ref_sha"], "a" * 40)
        self.assertEqual(
            result["event"]["repository"],
            "oahcom/AiMemoryBrainArchitecture",
        )
        self.assertEqual(result["event"]["actor"], "oahcom")
        self.assertEqual(result["event"]["event_type"], "PR_BOUND")
        self.assertEqual(result["event"]["schema_version"], 2)
        self.assertIsNone(result["event"]["issue_number"])
        self.assertEqual(
            result["event"]["source_branch"], "feat/aid-pr-binding"
        )
        self.assertIn(result["event_ref"], self.api.refs)

    def test_rejects_missing_authenticated_actor_before_writes(self):
        old_call = self.api.call

        def no_identity(method, path, body=None):
            if method == "GET" and path == "/user":
                return 403, {"message": "Forbidden"}
            return old_call(method, path, body)

        self.api.call = no_identity

        with self.assertRaises(tool.ApiError):
            tool.bind(
                self.api,
                work_item_id="AID-2026-465",
                pull_request=123,
                reason="claim record predates PR",
            )

        self.assertFalse(any(call[0] == "POST" for call in self.api.calls))

    def test_rejects_record_identity_mismatch_before_writes(self):
        self.api.record["work_item_id"] = "AID-2026-999"

        with self.assertRaises(tool.ApiError):
            tool.bind(
                self.api,
                work_item_id="AID-2026-465",
                pull_request=123,
                reason="test",
            )

        self.assertFalse(any(call[0] == "POST" for call in self.api.calls))

    def test_rejects_bad_event_id_before_writes(self):
        with self.assertRaises(tool.ApiError):
            tool.bind(
                self.api,
                work_item_id="AID-2026-465",
                pull_request=123,
                reason="test",
                event_id="../bad",
            )

        self.assertFalse(any(call[0] == "POST" for call in self.api.calls))

    def test_rejects_empty_reason(self):
        with self.assertRaises(tool.ApiError):
            tool.bind(
                self.api,
                work_item_id="AID-2026-465",
                pull_request=123,
                reason=" ",
            )

        self.assertFalse(any(call[0] == "POST" for call in self.api.calls))

    def test_create_ref_collision_is_not_overwritten(self):
        old_call = self.api.call

        def collision(method, path, body=None):
            if method == "POST" and path.endswith("/git/refs"):
                return 422, {"message": "Reference already exists"}
            return old_call(method, path, body)

        self.api.call = collision

        with self.assertRaises(tool.ApiError):
            tool.bind(
                self.api,
                work_item_id="AID-2026-465",
                pull_request=123,
                reason="test",
                event_id="20261130T133045Z-9f2c1a7b40de",
            )

        self.assertFalse(self.api.refs)


class IdentityCheckTests(unittest.TestCase):
    """The negative checks and the distinction between Issue and PR claims."""

    def setUp(self):
        self.api = FakeApi(claim_record(issue_number=12))
        self.api.linked_issues = [12]
        self.api.head_branch = "feat/aid-pr-binding"

    def bind(self, **changes):
        kwargs = dict(
            work_item_id="AID-2026-465",
            pull_request=123,
            reason="bind the claim to its pull request",
            issue_number=12,
            event_id="20261130T133045Z-9f2c1a7b40de",
            now="2026-11-30T13:30:45Z",
        )
        kwargs.update(changes)
        return tool.bind(self.api, **kwargs)

    def assert_refused_without_writes(self, fragment, **changes):
        with self.assertRaises(tool.ApiError) as raised:
            self.bind(**changes)
        self.assertIn(fragment, str(raised.exception))
        self.assertFalse(self.api.refs)
        self.assertFalse(
            [
                c for c in self.api.calls
                if c[0] == "POST" and c[1] != "/graphql"
            ]
        )

    def test_matching_issue_and_branch_bind(self):
        result = self.bind()
        self.assertEqual(result["event"]["issue_number"], 12)
        self.assertEqual(
            result["event"]["source_branch"], "feat/aid-pr-binding"
        )

    def test_same_branch_with_the_wrong_issue_is_refused(self):
        self.assert_refused_without_writes(
            "does not match", issue_number=13
        )

    def test_issue_the_pull_request_does_not_link_is_refused(self):
        self.api.linked_issues = [99]
        self.assert_refused_without_writes("ISSUE_NOT_LINKED_TO_PR")

    def test_missing_issue_is_refused(self):
        self.api.issue_exists = False
        self.assert_refused_without_writes(
            "neither an Issue nor a pull request"
        )

    def test_correct_issue_with_the_wrong_branch_is_refused(self):
        self.api.head_branch = "feat/some-other-branch"
        self.assert_refused_without_writes("BRANCH_MISMATCH")

    def test_claim_without_an_issue_cannot_be_given_one(self):
        self.api.record = claim_record(issue_number=None)
        self.assert_refused_without_writes("invented", issue_number=12)

    def test_claim_without_a_branch_cannot_be_bound(self):
        self.api.record = claim_record(issue_number=12, source_branch="")
        self.assert_refused_without_writes("no source_branch")

    def test_missing_pull_request_is_refused(self):
        self.api.pull_request_exists = False
        self.assert_refused_without_writes("does not exist")

    def test_cross_repository_pull_request_is_refused(self):
        self.api.cross_repository = True
        self.assert_refused_without_writes("cross-repository")

    def test_branch_equality_alone_is_not_a_binding(self):
        self.api.linked_issues = []
        self.assert_refused_without_writes("ISSUE_NOT_LINKED_TO_PR")

    def test_branch_mismatch_is_reported_before_any_write(self):
        self.api.head_branch = "feat/other"
        with self.assertRaises(tool.ApiError):
            self.bind()
        writes = [
            c for c in self.api.calls
            if c[0] == "POST" and c[1] != "/graphql"
        ]
        self.assertEqual(writes, [])

    def test_pull_request_facts_with_issue_uses_non_nullable_issue_variable(self):
        tool.pull_request_facts(self.api, "owner/repo", 34, 12)

        _, path, body = self.api.calls[-1]
        self.assertEqual(path, "/graphql")
        self.assertIn("$issue: Int!", body["query"])
        self.assertNotIn("$issue: Int)", body["query"])
        self.assertEqual(body["variables"]["issue"], 12)

    def test_pull_request_facts_without_issue_omits_issue_variable_and_field(self):
        tool.pull_request_facts(self.api, "owner/repo", 34, None)

        _, path, body = self.api.calls[-1]
        self.assertEqual(path, "/graphql")
        self.assertNotIn("$issue", body["query"])
        self.assertNotIn("issue(number:", body["query"])
        self.assertNotIn("issue", body["variables"])

    def test_claim_number_resolves_to_target_pull_request_and_binds(self):
        record_number = 123
        self.api.record = claim_record(issue_number=record_number)
        self.api.issue_exists = False
        self.api.claim_pull_request_exists = True

        result = self.bind(issue_number=record_number)

        self.assertEqual(result["result"], "PR_BOUND")
        self.assertEqual(result["event"]["related_pr"], 123)
        self.assertEqual(result["event"]["issue_number"], record_number)
        self.assertEqual(
            result["event"]["source_branch"], "feat/aid-pr-binding"
        )
        self.assertIn(result["event_ref"], self.api.refs)

        event_blob_sha = next(
            iter(self.api.trees.values())
        )["tree"][0]["sha"]
        event_blob = self.api.blobs[event_blob_sha]
        written_event = yaml.safe_load(event_blob["content"])
        self.assertEqual(written_event["event_type"], "PR_BOUND")
        self.assertEqual(written_event["schema_version"], 2)
        self.assertEqual(written_event["related_pr"], 123)
        self.assertEqual(written_event["issue_number"], record_number)

    def test_claim_pull_request_different_from_target_is_refused(self):
        record_number = 456
        target_number = 123
        self.api.record = claim_record(issue_number=record_number)
        self.api.issue_exists = False
        self.api.claim_pull_request_exists = True

        with self.assertRaises(tool.ApiError) as raised:
            self.bind(
                pull_request=target_number,
                issue_number=record_number,
            )

        message = str(raised.exception)
        self.assertIn(str(record_number), message)
        self.assertIn(str(target_number), message)
        self.assertFalse(self.api.refs)
        self.assertEqual(
            [
                c for c in self.api.calls
                if c[0] == "POST" and c[1] != "/graphql"
            ],
            [],
        )

    def test_claim_number_resolves_to_issue_and_preserves_link_checks(self):
        self.api.record = claim_record(issue_number=12)
        self.api.issue_exists = True
        self.api.linked_issues = [12]

        result = self.bind()

        self.assertEqual(result["result"], "PR_BOUND")
        self.assertEqual(result["event"]["issue_number"], 12)
        self.assertEqual(result["event"]["related_pr"], 123)
        self.assertIn(result["event_ref"], self.api.refs)

        self.api = FakeApi(claim_record(issue_number=12))
        self.api.linked_issues = [99]

        with self.assertRaises(tool.ApiError) as raised:
            self.bind()

        self.assertIn("ISSUE_NOT_LINKED_TO_PR", str(raised.exception))
        self.assertFalse(self.api.refs)
        self.assertEqual(
            [
                c for c in self.api.calls
                if c[0] == "POST" and c[1] != "/graphql"
            ],
            [],
        )

    def test_claim_number_neither_issue_nor_pull_request_is_refused(self):
        record_number = 789
        self.api.record = claim_record(issue_number=record_number)
        self.api.issue_exists = False
        self.api.claim_pull_request_exists = False

        with self.assertRaises(tool.ApiError) as raised:
            self.bind(issue_number=record_number)

        self.assertIn(
            "neither an Issue nor a pull request",
            str(raised.exception),
        )
        self.assertFalse(self.api.refs)
        self.assertEqual(
            [
                c for c in self.api.calls
                if c[0] == "POST" and c[1] != "/graphql"
            ],
            [],
        )

    def test_issue_not_found_error_falls_back_to_the_recorded_pull_request_and_binds(self):
        record_number = 123
        self.api.record = claim_record(issue_number=record_number)
        self.api.issue_exists = False
        self.api.claim_pull_request_exists = True
        self.api.issue_not_found_error = True

        result = self.bind(issue_number=record_number)

        self.assertEqual(result["result"], "PR_BOUND")
        self.assertEqual(result["event"]["related_pr"], 123)
        self.assertEqual(result["event"]["issue_number"], record_number)
        self.assertEqual(
            result["event"]["source_branch"], "feat/aid-pr-binding"
        )
        self.assertIn(result["event_ref"], self.api.refs)

        graphql_calls = [
            call for call in self.api.calls
            if call[0] == "POST" and call[1] == "/graphql"
        ]
        self.assertEqual(len(graphql_calls), 2)
        self.assertIn("ClaimPullRequest", graphql_calls[1][2]["query"])
        self.assertEqual(
            graphql_calls[1][2]["variables"]["number"], record_number
        )

        event_blob_sha = next(
            iter(self.api.trees.values())
        )["tree"][0]["sha"]
        event_blob = self.api.blobs[event_blob_sha]
        written_event = yaml.safe_load(event_blob["content"])

        self.assertEqual(written_event["event_type"], "PR_BOUND")
        self.assertEqual(written_event["schema_version"], 2)
        self.assertEqual(written_event["related_pr"], 123)
        self.assertEqual(written_event["issue_number"], record_number)

    def test_non_not_found_graphql_error_is_not_swallowed(self):
        self.api.issue_not_found_error = False
        self.api.graphql_errors = [{
            "type": "FORBIDDEN",
            "path": ["repository", "pullRequest"],
            "message": "Access denied",
        }]

        with self.assertRaises(tool.ApiError) as raised:
            self.bind()

        self.assertIn(
            "GitHub rejected the binding query",
            str(raised.exception),
        )
        self.assertEqual(self.api.refs, {})
        self.assertEqual(
            [
                c for c in self.api.calls
                if c[0] == "POST" and c[1] != "/graphql"
            ],
            [],
        )

    def test_issue_not_found_error_without_pull_request_is_refused(self):
        record_number = 789
        self.api.record = claim_record(issue_number=record_number)
        self.api.issue_exists = False
        self.api.claim_pull_request_exists = False
        self.api.issue_not_found_error = True

        with self.assertRaises(tool.ApiError) as raised:
            self.bind(issue_number=record_number)

        self.assertIn(
            "neither an Issue nor a pull request",
            str(raised.exception),
        )
        self.assertFalse(self.api.refs)
        self.assertEqual(
            [
                c for c in self.api.calls
                if c[0] == "POST" and c[1] != "/graphql"
            ],
            [],
        )

    def test_release_branch_accepts_canonical_pr_body_issue_refs(self):
        for body in (
            "Closes #1160",
            "Fixes #1160",
            "Resolves #1160",
            "Refs #1160",
            "Summary\n\nRefs: #99, #1160\n",
        ):
            with self.subTest(body=body):
                self.api = FakeApi(claim_record(issue_number=1160))
                self.api.base_branch = "release/2026-12-12"
                self.api.default_branch = "main"
                self.api.linked_issues = []
                self.api.pr_body = body

                result = self.bind(issue_number=1160)

                self.assertEqual(result["result"], "PR_BOUND")
                self.assertEqual(result["event"]["issue_number"], 1160)
                self.assertEqual(result["event"]["related_pr"], 123)
                self.assertIn(result["event_ref"], self.api.refs)

    def test_release_branch_prefers_graphql_closing_issues_references(self):
        self.api = FakeApi(claim_record(issue_number=1160))
        self.api.base_branch = "release/2026-12-12"
        self.api.default_branch = "main"
        self.api.linked_issues = [1160]
        self.api.pr_body = ""

        result = self.bind(issue_number=1160)

        self.assertEqual(result["result"], "PR_BOUND")
        self.assertEqual(result["event"]["issue_number"], 1160)
        self.assertIn(result["event_ref"], self.api.refs)

    def test_release_branch_rejects_forged_code_and_html_comment_refs(self):
        for body in (
            "",
            "Mentions #1160 without a linking keyword",
            "`Closes #1160`",
            "```markdown\nCloses #1160\n```",
            "~~~\nFixes #1160\n~~~",
            "    Closes #1160",
            "> ```\n> Refs #1160\n> ```",
            "<!-- Closes #1160 -->",
            "<!--\nResolves #1160\n-->",
        ):
            with self.subTest(body=body):
                self.api = FakeApi(claim_record(issue_number=1160))
                self.api.base_branch = "release/2026-12-12"
                self.api.default_branch = "main"
                self.api.linked_issues = []
                self.api.pr_body = body

                self.assert_refused_without_writes(
                    "ISSUE_NOT_LINKED_TO_PR",
                    issue_number=1160,
                )

    def test_release_branch_rejects_blockquote_issue_refs(self):
        for body in (
            "> Closes #123",
            "  > Closes #123",
            ">> Fixes #123",
            "    > Resolves #123",
            "\t> Resolves #123",
            "> Quoted text\nCloses #123",
            "> Quoted text\n  Fixes #123",
            "> Quoted\n1234567890. Still quoted\nCloses #123",
        ):
            with self.subTest(body=body):
                self.assertEqual(tool.parse_issue_references(body), ())
                self.api = FakeApi(claim_record(issue_number=123))
                self.api.base_branch = "release/2026-12-12"
                self.api.default_branch = "main"
                self.api.linked_issues = []
                self.api.pr_body = body

                self.assert_refused_without_writes(
                    "ISSUE_NOT_LINKED_TO_PR",
                    issue_number=123,
                )

    def test_release_branch_accepts_issue_ref_after_blockquote_blank_line(self):
        for body in (
            "> Quoted text\n\nCloses #123",
            "> Quoted\n>\nCloses #123",
            "> Quoted\n> >\nCloses #123",
            "    > code block\nCloses #123",
            "\t> code block\nCloses #123",
        ):
            with self.subTest(body=body):
                self.assertEqual(tool.parse_issue_references(body), (123,))
                self.api = FakeApi(claim_record(issue_number=123))
                self.api.base_branch = "release/2026-12-12"
                self.api.default_branch = "main"
                self.api.linked_issues = []
                self.api.pr_body = body

                result = self.bind(issue_number=123)
                self.assertEqual(result["result"], "PR_BOUND")
                self.assertEqual(result["event"]["issue_number"], 123)
                self.assertIn(result["event_ref"], self.api.refs)

    def test_release_branch_rejects_cross_repo_issue_refs(self):
        for body in (
            "Closes other/repo#1160",
            "Fixes other/repo#1160",
            "Resolves other/repo#1160",
            "Refs other/repo#1160",
            "Closes #99, other/repo#1160",
            "Closes https://github.com/other/repo/issues/1160",
        ):
            with self.subTest(body=body):
                self.api = FakeApi(claim_record(issue_number=1160))
                self.api.base_branch = "release/2026-12-12"
                self.api.default_branch = "main"
                self.api.linked_issues = []
                self.api.pr_body = body

                self.assert_refused_without_writes(
                    "ISSUE_NOT_LINKED_TO_PR",
                    issue_number=1160,
                )

    def test_release_branch_rejects_pr_number_masquerading_as_issue(self):
        other_pr = 456
        self.api = FakeApi(claim_record(issue_number=other_pr))
        self.api.base_branch = "release/2026-12-12"
        self.api.default_branch = "main"
        self.api.linked_issues = []
        self.api.issue_exists = False
        self.api.claim_pull_request_exists = True
        self.api.issue_not_found_error = True
        self.api.pr_body = f"Closes #{other_pr}"

        self.assert_refused_without_writes(
            f"claim records pull request #{other_pr}",
            issue_number=other_pr,
        )

    def test_release_branch_rejects_nonexistent_issue_number(self):
        missing_issue = 9999
        self.api = FakeApi(claim_record(issue_number=missing_issue))
        self.api.base_branch = "release/2026-12-12"
        self.api.default_branch = "main"
        self.api.linked_issues = []
        self.api.issue_exists = False
        self.api.claim_pull_request_exists = False
        self.api.issue_not_found_error = True
        self.api.pr_body = f"Closes #{missing_issue}"

        self.assert_refused_without_writes(
            "neither an Issue nor a pull request",
            issue_number=missing_issue,
        )

    def test_non_release_or_default_base_branch_keeps_strict_graphql_behavior(self):
        for base_branch, default_branch in (
            ("main", "main"),
            ("feat/other-base", "main"),
            ("develop", "main"),
            ("release/", "main"),
            ("release/2026-12-12", "release/2026-12-12"),
            ("release/2026-12-12", None),
        ):
            with self.subTest(
                base_branch=base_branch, default_branch=default_branch
            ):
                self.api = FakeApi(claim_record(issue_number=1160))
                self.api.base_branch = base_branch
                self.api.default_branch = default_branch
                self.api.linked_issues = []
                self.api.pr_body = "Closes #1160"

                self.assert_refused_without_writes(
                    "ISSUE_NOT_LINKED_TO_PR",
                    issue_number=1160,
                )


if __name__ == "__main__":
    unittest.main()
