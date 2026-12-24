"""Stdlib-only contract unit tests for scripts/check_session_evidence_workflow_shape.py."""

from __future__ import annotations

import contextlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts import check_session_evidence_workflow_shape as checker

SCRIPT_PATH = REPO_ROOT / "scripts" / "check_session_evidence_workflow_shape.py"

VALID_THREE_JOB_WORKFLOW = """\
name: Session Evidence Gate
on:
  pull_request:
    types: [opened, synchronize, reopened, edited]
jobs:
  self-test-trusted-base:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout trusted base
        uses: actions/checkout@v4
        with:
          ref: ${{ github.event.pull_request.base.sha }}
  self-test-pr-head:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout PR head
        uses: actions/checkout@v4
        with:
          persist-credentials: false
  validate:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout trusted base
        uses: actions/checkout@v4
        with:
          ref: ${{ github.event.pull_request.base.sha }}
      - name: Bind the verdict to the body it judged
        if: always()
        run: |
          if ! printf '%s' "$digest" | grep -Eq '^[0-9a-f]{64}$'; then
            exit 1
          fi
          echo "AI-SESSION-EVIDENCE-BODY-SHA256: $digest" >> "$GITHUB_STEP_SUMMARY"
          MEMBERS_FILE="$RUNNER_TEMP/merge-group-members.json"
          python3 - "$MEMBERS_FILE" <<'PY'
          f"AI-SESSION-EVIDENCE-MEMBER-BODY-SHA256: PR #{number}: {digest}"
          PY
"""

VALID_CONSOLIDATED_WORKFLOW = """\
name: Session Evidence Gate
on:
  pull_request:
    types:
      - opened
      - edited
jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout trusted base
        uses: actions/checkout@v4
        with:
          ref: ${{ github.event.pull_request.base.sha }}
      - name: Checkout PR head for selftest
        uses: actions/checkout@v4
        with:
          path: _pr_head_selftest
      - name: Aggregate Session Evidence verdict
        run: echo ok
      - name: 'Bind the verdict to the body it judged'
        if: ${{ always() }} # required even on failure
        run: |
          if ! printf '%s' "$digest" | grep -Eq '^[0-9a-f]{64}$'; then
            exit 1
          fi
          echo "AI-SESSION-EVIDENCE-BODY-SHA256: $digest" >> "$GITHUB_STEP_SUMMARY"
          MEMBERS_FILE="$RUNNER_TEMP/merge-group-members.json"
          f"AI-SESSION-EVIDENCE-MEMBER-BODY-SHA256: PR #{number}: {digest}"
"""


def _write_workflow(root: Path, text: str) -> Path:
    path = root / checker.WORKFLOW_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _run_main(root: Path) -> tuple[int, str, str]:
    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
        code = checker.main(root)
    return code, stdout_buf.getvalue(), stderr_buf.getvalue()


class JobAndStepParsingContractTest(unittest.TestCase):
    def test_job_blocks_returns_none_when_jobs_missing_or_empty(self) -> None:
        self.assertIsNone(checker.job_blocks("name: NoJobs\non:\n  push:\n"))
        self.assertIsNone(checker.job_blocks("jobs:\n# only a comment\npermissions: {}\n"))

    def test_job_blocks_stops_at_column_zero_key_and_preserves_comments(self) -> None:
        text = (
            "jobs:\n"
            "  alpha:\n"
            "    runs-on: ubuntu-latest\n"
            "# column-0 comment inside jobs\n"
            "  beta:\n"
            "    runs-on: ubuntu-latest\n"
            "concurrency:\n"
            "  group: g\n"
        )
        blocks = checker.job_blocks(text)
        self.assertIsNotNone(blocks)
        assert blocks is not None
        self.assertEqual(set(blocks.keys()), {"alpha", "beta"})
        self.assertEqual(blocks["alpha"].first_line, 3)
        self.assertEqual(blocks["beta"].first_line, 6)
        self.assertNotIn("group: g", blocks["beta"].text)

    def test_steps_splits_on_first_indent_and_ignores_nested_list_items(self) -> None:
        block = checker.JobBlock(
            text=(
                "    steps:\n"
                "      - name: First\n"
                "        run: |\n"
                "          - nested bullet\n"
                "      - name: Second\n"
                "        uses: actions/checkout@v4\n"
            ),
            first_line=10,
        )
        found = checker.steps(block)
        self.assertEqual(len(found), 2)
        self.assertEqual(found[0].first_line, 11)
        self.assertIn("- nested bullet", found[0].text)
        self.assertEqual(found[1].first_line, 14)
        self.assertIn("actions/checkout@v4", found[1].text)


