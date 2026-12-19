#!/usr/bin/env python3
"""Tests for trusted-roots/ admission and git tree-mode fencing (SEC12-06)."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EMPTY_SCHEMA_REGISTRY = (
    'schema_registry_version: "1"\n'
    "excluded_records:\n"
)

CHECKER = Path(__file__).resolve().parent / "ci" / "check_repository_hygiene.py"
sys.path.insert(0, str(Path(__file__).resolve().parent / "ci"))

import check_repository_hygiene  # noqa: E402

EMPTY_REVIEW_BASELINE = check_repository_hygiene._serialize_review_baseline(frozenset())


def git(repo, *args):
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
        encoding="utf-8",
        errors="replace",
    ).stdout.strip()


class TrustedRootsRepositoryHygieneTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.repo = Path(self.tempdir.name)
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.name", "Hygiene Test")
        git(self.repo, "config", "user.email", "hygiene@example.invalid")

    def tearDown(self):
        self.tempdir.cleanup()

    def commit(self, files, *, with_registry=True, with_index=True, with_baseline=True):
        files = dict(files)
        if with_registry:
            files.setdefault(
                "14-ai-development/work-items/manifest-schema-registry.yaml",
                EMPTY_SCHEMA_REGISTRY,
            )
        if with_index:
            files.setdefault("14-ai-development/work-items/AID-2026-001/manifest.yaml", "id: AID-2026-001\n")
            files.setdefault(
                "14-ai-development/work-items/INDEX.md",
                "| [AID-2026-001](AID-2026-001/manifest.yaml) |\n",
            )
        if with_baseline:
            files.setdefault("scripts/ci/baselines/review-contract.txt", EMPTY_REVIEW_BASELINE)
        for rel_path, content in files.items():
            target = self.repo / rel_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "fixture commit")
        return git(self.repo, "rev-parse", "HEAD")

    def seed_base(self):
        return self.commit({"README.md": "# base\n"})

    def checker_environment(self):
        env = dict(os.environ)
        env.pop("GIT_OBJECT_DIRECTORY", None)
        env.pop("GIT_ALTERNATE_OBJECT_DIRECTORIES", None)
        return env

    def run_checker(self, base, head):
        return subprocess.run(
            [sys.executable, str(CHECKER), "--base", base, "--head", head],
            cwd=self.repo,
            env=self.checker_environment(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            errors="replace",
        )

    def assert_admission_passes(self, base, head):
        result = self.run_checker(base, head)
        self.assertEqual(result.returncode, 0, msg=f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}")

    def assert_admission_fails(self, base, head, rejected_path):
        result = self.run_checker(base, head)
        self.assertEqual(result.returncode, 1, msg=f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}")
        self.assertIn(rejected_path, result.stderr)

    def test_trusted_root_signer_registry_is_admitted(self):
        # SEC12-06: only the APR DSSE verifier's pinned signer registry is
        # admitted; the trust-root directory itself is not an allowlist.
        base = self.seed_base()
        head = self.commit({
            "trusted-roots/approval-signers.json": '{"signers": []}\n',
        })

        self.assertEqual(
            check_repository_hygiene.tree_entries(str(self.repo), head)[
                "trusted-roots/approval-signers.json"
            ],
            "100644",
        )
        self.assert_admission_passes(base, head)

    def test_trusted_roots_prefix_is_fenced_before_generic_suffixes(self):
        invalid_paths = (
            "trusted-roots/rogue.py",
            "trusted-roots/README.md",
            "trusted-roots/approval-signers.json/evil.py",
        )
        for path in invalid_paths:
            with self.subTest(path=path):
                self.assertFalse(check_repository_hygiene.is_allowed_new_path(path))

        base = self.seed_base()
        head = self.commit({path: "untrusted\n" for path in invalid_paths})
        result = self.run_checker(base, head)
        self.assertEqual(
            result.returncode,
            1,
            msg=f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}",
        )
        for path in invalid_paths:
            self.assertIn(f"no allowlist rule for '{path}'", result.stderr)

    def test_trusted_roots_case_and_separator_aliases_rejected_by_git_fixture(self):
        invalid_paths = (
            "Trusted-roots/rogue.py",
            "TRUSTED-ROOTS/rogue.py",
            "trusted-roots\\rogue.py",
            "trusted-roots./rogue.py",
            "trusted-roots /rogue.py",
            "TRUSTED-ROOTS. /rogue.py",
            " trusted-roots/rogue.py",
            "foo/ trusted-roots/rogue.py",
            "trusted-roots\t/rogue.py",
            "\ttrusted-roots/rogue.py",
        )
        noncanonical_registry_aliases = (
            "Trusted-roots/approval-signers.json",
            "trusted-roots\\approval-signers.json",
            "trusted-roots./approval-signers.json",
            "trusted-roots /approval-signers.json",
            " trusted-roots/approval-signers.json",
            "foo/ trusted-roots/approval-signers.json",
            "trusted-roots\t/approval-signers.json",
            "\ttrusted-roots/approval-signers.json",
        )
        for path in noncanonical_registry_aliases:
            with self.subTest(noncanonical_registry_alias=path):
                self.assertFalse(check_repository_hygiene.is_allowed_new_path(path))
        base = self.seed_base()
        head = self.commit({path: "untrusted\n" for path in invalid_paths})
        result = self.run_checker(base, head)
        self.assertEqual(
            result.returncode,
            1,
            msg=f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}",
        )
        for path in invalid_paths:
            with self.subTest(path=path):
                self.assertFalse(check_repository_hygiene.is_allowed_new_path(path))
                self.assertIn(f"no allowlist rule for '{path}'", result.stderr)

    def test_trusted_roots_whitespace_alias_symlink_and_gitlink_modes_are_rejected(self):
        whitespace_alias_paths = (
            " trusted-roots/rogue.py",
            "foo/ trusted-roots/rogue.py",
            "trusted-roots\t/rogue.py",
            "\ttrusted-roots/rogue.py",
        )
        base = self.seed_base()

        for mode, label in (("120000", "symlink"), ("160000", "gitlink")):
            for rel_path in whitespace_alias_paths:
                with self.subTest(mode=label, path=rel_path):
                    git(self.repo, "checkout", "-q", base)
                    git(self.repo, "clean", "-fdq")
                    if mode == "120000":
                        link = self.repo / rel_path
                        link.parent.mkdir(parents=True, exist_ok=True)
                        link.symlink_to("../../outside/rogue.py")
                        git(self.repo, "add", "-f", "-A")
                        git(
                            self.repo,
                            "commit",
                            "-q",
                            "-m",
                            f"add whitespace alias symlink {rel_path}",
                        )
                    else:
                        git(
                            self.repo,
                            "update-index",
                            "--add",
                            "--cacheinfo",
                            f"160000,{base},{rel_path}",
                        )
                        git(
                            self.repo,
                            "commit",
                            "-q",
                            "-m",
                            f"add whitespace alias gitlink {rel_path}",
                        )
                    head = git(self.repo, "rev-parse", "HEAD")
                    self.assertEqual(
                        check_repository_hygiene.tree_entries(str(self.repo), head)[
                            rel_path
                        ],
                        mode,
                    )
                    result = self.run_checker(base, head)
                    self.assertEqual(
                        result.returncode,
                        1,
                        msg=f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}",
                    )
                    self.assertIn(
                        f"non-regular Git tree mode '{mode}'",
                        result.stderr,
                    )

    def test_trusted_roots_alias_symlink_mode_is_rejected(self):
        base = self.seed_base()
        link = self.repo / "TRUSTED-ROOTS\\approval-signers.json"
        link.symlink_to("../../outside/approval-signers.json")
        git(self.repo, "add", "-f", "-A")
        git(self.repo, "commit", "-q", "-m", "add aliased symlink trust root registry")
        head = git(self.repo, "rev-parse", "HEAD")
        result = self.run_checker(base, head)
        self.assertEqual(
            result.returncode,
            1,
            msg=f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}",
        )
        self.assertIn("non-regular Git tree mode '120000'", result.stderr)

    def test_trusted_root_signer_registry_symlink_mode_is_rejected(self):
        base = self.seed_base()
        link = self.repo / "trusted-roots" / "approval-signers.json"
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to("../../outside/approval-signers.json")
        git(self.repo, "add", "-f", "-A")
        git(self.repo, "commit", "-q", "-m", "add symlink trust root registry")
        head = git(self.repo, "rev-parse", "HEAD")

        self.assertEqual(
            check_repository_hygiene.tree_entries(str(self.repo), head)[
                str(link.relative_to(self.repo))
            ],
            "120000",
        )
        result = self.run_checker(base, head)
        self.assertEqual(
            result.returncode,
            1,
            msg=f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}",
        )
        self.assertIn("non-regular Git tree mode '120000'", result.stderr)

    def test_trusted_root_signer_registry_gitlink_mode_is_rejected(self):
        base = self.seed_base()
        git(
            self.repo,
            "update-index",
            "--add",
            "--cacheinfo",
            f"160000,{base},trusted-roots/approval-signers.json",
        )
        git(self.repo, "commit", "-q", "-m", "add gitlink trust root registry")
        head = git(self.repo, "rev-parse", "HEAD")

        self.assertEqual(
            check_repository_hygiene.tree_entries(str(self.repo), head)[
                "trusted-roots/approval-signers.json"
            ],
            "160000",
        )
        result = self.run_checker(base, head)
        self.assertEqual(
            result.returncode,
            1,
            msg=f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}",
        )
        self.assertIn("non-regular Git tree mode '160000'", result.stderr)

    def test_unapproved_trusted_root_paths_remain_rejected(self):
        base = self.seed_base()
        invalid_paths = (
            "trusted-roots/other-signers.json",
            "trusted-roots/approval-signers.json.bak",
            "trusted-roots/nested/approval-signers.json",
        )
        head = self.commit({path: '{"signers": []}\n' for path in invalid_paths})

        for path in invalid_paths:
            with self.subTest(path=path):
                self.assert_admission_fails(base, head, path)

if __name__ == "__main__":
    unittest.main()
