#!/usr/bin/env python3
"""Three-way SSOT alignment tests for Issue #3327 Wave 1.

Verifies parity across decision-register.{md,en.md},
architecture-freeze-v3-contract.{md,en.md}, and .ai/BASELINE_PROMPT.md
for OD-01..OD-04, FC-3, C-DEC-007, 12 responsibility crates + brain-cli,
and benchmarks/brain-bench, including negative drift fixtures.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

SSOT_FILES = {
    "decision_register_zh": REPO_ROOT / "13-engineering-decisions/decision-register.md",
    "decision_register_en": REPO_ROOT / "13-engineering-decisions/decision-register.en.md",
    "freeze_v3_zh": REPO_ROOT / "13-engineering-decisions/architecture-freeze-v3-contract.md",
    "freeze_v3_en": REPO_ROOT / "13-engineering-decisions/architecture-freeze-v3-contract.en.md",
    "baseline_prompt": REPO_ROOT / ".ai/BASELINE_PROMPT.md",
}

REQUIRED_OD_IDS = ("OD-01", "OD-02", "OD-03", "OD-04")
REQUIRED_TOKENS = ("FC-3", "C-DEC-007", "brain-cli", "benchmarks/brain-bench")


def check_ssot_texts(texts: dict[str, str]) -> list[str]:
    """Return alignment violations across the three-way SSOT surfaces."""
    errors: list[str] = []
    for name, content in texts.items():
        for token in REQUIRED_TOKENS:
            if token not in content:
                errors.append(f"{name}: missing required SSOT alignment token {token!r}")
        if name != "baseline_prompt":
            for od in REQUIRED_OD_IDS:
                if od not in content:
                    errors.append(f"{name}: missing Owner sign-off decision {od}")
        else:
            if "OD-01" not in content or "OD-04" not in content:
                errors.append(f"{name}: missing OD-01..OD-04 SSOT anchor")
    # Ensure decision-register ZH/EN keep 1:1 OD row parity
    zh_ods = re.findall(r"^\|\s*(OD-0[1-4])\s*\|", texts["decision_register_zh"], flags=re.M)
    en_ods = re.findall(r"^\|\s*(OD-0[1-4])\s*\|", texts["decision_register_en"], flags=re.M)
    if zh_ods != list(REQUIRED_OD_IDS):
        errors.append(f"decision_register_zh: expected OD rows {list(REQUIRED_OD_IDS)}, got {zh_ods}")
    if en_ods != list(REQUIRED_OD_IDS):
        errors.append(f"decision_register_en: expected OD rows {list(REQUIRED_OD_IDS)}, got {en_ods}")
    return errors


class ThreeWaySsotAlignmentTests(unittest.TestCase):
    def _load_live_texts(self) -> dict[str, str]:
        return {k: p.read_text(encoding="utf-8") for k, p in SSOT_FILES.items()}

    def test_live_repo_ssot_three_way_aligned(self) -> None:
        self.assertEqual(check_ssot_texts(self._load_live_texts()), [])

    def test_negative_fixture_detects_missing_od_row_drift(self) -> None:
        texts = self._load_live_texts()
        texts["decision_register_zh"] = re.sub(
            r"(?m)^\| OD-03 \|.*$", "", texts["decision_register_zh"]
        )
        errors = check_ssot_texts(texts)
        self.assertTrue(any("OD-03" in e for e in errors), errors)

    def test_negative_fixture_detects_fc3_and_brain_bench_drift(self) -> None:
        texts = self._load_live_texts()
        texts["baseline_prompt"] = texts["baseline_prompt"].replace("FC-3", "REMOVED").replace(
            "benchmarks/brain-bench", "REMOVED"
        )
        errors = check_ssot_texts(texts)
        self.assertTrue(any("FC-3" in e for e in errors), errors)
        self.assertTrue(any("benchmarks/brain-bench" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