class TriggerContractTest(unittest.TestCase):
    def test_types_decl_supports_quoted_flow_and_block_forms(self) -> None:
        flow_block = checker.trigger_block(
            "on:\n  pull_request:\n    types: ['opened', \"edited\", ]\n"
        )
        self.assertIsNotNone(flow_block)
        assert flow_block is not None
        flow_decl = checker.types_decl(flow_block)
        self.assertEqual(flow_decl, checker.TypesDecl(["opened", "edited"], 3))

        block_form = checker.trigger_block(
            "on:\n\n  pull_request:\n    types:\n      - 'opened'\n      - \"edited\"\n    branches:\n      - main\n"
        )
        self.assertIsNotNone(block_form)
        assert block_form is not None
        block_decl = checker.types_decl(block_form)
        self.assertEqual(block_decl, checker.TypesDecl(["opened", "edited"], 4))

    def test_narrowed_workflow_without_pull_request_trigger_is_allowed(self) -> None:
        text = "on:\n  workflow_dispatch:\n  merge_group:\njobs:\n  validate:\n"
        self.assertIsNone(checker.trigger_block(text))
        self.assertEqual(checker._trigger_violations(text), [])

    def test_unreadable_on_trigger_reports_violation(self) -> None:
        text = "on: [pull_request]\njobs:\n  validate:\n"
        errs = checker._trigger_violations(text)
        self.assertEqual(len(errs), 1)
        self.assertIn("no `pull_request:` trigger is readable under `on:`", errs[0])
        self.assertIn("#1074", errs[0])

    def test_missing_types_and_omitted_edited_report_exact_lines(self) -> None:
        no_types = "on:\n  pull_request:\n    branches: [main]\n"
        errs_no_types = checker._trigger_violations(no_types)
        self.assertEqual(len(errs_no_types), 1)
        self.assertIn("trigger at line 2", errs_no_types[0])

        no_edited = "on:\n  pull_request:\n    types:\n      - opened\n      - synchronize\n"
        errs_no_edited = checker._trigger_violations(no_edited)
        self.assertEqual(len(errs_no_edited), 1)
        self.assertIn("line 3: types: opened, synchronize", errs_no_edited[0])


