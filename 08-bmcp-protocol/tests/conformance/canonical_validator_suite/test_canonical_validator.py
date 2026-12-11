"""Conformance and regression tests for BMCP Canonical Validator (Issue #3323)."""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

PROTOCOL_DIR = Path(__file__).resolve().parents[3]
VALIDATORS_DIR = PROTOCOL_DIR / "validators"
if str(VALIDATORS_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATORS_DIR))

import canonical_validator as cv  # noqa: E402
import provider_outcome_validator as pov14  # noqa: E402
import provider_outcome_validator_1_2_15 as pov15  # noqa: E402


class CanonicalValidatorCoverageTests(unittest.TestCase):
    def test_verify_coverage_passes_for_all_22_message_types(self) -> None:
        report = cv.verify_coverage()
        self.assertEqual(report["discovered"], 22)
        self.assertEqual(report["covered"], 22)
        self.assertEqual(report["errors"], [])

    def test_cli_verify_coverage_exits_zero(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cv.main(["--verify-coverage"])
        self.assertEqual(code, 0, buf.getvalue())
        self.assertIn("covered=22/22", buf.getvalue())
        self.assertIn("PASS", buf.getvalue())

    def test_unknown_message_type_rejected_fail_closed(self) -> None:
        validator = cv.CanonicalValidator()
        res = validator.validate_message({"message_type": "NON_EXISTENT_BMCP_MSG"})
        self.assertEqual(res["status"], "INVALID")
        self.assertTrue(any("unregistered message_type" in e for e in res["errors"]))

    def test_duplicate_json_key_rejected_fail_closed(self) -> None:
        validator = cv.CanonicalValidator()
        res = validator.validate_raw_message(b'{"message_type":"A","message_type":"B"}')
        self.assertEqual(res["status"], "INVALID")
        self.assertTrue(any("DuplicateJSONKey" in e for e in res["errors"]))

    def test_tampered_frozen_1_2_17_schema_fails_closed_on_sha256(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            policy_copy = tmp_dir / "version-release-policy.yaml"
            schemas_copy = tmp_dir / "schemas"
            schemas_copy.mkdir()
            policy_copy.write_bytes(cv.POLICY_PATH.read_bytes())
            for sf in cv.SCHEMAS_DIR.glob("*.schema.json"):
                (schemas_copy / sf.name).write_bytes(sf.read_bytes())

            # Flip 1 byte on the frozen 1.2.17 schema.
            frozen = schemas_copy / "bmcp.coc-jf10-unified-1.2.17.schema.json"
            frozen.write_bytes(frozen.read_bytes() + b" ")

            validator = cv.CanonicalValidator(
                policy_path=policy_copy, schemas_dir=schemas_copy
            )
            sample_path = sorted((cv.UNIFIED_1_2_17_FIXTURES_DIR / "valid").glob("*.json"))[0]
            sample = json.loads(sample_path.read_text(encoding="utf-8"))
            res = validator.validate_message(sample)
            self.assertEqual(res["status"], "INVALID")
            self.assertTrue(
                any("FROZEN_ARTIFACT_SHA256_MISMATCH" in e for e in res["errors"]),
                res["errors"],
            )


class ProviderOutcomeShimUnificationTests(unittest.TestCase):
    def test_legacy_shims_delegate_to_canonical_validator(self) -> None:
        self.assertIs(pov14.AuthorityChecks, cv.AuthorityChecks)
        self.assertIs(pov15.AuthorityChecks, cv.AuthorityChecks)
        self.assertIs(pov14.WIRE_TO_C, cv.WIRE_TO_C)
        self.assertIs(pov15.WIRE_TO_C, cv.WIRE_TO_C)
        self.assertEqual(pov14.SCHEMA_ARTIFACT_REVISION, "1.2.14")
        self.assertEqual(pov15.SCHEMA_ARTIFACT_REVISION, "1.2.15")

    def test_legacy_shims_eliminated_copy_fork_line_count(self) -> None:
        lines_14 = len((VALIDATORS_DIR / "provider_outcome_validator.py").read_text().splitlines())
        lines_15 = len((VALIDATORS_DIR / "provider_outcome_validator_1_2_15.py").read_text().splitlines())
        self.assertLess(lines_14, 120)
        self.assertLess(lines_15, 120)


class BreakingChangeDetectionTests(unittest.TestCase):
    def test_detects_required_removed_enum_narrowed_and_type_changed(self) -> None:
        old_schema = {
            "type": "object",
            "required": ["a", "b"],
            "properties": {
                "a": {"type": "string", "enum": ["X", "Y"]},
                "b": {"type": "integer"},
                "c": {"const": "v1"},
            },
        }
        new_schema = {
            "type": "object",
            "required": ["a"],
            "properties": {
                "a": {"type": "string", "enum": ["X"]},
                "b": {"type": "string"},
                "c": {"const": "v2"},
            },
        }
        changes = cv.detect_breaking_changes(old_schema, new_schema)
        rules = {c.rule for c in changes}
        self.assertIn("REQUIRED_FIELD_REMOVED", rules)
        self.assertIn("ENUM_VALUE_REMOVED", rules)
        self.assertIn("WIRE_TYPE_CHANGED", rules)
        self.assertIn("CONST_VALUE_CHANGED", rules)

    def test_detects_removed_oneof_message_type(self) -> None:
        old_schema = {
            "oneOf": [
                {"properties": {"message_type": {"const": "MSG_A"}}},
                {"properties": {"message_type": {"const": "MSG_B"}}},
            ]
        }
        new_schema = {
            "oneOf": [
                {"properties": {"message_type": {"const": "MSG_A"}}},
            ]
        }
        changes = cv.detect_breaking_changes(old_schema, new_schema)
        self.assertEqual([c.rule for c in changes], ["MESSAGE_TYPE_REMOVED"])

    def test_additive_compatible_change_has_zero_breaking_changes(self) -> None:
        old_schema = {
            "type": "object",
            "required": ["a"],
            "properties": {"a": {"type": "string", "enum": ["X"]}},
        }
        new_schema = {
            "type": "object",
            "required": ["a"],
            "properties": {
                "a": {"type": "string", "enum": ["X", "Y"]},
                "b": {"type": "string"},
            },
        }
        self.assertEqual(cv.detect_breaking_changes(old_schema, new_schema), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
