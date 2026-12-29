#!/usr/bin/env python3
"""Unit and adversarial regression tests for scripts/ci/check_clean_merge_base_skip.py."""

from __future__ import annotations

import io
import json
import os
import re
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts" / "ci"))
import check_clean_merge_base_skip as fp  # noqa: E402

BASE_REF = "release/2026-12-14"
TEST_REPO = "oahcom/AiMemoryBrainArchitecture"
PR_NUM = 4162
SUITE_ID = 132857276262


def _git(cwd: Path, *args: str) -> str:
    res = subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True, check=True)
    return res.stdout.strip()


def _commit_file(cwd: Path, rel: str, content: str, msg: str) -> str:
    target = cwd / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    _git(cwd, "add", rel)
    _git(cwd, "commit", "-q", "-m", msg)
    return _git(cwd, "rev-parse", "HEAD")


def _pr_entry(number: int = PR_NUM, base_ref: str = BASE_REF) -> dict:
    return {"number": number, "base": {"ref": base_ref}}


def _complete_jobs(*, fast_pass: bool = False, skip_edited_guards: bool = False) -> list[dict[str, object]]:
    if fast_pass:
        gov_steps = [{"name": "Fast-pass audit log", "conclusion": "success"}]
        reach_steps = [
            {"name": "Fast-pass audit log", "conclusion": "success"},
            {"name": "Aggregate Test reachability verdict (hard-gate vs advisory)", "conclusion": "success"},
        ]
    elif skip_edited_guards:
        gov_steps = [
            {"name": "Fast-pass audit log", "conclusion": "skipped"},
            {"name": "Checkout repository", "conclusion": "success"},
            {"name": "GOV-DOC-001 structural checks and Check Run binding", "conclusion": "success"},
            {"name": "G1 APR-v2 DSSE Anti-Tamper Gate", "conclusion": "success"},
            {"name": "Segments 4, 5, 6 (parallel) - Repository hygiene, Work Item manifest schema, GOV-DOC-002", "conclusion": "success"},
            {"name": "Segment 7 - pure-arch-guard", "conclusion": "skipped"},
            {"name": "Segment 8 - work-item-id-claim", "conclusion": "skipped"},
            {"name": "Conditional - CM18-03 contract checks", "conclusion": "skipped"},
            {"name": "Conditional - Protection change records", "conclusion": "skipped"},
            {"name": "Required - actionlint", "conclusion": "success"},
            {"name": "Required - zizmor", "conclusion": "success"},
            {"name": "Aggregate GOV-DOC-001 structural checks verdict (hard-gate vs advisory)", "conclusion": "success"},
        ]
        reach_steps = [
            {"name": "Fast-pass audit log", "conclusion": "skipped"},
            {"name": "Checkout PR head with full history", "conclusion": "success"},
            {"name": "Check test reachability", "conclusion": "success"},
            {"name": "PR Base Release Guard (enforce-release-base)", "conclusion": "skipped"},
            {"name": "Release PR Owner Gate", "conclusion": "success"},
            {"name": "Aggregate Test reachability verdict (hard-gate vs advisory)", "conclusion": "success"},
        ]
    else:
        gov_steps = [
            {"name": "Fast-pass audit log", "conclusion": "skipped"},
            {"name": "Checkout repository", "conclusion": "success"},
            {"name": "GOV-DOC-001 structural checks and Check Run binding", "conclusion": "success"},
            {"name": "G1 APR-v2 DSSE Anti-Tamper Gate", "conclusion": "success"},
            {"name": "Segments 4, 5, 6 (parallel) - Repository hygiene, Work Item manifest schema, GOV-DOC-002", "conclusion": "success"},
            {"name": "Segment 7 - pure-arch-guard", "conclusion": "success"},
            {"name": "Segment 8 - work-item-id-claim", "conclusion": "success"},
            {"name": "Conditional - CM18-03 contract checks", "conclusion": "success"},
            {"name": "Conditional - Protection change records", "conclusion": "success"},
            {"name": "Required - actionlint", "conclusion": "success"},
            {"name": "Required - zizmor", "conclusion": "success"},
            {"name": "Aggregate GOV-DOC-001 structural checks verdict (hard-gate vs advisory)", "conclusion": "success"},
        ]
        reach_steps = [
            {"name": "Fast-pass audit log", "conclusion": "skipped"},
            {"name": "Checkout PR head with full history", "conclusion": "success"},
            {"name": "Check test reachability", "conclusion": "success"},
            {"name": "PR Base Release Guard (enforce-release-base)", "conclusion": "success"},
            {"name": "Release PR Owner Gate", "conclusion": "success"},
            {"name": "Aggregate Test reachability verdict (hard-gate vs advisory)", "conclusion": "success"},
        ]
    bmcp_steps = (
        [{"name": "Fast-pass audit log", "conclusion": "success"}]
        if fast_pass
        else [{"name": name, "conclusion": "success"} for name in fp._BMCP_FULL_STEPS]
    )
    jobs = [
        {"name": "GOV-DOC-001 structural checks", "status": "completed", "conclusion": "success", "steps": gov_steps},
        {"name": "BMCP conformance suite (hard gate)", "status": "completed", "conclusion": "success", "steps": bmcp_steps},
        {"name": "Test reachability", "status": "completed", "conclusion": "success", "steps": reach_steps},
    ]
    # GET /actions/runs/{run_id}/jobs returns status/conclusion on each step.
    # Model those documented REST fields in every success fixture.
    for job in jobs:
        for step in job["steps"]:
            step.setdefault("status", "completed")
    return jobs


def _green_runs(
    start_id: int = 100, *, pr_number: int = PR_NUM, base_ref: str = BASE_REF, suite_id: int = SUITE_ID
) -> list[dict]:
    return [
        {
            "id": start_id + idx,
            "name": name,
            "status": "completed",
            "conclusion": "success",
            "app": {"id": fp.GITHUB_ACTIONS_APP_ID, "slug": "github-actions"},
            "check_suite": {"id": suite_id},
            "pull_requests": [_pr_entry(pr_number, base_ref)],
        }
        for idx, name in enumerate(fp.REQUIRED_CHECKS)
    ]


class FakeResponse:
    def __init__(self, payload: object) -> None:
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._raw

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


class CleanMergeBaseSkipTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        _git(self.repo, "init", "-q", "-b", BASE_REF)
        _git(self.repo, "config", "user.name", "Test Bot")
        _git(self.repo, "config", "user.email", "test@example.com")
        self.base0 = _commit_file(self.repo, "docs/base.md", "base v0\n", "base0")
        _git(self.repo, "checkout", "-q", "-b", "feat/pr")
        self.pr1 = _commit_file(self.repo, "docs/pr.md", "pr work\n", "pr1")
        _git(self.repo, "checkout", "-q", BASE_REF)
        self.base1 = _commit_file(self.repo, "docs/other.md", "other change\n", "base1")
        _git(self.repo, "update-ref", f"refs/remotes/origin/{BASE_REF}", self.base1)
        _git(self.repo, "checkout", "-q", "feat/pr")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _merge_base_cleanly(self, branch: str = BASE_REF) -> str:
        _git(self.repo, "merge", "-q", "--no-ff", branch, "-m", f"merge {branch}")
        return _git(self.repo, "rev-parse", "HEAD")

    def _eval(self, head_sha: str, **overrides) -> fp.FastPassDecision:
        kwargs = {
            "event_name": "pull_request",
            "event_action": "synchronize",
            "base_ref": BASE_REF,
            "head_sha": head_sha,
            "before_sha": self.pr1,
            "pr_number": PR_NUM,
            "repo": TEST_REPO,
            "token": "tok",
            "cwd": str(self.repo),
            "check_runs_fetcher": lambda repo, sha, tok, api_url="": _green_runs(),
            "suite_ids_fetcher": lambda repo, sha, tok, api_url="": frozenset({SUITE_ID}),
        }
        kwargs.update(overrides)
        return fp.evaluate_clean_merge_base(**kwargs)

    def test_clean_merge_base_fast_passes(self) -> None:
        merge_sha = self._merge_base_cleanly()
        dec = self._eval(merge_sha)
        self.assertTrue(dec.fast_pass, dec.reason)
        self.assertEqual(dec.p1, self.pr1)
        self.assertEqual(dec.p2, self.base1)
        self.assertEqual(dec.tree_sha, _git(self.repo, "rev-parse", f"{merge_sha}^{{tree}}"))

    def test_main_base_ref_and_non_synchronize_rejected(self) -> None:
        _git(self.repo, "update-ref", "refs/remotes/origin/main", self.base1)
        merge_sha = self._merge_base_cleanly()
        self.assertFalse(self._eval(merge_sha, base_ref="main").fast_pass)
        _git(self.repo, "update-ref", "refs/remotes/origin/hotfix/2026-12-18", self.base1)
        dec_hotfix_base = self._eval(merge_sha, base_ref="hotfix/2026-12-18")
        self.assertFalse(dec_hotfix_base.fast_pass)
        self.assertIn("hotfix/", dec_hotfix_base.reason)
        dec_hotfix_head = self._eval(merge_sha, head_ref="hotfix/2026-12-18")
        self.assertFalse(dec_hotfix_head.fast_pass)
        self.assertIn("hotfix/", dec_hotfix_head.reason)
        for ev, act in (("pull_request", "opened"), ("pull_request", "reopened"), ("push", ""), ("merge_group", "checks_requested")):
            with self.subTest(ev=ev, act=act):
                self.assertFalse(self._eval(merge_sha, event_name=ev, event_action=act).fast_pass)

    def test_before_sha_mismatch_missing_or_p1_ancestor_of_base_rejected(self) -> None:
        merge_sha = self._merge_base_cleanly()
        dec_mismatch = self._eval(merge_sha, before_sha=self.base0)
        self.assertFalse(dec_mismatch.fast_pass)
        self.assertIn("does not match event.before", dec_mismatch.reason)

        dec_missing = self._eval(merge_sha, before_sha="")
        self.assertFalse(dec_missing.fast_pass)
        self.assertIn("invalid head_sha or before_sha", dec_missing.reason)

        # p1 already an ancestor of origin/<base_ref> must be rejected
        _git(self.repo, "checkout", "-q", "-B", "empty-pr", self.base0)
        empty_merge = self._merge_base_cleanly()
        dec_anc = self._eval(empty_merge, before_sha=self.base0)
        self.assertFalse(dec_anc.fast_pass)
        self.assertIn("already an ancestor", dec_anc.reason)

    def test_non_two_parent_evil_conflict_and_rogue_p2_rejected(self) -> None:
        self.assertFalse(self._eval(self.pr1).fast_pass)

        # 3-parent octopus merge
        _git(self.repo, "checkout", "-q", "-b", "side", self.base0)
        _commit_file(self.repo, "docs/side.md", "side\n", "side")
        _git(self.repo, "checkout", "-q", "feat/pr")
        _git(self.repo, "merge", "-q", BASE_REF, "side", "-m", "octopus")
        self.assertFalse(self._eval(_git(self.repo, "rev-parse", "HEAD")).fast_pass)

        # Evil merge
        _git(self.repo, "checkout", "-q", "-B", "evil", self.pr1)
        _git(self.repo, "merge", "-q", "--no-commit", "--no-ff", BASE_REF)
        (self.repo / "docs/pr.md").write_text("sneaky\n", encoding="utf-8")
        _git(self.repo, "add", "docs/pr.md")
        _git(self.repo, "commit", "-q", "-m", "evil")
        dec_evil = self._eval(_git(self.repo, "rev-parse", "HEAD"))
        self.assertFalse(dec_evil.fast_pass)
        self.assertIn("differs from clean merge-tree", dec_evil.reason)

        # Rogue p2 not in origin/<base_ref>
        _git(self.repo, "checkout", "-q", "-B", "rogue-pr", self.pr1)
        dec_rogue = self._eval(self._merge_base_cleanly("side"))
        self.assertFalse(dec_rogue.fast_pass)
        self.assertIn("not an ancestor of origin/", dec_rogue.reason)

        # Conflict merge resolved manually
        _git(self.repo, "checkout", "-q", BASE_REF)
        base_conf = _commit_file(self.repo, "docs/base.md", "base version\n", "base conflict")
        _git(self.repo, "update-ref", f"refs/remotes/origin/{BASE_REF}", base_conf)
        _git(self.repo, "checkout", "-q", "-B", "conf-pr", self.pr1)
        p1_conf = _commit_file(self.repo, "docs/base.md", "pr version\n", "pr conflict")
        res = subprocess.run(["git", "merge", BASE_REF], cwd=self.repo, capture_output=True, text=True)
        self.assertNotEqual(res.returncode, 0)
        (self.repo / "docs/base.md").write_text("resolved\n", encoding="utf-8")
        _git(self.repo, "add", "docs/base.md")
        _git(self.repo, "commit", "-q", "-m", "resolved")
        dec_conf = self._eval(_git(self.repo, "rev-parse", "HEAD"), before_sha=p1_conf)
        self.assertFalse(dec_conf.fast_pass)
        self.assertIn("conflicts", dec_conf.reason)

    def test_promoted_gov_checks_are_not_continue_on_error_masked(self) -> None:
        import yaml

        wf_path = Path(__file__).resolve().parents[2] / ".github/workflows/pr-gate.yml"
        wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        steps = {step.get("id"): step for step in wf["jobs"]["gov-doc-001"]["steps"]}
        required_ids = (
            "apr_dsse_gate", "seg_gov_doc_001", "seg_repository_hygiene",
            "seg_pure_arch_guard", "seg_work_item_id_claim",
            "seg_cm18_03_contract", "seg_protection_change_records",
            "actionlint", "zizmor",
        )
        for step_id in required_ids:
            with self.subTest(step_id=step_id):
                self.assertIn(step_id, steps)
                self.assertIsNot(steps[step_id].get("continue-on-error"), True)
        verdict_script = (Path(__file__).resolve().parents[2] / "scripts/ci/aggregate_gov_doc_001_verdict.sh").read_text(encoding="utf-8")
        self.assertIn("Repository hygiene=${OUT_REPO_HYGIENE:-}", verdict_script)
        self.assertIn("Work Item manifest schema=${OUT_MANIFEST_SCHEMA:-}", verdict_script)

    def test_parent1_pr_gate_rejects_missing_new_hard_gate_steps_and_failed_conclusions(self) -> None:
        complete = _complete_jobs()
        gov = complete[0]
        for required_name in (
            "G1 APR-v2 DSSE Anti-Tamper Gate",
            "Segments 4, 5, 6 (parallel) - Repository hygiene, Work Item manifest schema, GOV-DOC-002",
            "Required - actionlint",
            "Required - zizmor",
            "Aggregate GOV-DOC-001 structural checks verdict (hard-gate vs advisory)",
        ):
            with self.subTest(missing=required_name):
                mutated = [dict(job) for job in complete]
                mutated[0] = {**gov, "steps": [step for step in gov["steps"] if step["name"] != required_name]}
                self.assertFalse(fp._is_complete_pr_gate_run(mutated))
        for failed_name in (
            "G1 APR-v2 DSSE Anti-Tamper Gate",
            "Segments 4, 5, 6 (parallel) - Repository hygiene, Work Item manifest schema, GOV-DOC-002",
            "Required - actionlint",
            "Required - zizmor",
            "Aggregate GOV-DOC-001 structural checks verdict (hard-gate vs advisory)",
        ):
            with self.subTest(failed=failed_name):
                mutated = [dict(job) for job in complete]
                steps = [dict(step) for step in gov["steps"]]
                next(step for step in steps if step["name"] == failed_name)["conclusion"] = "failure"
                mutated[0] = {**gov, "steps": steps}
                self.assertFalse(fp._is_complete_pr_gate_run(mutated))
    def test_rest_step_status_and_conclusion_are_authoritative(self) -> None:
        complete = _complete_jobs()
        gov = dict(complete[0])

        # Real REST shape: conclusion=success and status=completed, with no
        # undocumented outcome property. A successful conclusion is accepted;
        # the workflow contract test separately proves required steps cannot
        # opt into continue-on-error masking.
        self.assertTrue(fp._is_complete_pr_gate_run(complete))

        for field, value in (("status", "in_progress"), ("status", None), ("conclusion", None), ("conclusion", "failure")):
            with self.subTest(field=field, value=value):
                mutated = [dict(job) for job in complete]
                steps = [dict(step) for step in gov["steps"]]
                target = next(step for step in steps if step["name"] == "Required - actionlint")
                if value is None:
                    target.pop(field, None)
                else:
                    target[field] = value
                mutated[0] = {**gov, "steps": steps}
                self.assertFalse(fp._is_complete_pr_gate_run(mutated))

        # Optional outcome is checked defensively if supplied by a non-REST
        # caller, but it is not part of the realistic REST fixture above.
        defensive = [dict(job) for job in complete]
        defensive_steps = [dict(step) for step in gov["steps"]]
        next(step for step in defensive_steps if step["name"] == "Required - actionlint")["outcome"] = "failure"
        defensive[0] = {**gov, "steps": defensive_steps}
        self.assertFalse(fp._is_complete_pr_gate_run(defensive))

    def test_parent1_bmcp_requires_full_steps_or_fast_pass_audit_log(self) -> None:
        for label, bmcp_steps in (
            ("empty", []),
            ("skipped", [{"name": name, "conclusion": "skipped"} for name in fp._BMCP_FULL_STEPS]),
            (
                "incomplete",
                [
                    {
                        "name": name,
                        "status": "in_progress" if name == fp._BMCP_FULL_STEPS[1] else "completed",
                        "conclusion": "success",
                    }
                    for name in fp._BMCP_FULL_STEPS
                ],
            ),
        ):
            with self.subTest(bmcp_steps=label):
                complete = _complete_jobs(fast_pass=True)
                bmcp = dict(complete[1])
                bmcp["steps"] = bmcp_steps
                complete[1] = bmcp
                self.assertFalse(fp._is_complete_pr_gate_run(complete))

    def test_parent1_missing_release_owner_gate_disables_fast_pass(self) -> None:
        complete = _complete_jobs()
        reach = dict(complete[2])
        reach["steps"] = [
            step for step in reach["steps"] if step["name"] != "Release PR Owner Gate"
        ]
        complete[2] = reach
        self.assertFalse(fp._is_complete_pr_gate_run(complete))

    def test_parent1_bmcp_requires_fast_pass_audit_log_in_rest_payload(self) -> None:
        complete = _complete_jobs(fast_pass=True)
        bmcp = dict(complete[1])
        bmcp["steps"] = [{
            "name": "BMCP conformance checks",
            "status": "completed",
            "conclusion": "success",
        }]
        # REST conclusion=success is all the endpoint can prove. Hard-required
        # steps are protected from masking by the workflow contract test.
        complete[1] = bmcp
        self.assertFalse(fp._is_complete_pr_gate_run(complete))

    def test_parent1_fast_pass_requires_test_reachability_verdict_aggregation(self) -> None:
        complete = _complete_jobs(fast_pass=True)
        reach = dict(complete[2])
        reach["steps"] = [
            step for step in reach["steps"]
            if step["name"] != "Aggregate Test reachability verdict (hard-gate vs advisory)"
        ]
        complete[2] = reach
        self.assertFalse(fp._is_complete_pr_gate_run(complete))

    def test_parent1_checks_strict_pr_binding_suite_app_and_id_validation(self) -> None:
        merge_sha = self._merge_base_cleanly()
        base_two = _green_runs()[:2]
        third = fp.REQUIRED_CHECKS[2]
        bad_cases = (
            ("missing_one", base_two),
            ("push_event_no_prs", [*base_two, {"id": 999, "name": third, "status": "completed", "conclusion": "success", "app": {"id": 15368, "slug": "github-actions"}, "check_suite": {"id": SUITE_ID}, "pull_requests": []}]),
            ("other_pr_number", _green_runs(pr_number=9999, base_ref=BASE_REF)),
            ("other_base_ref_hotfix", _green_runs(pr_number=PR_NUM, base_ref="hotfix/2026-12-14")),
            ("app_is_none", [*base_two, {"id": 999, "name": third, "status": "completed", "conclusion": "success", "app": None, "check_suite": {"id": SUITE_ID}, "pull_requests": [_pr_entry()]}]),
            ("app_missing", [*base_two, {"id": 999, "name": third, "status": "completed", "conclusion": "success", "check_suite": {"id": SUITE_ID}, "pull_requests": [_pr_entry()]}]),
            ("app_slug_mismatch", [*base_two, {"id": 999, "name": third, "status": "completed", "conclusion": "success", "app": {"id": 15368, "slug": "evil"}, "check_suite": {"id": SUITE_ID}, "pull_requests": [_pr_entry()]}]),
            ("id_zero", [*base_two, {"id": 0, "name": third, "status": "completed", "conclusion": "success", "app": {"id": 15368, "slug": "github-actions"}, "check_suite": {"id": SUITE_ID}, "pull_requests": [_pr_entry()]}]),
            ("id_bool", [*base_two, {"id": True, "name": third, "status": "completed", "conclusion": "success", "app": {"id": 15368, "slug": "github-actions"}, "check_suite": {"id": SUITE_ID}, "pull_requests": [_pr_entry()]}]),
            ("id_str", [*base_two, {"id": "999", "name": third, "status": "completed", "conclusion": "success", "app": {"id": 15368, "slug": "github-actions"}, "check_suite": {"id": SUITE_ID}, "pull_requests": [_pr_entry()]}]),
            ("suite_missing", [*base_two, {"id": 999, "name": third, "status": "completed", "conclusion": "success", "app": {"id": 15368, "slug": "github-actions"}, "pull_requests": [_pr_entry()]}]),
            ("suite_foreign_workflow", [*base_two, {"id": 999, "name": third, "status": "completed", "conclusion": "success", "app": {"id": 15368, "slug": "github-actions"}, "check_suite": {"id": 999999}, "pull_requests": [_pr_entry()]}]),
            ("suite_bool", [*base_two, {"id": 999, "name": third, "status": "completed", "conclusion": "success", "app": {"id": 15368, "slug": "github-actions"}, "check_suite": {"id": True}, "pull_requests": [_pr_entry()]}]),
            ("failed_rerun", [*_green_runs(100), {"id": 500, "name": fp.REQUIRED_CHECKS[0], "status": "completed", "conclusion": "failure", "app": {"id": 15368, "slug": "github-actions"}, "check_suite": {"id": SUITE_ID}, "pull_requests": [_pr_entry()]}]),
            ("cross_workflow_spoof_higher_id", [
                *base_two,
                {"id": 150, "name": third, "status": "completed", "conclusion": "failure", "app": {"id": 15368, "slug": "github-actions"}, "check_suite": {"id": SUITE_ID}, "pull_requests": [_pr_entry()]},
                {"id": 9999, "name": third, "status": "completed", "conclusion": "success", "app": {"id": 15368, "slug": "github-actions"}, "check_suite": {"id": 888888}, "pull_requests": [_pr_entry()]},
            ]),
        )
        for label, runs in bad_cases:
            with self.subTest(case=label):
                dec = self._eval(merge_sha, check_runs_fetcher=lambda r, s, t, api_url="", _runs=runs: _runs)
                self.assertFalse(dec.fast_pass, f"{label} unexpectedly passed")
                self.assertIn("not green", dec.reason)

        # Empty allowed_check_suite_ids must fail-closed
        dec_empty_suites = self._eval(merge_sha, suite_ids_fetcher=lambda r, s, t, api_url="": frozenset())
        self.assertFalse(dec_empty_suites.fast_pass)
        self.assertIn("no completed/success pr-gate.yml", dec_empty_suites.reason)

        rerun_ok = [
            {"id": 50, "name": fp.REQUIRED_CHECKS[0], "status": "completed", "conclusion": "failure", "app": {"id": 15368, "slug": "github-actions"}, "check_suite": {"id": SUITE_ID}, "pull_requests": [_pr_entry()]},
            *_green_runs(200),
        ]
        self.assertTrue(self._eval(merge_sha, check_runs_fetcher=lambda r, s, t, api_url="": rerun_ok).fast_pass)

    def test_pr_delta_dot_github_rejected_and_high_risk_paths(self) -> None:
        # PR delta (mb..p1) touching .github/ must be rejected even if base delta (mb..p2) is docs-only
        _git(self.repo, "checkout", "-q", "-B", "pr-gh", self.pr1)
        p1_gh = _commit_file(self.repo, ".GitHub/workflows/spoof.yml", "name: spoof\n", "add spoof workflow")
        dec_pr_gh = self._eval(self._merge_base_cleanly(), before_sha=p1_gh)
        self.assertFalse(dec_pr_gh.fast_pass)
        self.assertIn("PR delta (mb..p1) touched high-risk path", dec_pr_gh.reason)

        risky_paths = (
            ".GitHub/workflows/pr-gate.yml",
            "scripts/other_tool.py",
            "scripts/ci/some_gate.py",
            "08-bmcp-protocol/spec/schema.json",
            "tests/ci/test_something.py",
            "PYPROJECT.TOML",
            "Requirements.txt",
            "requirements-dev.txt",
            "requirements/ci.txt",
            "sub/PACKAGE-LOCK.JSON",
            "sub/package.custom.json",
            "setup.py",
            "poetry.lock",
            "uv.lock",
        )
        for path in risky_paths:
            with self.subTest(path=path):
                self.assertTrue(fp.is_high_risk_path(path))
        for extra_risky in (
            "Cargo.toml",
            "Cargo.lock",
            ".cargo/config.toml",
            "rust-toolchain.toml",
            "crates/memory-runtime/src/lib.rs",
            "tests/unit/test_other.py",
            "08-bmcp-protocol/README.md",
            "14-ai-development/work-items/INDEX.md",
            "unknown_top_level.txt",
            " pyproject.toml",
        ):
            with self.subTest(extra_risky=extra_risky):
                self.assertTrue(fp.is_high_risk_path(extra_risky))
        self.assertTrue(fp.is_high_risk_path(""))
        for safe_doc in (
            "docs/readme.md",
            "07-agent-integration/inference-boundary-model.md",
            "14-ai-development/work-items/AID-2027-1293/session-evidence.md",
        ):
            with self.subTest(safe_doc=safe_doc):
                self.assertFalse(fp.is_high_risk_path(safe_doc))

        for idx, path in enumerate((".GitHub/workflows/a.yml", "scripts/tool.py", "08-bmcp-protocol/x.json", "tests/ci/t.py", "Requirements.txt", "Cargo.toml", "crates/memory-runtime/src/lib.rs", "tests/other/test_x.py", "unknown_root.txt")):
            with self.subTest(delta=path):
                _git(self.repo, "checkout", "-q", "-B", f"b-{idx}", self.base1)
                tip = _commit_file(self.repo, path, f"v{idx}\n", f"touch {path}")
                _git(self.repo, "update-ref", f"refs/remotes/origin/{BASE_REF}", tip)
                _git(self.repo, "checkout", "-q", "-B", f"pr-{idx}", self.pr1)
                dec = self._eval(self._merge_base_cleanly(f"b-{idx}"))
                self.assertFalse(dec.fast_pass)
                self.assertIn("high-risk path", dec.reason)

    def test_shallow_repo_and_criss_cross_multiple_merge_bases_rejected(self) -> None:
        merge_sha = self._merge_base_cleanly()
        shallow_file = self.repo / ".git" / "shallow"
        shallow_file.write_text(f"{self.base0}\n", encoding="utf-8")
        try:
            dec_shallow = self._eval(merge_sha)
            self.assertFalse(dec_shallow.fast_pass)
            self.assertIn("shallow", dec_shallow.reason)
        finally:
            shallow_file.unlink()

        # Build a criss-cross merge graph with 2 merge-bases between p1 and p2
        _git(self.repo, "checkout", "-q", "-B", "cc-a", self.base0)
        a1 = _commit_file(self.repo, "docs/a1.md", "a1\n", "a1")
        _git(self.repo, "checkout", "-q", "-B", "cc-b", self.base0)
        b1 = _commit_file(self.repo, "docs/b1.md", "b1\n", "b1")
        _git(self.repo, "checkout", "-q", "cc-a")
        _git(self.repo, "merge", "-q", "--no-ff", b1, "-m", "a merges b1")
        a2 = _git(self.repo, "rev-parse", "HEAD")
        _git(self.repo, "checkout", "-q", "cc-b")
        _git(self.repo, "merge", "-q", "--no-ff", a1, "-m", "b merges a1")
        b2 = _git(self.repo, "rev-parse", "HEAD")
        _git(self.repo, "update-ref", f"refs/remotes/origin/{BASE_REF}", b2)
        _git(self.repo, "checkout", "-q", "cc-a")
        cc_merge = self._merge_base_cleanly("cc-b")
        dec_cc = self._eval(cc_merge, before_sha=a2)
        self.assertFalse(dec_cc.fast_pass)
        self.assertIn("ambiguous (count=2)", dec_cc.reason)

    def test_fetchers_api_errors_chained_merge_and_workflow_wiring(self) -> None:
        merge1 = self._merge_base_cleanly()
        with self.assertRaises(RuntimeError):
            fp.fetch_commit_check_runs(TEST_REPO, self.pr1, "")
        with self.assertRaises(RuntimeError):
            fp.fetch_commit_check_runs(TEST_REPO, self.pr1, "tok", opener=lambda req, timeout=20: (_ for _ in ()).throw(urllib.error.URLError("down")))
        with self.assertRaises(RuntimeError):
            fp.fetch_commit_check_runs(TEST_REPO, self.pr1, "tok", opener=lambda req, timeout=20: FakeResponse({"check_runs": [{} for _ in range(100)]}))

        def _complete_opener(req, timeout=20, *, jobs=None):
            url = req.full_url
            if "/jobs?" in url:
                return FakeResponse({"jobs": jobs if jobs is not None else _complete_jobs()})
            return FakeResponse({
                "workflow_runs": [
                    {"id": 49999, "event": "pull_request", "head_sha": self.pr1, "status": "completed", "conclusion": "failure", "check_suite_id": 111},
                    {"id": 50001, "event": "pull_request", "head_sha": self.pr1.upper(), "status": "completed", "conclusion": "success", "check_suite_id": SUITE_ID},
                    {"id": 50002, "event": "push", "head_sha": self.pr1, "status": "completed", "conclusion": "failure", "check_suite_id": 222},
                    {"id": 50003, "event": "pull_request", "head_sha": "0" * 40, "status": "completed", "conclusion": "failure", "check_suite_id": 333},
                ]
            })

        # Latest run succeeded (older failed run + push + mismatched head_sha ignored)
        suites = fp.fetch_pr_gate_check_suite_ids(TEST_REPO, self.pr1, "tok", opener=_complete_opener)
        self.assertEqual(suites, frozenset({SUITE_ID}))
        # Complete fast-pass run on p1 is also accepted
        fp_suites = fp.fetch_pr_gate_check_suite_ids(
            TEST_REPO, self.pr1, "tok", opener=lambda req, timeout=20: _complete_opener(req, timeout, jobs=_complete_jobs(fast_pass=True)),
        )
        self.assertEqual(fp_suites, frozenset({SUITE_ID}))
        # Partial edited/labeled/unlabeled run that skipped PR guards must fail-closed!
        partial_suites = fp.fetch_pr_gate_check_suite_ids(
            TEST_REPO, self.pr1, "tok", opener=lambda req, timeout=20: _complete_opener(req, timeout, jobs=_complete_jobs(skip_edited_guards=True)),
        )
        self.assertEqual(partial_suites, frozenset())

        # Stale green run superseded by newer failed or in_progress run on same p1 must fail-closed
        for newer_status, newer_concl in (("completed", "failure"), ("in_progress", None), ("completed", "cancelled")):
            with self.subTest(newer_status=newer_status, newer_concl=newer_concl):
                stale_opener = lambda req, timeout=20, _s=newer_status, _c=newer_concl: FakeResponse({
                    "workflow_runs": [
                        {"id": 50001, "event": "pull_request", "head_sha": self.pr1, "status": "completed", "conclusion": "success", "check_suite_id": 1000},
                        {"id": 50002, "event": "pull_request", "head_sha": self.pr1, "status": _s, "conclusion": _c, "check_suite_id": 2000},
                    ]
                })
                self.assertEqual(fp.fetch_pr_gate_check_suite_ids(TEST_REPO, self.pr1, "tok", opener=stale_opener), frozenset())
                dec_stale = self._eval(
                    merge1,
                    suite_ids_fetcher=lambda r, s, t, api_url="", _op=stale_opener: fp.fetch_pr_gate_check_suite_ids(r, s, t, api_url=api_url, opener=_op),
                    check_runs_fetcher=lambda r, s, t, api_url="": _green_runs(suite_id=1000),
                )
                self.assertFalse(dec_stale.fast_pass)

        # Mismatched head_sha only -> ignored -> empty set
        mismatch_suites = fp.fetch_pr_gate_check_suite_ids(
            TEST_REPO, self.pr1, "tok",
            opener=lambda req, timeout=20: FakeResponse({
                "workflow_runs": [
                    {"id": 50001, "event": "pull_request", "head_sha": "a" * 40, "status": "completed", "conclusion": "success", "check_suite_id": SUITE_ID},
                ]
            }),
        )
        self.assertEqual(mismatch_suites, frozenset())
        with self.assertRaises(RuntimeError):
            fp.fetch_pr_gate_check_suite_ids(TEST_REPO, self.pr1, "tok", opener=lambda req, timeout=20: (_ for _ in ()).throw(urllib.error.URLError("down")))

        out_file = self.repo / "gh_out.txt"
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "", "GH_TOKEN": ""}), redirect_stdout(io.StringIO()):
            rc = fp.main(["--event-name", "pull_request", "--event-action", "synchronize", "--base-ref", BASE_REF, "--head-sha", merge1, "--before-sha", self.pr1, "--pr-number", str(PR_NUM), "--repo", TEST_REPO, "--cwd", str(self.repo), "--github-output", str(out_file)])
        self.assertEqual(rc, 0)
        self.assertIn("fast_pass=false\n", out_file.read_text(encoding="utf-8"))

        # Chained consecutive merge-base fast-pass
        _git(self.repo, "checkout", "-q", BASE_REF)
        base2 = _commit_file(self.repo, "docs/other2.md", "second\n", "base2")
        _git(self.repo, "update-ref", f"refs/remotes/origin/{BASE_REF}", base2)
        _git(self.repo, "checkout", "-q", "feat/pr")
        merge2 = self._merge_base_cleanly()
        dec2 = self._eval(merge2, before_sha=merge1, check_runs_fetcher=lambda r, s, t, api_url="": _green_runs(300) if s == merge1 else [])
        self.assertTrue(dec2.fast_pass, dec2.reason)
        self.assertEqual(dec2.p1, merge1)

        # Non-conflicting same-file edit across mb..p1 and mb..p2 must fail-closed
        _git(self.repo, "checkout", "-q", BASE_REF)
        shared_mb = _commit_file(self.repo, "docs/shared.md", "line1\nline2\nline3\nline4\nline5\n", "common shared")
        base_overlap = _commit_file(self.repo, "docs/shared.md", "line1\nline2\nline3\nline4\nbase-edit\n", "base shared")
        _git(self.repo, "update-ref", f"refs/remotes/origin/{BASE_REF}", base_overlap)
        _git(self.repo, "checkout", "-q", "-B", "feat/overlap", shared_mb)
        pr_overlap = _commit_file(self.repo, "docs/shared.md", "pr-edit\nline2\nline3\nline4\nline5\n", "pr shared")
        overlap_merge = self._merge_base_cleanly()
        dec_overlap = self._eval(overlap_merge, before_sha=pr_overlap, check_runs_fetcher=lambda r, s, t, api_url="": _green_runs(400) if s == pr_overlap else [])
        self.assertFalse(dec_overlap.fast_pass)
        self.assertIn("non-disjoint same-file edit", dec_overlap.reason)

        pr_gate = (REPO_ROOT / ".github" / "workflows" / "pr-gate.yml").read_text(encoding="utf-8")
        fp_section = pr_gate.split("  gov-doc-001:", 1)[0]
        checkout_uses = re.findall(r"uses:\s*(actions/checkout@\S+)", pr_gate)
        self.assertGreaterEqual(len(checkout_uses), 5)
        for ref in checkout_uses:
            self.assertRegex(ref, r"^actions/checkout@[0-9a-f]{40}$", f"Unpinned checkout action: {ref}")
        for needle in (
            "fast-pass-gate:",
            "actions: read",
            "PR_BEFORE_SHA:",
            "PR_HEAD_REF:",
            "PR_NUMBER:",
            "!startsWith(github.base_ref, 'hotfix/')",
            "!startsWith(github.head_ref, 'hotfix/')",
            'trap \'rm -rf "$tmp_dir"\' EXIT',
            'if ! git archive "origin/${GITHUB_BASE_REF}" scripts/ci/check_clean_merge_base_skip.py',
        ):
            self.assertIn(needle, fp_section)
        self.assertIn("tests/ci/test_check_clean_merge_base_skip.py", pr_gate)
        self.assertEqual(pr_gate.count("needs: fast-pass-gate"), 3)
        owner_gate_idx = pr_gate.index("name: Release PR Owner Gate\n")
        owner_gate_snippet = pr_gate[owner_gate_idx : owner_gate_idx + 260]
        self.assertNotIn("fast_pass", owner_gate_snippet)
        preflight_idx = pr_gate.index("name: Release Boarding Preflight\n")
        preflight_snippet = pr_gate[preflight_idx : preflight_idx + 260]
        self.assertNotIn("fast_pass", preflight_snippet)
        cb_idx = pr_gate.index("id: checkout_base\n")
        cb_snippet = pr_gate[cb_idx : cb_idx + 200]
        self.assertNotIn("fast_pass", cb_snippet)
        expected_downstream_if = (
            "if: ${{ !cancelled() && !(github.event_name == 'pull_request' "
            "&& github.event.pull_request.merged == true) }}"
        )
        self.assertEqual(pr_gate.count(expected_downstream_if), 3)
        actionlint_idx = pr_gate.index("id: actionlint\n")
        self.assertIn("needs.fast-pass-gate.outputs.fast_pass != 'true'", pr_gate[actionlint_idx : actionlint_idx + 140])
        zizmor_idx = pr_gate.index("id: zizmor\n")
        self.assertIn("needs.fast-pass-gate.outputs.fast_pass != 'true'", pr_gate[zizmor_idx : zizmor_idx + 140])
        req_ctx_idx = pr_gate.index("id: required_context_execution_tests\n")
        self.assertIn("needs.fast-pass-gate.outputs.fast_pass != 'true'", pr_gate[req_ctx_idx : req_ctx_idx + 140])
        cmb_idx = pr_gate.index("id: clean_merge_base_tests\n")
        self.assertNotIn("continue-on-error: true", pr_gate[cmb_idx : cmb_idx + 220])


    def test_main_pull_request_synchronize_event_payload_integration(self) -> None:
        merge_sha = self._merge_base_cleanly()
        expected_tree = _git(self.repo, "rev-parse", f"{merge_sha}^{{tree}}")
        repo_slug = TEST_REPO
        pr1_sha = self.pr1

        class _StubGitHubHandler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                if self.path.startswith(f"/repos/{repo_slug}/actions/workflows/pr-gate.yml/runs"):
                    body = {
                        "workflow_runs": [
                            {
                                "id": 60001,
                                "event": "pull_request",
                                "head_sha": pr1_sha,
                                "status": "completed",
                                "conclusion": "success",
                                "check_suite_id": SUITE_ID,
                            }
                        ]
                    }
                elif self.path.startswith(f"/repos/{repo_slug}/actions/runs/60001/jobs"):
                    body = {"jobs": _complete_jobs()}
                elif self.path.startswith(f"/repos/{repo_slug}/commits/{pr1_sha}/check-runs"):
                    body = {"check_runs": _green_runs()}
                else:
                    self.send_response(404)
                    self.end_headers()
                    return
                encoded = json.dumps(body).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(encoded)))
                self.end_headers()
                self.wfile.write(encoded)

            def log_message(self, fmt: str, *args: object) -> None:
                return

        server = HTTPServer(("127.0.0.1", 0), _StubGitHubHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            # Case A: clean 2-parent merge-base synchronize event activates fast-pass
            event_file = self.repo / "sync_clean_event.json"
            event_file.write_text(
                json.dumps(
                    {
                        "action": "synchronize",
                        "before": pr1_sha,
                        "after": merge_sha,
                        "pull_request": {
                            "number": PR_NUM,
                            "head": {"sha": merge_sha},
                            "base": {"ref": BASE_REF},
                        },
                    }
                ),
                encoding="utf-8",
            )
            out_clean = self.repo / "gh_out_clean.txt"
            env_clean = {
                "GITHUB_EVENT_NAME": "pull_request",
                "GITHUB_EVENT_ACTION": "",
                "GITHUB_BASE_REF": "",
                "PR_HEAD_SHA": "",
                "PR_BEFORE_SHA": "",
                "PR_NUMBER": "",
                "GITHUB_EVENT_PATH": str(event_file),
                "GITHUB_REPOSITORY": repo_slug,
                "GITHUB_API_URL": f"http://127.0.0.1:{port}",
                "GITHUB_TOKEN": "stub-token",
                "GITHUB_OUTPUT": str(out_clean),
            }
            buf_clean = io.StringIO()
            with mock.patch.dict(os.environ, env_clean, clear=False), redirect_stdout(buf_clean):
                rc_clean = fp.main(["--cwd", str(self.repo)])
            self.assertEqual(rc_clean, 0)
            out_text = out_clean.read_text(encoding="utf-8")
            self.assertIn("fast_pass=true\n", out_text)
            self.assertIn(f"p1={pr1_sha}\n", out_text)
            self.assertIn(f"p2={self.base1}\n", out_text)
            self.assertIn(f"tree_sha={expected_tree}\n", out_text)
            self.assertTrue(json.loads(buf_clean.getvalue())["fast_pass"])

            # Case B: non-clean (evil merge) synchronize event fails closed
            _git(self.repo, "checkout", "-q", "-B", "feat/evil", pr1_sha)
            _git(self.repo, "merge", "-q", "--no-commit", "--no-ff", BASE_REF)
            (self.repo / "docs/sneaky.md").write_text("injected\n", encoding="utf-8")
            _git(self.repo, "add", "docs/sneaky.md")
            _git(self.repo, "commit", "-q", "-m", "evil merge")
            evil_sha = _git(self.repo, "rev-parse", "HEAD")

            evil_event_file = self.repo / "sync_evil_event.json"
            evil_event_file.write_text(
                json.dumps(
                    {
                        "action": "synchronize",
                        "before": pr1_sha,
                        "after": evil_sha,
                        "pull_request": {
                            "number": PR_NUM,
                            "head": {"sha": evil_sha},
                            "base": {"ref": BASE_REF},
                        },
                    }
                ),
                encoding="utf-8",
            )
            out_evil = self.repo / "gh_out_evil.txt"
            env_evil = dict(env_clean, GITHUB_EVENT_PATH=str(evil_event_file), GITHUB_OUTPUT=str(out_evil))
            buf_evil = io.StringIO()
            with mock.patch.dict(os.environ, env_evil, clear=False), redirect_stdout(buf_evil):
                rc_evil = fp.main(["--cwd", str(self.repo)])
            self.assertEqual(rc_evil, 0)
            evil_text = out_evil.read_text(encoding="utf-8")
            self.assertIn("fast_pass=false\n", evil_text)
            self.assertFalse(json.loads(buf_evil.getvalue())["fast_pass"])
        finally:
            server.shutdown()
            server.server_close()

    def test_stale_p2_target_branch_advancement_and_pr_high_risk_paths_rejected(self) -> None:
        # P1-1: p2 is ancestor of origin/base, then origin/base advances with a high-risk commit -> fail-closed
        merge_sha = self._merge_base_cleanly()
        _git(self.repo, "checkout", "-q", BASE_REF)
        advanced_base = _commit_file(self.repo, "scripts/ci/changed_gate.py", "print('new gate')\n", "advance base")
        _git(self.repo, "update-ref", f"refs/remotes/origin/{BASE_REF}", advanced_base)
        _git(self.repo, "checkout", "-q", "feat/pr")
        dec_stale = self._eval(merge_sha)
        self.assertFalse(dec_stale.fast_pass)
        self.assertIn("stale", dec_stale.reason)

        # Reset origin/base back to base1 for P1-2 checks
        _git(self.repo, "update-ref", f"refs/remotes/origin/{BASE_REF}", self.base1)

        # P1-2: PR-side (mb..p1) high-risk path changes must fail closed even when target delta is benign
        for idx, path in enumerate(("scripts/ci/custom_gate.py", "08-bmcp-protocol/spec.json", "tests/ci/test_x.py")):
            with self.subTest(pr_high_risk=path):
                _git(self.repo, "checkout", "-q", "-B", f"pr-risk-{idx}", self.base0)
                pr_tip = _commit_file(self.repo, path, f"v{idx}\n", f"pr touch {path}")
                pr_merge = self._merge_base_cleanly(self.base1)
                dec_pr = self._eval(pr_merge, before_sha=pr_tip)
                self.assertFalse(dec_pr.fast_pass)
                self.assertIn("PR delta (mb..p1) touched high-risk path", dec_pr.reason)

    def test_non_synchronize_and_missing_before_fail_closed(self) -> None:
        dummy_sha = "a" * 40
        for action in ("opened", "reopened", "edited", ""):
            with self.subTest(action=action):
                dec = fp.evaluate_clean_merge_base(
                    event_name="pull_request", event_action=action, base_ref="release/2026-12-14",
                    head_sha=dummy_sha, before_sha=dummy_sha, pr_number=4162,
                    repo="oahcom/AiMemoryBrainArchitecture", token="t",
                )
                self.assertFalse(dec.fast_pass)
                self.assertIn("not pull_request/synchronize", dec.reason)
        dec_missing = fp.evaluate_clean_merge_base(
            event_name="pull_request", event_action="synchronize", base_ref="release/2026-12-14",
            head_sha=dummy_sha, before_sha="", pr_number=4162,
            repo="oahcom/AiMemoryBrainArchitecture", token="t",
        )
        self.assertFalse(dec_missing.fast_pass)
        self.assertIn("before_sha", dec_missing.reason)


    def test_manifest_yaml_is_high_risk_and_workflow_aggregate_handles_fast_pass(self) -> None:
        self.assertTrue(fp.is_high_risk_path("14-ai-development/work-items/AID-2027-1293/manifest.yaml"))
        self.assertFalse(fp.is_safe_docs_only_path("14-ai-development/work-items/AID-2027-1293/manifest.yaml"))
        wf_text = (Path(__file__).resolve().parents[2] / ".github/workflows/pr-gate.yml").read_text(encoding="utf-8")
        self.assertIn("FAST_PASS: ${{ needs.fast-pass-gate.outputs.fast_pass || 'false' }}", wf_text)
        verdict_script = (Path(__file__).resolve().parents[2] / "scripts/ci/aggregate_test_reachability_verdict.sh").read_text(encoding="utf-8")
        self.assertIn('FAST_PASS="${FAST_PASS:-false}"', verdict_script)
        self.assertIn('[ "$FAST_PASS" = "true" ]', verdict_script)

    def test_rename_from_high_risk_to_docs_is_blocked_with_no_renames(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            def git(*args: str) -> str:
                r = subprocess.run(["git", *args], cwd=repo, check=True, text=True, capture_output=True)
                return r.stdout.strip()
            git("init", "-b", "release/2026-12-14")
            git("config", "user.email", "t@example.com")
            git("config", "user.name", "T")
            (repo / "scripts/ci").mkdir(parents=True)
            (repo / "scripts/ci/secret.py").write_text("print('hi')\n" * 20, encoding="utf-8")
            (repo / "docs/en").mkdir(parents=True)
            (repo / "docs/en/a.md").write_text("# A\n", encoding="utf-8")
            git("add", ".")
            git("commit", "-m", "base")
            git("checkout", "-b", "pr-branch")
            git("mv", "scripts/ci/secret.py", "docs/en/renamed.md")
            git("commit", "-m", "rename high-risk to docs")
            p1 = git("rev-parse", "HEAD")
            git("checkout", "release/2026-12-14")
            (repo / "docs/en/b.md").write_text("# B\n", encoding="utf-8")
            git("add", "docs/en/b.md")
            git("commit", "-m", "base doc update")
            p2 = git("rev-parse", "HEAD")
            git("update-ref", "refs/remotes/origin/release/2026-12-14", p2)
            git("checkout", "pr-branch")
            git("merge", "--no-ff", "release/2026-12-14", "-m", "merge base")
            head = git("rev-parse", "HEAD")
            dec = fp.evaluate_clean_merge_base(
                event_name="pull_request", event_action="synchronize", base_ref="release/2026-12-14",
                head_sha=head, before_sha=p1, pr_number=4162,
                repo="oahcom/AiMemoryBrainArchitecture", token="t", cwd=str(repo),
            )
            self.assertFalse(dec.fast_pass)
            self.assertIn("scripts/ci/secret.py", dec.reason)


    def test_index_md_is_globally_blocked_across_all_prefixes_and_cases(self) -> None:
        for path in (
            "01-system-architecture/INDEX.md",
            "00-governance/INDEX.md",
            "docs/en/INDEX.md",
            "docs/zh-CN/07-agent-integration/index.md",
            "14-ai-development/work-items/INDEX.md",
            "14-ai-development/work-items/AID-2027-1293/INDEX.md",
            "14-ai-development/work-items/AID-2027-1293/Index.MD",
        ):
            self.assertFalse(fp.is_safe_docs_only_path(path), msg=f"must block {path}")
            self.assertTrue(fp.is_high_risk_path(path), msg=f"must treat {path} as high-risk")


    def test_all_downstream_steps_are_fast_pass_safe_or_gated(self) -> None:
        import yaml

        wf_path = Path(__file__).resolve().parents[2] / ".github/workflows/pr-gate.yml"
        wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        jobs = wf["jobs"]
        safe_ungated_prefixes = (
            "Checkout PR base",
            "Release Boarding Preflight",
            "Release PR Owner Gate",
            "Aggregate ",
            "Set up Python",
            "Install ",
            "Setup Python",
            "Clean merge-base fast-pass",
            "Fast-pass audit log",
            "Checkout trusted base",
        )
        expected_job_if = (
            "${{ !cancelled() && !(github.event_name == 'pull_request' "
            "&& github.event.pull_request.merged == true) }}"
        )
        self.assertEqual(
            jobs["fast-pass-gate"].get("if"),
            "${{ !(github.event_name == 'pull_request' && github.event.pull_request.merged == true) }}",
            msg="fast-pass-gate job.if must skip already-merged pull_request events",
        )
        for job_name in ("gov-doc-001", "bmcp-conformance", "test-reachability"):
            job = jobs[job_name]
            self.assertEqual(job.get("if"), expected_job_if, msg=f"{job_name} job.if")
            for step in job.get("steps", []):
                cond = str(step.get("if") or "")
                name = str(step.get("name") or step.get("id") or "")
                if "needs.fast-pass-gate.outputs.fast_pass != 'true'" in cond:
                    continue
                if any(name.startswith(p) for p in safe_ungated_prefixes):
                    continue
                if "steps.checkout_head.outcome" in cond:
                    continue
                self.fail(f"{job_name} step {name!r} is neither fast-pass gated nor allowlisted: if={cond!r}")

        agg_steps = [s for s in jobs["test-reachability"]["steps"] if str(s.get("name", "")).startswith("Aggregate ")]
        self.assertEqual(len(agg_steps), 1)
        agg_run = agg_steps[0]["run"]
        self.assertIn("aggregator=_trusted_base/scripts/ci/aggregate_test_reachability_verdict.sh", agg_run)
        self.assertIn('bash "$aggregator"', agg_run)
        verdict_script = (REPO_ROOT / "scripts/ci/aggregate_test_reachability_verdict.sh").read_text(encoding="utf-8")
        self.assertIn('[ "$FAST_PASS" = "true" ]', verdict_script)
        owner_gate_steps = [s for s in jobs["test-reachability"]["steps"] if s.get("id") == "release_pr_owner_gate"]
        self.assertEqual(len(owner_gate_steps), 1)
        self.assertIn("_owner_gate_repo", owner_gate_steps[0]["run"])
        preflight_steps = [s for s in jobs["test-reachability"]["steps"] if s.get("id") == "release_boarding_preflight"]
        self.assertEqual(len(preflight_steps), 1)
        preflight_run = preflight_steps[0]["run"]
        self.assertIn("_boarding_preflight_repo", preflight_run)
        self.assertIn("AIMBA_GIT_REPO_ROOT", preflight_run)
        self.assertIn('git -C "$repo_dir"', preflight_run)
        self.assertIn("PR_BASE_REF", preflight_steps[0].get("env", {}))
        self.assertIn("PR_HEAD_SHA", preflight_steps[0].get("env", {}))

    def test_aggregate_bash_behavior_fast_pass_with_unverified_index_required(self) -> None:
        import yaml

        wf_path = Path(__file__).resolve().parents[2] / ".github/workflows/pr-gate.yml"
        wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        agg_steps = [
            step for step in wf["jobs"]["test-reachability"]["steps"]
            if str(step.get("name", "")).startswith("Aggregate ")
        ]
        self.assertEqual(len(agg_steps), 1)
        self.assertIn("aggregator=_trusted_base/scripts/ci/aggregate_test_reachability_verdict.sh", agg_steps[0]["run"])
        self.assertIn('bash "$aggregator"', agg_steps[0]["run"])
        self.assertEqual(
            agg_steps[0]["env"]["AIMBA_REQUIRE_UNVERIFIED_INDEX"],
            "${{ vars.AIMBA_REQUIRE_UNVERIFIED_INDEX || '1' }}",
        )
        script = (Path(__file__).resolve().parents[2] / "scripts/ci/aggregate_test_reachability_verdict.sh").read_text(encoding="utf-8")
        self.assertIn('AIMBA_REQUIRE_UNVERIFIED_INDEX="${AIMBA_REQUIRE_UNVERIFIED_INDEX:-1}"', script)
        self.assertIn('Same-Issue Remediation Gate required by AIMBA_REQUIRE_UNVERIFIED_INDEX', script)


if __name__ == "__main__":
    unittest.main(verbosity=2)
