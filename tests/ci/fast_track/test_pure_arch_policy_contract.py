"""Unit tests for scripts/ci/pure_arch_policy.py."""
from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "scripts" / "ci"))

import pure_arch_policy as policy


class PureArchPolicyConstantsTests(unittest.TestCase):
    def test_policy_constants_match_architecture_only_contract(self) -> None:
        self.assertEqual(policy.FORBIDDEN_ROOTS, ("crates", "benchmarks"))
        self.assertIsInstance(policy.FORBIDDEN_ROOTS, tuple)
        self.assertEqual(policy.FORBIDDEN_FILENAMES, frozenset({"cargo.toml", "cargo.lock"}))
        self.assertIsInstance(policy.FORBIDDEN_FILENAMES, frozenset)
        self.assertEqual(
            policy.ABSOLUTE_BLOCKING_LABELS,
            frozenset({"rust-impl-out-of-scope", "do-not-merge"}),
        )
        self.assertIsInstance(policy.ABSOLUTE_BLOCKING_LABELS, frozenset)


class IsForbiddenPathClassificationTests(unittest.TestCase):
    def test_forbidden_roots_top_level_and_nested(self) -> None:
        forbidden_paths = (
            "crates",
            "crates/README.md",
            "crates/memory-runtime/src/lib.rs",
            "benchmarks",
            "benchmarks/suite/run.py",
            "benchmarks/results.json",
        )
        for path in forbidden_paths:
            with self.subTest(path=path):
                self.assertTrue(policy.is_forbidden_path(path))

    def test_forbidden_roots_are_case_insensitive(self) -> None:
        forbidden_paths = (
            "CRATES",
            "Crates/memory-runtime/README.md",
            "BENCHMARKS",
            "BenchMarks/micro/perf.txt",
        )
        for path in forbidden_paths:
            with self.subTest(path=path):
                self.assertTrue(policy.is_forbidden_path(path))

    def test_forbidden_filenames_at_root_and_nested_any_case(self) -> None:
        forbidden_paths = (
            "Cargo.toml",
            "cargo.toml",
            "CARGO.TOML",
            "Cargo.lock",
            "cargo.lock",
            "CARGO.LOCK",
            "docs/examples/Cargo.toml",
            "08-bmcp-protocol/sub/Cargo.lock",
            "scripts/ci/CARGO.TOML",
        )
        for path in forbidden_paths:
            with self.subTest(path=path):
                self.assertTrue(policy.is_forbidden_path(path))

    def test_forbidden_rust_extension_at_root_and_nested_any_case(self) -> None:
        forbidden_paths = (
            "main.rs",
            "lib.RS",
            "scripts/ci/helper.Rs",
            "01-system-architecture/sample.rs",
            ".rs",
        )
        for path in forbidden_paths:
            with self.subTest(path=path):
                self.assertTrue(policy.is_forbidden_path(path))

    def test_windows_backslash_separators_are_normalized(self) -> None:
        forbidden_paths = (
            r"crates\memory-runtime\README.md",
            r"benchmarks\suite\run.py",
            r"docs\examples\Cargo.toml",
            r"docs\examples\Cargo.lock",
            r"scripts\ci\helper.rs",
            r"a/b\CARGO.TOML",
        )
        for path in forbidden_paths:
            with self.subTest(path=path):
                self.assertTrue(policy.is_forbidden_path(path))

        allowed_paths = (
            r"docs\en\00-governance\policy.md",
            r"scripts\ci\pure_arch_policy.py",
            r"14-ai-development\work-items\AID-2028-018\manifest.yaml",
        )
        for path in allowed_paths:
            with self.subTest(path=path):
                self.assertFalse(policy.is_forbidden_path(path))

    def test_allowed_architecture_and_ci_paths(self) -> None:
        allowed_paths = (
            "README.md",
            ".gitignore",
            "00-governance/pure-arch-release-train-and-review-evidence-contract.md",
            "scripts/ci/pure_arch_policy.py",
            "scripts/ci/test_pure_arch_policy.py",
            ".github/workflows/pr-gate.yml",
            "14-ai-development/work-items/AID-2028-018/manifest.yaml",
            "docs/zh-CN/架构说明.md",
            "docs/v1.2.3/spec (draft).md",
        )
        for path in allowed_paths:
            with self.subTest(path=path):
                self.assertFalse(policy.is_forbidden_path(path))

    def test_boundary_near_miss_paths_remain_allowed(self) -> None:
        allowed_boundary_paths = (
            # Sibling prefixes without a slash boundary after root name
            "crates-archive/notes.md",
            "crates_v2/spec.md",
            "benchmarks2/summary.md",
            "benchmark/run.py",
            # Forbidden root names appearing only beneath an allowed root
            "docs/crates/overview.md",
            "01-system-architecture/benchmarks/report.md",
            "scripts/crates/check.py",
            # Filenames containing or extending forbidden filenames
            "Cargo.toml.bak",
            "my-cargo.toml",
            "Cargo.lock.old",
            "cargo.toml.md",
            "cargo.lockfile",
            # Forbidden filename used as a directory segment rather than leaf filename
            "cargo.toml/notes.md",
            "cargo.lock/notes.md",
            # Extensions merely containing .rs without ending in .rs
            "docs/example.rs.md",
            "docs/example.rs.txt",
            "docs/readme.rst",
            "scripts/tool.rscript",
            "docs/rs",
            "docs/module_rs",
            # Multi-dot filenames that are valid path segments (not "." or "..")
            "docs/a..b.md",
            "docs/...notes.md",
        )
        for path in allowed_boundary_paths:
            with self.subTest(path=path):
                self.assertFalse(policy.is_forbidden_path(path))


