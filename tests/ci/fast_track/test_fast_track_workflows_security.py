"""Static security tests for fast-track GitHub Actions workflows."""

from __future__ import annotations

from pathlib import Path
import re
import unittest

import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]
OWNER_ACK_WF = REPO_ROOT / ".github" / "workflows" / "fast-track-owner-ack.yml"
AUTOMERGE_WF = REPO_ROOT / ".github" / "workflows" / "fast-track-automerge.yml"
TRAIN_VERIFY_WF = REPO_ROOT / ".github" / "workflows" / "fast-track-train-verify.yml"

_UNSAFE_RUN_EXPR_RE = re.compile(
    r"\$\{\{\s*(?:inputs\.|github\.(?:head_ref|base_ref|event\.)|vars\.)"
)


def _iter_steps(workflow: dict) -> list[dict]:
    steps: list[dict] = []
    for job in (workflow.get("jobs") or {}).values():
        if isinstance(job, dict):
            for step in job.get("steps") or []:
                if isinstance(step, dict):
                    steps.append(step)
    return steps


class TestFastTrackWorkflowsSecurity(unittest.TestCase):
    def test_no_shell_interpolation_and_no_persisted_credentials(self) -> None:
        for wf_path in (OWNER_ACK_WF, AUTOMERGE_WF, TRAIN_VERIFY_WF):
            wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
            steps = _iter_steps(wf)
            checkout_count = 0
            for step in steps:
                uses = str(step.get("uses") or "")
                if uses.startswith("actions/checkout@"):
                    checkout_count += 1
                    with_cfg = step.get("with") or {}
                    self.assertIs(
                        with_cfg.get("persist-credentials"),
                        False,
                        msg=f"{wf_path.name} checkout step {step.get('name')!r} must set persist-credentials: false",
                    )
                run_block = step.get("run")
                if isinstance(run_block, str):
                    self.assertIsNone(
                        _UNSAFE_RUN_EXPR_RE.search(run_block),
                        msg=f"{wf_path.name} step {step.get('name')!r} expands untrusted expression directly in run:",
                    )
            self.assertGreaterEqual(checkout_count, 1, msg=f"{wf_path.name} missing checkout step")

    def test_automerge_workflow_locks_ref_and_downloads_verdict_artifact(self) -> None:
        wf = yaml.safe_load(AUTOMERGE_WF.read_text(encoding="utf-8"))
        inputs = wf.get(True, wf.get("on", {})).get("workflow_dispatch", {}).get("inputs", {})
        self.assertIn("ack_run_id", inputs)
        self.assertNotIn("verdict_path", inputs)

        steps = _iter_steps(wf)
        checkout_steps = [s for s in steps if str(s.get("uses") or "").startswith("actions/checkout@")]
        self.assertEqual(len(checkout_steps), 1)
        self.assertEqual(checkout_steps[0]["with"].get("ref"), "${{ inputs.base_branch }}")

        download_steps = [s for s in steps if str(s.get("uses") or "").startswith("actions/download-artifact@")]
        self.assertEqual(len(download_steps), 1)
        self.assertEqual(download_steps[0]["with"].get("name"), "fast-track-owner-ack-verdict")
        self.assertEqual(download_steps[0]["with"].get("run-id"), "${{ inputs.ack_run_id }}")

        # P0-1: workflow run metadata must be verified before downloading artifact.
        verify_indices = [
            idx
            for idx, s in enumerate(steps)
            if s.get("name") == "Verify Owner ACK workflow run metadata"
        ]
        download_indices = [
            idx
            for idx, s in enumerate(steps)
            if str(s.get("uses") or "").startswith("actions/download-artifact@")
        ]
        self.assertEqual(len(verify_indices), 1)
        self.assertLess(verify_indices[0], download_indices[0])
        verify_run = str(steps[verify_indices[0]].get("run") or "")
        self.assertIn("/actions/runs/", verify_run)
        self.assertIn(".github/workflows/fast-track-owner-ack.yml", verify_run)
        self.assertIn('"completed"', verify_run)
        self.assertIn('"success"', verify_run)
        self.assertIn("repository", verify_run)

    def test_train_verify_workflow_fail_closed_fetch_bootstrap_and_gate(self) -> None:
        raw = TRAIN_VERIFY_WF.read_text(encoding="utf-8")
        wf = yaml.safe_load(raw)
        self.assertNotIn("|| true", raw)
        self.assertIn("ls-remote --exit-code", raw)
        self.assertIn("verifier_on_base", raw)
        self.assertIn("train_gate_bootstrap", raw)
        # P2-1: git auth passed via GIT_CONFIG_COUNT env vars, not CLI -c.
        self.assertIn("GIT_CONFIG_COUNT", raw)
        self.assertNotIn("git -c http.https://github.com/.extraheader=", raw)
        # P1-2: explicit fetch of base and head refs.
        self.assertIn("refs/remotes/origin/${BASE_REF}", raw)
        self.assertIn("refs/remotes/origin/${HEAD_REF}", raw)

        steps = _iter_steps(wf)
        gate_steps = [s for s in steps if s.get("id") == "train_gate"]
        self.assertEqual(len(gate_steps), 1)
        self.assertIn("--fail-on-strict", gate_steps[0].get("run", ""))

        bootstrap_steps = [s for s in steps if s.get("id") == "train_gate_bootstrap"]
        self.assertEqual(len(bootstrap_steps), 1)
        self.assertIn("exit 1", bootstrap_steps[0].get("run", ""))

        upload_steps = [
            s for s in steps if str(s.get("uses") or "").startswith("actions/upload-artifact@")
        ]
        self.assertEqual(len(upload_steps), 1)
        self.assertEqual(upload_steps[0].get("if"), "always()")


if __name__ == "__main__":
    unittest.main()
