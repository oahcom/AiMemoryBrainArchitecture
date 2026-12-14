#!/usr/bin/env python3
"""Regression tests for the prompt-to-commit trace checker."""
from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

from scripts.ci.check_prompt_commit_trace import (
    HEX64,
    _GitBatchReader,
    audit,
    classify_primary,
    initial_registration_eligible,
    main as pct_main,
    prompt_evidence_candidates,
    ratchet_violations,
    real,
    summarize,
)


class PrimaryDecisionOrderTests(unittest.TestCase):
    def test_decision_precedence_is_fixed(self):
        self.assertEqual(
            classify_primary(False, False, False, False, False), "NO_TRACE"
        )
        self.assertEqual(
            classify_primary(True, True, False, False, False),
            "DIGEST_UNPINNED",
        )
        self.assertEqual(
            classify_primary(True, True, True, False, False),
            "DIGEST_MISMATCH",
        )
        self.assertEqual(
            classify_primary(True, True, True, True, False),
            "COMMIT_UNREACHABLE",
        )
        self.assertEqual(
            classify_primary(True, True, True, True, True), "TRACEABLE"
        )


class RatchetTests(unittest.TestCase):
    def test_regression_is_reported_when_primary_status_degrades(self):
        result = {"manifests": [{
            "work_item_id": "AID-2026-999",
            "primary_status": "DIGEST_MISMATCH",
            "findings": ["digest_pinned_mismatch"],
        }]}
        baseline = {"manifests": {"AID-2026-999": {
            "primary_status": "TRACEABLE", "findings": [],
        }}}
        self.assertEqual(
            ratchet_violations(
            result,
            baseline,
            {"AID-2026-999"},
            {},
        ),
            ["REGRESSION:AID-2026-999:TRACEABLE->DIGEST_MISMATCH",
             "NEW_FINDINGS:AID-2026-999:digest_pinned_mismatch"],
        )

    def test_new_findings_is_reported_for_new_nontraceable_manifest(self):
        result = {"manifests": [{
            "work_item_id": "AID-2026-999",
            "primary_status": "NO_TRACE",
            "findings": ["digest_absent"],
        }]}
        self.assertEqual(
            ratchet_violations(result, {"manifests": {}}, set(), {}),
            ["NEW_FINDINGS:AID-2026-999:NO_TRACE"],
        )

    def test_new_findings_is_reported_for_added_finding_on_existing_item(self):
        result = {"manifests": [{
            "work_item_id": "AID-2026-999",
            "primary_status": "TRACEABLE",
            "findings": ["commit_unreachable"],
        }]}
        baseline = {"manifests": {"AID-2026-999": {
            "primary_status": "TRACEABLE", "findings": [],
        }}}
        self.assertEqual(
            ratchet_violations(
            result,
            baseline,
            {"AID-2026-999"},
            {},
        ),
            ["NEW_FINDINGS:AID-2026-999:commit_unreachable"],
        )

    def test_manifest_present_at_base_but_absent_from_baseline_is_not_new(self):
        result = {"manifests": [{
            "work_item_id": "AID-2026-265",
            "primary_status": "NO_TRACE",
            "findings": ["digest_absent"],
        }]}
        self.assertEqual(
            ratchet_violations(
                result,
                {"manifests": {}},
                {"AID-2026-265"},
                {},
            ),
            [],
        )

    def test_removed_manifest_is_not_a_ratchet_violation(self):
        baseline = {"manifests": {"AID-2026-265": {
            "primary_status": "NO_TRACE", "findings": ["digest_absent"],
        }}}
        self.assertEqual(
            ratchet_violations({"manifests": []}, baseline, set(), {}), []
        )

    def test_new_work_item_with_pinned_initial_registration_passes(self):
        row = {
            "work_item_id": "AID-2026-999",
            "primary_status": "NO_TRACE",
            "findings": ["commit_absent"],
            "initial_registration_eligible": True,
        }

        self.assertEqual(
            ratchet_violations(
                {"manifests": [row]},
                {"manifests": {}},
                set(),
                {},
            ),
            [],
        )

    def test_new_work_item_without_registration_evidence_still_fails(self):
        row = {
            "work_item_id": "AID-2026-999",
            "primary_status": "NO_TRACE",
            "findings": ["digest_absent", "commit_absent"],
            "initial_registration_eligible": False,
        }

        self.assertEqual(
            ratchet_violations(
                {"manifests": [row]},
                {"manifests": {}},
                set(),
                {},
            ),
            [
                "NEW_FINDINGS:AID-2026-999:NO_TRACE"
            ],
        )

    def test_initial_registration_requires_exact_immutable_prompt_blob(self):
        manifest_path = (
            "14-ai-development/work-items/AID-2026-999/manifest.yaml"
        )
        prompt_path = (
            "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
        )
        prompt_bytes = b"immutable prompt fixture\n"
        blob_sha = "a" * 40

        doc = {
            "prompt_commit_trace_initial_registration": True,
        }

        valid = initial_registration_eligible(
            manifest_path=manifest_path,
            doc=doc,
            prompt_path=prompt_path,
            prompt_blob_sha=blob_sha,
            prompt_commit_sha=None,
            prompt_blob_bytes=prompt_bytes,
            head_prompt_bytes=prompt_bytes,
            implementation_commit=None,
            merge_commit=None,
            primary_status="NO_TRACE",
            findings=["commit_absent"],
        )

        self.assertTrue(valid)

        # Same declaration, but the prompt at HEAD has different bytes.
        mismatched = initial_registration_eligible(
            manifest_path=manifest_path,
            doc=doc,
            prompt_path=prompt_path,
            prompt_blob_sha=blob_sha,
            prompt_commit_sha=None,
            prompt_blob_bytes=prompt_bytes,
            head_prompt_bytes=b"modified prompt\n",
            implementation_commit=None,
            merge_commit=None,
            primary_status="NO_TRACE",
            findings=["commit_absent"],
        )

        self.assertFalse(mismatched)

        # A declaration without the explicit registration marker is invalid.
        unregistered_doc = {}

        unregistered = initial_registration_eligible(
            manifest_path=manifest_path,
            doc=unregistered_doc,
            prompt_path=prompt_path,
            prompt_blob_sha=blob_sha,
            prompt_commit_sha=None,
            prompt_blob_bytes=prompt_bytes,
            head_prompt_bytes=prompt_bytes,
            implementation_commit=None,
            merge_commit=None,
            primary_status="NO_TRACE",
            findings=["commit_absent"],
        )

        self.assertFalse(unregistered)

        # A missing digest must never qualify.
        missing_digest = initial_registration_eligible(
            manifest_path=manifest_path,
            doc=doc,
            prompt_path=prompt_path,
            prompt_blob_sha=blob_sha,
            prompt_commit_sha=None,
            prompt_blob_bytes=prompt_bytes,
            head_prompt_bytes=prompt_bytes,
            implementation_commit=None,
            merge_commit=None,
            primary_status="NO_TRACE",
            findings=["digest_absent", "commit_absent"],
        )
        self.assertFalse(missing_digest)

        # A pinned digest mismatch must never qualify.
        mismatched_digest = initial_registration_eligible(
            manifest_path=manifest_path,
            doc=doc,
            prompt_path=prompt_path,
            prompt_blob_sha=blob_sha,
            prompt_commit_sha=None,
            prompt_blob_bytes=prompt_bytes,
            head_prompt_bytes=prompt_bytes,
            implementation_commit=None,
            merge_commit=None,
            primary_status="NO_TRACE",
            findings=["digest_pinned_mismatch", "commit_absent"],
        )
        self.assertFalse(mismatched_digest)


    def test_digest_unpinned_refines_digest_absent_without_new_finding(self):
        result = {"manifests": [{
            "work_item_id": "AID-2026-999",
            "primary_status": "NO_TRACE",
            "findings": ["digest_unpinned", "commit_absent"],
        }]}
        baseline = {"manifests": {"AID-2026-999": {
            "primary_status": "NO_TRACE",
            "findings": ["digest_absent", "commit_absent"],
        }}}

        self.assertEqual(
            ratchet_violations(
            result,
            baseline,
            {"AID-2026-999"},
            {},
        ),
            [],
        )

    def test_digest_unpinned_refinement_does_not_hide_other_new_findings(self):
        result = {"manifests": [{
            "work_item_id": "AID-2026-999",
            "primary_status": "NO_TRACE",
            "findings": ["digest_unpinned", "commit_unreachable"],
        }]}
        baseline = {"manifests": {"AID-2026-999": {
            "primary_status": "NO_TRACE",
            "findings": ["digest_absent"],
        }}}

        self.assertEqual(
            ratchet_violations(
            result,
            baseline,
            {"AID-2026-999"},
            {},
        ),
            ["NEW_FINDINGS:AID-2026-999:commit_unreachable"],
        )


    def _run_migration(self, old_findings, new_findings,
                       old_status="NO_TRACE", new_status="NO_TRACE"):
        result = {"manifests": [{
            "work_item_id": "AID-2026-064",
            "primary_status": new_status,
            "findings": new_findings,
        }]}
        baseline = {"manifests": {"AID-2026-064": {
            "primary_status": old_status,
            "findings": old_findings,
        }}}
        return ratchet_violations(
            result,
            baseline,
            {"AID-2026-064"},
            {},
        )

    def test_not_verified_to_unpinned_is_semantic_migration(self):
        violations = self._run_migration(
            old_findings=["digest_not_verified"],
            new_findings=[
                "digest_unpinned",
                "digest_not_verified",
            ],
        )
        self.assertEqual(violations, [])

    def test_digest_absent_to_unpinned_keeps_existing_migration(self):
        violations = self._run_migration(
            old_findings=["digest_absent"],
            new_findings=["digest_unpinned"],
        )
        self.assertEqual(violations, [])

    def test_prior_pinned_mismatch_keeps_unpinned_finding_red(self):
        violations = self._run_migration(
            old_findings=[
                "digest_not_verified",
                "digest_pinned_mismatch",
            ],
            new_findings=[
                "digest_not_verified",
                "digest_pinned_mismatch",
                "digest_unpinned",
            ],
        )
        self.assertEqual(
            violations,
            ["NEW_FINDINGS:AID-2026-064:digest_unpinned"],
        )

    def test_unrelated_new_finding_stays_red(self):
        violations = self._run_migration(
            old_findings=["digest_not_verified"],
            new_findings=[
                "digest_not_verified",
                "digest_unpinned",
                "commit_unresolvable",
            ],
        )
        self.assertEqual(
            violations,
            ["NEW_FINDINGS:AID-2026-064:commit_unresolvable"],
        )

    def test_severity_regression_stays_red(self):
        violations = self._run_migration(
            old_findings=["digest_not_verified"],
            new_findings=["digest_not_verified", "digest_unpinned"],
            old_status="TRACEABLE",
            new_status="DIGEST_UNPINNED",
        )
        self.assertEqual(
            violations,
            ["REGRESSION:AID-2026-064:TRACEABLE->DIGEST_UNPINNED"],
        )


