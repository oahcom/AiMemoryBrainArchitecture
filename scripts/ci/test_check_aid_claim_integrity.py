#!/usr/bin/env python3
"""Pin every rule of check_aid_claim_integrity.evaluate.

The detector is the only thing standing between "the ref was deleted" and "the
id is free again", so each rule gets one executed case. No fixtures, no repo.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_aid_claim_integrity import evaluate  # noqa: E402

SHA1 = "1" * 40
SHA2 = "2" * 40


def snapshot(refs=None, historical=None):
    return {
        "refs": dict(refs or {}),
        "historical_missing": dict(historical or {}),
    }


def claim(aid, method="git-ref"):
    return {
        "work_item_id": aid,
        "status": "CLAIMED",
        "reservation": {"method": method},
    }


class EvaluateTest(unittest.TestCase):
    def test_clean_state_passes(self):
        result = evaluate(
            snapshot({"AID-2026-438": SHA1}),
            {"AID-2026-438": SHA1},
            [claim("AID-2026-438")],
            {"AID-2026-438"},
        )
        self.assertEqual(result["violations"], [])
        self.assertEqual(result["A_NOW_COUNT"], 1)
        self.assertEqual(result["A_EVER_COUNT"], 1)

    def test_deleted_ref_that_only_lived_in_refs_is_a_violation(self):
        result = evaluate(snapshot({"AID-2026-383": SHA1}), {}, [], {"AID-2026-383"})
        self.assertTrue(result["MISSING_A"])
        self.assertIn("MISSING_A", result["violations"][0])

    def test_deleted_ref_recorded_as_historical_exception_passes(self):
        result = evaluate(
            snapshot(historical={"AID-2026-383": {"original_ref_sha": SHA1}}),
            {},
            [claim("AID-2026-383")],
            {"AID-2026-383"},
        )
        self.assertEqual(result["violations"], [])
        self.assertEqual(result["A_EVER_COUNT"], 1)
        self.assertEqual(result["MISSING_A"], [])

    def test_rewritten_ref_is_not_a_new_allocation(self):
        result = evaluate(
            snapshot({"AID-2026-438": SHA1}),
            {"AID-2026-438": SHA2},
            [claim("AID-2026-438")],
            {"AID-2026-438"},
        )
        self.assertEqual(result["STATE_MISMATCH"], ["AID-2026-438"])
        self.assertIn("CHANGED_SHA", result["violations"][0])

    def test_live_ref_absent_from_snapshot_is_unregistered(self):
        result = evaluate(snapshot(), {"AID-2026-439": SHA1}, [claim("AID-2026-439")],
                          {"AID-2026-439"})
        self.assertEqual(result["UNREGISTERED_A"], ["AID-2026-439"])
        self.assertIn("UNREGISTERED_A", result["violations"][0])

    def test_allocation_without_b_or_d_evidence_fails(self):
        result = evaluate(snapshot({"AID-2026-424": SHA1}), {"AID-2026-424": SHA1},
                          [], set())
        self.assertIn("A_ONLY_ALLOCATION", result["violations"][0])

    def test_new_protocol_row_without_ref_or_exception_fails(self):
        result = evaluate(snapshot(), {}, [claim("AID-2026-438")], set())
        self.assertEqual(len(result["violations"]), 1)
        self.assertIn("MISSING_A AID-2026-438", result["violations"][0])

    def test_legacy_row_without_ref_is_not_a_violation(self):
        result = evaluate(snapshot(), {}, [claim("AID-2026-151", "legacy-ledger")],
                          {"AID-2026-151"})
        self.assertEqual(result["violations"], [])

    def test_live_ref_also_recorded_as_historical_is_duplicate_occupancy(self):
        result = evaluate(
            snapshot(historical={"AID-2026-438": {"original_ref_sha": SHA1}}),
            {"AID-2026-438": SHA1},
            [claim("AID-2026-438")],
            {"AID-2026-438"},
        )
        self.assertEqual(result["DUPLICATE_OCCUPANCY"], ["AID-2026-438"])
        self.assertIn("DUPLICATE_OCCUPANCY", result["violations"][0])

    def test_missing_d_is_a_warning_not_a_violation(self):
        result = evaluate(snapshot({"AID-2026-438": SHA1}), {"AID-2026-438": SHA1},
                          [claim("AID-2026-438")], set())
        self.assertEqual(result["violations"], [])
        self.assertTrue(result["warnings"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
