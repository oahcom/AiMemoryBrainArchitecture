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
    ("STALE_FENCE_ABORT", "AUTHORIZATION_INDETERMINATE", "SNAPSHOT_INCONSISTENT", "-32035"),
    ("WATERMARK_UNAVAILABLE", "AUTHORIZATION_INDETERMINATE", "COORDINATOR_UNAVAILABLE", "-32036"),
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
