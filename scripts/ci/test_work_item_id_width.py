#!/usr/bin/env python3
"""Regression tests for the AID three-or-four-digit identifier contract."""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
REPO_ROOT = SCRIPTS.parent

sys.path.insert(0, str(HERE))
sys.path.insert(0, str(SCRIPTS))

import check_work_item_uniqueness as uniqueness
import claim_work_item_id as claim_tool
import check_work_item_claims as claims
import check_work_item_id_available as availability
import check_work_item_registry as registry
import check_work_item_manifest_schema as manifest_schema
import claim_work_item as legacy_claim
import render_work_item_index as index_renderer
import bind_claim_to_pull_request as binder
import check_traceability as traceability
import check_repository_hygiene as hygiene


SCHEMA_PATH = (
    REPO_ROOT
    / "00-governance"
    / "schemas"
    / "work-item-registry.schema.json"
)

ROOT = "14-ai-development/work-items"

VALID_IDS = (
    "AID-2026-001",
    "AID-2026-0999",
    "AID-2026-1000",
    "AID-2026-9999",
)

INVALID_IDS = (
    "AID-2026-10",
    "AID-2026-99",
    "AID-2026-10000",
    "AID-2026-10000x",
    "AID-20261000-001",
    "AID-026-001",
    "AID-02026-001",
    "AID-2026-1A00",
    "AID-2026-001-extra",
    "AID-2026-001 ",
    " AID-2026-001",
)


def collect_aid_patterns(value: object) -> list[str]:
    """Collect AID-specific JSON Schema patterns recursively."""
    result: list[str] = []

    if isinstance(value, dict):
        pattern = value.get("pattern")
        if isinstance(pattern, str) and pattern.startswith("^AID-"):
            result.append(pattern)

        for child in value.values():
            result.extend(collect_aid_patterns(child))

    elif isinstance(value, list):
        for child in value:
            result.extend(collect_aid_patterns(child))

    return result


