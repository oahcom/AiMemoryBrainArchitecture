"""Structural conformance tests for the H Idempotency Receipt 1.0.0 schema."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[3]
SCHEMA_PATH = ROOT / "schemas" / "bmcp.h-idempotency-receipt-1.0.0.schema.json"
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())


def valid_receipt() -> dict:
    return {
        "schema_id": "bmcp.h-idempotency-receipt",
        "schema_version": "1.0.0",
        "message_type": "H_IDEMPOTENCY_RECEIPT",
        "receipt_id": "h-receipt/01",
        "tenant_id": "tenant/01",
        "owner_id": "owner/authority-01/principal-01",
        "namespace": "namespace/tool-01/scope-01",
        "operation_type": "memory.write",
        "idempotency_key": "018f4f4e-7b8a-7c3d-8a4f-123456789abc",
        "schema_major": 1,
        "request_digest_sha256": "a" * 64,
        "tombstone_expires_at_utc": "2026-12-10T00:00:00Z",
        "issuer_authority_id": "authority/H-01",
        "issuer_key_id": "key/ed25519-01",
        "signature_profile": "PG1-04",
        "canonicalization_profile": "RFC8785-JCS",
        "signature_algorithm": "Ed25519",
        "signature_b64u": "A" * 86,
    }


class HIdempotencyReceiptSchemaTests(unittest.TestCase):
    def test_schema_is_draft_2020_12_valid(self):
        Draft202012Validator.check_schema(SCHEMA)

    def test_accepts_uuidv7_receipt(self):
        VALIDATOR.validate(valid_receipt())

    def test_accepts_unpadded_base64url_key_shape(self):
        value = valid_receipt()
        value["idempotency_key"] = "A" * 22
        VALIDATOR.validate(value)

    def test_rejects_noncanonical_key_and_invalid_digest(self):
        value = valid_receipt()
        value["idempotency_key"] = "not-a-canonical-key"
        value["request_digest_sha256"] = "A" * 64
        self.assertTrue(list(VALIDATOR.iter_errors(value)))

    def test_requires_authority_key_and_tombstone_fields(self):
        value = valid_receipt()
        value.pop("issuer_authority_id")
        value.pop("issuer_key_id")
        value.pop("tombstone_expires_at_utc")
        self.assertTrue(list(VALIDATOR.iter_errors(value)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
