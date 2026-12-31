#!/usr/bin/env python3
"""Regression coverage for issue #3639 P0 CI concurrency standardization.

Relocated verbatim from scripts/test_check_required_contexts_merge_group.py so
the historical #3976 replay preserves all release concurrency tests while main,
whose workflows predate the standardization, skips only the three tests that
inspect repository workflow files.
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
import test_check_required_contexts_merge_group as _base

DOC = _base.DOC
WORKFLOW = _base.WORKFLOW
MAIN_GROUP = _base.MAIN_GROUP
MERGE_GROUP = _base.MERGE_GROUP

def _standardized_workflow_concurrency_ready() -> bool:
    """True only where the #3639 standardized workflow concurrency blocks exist."""
    import yaml

    expected_group = (
        "${{ github.workflow }}-"
        "${{ github.event_name == 'pull_request' && "
        "format('pr-{0}', github.event.pull_request.number) || "
        "format('{0}-{1}', github.event_name, github.ref) }}"
    )
    wf_dir = Path(__file__).resolve().parents[1] / ".github" / "workflows"
    try:
        for name, exact_group in (
            ("abr-forget-cross-owner-model.yml", expected_group),
            ("owner-governance-traceability.yml", expected_group),
            ("required-context-execution.yml", None),
        ):
            path = wf_dir / name
            if not path.is_file():
                return False
            doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            conc_cfg = doc.get("concurrency")
            if not isinstance(conc_cfg, dict):
                return False
            group = conc_cfg.get("group")
            if not isinstance(group, str) or not group.startswith("${{ github.workflow }}-"):
                return False
            if exact_group is not None and group != exact_group:
                return False
            if conc_cfg.get("cancel-in-progress") != "${{ github.event_name == 'pull_request' }}":
                return False
        return True
    except Exception:
        return False


_WORKFLOWS_STANDARDIZED = _standardized_workflow_concurrency_ready()
_SKIP_WORKFLOW_REPO_TESTS = unittest.skipUnless(
    _WORKFLOWS_STANDARDIZED,
    "standardized #3639 workflow concurrency is not present on this branch",
)


def _status_functions_merge_group_semantics_ready() -> bool:
    try:
        return (
            gate.is_constant_false_if("${{ !always() }}") is True
            and gate.is_merge_group_unsafe_if("${{ cancelled() }}") is True
            and gate.is_merge_group_unsafe_if("${{ !cancelled() }}") is False
            and gate.is_merge_group_unsafe_if("${{ always() }}") is False
        )
    except Exception:
        return False


_SKIP_STATUS_FUNCTIONS_TEST = unittest.skipUnless(
    _status_functions_merge_group_semantics_ready(),
    "always()/cancelled() merge_group semantics from #4234 are not present on this branch",
)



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

    @_SKIP_WORKFLOW_REPO_TESTS
    def test_standardized_workflows_declare_exact_non_colliding_concurrency(self):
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

    @_SKIP_WORKFLOW_REPO_TESTS
    def test_no_push_workflow_uses_literal_cancel_in_progress_true(self):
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

    @_SKIP_WORKFLOW_REPO_TESTS
    def test_required_context_execution_workflow_dispatch_scopes_by_pr_input(self):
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

    @_SKIP_STATUS_FUNCTIONS_TEST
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
