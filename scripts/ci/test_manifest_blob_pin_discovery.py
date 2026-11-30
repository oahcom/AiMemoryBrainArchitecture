"""Tests for shape-based manifest blob-pin candidate discovery."""

import unittest

import yaml

from manifest_blob_pin_discovery import (
    Candidate,
    count_categories,
    discover_candidates,
    iter_document_scalars,
    iter_scalars,
    structural_path,
)


HEX40 = "a" * 40
HEX40_UPPER = "A" * 40
HEX64 = "b" * 64
HEX64_UPPER = "B" * 64


class StructuralPathTests(unittest.TestCase):

    def test_mapping_and_list_path(self):
        self.assertEqual(
            structural_path(("related_evidence", 2, "en_mirror_blob")),
            "related_evidence[2].en_mirror_blob",
        )

    def test_top_level_path(self):
        self.assertEqual(structural_path(("digest",)), "digest")

    def test_nested_list_path(self):
        self.assertEqual(
            structural_path(("a", 0, "b", 1)),
            "a[0].b[1]",
        )

    def test_special_key_characters_are_escaped_and_round_trip(self):
        self.assertEqual(
            structural_path(("a/b", "~x", "[key]", "]", "x.y", "x\\y")),
            "a/b.~x.\\[key\\].\\].x\\.y.x\\\\y",
        )

        raw_text = """
    "a.b_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    "a.b_path": "root.bin"

    a:
      b_sha256: "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
      b_path: "nested.bin"
    """

        document = yaml.safe_load(raw_text)
        candidates = discover_candidates(
            document,
            "manifest.yaml",
            raw_text=raw_text,
        )

        self.assertEqual(
            [candidate.field for candidate in candidates],
            [
                "a\\.b_sha256",
                "a.b_sha256",
            ],
        )

        # The production checker walker must resolve both encoded paths to
        # distinct source mapping entries.
        from check_manifest_blob_pins import _shape_walk

        walked = {
            path: (container, key, value)
            for path, container, key, value in _shape_walk(document)
        }

        top_level_field = candidates[0].field
        nested_field = candidates[1].field

        self.assertIn(top_level_field, walked)
        self.assertIn(nested_field, walked)
        self.assertNotEqual(top_level_field, nested_field)

        top_container, top_key, top_value = walked[top_level_field]
        nested_container, nested_key, nested_value = walked[nested_field]

        self.assertIs(top_container, document)
        self.assertEqual(top_key, "a.b_sha256")
        self.assertEqual(
            top_value,
            "a" * 64,
        )

        self.assertIs(nested_container, document["a"])
        self.assertEqual(nested_key, "b_sha256")
        self.assertEqual(
            nested_value,
            "b" * 64,
        )

        self.assertEqual(len([
            path for path in walked
            if path in {top_level_field, nested_field}
        ]), 2)


    def test_empty_path(self):
        self.assertEqual(structural_path(()), "")


class ScalarIterationTests(unittest.TestCase):

    def test_mapping_and_list_scalars(self):
        document = {
            "mapping": HEX40,
            "items": [HEX64, "ordinary"],
        }

        self.assertEqual(
            list(iter_scalars(document)),
            [
                (("mapping",), HEX40),
                (("items", 0), HEX64),
                (("items", 1), "ordinary"),
            ],
        )

    def test_deeply_nested_scalars(self):
        document = {"a": [{"b": [{"c": HEX40}]}]}

        result = list(iter_scalars(document))

        self.assertEqual(
            result,
            [(("a", 0, "b", 0, "c"), HEX40)],
        )

    def test_empty_containers_produce_no_scalars(self):
        document = {
            "empty_mapping": {},
            "empty_list": [],
            "nested": [{"empty": {}}, []],
        }

        self.assertEqual(list(iter_scalars(document)), [])

    def test_duplicate_values_preserve_occurrences(self):
        document = {
            "first": HEX40,
            "second": HEX40,
            "items": [HEX40, HEX40],
        }

        result = list(iter_scalars(document))

        self.assertEqual(len(result), 4)
        self.assertEqual(
            [path for path, value in result],
            [
                ("first",),
                ("second",),
                ("items", 0),
                ("items", 1),
            ],
        )


