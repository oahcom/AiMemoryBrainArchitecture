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

    def resolve_release_branch(self, branch: str) -> str | None:
        return None

    def list_release_branches(self) -> list[str]:
        return []

    def has_common_ancestor(self, commit_a: str, commit_b: str) -> bool:
        return False

    def read_manifest_base_pointer(
        self, commit: str, manifest: str
    ) -> tuple[str | None, str | None] | None:
        return None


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

    def _setup_squashed_release_history(
        self,
        release_branch: str = "release/2026-12-11",
        manifest_path: str = "14-ai-development/work-items/AID-2027-580/manifest.yaml",
        work_item_id: str = "AID-2027-580",
    ) -> tuple[str, str, str, str]:
        """Create a release branch with a manifest, then squash-merge it into main.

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
        return pre_squash_main, rel_base_sha, rel_other_sha, post_squash_main

    def test_no_hardcoded_historical_exemption_table(self) -> None:
        self.assertFalse(
            hasattr(checker, "_HISTORICAL_SQUASHED_RELEASE_BASE_COMMITS")
        )

    def test_squashed_release_manifest_passes_via_declared_release_provenance(
        self,
    ) -> None:
        pre_squash, rel_base_sha, _, post_squash = (
            self._setup_squashed_release_history()
        )

        # Confirm rel_base_sha is NOT a direct ancestor of post_squash main.
        anc = subprocess.run(
            ["git", "merge-base", "--is-ancestor", rel_base_sha, post_squash],
            cwd=self.root,
            check=False,
        )
        self.assertEqual(anc.returncode, 1)

        # 1. Standalone full-commit scan passes.
        standalone = self.run_checker(post_squash)
        self.assertEqual(
            standalone.returncode, 0, standalone.stdout + standalone.stderr
        )
        self.assertIn("valid=1", standalone.stdout)
        self.assertIn("policy=0", standalone.stdout)
        self.assertIn("invalid=0", standalone.stdout)

        # 2. Release-promotion PR itself (--base-commit pre_squash) passes because
        # the declared release branch carries the exact (base_branch, base_commit_sha).
        promo = self.run_checker(post_squash, "--base-commit", pre_squash)
        self.assertEqual(promo.returncode, 0, promo.stdout + promo.stderr)
        self.assertIn("valid=1", promo.stdout)
        self.assertIn("policy=0", promo.stdout)

        # 3. Follow-up PR on main (manifest unchanged from post_squash) passes.
        (self.root / "unrelated.txt").write_text("hi\n", encoding="utf-8")
        self.git("add", "unrelated.txt")
        self.git("commit", "-m", "unrelated PR commit")
        pr_head = self.git_text("rev-parse", "HEAD")
        followup = self.run_checker(pr_head, "--base-commit", post_squash)
        self.assertEqual(
            followup.returncode, 0, followup.stdout + followup.stderr
        )
        self.assertIn("valid=1", followup.stdout)
        self.assertIn("policy=0", followup.stdout)

        # 4. Works when only refs/remotes/origin/release/YYYY-MM-DD exists (no local branch).
        rel_tip = self.git_text("rev-parse", "refs/heads/release/2026-12-11")
        self.git("update-ref", "refs/remotes/origin/release/2026-12-11", rel_tip)
        self.git("branch", "-D", "release/2026-12-11")
        remote_only = self.run_checker(pr_head, "--base-commit", post_squash)
        self.assertEqual(
            remote_only.returncode, 0, remote_only.stdout + remote_only.stderr
        )
        self.assertIn("valid=1", remote_only.stdout)
        self.assertIn("policy=0", remote_only.stdout)

    def test_forged_sha_with_release_branch_fails_closed_as_invalid(
        self,
    ) -> None:
        _, _, _, post_squash = self._setup_squashed_release_history()
        forged_target = self.commit_manifest_at(
            "14-ai-development/work-items/AID-2027-991/manifest.yaml",
            "AID-2027-991",
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            "base_branch: release/2026-12-11\n"
            f"base_commit_sha: {'a' * 40}\n",
        )
        result = self.run_checker(forged_target, "--base-commit", post_squash)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("INVALID ", result.stdout)
        self.assertIn("reason=object_missing_in_complete_object_database", result.stdout)

    def test_current_pr_adding_unreachable_base_commit_fails_closed(
        self,
    ) -> None:
        _, rel_base_sha, _, post_squash = self._setup_squashed_release_history()
        # Attacker or misconfigured PR adds a brand-new manifest on main copying
        # a real commit SHA from release/2026-12-11 that is NOT an ancestor of main
        # and was never committed at this manifest path on release/2026-12-11.
        pr_head = self.commit_manifest_at(
            "14-ai-development/work-items/AID-2027-999/manifest.yaml",
            "AID-2027-999",
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            "base_branch: release/2026-12-11\n"
            f"base_commit_sha: {rel_base_sha}\n",
        )
        result = self.run_checker(pr_head, "--base-commit", post_squash)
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
        _, _, rel_other_sha, post_squash = self._setup_squashed_release_history()
        # Tamper with existing archived AID-2027-580 manifest to point to another
        # real commit on release/2026-12-11 that differs from both base_commit
        # and the manifest recorded on release/2026-12-11.
        pr_head = self.commit_manifest_at(
            "14-ai-development/work-items/AID-2027-580/manifest.yaml",
            "AID-2027-580",
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            "base_branch: release/2026-12-11\n"
            f"base_commit_sha: {rel_other_sha}\n",
        )
        result = self.run_checker(pr_head, "--base-commit", post_squash)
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

    def test_invalid_base_commit_argument_fails_closed_as_incomplete(
        self,
    ) -> None:
        target = self.commit_manifest(f"base_commit_sha: {self.root_commit}\n")
        result = self.run_checker(target, "--base-commit", "not-a-sha")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn(
            "INCOMPLETE: --base-commit must be a full 40-character commit SHA",
            result.stderr,
        )
        self.assertNotIn("--commit must be", result.stderr)

    def test_standalone_mode_forged_new_manifest_with_release_sha_fails_closed(
        self,
    ) -> None:
        _, rel_base_sha, _, _ = self._setup_squashed_release_history()
        # Without --base-commit, a newly added manifest pointing to a real
        # commit on release/2026-12-11 that was never recorded at this manifest
        # path on that release branch (or its descendant release branches) MUST
        # fail closed.
        forged = self.commit_manifest_at(
            "14-ai-development/work-items/AID-2027-998/manifest.yaml",
            "AID-2027-998",
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            "base_branch: release/2026-12-11\n"
            f"base_commit_sha: {rel_base_sha}\n",
        )
        result = self.run_checker(forged)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "POLICY 14-ai-development/work-items/AID-2027-998/manifest.yaml :: "
            "/base_commit_sha reason=commit_is_not_ancestor",
            result.stdout,
        )
        self.assertIn("valid=1", result.stdout)
        self.assertIn("policy=1", result.stdout)

    def test_standalone_mode_tampering_historical_manifest_sha_fails_closed(
        self,
    ) -> None:
        _, _, rel_other_sha, _ = self._setup_squashed_release_history()
        tampered = self.commit_manifest_at(
            "14-ai-development/work-items/AID-2027-580/manifest.yaml",
            "AID-2027-580",
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            "base_branch: release/2026-12-11\n"
            f"base_commit_sha: {rel_other_sha}\n",
        )
        result = self.run_checker(tampered)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "POLICY 14-ai-development/work-items/AID-2027-580/manifest.yaml :: "
            "/base_commit_sha reason=commit_is_not_ancestor",
            result.stdout,
        )
        self.assertIn("policy=1", result.stdout)

    def test_successor_release_branch_provenance_passes_and_unrelated_rejects(
        self,
    ) -> None:
        _, rel_base_sha, _, post_squash = self._setup_squashed_release_history()

        # Create successor release/2026-12-12 descending from release/2026-12-11,
        # carrying AID-2027-927 whose base_branch is release/2026-12-11.
        self.git("checkout", "-b", "release/2026-12-12", "release/2026-12-11")
        rel12_commit = self.commit_manifest_at(
            "14-ai-development/work-items/AID-2027-927/manifest.yaml",
            "AID-2027-927",
            "repository: oahcom/AiMemoryBrainArchitecture\n"
            "base_branch: release/2026-12-11\n"
            f"base_commit_sha: {rel_base_sha}\n",
        )

        # Cherry-pick AID-2027-927 onto main (standalone and with --base-commit).
        self.git("checkout", "main")
        self.git("cherry-pick", rel12_commit)
        main_head = self.git_text("rev-parse", "HEAD")

        standalone = self.run_checker(main_head)
        self.assertEqual(
            standalone.returncode, 0, standalone.stdout + standalone.stderr
        )
        self.assertIn("valid=2", standalone.stdout)
        self.assertIn("policy=0", standalone.stdout)

        with_base = self.run_checker(main_head, "--base-commit", post_squash)
        self.assertEqual(
            with_base.returncode, 0, with_base.stdout + with_base.stderr
        )
        self.assertIn("valid=2", with_base.stdout)
        self.assertIn("policy=0", with_base.stdout)

        # An unrelated release branch (not descending from release/2026-12-11)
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

    def test_deleted_release_branch_falls_back_to_immutable_archive_tags(
        self,
    ) -> None:
        _, _, _, post_squash = self._setup_squashed_release_history()
        rel_tip = self.git_text("rev-parse", "refs/heads/release/2026-12-11")
        rel_tree = self.git_text(
            "rev-parse", "refs/heads/release/2026-12-11^{tree}"
        )
        self.git("branch", "-D", "release/2026-12-11")

        # Without branch or archive tag, resolution fails closed.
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

        # Annotated and lightweight immutable archive tags pass in priority order.
        for tag_name, annotated in (
            ("archive/release/2026-12-11", True),
            ("archive/release-2026-12-11", False),
            ("release/2026-12-11", True),
        ):
            with self.subTest(tag=tag_name):
                if annotated:
                    self.git(
                        "tag",
                        "-a",
                        tag_name,
                        "-m",
                        f"archive {tag_name}",
                        rel_tip,
                    )
                else:
                    self.git("tag", tag_name, rel_tip)
                res = self.run_checker(post_squash)
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                self.assertIn("valid=1", res.stdout)
                self.assertIn("policy=0", res.stdout)
                self.git("tag", "-d", tag_name)


if __name__ == "__main__":
    unittest.main()
