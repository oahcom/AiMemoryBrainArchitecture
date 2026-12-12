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


if __name__ == "__main__":
    unittest.main()
