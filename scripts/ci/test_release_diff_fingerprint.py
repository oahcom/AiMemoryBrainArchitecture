#!/usr/bin/env python3
"""Unit tests for scripts/ci/release_diff_fingerprint.py using real Git repos."""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release_diff_fingerprint as fp_mod


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def _init_repo(repo: Path) -> None:
    _git(repo, "init", "-b", "release/2026-12-14")
    _git(repo, "config", "user.name", "CI Test")
    _git(repo, "config", "user.email", "ci-test@example.com")
    _git(repo, "config", "commit.gpgsign", "false")


def _commit_file(repo: Path, rel_path: str, content: str, message: str) -> str:
    target = repo / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    _git(repo, "add", rel_path)
    _git(repo, "commit", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


class ReleaseDiffFingerprintTests(unittest.TestCase):
    def test_normalize_and_match_enforce_16_to_64_hex_bounds(self) -> None:
        self.assertEqual(fp_mod.normalize_diff_fingerprint("a" * 15), "")
        self.assertEqual(fp_mod.normalize_diff_fingerprint("A" * 16), "a" * 16)
        self.assertEqual(fp_mod.normalize_diff_fingerprint("0123456789ABCDEF" * 2), "0123456789abcdef" * 2)
        self.assertEqual(fp_mod.normalize_diff_fingerprint("f" * 64), "f" * 64)
        self.assertEqual(fp_mod.normalize_diff_fingerprint("f" * 65), "")
        self.assertEqual(fp_mod.normalize_diff_fingerprint("g" * 32), "")
        self.assertEqual(fp_mod.normalize_diff_fingerprint(None), "")

        self.assertTrue(fp_mod.pr_diff_fingerprint_matches("A" * 32, "a" * 32))
        self.assertFalse(fp_mod.pr_diff_fingerprint_matches("a" * 15, "a" * 15))
        self.assertFalse(fp_mod.pr_diff_fingerprint_matches("a" * 32, "b" * 32))
        self.assertFalse(fp_mod.pr_diff_fingerprint_matches(None, "a" * 32))

    def test_pure_update_branch_preserves_fingerprint_and_matches_byte_spec(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo)
            base_1 = _commit_file(repo, "base.txt", "v1\n", "base initial")

            _git(repo, "checkout", "-b", "feat/demo")
            feat_1 = _commit_file(repo, "feature.py", "print('hello')\n", "add feature")

            fp_before = fp_mod.compute_pr_diff_fingerprint(repo, base_1, feat_1)
            self.assertIsNotNone(fp_before)
            assert fp_before is not None
            self.assertEqual(len(fp_before), 32)

            # Verify exact byte-level formula parity with ART _release_train_diff_fingerprint.py
            blob_sha = _git(repo, "rev-parse", f"{feat_1}:feature.py")
            expected_digest = hashlib.sha256(
                b"aimba-pr-diff-fingerprint-v1\n"
                + f"A\t000000\t100644\t{'0' * 40}\t{blob_sha}\t".encode("ascii")
                + b"feature.py\x00"
            ).hexdigest()[:32]
            self.assertEqual(fp_before, expected_digest)

            # Advance base on an unrelated file, then perform a pure update-branch merge
            _git(repo, "checkout", "release/2026-12-14")
            base_2 = _commit_file(repo, "unrelated.txt", "release update\n", "advance release base")

            _git(repo, "checkout", "feat/demo")
            _git(repo, "merge", "--no-ff", "release/2026-12-14", "-m", "Update branch from release/2026-12-14")
            feat_merged = _git(repo, "rev-parse", "HEAD")

            self.assertTrue(fp_mod.is_git_ancestor(repo, feat_1, feat_merged))
            fp_after = fp_mod.compute_pr_diff_fingerprint(repo, base_2, feat_merged)
            fp_old_vs_new_base = fp_mod.compute_pr_diff_fingerprint(repo, base_2, feat_1)
            self.assertEqual(fp_after, fp_before)
            self.assertEqual(fp_old_vs_new_base, fp_before)

            # Also works when base_ref is a branch name rather than raw SHA
            self.assertEqual(
                fp_mod.compute_pr_diff_fingerprint(repo, "release/2026-12-14", feat_merged),
                fp_before,
            )

    def test_substantive_change_changes_fingerprint_and_force_push_breaks_ancestry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo)
            base_1 = _commit_file(repo, "base.txt", "v1\n", "base initial")

            _git(repo, "checkout", "-b", "feat/demo")
            feat_1 = _commit_file(repo, "feature.py", "x = 1\n", "feat v1")
            fp_1 = fp_mod.compute_pr_diff_fingerprint(repo, base_1, feat_1)
            self.assertIsNotNone(fp_1)

            # Substantive change on descendant
            feat_2 = _commit_file(repo, "feature.py", "x = 2\n", "feat v2")
            fp_2 = fp_mod.compute_pr_diff_fingerprint(repo, base_1, feat_2)
            self.assertIsNotNone(fp_2)
            self.assertTrue(fp_mod.is_git_ancestor(repo, feat_1, feat_2))
            self.assertNotEqual(fp_1, fp_2)

            # Non-ancestor force-push replay with identical content
            _git(repo, "checkout", "-b", "feat/replay", base_1)
            replay_sha = _commit_file(repo, "feature.py", "x = 1\n", "replayed feat v1")
            self.assertEqual(fp_mod.compute_pr_diff_fingerprint(repo, base_1, replay_sha), fp_1)
            self.assertFalse(fp_mod.is_git_ancestor(repo, feat_1, replay_sha))

    def test_empty_diff_fails_closed_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo)
            base_1 = _commit_file(repo, "base.txt", "v1\n", "base initial")

            _git(repo, "checkout", "-b", "feat/empty")
            _git(repo, "commit", "--allow-empty", "-m", "empty commit")
            empty_head = _git(repo, "rev-parse", "HEAD")

            self.assertIsNone(fp_mod.compute_pr_diff_fingerprint(repo, base_1, empty_head))
            self.assertIsNone(fp_mod.compute_pr_diff_fingerprint(repo, base_1, base_1))

    def test_crisscross_multiple_merge_bases_fails_closed_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo)
            root_sha = _commit_file(repo, "root.txt", "root\n", "root")

            # Create two divergent commits A and B
            _git(repo, "checkout", "-b", "branch-a", root_sha)
            a1 = _commit_file(repo, "a.txt", "a1\n", "A1")

            _git(repo, "checkout", "-b", "branch-b", root_sha)
            b1 = _commit_file(repo, "b.txt", "b1\n", "B1")

            # Criss-cross merges: A2 merges B1, B2 merges A1 -> merge-base --all A2 B2 has 2 commits (A1, B1)
            _git(repo, "checkout", "branch-a")
            _git(repo, "merge", "--no-ff", b1, "-m", "merge B1 into A")
            a2 = _commit_file(repo, "a2.txt", "a2\n", "A2 change")

            _git(repo, "checkout", "branch-b")
            _git(repo, "merge", "--no-ff", a1, "-m", "merge A1 into B")
            b2 = _commit_file(repo, "b2.txt", "b2\n", "B2 change")

            bases = [line for line in _git(repo, "merge-base", "--all", a2, b2).splitlines() if line.strip()]
            self.assertEqual(len(bases), 2, f"Expected criss-cross 2 merge-bases, got {bases}")
            self.assertIsNone(fp_mod.compute_pr_diff_fingerprint(repo, a2, b2))

    def test_invalid_inputs_fail_closed(self) -> None:
        self.assertIsNone(fp_mod.compute_pr_diff_fingerprint(None, "main", "1" * 40))
        self.assertIsNone(fp_mod.compute_pr_diff_fingerprint("/nonexistent/path/xyz", "main", "1" * 40))
        self.assertFalse(fp_mod.is_git_ancestor(None, "1" * 40, "2" * 40))
        self.assertFalse(fp_mod.is_git_ancestor("/nonexistent/path/xyz", "1" * 40, "2" * 40))

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo)
            base_1 = _commit_file(repo, "base.txt", "v1\n", "base")
            self.assertIsNone(fp_mod.compute_pr_diff_fingerprint(repo, "--all", base_1))
            self.assertIsNone(fp_mod.compute_pr_diff_fingerprint(repo, base_1, "not-a-sha"))

    def test_submodule_gitlink_mutation_changes_fingerprint_despite_ignore_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            subrepo = tmp_path / "subrepo"
            subrepo.mkdir()
            _init_repo(subrepo)
            sub_sha_1 = _commit_file(subrepo, "lib.txt", "sub v1\n", "sub initial")
            sub_sha_2 = _commit_file(subrepo, "lib.txt", "sub v2\n", "sub tampered")

            repo = tmp_path / "mainrepo"
            repo.mkdir()
            _init_repo(repo)
            (repo / ".gitmodules").write_text(
                '[submodule "vendor/sub"]\n'
                "\tpath = vendor/sub\n"
                "\turl = https://example.invalid/sub.git\n"
                "\tignore = all\n",
                encoding="utf-8",
            )
            _git(repo, "add", ".gitmodules")
            _git(repo, "update-index", "--add", "--cacheinfo", f"160000,{sub_sha_1},vendor/sub")
            _git(repo, "commit", "-m", "base with submodule gitlink")
            base_sha = _git(repo, "rev-parse", "HEAD")

            # Configure repo-level ignoreSubmodules=all in addition to .gitmodules ignore=all
            _git(repo, "config", "diff.ignoreSubmodules", "all")

            _git(repo, "checkout", "-b", "feat/submod-check")
            feat_1 = _commit_file(repo, "feature.py", "x = 1\n", "add feature")
            fp_1 = fp_mod.compute_pr_diff_fingerprint(repo, base_sha, feat_1)
            self.assertIsNotNone(fp_1)

            # Mutating the 160000 gitlink pointer must change the fingerprint
            _git(repo, "update-index", "--cacheinfo", f"160000,{sub_sha_2},vendor/sub")
            _git(repo, "commit", "-m", "tamper submodule gitlink")
            feat_2 = _git(repo, "rev-parse", "HEAD")
            fp_2 = fp_mod.compute_pr_diff_fingerprint(repo, base_sha, feat_2)
            self.assertIsNotNone(fp_2)
            self.assertNotEqual(fp_1, fp_2)

            # Pure 160000 gitlink-only mutation must also produce a non-empty fingerprint
            _git(repo, "checkout", "-b", "feat/gitlink-only", base_sha)
            _git(repo, "update-index", "--cacheinfo", f"160000,{sub_sha_2},vendor/sub")
            _git(repo, "commit", "-m", "gitlink only change")
            gitlink_only_sha = _git(repo, "rev-parse", "HEAD")
            fp_only = fp_mod.compute_pr_diff_fingerprint(repo, base_sha, gitlink_only_sha)
            self.assertIsNotNone(fp_only)
            assert fp_only is not None
            self.assertEqual(len(fp_only), 32)

    def test_external_diff_config_does_not_break_fingerprint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo)
            base_1 = _commit_file(repo, "base.txt", "v1\n", "base initial")

            _git(repo, "checkout", "-b", "feat/ext-diff")
            feat_1 = _commit_file(repo, "feature.py", "print('ok')\n", "add feature")

            fp_clean = fp_mod.compute_pr_diff_fingerprint(repo, base_1, feat_1)
            self.assertIsNotNone(fp_clean)

            _git(repo, "config", "diff.external", "/bin/true")
            fp_with_ext = fp_mod.compute_pr_diff_fingerprint(repo, base_1, feat_1)
            self.assertEqual(fp_with_ext, fp_clean)

    def test_replace_refs_tampering_does_not_alter_fingerprint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo)
            base_1 = _commit_file(repo, "base.txt", "v1\n", "base initial")
            _git(repo, "checkout", "-b", "feat/replace-test")
            feat_1 = _commit_file(repo, "feature.py", "x = 1\n", "real change")
            fp_clean = fp_mod.compute_pr_diff_fingerprint(repo, base_1, feat_1)
            self.assertIsNotNone(fp_clean)

            # Forge a git replace ref pointing feat_1 -> base_1 (empty diff if replace were honored)
            _git(repo, "replace", feat_1, base_1)
            fp_with_replace = fp_mod.compute_pr_diff_fingerprint(repo, base_1, feat_1)
            self.assertEqual(fp_with_replace, fp_clean)

    def test_unified_deadline_budget_fails_closed_when_exhausted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo)
            base_1 = _commit_file(repo, "base.txt", "v1\n", "base initial")
            _git(repo, "checkout", "-b", "feat/deadline")
            feat_1 = _commit_file(repo, "feature.py", "x = 1\n", "change")
            # First call to monotonic() sets deadline=10.0, second sees remaining <= 0
            with mock.patch.object(fp_mod.time, "monotonic", side_effect=[0.0, 20.0]):
                self.assertIsNone(fp_mod.compute_pr_diff_fingerprint(repo, base_1, feat_1, timeout=10.0))
            with mock.patch.object(fp_mod.time, "monotonic", return_value=50.0):
                self.assertFalse(fp_mod.is_git_ancestor(repo, base_1, feat_1, deadline=40.0))

    def test_git_env_and_config_pollution_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            _init_repo(repo)
            base_1 = _commit_file(repo, "base.txt", "v1\n", "base initial")
            _git(repo, "checkout", "-b", "feat/env-isolation")
            feat_1 = _commit_file(repo, "feature.py", "x = 1\n", "change")
            fp_clean = fp_mod.compute_pr_diff_fingerprint(repo, base_1, feat_1)
            self.assertIsNotNone(fp_clean)

            # Repo-local core.fsmonitor set to failing command must be bypassed
            _git(repo, "config", "core.fsmonitor", "/bin/false")

            # Global/system config file with failing diff.external & core.fsmonitor
            evil_cfg = tmp_path / "evil.gitconfig"
            evil_cfg.write_text("[diff]\n\texternal = /bin/false\n[core]\n\tfsmonitor = /bin/false\n", encoding="utf-8")

            polluted_env = {
                "GIT_DIR": str(tmp_path / "nonexistent.git"),
                "GIT_COMMON_DIR": str(tmp_path / "nonexistent-common.git"),
                "GIT_WORK_TREE": str(tmp_path / "nonexistent-wt"),
                "GIT_OBJECT_DIRECTORY": str(tmp_path / "nonexistent-obj"),
                "GIT_ALTERNATE_OBJECT_DIRECTORIES": str(tmp_path / "nonexistent-alt"),
                "GIT_INDEX_FILE": str(tmp_path / "nonexistent-idx"),
                "GIT_CONFIG_GLOBAL": str(evil_cfg),
                "GIT_CONFIG_SYSTEM": str(evil_cfg),
                "GIT_CONFIG_PARAMETERS": "'diff.external=/bin/false'",
                "GIT_CONFIG_COUNT": "1",
                "GIT_EXTERNAL_DIFF": "/bin/false",
            }
            with mock.patch.dict(os.environ, polluted_env, clear=False):
                fp_isolated = fp_mod.compute_pr_diff_fingerprint(repo, base_1, feat_1)
                self.assertEqual(fp_isolated, fp_clean)
                self.assertTrue(fp_mod.is_git_ancestor(repo, base_1, feat_1))


if __name__ == "__main__":
    unittest.main(verbosity=2)
