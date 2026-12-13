#!/usr/bin/env python3
"""Release-promotion and historical squashed-base tests for check_manifest_base_pointers.py."""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import check_manifest_base_pointers as checker  # noqa: E402
import test_check_manifest_base_pointers as base_tests  # noqa: E402


class ManifestBasePointerReleasePromotionTests(unittest.TestCase):
    setUp = base_tests.ManifestBasePointerTests.setUp
    tearDown = base_tests.ManifestBasePointerTests.tearDown
    git = base_tests.ManifestBasePointerTests.git
    git_text = base_tests.ManifestBasePointerTests.git_text
    commit_manifest_at = base_tests.ManifestBasePointerTests.commit_manifest_at
    run_checker = base_tests.ManifestBasePointerTests.run_checker

    def _ensure_origin_remote(self) -> Path:
        origin_bare = Path(self.temp.name) / "origin.git"
        if not origin_bare.exists():
            init = subprocess.run(
                ["git", "init", "--bare", str(origin_bare)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            self.assertEqual(init.returncode, 0, init.stderr)
            self.git("remote", "add", "origin", origin_bare.resolve().as_uri())
        return origin_bare

    def _publish_origin_release_branch(
        self, release_branch: str, *, delete_local: bool = True
    ) -> str:
        """Push a local release branch to bare origin and fetch remote-tracking ref."""
        self._ensure_origin_remote()
        self.git(
            "push",
            "origin",
            f"refs/heads/{release_branch}:refs/heads/{release_branch}",
        )
        self.git("fetch", "origin", "--prune")
        if delete_local:
            self.git("branch", "-D", release_branch)
        return self.git_text("rev-parse", f"refs/remotes/origin/{release_branch}")

    def test_no_hardcoded_historical_exemption_table_on_release_promotion(
        self,
    ) -> None:
        self.assertFalse(
            hasattr(checker, "_HISTORICAL_SQUASHED_RELEASE_BASE_COMMITS")
        )
        self.assertFalse(
            hasattr(checker, "is_exempt_historical_squashed_release_base")
        )

    def test_release_branch_provenance_requires_origin_and_rejects_local_heads(
        self,
    ) -> None:
        self.git("checkout", "-b", "release/2026-12-12")
        (self.root / "rel-change.txt").write_text("rel-1\n", encoding="utf-8")
        self.git("add", "rel-change.txt")
        self.git("commit", "-m", "release train base commit")
        rel_base_sha = self.git_text("rev-parse", "HEAD")

        manifest_rel = "14-ai-development/work-items/AID-2027-9991/manifest.yaml"
        manifest_extra = (
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            "base_branch: release/2026-12-12\n"
            f"base_commit_sha: {rel_base_sha}\n"
        )
        self.commit_manifest_at(manifest_rel, "AID-2027-9991", manifest_extra)

        # Switch back to diverged main and simulate cherry-picked staging promotion
        self.git("checkout", "main")
        target = self.commit_manifest_at(manifest_rel, "AID-2027-9991", manifest_extra)

        # Case 1 (negative): forged local refs/heads/release/2026-12-12 ONLY MUST fail closed.
        local_only_res = self.run_checker(target)
        self.assertEqual(
            local_only_res.returncode,
            1,
            local_only_res.stdout + local_only_res.stderr,
        )
        self.assertIn("POLICY ", local_only_res.stdout)
        self.assertIn("reason=commit_is_not_ancestor", local_only_res.stdout)

        # Case 2 (positive): real bare origin refs/remotes/origin/release/2026-12-12 passes.
        self._publish_origin_release_branch("release/2026-12-12", delete_local=True)
        origin_res = self.run_checker(target)
        self.assertEqual(origin_res.returncode, 0, origin_res.stdout + origin_res.stderr)
        self.assertIn("valid=1", origin_res.stdout)
        self.assertIn("policy=0", origin_res.stdout)

    def test_release_branch_provenance_fails_closed_on_negative_cases(
        self,
    ) -> None:
        self.git("checkout", "-b", "release/2026-12-12")
        (self.root / "rel-only.txt").write_text("rel\n", encoding="utf-8")
        self.git("add", "rel-only.txt")
        self.git("commit", "-m", "release commit")
        rel_sha = self.git_text("rev-parse", "HEAD")
        self.git("checkout", "main")
        self._publish_origin_release_branch("release/2026-12-12", delete_local=True)

        self.git("checkout", "-b", "side-branch")
        (self.root / "side-only.txt").write_text("side\n", encoding="utf-8")
        self.git("add", "side-only.txt")
        self.git("commit", "-m", "unrelated side commit")
        side_sha = self.git_text("rev-parse", "HEAD")

        self.git("checkout", "main")
        tampered_sha = ("0" if rel_sha[0] != "0" else "1") + rel_sha[1:]

        negative_cases = [
            ("tampered_1_char_sha", "release/2026-12-12", tampered_sha, "INVALID "),
            ("base_branch_main_with_rel_sha", "main", rel_sha, "POLICY "),
            ("cross_branch_unrelated_sha", "release/2026-12-12", side_sha, "POLICY "),
            ("missing_release_branch_ref", "release/2026-12-13", rel_sha, "POLICY "),
            ("unrecorded_manifest_on_release_ref", "release/2026-12-12", rel_sha, "POLICY "),
        ]
        for idx, (label, base_branch, sha, expected_prefix) in enumerate(negative_cases, 1):
            with self.subTest(case=label):
                self.git("checkout", "-B", f"neg-{idx}", "main")
                target = self.commit_manifest_at(
                    f"14-ai-development/work-items/AID-2027-998{idx}/manifest.yaml",
                    f"AID-2027-998{idx}",
                    "repository: oahcom/AiMemoryBrainArchitecture\n"
                    f"base_branch: {base_branch}\n"
                    f"base_commit_sha: {sha}\n",
                )
                res = self.run_checker(target)
                self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
                self.assertIn(expected_prefix, res.stdout)

    def _setup_squashed_release_history(
        self,
        release_branch: str = "release/2026-12-11",
        manifest_path: str = "14-ai-development/work-items/AID-2027-580/manifest.yaml",
        work_item_id: str = "AID-2027-580",
    ) -> tuple[str, str, str, str]:
        """Create a release branch pushed to bare origin, then squash-merge into main.

        Returns (pre_squash_main, rel_base_sha, rel_other_sha, post_squash_main).
        """
        pre_squash_main = self.root_commit
        self.git("checkout", "-b", release_branch)

        (self.root / "rel-step-1.txt").write_text("step1\n", encoding="utf-8")
        self.git("add", "rel-step-1.txt")
        self.git("commit", "-m", "release base commit")
        rel_base_sha = self.git_text("rev-parse", "HEAD")

        (self.root / "rel-step-2.txt").write_text("step2\n", encoding="utf-8")
        self.git("add", "rel-step-2.txt")
        self.git("commit", "-m", "release second commit")
        rel_other_sha = self.git_text("rev-parse", "HEAD")

        self.commit_manifest_at(
            manifest_path,
            work_item_id,
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            f"base_branch: {release_branch}\n"
            f"base_commit_sha: {rel_base_sha}\n",
        )

        self.git("checkout", "main")
        self.git("merge", "--squash", release_branch)
        self.git("commit", "-m", f"release: squash-merge {release_branch} into main")
        post_squash_main = self.git_text("rev-parse", "HEAD")
        self._publish_origin_release_branch(release_branch, delete_local=True)
        return pre_squash_main, rel_base_sha, rel_other_sha, post_squash_main

    def test_no_hardcoded_historical_exemption_table(self) -> None:
        self.assertFalse(
            hasattr(checker, "_HISTORICAL_SQUASHED_RELEASE_BASE_COMMITS")
        )

    def test_squashed_release_manifest_passes_via_declared_release_provenance(
        self,
    ) -> None:
        _, rel_base_sha, _, post_squash = (
            self._setup_squashed_release_history()
        )

        # Confirm rel_base_sha is NOT a direct ancestor of post_squash main.
        anc = subprocess.run(
            ["git", "merge-base", "--is-ancestor", rel_base_sha, post_squash],
            cwd=self.root,
            check=False,
        )
        self.assertEqual(anc.returncode, 1)

        # 1. Standalone full-commit scan passes via refs/remotes/origin/release/2026-12-11.
        standalone = self.run_checker(post_squash)
        self.assertEqual(
            standalone.returncode, 0, standalone.stdout + standalone.stderr
        )
        self.assertIn("valid=1", standalone.stdout)
        self.assertIn("policy=0", standalone.stdout)
        self.assertIn("invalid=0", standalone.stdout)

        # 2. Follow-up PR on main (manifest unchanged from post_squash) passes.
        (self.root / "unrelated.txt").write_text("hi\n", encoding="utf-8")
        self.git("add", "unrelated.txt")
        self.git("commit", "-m", "unrelated PR commit")
        pr_head = self.git_text("rev-parse", "HEAD")
        followup = self.run_checker(pr_head)
        self.assertEqual(
            followup.returncode, 0, followup.stdout + followup.stderr
        )
        self.assertIn("valid=1", followup.stdout)
        self.assertIn("policy=0", followup.stdout)

        # 3. Replacing origin/release/* with a forged local refs/heads/release/* fails closed.
        rel_tip = self.git_text("rev-parse", "refs/remotes/origin/release/2026-12-11")
        self.git("push", "origin", "--delete", "release/2026-12-11")
        self.git("fetch", "origin", "--prune")
        self.git("branch", "release/2026-12-11", rel_tip)
        local_forged = self.run_checker(pr_head)
        self.assertEqual(
            local_forged.returncode, 1, local_forged.stdout + local_forged.stderr
        )
        self.assertIn("POLICY ", local_forged.stdout)
        self.assertIn("reason=commit_is_not_ancestor", local_forged.stdout)

    def test_forged_sha_with_release_branch_fails_closed_as_invalid(
        self,
    ) -> None:
        self._setup_squashed_release_history()
        forged_target = self.commit_manifest_at(
            "14-ai-development/work-items/AID-2027-991/manifest.yaml",
            "AID-2027-991",
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            "base_branch: release/2026-12-11\n"
            f"base_commit_sha: {'a' * 40}\n",
        )
        result = self.run_checker(forged_target)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("INVALID ", result.stdout)
        self.assertIn("reason=object_missing_in_complete_object_database", result.stdout)

    def test_current_pr_adding_unreachable_base_commit_fails_closed(
        self,
    ) -> None:
        _, rel_base_sha, _, _ = self._setup_squashed_release_history()
        pr_head = self.commit_manifest_at(
            "14-ai-development/work-items/AID-2027-999/manifest.yaml",
            "AID-2027-999",
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            "base_branch: release/2026-12-11\n"
            f"base_commit_sha: {rel_base_sha}\n",
        )
        result = self.run_checker(pr_head)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "POLICY 14-ai-development/work-items/AID-2027-999/manifest.yaml :: "
            "/base_commit_sha reason=commit_is_not_ancestor",
            result.stdout,
        )
        self.assertIn("valid=1", result.stdout)
        self.assertIn("policy=1", result.stdout)

    def test_current_pr_tampering_historical_manifest_sha_fails_closed(
        self,
    ) -> None:
        _, _, rel_other_sha, _ = self._setup_squashed_release_history()
        pr_head = self.commit_manifest_at(
            "14-ai-development/work-items/AID-2027-580/manifest.yaml",
            "AID-2027-580",
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            "base_branch: release/2026-12-11\n"
            f"base_commit_sha: {rel_other_sha}\n",
        )
        result = self.run_checker(pr_head)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "POLICY 14-ai-development/work-items/AID-2027-580/manifest.yaml :: "
            "/base_commit_sha reason=commit_is_not_ancestor",
            result.stdout,
        )
        self.assertIn("policy=1", result.stdout)

    def test_side_branch_commit_spoofing_release_branch_fails_closed(
        self,
    ) -> None:
        self._setup_squashed_release_history()
        self.git("checkout", "-b", "side-branch", self.root_commit)
        (self.root / "side-file.txt").write_text("side\n", encoding="utf-8")
        self.git("add", "side-file.txt")
        self.git("commit", "-m", "side commit")
        side_sha = self.git_text("rev-parse", "HEAD")

        self.git("checkout", "main")
        target = self.commit_manifest_at(
            "14-ai-development/work-items/AID-2027-992/manifest.yaml",
            "AID-2027-992",
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            "base_branch: release/2026-12-11\n"
            f"base_commit_sha: {side_sha}\n",
        )
        result = self.run_checker(target)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("POLICY ", result.stdout)
        self.assertIn("reason=commit_is_not_ancestor", result.stdout)

    def test_non_release_branch_and_nested_or_other_fields_fail_closed(
        self,
    ) -> None:
        _, rel_base_sha, _, _ = self._setup_squashed_release_history()
        cases = [
            (
                "main_branch",
                "base_branch: main\n"
                f"base_commit_sha: {rel_base_sha}\n",
            ),
            (
                "arbitrary_branch",
                "base_branch: feat/custom\n"
                f"base_commit_sha: {rel_base_sha}\n",
            ),
            (
                "malformed_release_branch",
                "base_branch: release/latest\n"
                f"base_commit_sha: {rel_base_sha}\n",
            ),
            (
                "missing_base_branch",
                f"base_commit_sha: {rel_base_sha}\n",
            ),
            (
                "nested_pointer",
                "base_branch: release/2026-12-11\n"
                "baseline:\n"
                f"  base_commit_sha: {rel_base_sha}\n",
            ),
            (
                "different_field_name",
                "base_branch: release/2026-12-11\n"
                f"base_sha: {rel_base_sha}\n",
            ),
        ]
        for idx, (name, body) in enumerate(cases, start=1):
            with self.subTest(case=name):
                wid = f"AID-2027-95{idx}"
                rel_path = f"14-ai-development/work-items/{wid}/manifest.yaml"
                target = self.commit_manifest_at(
                    rel_path,
                    wid,
                    "repository: oahcom/AiMemoryBrainArchitecture\n" + body,
                )
                result = self.run_checker(target)
                self.assertEqual(
                    result.returncode, 1, result.stdout + result.stderr
                )
                self.assertIn(f"POLICY {rel_path}", result.stdout)
                self.assertIn("reason=commit_is_not_ancestor", result.stdout)
                self.git("reset", "--hard", "HEAD~1")

    def test_orphan_release_branch_without_common_ancestor_fails_closed(
        self,
    ) -> None:
        self.git("checkout", "--orphan", "release/2026-12-10")
        self.git("rm", "-rf", ".")
        (self.root / "orphan.txt").write_text("orphan\n", encoding="utf-8")
        self.git("add", "orphan.txt")
        self.git("commit", "-m", "unrelated orphan release root")
        orphan_sha = self.git_text("rev-parse", "HEAD")

        self.git("checkout", "main")
        self._publish_origin_release_branch("release/2026-12-10", delete_local=True)
        target = self.commit_manifest_at(
            "14-ai-development/work-items/AID-2027-993/manifest.yaml",
            "AID-2027-993",
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            "base_branch: release/2026-12-10\n"
            f"base_commit_sha: {orphan_sha}\n",
        )
        result = self.run_checker(target)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("POLICY ", result.stdout)
        self.assertIn("reason=commit_is_not_ancestor", result.stdout)

    def test_shallow_clone_missing_release_history_fails_closed_as_incomplete(
        self,
    ) -> None:
        _, _, _, post_squash = self._setup_squashed_release_history()
        shallow_root = Path(self.temp.name) / "shallow-squashed"
        clone = subprocess.run(
            [
                "git",
                "clone",
                "--depth=1",
                "--single-branch",
                "--branch",
                "main",
                self.root.resolve().as_uri(),
                str(shallow_root),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(clone.returncode, 0, clone.stderr)

        shallow_res = self.run_checker(post_squash, root=shallow_root)
        self.assertEqual(
            shallow_res.returncode, 2, shallow_res.stdout + shallow_res.stderr
        )
        self.assertIn("INCOMPLETE ", shallow_res.stdout)

    def test_successor_release_branch_provenance_passes_and_unrelated_rejects(
        self,
    ) -> None:
        _, rel_base_sha, _, _ = self._setup_squashed_release_history()

        # Create successor release/2026-12-12 descending from origin/release/2026-12-11,
        # carrying AID-2027-927 whose base_branch is release/2026-12-11.
        self.git(
            "checkout",
            "-b",
            "release/2026-12-12",
            "refs/remotes/origin/release/2026-12-11",
        )
        rel12_commit = self.commit_manifest_at(
            "14-ai-development/work-items/AID-2027-927/manifest.yaml",
            "AID-2027-927",
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            "base_branch: release/2026-12-11\n"
            f"base_commit_sha: {rel_base_sha}\n",
        )

        # Cherry-pick AID-2027-927 onto main.
        self.git("checkout", "main")
        self.git("cherry-pick", rel12_commit)
        main_head = self.git_text("rev-parse", "HEAD")

        # While release/2026-12-12 exists ONLY locally (not pushed to origin),
        # successor provenance MUST fail closed.
        local_succ_rejected = self.run_checker(main_head)
        self.assertEqual(
            local_succ_rejected.returncode,
            1,
            local_succ_rejected.stdout + local_succ_rejected.stderr,
        )
        self.assertIn(
            "POLICY 14-ai-development/work-items/AID-2027-927/manifest.yaml :: "
            "/base_commit_sha reason=commit_is_not_ancestor",
            local_succ_rejected.stdout,
        )

        # Once published to bare origin, refs/remotes/origin/release/2026-12-12 passes.
        self._publish_origin_release_branch("release/2026-12-12", delete_local=True)
        standalone = self.run_checker(main_head)
        self.assertEqual(
            standalone.returncode, 0, standalone.stdout + standalone.stderr
        )
        self.assertIn("valid=2", standalone.stdout)
        self.assertIn("policy=0", standalone.stdout)

        # An unrelated release branch (not descending from origin/release/2026-12-11)
        # cannot vouch for a manifest claiming base_branch: release/2026-12-11.
        self.git("checkout", "-b", "release/2026-12-10", self.root_commit)
        self.commit_manifest_at(
            "14-ai-development/work-items/AID-2027-928/manifest.yaml",
            "AID-2027-928",
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            "base_branch: release/2026-12-11\n"
            f"base_commit_sha: {rel_base_sha}\n",
        )
        self.git("checkout", "main")
        self._publish_origin_release_branch("release/2026-12-10", delete_local=True)
        spoofed = self.commit_manifest_at(
            "14-ai-development/work-items/AID-2027-928/manifest.yaml",
            "AID-2027-928",
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            "base_branch: release/2026-12-11\n"
            f"base_commit_sha: {rel_base_sha}\n",
        )
        rejected = self.run_checker(spoofed)
        self.assertEqual(
            rejected.returncode, 1, rejected.stdout + rejected.stderr
        )
        self.assertIn(
            "POLICY 14-ai-development/work-items/AID-2027-928/manifest.yaml :: "
            "/base_commit_sha reason=commit_is_not_ancestor",
            rejected.stdout,
        )

    def test_deleted_release_branch_rejects_unprotected_archive_and_release_tags(
        self,
    ) -> None:
        _, _, _, post_squash = self._setup_squashed_release_history()
        rel_tip = self.git_text("rev-parse", "refs/remotes/origin/release/2026-12-11")
        rel_tree = self.git_text(
            "rev-parse", "refs/remotes/origin/release/2026-12-11^{tree}"
        )
        self.git("push", "origin", "--delete", "release/2026-12-11")
        self.git("fetch", "origin", "--prune")

        # Without a remote origin/release/* branch, resolution fails closed.
        missing = self.run_checker(post_squash)
        self.assertEqual(missing.returncode, 1, missing.stdout + missing.stderr)
        self.assertIn("reason=commit_is_not_ancestor", missing.stdout)

        # A tag pointing to a non-commit object (tree) MUST fail closed.
        self.git("tag", "archive/release/2026-12-11", rel_tree)
        non_commit_tag = self.run_checker(post_squash)
        self.assertEqual(
            non_commit_tag.returncode,
            1,
            non_commit_tag.stdout + non_commit_tag.stderr,
        )
        self.assertIn("reason=commit_is_not_ancestor", non_commit_tag.stdout)
        self.git("tag", "-d", "archive/release/2026-12-11")

        # Plain refs/tags/release/* and unprotected refs/tags/archive/release*
        # tags MUST fail closed because provenance requires remote origin/release/* refs.
        for tag_name, annotated in (
            ("release/2026-12-11", True),
            ("release/2026-12-11", False),
            ("archive/release/2026-12-11", True),
            ("archive/release/2026-12-11", False),
            ("archive/release-2026-12-11", True),
            ("archive/release-2026-12-11", False),
        ):
            with self.subTest(tag=tag_name, annotated=annotated):
                if annotated:
                    self.git(
                        "tag",
                        "-a",
                        tag_name,
                        "-m",
                        f"unprotected tag {tag_name}",
                        rel_tip,
                    )
                else:
                    self.git("tag", tag_name, rel_tip)
                res = self.run_checker(post_squash)
                self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
                self.assertIn("reason=commit_is_not_ancestor", res.stdout)
                self.git("tag", "-d", tag_name)

    def test_plain_release_tag_cannot_impersonate_successor_release_branch(
        self,
    ) -> None:
        _, rel_base_sha, _, _ = self._setup_squashed_release_history()

        # Create a commit descending from origin/release/2026-12-11 carrying AID-2027-929,
        # tag it only with a plain mutable refs/tags/release/2026-12-12 tag (no remote branch),
        # and cherry-pick onto main.
        self.git(
            "checkout",
            "-b",
            "tmp-successor",
            "refs/remotes/origin/release/2026-12-11",
        )
        succ_commit = self.commit_manifest_at(
            "14-ai-development/work-items/AID-2027-929/manifest.yaml",
            "AID-2027-929",
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            "base_branch: release/2026-12-11\n"
            f"base_commit_sha: {rel_base_sha}\n",
        )
        self.git("tag", "-a", "release/2026-12-12", "-m", "spoofed successor", succ_commit)
        self.git("checkout", "main")
        self.git("branch", "-D", "tmp-successor")
        self.git("cherry-pick", succ_commit)
        main_head = self.git_text("rev-parse", "HEAD")

        rejected = self.run_checker(main_head)
        self.assertEqual(
            rejected.returncode, 1, rejected.stdout + rejected.stderr
        )
        self.assertIn(
            "POLICY 14-ai-development/work-items/AID-2027-929/manifest.yaml :: "
            "/base_commit_sha reason=commit_is_not_ancestor",
            rejected.stdout,
        )


if __name__ == "__main__":
    unittest.main()
