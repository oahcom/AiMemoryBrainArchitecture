"""Executable artifact checks for the RecoveryJoin 1.0.2 JSON Schema.

Run from the repository root:
    python3 -m unittest discover -s 08-bmcp-protocol/tests/conformance/recovery_cutoff -p 'test_recovery_join*.py' -v

The unittest runner prints the collected test count and pass/fail summary.
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[3]
SCHEMA_PATH = ROOT / "schemas" / "bmcp.recovery-join-1.0.2.schema.json"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

for _defs_path in sorted((ROOT / "schemas").glob("bmcp.recovery-join-defs-*.schema.json")):
    _defs_doc = json.loads(_defs_path.read_text(encoding="utf-8"))
    SCHEMA.setdefault("$defs", {}).update(_defs_doc["$defs"])


def _localize_refs(value):
    if isinstance(value, list):
        return [_localize_refs(item) for item in value]
    if isinstance(value, dict):
        result = {key: _localize_refs(item) for key, item in value.items()}
        ref = result.get("$ref")
        if isinstance(ref, str) and ref.startswith("./bmcp.recovery-join-defs-"):
            result["$ref"] = "#/$defs/" + ref.split("#/$defs/", 1)[1]
        return result
    return value


SCHEMA = _localize_refs(SCHEMA)

# Resolve local modular $defs into an in-memory validation view for this test suite.
for _defs_path in sorted((ROOT / "schemas").glob("bmcp.recovery-join-1.0.2.defs-*.schema.json")):
    _defs_doc = json.loads(_defs_path.read_text(encoding="utf-8"))
    SCHEMA.setdefault("$defs", {}).update(_defs_doc["$defs"])

def _localize_refs(value):
    if isinstance(value, list):
        return [_localize_refs(item) for item in value]
    if isinstance(value, dict):
        result = {key: _localize_refs(item) for key, item in value.items()}
        ref = result.get("$ref")
        if isinstance(ref, str) and ref.startswith("./bmcp.recovery-join-1.0.2.defs-"):
            result["$ref"] = "#/$defs/" + ref.split("#/$defs/", 1)[1]
        return result
    return value

SCHEMA = _localize_refs(SCHEMA)
VALIDATOR = Draft202012Validator(SCHEMA)


def fragment_validator(name: str) -> Draft202012Validator:
    return Draft202012Validator({
        "$schema": SCHEMA["$schema"],
        "$defs": SCHEMA["$defs"],
        "$ref": f"#/$defs/{name}",
    })


class RecoveryJoinSchemaArtifactTests(unittest.TestCase):
    def test_01_schema_identity_and_index_are_consistent(self):
        Draft202012Validator.check_schema(SCHEMA)
        self.assertEqual(SCHEMA_PATH.name, "bmcp.recovery-join-1.0.2.schema.json")
        match = re.search(r"-(\d+\.\d+\.\d+)\.schema\.json$", SCHEMA_PATH.name)
        self.assertIsNotNone(match, "schema filename must end in a semantic version")
        filename_version = match.group(1)
        id_match = re.search(r"/(\d+\.\d+\.\d+)$", SCHEMA["$id"])
        self.assertIsNotNone(id_match, "$id must end in a semantic version")
        self.assertEqual(id_match.group(1), filename_version)
        self.assertEqual(SCHEMA["properties"]["schema_version"]["const"], filename_version)
        message_type = SCHEMA["properties"]["message_type"]["const"]
        self.assertEqual(message_type, "RECOVERY_JOIN_PROOF")

        index = (ROOT / "protocol-index.md").read_text(encoding="utf-8")
        row = next((line for line in index.splitlines() if len(line.split("|")) > 2 and line.split("|")[1].strip().startswith("`RECOVERY_JOIN_PROOF`")), None)
        self.assertIsNotNone(row, "protocol index must use the schema's exact message_type")
        self.assertIn("schemas/bmcp.recovery-join-1.0.2.schema.json", row)
        self.assertIn("tests/conformance/recovery_cutoff/test_recovery_join_schema_artifact.py", row)

    def test_02_modular_refs_and_fence_issuer_fields_are_complete(self):
        root_schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        sidecars = sorted((ROOT / "schemas").glob("bmcp.recovery-join-defs-*.schema.json"))
        self.assertEqual(len(sidecars), 4)
        for sidecar_path in sidecars:
            sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
            Draft202012Validator.check_schema(sidecar)
            self.assertTrue(sidecar.get("$defs"))
            for definition in sidecar["$defs"].values():
                for ref in self._refs(definition):
                    target_name, pointer = ref[2:].split("#", 1)
                    target_path = sidecar_path.parent / target_name
                    self.assertTrue(target_path.is_file(), ref)
                    target = json.loads(target_path.read_text(encoding="utf-8"))
                    definition_name = pointer.removeprefix("/$defs/")
                    self.assertIn(definition_name, target["$defs"], ref)
        proof = SCHEMA["$defs"]["forgetFenceCurrentnessProof"]
        self.assertTrue({"fence_state_version", "issuer_authority_id", "issuer_key_id"}.issubset(set(proof["required"])))
        self.assertEqual(SCHEMA["$defs"]["counter"]["pattern"], "^(0|[1-9][0-9]*)$")

    @staticmethod
    def _refs(value):
        found = []
        if isinstance(value, dict):
            if isinstance(value.get("$ref"), str) and value["$ref"].startswith("./"):
                found.append(value["$ref"])
            for child in value.values():
                found.extend(RecoveryJoinSchemaArtifactTests._refs(child))
        elif isinstance(value, list):
            for child in value:
                found.extend(RecoveryJoinSchemaArtifactTests._refs(child))
        return found

    def test_02_valid_full_message_fixture_is_accepted(self):
        instance = json.loads((FIXTURES / "valid_recovery_join_1_0_2.json").read_text(encoding="utf-8"))
        errors = list(VALIDATOR.iter_errors(instance))
        self.assertEqual(errors, [], "\n".join(error.message for error in errors))

    def test_03_complete_empty_highwaters_require_zero_count(self):
        fixture = json.loads((FIXTURES / "valid_recovery_join_1_0_2.json").read_text(encoding="utf-8"))

        for count_field, status_field, highwaters_field in (
            ("request_count", "request_enumeration_status", "request_highwaters"),
            ("admission_count", "admission_enumeration_status", "admission_highwaters"),
        ):
            instance = json.loads(json.dumps(fixture))
            snapshot = instance["owner_snapshots"]["I"]
            self.assertEqual(snapshot[status_field], "COMPLETE_EMPTY")
            self.assertEqual(snapshot[highwaters_field], {})
            snapshot[count_field] = 5

            errors = list(VALIDATOR.iter_errors(instance))
            self.assertTrue(
                any(list(error.path)[-1:] == [highwaters_field] for error in errors),
                f"{status_field}=COMPLETE_EMPTY with {count_field}=5 and empty {highwaters_field} must be rejected",
            )

    def test_04_invalid_forget_fence_generation_fixture_is_rejected(self):
        instance = json.loads((FIXTURES / "invalid_forget_fence_generation.json").read_text(encoding="utf-8"))
        self.assertTrue(list(fragment_validator("forgetFenceGeneration").iter_errors(instance)))

    def test_05_invalid_owner_snapshot_membership_proof_fixture_is_rejected(self):
        instance = json.loads((FIXTURES / "invalid_owner_snapshot_membership_proof.json").read_text(encoding="utf-8"))
        self.assertTrue(list(fragment_validator("ownerSnapshotMembershipProof").iter_errors(instance)))

    def test_06_invalid_complete_empty_proof_fixture_is_rejected(self):
        instance = json.loads((FIXTURES / "invalid_complete_empty_proof.json").read_text(encoding="utf-8"))
        self.assertTrue(list(fragment_validator("completeEmptyProof").iter_errors(instance)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
