from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
CI_DIR = SCRIPTS_DIR / "ci"

for candidate in (str(SCRIPTS_DIR), str(CI_DIR)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

import check_red_required_merges as checker


ACTIVATION = checker.parse_timestamp("2026-11-29T10:57:57Z")


class RedMergeWindowAnchorTests(unittest.TestCase):

    def test_activation_constant_is_the_single_expected_boundary(self):
        self.assertEqual(
            checker.GATE_ACTIVATION_UTC,
            "2026-11-29T10:57:57Z",
        )

    def test_earlier_requested_since_is_clamped_to_activation(self):
        requested = "2026-11-28T00:00:00Z"
        until = checker.parse_timestamp("2026-11-30T00:00:00Z")

        actual = checker.effective_since(requested, until, 30)

        self.assertEqual(actual, ACTIVATION)

    def test_later_requested_since_is_preserved(self):
        requested = "2026-11-29T12:00:00Z"
        until = checker.parse_timestamp("2026-11-30T00:00:00Z")

        actual = checker.effective_since(requested, until, 30)

        self.assertEqual(
            actual,
            checker.parse_timestamp(requested),
        )

    def test_default_window_is_also_clamped_to_activation(self):
        until = checker.parse_timestamp("2026-11-30T00:00:00Z")

        actual = checker.effective_since(None, until, 30)

        self.assertEqual(actual, ACTIVATION)

    def test_workflow_does_not_duplicate_since_argument(self):
        workflow = (
            REPO_ROOT
            / ".github"
            / "workflows"
            / "red-required-merges.yml"
        )
        content = workflow.read_text(encoding="utf-8")

        self.assertNotIn("--since", content)


if __name__ == "__main__":
    unittest.main()
