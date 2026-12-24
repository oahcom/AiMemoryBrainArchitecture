#!/usr/bin/env python3
"""Contract unit tests for scripts/ci/check_branch_freshness.py.

Exercises real temporary Git repositories via subprocess (using sys.executable
with explicit timeouts) plus direct helper boundary checks, using Python
standard library modules only.
"""

from __future__ import annotations

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
GATE_SCRIPT = SCRIPTS_DIR / "ci" / "check_branch_freshness.py"

for _import_dir in (str(SCRIPTS_DIR / "ci"), str(SCRIPTS_DIR)):
    if _import_dir not in sys.path:
        sys.path.insert(0, _import_dir)

import check_bilingual_docs  # noqa: E402
import check_branch_freshness as gate  # noqa: E402

SUBPROCESS_TIMEOUT_S = 30


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=repo,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=True,
        timeout=SUBPROCESS_TIMEOUT_S,
    )
    return proc.stdout.strip()


def _write_file(repo: Path, rel_path: str, content: str) -> None:
    target = repo / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8", newline="\n")


def _commit_all(repo: Path, message: str) -> str:
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", message)
    return _git(repo, "rev-parse", "HEAD")


def _init_minimal_repo(tmp_dir: Path) -> Path:
    """Create a lightweight real git repo containing the gate and its stdlib deps."""
    repo = tmp_dir / "repo"
    (repo / "scripts" / "ci").mkdir(parents=True)
    shutil.copy2(GATE_SCRIPT, repo / "scripts" / "ci" / GATE_SCRIPT.name)
    shutil.copy2(
        SCRIPTS_DIR / "check_bilingual_docs.py",
        repo / "scripts" / "check_bilingual_docs.py",
    )
    for helper in sorted(SCRIPTS_DIR.glob("bilingual_*.py")):
        shutil.copy2(helper, repo / "scripts" / helper.name)

    # check_bilingual_docs validates NORMATIVE_ROOTS dirs and EMBEDDED_BILINGUAL_SOURCES
    # files on disk at import time; keep them tracked so branch switches preserve them.
    for root_name in sorted(check_bilingual_docs.NORMATIVE_ROOTS):
        _write_file(repo, f"{root_name}/.gitkeep", "")
    for rel_source in sorted(check_bilingual_docs.EMBEDDED_BILINGUAL_SOURCES):
        _write_file(repo, rel_source, "embedded bilingual fixture\n")

    _write_file(repo, "00-governance/policy.md", "policy v1\n")
    _write_file(repo, "docs/en/guide.md", "guide en v1\n")
    _write_file(repo, "docs/zh-CN/guide.md", "guide zh v1\n")
    _write_file(repo, "scripts/ci/probe_gate.py", "# probe v1\n")
    _write_file(repo, "README.md", "readme v1\n")

    _git(repo, "init", "-q", "-b", "main", ".")
    _git(repo, "config", "user.email", "contract-test@example.invalid")
    _git(repo, "config", "user.name", "contract-test")
    _git(repo, "config", "commit.gpgsign", "false")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "initial base")
    return repo


def _run_gate(
    repo: Path,
    base_sha: str | None,
    head_sha: str | None,
) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    if base_sha is None:
        env.pop("BASE_SHA", None)
    else:
        env["BASE_SHA"] = base_sha
    if head_sha is None:
        env.pop("HEAD_SHA", None)
    else:
        env["HEAD_SHA"] = head_sha
    return subprocess.run(
        [sys.executable, "-S", str(repo / "scripts" / "ci" / GATE_SCRIPT.name)],
        cwd=repo,
        env=env,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        timeout=SUBPROCESS_TIMEOUT_S,
    )


