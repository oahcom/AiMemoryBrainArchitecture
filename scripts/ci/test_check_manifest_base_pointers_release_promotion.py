#!/usr/bin/env python3
"""Release-promotion and historical squashed-base tests for check_manifest_base_pointers.py."""
from __future__ import annotations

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

    def test_no_hardcoded_historical_exemption_table_on_release_promotion(
        self,
    ) -> None:
        self.assertFalse(
            hasattr(checker, "_HISTORICAL_SQUASHED_RELEASE_BASE_COMMITS")
        )
        self.assertFalse(
            hasattr(checker, "is_exempt_historical_squashed_release_base")
        )

    def test_release_branch_provenance_allows_local_and_origin_release_refs(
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
        rel_tip_sha = self.git_text("rev-parse", "HEAD")

        # Switch back to diverged main and simulate cherry-picked staging promotion
        self.git("checkout", "main")
        target = self.commit_manifest_at(manifest_rel, "AID-2027-9991", manifest_extra)

        # Case 1: local refs/heads/release/2026-12-12 present
        local_res = self.run_checker(target)
        self.assertEqual(local_res.returncode, 0, local_res.stdout + local_res.stderr)
        self.assertIn("valid=1", local_res.stdout)
        self.assertIn("policy=0", local_res.stdout)

        # Case 2: only refs/remotes/origin/release/2026-12-12 present
        self.git("update-ref", "refs/remotes/origin/release/2026-12-12", rel_tip_sha)
        self.git("branch", "-D", "release/2026-12-12")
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


if __name__ == "__main__":
    unittest.main()
