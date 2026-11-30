#!/usr/bin/env python3
"""Offline tests for scripts/ci/claim_authority.py (no git, no network)."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.ci import claim_authority as ca  # noqa: E402

AID = "AID-2026-436"
REPO = "oahcom/AiMemoryBrainArchitecture"


def claim_record(*, aid=AID, principal="oahcom", pr=None, status="CLAIMED"):
    return {
        "schema_version": 1,
        "work_item_id": aid,
        "status": status,
        "claim": {"principal": principal, "pull_request_number": pr},
    }


def ledger_entry(*, aid=AID, repository=REPO, pr=None, status="CLAIMED"):
    return {
        "work_item_id": aid,
        "status": status,
        "repository": repository,
        "pull_request": pr,
    }


class EvaluateTests(unittest.TestCase):
    def test_agreement_is_ready(self):
        verdict = ca.evaluate(
            claim_record(), ledger_entry(), work_item_id=AID, repository=REPO
        )
        self.assertEqual(verdict.code, ca.READY)
        self.assertEqual(verdict.label, "READY")

    def test_both_missing_is_unregistered(self):
        verdict = ca.evaluate(None, None, work_item_id=AID, repository=REPO)
        self.assertEqual(verdict.code, ca.INCOMPLETE)
        self.assertEqual(verdict.label, "UNREGISTERED")

    def test_claim_only_is_partial_not_ready(self):
        verdict = ca.evaluate(claim_record(), None, work_item_id=AID, repository=REPO)
        self.assertEqual(verdict.code, ca.INCOMPLETE)
        self.assertEqual(verdict.label, "PARTIAL_REGISTRATION")

    def test_ledger_only_is_partial_not_ready(self):
        verdict = ca.evaluate(None, ledger_entry(), work_item_id=AID, repository=REPO)
        self.assertEqual(verdict.code, ca.INCOMPLETE)
        self.assertEqual(verdict.label, "PARTIAL_REGISTRATION")

    def test_other_principal_is_inconsistent(self):
        verdict = ca.evaluate(
            claim_record(principal="someone-else"),
            ledger_entry(),
            work_item_id=AID,
            repository=REPO,
        )
        self.assertEqual(verdict.code, ca.INCOMPLETE)
        self.assertTrue(any("OWNER_MISMATCH" in r for r in verdict.reasons))

    def test_repository_mismatch(self):
        verdict = ca.evaluate(
            claim_record(),
            ledger_entry(repository="other/repo"),
            work_item_id=AID,
            repository=REPO,
        )
        self.assertTrue(any("REPOSITORY_MISMATCH" in r for r in verdict.reasons))

    def test_aid_mismatch(self):
        verdict = ca.evaluate(
            claim_record(aid="AID-2026-999"),
            ledger_entry(),
            work_item_id=AID,
            repository=REPO,
        )
        self.assertTrue(any("CLAIM_AID_MISMATCH" in r for r in verdict.reasons))

    def test_pull_request_mismatch(self):
        verdict = ca.evaluate(
            claim_record(pr=1706),
            ledger_entry(pr=1724),
            work_item_id=AID,
            repository=REPO,
        )
        self.assertTrue(any("PR_MISMATCH" in r for r in verdict.reasons))

    def test_unbound_claim_record_may_gain_a_pr_later(self):
        # Ruling Q3: the PR number may be empty before the pull request exists.
        verdict = ca.evaluate(
            claim_record(pr=None), ledger_entry(pr=1724), work_item_id=AID, repository=REPO
        )
        self.assertEqual(verdict.code, ca.READY)

    def test_merged_ledger_still_matches_a_claimed_ref(self):
        verdict = ca.evaluate(
            claim_record(status="CLAIMED"),
            ledger_entry(status="MERGED"),
            work_item_id=AID,
            repository=REPO,
        )
        self.assertEqual(verdict.code, ca.READY)

    def test_released_ledger_against_a_claimed_ref_is_incompatible(self):
        verdict = ca.evaluate(
            claim_record(status="CLAIMED"),
            ledger_entry(status="ABANDONED"),
            work_item_id=AID,
            repository=REPO,
        )
        self.assertTrue(any("STATUS_INCOMPATIBLE" in r for r in verdict.reasons))

    def test_withdrawal_is_a_valid_tombstone_when_evidence_is_complete(self):
        ledger = ledger_entry(status="WITHDRAWN_BEFORE_MERGE")
        ledger["history"] = [{
            "event": "WITHDRAWN_BEFORE_MERGE",
            "reason_code": "PR_DECLARATION_MISMATCH",
            "evidence": {"main_contains_work_item": False},
        }]
        verdict = ca.evaluate(claim_record(), ledger, work_item_id=AID, repository=REPO)
        self.assertEqual(verdict.code, ca.READY)
        self.assertEqual(verdict.label, "TOMBSTONED")
        self.assertFalse(verdict.detail["new_registration_eligible"])
        self.assertEqual(verdict.detail["reservation"], "PERMANENTLY_RETIRED")

    def test_withdrawal_without_history_is_incomplete(self):
        verdict = ca.evaluate(
            claim_record(),
            ledger_entry(status="WITHDRAWN_BEFORE_MERGE"),
            work_item_id=AID,
            repository=REPO,
        )
        self.assertEqual(verdict.code, ca.INCOMPLETE)
        self.assertTrue(any("TOMBSTONE_HISTORY_MISSING" in r for r in verdict.reasons))

    def test_withdrawal_claimed_in_main_is_not_a_tombstone(self):
        ledger = ledger_entry(status="WITHDRAWN_BEFORE_MERGE")
        ledger["history"] = [{
            "event": "WITHDRAWN_BEFORE_MERGE",
            "reason_code": "PR_DECLARATION_MISMATCH",
            "evidence": {"main_contains_work_item": True},
        }]
        verdict = ca.evaluate(claim_record(), ledger, work_item_id=AID, repository=REPO)
        self.assertEqual(verdict.code, ca.INCOMPLETE)
        self.assertTrue(any("TOMBSTONE_MAIN_PRESENCE_UNPROVEN" in r for r in verdict.reasons))


class ExitMappingTests(unittest.TestCase):
    def test_claim_ref_exit_codes(self):
        self.assertEqual(ca._map_claim_ref_exit(0), ca.READY)
        self.assertEqual(ca._map_claim_ref_exit(3), ca.REFUSED)
        self.assertEqual(ca._map_claim_ref_exit(4), ca.ALREADY_IN_TREE)
        self.assertEqual(ca._map_claim_ref_exit(2), ca.INCOMPLETE)

    def test_ledger_exit_codes(self):
        self.assertEqual(ca._map_ledger_exit(0), ca.READY)
        self.assertEqual(ca._map_ledger_exit(1), ca.REFUSED)
        self.assertEqual(ca._map_ledger_exit(2), ca.INCOMPLETE)
        self.assertEqual(ca._map_ledger_exit(3), ca.INCOMPLETE)
        self.assertEqual(ca._map_ledger_exit(4), ca.CONFIGURATION)


class CliTests(unittest.TestCase):
    def test_register_refuses_an_id_already_on_the_base_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ca.MANIFEST_ROOT / AID).mkdir(parents=True)
            code = ca.main(
                ["register", "--work-item-id", AID, "--repo-root", str(root), "--json"]
            )
            self.assertEqual(code, ca.ALREADY_IN_TREE)

    def test_register_rejects_a_malformed_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = ca.main(
                ["register", "--work-item-id", "AID-26-1", "--repo-root", tmp, "--json"]
            )
            self.assertEqual(code, ca.CONFIGURATION)

    def test_resume_without_a_claim_ref_is_incomplete(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = ca.main(
                ["resume", "--work-item-id", AID, "--repo-root", tmp, "--json"]
            )
            self.assertEqual(code, ca.INCOMPLETE)


if __name__ == "__main__":
    unittest.main()
