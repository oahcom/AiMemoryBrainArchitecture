#!/usr/bin/env python3
"""Unit test wrapper ensuring 100% kill rate for scripts/run_gate_mutation_suite.py."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_gate_mutation_suite as rgms


class GateMutationSuiteTests(unittest.TestCase):
    def test_all_gate_mutations_are_killed(self) -> None:
        killed, total = rgms.run_suite()
        self.assertGreater(total, 0)
        self.assertEqual(killed, total)


if __name__ == "__main__":
    unittest.main()
