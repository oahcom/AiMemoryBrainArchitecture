from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from email.message import Message
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bind_gov_doc_001_input as binding
from test_bind_gov_doc_001_input import (
    FakeGitHubAPI,
    FakeHTTPResponse,
    make_http_error,
)


class CheckRunPathFromJobUrlTests(unittest.TestCase):
    """Fail closed on every job URL that is not this repo's Check Run."""

    def setUp(self):
        self.api = binding.GitHubAPI(
            token="test-token",
            repository="oahcom/AiMemoryBrainArchitecture",
            api_url="https://api.github.com",
        )

    def test_real_job_url_yields_id_and_path(self):
        self.assertEqual(
            self.api._check_run_path_from_job_url(
                "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/"
                "check-runs/12345"
            ),
            (
                12345,
                "/repos/oahcom/AiMemoryBrainArchitecture/check-runs/12345",
            ),
        )

    def test_api_base_path_is_preserved_but_not_returned(self):
        api = binding.GitHubAPI(
            token="test-token",
            repository="oahcom/AiMemoryBrainArchitecture",
            api_url="https://ghe.example/api/v3",
        )

        self.assertEqual(
            api._check_run_path_from_job_url(
                "https://ghe.example/api/v3/repos/oahcom/"
                "AiMemoryBrainArchitecture/check-runs/7"
            ),
            (7, "/repos/oahcom/AiMemoryBrainArchitecture/check-runs/7"),
        )

    def test_malformed_job_urls_fail_closed(self):
        bad_urls = (
            None,
            123,
            "",
            "not a url",
            "https://attacker.example/repos/oahcom/"
            "AiMemoryBrainArchitecture/check-runs/12345",
            "http://api.github.com/repos/oahcom/"
            "AiMemoryBrainArchitecture/check-runs/12345",
            "https://api.github.com/repos/attacker/other/check-runs/12345",
            "https://api.github.com/repos/oahcom/"
            "AiMemoryBrainArchitecture/check-runs/12345?x=1",
            "https://api.github.com/repos/oahcom/"
            "AiMemoryBrainArchitecture/check-runs/12345#frag",
            "https://api.github.com/repos/oahcom/"
            "AiMemoryBrainArchitecture/check-runs/12345/",
            "https://api.github.com/repos/oahcom/"
            "AiMemoryBrainArchitecture/check-runs/abc",
            "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/42",
        )

        for url in bad_urls:
            with self.subTest(url=url):
                with self.assertRaises(binding.BindingError):
                    self.api._check_run_path_from_job_url(url)

    def test_api_url_components_are_rejected(self):
        for api_url in (
            "https://api.github.com?x=1",
            "https://user:pass@api.github.com",
            "ftp://api.github.com",
            "not-a-url",
        ):
            with self.subTest(api_url=api_url):
                with self.assertRaises(binding.BindingError):
                    binding.GitHubAPI(
                        token="test-token",
                        repository="oahcom/AiMemoryBrainArchitecture",
                        api_url=api_url,
                    )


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
        body = "Bilingual manifest: 瀹屾暣\n"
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

            self.write_candidate_output(capture_output)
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


