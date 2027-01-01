#!/usr/bin/env python3
"""Self-check for scripts/check_required_contexts_merge_group.py.

Each case builds the smallest tree the checker reads: the declaring document and
one or two workflows, plus an injected platform-required set. No case reaches the
network: `protection=` is the injection point `main()` already provides.
"""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

import check_required_contexts_merge_group as gate

DOC = """\
<!-- declared-check-contexts: read by scripts/check_declared_check_contexts.py -->
```text
Gate one
Gate two
Gate three
```
"""

WORKFLOW = """\
name: Fixture
on:
  pull_request:
{events}
jobs:
  gate:
    name: Gate one
    runs-on: ubuntu-latest
    steps:
      - run: "true"
  second:
    name: Gate two
    runs-on: ubuntu-latest
    steps:
      - run: "true"
  third:
    name: Gate three
    runs-on: ubuntu-latest
    steps:
      - run: "true"
"""

# The concurrency shape AID-2026-013 put on main (0962fbdc5): workflow, event
# and PR number, with github.ref_name as the non-PR fallback.
ISOLATED = """\
name: Architecture document management gate
concurrency:
  group: {group}
  cancel-in-progress: {cancel}
{queue}
on:
  pull_request:
  merge_group:
    types: [checks_requested]
jobs:
  document-management:
    name: Gate one
    runs-on: ubuntu-latest
    steps:
      - run: "true"
  second:
    name: Gate two
    runs-on: ubuntu-latest
    steps:
      - run: "true"
"""

MAIN_GROUP = (
    "${{ github.workflow }}-${{ github.event_name }}-"
    "${{ github.event.pull_request.number || github.ref_name }}"
)

MERGE_GROUP = """\
  merge_group:
    types: [checks_requested]
"""


