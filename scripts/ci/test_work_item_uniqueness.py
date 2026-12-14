#!/usr/bin/env python3
"""Deterministic Git-history and workflow tests for the work-item uniqueness gate.

Run: python scripts/ci/test_work_item_uniqueness.py
"""
from __future__ import annotations

import os
import subprocess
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


class TestFacadeExportsAndImportHygiene(unittest.TestCase):
    def test_yaml_cache_facade_reflects_core_after_load_yaml(self):
        parsed = checker.load_yaml(b"work_item_id: AID-2026-279\n")
        self.assertEqual(parsed, {"work_item_id": "AID-2026-279"})
        self.assertIsNotNone(checker._YAML_MODULE)
        self.assertIsNotNone(checker._YAML_SAFE_LOADER)
        self.assertIs(checker._YAML_MODULE, checker._core._YAML_MODULE)
        self.assertIs(checker._YAML_SAFE_LOADER, checker._core._YAML_SAFE_LOADER)
        with self.assertRaises(AttributeError):
            _ = checker._NON_EXISTENT_FACADE_ATTR

    def test_package_import_does_not_pollute_sys_path(self):
        script_dir = str((REPO / "scripts" / "ci").resolve())
        code = (
            "import sys\n"
            f"script_dir = {script_dir!r}\n"
            "sys.path[:] = [p for p in sys.path if p != script_dir]\n"
            "before = list(sys.path)\n"
            "import scripts.ci.work_item_uniqueness_core as core\n"
            "import scripts.ci.work_item_claim_refs as refs\n"
            "import scripts.ci.check_work_item_uniqueness as facade\n"
            "assert sys.path == before, f'sys.path mutated: {sys.path!r} != {before!r}'\n"
            "assert script_dir not in sys.path, f'script_dir injected: {sys.path!r}'\n"
            "assert facade.load_yaml(b'a: 1') == {'a': 1}\n"
            "assert facade._YAML_MODULE is core._YAML_MODULE\n"
            "assert facade._YAML_SAFE_LOADER is core._YAML_SAFE_LOADER\n"
            "assert facade._YAML_MODULE is not None\n"
            "assert facade._YAML_SAFE_LOADER is not None\n"
        )
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(REPO),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            result.returncode,
            0,
            f"subprocess failed:\nstdout={result.stdout}\nstderr={result.stderr}",
        )


if __name__ == "__main__":
    unittest.main()
