#!/usr/bin/env python3
"""Deterministic Git-history and workflow tests for the work-item uniqueness gate.

The gate's contract: a candidate merge tree is rejected when it contains
multiple canonical record paths declaring the same work-item id. A newly
introduced id is also rejected when the target tree's claim ledger contains a
blocking claim owned by another pull request. Modifying or deleting a record
the target branch already owns is not a duplicate declaration.

Two layers of evidence:

  * synthetic repositories for each accept/reject row, including the three
    duplicate/claim shapes and the supported legacy identity shapes;
  * a pinned regression over the eight most recent first-parent commits of
    main, comparing the old rule (verbatim copy of the #1413 implementation in
    ``fixtures/legacy_shared_id_rule_1413.py``) with the current rule on the
    same base/head pair.

Run: python scripts/ci/test_work_item_uniqueness.py
"""
from __future__ import annotations

import subprocess
import sys
import os
import tempfile
import unittest
import unittest.mock
import contextlib
import io
from pathlib import Path

import check_work_item_uniqueness as checker
from check_work_item_uniqueness import a_claim_authorises


HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from work_item_uniqueness_test_fixtures import (  # noqa: E402,F401
    FIRST_PARENT_WINDOW,
    ITEM,
    LEDGER,
    LEGACY,
    OLD_RULE_FALSE_POSITIVE_IDS,
    OTHER_ITEM,
    OTHER_RECORD,
    RECORD,
    REPO,
    REPOSITORY,
    SCRIPT,
    WORKFLOW,
    allocated_projection,
    check_with_authority,
    claimed_record,
    commit_file,
    delete_path,
    git,
    init_repo,
    invoke,
    ledger,
    record,
    run_checker,
)
from work_item_uniqueness_identity_tests import (  # noqa: E402,F401
    SharedIdHistoryRegression,
    WorkItemUniquenessTests,
)
from work_item_uniqueness_claims_tests import (  # noqa: E402,F401
    WorkItemUniquenessClaimAndMergeTests,
)
from work_item_uniqueness_ownership_tests import (  # noqa: E402,F401
    AClaimBranchAuthorisationTests,
    BProjectionOwnershipTests,
    TouchedManifestOwnershipTests,
)
from work_item_uniqueness_baseline_tests import (  # noqa: E402,F401
    LegacyLowercaseClaimedBaselineTests,
    OrphanClaimRefBaselineTests,
)


class AClaimBranchWorkflowTests(unittest.TestCase):
    """Both uniqueness workflow jobs pass head-ref identity for PR candidates."""

    def test_both_jobs_pass_head_ref_for_pr_and_merge_group(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")

        self.assertIn(
            "PR_HEAD_REF: ${{ github.event.pull_request.head.ref || github.event.merge_group.head_ref }}",
            workflow,
        )
        self.assertIn(
            'BRANCH="${MG_HEAD_REF#refs/heads/}"',
            workflow,
        )

        # document-management and work-item-uniqueness each invoke the
        # checker once for pull_request and once for merge_group.
        self.assertEqual(
            workflow.count('--pull-request-head-ref "$PR_HEAD_REF"'),
            2,
        )
        self.assertEqual(
            workflow.count('--pull-request-head-ref "$BRANCH"'),
            2,
        )
        self.assertEqual(
            workflow.count("--pull-request-head-ref"),
            4,
        )

        # Both required-context jobs independently validate and resolve
        # the PR context before their business steps.
        self.assertEqual(
            workflow.count("python3 scripts/ci/pr_context.py --github-env"),
            2,
        )
        self.assertEqual(
            workflow.count("Self-check PR context resolution"),
            2,
        )

        # The helper must forward optional arguments to the checker.
        self.assertIn(
            '"$@"',
            workflow,
        )

    def test_push_paths_do_not_pass_head_ref(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")

        # Job 1: work-item-uniqueness uses a shell case statement.
        case_dispatches = workflow.split('case "$EVENT_NAME" in')[1:]
        self.assertEqual(len(case_dispatches), 1)

        case_push = case_dispatches[0].split("            push)", 1)
        self.assertEqual(len(case_push), 2)
        case_push_block = case_push[1].split("            *)", 1)[0]

        self.assertNotIn(
            "--pull-request-head-ref",
            case_push_block,
            "work-item-uniqueness push path must not pass --pull-request-head-ref",
        )

        # Job 2: document-management uses an if/elif event dispatch chain.
        if_dispatches = workflow.split(
            'if [ "$EVENT_NAME" = "pull_request" ]; then'
        )[1:]
        self.assertEqual(len(if_dispatches), 1)

        if_dispatch = if_dispatches[0]
        push_branch = if_dispatch.split(
            'elif [ "$EVENT_NAME" = "push" ]; then',
            1,
        )
        self.assertEqual(len(push_branch), 2)

        # Stop at the next event branch or the end of this dispatch block.
        push_block = (
            push_branch[1]
            .split('elif [ "$EVENT_NAME" =', 1)[0]
            .split('\n          else\n', 1)[0]
            .split('\n          fi\n', 1)[0]
        )

        self.assertNotIn(
            "--pull-request-head-ref",
            push_block,
            "document-management push path must not pass --pull-request-head-ref",
        )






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
