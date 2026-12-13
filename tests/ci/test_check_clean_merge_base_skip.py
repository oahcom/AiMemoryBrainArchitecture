#!/usr/bin/env python3
"""Unit tests for scripts/ci/check_clean_merge_base_skip.py."""

from __future__ import annotations

import io
import json
import os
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


def _green_runs(start_id: int = 100) -> list[dict]:
    return [
        {
            "id": start_id + idx,
            "name": name,
            "status": "completed",
            "conclusion": "success",
            "app": {"id": fp.GITHUB_ACTIONS_APP_ID, "slug": "github-actions"},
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
            "repo": TEST_REPO,
            "token": "tok",
            "cwd": str(self.repo),
            "check_runs_fetcher": lambda repo, sha, tok, api_url="": _green_runs(),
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

    def test_main_base_ref_always_rejected(self) -> None:
        _git(self.repo, "update-ref", "refs/remotes/origin/main", self.base1)
        merge_sha = self._merge_base_cleanly()
        dec = self._eval(merge_sha, base_ref="main")
        self.assertFalse(dec.fast_pass)
        self.assertIn("not eligible", dec.reason)

    def test_non_synchronize_events_rejected(self) -> None:
        merge_sha = self._merge_base_cleanly()
        for ev, act in (("pull_request", "opened"), ("pull_request", "reopened"), ("push", ""), ("merge_group", "checks_requested")):
            with self.subTest(ev=ev, act=act):
                dec = self._eval(merge_sha, event_name=ev, event_action=act)
                self.assertFalse(dec.fast_pass)
                self.assertIn("not pull_request/synchronize", dec.reason)

    def test_non_two_parent_commits_rejected(self) -> None:
        dec_single = self._eval(self.pr1)
        self.assertFalse(dec_single.fast_pass)
        self.assertIn("2-parent", dec_single.reason)

        # 3-parent octopus merge must also be rejected
        _git(self.repo, "checkout", "-q", "-b", "side", self.base0)
        _commit_file(self.repo, "docs/side.md", "side\n", "side")
        _git(self.repo, "checkout", "-q", "feat/pr")
        _git(self.repo, "merge", "-q", BASE_REF, "side", "-m", "octopus")
        oct_sha = _git(self.repo, "rev-parse", "HEAD")
        dec_oct = self._eval(oct_sha)
        self.assertFalse(dec_oct.fast_pass)
        self.assertIn("2-parent", dec_oct.reason)

    def test_evil_merge_with_extra_edit_rejected(self) -> None:
        _git(self.repo, "merge", "-q", "--no-commit", "--no-ff", BASE_REF)
        (self.repo / "docs/pr.md").write_text("pr work + sneaky edit\n", encoding="utf-8")
        _git(self.repo, "add", "docs/pr.md")
        _git(self.repo, "commit", "-q", "-m", "evil merge")
        evil_sha = _git(self.repo, "rev-parse", "HEAD")
        dec = self._eval(evil_sha)
        self.assertFalse(dec.fast_pass)
        self.assertIn("differs from clean merge-tree", dec.reason)

    def test_conflict_merge_rejected_even_when_resolved(self) -> None:
        _git(self.repo, "checkout", "-q", BASE_REF)
        base_conf = _commit_file(self.repo, "docs/base.md", "base version\n", "base conflict")
        _git(self.repo, "update-ref", f"refs/remotes/origin/{BASE_REF}", base_conf)
        _git(self.repo, "checkout", "-q", "feat/pr")
        _commit_file(self.repo, "docs/base.md", "pr version\n", "pr conflict")
        res = subprocess.run(["git", "merge", BASE_REF], cwd=self.repo, capture_output=True, text=True)
        self.assertNotEqual(res.returncode, 0)
        (self.repo / "docs/base.md").write_text("resolved manually\n", encoding="utf-8")
        _git(self.repo, "add", "docs/base.md")
        _git(self.repo, "commit", "-q", "-m", "resolved merge")
        resolved_sha = _git(self.repo, "rev-parse", "HEAD")
        dec = self._eval(resolved_sha)
        self.assertFalse(dec.fast_pass)
        self.assertIn("conflicts", dec.reason)

    def test_parent2_not_in_target_branch_history_rejected(self) -> None:
        _git(self.repo, "checkout", "-q", "-b", "rogue", self.base0)
        _commit_file(self.repo, "docs/rogue.md", "rogue\n", "rogue")
        _git(self.repo, "checkout", "-q", "feat/pr")
        rogue_merge = self._merge_base_cleanly("rogue")
        dec = self._eval(rogue_merge)
        self.assertFalse(dec.fast_pass)
        self.assertIn("not an ancestor of origin/", dec.reason)

    def test_parent1_missing_failed_or_spoofed_checks_rejected(self) -> None:
        merge_sha = self._merge_base_cleanly()
        cases = (
            ("missing_one", _green_runs()[:2]),
            ("one_failed", [*_green_runs()[:2], {"id": 999, "name": fp.REQUIRED_CHECKS[2], "status": "completed", "conclusion": "failure", "app": {"id": 15368}}]),
            ("one_in_progress", [*_green_runs()[:2], {"id": 999, "name": fp.REQUIRED_CHECKS[2], "status": "in_progress", "conclusion": None, "app": {"id": 15368}}]),
            ("one_skipped", [*_green_runs()[:2], {"id": 999, "name": fp.REQUIRED_CHECKS[2], "status": "completed", "conclusion": "skipped", "app": {"id": 15368}}]),
            ("spoofed_app", [*_green_runs()[:2], {"id": 999, "name": fp.REQUIRED_CHECKS[2], "status": "completed", "conclusion": "success", "app": {"id": 42, "slug": "evil-app"}}]),
            ("rerun_failed_after_pass", [*_green_runs(100), {"id": 500, "name": fp.REQUIRED_CHECKS[0], "status": "completed", "conclusion": "failure", "app": {"id": 15368}}]),
        )
        for label, runs in cases:
            with self.subTest(case=label):
                dec = self._eval(merge_sha, check_runs_fetcher=lambda r, s, t, api_url="", _runs=runs: _runs)
                self.assertFalse(dec.fast_pass)
                self.assertIn("not green", dec.reason)

        # Re-run that succeeded after an earlier failure must pass
        rerun_ok = [
            {"id": 50, "name": fp.REQUIRED_CHECKS[0], "status": "completed", "conclusion": "failure", "app": {"id": 15368}},
            *_green_runs(200),
        ]
        dec_ok = self._eval(merge_sha, check_runs_fetcher=lambda r, s, t, api_url="": rerun_ok)
        self.assertTrue(dec_ok.fast_pass, dec_ok.reason)

    def test_high_risk_target_delta_paths_rejected(self) -> None:
        risky_paths = (
            ".github/workflows/pr-gate.yml",
            "scripts/ci/some_gate.py",
            "pyproject.toml",
            "requirements.txt",
            "requirements-dev.txt",
            "requirements/ci.txt",
            "08-bmcp-protocol/tests/conformance/package-lock.json",
            "setup.py",
            "poetry.lock",
            "uv.lock",
        )
        for path in risky_paths:
            with self.subTest(path=path):
                self.assertTrue(fp.is_high_risk_path(path))
        self.assertFalse(fp.is_high_risk_path("docs/readme.md"))
        self.assertFalse(fp.is_high_risk_path("scripts/other_tool.py"))

        for idx, path in enumerate((".github/workflows/foo.yml", "scripts/ci/helper.py", "pyproject.toml", "requirements-ci.txt")):
            with self.subTest(delta=path):
                _git(self.repo, "checkout", "-q", "-B", f"b-{idx}", self.base1)
                tip = _commit_file(self.repo, path, f"v{idx}\n", f"touch {path}")
                _git(self.repo, "update-ref", f"refs/remotes/origin/{BASE_REF}", tip)
                _git(self.repo, "checkout", "-q", "-B", f"pr-{idx}", self.pr1)
                m_sha = self._merge_base_cleanly(f"b-{idx}")
                dec = self._eval(m_sha)
                self.assertFalse(dec.fast_pass)
                self.assertIn("high-risk path", dec.reason)

    def test_api_error_timeout_missing_token_and_pagination_fail_closed(self) -> None:
        merge_sha = self._merge_base_cleanly()
        dec_err = self._eval(merge_sha, check_runs_fetcher=lambda *a, **k: (_ for _ in ()).throw(RuntimeError("HTTP 503")))
        self.assertFalse(dec_err.fast_pass)
        self.assertIn("failed to fetch", dec_err.reason)

        with self.assertRaises(RuntimeError):
            fp.fetch_commit_check_runs(TEST_REPO, self.pr1, "")
        with self.assertRaises(RuntimeError):
            fp.fetch_commit_check_runs(
                TEST_REPO, self.pr1, "tok", opener=lambda req, timeout=20: (_ for _ in ()).throw(urllib.error.URLError("timeout"))
            )
        page100 = {"check_runs": [{"id": i, "name": "x"} for i in range(100)]}
        with self.assertRaises(RuntimeError):
            fp.fetch_commit_check_runs(TEST_REPO, self.pr1, "tok", opener=lambda req, timeout=20: FakeResponse(page100))

        # CLI fail-closed writes fast_pass=false and exits 0
        out_file = self.repo / "gh_out.txt"
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = fp.main(["--event-name", "pull_request", "--event-action", "synchronize", "--base-ref", BASE_REF, "--head-sha", merge_sha, "--repo", TEST_REPO, "--cwd", str(self.repo), "--github-output", str(out_file)])
        self.assertEqual(rc, 0)
        self.assertIn("fast_pass=false\n", out_file.read_text(encoding="utf-8"))

    def test_chained_consecutive_merge_base_fast_passes(self) -> None:
        merge1 = self._merge_base_cleanly()
        dec1 = self._eval(merge1)
        self.assertTrue(dec1.fast_pass, dec1.reason)

        # Target branch advances again with a benign doc change; PR merges again
        _git(self.repo, "checkout", "-q", BASE_REF)
        base2 = _commit_file(self.repo, "docs/other2.md", "second update\n", "base2")
        _git(self.repo, "update-ref", f"refs/remotes/origin/{BASE_REF}", base2)
        _git(self.repo, "checkout", "-q", "feat/pr")
        merge2 = self._merge_base_cleanly()

        queried: list[str] = []
        def fetcher(repo: str, sha: str, tok: str, api_url: str = "") -> list[dict]:
            queried.append(sha)
            return _green_runs(300) if sha == merge1 else []

        dec2 = self._eval(merge2, check_runs_fetcher=fetcher)
        self.assertTrue(dec2.fast_pass, dec2.reason)
        self.assertEqual(queried, [merge1])
        self.assertEqual(dec2.p1, merge1)
        self.assertEqual(dec2.p2, base2)

    def test_pr_gate_workflow_wires_fast_pass_and_preserves_required_jobs(self) -> None:
        pr_gate = (REPO_ROOT / ".github" / "workflows" / "pr-gate.yml").read_text(encoding="utf-8")
        self.assertIn("fast-pass-gate:", pr_gate)
        self.assertIn("scripts/ci/check_clean_merge_base_skip.py", pr_gate)
        self.assertIn("tests/ci/test_check_clean_merge_base_skip.py", pr_gate)
        self.assertEqual(pr_gate.count("needs: fast-pass-gate"), 3)
        for req_name in fp.REQUIRED_CHECKS:
            self.assertIn(f"name: {req_name}", pr_gate)


if __name__ == "__main__":
    unittest.main(verbosity=2)