class GateTest(unittest.TestCase):
    def run_gate(
        self,
        files: dict[str, str],
        protection: list[str] | None = None,
        fetch_error: Exception | None = None,
    ) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "14-ai-development").mkdir()
            (root / "14-ai-development/PR-GOVERNANCE-001.md").write_text(
                DOC, encoding="utf-8"
            )
            (root / ".github/workflows").mkdir(parents=True)
            for name, text in files.items():
                (root / ".github/workflows" / name).write_text(
                    textwrap.dedent(text), encoding="utf-8"
                )
            error = io.StringIO()
            with contextlib.redirect_stderr(error):
                if fetch_error is not None:
                    with mock.patch.object(
                        gate, "fetch_protected_contexts", side_effect=fetch_error
                    ):
                        code = gate.main(root)
                else:
                    code = gate.main(root, protection=protection)
            return code, error.getvalue()

    def isolated(self, group: str = MAIN_GROUP, cancel: str = "false",
                 queue: str = "") -> str:
        return ISOLATED.format(group=group, cancel=cancel, queue=queue)

    def test_required_context_without_merge_group_is_a_violation(self):
        code, error = self.run_gate(
            {"fixture.yml": WORKFLOW.format(events="")},
            protection=["Gate one"],
        )
        self.assertEqual(code, 1, error)
        self.assertIn("no `merge_group` entry", error)
        self.assertIn("fixture.yml:", error)

    def test_wrong_merge_group_type_is_a_violation(self):
        events = "  merge_group:\n    types: [some_other_event]\n"
        code, error = self.run_gate(
            {"fixture.yml": WORKFLOW.format(events=events)},
            protection=["Gate one"],
        )
        self.assertEqual(code, 1, error)
        self.assertIn("does not request `checks_requested`", error)

    def test_block_sequence_merge_group_types_is_a_subscription(self):
        """`types:` as a block sequence is valid YAML and must be read.

        The parser only looked at the inline form (`types: [checks_requested]`),
        so a workflow using the block form was reported as not subscribing and
        its required context blocked every pull request.
        """
        events = "  merge_group:\n    types:\n      - checks_requested\n"
        code, error = self.run_gate(
            {"fixture.yml": WORKFLOW.format(events=events)},
            protection=["Gate one"],
        )
        self.assertEqual(code, 0, error)

    def test_block_sequence_with_a_wrong_type_is_a_violation(self):
        events = "  merge_group:\n    types:\n      - labeled\n"
        code, error = self.run_gate(
            {"fixture.yml": WORKFLOW.format(events=events)},
            protection=["Gate one"],
        )
        self.assertEqual(code, 1, error)
        self.assertIn("does not request `checks_requested`", error)

    def test_declared_but_not_required_context_is_exempt(self):
        """The 17/16 regression: an extra declared context needs no wiring."""
        code, error = self.run_gate(
            {"fixture.yml": WORKFLOW.format(events=MERGE_GROUP)},
            protection=["Gate one"],
        )
        self.assertEqual(code, 0, error)
        self.assertIn("DECLARED BUT NOT PLATFORM-REQUIRED: 2", error)
        self.assertIn("PASS (1 platform-required contexts)", error)

    def test_required_context_without_producer_is_a_violation(self):
        code, error = self.run_gate(
            {"fixture.yml": WORKFLOW.format(events=MERGE_GROUP)},
            protection=["Gate one", "Not produced"],
        )
        self.assertEqual(code, 1, error)
        self.assertIn("no job under", error)

    def test_second_producer_can_satisfy_the_requirement(self):
        other = """\
        name: Other
        on:
          merge_group:
            types: [checks_requested]
        jobs:
          alias:
            name: Gate one
            runs-on: ubuntu-latest
            steps:
              - run: "true"
        """
        code, error = self.run_gate(
            {"fixture.yml": WORKFLOW.format(events=""), "other.yml": other},
            protection=["Gate one"],
        )
        self.assertEqual(code, 0, error)

    def test_empty_platform_set_is_incomplete(self):
        code, error = self.run_gate(
            {"fixture.yml": WORKFLOW.format(events=MERGE_GROUP)},
            protection=[],
        )
        self.assertEqual(code, 2, error)
        self.assertIn("missing, empty, or malformed", error)

    def test_duplicate_platform_contexts_are_incomplete(self):
        code, error = self.run_gate(
            {"fixture.yml": WORKFLOW.format(events=MERGE_GROUP)},
            protection=["Gate one", "Gate one"],
        )
        self.assertEqual(code, 2, error)
        self.assertIn("duplicates", error)

    def test_unreadable_platform_set_is_incomplete(self):
        code, error = self.run_gate(
            {"fixture.yml": WORKFLOW.format(events=MERGE_GROUP)},
            fetch_error=OSError("connection refused"),
        )
        self.assertEqual(code, 2, error)
        self.assertIn("could not be read", error)

    def test_main_concurrency_isolation_passes(self):
        code, error = self.run_gate(
            {"document-management.yml": self.isolated()},
            protection=["Gate one"],
        )
        self.assertEqual(code, 0, error)

    def test_isolation_tokens_are_required(self):
        cases = {
            "no event_name": self.isolated(
                group="${{ github.workflow }}-${{ github.event.pull_request.number || github.ref_name }}"
            ),
            "no pr number": self.isolated(
                group="${{ github.workflow }}-${{ github.event_name }}-${{ github.ref_name }}"
            ),
            "no ref_name fallback": self.isolated(
                group="${{ github.workflow }}-${{ github.event_name }}-${{ github.event.pull_request.number }}"
            ),
        }
        for label, text in cases.items():
            with self.subTest(label):
                code, error = self.run_gate(
                    {"document-management.yml": text}, protection=["Gate one"]
                )
                self.assertEqual(code, 1, error)

    def test_queue_and_target_branch_are_rejected(self):
        cases = {
            "queue max": self.isolated(queue="  queue: max"),
            "base_ref": self.isolated(
                group="${{ github.workflow }}-${{ github.event_name }}-"
                "${{ github.event.pull_request.number || github.ref_name }}-"
                "${{ github.event.merge_group.base_ref }}"
            ),
            "pull_request base": self.isolated(
                group="${{ github.workflow }}-${{ github.event_name }}-"
                "${{ github.event.pull_request.number || github.ref_name }}-"
                "${{ github.event.pull_request.base.ref }}"
            ),
            "github.ref": self.isolated(
                group="${{ github.workflow }}-${{ github.event_name }}-"
                "${{ github.event.pull_request.number || github.ref }}"
            ),
            "cancel in progress": self.isolated(cancel="true"),
        }
        for label, text in cases.items():
            with self.subTest(label):
                code, error = self.run_gate(
                    {"document-management.yml": text}, protection=["Gate one"]
                )
                self.assertEqual(code, 1, error)

    def test_wrong_context_count_comment_is_a_violation(self):
        text = "# Seven required contexts live in this file.\n" + WORKFLOW.format(
            events=MERGE_GROUP
        )
        code, error = self.run_gate({"fixture.yml": text}, protection=["Gate one"])
        self.assertEqual(code, 1, error)
        self.assertIn("the comment claims 7 required contexts", error)

    def test_correct_context_count_comment_passes(self):
        text = "# Three required contexts live in this file.\n" + WORKFLOW.format(
            events=MERGE_GROUP
        )
        code, error = self.run_gate({"fixture.yml": text}, protection=["Gate one"])
        self.assertEqual(code, 0, error)

    def test_pull_request_paths_bypass_is_rejected(self):
        wf = """\
        name: Bypass
        on:
          pull_request:
            paths:
              - "docs/**"
          merge_group:
            types: [checks_requested]
        jobs:
          gate:
            name: Gate one
            runs-on: ubuntu-latest
            steps:
              - run: "true"
        """
        code, error = self.run_gate({"bypass.yml": wf}, protection=["Gate one"])
        self.assertEqual(code, 1, error)
        self.assertIn("paths", error)

    def test_pull_request_paths_ignore_bypass_is_rejected(self):
        wf = """\
        name: BypassIgnore
        on:
          pull_request:
            paths-ignore:
              - "**.md"
          merge_group:
            types: [checks_requested]
        jobs:
          gate:
            name: Gate one
            runs-on: ubuntu-latest
            steps:
              - run: "true"
        """
        code, error = self.run_gate({"bypass.yml": wf}, protection=["Gate one"])
        self.assertEqual(code, 1, error)
        self.assertIn("paths-ignore", error)

    def test_constant_false_if_is_rejected(self):
        for expr in ("false", "${{ false }}", "${{ 1 == 2 }}", "${{ false && github.ref == 'main' }}"):
            with self.subTest(expr=expr):
                wf = f"""\
                name: ConstFalse
                on:
                  pull_request:
                  merge_group:
                    types: [checks_requested]
                jobs:
                  gate:
                    name: Gate one
                    if: {expr}
                    runs-on: ubuntu-latest
                    steps:
                      - run: "true"
                """
                code, error = self.run_gate({"const_false.yml": wf}, protection=["Gate one"])
                self.assertEqual(code, 1, error)
                self.assertIn("constant-false", error)

    def test_duplicate_job_display_name_is_rejected(self):
        wf = """\
        name: DupName
        on:
          pull_request:
          merge_group:
            types: [checks_requested]
        jobs:
          real_gate:
            name: Gate one
            runs-on: ubuntu-latest
            steps:
              - run: "true"
          dummy_gate:
            name: Gate one
            runs-on: ubuntu-latest
            steps:
              - run: "true"
        """
        code, error = self.run_gate({"dup.yml": wf}, protection=["Gate one"])
        self.assertEqual(code, 1, error)
        self.assertIn("duplicate job display name", error)

    def test_duplicate_job_key_is_rejected(self):
        wf = """\
        name: DupKey
        on:
          pull_request:
          merge_group:
            types: [checks_requested]
        jobs:
          gate:
            name: Gate one
            runs-on: ubuntu-latest
            steps:
              - run: "true"
          gate:
            name: Gate two
            runs-on: ubuntu-latest
            steps:
              - run: "true"
        """
        code, error = self.run_gate({"dup_key.yml": wf}, protection=["Gate one"])
        self.assertEqual(code, 1, error)
        self.assertIn("duplicate job key", error)

    def test_malformed_yaml_is_incomplete(self):
        wf = "on: [pull_request\njobs:\n  gate:\n"
        code, error = self.run_gate({"bad.yml": wf}, protection=["Gate one"])
        self.assertEqual(code, 2, error)
        self.assertIn("YAML parse failure", error)



