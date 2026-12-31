#!/usr/bin/env python3
"""Unit tests for check_traceability.py; no network or third-party packages."""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import typing
import unittest
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from check_traceability import parse_manifest_top_level, run_check, run_index_check
from traceability_helpers import (
    Reporter, _load_yaml_doc_and_node, manifest_identity_error,
    manifest_identity_is_valid, parse_manifest_fields,
    stage0_identity_error, stage0_nested_scalars, strip_yaml_comment,
    summarize, verdict,
)


AID = "AID-2026-999"
ISSUE_URL = "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/266"


class TraceabilityTestBase(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "00-governance").mkdir()
        (self.root / "14-ai-development/work-items" / AID).mkdir(
            parents=True
        )
        (self.root / "scripts").mkdir()
        (self.root / "docs").mkdir()

        subprocess.run(
            ["git", "init", "-q"], cwd=self.root, check=True
        )
        subprocess.run(
            ["git", "config", "user.email", "traceability-test@example.invalid"],
            cwd=self.root,
            check=True,
        )
        subprocess.run(
            ["git", "config", "user.name", "Traceability Test"],
            cwd=self.root,
            check=True,
        )
        (self.root / "seed.txt").write_text("seed\n", encoding="utf-8")
        subprocess.run(
            ["git", "add", "seed.txt"], cwd=self.root, check=True
        )
        subprocess.run(
            ["git", "commit", "-qm", "seed"], cwd=self.root, check=True
        )
        self.base_sha = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=self.root,
            check=True,
            stdout=subprocess.PIPE,
            encoding="utf-8",
            errors="replace",
        ).stdout.strip()

        (self.root / "docs/linked.md").write_text(
            "linked\n", encoding="utf-8"
        )
        self.write_manifest()
        self.write_index()
        self.write_registry()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def manifest_path(self, aid: str = AID) -> Path:
        return (
            self.root / "14-ai-development/work-items" / aid / "manifest.yaml"
        )

    def write_manifest(
        self,
        work_item_id: str = AID,
        tracking_issue: str = "#266 (REQ-05)",
        base_commit_sha: str | None = None,
        extra: str = "",
    ) -> None:
        sha = base_commit_sha or self.base_sha
        content = (
            "work_item_id: {}\n"
            'title: "Traceability fixture"\n'
            'date: "2026-12-01"\n'
            "status: VERIFIED\n"
            'tracking_issue: "{}"\n'
            "base_commit_sha: {}\n"
            "dependency_refs: []\n"
            "{}"
        ).format(work_item_id, tracking_issue, sha, extra)
        self.manifest_path().write_text(content, encoding="utf-8")

    def write_index(self, aid: str = AID, path: str | None = None) -> None:
        manifest_path = path or "{}/manifest.yaml".format(aid)
        content = (
            "| Work Item ID | Title | Owner | Class/Risk | Status | Prompt | "
            "Implementation | Review | Acceptance |\n"
            "|---|---|---|---|---|---|---|---|---|\n"
            "| [{}]({}) | Example | NOT_RECORDED | NOT_RECORDED | "
            "VERIFIED | | | | |\n"
        ).format(aid, manifest_path)
        (
            self.root / "14-ai-development/work-items/INDEX.md"
        ).write_text(content, encoding="utf-8")

    def registry_item(self) -> dict:
        return {
            "requirement_id": "REQ-05",
            "title": "Example requirement",
            "authority_url": ISSUE_URL,
            "status": "NOT_RECORDED",
            "owner": "NOT_RECORDED",
            "scope_in": "NOT_RECORDED",
            "scope_out": "NOT_RECORDED",
            "linked_work_items": [AID],
            "linked_docs": ["docs/linked.md"],
            "session_acceptance": {
                "acceptance_state": "NOT_RECORDED",
                "evidence_refs": [],
            },
            "independent_review": {
                "required": False,
                "status": "NOT_REQUIRED",
                "blocker_reason": None,
                "exception_ref": None,
                "implementation_identity": None,
                "reviewer_identity": None,
                "evidence_refs": [],
            },
        }

    def write_registry(self, requirements: list | None = None) -> None:
        data = {
            "_comment": ["Test registry; GitHub Issue is authoritative."],
            "requirements": (
                requirements if requirements is not None
                else [self.registry_item()]
            ),
        }
        (
            self.root / "00-governance/requirements-registry.yaml"
        ).write_text(
            json.dumps(data, indent=2), encoding="utf-8"
        )

    def check(self) -> tuple[int, str]:
        output = io.StringIO()
        code = run_check(self.root, output)
        return code, output.getvalue()

    def check_index_only(self) -> tuple[int, str]:
        output = io.StringIO()
        code = run_index_check(self.root, output)
        return code, output.getvalue()

    def append_index_row(self, aid: str, title: str = "Second row") -> None:
        index = self.root / "14-ai-development/work-items/INDEX.md"
        with index.open("a", encoding="utf-8") as handle:
            handle.write(
                "| [{}]({}/manifest.yaml) | {} | NOT_RECORDED | "
                "NOT_RECORDED | VERIFIED | | | | |\n".format(aid, aid, title)
            )

    def add_unindexed_manifest(
        self,
        aid: str,
        content: str,
    ) -> None:
        directory = self.root / "14-ai-development/work-items" / aid
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "manifest.yaml").write_text(
            content, encoding="utf-8"
        )


