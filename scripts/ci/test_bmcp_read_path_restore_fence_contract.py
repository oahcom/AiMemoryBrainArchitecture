#!/usr/bin/env python3
"""Machine-checkable contract validator for Issue #3223 (BMCP read-path & RESTORE_FENCED)."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CONTRACT_PATHS = (
    REPO_ROOT / "08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md",
    REPO_ROOT / "docs/en/08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md",
    REPO_ROOT / "docs/zh-CN/08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md",
)

EXPECTED_MAPPINGS = {
    ("STALE_FENCE_ABORT", "FORGET_FENCE_ACTIVE", "FENCE_GENERATION_ADVANCED", "-32033"),
    ("GRANT_INVALID", "PERMISSION_EPOCH_STALE", "PERMISSION_EPOCH_STALE", "-32033"),
    ("GRANT_REVOCATION_UNAVAILABLE", "AUTHORIZATION_INDETERMINATE", "REVOCATION_AUTHORITY_UNCERTAIN", "-32036"),
    ("WATERMARK_UNAVAILABLE", "AUTHORIZATION_INDETERMINATE", "RESTORE_FENCED", "-32036"),
    ("STALE_FENCE_ABORT", "AUTHORIZATION_INDETERMINATE", "SNAPSHOT_INCONSISTENT", "-32033"),
    ("WATERMARK_UNAVAILABLE", "AUTHORIZATION_INDETERMINATE", "COORDINATOR_UNAVAILABLE", "-32036"),
    ("STALE_FENCE_ABORT", "AUTHORIZATION_INDETERMINATE", "STALE_FENCING_TOKEN", "-32033"),
}

EXPECTED_TRANSITIONS = {f"T-RP-0{i}" for i in range(1, 7)}
EXPECTED_NEGATIVES = {f"N-RP-0{i}" for i in range(1, 9)}
VALID_JSON_RPC = {"-32030", "-32033", "-32035", "-32036"}


def _parse_table_rows(text: str) -> list[list[str]]:
    rows = []
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("|") or s.startswith("|---"):
            continue
        cells = [c.strip().strip("`") for c in s.strip("|").split("|")]
        rows.append(cells)
    return rows


class BmcpReadPathRestoreFenceContractTests(unittest.TestCase):
    def test_line_budget_under_1000(self) -> None:
        for path in CONTRACT_PATHS:
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertLess(len(lines), 1000, f"{path} exceeds 1000 lines")

    def test_deterministic_error_mapping_ssot_all_mirrors(self) -> None:
        for path in CONTRACT_PATHS:
            text = path.read_text(encoding="utf-8")
            rows = _parse_table_rows(text)
            found = set()
            for cells in rows:
                if len(cells) == 5 and cells[1] in {m[0] for m in EXPECTED_MAPPINGS}:
                    found.add((cells[1], cells[2], cells[3], cells[4]))
            self.assertEqual(
                found,
                EXPECTED_MAPPINGS,
                f"Deterministic error mapping mismatch in {path}",
            )
            self.assertNotIn("`PERMISSION_EPOCH_REVOKED`", text.replace("deprecated unregistered `PERMISSION_EPOCH_REVOKED` forbidden", "").replace("废止未注册名 `PERMISSION_EPOCH_REVOKED`", ""))

    def test_state_transitions_and_negative_matrix_all_mirrors(self) -> None:
        for path in CONTRACT_PATHS:
            text = path.read_text(encoding="utf-8")
            rows = _parse_table_rows(text)
            transitions = {cells[0] for cells in rows if cells and re.fullmatch(r"T-RP-\d{2}", cells[0])}
            negatives = [cells for cells in rows if cells and re.fullmatch(r"N-RP-\d{2}", cells[0])]
            self.assertEqual(transitions, EXPECTED_TRANSITIONS, f"Missing transitions in {path}")
            self.assertEqual({n[0] for n in negatives}, EXPECTED_NEGATIVES, f"Missing negative cases in {path}")
            for n in negatives:
                self.assertTrue(
                    any(code in n[4] for code in VALID_JSON_RPC),
                    f"Negative row {n[0]} in {path} missing valid JSON-RPC code: {n[4]}",
                )


    def test_stale_fence_abort_aligned_with_crosswalk_and_not_32035(self) -> None:
        crosswalk_path = REPO_ROOT / "08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md"
        crosswalk_rows = _parse_table_rows(crosswalk_path.read_text(encoding="utf-8"))
        code_to_row = {cells[0]: cells for cells in crosswalk_rows if len(cells) == 7 and cells[0].startswith("-3203")}
        self.assertIn("-32033", code_to_row)
        self.assertEqual(code_to_row["-32033"][1], "BMCP_AUTHORITY_OR_SCOPE_DENIED")
        self.assertIn("fence", code_to_row["-32033"][6].lower())
        self.assertIn("-32035", code_to_row)
        self.assertEqual(code_to_row["-32035"][1], "BMCP_TRANSIENT_BACKPRESSURE")

        for wire_code, _logical, _reason, rpc_code in EXPECTED_MAPPINGS:
            if wire_code == "STALE_FENCE_ABORT":
                self.assertEqual(rpc_code, "-32033")
                self.assertNotEqual(rpc_code, "-32035")

        for path in CONTRACT_PATHS:
            rows = _parse_table_rows(path.read_text(encoding="utf-8"))
            for cells in rows:
                if len(cells) >= 5 and "STALE_FENCE_ABORT" in cells[4]:
                    self.assertIn("-32033", cells[4], f"{path}: STALE_FENCE_ABORT row must use -32033: {cells}")
                    self.assertNotIn("-32035", cells[4], f"{path}: STALE_FENCE_ABORT row must not collide with -32035: {cells}")


    def test_stale_fencing_token_consistent_across_5_1_5_2_and_nrp05(self) -> None:
        for path in CONTRACT_PATHS:
            rows = _parse_table_rows(path.read_text(encoding="utf-8"))
            s51_matches = [
                c for c in rows
                if len(c) == 8 and "fencing_token" in c[0] and "STALE_FENCE_ABORT" in c[0]
            ]
            s52_matches = [
                c for c in rows
                if len(c) == 5 and "fencing_token" in c[0]
            ]
            nrp05_matches = [c for c in rows if len(c) == 6 and c[0] == "N-RP-05"]
            self.assertEqual(len(s51_matches), 1, f"{path}: expected 1 §5.1 stale fencing_token row")
            self.assertEqual(s51_matches[0][1], "-32033", f"{path}: §5.1 stale fencing_token must map to -32033")
            self.assertEqual(len(s52_matches), 1, f"{path}: expected 1 §5.2 stale fencing_token row")
            self.assertEqual(
                (s52_matches[0][1], s52_matches[0][3], s52_matches[0][4]),
                ("STALE_FENCE_ABORT", "STALE_FENCING_TOKEN", "-32033"),
                f"{path}: §5.2 stale fencing_token must align with §5.1 (-32033 / STALE_FENCE_ABORT)",
            )
            self.assertEqual(len(nrp05_matches), 1, f"{path}: expected N-RP-05 row")
            self.assertIn("STALE_FENCE_ABORT", nrp05_matches[0][4])
            self.assertIn("-32033", nrp05_matches[0][4])
            self.assertNotIn("WATERMARK_UNAVAILABLE", nrp05_matches[0][4])
            self.assertEqual(nrp05_matches[0][5], "STALE_FENCING_TOKEN")

if __name__ == "__main__":
    unittest.main(verbosity=2)
