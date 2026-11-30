from __future__ import annotations

import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import bind_gov_doc_001_input as binding


class FakeGitHubAPI:
    def __init__(
        self,
        summary: str = "",
        live_body: str = "body used by gate",
        fail_patch: bool = False,
        check_run_found: bool = True,
        stale_reads: int = 0,
    ):
        self.summary = summary
        self.pre_patch_summary = summary
        self.stale_reads = stale_reads
        self.live_body = live_body
        self.fail_patch = fail_patch
        self.check_run_found = check_run_found
        self.patched_summary = None

    def find_current_check_run(self, head_sha, run_id, run_attempt, check_name):
        if not self.check_run_found:
            raise binding.BindingError("current Check Run not found")
        return 12345, self.summary

    def patch_check_run_summary(self, check_run_id, summary):
        if self.fail_patch:
            raise binding.BindingError("mock Check Run summary PATCH failure")
        self.patched_summary = summary
        self.summary = summary

    def get_check_run_summary(self, check_run_id):
        if self.stale_reads:
            self.stale_reads -= 1
            return self.pre_patch_summary
        return self.summary

    def get_pull_body(self, pull_number):
        return self.live_body


class InputBindingTests(unittest.TestCase):
    def write_candidate_output(self, path, body="queue member body"):
        document = {
            "repository": "oahcom/AiMemoryBrainArchitecture",
            "tail_pr": 1728,
            "base_ref": "main",
            "head_ref": "gh-readonly-queue/main/pr-1728-test",
            "base_sha": "c" * 40,
            "candidate_sha": "d" * 40,
            "members": [
                {
                    "position": 1,
                    "number": 1728,
                    "head_sha": "a" * 40,
                    "state": "open",
                    "base_ref": "main",
                    "body": body,
                    "body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
                }
            ],
        }
        path.write_text(json.dumps(document), encoding="utf-8")
        return document

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.path = Path(self.tempdir.name) / "gov-doc-001-input.json"
        self.snapshot = {
            "body_sha256": hashlib.sha256(
                b"body used by gate"
            ).hexdigest(),
            "head_sha": "a" * 40,
            "pr_number": 1728,
            "check_run_name": binding.CHECK_RUN_NAME,
        }
        self.path.write_text(json.dumps(self.snapshot), encoding="utf-8")
        self.env = {
            "RUNNER_TEMP": self.tempdir.name,
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_RUN_ID": "987654",
            "GITHUB_RUN_ATTEMPT": "1",
        }

    def test_digest_is_sha256_of_exact_utf8_body(self):
        body = "Bilingual manifest: 完整\n"
        expected = hashlib.sha256(body.encode("utf-8")).hexdigest()
        self.assertEqual(binding.body_digest(body), expected)

    def test_body_change_after_capture_is_nonzero(self):
        api = FakeGitHubAPI(live_body="changed body")
        with patch.dict(os.environ, self.env, clear=False):
            with self.assertRaises(binding.BodyChanged):
                binding.finalize(api)

    def test_summary_write_failure_is_nonzero(self):
        api = FakeGitHubAPI(fail_patch=True)
        with patch.dict(os.environ, self.env, clear=False):
            with self.assertRaises(binding.BindingError):
                binding.finalize(api)

    def test_check_run_not_found_is_nonzero(self):
        api = FakeGitHubAPI(check_run_found=False)
        with patch.dict(os.environ, self.env, clear=False):
            with self.assertRaises(binding.BindingError):
                binding.finalize(api)

    def test_duplicate_marker_is_rejected(self):
        summary = (
            "AI-GATE-INPUT-SHA256: " + "a" * 64 + "\n"
            "AI-GATE-INPUT-SHA256: " + "b" * 64 + "\n"
        )
        with self.assertRaises(binding.BindingError):
            binding.marker_digest(summary)

    def test_malformed_marker_is_rejected(self):
        summary = "AI-GATE-INPUT-SHA256: " + "A" * 64
        with self.assertRaises(binding.BindingError):
            binding.marker_digest(summary)

    def test_success_patches_and_verifies_summary_marker(self):
        api = FakeGitHubAPI()
        with patch.dict(os.environ, self.env, clear=False):
            self.assertEqual(binding.finalize(api), 0)

        expected = self.snapshot["body_sha256"]
        self.assertEqual(
            binding.marker_digest(api.patched_summary),
            expected,
        )
        self.assertIn(binding.MARKER + " " + expected, api.patched_summary)

    def test_lagging_summary_read_is_retried(self):
        api = FakeGitHubAPI(stale_reads=3)
        with patch.dict(os.environ, self.env, clear=False):
            with patch.object(binding, "VERIFY_DELAY_SECONDS", 0):
                self.assertEqual(binding.finalize(api), 0)

        self.assertEqual(
            binding.marker_digest(api.patched_summary),
            self.snapshot["body_sha256"],
        )

    def test_summary_that_never_shows_the_marker_is_nonzero(self):
        api = FakeGitHubAPI(stale_reads=99)
        with patch.dict(os.environ, self.env, clear=False):
            with patch.object(binding, "VERIFY_DELAY_SECONDS", 0):
                with self.assertRaises(binding.BindingError):
                    binding.finalize(api)


    def test_merge_group_capture_snapshots_queue_digest(self):
        with tempfile.TemporaryDirectory() as tempdir:
            output = Path(tempdir) / "merge-group-capture.json"
            env = {
                "RUNNER_TEMP": tempdir,
                "GITHUB_EVENT_NAME": "merge_group",
                "MERGE_GROUP_HEAD_SHA": "d" * 40,
            }

            def fake_candidate(path):
                self.write_candidate_output(path)

            with patch.dict(os.environ, env, clear=True):
                with patch.object(binding, "run_candidate", side_effect=fake_candidate):
                    self.assertEqual(binding.capture(), 0)

            snapshot = json.loads(
                (Path(tempdir) / "gov-doc-001-input.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(snapshot["event_name"], "merge_group")
            self.assertEqual(
                snapshot["queue_sha256"],
                binding.queue_digest_from_file(output),
            )
            self.assertEqual(snapshot["head_sha"], "d" * 40)

    def test_merge_group_candidate_resolution_failure_is_nonzero(self):
        with tempfile.TemporaryDirectory() as tempdir:
            env = {
                "RUNNER_TEMP": tempdir,
                "GITHUB_EVENT_NAME": "merge_group",
                "MERGE_GROUP_HEAD_SHA": "d" * 40,
            }
            with patch.dict(os.environ, env, clear=True):
                with patch.object(
                    binding,
                    "run_candidate",
                    side_effect=binding.BindingError("mock queue resolution failure"),
                ):
                    with self.assertRaises(binding.BindingError):
                        binding.capture()

    def test_merge_group_finalize_binds_gate_and_fresh_queue(self):
        with tempfile.TemporaryDirectory() as tempdir:
            runner_temp = Path(tempdir)
            capture_output = runner_temp / "merge-group-capture.json"
            gate_output = runner_temp / "merge-group-members.json"
            fresh_output = runner_temp / "merge-group-finalize.json"

            document = self.write_candidate_output(capture_output)
            self.write_candidate_output(gate_output)
            expected_digest = binding.queue_digest_from_file(capture_output)

            snapshot = {
                "event_name": "merge_group",
                "queue_sha256": expected_digest,
                "head_sha": "d" * 40,
                "check_run_name": binding.CHECK_RUN_NAME,
            }
            (runner_temp / "gov-doc-001-input.json").write_text(
                json.dumps(snapshot),
                encoding="utf-8",
            )

            env = {
                "RUNNER_TEMP": tempdir,
                "GITHUB_EVENT_NAME": "merge_group",
                "GITHUB_RUN_ID": "987654",
                "GITHUB_RUN_ATTEMPT": "1",
                "MERGE_GROUP_HEAD_SHA": "d" * 40,
            }

            def fake_candidate(path):
                self.write_candidate_output(path)

            api = FakeGitHubAPI()
            with patch.dict(os.environ, env, clear=True):
                with patch.object(binding, "run_candidate", side_effect=fake_candidate):
                    self.assertEqual(binding.finalize(api), 0)

            self.assertEqual(
                binding.marker_digest(api.patched_summary),
                expected_digest,
            )
            self.assertTrue(fresh_output.is_file())

    def test_merge_group_finalize_rejects_changed_fresh_queue(self):
        with tempfile.TemporaryDirectory() as tempdir:
            runner_temp = Path(tempdir)
            capture_output = runner_temp / "merge-group-capture.json"
            gate_output = runner_temp / "merge-group-members.json"

            self.write_candidate_output(capture_output, body="original body")
            self.write_candidate_output(gate_output, body="original body")
            expected_digest = binding.queue_digest_from_file(capture_output)

            snapshot = {
                "event_name": "merge_group",
                "queue_sha256": expected_digest,
                "head_sha": "d" * 40,
                "check_run_name": binding.CHECK_RUN_NAME,
            }
            (runner_temp / "gov-doc-001-input.json").write_text(
                json.dumps(snapshot),
                encoding="utf-8",
            )

            env = {
                "RUNNER_TEMP": tempdir,
                "GITHUB_EVENT_NAME": "merge_group",
                "GITHUB_RUN_ID": "987654",
                "GITHUB_RUN_ATTEMPT": "1",
                "MERGE_GROUP_HEAD_SHA": "d" * 40,
            }

            def changed_candidate(path):
                self.write_candidate_output(path, body="changed body")

            api = FakeGitHubAPI()
            with patch.dict(os.environ, env, clear=True):
                with patch.object(
                    binding,
                    "run_candidate",
                    side_effect=changed_candidate,
                ):
                    with self.assertRaises(binding.BodyChanged):
                        binding.finalize(api)

    def test_merge_group_finalize_rejects_gate_queue_mismatch(self):
        with tempfile.TemporaryDirectory() as tempdir:
            runner_temp = Path(tempdir)
            capture_output = runner_temp / "merge-group-capture.json"
            gate_output = runner_temp / "merge-group-members.json"

            self.write_candidate_output(capture_output, body="captured body")
            self.write_candidate_output(gate_output, body="gate used another body")
            expected_digest = binding.queue_digest_from_file(capture_output)

            snapshot = {
                "event_name": "merge_group",
                "queue_sha256": expected_digest,
                "head_sha": "d" * 40,
                "check_run_name": binding.CHECK_RUN_NAME,
            }
            (runner_temp / "gov-doc-001-input.json").write_text(
                json.dumps(snapshot),
                encoding="utf-8",
            )

            env = {
                "RUNNER_TEMP": tempdir,
                "GITHUB_EVENT_NAME": "merge_group",
                "GITHUB_RUN_ID": "987654",
                "GITHUB_RUN_ATTEMPT": "1",
                "MERGE_GROUP_HEAD_SHA": "d" * 40,
            }

            def unchanged_candidate(path):
                self.write_candidate_output(path, body="captured body")

            api = FakeGitHubAPI()
            with patch.dict(os.environ, env, clear=True):
                with patch.object(
                    binding,
                    "run_candidate",
                    side_effect=unchanged_candidate,
                ):
                    with self.assertRaises(binding.BodyChanged):
                        binding.finalize(api)


class CaptureTests(unittest.TestCase):
    def test_capture_writes_digest_snapshot(self):
        with tempfile.TemporaryDirectory() as tempdir:
            env = {
                "RUNNER_TEMP": tempdir,
                "GITHUB_EVENT_NAME": "pull_request",
                "PR_BODY": "exact body",
                "PR_NUMBER": "1728",
                "HEAD_SHA": "b" * 40,
            }
            with patch.dict(os.environ, env, clear=True):
                self.assertEqual(binding.capture(), 0)

            snapshot = json.loads(
                (Path(tempdir) / "gov-doc-001-input.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(
                snapshot["body_sha256"],
                hashlib.sha256(b"exact body").hexdigest(),
            )
            self.assertEqual(snapshot["head_sha"], "b" * 40)
            self.assertEqual(snapshot["pr_number"], 1728)

    def test_merge_group_capture_without_head_sha_is_fail_closed(self):
        with patch.dict(
            os.environ,
            {"GITHUB_EVENT_NAME": "merge_group"},
            clear=True,
        ):
            with self.assertRaises(binding.BindingError):
                binding.capture()


if __name__ == "__main__":
    unittest.main()
