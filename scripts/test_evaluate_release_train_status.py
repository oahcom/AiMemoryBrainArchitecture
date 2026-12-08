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


def _valid_evidence_comment(head: str = HEAD) -> dict:
    ev = {
        "head_sha": head,
        "worker_session": "11111111-1111-4111-8111-111111111111",
        "reviewer_1": "22222222-2222-4222-8222-222222222222",
        "reviewer_2": "33333333-3333-4333-8333-333333333333",
        "verdict": "APPROVE_2X",
    }
    return {"body": f"<!-- AIMBA_REVIEW_EVIDENCE: {json.dumps(ev)} -->"}


def _all_green_checks() -> list[dict]:
    return [{"name": n, "status": "COMPLETED", "conclusion": "SUCCESS"} for n in DEFAULT_REQUIRED_CHECKS]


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

    def test_blocked_when_evidence_stale_sha(self) -> None:
        res = evaluate_pr_train_status(_base_pr(labels=["ready-for-release"]), _all_green_checks(), [_valid_evidence_comment("b" * 40)], behind_by=0)
        self.assertEqual(res.state, "train:blocked")
        self.assertTrue(any("head_sha mismatch" in b for b in res.blockers))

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


if __name__ == "__main__":
    unittest.main()
