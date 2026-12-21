"""Real-bash regression tests for PR-gate verdict aggregators."""

from __future__ import annotations

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "scripts/ci/aggregate_gov_doc_001_verdict.sh"
REACH = ROOT / "scripts/ci/aggregate_test_reachability_verdict.sh"
PR_GATE_WORKFLOW = ROOT / ".github/workflows/pr-gate.yml"


def run_script(script: Path, values: dict[str, str]) -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory(prefix="aimba-verdict-") as tmp:
        summary = Path(tmp) / "summary.md"
        env = {**os.environ, **values, "GITHUB_STEP_SUMMARY": str(summary)}
        result = subprocess.run(
            ["bash", str(script)], cwd=ROOT, env=env, text=True,
            capture_output=True, check=False,
        )
        result.summary = summary.read_text(encoding="utf-8") if summary.exists() else ""
        return result


class AggregateGovDocVerdictTests(unittest.TestCase):
    def outcomes(self) -> dict[str, str]:
        return {
            "EVENT_NAME": "pull_request",
            "EVENT_ACTION": "synchronize",
            "PR_BASE_CHANGED": "false",
            "OUT_PUSH_BEFORE": "success",
            "OUT_SETUP_PYTHON": "success",
            "OUT_PYTHON_DEPS": "success",
            "OUT_APR_DSSE_GATE": "success",
            "OUT_PR_CONTEXT": "success",
            "OUT_GOV_DOC_001": "success",
            "OUT_REPO_HYGIENE": "success",
            "OUT_MANIFEST_SCHEMA": "success",
            "OUT_GOV_DOC_002": "success",
            "OUT_PURE_ARCH": "success",
            "OUT_WORK_ITEM_CLAIM": "success",
            "OUT_CM18_03": "success",
            "OUT_PROT_RECORDS": "success",
            "OUT_ACTIONLINT": "success",
            "OUT_ZIZMOR": "success",
            "OUT_UPLOAD_PCT": "failure",
        }

    def test_clean_head_passes_and_artifact_upload_remains_advisory(self) -> None:
        values = self.outcomes()
        values["OUT_UPLOAD_PCT"] = "failure"
        result = run_script(GOV, values)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Upload prompt-commit-trace snapshots", result.summary)
        self.assertIn("GOV-DOC-002", result.summary)
        self.assertIn("actionlint", result.summary)
        self.assertIn("zizmor", result.summary)
        self.assertIn("Required hard gate GOV-DOC-001 structural checks passed", result.stdout)

    def test_each_promoted_check_failure_and_unexpected_skip_fails(self) -> None:
        keys = (
            "OUT_REPO_HYGIENE", "OUT_MANIFEST_SCHEMA",
            "OUT_GOV_DOC_002", "OUT_ACTIONLINT", "OUT_ZIZMOR",
            "OUT_PURE_ARCH", "OUT_WORK_ITEM_CLAIM", "OUT_CM18_03",
            "OUT_PROT_RECORDS",
            "OUT_APR_DSSE_GATE", "OUT_GOV_DOC_001",
        )
        for key in keys:
            for outcome in ("failure", "skipped"):
                with self.subTest(key=key, outcome=outcome):
                    values = self.outcomes()
                    values[key] = outcome
                    result = run_script(GOV, values)
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)

    def test_only_verified_event_conditions_allow_pr_specific_skips(self) -> None:
        values = self.outcomes()
        values.update({
            "EVENT_NAME": "workflow_dispatch",
            "OUT_PR_CONTEXT": "skipped",
            "OUT_PURE_ARCH": "skipped",
            "OUT_WORK_ITEM_CLAIM": "skipped",
        })
        result = run_script(GOV, values)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_manifest_segments_may_skip_only_for_body_only_edit(self) -> None:
        values = self.outcomes()
        values.update({
            "EVENT_NAME": "pull_request",
            "EVENT_ACTION": "edited",
            "PR_BASE_CHANGED": "false",
            "OUT_MANIFEST_SCHEMA": "skipped",
            "OUT_GOV_DOC_002": "skipped",
            "OUT_PURE_ARCH": "skipped",
            "OUT_WORK_ITEM_CLAIM": "skipped",
        })
        result = run_script(GOV, values)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_actionlint_and_zizmor_skips_are_never_advisory(self) -> None:
        for key in ("OUT_ACTIONLINT", "OUT_ZIZMOR"):
            with self.subTest(key=key):
                values = self.outcomes()
                values[key] = "skipped"
                result = run_script(GOV, values)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)

    def test_pr_gate_workflow_disables_pr_edited_fast_path_fail_closed(self) -> None:
        wf = yaml.safe_load(PR_GATE_WORKFLOW.read_text(encoding="utf-8"))
        steps_by_id = {
            step.get("id"): step
            for step in wf["jobs"]["gov-doc-001"]["steps"]
            if step.get("id")
        }
        no_edited_skip_ids = (
            "upload_pct_snapshots",
            "seg_pure_arch_guard",
            "seg_work_item_id_claim",
            "seg_cm18_03_contract",
            "seg_protection_change_records",
        )
        for step_id in no_edited_skip_ids:
            cond = str(steps_by_id[step_id].get("if") or "")
            self.assertNotIn("action == 'edited'", cond, f"{step_id} must not skip on pull_request:edited")
            self.assertNotIn("changes.base", cond, f"{step_id} must not gate on changes.base")

        seg456_env = steps_by_id["seg_repository_hygiene"].get("env") or {}
        self.assertEqual(
            str(seg456_env.get("GITHUB_EVENT_BASE_CHANGED")),
            "true",
            "seg_repository_hygiene must disable the pull_request:edited fast-path",
        )

        agg_step = next(
            step for step in wf["jobs"]["gov-doc-001"]["steps"]
            if step.get("name") == "Aggregate GOV-DOC-001 structural checks verdict (hard-gate vs advisory)"
        )
        agg_env = agg_step.get("env") or {}
        self.assertEqual(
            str(agg_env.get("PR_BASE_CHANGED")),
            "true",
            "GOV-DOC-001 aggregator must not allow pull_request:edited skips",
        )

        # Verify aggregator rejects skipped hard checks on pull_request:edited with PR_BASE_CHANGED=true.
        values = self.outcomes()
        values.update({
            "EVENT_NAME": "pull_request",
            "EVENT_ACTION": "edited",
            "PR_BASE_CHANGED": str(agg_env.get("PR_BASE_CHANGED")),
        })
        for key in (
            "OUT_MANIFEST_SCHEMA",
            "OUT_GOV_DOC_002",
            "OUT_WORK_ITEM_CLAIM",
            "OUT_PURE_ARCH",
            "OUT_CM18_03",
            "OUT_PROT_RECORDS",
        ):
            with self.subTest(key=key):
                case = {**values, key: "skipped"}
                result = run_script(GOV, case)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)


