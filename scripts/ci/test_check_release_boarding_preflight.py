#!/usr/bin/env python3
"""Unit tests for scripts/ci/check_release_boarding_preflight.py."""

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
import check_release_boarding_preflight as preflight

SHA_1 = "1" * 40
SHA_2 = "2" * 40
REPO = "oahcom/AiMemoryBrainArchitecture"


def make_event(
    *,
    number: int = 4300,
    base_ref: str = "release/2026-12-14",
    head_ref: str = "feat/demo",
    head_sha: str = SHA_1,
    base_repo: str = REPO,
    head_repo: str = REPO,
    draft: bool = False,
    labels: list[str] | None = None,
) -> dict:
    return {
        "pull_request": {
            "number": number,
            "draft": draft,
            "base": {"ref": base_ref, "repo": {"full_name": base_repo}},
            "head": {"ref": head_ref, "sha": head_sha, "repo": {"full_name": head_repo}},
            "labels": [{"name": name} for name in (labels or [])],
        }
    }


def make_evidence_comment(
    *,
    head_sha: str = SHA_1,
    worker_session: str = "worker-uuid-1111",
    reviewer_1: str = "reviewer1-uuid-2222",
    reviewer_2: str = "reviewer2-uuid-3333",
    verdict: str = "APPROVE_2X",
    extra: dict | None = None,
) -> dict:
    payload = {
        "head_sha": head_sha,
        "worker_session": worker_session,
        "reviewer_1": reviewer_1,
        "reviewer_2": reviewer_2,
        "verdict": verdict,
    }
    if extra:
        payload.update(extra)
    return {"body": f"<!-- AIMBA_REVIEW_EVIDENCE: {json.dumps(payload, separators=(',', ':'))} -->"}


