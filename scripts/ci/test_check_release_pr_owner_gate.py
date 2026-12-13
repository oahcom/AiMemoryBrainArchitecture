#!/usr/bin/env python3
"""Unit tests for scripts/ci/check_release_pr_owner_gate.py."""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_release_pr_owner_gate as gate

SHA_1 = "1" * 40
SHA_2 = "2" * 40
SHA_3 = "3" * 40
REPO = "oahcom/AiMemoryBrainArchitecture"


def make_event(
    *,
    number: int = 4200,
    base_ref: str = "release/2026-12-13",
    head_ref: str = "feat/demo",
    head_sha: str = SHA_1,
    base_repo: str = REPO,
    head_repo: str = REPO,
    draft: bool = False,
) -> dict:
    return {
        "pull_request": {
            "number": number,
            "draft": draft,
            "base": {"ref": base_ref, "repo": {"full_name": base_repo}},
            "head": {"ref": head_ref, "sha": head_sha, "repo": {"full_name": head_repo}},
        }
    }


def make_comment(body: str, *, assoc: str = "OWNER", login: str = "oahcom") -> dict:
    return {"body": body, "author_association": assoc, "user": {"login": login}}


def receipt_marker(run: int, head: str, status: str) -> str:
    return f"<!-- aimba-owner-gate: run={run}/2 head={head} status={status} -->"


class FakeResponse:
    def __init__(self, payload: object) -> None:
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._raw

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


