#!/usr/bin/env python3
"""Regression tests for the base-anchored gate ratchet."""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

GATE = Path(__file__).resolve().parent / "gate_ratchet.py"
REPO_ROOT = Path(__file__).resolve().parents[2]
GATES_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "gates.yml"
BILINGUAL_BASELINE = (
    REPO_ROOT / "scripts" / "ci" / "baselines" / "bilingual-docs.txt"
)
MANIFEST_BASELINE = (
    REPO_ROOT / "scripts" / "ci" / "baselines" / "manifest-blob-pins.txt"
)

BASELINES = {
    "bilingual-docs": "scripts/ci/baselines/bilingual-docs.txt",
    "manifest-blob-pins": (
        "scripts/ci/baselines/manifest-blob-pins.txt"
    ),
}

STATED_COUNT = re.compile(
    r"^[ \t]*#[ \t]*GOV-DOC-001 full scan:[ \t]*(\d+)[ \t]+normative paths",
    re.MULTILINE,
)

_STRIPPED_CI_ENV_PREFIXES = ("GITHUB_", "PR_", "MERGE_GROUP_", "SEG4_")
_STRIPPED_CI_ENV_KEYS = frozenset(
    {
        "HEAD_SHA",
        "BASE_SHA",
        "BASE_REF",
        "BASELINE_REF",
        "EVENT_NAME",
        "EVENT_BEFORE",
        "PUSH_BEFORE",
        "CANDIDATE_SHA",
        "DOC_LINK_BASELINE",
    }
)


def _clean_ci_env(**overrides: str) -> dict[str, str]:
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(_STRIPPED_CI_ENV_PREFIXES)
        and k not in _STRIPPED_CI_ENV_KEYS
    }
    env.update(overrides)
    return env


def baseline_entries(content: str) -> list[str]:
    return sorted({
        line.strip()
        for line in content.splitlines()
        if line.strip() and not line.strip().startswith("#")
    })


def python(*body: str) -> str:
    statements = "; ".join(body)
    return f'"{sys.executable}" -c "{statements}"'


def git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=repo,
        capture_output=True,
        text=True,
    )
    if proc.returncode:
        raise AssertionError(proc.stderr)
    return proc.stdout.strip()


def make_repo(
    base_text: str,
    candidate_text: str | None = None,
    *,
    baseline_id: str = "bilingual-docs",
    create_base_file: bool = True,
) -> tuple[tempfile.TemporaryDirectory, Path, str]:
    tmp = tempfile.TemporaryDirectory()
    repo = Path(tmp.name)
    git(repo, "init")
    git(repo, "config", "user.email", "ratchet-test@example.invalid")
    git(repo, "config", "user.name", "Ratchet Test")

    path = repo / BASELINES[baseline_id]
    path.parent.mkdir(parents=True, exist_ok=True)
    if create_base_file:
        path.write_text(base_text, encoding="utf-8")
        git(repo, "add", BASELINES[baseline_id])
    git(repo, "commit", "--allow-empty", "-m", "base")
    base_ref = git(repo, "rev-parse", "HEAD")

    if candidate_text is not None:
        path.write_text(candidate_text, encoding="utf-8")

    return tmp, repo, base_ref


def run_gate(
    base_text: str,
    candidate_text: str,
    command: str,
    *,
    baseline_id: str = "bilingual-docs",
    baseline_path: str | None = None,
    base_ref_override: str | None = None,
    create_base_file: bool = True,
) -> subprocess.CompletedProcess[str]:
    tmp, repo, base_ref = make_repo(
        base_text,
        candidate_text,
        baseline_id=baseline_id,
        create_base_file=create_base_file,
    )
    try:
        path = baseline_path or BASELINES[baseline_id]
        return subprocess.run(
            [
                sys.executable,
                str(GATE),
                "--baseline-ref",
                base_ref_override or base_ref,
                "--baseline-id",
                baseline_id,
                "--baseline",
                path,
                "--format",
                "paths",
                "--command",
                command,
            ],
            cwd=repo,
            capture_output=True,
            text=True,
        )
    finally:
        tmp.cleanup()


