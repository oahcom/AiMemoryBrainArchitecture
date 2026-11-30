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

    def path(self, suffix):
        return f"/repos/{self.repository}{suffix}"

    def call(self, method, path, body=None):
        self.calls.append((method, path, body))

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


def claim_record(work_item_id="AID-2026-465"):
    return {
        "schema_version": 1,
        "work_item_id": work_item_id,
        "status": "CLAIMED",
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


if __name__ == "__main__":
    unittest.main()
