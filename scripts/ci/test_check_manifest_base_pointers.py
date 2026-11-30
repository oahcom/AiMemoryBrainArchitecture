#!/usr/bin/env python3
"""Real temporary-Git-repository tests for check_manifest_base_pointers.py."""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parent / "check_manifest_base_pointers.py"


class ManifestBasePointerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="base-pointer-test-")
        self.root = Path(self.temp.name) / "repo"
        self.root.mkdir()

        self.git("init", "-b", "main")
        self.git("config", "user.name", "Base Pointer Tests")
        self.git("config", "user.email", "base-pointer-tests@example.invalid")

        (self.root / "README.md").write_text("fixture\n", encoding="utf-8")
        self.git("add", "README.md")
        self.git("commit", "-m", "initial")
        self.root_commit = self.git_text("rev-parse", "HEAD")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def git(self, *args: str, cwd: Path | None = None) -> None:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd or self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if result.returncode:
            self.fail(
                f"git command failed: {args!r}\n"
                f"{result.stderr.decode('utf-8', 'replace')}"
            )

    def git_text(self, *args: str, cwd: Path | None = None) -> str:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd or self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if result.returncode:
            self.fail(
                f"git command failed: {args!r}\n"
                f"{result.stderr.decode('utf-8', 'replace')}"
            )
        return result.stdout.decode("utf-8", "strict").strip()

    def write_manifest(self, body: str) -> None:
        path = (
            self.root
            / "14-ai-development/work-items/AID-2026-999/manifest.yaml"
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "work_item_id: AID-2026-999\n"
            "title: fixture\n"
            + body
            + "\n",
            encoding="utf-8",
        )

    def commit_manifest(self, body: str) -> str:
        self.write_manifest(body)
        self.git(
            "add",
            "14-ai-development/work-items/AID-2026-999/manifest.yaml",
        )
        self.git("commit", "-m", "add manifest fixture")
        return self.git_text("rev-parse", "HEAD")

    def run_checker(
        self,
        commit: str | None,
        *extra: str,
        root: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        selected_root = root or self.root
        command = [
            sys.executable,
            str(SCRIPT),
            "--root",
            str(selected_root),
        ]
        if commit is not None:
            command.extend(["--commit", commit])
        command.extend(extra)
        return subprocess.run(
            command,
            cwd=selected_root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )

    @staticmethod
    def finding_lines(output: str) -> list[str]:
        return [
            line for line in output.splitlines()
            if line.startswith(("INVALID ", "POLICY ", "INCOMPLETE "))
        ]

    def test_ancestor_commit_passes(self) -> None:
        target = self.commit_manifest(
            f"base_commit_sha: {self.root_commit}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("valid=1", result.stdout)
        self.assertEqual(self.finding_lines(result.stdout), [])

    def test_valid_non_ancestor_commit_is_policy_violation(self) -> None:
        self.git("checkout", "-b", "side")
        (self.root / "side.txt").write_text("side\n", encoding="utf-8")
        self.git("add", "side.txt")
        self.git("commit", "-m", "side commit")
        side_commit = self.git_text("rev-parse", "HEAD")

        self.git("checkout", "main")
        target = self.commit_manifest(f"base_commit_sha: {side_commit}\n")
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("POLICY ", result.stdout)
        self.assertIn("reason=commit_is_not_ancestor", result.stdout)

    def test_missing_object_in_complete_repository_is_invalid(self) -> None:
        missing = "f" * 40
        target = self.commit_manifest(f"base_commit_sha: {missing}\n")
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("INVALID ", result.stdout)
        self.assertIn(
            "reason=object_missing_in_complete_object_database",
            result.stdout,
        )

    def test_tree_object_is_not_a_commit(self) -> None:
        tree_sha = self.git_text(
            "rev-parse", f"{self.root_commit}^{{tree}}"
        )
        target = self.commit_manifest(f"base_commit_sha: {tree_sha}\n")
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "reason=object_is_not_commit object_type=tree",
            result.stdout,
        )

    def test_base_tree_sha_field_is_not_a_commit_pointer(self) -> None:
        tree_sha = self.git_text(
            "rev-parse", f"{self.root_commit}^{{tree}}"
        )
        target = self.commit_manifest(
            "baseline:\n"
            f"  base_tree_sha: {tree_sha}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "reason=tree_sha_is_not_a_commit_pointer",
            result.stdout,
        )

    def test_abbreviated_sha_is_invalid(self) -> None:
        target = self.commit_manifest(
            f"base_commit_sha: {self.root_commit[:8]}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("reason=sha_must_be_40_hex", result.stdout)

    def test_prose_value_is_invalid(self) -> None:
        target = self.commit_manifest(
            "base_commit_sha: branch created from current main; "
            "exact base recorded on PR\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("reason=sha_must_be_40_hex", result.stdout)

    def test_note_and_source_fields_are_not_pointer_declarations(self) -> None:
        target = self.commit_manifest(
            f"base_commit_sha: {self.root_commit}\n"
            "base_commit_sha_note: this is explanatory prose\n"
            "baseline:\n"
            "  base_sha_source: PR description\n"
            "  base_sha_note: historical explanation\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.finding_lines(result.stdout), [])
        self.assertIn("excluded_note_source=3", result.stdout)

    def test_top_level_review_subtree_is_excluded(self) -> None:
        commit = self.commit_manifest(
            """
review:
  reviewed_base_sha: f0843a8f38a420883921cfda96b515204967f885
  reviewed_head_sha: 0000000000000000000000000000000000000000
"""
        )

        result = self.run_checker(commit)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.finding_lines(result.stdout), [])

    def test_nested_reviewed_base_sha_remains_fail_closed(self) -> None:
        commit = self.commit_manifest(
            """
nested:
  reviewed_base_sha: f0843a8f38a420883921cfda96b515204967f885
"""
        )

        result = self.run_checker(commit)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertTrue(
            any(
                line.startswith("INVALID ")
                and "/nested/reviewed_base_sha " in line
                and "reason=unsupported_base_field" in line
                for line in self.finding_lines(result.stdout)
            ),
            result.stdout + result.stderr,
        )

    def test_commit_argument_is_required(self) -> None:
        result = self.run_checker(None)

        self.assertEqual(result.returncode, 2)
        self.assertIn("--commit", result.stderr)

    def test_commit_argument_rejects_head_alias(self) -> None:
        result = self.run_checker("HEAD")

        self.assertEqual(result.returncode, 2)
        self.assertIn(
            "INCOMPLETE: --commit must be a full 40-character commit SHA",
            result.stderr,
        )

    def test_shallow_missing_object_is_incomplete_not_pass(self) -> None:
        target = self.commit_manifest(
            f"base_commit_sha: {self.root_commit}\n"
        )

        shallow_root = Path(self.temp.name) / "shallow"
        clone = subprocess.run(
            [
                "git",
                "clone",
                "--depth=1",
                self.root.resolve().as_uri(),
                str(shallow_root),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(clone.returncode, 0, clone.stderr)

        shallow = subprocess.run(
            ["git", "rev-parse", "--is-shallow-repository"],
            cwd=shallow_root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(shallow.stdout.strip(), "true", shallow.stderr)

        result = self.run_checker(target, root=shallow_root)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("INCOMPLETE ", result.stdout)
        self.assertIn(
            "object_missing_in_incomplete_object_database",
            result.stdout,
        )

    def test_baseline_exact_match_passes_without_erasing_findings(self) -> None:
        target = self.commit_manifest(
            f"base_commit_sha: {self.root_commit[:8]}\n"
        )
        first = self.run_checker(target)
        lines = self.finding_lines(first.stdout)
        self.assertEqual(len(lines), 1)

        baseline = self.root / "baseline.txt"
        baseline.write_text(
            "# exact finding set\n" + lines[0] + "\n",
            encoding="utf-8",
        )
        result = self.run_checker(
            target,
            "--baseline",
            "baseline.txt",
        )

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("BASE POINTERS:", result.stdout)
        self.assertIn("INVALID ", result.stdout)

    def test_baseline_stale_entry_fails(self) -> None:
        target = self.commit_manifest(
            f"base_commit_sha: {self.root_commit}\n"
        )
        baseline = self.root / "baseline.txt"
        baseline.write_text(
            "INVALID 14-ai-development/work-items/AID-2026-999/manifest.yaml "
            ":: /old_field reason=old\n",
            encoding="utf-8",
        )
        result = self.run_checker(target, "--baseline", "baseline.txt")

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("BASELINE_STALE ", result.stdout)

    def test_baseline_new_entry_fails(self) -> None:
        target = self.commit_manifest(
            f"base_commit_sha: {self.root_commit[:8]}\n"
        )
        baseline = self.root / "baseline.txt"
        baseline.write_text("# deliberately empty\n", encoding="utf-8")
        result = self.run_checker(target, "--baseline", "baseline.txt")

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("BASELINE_NEW INVALID ", result.stdout)

    def test_same_repository_existing_ancestor_remains_valid(self) -> None:
        target = self.commit_manifest(
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            f"base_commit_sha: {self.root_commit}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("valid=1", result.stdout)
        self.assertIn("external=0", result.stdout)
        self.assertEqual(self.finding_lines(result.stdout), [])

    def test_same_repository_missing_sha_remains_invalid(self) -> None:
        missing = "e" * 40
        target = self.commit_manifest(
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            f"base_commit_sha: {missing}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "reason=object_missing_in_complete_object_database",
            result.stdout,
        )
        self.assertIn("invalid=1", result.stdout)
        self.assertIn("external=0", result.stdout)

    def test_external_repository_missing_sha_is_external_not_invalid(self) -> None:
        missing = "d" * 40
        target = self.commit_manifest(
            "repository: oahcom/other-repo\n"
            f"base_commit_sha: {missing}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("EXTERNAL_REPOSITORY ", result.stdout)
        self.assertIn('repository="oahcom/other-repo"', result.stdout)
        self.assertIn(f"sha={missing}", result.stdout)
        self.assertIn("external=1", result.stdout)
        self.assertIn("invalid=0", result.stdout)
        self.assertEqual(self.finding_lines(result.stdout), [])

    def test_external_repository_malformed_sha_remains_invalid(self) -> None:
        target = self.commit_manifest(
            "repository: oahcom/other-repo\n"
            "base_commit_sha: abbreviated-sha\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("reason=sha_must_be_40_hex", result.stdout)
        self.assertIn("invalid=1", result.stdout)
        self.assertIn("external=0", result.stdout)
        self.assertNotIn("EXTERNAL_REPOSITORY ", result.stdout)

    def test_missing_repository_missing_sha_remains_invalid(self) -> None:
        missing = "c" * 40
        target = self.commit_manifest(
            f"base_commit_sha: {missing}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "reason=object_missing_in_complete_object_database",
            result.stdout,
        )
        self.assertIn("invalid=1", result.stdout)
        self.assertIn("external=0", result.stdout)

    def test_repository_mapping_name_self_remains_invalid(self) -> None:
        missing = "b" * 40
        target = self.commit_manifest(
            "repository:\n"
            "  name: oahcom/AiMemoryBrainArchitecture\n"
            "  url: https://github.com/oahcom/AiMemoryBrainArchitecture\n"
            f"  baseline_commit: {missing}\n"
            f"base_commit_sha: {missing}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "reason=object_missing_in_complete_object_database",
            result.stdout,
        )
        self.assertIn("invalid=2", result.stdout)
        self.assertIn("external=0", result.stdout)

    def test_repository_mapping_name_external_skips_object_lookup(self) -> None:
        missing = "a" * 40
        target = self.commit_manifest(
            "repository:\n"
            "  name: oahcom/other-repo\n"
            "  url: https://github.com/oahcom/other-repo\n"
            f"base_commit_sha: {missing}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("EXTERNAL_REPOSITORY ", result.stdout)
        self.assertIn('repository="oahcom/other-repo"', result.stdout)
        self.assertIn("external=1", result.stdout)
        self.assertIn("invalid=0", result.stdout)

    def test_external_repository_finding_does_not_enter_baseline(self) -> None:
        missing = "9a" * 20
        target = self.commit_manifest(
            "repository: oahcom/other-repo\n"
            f'base_commit_sha: "{missing}"\n'
        )

        baseline = self.root / "baseline.txt"
        baseline.write_text("# deliberately empty\n", encoding="utf-8")

        result = self.run_checker(
            target,
            "--baseline",
            "baseline.txt",
        )

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("EXTERNAL_REPOSITORY ", result.stdout)
        self.assertNotIn("BASELINE_NEW ", result.stdout)
        self.assertIn("external=1", result.stdout)

    def test_external_repository_local_ancestor_is_hard_invalid(self) -> None:
        target = self.commit_manifest(
            "repository: oahcom/other-repo\n"
            f"base_commit_sha: {self.root_commit}\n"
        )

        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "reason=external_repository_sha_is_local_ancestor",
            result.stdout,
        )
        self.assertIn("invalid=1", result.stdout)
        self.assertIn("external=0", result.stdout)
        self.assertEqual(len(self.finding_lines(result.stdout)), 1)

        baseline = self.root / "baseline.txt"
        finding = self.finding_lines(result.stdout)[0]
        baseline.write_text(finding + "\n", encoding="utf-8")

        baselined = self.run_checker(
            target,
            "--baseline",
            "baseline.txt",
        )

        self.assertEqual(
            baselined.returncode,
            1,
            baselined.stdout + baselined.stderr,
        )
        self.assertIn(
            "reason=external_repository_sha_is_local_ancestor",
            baselined.stdout,
        )

    def test_external_repository_missing_sha_remains_external(self) -> None:
        missing = "d" * 40
        target = self.commit_manifest(
            "repository: oahcom/other-repo\n"
            f"base_commit_sha: {missing}\n"
        )

        result = self.run_checker(target)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("EXTERNAL_REPOSITORY ", result.stdout)
        self.assertIn('repository="oahcom/other-repo"', result.stdout)
        self.assertIn(f"sha={missing}", result.stdout)
        self.assertIn("external=1", result.stdout)
        self.assertIn("invalid=0", result.stdout)
        self.assertEqual(self.finding_lines(result.stdout), [])

    def test_external_repository_local_non_ancestor_remains_external(self) -> None:
        self.git("checkout", "-b", "external-fixture")
        (self.root / "external-fixture.txt").write_text(
            "side commit\n", encoding="utf-8"
        )
        self.git("add", "external-fixture.txt")
        self.git("commit", "-m", "side commit")
        side_commit = self.git_text("rev-parse", "HEAD")

        self.git("checkout", "main")
        target = self.commit_manifest(
            "repository: oahcom/other-repo\n"
            f"base_commit_sha: {side_commit}\n"
        )

        result = self.run_checker(target)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("EXTERNAL_REPOSITORY ", result.stdout)
        self.assertIn("external=1", result.stdout)
        self.assertIn("invalid=0", result.stdout)
        self.assertNotIn(
            "reason=external_repository_sha_is_local_ancestor",
            result.stdout,
        )

    def test_external_repository_tree_sha_is_invalid(self) -> None:
        tree_sha = self.git_text(
            "rev-parse", f"{self.root_commit}^{{tree}}"
        )
        target = self.commit_manifest(
            "repository: oahcom/other-repo\n"
            f"base_commit_sha: {tree_sha}\n"
        )

        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "reason=object_is_not_commit object_type=tree",
            result.stdout,
        )
        self.assertIn("invalid=1", result.stdout)
        self.assertIn("external=0", result.stdout)

    def test_external_repository_missing_sha_in_shallow_clone_is_incomplete(
        self,
    ) -> None:
        missing = "d" * 40
        target = self.commit_manifest(
            "repository: oahcom/other-repo\n"
            f"base_commit_sha: {missing}\n"
        )

        shallow_root = Path(self.temp.name) / "shallow-external"
        clone = subprocess.run(
            [
                "git",
                "clone",
                "--depth=1",
                self.root.resolve().as_uri(),
                str(shallow_root),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(clone.returncode, 0, clone.stderr)

        result = self.run_checker(target, root=shallow_root)

        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn(
            "reason=external_repository_object_unavailable_in_incomplete_object_database",
            result.stdout,
        )
        self.assertNotIn("EXTERNAL_REPOSITORY ", result.stdout)

    def test_case_variant_repository_is_self_for_missing_commit(self) -> None:
        missing = "e" * 40
        target = self.commit_manifest(
            "repository: OAHCOM/AIMEMORYBRAINARCHITECTURE\n"
            f"base_commit_sha: {missing}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "reason=object_missing_in_complete_object_database",
            result.stdout,
        )
        self.assertNotIn("EXTERNAL_REPOSITORY ", result.stdout)
        self.assertIn("invalid=1", result.stdout)
        self.assertIn("external=0", result.stdout)

    def test_lowercase_repository_name_is_self(self) -> None:
        missing = "e" * 40
        target = self.commit_manifest(
            "repository: oahcom/aimemorybrainarchitecture\n"
            f"base_commit_sha: {missing}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "reason=object_missing_in_complete_object_database",
            result.stdout,
        )
        self.assertNotIn("EXTERNAL_REPOSITORY ", result.stdout)

    def test_mixed_case_repository_mapping_name_is_self(self) -> None:
        missing = "e" * 40
        target = self.commit_manifest(
            "repository:\n"
            "  name: OAHCOM/AIMEMORYBRAINARCHITECTURE\n"
            "  url: https://github.com/oahcom/other-repo\n"
            f"base_commit_sha: {missing}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "reason=object_missing_in_complete_object_database",
            result.stdout,
        )
        self.assertNotIn("EXTERNAL_REPOSITORY ", result.stdout)

    def test_mixed_case_repository_https_url_is_self(self) -> None:
        missing = "e" * 40
        target = self.commit_manifest(
            "repository: https://github.com/OAHCOM/"
            "AIMEMORYBRAINARCHITECTURE.git\n"
            f"base_commit_sha: {missing}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "reason=object_missing_in_complete_object_database",
            result.stdout,
        )
        self.assertNotIn("EXTERNAL_REPOSITORY ", result.stdout)

    def test_mixed_case_repository_ssh_url_is_self(self) -> None:
        missing = "e" * 40
        target = self.commit_manifest(
            "repository: git@github.com:"
            "OAHCOM/AIMEMORYBRAINARCHITECTURE.git\n"
            f"base_commit_sha: {missing}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "reason=object_missing_in_complete_object_database",
            result.stdout,
        )
        self.assertNotIn("EXTERNAL_REPOSITORY ", result.stdout)

    def test_doubled_git_suffix_is_self(self) -> None:
        missing = "e" * 40
        target = self.commit_manifest(
            "repository: oahcom/AiMemoryBrainArchitecture.git.git\n"
            f"base_commit_sha: {missing}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "reason=object_missing_in_complete_object_database",
            result.stdout,
        )
        self.assertNotIn("EXTERNAL_REPOSITORY ", result.stdout)

    def test_case_variant_base_tree_sha_is_not_external(self) -> None:
        tree_sha = self.git_text(
            "rev-parse", f"{self.root_commit}^{{tree}}"
        )
        target = self.commit_manifest(
            "repository: OAHCOM/AIMEMORYBRAINARCHITECTURE\n"
            f"base_tree_sha: {tree_sha}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "reason=tree_sha_is_not_a_commit_pointer",
            result.stdout,
        )
        self.assertNotIn("EXTERNAL_REPOSITORY ", result.stdout)

    def test_case_variant_non_ancestor_remains_policy_violation(self) -> None:
        self.git("checkout", "-b", "case-variant-side")
        (self.root / "case-variant-side.txt").write_text(
            "side\n", encoding="utf-8"
        )
        self.git("add", "case-variant-side.txt")
        self.git("commit", "-m", "case variant side commit")
        side_commit = self.git_text("rev-parse", "HEAD")

        self.git("checkout", "main")
        target = self.commit_manifest(
            "repository: OAHCOM/AIMEMORYBRAINARCHITECTURE\n"
            f"base_commit_sha: {side_commit}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("reason=commit_is_not_ancestor", result.stdout)
        self.assertNotIn("EXTERNAL_REPOSITORY ", result.stdout)

    def test_case_variant_repository_baseline_cannot_hide_missing_sha(
        self,
    ) -> None:
        missing = "e" * 40
        target = self.commit_manifest(
            "repository: OAHCOM/AIMEMORYBRAINARCHITECTURE\n"
            f"base_commit_sha: {missing}\n"
        )
        baseline = self.root / "baseline.txt"
        baseline.write_text("# deliberately empty\n", encoding="utf-8")

        result = self.run_checker(
            target,
            "--baseline",
            "baseline.txt",
        )

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("BASELINE_NEW INVALID ", result.stdout)
        self.assertNotIn("EXTERNAL_REPOSITORY ", result.stdout)

    def test_different_repository_remains_external_after_fix(self) -> None:
        missing = "d" * 40
        target = self.commit_manifest(
            "repository: OAHCOM/another-repository\n"
            f"base_commit_sha: {missing}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("EXTERNAL_REPOSITORY ", result.stdout)
        self.assertIn("external=1", result.stdout)
        self.assertIn("invalid=0", result.stdout)

    def test_case_variant_external_local_ancestor_stays_hard_invalid(
        self,
    ) -> None:
        target = self.commit_manifest(
            "repository: OAHCOM/another-repository\n"
            f"base_commit_sha: {self.root_commit}\n"
        )
        result = self.run_checker(target)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "reason=external_repository_sha_is_local_ancestor",
            result.stdout,
        )
        self.assertNotIn("BASELINE_NEW ", result.stdout)


if __name__ == "__main__":
    unittest.main()
