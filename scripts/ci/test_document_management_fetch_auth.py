"""Regression tests ensuring document-management.yml injects in-memory auth for git fetch."""

from __future__ import annotations

import pathlib
import unittest
import yaml


REPO = pathlib.Path(__file__).resolve().parents[2]
WORKFLOW = REPO / ".github" / "workflows" / "document-management.yml"


class DocumentManagementFetchAuthTests(unittest.TestCase):
    def test_all_git_fetch_steps_preserve_no_persist_and_configure_in_memory_auth(self) -> None:
        data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        jobs = data["jobs"]
        checked_fetch_steps = 0

        for job_name, job in jobs.items():
            steps = job.get("steps", [])
            checkout_steps = [s for s in steps if str(s.get("uses", "")).startswith("actions/checkout@")]
            self.assertTrue(checkout_steps, f"{job_name} missing actions/checkout")
            for cs in checkout_steps:
                self.assertEqual(
                    cs.get("with", {}).get("persist-credentials"),
                    False,
                    f"{job_name} must keep persist-credentials: false",
                )

            for step in steps:
                run_cmd = step.get("run", "")
                if "git fetch origin" not in run_cmd:
                    continue
                checked_fetch_steps += 1
                env = step.get("env") or {}
                self.assertEqual(
                    env.get("GITHUB_TOKEN"),
                    "${{ secrets.GITHUB_TOKEN }}",
                    f"{job_name}/{step.get('name')} must pass GITHUB_TOKEN",
                )
                self.assertIn("GIT_CONFIG_COUNT=1", run_cmd)
                self.assertIn('GIT_CONFIG_KEY_0="http.https://github.com/.extraheader"', run_cmd)
                self.assertIn("GIT_CONFIG_VALUE_0=", run_cmd)
                self.assertIn('if [ -z "${GITHUB_TOKEN:-}" ]', run_cmd)

        self.assertEqual(checked_fetch_steps, 3, "expected 3 git fetch steps in document-management.yml")


if __name__ == "__main__":
    unittest.main()
