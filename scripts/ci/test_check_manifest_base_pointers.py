#!/usr/bin/env python3
"""Real temporary-Git-repository tests for check_manifest_base_pointers.py."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parent / "check_manifest_base_pointers.py"
sys.path.insert(0, str(SCRIPT.parent))
import check_manifest_base_pointers as checker  # noqa: E402


class _StubNonAncestorGit:
    """Minimal Git stub where every queried SHA is a local non-ancestor commit."""

    def object_type(self, sha: str) -> str:
        return "commit"

    def is_ancestor(self, ancestor: str, descendant: str) -> bool:
        return False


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

    def commit_manifest_at(self, rel_path: str, work_item_id: str, body: str) -> str:
        path = self.root / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"work_item_id: {work_item_id}\n"
            "title: fixture\n"
            + body
            + "\n",
            encoding="utf-8",
        )
        self.git("add", rel_path)
        self.git("commit", "-m", f"add manifest fixture {work_item_id}")
        return self.git_text("rev-parse", "HEAD")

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
            f'base_commit_sha: "{self.root_commit[:8]}"\n'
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


    def test_same_repository_identity_is_case_insensitive(self) -> None:
        variants = [
            "OAHCOM/AIMEMORYBRAINARCHITECTURE",
            "Oahcom/Aimemorybrainarchitecture",
            "https://github.com/OAHCOM/AIMEMORYBRAINARCHITECTURE",
            "https://github.com/Oahcom/Aimemorybrainarchitecture.git/",
            "git@github.com:OAHCOM/AIMEMORYBRAINARCHITECTURE.git",
            "ssh://git@github.com/Oahcom/Aimemorybrainarchitecture.git/",
        ]

        for repository in variants:
            with self.subTest(repository=repository):
                target = self.commit_manifest(
                    f"repository: {repository}\n"
                    f"base_commit_sha: {self.root_commit}\n"
                )

                result = self.run_checker(target)

                self.assertEqual(
                    result.returncode, 0, result.stdout + result.stderr
                )
                self.assertIn("valid=1", result.stdout)
                self.assertIn("external=0", result.stdout)
                self.assertNotIn("EXTERNAL_REPOSITORY ", result.stdout)
                self.assertEqual(self.finding_lines(result.stdout), [])

    def test_non_github_host_remains_fail_closed_as_self(self) -> None:
        target = self.commit_manifest(
            "repository: "
            "https://gitlab.com/oahcom/AiMemoryBrainArchitecture.git\n"
            f"base_commit_sha: {self.root_commit}\n"
        )

        result = self.run_checker(target)

        self.assertEqual(
            result.returncode, 0, result.stdout + result.stderr
        )
        self.assertIn("valid=1", result.stdout)
        self.assertIn("external=0", result.stdout)
        self.assertNotIn("EXTERNAL_REPOSITORY ", result.stdout)

    def test_external_repository_case_variants_preserve_hard_fail(
        self,
    ) -> None:
        variants = [
            "OAHCOM/OTHER-REPO",
            "Oahcom/Other-Repo",
        ]

        for repository in variants:
            with self.subTest(repository=repository):
                target = self.commit_manifest(
                    f"repository: {repository}\n"
                    f"base_commit_sha: {self.root_commit}\n"
                )

                result = self.run_checker(target)

                self.assertEqual(
                    result.returncode, 1, result.stdout + result.stderr
                )
                self.assertIn(
                    "reason=external_repository_sha_is_local_ancestor",
                    result.stdout,
                )
                self.assertIn(
                    f"repository={json.dumps(repository)}",
                    result.stdout,
                )
                self.assertIn("invalid=1", result.stdout)
                self.assertIn("external=0", result.stdout)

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

    def test_historical_squashed_release_exact_tuples_pass_when_not_ancestor(
        self,
    ) -> None:
        stub_git = _StubNonAncestorGit()
        target = self.root_commit

        for manifest_path, base_branch, sha in (
            checker._HISTORICAL_SQUASHED_RELEASE_BASE_COMMITS
        ):
            for shallow_or_partial in (False, True):
                with self.subTest(
                    manifest=manifest_path,
                    base_branch=base_branch,
                    sha=sha,
                    shallow=shallow_or_partial,
                ):
                    scan = checker.Scan(manifests=1)
                    checker.inspect_pointer(
                        stub_git,  # type: ignore[arg-type]
                        scan,
                        manifest_path,
                        "/base_commit_sha",
                        "base_commit_sha",
                        sha,
                        target,
                        shallow_or_partial=shallow_or_partial,
                        repository=checker.SELF_REPOSITORY,
                        base_branch=base_branch,
                    )
                    self.assertEqual(scan.valid, 1)
                    self.assertEqual(scan.policy, 0)
                    self.assertEqual(scan.invalid, 0)
                    self.assertEqual(scan.incomplete, 0)
                    self.assertEqual(scan.findings, [])

    def test_historical_squashed_release_exact_tuples_pass_in_shallow_clone(
        self,
    ) -> None:
        target = self.root_commit
        for manifest_path, base_branch, sha in (
            checker._HISTORICAL_SQUASHED_RELEASE_BASE_COMMITS
        ):
            wid = manifest_path.split("/")[2]
            target = self.commit_manifest_at(
                manifest_path,
                wid,
                f"repository: oahcom/AiMemoryBrainArchitecture\n"
                f"base_branch: {base_branch}\n"
                f"base_commit_sha: {sha}\n",
            )

        baseline = self.root / "baseline.txt"
        baseline.write_text("# empty baseline\n", encoding="utf-8")

        complete_res = self.run_checker(target, "--baseline", "baseline.txt")
        self.assertEqual(
            complete_res.returncode, 0, complete_res.stdout + complete_res.stderr
        )
        expected_valid = f"valid={len(checker._HISTORICAL_SQUASHED_RELEASE_BASE_COMMITS)}"
        self.assertIn(expected_valid, complete_res.stdout)
        self.assertIn("policy=0", complete_res.stdout)
        self.assertIn("invalid=0", complete_res.stdout)
        self.assertIn("incomplete=0", complete_res.stdout)
        self.assertEqual(self.finding_lines(complete_res.stdout), [])

        shallow_root = Path(self.temp.name) / "shallow-squashed"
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

        shallow_res = self.run_checker(target, root=shallow_root)
        self.assertEqual(
            shallow_res.returncode, 0, shallow_res.stdout + shallow_res.stderr
        )
        self.assertIn(expected_valid, shallow_res.stdout)
        self.assertIn("policy=0", shallow_res.stdout)
        self.assertIn("invalid=0", shallow_res.stdout)
        self.assertIn("incomplete=0", shallow_res.stdout)
        self.assertEqual(self.finding_lines(shallow_res.stdout), [])

    def test_historical_squashed_release_mismatches_fail_closed_as_policy(
        self,
    ) -> None:
        stub_git = _StubNonAncestorGit()
        target = self.root_commit
        sample_path = "14-ai-development/work-items/AID-2027-580/manifest.yaml"
        sample_branch = "release/2026-12-11"
        sample_sha = "4f7e20eb902256a2f4cf8e7c13f374b909daa3ff"
        other_sha = "1f8951c616543f016acb9291eaf81462b4ef7876"

        cases = [
            (
                "wrong_path",
                "14-ai-development/work-items/AID-2026-999/manifest.yaml",
                "/base_commit_sha",
                "base_commit_sha",
                sample_branch,
                sample_sha,
            ),
            (
                "wrong_base_branch_main",
                sample_path,
                "/base_commit_sha",
                "base_commit_sha",
                "main",
                sample_sha,
            ),
            (
                "wrong_base_branch_rel1212",
                sample_path,
                "/base_commit_sha",
                "base_commit_sha",
                "release/2026-12-12",
                sample_sha,
            ),
            (
                "missing_base_branch",
                sample_path,
                "/base_commit_sha",
                "base_commit_sha",
                None,
                sample_sha,
            ),
            (
                "wrong_sha",
                sample_path,
                "/base_commit_sha",
                "base_commit_sha",
                sample_branch,
                "a" * 40,
            ),
            (
                "swapped_valid_sha_from_other_work_item",
                sample_path,
                "/base_commit_sha",
                "base_commit_sha",
                sample_branch,
                other_sha,
            ),
            (
                "nested_pointer",
                sample_path,
                "/baseline/base_commit_sha",
                "base_commit_sha",
                sample_branch,
                sample_sha,
            ),
            (
                "different_field_name",
                sample_path,
                "/base_sha",
                "base_sha",
                sample_branch,
                sample_sha,
            ),
        ]

        for name, manifest_path, pointer, field, base_branch, sha in cases:
            with self.subTest(case=name):
                scan = checker.Scan(manifests=1)
                checker.inspect_pointer(
                    stub_git,  # type: ignore[arg-type]
                    scan,
                    manifest_path,
                    pointer,
                    field,
                    sha,
                    target,
                    shallow_or_partial=False,
                    repository=checker.SELF_REPOSITORY,
                    base_branch=base_branch,
                )
                self.assertEqual(scan.valid, 0)
                self.assertEqual(scan.policy, 1)
                self.assertEqual(scan.invalid, 0)
                self.assertEqual(len(scan.findings or []), 1)
                self.assertIn(
                    "reason=commit_is_not_ancestor",
                    (scan.findings or [])[0].line,
                )

    def test_historical_squashed_release_mismatch_fails_end_to_end_as_policy(
        self,
    ) -> None:
        self.git("checkout", "-b", "side-branch")
        (self.root / "side-file.txt").write_text("side\n", encoding="utf-8")
        self.git("add", "side-file.txt")
        self.git("commit", "-m", "side commit")
        side_sha = self.git_text("rev-parse", "HEAD")

        self.git("checkout", "main")
        target = self.commit_manifest_at(
            "14-ai-development/work-items/AID-2027-580/manifest.yaml",
            "AID-2027-580",
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            "base_branch: release/2026-12-11\n"
            f"base_commit_sha: {side_sha}\n",
        )
        result = self.run_checker(target)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("POLICY ", result.stdout)
        self.assertIn("reason=commit_is_not_ancestor", result.stdout)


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
