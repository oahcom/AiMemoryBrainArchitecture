"""Conformance tests for the unified BMCP Canonical Validator (Issue #3323 / PG1-01)."""
from __future__ import annotations

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REPO_ROOT = ROOT.parent
VALIDATORS_DIR = ROOT / "validators"
if str(VALIDATORS_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATORS_DIR))

import canonical_validator as cv  # noqa: E402
import provider_outcome_validator as pov14  # noqa: E402
import provider_outcome_validator_1_2_15 as pov15  # noqa: E402


class CanonicalValidatorTests(unittest.TestCase):
    def test_verify_coverage_all_22_message_types_pass(self) -> None:
        result = cv.verify_coverage(repo_root=REPO_ROOT)
        self.assertEqual(result["errors"], [], msg=result["errors"])
        self.assertEqual(result["total_message_types"], 22)
        self.assertEqual(result["covered_message_types"], 22)

    def test_cli_verify_coverage_exits_zero(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cv.main(["--root", str(REPO_ROOT), "--verify-coverage"])
        self.assertEqual(code, 0, msg=buf.getvalue())
        self.assertIn("covered_message_types=22/22", buf.getvalue())
        self.assertIn("PASS", buf.getvalue())

    def test_frozen_1_2_17_schema_tamper_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            proto = tmp_root / "08-bmcp-protocol"
            schemas = proto / "schemas"
            schemas.mkdir(parents=True)
            shutil.copy2(
                REPO_ROOT / "08-bmcp-protocol" / "version-release-policy.yaml",
                proto / "version-release-policy.yaml",
            )
            target = "bmcp.coc-jf10-unified-1.2.17.schema.json"
            src = REPO_ROOT / "08-bmcp-protocol" / "schemas" / target
            (schemas / target).write_bytes(src.read_bytes() + b" ")
            res = cv.validate_bmcp_message({"message_type": "COC_RECOVERY_CUTOFF_BATCH"}, target, repo_root=tmp_root)
            self.assertEqual(res["status"], "INVALID")
            self.assertTrue(
                any("FROZEN_ARTIFACT_SHA256_MISMATCH" in err for err in res["errors"]),
                msg=res["errors"],
            )

    def test_breaking_change_detector_catches_required_enum_and_type_breaks(self) -> None:
        old_schema = {
            "type": "object",
            "required": ["id", "status", "count"],
            "properties": {
                "id": {"type": "string"},
                "status": {"type": "string", "enum": ["OPEN", "CLOSED"]},
                "count": {"type": "integer"},
                "kind": {"const": "V1"},
            },
        }
        # Additive non-breaking evolution passes cleanly
        additive_schema = {
            "type": "object",
            "required": ["id", "status", "count"],
            "properties": {
                "id": {"type": "string"},
                "status": {"type": "string", "enum": ["OPEN", "CLOSED", "PENDING"]},
                "count": {"type": "integer"},
                "kind": {"const": "V1"},
                "optional_note": {"type": "string"},
            },
        }
        self.assertEqual(cv.detect_breaking_changes(old_schema, additive_schema), [])

        # Breaking evolution: drops required field, narrows enum, changes wire type and const
        breaking_schema = {
            "type": "object",
            "required": ["id", "status"],
            "properties": {
                "id": {"type": "string"},
                "status": {"type": "string", "enum": ["OPEN"]},
                "count": {"type": "string"},
                "kind": {"const": "V2"},
            },
        }
        findings = cv.detect_breaking_changes(old_schema, breaking_schema)
        rules = {f["rule"] for f in findings}
        self.assertIn("REQUIRED_FIELD_REMOVED", rules)
        self.assertIn("ENUM_VALUE_REMOVED", rules)
        self.assertIn("WIRE_TYPE_CHANGED", rules)
        self.assertIn("CONST_VALUE_CHANGED", rules)

    def test_provider_outcome_shims_delegate_to_canonical_validator(self) -> None:
        self.assertEqual(pov14.SCHEMA_ARTIFACT_REVISION, "1.2.14")
        self.assertEqual(pov15.SCHEMA_ARTIFACT_REVISION, "1.2.15")
        self.assertIs(pov14.AuthorityChecks, cv.AuthorityChecks)
        self.assertIs(pov15.AuthorityChecks, cv.AuthorityChecks)
        self.assertIs(pov14.WIRE_TO_C, cv.WIRE_TO_C)
        self.assertIs(pov15.WIRE_TO_C, cv.WIRE_TO_C)


if __name__ == "__main__":
    unittest.main()