class AggregateTestReachabilityVerdictTests(unittest.TestCase):
    def outcomes(self) -> dict[str, str]:
        return {
            "GITHUB_EVENT_NAME": "pull_request",
            "FAST_PASS": "false",
            "PR_BASE_REF": "release/2026-12-20",
            "PR_HEAD_REF": "feature/issue",
            "PR_IS_DRAFT": "false",
            "AIMBA_REQUIRE_UNVERIFIED_INDEX": "1",
            "OUT_CHECKOUT_HEAD": "success",
            "OUT_SETUP_PYTHON": "success",
            "OUT_PYTHON_DEPS": "success",
            "OUT_PR_CONTEXT": "success",
            "OUT_CHECKOUT_BASE": "success",
            "OUT_PR_BASE_RELEASE_GUARD": "success",
            "OUT_TEST_REACHABILITY": "success",
            "OUT_CLEAN_MERGE_BASE_TESTS": "success",
            "OUT_REQUIRED_CONTEXT_EXECUTION_TESTS": "success",
            "OUT_ISSUE_CLOSURE_UNIT_TESTS": "success",
            "OUT_FAST_TRACK_WORKFLOW_TESTS": "success",
            "OUT_RELEASE_BOARDING_PREFLIGHT_TESTS": "success",
            "OUT_RELEASE_PR_OWNER_GATE_TESTS": "success",
            "OUT_RELEASE_BOARDING_PREFLIGHT": "success",
            "OUT_RELEASE_PR_OWNER_GATE": "success",
            "OUT_PR_ISSUE_LINKAGE_UNIT_TESTS": "success",
            "OUT_PR_ISSUE_LINKAGE": "success",
            "OUT_PR_FILE_OVERLAP_GUARD": "success",
        }

    def test_required_checks_pass(self) -> None:
        result = run_script(REACH, self.outcomes())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_hard_gate_failure_and_unexpected_skip_fail(self) -> None:
        for key in (
            "OUT_TEST_REACHABILITY", "OUT_CLEAN_MERGE_BASE_TESTS",
            "OUT_REQUIRED_CONTEXT_EXECUTION_TESTS", "OUT_PR_BASE_RELEASE_GUARD",
            "OUT_PR_ISSUE_LINKAGE",
        ):
            for outcome in ("failure", "skipped"):
                with self.subTest(key=key, outcome=outcome):
                    values = self.outcomes()
                    values[key] = outcome
                    result = run_script(REACH, values)
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)

    def test_fast_pass_only_permits_steps_gated_by_verified_fast_pass(self) -> None:
        values = self.outcomes()
        values.update({
            "FAST_PASS": "true",
            "OUT_CHECKOUT_HEAD": "skipped",
            "OUT_TEST_REACHABILITY": "skipped",
            "OUT_CLEAN_MERGE_BASE_TESTS": "skipped",
            "OUT_REQUIRED_CONTEXT_EXECUTION_TESTS": "skipped",
            "OUT_ISSUE_CLOSURE_UNIT_TESTS": "skipped",
            "OUT_FAST_TRACK_WORKFLOW_TESTS": "skipped",
            "OUT_RELEASE_BOARDING_PREFLIGHT_TESTS": "skipped",
            "OUT_RELEASE_PR_OWNER_GATE_TESTS": "skipped",
        })
        result = run_script(REACH, values)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_draft_and_nonprotected_event_skips_are_explicit(self) -> None:
        values = self.outcomes()
        values.update({
            "PR_IS_DRAFT": "true",
            "OUT_RELEASE_BOARDING_PREFLIGHT": "skipped",
            "OUT_RELEASE_PR_OWNER_GATE": "skipped",
        })
        result = run_script(REACH, values)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

        values = self.outcomes()
        values.update({
            "GITHUB_EVENT_NAME": "push",
            "PR_BASE_REF": "release/2026-12-20",
            "OUT_CHECKOUT_BASE": "skipped",
            "OUT_PR_ISSUE_LINKAGE": "skipped",
            "OUT_PR_ISSUE_LINKAGE_UNIT_TESTS": "skipped",
            "OUT_RELEASE_BOARDING_PREFLIGHT": "skipped",
            "OUT_RELEASE_PR_OWNER_GATE": "skipped",
            "OUT_PR_BASE_RELEASE_GUARD": "skipped",
            "OUT_PR_FILE_OVERLAP_GUARD": "skipped",
        })
        result = run_script(REACH, values)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_protected_release_requires_issue_linkage_by_default(self) -> None:
        values = self.outcomes()
        values.pop("AIMBA_REQUIRE_UNVERIFIED_INDEX")
        values["OUT_PR_ISSUE_LINKAGE"] = "skipped"
        result = run_script(REACH, values)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("AIMBA_REQUIRE_UNVERIFIED_INDEX=1", result.stdout + result.stderr)

    def test_fast_pass_cannot_skip_required_release_issue_linkage_by_default(self) -> None:
        values = self.outcomes()
        values.pop("AIMBA_REQUIRE_UNVERIFIED_INDEX")
        values.update({"FAST_PASS": "true", "OUT_PR_ISSUE_LINKAGE": "skipped"})
        result = run_script(REACH, values)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("AIMBA_REQUIRE_UNVERIFIED_INDEX=1", result.stdout + result.stderr)

    def test_fast_pass_allows_pr_issue_linkage_skip_when_unverified_index_disabled(self) -> None:
        values = self.outcomes()
        values.update({
            "FAST_PASS": "true",
            "AIMBA_REQUIRE_UNVERIFIED_INDEX": "0",
            "OUT_PR_ISSUE_LINKAGE": "skipped",
        })
        result = run_script(REACH, values)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("| Validate PR-Issue linkage | `skipped` | **SKIPPED (fast-pass)** |", result.summary)

    def test_fast_pass_fails_when_checkout_base_fails(self) -> None:
        values = self.outcomes()
        values.update({
            "FAST_PASS": "true",
            "OUT_CHECKOUT_BASE": "failure",
        })
        result = run_script(REACH, values)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("Trusted-base checkout required", result.stdout + result.stderr)

    def test_fast_pass_fails_on_hotfix_base_or_head(self) -> None:
        for label, overrides in (
            ("hotfix_base", {"PR_BASE_REF": "hotfix/2026-12-21"}),
            ("hotfix_head", {"PR_HEAD_REF": "hotfix/2026-12-21"}),
        ):
            with self.subTest(case=label):
                values = self.outcomes()
                values.update({"FAST_PASS": "true", **overrides})
                result = run_script(REACH, values)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn("hotfix/*", result.stdout + result.stderr)

    def test_empty_pr_base_ref_cannot_skip_release_owner_gate(self) -> None:
        values = self.outcomes()
        values.update({"PR_BASE_REF": "", "OUT_RELEASE_PR_OWNER_GATE": "skipped"})
        result = run_script(REACH, values)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("release_pr_owner_gate (unexpected skipped)", result.stdout + result.stderr)

    def test_empty_pr_base_ref_cannot_fast_pass_skip_issue_linkage(self) -> None:
        values = self.outcomes()
        values.update({
            "PR_BASE_REF": "",
            "FAST_PASS": "true",
            "OUT_PR_ISSUE_LINKAGE": "skipped",
        })
        result = run_script(REACH, values)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("Same-Issue Remediation Gate required", result.stdout + result.stderr)

    def test_empty_pr_base_ref_requires_base_release_guard(self) -> None:
        values = self.outcomes()
        values.update({
            "PR_BASE_REF": "",
            "OUT_PR_BASE_RELEASE_GUARD": "skipped",
        })
        result = run_script(REACH, values)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("PR Base Release Guard (unexpected skipped)", result.stdout + result.stderr)

    def test_pr_context_outcome_is_recorded_instead_of_unknown(self) -> None:
        for outcome, expected_status in (
            ("success", "PASS"),
            ("skipped", "SKIPPED"),
            ("failure", "WARN (non-blocking)"),
        ):
            with self.subTest(outcome=outcome):
                values = self.outcomes()
                values["OUT_PR_CONTEXT"] = outcome
                result = run_script(REACH, values)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn(f"| pr_context | `{outcome}` | {expected_status} |", result.summary)
                self.assertNotIn("| pr_context | `unknown` |", result.summary)

    def test_pr_gate_workflow_wires_out_pr_context_and_all_reachability_verdict_inputs(self) -> None:
        wf = yaml.safe_load(PR_GATE_WORKFLOW.read_text(encoding="utf-8"))
        steps = wf["jobs"]["test-reachability"]["steps"]
        agg_step = next(
            step for step in steps
            if step.get("name") == "Aggregate Test reachability verdict (hard-gate vs advisory)"
        )
        step_env = agg_step.get("env") or {}
        self.assertEqual(step_env.get("OUT_PR_CONTEXT"), "${{ steps.pr_context.outcome }}")

        script_text = REACH.read_text(encoding="utf-8")
        referenced_vars = set(re.findall(r"\$\{(OUT_[A-Z0-9_]+)(?::-[^}]*)?\}", script_text))
        missing = sorted(var for var in referenced_vars if var not in step_env)
        self.assertEqual(missing, [], f"Unwired OUT_* variables in pr-gate.yml: {missing}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
