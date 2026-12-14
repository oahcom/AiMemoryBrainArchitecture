"""Unit tests for HTTP 406/413 diff fallback in owner_ack_validator."""

from __future__ import annotations

import email.message
import io
import json
import subprocess
import unittest
import urllib.error
from unittest import mock

from scripts.ci.fast_track.owner_ack_validator import (
    GitHubContextError,
    _load_context_from_github,
    _load_pr_diff_text,
    _reconstruct_diff_from_files,
    compute_semantic_patch_hash,
)

HEAD_SHA = "a" * 40
BASE_SHA = "b" * 40


class _FakeHttpResponse:
    def __init__(self, body: str, link: str = "") -> None:
        self._body = body.encode("utf-8")
        self.headers = {"Link": link}

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_FakeHttpResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None


def _http_error(code: int, url: str = "https://api.github.com/test") -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        url=url,
        code=code,
        msg=f"HTTP {code}",
        hdrs=email.message.Message(),
        fp=io.BytesIO(b""),
    )


class TestOwnerAckValidatorHttp406Fallback(unittest.TestCase):
    def test_reconstruct_diff_from_files_computes_semantic_hash(self) -> None:
        files_data = [
            {
                "filename": "scripts/ci/foo.py",
                "status": "modified",
                "patch": "@@ -1,2 +1,2 @@\n-old = 1\n+new = 2",
            },
            {
                "filename": "scripts/ci/new_name.py",
                "previous_filename": "scripts/ci/old_name.py",
                "status": "renamed",
                "patch": "@@ -1,1 +1,1 @@\n-a\n+b",
            },
        ]
        diff = _reconstruct_diff_from_files(files_data)
        self.assertIn("diff --git a/scripts/ci/foo.py b/scripts/ci/foo.py", diff)
        self.assertIn("rename from scripts/ci/old_name.py", diff)
        self.assertIn("+new = 2", diff)
        digest = compute_semantic_patch_hash(diff)
        self.assertEqual(len(digest), 64)

    def test_http_406_uses_local_git_diff_when_available(self) -> None:
        fake_proc = subprocess.CompletedProcess(
            args=["git", "diff"],
            returncode=0,
            stdout="diff --git a/x.py b/x.py\n--- a/x.py\n+++ b/x.py\n@@ -1 +1 @@\n-1\n+2\n",
            stderr="",
        )
        with (
            mock.patch(
                "scripts.ci.fast_track.owner_ack_validator._github_api_get_text",
                side_effect=_http_error(406),
            ),
            mock.patch("subprocess.run", return_value=fake_proc) as run_mock,
        ):
            diff = _load_pr_diff_text(
                "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/1",
                "tok",
                base_sha=BASE_SHA,
                head_sha=HEAD_SHA,
                files_data=[{"filename": "x.py", "status": "modified", "patch": "@@ -1 +1 @@\n-9\n+9"}],
            )
        self.assertIn("+2", diff)
        run_mock.assert_called_once()

    def test_http_413_falls_back_to_files_pagination_when_git_diff_unavailable(self) -> None:
        fail_proc = subprocess.CompletedProcess(args=["git", "diff"], returncode=128, stdout="", stderr="bad object")
        files_data = [
            {
                "filename": "scripts/ci/bar.py",
                "status": "added",
                "patch": "@@ -0,0 +1 @@\n+print(1)",
            }
        ]
        with (
            mock.patch(
                "scripts.ci.fast_track.owner_ack_validator._github_api_get_text",
                side_effect=_http_error(413),
            ),
            mock.patch("subprocess.run", return_value=fail_proc),
        ):
            diff = _load_pr_diff_text(
                "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/1",
                "tok",
                base_sha=BASE_SHA,
                head_sha=HEAD_SHA,
                files_data=files_data,
            )
        self.assertIn("--- /dev/null", diff)
        self.assertIn("+++ b/scripts/ci/bar.py", diff)
        self.assertIn("+print(1)", diff)

    def test_non_406_413_http_error_raises_github_context_error(self) -> None:
        with mock.patch(
            "scripts.ci.fast_track.owner_ack_validator._github_api_get_text",
            side_effect=_http_error(500),
        ):
            with self.assertRaises(GitHubContextError) as ctx:
                _load_pr_diff_text(
                    "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/1",
                    "tok",
                    base_sha=BASE_SHA,
                    head_sha=HEAD_SHA,
                    files_data=[],
                )
        self.assertIn("pr_diff_fetch_failed:HTTP_500", str(ctx.exception))

    def test_load_context_from_github_survives_406_diff(self) -> None:
        pr_payload = {
            "changed_files": 1,
            "base": {"sha": BASE_SHA, "ref": "release/2026-12-14"},
            "head": {"sha": HEAD_SHA},
            "user": {"login": "worker"},
            "labels": [{"name": "fast-track"}],
        }
        files_payload = [
            {
                "filename": "scripts/ci/a.py",
                "status": "modified",
                "patch": "@@ -1 +1 @@\n-old\n+new",
            }
        ]
        commit_payload = {
            "commit": {"committer": {"date": "2026-12-13T00:00:00Z"}},
            "author": {"login": "worker"},
            "committer": {"login": "worker"},
        }

        def fake_urlopen(req, timeout=30):
            url = req.full_url
            accept = req.headers.get("Accept", "")
            if accept == "application/vnd.github.v3.diff":
                raise _http_error(406, url)
            if ".governance/session-ratchet.yaml" in url:
                return _FakeHttpResponse("worker_session_id: 11111111-1111-4111-8111-111111111111\n")
            if accept == "application/vnd.github.raw":
                raise _http_error(404, url)
            if url.endswith("/pulls/42"):
                return _FakeHttpResponse(json.dumps(pr_payload))
            if "/pulls/42/files" in url:
                return _FakeHttpResponse(json.dumps(files_payload))
            if "/pulls/42/reviews" in url:
                return _FakeHttpResponse("[]")
            if "/issues/42/comments" in url:
                return _FakeHttpResponse("[]")
            if f"/commits/{HEAD_SHA}" in url:
                return _FakeHttpResponse(json.dumps(commit_payload))
            if "/git/trees/" in url:
                return _FakeHttpResponse(json.dumps({"tree": [{"path": "scripts/ci/a.py", "mode": "100644", "type": "blob"}], "truncated": False}))
            raise AssertionError(f"Unexpected URL: {url}")

        fail_proc = subprocess.CompletedProcess(args=["git", "diff"], returncode=128, stdout="", stderr="")
        with (
            mock.patch("urllib.request.urlopen", side_effect=fake_urlopen),
            mock.patch("subprocess.run", return_value=fail_proc),
        ):
            ctx = _load_context_from_github("oahcom/AiMemoryBrainArchitecture", 42, "tok")
        self.assertIn("+new", ctx["diff_text"])


    def test_reconstruct_diff_missing_patch_fails_closed(self) -> None:
        files_data = [
            {
                "filename": "scripts/ci/large.py",
                "status": "modified",
                "changes": 500,
                "additions": 400,
                "deletions": 100,
            }
        ]
        with self.assertRaises(GitHubContextError) as ctx:
            _reconstruct_diff_from_files(files_data)
        self.assertIn("pr_diff_patch_missing:scripts/ci/large.py", str(ctx.exception))

    def test_reconstruct_diff_empty_patch_fails_closed(self) -> None:
        for bad_patch in ("", "   \n", None):
            files_data = [
                {
                    "filename": "scripts/ci/bin.dat",
                    "status": "modified",
                    "patch": bad_patch,
                }
            ]
            with self.assertRaises(GitHubContextError) as ctx:
                _reconstruct_diff_from_files(files_data)
            self.assertIn("pr_diff_patch_missing:scripts/ci/bin.dat", str(ctx.exception))

    def test_reconstruct_diff_mixed_complete_and_incomplete_files_fails_closed(self) -> None:
        files_data = [
            {
                "filename": "scripts/ci/ok.py",
                "status": "modified",
                "patch": "@@ -1 +1 @@\n-a\n+b",
            },
            {
                "filename": "scripts/ci/truncated.py",
                "status": "modified",
                "changes": 1200,
            },
        ]
        with self.assertRaises(GitHubContextError) as ctx:
            _reconstruct_diff_from_files(files_data)
        self.assertIn("pr_diff_patch_missing:scripts/ci/truncated.py", str(ctx.exception))

    def test_reconstruct_diff_pure_zero_change_rename_allowed(self) -> None:
        files_data = [
            {
                "filename": "scripts/ci/new_name.py",
                "previous_filename": "scripts/ci/old_name.py",
                "status": "renamed",
                "changes": 0,
                "additions": 0,
                "deletions": 0,
            }
        ]
        diff = _reconstruct_diff_from_files(files_data)
        self.assertIn("rename from scripts/ci/old_name.py", diff)
        self.assertIn("rename to scripts/ci/new_name.py", diff)

    def test_http_406_does_not_fallback_to_two_dot_git_diff(self) -> None:
        fail_proc = subprocess.CompletedProcess(
            args=["git", "diff"], returncode=128, stdout="", stderr="no merge base"
        )
        files_data = [
            {
                "filename": "scripts/ci/baz.py",
                "status": "modified",
                "patch": "@@ -1 +1 @@\n-old\n+new",
            }
        ]
        with (
            mock.patch(
                "scripts.ci.fast_track.owner_ack_validator._github_api_get_text",
                side_effect=_http_error(406),
            ),
            mock.patch("subprocess.run", return_value=fail_proc) as run_mock,
        ):
            diff = _load_pr_diff_text(
                "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/1",
                "tok",
                base_sha=BASE_SHA,
                head_sha=HEAD_SHA,
                files_data=files_data,
            )
        self.assertIn("+new", diff)
        run_mock.assert_called_once()
        cmd = run_mock.call_args.args[0]
        self.assertIn(f"{BASE_SHA}...{HEAD_SHA}", cmd)


    def test_reconstruct_diff_fails_closed_when_zero_change_stats_incomplete_or_bool(self) -> None:
        invalid_entries = [
            {"filename": "scripts/ci/a.py", "status": "renamed", "changes": 0, "deletions": 0},
            {"filename": "scripts/ci/a.py", "status": "renamed", "changes": 0, "additions": 0},
            {"filename": "scripts/ci/a.py", "status": "renamed", "changes": 0},
            {"filename": "scripts/ci/a.py", "status": "renamed", "changes": False, "additions": 0, "deletions": 0},
            {"filename": "scripts/ci/a.py", "status": "renamed", "changes": 0, "additions": False, "deletions": 0},
            {"filename": "scripts/ci/a.py", "status": "renamed", "changes": 0, "additions": 0, "deletions": False},
        ]
        for entry in invalid_entries:
            with self.subTest(entry=entry):
                with self.assertRaises(GitHubContextError) as ctx:
                    _reconstruct_diff_from_files([entry])
                self.assertIn("pr_diff_patch_missing:scripts/ci/a.py", str(ctx.exception))



    def test_reconstruct_diff_pure_rename_matches_git_diff_semantic_hash(self) -> None:
        reconstructed = _reconstruct_diff_from_files(
            [
                {
                    "filename": "scripts/ci/new_name.py",
                    "previous_filename": "scripts/ci/old_name.py",
                    "status": "renamed",
                    "changes": 0,
                    "additions": 0,
                    "deletions": 0,
                }
            ]
        )
        self.assertNotIn("--- ", reconstructed)
        self.assertNotIn("+++ ", reconstructed)
        git_native = (
            "diff --git a/scripts/ci/old_name.py b/scripts/ci/new_name.py\n"
            "similarity index 100%\n"
            "rename from scripts/ci/old_name.py\n"
            "rename to scripts/ci/new_name.py\n"
        )
        self.assertEqual(
            compute_semantic_patch_hash(reconstructed),
            compute_semantic_patch_hash(git_native),
        )

    def test_reconstruct_diff_pure_copy_emits_copy_headers_without_content_headers(self) -> None:
        reconstructed = _reconstruct_diff_from_files(
            [
                {
                    "filename": "scripts/ci/copied_name.py",
                    "previous_filename": "scripts/ci/orig_name.py",
                    "status": "copied",
                    "changes": 0,
                    "additions": 0,
                    "deletions": 0,
                }
            ]
        )
        self.assertIn("copy from scripts/ci/orig_name.py", reconstructed)
        self.assertIn("copy to scripts/ci/copied_name.py", reconstructed)
        self.assertNotIn("--- ", reconstructed)
        self.assertNotIn("+++ ", reconstructed)


if __name__ == "__main__":
    unittest.main()
