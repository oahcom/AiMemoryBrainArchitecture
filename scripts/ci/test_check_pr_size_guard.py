#!/usr/bin/env python3
"""Zero-mock real-Git unit tests for scripts/ci/check_pr_size_guard.py."""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPO_ROOT / "scripts" / "ci" / "check_pr_size_guard.py"

sys.path.insert(0, str(REPO_ROOT / "scripts" / "ci"))
import check_pr_size_guard as guard  # noqa: E402


class RealGitPrSizeGuardTests(unittest.TestCase):
    """Integration tests backed by real temporary ``git init`` repositories."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="pr_size_guard_test_")
        self.repo = Path(self._tmp.name)
        self._git("init", "-b", "release/2026-12-18")
        self._git("config", "user.name", "Test Bot")
        self._git("config", "user.email", "test@example.invalid")
        self._write_file("README.md", "initial\n")
        self._git("add", "-A")
        self._git("commit", "-m", "base commit")
        self.base_sha = self._rev_parse("HEAD")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _git(self, *args: str) -> str:
        proc = subprocess.run(
            ["git", "-C", str(self.repo), *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(
                f"git {' '.join(args)} failed (rc={proc.returncode}): {proc.stderr}"
            )
        return proc.stdout.strip()

    def _rev_parse(self, ref: str) -> str:
        return self._git("rev-parse", ref)

    def _write_file(self, rel_path: str, content: str | bytes) -> None:
        target = self.repo / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_text(content, encoding="utf-8")

    def _commit_files(self, files: dict[str, str | bytes], message: str = "pr change") -> str:
        for rel_path, content in files.items():
            self._write_file(rel_path, content)
        self._git("add", "-A")
        self._git("commit", "-m", message)
        return self._rev_parse("HEAD")

    def test_small_pr_passes(self) -> None:
        self._git("checkout", "-b", "feat/small-change")
        head_sha = self._commit_files(
            {
                "src/a.py": "print('a')\n" * 10,
                "src/b.py": "print('b')\n" * 20,
            }
        )
        code, msg = guard.evaluate_pr_size(
            base=self.base_sha,
            head=head_sha,
            head_ref="feat/small-change",
            base_ref="release/2026-12-18",
            repo_root=self.repo,
        )
        self.assertEqual(code, 0, msg)
        self.assertIn("logical_files=2/50", msg)
        self.assertIn("total_files_with_mirrors=2", msg)
        self.assertIn("logical_lines=30/4000", msg)

    def test_over_50_logical_files_fails(self) -> None:
        self._git("checkout", "-b", "feat/too-many-files")
        files = {f"src/mod_{i:02d}.py": f"x = {i}\n" for i in range(51)}
        head_sha = self._commit_files(files)
        code, msg = guard.evaluate_pr_size(
            base=self.base_sha,
            head=head_sha,
            head_ref="feat/too-many-files",
            base_ref="release/2026-12-18",
            repo_root=self.repo,
        )
        self.assertEqual(code, 1, msg)
        self.assertIn("logical changed files 51 exceeds limit 50", msg)
        self.assertIn("logical_files=51/50", msg)

    def test_50_logical_files_plus_bilingual_mirrors_150_total_passes(self) -> None:
        self._git("checkout", "-b", "docs/bilingual-50")
        files: dict[str, str | bytes] = {}
        for i in range(50):
            files[f"01-docs/doc_{i:02d}.md"] = f"# Doc {i}\nline\n"
            files[f"docs/en/01-docs/doc_{i:02d}.md"] = ("en mirror line\n" * 60)
            files[f"docs/zh-CN/01-docs/doc_{i:02d}.md"] = ("zh mirror line\n" * 60)
        head_sha = self._commit_files(files)
        code, msg = guard.evaluate_pr_size(
            base=self.base_sha,
            head=head_sha,
            head_ref="docs/bilingual-50",
            base_ref="release/2026-12-18",
            repo_root=self.repo,
        )
        self.assertEqual(code, 0, msg)
        self.assertIn("logical_files=50/50", msg)
        self.assertIn("total_files_with_mirrors=150", msg)
        self.assertIn("excluded_mirrors=100", msg)
        self.assertIn("logical_lines=100/4000", msg)

    def test_over_4000_logical_lines_fails(self) -> None:
        self._git("checkout", "-b", "feat/too-many-lines")
        head_sha = self._commit_files({"src/big.py": "x = 1\n" * 4001})
        code, msg = guard.evaluate_pr_size(
            base=self.base_sha,
            head=head_sha,
            head_ref="feat/too-many-lines",
            base_ref="release/2026-12-18",
            repo_root=self.repo,
        )
        self.assertEqual(code, 1, msg)
        self.assertIn("logical changed lines 4001 exceeds limit 4000", msg)
        self.assertIn("logical_lines=4001/4000", msg)

    def test_exact_boundary_50_files_4000_lines_passes(self) -> None:
        self._git("checkout", "-b", "feat/exact-boundary")
        # 50 files * 80 lines each = exactly 4,000 logical lines
        files = {f"src/part_{i:02d}.py": ("v = 1\n" * 80) for i in range(50)}
        head_sha = self._commit_files(files)
        code, msg = guard.evaluate_pr_size(
            base=self.base_sha,
            head=head_sha,
            head_ref="feat/exact-boundary",
            base_ref="release/2026-12-18",
            repo_root=self.repo,
        )
        self.assertEqual(code, 0, msg)
        self.assertIn("logical_files=50/50", msg)
        self.assertIn("logical_lines=4000/4000", msg)

    def test_hotfix_branch_exempt_even_when_over_limits(self) -> None:
        self._git("checkout", "-b", "hotfix/2026-12-19")
        files = {f"src/hf_{i:02d}.py": ("h = 1\n" * 100) for i in range(60)}
        head_sha = self._commit_files(files)
        code, msg = guard.evaluate_pr_size(
            base=self.base_sha,
            head=head_sha,
            head_ref="hotfix/2026-12-19",
            base_ref="release/2026-12-18",
            repo_root=self.repo,
        )
        self.assertEqual(code, 0, msg)
        self.assertIn("exempt", msg)
        self.assertIn("hotfix/2026-12-19", msg)

    def test_sync_and_release_promotion_exemptions_and_invalid_date_rejected(self) -> None:
        self._git("checkout", "-b", "sync/main-to-release-2026-12-19")
        files = {f"src/s_{i:02d}.py": ("s = 1\n" * 100) for i in range(55)}
        head_sha = self._commit_files(files)

        # Branch name alone MUST NOT exempt forged sync PRs targeting release/*.
        code_forged, msg_forged = guard.evaluate_pr_size(
            base=self.base_sha,
            head=head_sha,
            head_ref="sync/main-to-release-2026-12-19",
            base_ref="release/2026-12-19",
            repo_root=self.repo,
        )
        self.assertEqual(code_forged, 1, msg_forged)
        self.assertIn("exceeds limit", msg_forged)

        # Explicit 5-proof authorization exempts verified zero-diff main->release sync PRs.
        code_verified, msg_verified = guard.evaluate_pr_size(
            base=self.base_sha,
            head=head_sha,
            head_ref="sync/main-to-release-2026-12-19",
            base_ref="release/2026-12-19",
            repo_root=self.repo,
            trusted_main_sync_exempt=True,
        )
        self.assertEqual(code_verified, 0, msg_verified)
        self.assertIn("exempt", msg_verified)
        self.assertIn("5-proof", msg_verified)

        code_bad, _ = guard.evaluate_pr_size(
            base=self.base_sha,
            head=head_sha,
            head_ref="sync/main-to-release-2026-02-30",
            base_ref="release/2026-12-19",
            repo_root=self.repo,
        )
        self.assertEqual(code_bad, 1)

        code_non_promo, _ = guard.evaluate_pr_size(
            base=self.base_sha,
            head=head_sha,
            head_ref="release/2026-12-19",
            base_ref="release/2026-12-18",
            repo_root=self.repo,
        )
        self.assertEqual(code_non_promo, 1)

    def test_main_target_and_non_release_targets_always_exempt(self) -> None:
        self._git("checkout", "-b", "release/2026-12-18-mega-bundle")
        # 80 logical files * 100 lines = 8,000 logical lines (far above 50 / 4,000)
        files = {f"src/bundle_{i:02d}.py": ("m = 1\n" * 100) for i in range(80)}
        head_sha = self._commit_files(files)

        for head_ref in ("release/2026-12-18", "hotfix/2026-12-19", "feat/large-main-pr"):
            code, msg = guard.evaluate_pr_size(
                base=self.base_sha,
                head=head_sha,
                head_ref=head_ref,
                base_ref="main",
                repo_root=self.repo,
            )
            self.assertEqual(code, 0, f"{head_ref} -> main must pass: {msg}")
            self.assertIn("exempt", msg)
            self.assertIn("base_ref='main'", msg)

        code_dev, msg_dev = guard.evaluate_pr_size(
            base=self.base_sha,
            head=head_sha,
            head_ref="feat/large-dev-pr",
            base_ref="develop",
            repo_root=self.repo,
        )
        self.assertEqual(code_dev, 0, msg_dev)
        self.assertIn("outside release/* scope", msg_dev)

        code_rel, _ = guard.evaluate_pr_size(
            base=self.base_sha,
            head=head_sha,
            head_ref="feat/large-release-pr",
            base_ref="release/2026-12-19",
            repo_root=self.repo,
        )
        self.assertEqual(code_rel, 1)

    def test_binary_file_excluded_from_lines_and_three_dot_ignores_base_advance(self) -> None:
        self._git("checkout", "-b", "feat/bin-and-diverge")
        pr_head = self._commit_files(
            {
                "assets/blob.bin": b"\x00\x01\x02\x03" * 2000,
                "src/small.py": "ok = True\n",
            }
        )
        # Advance base branch with 60 unrelated files; three-dot diff must ignore them.
        self._git("checkout", "release/2026-12-18")
        new_base = self._commit_files(
            {f"base_only/f_{i:02d}.py": "b = 1\n" * 100 for i in range(60)},
            message="advance base",
        )
        code, msg = guard.evaluate_pr_size(
            base=new_base,
            head=pr_head,
            head_ref="feat/bin-and-diverge",
            base_ref="release/2026-12-18",
            repo_root=self.repo,
        )
        self.assertEqual(code, 0, msg)
        self.assertIn("logical_files=2/50", msg)
        self.assertIn("logical_lines=1/4000", msg)
        self.assertIn("binary_files=1", msg)

    def test_fail_closed_on_invalid_ref_and_malformed_numstat(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_PATH),
                "--repo-root",
                str(self.repo),
                "--base",
                "0" * 40,
                "--head",
                self.base_sha,
                "--head-ref",
                "feat/broken",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("failed closed", proc.stderr)

        with self.assertRaises(guard.SizeGuardError):
            guard.parse_numstat_z(b"10\t2\tsrc/a.py")  # missing trailing NUL
        with self.assertRaises(guard.SizeGuardError):
            guard.parse_numstat_z(b"abc\t2\tsrc/a.py\x00")
        with self.assertRaises(guard.SizeGuardError):
            guard.parse_numstat_z(b"1\t1\t\x00only_old_path\x00")

    def _extract_inline_verdict_script(self, pr_gate: str) -> str:
        step_marker = "- name: Aggregate GOV-DOC-001 structural checks verdict (hard-gate vs advisory)"
        lines = pr_gate.splitlines()
        step_idx = next((i for i, line in enumerate(lines) if line.strip() == step_marker), None)
        self.assertIsNotNone(step_idx, f"missing step: {step_marker}")
        assert step_idx is not None
        step_indent = len(lines[step_idx]) - len(lines[step_idx].lstrip(" "))
        step_lines: list[str] = []
        for line in lines[step_idx + 1:]:
            if line.strip() and (len(line) - len(line.lstrip(" "))) <= step_indent:
                break
            step_lines.append(line)
        run_idx = next(
            (i for i, line in enumerate(step_lines) if re.match(r"^[ \t]*run:\s*\|\s*$", line)),
            None,
        )
        self.assertIsNotNone(run_idx, "missing run: | block in Aggregate GOV-DOC-001 verdict step")
        assert run_idx is not None
        block_lines: list[str] = []
        base_indent: int | None = None
        for line in step_lines[run_idx + 1:]:
            if not line.strip():
                if base_indent is not None:
                    block_lines.append("")
                continue
            indent = len(line) - len(line.lstrip(" "))
            if base_indent is None:
                base_indent = indent
            elif indent < base_indent:
                break
            block_lines.append(line)
        script = textwrap.dedent("\n".join(block_lines)).strip()
        self.assertTrue(script, "extracted inline GOV-DOC-001 verdict script is empty")
        return script + "\n"

    def test_workflow_wiring_and_pr_gate_line_budget(self) -> None:
        pr_gate = (REPO_ROOT / ".github" / "workflows" / "pr-gate.yml").read_text(encoding="utf-8")
        self.assertLess(len(pr_gate.splitlines()), 1000, "pr-gate.yml must stay strictly under 1,000 lines")
        self.assertIn("id: seg_gov_doc_001", pr_gate)
        self.assertIn("run: bash scripts/ci/run_gov_doc_001_step.sh", pr_gate)

        # Ensure seg_gov_doc_001 does not skip pull_request:edited events.
        seg_gov_start = pr_gate.index("id: seg_gov_doc_001")
        seg_gov_end = pr_gate.index("id: seg_repository_hygiene", seg_gov_start)
        seg_gov_block = pr_gate[seg_gov_start:seg_gov_end]
        self.assertNotIn("github.event.action == 'edited'", seg_gov_block)

        # Wired in hard-blocking GOV-DOC-001 step, not advisory Repository hygiene.
        gov_step = (REPO_ROOT / "scripts" / "ci" / "run_gov_doc_001_step.sh").read_text(encoding="utf-8")
        self.assertIn("check_pr_size_guard.py", gov_step)
        self.assertIn("test_check_pr_size_guard.py", gov_step)
        seg456 = (REPO_ROOT / "scripts" / "ci" / "run_pr_gate_segments_456.sh").read_text(encoding="utf-8")
        self.assertNotIn("check_pr_size_guard.py", seg456)
        self.assertNotIn("test_check_pr_size_guard.py", seg456)

        # End-to-end verification that a seg_gov_doc_001 failure blocks the required verdict.
        verdict_script = REPO_ROOT / "scripts" / "ci" / "aggregate_gov_doc_001_verdict.sh"
        with tempfile.TemporaryDirectory() as verdict_tmp:
            summary_file = Path(verdict_tmp) / "step-summary.md"
            env = {
                "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
                "GITHUB_STEP_SUMMARY": str(summary_file),
            }
            if verdict_script.is_file():
                self.assertIn("OUT_GOV_DOC_001: ${{ steps.seg_gov_doc_001.outcome }}", pr_gate)
                env.update(
                    {
                        "OUT_PUSH_BEFORE": "success",
                        "OUT_SETUP_PYTHON": "success",
                        "OUT_PYTHON_DEPS": "success",
                        "OUT_APR_DSSE_GATE": "success",
                        "OUT_PR_CONTEXT": "success",
                        "OUT_GOV_DOC_001": "failure",
                        "OUT_REPO_HYGIENE": "success",
                        "OUT_MANIFEST_SCHEMA": "success",
                        "OUT_UPLOAD_PCT": "success",
                        "OUT_GOV_DOC_002": "success",
                        "OUT_PURE_ARCH": "success",
                        "OUT_WORK_ITEM_CLAIM": "success",
                        "OUT_CM18_03": "success",
                        "OUT_PROT_RECORDS": "success",
                        "OUT_ACTIONLINT": "success",
                        "OUT_ZIZMOR": "success",
                    }
                )
                cmd = ["bash", str(verdict_script)]
            else:
                self.assertIn("GOV-DOC-001=${{ steps.seg_gov_doc_001.outcome }}", pr_gate)
                inline_script = self._extract_inline_verdict_script(pr_gate)
                inline_script = inline_script.replace("${{ steps.seg_gov_doc_001.outcome }}", "failure")
                inline_script = re.sub(r"\$\{\{\s*steps\.[^}]+\}\}", "success", inline_script)
                self.assertNotIn("${{", inline_script, "unsubstituted GitHub expression in inline verdict script")
                cmd = ["bash", "-c", inline_script]

            verdict = subprocess.run(
                cmd,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            self.assertEqual(verdict.returncode, 1, f"expected hard-gate block, got rc={verdict.returncode}")
            self.assertIn("GOV-DOC-001 (failure)", verdict.stdout + verdict.stderr)

        reach_wf = (REPO_ROOT / ".github" / "workflows" / "test-reachability.yml").read_text(encoding="utf-8")
        self.assertIn("check_pr_size_guard.py", reach_wf)
        self.assertIn("test_check_pr_size_guard.py", reach_wf)

    def test_mirror_paths_excluded_from_logical_file_limit(self) -> None:
        self.assertTrue(guard.is_mirror_path("docs/en/00-governance/design-principles.md"))
        self.assertTrue(guard.is_mirror_path("docs/zh-CN/00-governance/design-principles.md"))
        self.assertFalse(guard.is_mirror_path("00-governance/design-principles.md"))
        self.assertFalse(guard.is_mirror_path("scripts/ci/check_pr_size_guard.py"))


if __name__ == "__main__":
    unittest.main()