class JobShapeAndConsolidatedContractTest(unittest.TestCase):
    def test_valid_three_job_workflow_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_workflow(root, VALID_THREE_JOB_WORKFLOW)
            code, _, stderr = _run_main(root)
            self.assertEqual(code, 0)
            self.assertIn("SESSION EVIDENCE WORKFLOW SHAPE: PASS", stderr)
            self.assertNotIn("::error::", stderr)

    def test_consolidated_single_job_passes_and_rejects_ref_or_partial_markers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_workflow(root, VALID_CONSOLIDATED_WORKFLOW)
            code, _, stderr = _run_main(root)
            self.assertEqual(code, 0, msg=stderr)
            self.assertIn("SESSION EVIDENCE WORKFLOW SHAPE: PASS", stderr)

            with_ref = VALID_CONSOLIDATED_WORKFLOW.replace(
                "          path: _pr_head_selftest\n",
                "          path: _pr_head_selftest\n          ref: ${{ github.base_ref }}\n",
            )
            _write_workflow(root, with_ref)
            code_ref, _, stderr_ref = _run_main(root)
            self.assertEqual(code_ref, 1)
            self.assertIn("consolidated 'validate' PR-head checkout step declares a `ref:` key", stderr_ref)
            self.assertIn("ref: ${{ github.base_ref }}", stderr_ref)

            partial = VALID_CONSOLIDATED_WORKFLOW.replace(
                "Aggregate Session Evidence verdict", "Some Other Step"
            )
            _write_workflow(root, partial)
            code_partial, _, stderr_partial = _run_main(root)
            self.assertEqual(code_partial, 1)
            self.assertIn("job id 'self-test-trusted-base' is missing", stderr_partial)
            self.assertIn("job id 'self-test-pr-head' is missing", stderr_partial)

    def test_head_checkout_ref_fails_but_non_checkout_ref_is_ignored(self) -> None:
        non_checkout_ref = VALID_THREE_JOB_WORKFLOW.replace(
            "          persist-credentials: false\n",
            "          persist-credentials: false\n      - name: Helper\n        uses: actions/setup-python@v5\n        with:\n          ref: ignored\n",
        )
        blocks_ok = checker.job_blocks(non_checkout_ref)
        assert blocks_ok is not None
        self.assertEqual(checker.violations(blocks_ok), [])

        bad_checkout = VALID_THREE_JOB_WORKFLOW.replace(
            "          persist-credentials: false\n",
            "          ref: ${{ github.event.pull_request.base.sha }}\n",
        )
        blocks_bad = checker.job_blocks(bad_checkout)
        assert blocks_bad is not None
        errs = checker.violations(blocks_bad)
        self.assertEqual(len(errs), 1)
        self.assertIn("line 19: ref: ${{ github.event.pull_request.base.sha }}", errs[0])
        self.assertNotIn("actions/checkout", errs[0])

    def test_validate_needs_flow_and_block_fail_while_indented_run_needs_passes(self) -> None:
        flow_needs = VALID_THREE_JOB_WORKFLOW.replace(
            "  validate:\n    runs-on: ubuntu-latest\n",
            "  validate:\n    needs: [self-test-pr-head]\n    runs-on: ubuntu-latest\n",
        )
        blocks_flow = checker.job_blocks(flow_needs)
        assert blocks_flow is not None
        errs_flow = checker.violations(blocks_flow)
        self.assertEqual(len(errs_flow), 1)
        self.assertIn("line 21: needs: [self-test-pr-head]", errs_flow[0])

        block_needs = VALID_THREE_JOB_WORKFLOW.replace(
            "  validate:\n    runs-on: ubuntu-latest\n",
            "  validate:\n    needs:\n      - self-test-pr-head\n    runs-on: ubuntu-latest\n",
        )
        blocks_block = checker.job_blocks(block_needs)
        assert blocks_block is not None
        errs_block = checker.violations(blocks_block)
        self.assertEqual(len(errs_block), 1)
        self.assertIn("line 21: needs:", errs_block[0])

        indented_run = VALID_THREE_JOB_WORKFLOW.replace(
            "          echo \"AI-SESSION-EVIDENCE-BODY-SHA256: $digest\" >> \"$GITHUB_STEP_SUMMARY\"\n",
            "          needs: not-a-job-key\n          echo \"AI-SESSION-EVIDENCE-BODY-SHA256: $digest\" >> \"$GITHUB_STEP_SUMMARY\"\n",
        )
        blocks_indented = checker.job_blocks(indented_run)
        assert blocks_indented is not None
        self.assertEqual(checker.violations(blocks_indented), [])