class IsForbiddenPathValidationTests(unittest.TestCase):
    def test_rejects_empty_non_string_and_nul_byte_paths(self) -> None:
        invalid_inputs = (
            "",
            None,
            123,
            b"docs/readme.md",
            ["docs/readme.md"],
            "\x00",
            "docs/\x00readme.md",
            "crates/lib.rs\x00",
        )
        for bad in invalid_inputs:
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, "invalid changed path"):
                    policy.is_forbidden_path(bad)  # type: ignore[arg-type]

    def test_rejects_absolute_posix_and_windows_paths(self) -> None:
        absolute_paths = (
            "/",
            "/etc/passwd",
            "/crates/lib.rs",
            r"\crates\lib.rs",
            r"C:\crates\lib.rs",
            "c:/docs/readme.md",
            "Z:relative.md",
            "D:",
        )
        for bad in absolute_paths:
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, "absolute changed path"):
                    policy.is_forbidden_path(bad)

    def test_rejects_non_canonical_segments(self) -> None:
        non_canonical_paths = (
            "docs/",
            "docs//readme.md",
            "a///b.md",
            r"docs\\readme.md",
            r"docs\\",
            ".",
            "./docs/readme.md",
            "docs/./readme.md",
            "docs/.",
            "..",
            "../crates/lib.rs",
            "docs/../crates/lib.rs",
            "docs/..",
            r"docs\..\readme.md",
        )
        for bad in non_canonical_paths:
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, "non-canonical changed path"):
                    policy.is_forbidden_path(bad)


class HasAbsoluteBlockerTests(unittest.TestCase):
    def test_empty_and_non_blocking_label_collections(self) -> None:
        for labels in ([], (), set(), frozenset()):
            with self.subTest(labels=labels):
                self.assertFalse(policy.has_absolute_blocker(labels))  # type: ignore[arg-type]

        non_blocking = (
            ["ci", "documentation", "ready-for-release"],
            ("enhancement",),
            {"do-not-merge-yet", "not-do-not-merge"},
            frozenset({"rust-impl-out-of-scope-v2", "do not merge", "rust_impl_out_of_scope"}),
        )
        for labels in non_blocking:
            with self.subTest(labels=labels):
                self.assertFalse(policy.has_absolute_blocker(labels))  # type: ignore[arg-type]

    def test_detects_blocking_labels_across_containers_case_and_whitespace(self) -> None:
        blocking_cases = (
            ["rust-impl-out-of-scope"],
            ["do-not-merge"],
            ["ci", "do-not-merge"],
            ("rust-impl-out-of-scope", "do-not-merge"),
            {"DO-NOT-MERGE"},
            frozenset({"  Rust-Impl-Out-Of-Scope\t\n"}),
            ["docs", " Do-Not-Merge "],
        )
        for labels in blocking_cases:
            with self.subTest(labels=labels):
                self.assertTrue(policy.has_absolute_blocker(labels))  # type: ignore[arg-type]

    def test_rejects_malformed_label_containers(self) -> None:
        bad_containers = (
            None,
            "do-not-merge",
            b"do-not-merge",
            {"do-not-merge": True},
            123,
            (label for label in ["do-not-merge"]),
        )
        for bad in bad_containers:
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, "labels are missing or malformed"):
                    policy.has_absolute_blocker(bad)  # type: ignore[arg-type]

    def test_rejects_blank_or_non_string_label_elements_fail_closed(self) -> None:
        bad_elements = (
            [""],
            ["   "],
            ["\t\n"],
            [None],
            [42],
            ["do-not-merge", ""],
            ("ok", None),
            {"rust-impl-out-of-scope", "   "},
        )
        for bad in bad_elements:
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, "labels are missing or malformed"):
                    policy.has_absolute_blocker(bad)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
