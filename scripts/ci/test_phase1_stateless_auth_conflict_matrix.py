#!/usr/bin/env python3
"""Machine-checkable conflict-regression validator for Issue #3229."""

from __future__ import annotations

import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

ADR_PATHS = (
    REPO_ROOT / "09-security-governance/phase1-stateless-authorization-ruling-and-adr.md",
    REPO_ROOT / "docs/en/09-security-governance/phase1-stateless-authorization-ruling-and-adr.md",
    REPO_ROOT / "docs/zh-CN/09-security-governance/phase1-stateless-authorization-ruling-and-adr.md",
)

POLICY_PATHS = (
    REPO_ROOT / "09-security-governance/scope-and-revocation-policy.md",
    REPO_ROOT / "docs/en/09-security-governance/scope-and-revocation-policy.md",
    REPO_ROOT / "docs/zh-CN/09-security-governance/scope-and-revocation-policy.md",
)

AUTH_CONTRACT_PATHS = (
    REPO_ROOT / "09-security-governance/principal-actor-and-authorization-contract.md",
    REPO_ROOT / "docs/en/09-security-governance/principal-actor-and-authorization-contract.md",
    REPO_ROOT / "docs/zh-CN/09-security-governance/principal-actor-and-authorization-contract.md",
)

README_PATHS = (
    REPO_ROOT / "09-security-governance/README.md",
    REPO_ROOT / "docs/en/09-security-governance/README.md",
    REPO_ROOT / "docs/zh-CN/09-security-governance/README.md",
)


class Phase1StatelessAuthConflictMatrixTests(unittest.TestCase):
    def test_all_files_under_1000_lines(self) -> None:
        for path in ADR_PATHS + POLICY_PATHS + AUTH_CONTRACT_PATHS + README_PATHS:
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertLess(len(lines), 1000, f"{path} exceeds 1000 lines")

    def test_adr_contains_n1_to_n9_and_fail_closed_codes(self) -> None:
        for path in ADR_PATHS:
            text = path.read_text(encoding="utf-8")
            for idx in range(1, 10):
                self.assertIn(f"| N{idx} |", text, f"Missing N{idx} in {path}")
            for code in (
                "PERMISSION_EPOCH_STALE",
                "POLICY_UNAVAILABLE",
                "AUTHORIZATION_INDETERMINATE",
                "SCOPE_MISMATCH",
            ):
                self.assertIn(code, text, f"Missing {code} in {path}")
            self.assertIn("UNBOUND -> VALIDATED | REJECTED", text)

    def test_cross_doc_candidate_phase2_tags_and_index(self) -> None:
        for path in POLICY_PATHS + AUTH_CONTRACT_PATHS:
            text = path.read_text(encoding="utf-8")
            self.assertIn("CANDIDATE (Phase 2)", text, f"Missing CANDIDATE (Phase 2) in {path}")
            self.assertIn(
                "09-security-governance/phase1-stateless-authorization-ruling-and-adr.md",
                text,
                f"Missing ADR cross-ref in {path}",
            )
        for path in README_PATHS:
            text = path.read_text(encoding="utf-8")
            self.assertIn(
                "phase1-stateless-authorization-ruling-and-adr.md",
                text,
                f"Missing ADR index link in {path}",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