class GateRatchetTests(unittest.TestCase):
    def test_empty_baseline_with_nonzero_exit_and_no_output_fails(self):
        proc = run_gate(
            "# no entries\n",
            "# no entries\n",
            python("import sys", "sys.exit(1)"),
        )
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("without printing any item", proc.stdout)
        self.assertNotIn("PASS", proc.stdout)

    def test_empty_baseline_with_clean_exit_and_no_output_passes(self):
        proc = run_gate(
            "# no entries\n",
            "# no entries\n",
            python("import sys", "sys.exit(0)"),
        )
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("PASS", proc.stdout)

    def test_reported_failure_outside_the_baseline_is_a_regression(self):
        proc = run_gate(
            "a.md\n",
            "a.md\n",
            python("print('b.md')", "import sys", "sys.exit(1)"),
        )
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("ratchet regression", proc.stdout)

    def test_exact_match_with_nonzero_exit_still_passes(self):
        proc = run_gate(
            "a.md\n",
            "a.md\n",
            python("print('a.md')", "import sys", "sys.exit(1)"),
        )
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("PASS", proc.stdout)

    def test_baseline_item_that_no_longer_fails_is_stale(self):
        proc = run_gate(
            "a.md\n",
            "a.md\n",
            python("import sys", "sys.exit(0)"),
        )
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("lower the candidate baseline", proc.stdout)

    def test_exit_status_outside_zero_one_is_incomplete(self):
        # A wrapped command that cannot produce a comparable failure set is
        # INCOMPLETE (exit 2), not a ratchet FAIL (exit 1): the two mean
        # different things to the calling workflow.
        proc = run_gate(
            "a.md\n",
            "a.md\n",
            python("print('a.md')", "import sys", "sys.exit(2)"),
        )
        self.assertEqual(proc.returncode, 2, proc.stdout)
        self.assertIn("INCOMPLETE: wrapped command exited 2", proc.stdout)


class ItemFidelityTests(unittest.TestCase):
    def test_two_failures_on_one_path_stay_two_items(self):
        proc = run_gate(
            "a.md\n",
            "a.md\n",
            python(
                "print('a.md -> missing docs/en/a.md')",
                "print('a.md -> missing docs/zh-CN/a.md')",
                "import sys",
                "sys.exit(1)",
            ),
        )
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertEqual(
            proc.stdout.count("::error::ratchet regression"), 1, proc.stdout
        )
        self.assertIn("a.md -> missing docs/zh-CN/a.md", proc.stdout)

    def test_a_detail_change_is_a_regression_not_a_match(self):
        proc = run_gate(
            "a.md -> missing docs/en/a.md\n",
            "a.md -> missing docs/en/a.md\n",
            python(
                "print('a.md -> missing docs/zh-CN/a.md')",
                "import sys",
                "sys.exit(1)",
            ),
        )
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("ratchet regression", proc.stdout)
        self.assertIn("a.md -> missing docs/zh-CN/a.md", proc.stdout)

    def test_both_details_recorded_in_the_baseline_pass(self):
        entries = "a.md -> x\na.md -> y\n"
        proc = run_gate(
            entries,
            entries,
            python(
                "print('a.md -> x')",
                "print('a.md -> y')",
                "import sys",
                "sys.exit(1)",
            ),
        )
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("current=2 regressions=0 remaining_fixed=0", proc.stdout)

    def test_item_wearing_a_verdict_prefix_is_not_dropped(self):
        item = "OK 00-governance/a.md has no counterpart"
        proc = run_gate(
            "# nothing baselined\n",
            "# nothing baselined\n",
            python("print(" + repr(item) + ")", "import sys", "sys.exit(1)"),
        )
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("ratchet regression", proc.stdout)
        self.assertIn(item, proc.stdout)

    def test_baselined_item_wearing_a_verdict_prefix_is_matched(self):
        item = "OK 00-governance/a.md has no counterpart\n"
        proc = run_gate(
            item,
            item,
            python("print(" + repr(item.strip()) + ")",
                   "import sys", "sys.exit(1)"),
        )
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("PASS", proc.stdout)

    def test_verdict_and_count_lines_are_still_not_items(self):
        proc = run_gate(
            "# nothing baselined\n",
            "# nothing baselined\n",
            python(
                "print('PASS')",
                "print('OK')",
                "print('FAILED (failures=2)')",
                "print('Ran 12 tests in 0.031s')",
                "print('GOV-DOC-001 full scan: 914 in-scope Markdown files; "
                "377 exempt; 77 violations.')",
                "import sys",
                "sys.exit(1)",
            ),
        )
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("current=0", proc.stdout)
        self.assertIn("without printing any item", proc.stdout)

    def test_a_name_that_starts_with_a_verdict_word_is_still_an_item(self):
        proc = run_gate(
            "# nothing baselined\n",
            "# nothing baselined\n",
            python("print('OK_STATUS')", "import sys", "sys.exit(1)"),
        )
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("ratchet regression", proc.stdout)
        self.assertIn("OK_STATUS", proc.stdout)


