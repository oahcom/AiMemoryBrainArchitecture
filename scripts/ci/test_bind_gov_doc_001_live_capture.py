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
from test_bind_gov_doc_001_input import FakeGitHubAPI, MainExitCodeTests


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
            env_text = github_env.read_text(encoding="utf-8")
            self.assertIn("PR_BODY<<GOV_DOC_001_", env_text)
            self.assertIn("edited live body\nline 2", env_text)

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


if __name__ == "__main__":
    unittest.main()
