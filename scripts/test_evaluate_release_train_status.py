#!/usr/bin/env python3
"""Unit tests for scripts/evaluate_release_train_status.py (Issue #2830)."""
from __future__ import annotations

import json
import unittest

from scripts.evaluate_release_train_status import (
    DEFAULT_REQUIRED_CHECKS,
    STICKY_MARKER,
    evaluate_pr_train_status,
    render_sticky_comment,
)

HEAD = "a" * 40


def _valid_evidence_comment(head: str = HEAD, overrides: dict | None = None) -> dict:
    ev = {
        "head_sha": head,
        "worker_session": "11111111-1111-4111-8111-111111111111",
        "reviewer_1": "22222222-2222-4222-8222-222222222222",
        "reviewer_2": "33333333-3333-4333-8333-333333333333",
        "verdict": "APPROVE_2X",
        "reviewer_1_prompt_sha256": "1" * 64,
        "reviewer_2_prompt_sha256": "2" * 64,
        "reviewer_1_reply_sha256": "3" * 64,
        "reviewer_2_reply_sha256": "4" * 64,
        "reviewer_1_reply": "Final Verdict: APPROVE",
        "reviewer_2_reply": "Final Verdict: APPROVE",
    }
    if overrides:
        ev.update(overrides)
    return {"body": f"<!-- AIMBA_REVIEW_EVIDENCE: {json.dumps(ev)} -->"}


def _all_green_checks() -> list[dict]:
    return [
        {"id": idx, "name": n, "status": "COMPLETED", "conclusion": "SUCCESS", "completed_at": "2026-12-09T01:00:00Z"}
        for idx, n in enumerate(DEFAULT_REQUIRED_CHECKS, 1)
    ]


def _base_pr(labels=None, base="release/2026-12-09", mergeable=True, body="- Related issue(s): #2830") -> dict:
    return {
        "number": 9999,
        "base": {"ref": base},
        "head": {"sha": HEAD},
        "labels": [{"name": l} for l in (labels or [])],
        "mergeable": mergeable,
        "mergeable_state": "CLEAN" if mergeable else "DIRTY",
        "body": body,
    }