class ReleaseBoardingPreflightTests(unittest.TestCase):
    def run_main(
        self,
        event: dict | None,
        comments: list[dict] | None = None,
        *,
        token: str = "test-token",
        fetch_side_effect: Exception | None = None,
    ) -> tuple[int, str, str]:
        with tempfile.TemporaryDirectory() as tmp:
            env = {
                "GITHUB_TOKEN": token,
                "GITHUB_API_URL": "https://api.github.test",
            }
            if event is not None:
                event_path = Path(tmp) / "event.json"
                event_path.write_text(json.dumps(event), encoding="utf-8")
                env["GITHUB_EVENT_PATH"] = str(event_path)
            else:
                env["GITHUB_EVENT_PATH"] = ""

            out_buf, err_buf = io.StringIO(), io.StringIO()
            with mock.patch.dict(os.environ, env, clear=False):
                if fetch_side_effect is not None:
                    patcher = mock.patch.object(preflight, "fetch_pr_comments", side_effect=fetch_side_effect)
                elif comments is not None:
                    patcher = mock.patch.object(preflight, "fetch_pr_comments", return_value=comments)
                else:
                    patcher = mock.patch.object(
                        preflight, "fetch_pr_comments", side_effect=AssertionError("API must not be called")
                    )
                with patcher, redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc = preflight.main([])
            return rc, out_buf.getvalue(), err_buf.getvalue()

    def test_skip_non_release_bases_and_draft_without_api(self) -> None:
        for base in ("main", "hotfix/2026-12-14", "develop"):
            with self.subTest(base=base):
                rc, out, err = self.run_main(make_event(base_ref=base, labels=["release-ejected"]))
                self.assertEqual(rc, 0)
                self.assertIn("Skipped:", out)
                self.assertEqual(err, "")

        rc_d, out_d, err_d = self.run_main(make_event(draft=True, labels=["release-ejected"]))
        self.assertEqual(rc_d, 0)
        self.assertIn("draft", out_d)
        self.assertEqual(err_d, "")

    def test_blocking_labels_fail_closed_without_api(self) -> None:
        for label in sorted(preflight.BLOCKING_LABELS):
            with self.subTest(label=label):
                rc, out, err = self.run_main(make_event(labels=[label, "ready-for-release"]))
                self.assertEqual(rc, 1)
                self.assertEqual(out, "")
                self.assertIn("BLOCKED:", err)
                self.assertIn(label, err)

    def test_wip_pr_without_ready_for_release_passes_with_pending_items(self) -> None:
        rc, out, err = self.run_main(make_event(labels=["enhancement"]))
        self.assertEqual(rc, 0)
        self.assertIn("PASSED (WIP)", out)
        self.assertIn("ready-for-release", out)
        self.assertIn("AIMBA_REVIEW_EVIDENCE", out)
        self.assertEqual(err, "")

    def test_ready_for_release_with_valid_evidence_passes(self) -> None:
        comments = [make_evidence_comment(head_sha=SHA_1)]
        rc, out, err = self.run_main(make_event(head_sha=SHA_1, labels=["ready-for-release"]), comments=comments)
        self.assertEqual(rc, 0)
        self.assertIn("PASSED:", out)
        self.assertIn("APPROVE_2X", out)
        self.assertEqual(err, "")

    def test_ready_for_release_accepts_latest_matching_evidence_after_stale_one(self) -> None:
        comments = [
            make_evidence_comment(head_sha=SHA_1),
            make_evidence_comment(head_sha=SHA_2),
        ]
        rc, out, err = self.run_main(make_event(head_sha=SHA_2, labels=["ready-for-release"]), comments=comments)
        self.assertEqual(rc, 0)
        self.assertIn("PASSED:", out)
        self.assertEqual(err, "")

    def test_ready_for_release_with_stale_head_blocks_and_gives_sync_hint(self) -> None:
        comments = [make_evidence_comment(head_sha=SHA_1)]
        rc, _, err = self.run_main(make_event(head_sha=SHA_2, labels=["ready-for-release"]), comments=comments)
        self.assertEqual(rc, 1)
        self.assertIn(SHA_1[:12], err)
        self.assertIn(SHA_2[:12], err)
        self.assertIn("sync", err.lower())

        rc_sync, _, err_sync = self.run_main(
            make_event(head_ref="sync/main-to-release-2026-12-14", head_sha=SHA_2, labels=["ready-for-release"]),
            comments=comments,
        )
        self.assertEqual(rc_sync, 1)
        self.assertIn("pure sync branch", err_sync)

    def test_ready_for_release_rejects_duplicate_sessions_wrong_verdict_and_placeholders(self) -> None:
        bad_cases = (
            ("same_worker_and_r1", make_evidence_comment(worker_session="s1", reviewer_1="S1", reviewer_2="s3")),
            ("same_r1_and_r2", make_evidence_comment(worker_session="s1", reviewer_1="s2", reviewer_2="s2")),
            ("wrong_verdict", make_evidence_comment(verdict="APPROVE")),
            ("placeholder_session", make_evidence_comment(reviewer_1="<reviewer-1-session-UUID>")),
            ("invalid_sha", make_evidence_comment(head_sha="not-a-sha")),
            ("malformed_json", {"body": "<!-- AIMBA_REVIEW_EVIDENCE: {bad json} -->"}),
        )
        for name, comment in bad_cases:
            with self.subTest(case=name):
                rc, _, err = self.run_main(
                    make_event(head_sha=SHA_1, labels=["ready-for-release"]),
                    comments=[comment],
                )
                self.assertEqual(rc, 1)
                self.assertIn("BLOCKED:", err)

    def test_ready_for_release_rejects_multiline_and_fenced_or_quoted_evidence(self) -> None:
        valid_line = make_evidence_comment(head_sha=SHA_1)["body"]
        multiline = (
            "<!-- AIMBA_REVIEW_EVIDENCE: {\n"
            f'"head_sha":"{SHA_1}","worker_session":"w","reviewer_1":"r1","reviewer_2":"r2","verdict":"APPROVE_2X"'
            "\n} -->"
        )
        forged_body = "\n".join([
            "```markdown",
            valid_line,
            "```",
            f"> {valid_line}",
            f"    {valid_line}",
            multiline,
        ])
        rc, _, err = self.run_main(
            make_event(head_sha=SHA_1, labels=["ready-for-release"]),
            comments=[{"body": forged_body}],
        )
        self.assertEqual(rc, 1)
        self.assertIn("no single-line AIMBA_REVIEW_EVIDENCE", err)

    def test_api_failure_and_missing_event_fail_closed(self) -> None:
        rc, _, err = self.run_main(
            make_event(labels=["ready-for-release"]),
            fetch_side_effect=preflight.PreflightError("HTTP 500"),
        )
        self.assertEqual(rc, 1)
        self.assertIn("failed closed", err)

        rc_empty, _, err_empty = self.run_main(None)
        self.assertEqual(rc_empty, 1)
        self.assertIn("GITHUB_EVENT_PATH", err_empty)

        with self.assertRaises(preflight.PreflightError):
            preflight.fetch_pr_comments(REPO, 4300, "")
        with self.assertRaises(preflight.PreflightError):
            preflight.fetch_pr_comments(
                REPO,
                4300,
                "tok",
                opener=lambda req, timeout=20: (_ for _ in ()).throw(urllib.error.URLError("down")),
            )

    def test_pr_gate_workflow_wires_preflight_and_blocking_base_guard(self) -> None:
        pr_gate = (Path(__file__).resolve().parents[2] / ".github" / "workflows" / "pr-gate.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("continue-on-error: ${{ !startsWith(github.base_ref, 'release/') }}", pr_gate)
        self.assertIn("scripts/ci/test_check_release_boarding_preflight.py", pr_gate)
        self.assertIn("scripts/ci/check_release_boarding_preflight.py", pr_gate)
        self.assertIn("release_boarding_preflight_tests=${{ steps.release_boarding_preflight_tests.outcome }}", pr_gate)
        self.assertIn("release_boarding_preflight=${{ steps.release_boarding_preflight.outcome }}", pr_gate)


if __name__ == "__main__":
    unittest.main(verbosity=2)