class LifecycleAndPinTests(unittest.TestCase):
    def test_dispatched_implementation_sha_is_not_counted_as_reachable(self):
        # The lifecycle rule is exercised through audit's parsed manifest path
        # in the repository integration suite; this fixture guards the
        # decision function against treating an absent implementation as trace.
        self.assertEqual(
            classify_primary(True, False, True, True, True), "NO_TRACE"
        )

    def test_head_match_without_immutable_pin_is_not_traceable(self):
        self.assertEqual(
            classify_primary(True, True, False, False, True),
            "DIGEST_UNPINNED",
        )

    def test_pinned_digest_mismatch_precedes_unreachable_commit(self):
        self.assertEqual(
            classify_primary(True, True, True, False, False),
            "DIGEST_MISMATCH",
        )


class SummaryTests(unittest.TestCase):
    def test_summary_counts_primary_matrix_and_findings(self):
        rows = [
            {
                "primary_status": "TRACEABLE",
                "prompt_dimension": "PINNED_OK",
                "commit_dimension": "REACHABLE",
                "findings": [],
            },
            {
                "primary_status": "NO_TRACE",
                "prompt_dimension": "ABSENT",
                "commit_dimension": "ABSENT",
                "findings": ["digest_absent", "commit_absent"],
            },
        ]
        result = summarize(rows)
        self.assertEqual(result["manifest_count"], 2)
        self.assertEqual(result["primary_status"]["TRACEABLE"], 1)
        self.assertEqual(result["primary_status"]["NO_TRACE"], 1)
        self.assertEqual(
            result["matrix"]["PINNED_OK"]["REACHABLE"], 1
        )
        self.assertEqual(result["findings"]["digest_absent"], 1)


