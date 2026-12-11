#!/usr/bin/env python3
"""Unit tests for scripts/ci/reconcile_claim_authorities.py (#1759)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reconcile_claim_authorities as rca


class TestReconcileClaimAuthorities(unittest.TestCase):
    def test_classifies_all_six_exception_slices(self) -> None:
        refs = {
            "AID-2026-447": rca.ClaimRefRecord("AID-2026-447", "a" * 40, pull_request=None, issue=719),
            "AID-2026-427": rca.ClaimRefRecord("AID-2026-427", "b" * 40, pull_request=1685),
            "AID-2026-431": rca.ClaimRefRecord("AID-2026-431", "c" * 40, pull_request=1685),
        }
        ledger = {
            "AID-2026-262": rca.LedgerRecord("AID-2026-262", "CLAIMED", pull_request=None),
            "AID-2026-300": rca.LedgerRecord("AID-2026-300", "CLAIMED", pull_request=1200),
            "AID-2026-187": rca.LedgerRecord("AID-2026-187", "ABANDONED", pull_request=1100, history_count=0),
            "AID-2026-427": rca.LedgerRecord("AID-2026-427", "MERGED", pull_request=1685, history_count=1),
            "AID-2026-431": rca.LedgerRecord("AID-2026-431", "MERGED", pull_request=1685, history_count=1),
        }
        tree_ids = {"AID-2026-001", "AID-2026-300", "AID-2026-427", "AID-2026-431"}

        report = rca.reconcile_authorities(refs, ledger, tree_ids)
        counts = report["slice_counts"]
        self.assertEqual(counts["A_ONLY"], 1)
        self.assertEqual(counts["TREE_ONLY"], 1)
        self.assertEqual(counts["NULL_PR"], 1)
        self.assertEqual(counts["STALE_CLAIMED_IN_TREE"], 1)
        self.assertEqual(counts["ABANDONED_WITHOUT_HISTORY"], 1)
        self.assertEqual(counts["MULTI_AID_PR"], 2)
        self.assertEqual(report["totals"]["cardinality_violations"], 0)

    def test_pr_to_aid_cardinality_fails_closed_for_new_multi_aid_pr(self) -> None:
        refs = {
            "AID-2027-9001": rca.ClaimRefRecord("AID-2027-9001", "1" * 40, pull_request=9999),
            "AID-2027-9002": rca.ClaimRefRecord("AID-2027-9002", "2" * 40, pull_request=9999),
        }
        report = rca.reconcile_authorities(refs, {}, set())
        self.assertEqual(report["totals"]["cardinality_violations"], 1)
        self.assertEqual(
            report["cardinality_violations"],
            [{"pull_request": 9999, "work_item_ids": ["AID-2027-9001", "AID-2027-9002"]}],
        )

    def test_historical_batch_prs_are_allowlisted(self) -> None:
        ledger = {
            "AID-2026-010": rca.LedgerRecord("AID-2026-010", "MERGED", pull_request=354, history_count=1),
            "AID-2026-011": rca.LedgerRecord("AID-2026-011", "MERGED", pull_request=354, history_count=1),
        }
        report = rca.reconcile_authorities({}, ledger, {"AID-2026-010", "AID-2026-011"})
        self.assertEqual(report["totals"]["cardinality_violations"], 0)
        self.assertTrue(
            all(f["disposition"] == "HISTORICAL_BATCH_ALLOWLISTED" for f in report["findings"])
        )
        steps = rca.build_resumable_migration_plan(report)
        self.assertEqual(steps, [])

    def test_resumable_migration_plan_fails_closed_without_owner_decision(self) -> None:
        refs = {"AID-2026-447": rca.ClaimRefRecord("AID-2026-447", "a" * 40)}
        report = rca.reconcile_authorities(refs, {}, set())
        steps = rca.build_resumable_migration_plan(report)
        self.assertEqual(len(steps), 1)
        self.assertTrue(steps[0].checkpoint_id.startswith("ckpt-"))
        blockers = rca.validate_migration_execution_gate(steps)
        self.assertEqual(len(blockers), 1)

        approved_steps = rca.build_resumable_migration_plan(
            report, owner_decisions={"AID-2026-447": "OWNER-RULING-1759-Q02"}
        )
        self.assertEqual(rca.validate_migration_execution_gate(approved_steps), [])

    def test_dry_run_fingerprint_is_deterministic(self) -> None:
        refs = {"AID-2026-447": rca.ClaimRefRecord("AID-2026-447", "a" * 40)}
        r1 = rca.reconcile_authorities(refs, {}, set())
        r2 = rca.reconcile_authorities(refs, {}, set())
        self.assertEqual(r1["authority_fingerprint"], r2["authority_fingerprint"])

    def test_bilingual_contract_docs_pass_in_repo(self) -> None:
        repo_root = Path(__file__).resolve().parents[2]
        self.assertEqual(rca.verify_contract_docs(repo_root), [])


if __name__ == "__main__":
    unittest.main()
