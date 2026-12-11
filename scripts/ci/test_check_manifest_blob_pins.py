#!/usr/bin/env python3
"""Tests for manifest blob-pin verification and base-relative failure sets."""
from __future__ import annotations

import hashlib
import io
import re
from collections import Counter
from contextlib import redirect_stderr
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

import check_manifest_blob_pins as checker
from failure_set_diff import Failure, FailureSetError, make_failure_key


HERE = Path(__file__).resolve().parent
GATE = HERE / "check_manifest_blob_pins.py"

SESSION_EVIDENCE = (
    HERE.parent / "governance" / "session_evidence"
)
sys.path.insert(0, str(SESSION_EVIDENCE))

import blob_pins as session_blob_pins


def git(root, *args, data=None):
    return subprocess.run(
        ["git", *args],
        cwd=root,
        input=data,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    ).stdout.decode().strip()


def commit_tree(root, files):
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(
            content if isinstance(content, bytes) else content.encode()
        )
    git(root, "add", ".")
    git(
        root,
        "-c", "user.name=Test",
        "-c", "user.email=test@example.invalid",
        "commit", "-m", "fixture",
    )
    return git(root, "rev-parse", "HEAD")


class BlobPinsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        git(self.root, "init", "-q")

    def tearDown(self):
        self.tmp.cleanup()

    def run_gate(self, commit="HEAD", *extra_args):
        p = subprocess.run(
            [
                sys.executable,
                str(GATE),
                "--root",
                str(self.root),
                "--commit",
                commit,
                *extra_args,
            ],
            text=True,
            capture_output=True,
        )
        return p.returncode, p.stdout, p.stderr

    def manifest(self, path, digest):
        return (
            "work_item_id: AID-2026-900\n"
            f"root: {path}\nroot_blob: \"{digest}\"\n"
        )

    @staticmethod
    def blob_sha(data):
        return hashlib.sha1(
            b"blob " + str(len(data)).encode() + b"\0" + data
        ).hexdigest()

    def write_manifest(self, document):
        path = self.root / "14-ai-development/work-items/AID-2026-900/manifest.yaml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")

    def test_valid_pin_is_silent_about_individual_pin(self):
        data = b"committed bytes\n"
        sha = self.blob_sha(data)
        commit = commit_tree(self.root, {
            "README.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                self.manifest("README.md", sha),
        })
        code, out, err = self.run_gate(commit)
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=1 ok=1 mismatch=0 path_missing=0 incomplete=0", out)
        self.assertNotIn("MISMATCH", out)

    def test_nested_authored_index_mirror_pin_is_checked(self):
        data = b"authored mirror bytes\n"
        wrong = "0" * 40
        commit_tree(self.root, {
            "docs/en/05-memory-runtime/README.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                (
                    "baseline_and_source_evidence:\n"
                    "  authored_indexes:\n"
                    "    - en_mirror: docs/en/05-memory-runtime/README.md\n"
                    f"      en_mirror_blob: \"{wrong}\"\n"
                ),
        })
        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=1", out)
        self.assertIn("ok=0", out)
        self.assertIn("mismatch=1", out)
        self.assertIn("path_missing=0", out)
        self.assertIn("incomplete=0", out)
        self.assertIn("excluded=0", out)
        self.assertIn("invalid=0", out)
        self.assertIn("pins_checked=1", out)
        self.assertIn(
            'HISTORICAL_REFERENCE_NOT_FOUND '
            'manifest="14-ai-development/work-items/AID-2026-900/manifest.yaml" '
            'field="authored_indexes[0].en_mirror" '
            'scope="reachable-history" '
            'locator="docs/en/05-memory-runtime/README.md" '
            f'declared="{wrong}" actual="" '
            'reason="declared blob is not present at the declared path in reachable history" '
            'classification="historical"',
            out,
        )
        self.assertIn("field=authored_indexes[0].en_mirror", out)
        self.assertIn("classification=MISMATCH", out)
        self.assertIn(
            "path=docs/en/05-memory-runtime/README.md",
            out,
        )
        self.assertIn(f"declared={wrong}", out)
        self.assertIn("actual=not-found-in-reachable-history", out)

    def test_changed_byte_is_rejected_with_declared_and_actual_digest(self):
        data = b"committed bytes\n"
        wrong = "0" * 40
        commit_tree(self.root, {
            "README.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                self.manifest("README.md", wrong),
        })
        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn(f"declared={wrong}", out)
        self.assertIn(f"actual={self.blob_sha(data)}", out)
        print(out.strip())

    def test_aid_2026_261_absent_prompt_sentinel_is_not_a_pin(self):
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-261/manifest.yaml": (
                "session_evidence:\n"
                "  - executed_prompt_snapshot_file: 14-ai-development/work-items/AID-2026-261/prompt-v1.md\n"
                f"    executed_prompt_sha256: \"{'0' * 64}\"\n"
                "    executed_prompt_bytes: 0\n"
            ),
        })
        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("PATH_MISSING", out)
        self.assertNotIn("prompt-v1.md", out)

    def test_unpinned_prompt_snapshot_path_missing_fails_closed(self):
        path = (
            "14-ai-development/work-items/AID-2026-900/"
            "prompt-v1.md"
        )
        field = (
            "session_evidence[0]."
            "executed_prompt_snapshot_file"
        )
        diagnostic = (
            f"PATH_MISSING prompt_snapshot path={path} "
            f"field={field}"
        )

        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml": (
                "work_item_id: AID-2026-900\n"
                "session_evidence:\n"
                "  - executed_prompt_snapshot_file: "
                f"{path}\n"
            ),
        })

        code, out, err = self.run_gate()

        self.assertEqual(code, 1, out + err)
        self.assertIn(diagnostic, out)
        self.assertIn("path_missing=1", out)
        self.assertIn("pins=0", out)

    def test_unpinned_prompt_snapshot_path_existing_passes(self):
        path = (
            "14-ai-development/work-items/AID-2026-900/"
            "prompt-v1.md"
        )
        diagnostic = (
            f"PATH_MISSING prompt_snapshot path={path} "
            "field=session_evidence[0]."
            "executed_prompt_snapshot_file"
        )

        commit_tree(self.root, {
            path: b"fixture prompt snapshot\n",
            "14-ai-development/work-items/AID-2026-900/manifest.yaml": (
                "work_item_id: AID-2026-900\n"
                "session_evidence:\n"
                "  - executed_prompt_snapshot_file: "
                f"{path}\n"
            ),
        })

        code, out, err = self.run_gate()

        self.assertEqual(code, 0, out + err)
        self.assertNotIn(diagnostic, out)
        self.assertNotIn("PATH_MISSING", out)
        self.assertIn("pins=0", out)

    def test_prompt_snapshot_missing_diagnostic_is_blob_scope(self):
        from filter_manifest_blob_pin_diagnostics import classify

        line = (
            "PATH_MISSING prompt_snapshot "
            "path=missing-prompt.md "
            "field=session_evidence[0].executed_prompt_snapshot_file"
        )

        self.assertEqual(classify(line), "blob")

    def test_absent_prompt_sentinel_requires_integer_zero_and_missing_path(self):
        manifest_path = (
            "14-ai-development/work-items/AID-2026-261/manifest.yaml"
        )
        snapshot_path = (
            "14-ai-development/work-items/AID-2026-261/prompt-v1.md"
        )
        digest = "0" * 64

        def manifest(byte_literal):
            return (
                "session_evidence:\n"
                f"  - executed_prompt_snapshot_file: {snapshot_path}\n"
                f'    executed_prompt_sha256: "{digest}"\n'
                f"    executed_prompt_bytes: {byte_literal}\n"
            )

        invalid_counts = (
            ("boolean_false", "false"),
            ("string_zero", '"0"'),
            ("float_zero", "0.0"),
        )

        for case_name, byte_literal in invalid_counts:
            with self.subTest(byte_count=case_name):
                commit = commit_tree(
                    self.root,
                    {
                        manifest_path: manifest(byte_literal),
                    },
                )

                git_repo = checker.Git(self.root)
                document = yaml.safe_load(
                    (self.root / manifest_path).read_text(encoding="utf-8")
                )
                item = document["session_evidence"][0]

                self.assertFalse(
                    checker.is_absent_prompt_snapshot_sentinel(
                        manifest_path, item, git_repo, commit
                    ),
                    f"{case_name} must not qualify as integer-zero sentinel",
                )

                code, out, err = self.run_gate(commit)
                self.assertNotEqual(
                    code,
                    0,
                    f"{case_name} unexpectedly passed:\n{out}\n{err}",
                )

        with self.subTest(byte_count="integer_zero_but_real_empty_file"):
            commit = commit_tree(
                self.root,
                {
                    manifest_path: manifest("0"),
                    snapshot_path: b"",
                },
            )

            git_repo = checker.Git(self.root)
            document = yaml.safe_load(
                (self.root / manifest_path).read_text(encoding="utf-8")
            )
            item = document["session_evidence"][0]

            self.assertFalse(
                checker.is_absent_prompt_snapshot_sentinel(
                    manifest_path, item, git_repo, commit
                ),
                "an existing zero-byte file must not qualify as absent",
            )

            code, out, err = self.run_gate(commit)

            self.assertNotEqual(
                code,
                0,
                f"real zero-byte snapshot unexpectedly passed:\n{out}\n{err}",
            )
            self.assertIn("MISMATCH", out + err)

    def test_absent_prompt_sentinel_rejects_malformed_digest(self):
        manifest_path = (
            "14-ai-development/work-items/AID-2026-261/manifest.yaml"
        )
        snapshot_path = (
            "14-ai-development/work-items/AID-2026-261/prompt-v1.md"
        )
        commit = commit_tree(self.root, {
            manifest_path: (
                "session_evidence:\n"
                f"  - executed_prompt_snapshot_file: {snapshot_path}\n"
                '    executed_prompt_sha256: "not-a-sha256"\n'
                "    executed_prompt_bytes: 0\n"
            ),
        })

        git_repo = checker.Git(self.root)
        document = yaml.safe_load(
            (self.root / manifest_path).read_text(encoding="utf-8")
        )
        item = document["session_evidence"][0]

        self.assertFalse(
            checker.is_absent_prompt_snapshot_sentinel(
                manifest_path, item, git_repo, commit
            ),
            "a malformed digest must not qualify as the absent-prompt sentinel",
        )

        code, out, err = self.run_gate(commit)
        self.assertNotEqual(
            code,
            0,
            f"malformed digest unexpectedly passed:\n{out}\n{err}",
        )

    def test_absent_prompt_sentinel_rejects_shortened_digest(self):
        manifest_path = (
            "14-ai-development/work-items/AID-2026-261/manifest.yaml"
        )
        snapshot_path = (
            "14-ai-development/work-items/AID-2026-261/prompt-v1.md"
        )
        shortened_digest = "0" * 63
        commit = commit_tree(self.root, {
            manifest_path: (
                "session_evidence:\n"
                f"  - executed_prompt_snapshot_file: {snapshot_path}\n"
                f'    executed_prompt_sha256: "{shortened_digest}"\n'
                "    executed_prompt_bytes: 0\n"
            ),
        })

        git_repo = checker.Git(self.root)
        document = yaml.safe_load(
            (self.root / manifest_path).read_text(encoding="utf-8")
        )
        item = document["session_evidence"][0]

        self.assertFalse(
            checker.is_absent_prompt_snapshot_sentinel(
                manifest_path, item, git_repo, commit
            ),
            "a 63-character digest must not qualify as the 64-zero sentinel",
        )

        code, out, err = self.run_gate(commit)
        self.assertNotEqual(
            code,
            0,
            f"shortened digest unexpectedly passed:\n{out}\n{err}",
        )

    def test_absent_prompt_sentinel_rejects_null_digest(self):
        manifest_path = (
            "14-ai-development/work-items/AID-2026-261/manifest.yaml"
        )
        snapshot_path = (
            "14-ai-development/work-items/AID-2026-261/prompt-v1.md"
        )
        commit = commit_tree(self.root, {
            manifest_path: (
                "session_evidence:\n"
                f"  - executed_prompt_snapshot_file: {snapshot_path}\n"
                "    executed_prompt_sha256: null\n"
                "    executed_prompt_bytes: 0\n"
            ),
        })

        git_repo = checker.Git(self.root)
        document = yaml.safe_load(
            (self.root / manifest_path).read_text(encoding="utf-8")
        )
        item = document["session_evidence"][0]

        self.assertIsNone(item["executed_prompt_sha256"])
        self.assertFalse(
            checker.is_absent_prompt_snapshot_sentinel(
                manifest_path, item, git_repo, commit
            ),
            "a null digest must not qualify as the absent-prompt sentinel",
        )

        code, out, err = self.run_gate(commit)
        self.assertNotEqual(
            code,
            0,
            f"null digest unexpectedly passed:\n{out}\n{err}",
        )

    def test_absent_prompt_sentinel_rejects_nonzero_integer_bytes(self):
        manifest_path = (
            "14-ai-development/work-items/AID-2026-261/manifest.yaml"
        )
        snapshot_path = (
            "14-ai-development/work-items/AID-2026-261/prompt-v1.md"
        )
        commit = commit_tree(self.root, {
            manifest_path: (
                "session_evidence:\n"
                f"  - executed_prompt_snapshot_file: {snapshot_path}\n"
                f'    executed_prompt_sha256: "{"0" * 64}"\n'
                "    executed_prompt_bytes: 1\n"
            ),
        })

        git_repo = checker.Git(self.root)
        document = yaml.safe_load(
            (self.root / manifest_path).read_text(encoding="utf-8")
        )
        item = document["session_evidence"][0]

        self.assertIs(type(item["executed_prompt_bytes"]), int)
        self.assertEqual(item["executed_prompt_bytes"], 1)
        self.assertFalse(
            checker.is_absent_prompt_snapshot_sentinel(
                manifest_path, item, git_repo, commit
            ),
            "a nonzero integer byte count must not qualify as the sentinel",
        )

        code, out, err = self.run_gate(commit)
        self.assertNotEqual(
            code,
            0,
            f"nonzero byte count unexpectedly passed:\n{out}\n{err}",
        )

    def test_different_aid_absent_prompt_sentinel_is_path_missing(self):
        digest = "0" * 64
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-901/manifest.yaml": (
                "session_evidence:\n"
                "  - executed_prompt_snapshot_file: "
                "14-ai-development/work-items/AID-2026-901/prompt-v1.md\n"
                f"    executed_prompt_sha256: \"{digest}\"\n"
                "    executed_prompt_bytes: 0\n"
            ),
        })

        code, out, err = self.run_gate()
        self.assertEqual(1, code, out + err)
        self.assertIn("PATH_MISSING", out)
        self.assertIn("AID-2026-901/prompt-v1.md", out)

    def test_aid_2026_261_sentinel_with_different_snapshot_path_is_path_missing(
        self,
    ):
        digest = "0" * 64
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-261/manifest.yaml": (
                "session_evidence:\n"
                "  - executed_prompt_snapshot_file: "
                "14-ai-development/work-items/AID-2026-261/other-prompt.md\n"
                f"    executed_prompt_sha256: \"{digest}\"\n"
                "    executed_prompt_bytes: 0\n"
            ),
        })

        code, out, err = self.run_gate()
        self.assertEqual(1, code, out + err)
        self.assertIn("PATH_MISSING", out)
        self.assertIn("other-prompt.md", out)

    def test_absent_prompt_path_with_nonzero_digest_still_fails(self):
        digest = "1" * 64
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-901/manifest.yaml": (
                "session_evidence:\n"
                "  - executed_prompt_snapshot_file: "
                "14-ai-development/work-items/AID-2026-901/prompt-v1.md\n"
                f"    executed_prompt_sha256: \"{digest}\"\n"
                "    executed_prompt_bytes: 0\n"
            ),
        })
        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("PATH_MISSING", out)
        self.assertIn("prompt-v1.md", out)

    def test_deleted_path_is_rejected_and_named(self):
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                self.manifest("missing.md", "1" * 40),
        })
        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("PATH_MISSING", out)
        self.assertIn("path=missing.md", out)
        print(out.strip())

    def test_cross_commit_pin_reads_the_declared_source_commit(self):
        source_data = b"source revision\n"
        source = commit_tree(self.root, {"source.md": source_data})
        source_sha = self.blob_sha(source_data)
        candidate = commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                (
                    "d_source_commit: " + source + "\n"
                    "d_source_blobs:\n"
                    f"  - 'source.md: {source_sha}'\n"
                ),
        })
        code, out, err = self.run_gate(candidate)
        self.assertEqual(code, 0, out + err)

    def test_unavailable_cross_commit_is_incomplete_not_pass(self):
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                (
                    "d_source_commit: " + "f" * 40 + "\n"
                    "d_source_blobs:\n  - 'source.md: " + "1" * 40 + "'\n"
                ),
        })
        code, out, err = self.run_gate()
        self.assertEqual(code, 2, out + err)
        self.assertIn("INCOMPLETE", out)
        print(out.strip())

    def test_prompt_sha256_and_byte_count_are_both_checked(self):
        data = b"prompt\n"
        commit_tree(self.root, {
            "prompt.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                (
                    "prompt:\n  prompt_file: prompt.md\n"
                    f"  prompt_sha256: {hashlib.sha256(data).hexdigest()}\n"
                    f"  prompt_bytes: {len(data)}\n"
                ),
        })
        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=2 ok=2 mismatch=0", out)

    def test_empty_tree_is_incomplete(self):
        code, out, err = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn("INCOMPLETE", err)

    def test_neighbouring_digest_key_does_not_verify_target_pair(self):
        """Kills a resolver that reads pair A's digest from pair B's sibling key."""
        data_a = b"pair A committed bytes\n"
        data_b = b"pair B committed bytes\n"
        digest_a = self.blob_sha(data_a)
        wrong = "0" * 40
        manifest = (
            "work_item_id: AID-2026-900\n"
            "baseline_and_source_evidence:\n"
            "  authored_indexes:\n"
            "    - root: pair-a.md\n"
            f"      root_blob: \"{wrong}\"\n"
            "      en_mirror: pair-b.md\n"
            f"      en_mirror_blob: \"{digest_a}\"\n"
        )
        commit_tree(self.root, {
            "pair-a.md": data_a,
            "pair-b.md": data_b,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml": manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=2", out)
        self.assertIn("ok=0", out)
        self.assertIn("mismatch=2", out)
        self.assertIn("path_missing=0", out)
        self.assertIn("incomplete=0", out)
        self.assertIn("excluded=0", out)
        self.assertIn("invalid=0", out)
        self.assertIn("pins_checked=2", out)
        self.assertIn(
            'HISTORICAL_REFERENCE_NOT_FOUND '
            'manifest="14-ai-development/work-items/AID-2026-900/manifest.yaml" '
            'field="authored_indexes[0].root" '
            'scope="reachable-history" '
            'locator="pair-a.md" '
            f'declared="{wrong}" actual="" '
            'reason="declared blob is not present at the declared path in reachable history" '
            'classification="historical"',
            out,
        )
        self.assertIn(
            'HISTORICAL_REFERENCE_NOT_FOUND '
            'manifest="14-ai-development/work-items/AID-2026-900/manifest.yaml" '
            'field="authored_indexes[0].en_mirror" '
            'scope="reachable-history" '
            'locator="pair-b.md" '
            f'declared="{digest_a}" actual="" '
            'reason="declared blob is not present at the declared path in reachable history" '
            'classification="historical"',
            out,
        )
        self.assertIn("pins=2 ok=0 mismatch=2 path_missing=0 incomplete=0", out)
        self.assertIn("field=authored_indexes[0].root", out)
        self.assertIn("classification=MISMATCH", out)
        self.assertIn("path=pair-a.md", out)
        self.assertIn(f"declared={wrong}", out)
        self.assertIn("actual=not-found-in-reachable-history", out)
        self.assertIn("field=authored_indexes[0].en_mirror", out)
        self.assertIn("classification=MISMATCH", out)
        self.assertIn("path=pair-b.md", out)
        self.assertIn(f"declared={digest_a}", out)
        self.assertIn("actual=not-found-in-reachable-history", out)

    def test_path_key_identity_uses_en_mirror_path_not_neighbour_file(self):
        """Kills a resolver that prefers root when resolving en_mirror."""
        data_root = b"root file bytes\n"
        data_mirror = b"en mirror file bytes\n"
        digest_root = self.blob_sha(data_root)
        manifest = (
            "work_item_id: AID-2026-900\n"
            "baseline_and_source_evidence:\n"
            "  authored_indexes:\n"
            "    - root: file-root.md\n"
            f"      root_blob: \"{digest_root}\"\n"
            "      en_mirror: file-en.md\n"
            f"      en_mirror_blob: \"{digest_root}\"\n"
        )
        commit_tree(self.root, {
            "file-root.md": data_root,
            "file-en.md": data_mirror,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml": manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=2", out)
        self.assertIn("ok=1", out)
        self.assertIn("mismatch=1", out)
        self.assertIn("path_missing=0", out)
        self.assertIn("incomplete=0", out)
        self.assertIn("excluded=0", out)
        self.assertIn("invalid=0", out)
        self.assertIn("pins_checked=2", out)
        self.assertIn(
            'HISTORICAL_REFERENCE_NOT_FOUND '
            'manifest="14-ai-development/work-items/AID-2026-900/manifest.yaml" '
            'field="authored_indexes[0].en_mirror" '
            'scope="reachable-history" '
            'locator="file-en.md" '
            f'declared="{digest_root}" actual="" '
            'reason="declared blob is not present at the declared path in reachable history" '
            'classification="historical"',
            out,
        )
        self.assertNotIn(
            'field="authored_indexes[0].root"',
            out,
        )
        self.assertNotIn(
            'locator="file-root.md"',
            out,
        )
        self.assertIn("pins=2 ok=1 mismatch=1 path_missing=0 incomplete=0", out)
        self.assertIn("field=authored_indexes[0].en_mirror", out)
        self.assertIn("classification=MISMATCH", out)
        self.assertIn("path=file-en.md", out)
        self.assertIn(f"declared={digest_root}", out)
        self.assertIn("actual=not-found-in-reachable-history", out)
        self.assertNotIn("field=authored_indexes[0].root", out)
        self.assertNotIn("path=file-root.md declared=", out)

    def test_cross_identity_isolation_reports_only_the_wrong_pin(self):
        """Kills a resolver that reuses one identity's digest while checking another."""
        data_a = b"correct identity A\n"
        data_b = b"wrong identity B\n"
        digest_a = self.blob_sha(data_a)
        wrong = "0" * 40
        manifest = (
            "work_item_id: AID-2026-900\n"
            "baseline_and_source_evidence:\n"
            "  authored_indexes:\n"
            "    - root: identity-a.md\n"
            f"      root_blob: \"{digest_a}\"\n"
            "    - root: identity-b.md\n"
            f"      root_blob: \"{wrong}\"\n"
        )
        commit_tree(self.root, {
            "identity-a.md": data_a,
            "identity-b.md": data_b,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml": manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=2", out)
        self.assertIn("ok=1", out)
        self.assertIn("mismatch=1", out)
        self.assertIn("path_missing=0", out)
        self.assertIn("incomplete=0", out)
        self.assertIn("excluded=0", out)
        self.assertIn("invalid=0", out)
        self.assertIn("pins_checked=2", out)
        self.assertIn(
            'HISTORICAL_REFERENCE_NOT_FOUND '
            'manifest="14-ai-development/work-items/AID-2026-900/manifest.yaml" '
            'field="authored_indexes[1].root" '
            'scope="reachable-history" '
            'locator="identity-b.md" '
            f'declared="{wrong}" actual="" '
            'reason="declared blob is not present at the declared path in reachable history" '
            'classification="historical"',
            out,
        )
        self.assertNotIn(
            'field="authored_indexes[0].root"',
            out,
        )
        self.assertIn("pins=2 ok=1 mismatch=1 path_missing=0 incomplete=0", out)
        self.assertIn("field=authored_indexes[1].root", out)
        self.assertIn("classification=MISMATCH", out)
        self.assertIn("path=identity-b.md", out)
        self.assertIn(f"declared={wrong}", out)
        self.assertIn("actual=not-found-in-reachable-history", out)
        self.assertNotIn("field=authored_indexes[0].root", out)

    def test_every_enumerated_path_digest_pair_is_validated(self):
        """Kills omissions or path/digest mis-associations in the checker's enumerated families."""
        reconstructed_data = b"historical reconstructed bytes\n"
        source_data = b"historical D source bytes\n"
        source_commit = commit_tree(self.root, {
            "historical/reconstructed.md": reconstructed_data,
            "historical/source.md": source_data,
        })

        files = {
            "top-root.md": b"top root\n",
            "top-en.md": b"top english mirror\n",
            "top-zh.md": b"top chinese mirror\n",
            "auth-root.md": b"authored root\n",
            "auth-en.md": b"authored english mirror\n",
            "auth-zh.md": b"authored chinese mirror\n",
            "related-path.md": b"related evidence\n",
            "related-en.md": b"related english mirror\n",
            "related-zh.md": b"related chinese mirror\n",
            "execution-evidence.md": b"execution evidence\n",
            "prompt.md": b"prompt snapshot\n",
            "session-prompt.md": b"session prompt snapshot\n",
        }

        def sha(name):
            return self.blob_sha(files[name])

        prompt_data = files["prompt.md"]
        session_data = files["session-prompt.md"]
        document = {
            "work_item_id": "AID-2026-900",
            "root": "top-root.md",
            "root_blob": sha("top-root.md"),
            "en_mirror": "top-en.md",
            "en_mirror_blob": sha("top-en.md"),
            "zh_cn_mirror": "top-zh.md",
            "zh_cn_mirror_blob": sha("top-zh.md"),
            "baseline_and_source_evidence": {
                "authored_indexes": [
                    {
                        "root": "auth-root.md",
                        "root_blob": sha("auth-root.md"),
                        "en_mirror": "auth-en.md",
                        "en_mirror_blob": sha("auth-en.md"),
                        "zh_cn_mirror": "auth-zh.md",
                        "zh_cn_mirror_blob": sha("auth-zh.md"),
                    }
                ]
            },
            "related_evidence": [
                {
                    "reference_mode": "current",
                    "path": "related-path.md",
                    "blob": sha("related-path.md"),
                    "en_mirror": "related-en.md",
                    "en_mirror_blob": sha("related-en.md"),
                    "zh_cn_mirror": "related-zh.md",
                    "zh_cn_mirror_blob": sha("related-zh.md"),
                }
            ],
            "gate_a_reconstruction": [
                {
                    "root": "historical/reconstructed.md",
                    "reconstructed_root_blob": self.blob_sha(reconstructed_data),
                    "source_commit": source_commit,
                }
            ],
            "evidence_file": "execution-evidence.md",
            "evidence_blob": sha("execution-evidence.md"),
            "d_source_commit": source_commit,
            "d_source_blobs": [
                "historical/source.md: " + self.blob_sha(source_data)
            ],
            "prompt": {
                "prompt_file": "prompt.md",
                "prompt_sha256": hashlib.sha256(prompt_data).hexdigest(),
                "prompt_bytes": len(prompt_data),
            },
            "session_evidence": [
                {
                    "executed_prompt_snapshot_file": "session-prompt.md",
                    "executed_prompt_sha256": hashlib.sha256(session_data).hexdigest(),
                    "executed_prompt_bytes": len(session_data),
                }
            ],
        }
        candidate_files = dict(files)
        candidate_files[
            "14-ai-development/work-items/AID-2026-900/manifest.yaml"
        ] = yaml.safe_dump(document, sort_keys=False)
        commit_tree(self.root, candidate_files)

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn(
            "pins=16 ok=16 mismatch=0 path_missing=0 incomplete=0",
            out,
        )
        self.assertNotIn("MISMATCH", out)
        self.assertNotIn("INCOMPLETE", out)

    def test_related_evidence_mirror_pair_substitution_is_named(self):
        """Kills a resolver that swaps both related-evidence mirror identities."""
        data_en = b"related English mirror bytes\n"
        data_zh = b"related Chinese mirror bytes\n"
        digest_en = self.blob_sha(data_en)
        digest_zh = self.blob_sha(data_zh)
        document = {
            "work_item_id": "AID-2026-900",
            "related_evidence": [
                {
                    "reference_mode": "current",
                    "en_mirror": "related-en.md",
                    "en_mirror_blob": digest_zh,
                    "zh_cn_mirror": "related-zh.md",
                    "zh_cn_mirror_blob": digest_zh,
                }
            ],
        }
        commit_tree(self.root, {
            "related-en.md": data_en,
            "related-zh.md": data_zh,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                yaml.safe_dump(document, sort_keys=False),
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=2", out)
        self.assertIn("ok=1", out)
        self.assertIn("mismatch=1", out)
        self.assertIn("path_missing=0", out)
        self.assertIn("incomplete=0", out)
        self.assertIn("excluded=0", out)
        self.assertIn("invalid=0", out)
        self.assertIn("pins_checked=2", out)
        self.assertIn(
            'CURRENT_REFERENCE_MISMATCH '
            'manifest="14-ai-development/work-items/AID-2026-900/manifest.yaml" '
            'field="related_evidence[0].en_mirror" '
            'scope="candidate-tree" '
            'locator="related-en.md" '
            f'declared="{digest_zh}" '
            f'actual="{digest_en}" '
            'reason="current reference does not match candidate bytes" '
            'classification="current"',
            out,
        )
        self.assertNotIn(
            'field="related_evidence[0].zh_cn_mirror"',
            out,
        )
        self.assertNotIn(
            'locator="related-zh.md"',
            out,
        )
        self.assertIn("pins=2 ok=1 mismatch=1 path_missing=0 incomplete=0", out)
        self.assertIn("field=related_evidence[0].en_mirror", out)
        self.assertIn("classification=MISMATCH", out)
        self.assertIn("path=related-en.md", out)
        self.assertIn(f"declared={digest_zh}", out)
        self.assertIn(f"actual={digest_en}", out)
        self.assertNotIn("field=related_evidence[0].zh_cn_mirror", out)
        self.assertNotIn("path=related-zh.md", out)

    def test_authored_index_historical_pin_survives_current_rewrite(self):
        original = b"authored index original bytes\n"
        original_sha = self.blob_sha(original)
        commit_tree(self.root, {"authored.md": original})
        self.write_manifest({
            "work_item_id": "AID-2026-900",
            "baseline_and_source_evidence": {
                "authored_indexes": [
                    {"root": "authored.md", "root_blob": original_sha}
                ]
            },
        })
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                (self.root / "14-ai-development/work-items/AID-2026-900/manifest.yaml").read_text(
                    encoding="utf-8"
                )
        })
        commit_tree(self.root, {"authored.md": b"rewritten authored index\n"})

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=1 ok=1 mismatch=0 path_missing=0 incomplete=0", out)

    def test_authored_index_historical_pin_survives_path_deletion(self):
        original = b"authored index retained in history\n"
        original_sha = self.blob_sha(original)
        commit_tree(self.root, {"authored.md": original})
        manifest_path = self.root / "14-ai-development/work-items/AID-2026-900/manifest.yaml"
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(
            yaml.safe_dump({
                "work_item_id": "AID-2026-900",
                "baseline_and_source_evidence": {
                    "authored_indexes": [
                        {"root": "authored.md", "root_blob": original_sha}
                    ]
                },
            }, sort_keys=False),
            encoding="utf-8",
        )
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                manifest_path.read_text(encoding="utf-8")
        })
        git(self.root, "rm", "authored.md")
        git(
            self.root,
            "-c", "user.name=Test",
            "-c", "user.email=test@example.invalid",
            "commit", "-m", "delete authored index",
        )

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=1 ok=1 mismatch=0 path_missing=0 incomplete=0", out)

    def test_authored_index_historical_pin_not_found_in_reachable_history_fails(self):
        data = b"authored index bytes\n"
        wrong = "0" * 40
        commit_tree(self.root, {
            "authored.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                yaml.safe_dump({
                    "work_item_id": "AID-2026-900",
                    "baseline_and_source_evidence": {
                        "authored_indexes": [
                            {"root": "authored.md", "root_blob": wrong}
                        ]
                    },
                }, sort_keys=False),
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=1", out)
        self.assertIn("ok=0", out)
        self.assertIn("mismatch=1", out)
        self.assertIn("path_missing=0", out)
        self.assertIn("incomplete=0", out)
        self.assertIn("excluded=0", out)
        self.assertIn("invalid=0", out)
        self.assertIn("pins_checked=1", out)
        self.assertIn(
            'HISTORICAL_REFERENCE_NOT_FOUND '
            'manifest="14-ai-development/work-items/AID-2026-900/manifest.yaml" '
            'field="authored_indexes[0].root" '
            'scope="reachable-history" '
            'locator="authored.md" '
            f'declared="{wrong}" actual="" '
            'reason="declared blob is not present at the declared path in reachable history" '
            'classification="historical"',
            out,
        )

    def test_related_evidence_current_mode_checks_candidate_bytes(self):
        original = b"related evidence current bytes\n"
        digest = self.blob_sha(original)
        commit_tree(self.root, {
            "related.md": original,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                yaml.safe_dump({
                    "work_item_id": "AID-2026-900",
                    "related_evidence": [
                        {
                            "reference_mode": "current",
                            "path": "related.md",
                            "blob": digest,
                        }
                    ],
                }, sort_keys=False),
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=1 ok=1 mismatch=0 path_missing=0 incomplete=0", out)

    def test_related_evidence_historical_mode_survives_later_rewrite(self):
        original = b"historical related evidence\n"
        digest = self.blob_sha(original)
        commit_tree(self.root, {"related.md": original})
        manifest = {
            "work_item_id": "AID-2026-900",
            "related_evidence": [
                {
                    "reference_mode": "historical",
                    "path": "related.md",
                    "blob": digest,
                }
            ],
        }
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                yaml.safe_dump(manifest, sort_keys=False),
        })
        commit_tree(self.root, {"related.md": b"new related evidence bytes\n"})

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=1 ok=1 mismatch=0 path_missing=0 incomplete=0", out)

    def test_related_evidence_historical_mode_survives_later_deletion(self):
        original = b"historical related evidence before deletion\n"
        digest = self.blob_sha(original)
        commit_tree(self.root, {"related.md": original})
        manifest = {
            "work_item_id": "AID-2026-900",
            "related_evidence": [
                {
                    "reference_mode": "historical",
                    "path": "related.md",
                    "blob": digest,
                }
            ],
        }
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                yaml.safe_dump(manifest, sort_keys=False),
        })
        git(self.root, "rm", "related.md")
        git(
            self.root,
            "-c", "user.name=Test",
            "-c", "user.email=test@example.invalid",
            "commit", "-m", "delete related evidence",
        )

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=1 ok=1 mismatch=0 path_missing=0 incomplete=0", out)

    def test_related_evidence_missing_mode_is_candidate_incomplete(self):
        data = b"legacy related evidence bytes\n"
        digest = self.blob_sha(data)
        commit_tree(self.root, {
            "related.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                yaml.safe_dump({
                    "work_item_id": "AID-2026-900",
                    "related_evidence": [
                        {"path": "related.md", "blob": digest}
                    ],
                }, sort_keys=False),
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=1", out)
        self.assertIn("ok=0", out)
        self.assertIn("mismatch=1", out)
        self.assertIn("path_missing=0", out)
        self.assertIn("incomplete=0", out)
        self.assertIn("excluded=0", out)
        self.assertIn("invalid=1", out)
        self.assertIn("pins_checked=0", out)
        self.assertIn(
            'REFERENCE_MODE_MISSING_OR_INVALID '
            'manifest="14-ai-development/work-items/AID-2026-900/manifest.yaml" '
            'field="related_evidence[0].reference_mode" '
            'scope="policy" '
            'locator="related_evidence[0].reference_mode" '
            'declared="" actual="" '
            'reason="missing reference_mode" '
            'classification="policy"',
            out,
        )
        self.assertNotIn("INCOMPLETE", out)

    def test_related_evidence_invalid_mode_is_incomplete(self):
        data = b"related evidence bytes\n"
        digest = self.blob_sha(data)
        commit_tree(self.root, {
            "related.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                yaml.safe_dump({
                    "work_item_id": "AID-2026-900",
                    "related_evidence": [
                        {
                            "reference_mode": "sometimes",
                            "path": "related.md",
                            "blob": digest,
                        }
                    ],
                }, sort_keys=False),
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=1", out)
        self.assertIn("ok=0", out)
        self.assertIn("mismatch=1", out)
        self.assertIn("path_missing=0", out)
        self.assertIn("incomplete=0", out)
        self.assertIn("excluded=0", out)
        self.assertIn("invalid=1", out)
        self.assertIn("pins_checked=0", out)
        self.assertIn(
            'REFERENCE_MODE_MISSING_OR_INVALID '
            'manifest="14-ai-development/work-items/AID-2026-900/manifest.yaml" '
            'field="related_evidence[0].reference_mode" '
            'scope="policy" '
            'locator="related_evidence[0].reference_mode" '
            'declared="" actual="" '
            'reason="invalid reference_mode \'sometimes\'" '
            'classification="policy"',
            out,
        )
        self.assertNotIn("INCOMPLETE", out)

    def test_related_evidence_explicit_current_mode_is_required_and_passes(self):
        data = b"explicit current evidence\n"
        digest = self.blob_sha(data)
        commit_tree(self.root, {
            "related.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                yaml.safe_dump({
                    "work_item_id": "AID-2026-900",
                    "related_evidence": [
                        {
                            "reference_mode": "current",
                            "path": "related.md",
                            "blob": digest,
                        }
                    ],
                }, sort_keys=False),
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=1 ok=1 mismatch=0 path_missing=0 incomplete=0", out)

    def test_base_flag_allows_only_absent_mode_as_legacy_current(self):
        data = b"legacy current evidence\n"
        digest = self.blob_sha(data)
        commit_tree(self.root, {
            "related.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                yaml.safe_dump({
                    "work_item_id": "AID-2026-900",
                    "related_evidence": [
                        {"path": "related.md", "blob": digest}
                    ],
                }, sort_keys=False),
        })

        code, out, err = self.run_gate(
            "HEAD", "--allow-missing-reference-mode"
        )
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=1 ok=1 mismatch=0 path_missing=0 incomplete=0", out)

    def test_base_flag_does_not_hide_legacy_current_mismatch(self):
        data = b"actual legacy current evidence\n"
        wrong = "0" * 40
        commit_tree(self.root, {
            "related.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                yaml.safe_dump({
                    "work_item_id": "AID-2026-900",
                    "related_evidence": [
                        {"path": "related.md", "blob": wrong}
                    ],
                }, sort_keys=False),
        })

        code, out, err = self.run_gate(
            "HEAD", "--allow-missing-reference-mode"
        )
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=1", out)
        self.assertIn("ok=0", out)
        self.assertIn("mismatch=1", out)
        self.assertIn("path_missing=0", out)
        self.assertIn("incomplete=0", out)
        self.assertIn("excluded=0", out)
        self.assertIn("invalid=0", out)
        self.assertIn("pins_checked=1", out)
        self.assertIn(
            'CURRENT_REFERENCE_MISMATCH '
            'manifest="14-ai-development/work-items/AID-2026-900/manifest.yaml" '
            'field="related_evidence[0].path" '
            'scope="candidate-tree" '
            'locator="related.md" '
            f'declared="{wrong}" '
            f'actual="{self.blob_sha(data)}" '
            'reason="current reference does not match candidate bytes" '
            'classification="current"',
            out,
        )

    def test_base_flag_does_not_allow_invalid_mode(self):
        data = b"invalid mode evidence\n"
        digest = self.blob_sha(data)
        commit_tree(self.root, {
            "related.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                yaml.safe_dump({
                    "work_item_id": "AID-2026-900",
                    "related_evidence": [
                        {
                            "reference_mode": "unknown",
                            "path": "related.md",
                            "blob": digest,
                        }
                    ],
                }, sort_keys=False),
        })

        code, out, err = self.run_gate(
            "HEAD", "--allow-missing-reference-mode"
        )
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=1", out)
        self.assertIn("ok=0", out)
        self.assertIn("mismatch=1", out)
        self.assertIn("path_missing=0", out)
        self.assertIn("incomplete=0", out)
        self.assertIn("excluded=0", out)
        self.assertIn("invalid=1", out)
        self.assertIn("pins_checked=0", out)
        self.assertIn(
            'REFERENCE_MODE_MISSING_OR_INVALID '
            'manifest="14-ai-development/work-items/AID-2026-900/manifest.yaml" '
            'field="related_evidence[0].reference_mode" '
            'scope="policy" '
            'locator="related_evidence[0].reference_mode" '
            'declared="" actual="" '
            'reason="invalid reference_mode \'unknown\'" '
            'classification="policy"',
            out,
        )
        self.assertNotIn("INCOMPLETE", out)

    def test_missing_mode_without_base_flag_is_incomplete(self):
        data = b"missing mode evidence\n"
        digest = self.blob_sha(data)
        commit_tree(self.root, {
            "related.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                yaml.safe_dump({
                    "work_item_id": "AID-2026-900",
                    "related_evidence": [
                        {"path": "related.md", "blob": digest}
                    ],
                }, sort_keys=False),
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=1", out)
        self.assertIn("ok=0", out)
        self.assertIn("mismatch=1", out)
        self.assertIn("path_missing=0", out)
        self.assertIn("incomplete=0", out)
        self.assertIn("excluded=0", out)
        self.assertIn("invalid=1", out)
        self.assertIn("pins_checked=0", out)
        self.assertIn(
            'REFERENCE_MODE_MISSING_OR_INVALID '
            'manifest="14-ai-development/work-items/AID-2026-900/manifest.yaml" '
            'field="related_evidence[0].reference_mode" '
            'scope="policy" '
            'locator="related_evidence[0].reference_mode" '
            'declared="" actual="" '
            'reason="missing reference_mode" '
            'classification="policy"',
            out,
        )

    def test_historical_lookup_includes_reachable_merge_side_branch(self):
        git(
            self.root,
            "-c", "user.name=Test",
            "-c", "user.email=test@example.invalid",
            "commit", "--allow-empty", "-m", "common ancestor",
        )
        main_branch = git(self.root, "branch", "--show-current")
        git(self.root, "checkout", "-b", "historical-side")
        historical_data = b"blob introduced on merge side branch\n"
        historical_sha = self.blob_sha(historical_data)
        commit_tree(self.root, {"side-history.md": historical_data})
        git(self.root, "checkout", main_branch)

        manifest = {
            "work_item_id": "AID-2026-900",
            "related_evidence": [
                {
                    "reference_mode": "historical",
                    "path": "side-history.md",
                    "blob": historical_sha,
                }
            ],
        }
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                yaml.safe_dump(manifest, sort_keys=False),
        })

        git(
            self.root,
            "-c", "user.name=Test",
            "-c", "user.email=test@example.invalid",
            "merge", "--no-ff", "historical-side",
            "-m", "merge historical side branch",
        )

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=1 ok=1 mismatch=0 path_missing=0 incomplete=0", out)

    def test_historical_lookup_cache_reuses_real_git_result(self):
        data = b"one historical blob used by two declarations\n"
        digest = self.blob_sha(data)
        commit_tree(self.root, {"related.md": data})
        manifest = {
            "work_item_id": "AID-2026-900",
            "related_evidence": [
                {
                    "reference_mode": "historical",
                    "path": "related.md",
                    "blob": digest,
                },
                {
                    "reference_mode": "historical",
                    "path": "related.md",
                    "blob": digest,
                },
            ],
        }
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                yaml.safe_dump(manifest, sort_keys=False),
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=2 ok=2 mismatch=0 path_missing=0 incomplete=0", out)

    def test_explicit_sentinels_are_not_blob_pins(self):
        sentinels = (
            "NOT_VERIFIED",
            "NOT_CAPTURED_IN_THIS_REGISTRATION_READ",
            "NOT_RECORDED",
            "NOT_AVAILABLE",
            "NOT_APPLICABLE",
        )

        for sentinel in sentinels:
            with self.subTest(sentinel=sentinel):
                records, errors = (
                    session_blob_pins._collect_pin_records(
                        {"prompt_sha256": sentinel}
                    )
                )

                self.assertEqual(records, [])
                self.assertEqual(errors, [])

    def test_sentinel_does_not_require_provenance_or_note(self):
        records, errors = (
            session_blob_pins._collect_pin_records(
                {"instruction_sha256": "NOT_VERIFIED"}
            )
        )

        self.assertEqual(records, [])
        self.assertEqual(errors, [])

    def test_non_scalar_check_mapping_is_not_a_blob_pin(self):
        document = {
            "verification": {
                "checks": {
                    "t2_source_identity_and_blob": {
                        "status": "PASS",
                        "evidence": (
                            "PR comment 7000485649; "
                            "source blob "
                            "a274aa761074683b0fd6a7aadcfe917b140fc227."
                        ),
                    }
                }
            }
        }

        records, errors = (
            session_blob_pins._collect_pin_records(document)
        )

        self.assertEqual(records, [])
        self.assertEqual(errors, [])

    def test_non_scalar_digest_with_sibling_path_is_invalid(self):
        document = {
            "t2_source_identity_and": "source.md",
            "t2_source_identity_and_blob": {
                "status": "PASS",
                "evidence": "structured check evidence",
            },
        }

        records, errors = (
            session_blob_pins._collect_pin_records(document)
        )

        self.assertEqual(records, [])
        self.assertEqual(len(errors), 1)
        self.assertEqual(
            errors[0].reason,
            session_blob_pins.BlobPinErrorReason.INVALID_DIGEST,
        )

    def test_real_malformed_digest_is_not_silently_ignored(self):
        document = {
            "prompt_file": "prompt.md",
            "prompt_sha256": "NOT_A_REAL_DIGEST",
        }

        records, errors = (
            session_blob_pins._collect_pin_records(document)
        )

        self.assertEqual(records, [])
        self.assertEqual(len(errors), 1)
        self.assertEqual(
            errors[0].reason,
            session_blob_pins.BlobPinErrorReason.INVALID_DIGEST,
        )

    def test_real_digest_without_sibling_path_still_fails(self):
        document = {
            "prompt_sha256": "a" * 64,
        }

        records, errors = (
            session_blob_pins._collect_pin_records(document)
        )

        self.assertEqual(records, [])
        self.assertEqual(len(errors), 1)
        self.assertEqual(
            errors[0].reason,
            session_blob_pins.BlobPinErrorReason.MISSING_SIBLING_PATH,
        )

    def test_quoted_session_evidence_byte_count_is_verified(self):
        """A byte count written as a YAML string is its literal byte count."""
        data = b"x" * 18377
        digest = hashlib.sha256(data).hexdigest()

        commit_tree(self.root, {
            "prompt.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml": (
                "work_item_id: AID-2026-900\n"
                "session_evidence:\n"
                "  - executed_prompt_snapshot_file: prompt.md\n"
                f"    executed_prompt_sha256: {digest}\n"
                '    executed_prompt_bytes: "18377"\n'
            ),
        })

        code, out, err = self.run_gate()

        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=2", out)
        self.assertIn("incomplete=0", out)
        self.assertIn("ok=2", out)
        self.assertIn("verified=2", out.lower())

    def test_noncanonical_quoted_session_evidence_byte_count_is_incomplete(
        self,
    ):
        data = b"x" * 18377
        digest = hashlib.sha256(data).hexdigest()

        commit_tree(self.root, {
            "prompt.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml": (
                "work_item_id: AID-2026-900\n"
                "session_evidence:\n"
                "  - executed_prompt_snapshot_file: prompt.md\n"
                f"    executed_prompt_sha256: {digest}\n"
                '    executed_prompt_bytes: "18_377"\n'
            ),
        })

        code, out, err = self.run_gate()

        self.assertEqual(code, 2, out + err)
        self.assertIn("incomplete=1", out)
        self.assertIn("invalid byte-count declaration", out)
        self.assertIn("'18_377'", out)

    def test_noncanonical_byte_count_strings_are_never_normalized(self):
        for declared in ("1,234", "1_234", "+123", "123.0"):
            with self.subTest(declared=declared):
                self.tmp.cleanup()
                self.tmp = tempfile.TemporaryDirectory()
                self.root = Path(self.tmp.name)
                git(self.root, "init", "-q")

                data = b"x" * 1234
                digest = hashlib.sha256(data).hexdigest()

                commit_tree(self.root, {
                    "prompt.md": data,
                    "14-ai-development/work-items/AID-2026-900/"
                    "manifest.yaml": (
                        "work_item_id: AID-2026-900\n"
                        "session_evidence:\n"
                        "  - executed_prompt_snapshot_file: prompt.md\n"
                        f"    executed_prompt_sha256: {digest}\n"
                        f'    executed_prompt_bytes: "{declared}"\n'
                    ),
                })

                code, out, err = self.run_gate()
                self.assertEqual(code, 2, out + err)
                self.assertIn("invalid byte-count declaration", out)


