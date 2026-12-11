"""Coverage, breaking-change, and 1.2.17 conformance tests for canonical_validator."""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve()
H_ROOT = ROOT.parents[3]
sys.path.insert(0, str(H_ROOT / "validators"))

from canonical_validator import (  # noqa: E402
    AuthorityChecks,
    SCHEMA_ARTIFACT_REVISION,
    check_breaking_changes,
    load_all_schemas,
    load_policy,
    validate_message,
    validate_raw_provider_outcome,
    verify_coverage,
)


class CanonicalValidatorCoverageTests(unittest.TestCase):
    def test_01_verify_coverage_covers_all_22_message_types_and_32_schemas(self):
        report = verify_coverage()
        self.assertEqual(report["policy_version"], "1.1.0")
        self.assertEqual(report["schema_files"], 32)
        self.assertEqual(report["message_types_covered"], 22)
        self.assertEqual(report["message_types_total"], 22)
        self.assertEqual(report["missing_from_disk"], [])
        self.assertEqual(report["extra_on_disk"], [])
        self.assertEqual(report["failures"], [])

    def test_02_active_1_2_17_schema_matches_policy_and_validates(self):
        self.assertEqual(SCHEMA_ARTIFACT_REVISION, "1.2.17")
        policy = load_policy()
        unified = next(f for f in policy["families"] if f["family"] == "bmcp.coc-jf10-unified")["artifacts"]
        entry = next(a for a in unified if a["version"] == "1.2.17")
        self.assertEqual(entry["lifecycle_state"], "ACTIVE")
        self.assertTrue(entry["frozen_at_utc"])
        self.assertEqual(len(entry["sha256"]), 64)

        schemas = load_all_schemas()
        self.assertIn("bmcp.coc-jf10-unified-1.2.17.schema.json", schemas)
        schema_1_2_17 = schemas["bmcp.coc-jf10-unified-1.2.17.schema.json"]
        self.assertTrue(schema_1_2_17["$id"].endswith("/1.2.17"))

    def test_03_breaking_change_detector_catches_wire_breaks(self):
        base = {
            "type": "object",
            "required": ["a", "b"],
            "properties": {
                "a": {"const": "v1"},
                "b": {"type": "string", "enum": ["X", "Y"]},
            },
        }
        self.assertEqual(check_breaking_changes(base, copy.deepcopy(base)), [])

        additive = copy.deepcopy(base)
        additive["properties"]["c"] = {"type": "string"}
        self.assertEqual(check_breaking_changes(base, additive), [])

        removed_req = copy.deepcopy(base)
        removed_req["required"] = ["a"]
        self.assertTrue(check_breaking_changes(base, removed_req))

        changed_const = copy.deepcopy(base)
        changed_const["properties"]["a"]["const"] = "v2"
        self.assertTrue(check_breaking_changes(base, changed_const))

        narrowed_enum = copy.deepcopy(base)
        narrowed_enum["properties"]["b"]["enum"] = ["X"]
        self.assertTrue(check_breaking_changes(base, narrowed_enum))

        removed_prop = copy.deepcopy(base)
        del removed_prop["properties"]["b"]
        self.assertTrue(check_breaking_changes(base, removed_prop))

    def test_04_validate_raw_provider_outcome_rejects_malformed_json(self):
        res = validate_raw_provider_outcome(
            b'{"a":1,"a":2}',
            b'{}',
            {"$id": "https://schemas.aimemorybrainarchitecture.invalid/bmcp.coc-jf10-unified/1.2.17"},
            {"$id": "urn:aimba:schema:c-submit-outcome:1.0.1"},
            AuthorityChecks(),
        )
        self.assertEqual(res["status"], "INVALID")
        self.assertTrue(any("DuplicateJSONKey" in e for e in res["errors"]))

    def test_05_validate_message_rejects_invalid_and_accepts_valid(self):
        schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object",
            "required": ["message_type"],
            "properties": {"message_type": {"const": "PING"}},
            "additionalProperties": False,
        }
        self.assertEqual(validate_message({"message_type": "PING"}, schema)["status"], "VALID")
        self.assertEqual(validate_message({"message_type": "PONG"}, schema)["status"], "INVALID")


if __name__ == "__main__":
    unittest.main(verbosity=2)
