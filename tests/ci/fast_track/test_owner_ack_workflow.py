"""Security and reliability regression tests for fast-track-owner-ack.yml."""

from __future__ import annotations

import pathlib
import re
import unittest

import yaml

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "fast-track-owner-ack.yml"
GHA_EXPR_RE = re.compile(r"\$\{\{.*?\}\}")


class FastTrackOwnerAckWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw = WORKFLOW_PATH.read_text(encoding="utf-8")
        cls.data = yaml.safe_load(cls.raw)

    def test_workflow_parses_and_defines_job(self) -> None:
        self.assertIsInstance(self.data, dict)
        jobs = self.data.get("jobs", {})
        self.assertIn("validate-fast-track-owner-ack", jobs)

    def test_job_declares_bounded_timeout(self) -> None:
        job = self.data["jobs"]["validate-fast-track-owner-ack"]
        timeout = job.get("timeout-minutes")
        self.assertIsInstance(timeout, int)
        self.assertGreater(timeout, 0)
        self.assertLessEqual(timeout, 30)

    def test_all_checkout_steps_disable_persist_credentials(self) -> None:
        steps = self.data["jobs"]["validate-fast-track-owner-ack"]["steps"]
        checkout_steps = [
            step for step in steps if str(step.get("uses", "")).startswith("actions/checkout@")
        ]
        self.assertEqual(len(checkout_steps), 1)
        for step in checkout_steps:
            with_cfg = step.get("with") or {}
            self.assertIs(
                with_cfg.get("persist-credentials"),
                False,
                f"Checkout step {step.get('name')!r} must set persist-credentials: false",
            )

    def test_workflow_never_checks_out_or_executes_untrusted_pr_head(self) -> None:
        steps = self.data["jobs"]["validate-fast-track-owner-ack"]["steps"]
        for step in steps:
            uses = str(step.get("uses", ""))
            with_cfg = step.get("with") or {}
            if uses.startswith("actions/checkout@"):
                ref = str(with_cfg.get("ref", ""))
                path = str(with_cfg.get("path", ""))
                self.assertNotIn("head_sha", ref)
                self.assertNotIn("pull_request.head", ref)
                self.assertNotIn("_pr_head_workflow_test", path)
                self.assertNotIn("_bootstrap_head", path)
                self.assertIn("base_sha", ref)
            wd = str(step.get("working-directory", ""))
            self.assertNotIn("_pr_head_workflow_test", wd)
            self.assertNotIn("_bootstrap_head", wd)
        self.assertNotIn("_pr_head_workflow_test", self.raw)
        self.assertNotIn("_bootstrap_head", self.raw)

    def test_no_run_step_interpolates_gha_expressions_or_masks_errors(self) -> None:
        steps = self.data["jobs"]["validate-fast-track-owner-ack"]["steps"]
        for step in steps:
            run_script = step.get("run")
            if not isinstance(run_script, str):
                continue
            self.assertIsNone(
                GHA_EXPR_RE.search(run_script),
                f"Step {step.get('name')!r} must not interpolate ${{{{ ... }}}} directly in run:",
            )
            self.assertNotIn(
                "|| true",
                run_script,
                f"Step {step.get('name')!r} must not mask command failures with '|| true'",
            )

    def test_validator_step_passes_pr_number_via_env(self) -> None:
        steps = self.data["jobs"]["validate-fast-track-owner-ack"]["steps"]
        validator_steps = [
            step
            for step in steps
            if "python3 -m scripts.ci.fast_track.owner_ack_validator" in str(step.get("run", ""))
        ]
        self.assertEqual(len(validator_steps), 1)
        step = validator_steps[0]
        env_cfg = step.get("env") or {}
        self.assertEqual(
            env_cfg.get("PR_NUMBER"),
            "${{ steps.pr_meta.outputs.pr_number }}",
        )
        self.assertIn('--pr-number "${PR_NUMBER}"', step["run"])

    def test_pyyaml_installed_before_workflow_unit_tests(self) -> None:
        steps = self.data["jobs"]["validate-fast-track-owner-ack"]["steps"]
        pyyaml_idx = None
        test_idx = None
        for idx, step in enumerate(steps):
            run_script = str(step.get("run", ""))
            if "PyYAML==" in run_script and "pip install" in run_script:
                pyyaml_idx = idx
            if "tests.ci.fast_track.test_owner_ack_workflow" in run_script:
                test_idx = idx
        self.assertIsNotNone(
            pyyaml_idx,
            "Workflow must install pinned PyYAML before running test_owner_ack_workflow",
        )
        self.assertIsNotNone(test_idx)
        self.assertLess(pyyaml_idx, test_idx)


if __name__ == "__main__":
    unittest.main()
