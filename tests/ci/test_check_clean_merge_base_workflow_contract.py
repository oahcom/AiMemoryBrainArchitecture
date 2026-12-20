#!/usr/bin/env python3
"""Workflow contracts used by the clean merge-base fast-pass detector."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts" / "ci"))
import check_clean_merge_base_skip as fp  # noqa: E402


class CleanMergeBaseWorkflowContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        import yaml

        cls.workflow = yaml.safe_load((REPO_ROOT / ".github/workflows/pr-gate.yml").read_text(encoding="utf-8"))

    def test_fast_pass_aggregators_and_issue_linkage_use_trusted_checkout(self) -> None:
        reach_steps = self.workflow["jobs"]["test-reachability"]["steps"]
        base_checkout = next(step for step in reach_steps if step.get("id") == "checkout_base")
        self.assertEqual(base_checkout["with"]["path"], "_trusted_base")
        self.assertNotIn("fast_pass", base_checkout.get("if", ""))

        reach_aggregator = next(
            step for step in reach_steps
            if step.get("name") == "Aggregate Test reachability verdict (hard-gate vs advisory)"
        )
        self.assertIn("aggregator=_trusted_base/scripts/ci/aggregate_test_reachability_verdict.sh", reach_aggregator["run"])
        self.assertIn('if [ "$FAST_PASS" = "true" ]', reach_aggregator["run"])
        self.assertIn('bash "$aggregator"', reach_aggregator["run"])

        gov_steps = self.workflow["jobs"]["gov-doc-001"]["steps"]
        gov_aggregator = next(
            step for step in gov_steps
            if step.get("name") == "Aggregate GOV-DOC-001 structural checks verdict (hard-gate vs advisory)"
        )
        # GOV aggregation is intentionally skipped on fast-pass; the audit log
        # is the GOV job's fast-pass evidence, unlike Test reachability's verdict.
        self.assertIn("fast_pass != 'true'", gov_aggregator["if"])

        linkage = next(step for step in reach_steps if step.get("id") == "pr_issue_linkage")
        self.assertIn("git -C _trusted_base", linkage["run"])
        self.assertIn("ls-remote --exit-code --refs origin", linkage["run"])
        self.assertNotIn("git ls-remote --exit-code --refs origin", linkage["run"])
        self.assertIn(
            'git -C _trusted_base -c "http.https://github.com/.extraheader=${auth_hdr}" fetch --depth=1 origin',
            linkage["run"],
        )
        self.assertIn('--repo-root _trusted_base', linkage["run"])

    def test_fast_pass_aggregator_executes_without_workspace_checkout(self) -> None:
        reach_steps = self.workflow["jobs"]["test-reachability"]["steps"]
        aggregator_step = next(
            step for step in reach_steps
            if step.get("name") == "Aggregate Test reachability verdict (hard-gate vs advisory)"
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir)
            trusted_script = workspace / "_trusted_base/scripts/ci/aggregate_test_reachability_verdict.sh"
            trusted_script.parent.mkdir(parents=True)
            shutil.copy2(REPO_ROOT / "scripts/ci/aggregate_test_reachability_verdict.sh", trusted_script)
            summary = workspace / "summary.md"
            env = os.environ.copy()
            env.update({
                "GITHUB_STEP_SUMMARY": str(summary),
                "GITHUB_EVENT_NAME": "pull_request",
                "FAST_PASS": "true",
                "PR_BASE_REF": "release/2026-12-20",
                "PR_HEAD_REF": "fix/issue-4406-pr-gate-fail-closed",
                "PR_IS_DRAFT": "false",
                "AIMBA_REQUIRE_UNVERIFIED_INDEX": "1",
                "OUT_CHECKOUT_HEAD": "skipped",
                "OUT_SETUP_PYTHON": "skipped",
                "OUT_PYTHON_DEPS": "skipped",
                "OUT_CHECKOUT_BASE": "success",
                "OUT_PR_BASE_RELEASE_GUARD": "skipped",
                "OUT_TEST_REACHABILITY": "skipped",
                "OUT_CLEAN_MERGE_BASE_TESTS": "skipped",
                "OUT_REQUIRED_CONTEXT_EXECUTION_TESTS": "skipped",
                "OUT_ISSUE_CLOSURE_UNIT_TESTS": "skipped",
                "OUT_FAST_TRACK_WORKFLOW_TESTS": "skipped",
                "OUT_RELEASE_BOARDING_PREFLIGHT_TESTS": "skipped",
                "OUT_RELEASE_PR_OWNER_GATE_TESTS": "skipped",
                "OUT_RELEASE_BOARDING_PREFLIGHT": "success",
                "OUT_RELEASE_PR_OWNER_GATE": "success",
                "OUT_PR_ISSUE_LINKAGE_UNIT_TESTS": "skipped",
                "OUT_PR_ISSUE_LINKAGE": "success",
                "OUT_PR_ISSUE_LINKAGE_REMEDIATION_ENFORCED": "false",
                "OUT_PR_FILE_OVERLAP_GUARD": "skipped",
                "OUT_BRANCH_FRESHNESS": "skipped",
                "OUT_REQUIRED_CONTEXT_DRIFT": "skipped",
                "OUT_SE_SELFTEST": "skipped",
                "OUT_SE_VALIDATE": "skipped",
                "OUT_SE_BIND": "skipped",
                "OUT_SESSION_IDENTITY_RATCHET": "skipped",
                "OUT_FAST_TRACK_OWNER_ACK": "skipped",
                "OUT_UPLOAD_FAST_TRACK_OWNER_ACK": "skipped",
            })
            result = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", aggregator_step["run"]],
                cwd=workspace,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
            self.assertIn("Required hard gate Test reachability passed", result.stdout)

    def test_issue_linkage_remote_works_from_trusted_checkout_only(self) -> None:
        reach_steps = self.workflow["jobs"]["test-reachability"]["steps"]
        linkage = next(step for step in reach_steps if step.get("id") == "pr_issue_linkage")
        run = linkage["run"]
        self.assertIn('git -C _trusted_base -c "http.https://github.com/.extraheader=${auth_hdr}" fetch', run)
        self.assertIn('--repo-root _trusted_base', run)

        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir)
            remote = workspace / "origin.git"
            seed = workspace / "seed"
            trusted = workspace / "_trusted_base"
            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
            subprocess.run(["git", "init", str(seed)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(seed), "config", "user.email", "ci@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(seed), "config", "user.name", "CI Test"], check=True)
            index = {
                "schema_version": 1,
                "release_branch": "release/2026-12-20",
                "watermark_sha": "a" * 40,
                "entries": [],
            }
            import json
            (seed / "unverified-index.json").write_text(json.dumps(index) + "\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(seed), "add", "unverified-index.json"], check=True)
            subprocess.run(["git", "-C", str(seed), "commit", "-m", "seed index"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(seed), "branch", "-M", "ci/unverified-index"], check=True)
            subprocess.run(["git", "-C", str(seed), "remote", "add", "origin", str(remote)], check=True)
            subprocess.run(["git", "-C", str(seed), "push", "origin", "ci/unverified-index"], check=True, capture_output=True)
            subprocess.run(["git", "clone", str(remote), str(trusted)], check=True, capture_output=True)
            self.assertFalse((workspace / ".git").exists())

            auth = "AUTHORIZATION: basic dGVzdA=="
            fetch = subprocess.run(
                [
                    "git", "-C", "_trusted_base",
                    "-c", f"http.https://github.com/.extraheader={auth}",
                    "fetch", "--depth=1", "origin",
                    "refs/heads/ci/unverified-index:refs/remotes/origin/ci/unverified-index",
                ],
                cwd=workspace,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(fetch.returncode, 0, fetch.stderr)
            resolved = subprocess.run(
                ["git", "-C", "_trusted_base", "rev-parse", "--verify", "refs/remotes/origin/ci/unverified-index"],
                cwd=workspace,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(resolved.returncode, 0, resolved.stderr)
            self.assertTrue(resolved.stdout.strip())

            from unverified_index import load_unverified_index_from_git_ref

            loaded = load_unverified_index_from_git_ref(
                trusted, "refs/remotes/origin/ci/unverified-index",
                expected_release_branch="release/2026-12-20",
            )
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded.release_branch, "release/2026-12-20")

    def test_required_rest_steps_are_completed_success_and_not_continue_on_error(self) -> None:
        jobs = self.workflow["jobs"]
        required_by_job = {
            "gov-doc-001": fp._GOV_DOC_FULL_STEPS,
            "bmcp-conformance": fp._BMCP_FULL_STEPS,
            "test-reachability": fp._REACHABILITY_FULL_STEPS + fp._REACHABILITY_FAST_PASS_STEPS,
        }
        for job_id, required_names in required_by_job.items():
            steps = {step.get("name"): step for step in jobs[job_id]["steps"]}
            for name in required_names:
                with self.subTest(job=job_id, step=name):
                    self.assertIn(name, steps)
                    self.assertNotIn("continue-on-error", steps[name])

        # This guard is advisory on non-protected bases. The job verdict
        # aggregator enforces it on protected bases; REST has no pre-mask outcome.
        self.assertNotIn("PR Base Release Guard (enforce-release-base)", fp._REACHABILITY_FULL_STEPS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
