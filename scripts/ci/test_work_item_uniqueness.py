#!/usr/bin/env python3
"""Deterministic Git-history and workflow tests for the work-item uniqueness gate.

Run: python scripts/ci/test_work_item_uniqueness.py
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

_CI_DIR = str(Path(__file__).resolve().parent)
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

from work_item_uniqueness_test_support import (  # noqa: E402, F401
    FIRST_PARENT_WINDOW, ITEM, LEDGER, LEGACY, OLD_RULE_FALSE_POSITIVE_IDS, OTHER_ITEM, OTHER_RECORD, RECORD, REPO, REPOSITORY, SCRIPT, WORKFLOW, a_claim_authorises, allocated_projection, check_with_authority, checker, claimed_record, commit_file, delete_path, git, init_repo, invoke, ledger, record, run_checker,
    _UniquenessTestBase,
)
from work_item_uniqueness_core_mixins import (  # noqa: E402
    _IdentityAndDuplicateTestsMixin,
)
from work_item_uniqueness_ledger_mixins import (  # noqa: E402
    _ClaimLedgerAndWorkflowTestsMixin,
)
from test_work_item_uniqueness_ownership import (  # noqa: E402, F401
    AClaimBranchAuthorisationTests,
    AClaimBranchWorkflowTests,
    BProjectionOwnershipTests,
    TouchedManifestOwnershipTests,
)
from test_work_item_uniqueness_baselines import (  # noqa: E402, F401
    LegacyLowercaseClaimedBaselineTests,
    OrphanClaimRefBaselineTests,
    SharedIdHistoryRegression,
)


class WorkItemUniquenessTests(
    _IdentityAndDuplicateTestsMixin,
    _ClaimLedgerAndWorkflowTestsMixin,
    _UniquenessTestBase,
):
    """Core synthetic-repo, claim-ledger, and workflow tests."""


if __name__ == "__main__":
    unittest.main()