class InlineManifestFixtureTests(unittest.TestCase):
    def test_manifest_fixture_keeps_repo_relative_prompt_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prompt = root / "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
            prompt.parent.mkdir(parents=True)
            prompt.write_bytes(b"fixture prompt\n")
            manifest = {
                "work_item_id": "AID-2026-999",
                "prompt_file": (
                    "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
                ),
                "prompt_sha256": hashlib.sha256(
                    prompt.read_bytes()
                ).hexdigest(),
                "implementation": {
                    "status": "DISPATCHED",
                    "implementation_commit_sha": None,
                },
            }
            loaded = yaml.safe_load(yaml.safe_dump(manifest))
            self.assertEqual(
                loaded["prompt_file"],
                "14-ai-development/work-items/AID-2026-999/prompt-v1.md",
            )
            self.assertTrue(prompt.is_file())


class NestedPromptEvidenceTests(unittest.TestCase):
    """The audit must read execution prompt evidence, not just the top level."""

    PROMPT = b"nested execution prompt\n"
    OTHER = b"second execution prompt\n"

    def _repo(self, tmp, manifest):
        import subprocess

        root = Path(tmp)
        manifest_path = (
            root / "14-ai-development/work-items/AID-2026-999/manifest.yaml"
        )
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(
            yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8"
        )
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        subprocess.run(["git", "add", "-A"], cwd=root, check=True)
        subprocess.run(
            ["git", "-c", "user.email=test@example.invalid",
             "-c", "user.name=test", "commit", "-qm", "fixture"],
            cwd=root, check=True,
        )
        return root

    def _manifest(self, evidence):
        return {
            "work_item_id": "AID-2026-999",
            "session_evidence": evidence,
            "implementation": {"status": "DISPATCHED"},
        }

    def _audit(self, tmp, manifest):
        import subprocess

        root = self._repo(tmp, manifest)
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=root,
            stdout=subprocess.PIPE, check=True,
        ).stdout.decode().strip()
        return audit(root, head, head)[0]

    def test_nested_execution_prompt_is_audited(self):
        digest = hashlib.sha256(self.PROMPT).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
            path.parent.mkdir(parents=True)
            path.write_bytes(self.PROMPT)
            row = self._audit(tmp, self._manifest([{
                "executed_prompt_snapshot_file": (
                    "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
                ),
                "executed_prompt_sha256": digest,
                "executed_prompt_bytes": len(self.PROMPT),
                "executed_prompt_provenance": "NOT_VERIFIED",
            }]))
        self.assertNotIn("digest_absent", row["findings"])
        self.assertNotIn("digest_head_mismatch", row["findings"])
        self.assertNotIn("digest_not_verified", row["findings"])
        self.assertIn("digest_unpinned", row["findings"])
        self.assertNotIn("digest_pinned_mismatch", row["findings"])
        self.assertEqual(row["prompt_dimension"], "UNPINNED_MISMATCH")

    def test_nested_digest_mismatch_is_unpinned(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
            path.parent.mkdir(parents=True)
            path.write_bytes(self.PROMPT)
            row = self._audit(tmp, self._manifest([{
                "executed_prompt_snapshot_file": (
                    "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
                ),
                "executed_prompt_sha256": hashlib.sha256(self.OTHER).hexdigest(),
                "executed_prompt_bytes": len(self.PROMPT),
            }]))
        self.assertIn("digest_head_mismatch", row["findings"])
        self.assertIn("digest_unpinned", row["findings"])
        self.assertNotIn("digest_pinned_mismatch", row["findings"])
        self.assertEqual(row["prompt_dimension"], "UNPINNED_MISMATCH")

    def test_every_session_evidence_is_verified(self):
        good = hashlib.sha256(self.PROMPT).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "14-ai-development/work-items/AID-2026-999"
            base.mkdir(parents=True)
            (base / "prompt-v1.md").write_bytes(self.PROMPT)
            (base / "prompt-v2.md").write_bytes(self.OTHER)
            row = self._audit(tmp, self._manifest([
                {
                    "executed_prompt_snapshot_file": (
                        "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
                    ),
                    "executed_prompt_sha256": good,
                },
                {
                    "executed_prompt_snapshot_file": (
                        "14-ai-development/work-items/AID-2026-999/prompt-v2.md"
                    ),
                    # The second record declares the first file's digest.
                    "executed_prompt_sha256": good,
                },
            ]))
        # One verified candidate must not mask the other one.
        self.assertIn("digest_head_mismatch", row["findings"])
        self.assertNotEqual(row["prompt_dimension"], "PINNED_OK")

    def test_missing_snapshot_path_is_reported(self):
        digest = hashlib.sha256(self.PROMPT).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            row = self._audit(tmp, self._manifest([{
                "executed_prompt_snapshot_file": (
                    "14-ai-development/work-items/AID-2026-999/DOES-NOT-EXIST.md"
                ),
                "executed_prompt_sha256": digest,
            }]))
        self.assertIn("digest_head_mismatch", row["findings"])

    def test_malformed_nested_digest_is_not_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "14-ai-development/work-items/AID-2026-999"
            base.mkdir(parents=True)
            (base / "prompt-v1.md").write_bytes(self.PROMPT)
            row = self._audit(tmp, self._manifest([{
                "executed_prompt_snapshot_file": (
                    "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
                ),
                "executed_prompt_sha256": "not-a-sha256",
            }]))
        self.assertIn("digest_not_verified", row["findings"])
        self.assertEqual(row["prompt_dimension"], "ABSENT")

    def test_nested_byte_count_mismatch_fails(self):
        digest = hashlib.sha256(self.PROMPT).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "14-ai-development/work-items/AID-2026-999"
            base.mkdir(parents=True)
            (base / "prompt-v1.md").write_bytes(self.PROMPT)
            row = self._audit(tmp, self._manifest([{
                "executed_prompt_snapshot_file": (
                    "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
                ),
                "executed_prompt_sha256": digest,
                "executed_prompt_bytes": len(self.PROMPT) + 1,
            }]))
        self.assertIn("digest_pinned_mismatch", row["findings"])

    def test_absent_prompt_sentinel_is_not_a_digest(self):
        candidates = prompt_evidence_candidates({
            "session_evidence": [{
                "executed_prompt_snapshot_file": "some/absent.md",
                "executed_prompt_sha256": "0" * 64,
                "executed_prompt_bytes": 0,
            }],
        })
        self.assertEqual(candidates, [])

    def test_top_level_and_nested_are_both_verified(self):
        digest = hashlib.sha256(self.PROMPT).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "14-ai-development/work-items/AID-2026-999"
            base.mkdir(parents=True)
            (base / "prompt-v1.md").write_bytes(self.PROMPT)
            manifest = {
                "work_item_id": "AID-2026-999",
                "prompt_file": (
                    "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
                ),
                "prompt_sha256": digest,
                "prompt_file_blob_sha": "0" * 40,
                "session_evidence": [{
                    "executed_prompt_snapshot_file": (
                        "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
                    ),
                    "executed_prompt_sha256": hashlib.sha256(self.OTHER).hexdigest(),
                }],
                "implementation": {"status": "DISPATCHED"},
            }
            row = self._audit(tmp, manifest)
        # The broken nested candidate must fail even though the top level passes.
        self.assertIn("digest_head_mismatch", row["findings"])
        self.assertNotEqual(row["prompt_dimension"], "PINNED_OK")

    def test_unpinned_nested_mismatch_overrides_top_level_blob_pin_and_ratchets(self):
        import subprocess

        digest = hashlib.sha256(self.PROMPT).hexdigest()
        blob_sha = hashlib.sha1(
            b"blob "
            + str(len(self.PROMPT)).encode("ascii")
            + b"\0"
            + self.PROMPT
        ).hexdigest()

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "14-ai-development/work-items/AID-2026-999"
            base.mkdir(parents=True)
            (base / "prompt-v1.md").write_bytes(self.PROMPT)

            manifest = {
                "work_item_id": "AID-2026-999",
                "prompt_file": (
                    "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
                ),
                "prompt_sha256": digest,
                "prompt_file_blob_sha": blob_sha,
                "session_evidence": [{
                    "executed_prompt_snapshot_file": (
                        "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
                    ),
                    "executed_prompt_sha256": hashlib.sha256(
                        self.OTHER
                    ).hexdigest(),
                    "executed_prompt_bytes": len(self.PROMPT),
                }],
                "implementation": {
                    "status": "DISPATCHED",
                    "implementation_commit_sha": None,
                },
            }

            root = self._repo(tmp, manifest)

            def git(*args):
                return subprocess.run(
                    [
                        "git",
                        "-c", "user.email=test@example.invalid",
                        "-c", "user.name=test",
                        *args,
                    ],
                    cwd=root,
                    check=True,
                    stdout=subprocess.PIPE,
                ).stdout.decode().strip()

            implementation_sha = git("rev-parse", "HEAD")

            manifest_path = base / "manifest.yaml"
            updated = yaml.safe_load(
                manifest_path.read_text(encoding="utf-8")
            )
            updated["implementation"]["status"] = "IMPLEMENTED"
            updated["implementation"]["implementation_commit_sha"] = (
                implementation_sha
            )
            manifest_path.write_text(
                yaml.safe_dump(updated, sort_keys=False),
                encoding="utf-8",
            )

            git("add", "-A")
            git("commit", "-qm", "add implementation commit reference")
            head = git("rev-parse", "HEAD")

            row = audit(root, head, head)[0]

        self.assertIn("digest_head_mismatch", row["findings"])
        self.assertIn("digest_unpinned", row["findings"])
        self.assertNotEqual(row["primary_status"], "TRACEABLE")
        self.assertEqual(row["primary_status"], "DIGEST_MISMATCH")
        self.assertNotEqual(row["prompt_dimension"], "PINNED_OK")

        # The historical baseline contains the old TRACEABLE classification.
        # The comparison must detect the severity regression.
        baseline = {
            "manifests": {
                "AID-2026-999": {
                    "primary_status": "TRACEABLE",
                    "findings": list(row["findings"]),
                }
            }
        }
        result = summarize([row])
        violations = ratchet_violations(
            result,
            baseline,
            {"AID-2026-999"},
            {},
        )

        self.assertIn(
            "REGRESSION:AID-2026-999:TRACEABLE->DIGEST_MISMATCH",
            violations,
        )


    def _audit_with_execution_pin(self, tmp, evidence, prompt_bytes=None):
        import subprocess

        root = Path(tmp)
        base = root / "14-ai-development/work-items/AID-2026-999"
        base.mkdir(parents=True, exist_ok=True)

        actual_bytes = (
            self.PROMPT if prompt_bytes is None else prompt_bytes
        )
        prompt_path = (
            "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
        )
        prompt_file = base / "prompt-v1.md"
        prompt_file.write_bytes(actual_bytes)

        def git(*args):
            return subprocess.run(
                ["git", "-c", "user.email=test@example.invalid",
                 "-c", "user.name=test", *args],
                cwd=root,
                check=True,
                stdout=subprocess.PIPE,
            ).stdout.decode().strip()

        git("init", "-q")
        git("add", "-A")
        git("commit", "-qm", "base prompt")
        implementation_sha = git("rev-parse", "HEAD")

        manifest = self._manifest([evidence])
        manifest["implementation"]["implementation_commit_sha"] = (
            implementation_sha
        )
        manifest_path = base / "manifest.yaml"
        manifest_path.write_text(
            yaml.safe_dump(manifest, sort_keys=False),
            encoding="utf-8",
        )

        git("add", "-A")
        git("commit", "-qm", "execution evidence")
        head = git("rev-parse", "HEAD")

        return audit(root, head, head)[0]

    def test_execution_digest_without_pin_is_unpinned(self):
        digest = hashlib.sha256(self.PROMPT).hexdigest()

        with tempfile.TemporaryDirectory() as tmp:
            row = self._audit_with_execution_pin(
                tmp,
                {
                    "executed_prompt_snapshot_file": (
                        "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
                    ),
                    "executed_prompt_sha256": digest,
                    "executed_prompt_bytes": len(self.PROMPT),
                },
            )

        self.assertIn("digest_unpinned", row["findings"])
        self.assertNotIn("digest_pinned_mismatch", row["findings"])
        self.assertEqual(
            row["prompt_dimension"], "UNPINNED_MISMATCH"
        )

    def test_execution_digest_with_correct_blob_pin_is_pinned_ok(self):
        import subprocess

        digest = hashlib.sha256(self.PROMPT).hexdigest()

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / "14-ai-development/work-items/AID-2026-999"
            base.mkdir(parents=True)
            prompt = base / "prompt-v1.md"
            prompt.write_bytes(self.PROMPT)

            blob_sha = subprocess.run(
                ["git", "hash-object", str(prompt)],
                cwd=root,
                stdout=subprocess.PIPE,
                check=True,
            ).stdout.decode().strip()

            row = self._audit_with_execution_pin(
                tmp,
                {
                    "executed_prompt_snapshot_file": (
                        "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
                    ),
                    "executed_prompt_sha256": digest,
                    "executed_prompt_bytes": len(self.PROMPT),
                    "prompt_file_blob_sha": blob_sha,
                },
            )

        self.assertNotIn("digest_unpinned", row["findings"])
        self.assertNotIn("digest_pinned_mismatch", row["findings"])
        self.assertEqual(row["prompt_dimension"], "PINNED_OK")

    def test_execution_digest_with_wrong_commit_pin_fails(self):
        import subprocess

        wrong_bytes = self.OTHER
        digest = hashlib.sha256(self.PROMPT).hexdigest()

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / "14-ai-development/work-items/AID-2026-999"
            base.mkdir(parents=True)

            def git(*args):
                return subprocess.run(
                    ["git", "-c", "user.email=test@example.invalid",
                     "-c", "user.name=test", *args],
                    cwd=root,
                    check=True,
                    stdout=subprocess.PIPE,
                ).stdout.decode().strip()

            git("init", "-q")
            (base / "prompt-v1.md").write_bytes(wrong_bytes)
            git("add", "-A")
            git("commit", "-qm", "wrong prompt")
            wrong_commit = git("rev-parse", "HEAD")

            (base / "prompt-v1.md").write_bytes(self.PROMPT)

            manifest = self._manifest([{
                "executed_prompt_snapshot_file": (
                    "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
                ),
                "executed_prompt_sha256": digest,
                "executed_prompt_bytes": len(self.PROMPT),
                "prompt_file_commit_sha": wrong_commit,
            }])
            manifest["implementation"]["implementation_commit_sha"] = (
                wrong_commit
            )
            (base / "manifest.yaml").write_text(
                yaml.safe_dump(manifest, sort_keys=False),
                encoding="utf-8",
            )

            git("add", "-A")
            git("commit", "-qm", "execution evidence")
            head = git("rev-parse", "HEAD")

            row = audit(root, head, head)[0]

        self.assertNotIn("digest_unpinned", row["findings"])
        self.assertIn("digest_pinned_mismatch", row["findings"])
        self.assertEqual(
            row["prompt_dimension"], "UNPINNED_MISMATCH"
        )

    def test_execution_digest_and_blob_pin_sha256_mismatch_not_traceable(self):
        digest = hashlib.sha256(self.PROMPT).hexdigest()
        wrong_blob_sha = hashlib.sha1(
            b"blob " + str(len(self.OTHER)).encode()
            + b"\0" + self.OTHER
        ).hexdigest()

        with tempfile.TemporaryDirectory() as tmp:
            row = self._audit_with_execution_pin(
                tmp,
                {
                    "executed_prompt_snapshot_file": (
                        "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
                    ),
                    "executed_prompt_sha256": digest,
                    "executed_prompt_bytes": len(self.PROMPT),
                    "prompt_file_blob_sha": wrong_blob_sha,
                },
            )

        self.assertIn("digest_pinned_mismatch", row["findings"])
        self.assertNotEqual(row["primary_status"], "TRACEABLE")
        self.assertEqual(
            row["prompt_dimension"], "UNPINNED_MISMATCH"
        )

    def test_nested_evidence_inherits_top_level_pin_only_on_exact_match(self):
        path = "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
        digest = hashlib.sha256(self.PROMPT).hexdigest()
        blob_pin = "1" * 40
        commit_pin = "2" * 40

        candidates = prompt_evidence_candidates({
            "prompt_file": path,
            "prompt_sha256": digest,
            "prompt_file_blob_sha": blob_pin,
            "prompt_file_commit_sha": commit_pin,
            "session_evidence": [{
                "executed_prompt_snapshot_file": path,
                "executed_prompt_sha256": digest,
                "executed_prompt_bytes": len(self.PROMPT),
            }],
        })

        nested = candidates[1]
        self.assertEqual(nested["blob_pin"], blob_pin)
        self.assertEqual(nested["commit_pin"], commit_pin)
        self.assertEqual(nested["path"], path)
        self.assertEqual(nested["digest"], digest)

    def test_nested_evidence_does_not_inherit_pin_when_path_or_digest_differs(self):
        path = "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
        digest = hashlib.sha256(self.PROMPT).hexdigest()

        candidates = prompt_evidence_candidates({
            "prompt_file": path,
            "prompt_sha256": digest,
            "prompt_file_blob_sha": "1" * 40,
            "prompt_file_commit_sha": "2" * 40,
            "session_evidence": [
                {
                    "executed_prompt_snapshot_file": path,
                    "executed_prompt_sha256": hashlib.sha256(
                        self.OTHER
                    ).hexdigest(),
                },
                {
                    "executed_prompt_snapshot_file": path + ".other",
                    "executed_prompt_sha256": digest,
                },
            ],
        })

        for nested in candidates[1:]:
            self.assertIsNone(nested["blob_pin"])
            self.assertIsNone(nested["commit_pin"])


class ComparisonBaseTests(unittest.TestCase):
    """A stale branch must not be blamed for fixes main landed after it forked."""

    def _git(self, root, *args):
        import subprocess

        return subprocess.run(
            ["git", "-c", "user.email=test@example.invalid",
             "-c", "user.name=test", *args],
            cwd=root, check=True, stdout=subprocess.PIPE,
        ).stdout.decode().strip()

    def test_live_main_base_misattributes_later_fixes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            work = root / "14-ai-development/work-items/AID-2026-999"
            work.mkdir(parents=True)
            (work / "prompt-v1.md").write_bytes(b"prompt\n")
            (work / "manifest.yaml").write_text(
                yaml.safe_dump({
                    "work_item_id": "AID-2026-999",
                    "implementation": {"status": "DISPATCHED"},
                }, sort_keys=False),
                encoding="utf-8",
            )
            (root / "README.md").write_text("base\n", encoding="utf-8")
            self._git(root, "init", "-q", "-b", "main")
            self._git(root, "add", "-A")
            self._git(root, "commit", "-qm", "B0")
            base = self._git(root, "rev-parse", "HEAD")

            (work / "manifest.yaml").write_text(
                yaml.safe_dump({
                    "work_item_id": "AID-2026-999",
                    "prompt_file": (
                        "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
                    ),
                    "prompt_sha256": hashlib.sha256(b"prompt\n").hexdigest(),
                    "implementation": {"status": "DISPATCHED"},
                }, sort_keys=False),
                encoding="utf-8",
            )
            self._git(root, "add", "-A")
            self._git(root, "commit", "-qm", "M2 fixes the digest")
            main_tip = self._git(root, "rev-parse", "HEAD")

            self._git(root, "checkout", "-q", "-b", "pr", base)
            (root / "README.md").write_text("base\npr\n", encoding="utf-8")
            self._git(root, "add", "-A")
            self._git(root, "commit", "-qm", "P2 unrelated edit")
            head = self._git(root, "rev-parse", "HEAD")

            rows = summarize(audit(root, head, base))
            live = summarize(audit(root, main_tip, main_tip))
            merge_base = summarize(audit(root, base, base))

            # rebuild the snapshot shape ratchet_violations expects
            live_snapshot = {"manifests": {
                row["work_item_id"]: {
                    "primary_status": row["primary_status"],
                    "findings": row["findings"],
                }
                for row in live["manifests"]
            }}
            base_snapshot = {"manifests": {
                row["work_item_id"]: {
                    "primary_status": row["primary_status"],
                    "findings": row["findings"],
                }
                for row in merge_base["manifests"]
            }}
            live_ids = {row["work_item_id"] for row in live["manifests"]}
            base_ids = {row["work_item_id"] for row in merge_base["manifests"]}

            self.assertIn(
                "NEW_FINDINGS:AID-2026-999:digest_absent",
                ratchet_violations(
                    rows,
                    live_snapshot,
                    live_ids,
                    {
                        row["work_item_id"]: row["findings"]
                        for row in live["manifests"]
                    },
                ),
            )
            self.assertEqual(
                ratchet_violations(
                    rows,
                    base_snapshot,
                    base_ids,
                    {
                        row["work_item_id"]: row["findings"]
                        for row in merge_base["manifests"]
                    },
                ),
                [],
            )

    def test_historical_base_snapshot_prevents_stale_baseline_false_findings(self):
        work_ids = ("AID-2026-101", "AID-2026-102")

        stale_findings = ["digest_unpinned", "commit_absent"]
        measured_findings = [
            "digest_unpinned",
            "commit_absent",
            "digest_head_mismatch",
            "digest_pinned_mismatch",
        ]

        stale_committed_baseline = {
            "manifests": {
                work_id: {
                    "primary_status": "NO_TRACE",
                    "findings": stale_findings,
                }
                for work_id in work_ids
            }
        }

        # This is the snapshot produced by the current checker at the
        # historical comparison base, not a newly committed baseline.
        measured_historical_base = {
            "manifests": {
                work_id: {
                    "primary_status": "NO_TRACE",
                    "findings": measured_findings,
                }
                for work_id in work_ids
            }
        }

        historical_head_result = {
            "manifests": [
                {
                    "work_item_id": work_id,
                    "primary_status": "NO_TRACE",
                    "findings": measured_findings,
                }
                for work_id in work_ids
            ]
        }

        base_manifest_ids = set(work_ids)

        # The measured base snapshot carries the same findings, so neither
        # manifest is a new finding.
        self.assertEqual(
            ratchet_violations(
                historical_head_result,
                stale_committed_baseline,
                base_manifest_ids,
                {
                    work_id: measured_findings
                    for work_id in work_ids
                },
            ),
            [],
        )

        # The historical regression must compare against the current
        # checker's measured state at the historical base.
        self.assertEqual(
            ratchet_violations(
                historical_head_result,
                measured_historical_base,
                base_manifest_ids,
                {
                    work_id: measured_findings
                    for work_id in work_ids
                },
            ),
            [],
        )


class HistoricalWorkflowContractTests(unittest.TestCase):
    def test_historical_ratchet_uses_measured_base_snapshot(self):
        workflow = (
            Path(__file__).resolve().parents[2]
            / ".github/workflows/gates.yml"
        )
        content = workflow.read_text(encoding="utf-8")

        marker = (
            "- name: Reproduce the historical "
            "#1453 false-new-manifest failure"
        )
        start = content.index(marker)
        next_step = content.find("\n      - name:", start + len(marker))
        step = content[start:] if next_step == -1 else content[start:next_step]

        self.assertIn(
            '--baseline "$RUNNER_TEMP/historical-base-snapshot.json"',
            step,
        )
        self.assertIn(
            '--base-snapshot "$RUNNER_TEMP/historical-base-snapshot.json"',
            step,
        )
        self.assertNotIn("historical-committed-baseline.json", step)
        self.assertIn(
            'grep -Eq "RATCHET NEW_FINDINGS:AID-2026-10(1|2):"',
            step,
        )


class BatchReaderAndAuditCacheTests(unittest.TestCase):
    def test_parse_header_fails_closed_on_malformed_lines(self):
        self.assertIsNone(_GitBatchReader._parse_header(b"deadbeef missing\n", "deadbeef"))
        for bad in (
            b"",
            b"not-terminated",
            b"onlytwo blob\n",
            b"zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz blob 5\n",
            b"a" * 40 + b" unknown 5\n",
            b"a" * 40 + b" blob -1\n",
            b"a" * 40 + b" blob notanint\n",
        ):
            with self.assertRaises(RuntimeError):
                _GitBatchReader._parse_header(bad, "spec")

    def test_audit_cache_roundtrip_and_mismatch_fail_closed(self):
        import io
        import json
        import subprocess
        from contextlib import redirect_stderr, redirect_stdout

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "t@example.invalid"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            (root / "README.md").write_text("init\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
            subprocess.run(["git", "commit", "-qm", "c1"], cwd=root, check=True)
            c1 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
            (root / "README.md").write_text("init2\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
            subprocess.run(["git", "commit", "-qm", "c2"], cwd=root, check=True)
            c2 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            baseline_path = root / "baseline.json"
            cache_path = root / "audit-cache.json"
            with redirect_stdout(io.StringIO()):
                rc = pct_main([
                    "--root", str(root),
                    "--commit", c1,
                    "--base", c1,
                    "--emit-baseline", str(baseline_path),
                    "--emit-audit-cache", str(cache_path),
                ])
            self.assertEqual(rc, 0)
            self.assertTrue(cache_path.is_file())

            direct_out, cached_out = io.StringIO(), io.StringIO()
            with redirect_stdout(direct_out):
                rc_direct = pct_main([
                    "--root", str(root),
                    "--commit", c1,
                    "--base", c1,
                    "--baseline", str(baseline_path),
                    "--base-snapshot", str(baseline_path),
                    "--json",
                ])
            with redirect_stdout(cached_out):
                rc_cached = pct_main([
                    "--root", str(root),
                    "--commit", c1,
                    "--base", c1,
                    "--from-audit-cache", str(cache_path),
                    "--baseline", str(baseline_path),
                    "--base-snapshot", str(baseline_path),
                    "--json",
                ])
            self.assertEqual(rc_direct, 0)
            self.assertEqual(rc_cached, 0)
            self.assertEqual(direct_out.getvalue(), cached_out.getvalue())
            self.assertEqual(json.loads(cached_out.getvalue())["manifest_count"], 0)

            # Commit mismatch must fail closed with exit 2.
            err_buf = io.StringIO()
            with redirect_stderr(err_buf):
                rc_mismatch = pct_main([
                    "--root", str(root),
                    "--commit", c2,
                    "--base", c1,
                    "--from-audit-cache", str(cache_path),
                    "--baseline", str(baseline_path),
                    "--base-snapshot", str(baseline_path),
                    "--json",
                ])
            self.assertEqual(rc_mismatch, 2)
            self.assertIn("does not match", err_buf.getvalue())

    def test_nul_byte_in_path_or_spec_fails_closed(self):
        import subprocess

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "t@example.invalid"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            (root / "secret.txt").write_bytes(b"top-secret\n")
            subprocess.run(["git", "add", "secret.txt"], cwd=root, check=True)
            subprocess.run(["git", "commit", "-qm", "c1"], cwd=root, check=True)
            c1 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            reader = _GitBatchReader(root)
            try:
                self.assertEqual(reader.read_path_at_commit(c1, "secret.txt"), b"top-secret\n")
                secret_oid = reader.resolve_path_blob_oid(c1, "secret.txt")
                self.assertEqual(len(secret_oid), 40)

                with self.assertRaises(ValueError):
                    reader.read_path_at_commit(c1, "secret.txt\x00ignored.txt")
                self.assertIsNone(reader.batch_check(f"{c1}:secret.txt\x00ignored.txt"))
                self.assertIsNone(reader.batch_read(f"{c1}:secret.txt\x00ignored.txt"))
                self.assertEqual(reader.resolve_path_blob_oid(c1, "secret.txt\x00ignored.txt"), "")
            finally:
                reader.close()


if __name__ == "__main__":
    unittest.main()


class RatchetBaseSnapshotTests(unittest.TestCase):
    def _run(
        self,
        *,
        old_findings,
        base_findings,
        head_findings,
        old_status="NO_TRACE",
        head_status="NO_TRACE",
    ):
        work_id = "AID-2026-064"
        result = {"manifests": [{
            "work_item_id": work_id,
            "primary_status": head_status,
            "findings": head_findings,
        }]}
        baseline = {"manifests": {work_id: {
            "primary_status": old_status,
            "findings": old_findings,
        }}}
        return ratchet_violations(
            result,
            baseline,
            {work_id},
            {work_id: base_findings},
        )

    def test_finding_already_present_on_base_is_not_new(self):
        violations = self._run(
            old_findings=["digest_unpinned", "commit_absent"],
            base_findings=[
                "digest_unpinned",
                "digest_head_mismatch",
                "digest_pinned_mismatch",
                "commit_absent",
            ],
            head_findings=[
                "digest_unpinned",
                "digest_head_mismatch",
                "digest_pinned_mismatch",
                "commit_absent",
            ],
        )
        self.assertEqual(violations, [])

    def test_finding_absent_from_base_remains_new(self):
        violations = self._run(
            old_findings=["digest_unpinned", "commit_absent"],
            base_findings=["digest_unpinned", "commit_absent"],
            head_findings=[
                "digest_unpinned",
                "commit_absent",
                "commit_unresolvable",
            ],
        )
        self.assertEqual(
            violations,
            ["NEW_FINDINGS:AID-2026-064:commit_unresolvable"],
        )

    def test_severity_regression_remains_red(self):
        violations = self._run(
            old_findings=["digest_not_verified"],
            base_findings=["digest_not_verified"],
            head_findings=["digest_not_verified"],
            old_status="TRACEABLE",
            head_status="DIGEST_UNPINNED",
        )
        self.assertEqual(
            violations,
            ["REGRESSION:AID-2026-064:TRACEABLE->DIGEST_UNPINNED"],
        )

    def test_unpinned_migration_still_suppressed_when_absent_from_base(self):
        violations = self._run(
            old_findings=["digest_not_verified"],
            base_findings=["digest_not_verified"],
            head_findings=["digest_not_verified", "digest_unpinned"],
        )
        self.assertEqual(violations, [])

    def test_unpinned_migration_does_not_hide_other_new_findings(self):
        violations = self._run(
            old_findings=["digest_not_verified"],
            base_findings=["digest_not_verified"],
            head_findings=[
                "digest_not_verified",
                "digest_unpinned",
                "commit_unresolvable",
            ],
        )
        self.assertEqual(
            violations,
            ["NEW_FINDINGS:AID-2026-064:commit_unresolvable"],
        )

    def test_unpinned_is_not_migration_after_prior_pin_failure(self):
        violations = self._run(
            old_findings=[
                "digest_not_verified",
                "digest_pinned_mismatch",
            ],
            base_findings=[
                "digest_not_verified",
                "digest_pinned_mismatch",
            ],
            head_findings=[
                "digest_not_verified",
                "digest_pinned_mismatch",
                "digest_unpinned",
            ],
        )
        self.assertEqual(
            violations,
            ["NEW_FINDINGS:AID-2026-064:digest_unpinned"],
        )


class Wave3NestedPinCompletenessTests(unittest.TestCase):
    def _classify(self, **overrides):
        args = {
            "digest_present": True,
            "implementation_present": True,
            "any_pin": True,
            "pinned_ok": True,
            "unpinned_mismatch": False,
            "commit_reachable": True,
            "all_pinned": True,
            "has_invalid_digest": False,
        }
        args.update(overrides)
        return classify_primary(**args)

    def test_mixed_top_level_pinned_and_nested_unpinned_matching_head(self):
        self.assertEqual(
            self._classify(all_pinned=False),
            "DIGEST_UNPINNED",
        )

    def test_malformed_nested_digest_is_digest_mismatch(self):
        self.assertEqual(
            self._classify(has_invalid_digest=True),
            "DIGEST_MISMATCH",
        )

    def test_missing_nested_digest_is_digest_mismatch(self):
        self.assertEqual(
            self._classify(pinned_ok=False),
            "DIGEST_MISMATCH",
        )

    def test_nested_pinned_bytes_mismatch_is_digest_mismatch(self):
        self.assertEqual(
            self._classify(unpinned_mismatch=True),
            "DIGEST_MISMATCH",
        )

    def test_all_pinned_matching_is_traceable_and_pinned_ok(self):
        self.assertEqual(self._classify(), "TRACEABLE")


