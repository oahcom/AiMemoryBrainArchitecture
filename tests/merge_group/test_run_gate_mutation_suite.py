#!/usr/bin/env python3
"""Unit tests for scripts/run_gate_mutation_suite.py (#3328)."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def _targets_main_branch() -> bool:
    """Return whether CI is running for main, without inspecting tested behavior."""
    base_ref = os.environ.get("GITHUB_BASE_REF", "").strip()
    ref = os.environ.get("GITHUB_REF", "").strip()
    return (
        base_ref == "main"
        or ref == "refs/heads/main"
        or ref.startswith("refs/heads/gh-readonly-queue/main/")
    )


if _targets_main_branch() or not (SCRIPTS_DIR / "run_gate_mutation_suite.py").is_file():
    raise unittest.SkipTest(
        "release-branch mutation-suite coverage; main lacks the release-only mutation suite module"
    )

import run_gate_mutation_suite as suite  # noqa: E402


class GateMutationSuiteTests(unittest.TestCase):
    def test_default_mutation_suite_kills_100_percent(self) -> None:
        code, summary = suite.run_suite(repo_root=REPO)
        self.assertEqual(code, 0, summary)
        self.assertEqual(summary["total_mutants"], 14, summary)
        self.assertEqual(summary["survived"], 0, summary)
        self.assertEqual(summary["kill_rate_pct"], 100.0)
        required_gates = {
            "check_rt_contract",
            "check_required_contexts_merge_group",
            "check_traceability",
            "check_governance_operation_traceability",
            "bmcp-conformance",
            "gov_doc_fail_closed",
        }
        observed_gates = {item["gate"] for item in summary["outcomes"]}
        self.assertTrue(required_gates.issubset(observed_gates), observed_gates - required_gates)
        self.assertTrue(all(item["killed"] for item in summary["outcomes"]))

    def test_surviving_mutant_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as raw_tmp:
            root = Path(raw_tmp)
            (root / "scripts").mkdir(parents=True)
            (root / "scripts" / "toy_gate.py").write_text(
                "def check(x):\n    return x > 0\n",
                encoding="utf-8",
            )
            (root / "scripts" / "test_toy_gate.py").write_text(
                "import unittest\n"
                "import toy_gate\n"
                "class ToyTest(unittest.TestCase):\n"
                "    def test_always_passes(self):\n"
                "        self.assertTrue(True)\n",
                encoding="utf-8",
            )
            spec = suite.MutantSpec(
                mutant_id="M-TOY-SURVIVE",
                gate="toy_gate",
                target_relpath="scripts/toy_gate.py",
                anchor="return x > 0",
                replacement="return True",
                support_files=("scripts/toy_gate.py", "scripts/test_toy_gate.py"),
                test_target="test_toy_gate.ToyTest.test_always_passes",
                cwd_relpath="scripts",
                pythonpath_relpaths=("scripts",),
            )
            code, summary = suite.run_suite([spec], repo_root=root)
        self.assertEqual(code, 1)
        self.assertEqual(summary["survived"], 1)
        self.assertEqual(summary["kill_rate_pct"], 0.0)

    def test_empty_mutant_list_fails_closed(self) -> None:
        code, summary = suite.run_suite([], repo_root=REPO)
        self.assertEqual(code, 1)
        self.assertEqual(summary["total_mutants"], 0)


if __name__ == "__main__":
    unittest.main()