class TestStandardizedWorkflowConcurrency(unittest.TestCase):
    """Regression coverage for issue #3639 P0 CI concurrency standardization."""

    EXPECTED_GROUP = (
        "${{ github.workflow }}-"
        "${{ github.event_name == 'pull_request' && "
        "format('pr-{0}', github.event.pull_request.number) || "
        "format('{0}-{1}', github.event_name, github.ref) }}"
    )
    EXPECTED_CANCEL = "${{ github.event_name == 'pull_request' }}"
    STANDARDIZED_WORKFLOWS = (
        "abr-forget-cross-owner-model.yml",
        "ai-owner-worker-bootstrap-labels.yml",
        "aid-2026-001-manifest-validation.yml",
        "aid-2026-001-reference-model.yml",
        "base-branch-health.yml",
        "claim-authority-drift.yml",
        "g-applied-reference-model.yml",
        "h-applied-delivery-evidence-conformance.yml",
        "markdown-link-integrity.yml",
        "owner-governance-traceability.yml",
        "protection-fingerprint.yml",
        "publication-protocol-reference-model.yml",
        "required-context-audit.yml",
        "runner-admission-policy.yml",
    )
    EXPECTED_DISPATCH_PR_GROUP = (
        "${{ github.workflow }}-"
        "${{ github.event_name == 'pull_request' && "
        "format('pr-{0}', github.event.pull_request.number) || "
        "(github.event_name == 'workflow_dispatch' && "
        "format('workflow_dispatch-pr-{0}-{1}', inputs.pr, github.ref)) || "
        "format('{0}-{1}', github.event_name, github.ref) }}"
    )

    @staticmethod
    def _eval_standardized(
        workflow: str, event_name: str, pr_number: int | None, ref: str
    ) -> tuple[str, bool]:
        if event_name == "pull_request":
            suffix = f"pr-{pr_number}"
        else:
            suffix = f"{event_name}-{ref}"
        return f"{workflow}-{suffix}", (event_name == "pull_request")

    def _require_3639_concurrency_standardization(self) -> None:
        """Skip only on pre-#3639 trees where none of STANDARDIZED_WORKFLOWS use EXPECTED_GROUP."""
        import yaml

        wf_dir = Path(__file__).resolve().parents[1] / ".github" / "workflows"
        for name in self.STANDARDIZED_WORKFLOWS:
            path = wf_dir / name
            if not path.is_file():
                continue
            doc = yaml.safe_load(path.read_text(encoding="utf-8"))
            conc = doc.get("concurrency") if isinstance(doc, dict) else None
            if isinstance(conc, dict) and conc.get("group") == self.EXPECTED_GROUP:
                return
        self.skipTest(
            "#3639 workflow concurrency standardization has not landed on this base tree yet"
        )

    def test_standardized_workflows_declare_exact_non_colliding_concurrency(self):
        self._require_3639_concurrency_standardization()
        import yaml

        wf_dir = Path(__file__).resolve().parents[1] / ".github" / "workflows"
        for name in self.STANDARDIZED_WORKFLOWS:
            with self.subTest(workflow=name):
                raw = (wf_dir / name).read_text(encoding="utf-8")
                self.assertLess(len(raw.splitlines()), 1000)
                doc = yaml.safe_load(raw)
                conc = doc.get("concurrency")
                self.assertIsInstance(conc, dict)
                self.assertEqual(conc.get("group"), self.EXPECTED_GROUP)
                self.assertEqual(conc.get("cancel-in-progress"), self.EXPECTED_CANCEL)

    def test_no_push_workflow_uses_literal_cancel_in_progress_true(self):
        self._require_3639_concurrency_standardization()
        import yaml

        wf_dir = Path(__file__).resolve().parents[1] / ".github" / "workflows"
        for path in sorted(wf_dir.glob("*.yml")):
            doc = yaml.safe_load(path.read_text(encoding="utf-8"))
            triggers = doc.get("on", doc.get(True))
            has_push = (
                (isinstance(triggers, str) and triggers == "push")
                or (isinstance(triggers, list) and "push" in triggers)
                or (isinstance(triggers, dict) and "push" in triggers)
            )
            if has_push:
                conc = doc.get("concurrency") or {}
                self.assertIsNot(
                    conc.get("cancel-in-progress"),
                    True,
                    f"{path.name} must not set literal cancel-in-progress: true on push",
                )

    def test_required_context_execution_workflow_dispatch_scopes_by_pr_input(self):
        self._require_3639_concurrency_standardization()
        import yaml

        wf_path = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "required-context-execution.yml"
        doc = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        conc = doc.get("concurrency")
        self.assertIsInstance(conc, dict)
        self.assertEqual(conc.get("group"), self.EXPECTED_DISPATCH_PR_GROUP)
        self.assertEqual(conc.get("cancel-in-progress"), self.EXPECTED_CANCEL)

    def test_pr_supersedes_while_non_pr_shares_branch_group_without_cancelling(self):
        g_pr1_a, c_pr1_a = self._eval_standardized("WF", "pull_request", 42, "refs/pull/42/merge")
        g_pr1_b, c_pr1_b = self._eval_standardized("WF", "pull_request", 42, "refs/pull/42/merge")
        g_pr2, c_pr2 = self._eval_standardized("WF", "pull_request", 43, "refs/pull/43/merge")
        self.assertEqual(g_pr1_a, g_pr1_b)
        self.assertTrue(c_pr1_a and c_pr1_b and c_pr2)
        self.assertNotEqual(g_pr1_a, g_pr2)

        # Repeated pushes to the same protected/release branch share a concurrency group
        # so they queue cleanly without cancelling the active run.
        g_push_rel_1, c_push_rel_1 = self._eval_standardized("WF", "push", None, "refs/heads/release/2026-12-10")
        g_push_rel_2, c_push_rel_2 = self._eval_standardized("WF", "push", None, "refs/heads/release/2026-12-10")
        g_push_main_1, c_push_main_1 = self._eval_standardized("WF", "push", None, "refs/heads/main")
        g_push_main_2, c_push_main_2 = self._eval_standardized("WF", "push", None, "refs/heads/main")
        self.assertEqual(g_push_rel_1, g_push_rel_2)
        self.assertEqual(g_push_main_1, g_push_main_2)
        self.assertNotEqual(g_push_rel_1, g_push_main_1)

        # Repeated workflow_dispatch / schedule on the same ref share their event+ref group.
        g_disp_1, c_disp_1 = self._eval_standardized("WF", "workflow_dispatch", None, "refs/heads/main")
        g_disp_2, c_disp_2 = self._eval_standardized("WF", "workflow_dispatch", None, "refs/heads/main")
        g_sched_1, c_sched_1 = self._eval_standardized("WF", "schedule", None, "refs/heads/main")
        g_sched_2, c_sched_2 = self._eval_standardized("WF", "schedule", None, "refs/heads/main")
        self.assertEqual(g_disp_1, g_disp_2)
        self.assertEqual(g_sched_1, g_sched_2)
        self.assertEqual(len({g_push_main_1, g_disp_1, g_sched_1}), 3)

        # Distinct merge_group entries carry unique readonly-queue refs and never collide with PRs.
        g_mg_1, c_mg_1 = self._eval_standardized("WF", "merge_group", None, "refs/heads/gh-readonly-queue/main/pr-42-aaaa")
        g_mg_2, c_mg_2 = self._eval_standardized("WF", "merge_group", None, "refs/heads/gh-readonly-queue/main/pr-43-bbbb")
        self.assertNotEqual(g_mg_1, g_mg_2)
        self.assertNotIn(g_pr1_a, {g_mg_1, g_mg_2, g_push_main_1, g_disp_1, g_sched_1})

        non_pr_cancels = [
            c_push_rel_1, c_push_rel_2, c_push_main_1, c_push_main_2,
            c_disp_1, c_disp_2, c_sched_1, c_sched_2, c_mg_1, c_mg_2,
        ]
        self.assertTrue(all(cancel is False for cancel in non_pr_cancels))

    def test_concurrency_state_machine_distinguishes_running_protection_from_pending_replacement(self):
        """Model GitHub Actions concurrency semantics (max 1 running + 1 pending per group).

        - cancel-in-progress=True (pull_request): cancels both running and pending runs.
        - cancel-in-progress=False (non-PR): preserves the active running run and applies
          intentional latest-pending-wins (replaces an existing pending run so the branch
          converges to the latest tip without unbounded runner queue growth).
        """

        def simulate(dispatches: list[tuple[str, str, int | None, str]]) -> dict[str, dict[str, list[str] | str | None]]:
            groups: dict[str, dict[str, list[str] | str | None]] = {}
            for run_label, event_name, pr_num, ref in dispatches:
                group, cancel_in_progress = self._eval_standardized("WF", event_name, pr_num, ref)
                state = groups.setdefault(group, {"running": None, "pending": None, "cancelled": []})
                if state["running"] is None:
                    state["running"] = run_label
                elif cancel_in_progress:
                    state["cancelled"].append(state["running"])
                    if state["pending"] is not None:
                        state["cancelled"].append(state["pending"])
                        state["pending"] = None
                    state["running"] = run_label
                else:
                    if state["pending"] is not None:
                        state["cancelled"].append(state["pending"])
                    state["pending"] = run_label
            return groups

        # 1. pull_request: newer commit cancels in-progress run immediately.
        pr_state = simulate([
            ("pr-A", "pull_request", 42, "refs/pull/42/merge"),
            ("pr-B", "pull_request", 42, "refs/pull/42/merge"),
        ])["WF-pr-42"]
        self.assertEqual(pr_state["running"], "pr-B")
        self.assertIsNone(pr_state["pending"])
        self.assertEqual(pr_state["cancelled"], ["pr-A"])

        # 2. push to protected/release branch: running run A is protected; pending B is replaced by C.
        push_state = simulate([
            ("push-A", "push", None, "refs/heads/release/2026-12-10"),
            ("push-B", "push", None, "refs/heads/release/2026-12-10"),
            ("push-C", "push", None, "refs/heads/release/2026-12-10"),
        ])["WF-push-refs/heads/release/2026-12-10"]
        self.assertEqual(push_state["running"], "push-A")
        self.assertEqual(push_state["pending"], "push-C")
        self.assertEqual(push_state["cancelled"], ["push-B"])

        # 3. merge_group: distinct readonly-queue refs isolate each queue entry with zero cancellation.
        mg_states = simulate([
            ("mg-1", "merge_group", None, "refs/heads/gh-readonly-queue/main/pr-42-aaaa"),
            ("mg-2", "merge_group", None, "refs/heads/gh-readonly-queue/main/pr-43-bbbb"),
        ])
        self.assertEqual(len(mg_states), 2)
        for st in mg_states.values():
            self.assertEqual(st["cancelled"], [])

    def test_is_constant_false_if_detects_spaced_negation_and_inequality(self) -> None:
        from check_required_contexts_merge_group import is_constant_false_if
        for expr in (
            "${{ ! true }}",
            "${{ !   true }}",
            "${{ !(true) }}",
            "${{ ! ( true ) }}",
            "${{ 1 != 1 }}",
            "${{ 'a' != 'a' }}",
            '${{ "x" != "x" }}',
            "${{ true != true }}",
            "${{ 'a' == 'b' }}",
        ):
            self.assertTrue(is_constant_false_if(expr), f"expected constant-false: {expr}")
        for expr in (
            "${{ ! false }}",
            "${{ 1 != 2 }}",
            "${{ 'a' != 'b' }}",
            "${{ github.event_name != 'schedule' }}",
        ):
            self.assertFalse(is_constant_false_if(expr), f"unexpected constant-false: {expr}")

    def test_is_constant_false_if_boolean_constant_folding(self) -> None:
        from check_required_contexts_merge_group import is_constant_false_if

        for expr in (
            "${{ true && false }}",
            "${{ false && true }}",
            "${{ (false) }}",
            "${{ (true && false) }}",
            "${{ ((true) && !(true)) }}",
            "${{ !(true) }}",
            "${{ !(!false) }}",
            "${{ false || false }}",
            "${{ (false || (true && false)) }}",
            "${{ github.event_name == 'push' && false }}",
            "${{ (true && github.event_name == 'push') && (1 == 2) }}",
            "${{ !('a' == 'a') }}",
            "${{ '' || 0 || null }}",
            "true && false",
            "(false)",
        ):
            self.assertTrue(is_constant_false_if(expr), f"expected constant-false: {expr}")

        for expr in (
            "${{ true && true }}",
            "${{ false || true }}",
            "${{ !(false) }}",
            "${{ !(!true) }}",
            "${{ (true) }}",
            "${{ github.event_name == 'push' }}",
            "${{ github.event_name == 'push' && true }}",
            "${{ false || github.event_name == 'push' }}",
            "${{ !contains(github.event.pull_request.labels.*.name, 'skip') }}",
            "${{ success() && vars.ENABLE_GATE != '0' }}",
            "${{ needs.setup.outputs.run == 'true' }}",
            "",
            "${{ }}",
        ):
            self.assertFalse(is_constant_false_if(expr), f"unexpected constant-false: {expr}")

    def test_release_branch_protection_is_verified_and_fails_closed(self) -> None:
        wf = WORKFLOW.format(events=MERGE_GROUP)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "14-ai-development").mkdir()
            (root / "14-ai-development/PR-GOVERNANCE-001.md").write_text(DOC, encoding="utf-8")
            (root / ".github/workflows").mkdir(parents=True)
            (root / ".github/workflows/fixture.yml").write_text(textwrap.dedent(wf), encoding="utf-8")

            def fake_fetch(branch: str = "main", **_kw: object) -> list[str]:
                if branch == "main":
                    return ["Gate one"]
                if branch == "release/2026-12-13":
                    return ["Gate one", "Gate two"]
                raise RuntimeError(f"unexpected branch {branch}")

            with mock.patch.object(gate, "fetch_protected_contexts", side_effect=fake_fetch):
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    code = gate.main(root, branches=["main", "release/2026-12-13"])
                self.assertEqual(code, 0, err.getvalue())

            def fake_fetch_fail(branch: str = "main", **_kw: object) -> list[str]:
                if branch == "main":
                    return ["Gate one"]
                raise RuntimeError("release branch protection unreadable")

            with mock.patch.object(gate, "fetch_protected_contexts", side_effect=fake_fetch_fail):
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    code = gate.main(root, branches=["main", "release/2026-12-13"])
                self.assertEqual(code, 2, err.getvalue())
                self.assertIn("release/2026-12-13", err.getvalue())


    def test_fromjson_and_merge_group_event_context_if_fail_closed(self) -> None:
        from check_required_contexts_merge_group import is_constant_false_if, is_merge_group_unsafe_if

        for expr in (
            "${{ fromJSON('false') }}",
            "${{ fromJSON('0') }}",
            "${{ fromJSON('null') }}",
            "${{ !fromJSON('true') }}",
        ):
            self.assertTrue(is_constant_false_if(expr), f"expected constant-false: {expr}")
            self.assertTrue(is_merge_group_unsafe_if(expr), f"expected merge_group-unsafe: {expr}")

        self.assertFalse(is_constant_false_if("${{ fromJSON('true') }}"))
        self.assertFalse(is_merge_group_unsafe_if("${{ fromJSON('true') }}"))
        self.assertFalse(
            is_merge_group_unsafe_if("${{ github.event_name == 'pull_request' || github.event_name == 'merge_group' }}")
        )
        self.assertTrue(is_merge_group_unsafe_if("${{ github.event_name == 'pull_request' }}"))
        self.assertTrue(is_merge_group_unsafe_if("${{ needs.setup.outputs.run == 'true' }}"))

        for bad_if in (
            "${{ github.event_name == 'pull_request' }}",
            "${{ fromJSON('false') }}",
            "${{ needs.setup.outputs.run == 'true' }}",
        ):
            wf = f"""
                name: Fixture
                on:
                  pull_request:
                  merge_group:
                    types: [checks_requested]
                jobs:
                  gate:
                    name: Gate one
                    if: {bad_if}
                    runs-on: ubuntu-latest
                    steps:
                      - run: echo ok
            """
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "14-ai-development").mkdir()
                (root / "14-ai-development/PR-GOVERNANCE-001.md").write_text(DOC, encoding="utf-8")
                (root / ".github/workflows").mkdir(parents=True)
                (root / ".github/workflows/fixture.yml").write_text(textwrap.dedent(wf), encoding="utf-8")
                rc = gate.main(root=root, protection=["Gate one"])
                self.assertEqual(rc, 1, f"expected fail-closed rc=1 for if: {bad_if}")

        good_wf = """
            name: Fixture
            on:
              pull_request:
              merge_group:
                types: [checks_requested]
            jobs:
              gate:
                name: Gate one
                if: ${{ github.event_name == 'pull_request' || github.event_name == 'merge_group' }}
                runs-on: ubuntu-latest
                steps:
                  - run: echo ok
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "14-ai-development").mkdir()
            (root / "14-ai-development/PR-GOVERNANCE-001.md").write_text(DOC, encoding="utf-8")
            (root / ".github/workflows").mkdir(parents=True)
            (root / ".github/workflows/fixture.yml").write_text(textwrap.dedent(good_wf), encoding="utf-8")
            self.assertEqual(gate.main(root=root, protection=["Gate one"]), 0)

    def test_release_branch_filters_enforced_for_merge_group_and_pr(self) -> None:
        import check_required_contexts_merge_group as checker
        wf_main_only = """
