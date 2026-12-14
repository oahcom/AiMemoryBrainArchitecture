#!/usr/bin/env python3
"""Regression tests for initial_registration_eligible implementation.status guard."""
from __future__ import annotations

import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.ci.check_prompt_commit_trace import (
    POST_IMPLEMENTATION_STATUSES,
    audit,
    initial_registration_eligible,
    ratchet_violations,
    summarize,
)


def _git(root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
        text=True,
    )
    return proc.stdout.strip()


class InitialRegistrationImplementationStatusTests(unittest.TestCase):
    MANIFEST_PATH = "14-ai-development/work-items/AID-2027-9999/manifest.yaml"
    PROMPT_PATH = "14-ai-development/work-items/AID-2027-9999/prompt-v1.md"
    PROMPT_BYTES = b"# Prompt\n\nImmutable fixture.\n"
    BLOB_SHA = "b" * 40

    def _check_eligible(self, doc: dict) -> bool:
        return initial_registration_eligible(
            manifest_path=self.MANIFEST_PATH,
            doc=doc,
            prompt_path=self.PROMPT_PATH,
            prompt_blob_sha=self.BLOB_SHA,
            prompt_commit_sha=None,
            prompt_blob_bytes=self.PROMPT_BYTES,
            head_prompt_bytes=self.PROMPT_BYTES,
            implementation_commit=None,
            merge_commit=None,
            primary_status="NO_TRACE",
            findings=["commit_absent"],
        )

    def test_post_implementation_statuses_are_rejected(self) -> None:
        self.assertIn("IN_REVIEW", POST_IMPLEMENTATION_STATUSES)
        for status in sorted(POST_IMPLEMENTATION_STATUSES):
            with self.subTest(impl_status=status):
                doc = {
                    "status": "IN_PROGRESS",
                    "prompt_commit_trace_initial_registration": True,
                    "implementation": {"status": status},
                }
                self.assertFalse(self._check_eligible(doc))
            with self.subTest(top_status=status):
                doc = {
                    "status": status,
                    "prompt_commit_trace_initial_registration": True,
                    "implementation": {"status": "PROPOSED"},
                }
                self.assertFalse(self._check_eligible(doc))

    def test_in_review_status_is_rejected(self) -> None:
        impl_doc = {
            "status": "IN_PROGRESS",
            "prompt_commit_trace_initial_registration": True,
            "implementation": {"status": "IN_REVIEW"},
        }
        self.assertFalse(self._check_eligible(impl_doc))

        top_doc = {
            "status": "IN_REVIEW",
            "prompt_commit_trace_initial_registration": True,
            "implementation": {"status": "PROPOSED"},
        }
        self.assertFalse(self._check_eligible(top_doc))

    def test_pre_implementation_statuses_remain_eligible(self) -> None:
        for status in ("PROPOSED", "NOT_STARTED", "DISPATCHED", "IN_PROGRESS", ""):
            with self.subTest(impl_status=status):
                doc = {
                    "status": "IN_PROGRESS",
                    "prompt_commit_trace_initial_registration": True,
                    "implementation": {"status": status},
                }
                self.assertTrue(self._check_eligible(doc))

    def test_unknown_top_level_and_impl_lifecycle_statuses_fail_closed(self) -> None:
        for unknown_status in ("READY_FOR_MERGE", "DONE", "SHIPPED", "UNKNOWN_LIFECYCLE", "EVIDENCE_PREPARED_REVIEW_PENDING"):
            with self.subTest(top_status=unknown_status):
                doc = {
                    "status": unknown_status,
                    "prompt_commit_trace_initial_registration": True,
                    "implementation": {"status": "IN_PROGRESS"},
                }
                self.assertFalse(self._check_eligible(doc))
            with self.subTest(impl_status=unknown_status):
                doc = {
                    "status": "IN_PROGRESS",
                    "prompt_commit_trace_initial_registration": True,
                    "implementation": {"status": unknown_status},
                }
                self.assertFalse(self._check_eligible(doc))

    def test_audit_and_ratchet_block_implemented_work_item_without_commit_trace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _git(root, "init")
            _git(root, "config", "user.email", "test@example.com")
            _git(root, "config", "user.name", "Test")
            (root / "README.md").write_text("base\n", encoding="utf-8")
            _git(root, "add", "README.md")
            _git(root, "commit", "-m", "base")
            base_sha = _git(root, "rev-parse", "HEAD")

            item_dir = root / "14-ai-development" / "work-items" / "AID-2027-9999"
            item_dir.mkdir(parents=True)
            prompt_file = item_dir / "prompt-v1.md"
            prompt_file.write_bytes(self.PROMPT_BYTES)
            blob_sha = _git(root, "hash-object", str(prompt_file))
            sha256 = hashlib.sha256(self.PROMPT_BYTES).hexdigest()

            manifest = (
                "work_item_id: AID-2027-9999\n"
                "status: IN_PROGRESS\n"
                f"prompt_file: \"{self.PROMPT_PATH}\"\n"
                f"prompt_sha256: \"{sha256}\"\n"
                f"prompt_bytes: {len(self.PROMPT_BYTES)}\n"
                f"prompt_file_blob_sha: \"{blob_sha}\"\n"
                "prompt_file_commit_sha: null\n"
                "prompt_commit_trace_initial_registration: true\n"
                "implementation:\n"
                "  status: IMPLEMENTED\n"
            )
            (item_dir / "manifest.yaml").write_text(manifest, encoding="utf-8")
            _git(root, "add", ".")
            _git(root, "commit", "-m", "add implemented item claiming initial registration")
            head_sha = _git(root, "rev-parse", "HEAD")

            rows = audit(root, head_sha, base_sha)
            summary = summarize(rows)
            self.assertEqual(len(rows), 1)
            self.assertFalse(rows[0]["initial_registration_eligible"])
            violations = ratchet_violations(summary, {"manifests": {}}, set(), {})
            self.assertEqual(violations, ["NEW_FINDINGS:AID-2027-9999:NO_TRACE"])


    def test_audit_and_ratchet_block_implemented_in_branch_without_commit_trace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _git(root, "init")
            _git(root, "config", "user.email", "test@example.com")
            _git(root, "config", "user.name", "Test")
            (root / "README.md").write_text("base\n", encoding="utf-8")
            _git(root, "add", "README.md")
            _git(root, "commit", "-m", "base")
            base_sha = _git(root, "rev-parse", "HEAD")

            item_dir = root / "14-ai-development" / "work-items" / "AID-2027-9998"
            item_dir.mkdir(parents=True)
            prompt_file = item_dir / "prompt-v1.md"
            prompt_file.write_bytes(self.PROMPT_BYTES)
            blob_sha = _git(root, "hash-object", str(prompt_file))
            sha256 = hashlib.sha256(self.PROMPT_BYTES).hexdigest()

            manifest = (
                "work_item_id: AID-2027-9998\n"
                "status: IN_PROGRESS\n"
                f"prompt_file: \"{self.PROMPT_PATH}\"\n"
                f"prompt_sha256: \"{sha256}\"\n"
                f"prompt_bytes: {len(self.PROMPT_BYTES)}\n"
                f"prompt_file_blob_sha: \"{blob_sha}\"\n"
                "prompt_file_commit_sha: null\n"
                "prompt_commit_trace_initial_registration: true\n"
                "implementation:\n"
                "  status: IMPLEMENTED_IN_BRANCH\n"
            )
            (item_dir / "manifest.yaml").write_text(manifest, encoding="utf-8")
            _git(root, "add", ".")
            _git(root, "commit", "-m", "add implemented_in_branch item claiming initial registration")
            head_sha = _git(root, "rev-parse", "HEAD")

            rows = audit(root, head_sha, base_sha)
            summary = summarize(rows)
            self.assertEqual(len(rows), 1)
            self.assertFalse(rows[0]["initial_registration_eligible"])
            violations = ratchet_violations(summary, {"manifests": {}}, set(), {})
            self.assertEqual(violations, ["NEW_FINDINGS:AID-2027-9998:NO_TRACE"])


if __name__ == "__main__":
    unittest.main()
