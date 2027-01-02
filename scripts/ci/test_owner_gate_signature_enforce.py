#!/usr/bin/env python3
"""Unit tests for the legacy Owner Gate compatibility entrypoint."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import owner_gate_signature_enforce as compat

try:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
except ImportError:  # pragma: no cover - fallback tested through native suite
    Ed25519PrivateKey = None

REPO = "oahcom/AiMemoryBrainArchitecture"
EVENT = {"repo": REPO, "number": 4447, "head_sha": "a" * 40}
HEAD = "b" * 40
FP = "c" * 32


def _keypair():
    private_key = Ed25519PrivateKey.generate()
    public_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return private_key, public_pem


def _signed_comment(private_key, status="passed", head=HEAD, fp=FP):
    unsigned = compat.SignedReceipt(1, head, status, fp=fp)
    signature = private_key.sign(compat.canonical_receipt_payload(EVENT, unsigned)).hex()
    line = (
        f"<!-- aimba-owner-gate: run=1/2 head={head} status={status} "
        f"fp={fp} sig={signature} -->"
    )
    return {"user": {"login": "oahcom"}, "body": line}


class SigningPolicyTests(unittest.TestCase):
    def test_pinned_fallback_and_explicit_disable(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=True):
            pem, required = compat.signing_policy()
            self.assertTrue(required)
            self.assertEqual(pem, compat.normalize_public_key_pem(compat.PINNED_SIGNING_PUBKEY))
        with mock.patch.dict(
            os.environ,
            {compat.SIGNING_PUBKEY_ENV: "", compat.REQUIRE_SIG_ENV: "0"},
            clear=True,
        ):
            self.assertEqual(compat.signing_policy(), (None, False))

    def test_require_signature_without_key_fails_closed(self) -> None:
        with mock.patch.dict(os.environ, {compat.REQUIRE_SIG_ENV: "1"}, clear=True):
            with self.assertRaises(compat.GateCompatibilityError):
                compat.signing_policy()


@unittest.skipIf(Ed25519PrivateKey is None, "cryptography is not installed")
class SignedReceiptTests(unittest.TestCase):
    def test_signature_rejects_tampered_fields_events_and_unsigned(self) -> None:
        private_key, public_pem = _keypair()
        unsigned = compat.SignedReceipt(1, HEAD, "passed", fp=FP)
        receipt = compat.SignedReceipt(
            1, HEAD, "passed", fp=FP,
            sig=private_key.sign(compat.canonical_receipt_payload(EVENT, unsigned)).hex(),
        )
        self.assertTrue(compat.verify_receipt_signature(EVENT, receipt, public_pem))
        self.assertFalse(compat.verify_receipt_signature(EVENT, unsigned, public_pem))
        self.assertFalse(
            compat.verify_receipt_signature(
                EVENT,
                compat.SignedReceipt(
                    1, HEAD, "auto_bypassed", fp=FP, sig=receipt.sig
                ),
                public_pem,
            )
        )
        self.assertFalse(
            compat.verify_receipt_signature(
                {**EVENT, "number": 4448}, receipt, public_pem
            )
        )

    def test_extract_filters_unsigned_forged_and_untrusted_comments(self) -> None:
        private_key, public_pem = _keypair()
        valid = _signed_comment(private_key)
        unsigned = {"user": {"login": "oahcom"}, "body": f"<!-- aimba-owner-gate: run=1/2 head={HEAD} status=passed fp={FP} -->"}
        forged = {"user": {"login": "oahcom"}, "body": f"<!-- aimba-owner-gate: run=1/2 head={HEAD} status=passed fp={FP} sig={'0' * 128} -->"}
        untrusted = dict(valid, user={"login": "random-user"})
        receipts = compat.extract_trusted_receipts(
            [unsigned, forged, untrusted, valid],
            event=EVENT,
            signing_pubkey_pem=public_pem,
            require_signature=True,
        )
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0].status, "passed")
        self.assertEqual(receipts[0].head, HEAD)
        self.assertEqual(receipts[0].fp, FP)

    def test_trigger_decision_suppresses_explicit_owner_rejections(self) -> None:
        self.assertEqual(compat.should_trigger_owner_review([], 0), (False, "gate_passed"))
        self.assertEqual(compat.should_trigger_owner_review([], 1), (True, "missing_receipt"))
        self.assertEqual(
            compat.should_trigger_owner_review([compat.SignedReceipt(1, HEAD, "passed")], 1),
            (True, "stale_passed"),
        )
        for status in ("changes_requested", "rejected", "owner_reject", "owner_rejected"):
            with self.subTest(status=status):
                self.assertEqual(
                    compat.should_trigger_owner_review(
                        [compat.SignedReceipt(1, HEAD, status)], 1
                    ),
                    (False, f"awaiting_human_action:{status}"),
                )


class EntryDispatchTests(unittest.TestCase):
    def test_native_implementation_delegates_to_itself(self) -> None:
        namespace = {
            "SIGNING_PUBKEY_ENV": "X",
            "verify_receipt_signature": object(),
            "trigger_owner_gate_if_configured": object(),
        }
        exec("def native_main():\n    return 23\n", namespace)
        self.assertEqual(compat.entry(namespace["native_main"]), 23)

    def test_legacy_implementation_uses_compatibility_path(self) -> None:
        def legacy_main() -> int:
            return 0
        with mock.patch.object(compat, "_legacy_main", return_value=17) as upgraded:
            self.assertEqual(compat.entry(legacy_main), 17)
        upgraded.assert_called_once_with(legacy_main.__globals__)


if __name__ == "__main__":
    unittest.main(verbosity=2)
