#!/usr/bin/env python3
"""Tests for Session Evidence input binding."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bind_session_evidence_input as binder


def member(position: int, number: int, body: str) -> dict:
    return {
        "position": position,
        "number": number,
        "head_sha": f"{number:040x}",
        "body": body,
        "body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
    }


class DigestTests(unittest.TestCase):
    def test_body_digest(self):
        self.assertEqual(
            binder.body_digest("body"),
            hashlib.sha256(b"body").hexdigest(),
        )

    def test_marker_digest(self):
        digest = "a" * 64
        self.assertEqual(
            binder.marker_digest(f"Gate\n{binder.MARKER} {digest}\n"),
            digest,
        )

    def test_marker_digest_missing(self):
        self.assertIsNone(binder.marker_digest("Gate passed\n"))

    def test_marker_digest_rejects_duplicate(self):
        summary = (
            f"{binder.MARKER} {'a' * 64}\n"
            f"{binder.MARKER} {'b' * 64}"
        )
        with self.assertRaises(binder.BindingError):
            binder.marker_digest(summary)

    def test_marker_digest_rejects_malformed(self):
        with self.assertRaises(binder.BindingError):
            binder.marker_digest(f"{binder.MARKER} NOT-A-DIGEST\n")


class QueueDigestTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "members.json"

    def write(self, members):
        payload = {
            "repository": "oahcom/AiMemoryBrainArchitecture",
            "tail_pr": 2,
            "base_ref": "main",
            "head_ref": "refs/heads/feature",
            "base_sha": "1" * 40,
            "candidate_sha": "2" * 40,
            "members": members,
        }
        self.path.write_text(json.dumps(payload), encoding="utf-8")
        return binder.queue_digest_from_file(self.path)

    def test_queue_digest_covers_member_content_and_order(self):
        first = [member(1, 1, "one"), member(2, 2, "two")]
        digest = self.write(first)
        self.assertEqual(digest, self.write(list(reversed(first))))
        self.assertNotEqual(
            digest,
            self.write([
                member(0, 2, "two"),
                member(1, 1, "one"),
            ]),
        )
        self.assertNotEqual(
            digest,
            self.write([
                member(1, 1, "changed"),
                member(2, 2, "two"),
            ]),
        )

    def test_rejects_missing_manifest(self):
        with self.assertRaises(binder.BindingError):
            binder.queue_digest_from_file(self.path)

    def test_rejects_empty_members(self):
        payload = {
            "repository": "repo",
            "tail_pr": 1,
            "base_ref": "main",
            "head_ref": "feature",
            "base_sha": "1" * 40,
            "candidate_sha": "2" * 40,
            "members": [],
        }
        self.path.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaises(binder.BindingError):
            binder.queue_digest_from_file(self.path)

    def test_rejects_member_body_digest_mismatch(self):
        item = member(1, 1, "body")
        item["body_sha256"] = "0" * 64
        payload = {
            "repository": "repo",
            "tail_pr": 1,
            "base_ref": "main",
            "head_ref": "feature",
            "base_sha": "1" * 40,
            "candidate_sha": "2" * 40,
            "members": [item],
        }
        self.path.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaises(binder.BindingError):
            binder.queue_digest_from_file(self.path)

    def test_rejects_duplicate_positions(self):
        with self.assertRaises(binder.BindingError):
            self.write([member(1, 1, "one"), member(1, 2, "two")])

    def test_rejects_duplicate_pull_request_numbers(self):
        with self.assertRaises(binder.BindingError):
            self.write([member(1, 1, "one"), member(2, 1, "two")])


class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.env = mock.patch.dict(os.environ, {
            "RUNNER_TEMP": self.directory.name,
            "HEAD_SHA": "a" * 40,
            "GITHUB_EVENT_NAME": "pull_request",
            "BODY_SHA256": "b" * 64,
            "PR_NUMBER": "123",
        })
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_capture_pull_request(self):
        binder.capture()
        payload = json.loads(
            (Path(self.directory.name) / "session-evidence-input.json")
            .read_text(encoding="utf-8")
        )
        self.assertEqual(payload, {
            "event": "pull_request",
            "head_sha": "a" * 40,
            "digest": "b" * 64,
            "pr_number": 123,
        })

    def test_capture_requires_head_sha(self):
        os.environ.pop("HEAD_SHA")
        with self.assertRaises(binder.BindingError):
            binder.capture()

    def test_capture_rejects_invalid_body_digest(self):
        os.environ["BODY_SHA256"] = "invalid"
        with self.assertRaises(binder.BindingError):
            binder.capture()

    def test_capture_rejects_invalid_pr_number(self):
        os.environ["PR_NUMBER"] = "0"
        with self.assertRaises(binder.BindingError):
            binder.capture()

    def test_capture_rejects_unsupported_event(self):
        os.environ["GITHUB_EVENT_NAME"] = "push"
        with self.assertRaises(binder.BindingError):
            binder.capture()

    def test_capture_merge_group_requires_matching_candidate_sha(self):
        os.environ["GITHUB_EVENT_NAME"] = "merge_group"
        os.environ["MERGE_GROUP_HEAD_SHA"] = "c" * 40
        with self.assertRaises(binder.BindingError):
            binder.capture()


class CurrentCheckRunTests(unittest.TestCase):
    HEAD = "a" * 40

    def setUp(self):
        self.env = mock.patch.dict(os.environ, {
            "GITHUB_RUN_ID": "100",
            "GITHUB_RUN_ATTEMPT": "2",
        })
        self.env.start()
        self.addCleanup(self.env.stop)

    def make_api(self, jobs=None, checks=None):
        api = object.__new__(binder.GitHubAPI)
        api.root = "https://api.github.com"
        api.repository = "owner/repository"
        api.responses = [
            {"jobs": jobs if jobs is not None else [{
                "name": binder.CHECK_RUN_NAME,
                "check_run_url": (
                    "https://api.github.com/repos/owner/repository/check-runs/55"
                ),
            }]},
            {"check_runs": checks if checks is not None else [{
                "id": 55,
                "name": binder.CHECK_RUN_NAME,
                "head_sha": self.HEAD,
                "output": {"summary": "Gate passed"},
            }]},
        ]
        api.request = lambda method, url, payload=None: api.responses.pop(0)
        return api

    def test_finds_unique_current_attempt_check_run(self):
        api = self.make_api()
        self.assertEqual(
            api.find_current_check_run(self.HEAD),
            (55, "Gate passed"),
        )

    def test_missing_current_attempt_job_fails_closed(self):
        with self.assertRaises(binder.BindingError):
            self.make_api(jobs=[]).find_current_check_run(self.HEAD)

    def test_ambiguous_current_attempt_jobs_fail_closed(self):
        job = {
            "name": binder.CHECK_RUN_NAME,
            "check_run_url": (
                "https://api.github.com/repos/owner/repository/check-runs/55"
            ),
        }
        with self.assertRaises(binder.BindingError):
            self.make_api(jobs=[job, job]).find_current_check_run(self.HEAD)

    def test_missing_check_run_url_fails_closed(self):
        with self.assertRaises(binder.BindingError):
            self.make_api(jobs=[{"name": binder.CHECK_RUN_NAME}]).find_current_check_run(
                self.HEAD
            )

    def test_invalid_check_run_url_fails_closed(self):
        job = {"name": binder.CHECK_RUN_NAME, "check_run_url": "not-a-url"}
        with self.assertRaises(binder.BindingError):
            self.make_api(jobs=[job]).find_current_check_run(self.HEAD)

    def test_check_run_url_with_wrong_path_fails_closed(self):
        job = {
            "name": binder.CHECK_RUN_NAME,
            "check_run_url": (
                "https://api.github.com/repos/owner/repository/check-runs/55/extra"
            ),
        }
        with self.assertRaises(binder.BindingError):
            self.make_api(jobs=[job]).find_current_check_run(self.HEAD)

    def test_check_run_head_sha_mismatch_fails_closed(self):
        item = {
            "id": 55,
            "name": binder.CHECK_RUN_NAME,
            "head_sha": "b" * 40,
            "output": {"summary": "Gate passed"},
        }
        with self.assertRaises(binder.BindingError):
            self.make_api(checks=[item]).find_current_check_run(self.HEAD)

    def test_check_run_name_mismatch_fails_closed(self):
        item = {
            "id": 55,
            "name": "Different Check",
            "head_sha": self.HEAD,
            "output": {"summary": "Gate passed"},
        }
        with self.assertRaises(binder.BindingError):
            self.make_api(checks=[item]).find_current_check_run(self.HEAD)

    def test_check_run_id_mismatch_fails_closed(self):
        item = {
            "id": 56,
            "name": binder.CHECK_RUN_NAME,
            "head_sha": self.HEAD,
            "output": {"summary": "Gate passed"},
        }
        with self.assertRaises(binder.BindingError):
            self.make_api(checks=[item]).find_current_check_run(self.HEAD)

    def test_duplicate_matching_check_runs_fail_closed(self):
        item = {
            "id": 55,
            "name": binder.CHECK_RUN_NAME,
            "head_sha": self.HEAD,
            "output": {"summary": "Gate passed"},
        }
        with self.assertRaises(binder.BindingError):
            self.make_api(checks=[item, item]).find_current_check_run(self.HEAD)

    # Fixtures for the pre-marker Check Run state: GitHub reports
    # output.summary as null until the binding PATCH writes text.
    def check_item(self, summary):
        return {
            "id": 55,
            "name": binder.CHECK_RUN_NAME,
            "head_sha": self.HEAD,
            "output": {"title": "", "summary": summary, "text": None},
        }

    def test_null_output_summary_is_normalized_and_flows_onward(self):
        api = self.make_api(checks=[self.check_item(None)])
        check_id, summary = api.find_current_check_run(self.HEAD)
        self.assertEqual((check_id, summary), (55, ""))
        # The next consumer in finalize must see a string, not None.
        self.assertIsNone(binder.marker_digest(summary))

    def test_empty_output_summary_is_accepted(self):
        api = self.make_api(checks=[self.check_item("")])
        self.assertEqual(api.find_current_check_run(self.HEAD), (55, ""))
        self.assertIsNone(binder.marker_digest(""))

    def test_non_string_output_summary_still_fails_closed(self):
        for value in (0, False, [], {"text": "x"}):
            with self.subTest(summary=value):
                api = self.make_api(checks=[self.check_item(value)])
                with self.assertRaises(binder.BindingError):
                    api.find_current_check_run(self.HEAD)

    def test_null_summary_on_read_is_normalized_for_retry_budget(self):
        api = object.__new__(binder.GitHubAPI)
        api.root = "https://api.github.com"
        api.repository = "owner/repository"
        api.responses = [{"id": 55, "output": {"title": "", "summary": None}}]
        api.request = lambda method, url, payload=None: api.responses.pop(0)
        self.assertEqual(api.get_check_run_summary(55), "")


class BindingTests(unittest.TestCase):
    HEAD = "a" * 40

    class FakeAPI:
        def __init__(
            self,
            summary="",
            *,
            visible_after=0,
            pull_body="validated body",
        ):
            self.summary = summary
            self.pending_summary = None
            self.patch_count = 0
            self.get_count = 0
            self.visible_after = visible_after
            self.pull_body = pull_body
            self.patched_summary = None

        def find_current_check_run(self, head_sha):
            if head_sha != BindingTests.HEAD:
                raise binder.BindingError("unexpected head SHA")
            return 55, self.summary

        def patch_check_run_summary(self, check_id, summary):
            self.patch_count += 1
            self.patched_summary = summary
            self.pending_summary = summary

        def get_check_run_summary(self, check_id):
            self.get_count += 1
            if (
                self.pending_summary is not None
                and self.get_count > self.visible_after
            ):
                self.summary = self.pending_summary
            return self.summary

        def get_pull_body(self, number):
            return self.pull_body

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.env = mock.patch.dict(os.environ, {
            "RUNNER_TEMP": self.directory.name,
            "HEAD_SHA": self.HEAD,
        })
        self.env.start()
        self.addCleanup(self.env.stop)
        self.write_identity()
        self.sleep_patcher = mock.patch.object(binder.time, "sleep")
        self.sleep_patcher.start()
        self.addCleanup(self.sleep_patcher.stop)

    def write_identity(self, body="validated body"):
        identity = {
            "event": "pull_request",
            "head_sha": self.HEAD,
            "digest": binder.body_digest(body),
            "pr_number": 123,
        }
        (Path(self.directory.name) / "session-evidence-input.json").write_text(
            json.dumps(identity), encoding="utf-8"
        )
        return identity

    def test_empty_summary_patches_once_and_preserves_existing_text(self):
        api = self.FakeAPI(summary="Original gate summary")
        binder.finalize(api)
        self.assertEqual(api.patch_count, 1)
        self.assertIn("Original gate summary", api.patched_summary)
        self.assertIn(
            f"{binder.MARKER} {binder.body_digest('validated body')}",
            api.patched_summary,
        )

    def test_same_digest_is_idempotent_without_patch(self):
        digest = binder.body_digest("validated body")
        api = self.FakeAPI(summary=f"Existing summary\n{binder.MARKER} {digest}\n")
        binder.finalize(api)
        self.assertEqual(api.patch_count, 0)

    def test_different_digest_fails_without_patch(self):
        api = self.FakeAPI(summary=f"{binder.MARKER} {'c' * 64}\n")
        with self.assertRaises(binder.BindingError):
            binder.finalize(api)
        self.assertEqual(api.patch_count, 0)

    def test_duplicate_marker_fails_without_patch(self):
        summary = (
            f"{binder.MARKER} {'b' * 64}\n"
            f"{binder.MARKER} {'b' * 64}\n"
        )
        api = self.FakeAPI(summary=summary)
        with self.assertRaises(binder.BindingError):
            binder.finalize(api)
        self.assertEqual(api.patch_count, 0)

    def test_malformed_marker_fails_without_patch(self):
        api = self.FakeAPI(summary=f"{binder.MARKER} malformed\n")
        with self.assertRaises(binder.BindingError):
            binder.finalize(api)
        self.assertEqual(api.patch_count, 0)

    def test_delayed_get_visibility_succeeds_within_retry_budget(self):
        api = self.FakeAPI(summary="Existing summary", visible_after=2)
        binder.finalize(api)
        self.assertEqual(api.patch_count, 1)
        self.assertGreaterEqual(api.get_count, 3)
        self.assertLessEqual(api.get_count, binder.VERIFY_ATTEMPTS)

    def test_persistent_summary_mismatch_fails(self):
        api = self.FakeAPI(
            summary="Existing summary",
            visible_after=binder.VERIFY_ATTEMPTS + 1,
        )
        with self.assertRaises(binder.BindingError):
            binder.finalize(api)
        self.assertEqual(api.patch_count, 1)
        self.assertEqual(api.get_count, binder.VERIFY_ATTEMPTS)

    def test_pr_body_change_raises_body_changed(self):
        api = self.FakeAPI(pull_body="changed body")
        with self.assertRaises(binder.BodyChanged):
            binder.finalize(api)
        self.assertEqual(api.patch_count, 1)


class StaticWorkflowContractTests(unittest.TestCase):
    def test_session_evidence_workflow_contract(self):
        root = Path(__file__).resolve().parents[2]
        content = (
            root / ".github/workflows/session-evidence.yml"
        ).read_text(encoding="utf-8")
        top_level = content.split("\njobs:", 1)[0]
        self.assertRegex(
            top_level,
            r"(?m)^permissions:\s*\n"
            r"(?:^  [A-Za-z0-9_-]+:\s*[^\n]*\n)*",
        )
        self.assertNotRegex(top_level, r"(?m)^  checks:\s*write\s*$")
        validate_match = re.search(
            r"(?ms)^  validate:\s*\n(.*?)(?=^  [A-Za-z0-9_-]+:|\Z)",
            content,
        )
        self.assertIsNotNone(validate_match)
        self.assertRegex(
            validate_match.group(1),
            r"(?m)^    permissions:\s*\n"
            r"(?:(?!^    [A-Za-z0-9_-]+:).*\n)*"
            r"^      checks:\s*write\s*$",
        )
        self.assertIn(
            "python3 scripts/ci/bind_session_evidence_input.py capture",
            content,
        )
        self.assertIn(
            "python3 scripts/ci/bind_session_evidence_input.py finalize",
            content,
        )
        for variable in (
            "GITHUB_RUN_ID",
            "GITHUB_RUN_ATTEMPT",
            "HEAD_SHA",
            "MERGE_GROUP_HEAD_SHA",
            "RUNNER_TEMP",
        ):
            self.assertRegex(
                content,
                rf"(?m)^\s+{variable}:\s*\$\{{\{{",
                msg=f"{variable} must be passed through workflow env",
            )


if __name__ == "__main__":
    unittest.main()