class UnboundBlobSha256Test(unittest.TestCase):
    """PR #1417 comment 7212343821: an unbound blob_sha256 is a violation."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        git(self.root, "init", "-q")

    def tearDown(self):
        self.tmp.cleanup()

    def run_gate(self):
        p = subprocess.run(
            [
                sys.executable,
                str(GATE),
                "--root",
                str(self.root),
                "--commit",
                "HEAD",
            ],
            text=True,
            capture_output=True,
        )
        return p.returncode, p.stdout, p.stderr

    def commit_manifest(self, manifest, extra=None):
        files = {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml": manifest
        }
        files.update(extra or {})
        return commit_tree(self.root, files)

    def test_bound_blob_sha256_with_matching_digest_passes(self):
        data = b"bound artifact bytes\n"
        manifest = (
            "work_item_id: AID-2026-900\n"
            "artifact_pins:\n"
            "  model_path: model.md\n"
            f"  model_blob_sha256: \"{hashlib.sha256(data).hexdigest()}\"\n"
        )
        self.commit_manifest(manifest, {"model.md": data})

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn(
            "pins=1 ok=1 mismatch=0 path_missing=0 incomplete=0 unbound=0",
            out,
        )
        self.assertNotIn("UNBOUND_BLOB_SHA256", out)

    def test_bound_blob_sha256_with_wrong_digest_is_mismatch(self):
        data = b"bound artifact bytes\n"
        wrong = "0" * 64
        manifest = (
            "work_item_id: AID-2026-900\n"
            "artifact_pins:\n"
            "  model_path: model.md\n"
            f"  model_blob_sha256: \"{wrong}\"\n"
        )
        self.commit_manifest(manifest, {"model.md": data})

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("field=artifact_pins.model_blob_sha256", out)
        self.assertIn("classification=MISMATCH", out)
        self.assertIn(
            "manifest=14-ai-development/work-items/AID-2026-900/manifest.yaml",
            out,
        )
        self.assertIn("reason=DIGEST_MISMATCH", out)
        self.assertIn("path=model.md", out)
        self.assertIn(f"declared={wrong}", out)
        self.assertIn(f"actual={hashlib.sha256(data).hexdigest()}", out)
        self.assertNotIn("UNBOUND_BLOB_SHA256", out)

    def test_bound_blob_sha256_with_missing_target_is_path_missing(self):
        digest = "1" * 64
        manifest = (
            "work_item_id: AID-2026-900\n"
            "artifact_pins:\n"
            "  model_path: absent.md\n"
            f"  model_blob_sha256: \"{digest}\"\n"
        )
        self.commit_manifest(manifest)

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("field=artifact_pins.model_blob_sha256", out)
        self.assertIn("classification=PATH_MISSING", out)
        self.assertIn(
            "manifest=14-ai-development/work-items/AID-2026-900/manifest.yaml",
            out,
        )
        self.assertIn("reason=PATH_ABSENT", out)
        self.assertIn("path=absent.md", out)
        self.assertIn(f"declared={digest}", out)
        self.assertNotIn("UNBOUND_BLOB_SHA256", out)

    def test_digest_without_path_is_unbound_and_fails(self):
        digest = "8324ec551749c2d50067967e4a445b26a6683008a4fa52e02da02a9976417a15"
        manifest = (
            "work_item_id: AID-2026-900\n"
            "measurement_basis:\n"
            f"  model_blob_sha256_lf: \"{digest}\"\n"
        )
        self.commit_manifest(manifest)

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("classification=UNRESOLVED", out)
        self.assertIn("reason=LOCATOR_MISSING", out)
        self.assertIn(
            "field=measurement_basis.model_blob_sha256_lf",
            out,
        )
        self.assertIn(f"declared={digest}", out)
        self.assertIn("unbound=1", out)
        self.assertNotIn("UNBOUND_BLOB_SHA256 ", out)
        self.assertNotIn("PATH_MISSING", out)


class PromptDigestShapeTests(unittest.TestCase):
    """Legacy top-level and historical prompt digest declarations."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        git(self.root, "init", "-q")

    def tearDown(self):
        self.tmp.cleanup()

    def run_gate(self, commit="HEAD", *extra_args):
        result = subprocess.run(
            [
                sys.executable,
                str(GATE),
                "--root",
                str(self.root),
                "--commit",
                commit,
                *extra_args,
            ],
            text=True,
            capture_output=True,
        )
        return result.returncode, result.stdout, result.stderr

    @staticmethod
    def sha256(data):
        return hashlib.sha256(data).hexdigest()

    def test_top_level_current_prompt_digest_and_bytes_are_checked(self):
        data = b"top-level current prompt\n"
        manifest = (
            "work_item_id: AID-2026-900\n"
            "prompt_version: v1\n"
            "prompt_file: prompt-v1.md\n"
            f"prompt_sha256: {self.sha256(data)}\n"
            f"prompt_bytes: {len(data)}\n"
        )
        commit_tree(self.root, {
            "prompt-v1.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=2 ok=2 mismatch=0", out)

    def test_top_level_historical_pair_reads_sibling_v1_not_current_v2(self):
        v1 = b"historical v1 prompt\n"
        v2 = b"current v2 prompt, intentionally different\n"
        manifest = (
            "work_item_id: AID-2026-900\n"
            "prompt_version: v2\n"
            "prompt_file: prompt-v2.md\n"
            f"prompt_sha256: {self.sha256(v2)}\n"
            f"prompt_bytes: {len(v2)}\n"
            f"prompt_sha256_v1: {self.sha256(v1)}\n"
            f"prompt_bytes_v1: {len(v1)}\n"
        )
        commit_tree(self.root, {
            "prompt-v1.md": v1,
            "prompt-v2.md": v2,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=4 ok=4 mismatch=0", out)
        self.assertNotIn("MISMATCH", out)

    def test_nested_original_payload_pair_is_checked(self):
        v1 = b"original nested payload\n"
        v2 = b"current nested prompt\n"
        manifest = (
            "work_item_id: AID-2026-900\n"
            "prompt:\n"
            "  prompt_file: prompt-v2.md\n"
            f"  prompt_sha256: {self.sha256(v2)}\n"
            f"  prompt_bytes: {len(v2)}\n"
            f"  prompt_original_payload_sha256: {self.sha256(v1)}\n"
            f"  prompt_original_payload_bytes: {len(v1)}\n"
        )
        commit_tree(self.root, {
            "prompt-v1.md": v1,
            "prompt-v2.md": v2,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=4 ok=4 mismatch=0", out)

    def test_both_not_verified_historical_values_are_skipped(self):
        manifest = (
            "work_item_id: AID-2026-900\n"
            "prompt_sha256_v1: NOT_VERIFIED\n"
            "prompt_bytes_v1: NOT_VERIFIED\n"
        )
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=0", out)
        self.assertNotIn("PATH_MISSING", out)
        self.assertNotIn("INCOMPLETE", out)

    def test_historical_digest_without_byte_count_is_incomplete(self):
        v1 = b"historical prompt\n"
        manifest = (
            "work_item_id: AID-2026-900\n"
            "prompt_file: prompt-v2.md\n"
            f"prompt_sha256_v1: {self.sha256(v1)}\n"
        )
        commit_tree(self.root, {
            "prompt-v1.md": v1,
            "prompt-v2.md": b"v2\n",
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 2, out + err)
        self.assertIn("INCOMPLETE", out + err)
        self.assertIn("prompt_sha256_v1", out + err)
        self.assertIn("prompt_bytes_v1", out + err)

    def test_historical_byte_count_without_digest_is_incomplete(self):
        manifest = (
            "work_item_id: AID-2026-900\n"
            "prompt_file: prompt-v2.md\n"
            "prompt_bytes_v1: 18\n"
        )
        commit_tree(self.root, {
            "prompt-v1.md": b"historical prompt\n",
            "prompt-v2.md": b"v2\n",
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 2, out + err)
        self.assertIn("INCOMPLETE", out + err)
        self.assertIn("prompt_sha256_v1", out + err)
        self.assertIn("prompt_bytes_v1", out + err)

    def test_real_prompt_declaration_with_missing_path_is_path_missing(self):
        data = b"declared prompt bytes\n"
        manifest = (
            "work_item_id: AID-2026-900\n"
            "prompt_file: absent-prompt-v1.md\n"
            f"prompt_sha256: {self.sha256(data)}\n"
            f"prompt_bytes: {len(data)}\n"
        )
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("PATH_MISSING", out)
        self.assertIn("absent-prompt-v1.md", out)

    def test_unquoted_numeric_64_digit_digest_is_incomplete(self):
        # YAML parses this unquoted scalar as an integer, not a string.
        numeric_digest = "1" * 64
        manifest = (
            "work_item_id: AID-2026-900\n"
            "prompt_file: prompt-v1.md\n"
            f"prompt_sha256_v1: {numeric_digest}\n"
            "prompt_bytes_v1: 18\n"
        )
        commit_tree(self.root, {
            "prompt-v1.md": b"historical prompt\n",
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 2, out + err)
        self.assertIn("invalid SHA-256 declaration", out + err)

    def test_prose_correction_field_is_not_a_digest_declaration(self):
        manifest = (
            "work_item_id: AID-2026-900\n"
            "prompt_digest_correction: >-\n"
            "  Historical explanation: the original prompt snapshot was "
            "not captured in this registration.\n"
        )
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=0", out)
        self.assertNotIn("INCOMPLETE", out)
        self.assertNotIn("PATH_MISSING", out)

    def test_top_level_current_prompt_without_prompt_file_uses_versioned_v2(self):
        v2 = b"current v2 prompt for AID-2026-001\n"
        manifest = (
            "work_item_id: AID-2026-001\n"
            "prompt_version: v2\n"
            f"prompt_sha256: {self.sha256(v2)}\n"
            f"prompt_bytes: {len(v2)}\n"
        )
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-001/prompt-v2.md": v2,
            "14-ai-development/work-items/AID-2026-001/manifest.yaml":
                manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=2 ok=2 mismatch=0", out)
        self.assertNotIn("PATH_MISSING", out)
        self.assertNotIn("prompt-v1.md", out)

    def test_top_level_current_prompt_without_file_or_version_is_incomplete(self):
        data = b"prompt with unresolved version\n"
        manifest = (
            "work_item_id: AID-2026-001\n"
            f"prompt_sha256: {self.sha256(data)}\n"
            f"prompt_bytes: {len(data)}\n"
        )
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-001/prompt-v1.md": data,
            "14-ai-development/work-items/AID-2026-001/manifest.yaml":
                manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 2, out + err)
        self.assertIn("INCOMPLETE", out + err)
        self.assertIn("prompt_file and prompt_version are both absent", out + err)

    # Runtime fail-closed enforcement of current prompt declarations. These
    # exercise the real checker entry point, not the coverage assertion.

    def test_top_level_digest_only_is_valid_and_verified(self):
        data = b"digest-only top-level prompt\n"
        manifest_path = (
            "14-ai-development/work-items/AID-2026-901/manifest.yaml"
        )
        header = (
            "work_item_id: AID-2026-901\n"
            "prompt_version: v1\n"
            "prompt_file: prompt-v1.md\n"
        )
        commit_tree(self.root, {
            "prompt-v1.md": data,
            manifest_path: header + "prompt_sha256: " + "a" * 64 + "\n",
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("MISMATCH", out + err)

        commit_tree(self.root, {
            manifest_path: header + f"prompt_sha256: {self.sha256(data)}\n",
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=1 ok=1 mismatch=0", out)

    def test_top_level_bytes_without_digest_is_incomplete(self):
        data = b"byte count without digest\n"
        commit_tree(self.root, {
            "prompt-v1.md": data,
            "14-ai-development/work-items/AID-2026-902/manifest.yaml": (
                "work_item_id: AID-2026-902\n"
                "prompt_version: v1\n"
                "prompt_file: prompt-v1.md\n"
                f"prompt_bytes: {len(data)}\n"
            ),
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 2, out + err)
        self.assertIn(
            "declares prompt_bytes without prompt_sha256", out + err
        )

    def test_top_level_mixed_not_verified_pair_is_incomplete(self):
        data = b"mixed verified state\n"
        commit_tree(self.root, {
            "prompt-v1.md": data,
            "14-ai-development/work-items/AID-2026-903/manifest.yaml": (
                "work_item_id: AID-2026-903\n"
                "prompt_version: v1\n"
                "prompt_file: prompt-v1.md\n"
                "prompt_sha256: NOT_VERIFIED\n"
                f"prompt_bytes: {len(data)}\n"
            ),
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 2, out + err)
        self.assertIn("mixed verified/NOT_VERIFIED prompt pair", out + err)

    def test_nested_current_mixed_pair_is_incomplete(self):
        data = b"nested current prompt\n"
        commit_tree(self.root, {
            "prompt-v2.md": data,
            "14-ai-development/work-items/AID-2026-904/manifest.yaml": (
                "work_item_id: AID-2026-904\n"
                "prompt:\n"
                "  prompt_file: prompt-v2.md\n"
                "  prompt_sha256: NOT_VERIFIED\n"
                f"  prompt_bytes: {len(data)}\n"
            ),
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 2, out + err)
        self.assertIn("nested current prompt", out + err)
        self.assertIn("mixed verified/NOT_VERIFIED prompt pair", out + err)

    def test_session_evidence_single_sided_pair_is_incomplete(self):
        data = b"executed prompt snapshot\n"
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-905/session-evidence.md":
                b"evidence\n",
            "prompt-v1.md": data,
            "14-ai-development/work-items/AID-2026-905/manifest.yaml": (
                "work_item_id: AID-2026-905\n"
                "prompt_version: v1\n"
                "prompt_file: prompt-v1.md\n"
                f"prompt_sha256: {self.sha256(data)}\n"
                f"prompt_bytes: {len(data)}\n"
                "session_evidence:\n"
                "  - session_role: authoring\n"
                "    executed_prompt_snapshot_file: session-evidence.md\n"
                f"    executed_prompt_sha256: {self.sha256(data)}\n"
            ),
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 2, out + err)
        self.assertIn(
            "declares executed_prompt_sha256 without executed_prompt_bytes",
            out + err,
        )

    def test_base_legacy_mode_allows_historical_mixed_pair(self):
        data = b"legacy mixed state base\n"
        commit_tree(self.root, {
            "prompt-v1.md": data,
            "14-ai-development/work-items/AID-2026-906/manifest.yaml": (
                "work_item_id: AID-2026-906\n"
                "prompt_version: v1\n"
                "prompt_file: prompt-v1.md\n"
                "prompt_sha256: NOT_VERIFIED\n"
                f"prompt_bytes: {len(data)}\n"
            ),
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 2, out + err)

        code, out, err = self.run_gate("HEAD", "--allow-legacy-prompt-pairs")
        self.assertEqual(code, 0, out + err)
        self.assertIn("mismatch=0", out)


    def test_target_tree_prompt_digest_declaration_coverage_is_exact(self):
        """Every supported prompt declaration in HEAD is extracted exactly once."""
        root = HERE.parents[1]
        git_repo = checker.Git(root)
        target = git_repo.resolve_commit("HEAD")
        manifests = checker.discover_manifests(git_repo, target)

        self.assertTrue(manifests, "target tree contains no Work Item manifests")

        expected_total = 0
        actual_total = 0

        def pair_state(container, digest_key, bytes_key, scope,
                       allow_digest_only=False):
            has_digest = digest_key in container
            has_bytes = bytes_key in container

            if not has_digest and not has_bytes:
                return False, False

            if allow_digest_only and has_digest and not has_bytes:
                digest = container[digest_key]
                self.assertIsInstance(
                    digest, str,
                    f"{scope}.{digest_key}: digest-only declaration must be a string",
                )
                self.assertTrue(
                    digest.strip(),
                    f"{scope}.{digest_key}: empty digest-only declaration",
                )
                return True, False

            self.assertEqual(
                has_digest,
                has_bytes,
                f"{scope}: incomplete pair {digest_key}/{bytes_key}",
            )

            digest = container[digest_key]
            byte_count = container[bytes_key]

            digest_unverified = (
                isinstance(digest, str)
                and digest.strip().upper() == "NOT_VERIFIED"
            )
            bytes_unverified = (
                isinstance(byte_count, str)
                and byte_count.strip().upper() == "NOT_VERIFIED"
            )

            self.assertEqual(
                digest_unverified,
                bytes_unverified,
                f"{scope}: mixed verified/NOT_VERIFIED pair",
            )

            if digest_unverified:
                return True, True

            self.assertIsInstance(
                digest, str, f"{scope}.{digest_key}: digest must be a string"
            )
            self.assertTrue(
                digest.strip(), f"{scope}.{digest_key}: digest is empty"
            )
            self.assertIsNotNone(
                byte_count, f"{scope}.{bytes_key}: byte count is null"
            )
            self.assertFalse(
                isinstance(byte_count, str) and not byte_count.strip(),
                f"{scope}.{bytes_key}: byte count is empty",
            )
            return True, True

        supported_prompt_keys = {
            "prompt_sha256",
            "prompt_bytes",
            "prompt_sha256_v1",
            "prompt_bytes_v1",
            "prompt_original_payload_sha256",
            "prompt_original_payload_bytes",
            "executed_prompt_sha256",
            "executed_prompt_bytes",
        }

        def reject_unknown_prompt_digest_shapes(
            container, manifest_path, scope
        ):
            """Only the declaration scopes are inventoried, not every subtree.

            Measurement and renumbering records elsewhere in a manifest may
            carry prompt-related digests; they are provenance, not pins.
            """
            if not isinstance(container, dict):
                return
            for key in container:
                if not isinstance(key, str):
                    continue
                lowered = key.lower()
                if "prompt" in lowered and (
                    "sha256" in lowered or "bytes" in lowered
                ):
                    self.assertIn(
                        key,
                        supported_prompt_keys,
                        f"{manifest_path}: unsupported prompt declaration "
                        f"in {scope}: {key}",
                    )

        for manifest_path in manifests:
            raw = git_repo.object_bytes(target, manifest_path)
            document = yaml.safe_load(raw.decode("utf-8", "strict"))

            self.assertIsInstance(
                document, dict,
                f"{manifest_path}: manifest is not a YAML mapping",
            )
            reject_unknown_prompt_digest_shapes(
                document, manifest_path, "top-level"
            )
            if isinstance(document.get("prompt"), dict):
                reject_unknown_prompt_digest_shapes(
                    document["prompt"], manifest_path, "prompt"
                )
            for index, item in enumerate(
                document.get("session_evidence") or []
            ):
                reject_unknown_prompt_digest_shapes(
                    item,
                    manifest_path,
                    f"session_evidence[{index}]",
                )

            expected = []

            # Historical top-level shape: digest-only is allowed.
            top_digest, top_bytes = pair_state(
                document,
                "prompt_sha256",
                "prompt_bytes",
                f"{manifest_path}: top-level current prompt",
                allow_digest_only=True,
            )
            if top_digest:
                value = document["prompt_sha256"]
                if not (
                    isinstance(value, str)
                    and value.strip().upper() == "NOT_VERIFIED"
                ):
                    expected.append(
                        ("prompt.top_level.prompt_file", "sha256")
                    )
            if top_bytes:
                value = document["prompt_bytes"]
                if not (
                    isinstance(value, str)
                    and value.strip().upper() == "NOT_VERIFIED"
                ):
                    expected.append(
                        ("prompt.top_level.prompt_file", "bytes")
                    )

            # Nested current prompt shape remains a strict pair.
            nested = document.get("prompt")
            if nested is not None:
                self.assertIsInstance(
                    nested, dict,
                    f"{manifest_path}: prompt must be a mapping",
                )
                has_digest, has_bytes = pair_state(
                    nested,
                    "prompt_sha256",
                    "prompt_bytes",
                    f"{manifest_path}: nested current prompt",
                )
                if has_digest:
                    if not (
                        isinstance(nested["prompt_sha256"], str)
                        and nested["prompt_sha256"].strip().upper()
                        == "NOT_VERIFIED"
                    ):
                        expected.extend([
                            ("prompt.prompt_file", "sha256"),
                            ("prompt.prompt_file", "bytes"),
                        ])

            historical_pairs = (
                (
                    "prompt_sha256_v1",
                    "prompt_bytes_v1",
                    "prompt-history-sha256",
                    "prompt-history-bytes",
                ),
                (
                    "prompt_original_payload_sha256",
                    "prompt_original_payload_bytes",
                    "prompt-history-sha256",
                    "prompt-history-bytes",
                ),
            )

            for container, scope in (
                (document, "top-level historical"),
                (nested if isinstance(nested, dict) else {}, "nested historical"),
            ):
                for digest_key, bytes_key, digest_alg, bytes_alg in historical_pairs:
                    has_digest, _ = pair_state(
                        container,
                        digest_key,
                        bytes_key,
                        f"{manifest_path}: {scope} {digest_key}",
                    )
                    if has_digest:
                        digest = container[digest_key]
                        if not (
                            isinstance(digest, str)
                            and digest.strip().upper() == "NOT_VERIFIED"
                        ):
                            prefix = (
                                "prompt.top_level."
                                if container is document
                                else "prompt."
                            )
                            expected.extend([
                                (prefix + digest_key, digest_alg),
                                (prefix + bytes_key, bytes_alg),
                            ])

            sessions = document.get("session_evidence", []) or []
            self.assertIsInstance(
                sessions, list,
                f"{manifest_path}: session_evidence must be a list",
            )

            for index, item in enumerate(sessions):
                if not isinstance(item, dict):
                    self.fail(
                        f"{manifest_path}: session_evidence[{index}] is not a mapping"
                    )

                if checker.is_absent_prompt_snapshot_sentinel(
                    manifest_path, item, git_repo, target
                ):
                    continue

                has_digest, _ = pair_state(
                    item,
                    "executed_prompt_sha256",
                    "executed_prompt_bytes",
                    f"{manifest_path}: session_evidence[{index}]",
                )
                if has_digest:
                    digest = item["executed_prompt_sha256"]
                    if not (
                        isinstance(digest, str)
                        and digest.strip().upper() == "NOT_VERIFIED"
                    ):
                        field = (
                            f"session_evidence[{index}]."
                            "executed_prompt_snapshot_file"
                        )
                        expected.extend([
                            (field, "sha256"),
                            (field, "bytes"),
                        ])

            pins = checker.extract_manifest_pins(
                manifest_path,
                document,
                target,
                git=git_repo,
            )
            actual = [
                (pin.field, pin.algorithm)
                for pin in pins
                if (
                    pin.field.startswith("prompt.")
                    or pin.field.startswith("session_evidence[")
                    and "executed_prompt_snapshot_file" in pin.field
                )
            ]

            self.assertEqual(
                len(actual),
                len(set(actual)),
                f"{manifest_path}: duplicate prompt pin extraction",
            )
            self.assertCountEqual(
                actual,
                expected,
                (
                    f"{manifest_path}: prompt declaration extraction coverage "
                    f"mismatch; expected={expected!r}, actual={actual!r}"
                ),
            )

            expected_total += len(expected)
            actual_total += len(actual)

        self.assertGreater(
            expected_total, 0,
            "coverage assertion is vacuous: no verified prompt declarations found",
        )
        self.assertEqual(
            actual_total,
            expected_total,
            "target-tree prompt declaration coverage total mismatch",
        )

class FailureFindingTests(unittest.TestCase):
    def test_finding_key_is_stable_and_excludes_evidence(self):
        first = checker.Finding(
            "MISMATCH",
            "14-ai-development/work-items/AID-2026-001/manifest.yaml",
            "index.root",
            "README.md",
            "git",
            "declared=aaa actual=bbb",
        )
        second = checker.Finding(
            "MISMATCH",
            "14-ai-development/work-items/AID-2026-001/manifest.yaml",
            "index.root",
            "README.md",
            "git",
            "declared=aaa actual=ccc",
        )
        self.assertEqual(first.as_failure().key, second.as_failure().key)

    def test_distinct_violation_types_have_distinct_keys(self):
        mismatch = checker.Finding(
            "MISMATCH", "A/manifest.yaml", "index.root", "README.md",
            "git", "mismatch",
        )
        missing = checker.Finding(
            "PATH_MISSING", "A/manifest.yaml", "index.root", "README.md",
            "git", "missing",
        )
        self.assertNotEqual(
            mismatch.as_failure().key,
            missing.as_failure().key,
        )

    def test_distinct_paths_have_distinct_keys(self):
        first = checker.Finding(
            "MISMATCH", "A/manifest.yaml", "index.root", "one.md",
            "git", "mismatch",
        )
        second = checker.Finding(
            "MISMATCH", "A/manifest.yaml", "index.root", "two.md",
            "git", "mismatch",
        )
        self.assertNotEqual(first.as_failure().key, second.as_failure().key)

    def test_pointer_is_part_of_blob_sha256_field_identity(self):
        first = checker.Finding(
            "MISMATCH", "A/manifest.yaml", "/one:digest", "one.md",
            "sha256", "mismatch",
        )
        second = checker.Finding(
            "MISMATCH", "A/manifest.yaml", "/two:digest", "one.md",
            "sha256", "mismatch",
        )
        self.assertNotEqual(first.as_failure().key, second.as_failure().key)

    def test_failure_conversion_uses_shared_checker_namespace(self):
        finding = checker.Finding(
            "MISMATCH", "A/manifest.yaml", "index.root", "README.md",
            "git", "evidence",
        )
        expected = make_failure_key(
            "manifest-blob-pins",
            "MISMATCH",
            "A/manifest.yaml",
            "index.root",
            "README.md",
            "git",
        )
        self.assertEqual(finding.as_failure().key, expected)

    def test_add_finding_appends_one_structured_record(self):
        findings = []
        checker.add_finding(
            findings,
            "PATH_MISSING",
            "A/manifest.yaml",
            "index.root",
            "README.md",
            "git",
            "missing",
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].violation_type, "PATH_MISSING")
        self.assertEqual(findings[0].path, "README.md")

    def test_failure_set_error_is_imported_from_shared_module(self):
        self.assertTrue(issubclass(FailureSetError, Exception))

    def test_non_ancestor_repin_is_recorded_as_violation(self):
        findings = []
        record = checker.Finding(
            "NON_ANCESTOR_REPIN",
            "A/manifest.yaml",
            "index.root",
            "README.md",
            "git",
            "repin is not an ancestor",
        )
        findings.append(record)
        failure = findings[0].as_failure()
        self.assertEqual(failure.key, record.as_failure().key)
        self.assertEqual(record.violation_type, "NON_ANCESTOR_REPIN")


class DifferentialCliTests(unittest.TestCase):
    def test_diff_base_requires_commit(self):
        with mock.patch.object(
            checker.argparse.ArgumentParser,
            "parse_args",
            side_effect=SystemExit(2),
        ):
            with self.assertRaises(SystemExit):
                checker.main(["--diff-base", "HEAD~1"])

    def test_diff_and_allow_missing_ledger_are_rejected(self):
        with self.assertRaises(SystemExit) as raised:
            checker.main([
                "--commit", "HEAD",
                "--diff-base", "HEAD~1",
                "--allow-missing-ledger",
            ])
        self.assertEqual(raised.exception.code, 2)

    def test_diff_failure_set_error_returns_two(self):
        with mock.patch.object(
            checker.Git, "resolve_commit",
            side_effect=["a" * 40, "b" * 40],
        ), mock.patch.object(
            checker, "scan_failure_set",
            side_effect=FailureSetError("duplicate key"),
        ):
            status = checker.diff_failure_sets(Path("."), "base", "candidate")
        self.assertEqual(status, 2) if status == 2 else self.fail(
            "FailureSetError must propagate to main for exit code 2"
        )

    def test_new_findings_return_one(self):
        failure = Failure(
            make_failure_key(
                "manifest-blob-pins", "MISMATCH",
                "A/manifest.yaml", "index.root", "README.md", "git",
            ),
            "new mismatch",
        )
        with mock.patch.object(
            checker.Git, "resolve_commit",
            side_effect=["a" * 40, "b" * 40],
        ), mock.patch.object(
            checker, "scan_failure_set",
            side_effect=[[], [failure]],
        ), mock.patch.object(
            checker, "compare_failure_sets",
            return_value=[failure],
        ):
            self.assertEqual(
                checker.diff_failure_sets(Path("."), "base", "candidate"),
                1,
            )

    def test_no_new_findings_return_zero(self):
        with mock.patch.object(
            checker.Git, "resolve_commit",
            side_effect=["a" * 40, "b" * 40],
        ), mock.patch.object(
            checker, "scan_failure_set",
            side_effect=[[], []],
        ), mock.patch.object(
            checker, "compare_failure_sets",
            return_value=[],
        ):
            self.assertEqual(
                checker.diff_failure_sets(Path("."), "base", "candidate"),
                0,
            )

    def test_incomplete_scan_does_not_return_clean_failure_set(self):
        with mock.patch.object(
            checker, "verify", return_value=2
        ):
            with self.assertRaises(checker.Incomplete):
                checker.scan_failure_set(Path("."), "HEAD")

    def test_incomplete_base_is_warning_and_clean_candidate_passes(self):
        with mock.patch.object(
            checker.Git,
            "resolve_commit",
            side_effect=["a" * 40, "b" * 40],
        ), mock.patch.object(
            checker,
            "scan_failure_set",
            side_effect=[
                checker.Incomplete("base ledger is missing"),
                [],
            ],
        ) as scan, redirect_stderr(io.StringIO()) as stderr:
            status = checker.diff_failure_sets(
                Path("."), "base", "candidate"
            )

        self.assertEqual(status, 0)
        self.assertIn("WARNING:", stderr.getvalue())
        self.assertIn("base ledger is missing", stderr.getvalue())
        self.assertEqual(scan.call_count, 2)

        base_call = scan.call_args_list[0]
        self.assertTrue(base_call.kwargs["allow_legacy_prompt_pairs"])
        self.assertTrue(base_call.kwargs["allow_missing_ledger"])
        self.assertTrue(base_call.kwargs["allow_missing_reference_mode"])

        candidate_call = scan.call_args_list[1]
        self.assertEqual(candidate_call.args, (Path("."), "b" * 40))
        self.assertFalse(
            candidate_call.kwargs.get("allow_missing_ledger", False)
        )
        self.assertFalse(
            candidate_call.kwargs.get("allow_missing_reference_mode", False)
        )
        self.assertFalse(
            candidate_call.kwargs.get("allow_legacy_prompt_pairs", False)
        )

    def test_incomplete_base_does_not_relax_incomplete_candidate(self):
        with mock.patch.object(
            checker.Git,
            "resolve_commit",
            side_effect=["a" * 40, "b" * 40],
        ), mock.patch.object(
            checker,
            "scan_failure_set",
            side_effect=[
                checker.Incomplete("base prompt snapshot unavailable"),
                checker.Incomplete("candidate ledger is missing"),
            ],
        ), redirect_stderr(io.StringIO()) as stderr:
            status = checker.diff_failure_sets(
                Path("."), "base", "candidate"
            )

        self.assertEqual(status, 2)
        self.assertIn("WARNING:", stderr.getvalue())
        self.assertIn("candidate ledger is missing", stderr.getvalue())
        self.assertIn("INCOMPLETE:", stderr.getvalue())

    def test_base_failure_set_error_is_not_downgraded(self):
        with mock.patch.object(
            checker.Git,
            "resolve_commit",
            side_effect=["a" * 40, "b" * 40],
        ), mock.patch.object(
            checker,
            "scan_failure_set",
            side_effect=FailureSetError("duplicate base key"),
        ), redirect_stderr(io.StringIO()) as stderr:
            status = checker.diff_failure_sets(
                Path("."), "base", "candidate"
            )

        self.assertEqual(status, 2)
        self.assertIn("INCOMPLETE:", stderr.getvalue())
        self.assertIn("duplicate base key", stderr.getvalue())


class FindingObjectTypeTests(unittest.TestCase):
    def test_content_declarations_are_not_queried_but_git_is(self):
        from manifest_blob_pin_findings import Finding

        prompt_bytes = Finding(
            manifest="manifest.yaml",
            field="prompt.prompt_bytes_v1",
            classification="VERIFIED",
            reason="OK",
            declared="123",
            actual="123",
            algorithm="prompt-history-bytes",
        )
        self.assertIn(
            "object_type=not_queried",
            prompt_bytes.render_body(),
        )

        git_digest = Finding(
            manifest="manifest.yaml",
            field="root_blob",
            classification="VERIFIED",
            reason="OK",
            declared="a" * 40,
            actual="a" * 40,
            algorithm="git",
        )
        self.assertNotIn("object_type=", git_digest.render_body())


class AbsentDeclarationSentinelTests(unittest.TestCase):
    """`NOT_AVAILABLE` declares an absent snapshot; it is not a pin to measure.

    The exemption is narrow: it needs the digest *and* the paired path to be
    absent. A real file whose digest is merely unmeasured stays INCOMPLETE, so
    a record cannot escape measurement by writing the sentinel next to a path
    that exists.
    """

    MANIFEST = "14-ai-development/work-items/AID-2026-900/manifest.yaml"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        git(self.root, "init", "-q")

    def tearDown(self):
        self.tmp.cleanup()

    def run_gate(self, commit="HEAD"):
        result = subprocess.run(
            [
                sys.executable,
                str(GATE),
                "--root",
                str(self.root),
                "--commit",
                commit,
            ],
            text=True,
            capture_output=True,
        )
        return result.returncode, result.stdout, result.stderr

    def test_absent_prompt_sentinel_pair_is_excluded(self):
        commit_tree(self.root, {
            self.MANIFEST: (
                "work_item_id: AID-2026-900\n"
                "prompt_file: NOT_AVAILABLE\n"
                "prompt_sha256: NOT_AVAILABLE\n"
                "prompt_bytes: NOT_AVAILABLE\n"
            ),
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=2", out)
        self.assertIn("excluded=2", out)
        self.assertIn("incomplete=0", out)
        self.assertIn("pins_checked=0", out)
        self.assertNotIn("INCOMPLETE", out)
        self.assertNotIn("PATH_MISSING", out)

    def test_absent_sentinel_with_real_prompt_file_is_incomplete(self):
        data = b"real prompt that nobody measured\n"
        commit_tree(self.root, {
            "prompt-v1.md": data,
            self.MANIFEST: (
                "work_item_id: AID-2026-900\n"
                "prompt_version: v1\n"
                "prompt_file: prompt-v1.md\n"
                "prompt_sha256: NOT_AVAILABLE\n"
                "prompt_bytes: NOT_AVAILABLE\n"
            ),
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 2, out + err)
        self.assertIn("excluded=0", out)
        self.assertIn("pins_checked=2", out)
        self.assertIn("incomplete=2", out)
        self.assertIn(
            "INCOMPLETE prompt.top_level.prompt_file algorithm=sha256 "
            "declared='NOT_AVAILABLE': invalid SHA-256 declaration",
            out,
        )

    def test_absent_sentinel_digest_only_still_needs_an_absent_path(self):
        data = b"real prompt for the digest-only shape\n"
        commit_tree(self.root, {
            "prompt-v1.md": data,
            self.MANIFEST: (
                "work_item_id: AID-2026-900\n"
                "prompt_file: prompt-v1.md\n"
                "prompt_sha256: NOT_AVAILABLE\n"
            ),
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 2, out + err)
        self.assertIn("excluded=0", out)
        self.assertIn("pins_checked=1", out)
        self.assertIn(
            "INCOMPLETE prompt.top_level.prompt_file algorithm=sha256 "
            "declared='NOT_AVAILABLE': invalid SHA-256 declaration",
            out,
        )



class BatchManifestBlobFetchTests(unittest.TestCase):
    def test_manifest_blobs_for_revisions_batches_present_and_missing_in_single_cat_file_call(self):
        import subprocess
        from unittest.mock import patch
        import check_manifest_blob_pins as gate

        with tempfile.TemporaryDirectory() as tempdir:
            root = Path(tempdir)
            def run_git(*args):
                subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)

            run_git("init", "-q")
            run_git("config", "user.email", "test@example.com")
            run_git("config", "user.name", "Test")
            m1 = root / "14-ai-development/work-items/AID-2027-001/manifest.yaml"
            m2 = root / "14-ai-development/work-items/AID-2027-002/manifest.yaml"
            m1.parent.mkdir(parents=True, exist_ok=True)
            m1.write_text("id: AID-2027-001\nversion: 1\n", encoding="utf-8")
            run_git("add", ".")
            run_git("commit", "-q", "-m", "c1")
            c1 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            m1.write_text("id: AID-2027-001\nversion: 2\n", encoding="utf-8")
            m2.parent.mkdir(parents=True, exist_ok=True)
            m2.write_text("id: AID-2027-002\nversion: 1\n", encoding="utf-8")
            run_git("add", ".")
            run_git("commit", "-q", "-m", "c2")
            c2 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            git = gate.Git(root)
            cat_file_calls = 0
            real_run = subprocess.run

            def counting_run(cmd, *args, **kwargs):
                nonlocal cat_file_calls
                if isinstance(cmd, list) and len(cmd) >= 3 and cmd[:3] == ["git", "cat-file", "--batch"]:
                    cat_file_calls += 1
                return real_run(cmd, *args, **kwargs)

            paths = [
                "14-ai-development/work-items/AID-2027-001/manifest.yaml",
                "14-ai-development/work-items/AID-2027-002/manifest.yaml",
            ]
            with patch.object(gate.subprocess, "run", side_effect=counting_run):
                blobs = git.manifest_blobs_for_revisions(c1, c2, paths)

            self.assertEqual(cat_file_calls, 1)
            self.assertEqual(blobs[(c1, paths[0])], b"id: AID-2027-001\nversion: 1\n")
            self.assertEqual(blobs[(c2, paths[0])], b"id: AID-2027-001\nversion: 2\n")
            self.assertIsNone(blobs[(c1, paths[1])])
            self.assertEqual(blobs[(c2, paths[1])], b"id: AID-2027-002\nversion: 1\n")

    def test_manifest_blobs_for_revisions_fails_closed_on_non_blob_or_malformed_batch_output(self):
        import subprocess
        from unittest.mock import patch
        import check_manifest_blob_pins as gate

        with tempfile.TemporaryDirectory() as tempdir:
            root = Path(tempdir)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            (root / "a.txt").write_text("hi\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "c1"], cwd=root, check=True)
            c1 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            git = gate.Git(root)
            bad_outputs = [
                b"0" * 40 + b" tree 2\nhi\n" + b"0" * 40 + b" blob 2\nhi\n",
                b"0" * 40 + b" blob 10\nshort\n",
                b"not-a-valid-header\n",
            ]
            for stdout in bad_outputs:
                fake = subprocess.CompletedProcess(["git", "cat-file", "--batch"], 0, stdout=stdout, stderr=b"")
                with patch.object(gate.subprocess, "run", return_value=fake):
                    with patch.object(git, "resolve_commit", return_value=c1):
                        with self.assertRaises(gate.Incomplete):
                            git.manifest_blobs_for_revisions(c1, c1, ["a.txt"])

if __name__ == "__main__":
    unittest.main(verbosity=2)


class FailClosedBatchBlobTests(unittest.TestCase):
    def test_mismatched_missing_header_raises_incomplete(self) -> None:
        git = checker.Git(Path("."))
        with mock.patch.object(
            git,
            "resolve_commit",
            side_effect=lambda rev, _ctx="": "a" * 40 if rev == "p" else "b" * 40,
        ):
            fake_proc = subprocess.CompletedProcess(
                args=["git", "cat-file", "--batch"],
                returncode=0,
                stdout=b"unrelated-spec missing\n" + ("b" * 40 + ":x/manifest.yaml missing\n").encode("utf-8"),
                stderr=b"",
            )
            with mock.patch("subprocess.run", return_value=fake_proc):
                with self.assertRaises(checker.Incomplete):
                    git.manifest_blobs_for_revisions("p", "c", ["x/manifest.yaml"])

    def test_missing_after_blob_raises_incomplete_fail_closed(self) -> None:
        fake_git = mock.Mock()
        fake_git.first_parent_commits.return_value = ["b" * 40]
        fake_git.changed_manifest_paths.return_value = [
            "14-ai-development/work-items/AID-2026-001/manifest.yaml"
        ]
        fake_git.manifest_blobs_for_revisions.return_value = {
            ("a" * 40, "14-ai-development/work-items/AID-2026-001/manifest.yaml"): b"work_item_id: AID-2026-001\n",
            ("b" * 40, "14-ai-development/work-items/AID-2026-001/manifest.yaml"): None,
        }
        with self.assertRaises(checker.Incomplete):
            checker.verify_unledgered_history(
                fake_git,
                "a" * 40,
                "b" * 40,
                [],
                set(),
            )
