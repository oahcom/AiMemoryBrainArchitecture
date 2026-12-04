#!/usr/bin/env python3
"""Unit tests for scripts/ci/release_train.py (#2691, #2697, #2698)."""
from __future__ import annotations

import json
import unittest
from datetime import datetime, timezone

from scripts.ci.release_train import (
    CandidatePR,
    READY_LABEL,
    REQUIRED_CHECKS,
    bisect_batch,
    daily_release_branches,
    daily_release_tag,
    evaluate_checks,
    format_release_notes,
    select_eligible_prs,
    verify_review_evidence,
    wait_for_required_checks,
)


def _ev_comment(sha: str, w: str = "s-worker", r1: str = "s-rev1", r2: str = "s-rev2", v: str = "APPROVE_2X") -> str:
    payload = json.dumps({"head_sha": sha, "worker_session": w, "reviewer_1": r1, "reviewer_2": r2, "verdict": v})
    return f"Review complete\n<!-- AIMBA_REVIEW_EVIDENCE: {payload} -->"


class ReleaseTrainTests(unittest.TestCase):
    def test_daily_release_branches_and_tag_cst_year_rollover(self) -> None:
        dt = datetime(2026, 12, 31, 14, 0, 0, tzinfo=timezone.utc)
        today, nxt = daily_release_branches(dt)
        self.assertEqual(today, "release/2026-12-31")
        self.assertEqual(nxt, "release/2027-01-01")
        self.assertEqual(daily_release_tag(dt), "v2026.12.31")

    def test_verify_review_evidence_accepts_distinct_3_sessions_and_rejects_self_review_or_stale_sha(self) -> None:
        ok, _ = verify_review_evidence([_ev_comment("abcdef123456")], "abcdef1234567890")
        self.assertTrue(ok)

        # Self-review (worker == reviewer_1) must fail
        ok_self, reason_self = verify_review_evidence([_ev_comment("abcdef123456", w="s1", r1="s1", r2="s2")], "abcdef123456")
        self.assertFalse(ok_self)
        self.assertIn("distinct", reason_self)

        # Stale SHA must fail
        ok_stale, _ = verify_review_evidence([_ev_comment("oldsha111")], "newsha222")
        self.assertFalse(ok_stale)

    def test_select_eligible_prs_enforces_review_evidence_and_sorts_oldest_first(self) -> None:
        all_green = {n: "success" for n in REQUIRED_CHECKS}
        prs = [
            CandidatePR(102, "newer ok", "sha222222", "2026-12-04T02:00:00Z", False, [READY_LABEL], all_green, [_ev_comment("sha222222")]),
            CandidatePR(101, "older ok", "sha111111", "2026-12-04T01:00:00Z", False, [READY_LABEL], all_green, [_ev_comment("sha111111")]),
            CandidatePR(103, "no evidence", "sha333333", "2026-12-04T00:30:00Z", False, [READY_LABEL], all_green, []),
        ]
        eligible, skipped = select_eligible_prs(prs, require_review_evidence=True)
        self.assertEqual([p.number for p in eligible], [101, 102])
        self.assertEqual([n for n, _ in skipped], [103])

    def test_bisect_batch_fast_path_and_single_bad_pr_isolation(self) -> None:
        # Fast path: all 4 healthy -> 1 test call total
        calls = {"n": 0}

        def all_ok(subset):
            calls["n"] += 1
            return True, []

        ok_items, bad_items = bisect_batch([1, 2, 3, 4], all_ok)
        self.assertEqual(ok_items, [1, 2, 3, 4])
        self.assertEqual(bad_items, [])
        self.assertEqual(calls["n"], 1)

        # Single bad PR (#3) inside batch [1, 2, 3, 4] -> isolates #3 and keeps [1, 2, 4]
        def pr3_fails(subset):
            if 3 in subset:
                return False, ["rt-gates:failure"]
            return True, []

        ok2, bad2 = bisect_batch([1, 2, 3, 4], pr3_fails)
        self.assertEqual(ok2, [1, 2, 4])
        self.assertEqual([b for b, _ in bad2], [3])

    def test_format_release_notes_includes_accepted_ejected_and_branches(self) -> None:
        notes = format_release_notes(
            tag="v2026.12.04",
            today_branch="release/2026-12-04",
            next_branch="release/2026-12-05",
            main_before="aaaaaaaaaaaa1111",
            main_after="bbbbbbbbbbbb2222",
            accepted=[2680, 2684],
            ejected=[{"number": 2685, "reason": "rt-gates:failure"}],
            skipped=[(2686, "missing valid AIMBA_REVIEW_EVIDENCE")],
        )
        self.assertIn("v2026.12.04", notes)
        self.assertIn("#2680", notes)
        self.assertIn("#2685", notes)
        self.assertIn("release/2026-12-05", notes)

    def test_evaluate_checks_and_polling_timeout(self) -> None:
        runs = [{"name": n, "status": "completed", "conclusion": "success"} for n in REQUIRED_CHECKS]
        self.assertEqual(evaluate_checks(runs), ("SUCCESS", []))
        now = {"t": 0.0}
        ok, details = wait_for_required_checks(
            lambda _s: [],
            "abc",
            timeout_seconds=15,
            poll_interval_seconds=10,
            sleep_fn=lambda s: now.__setitem__("t", now["t"] + s),
            clock_fn=lambda: now["t"],
        )
        self.assertFalse(ok)
        self.assertTrue(any("timeout" in d for d in details))

    def test_ejected_label_is_blocked_and_required_checks_match_config(self) -> None:
        from pathlib import Path
        from scripts.ci.release_train import BLOCKING_LABELS, EJECTED_LABEL, load_required_checks

        self.assertIn(EJECTED_LABEL, BLOCKING_LABELS)
        checks = load_required_checks(Path(__file__).resolve().parents[2])
        self.assertEqual(len(checks), 6)
        self.assertIn("Test reachability", checks)
        pr_ejected = CandidatePR(
            number=999,
            title="ejected pr",
            head_sha="a" * 40,
            created_at="2026-12-04T00:00:00Z",
            is_draft=False,
            labels=[EJECTED_LABEL],
            checks={c: "success" for c in checks},
            comments=[],
        )
        eligible, skipped = select_eligible_prs([pr_ejected], required=checks)
        self.assertEqual(eligible, [])
        self.assertEqual(skipped[0][0], 999)
        self.assertIn(EJECTED_LABEL, skipped[0][1])


if __name__ == "__main__":
    unittest.main()
