#!/usr/bin/env python3
"""Unit tests for canonical A-I Owner release approval gate (scripts/ci/release_approval.py)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release_approval as ra  # noqa: E402

from test_release_approval_contracts_and_owners import (  # noqa: E402
    ReleaseApprovalContractAndOwnersTestCase,
)
from test_release_approval_dispatch_and_session import (  # noqa: E402
    ReleaseApprovalDispatchAndSessionTests,
)
from test_release_approval_parser_hardening import (  # noqa: E402
    ReleaseApprovalParserHardeningTests,
)
from test_release_approval_schema_and_routing import (  # noqa: E402
    ReleaseApprovalSchemaContractTests,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SHA = "a" * 40

__all__ = [
    "REPO_ROOT",
    "SHA",
    "ra",
    "ReleaseApprovalContractAndOwnersTestCase",
    "ReleaseApprovalDispatchAndSessionTests",
    "ReleaseApprovalParserHardeningTests",
    "ReleaseApprovalSchemaContractTests",
]


class ReleaseApprovalFacadeTests(unittest.TestCase):
    """Verify the compatibility facade exports all split test suites and helpers."""

    def test_facade_exports_split_suites(self) -> None:
        for cls in (
            ReleaseApprovalContractAndOwnersTestCase,
            ReleaseApprovalDispatchAndSessionTests,
            ReleaseApprovalParserHardeningTests,
            ReleaseApprovalSchemaContractTests,
        ):
            self.assertTrue(issubclass(cls, unittest.TestCase))
        self.assertEqual(len(SHA), 40)
        self.assertTrue(REPO_ROOT.is_dir())
        self.assertEqual(ra.__name__, "release_approval")


if __name__ == "__main__":
    unittest.main()
