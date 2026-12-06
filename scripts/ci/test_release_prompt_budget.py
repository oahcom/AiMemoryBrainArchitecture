#!/usr/bin/env python3
"""Regression tests for owner partitioning and prompt character budgets."""
from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.ci import release_approval as ra
from scripts.ci.release_prompt_budget import (
    MAX_PROMPT_CHARS,
    PromptBudgetExceededError,
    build_coverage_index,
    _expand_rename_paths,
    filter_diff_summary,
    matching_module_owners,
    normalize_repo_path,
    path_matches_owner,
    partition_changed_files,
    prepare_owner_review_inputs,
    validate_prompt_budget,
)


def make_config():
    return {
        "chief_owner": "A",
        "owners": {
            "A": {
                "role": "Chief",
                "prompt_path": "owners/A.md",
                "is_chief_owner": True,
                "path_prefixes": ["scripts/", ".github/"],
            },
            "B": {
                "role": "B",
                "prompt_path": "owners/B.md",
                "path_prefixes": ["crates/memory-domain/"],
            },
            "C": {
                "role": "C",
                "prompt_path": "owners/C.md",
                "path_prefixes": ["crates/agent-integration/"],
            },
            "D": {
                "role": "D",
                "prompt_path": "owners/D.md",
                "path_prefixes": ["crates/memory-store/"],
            },
            "E": {
                "role": "E",
                "prompt_path": "owners/E.md",
                "path_prefixes": ["crates/memory-compiler/"],
            },
            "F": {
                "role": "F",
                "prompt_path": "owners/F.md",
                "path_prefixes": ["crates/memory-runtime/"],
            },
            "G": {
                "role": "G",
                "prompt_path": "owners/G.md",
                "path_prefixes": ["crates/memory-context/"],
            },
            "H": {
                "role": "H",
                "prompt_path": "owners/H.md",
                "path_prefixes": ["crates/bmcp-protocol/"],
            },
            "I": {
                "role": "I",
                "prompt_path": "owners/I.md",
                "path_prefixes": ["crates/memory-authorization/"],
                "bilateral_path_keywords": [
                    "forget",
                    "fence",
                    "authorization",
                    "security",
                    "retention",
                    "legal_hold",
                ],
            },
        },
    }


