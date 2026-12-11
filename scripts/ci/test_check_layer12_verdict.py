#!/usr/bin/env python3
"""Unit tests for scripts/ci/check_layer12_verdict.py (AV-01..AV-06 & DST provenance)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_layer12_verdict as clv


class Layer12VerdictTests(unittest.TestCase):
    def test_valid_proven_envelope_passes(self) -> None:
        code, axis2, errs = clv.evaluate_layer12_evidence(clv._sample_evidence())
        self.assertEqual(code, clv.EXIT_PASS)
        self.assertEqual(axis2, "PASS")
        self.assertEqual(errs, [])

    def test_av01_zero_executed_tests_blocks(self) -> None:
        ev = clv._sample_evidence()
        ev["execution_metrics"]["executed_test_count"] = 0
        code, axis2, errs = clv.evaluate_layer12_evidence(ev)
        self.assertEqual(code, clv.EXIT_BLOCKED)
        self.assertEqual(axis2, "BLOCKED")
        self.assertTrue(any("AV-01" in e for e in errs))

    def test_av02_skipped_tests_blocks(self) -> None:
        ev = clv._sample_evidence()
        ev["execution_metrics"]["skipped_test_count"] = 1
        code, axis2, errs = clv.evaluate_layer12_evidence(ev)
        self.assertEqual(code, clv.EXIT_BLOCKED)
        self.assertEqual(axis2, "BLOCKED")
        self.assertTrue(any("AV-02" in e for e in errs))

    def test_av03_unknown_or_short_sha_blocks(self) -> None:
        for bad in ("UNKNOWN", "abcdef1", "main"):
            ev = clv._sample_evidence()
            ev["subject_commit_sha"] = bad
            code, axis2, errs = clv.evaluate_layer12_evidence(ev)
            self.assertEqual(code, clv.EXIT_BLOCKED)
            self.assertEqual(axis2, "BLOCKED")
            self.assertTrue(any("AV-03" in e for e in errs))

    def test_av04_missing_negative_or_reachability_witness_blocks(self) -> None:
        ev = clv._sample_evidence()
        ev["execution_metrics"]["negative_witness_count"] = 0
        code, axis2, _ = clv.evaluate_layer12_evidence(ev)
        self.assertEqual(code, clv.EXIT_BLOCKED)
        self.assertEqual(axis2, "BLOCKED")

        ev2 = clv._sample_evidence()
        ev2["execution_metrics"]["reachability_witness_count"] = 0
        code2, axis2_2, _ = clv.evaluate_layer12_evidence(ev2)
        self.assertEqual(code2, clv.EXIT_BLOCKED)
        self.assertEqual(axis2_2, "BLOCKED")

    def test_av05_production_bypass_blocks(self) -> None:
        ev = clv._sample_evidence()
        ev["execution_metrics"]["production_boundary_bypass_detected"] = True
        code, axis2, errs = clv.evaluate_layer12_evidence(ev)
        self.assertEqual(code, clv.EXIT_BLOCKED)
        self.assertEqual(axis2, "BLOCKED")
        self.assertTrue(any("AV-05" in e for e in errs))

    def test_av06_stale_spec_sha_blocks(self) -> None:
        ev = clv._sample_evidence()
        ev["execution_metrics"]["spec_sha_fresh"] = False
        code, axis2, errs = clv.evaluate_layer12_evidence(ev)
        self.assertEqual(code, clv.EXIT_BLOCKED)
        self.assertEqual(axis2, "BLOCKED")
        self.assertTrue(any("AV-06" in e for e in errs))

    def test_proven_requires_design_frozen_and_dual_keys(self) -> None:
        ev = clv._sample_evidence()
        ev["axis_verdicts"]["axis_1_spec_readiness"] = "TO_VALIDATE"
        code, axis2, errs = clv.evaluate_layer12_evidence(ev)
        self.assertEqual(code, clv.EXIT_BLOCKED)
        self.assertEqual(axis2, "BLOCKED")
        self.assertTrue(any("DESIGN_FROZEN" in e for e in errs))

    def test_dst_provenance_rejects_bad_digest_and_mismatched_sha(self) -> None:
        ev = clv._sample_evidence()
        ev["dst_provenance"]["trace_digest_sha256"] = "not-a-sha256"
        code, axis2, errs = clv.evaluate_layer12_evidence(ev)
        self.assertEqual(code, clv.EXIT_BLOCKED)
        self.assertEqual(axis2, "BLOCKED")
        self.assertTrue(any("trace_digest_sha256" in e for e in errs))

        ev2 = clv._sample_evidence()
        ev2["dst_provenance"]["commit_sha"] = "d" * 40
        code2, axis2_2, errs2 = clv.evaluate_layer12_evidence(ev2)
        self.assertEqual(code2, clv.EXIT_BLOCKED)
        self.assertEqual(axis2_2, "BLOCKED")
        self.assertTrue(any("does not match" in e for e in errs2))

    def test_cli_evidence_file_and_self_test(self) -> None:
        self.assertEqual(clv.main(["--self-test"]), 0)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "env.json"
            path.write_text(json.dumps(clv._sample_evidence()), encoding="utf-8")
            self.assertEqual(clv.main(["--evidence", str(path)]), 0)


if __name__ == "__main__":
    unittest.main()
