#!/usr/bin/env python3
"""Machine-checkable conflict-regression validator for Issue #3229."""

from __future__ import annotations

import re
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

ADR_REF = "09-security-governance/phase1-stateless-authorization-ruling-and-adr.md"

STALE_ADR_CONTRADICTION_PATTERNS = (
    r"#3054\s*[\(（]OPEN[\)）]",
    r"until\s+PR\s+#3054\s+merges",
    r"在\s*PR\s*#3054\s*合入",
    r"On the current\s+`release/2026-12-10`",
    r"在当前\s*`release/2026-12-10`",
    r"Until the blocking synchronization in Section 6 completes",
    r"在第\s*6\s*节阻断性同步完成前",
)

STATELESS_GATE_TOKENS = (
    "Phase 1 Stateless Authorization Gate (DECIDED)",
    "Phase 1 无状态授权门禁（DECIDED）",
)


def extract_section(text: str, heading_regex: str, next_heading_level_regex: str) -> str:
    """Return the body of the first markdown section matching heading_regex."""
    m = re.search(heading_regex, text, flags=re.MULTILINE)
    if not m:
        return ""
    rest = text[m.start():]
    nxt = re.search(next_heading_level_regex, rest[len(m.group(0)):], flags=re.MULTILINE)
    return rest if not nxt else rest[: len(m.group(0)) + nxt.start()]


def validate_adr_text(text: str, label: str = "<adr>") -> list[str]:
    """Validate ADR invariants and reject stale #3054 / release/2026-12-10 contradictions."""
    errors: list[str] = []
    if len(text.splitlines()) >= 1000:
        errors.append(f"{label}: exceeds 1000 lines")
    for idx in range(1, 10):
        if f"| N{idx} |" not in text:
            errors.append(f"{label}: missing negative boundary case N{idx}")
    for code in (
        "PERMISSION_EPOCH_STALE",
        "POLICY_UNAVAILABLE",
        "AUTHORIZATION_INDETERMINATE",
        "SCOPE_MISMATCH",
    ):
        if code not in text:
            errors.append(f"{label}: missing fail-closed error code {code}")
    for transition in ("UNBOUND -> REJECTED", "VALIDATED -> REJECTED"):
        if transition not in text:
            errors.append(f"{label}: missing required transition {transition}")
    for pat in STALE_ADR_CONTRADICTION_PATTERNS:
        if re.search(pat, text, flags=re.IGNORECASE):
            errors.append(f"{label}: contains stale contradiction matching {pat!r}")
    return errors


def validate_policy_text(text: str, label: str = "<policy>") -> list[str]:
    """Validate scope-and-revocation-policy.md §4.2, §12, §14, and §15 Phase 1 invariants."""
    errors: list[str] = []
    if len(text.splitlines()) >= 1000:
        errors.append(f"{label}: exceeds 1000 lines")
    sec42 = extract_section(text, r"^###\s+4\.2\s+.*$", r"^###?\s+")
    if not sec42:
        errors.append(f"{label}: missing section 4.2")
    else:
        if "CANDIDATE (Phase 2)" not in sec42:
            errors.append(f"{label}: section 4.2 missing CANDIDATE (Phase 2) tag")
        if ADR_REF not in sec42:
            errors.append(f"{label}: section 4.2 missing ADR cross-reference")
    sec12 = extract_section(text, r"^###?\s+12\.\s+.*$", r"^###?\s+")
    if not sec12:
        errors.append(f"{label}: missing section 12")
    elif sec12.count("CANDIDATE (Phase 2)") < 2:
        errors.append(f"{label}: section 12 must qualify both cache read/write and lease reuse as CANDIDATE (Phase 2)")
    sec14 = extract_section(text, r"^###?\s+14\.\s+.*$", r"^###?\s+")
    if not sec14:
        errors.append(f"{label}: missing section 14")
    elif not any(tok in sec14 for tok in STATELESS_GATE_TOKENS):
        errors.append(f"{label}: section 14 missing Phase 1 Stateless Authorization Gate (DECIDED)")
    sec15 = extract_section(text, r"^###?\s+15\.\s+.*$", r"^###?\s+")
    if not sec15:
        errors.append(f"{label}: missing section 15")
    elif "CANDIDATE (Phase 2)" not in sec15:
        errors.append(f"{label}: section 15 missing CANDIDATE (Phase 2) qualification for cache/lease clauses")
    return errors