class CandidateDiscoveryTests(unittest.TestCase):

    def test_hex40_and_hex64_case_insensitive(self):
        document = {
            "lower40": HEX40,
            "upper40": HEX40_UPPER,
            "lower64": HEX64,
            "upper64": HEX64_UPPER,
        }

        candidates = discover_candidates(document, "manifest.yaml")

        self.assertEqual(
            [(item.kind, item.value) for item in candidates],
            [
                ("hex40", HEX40),
                ("hex40", HEX40_UPPER),
                ("hex64", HEX64),
                ("hex64", HEX64_UPPER),
            ],
        )

    def test_mapping_and_list_categories(self):
        document = {
            "mapping": HEX40,
            "items": [HEX64],
        }

        candidates = discover_candidates(document, "manifest.yaml")

        self.assertEqual(
            [item.category for item in candidates],
            ["mapping_hex", "list_scalar_hex"],
        )

    def test_deep_nested_candidate(self):
        document = {"a": [{"b": [{"c": HEX40}]}]}

        candidates = discover_candidates(document, "manifest.yaml")

        self.assertEqual(len(candidates), 1)
        self.assertEqual(
            candidates[0].field,
            "a[0].b[0].c",
        )

    def test_duplicate_values_are_not_deduplicated(self):
        document = {
            "one": HEX40,
            "two": HEX40,
            "three": [HEX40],
        }

        candidates = discover_candidates(document, "manifest.yaml")

        self.assertEqual(len(candidates), 3)
        self.assertEqual(
            [item.field for item in candidates],
            ["one", "two", "three[0]"],
        )

    def test_sentinel_matches_base_structural_occurrence(self):
        base = {
            "related_evidence": [
                {"en_mirror_blob": HEX40},
                {"en_mirror_blob": HEX64},
            ]
        }
        current = {
            "related_evidence": [
                {"en_mirror_blob": "NOT_VERIFIED"},
                {"en_mirror_blob": "PENDING"},
            ]
        }

        candidates = discover_candidates(
            current,
            "manifest.yaml",
            base_document=base,
        )

        self.assertEqual(len(candidates), 2)
        self.assertEqual(
            [item.field for item in candidates],
            [
                "related_evidence[0].en_mirror_blob",
                "related_evidence[1].en_mirror_blob",
            ],
        )
        self.assertTrue(
            all(item.kind == "sentinel" for item in candidates)
        )

    def test_unknown_sentinel_occurrence_is_not_candidate(self):
        base = {"known": HEX40}
        current = {
            "known": "NOT_RECORDED",
            "unknown": "NOT_VERIFIED",
        }

        candidates = discover_candidates(
            current,
            "manifest.yaml",
            base_document=base,
        )

        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0].field, "known")

    def test_sentinel_without_base_is_not_candidate(self):
        document = {
            "a": "NOT_VERIFIED",
            "b": "NOT_RECORDED",
            "c": "PENDING",
            "d": "NOT_APPLICABLE",
        }

        self.assertEqual(
            discover_candidates(document, "manifest.yaml"),
            [],
        )

    def test_sentinel_base_requires_hex(self):
        base = {
            "a": "ordinary",
            "b": 123,
            "c": HEX40,
        }
        current = {
            "a": "PENDING",
            "b": "PENDING",
            "c": "PENDING",
        }

        candidates = discover_candidates(
            current,
            "manifest.yaml",
            base_document=base,
        )

        self.assertEqual([item.field for item in candidates], ["c"])

    def test_all_explicit_sentinels(self):
        base = {
            "a": HEX40,
            "b": HEX40,
            "c": HEX40,
            "d": HEX40,
        }
        current = {
            "a": "NOT_VERIFIED",
            "b": "NOT_RECORDED",
            "c": "PENDING",
            "d": "NOT_APPLICABLE",
        }

        candidates = discover_candidates(
            current,
            "manifest.yaml",
            base_document=base,
        )

        self.assertEqual(len(candidates), 4)
        self.assertEqual(
            {item.value for item in candidates},
            {
                "NOT_VERIFIED",
                "NOT_RECORDED",
                "PENDING",
                "NOT_APPLICABLE",
            },
        )

    def test_non_hex_values_are_not_candidates(self):
        document = {
            "short": "a" * 39,
            "long": "a" * 41,
            "invalid": "g" * 40,
            "whitespace": " " + HEX40,
            "ordinary": "commit",
        }

        self.assertEqual(
            discover_candidates(document, "manifest.yaml"),
            [],
        )

    def test_candidate_preserves_manifest_path_and_original_value(self):
        document = {"digest": HEX40_UPPER}

        candidates = discover_candidates(
            document,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml",
        )

        self.assertEqual(
            candidates,
            [
                Candidate(
                    manifest="14-ai-development/work-items/AID-2026-900/manifest.yaml",
                    field="digest",
                    value=HEX40_UPPER,
                    kind="hex40",
                    category="mapping_hex",
                )
            ],
        )

    def test_count_categories_always_contains_three_keys(self):
        counts = count_categories([])

        self.assertEqual(
            counts,
            {
                "mapping_hex": 0,
                "list_scalar_hex": 0,
                "sentinel": 0,
            },
        )

    def test_count_categories_counts_occurrences(self):
        candidates = [
            Candidate("m", "a", HEX40, "hex40", "mapping_hex"),
            Candidate("m", "b", HEX40, "hex40", "mapping_hex"),
            Candidate("m", "items[0]", HEX64, "hex64", "list_scalar_hex"),
            Candidate("m", "c", "PENDING", "sentinel", "sentinel"),
        ]

        self.assertEqual(
            count_categories(candidates),
            {
                "mapping_hex": 2,
                "list_scalar_hex": 1,
                "sentinel": 1,
            },
        )


