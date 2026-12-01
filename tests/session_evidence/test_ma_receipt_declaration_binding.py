"""Offline tests for the opt-in MA Receipt Declaration Binding Gate."""

import contextlib
import io
import json
import os
import unittest
from unittest import mock

from scripts.governance.session_evidence import validate
from tests.session_evidence import support
from tests.session_evidence.support import (
    EFFECTIVE_AT,
    MANIFEST,
    REPOSITORY,
    make_blob,
    make_valid_world,
)


RECEIPT_PATH = (
    "14-ai-development/work-items/AID-2026-001/"
    "evidence/ma-operation-receipt.json"
)
WORK_ITEM_ID = "wi_123e4567-e89b-42d3-a456-426614174000"
MEMORY_ID = "123e4567-e89b-42d3-a456-426614174001"
REQUEST_ID = "req-2026-001"
CONTENT_HASH = "a" * 64
REQUEST_DIGEST = "b" * 64
SCOPE_KEY = "c" * 64


def valid_receipt():
    return {
        "contract_version": "0.2",
        "operation": "store",
        "request_id": REQUEST_ID,
        "payload": {
            "scope": {
                "work_item_id": WORK_ITEM_ID,
                "repository": REPOSITORY,
            },
            "memory": {
                "content_hash": CONTENT_HASH,
            },
        },
        "result": {
            "memory_id": MEMORY_ID,
            "request_id": REQUEST_ID,
            "request_digest": REQUEST_DIGEST,
            "scope_key": SCOPE_KEY,
            "content_hash": CONTENT_HASH,
        },
    }


def manifest_with_receipt_ref():
    """Build a manifest containing the optional unknown entry key."""
    return support.make_manifest(
        [support.make_entry(101)]
    ).replace(
        f'    session_evidence_ref: "{support.EVIDENCE_A}"',
        (
            f'    session_evidence_ref: "{support.EVIDENCE_A}"\n'
            f'    ma_receipt_ref: "{RECEIPT_PATH}"'
        ),
    )