class BaseAnchoringTests(unittest.TestCase):
    """Issue #1462: a candidate must not author its own exemptions."""

    def test_t_a_identical_base_and_candidate_baseline_passes(self):
        proc = run_gate(
            "existing.md\n",
            "existing.md\n",
            python("print('existing.md')", "import sys", "sys.exit(1)"),
        )
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("PASS", proc.stdout)

    def test_t_b_removing_a_fixed_entry_is_legal_debt_repayment(self):
        proc = run_gate(
            "existing.md\n",
            "",
            python("import sys", "sys.exit(0)"),
        )
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("removed=1", proc.stdout)
        self.assertIn("baseline debt retired: existing.md", proc.stdout)

    def test_t_c_adding_an_entry_fails_and_names_the_original_line(self):
        added = "forged-exemption.md -> accepted"
        proc = run_gate(
            "existing.md\n",
            "existing.md\n" + added + "\n",
            python("import sys", "sys.exit(0)"),
        )
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("unauthorized baseline addition", proc.stdout)
        self.assertIn(added, proc.stdout)

    def test_t_d_added_failure_and_added_baseline_still_fails(self):
        added = "MISMATCH forged/path.yaml declared=bad actual=good"
        proc = run_gate(
            "MISMATCH existing/path.yaml declared=bad actual=good\n",
            "MISMATCH existing/path.yaml declared=bad actual=good\n"
            + added + "\n",
            python(
                "print(" + repr(added) + ")",
                "import sys",
                "sys.exit(1)",
            ),
            baseline_id="manifest-blob-pins",
        )
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("unauthorized baseline addition", proc.stdout)
        self.assertIn(added, proc.stdout)
        self.assertNotIn("ratchet: PASS", proc.stdout)
        self.assertIn("wrapped-command-exit=1", proc.stdout)
        self.assertIn("wrapped-command-item: " + added, proc.stdout)

    def test_t_e_missing_base_ref_is_incomplete_exit_two(self):
        proc = run_gate(
            "existing.md\n",
            "existing.md\n",
            python("print('existing.md')", "import sys", "sys.exit(1)"),
            base_ref_override="does-not-exist",
        )
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("base ref is not an available commit", proc.stderr)

    def test_t_e_missing_path_in_base_is_incomplete_exit_two(self):
        tmp = tempfile.TemporaryDirectory()
        repo = Path(tmp.name)
        try:
            git(repo, "init")
            git(repo, "config", "user.email", "ratchet-test@example.invalid")
            git(repo, "config", "user.name", "Ratchet Test")
            git(repo, "commit", "--allow-empty", "-m", "base without baseline")
            base = git(repo, "rev-parse", "HEAD")
            candidate = repo / BASELINES["bilingual-docs"]
            candidate.parent.mkdir(parents=True)
            candidate.write_text("forged.md\n", encoding="utf-8")
            proc = subprocess.run(
                [
                    sys.executable, str(GATE),
                    "--baseline-ref", base,
                    "--baseline-id", "bilingual-docs",
                    "--baseline", BASELINES["bilingual-docs"],
                    "--command", python("print('forged.md')"),
                ],
                cwd=repo,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertIn("baseline path does not exist", proc.stderr)
        finally:
            tmp.cleanup()

    def test_t_f_candidate_cannot_switch_the_registered_baseline_path(self):
        proc = run_gate(
            "existing.md\n",
            "existing.md\n",
            python("print('existing.md')", "import sys", "sys.exit(1)"),
            baseline_path=BASELINES["manifest-blob-pins"],
        )
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("baseline path does not match registered", proc.stderr)

    def test_candidate_baseline_symlink_is_incomplete(self):
        tmp, repo, base = make_repo("existing.md\n", "existing.md\n")
        try:
            path = repo / BASELINES["bilingual-docs"]
            path.unlink()
            outside = repo / "outside.txt"
            outside.write_text("existing.md\n", encoding="utf-8")
            path.symlink_to(outside)
            proc = subprocess.run(
                [
                    sys.executable, str(GATE),
                    "--baseline-ref", base,
                    "--baseline-id", "bilingual-docs",
                    "--baseline", BASELINES["bilingual-docs"],
                    "--command", python("print('existing.md')"),
                ],
                cwd=repo,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertIn("must not be a symlink", proc.stderr)
        finally:
            tmp.cleanup()

    def test_comments_and_blank_lines_do_not_create_entries(self):
        proc = run_gate(
            "# header\n\nexisting.md\n",
            "# candidate header\n\nexisting.md\n\n",
            python("print('existing.md')", "import sys", "sys.exit(1)"),
        )
        self.assertEqual(proc.returncode, 0, proc.stdout)


class CommentedCountTests(unittest.TestCase):
    def test_stated_count_matches_baseline_entries(self):
        workflow = GATES_WORKFLOW.read_text(encoding="utf-8")
        baseline = BILINGUAL_BASELINE.read_text(encoding="utf-8")
        stated = STATED_COUNT.findall(workflow)
        self.assertEqual(len(stated), 1)
        self.assertEqual(
            int(stated[0]),
            len(baseline_entries(baseline)),
            "workflow count differs from bilingual baseline entry count",
        )


class BilingualPushBeforeValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.workflow = GATES_WORKFLOW.read_text(encoding="utf-8")

    def _extract_bilingual_push_before_script(self) -> str:
        start = self.workflow.index("      - name: Ratchet the GOV-DOC-001 full scan\n")
        run_marker = "        run: |\n"
        script_start = self.workflow.index(run_marker, start) + len(run_marker)
        after_anchor = self.workflow.index('          test -n "$BASELINE_REF" || {', script_start)
        end_marker = '          if ! git cat-file -e "${BASELINE_REF}^{commit}"'
        script_end = self.workflow.index(end_marker, after_anchor)
        lines = [
            line[10:] if line.startswith("          ") else line
            for line in self.workflow[script_start:script_end].splitlines()
        ]
        lines.append('echo "RESOLVED=${BASELINE_REF}"')
        return "\n".join(lines) + "\n"

    def _make_repo_with_origin_main(self) -> tuple[tempfile.TemporaryDirectory, Path, str, str]:
        tmp = tempfile.TemporaryDirectory()
        base_dir = Path(tmp.name)
        remote = base_dir / "remote.git"
        repo = base_dir / "work"
        subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True, text=True)
        subprocess.run(["git", "init", str(repo)], check=True, capture_output=True, text=True)
        git(repo, "config", "user.email", "ratchet-test@example.invalid")
        git(repo, "config", "user.name", "Ratchet Test")
        git(repo, "checkout", "-b", "main")
        (repo / "README.md").write_text("main\n", encoding="utf-8")
        git(repo, "add", "README.md")
        git(repo, "commit", "-m", "main base")
        main_sha = git(repo, "rev-parse", "HEAD")
        git(repo, "remote", "add", "origin", str(remote))
        git(repo, "push", "-u", "origin", "main")
        (repo / "branch.txt").write_text("branch\n", encoding="utf-8")
        git(repo, "add", "branch.txt")
        git(repo, "commit", "-m", "branch head")
        head_sha = git(repo, "rev-parse", "HEAD")
        lib_dest = repo / "scripts" / "ci" / "ci_segment_lib.sh"
        lib_dest.parent.mkdir(parents=True, exist_ok=True)
        lib_dest.write_text(
            (REPO_ROOT / "scripts" / "ci" / "ci_segment_lib.sh").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        return tmp, repo, main_sha, head_sha

    def test_rejects_non_all_zero_non_40_hex_push_before(self) -> None:
        script = self._extract_bilingual_push_before_script()
        self.assertIn("source scripts/ci/ci_segment_lib.sh", script)
        self.assertIn("resolve_push_before_value", script)
        tmp, repo, _, _ = self._make_repo_with_origin_main()
        try:
            for bad_ref in ("", "null", "HEAD~1", "0" * 39 + "g", "A" * 40):
                with self.subTest(bad_ref=bad_ref):
                    env = _clean_ci_env(GITHUB_EVENT_NAME="push", BASELINE_REF=bad_ref)
                    proc = subprocess.run(
                        ["bash", "-c", script],
                        cwd=repo,
                        env=env,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(proc.returncode, 2, proc.stderr)
                    self.assertIn("INCOMPLETE: push.before unavailable", proc.stderr)
        finally:
            tmp.cleanup()

    def test_accepts_ancestor_and_falls_back_for_zero_or_orphan_hex(self) -> None:
        script = self._extract_bilingual_push_before_script()
        tmp, repo, main_sha, _ = self._make_repo_with_origin_main()
        try:
            for ref, expected_notice in (
                ("0" * 40, "all-zero push before SHA"),
                ("f" * 40, "unresolvable or non-ancestor push before SHA"),
            ):
                with self.subTest(ref=ref):
                    env = _clean_ci_env(GITHUB_EVENT_NAME="push", BASELINE_REF=ref)
                    proc = subprocess.run(
                        ["bash", "-c", script],
                        cwd=repo,
                        env=env,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    self.assertIn(expected_notice, proc.stderr)
                    self.assertIn(f"RESOLVED={main_sha}", proc.stdout)

            env = _clean_ci_env(GITHUB_EVENT_NAME="push", BASELINE_REF=main_sha)
            proc = subprocess.run(
                ["bash", "-c", script],
                cwd=repo,
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertNotIn("Falling back", proc.stderr)
            self.assertIn(f"RESOLVED={main_sha}", proc.stdout)

            # Existing commit on a side branch (non-ancestor of HEAD) must trigger fallback
            git(repo, "checkout", "-b", "side-non-ancestor", main_sha)
            (repo / "side.txt").write_text("side\n", encoding="utf-8")
            git(repo, "add", "side.txt")
            git(repo, "commit", "-m", "side commit")
            side_sha = git(repo, "rev-parse", "HEAD")
            git(repo, "checkout", "main")
            env = _clean_ci_env(GITHUB_EVENT_NAME="push", BASELINE_REF=side_sha)
            proc = subprocess.run(["bash", "-c", script], cwd=repo, env=env, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("unresolvable or non-ancestor push before SHA", proc.stderr)
            self.assertIn(f"RESOLVED={main_sha}", proc.stdout)

            # Protected branches (main, release/*) must fail closed (exit 2) on orphan or non-ancestor before SHA
            for extra_env in (
                {"GITHUB_REF": "refs/heads/main"},
                {"GITHUB_REF_NAME": "main"},
                {"GITHUB_REF": "refs/heads/release/2026-12-13"},
                {"GITHUB_REF_NAME": "release/2026-12-13"},
            ):
                for bad_sha in ("f" * 40, side_sha):
                    env = _clean_ci_env(GITHUB_EVENT_NAME="push", BASELINE_REF=bad_sha, **extra_env)
                    proc = subprocess.run(["bash", "-c", script], cwd=repo, env=env, capture_output=True, text=True)
                    self.assertEqual(proc.returncode, 2, proc.stderr)
                    self.assertIn("protected branch", proc.stderr)

            git(repo, "push", "origin", "main")
            env = _clean_ci_env(GITHUB_EVENT_NAME="push", BASELINE_REF="f" * 40, GITHUB_REF="refs/heads/feat", GITHUB_REF_NAME="feat")
            proc = subprocess.run(["bash", "-c", script], cwd=repo, env=env, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertIn("self-anchors to HEAD", proc.stderr)

            # Missing origin/main must fail closed (exit 2)
            git(repo, "update-ref", "-d", "refs/remotes/origin/main")
            subprocess.run(["git", "--git-dir", str(repo.parent / "remote.git"), "update-ref", "-d", "refs/heads/main"], check=True)
            env = _clean_ci_env(GITHUB_EVENT_NAME="push", BASELINE_REF="f" * 40, GITHUB_REF="refs/heads/feat", GITHUB_REF_NAME="feat")
            proc = subprocess.run(["bash", "-c", script], cwd=repo, env=env, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertIn("INCOMPLETE:", proc.stderr)
        finally:
            tmp.cleanup()

    def test_pct_resolve_base_sources_ci_segment_lib(self) -> None:
        start = self.workflow.index("      - name: Resolve authoritative comparison base\n")
        end = self.workflow.index("      - name: Run prompt-to-commit trace regression tests\n", start)
        section = self.workflow[start:end]
        self.assertIn("source scripts/ci/ci_segment_lib.sh", section)
        self.assertIn("resolve_push_before_value", section)


class CiSegmentLibResolvePushBeforeTests(unittest.TestCase):
    def _run_lib(self, repo: Path, env_overrides: dict[str, str]):
        gh_out = repo / "github_output.txt"
        gh_out.write_text("", encoding="utf-8")
        gh_env = repo / "github_env.txt"
        gh_env.write_text("", encoding="utf-8")
        lib_path = Path(__file__).resolve().parent / "ci_segment_lib.sh"
        env = _clean_ci_env(
            GITHUB_OUTPUT=str(gh_out),
            GITHUB_ENV=str(gh_env),
            GITHUB_EVENT_NAME="push",
            GITHUB_REF="refs/heads/release-staging/2026-12-13",
            GITHUB_REF_NAME="release-staging/2026-12-13",
        )
        env.update(env_overrides)
        proc = subprocess.run(
            ["bash", "-c", f"source '{lib_path}' && resolve_push_before_sha"],
            cwd=str(repo),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        return proc, gh_out.read_text(encoding="utf-8")

    def _init_repo(self) -> tuple[tempfile.TemporaryDirectory, Path, str, str]:
        td = tempfile.TemporaryDirectory()
        repo = Path(td.name)
        subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
        (repo / "a.txt").write_text("base\n", encoding="utf-8")
        subprocess.run(["git", "add", "a.txt"], cwd=repo, check=True)
        subprocess.run(["git", "commit", "-m", "base"], cwd=repo, check=True, capture_output=True)
        base_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
        subprocess.run(["git", "update-ref", "refs/remotes/origin/main", base_sha], cwd=repo, check=True)
        subprocess.run(["git", "checkout", "-b", "release-staging/2026-12-13"], cwd=repo, check=True, capture_output=True)
        (repo / "b.txt").write_text("feat\n", encoding="utf-8")
        subprocess.run(["git", "add", "b.txt"], cwd=repo, check=True)
        subprocess.run(["git", "commit", "-m", "feat"], cwd=repo, check=True, capture_output=True)
        head_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
        return td, repo, base_sha, head_sha

    def test_orphan_before_falls_back_to_merge_base(self):
        td, repo, base_sha, _ = self._init_repo()
        try:
            proc, out = self._run_lib(repo, {"EVENT_BEFORE": "deadbeef" * 5})
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn(f"before_sha={base_sha}", out)
        finally:
            td.cleanup()

    def test_main_branch_refuses_fallback(self):
        td, repo, base_sha, _ = self._init_repo()
        try:
            subprocess.run(["git", "checkout", "main"], cwd=repo, check=True, capture_output=True)
            proc, _ = self._run_lib(repo, {
                "EVENT_BEFORE": "0" * 40,
                "GITHUB_REF": "refs/heads/main",
                "GITHUB_REF_NAME": "main",
            })
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertIn("refusing origin/main fallback", proc.stderr)
        finally:
            td.cleanup()

    def test_release_branch_fails_closed_on_orphan_before(self):
        td, repo, _, _ = self._init_repo()
        try:
            proc, _ = self._run_lib(repo, {
                "EVENT_BEFORE": "deadbeef" * 5,
                "GITHUB_REF": "refs/heads/release/2026-12-13",
                "GITHUB_REF_NAME": "release/2026-12-13",
            })
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertIn("unavailable on protected branch", proc.stderr)
        finally:
            td.cleanup()

    def test_force_pushed_release_staging_rejects_empty_or_malformed_before(self):
        td, repo, _, _ = self._init_repo()
        try:
            for bad_before in ("", "null", "HEAD~1", "0" * 39 + "g", "A" * 40):
                with self.subTest(bad_before=bad_before):
                    proc, _ = self._run_lib(
                        repo,
                        {
                            "EVENT_BEFORE": bad_before,
                            "EVENT_FORCED": "true",
                            "REF_NAME": "release-staging/2026-12-18",
                        },
                    )
                    self.assertEqual(proc.returncode, 2, proc.stderr)
                    self.assertIn("INCOMPLETE: push.before unavailable", proc.stderr)
        finally:
            td.cleanup()

    def test_force_pushed_release_staging_allows_valid_40hex_fallback(self):
        td, repo, base_sha, _ = self._init_repo()
        try:
            proc, out = self._run_lib(
                repo,
                {
                    "EVENT_BEFORE": "deadbeef" * 5,
                    "EVENT_FORCED": "true",
                    "REF_NAME": "release-staging/2026-12-18",
                },
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn(f"before_sha={base_sha}", out)
        finally:
            td.cleanup()


def main() -> None:
    for path in (
        GATES_WORKFLOW,
        BILINGUAL_BASELINE,
        MANIFEST_BASELINE,
        GATE,
    ):
        try:
            path.read_text(encoding="utf-8")
        except OSError as exc:
            print(f"INCOMPLETE: {exc}", file=sys.stderr)
            sys.exit(2)
    unittest.main()


if __name__ == "__main__":
    main()