class ReleasePromptBudgetTests(unittest.TestCase):
    def setUp(self):
        self.config = make_config()

    def test_normalize_repo_path_handles_separators_and_rejects_escape(self):
        cases = {
            r"crates\memory-domain\src\lib.rs":
                "crates/memory-domain/src/lib.rs",
            "crates//memory-domain///src/lib.rs":
                "crates/memory-domain/src/lib.rs",
            "./crates/memory-domain/./src/lib.rs":
                "crates/memory-domain/src/lib.rs",
            "crates/memory-domain/a/../b.rs":
                "crates/memory-domain/b.rs",
            "../escape": "",
            "a/../../escape": "",
            ".": "",
            "   ./   ": "",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(normalize_repo_path(raw), expected)

    def test_empty_side_rename_paths_expand_and_filter_by_owner(self):
        summary = "\n".join([
            " crates/memory-domain/{old => }/lib.rs | 2 +-",
            " crates/memory-compiler/{ => new}/lib.rs | 3 ++-",
            " 2 files changed, 3 insertions(+), 2 deletions(-)",
        ])

        owner_b = filter_diff_summary(
            summary,
            "B",
            self.config,
            ["crates/memory-domain/old/lib.rs"],
        )
        owner_e = filter_diff_summary(
            summary,
            "E",
            self.config,
            ["crates/memory-compiler/new/lib.rs"],
        )
        owner_a = filter_diff_summary(
            summary, "A", self.config, [],
        )

        self.assertIn("memory-domain", owner_b)
        self.assertNotIn("memory-compiler", owner_b)
        self.assertIn("memory-compiler", owner_e)
        self.assertNotIn("memory-domain", owner_e)
        self.assertEqual(owner_a, "")

    def test_long_diff_stat_path_is_retained_for_module_owner(self):
        long_path = (
            "crates/memory-compiler/"
            + ("long_component_" * 8)
            + "module.rs"
        )
        self.assertGreater(len(long_path), 100)
        summary = (
            f" {long_path} | 2 ++\n"
            " 1 file changed, 2 insertions(+)\n"
        )

        owner_e = filter_diff_summary(
            summary, "E", self.config, [long_path],
        )
        owner_a = filter_diff_summary(
            summary, "A", self.config, [],
        )
        self.assertIn(long_path, owner_e)
        self.assertEqual(owner_a, "")

    def test_normalization_and_shared_owner_matcher(self):
        self.assertEqual(
            normalize_repo_path("  ././crates/memory-domain/lib.rs  "),
            "crates/memory-domain/lib.rs",
        )
        self.assertEqual(
            normalize_repo_path("/crates/memory-domain/lib.rs"),
            "crates/memory-domain/lib.rs",
        )
        self.assertEqual(
            normalize_repo_path("/./crates/memory-domain/lib.rs"),
            "crates/memory-domain/lib.rs",
        )
        self.assertEqual(normalize_repo_path("  ./  "), "")

        path = "crates/memory-domain/security_fence.rs"
        self.assertEqual(
            matching_module_owners(path, self.config),
            ["B", "I"],
        )
        self.assertEqual(
            matching_module_owners(
                "crates/memory-authorization/src/lib.rs",
                self.config,
            ),
            ["I"],
        )

    def test_two_thousand_files_have_complete_domain_coverage(self):
        prefixes = {
            "B": "crates/memory-domain/",
            "C": "crates/agent-integration/",
            "D": "crates/memory-store/",
            "E": "crates/memory-compiler/",
            "F": "crates/memory-runtime/",
            "G": "crates/memory-context/",
            "H": "crates/bmcp-protocol/",
            "I": "crates/memory-authorization/",
        }

        files = []
        for owner, prefix in prefixes.items():
            for index in range(249):
                files.append(f"{prefix}src/module_{index:03d}.rs")

        # 8 * 249 = 1992; add a bilateral path, a Chief path,
        # and six genuinely unclaimed paths.
        files.append("crates/memory-domain/src/security_fence.rs")
        files.append("scripts/release/change.py")
        files.extend(
            f"misc/unowned_{index:02d}.txt"
            for index in range(6)
        )
        self.assertEqual(len(files), 2000)

        slices, counts = partition_changed_files(files, self.config)

        self.assertEqual(counts["TOTAL_UNIQUE"], 2000)
        self.assertEqual(len(slices["B"]), 250)
        self.assertEqual(len(slices["I"]), 250)
        self.assertEqual(len(slices["C"]), 249)
        self.assertEqual(len(slices["D"]), 249)
        self.assertEqual(len(slices["E"]), 249)
        self.assertEqual(len(slices["F"]), 249)
        self.assertEqual(len(slices["G"]), 249)
        self.assertEqual(len(slices["H"]), 249)

        # The security/fence path is intentionally bilateral.
        self.assertIn(
            "crates/memory-domain/src/security_fence.rs",
            slices["B"],
        )
        self.assertIn(
            "crates/memory-domain/src/security_fence.rs",
            slices["I"],
        )

        # No B-I slice receives an unrelated domain path.
        for owner, prefix in prefixes.items():
            for path in slices[owner]:
                self.assertTrue(
                    path.startswith(prefix)
                    or (
                        owner == "I"
                        and any(
                            keyword in path.lower()
                            for keyword in self.config["owners"]["I"][
                                "bilateral_path_keywords"
                            ]
                        )
                    ),
                    f"Owner {owner} received unrelated path {path}",
                )

        # Every input path appears in at least one review slice.
        covered = set()
        for owner in "ABCDEFGHI":
            covered.update(slices[owner])
        self.assertEqual(covered, set(files))

        # The Chief receives its own scripts path and all unclaimed paths.
        self.assertIn("scripts/release/change.py", slices["A"])
        for index in range(6):
            self.assertIn(f"misc/unowned_{index:02d}.txt", slices["A"])

        self.assertEqual(counts["UNCLAIMED_BY_BI"], 7)

    def test_chief_receives_unclaimed_paths_and_global_coverage_index(self):
        files = [
            "crates/memory-domain/src/lib.rs",
            "crates/memory-compiler/src/lib.rs",
            "scripts/release.py",
            "misc/shared-contract.md",
            "misc/another-unowned.md",
        ]

        slices, counts = partition_changed_files(files, self.config)
        chief_files, chief_diff, coverage = prepare_owner_review_inputs(
            "A",
            self.config,
            files,
            "ordinary summary",
        )

        self.assertEqual(
            set(chief_files),
            {
                "scripts/release.py",
                "misc/shared-contract.md",
                "misc/another-unowned.md",
            },
        )
        self.assertEqual(chief_diff, "ordinary summary")
        self.assertEqual(counts["TOTAL_UNIQUE"], 5)
        self.assertEqual(counts["UNCLAIMED_BY_BI"], 3)

        self.assertIn("Total unique changed files: 5", coverage)
        self.assertIn(
            "Files unclaimed by Owners B-I (routed to A): 3",
            coverage,
        )
        self.assertIn("Owner B domain files: 1", coverage)
        self.assertIn("Owner E domain files: 1", coverage)
        self.assertIn("Chief Owner A review files: 3", coverage)

        self.assertEqual(
            coverage,
            build_coverage_index(self.config, counts),
        )

    def test_chief_prompt_contains_coverage_index_and_unclaimed_files(self):
        files = [
            "crates/memory-domain/src/lib.rs",
            "crates/memory-compiler/src/lib.rs",
            "scripts/release.py",
            "misc/shared-contract.md",
        ]

        with patch.object(
            ra,
            "_read_repo_file",
            return_value="Chief baseline prompt",
        ):
            prompt = ra.build_owner_review_prompt(
                repo_root=Path("."),
                owner_id="A",
                config=self.config,
                release_branch="release/test",
                release_sha="a" * 40,
                pr_numbers=[100, 101],
                changed_files=files,
                diff_summary="complete global summary",
            )

        self.assertIn("Global Owner Domain Coverage Index", prompt)
        self.assertIn("Total unique changed files: 4", prompt)
        self.assertIn(
            "Files unclaimed by Owners B-I (routed to A): 2",
            prompt,
        )
        self.assertIn("scripts/release.py", prompt)
        self.assertIn("misc/shared-contract.md", prompt)
        self.assertNotIn("crates/memory-domain/src/lib.rs", prompt)
        self.assertNotIn("crates/memory-compiler/src/lib.rs", prompt)

    def test_git_diff_stat_filter_including_both_rename_syntaxes(self):
        summary = "\n".join([
            " crates/memory-domain/{old.rs => new.rs} | 2 +-",
            " crates/memory-compiler/old.rs => crates/memory-compiler/new.rs | 4 ++--",
            " scripts/release.py | 1 +",
            " misc/unowned.txt | 3 +++",
            " 4 files changed, 7 insertions(+), 3 deletions(-)",
        ])

        owner_b = filter_diff_summary(
            summary,
            "B",
            self.config,
            ["crates/memory-domain/new.rs"],
        )
        owner_e = filter_diff_summary(
            summary,
            "E",
            self.config,
            ["crates/memory-compiler/new.rs"],
        )
        owner_a = filter_diff_summary(
            summary,
            "A",
            self.config,
            ["scripts/release.py", "misc/unowned.txt"],
        )

        self.assertIn("{old.rs => new.rs}", owner_b)
        self.assertNotIn("memory-compiler", owner_b)
        self.assertNotIn("scripts/release.py", owner_b)
        self.assertNotIn("misc/unowned.txt", owner_b)

        self.assertIn("memory-compiler", owner_e)
        self.assertNotIn("memory-domain", owner_e)

        self.assertIn("scripts/release.py", owner_a)
        self.assertIn("misc/unowned.txt", owner_a)
        self.assertNotIn("memory-domain", owner_a)

    def test_non_stat_diff_summary_is_preserved(self):
        prose = (
            "The release changes alter the forget fence transaction.\n"
            "Cross-domain consistency must be checked."
        )
        for owner in ("A", "B", "I"):
            self.assertEqual(
                filter_diff_summary(prose, owner, self.config, []),
                prose,
            )

    def test_prompt_budget_exact_boundary_and_one_character_overflow(self):
        baseline = "B" * 100
        config = self.config
        files = ["crates/memory-domain/src/lib.rs"]

        with patch.object(
            ra,
            "_read_repo_file",
            return_value=baseline,
        ):
            prompt = ra.build_owner_review_prompt(
                repo_root=Path("."),
                owner_id="B",
                config=config,
                release_branch="release/test",
                release_sha="a" * 40,
                pr_numbers=[1],
                changed_files=files,
                diff_summary="storage summary",
                max_prompt_chars=100000,
            )

            self.assertGreater(len(prompt), len(baseline))
            self.assertLessEqual(len(prompt), 100000)

            exact = ra.build_owner_review_prompt(
                repo_root=Path("."),
                owner_id="B",
                config=config,
                release_branch="release/test",
                release_sha="a" * 40,
                pr_numbers=[1],
                changed_files=files,
                diff_summary="storage summary",
                max_prompt_chars=len(prompt),
            )
            self.assertEqual(exact, prompt)
            self.assertEqual(len(exact), len(prompt))

            with self.assertRaises(PromptBudgetExceededError) as caught:
                ra.build_owner_review_prompt(
                    repo_root=Path("."),
                    owner_id="B",
                    config=config,
                    release_branch="release/test",
                    release_sha="a" * 40,
                    pr_numbers=[1],
                    changed_files=files,
                    diff_summary="storage summary",
                    max_prompt_chars=len(prompt) - 1,
                )

        message = str(caught.exception)
        self.assertIn("Owner B", message)
        self.assertIn(f"actual={len(prompt)}", message)
        self.assertIn(f"budget={len(prompt) - 1}", message)
        self.assertIn("baseline_chars=100", message)
        self.assertIn("over_by=1", message)

    def test_absolute_32768_and_32769_boundaries(self):
        baseline = "B" * 512

        exact = "P" * MAX_PROMPT_CHARS
        self.assertEqual(
            validate_prompt_budget(
                exact, "B", baseline, MAX_PROMPT_CHARS
            ),
            exact,
        )

        oversized = exact + "X"
        with self.assertRaises(PromptBudgetExceededError) as caught:
            validate_prompt_budget(
                oversized, "B", baseline, MAX_PROMPT_CHARS
            )

        message = str(caught.exception)
        self.assertIn("actual=32769", message)
        self.assertIn("budget=32768", message)
        self.assertIn("baseline_chars=512", message)
        self.assertIn("over_by=1", message)

    def test_default_hard_budget_is_32768(self):
        self.assertEqual(MAX_PROMPT_CHARS, 32768)

    def test_path_prefix_matching_requires_path_segment_boundary(self):
        adjacent_paths = [
            "crates/memory-domain-extra/src/lib.rs",
            "crates/memory-domainx/lib.rs",
            "scripts-legacy/foo.py",
        ]
        owner_b = self.config["owners"]["B"]
        owner_a = self.config["owners"]["A"]

        for path in adjacent_paths:
            with self.subTest(path=path):
                self.assertFalse(path_matches_owner(path, owner_b))
                self.assertFalse(path_matches_owner(path, owner_a))

        self.assertTrue(
            path_matches_owner(
                "crates/memory-domain/src/lib.rs",
                owner_b,
            )
        )
        exact_file = "crates/memory-domain/src/lib.rs"
        self.assertTrue(
            path_matches_owner(
                exact_file,
                {"path_prefixes": [exact_file]},
            )
        )

        slices, counts = partition_changed_files(
            adjacent_paths,
            self.config,
        )
        self.assertEqual(slices["A"], adjacent_paths)
        self.assertEqual(counts["UNCLAIMED_BY_BI"], len(adjacent_paths))
        for owner_id in "BCDEFGHI":
            for path in adjacent_paths:
                self.assertNotIn(path, slices[owner_id])

    def test_rename_brace_expansion_is_bounded_to_one_group(self):
        import time

        raw_path = "crates/memory-domain/" + "/".join(
            "{old_%02d.rs => new_%02d.rs}" % (index, index)
            for index in range(24)
        )
        started = time.perf_counter()
        expanded = _expand_rename_paths(raw_path)
        elapsed = time.perf_counter() - started

        self.assertLessEqual(len(expanded), 2)
        self.assertLess(elapsed, 1.0)

    def test_git_c_quoted_stat_paths_are_retained_by_module_owner(self):
        changed_files = [
            'crates/memory-domain/quote"file.rs',
            "crates/memory-domain/back\\slash.rs",
            "crates/memory-domain/tab\tfile.rs",
            'crates/memory-domain/new"quoted.rs',
            "crates/memory-domain/new\\slash.rs",
        ]
        summary = "\n".join([
            r' "crates/memory-domain/quote\"file.rs" | 1 +',
            r' "crates/memory-domain/back\\slash.rs" | 2 ++',
            r' "crates/memory-domain/tab\tfile.rs" | 1 +',
            r' "crates/memory-domain/{old\"quoted.rs => new\"quoted.rs}" | 2 +-',
            r' "crates/memory-domain/old\\slash.rs" => "crates/memory-domain/new\\slash.rs" | 2 +-',
            " 5 files changed, 6 insertions(+), 2 deletions(-)",
        ])

        owner_files, owner_diff, _ = prepare_owner_review_inputs(
            "B", self.config, changed_files, summary,
        )
        chief_files, chief_diff, _ = prepare_owner_review_inputs(
            "A", self.config, changed_files, summary,
        )

        self.assertEqual(
            set(owner_files),
            {normalize_repo_path(path) for path in changed_files},
        )
        for raw_row in summary.splitlines()[:-1]:
            self.assertIn(raw_row, owner_diff)
        self.assertEqual(chief_files, [])
        self.assertEqual(chief_diff, "")


if __name__ == "__main__":
    unittest.main()
