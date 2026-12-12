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

    def test_historical_squashed_release_mapping_is_immutable_and_closed(
        self,
    ) -> None:
        expected = {
            (
                "14-ai-development/work-items/AID-2027-580/manifest.yaml",
                "release/2026-12-11",
                "4f7e20eb902256a2f4cf8e7c13f374b909daa3ff",
            ),
            (
                "14-ai-development/work-items/AID-2027-866/manifest.yaml",
                "release/2026-12-11",
                "1f8951c616543f016acb9291eaf81462b4ef7876",
            ),
            (
                "14-ai-development/work-items/AID-2027-922/manifest.yaml",
                "release/2026-12-11",
                "88ec0983d2d39b085fe346dda07566c610d26a84",
            ),
            (
                "14-ai-development/work-items/AID-2027-927/manifest.yaml",
                "release/2026-12-11",
                "3fe59d5f1497615d27bf487f44c187a13d528e49",
            ),
            (
                "14-ai-development/work-items/AID-2027-1002/manifest.yaml",
                "release/2026-12-10",
                "acf223d174a5894b200f029751b61f0e90e15177",
            ),
            (
                "14-ai-development/work-items/AID-2027-1003/manifest.yaml",
                "release/2026-12-10",
                "88ec0983d2d39b085fe346dda07566c610d26a84",
            ),
            (
                "14-ai-development/work-items/AID-2027-1015/manifest.yaml",
                "release/2026-12-12",
                "c72d25639571977d978ce85e9683b10e2ee5b4bd",
            ),
            (
                "14-ai-development/work-items/AID-2027-1026/manifest.yaml",
                "release/2026-12-12",
                "f94672bc821368861de3e97bbacef293c9b67efd",
            ),
            (
                "14-ai-development/work-items/AID-2027-1139/manifest.yaml",
                "release/2026-12-12",
                "f94672bc821368861de3e97bbacef293c9b67efd",
            ),
            (
                "14-ai-development/work-items/AID-2027-123/manifest.yaml",
                "release/2026-12-11",
                "b469602acc90fcf0d2a78b3ac8b3c7c5539f08e2",
            ),
            (
                "14-ai-development/work-items/AID-2027-127/manifest.yaml",
                "release/2026-12-10",
                "88ec0983d2d39b085fe346dda07566c610d26a84",
            ),
            (
                "14-ai-development/work-items/AID-2027-130/manifest.yaml",
                "release/2026-12-11",
                "88ec0983d2d39b085fe346dda07566c610d26a84",
            ),
            (
                "14-ai-development/work-items/AID-2027-136/manifest.yaml",
                "release/2026-12-11",
                "88ec0983d2d39b085fe346dda07566c610d26a84",
            ),
            (
                "14-ai-development/work-items/AID-2027-146/manifest.yaml",
                "release/2026-12-11",
                "1f8951c616543f016acb9291eaf81462b4ef7876",
            ),
            (
                "14-ai-development/work-items/AID-2027-326/manifest.yaml",
                "release/2026-12-11",
                "88ec0983d2d39b085fe346dda07566c610d26a84",
            ),
            (
                "14-ai-development/work-items/AID-2027-415/manifest.yaml",
                "release/2026-12-11",
                "88ec0983d2d39b085fe346dda07566c610d26a84",
            ),
            (
                "14-ai-development/work-items/AID-2027-517/manifest.yaml",
                "release/2026-12-11",
                "88ec0983d2d39b085fe346dda07566c610d26a84",
            ),
            (
                "14-ai-development/work-items/AID-2027-559/manifest.yaml",
                "release/2026-12-11",
                "b469602acc90fcf0d2a78b3ac8b3c7c5539f08e2",
            ),
            (
                "14-ai-development/work-items/AID-2027-601/manifest.yaml",
                "release/2026-12-11",
                "88ec0983d2d39b085fe346dda07566c610d26a84",
            ),
            (
                "14-ai-development/work-items/AID-2027-631/manifest.yaml",
                "release/2026-12-11",
                "88ec0983d2d39b085fe346dda07566c610d26a84",
            ),
            (
                "14-ai-development/work-items/AID-2027-803/manifest.yaml",
                "release/2026-12-10",
                "88ec0983d2d39b085fe346dda07566c610d26a84",
            ),
            (
                "14-ai-development/work-items/AID-2027-851/manifest.yaml",
                "release/2026-12-11",
                "88ec0983d2d39b085fe346dda07566c610d26a84",
            ),
            (
                "14-ai-development/work-items/AID-2027-909/manifest.yaml",
                "release/2026-12-11",
                "88ec0983d2d39b085fe346dda07566c610d26a84",
            ),
            (
                "14-ai-development/work-items/AID-2027-933/manifest.yaml",
                "release/2026-12-11",
                "88ec0983d2d39b085fe346dda07566c610d26a84",
            ),
            (
                "14-ai-development/work-items/AID-2027-978/manifest.yaml",
                "release/2026-12-11",
                "88ec0983d2d39b085fe346dda07566c610d26a84",
            ),
            (
                "14-ai-development/work-items/AID-2027-981/manifest.yaml",
                "release/2026-12-10",
                "88ec0983d2d39b085fe346dda07566c610d26a84",
            ),
            (
                "14-ai-development/work-items/AID-2027-994/manifest.yaml",
                "release/2026-12-11",
                "88ec0983d2d39b085fe346dda07566c610d26a84",
            ),
        }
        self.assertEqual(
            set(checker._HISTORICAL_SQUASHED_RELEASE_BASE_COMMITS.keys()),
            expected,
        )
        with self.assertRaises(TypeError):
            checker._HISTORICAL_SQUASHED_RELEASE_BASE_COMMITS[  # type: ignore[index]
                ("14-ai-development/work-items/AID-2027-999/manifest.yaml", "main", "0" * 40)
            ] = "mutation must fail"


    def test_historical_squashed_release_includes_23_dec12_promotion_tuples(
        self,
    ) -> None:
        expected_23 = {
            ("14-ai-development/work-items/AID-2027-1002/manifest.yaml", "release/2026-12-10", "acf223d174a5894b200f029751b61f0e90e15177"),
            ("14-ai-development/work-items/AID-2027-1003/manifest.yaml", "release/2026-12-10", "88ec0983d2d39b085fe346dda07566c610d26a84"),
            ("14-ai-development/work-items/AID-2027-1015/manifest.yaml", "release/2026-12-12", "c72d25639571977d978ce85e9683b10e2ee5b4bd"),
            ("14-ai-development/work-items/AID-2027-1026/manifest.yaml", "release/2026-12-12", "f94672bc821368861de3e97bbacef293c9b67efd"),
            ("14-ai-development/work-items/AID-2027-1139/manifest.yaml", "release/2026-12-12", "f94672bc821368861de3e97bbacef293c9b67efd"),
            ("14-ai-development/work-items/AID-2027-123/manifest.yaml", "release/2026-12-11", "b469602acc90fcf0d2a78b3ac8b3c7c5539f08e2"),
            ("14-ai-development/work-items/AID-2027-127/manifest.yaml", "release/2026-12-10", "88ec0983d2d39b085fe346dda07566c610d26a84"),
            ("14-ai-development/work-items/AID-2027-130/manifest.yaml", "release/2026-12-11", "88ec0983d2d39b085fe346dda07566c610d26a84"),
            ("14-ai-development/work-items/AID-2027-136/manifest.yaml", "release/2026-12-11", "88ec0983d2d39b085fe346dda07566c610d26a84"),
            ("14-ai-development/work-items/AID-2027-146/manifest.yaml", "release/2026-12-11", "1f8951c616543f016acb9291eaf81462b4ef7876"),
            ("14-ai-development/work-items/AID-2027-326/manifest.yaml", "release/2026-12-11", "88ec0983d2d39b085fe346dda07566c610d26a84"),
            ("14-ai-development/work-items/AID-2027-415/manifest.yaml", "release/2026-12-11", "88ec0983d2d39b085fe346dda07566c610d26a84"),
            ("14-ai-development/work-items/AID-2027-517/manifest.yaml", "release/2026-12-11", "88ec0983d2d39b085fe346dda07566c610d26a84"),
            ("14-ai-development/work-items/AID-2027-559/manifest.yaml", "release/2026-12-11", "b469602acc90fcf0d2a78b3ac8b3c7c5539f08e2"),
            ("14-ai-development/work-items/AID-2027-601/manifest.yaml", "release/2026-12-11", "88ec0983d2d39b085fe346dda07566c610d26a84"),
            ("14-ai-development/work-items/AID-2027-631/manifest.yaml", "release/2026-12-11", "88ec0983d2d39b085fe346dda07566c610d26a84"),
            ("14-ai-development/work-items/AID-2027-803/manifest.yaml", "release/2026-12-10", "88ec0983d2d39b085fe346dda07566c610d26a84"),
            ("14-ai-development/work-items/AID-2027-851/manifest.yaml", "release/2026-12-11", "88ec0983d2d39b085fe346dda07566c610d26a84"),
            ("14-ai-development/work-items/AID-2027-909/manifest.yaml", "release/2026-12-11", "88ec0983d2d39b085fe346dda07566c610d26a84"),
            ("14-ai-development/work-items/AID-2027-933/manifest.yaml", "release/2026-12-11", "88ec0983d2d39b085fe346dda07566c610d26a84"),
            ("14-ai-development/work-items/AID-2027-978/manifest.yaml", "release/2026-12-11", "88ec0983d2d39b085fe346dda07566c610d26a84"),
            ("14-ai-development/work-items/AID-2027-981/manifest.yaml", "release/2026-12-10", "88ec0983d2d39b085fe346dda07566c610d26a84"),
            ("14-ai-development/work-items/AID-2027-994/manifest.yaml", "release/2026-12-11", "88ec0983d2d39b085fe346dda07566c610d26a84"),
        }
        self.assertEqual(len(expected_23), 23)
        missing = expected_23 - set(checker._HISTORICAL_SQUASHED_RELEASE_BASE_COMMITS)
        self.assertEqual(missing, set())

    def test_release_branch_ancestor_fallback_allows_local_and_origin_release_refs(
        self,
    ) -> None:
        self.git("checkout", "-b", "release/2026-12-12")
        (self.root / "rel-change.txt").write_text("rel-1\n", encoding="utf-8")
        self.git("add", "rel-change.txt")
        self.git("commit", "-m", "release train base commit")
        rel_base_sha = self.git_text("rev-parse", "HEAD")

        (self.root / "rel-tip.txt").write_text("rel-2\n", encoding="utf-8")
        self.git("add", "rel-tip.txt")
        self.git("commit", "-m", "release train tip commit")
        rel_tip_sha = self.git_text("rev-parse", "HEAD")

        # Switch back to diverged main and simulate cherry-picked staging promotion
        self.git("checkout", "main")
        target = self.commit_manifest_at(
            "14-ai-development/work-items/AID-2027-9991/manifest.yaml",
            "AID-2027-9991",
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            "base_branch: release/2026-12-12\n"
            f"base_commit_sha: {rel_base_sha}\n",
        )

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

    def test_release_branch_ancestor_fallback_fails_closed_on_negative_cases(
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