class TraceabilityTests(TraceabilityTestBase):
    def test_strip_yaml_comment_preserves_quoted_hashes(self) -> None:
        cases = (
            ('"AID-2026-001" # canonical identity', '"AID-2026-001"'),
            ('"a # b"', '"a # b"'),
            ("'it''s # x' # trailing", "'it''s # x'"),
            ("plain # trailing", "plain"),
            ("plain", "plain"),
            ('"unterminated # text', '"unterminated # text'),
        )
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(strip_yaml_comment(source), expected)

    def test_manifest_quoted_scalar_with_comment_matches_yaml(self) -> None:
        manifest = self.root / "14-ai-development/work-items" / AID / "manifest.yaml"
        manifest.write_text(
            'work_item_id: "{}" # canonical identity\n'.format(AID),
            encoding="utf-8",
        )
        parsed = parse_manifest_top_level(manifest)
        yaml_parsed = yaml.safe_load(manifest.read_text(encoding="utf-8"))
        self.assertEqual(parsed["work_item_id"], yaml_parsed["work_item_id"])
        self.assertEqual(parsed["work_item_id"], AID)

    def test_manifest_identity_normalizes_unquoted_yaml_date(self) -> None:
        aid = "AID-2026-999"
        fields = parse_manifest_fields(
            "work_item_id: {}\n"
            "title: Valid title\n"
            "date: 2026-12-01\n".format(aid)
        )
        self.assertEqual(fields["date"], "2026-12-01")
        self.assertIsNone(manifest_identity_error(aid, fields))

    def test_non_identity_traceability_fields_do_not_fail_identity(self) -> None:
        aid = "AID-2026-999"
        fields = parse_manifest_fields(
            "work_item_id: {}\n"
            "title: Valid title\n"
            "date: 2026-12-01\n"
            "tracking_issue:\n"
            "  - 123\n"
            "tracking_issue: duplicate-but-non-identity\n"
            "base_commit_sha: 456\n"
            "base_commit_sha: 789\n".format(aid)
        )
        self.assertEqual(fields["tracking_issue"], "duplicate-but-non-identity")
        self.assertEqual(fields["base_commit_sha"], 789)
        self.assertIsNone(manifest_identity_error(aid, fields))

    def test_manifest_identity_rejects_non_scalar_title(self) -> None:
        aid = "AID-2026-999"
        with self.assertRaisesRegex(ValueError, "title must be a YAML scalar"):
            parse_manifest_fields(
                "work_item_id: {}\n"
                "title:\n"
                "  - malformed\n"
                "date: 2026-12-01\n".format(aid)
            )

    def test_deep_yaml_nesting_fails_closed_without_recursion_error(self) -> None:
        for depth in (120, 123, 200, 1000):
            with self.subTest(depth=depth):
                nested = ("{a: " * depth) + "value" + ("}" * depth)
                text = (
                    "work_item_id: {}\n"
                    "title: Valid title\n"
                    "date: 2026-12-01\n"
                    "nested: {}\n"
                ).format(AID, nested)
                with self.assertRaises(ValueError):
                    _load_yaml_doc_and_node(text, "manifest")
                self.assertFalse(manifest_identity_is_valid(text, AID))

    def test_strip_yaml_comment_handles_multiline_inputs(self) -> None:
        cases = (
            ("foo # first\nbar # second", "foo"),
            ('"a\n# inside" # outside\nbar', '"a\n# inside"'),
            ("'a\n# inside' # outside\nbar", "'a\n# inside'"),
            ('"unclosed\n# still inside', '"unclosed\n# still inside'),
            ("line1\n# line2 comment", "line1"),
        )
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(strip_yaml_comment(source), expected)

    def test_yaml_alias_diamond_dag_and_cycle_handling(self) -> None:
        # Staggered diamond DAG (max depth <= 100) must complete without exponential blowup.
        stag_lines = [
            f"work_item_id: {AID}",
            "title: Diamond DAG manifest",
            "date: 2026-12-01",
            "n0: &n0 [x]",
        ]
        for i in range(1, 30):
            stag_lines.append(f"n{i}: &n{i} [[*n{i - 1}], *n{i - 1}]")
        stag_text = "\n".join(stag_lines) + "\n"
        doc, root_node = _load_yaml_doc_and_node(stag_text, "manifest")
        self.assertIsInstance(doc, dict)
        self.assertIsNotNone(root_node)
        self.assertTrue(manifest_identity_is_valid(stag_text, AID))

        # Cyclic alias must fail closed with ValueError (no RecursionError).
        cyclic_text = (
            f"work_item_id: {AID}\n"
            "title: Cyclic manifest\n"
            "date: 2026-12-01\n"
            "loop: &loop\n"
            "  - *loop\n"
        )
        with self.assertRaisesRegex(ValueError, "exceeds maximum depth 100"):
            _load_yaml_doc_and_node(cyclic_text, "manifest")
        self.assertFalse(manifest_identity_is_valid(cyclic_text, AID))

    def test_stage0_top_level_block_title_uses_decoded_yaml_value(self) -> None:
        manifest = self.manifest_path()
        for block_title in ("title: |\n", "title: |\n  \n"):
            with self.subTest(block_title=block_title):
                manifest.write_text(
                    "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
                    "registration_status: PENDING_COORDINATOR_REGISTRATION\n"
                    'date: "2026-12-01"\n'
                    "work_item_id: {}\n".format(AID)
                    + block_title,
                    encoding="utf-8",
                )
                fields = parse_manifest_top_level(manifest)
                self.assertEqual(fields["title"], "")
                self.assertIn(
                    "title/work_item.title",
                    stage0_identity_error(AID, fields),
                )

    def test_stage0_identity_rejects_whitespace_only_date_and_registration_status(self) -> None:
        for key in ("date", "registration_status"):
            with self.subTest(key=key):
                fields = {
                    "work_item_id": AID,
                    "title": "Valid title",
                    "registration_status": "PENDING_COORDINATOR_REGISTRATION",
                    "date": "2026-12-01",
                }
                fields[key] = " \t\n"
                error = stage0_identity_error(AID, fields)
                self.assertIsNotNone(error)
                self.assertIn(key, error)

    def test_stage0_identity_rejects_whitespace_only_title(self) -> None:
        fields = {
            "work_item_id": AID,
            "title": " \t\n",
            "registration_status": "PENDING_COORDINATOR_REGISTRATION",
            "date": "2026-12-01",
        }
        self.assertIn(
            "title/work_item.title",
            stage0_identity_error(AID, fields),
        )

    def test_stage0_explicit_top_level_null_cannot_fall_back_to_nested_identity(self) -> None:
        source = (
            "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
            "registration_status: PENDING_COORDINATOR_REGISTRATION\n"
            'date: "2026-12-01"\n'
            "work_item_id: null\n"
            "title: null\n"
            "work_item:\n"
            "  proposed_id: {}\n"
            '  title: "Valid nested title"\n'
        ).format(AID)
        fields = parse_manifest_fields(source)
        self.assertIn("work_item_id", fields)
        self.assertIn("title", fields)
        self.assertIsNone(fields["work_item_id"])
        self.assertIsNone(fields["title"])
        error = stage0_identity_error(AID, fields)
        self.assertIsNotNone(error)
        self.assertIn("explicit top-level work_item_id", error)

    def test_stage0_explicit_empty_top_level_scalars_cannot_fall_back_to_nested(self) -> None:
        for key in ("work_item_id", "title"):
            with self.subTest(key=key):
                source = (
                    "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
                    "registration_status: PENDING_COORDINATOR_REGISTRATION\n"
                    'date: "2026-12-01"\n'
                    "work_item_id: {}\n"
                    "title: {}\n"
                    "work_item:\n"
                    '  proposed_id: "{}"\n'
                    '  title: "Valid nested title"\n'
                ).format(
                    '""' if key == "work_item_id" else AID,
                    '""' if key == "title" else '"Valid top-level title"',
                    AID,
                )
                fields = parse_manifest_fields(source)
                self.assertIsNotNone(stage0_identity_error(AID, fields))

    def test_stage0_explicit_nested_null_cannot_be_hidden_by_valid_top_level_identity(self) -> None:
        for key in ("proposed_id", "title"):
            with self.subTest(key=key):
                source = (
                    "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
                    "registration_status: PENDING_COORDINATOR_REGISTRATION\n"
                    'date: "2026-12-01"\n'
                    "work_item_id: {}\n"
                    'title: "Valid top-level title"\n'
                    "work_item:\n"
                    "  proposed_id: {}\n"
                    "  title: {}\n"
                ).format(
                    AID,
                    "null" if key == "proposed_id" else AID,
                    "null" if key == "title" else '"Valid nested title"',
                )
                with self.assertRaisesRegex(
                    ValueError, "must be a non-null string scalar"
                ):
                    parse_manifest_fields(source)

    def test_nested_stage_zero_quoted_scalar_with_comment_matches_yaml(self) -> None:
        source = (
            'work_item:\n'
            '  proposed_id: "AID-2026-998" # canonical identity\n'
            '  title: "Nested # title" # title comment\n'
        )
        parsed = stage0_nested_scalars(source.splitlines())
        yaml_parsed = yaml.safe_load(source)
        self.assertEqual(parsed["work_item.proposed_id"],
                         yaml_parsed["work_item"]["proposed_id"])
        self.assertEqual(parsed["work_item.title"],
                         yaml_parsed["work_item"]["title"])

    def test_reporter_protocol_type_hints_resolve(self) -> None:
        self.assertEqual(
            set(Reporter.__annotations__),
            {"errors", "indeterminate", "warnings", "warning_stream"},
        )
        self.assertIs(typing.get_type_hints(verdict)["reporter"], Reporter)
        self.assertIs(typing.get_type_hints(summarize)["reporter"], Reporter)

    def test_stage0_nested_scalars_accepts_four_space_indent_and_comments(self) -> None:
        source = (
            'work_item:\n'
            '    proposed_id: "AID-2026-998" # canonical identity\n'
            '    title: "Nested # title" # title comment\n'
        )
        parsed = stage0_nested_scalars(source.splitlines())
        yaml_parsed = yaml.safe_load(source)
        self.assertEqual(
            parsed["work_item.proposed_id"],
            yaml_parsed["work_item"]["proposed_id"],
        )
        self.assertEqual(
            parsed["work_item.title"],
            yaml_parsed["work_item"]["title"],
        )

    def test_stage0_nested_scalars_rejects_six_space_direct_indent(self) -> None:
        source = (
            'work_item:\n'
            '      proposed_id: "AID-2026-998"\n'
            '      title: "Nested Stage 0"\n'
        )
        with self.assertRaisesRegex(ValueError, "2 or 4 spaces"):
            stage0_nested_scalars(source.splitlines())

    def test_stage0_nested_scalars_rejects_non_mapping_work_item(self) -> None:
        for value in ("not-a-mapping", "[unexpected, sequence]"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(
                    ValueError, "work_item must be a YAML mapping"
                ):
                    stage0_nested_scalars(["work_item: {}".format(value)])

    def test_stage0_nested_scalars_rejects_explicit_null_identity_scalars(self) -> None:
        for key in ("proposed_id", "title"):
            with self.subTest(key=key):
                source = [
                    "work_item:",
                    "  {}: null".format(key),
                ]
                with self.assertRaisesRegex(
                    ValueError, "must be a non-null string scalar"
                ):
                    stage0_nested_scalars(source)

    def test_stage0_nested_scalars_rejects_work_item_yaml_merge_key(self) -> None:
        source = (
            "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
            "registration_status: PENDING\n"
            'date: "2026-12-01"\n'
            "work_item_id: AID-2026-002\n"
            'title: "Stage 0"\n'
            "\n"
            "nested_bad: &nested_bad\n"
            "  proposed_id: null\n"
            "  title: null\n"
            "\n"
            "work_item:\n"
            "  <<: *nested_bad\n"
        )
        with self.assertRaisesRegex(
            ValueError,
            "work_item YAML merge keys are not supported for identity validation",
        ):
            stage0_nested_scalars(source.splitlines())

    def test_t01_valid_unique_requirement_and_issue_url_passes(self) -> None:
        code, output = self.check()
        self.assertEqual(code, 0, output)
        self.assertIn("TRACEABILITY: 1 requirements / 1 work items", output)

    def test_t01_duplicate_requirement_id_fails(self) -> None:
        item = self.registry_item()
        self.write_registry([item, dict(item)])
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("ERROR T-01 duplicate requirement_id REQ-05", output)

    def test_t01_malformed_authority_url_fails(self) -> None:
        item = self.registry_item()
        item["authority_url"] = "Issue #266"
        self.write_registry([item])
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("ERROR T-01", output)

    def test_t02_existing_linked_document_passes(self) -> None:
        code, output = self.check()
        self.assertEqual(code, 0, output)

    def test_t02_missing_linked_document_fails(self) -> None:
        item = self.registry_item()
        item["linked_docs"] = ["docs/does-not-exist.md"]
        self.write_registry([item])
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("ERROR T-02", output)

    def test_t03_indexed_linked_work_item_passes(self) -> None:
        code, output = self.check()
        self.assertEqual(code, 0, output)

    def test_t03_unindexed_linked_work_item_fails(self) -> None:
        item = self.registry_item()
        item["linked_work_items"] = ["AID-2026-998"]
        self.write_registry([item])
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("ERROR T-03", output)

    def test_t03_manifest_backed_link_passes_without_index_row(self) -> None:
        (self.root / "14-ai-development/work-items/INDEX.md").write_text(
            "# Historical index; manifest is authoritative\n", encoding="utf-8"
        )
        code, output = self.check()
        self.assertEqual(code, 0, output)

    def test_t03_identity_conflicting_manifest_without_index_row_fails(self) -> None:
        self.write_manifest(work_item_id="AID-2026-998")
        self.write_index(path="AID-2026-999/prompt-v1.md")
        (self.root / "14-ai-development/work-items/INDEX.md").write_text(
            "# Historical index; no row for linked AID\n", encoding="utf-8"
        )
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("ERROR T-04 manifest", output)
        self.assertIn("ERROR T-03", output)

    def test_t03_identity_invalid_manifest_uses_valid_legacy_index_row(self) -> None:
        self.write_manifest(work_item_id="AID-2026-998")
        self.write_index(path="AID-2026-999/manifest.yaml")
        code, output = self.check()
        self.assertEqual(code, 0, output)

    def test_t03_symlinked_aid_without_index_row_fails(self) -> None:
        work_items = self.root / "14-ai-development/work-items"
        outside = self.root / "outside-AID"
        outside.mkdir()
        (outside / "manifest.yaml").write_text(
            "work_item_id: AID-2026-998\n", encoding="utf-8"
        )
        (work_items / "AID-2026-998").symlink_to(
            outside, target_is_directory=True
        )
        item = self.registry_item()
        item["linked_work_items"] = ["AID-2026-998"]
        self.write_registry([item])
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("ERROR T-03", output)

    def test_t03_legacy_index_path_traversal_fails_closed(self) -> None:
        self.manifest_path().unlink()
        outside = self.root / "outside.md"
        outside.write_text("legacy\n", encoding="utf-8")
        self.write_index(path="../outside.md")
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("ERROR T-03", output)
        self.assertIn("unsafe INDEX path", output)

    def test_t03_legacy_index_absolute_path_fails_closed(self) -> None:
        self.manifest_path().unlink()
        outside = self.root / "outside.md"
        outside.write_text("legacy\n", encoding="utf-8")
        self.write_index(path=str(outside))
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("ERROR T-03", output)
        self.assertIn("unsafe INDEX path", output)

    def test_t03_legacy_index_intermediate_symlink_escape_fails(self) -> None:
        self.manifest_path().unlink()
        work_items = self.root / "14-ai-development/work-items"
        outside = self.root / "outside-dir"
        outside.mkdir()
        (outside / "legacy.md").write_text("legacy\n", encoding="utf-8")
        link_dir = work_items / AID / "linked"
        link_dir.symlink_to(outside, target_is_directory=True)
        self.write_index(path=AID + "/linked/legacy.md")
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("ERROR T-03", output)
        self.assertIn("refusing symlink INDEX target", output)


if __name__ == "__main__":
    unittest.main()