name: PR Gate
on:
  pull_request:
    branches: [main, 'release/**']
  merge_group:
    types: [checks_requested]
    branches: [main]
jobs:
  gate:
    name: GOV-DOC-001 structural checks
    runs-on: ubuntu-latest
    steps: []
"""
        ast_main_only = checker.parse_workflow_ast(wf_main_only)
        self.assertEqual(checker.trigger_branch_bypasses(ast_main_only, "main"), [])
        self.assertEqual(
            checker.trigger_branch_bypasses(ast_main_only, "release/2026-12-14"),
            ["merge_group"],
        )

        wf_release_ignored = """
name: PR Gate
on:
  pull_request:
    branches-ignore: ['release/**']
  merge_group:
    types: [checks_requested]
jobs:
  gate:
    name: GOV-DOC-001 structural checks
    runs-on: ubuntu-latest
    steps: []
"""
        ast_ignored = checker.parse_workflow_ast(wf_release_ignored)
        self.assertEqual(
            checker.trigger_branch_bypasses(ast_ignored, "release/2026-12-14"),
            ["pull_request"],
        )
        self.assertEqual(checker.trigger_branch_bypasses(ast_ignored, "main"), [])

        wf_release_ok = """
name: PR Gate
on:
  pull_request:
    branches: [main, 'release/**']
  merge_group:
    types: [checks_requested]