class TestBranchFreshnessHelpers(unittest.TestCase):
    def test_guarded_roots_include_normative_bilingual_and_ci(self) -> None:
        self.assertIn("00-governance", gate.GUARDED_ROOTS)
        self.assertIn("14-ai-development", gate.GUARDED_ROOTS)
        self.assertIn("docs/en", gate.GUARDED_ROOTS)
        self.assertIn("docs/zh-CN", gate.GUARDED_ROOTS)
        self.assertIn("scripts/ci", gate.GUARDED_ROOTS)

    def test_names_parses_nul_separated_paths_preserving_spaces(self) -> None:
        raw = "\0docs/en/file with spaces.md\0\0scripts/ci/check.py\0README.md\0"
        self.assertEqual(
            gate.names(raw),
            {"docs/en/file with spaces.md", "scripts/ci/check.py", "README.md"},
        )
        self.assertEqual(gate.names(""), set())
        self.assertEqual(gate.names("\0\0"), set())

    def test_is_guarded_exact_and_prefix_boundaries(self) -> None:
        for guarded_path in (
            "00-governance",
            "00-governance/policy.md",
            "14-ai-development/sub/file.yaml",
            "docs/en",
            "docs/en/00-governance/spec.md",
            "docs/zh-CN",
            "docs/zh-CN/00-governance/spec.md",
            "scripts/ci",
            "scripts/ci/check_branch_freshness.py",
        ):
            with self.subTest(guarded=guarded_path):
                self.assertTrue(gate.is_guarded(guarded_path))

        for unguarded_path in (
            "",
            "README.md",
            "00-governance-extra/file.md",
            "docs/english/spec.md",
            "docs/zh-CN-alt/spec.md",
            "docs/other.md",
            "scripts/ci-extra/tool.py",
            "scripts/check_bilingual_docs.py",
            "tests/ci/fast_track/test_check_branch_freshness_contract.py",
        ):
            with self.subTest(unguarded=unguarded_path):
                self.assertFalse(gate.is_guarded(unguarded_path))

    def test_undecidable_emits_error_and_returns_two(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = gate.undecidable("test reason")
        self.assertEqual(code, 2)
        self.assertIn(
            "::error::branch freshness cannot be determined: test reason",
            buf.getvalue(),
        )


class TestBranchFreshnessContract(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="cbf-contract-")
        self.tmp_path = Path(self._tmp.name)
        self.repo = _init_minimal_repo(self.tmp_path)
        self.base0 = _git(self.repo, "rev-parse", "HEAD")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_missing_or_blank_shas_fail_closed_exit_2(self) -> None:
        cases = [
            (None, None),
            ("", ""),
            ("   ", self.base0),
            (self.base0, "   "),
            (None, self.base0),
            (self.base0, None),
        ]
        for base_sha, head_sha in cases:
            with self.subTest(base_sha=base_sha, head_sha=head_sha):
                res = _run_gate(self.repo, base_sha, head_sha)
                self.assertEqual(res.returncode, 2)
                self.assertIn("BASE_SHA and HEAD_SHA are both required", res.stdout)

    def test_unknown_sha_fails_closed_exit_2(self) -> None:
        zero_sha = "0" * 40
        res_base = _run_gate(self.repo, zero_sha, self.base0)
        self.assertEqual(res_base.returncode, 2)
        self.assertIn("branch freshness cannot be determined", res_base.stdout)
        self.assertIn("fetch-depth must be 0", res_base.stdout)

        res_head = _run_gate(self.repo, self.base0, zero_sha)
        self.assertEqual(res_head.returncode, 2)
        self.assertIn("branch freshness cannot be determined", res_head.stdout)

    def test_unrelated_orphan_history_fails_closed_exit_2(self) -> None:
        _git(self.repo, "checkout", "--orphan", "unrelated")
        _git(self.repo, "rm", "-rfq", ".")
        _write_file(self.repo, "orphan.txt", "orphan\n")
        orphan_sha = _commit_all(self.repo, "orphan root")

        # Switch back to main so the script and import-time fixtures exist on disk.
        _git(self.repo, "checkout", "-q", "main")
        res = _run_gate(self.repo, self.base0, orphan_sha)
        self.assertEqual(res.returncode, 2)
        self.assertIn("no merge base for", res.stdout)

    def test_fresh_same_commit_linear_and_merge_commit_pass_exit_0(self) -> None:
        # Identical BASE and HEAD with surrounding whitespace trimmed.
        res_same = _run_gate(self.repo, f"  {self.base0} ", f"\t{self.base0}\n")
        self.assertEqual(res_same.returncode, 0)
        self.assertIn(
            f"fresh: {self.base0[:9]} is an ancestor of {self.base0[:9]}",
            res_same.stdout,
        )

        # Linear descendant modifying a guarded file.
        _git(self.repo, "checkout", "-q", "-b", "linear", self.base0)
        _write_file(self.repo, "00-governance/policy.md", "policy linear\n")
        linear_head = _commit_all(self.repo, "linear guarded edit")
        res_linear = _run_gate(self.repo, self.base0, linear_head)
        self.assertEqual(res_linear.returncode, 0)
        self.assertIn("fresh:", res_linear.stdout)

        # Advance main and merge latest main into feature branch (--no-ff).
        _git(self.repo, "checkout", "-q", "main")
        _write_file(self.repo, "docs/en/guide.md", "guide en v2\n")
        main_v2 = _commit_all(self.repo, "main advances")

        _git(self.repo, "checkout", "-q", "-b", "merged", self.base0)
        _write_file(self.repo, "docs/zh-CN/guide.md", "guide zh pr\n")
        _commit_all(self.repo, "pr zh edit")
        _git(self.repo, "merge", "-q", "--no-ff", "-m", "merge latest main", main_v2)
        merged_head = _git(self.repo, "rev-parse", "HEAD")

        res_merged = _run_gate(self.repo, main_v2, merged_head)
        self.assertEqual(res_merged.returncode, 0)
        self.assertIn(
            f"fresh: {main_v2[:9]} is an ancestor of {merged_head[:9]}",
            res_merged.stdout,
        )

    def test_stale_merge_of_older_base_reports_remaining_behind_commits(self) -> None:
        _write_file(self.repo, "docs/en/guide.md", "guide base v2\n")
        base1 = _commit_all(self.repo, "base v2")
        _write_file(self.repo, "README.md", "readme base v3\n")
        base2 = _commit_all(self.repo, "base v3 unguarded")

        _git(self.repo, "checkout", "-q", "-b", "pr-stale-merge", self.base0)
        _write_file(self.repo, "docs/zh-CN/guide.md", "guide zh pr\n")
        _commit_all(self.repo, "pr zh change")
        _git(self.repo, "merge", "-q", "--no-ff", "-m", "merge older base", base1)
        merged_stale_head = _git(self.repo, "rev-parse", "HEAD")

        res = _run_gate(self.repo, base2, merged_stale_head)
        self.assertEqual(res.returncode, 0)
        self.assertIn(
            f"stale: 1 commit(s) behind {base2[:9]}, merge_base {base1[:9]}",
            res.stdout,
        )
        self.assertIn("no overlapping guarded paths were found", res.stdout)

    def test_stale_unguarded_overlap_warns_and_passes_exit_0(self) -> None:
        _write_file(self.repo, "README.md", "readme base v2\n")
        _commit_all(self.repo, "base readme v2")
        _write_file(self.repo, "docs/en/added_on_base.md", "new base doc\n")
        base2 = _commit_all(self.repo, "base adds hidden doc")

        _git(self.repo, "checkout", "-q", "-b", "pr-unguarded", self.base0)
        _write_file(self.repo, "README.md", "readme pr\n")
        pr_head = _commit_all(self.repo, "pr readme")

        res = _run_gate(self.repo, base2, pr_head)
        self.assertEqual(res.returncode, 0)
        self.assertIn(
            f"stale: 2 commit(s) behind {base2[:9]}, merge_base {self.base0[:9]}",
            res.stdout,
        )
        self.assertIn("both-sides: README.md", res.stdout)
        self.assertIn("hidden: docs/en/added_on_base.md", res.stdout)
        self.assertIn("::warning::branch is 2 commit(s) behind", res.stdout)
        self.assertIn("no overlapping guarded paths were found", res.stdout)

    def test_stale_disjoint_guarded_paths_pass_with_warning(self) -> None:
        _write_file(self.repo, "00-governance/policy.md", "policy base v2\n")
        base1 = _commit_all(self.repo, "base policy edit")

        _git(self.repo, "checkout", "-q", "-b", "pr-disjoint", self.base0)
        _write_file(self.repo, "scripts/ci/probe_gate.py", "# probe pr\n")
        pr_head = _commit_all(self.repo, "pr edits different guarded path")

        res = _run_gate(self.repo, base1, pr_head)
        self.assertEqual(res.returncode, 0)
        self.assertIn("::warning::", res.stdout)
        self.assertIn("no overlapping guarded paths were found", res.stdout)
        self.assertNotIn("both-sides:", res.stdout)

    def test_stale_overlapping_guarded_roots_fail_exit_1(self) -> None:
        targets = [
            "00-governance/policy.md",
            "docs/en/guide.md",
            "docs/zh-CN/guide.md",
            "scripts/ci/probe_gate.py",
        ]
        for path in targets:
            _write_file(self.repo, path, "base change\n")
        base1 = _commit_all(self.repo, "base modifies all guarded classes")

        for idx, path in enumerate(targets):
            with self.subTest(guarded_path=path):
                _git(self.repo, "checkout", "-q", "-b", f"pr-g-{idx}", self.base0)
                _write_file(self.repo, path, "pr change\n")
                pr_head = _commit_all(self.repo, f"pr modifies {path}")

                res = _run_gate(self.repo, base1, pr_head)
                self.assertEqual(res.returncode, 1)
                self.assertIn("overlaps 1 guarded path(s) changed on base", res.stdout)
                self.assertIn(f"  both-sides: {path}", res.stdout)
                self.assertIn(f"  guarded: {path}", res.stdout)

    def test_base_deletion_of_guarded_file_blocks_stale_pr_modification(self) -> None:
        _git(self.repo, "rm", "-q", "docs/en/guide.md")
        base_deleted = _commit_all(self.repo, "base deletes guarded doc")

        _git(self.repo, "checkout", "-q", "-b", "pr-mod-deleted", self.base0)
        _write_file(self.repo, "docs/en/guide.md", "stale pr edit\n")
        pr_head = _commit_all(self.repo, "pr edits deleted guarded doc")

        res = _run_gate(self.repo, base_deleted, pr_head)
        self.assertEqual(res.returncode, 1)
        self.assertIn("  guarded: docs/en/guide.md", res.stdout)
        # AMR diagnostic excludes base-side deletions while base_changed catches them.
        self.assertNotIn("  both-sides: docs/en/guide.md", res.stdout)

    def test_pr_deletion_of_guarded_file_blocks_when_base_modified_it(self) -> None:
        _write_file(self.repo, "00-governance/policy.md", "policy updated on base\n")
        base1 = _commit_all(self.repo, "base updates policy")

        _git(self.repo, "checkout", "-q", "-b", "pr-deletes-policy", self.base0)
        _git(self.repo, "rm", "-q", "00-governance/policy.md")
        pr_head = _commit_all(self.repo, "pr deletes policy")

        res = _run_gate(self.repo, base1, pr_head)
        self.assertEqual(res.returncode, 1)
        self.assertIn("  guarded: 00-governance/policy.md", res.stdout)
        self.assertIn("  both-sides: 00-governance/policy.md", res.stdout)

    def test_base_rename_blocks_overlap_on_both_old_and_new_guarded_paths(self) -> None:
        _git(self.repo, "mv", "docs/en/guide.md", "docs/en/guide_renamed.md")
        base_renamed = _commit_all(self.repo, "base renames guarded doc")

        # PR modifies old path.
        _git(self.repo, "checkout", "-q", "-b", "pr-old-path", self.base0)
        _write_file(self.repo, "docs/en/guide.md", "pr edits old path\n")
        pr_old = _commit_all(self.repo, "pr edits old path")
        res_old = _run_gate(self.repo, base_renamed, pr_old)
        self.assertEqual(res_old.returncode, 1)
        self.assertIn("  guarded: docs/en/guide.md", res_old.stdout)

        # PR independently creates new path.
        _git(self.repo, "checkout", "-q", "-b", "pr-new-path", self.base0)
        _write_file(self.repo, "docs/en/guide_renamed.md", "pr creates new path\n")
        pr_new = _commit_all(self.repo, "pr creates new path")
        res_new = _run_gate(self.repo, base_renamed, pr_new)
        self.assertEqual(res_new.returncode, 1)
        self.assertIn("  guarded: docs/en/guide_renamed.md", res_new.stdout)

    def test_guarded_path_with_spaces_is_detected_via_nul_delimited_diff(self) -> None:
        spaced = "docs/en/spec with spaces.md"
        _write_file(self.repo, spaced, "v1\n")
        base_with_spaced = _commit_all(self.repo, "add spaced doc")

        _write_file(self.repo, spaced, "v2 on base\n")
        base_next = _commit_all(self.repo, "base updates spaced doc")

        _git(self.repo, "checkout", "-q", "-b", "pr-spaced", base_with_spaced)
        _write_file(self.repo, spaced, "v2 on pr\n")
        pr_head = _commit_all(self.repo, "pr updates spaced doc")

        res = _run_gate(self.repo, base_next, pr_head)
        self.assertEqual(res.returncode, 1)
        self.assertIn(f"  guarded: {spaced}", res.stdout)
        self.assertIn(f"  both-sides: {spaced}", res.stdout)

    def test_more_than_twenty_conflicting_guarded_paths_truncates_output(self) -> None:
        paths = [f"docs/en/bulk_{i:02d}.md" for i in range(22)]
        for path in paths:
            _write_file(self.repo, path, "base bulk\n")
        base_bulk = _commit_all(self.repo, "base adds 22 guarded docs")

        _git(self.repo, "checkout", "-q", "-b", "pr-bulk", self.base0)
        for path in paths:
            _write_file(self.repo, path, "pr bulk\n")
        pr_bulk = _commit_all(self.repo, "pr adds same 22 guarded docs")

        res = _run_gate(self.repo, base_bulk, pr_bulk)
        self.assertEqual(res.returncode, 1)
        self.assertIn("overlaps 22 guarded path(s) changed on base", res.stdout)
        guarded_lines = [
            line for line in res.stdout.splitlines() if line.startswith("  guarded: ")
        ]
        self.assertEqual(len(guarded_lines), 20)
        self.assertIn("  ... and 2 more", res.stdout)


if __name__ == "__main__":
    unittest.main()