def validate_auth_contract_text(text: str, label: str = "<auth-contract>") -> list[str]:
    """Validate principal-actor-and-authorization-contract.md decision-contract Phase 2 tags."""
    errors: list[str] = []
    if len(text.splitlines()) >= 1000:
        errors.append(f"{label}: exceeds 1000 lines")
    sec = extract_section(
        text,
        r"^##\s+[45]\.\s+(?:Authorization decision contract|授权决策契约).*$",
        r"^##\s+[56]\.\s+",
    )
    if not sec:
        errors.append(f"{label}: missing Authorization decision contract section")
    else:
        if sec.count("CANDIDATE (Phase 2)") < 2:
            errors.append(f"{label}: decision contract section requires CANDIDATE (Phase 2) in both cache and lease clauses")
        if ADR_REF not in sec:
            errors.append(f"{label}: decision contract section missing ADR cross-reference")
    return errors


class Phase1StatelessAuthConflictMatrixTests(unittest.TestCase):
    def test_all_files_under_1000_lines_and_readme_indexed(self) -> None:
        for path in ADR_PATHS + POLICY_PATHS + AUTH_CONTRACT_PATHS + README_PATHS:
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertLess(len(lines), 1000, f"{path} exceeds 1000 lines")
        for path in README_PATHS:
            text = path.read_text(encoding="utf-8")
            self.assertIn("phase1-stateless-authorization-ruling-and-adr.md", text, f"Missing ADR index link in {path}")

    def test_adr_invariants_and_no_stale_contradictions_all_mirrors(self) -> None:
        for path in ADR_PATHS:
            errors = validate_adr_text(path.read_text(encoding="utf-8"), str(path))
            self.assertEqual(errors, [], f"ADR validation errors: {errors}")

    def test_policy_section_scoped_phase2_tags_all_mirrors(self) -> None:
        for path in POLICY_PATHS:
            errors = validate_policy_text(path.read_text(encoding="utf-8"), str(path))
            self.assertEqual(errors, [], f"Policy validation errors: {errors}")

    def test_auth_contract_section_scoped_phase2_tags_all_mirrors(self) -> None:
        for path in AUTH_CONTRACT_PATHS:
            errors = validate_auth_contract_text(path.read_text(encoding="utf-8"), str(path))
            self.assertEqual(errors, [], f"Auth contract validation errors: {errors}")

    def test_negative_mutations_are_rejected(self) -> None:
        adr_text = ADR_PATHS[0].read_text(encoding="utf-8")
        self.assertTrue(validate_adr_text(adr_text + "\n| #3054 (OPEN) | stale |\n", "mutated-3054"))
        self.assertTrue(validate_adr_text(adr_text + "\nblocked until PR #3054 merges\n", "mutated-gate"))
        self.assertTrue(validate_adr_text(adr_text.replace("| N9 |", "| N_REMOVED |"), "mutated-n9"))

        policy_text = POLICY_PATHS[0].read_text(encoding="utf-8")
        self.assertTrue(validate_policy_text(policy_text.replace("CANDIDATE (Phase 2)", "REMOVED"), "mutated-policy-all"))
        sec15 = extract_section(policy_text, r"^###?\s+15\.\s+.*$", r"^###?\s+")
        self.assertTrue(
            validate_policy_text(policy_text.replace(sec15, sec15.replace("CANDIDATE (Phase 2)", "REMOVED")), "mutated-policy-s15")
        )

        auth_text = AUTH_CONTRACT_PATHS[0].read_text(encoding="utf-8")
        self.assertTrue(validate_auth_contract_text(auth_text.replace("CANDIDATE (Phase 2)", "REMOVED", 1), "mutated-auth"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
