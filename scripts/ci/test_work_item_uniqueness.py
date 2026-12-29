#!/usr/bin/env python3
"""Deterministic Git-history and workflow tests for the work-item uniqueness gate.

Run: python3 scripts/ci/test_work_item_uniqueness.py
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



class TestWorkItemClaimAncestryManifestPath(unittest.TestCase):
    def _run_resolve(self, *, head_map, try_git_fn):
        import work_item_claim_ancestry as ancestry

        captured: list[str] = []
        orig_verify = ancestry._release_promotion.verify_release_promotion_carryover
        orig_context = ancestry._release_promotion.is_release_promotion_context

        def fake_verify(**kwargs):
            captured.append(kwargs["manifest_path"])
            return True, "verified release promotion"

        ancestry._release_promotion.verify_release_promotion_carryover = fake_verify
        ancestry._release_promotion.is_release_promotion_context = lambda **kwargs: True
        try:
            result = ancestry.resolve_promoted_carryovers(
                introduced={"AID-2027-999"},
                base_map={},
                head_map=head_map,
                a_claims={"AID-2027-999": "a" * 40},
                a_records={
                    "AID-2027-999": {
                        "status": "CLAIMED",
                        "claim": {"pull_request_number": 4200},
                    }
                },
                claims=[
                    {
                        "work_item_id": "AID-2027-999",
                        "status": "CLAIMED",
                        "pull_request": 4200,
                        "reservation": {
                            "ref": "refs/aid-claims/AID-2027-999",
                            "ref_commit_sha": "a" * 40,
                        },
                    }
                ],
                event_records={},
                event_problems_by_id={},
                registry_ref="origin/work-item-claims",
                pull_request=4300,
                head="deadbeef" * 5,
                pull_request_base_ref="main",
                pull_request_head_ref="release/manifest-path-test",
                repository=REPOSITORY,
                pull_request_head_repo=REPOSITORY,
                remote="origin",
                aid_claims_prefix="refs/aid-claims/",
                root="14-ai-development/work-items",
                try_git_fn=try_git_fn,
            )
        finally:
            ancestry._release_promotion.verify_release_promotion_carryover = orig_verify
            ancestry._release_promotion.is_release_promotion_context = orig_context
        return result, captured

    def test_uses_yml_manifest_path_from_head_map(self):
        yml_path = "14-ai-development/work-items/AID-2027-999/manifest.yml"
        result, captured = self._run_resolve(
            head_map={"AID-2027-999": [yml_path]},
            try_git_fn=lambda *a: subprocess.CompletedProcess(list(a), 1, "", ""),
        )
        self.assertIn("AID-2027-999", result)
        self.assertEqual(captured, [yml_path])

    def test_probes_yml_manifest_path_when_head_map_omitted(self):
        yml_path = "14-ai-development/work-items/AID-2027-999/manifest.yml"

        def fake_git(*args):
            if args[:2] == ("cat-file", "-e") and args[2].endswith("/manifest.yml"):
                return subprocess.CompletedProcess(list(args), 0, "", "")
            return subprocess.CompletedProcess(list(args), 1, "", "")

        result, captured = self._run_resolve(head_map=None, try_git_fn=fake_git)
        self.assertIn("AID-2027-999", result)
        self.assertEqual(captured, [yml_path])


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