class RawYamlCompositionTests(unittest.TestCase):

    def test_compose_preserves_original_scalar_text(self):
        raw_text = """
digest: "  AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA  "
items:
  - 'BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB'
"""

        result = list(iter_document_scalars(raw_text))

        self.assertEqual(
            result,
            [
                (
                    ("digest",),
                    "  AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA  ",
                    "tag:yaml.org,2002:str",
                ),
                (
                    ("items", 0),
                    "BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
                    "tag:yaml.org,2002:str",
                ),
            ],
        )

    def test_compose_does_not_coerce_boolean_or_integer(self):
        raw_text = """
enabled: true
count: 123
digest: AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
"""

        result = list(iter_document_scalars(raw_text))

        self.assertEqual(
            [(path, value) for path, value, tag in result],
            [
                (("enabled",), "true"),
                (("count",), "123"),
                (("digest",), HEX40_UPPER),
            ],
        )

    def test_discovery_uses_raw_text(self):
        raw_text = """
digest: AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
items:
  - BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB
"""
        candidates = discover_candidates(
            document={},
            manifest_path="manifest.yaml",
            raw_text=raw_text,
        )

        self.assertEqual(len(candidates), 2)
        self.assertEqual(
            [item.kind for item in candidates],
            ["hex40", "hex64"],
        )

    def test_raw_text_sentinel_matches_base_path(self):
        raw_text = """
digest: NOT_VERIFIED
unknown: NOT_RECORDED
"""
        base = {
            "digest": HEX40,
            "unknown_base": HEX64,
        }

        candidates = discover_candidates(
            document={},
            manifest_path="manifest.yaml",
            base_document=base,
            raw_text=raw_text,
        )

        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0].field, "digest")
        self.assertEqual(candidates[0].kind, "sentinel")

    def test_empty_yaml_document(self):
        self.assertEqual(list(iter_document_scalars("")), [])

    def test_empty_yaml_containers(self):
        raw_text = """
empty_mapping: {}
empty_list: []
nested:
  - {}
  - []
"""
        self.assertEqual(list(iter_document_scalars(raw_text)), [])


if __name__ == "__main__":
    unittest.main()