class TestEvaluateReleaseTrainStatus(unittest.TestCase):
    def test_boarding_when_all_gates_pass_and_ready_label(self) -> None:
        res = evaluate_pr_train_status(_base_pr(labels=["ready-for-release"]), _all_green_checks(), [_valid_evidence_comment()], behind_by=0)
        self.assertEqual(res.state, "train:boarding")
        self.assertEqual(res.blockers, [])
        self.assertEqual(res.waiting_reasons, [])

    def test_waiting_when_ready_label_missing(self) -> None:
        res = evaluate_pr_train_status(_base_pr(labels=[]), _all_green_checks(), [_valid_evidence_comment()], behind_by=0)
        self.assertEqual(res.state, "train:waiting")
        self.assertEqual(res.blockers, [])
        self.assertTrue(any("ready-for-release" in w for w in res.waiting_reasons))

    def test_blocked_when_hold_or_wrong_base_or_behind(self) -> None:
        res = evaluate_pr_train_status(_base_pr(labels=["ready-for-release", "hold"], base="main"), _all_green_checks(), [_valid_evidence_comment()], behind_by=2)
        self.assertEqual(res.state, "train:blocked")
        self.assertGreaterEqual(len(res.blockers), 3)

    def test_blocked_when_compare_api_failed_fail_closed(self) -> None:
        res = evaluate_pr_train_status(_base_pr(labels=["ready-for-release"]), _all_green_checks(), [_valid_evidence_comment()], behind_by=None)
        self.assertEqual(res.state, "train:blocked")
        self.assertTrue(any("Compare API failed" in b for b in res.blockers))

    def test_newest_check_run_wins_even_when_list_is_newest_first(self) -> None:
        checks = _all_green_checks()
        # Simulate GitHub API newest-first ordering: newer FAILURE first, older SUCCESS later
        checks.insert(0, {
            "id": 999,
            "name": DEFAULT_REQUIRED_CHECKS[0],
            "status": "COMPLETED",
            "conclusion": "FAILURE",
            "completed_at": "2026-12-09T02:00:00Z",
        })
        res = evaluate_pr_train_status(_base_pr(labels=["ready-for-release"]), checks, [_valid_evidence_comment()], behind_by=0)
        self.assertEqual(res.state, "train:blocked")
        self.assertEqual(res.checks_summary[DEFAULT_REQUIRED_CHECKS[0]], "FAILURE")

    def test_cancelled_check_run_ignored_in_favor_of_latest_valid_run(self) -> None:
        checks = _all_green_checks()
        checks.insert(0, {
            "id": 1000,
            "name": DEFAULT_REQUIRED_CHECKS[0],
            "status": "COMPLETED",
            "conclusion": "CANCELLED",
            "completed_at": "2026-12-09T03:00:00Z",
        })
        res = evaluate_pr_train_status(_base_pr(labels=["ready-for-release"]), checks, [_valid_evidence_comment()], behind_by=0)
        self.assertEqual(res.state, "train:boarding")

    def test_blocked_when_evidence_stale_sha(self) -> None:
        res = evaluate_pr_train_status(_base_pr(labels=["ready-for-release"]), _all_green_checks(), [_valid_evidence_comment("b" * 40)], behind_by=0)
        self.assertEqual(res.state, "train:blocked")
        self.assertTrue(any("head_sha mismatch" in b for b in res.blockers))

    def test_blocked_when_evidence_missing_reply_hashes_or_verdict_line(self) -> None:
        res = evaluate_pr_train_status(
            _base_pr(labels=["ready-for-release"]),
            _all_green_checks(),
            [_valid_evidence_comment(overrides={"reviewer_1_reply_sha256": "not-a-sha"})],
            behind_by=0,
        )
        self.assertEqual(res.state, "train:blocked")
        self.assertTrue(any("reviewer_1_reply_sha256" in b for b in res.blockers))

    def test_blocked_when_owner_review_requests_changes(self) -> None:
        reviews = [{"id": 10, "user": {"login": "owner-d"}, "state": "CHANGES_REQUESTED", "submitted_at": "2026-12-09T02:00:00Z"}]
        res = evaluate_pr_train_status(_base_pr(labels=["ready-for-release"]), _all_green_checks(), [_valid_evidence_comment()], behind_by=0, reviews=reviews)
        self.assertEqual(res.state, "train:blocked")
        self.assertTrue(any("CHANGES_REQUESTED" in b for b in res.blockers))

    def test_blocked_when_required_ci_fails(self) -> None:
        checks = _all_green_checks()
        checks[0]["conclusion"] = "FAILURE"
        res = evaluate_pr_train_status(_base_pr(labels=["ready-for-release"]), checks, [_valid_evidence_comment()], behind_by=0)
        self.assertEqual(res.state, "train:blocked")
        self.assertTrue(any(DEFAULT_REQUIRED_CHECKS[0] in b for b in res.blockers))

    def test_sticky_comment_contains_marker_and_blockers(self) -> None:
        res = evaluate_pr_train_status(_base_pr(labels=["hold"]), _all_green_checks(), [], behind_by=1)
        md = render_sticky_comment(9999, HEAD, "release/2026-12-09", res)
        self.assertIn(STICKY_MARKER, md)
        self.assertIn("train:blocked", md)
        self.assertIn("Blocking Reasons", md)


    def test_newer_in_progress_rerun_overrides_older_success(self) -> None:
        checks = _all_green_checks()
        checks[0] = {
            "id": 100,
            "name": DEFAULT_REQUIRED_CHECKS[0],
            "status": "completed",
            "conclusion": "success",
            "created_at": "2026-12-08T11:54:00Z",
            "started_at": "2026-12-08T11:55:00Z",
            "completed_at": "2026-12-08T12:00:00Z",
        }
        checks.append({
            "id": 200,
            "name": DEFAULT_REQUIRED_CHECKS[0],
            "status": "in_progress",
            "conclusion": None,
            "created_at": "2026-12-08T12:04:00Z",
            "started_at": "2026-12-08T12:05:00Z",
            "completed_at": None,
        })
        res = evaluate_pr_train_status(_base_pr(["ready-for-release"]), checks, [_valid_evidence_comment()], behind_by=0)
        self.assertEqual(res.state, "train:waiting")
        self.assertEqual(res.checks_summary[DEFAULT_REQUIRED_CHECKS[0]], "IN_PROGRESS")

    def test_newer_queued_rerun_overrides_older_success(self) -> None:
        checks = _all_green_checks()
        checks[0] = {
            "id": 100,
            "name": DEFAULT_REQUIRED_CHECKS[0],
            "status": "completed",
            "conclusion": "success",
            "created_at": "2026-12-08T11:54:00Z",
            "started_at": "2026-12-08T11:55:00Z",
            "completed_at": "2026-12-08T12:00:00Z",
        }
        checks.append({
            "id": 201,
            "name": DEFAULT_REQUIRED_CHECKS[0],
            "status": "queued",
            "conclusion": None,
            "created_at": "2026-12-08T12:05:00Z",
            "started_at": None,
            "completed_at": None,
        })
        res = evaluate_pr_train_status(_base_pr(["ready-for-release"]), checks, [_valid_evidence_comment()], behind_by=0)
        self.assertEqual(res.state, "train:waiting")
        self.assertEqual(res.checks_summary[DEFAULT_REQUIRED_CHECKS[0]], "QUEUED")

if __name__ == "__main__":
    unittest.main()
