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
        # Live pull request state the writer must verify against.
        self.head_branch = "feat/aid-pr-binding"
        self.linked_issues = [12]
        self.issue_exists = True
        self.pull_request_exists = True
        self.cross_repository = False

    def path(self, suffix):
        return f"/repos/{self.repository}{suffix}"

    def graphql(self):
        return 200, {
            "data": {
                "repository": {
                    "pullRequest": (
                        {
                            "number": 123,
                            "headRefName": self.head_branch,
                            "isCrossRepository": self.cross_repository,
                            "closingIssuesReferences": {
                                "nodes": [{"number": n} for n in self.linked_issues]
                            },
                        }
                        if self.pull_request_exists else None
                    ),
                    "issue": {"number": 12} if self.issue_exists else None,
                }
            }
        }

    def call(self, method, path, body=None):
        self.calls.append((method, path, body))

        if method == "POST" and path == "/graphql":
            return self.graphql()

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
    """The two negative checks, and the fact that neither can authorize."""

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
            [c for c in self.api.calls if c[0] == "POST" and not c[1] == "/graphql"]
        )

    def test_matching_issue_and_branch_bind(self):
        result = self.bind()
        self.assertEqual(result["event"]["issue_number"], 12)
        self.assertEqual(result["event"]["source_branch"], "feat/aid-pr-binding")

    def test_same_branch_with_the_wrong_issue_is_refused(self):
        self.assert_refused_without_writes(
            "does not match", issue_number=13
        )

    def test_issue_the_pull_request_does_not_link_is_refused(self):
        self.api.linked_issues = [99]
        self.assert_refused_without_writes("ISSUE_NOT_LINKED_TO_PR")

    def test_missing_issue_is_refused(self):
        self.api.issue_exists = False
        self.assert_refused_without_writes("does not exist")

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
        """A branch name that matches authorizes nothing on its own."""
        self.api.linked_issues = []
        self.assert_refused_without_writes("ISSUE_NOT_LINKED_TO_PR")

    def test_branch_mismatch_is_reported_before_any_write(self):
        self.api.head_branch = "feat/other"
        with self.assertRaises(tool.ApiError):
            self.bind()
        writes = [
            c for c in self.api.calls
            if c[0] == "POST" and not c[1] == "/graphql"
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


if __name__ == "__main__":
    unittest.main()