class ReleasePrOwnerGateTests(unittest.TestCase):
    def run_main(
        self,
        event: dict | None,
        comments: list[dict] | None = None,
        *,
        token: str = "test-token",
        fetch_side_effect: Exception | None = None,
        extra_env: dict[str, str] | None = None,
    ) -> tuple[int, str, str]:
        with tempfile.TemporaryDirectory() as tmp:
            env = {
                "GITHUB_TOKEN": token,
                "GITHUB_API_URL": "https://api.github.test",
            }
            if extra_env:
                env.update(extra_env)
            if event is not None:
                event_path = Path(tmp) / "event.json"
                event_path.write_text(json.dumps(event), encoding="utf-8")
                env["GITHUB_EVENT_PATH"] = str(event_path)
            else:
                env["GITHUB_EVENT_PATH"] = ""

            out_buf, err_buf = io.StringIO(), io.StringIO()
            with mock.patch.dict(os.environ, env, clear=False):
                if fetch_side_effect is not None:
                    patcher = mock.patch.object(gate, "fetch_pr_comments", side_effect=fetch_side_effect)
                elif comments is not None:
                    patcher = mock.patch.object(gate, "fetch_pr_comments", return_value=comments)
                else:
                    patcher = mock.patch.object(
                        gate, "fetch_pr_comments", side_effect=AssertionError("API must not be called")
                    )
                with patcher, redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc = gate.main([])
            return rc, out_buf.getvalue(), err_buf.getvalue()

    def test_skip_non_release_bases_without_api(self) -> None:
        for base in ("main", "hotfix/2026-12-13", "develop"):
            with self.subTest(base=base):
                rc, out, err = self.run_main(make_event(base_ref=base))
                self.assertEqual(rc, 0)
                self.assertIn("Skipped:", out)
                self.assertEqual(err, "")

    def test_skip_draft_pr_without_api(self) -> None:
        rc, out, err = self.run_main(make_event(draft=True))
        self.assertEqual(rc, 0)
        self.assertIn("draft", out)
        self.assertEqual(err, "")

    def test_skip_same_repo_sync_branch_without_api(self) -> None:
        rc, out, err = self.run_main(make_event(head_ref="sync/main-to-release-2026-12-13"))
        self.assertEqual(rc, 0)
        self.assertIn("same-repo sync PR", out)
        self.assertEqual(err, "")

    def test_fork_spoofed_sync_branch_is_not_skipped(self) -> None:
        rc, _, err = self.run_main(
            make_event(head_ref="sync/main-to-release-2026-12-13", head_repo="attacker/AiMemoryBrainArchitecture"),
            comments=[],
        )
        self.assertEqual(rc, 1)
        self.assertIn("0/2", err)

    def test_zero_receipts_blocks(self) -> None:
        rc, _, err = self.run_main(make_event(), comments=[])
        self.assertEqual(rc, 1)
        self.assertIn("0/2", err)

    def test_passed_receipt_allows_even_after_subsequent_push(self) -> None:
        comments = [make_comment(f"LGTM\n{receipt_marker(1, SHA_1, 'passed')}", assoc="OWNER")]
        rc, out, err = self.run_main(make_event(head_sha=SHA_2), comments=comments)
        self.assertEqual(rc, 0)
        self.assertIn("PASSED:", out)
        self.assertEqual(err, "")

    def test_auto_bypassed_receipt_allows(self) -> None:
        comments = [make_comment(receipt_marker(2, SHA_2, "auto_bypassed"), assoc="COLLABORATOR")]
        rc, out, _ = self.run_main(make_event(head_sha=SHA_2), comments=comments)
        self.assertEqual(rc, 0)
        self.assertIn("status=auto_bypassed", out)

    def test_run_1_changes_requested_blocks_with_retry_hint(self) -> None:
        comments = [make_comment(receipt_marker(1, SHA_1, "changes_requested"), assoc="MEMBER")]
        rc, _, err = self.run_main(make_event(head_sha=SHA_2), comments=comments)
        self.assertEqual(rc, 1)
        self.assertIn("/owner-review", err)
        self.assertIn("owner-review-retry", err)

    def test_run_2_changes_requested_same_head_blocks(self) -> None:
        comments = [
            make_comment(receipt_marker(1, SHA_1, "changes_requested"), assoc="OWNER"),
            make_comment(receipt_marker(2, SHA_2, "changes_requested"), assoc="OWNER"),
        ]
        rc, _, err = self.run_main(make_event(head_sha=SHA_2), comments=comments)
        self.assertEqual(rc, 1)
        self.assertIn("Push a new fix commit", err)

    def test_run_2_changes_requested_new_head_auto_passes(self) -> None:
        comments = [
            make_comment(receipt_marker(1, SHA_1, "changes_requested"), assoc="OWNER"),
            make_comment(receipt_marker(2, SHA_2, "changes_requested"), assoc="OWNER"),
        ]
        rc, out, err = self.run_main(make_event(head_sha=SHA_3), comments=comments)
        self.assertEqual(rc, 0)
        self.assertIn("AUTO-PASSED:", out)
        self.assertIn("Chief Owner A", out)
        self.assertEqual(err, "")

    def test_untrusted_external_forged_marker_ignored(self) -> None:
        comments = [
            make_comment(receipt_marker(1, SHA_1, "passed"), assoc="NONE", login="random-attacker"),
            make_comment(receipt_marker(2, SHA_1, "auto_bypassed"), assoc="FIRST_TIME_CONTRIBUTOR", login="ext2"),
        ]
        rc, _, err = self.run_main(make_event(head_sha=SHA_1), comments=comments)
        self.assertEqual(rc, 1)
        self.assertIn("0/2", err)

    def test_trusted_bot_login_accepted(self) -> None:
        comments = [make_comment(receipt_marker(1, SHA_1, "passed"), assoc="NONE", login="github-actions[bot]")]
        rc, out, _ = self.run_main(make_event(head_sha=SHA_1), comments=comments)
        self.assertEqual(rc, 0)
        self.assertIn("PASSED:", out)

    def test_configured_extra_trusted_bot_accepted(self) -> None:
        comments = [make_comment(receipt_marker(1, SHA_1, "passed"), assoc="NONE", login="aimba-bot[bot]")]
        rc, out, _ = self.run_main(
            make_event(head_sha=SHA_1),
            comments=comments,
            extra_env={"AIMBA_OWNER_GATE_TRUSTED_BOTS": "aimba-bot[bot]"},
        )
        self.assertEqual(rc, 0)
        self.assertIn("PASSED:", out)

    def test_fetch_pr_comments_pagination(self) -> None:
        page1 = [make_comment(f"noise {i}", assoc="NONE", login="u") for i in range(100)]
        page2 = [make_comment(receipt_marker(1, SHA_1, "passed"), assoc="OWNER")]
        requested_urls: list[str] = []

        def fake_opener(req, timeout=20):
            requested_urls.append(req.full_url)
            if req.full_url.endswith("&page=1"):
                return FakeResponse(page1)
            if req.full_url.endswith("&page=2"):
                return FakeResponse(page2)
            raise AssertionError(f"Unexpected page URL: {req.full_url}")

        fetched = gate.fetch_pr_comments(REPO, 4200, "tok", api_url="https://api.github.test", opener=fake_opener)
        self.assertEqual(len(requested_urls), 2)
        self.assertEqual(len(fetched), 101)
        receipts = gate.extract_trusted_receipts(fetched)
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0].status, "passed")

    def test_api_failure_fails_closed(self) -> None:
        def failing_opener(req, timeout=20):
            raise urllib.error.URLError("network down")

        with self.assertRaises(gate.GateError):
            gate.fetch_pr_comments(REPO, 4200, "tok", opener=failing_opener)

        rc, _, err = self.run_main(make_event(), fetch_side_effect=gate.GateError("HTTP 500"))
        self.assertEqual(rc, 1)
        self.assertIn("failed closed", err)

    def test_missing_event_file_and_missing_token_fail_closed(self) -> None:
        rc1, _, err1 = self.run_main(None)
        self.assertEqual(rc1, 1)
        self.assertIn("GITHUB_EVENT_PATH", err1)

        with tempfile.TemporaryDirectory() as tmp:
            missing = str(Path(tmp) / "does-not-exist.json")
            out_buf, err_buf = io.StringIO(), io.StringIO()
            with mock.patch.dict(os.environ, {"GITHUB_EVENT_PATH": missing, "GITHUB_TOKEN": "tok"}, clear=False):
                with redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc2 = gate.main([])
            self.assertEqual(rc2, 1)
            self.assertIn("Cannot read event JSON", err_buf.getvalue())

        with self.assertRaises(gate.GateError):
            gate.fetch_pr_comments(REPO, 4200, "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
