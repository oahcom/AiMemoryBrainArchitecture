#!/usr/bin/env python3
"""Unit tests for scripts/ci/release_train.py."""
from __future__ import annotations

import unittest

from datetime import datetime, timezone
from scripts.ci.release_train import (
    daily_release_branches,
    CandidatePR,
    READY_LABEL,
    REQUIRED_CHECKS,
    evaluate_checks,
    select_eligible_prs,
    wait_for_required_checks,
)


class ReleaseTrainTests(unittest.TestCase):
    def test_evaluate_checks_all_green(self) -> None:
        runs = [{"name": n, "status": "completed", "conclusion": "success"} for n in REQUIRED_CHECKS]
        state, details = evaluate_checks(runs)
        self.assertEqual(state, "SUCCESS")
        self.assertEqual(details, [])

    def test_evaluate_checks_detects_failure_over_pending(self) -> None:
        runs = [
            {"name": REQUIRED_CHECKS[0], "status": "completed", "conclusion": "failure"},
            {"name": REQUIRED_CHECKS[1], "status": "in_progress", "conclusion": None},
        ]
        state, details = evaluate_checks(runs)
        self.assertEqual(state, "FAILURE")
        self.assertIn(f"{REQUIRED_CHECKS[0]}:failure", details)

    def test_evaluate_checks_pending_when_missing_check(self) -> None:
        runs = [{"name": n, "status": "completed", "conclusion": "success"} for n in REQUIRED_CHECKS[:-1]]
        state, details = evaluate_checks(runs)
        self.assertEqual(state, "PENDING")
        self.assertIn(f"{REQUIRED_CHECKS[-1]}:missing", details)

    def test_select_eligible_prs_filters_draft_unlabeled_and_red_sorts_oldest_first(self) -> None:
        all_green = {n: "success" for n in REQUIRED_CHECKS}
        one_red = dict(all_green, **{"rt-gates": "failure"})
        prs = [
            CandidatePR(102, "newer green", "sha2", "2026-12-04T02:00:00Z", False, [READY_LABEL], all_green),
            CandidatePR(101, "older green", "sha1", "2026-12-04T01:00:00Z", False, [READY_LABEL], all_green),
            CandidatePR(103, "draft", "sha3", "2026-12-04T00:30:00Z", True, [READY_LABEL], all_green),
            CandidatePR(104, "red", "sha4", "2026-12-04T00:40:00Z", False, [READY_LABEL], one_red),
            CandidatePR(105, "no label", "sha5", "2026-12-04T00:50:00Z", False, [], all_green),
        ]
        eligible, skipped = select_eligible_prs(prs)
        self.assertEqual([p.number for p in eligible], [101, 102])
        self.assertEqual([n for n, _ in skipped], [103, 104, 105])

    def test_wait_for_required_checks_polls_until_success_and_respects_timeout(self) -> None:
        seq = [
            [{"name": n, "status": "in_progress", "conclusion": None} for n in REQUIRED_CHECKS],
            [{"name": n, "status": "completed", "conclusion": "success"} for n in REQUIRED_CHECKS],
        ]
        idx = {"i": 0}
        now = {"t": 0.0}

        def fetch(_sha: str):
            r = seq[min(idx["i"], len(seq) - 1)]
            idx["i"] += 1
            return r

        def fake_sleep(sec: float) -> None:
            now["t"] += sec

        ok, details = wait_for_required_checks(
            fetch,
            "abc123",
            timeout_seconds=100,
            poll_interval_seconds=10,
            sleep_fn=fake_sleep,
            clock_fn=lambda: now["t"],
        )
        self.assertTrue(ok)
        self.assertEqual(details, [])

        # Timeout case
        now["t"] = 0.0
        ok2, details2 = wait_for_required_checks(
            lambda _s: [],
            "abc123",
            timeout_seconds=25,
            poll_interval_seconds=10,
            sleep_fn=fake_sleep,
            clock_fn=lambda: now["t"],
        )
        self.assertFalse(ok2)
        self.assertTrue(any("timeout" in d for d in details2))



    def test_daily_release_branches_cst_and_year_rollover(self) -> None:
        # 2026-12-31 14:00 UTC == 2026-12-31 22:00 CST -> today=2026-12-31, next=2027-01-01
        dt = datetime(2026, 12, 31, 14, 0, 0, tzinfo=timezone.utc)
        today, nxt = daily_release_branches(dt)
        self.assertEqual(today, "release/2026-12-31")
        self.assertEqual(nxt, "release/2027-01-01")


if __name__ == "__main__":
    unittest.main()
