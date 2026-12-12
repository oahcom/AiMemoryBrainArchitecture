#!/usr/bin/env python3
"""Tests for the create-only claim tool, the claim checker and the workflow.

Facade re-exporting split test modules so unittest discovery and direct
execution preserve the full test suite and helper exports.
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from claim_work_item_id_test_fixtures import (  # noqa: E402,F401
    CountingApi,
    FakeApi,
    GitFixture,
    REPO_ROOT,
    WORKFLOW,
    manifest,
    quarantine_for,
    record_for,
    stage0_manifest,
)
from claim_work_item_id_core_tests import (  # noqa: E402,F401
    CheckerTests,
    ClaimToolTests,
    EmptyRunVerdictTests,
    QuarantineVerdictTests,
)
from claim_work_item_id_occupancy_tests import (  # noqa: E402,F401
    TreeOccupancyTests,
)
from claim_work_item_id_lifecycle_tests import (  # noqa: E402,F401
    BindingTransferTests,
    HistoricalClaimTests,
    LocalBlobTests,
    TreeFallbackTests,
)

class WorkflowTests(unittest.TestCase):
    def test_required_wiring(self):
        workflow = (
            Path(__file__).resolve().parents[2]
            / ".github/workflows/work-item-id-claim.yml"
        )
        text = workflow.read_text(encoding="utf-8")
        data = yaml.safe_load(text)
        job = data["jobs"]["work-item-id-claim"]

        self.assertEqual(job["name"], "Work item ID claim")
        self.assertEqual(job["steps"][0]["with"]["fetch-depth"], 0)
        self.assertIn("refs/heads/aid-claims/*", text)
        self.assertIn("check_work_item_claims.py", text)
        # A binding transfer needs read-only pull-request state, which only the
        # API can supply; without the token every transfer fails closed.
        self.assertIn("GITHUB_TOKEN", text)
        self.assertNotIn("continue-on-error", text)

        triggers = data.get("on", data.get(True, {}))
        self.assertIn("pull_request", triggers)
        self.assertIn("merge_group", triggers)

    def test_merge_group_actually_runs_the_job(self):
        """A merge queue reports only merge_group runs (defect 1).

        A job whose `if` excludes the event is skipped, and a skipped job
        reports no context: the queue then validates the candidate with this
        check absent, which is exactly the bypass this test forbids.
        """
        data = yaml.safe_load(
            (
                Path(__file__).resolve().parents[2]
                / ".github/workflows/work-item-id-claim.yml"
            ).read_text(encoding="utf-8")
        )
        job = data["jobs"]["work-item-id-claim"]
        condition = job["if"]
        self.assertIn("merge_group", condition)
        self.assertIn("pull_request", condition)
        self.assertNotIn("!=", condition)

        triggers = data.get("on", data.get(True, {}))
        self.assertEqual(triggers["merge_group"]["types"], ["checks_requested"])

        steps = {step.get("name"): step for step in job["steps"]}
        # merge_group has no pull_request object and no pull_requests array, so
        # the queued number must be resolved, and the run must branch on the
        # group's own base_sha rather than on a pull_request-only field.
        resolver = steps["Resolve the pull request under test"]
        self.assertIn("pr_context.py", resolver["run"])
        self.assertIn("merge_group", resolver["if"])
        verify = steps["Verify work-item ID claims"]
        self.assertIn("merge_group", verify["run"])
        self.assertIn("MERGE_GROUP_BASE_SHA", verify["env"])
        self.assertNotIn("PR_NUMBER", verify["env"])


if __name__ == "__main__":
    unittest.main()
