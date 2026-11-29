#!/usr/bin/env python3
"""Phase-one tests for fixed-family manifest blob-pin verification."""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


HERE = Path(__file__).resolve().parent
GATE = HERE / "check_manifest_blob_pins.py"
MANIFEST = "14-ai-development/work-items/AID-2026-900/manifest.yaml"


def git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )
    return result.stdout.decode("utf-8", "strict").strip()


def commit_tree(root: Path, files: dict[str, str | bytes]) -> str:
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(
            content if isinstance(content, bytes) else content.encode("utf-8")
        )
    git(root, "add", ".")
    subprocess.run(
        [
            "git", "-c", "user.name=Test",
            "-c", "user.email=test@example.invalid",
            "commit", "-m", "fixture",
        ],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )
    return git(root, "rev-parse", "HEAD")


def git_blob_sha(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


class BlobPinsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        git(self.root, "init", "-q")
        git(self.root, "config", "user.name", "Test")
        git(self.root, "config", "user.email", "test@example.invalid")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def run_gate(
        self,
        commit: str = "HEAD",
        env: dict[str, str] | None = None,
    ) -> tuple[int, str, str]:
        process_env = os.environ.copy()
        if env is not None:
            process_env.update(env)
        result = subprocess.run(
            [
                sys.executable, str(GATE),
                "--root", str(self.root),
                "--commit", commit,
            ],
            text=True,
            capture_output=True,
            env=process_env,
            check=False,
        )
        return result.returncode, result.stdout, result.stderr

    @staticmethod
    def manifest(path: str, digest: str) -> str:
        return (
            "work_item_id: AID-2026-900\n"
            f"root: {path}\n"
            f'root_blob: "{digest}"\n'
        )

    def make_candidate(
        self,
        data: bytes = b"fixture bytes\n",
        declared: str | None = None,
        path: str = "README.md",
    ) -> str:
        digest = declared if declared is not None else git_blob_sha(data)
        return commit_tree(
            self.root,
            {
                path: data,
                MANIFEST: self.manifest(path, digest),
            },
        )

    def test_valid_pin_and_phase_one_conservation_pass(self) -> None:
        self.make_candidate()
        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("candidate_instances=1 verified=1 mismatch=0", out)
        self.assertIn(
            "path_missing=0 unresolved=0 non_blob=0 unclassified=0",
            out,
        )
        self.assertIn("silent=0", out)
        self.assertIn("conservation_classifications=1=1+0+0+0+0+0", out)
        self.assertIn(
            "conservation_occurrences=NOT_APPLICABLE_PHASE_ONE",
            out,
        )

    def test_mismatch_reports_full_finding_fields(self) -> None:
        data = b"fixture bytes\n"
        wrong = "0" * 40
        self.make_candidate(data=data, declared=wrong)
        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("MISMATCH manifest=" + MANIFEST, out)
        self.assertIn("field=index.root", out)
        self.assertIn("classification=MISMATCH", out)
        self.assertIn("reason=VALUE_MISMATCH", out)
        self.assertIn(f"declared={wrong}", out)
        self.assertIn(f"actual={git_blob_sha(data)}", out)

    def test_missing_locator_is_path_missing_not_silent(self) -> None:
        commit_tree(
            self.root,
            {MANIFEST: self.manifest("absent.md", "1" * 40)},
        )
        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("classification=PATH_MISSING", out)
        self.assertIn("reason=LOCATOR_PATH_MISSING", out)
        self.assertIn("silent=0", out)

    def test_missing_path_declaration_is_path_missing(self) -> None:
        commit_tree(
            self.root,
            {
                MANIFEST:
                    'work_item_id: AID-2026-900\nroot_blob: "' + "1" * 40 + '"\n'
            },
        )
        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("classification=PATH_MISSING", out)
        self.assertIn("reason=LOCATOR_MISSING", out)
        self.assertIn("silent=0", out)

    def test_non_blob_commit_object_is_classified_after_locator_scope(self) -> None:
        source = commit_tree(self.root, {"source.md": b"source\n"})
        candidate = commit_tree(
            self.root,
            {
                "source.md": b"source\n",
                MANIFEST: self.manifest("source.md", source),
            },
        )
        code, out, err = self.run_gate(candidate)
        self.assertEqual(code, 0, out + err)
        self.assertIn("NON_BLOB", out)
        self.assertIn("classification=NON_BLOB", out)
        self.assertIn("reason=DECLARED_OBJECT_NOT_BLOB", out)
        self.assertIn("object_type=commit", out)

    def test_missing_source_commit_is_unresolved_exit_one(self) -> None:
        missing_source = "f" * 40
        source_data = b"source\n"
        source_digest = git_blob_sha(source_data)
        commit_tree(
            self.root,
            {
                "source.md": source_data,
                MANIFEST: (
                    f"d_source_commit: {missing_source}\n"
                    "d_source_blobs:\n"
                    f"  - 'source.md: {source_digest}'\n"
                ),
            },
        )
        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("UNRESOLVED", out)
        self.assertIn("classification=UNRESOLVED", out)
        self.assertIn("reason=SOURCE_MISSING", out)
        self.assertIn(f"declared={source_digest}", out)
        self.assertNotIn("INCOMPLETE:", err)

    def test_missing_declared_object_does_not_short_circuit_locator(self) -> None:
        data = b"locator remains available\n"
        missing_object = "f" * 40
        commit_tree(
            self.root,
            {
                "locator.md": data,
                MANIFEST: self.manifest("locator.md", missing_object),
            },
        )
        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("classification=MISMATCH", out)
        self.assertIn("VALUE_MISMATCH_OBJECT_UNAVAILABLE", out)
        self.assertIn("object_type=missing", out)
        self.assertIn(f"actual={git_blob_sha(data)}", out)

    def test_sha256_matching_pin_passes(self) -> None:
        data = b"prompt snapshot\n"
        digest = hashlib.sha256(data).hexdigest()
        commit_tree(
            self.root,
            {
                "prompt.md": data,
                MANIFEST: (
                    "prompt:\n"
                    "  prompt_file: prompt.md\n"
                    f"  prompt_sha256: {digest}\n"
                ),
            },
        )
        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("candidate_instances=1 verified=1", out)
        self.assertIn("conservation_classifications=1=1+0+0+0+0+0", out)

    def test_sha256_mismatch_includes_not_queried(self) -> None:
        data = b"prompt snapshot\n"
        wrong = "0" * 64
        commit_tree(
            self.root,
            {
                "prompt.md": data,
                MANIFEST: (
                    "prompt:\n"
                    "  prompt_file: prompt.md\n"
                    f'  prompt_sha256: "{wrong}"\n'
                ),
            },
        )
        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("classification=MISMATCH", out)
        self.assertIn("object_type=not_queried", out)
        self.assertIn(f"actual={hashlib.sha256(data).hexdigest()}", out)

    def test_cli_reports_input_commit_candidate_commit_and_tree(self) -> None:
        commit = self.make_candidate()
        tree = git(self.root, "rev-parse", f"{commit}^{{tree}}")
        code, out, err = self.run_gate("HEAD")
        self.assertEqual(code, 0, out + err)
        self.assertIn("input_commit_revision=HEAD", out)
        self.assertIn(f"candidate_commit_sha={commit}", out)
        self.assertIn(f"candidate_tree_sha={tree}", out)

    def test_git_execution_failure_is_pure_incomplete_exit_two(self) -> None:
        self.make_candidate()
        code, out, err = self.run_gate(env={"PATH": ""})
        self.assertEqual(code, 2, out + err)
        self.assertIn("INCOMPLETE", err)
        self.assertNotIn("UNRESOLVED", out)
        self.assertNotIn("MISMATCH", out)
        self.assertNotIn("PATH_MISSING", out)

    def test_phase_one_does_not_discover_arbitrary_blob_sha256_keys(self) -> None:
        arbitrary = "1" * 64
        commit_tree(
            self.root,
            {
                MANIFEST: (
                    "work_item_id: AID-2026-900\n"
                    "arbitrary_section:\n"
                    f'  arbitrary_blob_sha256: "{arbitrary}"\n'
                ),
            },
        )
        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("candidate_instances=0", out)
        self.assertIn("verified=0 mismatch=0 path_missing=0", out)
        self.assertIn("silent=0", out)

    def test_prompt_digest_and_byte_count_are_separate_occurrences(self) -> None:
        data = b"prompt bytes\n"
        commit_tree(
            self.root,
            {
                "prompt.md": data,
                MANIFEST: (
                    "prompt:\n"
                    "  prompt_file: prompt.md\n"
                    f"  prompt_sha256: {hashlib.sha256(data).hexdigest()}\n"
                    f"  prompt_bytes: {len(data)}\n"
                ),
            },
        )
        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("candidate_instances=2 verified=2", out)
        self.assertIn("conservation_classifications=2=2+0+0+0+0+0", out)

    def test_candidate_revision_missing_is_unresolved_exit_one(self) -> None:
        code, out, err = self.run_gate("not-a-real-revision")
        self.assertEqual(code, 1, out + err)
        self.assertIn("UNRESOLVED(SOURCE_MISSING)", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