class MAReceiptDeclarationBindingTests(unittest.TestCase):
    def setUp(self):
        self.environment = mock.patch.dict(
            os.environ,
            {
                "AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC": EFFECTIVE_AT,
                "GITHUB_TOKEN": "offline-test-token",
                "GITHUB_REPOSITORY": REPOSITORY,
                "PR_NUMBER": "101",
            },
            clear=False,
        )
        self.environment.start()
        self.addCleanup(self.environment.stop)
        os.environ.pop("GITHUB_STEP_SUMMARY", None)
        os.environ.pop("AI_SESSION_EVIDENCE_MA_RECEIPT_BINDING", None)

    def patch_validate(self, name, value):
        patcher = mock.patch.object(validate, name, value)
        patcher.start()
        self.addCleanup(patcher.stop)

    def install_world(self, world):
        self.patch_validate("gh_api", world["api"])
        self.patch_validate("gh_graphql", world["graphql"])
        self.patch_validate("gh_tree", world["tree"])
        self.patch_validate("gh_blob_text", world["blob_text"])
        return world

    def install_manifest_text(self, world, manifest_text):
        manifest_blob = make_blob(MANIFEST, manifest_text)

        tree = world["git_tree"]
        tree[:] = [
            item for item in tree
            if item["path"] != MANIFEST
        ]
        tree.append(
            {
                key: value
                for key, value in manifest_blob.items()
                if key != "_raw"
            }
        )
        world["raw_by_sha"][manifest_blob["sha"]] = manifest_blob["_raw"]

        previous_blob_text = world["blob_text"]

        def blob_text(repo, sha, path):
            if path == MANIFEST:
                return manifest_text
            return previous_blob_text(repo, sha, path)

        world["blob_text"] = blob_text
        self.patch_validate("gh_blob_text", blob_text)

    def install_receipt(self, world, receipt_text):
        receipt_blob = make_blob(RECEIPT_PATH, receipt_text)
        world["git_tree"].append(
            {
                key: value
                for key, value in receipt_blob.items()
                if key != "_raw"
            }
        )
        world["raw_by_sha"][receipt_blob["sha"]] = receipt_blob["_raw"]

        previous_blob_text = world["blob_text"]

        def blob_text(repo, sha, path):
            if path == RECEIPT_PATH:
                return receipt_text
            return previous_blob_text(repo, sha, path)

        world["blob_text"] = blob_text
        self.patch_validate("gh_blob_text", blob_text)

    def make_world(self, receipt_text=None, include_ref=True):
        extra_tree = []
        if receipt_text is not None:
            extra_tree.append(make_blob(RECEIPT_PATH, receipt_text))

        world = make_valid_world(extra_tree=extra_tree)
        self.install_world(world)

        if include_ref:
            self.install_manifest_text(
                world,
                manifest_with_receipt_ref(),
            )
        return world

    def capture_validator(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            result = validate.main([])
        return result, stdout.getvalue(), stderr.getvalue()

    def assert_binding_warning(self, stderr, reason):
        warning_lines = [
            line for line in stderr.splitlines()
            if line.startswith(
                "WARNING: MA Receipt Declaration Binding Gate:"
            )
        ]
        self.assertTrue(
            warning_lines,
            f"expected a gate warning; stderr was: {stderr!r}",
        )
        self.assertTrue(
            any(reason in line for line in warning_lines),
            f"expected warning reason {reason!r}; got {warning_lines!r}",
        )

    def test_off_default_ignores_missing_reference_and_bad_receipt_json(self):
        """Mutation: enabling warn must expose the malformed receipt declaration."""
        world = self.make_world(receipt_text="{not-json")
        self.assertIsNotNone(world)

        # The default is off even when the optional reference is present.
        result, stdout, stderr = self.capture_validator()
        self.assertEqual(result, 0, stdout)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", stdout)
        self.assertNotIn("WARNING:", stderr)

        # A manifest without the optional reference is also accepted by default.
        world_without_ref = make_valid_world()
        self.install_world(world_without_ref)
        result, stdout, stderr = self.capture_validator()
        self.assertEqual(result, 0, stdout)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", stdout)
        self.assertNotIn("WARNING:", stderr)

    def test_warn_accepts_a_valid_receipt_artifact(self):
        """Mutation: changing a valid request/result binding must emit a warning."""
        self.make_world(
            receipt_text=json.dumps(valid_receipt(), separators=(",", ":"))
        )
        os.environ["AI_SESSION_EVIDENCE_MA_RECEIPT_BINDING"] = "warn"

        result, stdout, stderr = self.capture_validator()
        self.assertEqual(result, 0, stdout)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", stdout)
        self.assertNotIn("WARNING:", stderr)

    def test_warn_reports_missing_receipt_fields(self):
        """Mutation: removing a required top-level receipt field must fail declaration checking."""
        receipt = valid_receipt()
        del receipt["payload"]
        self.make_world(receipt_text=json.dumps(receipt))
        os.environ["AI_SESSION_EVIDENCE_MA_RECEIPT_BINDING"] = "warn"

        result, stdout, stderr = self.capture_validator()
        self.assertEqual(result, 0, stdout)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", stdout)
        self.assert_binding_warning(stderr, "missing top-level fields: payload")

    def test_warn_reports_non_hex_digest(self):
        """Mutation: replacing the 64-character lowercase digest with invalid text must fail."""
        receipt = valid_receipt()
        receipt["result"]["request_digest"] = "g" * 64
        self.make_world(receipt_text=json.dumps(receipt))
        os.environ["AI_SESSION_EVIDENCE_MA_RECEIPT_BINDING"] = "warn"

        result, stdout, stderr = self.capture_validator()
        self.assertEqual(result, 0, stdout)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", stdout)
        self.assert_binding_warning(
            stderr,
            "result.request_digest must be 64 lowercase hexadecimal characters",
        )

    def test_warn_reports_non_uuid4_memory_id(self):
        """Mutation: replacing result.memory_id with a non-UUIDv4 value must fail."""
        receipt = valid_receipt()
        receipt["result"]["memory_id"] = "not-a-uuid"
        self.make_world(receipt_text=json.dumps(receipt))
        os.environ["AI_SESSION_EVIDENCE_MA_RECEIPT_BINDING"] = "warn"

        result, stdout, stderr = self.capture_validator()
        self.assertEqual(result, 0, stdout)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", stdout)
        self.assert_binding_warning(
            stderr,
            "result.memory_id must be a canonical lowercase UUIDv4",
        )

    def test_warn_rejects_store_typed_operation(self):
        """Mutation: changing operation from store to store_typed must fail."""
        receipt = valid_receipt()
        receipt["operation"] = "store_typed"
        self.make_world(receipt_text=json.dumps(receipt))
        os.environ["AI_SESSION_EVIDENCE_MA_RECEIPT_BINDING"] = "warn"

        result, stdout, stderr = self.capture_validator()
        self.assertEqual(result, 0, stdout)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", stdout)
        self.assert_binding_warning(
            stderr,
            "operation must be 'store'",
        )

    def test_warn_rejects_sixth_result_field(self):
        """Mutation: adding a sixth result member must fail the exact result shape check."""
        receipt = valid_receipt()
        receipt["result"]["extra"] = "not-allowed"
        self.make_world(receipt_text=json.dumps(receipt))
        os.environ["AI_SESSION_EVIDENCE_MA_RECEIPT_BINDING"] = "warn"

        result, stdout, stderr = self.capture_validator()
        self.assertEqual(result, 0, stdout)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", stdout)
        self.assert_binding_warning(
            stderr,
            "unexpected result fields: extra",
        )

    def test_warn_rejects_duplicate_json_keys(self):
        """Mutation: duplicating a JSON member name must fail before binding checks."""
        receipt_text = (
            '{"contract_version":"0.2","contract_version":"0.2",'
            '"operation":"store","request_id":"req-2026-001",'
            '"payload":{"scope":{"work_item_id":"'
            + WORK_ITEM_ID
            + '","repository":"'
            + REPOSITORY
            + '"},"memory":{"content_hash":"'
            + CONTENT_HASH
            + '"}},"result":{"memory_id":"'
            + MEMORY_ID
            + '","request_id":"'
            + REQUEST_ID
            + '","request_digest":"'
            + REQUEST_DIGEST
            + '","scope_key":"'
            + SCOPE_KEY
            + '","content_hash":"'
            + CONTENT_HASH
            + '"}}'
        )
        self.make_world(receipt_text=receipt_text)
        os.environ["AI_SESSION_EVIDENCE_MA_RECEIPT_BINDING"] = "warn"

        result, stdout, stderr = self.capture_validator()
        self.assertEqual(result, 0, stdout)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", stdout)
        self.assert_binding_warning(stderr, "duplicate JSON key")

    def test_warn_reports_reference_missing_from_head_tree(self):
        """Mutation: pointing ma_receipt_ref at a path absent from the head tree must fail."""
        world = make_valid_world()
        self.install_world(world)
        missing_path = (
            "14-ai-development/work-items/AID-2026-001/"
            "evidence/not-in-head-tree.json"
        )
        manifest_text = manifest_with_receipt_ref().replace(
            RECEIPT_PATH,
            missing_path,
        )
        self.install_manifest_text(world, manifest_text)
        os.environ["AI_SESSION_EVIDENCE_MA_RECEIPT_BINDING"] = "warn"

        result, stdout, stderr = self.capture_validator()
        self.assertEqual(result, 0, stdout)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", stdout)
        self.assert_binding_warning(stderr, "PR Head Git tree")

    def test_warn_reports_request_id_mismatch(self):
        """Mutation: changing result.request_id without changing request_id must fail."""
        receipt = valid_receipt()
        receipt["result"]["request_id"] = "req-different"
        self.make_world(receipt_text=json.dumps(receipt))
        os.environ["AI_SESSION_EVIDENCE_MA_RECEIPT_BINDING"] = "warn"

        result, stdout, stderr = self.capture_validator()
        self.assertEqual(result, 0, stdout)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", stdout)
        self.assert_binding_warning(
            stderr,
            "result.request_id does not match top-level request_id",
        )

    def test_warn_reports_content_hash_mismatch(self):
        """Mutation: changing result.content_hash without changing request memory must fail."""
        receipt = valid_receipt()
        receipt["result"]["content_hash"] = "d" * 64
        self.make_world(receipt_text=json.dumps(receipt))
        os.environ["AI_SESSION_EVIDENCE_MA_RECEIPT_BINDING"] = "warn"

        result, stdout, stderr = self.capture_validator()
        self.assertEqual(result, 0, stdout)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", stdout)
        self.assert_binding_warning(
            stderr,
            "result.content_hash does not match payload.memory.content_hash",
        )

    def test_warn_reports_repository_mismatch(self):
        """Mutation: changing payload.scope.repository away from ctx.repo must fail."""
        receipt = valid_receipt()
        receipt["payload"]["scope"]["repository"] = "someone/else"
        self.make_world(receipt_text=json.dumps(receipt))
        os.environ["AI_SESSION_EVIDENCE_MA_RECEIPT_BINDING"] = "warn"

        result, stdout, stderr = self.capture_validator()
        self.assertEqual(result, 0, stdout)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", stdout)
        self.assert_binding_warning(
            stderr,
            "payload.scope.repository does not match the validator repository",
        )

    def test_warn_does_not_warn_for_historical_manifest_without_reference(self):
        """Mutation: adding an unreferenced receipt requirement must fail historical compatibility."""
        world = make_valid_world()
        self.install_world(world)
        os.environ["AI_SESSION_EVIDENCE_MA_RECEIPT_BINDING"] = "warn"

        result, stdout, stderr = self.capture_validator()
        self.assertEqual(result, 0, stdout)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", stdout)
        self.assertNotIn("WARNING:", stderr)


if __name__ == "__main__":
    unittest.main()
