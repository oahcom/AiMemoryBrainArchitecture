#!/usr/bin/env python3
"""Tests for dual-authority work-item registration and PR binding."""
from __future__ import annotations

import argparse
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import claim_authority as authority


AID = "AID-2026-481"
REPOSITORY = "oahcom/AiMemoryBrainArchitecture"


def make_claim(*, pr=1741, status="CLAIMED", principal="oahcom"):
    return {
        "schema_version": 1,
        "work_item_id": AID,
        "status": status,
        "claim": {
            "principal": principal,
            "actor": "test-actor",
            "issue_number": 1741,
            "pull_request_number": pr,
            "source_branch": "test/aid-2026-481",
            "created_at": "2026-11-30T00:00:00Z",
            "expires_at": "2026-12-14T00:00:00Z",
            "nonce": "test-nonce",
        },
        "target": {
            "manifest_path": "14-ai-development/work-items/%s/manifest.yaml" % AID
        },
        "provenance": {
            "kind": "live_claim",
            "claim_ref": "refs/heads/aid-claims/%s" % AID,
            "claim_commit": "a" * 40,
            "claim_commit_derivation": "ref_object_sha",
        },
    }


def make_ledger(*, pr=1741, status="CLAIMED", repository=REPOSITORY):
    return {
        "work_item_id": AID,
        "repository": repository,
        "pull_request": pr,
        "status": status,
    }


class EvaluateTests(unittest.TestCase):
    def evaluate(self, claim=None, ledger=None, *, pr=1741, repository=REPOSITORY):
        return authority.evaluate(
            make_claim() if claim is None else claim,
            make_ledger() if ledger is None else ledger,
            work_item_id=AID,
            repository=repository,
            pull_request=pr,
        )

    def test_agreeing_authorities_are_ready(self):
        result = self.evaluate()
        self.assertEqual(result.code, authority.READY)
        self.assertEqual(result.label, "READY")

    def test_both_missing_are_unregistered(self):
        result = authority.evaluate(
            None, None, work_item_id=AID, repository=REPOSITORY, pull_request=1741
        )
        self.assertEqual(result.code, authority.INCOMPLETE)
        self.assertEqual(result.label, "UNREGISTERED")

    def test_claim_only_is_partial(self):
        result = authority.evaluate(
            make_claim(), None, work_item_id=AID, repository=REPOSITORY,
            pull_request=1741,
        )
        self.assertEqual(result.label, "PARTIAL_REGISTRATION")

    def test_ledger_only_is_partial(self):
        result = authority.evaluate(
            None, make_ledger(), work_item_id=AID, repository=REPOSITORY,
            pull_request=1741,
        )
        self.assertEqual(result.label, "PARTIAL_REGISTRATION")

    def test_a_pr_unbound_is_not_rescued_by_b_pr(self):
        result = self.evaluate(claim=make_claim(pr=None))
        self.assertEqual(result.code, authority.INCOMPLETE)
        self.assertTrue(any("CLAIM_PR_UNBOUND" in reason for reason in result.reasons))

    def test_b_pr_unbound_is_incomplete(self):
        result = self.evaluate(ledger=make_ledger(pr=None))
        self.assertEqual(result.code, authority.INCOMPLETE)
        self.assertTrue(any("LEDGER_PR_UNBOUND" in reason for reason in result.reasons))

    def test_a_and_b_pr_mismatch_is_incomplete(self):
        result = self.evaluate(ledger=make_ledger(pr=1742))
        self.assertEqual(result.code, authority.INCOMPLETE)
        self.assertTrue(any("PR_MISMATCH" in reason for reason in result.reasons))

    def test_requested_pr_must_match_a(self):
        result = self.evaluate(pr=1742)
        self.assertEqual(result.code, authority.INCOMPLETE)
        self.assertTrue(any("CLAIM_PR_MISMATCH" in reason for reason in result.reasons))

    def test_requested_pr_must_match_b(self):
        result = self.evaluate(ledger=make_ledger(pr=1742), pr=1742)
        self.assertEqual(result.code, authority.INCOMPLETE)
        self.assertTrue(any("CLAIM_PR_MISMATCH" in reason for reason in result.reasons))

    def test_owner_mismatch_is_incomplete(self):
        result = self.evaluate(claim=make_claim(principal="someone-else"))
        self.assertEqual(result.code, authority.INCOMPLETE)
        self.assertTrue(any("OWNER_MISMATCH" in reason for reason in result.reasons))

    def test_repository_mismatch_is_incomplete(self):
        result = self.evaluate(ledger=make_ledger(repository="other/repo"))
        self.assertEqual(result.code, authority.INCOMPLETE)
        self.assertTrue(any("REPOSITORY_MISMATCH" in reason for reason in result.reasons))

    def test_claim_aid_mismatch_is_incomplete(self):
        claim = make_claim()
        claim["work_item_id"] = "AID-2026-454"
        result = self.evaluate(claim=claim)
        self.assertEqual(result.code, authority.INCOMPLETE)
        self.assertTrue(any("CLAIM_AID_MISMATCH" in reason for reason in result.reasons))

    def test_ledger_aid_mismatch_is_incomplete(self):
        ledger = make_ledger()
        ledger["work_item_id"] = "AID-2026-454"
        result = self.evaluate(ledger=ledger)
        self.assertEqual(result.code, authority.INCOMPLETE)
        self.assertTrue(any("LEDGER_AID_MISMATCH" in reason for reason in result.reasons))

    def test_compatible_merged_ledger_status_is_ready(self):
        result = self.evaluate(
            claim=make_claim(status="CLAIMED"),
            ledger=make_ledger(status="MERGED"),
        )
        self.assertEqual(result.code, authority.READY)

    def test_abandoned_claim_status_must_agree(self):
        result = self.evaluate(
            claim=make_claim(status="ABANDONED"),
            ledger=make_ledger(status="ABANDONED"),
        )
        self.assertEqual(result.code, authority.READY)

    def test_unknown_status_is_rejected(self):
        result = self.evaluate(ledger=make_ledger(status="UNKNOWN"))
        self.assertEqual(result.code, authority.INCOMPLETE)
        self.assertTrue(any("STATUS_UNREADABLE" in reason for reason in result.reasons))

    def test_withdrawal_status_is_not_a_compatible_status(self):
        result = self.evaluate(ledger=make_ledger(status="WITHDRAWN_BEFORE_MERGE"))
        self.assertEqual(result.code, authority.INCOMPLETE)
        self.assertTrue(any("STATUS_UNREADABLE" in reason for reason in result.reasons))


