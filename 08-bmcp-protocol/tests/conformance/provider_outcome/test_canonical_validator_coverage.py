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
    validate_provider_outcome,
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

        null_const_old = {"type": ["null", "string"], "const": None}
        self.assertEqual(check_breaking_changes(null_const_old, copy.deepcopy(null_const_old)), [])
        self.assertTrue(check_breaking_changes(null_const_old, {}))
        self.assertTrue(check_breaking_changes(null_const_old, {"type": ["null", "string"]}))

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

    def test_06_breaking_change_detector_recurses_defs_oneof_items_additional_and_added_required(self):
        schemas = load_all_schemas()
        base = schemas["bmcp.coc-jf10-unified-1.2.17.schema.json"]
        self.assertEqual(check_breaking_changes(base, copy.deepcopy(base)), [])

        del_oneof = copy.deepcopy(base)
        del del_oneof["oneOf"][0]
        oneof_breaks = check_breaking_changes(base, del_oneof)
        self.assertGreater(len(oneof_breaks), 0)

        del_def = copy.deepcopy(base)
        del del_def["$defs"]["commonEnvelope"]
        def_breaks = check_breaking_changes(base, del_def)
        self.assertGreater(len(def_breaks), 0)

        add_req = copy.deepcopy(base)
        add_req["$defs"]["commonEnvelope"]["required"].append("new_mandatory_wire_field")
        req_breaks = check_breaking_changes(base, add_req)
        self.assertGreater(len(req_breaks), 0)

        tighten_ap = {
            "type": "object",
            "properties": {"items_list": {"type": "array", "items": {"type": "string"}}},
            "additionalProperties": True,
        }
        tightened = copy.deepcopy(tighten_ap)
        tightened["additionalProperties"] = False
        self.assertGreater(len(check_breaking_changes(tighten_ap, tightened)), 0)

        mutated_items = copy.deepcopy(tighten_ap)
        mutated_items["properties"]["items_list"]["items"]["type"] = "integer"
        self.assertGreater(len(check_breaking_changes(tighten_ap, mutated_items)), 0)

    def test_07_authority_callback_exception_propagates_instead_of_silent_unknown(self):
        fixture_dir = ROOT.parent / "fixtures"
        fixture = json.loads(
            (fixture_dir / "h-full-provider-outcome-positive-1.0.1.json").read_text(encoding="utf-8")
        )
        envelope_schema = json.loads(
            (H_ROOT / "schemas" / "bmcp.coc-jf10-unified-1.2.14.schema.json").read_text(encoding="utf-8")
        )
        c_object_schema = json.loads(
            (fixture_dir / "c-submit-outcome-1.0.1.schema.json").read_text(encoding="utf-8")
        )

        def boom(_record):
            raise RuntimeError("authority verifier crashed")

        checks = AuthorityChecks(verify_profile_registration=boom)
        with self.assertRaisesRegex(RuntimeError, "authority verifier crashed"):
            validate_provider_outcome(
                fixture["envelope"],
                fixture["c_submit_outcome"],
                envelope_schema,
                c_object_schema,
                checks,
            )


    def test_08_breaking_change_detector_catches_newly_added_narrowing_constraints(self):
        # Adding const where previously unconstrained
        b1 = check_breaking_changes({"type": "string"}, {"type": "string", "const": "fixed"})
        self.assertTrue(any("added const constraint" in m for m in b1), b1)
        # Adding enum where previously unconstrained
        b2 = check_breaking_changes({"type": "string"}, {"type": "string", "enum": ["a", "b"]})
        self.assertTrue(any("added enum constraint" in m for m in b2), b2)
        # Adding type where previously unconstrained
        b3 = check_breaking_changes({}, {"type": "string"})
        self.assertTrue(any("added type constraint" in m for m in b3), b3)

    def test_09_verify_coverage_checks_registered_supersession_pairs(self):
        res = verify_coverage()
        self.assertEqual(res["failures"], [])
        self.assertIn("supersession_pairs_checked", res)
        self.assertEqual(res["supersession_pairs_checked"], 0)


    def test_10_verify_coverage_fails_closed_on_breaking_supersession_pair(self):
        from unittest import mock
        import canonical_validator as cv
        real_load_policy = cv.load_policy
        def patched_policy(*args, **kwargs):
            pol = copy.deepcopy(real_load_policy(*args, **kwargs))
            fam = pol["families"][0]
            arts = fam["artifacts"]
            pol["supersession_records"] = [{
                "artifact": f"{fam['family']}-{arts[0]['version']}",
                "successor": f"{fam['family']}-{arts[-1]['version']}",
            }]
            return pol
        real_check = cv.check_breaking_changes
        def force_break(old_s, new_s, path="$"):
            return ["$: synthetic breaking change"] if path == "$" and old_s is not new_s else real_check(old_s, new_s, path=path)
        with mock.patch.object(cv, "load_policy", side_effect=patched_policy), mock.patch.object(cv, "check_breaking_changes", side_effect=force_break):
            res = cv.verify_coverage()
        self.assertEqual(res["supersession_pairs_checked"], 1)
        self.assertTrue(any("has breaking changes" in f for f in res["failures"]), res["failures"])


    def test_11_breaking_change_detector_catches_added_property_on_closed_object(self):
        closed_base = {
            "type": "object",
            "required": ["a"],
            "properties": {"a": {"type": "string"}},
            "additionalProperties": False,
        }
        added_prop = copy.deepcopy(closed_base)
        added_prop["properties"]["b"] = {"type": "integer"}
        breaks = check_breaking_changes(closed_base, added_prop)
        self.assertTrue(
            any("added property under closed object" in b and "$.properties.b" in b for b in breaks),
            breaks,
        )

    def test_12_verify_coverage_real_unmocked_breaking_supersession_pair_and_malformed_record(self):
        from unittest import mock
        import canonical_validator as cv

        real_load_policy = cv.load_policy
        real_load_schemas = cv.load_all_schemas

        def patched_policy_closed_break(*args, **kwargs):
            pol = copy.deepcopy(real_load_policy(*args, **kwargs))
            pol["families"][0]["artifacts"].extend([
                {"id": "synthetic-closed-1.0.0", "version": "1.0.0", "filename": "synthetic-closed-1.0.0.schema.json"},
                {"id": "synthetic-closed-1.0.1", "version": "1.0.1", "filename": "synthetic-closed-1.0.1.schema.json"},
            ])
            pol["supersession_records"] = [
                {"artifact": "synthetic-closed-1.0.0", "successor": "synthetic-closed-1.0.1"},
                "malformed-non-dict-record",
            ]
            return pol

        def patched_schemas(*args, **kwargs):
            sc = dict(real_load_schemas(*args, **kwargs))
            sc["synthetic-closed-1.0.0.schema.json"] = {
                "type": "object",
                "required": ["id"],
                "properties": {"id": {"type": "string"}},
                "additionalProperties": False,
            }
            sc["synthetic-closed-1.0.1.schema.json"] = {
                "type": "object",
                "required": ["id"],
                "properties": {"id": {"type": "string"}, "extra": {"type": "string"}},
                "additionalProperties": False,
            }
            return sc

        # Do NOT mock check_breaking_changes: exercise real breaking-change detection end-to-end.
        with mock.patch.object(cv, "load_policy", side_effect=patched_policy_closed_break), mock.patch.object(
            cv, "load_all_schemas", side_effect=patched_schemas
        ):
            res = cv.verify_coverage()

        self.assertEqual(res["supersession_pairs_checked"], 1)
        self.assertTrue(
            any(
                "synthetic-closed-1.0.0 -> synthetic-closed-1.0.1 has breaking changes" in f
                and "added property under closed object" in f
                for f in res["failures"]
            ),
            res["failures"],
        )
        self.assertTrue(
            any("supersession_records[1]: malformed non-dict entry" in f for f in res["failures"]),
            res["failures"],
        )

    def test_13_breaking_change_detector_numeric_bounds_tightening_and_relaxation(self):
        # Adding bounds where previously unconstrained is breaking
        self.assertTrue(check_breaking_changes({"type": "integer"}, {"type": "integer", "minimum": 0}))
        self.assertTrue(check_breaking_changes({"type": "integer"}, {"type": "integer", "exclusiveMinimum": 0}))
        self.assertTrue(check_breaking_changes({"type": "integer"}, {"type": "integer", "maximum": 100}))
        self.assertTrue(check_breaking_changes({"type": "integer"}, {"type": "integer", "exclusiveMaximum": 100}))

        # Tightening numeric lower/upper bounds is breaking
        self.assertTrue(check_breaking_changes({"minimum": 5}, {"minimum": 6}))
        self.assertTrue(check_breaking_changes({"exclusiveMinimum": 5}, {"exclusiveMinimum": 6}))
        self.assertTrue(check_breaking_changes({"minimum": 5}, {"exclusiveMinimum": 5}))
        self.assertTrue(check_breaking_changes({"maximum": 10}, {"maximum": 9}))
        self.assertTrue(check_breaking_changes({"exclusiveMaximum": 10}, {"exclusiveMaximum": 9}))
        self.assertTrue(check_breaking_changes({"maximum": 10}, {"exclusiveMaximum": 10}))

        # Relaxing or removing numeric bounds is non-breaking
        self.assertEqual(check_breaking_changes({"minimum": 5}, {"minimum": 4}), [])
        self.assertEqual(check_breaking_changes({"exclusiveMinimum": 5}, {"minimum": 5}), [])
        self.assertEqual(check_breaking_changes({"minimum": 5}, {"exclusiveMinimum": 4}), [])
        self.assertEqual(check_breaking_changes({"minimum": 5}, {}), [])
        self.assertEqual(check_breaking_changes({"maximum": 10}, {"maximum": 11}), [])
        self.assertEqual(check_breaking_changes({"exclusiveMaximum": 10}, {"maximum": 10}), [])
        self.assertEqual(check_breaking_changes({"maximum": 10}, {"exclusiveMaximum": 11}), [])
        self.assertEqual(check_breaking_changes({"maximum": 10}, {}), [])

        # Malformed numeric bounds fail closed
        self.assertTrue(check_breaking_changes({"minimum": 5}, {"minimum": True}))
        self.assertTrue(check_breaking_changes({"maximum": 10}, {"maximum": "10"}))

    def test_14_breaking_change_detector_length_items_and_pattern_tightening(self):
        # minLength / maxLength tightening and relaxation
        self.assertTrue(check_breaking_changes({"type": "string"}, {"type": "string", "minLength": 1}))
        self.assertEqual(check_breaking_changes({"type": "string"}, {"type": "string", "minLength": 0}), [])
        self.assertTrue(check_breaking_changes({"minLength": 2}, {"minLength": 3}))
        self.assertEqual(check_breaking_changes({"minLength": 2}, {"minLength": 1}), [])
        self.assertEqual(check_breaking_changes({"minLength": 2}, {}), [])

        self.assertTrue(check_breaking_changes({"type": "string"}, {"type": "string", "maxLength": 16}))
        self.assertTrue(check_breaking_changes({"maxLength": 16}, {"maxLength": 8}))
        self.assertEqual(check_breaking_changes({"maxLength": 16}, {"maxLength": 32}), [])
        self.assertEqual(check_breaking_changes({"maxLength": 16}, {}), [])

        # minItems / maxItems tightening and relaxation
        self.assertTrue(check_breaking_changes({"type": "array"}, {"type": "array", "minItems": 1}))
        self.assertEqual(check_breaking_changes({"type": "array"}, {"type": "array", "minItems": 0}), [])
        self.assertTrue(check_breaking_changes({"minItems": 2}, {"minItems": 4}))
        self.assertEqual(check_breaking_changes({"minItems": 2}, {"minItems": 1}), [])
        self.assertEqual(check_breaking_changes({"minItems": 2}, {}), [])

        self.assertTrue(check_breaking_changes({"type": "array"}, {"type": "array", "maxItems": 5}))
        self.assertTrue(check_breaking_changes({"maxItems": 5}, {"maxItems": 3}))
        self.assertEqual(check_breaking_changes({"maxItems": 5}, {"maxItems": 10}), [])
        self.assertEqual(check_breaking_changes({"maxItems": 5}, {}), [])

        # pattern: added or changed fails closed; identical or removed is non-breaking
        self.assertTrue(check_breaking_changes({"type": "string"}, {"type": "string", "pattern": "^[a-z]+$"}))
        self.assertTrue(check_breaking_changes({"pattern": "^[a-z]+$"}, {"pattern": "^[a-z0-9]+$"}))
        self.assertEqual(check_breaking_changes({"pattern": "^[a-z]+$"}, {"pattern": "^[a-z]+$"}), [])
        self.assertEqual(check_breaking_changes({"pattern": "^[a-z]+$"}, {}), [])

        # Malformed length/items/pattern constraints fail closed
        self.assertTrue(check_breaking_changes({"minLength": 1}, {"minLength": -1}))
        self.assertTrue(check_breaking_changes({"maxItems": 5}, {"maxItems": False}))
        self.assertTrue(check_breaking_changes({"pattern": "^a$"}, {"pattern": 123}))

        # Nested property constraint tightening is detected with full path
        nested_old = {
            "type": "object",
            "properties": {"tags": {"type": "array", "maxItems": 10, "items": {"type": "string", "pattern": "^[a-z]+$"}}},
        }
        nested_new = copy.deepcopy(nested_old)
        nested_new["properties"]["tags"]["maxItems"] = 5
        nested_new["properties"]["tags"]["items"]["pattern"] = "^[a-z]{3}$"
        nested_breaks = check_breaking_changes(nested_old, nested_new)
        self.assertTrue(any("$.properties.tags: maxItems tightened" in b for b in nested_breaks), nested_breaks)
        self.assertTrue(any("$.properties.tags.items: pattern changed" in b for b in nested_breaks), nested_breaks)

    def test_check_breaking_changes_detects_draft2020_12_constraint_keywords(self) -> None:
        # propertyNames: added, tightened to false, or recursive pattern tightening
        self.assertTrue(
            check_breaking_changes(
                {"type": "object"},
                {"type": "object", "propertyNames": {"pattern": "^[a-z_]+$"}},
            )
        )
        self.assertTrue(
            check_breaking_changes(
                {"type": "object", "propertyNames": {"minLength": 1, "maxLength": 32}},
                {"type": "object", "propertyNames": {"minLength": 3, "maxLength": 32}},
            )
        )
        self.assertEqual(
            check_breaking_changes(
                {"type": "object", "propertyNames": {"minLength": 2}},
                {"type": "object", "propertyNames": {"minLength": 1}},
            ),
            [],
        )

        # patternProperties: added pattern or tightened nested schema
        self.assertTrue(
            check_breaking_changes(
                {"type": "object"},
                {"type": "object", "patternProperties": {"^x-": {"type": "string"}}},
            )
        )
        self.assertTrue(
            check_breaking_changes(
                {"type": "object", "patternProperties": {"^x-": {"type": "string", "maxLength": 10}}},
                {"type": "object", "patternProperties": {"^x-": {"type": "string", "maxLength": 5}}},
            )
        )

        # dependentSchemas & dependentRequired
        self.assertTrue(
            check_breaking_changes(
                {"type": "object"},
                {"type": "object", "dependentSchemas": {"a": {"required": ["b"]}}},
            )
        )
        self.assertTrue(
            check_breaking_changes(
                {"type": "object", "dependentRequired": {"a": ["b"]}},
                {"type": "object", "dependentRequired": {"a": ["b", "c"]}},
            )
        )
        self.assertEqual(
            check_breaking_changes(
                {"type": "object", "dependentRequired": {"a": ["b", "c"]}},
                {"type": "object", "dependentRequired": {"a": ["b"]}},
            ),
            [],
        )

        # prefixItems: added tuple position or tightened inner schema
        self.assertTrue(
            check_breaking_changes(
                {"type": "array"},
                {"type": "array", "prefixItems": [{"type": "string"}]},
            )
        )
        self.assertTrue(
            check_breaking_changes(
                {"type": "array", "prefixItems": [{"type": "string", "minLength": 1}]},
                {"type": "array", "prefixItems": [{"type": "string", "minLength": 4}]},
            )
        )

        # contains + minContains / maxContains
        self.assertTrue(
            check_breaking_changes(
                {"type": "array"},
                {"type": "array", "contains": {"type": "integer"}},
            )
        )
        self.assertTrue(
            check_breaking_changes(
                {"type": "array", "contains": {"type": "integer"}, "minContains": 1},
                {"type": "array", "contains": {"type": "integer"}, "minContains": 2},
            )
        )

        # not & if/then/else (fail-closed)
        self.assertTrue(check_breaking_changes({"type": "object"}, {"type": "object", "not": {"required": ["x"]}}))
        self.assertTrue(
            check_breaking_changes(
                {"type": "object", "not": {"const": "a"}},
                {"type": "object", "not": {"enum": ["a", "b"]}},
            )
        )
        self.assertTrue(
            check_breaking_changes(
                {"type": "object"},
                {"type": "object", "if": {"required": ["a"]}, "then": {"required": ["b"]}},
            )
        )
        self.assertTrue(
            check_breaking_changes(
                {"type": "object", "if": {"required": ["a"]}, "then": {"properties": {"b": {"minLength": 1}}}},
                {"type": "object", "if": {"required": ["a"]}, "then": {"properties": {"b": {"minLength": 5}}}},
            )
        )
        self.assertTrue(
            check_breaking_changes(
                {"type": "object", "if": {"required": ["a"]}, "else": {"required": ["c"]}},
                {"type": "object", "if": {"required": ["a"]}, "else": {"required": ["c", "d"]}},
            )
        )

        # unevaluatedProperties: tightened to false or schema added/tightened
        self.assertTrue(
            check_breaking_changes(
                {"type": "object"},
                {"type": "object", "unevaluatedProperties": False},
            )
        )
        self.assertTrue(
            check_breaking_changes(
                {"type": "object", "unevaluatedProperties": {"type": "string", "maxLength": 10}},
                {"type": "object", "unevaluatedProperties": {"type": "string", "maxLength": 4}},
            )
        )
        self.assertEqual(
            check_breaking_changes(
                {"type": "object", "unevaluatedProperties": False},
                {"type": "object", "unevaluatedProperties": True},
            ),
            [],
        )

        # minProperties / maxProperties / uniqueItems / multipleOf / boolean property schemas
        self.assertTrue(check_breaking_changes({"type": "object"}, {"type": "object", "minProperties": 2}))
        self.assertTrue(check_breaking_changes({"type": "object", "maxProperties": 5}, {"type": "object", "maxProperties": 2}))
        self.assertTrue(check_breaking_changes({"type": "array"}, {"type": "array", "uniqueItems": True}))
        self.assertTrue(check_breaking_changes({"type": "number"}, {"type": "number", "multipleOf": 2}))
        self.assertTrue(
            check_breaking_changes(
                {"type": "object", "properties": {"x": {"type": "string"}}},
                {"type": "object", "properties": {"x": False}},
            )
        )
        self.assertTrue(
            check_breaking_changes(
                {"type": "object", "properties": {"x": True}},
                {"type": "object", "properties": {"x": {"type": "string"}}},
            )
        )

    def test_16_breaking_change_detector_catches_default_open_additional_properties_and_items_narrowing(self):
        # Default-open additionalProperties (omitted / true) narrowed to schema dict or malformed
        self.assertTrue(
            check_breaking_changes(
                {"type": "object"},
                {"type": "object", "additionalProperties": {"type": "string"}},
            )
        )
        self.assertTrue(
            check_breaking_changes(
                {"type": "object", "additionalProperties": True},
                {"type": "object", "additionalProperties": {"type": "integer"}},
            )
        )
        self.assertEqual(
            check_breaking_changes(
                {"type": "object", "additionalProperties": {"type": "string"}},
                {"type": "object", "additionalProperties": True},
            ),
            [],
        )

        # Default-open array items (omitted / true) narrowed to schema dict or false
        self.assertTrue(
            check_breaking_changes(
                {"type": "array"},
                {"type": "array", "items": {"type": "string"}},
            )
        )
        self.assertTrue(
            check_breaking_changes(
                {"type": "array"},
                {"type": "array", "items": False},
            )
        )
        self.assertTrue(
            check_breaking_changes(
                {"type": "array", "items": True},
                {"type": "array", "items": {"type": "integer"}},
            )
        )
        self.assertEqual(
            check_breaking_changes(
                {"type": "array"},
                {"type": "array", "items": True},
            ),
            [],
        )


    def test_17_prefix_items_contraction_explicit_null_contains_and_strict_schema_json(self) -> None:
        """Regression tests for R1 findings: prefixItems contraction, explicit null, maxContains w/o contains, duplicate keys."""
        # P1-01: prefixItems contraction with restrictive items: false MUST be breaking
        old_tuple = {"type": "array", "prefixItems": [{"type": "string"}], "items": False}
        new_tuple = {"type": "array", "prefixItems": [], "items": False}
        breaks_pi_false = check_breaking_changes(old_tuple, new_tuple)
        self.assertTrue(breaks_pi_false, "prefixItems contraction with items:false must be breaking")

        # prefixItems contraction with restrictive items schema (incompatible type) MUST be breaking
        old_tuple_s = {"type": "array", "prefixItems": [{"type": "string"}], "items": {"type": "integer"}}
        new_tuple_s = {"type": "array", "prefixItems": [], "items": {"type": "integer"}}
        breaks_pi_schema = check_breaking_changes(old_tuple_s, new_tuple_s)
        self.assertTrue(breaks_pi_schema, "prefixItems contraction falling under incompatible items schema must be breaking")

        # prefixItems contraction with open items (absent or True) is widening -> non-breaking
        old_open_tuple = {"type": "array", "prefixItems": [{"type": "string"}]}
        new_open_tuple = {"type": "array", "prefixItems": []}
        self.assertEqual(check_breaking_changes(old_open_tuple, new_open_tuple), [])

        # P2-01: Explicit JSON null subschemas MUST fail-closed as malformed
        breaks_null_pn = check_breaking_changes(
            {"type": "object"},
            {"type": "object", "propertyNames": None},
        )
        self.assertTrue(breaks_null_pn, "explicit null propertyNames must fail-closed")

        breaks_null_c = check_breaking_changes(
            {"type": "array"},
            {"type": "array", "contains": None},
        )
        self.assertTrue(breaks_null_c, "explicit null contains must fail-closed")

        # P2-02: maxContains without `contains` is a Draft 2020-12 no-op -> non-breaking
        self.assertEqual(
            check_breaking_changes({"type": "array"}, {"type": "array", "maxContains": 0}),
            [],
        )
        # But maxContains WITH `contains` IS breaking
        self.assertTrue(
            check_breaking_changes(
                {"type": "array", "contains": {"type": "string"}},
                {"type": "array", "contains": {"type": "string"}, "maxContains": 1},
            )
        )

        # P2-03: load_all_schemas MUST reject duplicate JSON keys
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            bad_schema = Path(td) / "dup.schema.json"
            bad_schema.write_text(
                '{"type": "object", "additionalProperties": false, "additionalProperties": true}',
                encoding="utf-8",
            )
            import canonical_validator as _cv
            with self.assertRaises(_cv.DuplicateJSONKey):
                _cv.load_all_schemas(Path(td))


    def test_18_all_22_message_types_field_level_negative_vectors(self) -> None:
        """Every registered message type must reject missing required fields, wrong field types, and invalid message_type."""
        import canonical_validator as _cv
        schemas = _cv.load_all_schemas()
        mt_map = _cv.discover_message_type_map(schemas)
        self.assertEqual(len(mt_map), 22)
        historical_pins = {"OWNER_ADMISSION_SNAPSHOT_ATTESTATION": "bmcp.recovery-cutoff-1.0.0.schema.json"}
        for mt, filenames in sorted(mt_map.items()):
            chosen = next(f for f in filenames if "1.2.17" in f) if any("1.2.17" in f for f in filenames) else historical_pins.get(mt, filenames[-1])
            schema = schemas[chosen]
            pos = _cv._synthesize_value(schema, schema, target_message_type=mt)
            self.assertEqual(_cv.validate_message(pos, schema)["status"], "VALID", f"{mt} positive failed")
            missing_rejected = 0
            type_rejected = 0
            for fk, fv in pos.items():
                if fk == "message_type":
                    continue
                m_del = {k: v for k, v in pos.items() if k != fk}
                if _cv.validate_message(m_del, schema)["status"] == "INVALID":
                    missing_rejected += 1
                m_type = dict(pos)
                m_type[fk] = 999999 if (not isinstance(fv, (int, float)) or isinstance(fv, bool)) else {"__bad__": 1}
                if _cv.validate_message(m_type, schema)["status"] == "INVALID":
                    type_rejected += 1
                if missing_rejected >= 1 and type_rejected >= 1:
                    break
            self.assertGreaterEqual(missing_rejected, 1, f"{mt} ({chosen}) rejected 0 missing-field mutations")
            self.assertGreaterEqual(type_rejected, 1, f"{mt} ({chosen}) rejected 0 wrong-type mutations")

    def test_19_added_ref_and_boolean_combinator_breaking_detection(self) -> None:
        """Breaking-change detector catches newly added $ref and boolean subschemas in oneOf/anyOf/allOf."""
        import canonical_validator as _cv

        b_ref = _cv.check_breaking_changes(
            {"type": "string"},
            {"type": "string", "$ref": "#/$defs/nonEmpty", "$defs": {"nonEmpty": {"minLength": 1}}},
        )
        self.assertTrue(any("$ref" in b for b in b_ref), f"missed added $ref: {b_ref}")

        for comb in ("anyOf", "oneOf", "allOf"):
            self.assertTrue(_cv.check_breaking_changes({comb: [True]}, {comb: [False]}), f"missed {comb} True->False")
            self.assertTrue(_cv.check_breaking_changes({comb: [{"type": "string"}]}, {comb: [False]}), f"missed {comb} dict->False")
            self.assertTrue(_cv.check_breaking_changes({comb: [True]}, {comb: [{"type": "string"}]}), f"missed {comb} True->dict")

        self.assertTrue(
            _cv.check_breaking_changes(
                {"oneOf": [False, {"type": "string"}]},
                {"oneOf": [True, {"type": "string"}]},
            )
        )
        self.assertTrue(
            _cv.check_breaking_changes({"type": "string"}, {"type": "string", "anyOf": [{"minLength": 1}]})
        )
        self.assertTrue(
            _cv.check_breaking_changes({"type": "string"}, {"type": "string", "oneOf": [{"minLength": 1}]})
        )
        self.assertEqual(_cv.check_breaking_changes({"anyOf": [False]}, {"anyOf": [True]}), [])
        self.assertEqual(_cv.check_breaking_changes({"allOf": [{"type": "string"}]}, {"allOf": [True]}), [])
        self.assertTrue(_cv.check_breaking_changes({"$defs": {"x": True}}, {"$defs": {"x": False}}))
        self.assertTrue(_cv.check_breaking_changes({"$defs": {"x": True}}, {"$defs": {"x": {"type": "string"}}}))

    def test_20_contains_true_and_min_contains_zero_removal(self) -> None:
        """Adding contains: true (default minContains=1) or removing minContains: 0 rejects empty arrays."""
        import canonical_validator as _cv

        b_add_true = _cv.check_breaking_changes({"type": "array"}, {"type": "array", "contains": True})
        self.assertTrue(b_add_true, "missed absent -> contains: true (rejects [])")

        b_rm_zero = _cv.check_breaking_changes(
            {"type": "array", "contains": {"type": "string"}, "minContains": 0},
            {"type": "array", "contains": {"type": "string"}},
        )
        self.assertTrue(b_rm_zero, "missed removal of minContains: 0")

        self.assertEqual(
            _cv.check_breaking_changes({"type": "array"}, {"type": "array", "contains": True, "minContains": 0}),
            [],
        )

    def test_21_oneof_branch_addition_and_overlap_fail_closed(self) -> None:
        """Adding non-False oneOf branches or widening a multi-branch oneOf fails closed against overlap."""
        import canonical_validator as _cv

        b_dup = _cv.check_breaking_changes(
            {"oneOf": [{"type": "string"}]},
            {"oneOf": [{"type": "string"}, {"type": "string"}]},
        )
        self.assertTrue(b_dup, "missed duplicate oneOf branch addition")

        b_overlap = _cv.check_breaking_changes(
            {"oneOf": [{"type": "string", "minLength": 5}, {"type": "string", "maxLength": 3}]},
            {"oneOf": [{"type": "string"}, {"type": "string", "maxLength": 3}]},
        )
        self.assertTrue(b_overlap, "missed widening overlap in multi-branch oneOf")

        self.assertEqual(
            _cv.check_breaking_changes(
                {"oneOf": [{"type": "string"}]},
                {"oneOf": [{"type": "string"}, False]},
            ),
            [],
        )

    def test_22_unique_items_malformed_fail_closed(self) -> None:
        """Malformed non-boolean uniqueItems values in old or new schema must fail closed."""
        import canonical_validator as _cv

        for bad_val in ("yes", 1, 0, None, []):
            b_new = _cv.check_breaking_changes(
                {"type": "array"},
                {"type": "array", "uniqueItems": bad_val},
            )
            self.assertTrue(b_new, f"missed malformed new uniqueItems={bad_val!r}")
            b_old = _cv.check_breaking_changes(
                {"type": "array", "uniqueItems": bad_val},
                {"type": "array"},
            )
            self.assertTrue(b_old, f"missed malformed old uniqueItems={bad_val!r}")

        self.assertEqual(
            _cv.check_breaking_changes(
                {"type": "array", "uniqueItems": False},
                {"type": "array", "uniqueItems": False},
            ),
            [],
        )
        self.assertEqual(
            _cv.check_breaking_changes(
                {"type": "array", "uniqueItems": True},
                {"type": "array", "uniqueItems": False},
            ),
            [],
        )


    def test_23_pattern_properties_removal_with_restrictive_additional_or_unevaluated(self) -> None:
        """Removing a patternProperties key is breaking when additionalProperties or unevaluatedProperties restricts unmatched keys."""
        import canonical_validator as _cv

        # Negative (breaking): additionalProperties: False rejects keys previously matched by ^x-
        b_ap_false = _cv.check_breaking_changes(
            {"type": "object", "patternProperties": {"^x-": {"type": "string"}}, "additionalProperties": False},
            {"type": "object", "patternProperties": {}, "additionalProperties": False},
        )
        self.assertTrue(b_ap_false, "missed patternProperties removal under additionalProperties: False")

        # Negative (breaking): restrictive additionalProperties subschema
        b_ap_schema = _cv.check_breaking_changes(
            {"type": "object", "patternProperties": {"^x-": {"type": "string"}}, "additionalProperties": {"type": "integer"}},
            {"type": "object", "additionalProperties": {"type": "integer"}},
        )
        self.assertTrue(b_ap_schema, "missed patternProperties removal under restrictive additionalProperties schema")

        # Negative (breaking): unevaluatedProperties: False
        b_up_false = _cv.check_breaking_changes(
            {"type": "object", "patternProperties": {"^x-": {"type": "string"}}, "unevaluatedProperties": False},
            {"type": "object", "unevaluatedProperties": False},
        )
        self.assertTrue(b_up_false, "missed patternProperties removal under unevaluatedProperties: False")

        # Positive (non-breaking): additionalProperties absent or True permits unmatched keys
        self.assertEqual(
            _cv.check_breaking_changes(
                {"type": "object", "patternProperties": {"^x-": {"type": "string"}}},
                {"type": "object"},
            ),
            [],
        )
        self.assertEqual(
            _cv.check_breaking_changes(
                {"type": "object", "patternProperties": {"^x-": {"type": "string"}}, "additionalProperties": True},
                {"type": "object", "additionalProperties": True},
            ),
            [],
        )


    def test_format_constraint_breaking_changes(self) -> None:
        import canonical_validator as _cv
        # Negative (breaking): adding format to an unrestricted string
        b_added = _cv.check_breaking_changes(
            {"type": "string"},
            {"type": "string", "format": "date-time"},
        )
        self.assertTrue(b_added, "missed added format constraint")

        # Negative (breaking): changing format from one value to another
        b_changed = _cv.check_breaking_changes(
            {"type": "string", "format": "date"},
            {"type": "string", "format": "date-time"},
        )
        self.assertTrue(b_changed, "missed changed format constraint")

        # Negative (fail-closed): malformed new or old format value
        b_malformed = _cv.check_breaking_changes(
            {"type": "string"},
            {"type": "string", "format": 123},
        )
        self.assertTrue(b_malformed, "missed malformed format constraint")
        b_old_malformed = _cv.check_breaking_changes(
            {"type": "string", "format": ""},
            {"type": "string", "format": "date-time"},
        )
        self.assertTrue(b_old_malformed, "missed old malformed format constraint")

        # Positive (non-breaking): identical format or relaxing by removing format
        self.assertEqual(
            _cv.check_breaking_changes(
                {"type": "string", "format": "date-time"},
                {"type": "string", "format": "date-time"},
            ),
            [],
        )
        self.assertEqual(
            _cv.check_breaking_changes(
                {"type": "string", "format": "date-time"},
                {"type": "string"},
            ),
            [],
        )

    def test_24_unevaluated_items_breaking_changes(self) -> None:
        """Draft 2020-12 unevaluatedItems tightening, subschema narrowing, malformed fail-closed, and prefixItems contraction."""
        import canonical_validator as _cv

        # Negative (breaking): adding unevaluatedItems: False to an unrestricted array
        b_false = _cv.check_breaking_changes(
            {"type": "array"},
            {"type": "array", "unevaluatedItems": False},
        )
        self.assertTrue(b_false, "missed unevaluatedItems: False tightening")

        # Negative (breaking): adding unevaluatedItems subschema constraint
        b_schema = _cv.check_breaking_changes(
            {"type": "array"},
            {"type": "array", "unevaluatedItems": {"type": "string"}},
        )
        self.assertTrue(b_schema, "missed added unevaluatedItems subschema constraint")

        # Negative (breaking): narrowing existing unevaluatedItems subschema recursively
        b_narrow = _cv.check_breaking_changes(
            {"type": "array", "unevaluatedItems": {"type": "string"}},
            {"type": "array", "unevaluatedItems": {"type": "string", "minLength": 2}},
        )
        self.assertTrue(b_narrow, "missed narrowed unevaluatedItems subschema")

        # Negative (breaking): contracting prefixItems when unevaluatedItems is restrictive
        b_pi_ui = _cv.check_breaking_changes(
            {"type": "array", "prefixItems": [{"type": "string"}, {"type": "integer"}], "unevaluatedItems": False},
            {"type": "array", "prefixItems": [{"type": "string"}], "unevaluatedItems": False},
        )
        self.assertTrue(b_pi_ui, "missed prefixItems contraction under unevaluatedItems: False")

        # Negative (fail-closed): malformed unevaluatedItems value
        b_malformed = _cv.check_breaking_changes(
            {"type": "array"},
            {"type": "array", "unevaluatedItems": None},
        )
        self.assertTrue(b_malformed, "missed malformed unevaluatedItems fail-closed check")

        # Positive (non-breaking): relaxing unevaluatedItems: False -> True or absent
        self.assertEqual(
            _cv.check_breaking_changes(
                {"type": "array", "unevaluatedItems": False},
                {"type": "array", "unevaluatedItems": True},
            ),
            [],
        )
        self.assertEqual(
            _cv.check_breaking_changes(
                {"type": "array", "unevaluatedItems": False},
                {"type": "array"},
            ),
            [],
        )


    def test_25_const_bool_numeric_type_distinction(self) -> None:
        """JSON type-sensitive equality: bool vs int/float (including nested dict/list) must be detected as breaking."""
        import canonical_validator as _cv

        for old_v, new_v in (
            (False, 0),
            (0, False),
            (True, 1),
            (1, True),
            (False, 0.0),
            (True, 1.0),
            ([False], [0]),
            ({"flag": True, "nested": [False, 1]}, {"flag": 1, "nested": [0, True]}),
        ):
            breaks = _cv.check_breaking_changes({"const": old_v}, {"const": new_v})
            self.assertTrue(breaks, f"missed breaking const change {old_v!r} -> {new_v!r}")

        # Non-breaking controls: identical bools and JSON-equal numeric representations
        for old_v, new_v in (
            (False, False),
            (True, True),
            (1, 1.0),
            ({"flag": False, "n": 1}, {"flag": False, "n": 1.0}),
        ):
            self.assertEqual(
                _cv.check_breaking_changes({"const": old_v}, {"const": new_v}),
                [],
                f"unexpected break for equal const {old_v!r} -> {new_v!r}",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
