#!/usr/bin/env python3
"""Regression tests for effective-dated required-context history."""

from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path


CI_DIR = Path(__file__).resolve().parent
REPOSITORY_ROOT = CI_DIR.parent.parent

if str(CI_DIR) not in sys.path:
    sys.path.insert(0, str(CI_DIR))

import check_red_required_merges as detector
from failure_set_diff import compare_failure_sets


INVENTORY_PATH = (
    CI_DIR / "config" / "main-required-contexts.json"
)

BASELINE_PATH = (
    CI_DIR / "baselines" / "red-required-merges.txt"
)

CONTEXTS_ADDED_BY_1895 = (
    "Required context drift",
    "Merge group coverage",
    "Claim authority drift",
)

CONTEXT_ADDED_BY_1916 = (
    "Merge group payload dependencies",
)

HISTORICAL_RED_MERGES = (
    {
        "number": 1802,
        "merge_sha": "6433301a688c3e28a973669d183f9ea929360190",
        "merged_at": "2026-11-30T16:36:30Z",
    },
    {
        "number": 1824,
        "merge_sha": "7dcffbadc41a3f7b8a2224d3ebb02fd4b122b096",
        "merged_at": "2026-11-30T16:31:22Z",
    },
    {
        "number": 1827,
        "merge_sha": "defb3278fb1081a072665f0bf245f67e89636069",
        "merged_at": "2026-11-30T17:35:00Z",
    },
)


def timestamp(value: str) -> datetime:
    return detector.parse_timestamp(value)


def make_pull(
    number: int,
    merge_sha: str,
    merged_at: str,
) -> dict:
    return {
        "number": number,
        "merge_commit_sha": merge_sha,
        "head": {
            "sha": "b" * 40,
        },
        "merged_at": merged_at,
    }


def make_check_run(
    name: str,
    conclusion: str,
    completed_at: str,
    run_id: int = 1,
) -> dict:
    return {
        "name": name,
        "id": run_id,
        "status": "completed",
        "conclusion": conclusion,
        "started_at": completed_at,
        "completed_at": completed_at,
    }


class RequiredContextInventoryHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inventories = detector._required_contexts(
            str(INVENTORY_PATH)
        )
        cls.baseline = detector.load_baseline(
            str(BASELINE_PATH)
        )

    def contexts_at(self, value: str) -> tuple[str, ...]:
        return detector.required_contexts_for_merge(
            self.inventories,
            timestamp(value),
        )

    def test_inventory_contains_three_non_overlapping_periods(self):
        self.assertEqual(len(self.inventories), 3)

        first, second, third = self.inventories

        self.assertEqual(
            first.effective_from,
            timestamp("2026-11-30T00:00:00Z"),
        )
        self.assertEqual(
            first.effective_until,
            timestamp("2026-12-01T02:15:54Z"),
        )

        self.assertEqual(
            second.effective_from,
            timestamp("2026-12-01T02:15:54Z"),
        )
        self.assertEqual(
            second.effective_until,
            timestamp("2026-12-01T05:25:23Z"),
        )

        self.assertEqual(
            third.effective_from,
            timestamp("2026-12-01T05:25:23Z"),
        )
        self.assertIsNone(third.effective_until)

        self.assertEqual(
            [len(item.contexts) for item in self.inventories],
            [19, 22, 23],
        )

    def test_1895_contexts_are_not_applied_before_merge_boundary(self):
        before = self.contexts_at("2026-12-01T02:15:53Z")

        for context in CONTEXTS_ADDED_BY_1895:
            self.assertNotIn(context, before)

    def test_1895_contexts_are_required_at_and_after_merge_boundary(self):
        at_boundary = self.contexts_at(
            "2026-12-01T02:15:54Z"
        )

        after_boundary = self.contexts_at(
            "2026-12-01T02:15:55Z"
        )

        for context in CONTEXTS_ADDED_BY_1895:
            self.assertIn(context, at_boundary)
            self.assertIn(context, after_boundary)

    def test_1916_context_is_not_applied_before_merge_boundary(self):
        before = self.contexts_at("2026-12-01T05:25:22Z")

        for context in CONTEXT_ADDED_BY_1916:
            self.assertNotIn(context, before)

    def test_1916_context_is_required_at_and_after_merge_boundary(self):
        at_boundary = self.contexts_at(
            "2026-12-01T05:25:23Z"
        )

        after_boundary = self.contexts_at(
            "2026-12-01T05:25:24Z"
        )

        for context in CONTEXT_ADDED_BY_1916:
            self.assertIn(context, at_boundary)
            self.assertIn(context, after_boundary)

    def test_three_historical_merge_group_failures_are_not_retroactively_required(self):
        raw_runs = [
            make_check_run(
                "Merge group coverage",
                "failure",
                "2026-11-30T16:30:00Z",
            )
        ]

        for historical in HISTORICAL_RED_MERGES:
            with self.subTest(pr=historical["number"]):
                contexts = self.contexts_at(
                    historical["merged_at"]
                )

                self.assertNotIn(
                    "Merge group coverage",
                    contexts,
                )

                pull = make_pull(
                    historical["number"],
                    historical["merge_sha"],
                    historical["merged_at"],
                )

                findings = detector.findings_for_pull(
                    pull,
                    raw_runs,
                    contexts,
                )

                red_findings = detector._red_findings(findings)

                self.assertFalse(
                    any(
                        finding.context == "Merge group coverage"
                        for finding in red_findings
                    )
                )

    def test_new_required_context_red_after_effective_boundary_remains_new(self):
        """Negative test: a new red merge after activation must still fail."""

        merged_at = "2026-12-01T02:15:55Z"
        completed_at = "2026-12-01T02:15:54Z"

        contexts = self.contexts_at(merged_at)

        self.assertIn(
            "Merge group coverage",
            contexts,
        )

        pull = make_pull(
            999999,
            "a" * 40,
            merged_at,
        )

        raw_runs = [
            make_check_run(
                "Merge group coverage",
                "failure",
                completed_at,
            )
        ]

        findings = detector.findings_for_pull(
            pull,
            raw_runs,
            contexts,
        )

        red_findings = detector._red_findings(findings)

        self.assertEqual(len(red_findings), 1)
        self.assertEqual(
            red_findings[0].context,
            "Merge group coverage",
        )
        self.assertEqual(
            red_findings[0].conclusion,
            "failure",
        )

        new_failures = compare_failure_sets(
            self.baseline,
            [
                finding.as_failure()
                for finding in red_findings
            ],
        )

        self.assertEqual(len(new_failures), 1)
        self.assertEqual(
            new_failures[0].key,
            red_findings[0].as_failure().key,
        )

    def test_current_inventory_remains_23_contexts(self):
        current = self.contexts_at(
            "2026-12-01T12:20:00Z"
        )

        self.assertEqual(len(current), 23)
        self.assertIn("Merge group coverage", current)
        self.assertIn(
            "Merge group payload dependencies",
            current,
        )


if __name__ == "__main__":
    unittest.main()