class BodyDigestContractTest(unittest.TestCase):
    def test_missing_step_short_circuits_with_mutation_1(self) -> None:
        mutated = VALID_THREE_JOB_WORKFLOW.replace(
            "Bind the verdict to the body it judged", "Unrelated Step"
        )
        blocks = checker.job_blocks(mutated)
        assert blocks is not None
        errs = checker._body_digest_violations(blocks)
        self.assertEqual(len(errs), 1)
        self.assertIn("PR body digest mutation 1", errs[0])

    def test_duplicate_body_digest_step_is_rejected(self) -> None:
        extra_step = (
            "      - name: Bind the verdict to the body it judged\n"
            "        if: always()\n"
            "        run: echo duplicate\n"
        )
        blocks = checker.job_blocks(VALID_THREE_JOB_WORKFLOW + extra_step)
        assert blocks is not None
        errs = checker._body_digest_violations(blocks)
        self.assertEqual(len(errs), 1)
        self.assertIn("expected exactly one", errs[0])
        self.assertIn("found 2", errs[0])

    def test_non_always_condition_reports_mutation_2_with_if_line(self) -> None:
        mutated = VALID_THREE_JOB_WORKFLOW.replace("if: always()", "if: success()")
        blocks = checker.job_blocks(mutated)
        assert blocks is not None
        errs = checker._body_digest_violations(blocks)
        self.assertEqual(len(errs), 1)
        self.assertIn("PR body digest mutation 2", errs[0])
        self.assertIn("(line 28)", errs[0])

    def test_present_replacement_reports_mutation_3(self) -> None:
        mutated = VALID_THREE_JOB_WORKFLOW.replace(
            'echo "AI-SESSION-EVIDENCE-BODY-SHA256: $digest" >> "$GITHUB_STEP_SUMMARY"',
            'echo "AI-SESSION-EVIDENCE: PRESENT" >> "$GITHUB_STEP_SUMMARY"',
        )
        blocks = checker.job_blocks(mutated)
        assert blocks is not None
        errs = checker._body_digest_violations(blocks)
        self.assertEqual(len(errs), 1)
        self.assertIn("PR body digest mutation 3", errs[0])
        self.assertIn("(line 33)", errs[0])

    def test_weakened_hex_check_and_missing_member_anchors_fail(self) -> None:
        mutated = (
            VALID_THREE_JOB_WORKFLOW
            .replace("^[0-9a-f]{64}$", "^[0-9a-f]{32}$")
            .replace('MEMBERS_FILE="$RUNNER_TEMP/merge-group-members.json"', 'MEMBERS_FILE="/tmp/other.json"')
            .replace("AI-SESSION-EVIDENCE-MEMBER-BODY-SHA256", "AI-SESSION-EVIDENCE-OTHER")
        )
        blocks = checker.job_blocks(mutated)
        assert blocks is not None
        errs = checker._body_digest_violations(blocks)
        self.assertEqual(len(errs), 3)
        joined = "\n".join(errs)
        self.assertIn("64 lowercase hexadecimal characters", joined)
        self.assertIn("missing merge-group member digest input", joined)
        self.assertIn("missing per-member digest anchor", joined)


class MainAndCliContractTest(unittest.TestCase):
    def test_incomplete_exit_2_for_missing_file_or_missing_jobs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            code_missing, _, stderr_missing = _run_main(root)
            self.assertEqual(code_missing, 2)
            self.assertIn("::error::INCOMPLETE: workflow is absent", stderr_missing)

            _write_workflow(root, "name: Broken\non:\n  pull_request:\n")
            code_no_jobs, _, stderr_no_jobs = _run_main(root)
            self.assertEqual(code_no_jobs, 2)
            self.assertIn("::error::INCOMPLETE: no `jobs:` mapping found", stderr_no_jobs)

    def test_live_repo_workflow_passes(self) -> None:
        code, _, stderr = _run_main(REPO_ROOT)
        self.assertEqual(code, 0, msg=stderr)
        self.assertIn("SESSION EVIDENCE WORKFLOW SHAPE: PASS", stderr)

    def test_cli_subprocess_returns_expected_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proc_missing = subprocess.run(
                [sys.executable, "-S", str(SCRIPT_PATH), str(root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_missing.returncode, 2)
            self.assertIn("INCOMPLETE: workflow is absent", proc_missing.stderr)

            _write_workflow(root, VALID_THREE_JOB_WORKFLOW)
            proc_pass = subprocess.run(
                [sys.executable, "-S", str(SCRIPT_PATH), str(root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_pass.returncode, 0, msg=proc_pass.stderr)
            self.assertIn("SESSION EVIDENCE WORKFLOW SHAPE: PASS", proc_pass.stderr)

            broken = VALID_THREE_JOB_WORKFLOW.replace(
                "types: [opened, synchronize, reopened, edited]",
                "types: [opened, synchronize]",
            ).replace("if: always()", "if: failure()")
            _write_workflow(root, broken)
            proc_fail = subprocess.run(
                [sys.executable, "-S", str(SCRIPT_PATH), str(root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_fail.returncode, 1)
            self.assertIn("FAIL (2 violation(s))", proc_fail.stderr)


if __name__ == "__main__":
    unittest.main()