jobs:
  gate:
    name: GOV-DOC-001 structural checks
    runs-on: ubuntu-latest
    steps: []
"""
        ast_ok = checker.parse_workflow_ast(wf_release_ok)
        self.assertEqual(
            checker.trigger_branch_bypasses(ast_ok, "release/2026-12-14"),
            [],
        )

    def test_status_functions_always_and_not_cancelled_are_merge_group_safe(self) -> None:
        from check_required_contexts_merge_group import (
            is_constant_false_if,
            is_merge_group_unsafe_if,
        )

        # always() and !cancelled() are provably true on a normal merge_group run.
        self.assertFalse(is_constant_false_if("${{ !cancelled() }}"))
        self.assertFalse(is_merge_group_unsafe_if("${{ !cancelled() }}"))
        self.assertFalse(is_constant_false_if("${{ always() }}"))
        self.assertFalse(is_merge_group_unsafe_if("${{ always() }}"))
        self.assertFalse(
            is_merge_group_unsafe_if(
                "${{ !cancelled() && (github.event_name == 'pull_request' || github.event_name == 'merge_group') }}"
            )
        )

        # Negated always() is constant-false; bare cancelled() or PR-only/unprovable guards stay fail-closed.
        self.assertTrue(is_constant_false_if("${{ !always() }}"))
        self.assertTrue(is_merge_group_unsafe_if("${{ !always() }}"))
        self.assertFalse(is_constant_false_if("${{ cancelled() }}"))
        self.assertTrue(is_merge_group_unsafe_if("${{ cancelled() }}"))
        self.assertTrue(
            is_merge_group_unsafe_if("${{ !cancelled() && github.event_name == 'pull_request' }}")
        )
        self.assertTrue(
            is_merge_group_unsafe_if("${{ !cancelled() && needs.setup.outputs.run == 'true' }}")
        )

if __name__ == "__main__":
    unittest.main()
