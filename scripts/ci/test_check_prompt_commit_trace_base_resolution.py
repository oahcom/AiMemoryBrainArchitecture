"""Workflow base-resolution regression tests for prompt-to-commit trace gate."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts.ci.prompt_commit_trace_audit_tests import AuditCacheIntegrityTests
from scripts.ci.prompt_commit_trace_batch_tests import BatchReaderAndAuditCacheTests


class PromptCommitTraceWorkflowBaseResolutionTests(unittest.TestCase):
    WORKFLOW_PATH = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "gates.yml"

    def _load_resolve_step(self):
        import yaml

        wf = yaml.safe_load(self.WORKFLOW_PATH.read_text(encoding="utf-8"))
        steps = wf["jobs"]["work-item-manifest-schema"]["steps"]
        for step in steps:
            if step.get("name") == "Resolve authoritative comparison base":
                return step
        self.fail("Resolve authoritative comparison base step not found in gates.yml")

    def _init_repo_with_main_and_staging(self, tmpdir: Path):
        def git(*args):
            proc = subprocess.run(
                ["git", *args],
                cwd=tmpdir,
                capture_output=True,
                text=True,
                check=True,
            )
            return proc.stdout.strip()

        git("init", "-b", "main")
        git("config", "user.email", "test@example.com")
        git("config", "user.name", "Test")
        (tmpdir / "README.md").write_text("base\n", encoding="utf-8")
        git("add", "README.md")
        git("commit", "-m", "base on main")
        main_sha = git("rev-parse", "HEAD")
        git("update-ref", "refs/remotes/origin/main", main_sha)

        git("checkout", "-b", "release-staging/split-2026-12-12-test")
        (tmpdir / "staged.txt").write_text("split\n", encoding="utf-8")
        git("add", "staged.txt")
        git("commit", "-m", "staged split commit")
        head_sha = git("rev-parse", "HEAD")
        return main_sha, head_sha

    def _run_resolve_step(self, tmpdir: Path, step_run: str, env_overrides: dict):
        lib_src = Path(__file__).resolve().parent / "ci_segment_lib.sh"
        lib_dst = tmpdir / "scripts" / "ci" / "ci_segment_lib.sh"
        if not lib_dst.exists():
            lib_dst.parent.mkdir(parents=True, exist_ok=True)
            lib_dst.write_text(lib_src.read_text(encoding="utf-8"), encoding="utf-8")
        gh_env = tmpdir / "github_env.txt"
        gh_env.write_text("", encoding="utf-8")
        env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith(("GITHUB_", "PR_", "MERGE_GROUP_", "SEG4_"))
            and k
            not in {
                "HEAD_SHA",
                "BASE_SHA",
                "BASE_REF",
                "BASELINE_REF",
                "EVENT_NAME",
                "EVENT_BEFORE",
                "EVENT_FORCED",
                "REF_NAME",
                "PUSH_BEFORE",
                "CANDIDATE_SHA",
            }
        }
        env.update(
            {
                "GITHUB_ENV": str(gh_env),
                "PR_BASE_SHA": "",
                "MERGE_GROUP_BASE_SHA": "",
            }
        )
        if "REF_NAME" in env_overrides and "GITHUB_REF_NAME" not in env_overrides:
            ref_name = env_overrides["REF_NAME"]
            env["GITHUB_REF_NAME"] = ref_name
            if ref_name and "GITHUB_REF" not in env_overrides:
                env["GITHUB_REF"] = f"refs/heads/{ref_name}"
        env.update(env_overrides)
        proc = subprocess.run(
            ["bash", "-c", step_run],
            cwd=tmpdir,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        env_out = {}
        for line in gh_env.read_text(encoding="utf-8").splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                env_out[k] = v
        return proc, env_out

    def test_workflow_step_wires_event_forced_and_ref_name_env(self):
        step = self._load_resolve_step()
        step_env = step.get("env") or {}
        self.assertEqual(step_env.get("EVENT_FORCED"), "${{ github.event.forced }}")
        self.assertEqual(step_env.get("REF_NAME"), "${{ github.ref_name }}")

    def test_release_staging_force_push_missing_before_falls_back_to_origin_main_merge_base(self):
        step = self._load_resolve_step()
        missing_before = "2" * 40
        with tempfile.TemporaryDirectory() as td:
            tmpdir = Path(td)
            main_sha, head_sha = self._init_repo_with_main_and_staging(tmpdir)
            for forced_val in ("true", "false"):
                with self.subTest(event_forced=forced_val):
                    proc, env_out = self._run_resolve_step(
                        tmpdir,
                        step["run"],
                        {
                            "EVENT_NAME": "push",
                            "EVENT_BEFORE": missing_before,
                            "EVENT_FORCED": forced_val,
                            "REF_NAME": "release-staging/split-2026-12-12-test",
                            "HEAD_SHA": head_sha,
                        },
                    )
                    self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                    self.assertEqual(env_out.get("BASE_SHA"), main_sha)

    def test_main_and_release_branches_missing_before_remain_fail_closed_exit_2(self):
        step = self._load_resolve_step()
        missing_before = "3" * 40
        with tempfile.TemporaryDirectory() as td:
            tmpdir = Path(td)
            main_sha, head_sha = self._init_repo_with_main_and_staging(tmpdir)
            for ref_name in ("main", "release/2026-12-12"):
                with self.subTest(ref_name=ref_name):
                    proc, _ = self._run_resolve_step(
                        tmpdir,
                        step["run"],
                        {
                            "EVENT_NAME": "push",
                            "EVENT_BEFORE": missing_before,
                            "EVENT_FORCED": "true",
                            "REF_NAME": ref_name,
                            "HEAD_SHA": head_sha,
                        },
                    )
                    self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
                    self.assertIn("is unavailable", proc.stdout + proc.stderr)

            # Valid existing EVENT_BEFORE on release/* still resolves directly
            proc_ok, env_ok = self._run_resolve_step(
                tmpdir,
                step["run"],
                {
                    "EVENT_NAME": "push",
                    "EVENT_BEFORE": main_sha,
                    "EVENT_FORCED": "false",
                    "REF_NAME": "release/2026-12-12",
                    "HEAD_SHA": head_sha,
                },
            )
            self.assertEqual(proc_ok.returncode, 0, proc_ok.stdout + proc_ok.stderr)
            self.assertEqual(env_ok.get("BASE_SHA"), main_sha)

    def test_release_staging_force_push_reachable_before_distinct_from_main_uses_main_merge_base(self):
        step = self._load_resolve_step()
        with tempfile.TemporaryDirectory() as td:
            tmpdir = Path(td)
            main_sha, head_sha = self._init_repo_with_main_and_staging(tmpdir)
            # Create a second reachable staging commit distinct from origin/main merge-base
            (tmpdir / "old_staged.txt").write_text("prior staging tip\n", encoding="utf-8")
            subprocess.run(["git", "add", "old_staged.txt"], cwd=tmpdir, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "prior staging tip"], cwd=tmpdir, check=True, capture_output=True)
            reachable_before = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tmpdir, text=True).strip()
            self.assertNotEqual(reachable_before, main_sha)

            # Reset branch back to head_sha while reachable_before remains in git object store
            subprocess.run(["git", "reset", "--hard", head_sha], cwd=tmpdir, check=True, capture_output=True)

            # EVENT_FORCED=true MUST trigger staging fallback to origin/main merge-base
            proc_forced, env_forced = self._run_resolve_step(
                tmpdir,
                step["run"],
                {
                    "EVENT_NAME": "push",
                    "EVENT_BEFORE": reachable_before,
                    "EVENT_FORCED": "true",
                    "REF_NAME": "release-staging/split-2026-12-13-test",
                    "HEAD_SHA": head_sha,
                },
            )
            self.assertEqual(proc_forced.returncode, 0, proc_forced.stdout + proc_forced.stderr)
            self.assertEqual(env_forced.get("BASE_SHA"), main_sha)

            # EVENT_FORCED=false with a true fast-forward ancestor EVENT_BEFORE MUST keep EVENT_BEFORE
            proc_ff, env_ff = self._run_resolve_step(
                tmpdir,
                step["run"],
                {
                    "EVENT_NAME": "push",
                    "EVENT_BEFORE": head_sha,
                    "EVENT_FORCED": "false",
                    "REF_NAME": "release-staging/split-2026-12-13-test",
                    "HEAD_SHA": reachable_before,
                },
            )
            self.assertEqual(proc_ff.returncode, 0, proc_ff.stdout + proc_ff.stderr)
            self.assertEqual(env_ff.get("BASE_SHA"), head_sha)

    def test_outer_ci_protected_branch_env_does_not_leak_into_staging_push_simulation(self):
        step = self._load_resolve_step()
        missing_before = "2" * 40
        with tempfile.TemporaryDirectory() as td:
            tmpdir = Path(td)
            main_sha, head_sha = self._init_repo_with_main_and_staging(tmpdir)
            for outer_ref in ("release/2026-12-21", "main"):
                for forced_val in ("true", "false"):
                    with self.subTest(outer_ref=outer_ref, event_forced=forced_val):
                        with mock.patch.dict(
                            os.environ,
                            {
                                "GITHUB_REF": f"refs/heads/{outer_ref}",
                                "GITHUB_REF_NAME": outer_ref,
                            },
                        ):
                            proc, env_out = self._run_resolve_step(
                                tmpdir,
                                step["run"],
                                {
                                    "EVENT_NAME": "push",
                                    "EVENT_BEFORE": missing_before,
                                    "EVENT_FORCED": forced_val,
                                    "REF_NAME": "release-staging/split-2026-12-12-test",
                                    "HEAD_SHA": head_sha,
                                },
                            )
                            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                            self.assertEqual(env_out.get("BASE_SHA"), main_sha)


if __name__ == "__main__":
    unittest.main()
