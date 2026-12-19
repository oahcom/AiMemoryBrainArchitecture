#!/usr/bin/env python3
"""Regression tests for the Work Item manifest schema gate wiring."""
# Wave 2 Batch 1 supersedes reconciliation: #4139, #4147, #4150, #4153

import pathlib
import subprocess
import unittest

import yaml


ROOT = pathlib.Path(__file__).resolve().parents[2]
WORKFLOW_PATH = ROOT / ".github" / "workflows" / "gates.yml"
DOCUMENTATION_LINK_CHECK = (
    ROOT / "scripts" / "ci" / "check_work_item_documentation_links.py"
)
INVALID_BASELINE = "0000000000000000000000000000000000000000"
EXPECTED_JOB_NAME = "Work Item manifest schema (read-only baseline)"


class WorkItemManifestSchemaGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with WORKFLOW_PATH.open(encoding="utf-8") as workflow_file:
            cls.workflow = yaml.safe_load(workflow_file)

    def test_gate_job_preserves_check_name(self):
        jobs = self.workflow.get("jobs", {})
        matching_jobs = [
            job
            for job in jobs.values()
            if job.get("name") == EXPECTED_JOB_NAME
        ]
        self.assertEqual(
            len(matching_jobs),
            1,
            f"Expected exactly one job named {EXPECTED_JOB_NAME!r}",
        )

    def test_required_workflow_events_are_preserved(self):
        pr_gate = yaml.safe_load((ROOT / ".github" / "workflows" / "pr-gate.yml").read_text(encoding="utf-8"))
        triggers = pr_gate.get("on", pr_gate.get(True, {}))

        self.assertIn("pull_request", triggers)
        self.assertIn("merge_group", triggers)
        self.assertIn("push", triggers)

        self.assertEqual(
            triggers["pull_request"].get("branches"),
            ["main", "release/**", "hotfix/**"],
        )
        self.assertNotIn("paths", triggers["pull_request"])
        self.assertNotIn("paths-ignore", triggers["pull_request"])

        self.assertEqual(
            triggers["merge_group"].get("types"),
            ["checks_requested"],
        )

        self.assertIn("main", triggers["push"].get("branches", []))
        self.assertNotIn("paths", triggers["push"])
        self.assertNotIn("paths-ignore", triggers["push"])

    def test_documentation_link_check_rejects_invalid_baseline(self):
        result = subprocess.run(
            [
                "python3",
                str(DOCUMENTATION_LINK_CHECK),
                "--root",
                ".",
                "--tree",
                "HEAD",
                "--baseline",
                INVALID_BASELINE,
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )

        self.assertNotEqual(
            result.returncode,
            0,
            "Documentation-link check unexpectedly accepted an invalid baseline",
        )

    def test_gate_job_runs_wiring_regression_test(self):
        jobs = self.workflow.get("jobs", {})
        job = next(
            job
            for job in jobs.values()
            if job.get("name") == EXPECTED_JOB_NAME
        )

        steps = job.get("steps", [])
        self.assertTrue(
            any(
                step.get("name") == "Test Work Item manifest schema gate wiring"
                and step.get("run")
                == "python3 scripts/ci/test_work_item_manifest_schema_gate.py"
                for step in steps
            ),
            "Gate job is missing the wiring regression test step",
        )


if __name__ == "__main__":
    unittest.main()
