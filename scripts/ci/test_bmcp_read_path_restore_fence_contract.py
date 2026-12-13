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
    ("GRANT_REVOCATION_UNAVAILABLE", "AUTHORIZATION_INDETERMINATE", "REVOCATION_AUTHORITY_UNCERTAIN", "-32033"),
    ("WATERMARK_UNAVAILABLE", "AUTHORIZATION_INDETERMINATE", "RESTORE_FENCED", "-32033"),
    ("STALE_FENCE_ABORT", "AUTHORIZATION_INDETERMINATE", "SNAPSHOT_INCONSISTENT", "-32033"),
    ("WATERMARK_UNAVAILABLE", "AUTHORIZATION_INDETERMINATE", "COORDINATOR_UNAVAILABLE", "-32033"),
    ("STALE_FENCE_ABORT", "AUTHORIZATION_INDETERMINATE", "STALE_FENCING_TOKEN", "-32033"),
}

EXPECTED_TRANSITIONS = {f"T-RP-0{i}" for i in range(1, 7)}
EXPECTED_NEGATIVE_ROWS = {
    "N-RP-01": ("BMCP_IDENTITY_INVALID", "-32030", "IDENTITY_EVIDENCE_INVALID"),
    "N-RP-02": ("STALE_FENCE_ABORT", "-32033", "FENCE_GENERATION_ADVANCED"),
    "N-RP-03": ("GRANT_INVALID", "-32033", "PERMISSION_EPOCH_STALE"),
    "N-RP-04": ("BMCP_OUTCOME_INDETERMINATE", "-32036", "PERMISSION_EPOCH_STALE"),
    "N-RP-05": ("STALE_FENCE_ABORT", "-32033", "STALE_FENCING_TOKEN"),
    "N-RP-06": ("WATERMARK_UNAVAILABLE", "-32033", "COORDINATOR_UNAVAILABLE"),
    "N-RP-07": ("WATERMARK_UNAVAILABLE", "-32033", "RESTORE_FENCED"),
    "N-RP-08": ("STALE_FENCE_ABORT", "-32033", "SNAPSHOT_INCONSISTENT"),
}


def _parse_table_rows(text: str) -> list[list[str]]:
    rows = []
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("|") or s.startswith("|---"):
            continue
        cells = [c.strip().strip("`") for c in s.strip("|").split("|")]
        rows.append(cells)
    return rows


def _parse_wire_and_rpc(cell: str) -> tuple[str, str]:
    parts = [p.strip().strip("`") for p in cell.split("/")]
    if len(parts) != 2:
        raise AssertionError(f"Expected '<WIRE_CODE> / <JSON_RPC>' format, got: {cell!r}")
    return parts[0], parts[1]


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
            self.assertNotIn(
                "`PERMISSION_EPOCH_REVOKED`",
                text.replace("deprecated unregistered `PERMISSION_EPOCH_REVOKED` forbidden", "").replace(
                    "废止未注册名 `PERMISSION_EPOCH_REVOKED`", ""
                ),
            )

    def test_state_transitions_and_negative_matrix_exact_tuples_all_mirrors(self) -> None:
        for path in CONTRACT_PATHS:
            text = path.read_text(encoding="utf-8")
            rows = _parse_table_rows(text)
            transitions = {cells[0] for cells in rows if cells and re.fullmatch(r"T-RP-\d{2}", cells[0])}
            negatives = [cells for cells in rows if cells and re.fullmatch(r"N-RP-\d{2}", cells[0])]
            self.assertEqual(transitions, EXPECTED_TRANSITIONS, f"Missing transitions in {path}")
            self.assertEqual(
                {n[0] for n in negatives},
                set(EXPECTED_NEGATIVE_ROWS.keys()),
                f"Missing negative cases in {path}",
            )
            for n in negatives:
                self.assertEqual(len(n), 6, f"Unexpected column count in {n[0]} ({path}): {n}")
                wire_code, rpc_code = _parse_wire_and_rpc(n[4])
                actual_tuple = (wire_code, rpc_code, n[5])
                self.assertEqual(
                    actual_tuple,
                    EXPECTED_NEGATIVE_ROWS[n[0]],
                    f"Negative row {n[0]} mapping mismatch in {path}: got {actual_tuple}",
                )

    def test_pre_disclosure_authority_restore_coordinator_aligned_with_crosswalk(self) -> None:
        crosswalk_path = REPO_ROOT / "08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md"
        crosswalk_text = crosswalk_path.read_text(encoding="utf-8")
        crosswalk_rows = _parse_table_rows(crosswalk_text)
        code_to_row = {cells[0]: cells for cells in crosswalk_rows if len(cells) == 7 and cells[0].startswith("-3203")}

        self.assertIn("-32033", code_to_row)
        row_33 = code_to_row["-32033"]
        self.assertEqual(row_33[1], "BMCP_AUTHORITY_OR_SCOPE_DENIED")
        self.assertEqual(row_33[4], "DO_NOT_RETRY")
        self.assertEqual(row_33[5], "PROVEN_NONE")
        for kw in ("authority", "restore-fence", "coordinator", "audit-sink"):
            self.assertIn(kw, row_33[6].lower(), f"Crosswalk §4.2 -32033 missing {kw!r}")

        self.assertIn("-32035", code_to_row)
        self.assertEqual(code_to_row["-32035"][1], "BMCP_TRANSIENT_BACKPRESSURE")

        self.assertIn("-32036", code_to_row)
        row_36 = code_to_row["-32036"]
        self.assertEqual(row_36[1], "BMCP_OUTCOME_INDETERMINATE")
        self.assertEqual(row_36[4], "RECONCILE_FIRST")
        self.assertEqual(row_36[5], "SIDE_EFFECT_UNKNOWN")
        self.assertIn("timeout", row_36[6].lower())
        self.assertIn("stream", row_36[6].lower())

        # Crosswalk §4.3 channel separation: in-tool pre-disclosure coordinator denial uses -32033
        self.assertIn("coordinator/audit-sink denial `-32033`", crosswalk_text)

        for _wire_code, _logical, reason, rpc_code in EXPECTED_MAPPINGS:
            self.assertEqual(
                rpc_code,
                "-32033",
                f"Pre-disclosure zero-byte §5.2 row {reason} must map to -32033 (PROVEN_NONE), not {rpc_code}",
            )

        for path in CONTRACT_PATHS:
            rows = _parse_table_rows(path.read_text(encoding="utf-8"))
            for cells in rows:
                if len(cells) == 6 and cells[0] in ("N-RP-06", "N-RP-07"):
                    _wire, rpc = _parse_wire_and_rpc(cells[4])
                    self.assertEqual(rpc, "-32033", f"{path}: {cells[0]} must map to -32033 per Crosswalk §4.2/§4.3")
                    self.assertNotEqual(rpc, "-32036", f"{path}: {cells[0]} must not use -32036")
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