class AIDIdentifierWidthTests(unittest.TestCase):

    def test_all_four_and_three_digit_ids_pass_every_validator(self):
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        schema_patterns = collect_aid_patterns(schema)

        self.assertEqual(len(schema_patterns), 2)

        for work_item_id in VALID_IDS:
            with self.subTest(work_item_id=work_item_id):

                self.assertTrue(
                    uniqueness.valid_work_item_id(work_item_id)
                )
                self.assertTrue(
                    uniqueness.AID_ID_RE.fullmatch(work_item_id)
                )

                self.assertTrue(
                    registry.WORK_ITEM_ID_RE.fullmatch(work_item_id)
                )
                self.assertTrue(
                    manifest_schema.WORK_ITEM_ID_RE.fullmatch(work_item_id)
                )

                self.assertTrue(
                    claim_tool.AID_RE.fullmatch(work_item_id)
                )
                self.assertTrue(
                    availability.AID_RE.fullmatch(work_item_id)
                )
                self.assertTrue(
                    claims.AID_RE.fullmatch(work_item_id)
                )
                self.assertTrue(
                    legacy_claim.ID_RE.fullmatch(work_item_id)
                )
                self.assertTrue(
                    binder.AID_RE.fullmatch(work_item_id)
                )
                self.assertTrue(
                    traceability.AID_ID_RE.fullmatch(work_item_id)
                )

                self.assertTrue(
                    all(
                        re.fullmatch(pattern, work_item_id)
                        for pattern in schema_patterns
                    )
                )

                manifest_path = (
                    f"{ROOT}/{work_item_id}/manifest.yaml"
                )

                self.assertTrue(
                    uniqueness.RECORD_RE.fullmatch(manifest_path)
                )
                self.assertTrue(
                    claim_tool.TREE_MANIFEST_RE.fullmatch(manifest_path)
                )
                self.assertTrue(
                    claims.MANIFEST_RE.fullmatch(manifest_path)
                )

                self.assertTrue(
                    claim_tool.DECLARED_ID_RE.search(
                        f"work_item_id: {work_item_id}\n"
                    )
                )

                index_entry = (
                    f"[{work_item_id}]"
                    f"({work_item_id}/manifest.yaml)"
                )

                self.assertTrue(
                    claim_tool.INDEX_ID_RE.fullmatch(index_entry)
                )
                self.assertTrue(
                    availability.INDEX_ID_RE.fullmatch(index_entry)
                )
                self.assertTrue(
                    claims.INDEX_LINK_RE.fullmatch(index_entry)
                )

                self.assertTrue(
                    index_renderer.ROW_ID_RE.match(
                        f"| [{work_item_id}]"
                    )
                )
                self.assertTrue(
                    traceability.AID_LINK_RE.fullmatch(index_entry)
                )
                self.assertTrue(
                    hygiene.AID_SOURCE_SNAPSHOT_RE.fullmatch(
                        f"{ROOT}/{work_item_id}/snapshot.source.txt"
                    )
                )
                self.assertTrue(
                    hygiene.AID_REFERENCE_MODEL_GITIGNORE_RE.fullmatch(
                        f"{ROOT}/{work_item_id}/reference-model/.gitignore"
                    )
                )
                self.assertTrue(
                    hygiene.WORK_ITEM_MANIFEST_RE.fullmatch(
                        f"{ROOT}/{work_item_id}/manifest.yaml"
                    )
                )

    def test_invalid_numeric_widths_are_rejected(self):
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        schema_patterns = collect_aid_patterns(schema)

        for work_item_id in INVALID_IDS:
            with self.subTest(work_item_id=work_item_id):

                self.assertFalse(
                    uniqueness.valid_work_item_id(work_item_id)
                )
                self.assertFalse(
                    uniqueness.AID_ID_RE.fullmatch(work_item_id)
                )

                self.assertFalse(
                    registry.WORK_ITEM_ID_RE.fullmatch(work_item_id)
                )
                self.assertFalse(
                    manifest_schema.WORK_ITEM_ID_RE.fullmatch(work_item_id)
                )

                self.assertFalse(
                    claim_tool.AID_RE.fullmatch(work_item_id)
                )
                self.assertFalse(
                    availability.AID_RE.fullmatch(work_item_id)
                )
                self.assertFalse(
                    claims.AID_RE.fullmatch(work_item_id)
                )
                self.assertFalse(
                    legacy_claim.ID_RE.fullmatch(work_item_id)
                )
                self.assertFalse(
                    traceability.AID_ID_RE.fullmatch(work_item_id)
                )
                self.assertFalse(
                    hygiene.AID_SOURCE_SNAPSHOT_RE.fullmatch(
                        f"{ROOT}/{work_item_id}/snapshot.source.txt"
                    )
                )
                self.assertFalse(
                    hygiene.AID_REFERENCE_MODEL_GITIGNORE_RE.fullmatch(
                        f"{ROOT}/{work_item_id}/reference-model/.gitignore"
                    )
                )
                self.assertFalse(
                    binder.AID_RE.fullmatch(work_item_id)
                )
                self.assertFalse(
                    hygiene.WORK_ITEM_MANIFEST_RE.fullmatch(
                        f"{ROOT}/{work_item_id}/manifest.yaml"
                    )
                )

                self.assertFalse(
                    any(
                        re.fullmatch(pattern, work_item_id)
                        for pattern in schema_patterns
                    )
                )

    def test_claim_binding_accepts_four_digit_suffix(self):
        for work_item_id in ("AID-2026-1000", "AID-2026-9999"):
            self.assertTrue(
                binder.AID_RE.fullmatch(work_item_id)
            )

        for work_item_id in ("AID-2026-99", "AID-2026-10000"):
            self.assertIsNone(
                binder.AID_RE.fullmatch(work_item_id)
            )

    def test_new_file_admission_accepts_four_digit_manifest(self):
        for work_item_id in ("AID-2026-1000", "AID-2026-9999"):
            path = f"{ROOT}/{work_item_id}/manifest.yaml"

            self.assertTrue(
                hygiene.WORK_ITEM_MANIFEST_RE.fullmatch(path)
            )

        for work_item_id in ("AID-2026-99", "AID-2026-10000"):
            path = f"{ROOT}/{work_item_id}/manifest.yaml"

            self.assertIsNone(
                hygiene.WORK_ITEM_MANIFEST_RE.fullmatch(path)
            )

    def test_four_digit_aid_parses_and_sorts_numerically(self):
        text = "\n".join(
            f"[{aid}]({aid}/manifest.yaml)"
            for aid in ("AID-2026-1001", "AID-2026-999", "AID-2026-1000")
        )

        parsed = [
            match.group(1)
            for match in traceability.AID_LINK_RE.finditer(text)
        ]
        self.assertEqual(
            parsed,
            ["AID-2026-1001", "AID-2026-999", "AID-2026-1000"],
        )
        self.assertEqual(
            sorted(parsed, key=lambda aid: int(aid.rsplit("-", 1)[1])),
            ["AID-2026-999", "AID-2026-1000", "AID-2026-1001"],
        )

        for aid in parsed:
            self.assertTrue(
                traceability.AID_ID_RE.fullmatch(aid)
            )
            self.assertTrue(
                binder.AID_RE.fullmatch(aid)
            )
            self.assertTrue(
                traceability.AID_LINK_RE.fullmatch(
                    f"[{aid}]({aid}/manifest.yaml)"
                )
            )

    def test_four_digit_manifest_paths_are_canonical(self):
        for work_item_id in (
            "AID-2026-0999",
            "AID-2026-1000",
            "AID-2026-9999",
        ):
            path = f"{ROOT}/{work_item_id}/manifest.yaml"

            self.assertTrue(uniqueness.RECORD_RE.fullmatch(path))
            self.assertTrue(claim_tool.TREE_MANIFEST_RE.fullmatch(path))
            self.assertTrue(claims.MANIFEST_RE.fullmatch(path))

    def test_five_digit_suffix_does_not_enter_manifest_registry(self):
        work_item_id = "AID-2026-10000"
        path = f"{ROOT}/{work_item_id}/manifest.yaml"

        self.assertIsNone(uniqueness.RECORD_RE.fullmatch(path))
        self.assertIsNone(claim_tool.TREE_MANIFEST_RE.fullmatch(path))
        self.assertIsNone(claims.MANIFEST_RE.fullmatch(path))

    def test_wrong_year_width_does_not_enter_manifest_registry(self):
        work_item_id = "AID-20261000-001"
        path = f"{ROOT}/{work_item_id}/manifest.yaml"

        self.assertIsNone(uniqueness.RECORD_RE.fullmatch(path))
        self.assertIsNone(claim_tool.TREE_MANIFEST_RE.fullmatch(path))
        self.assertIsNone(claims.MANIFEST_RE.fullmatch(path))

    def test_existing_three_digit_ids_remain_valid(self):
        for work_item_id in (
            "AID-2026-001",
            "AID-2026-099",
            "AID-2026-999",
        ):
            self.assertTrue(
                uniqueness.valid_work_item_id(work_item_id)
            )
            self.assertTrue(
                claim_tool.AID_RE.fullmatch(work_item_id)
            )

if __name__ == "__main__":
    unittest.main()