class MainExitCodeTests(unittest.TestCase):
    """`main()` exit codes separate environment faults from gate verdicts."""

    BODY = "body used by gate"
    SHA = "a" * 40

    def run_finalize(self, tempdir, urlopen, api=None, attempt="1"):
        snapshot = {
            "event_name": "pull_request",
            "body_sha256": hashlib.sha256(self.BODY.encode("utf-8")).hexdigest(),
            "head_sha": self.SHA,
            "pr_number": 1728,
            "check_run_name": binding.CHECK_RUN_NAME,
        }
        (Path(tempdir) / "gov-doc-001-input.json").write_text(
            json.dumps(snapshot),
            encoding="utf-8",
        )
        env = {
            "RUNNER_TEMP": tempdir,
            "GITHUB_STEP_SUMMARY": str(Path(tempdir) / "step-summary.md"),
            "GITHUB_TOKEN": "test-token",
            "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_RUN_ID": "987654",
            "GITHUB_RUN_ATTEMPT": attempt,
        }
        stdout = io.StringIO()
        stderr = io.StringIO()

        with patch.dict(os.environ, env, clear=True):
            with patch.object(sys, "argv", ["bind_gov_doc_001_input.py", "finalize"]):
                with patch.object(binding.urllib.request, "urlopen", side_effect=urlopen):
                    with patch.object(binding.time, "sleep"):
                        with contextlib.redirect_stdout(stdout):
                            with contextlib.redirect_stderr(stderr):
                                if api is None:
                                    rc = binding.main()
                                else:
                                    with patch.object(binding, "GitHubAPI", return_value=api):
                                        rc = binding.main()

        return rc, stdout.getvalue(), stderr.getvalue()

    def test_installation_403_fails_closed_when_binding_unavailable(self):
        calls = []

        def fake_urlopen(request, timeout=30):
            calls.append(request.full_url)

            if "/actions/runs/" in request.full_url:
                raise urllib.error.HTTPError(
                    request.full_url,
                    403,
                    "Forbidden",
                    Message(),
                    io.BytesIO(b'{"message":"API rate limit exceeded for installation"}'),
                )

            if request.full_url.endswith("/graphql"):
                return FakeHTTPResponse(
                    json.dumps(
                        {
                            "data": {
                                "repository": {"pullRequest": {"body": self.BODY}}
                            }
                        }
                    ).encode("utf-8")
                )

            raise AssertionError(f"unexpected request: {request.full_url}")

        with tempfile.TemporaryDirectory() as tempdir:
            rc, stdout, stderr = self.run_finalize(tempdir, fake_urlopen)
            summary = (Path(tempdir) / "step-summary.md").read_text(encoding="utf-8")

        self.assertEqual(rc, 2)
        self.assertEqual(
            sum("/actions/runs/" in url for url in calls),
            1,
        )
        self.assertTrue(any(url.endswith("/graphql") for url in calls))
        self.assertNotIn("GOV_DOC_001_INPUT_VALIDATED_BINDING_UNAVAILABLE", stdout)
        self.assertNotIn("GOV_DOC_001_INPUT_BOUND", stdout)
        self.assertIn("::error::", stderr)
        self.assertIn("NOT BOUND", summary)
        self.assertIn("installation", summary)

    def test_generic_check_runs_403_stays_fatal(self):
        def fake_urlopen(request, timeout=30):
            if "/actions/runs/" in request.full_url:
                raise urllib.error.HTTPError(
                    request.full_url,
                    403,
                    "Forbidden",
                    Message(),
                    io.BytesIO(b'{"message":"Resource not accessible by integration"}'),
                )

            raise AssertionError(f"unexpected request: {request.full_url}")

        with tempfile.TemporaryDirectory() as tempdir:
            rc, stdout, _ = self.run_finalize(tempdir, fake_urlopen)

        self.assertEqual(rc, 2)
        self.assertNotIn("GOV_DOC_001_INPUT_BOUND", stdout)

    def test_changed_body_after_capture_still_exits_3(self):
        api = FakeGitHubAPI(live_body="changed after capture")

        def no_network(request, timeout=30):
            raise AssertionError(f"unexpected request: {request.full_url}")

        with tempfile.TemporaryDirectory() as tempdir:
            rc, stdout, stderr = self.run_finalize(tempdir, no_network, api=api)

        self.assertEqual(rc, 3)
        self.assertIn("PR body changed", stderr)
        self.assertNotIn("GOV_DOC_001_INPUT_BOUND", stdout)

    def test_rerun_with_unchanged_live_body_still_binds(self):
        api = FakeGitHubAPI(live_body=self.BODY)

        def no_network(request, timeout=30):
            raise AssertionError(f"unexpected request: {request.full_url}")

        with tempfile.TemporaryDirectory() as tempdir:
            rc, stdout, stderr = self.run_finalize(
                tempdir,
                no_network,
                api=api,
                attempt="2",
            )

        self.assertEqual(rc, 0)
        self.assertIn("GOV_DOC_001_INPUT_BOUND", stdout)
        self.assertNotIn("PR body changed", stderr)

    def test_rerun_with_changed_live_body_still_exits_3(self):
        api = FakeGitHubAPI(live_body="changed after capture on rerun")

        def no_network(request, timeout=30):
            raise AssertionError(f"unexpected request: {request.full_url}")

        with tempfile.TemporaryDirectory() as tempdir:
            rc, stdout, stderr = self.run_finalize(
                tempdir,
                no_network,
                api=api,
                attempt="2",
            )

        self.assertEqual(rc, 3)
        self.assertIn("PR body changed", stderr)
        self.assertNotIn("GOV_DOC_001_INPUT_BOUND", stdout)

    def test_check_run_name_env_override_and_default_compatibility(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(binding.resolve_check_run_name(), binding.CHECK_RUN_NAME)
        with patch.dict(os.environ, {"CHECK_RUN_NAME": "   "}, clear=True):
            self.assertEqual(binding.resolve_check_run_name(), binding.CHECK_RUN_NAME)
        with patch.dict(os.environ, {"CHECK_RUN_NAME": "ci-docs-protocol-hygiene"}, clear=True):
            self.assertEqual(binding.resolve_check_run_name(), "ci-docs-protocol-hygiene")

        with tempfile.TemporaryDirectory() as tempdir:
            env = {
                "RUNNER_TEMP": tempdir,
                "GITHUB_EVENT_NAME": "pull_request",
                "PR_NUMBER": "1728",
                "PR_BODY": self.BODY,
                "HEAD_SHA": self.SHA,
                "CHECK_RUN_NAME": "ci-docs-protocol-hygiene",
            }
            with patch.dict(os.environ, env, clear=True):
                rc = binding.capture()
            self.assertEqual(rc, 0)
            snapshot = json.loads(
                (Path(tempdir) / "gov-doc-001-input.json").read_text(encoding="utf-8")
            )
            self.assertEqual(snapshot["check_run_name"], "ci-docs-protocol-hygiene")

            finalize_env = {
                "RUNNER_TEMP": tempdir,
                "GITHUB_EVENT_NAME": "pull_request",
                "GITHUB_RUN_ID": "987654",
                "GITHUB_RUN_ATTEMPT": "1",
                "CHECK_RUN_NAME": "ci-docs-protocol-hygiene",
            }
            api = FakeGitHubAPI(live_body=self.BODY)
            with patch.dict(os.environ, finalize_env, clear=True):
                rc = binding.finalize(api)
            self.assertEqual(rc, 0)
            self.assertEqual(api.find_calls[-1][3], "ci-docs-protocol-hygiene")

            # Mismatched CHECK_RUN_NAME must still fail closed.
            with patch.dict(os.environ, {**finalize_env, "CHECK_RUN_NAME": "other-job"}, clear=True):
                with self.assertRaises(binding.BindingError):
                    binding.finalize(api)


if __name__ == "__main__":
    unittest.main()
