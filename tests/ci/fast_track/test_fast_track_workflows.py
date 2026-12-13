from __future__ import annotations

from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

import yaml

from scripts.ci.fast_track.train_commit_verifier import (
    CommitVerificationResult,
    REASON_L06_NO_RECEIPT,
    REASON_VERIFIED,
)
from scripts.ci.fast_track.train_exempt_gate import main as train_exempt_gate_main

REPO_ROOT = Path(__file__).resolve().parents[3]
AUTOMERGE_WF = REPO_ROOT / ".github" / "workflows" / "fast-track-automerge.yml"
TRAIN_VERIFY_WF = REPO_ROOT / ".github" / "workflows" / "fast-track-train-verify.yml"
UNSAFE_EXPR_RE = re.compile(r"\$\{\{\s*(inputs|vars|github)\.")


class TestFastTrackWorkflows(unittest.TestCase):
    def _load_steps(self, workflow_path: Path, job_id: str) -> list[dict]:
        data = yaml.safe_load(workflow_path.read_text(encoding="utf-8"))
        return data["jobs"][job_id]["steps"]

    def test_automerge_workflow_isolates_inputs_in_env(self) -> None:
        steps = self._load_steps(AUTOMERGE_WF, "serial-automerge")
        for step in steps:
            run_script = step.get("run")
            if isinstance(run_script, str):
                self.assertIsNone(
                    UNSAFE_EXPR_RE.search(run_script),
                    f"Step {step.get('name')!r} interpolates untrusted expression in run:",
                )

        exec_step = next(
            s for s in steps if s.get("name") == "Execute serial automerge engine"
        )
        env = exec_step["env"]
        self.assertEqual(env["INPUT_REPO"], "${{ inputs.repo }}")
        self.assertEqual(env["INPUT_PR_NUMBER"], "${{ inputs.pr_number }}")
        self.assertEqual(env["INPUT_VERDICT_PATH"], "${{ inputs.verdict_path }}")
        self.assertEqual(env["INPUT_WORKER_SESSION_ID"], "${{ inputs.worker_session_id }}")
        self.assertIn("vars.FAST_TRACK_AUTOMERGE_ACTOR_ID", env["FAST_TRACK_AUTOMERGE_ACTOR_ID"])
        self.assertIn('--repo "${INPUT_REPO}"', exec_step["run"])
        self.assertIn('--pr-number "${INPUT_PR_NUMBER}"', exec_step["run"])
        self.assertIn('--verdict-path "${INPUT_VERDICT_PATH}"', exec_step["run"])
        self.assertIn('--worker-session-id "${INPUT_WORKER_SESSION_ID}"', exec_step["run"])
        self.assertIn('--automerge-actor-id "${FAST_TRACK_AUTOMERGE_ACTOR_ID}"', exec_step["run"])

    def test_automerge_workflow_concurrency_is_not_caller_controlled(self) -> None:
        data = yaml.safe_load(AUTOMERGE_WF.read_text(encoding="utf-8"))
        concurrency = data.get("concurrency")
        self.assertIsInstance(concurrency, dict)
        self.assertIs(concurrency.get("cancel-in-progress"), False)
        group = concurrency.get("group")
        self.assertIsInstance(group, str)
        self.assertEqual(group, "fast-track-automerge")
        self.assertNotIn("${{", group)
        self.assertNotIn("inputs.", group)
        self.assertNotIn("github.ref", group)
        self.assertIsNone(UNSAFE_EXPR_RE.search(group))

    def test_train_verify_workflow_enforces_fail_on_strict_and_owner_ack_artifact(self) -> None:
        steps = self._load_steps(TRAIN_VERIFY_WF, "verify-release-train")
        for step in steps:
            run_script = step.get("run")
            if isinstance(run_script, str):
                self.assertIsNone(
                    UNSAFE_EXPR_RE.search(run_script),
                    f"Step {step.get('name')!r} interpolates expression in run:",
                )

        gate_step = next(
            s
            for s in steps
            if s.get("name") == "Run release train commit verifier & generate manifest"
        )
        self.assertIn("--fail-on-strict", gate_step["run"])
        self.assertEqual(gate_step["env"]["BASE_REF"], "${{ github.base_ref }}")
        self.assertEqual(gate_step["env"]["HEAD_REF"], "${{ github.head_ref }}")

        ack_step = next(
            s for s in steps if s.get("name") == "Run Owner ACK validator for release train PR"
        )
        self.assertIn("scripts.ci.fast_track.owner_ack_validator", ack_step["run"])
        self.assertIn("fast_track_ack_verdict.v1.json", ack_step["run"])
        self.assertIn("!cancelled()", ack_step["if"])

        verify_ack_step = next(
            s for s in steps if s.get("name") == "Verify Owner ACK verdict artifact"
        )
        self.assertIn("VERDICT_SCHEMA_VERSION", verify_ack_step["run"])
        self.assertIn("fast_track_ack_verdict.v1.json", verify_ack_step["run"])
        self.assertIn("!cancelled()", verify_ack_step["if"])

        manifest_upload = next(
            s for s in steps if s.get("name") == "Upload release train audit manifest"
        )
        self.assertEqual(manifest_upload["with"]["name"], "fast-track-train-manifest")
        self.assertIn("!cancelled()", manifest_upload["if"])

        ack_upload = next(
            s for s in steps if s.get("name") == "Upload Owner ACK verdict artifact"
        )
        self.assertEqual(ack_upload["with"]["name"], "fast-track-owner-ack-verdict")
        self.assertIn("fast_track_ack_verdict.v1.json", ack_upload["with"]["path"])
        self.assertIn("!cancelled()", ack_upload["if"])

    def test_train_exempt_gate_cli_fail_on_strict_exit_codes(self) -> None:
        strict_result = [
            CommitVerificationResult(
                commit_sha="a" * 40,
                pr_number=3944,
                head_sha="b" * 40,
                verified=False,
                reason_code=REASON_L06_NO_RECEIPT,
                detail="missing receipt",
            )
        ]
        ok_result = [
            CommitVerificationResult(
                commit_sha="a" * 40,
                pr_number=3944,
                head_sha="b" * 40,
                verified=True,
                reason_code=REASON_VERIFIED,
                detail="verified",
            )
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            out_json = str(Path(tmpdir) / "manifest.json")
            with patch(
                "scripts.ci.fast_track.train_exempt_gate.TrainCommitVerifier.verify_train",
                return_value=strict_result,
            ):
                rc_strict = train_exempt_gate_main(
                    [
                        "--base-ref",
                        "origin/main",
                        "--head-ref",
                        "origin/release/2026-12-13",
                        "--output-json",
                        out_json,
                        "--fail-on-strict",
                    ]
                )
            self.assertEqual(rc_strict, 1)

            with patch(
                "scripts.ci.fast_track.train_exempt_gate.TrainCommitVerifier.verify_train",
                return_value=ok_result,
            ):
                rc_ok = train_exempt_gate_main(
                    [
                        "--base-ref",
                        "origin/main",
                        "--head-ref",
                        "origin/release/2026-12-13",
                        "--output-json",
                        out_json,
                        "--fail-on-strict",
                    ]
                )
            self.assertEqual(rc_ok, 0)


if __name__ == "__main__":
    unittest.main()
