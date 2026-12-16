"""Regression tests for live PR-body capture during GOV-DOC-001 reruns."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))

import io
import urllib.error
from email.message import Message

import bind_gov_doc_001_input as binding
from test_bind_gov_doc_001_input import FakeGitHubAPI
from test_bind_gov_doc_001_input_cli import MainExitCodeTests


class LiveCaptureRerunRegressionTests(unittest.TestCase):
    def test_capture_with_api_uses_live_body_over_stale_event_payload_and_exports_github_env(self):
        with tempfile.TemporaryDirectory() as tempdir:
            github_env = Path(tempdir) / "github.env"
            api = FakeGitHubAPI(live_body="edited live body\nline 2")
            env = {
                "RUNNER_TEMP": tempdir,
                "GITHUB_EVENT_NAME": "pull_request",
                "GITHUB_RUN_ID": "987654",
                "GITHUB_RUN_ATTEMPT": "2",
                "GITHUB_ENV": str(github_env),
                "PR_NUMBER": "1802",
                "HEAD_SHA": "a" * 40,
                "PR_BODY": "stale webhook event body",
            }
            with patch.dict(os.environ, env, clear=False):
                self.assertEqual(binding.capture(api), 0)
                self.assertEqual(binding.finalize(api), 0)

            snap = json.loads((Path(tempdir) / "gov-doc-001-input.json").read_text(encoding="utf-8"))
            self.assertEqual(snap["body_sha256"], binding.body_digest("edited live body\nline 2"))
            body_file = Path(tempdir) / "gov-doc-001-pr-body.txt"
            self.assertEqual(body_file.read_text(encoding="utf-8"), "edited live body\nline 2")
            env_text = github_env.read_text(encoding="utf-8")
            self.assertIn("PR_BODY<<GOV_DOC_001_", env_text)
            self.assertIn("edited live body\nline 2", env_text)

    def test_same_step_shell_exports_live_pr_body_before_check_bilingual_docs(self):
        import subprocess

        repo_root = Path(__file__).resolve().parents[2]
        step_script = (repo_root / "scripts" / "ci" / "run_gov_doc_001_step.sh").read_text(encoding="utf-8")
        self.assertIn("gov-doc-001-pr-body.txt", step_script)
        self.assertIn("export PR_BODY", step_script)
        capture_pos = step_script.find("bind_gov_doc_001_input.py capture")
        reload_pos = step_script.find("gov-doc-001-pr-body.txt")
        check_pos = step_script.find("scripts/check_bilingual_docs.py")
        self.assertLess(capture_pos, reload_pos)
        self.assertLess(reload_pos, check_pos)

        with tempfile.TemporaryDirectory() as tempdir:
            body_file = Path(tempdir) / "gov-doc-001-pr-body.txt"
            expected = "live body line 1\nCloses #1850\nwith trailing newline\n"
            body_file.write_text(expected, encoding="utf-8")
            env = os.environ.copy()
            env["RUNNER_TEMP"] = tempdir
            env["GITHUB_EVENT_NAME"] = "pull_request"
            env["PR_BODY"] = "stale webhook body"
            proc = subprocess.run(
                [
                    "bash",
                    "-c",
                    'if [ "$GITHUB_EVENT_NAME" = "pull_request" ] && [ -n "${RUNNER_TEMP:-}" ] && [ -f "$RUNNER_TEMP/gov-doc-001-pr-body.txt" ]; then\n'
                    '  IFS= read -r -d "" PR_BODY < "$RUNNER_TEMP/gov-doc-001-pr-body.txt" || true\n'
                    '  export PR_BODY\n'
                    'fi\n'
                    'python3 -c "import os, sys; sys.stdout.write(os.environ[\'PR_BODY\'])"',
                ],
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(proc.stdout, expected)

    def test_body_edit_between_live_capture_and_finalize_still_raises_body_changed(self):
        with tempfile.TemporaryDirectory() as tempdir:
            api = FakeGitHubAPI(live_body="body at capture time")
            env = {
                "RUNNER_TEMP": tempdir,
                "GITHUB_EVENT_NAME": "pull_request",
                "GITHUB_RUN_ID": "987654",
                "GITHUB_RUN_ATTEMPT": "2",
                "PR_NUMBER": "1802",
                "HEAD_SHA": "a" * 40,
                "PR_BODY": "stale webhook event body",
            }
            with patch.dict(os.environ, env, clear=False):
                self.assertEqual(binding.capture(api), 0)
                api.live_body = "body edited mid-run"
                with self.assertRaises(binding.BodyChanged):
                    binding.finalize(api)


    @staticmethod
    def _make_http_error(status: int, body: bytes, headers: dict[str, str] | None = None) -> urllib.error.HTTPError:
        msg = Message()
        for k, v in (headers or {}).items():
            msg[k] = v
        return urllib.error.HTTPError(
            "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/check-runs/12345",
            status,
            f"HTTP {status}",
            msg,
            io.BytesIO(body),
        )

    def test_non_installation_429_on_check_run_discovery_fails_closed(self):
        api = binding.GitHubAPI("token", "oahcom/AiMemoryBrainArchitecture", "https://api.github.com")
        errors = [
            self._make_http_error(
                429,
                b'{"message":"You have exceeded a secondary rate limit"}',
                {"Retry-After": "0"},
            )
            for _ in range(binding.HTTP_MAX_RETRIES + 1)
        ]
        with patch.object(binding.urllib.request, "urlopen", side_effect=errors):
            with patch.object(binding.time, "sleep"):
                with self.assertRaises(binding.RateLimitExhausted):
                    api.request(
                        "GET",
                        "/repos/oahcom/AiMemoryBrainArchitecture/check-runs/12345",
                    )

    def test_unknown_429_without_installation_message_does_not_downgrade(self):
        api = binding.GitHubAPI("token", "oahcom/AiMemoryBrainArchitecture", "https://api.github.com")
        errors = [
            self._make_http_error(
                429,
                b'{"message":"Too Many Requests"}',
                {"Retry-After": "0"},
            )
            for _ in range(binding.HTTP_MAX_RETRIES + 1)
        ]
        with patch.object(binding.urllib.request, "urlopen", side_effect=errors):
            with patch.object(binding.time, "sleep"):
                with self.assertRaises(binding.RateLimitExhausted):
                    api.request(
                        "GET",
                        "/repos/oahcom/AiMemoryBrainArchitecture/check-runs/12345",
                    )

    def test_installation_429_on_check_run_discovery_is_environment_unavailable(self):
        api = binding.GitHubAPI("token", "oahcom/AiMemoryBrainArchitecture", "https://api.github.com")
        errors = [
            self._make_http_error(
                429,
                b'{"message":"API rate limit exceeded for installation ID 42"}',
                {"Retry-After": "0"},
            )
            for _ in range(binding.HTTP_MAX_RETRIES + 1)
        ]
        with patch.object(binding.urllib.request, "urlopen", side_effect=errors):
            with patch.object(binding.time, "sleep"):
                with self.assertRaises(binding.BindingEnvironmentUnavailable):
                    api.request(
                        "GET",
                        "/repos/oahcom/AiMemoryBrainArchitecture/check-runs/12345",
                    )


class PostPatchReadbackThrottleTests(unittest.TestCase):
    def test_post_patch_readback_installation_throttle_fails_closed(self):
        """P1-01 regression: installation throttle on post-PATCH readback MUST fail closed."""
        patched = {"count": 0}
        readbacks = {"count": 0}

        class _Resp:
            def __init__(self, payload):
                self._raw = json.dumps(payload).encode("utf-8")
                self.headers = Message()

            def read(self):
                return self._raw

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        def fake_urlopen(request, timeout=30):
            url = request.full_url
            method = request.get_method()
            if method == "GET" and "/actions/runs/" in url:
                return _Resp(
                    {
                        "jobs": [
                            {
                                "id": 777,
                                "name": binding.CHECK_RUN_NAME,
                                "check_run_url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/check-runs/777",
                            }
                        ]
                    }
                )
            if method == "GET" and url.endswith("/check-runs/777"):
                if patched["count"] == 0:
                    return _Resp(
                        {
                            "id": 777,
                            "name": binding.CHECK_RUN_NAME,
                            "head_sha": MainExitCodeTests.SHA,
                            "output": {"summary": "initial summary"},
                        }
                    )
                readbacks["count"] += 1
                hdrs = Message()
                hdrs["X-RateLimit-Remaining"] = "0"
                raise urllib.error.HTTPError(
                    url,
                    403,
                    "Forbidden",
                    hdrs,
                    io.BytesIO(
                        b'{"message":"API rate limit exceeded for installation ID 12345."}'
                    ),
                )
            if method == "PATCH" and url.endswith("/check-runs/777"):
                patched["count"] += 1
                return _Resp({"id": 777})
            raise AssertionError(f"unexpected request: {method} {url}")

        helper = MainExitCodeTests()
        with tempfile.TemporaryDirectory() as tempdir:
            rc, stdout, stderr = helper.run_finalize(tempdir, fake_urlopen)

        self.assertEqual(patched["count"], 1)
        self.assertGreaterEqual(readbacks["count"], 1)
        self.assertEqual(rc, 2)
        self.assertNotIn("GOV_DOC_001_INPUT_VALIDATED_BINDING_UNAVAILABLE", stdout)
        self.assertNotIn("GOV_DOC_001_INPUT_BOUND", stdout)
        self.assertIn("quota exhausted", stderr.lower())

    def test_pr_gate_splits_capture_bilingual_and_finalize_steps(self):
        import yaml

        repo_root = Path(__file__).resolve().parents[2]
        workflow = yaml.safe_load(
            (repo_root / ".github" / "workflows" / "pr-gate.yml").read_text(encoding="utf-8")
        )
        steps = workflow["jobs"]["gov-doc-001"]["steps"]
        step_runs = [
            str(s.get("run", "")) for s in steps
            if "scripts/ci/run_gov_doc_001_step.sh" in str(s.get("run", ""))
        ]
        self.assertEqual(len(step_runs), 1)
        step_script = (repo_root / "scripts" / "ci" / "run_gov_doc_001_step.sh").read_text(encoding="utf-8")
        capture_pos = step_script.find("bind_gov_doc_001_input.py capture")
        check_pos = step_script.find("scripts/check_bilingual_docs.py")
        finalize_pos = step_script.find("bind_gov_doc_001_input.py finalize")
        self.assertGreater(capture_pos, -1)
        self.assertGreater(check_pos, -1)
        self.assertGreater(finalize_pos, -1)
        self.assertLess(capture_pos, check_pos)
        self.assertLess(check_pos, finalize_pos)
        self.assertIn("test_bind_gov_doc_001_live_capture.py", step_script)
        self.assertIn("test_manifest_blob_pins_batch.py", step_script)


if __name__ == "__main__":
    unittest.main()