class RegistrationTests(unittest.TestCase):
    def test_register_passes_pull_request_to_a_primitive(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "scripts/ci").mkdir(parents=True)
            (root / "scripts/ci/claim_work_item_id.py").write_text("# stub\n")
            (root / "scripts/ci/claim_work_item.py").write_text("# stub\n")

            args = argparse.Namespace(
                work_item_id=AID,
                repository=REPOSITORY,
                pull_request=1741,
                no_write=False,
                source_branch="test/aid-2026-481",
                expires_days=14,
                note=None,
                json=False,
            )
            calls = []

            def fake_run(script, argv):
                calls.append((script.name, list(argv)))
                return 0

            with mock.patch.object(authority, "read_claim", return_value=None), \
                 mock.patch.object(authority, "_run", side_effect=fake_run), \
                 mock.patch.object(
                     authority, "_verdict",
                     return_value=authority.Verdict(authority.READY, "READY", []),
                 ):
                result = authority.cmd_register(root, args)

            self.assertEqual(result, authority.READY)
            self.assertEqual(len(calls), 2)
            claim_name, claim_argv = calls[0]
            self.assertEqual(claim_name, "claim_work_item_id.py")
            self.assertIn("--pull-request", claim_argv)
            self.assertEqual(claim_argv[claim_argv.index("--pull-request") + 1], "1741")

            ledger_name, ledger_argv = calls[1]
            self.assertEqual(ledger_name, "claim_work_item.py")
            self.assertIn("--pull-request", ledger_argv)
            self.assertEqual(ledger_argv[ledger_argv.index("--pull-request") + 1], "1741")

    def test_register_requires_positive_pull_request(self):
        with tempfile.TemporaryDirectory() as directory:
            args = argparse.Namespace(
                work_item_id=AID,
                repository=REPOSITORY,
                pull_request=None,
                no_write=False,
                source_branch=None,
                expires_days=14,
                note=None,
                json=False,
            )
            result = authority.cmd_register(Path(directory), args)
            self.assertEqual(result, authority.CONFIGURATION)

    def test_resume_does_not_invent_missing_a_pr_binding(self):
        with tempfile.TemporaryDirectory() as directory:
            args = argparse.Namespace(
                work_item_id=AID,
                repository=REPOSITORY,
                pull_request=1741,
                no_write=False,
                note=None,
                json=False,
            )
            claim = make_claim(pr=None)
            with mock.patch.object(authority, "read_claim", return_value=claim):
                result = authority.cmd_resume(Path(directory), args)
            self.assertEqual(result, authority.INCOMPLETE)


if __name__ == "__main__":
    unittest.main()
