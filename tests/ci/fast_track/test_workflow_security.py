"""Security regression tests for fast-track and rust-phase1 GitHub Actions workflows."""

from __future__ import annotations

from pathlib import Path
import re
import unittest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]
WORKFLOW_DIR = REPO_ROOT / ".github" / "workflows"

UNSAFE_RUN_INTERPOLATION_RE = re.compile(
    r"\$\{\{\s*(github\.head_ref|github\.base_ref|inputs\.[A-Za-z0-9_.-]+)\b"
)


class FastTrackWorkflowSecurityTests(unittest.TestCase):
    TARGET_WORKFLOWS = (
        "fast-track-train-verify.yml",
        "fast-track-automerge.yml",
        "rust-phase1.yml",
    )

    def test_no_untrusted_expression_interpolation_in_run_blocks(self) -> None:
        for name in self.TARGET_WORKFLOWS:
            doc = yaml.safe_load((WORKFLOW_DIR / name).read_text(encoding="utf-8"))
            for job_name, job in (doc.get("jobs") or {}).items():
                for step in job.get("steps") or []:
                    run_cmd = step.get("run")
                    if not isinstance(run_cmd, str):
                        continue
                    with self.subTest(workflow=name, job=job_name, step=step.get("name")):
                        self.assertIsNone(
                            UNSAFE_RUN_INTERPOLATION_RE.search(run_cmd),
                            f"Unsafe expression interpolation found in {name} run block: {run_cmd}",
                        )

    def test_all_checkout_steps_disable_persist_credentials(self) -> None:
        for name in self.TARGET_WORKFLOWS:
            doc = yaml.safe_load((WORKFLOW_DIR / name).read_text(encoding="utf-8"))
            checkout_count = 0
            for job_name, job in (doc.get("jobs") or {}).items():
                for step in job.get("steps") or []:
                    uses = str(step.get("uses") or "")
                    if uses.startswith("actions/checkout@"):
                        checkout_count += 1
                        with_cfg = step.get("with") or {}
                        with self.subTest(workflow=name, job=job_name, step=step.get("name")):
                            self.assertIs(
                                with_cfg.get("persist-credentials"),
                                False,
                                f"{name} checkout step must set persist-credentials: false",
                            )
            self.assertGreater(checkout_count, 0, f"{name} must have at least one checkout step")


if __name__ == "__main__":
    unittest.main()
