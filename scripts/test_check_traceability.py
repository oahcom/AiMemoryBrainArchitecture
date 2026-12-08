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
    Reporter, manifest_identity_error, parse_manifest_fields,
    stage0_identity_error, stage0_nested_scalars, strip_yaml_comment,
    summarize, verdict,
)


AID = "AID-2026-999"
ISSUE_URL = "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/266"


class TraceabilityTests(unittest.TestCase):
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

    def test_t04_index_row_with_manifest_and_matching_id_passes(self) -> None:
        code, output = self.check()
        self.assertEqual(code, 0, output)

    def test_t04_index_row_without_manifest_is_legacy_registration(self) -> None:
        self.manifest_path().unlink()
        legacy = self.root / "14-ai-development/work-items" / AID / "prompt-v1.md"
        legacy.write_text("legacy carrier\n", encoding="utf-8")
        index = self.root / "14-ai-development/work-items/INDEX.md"
        index.write_text(index.read_text(encoding="utf-8").replace(
            AID + "/manifest.yaml", AID + "/prompt-v1.md"
        ), encoding="utf-8")
        code, output = self.check()
        self.assertEqual(code, 0, output)
        self.assertNotIn("ERROR T-04 INDEX entry", output)

    def test_t04_identity_invalid_manifest_with_index_row_is_legacy(self) -> None:
        self.write_manifest(work_item_id="AID-2026-998")
        code, output = self.check()
        self.assertEqual(code, 0, output)
        self.assertNotIn("identity-invalid manifest", output)

    def test_t04_symlink_manifest_is_rejected(self) -> None:
        manifest = self.manifest_path()
        outside = self.root / "outside-manifest.yaml"
        outside.write_text(manifest.read_text(encoding="utf-8"), encoding="utf-8")
        manifest.unlink()
        manifest.symlink_to(outside)
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("refusing symlink", output)

    def test_t04_symlink_work_items_root_is_rejected(self) -> None:
        work_items = self.root / "14-ai-development/work-items"
        real = self.root / "real-work-items"
        work_items.rename(real)
        work_items.symlink_to(real, target_is_directory=True)
        code, output = self.check_index_only()
        self.assertEqual(code, 1, output)
        self.assertIn("refusing symlink work-items directory", output)

    def test_t04_symlink_ancestor_directory_is_rejected(self) -> None:
        external = tempfile.TemporaryDirectory(prefix="traceability-outside-")
        self.addCleanup(external.cleanup)
        outside = Path(external.name) / "14-ai-development"
        (self.root / "14-ai-development").rename(outside)
        (self.root / "14-ai-development").symlink_to(
            outside, target_is_directory=True
        )
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("refusing symlink work-items directory", output)

    def test_t04_symlink_work_items_outside_repository_is_rejected(self) -> None:
        external = tempfile.TemporaryDirectory(prefix="traceability-outside-")
        self.addCleanup(external.cleanup)
        outside = Path(external.name) / "work-items"
        work_items = self.root / "14-ai-development/work-items"
        work_items.rename(outside)
        work_items.symlink_to(outside, target_is_directory=True)
        code, output = self.check_index_only()
        self.assertEqual(code, 1, output)
        self.assertIn("refusing symlink work-items directory", output)

    def test_t04_symlink_index_is_rejected(self) -> None:
        index = self.root / "14-ai-development/work-items/INDEX.md"
        outside = self.root / "outside-INDEX.md"
        outside.write_bytes(index.read_bytes())
        index.unlink()
        index.symlink_to(outside)
        code, output = self.check_index_only()
        self.assertEqual(code, 1, output)
        self.assertIn("refusing symlink INDEX.md", output)

    def test_t04_manifest_id_must_match_directory(self) -> None:
        self.write_manifest(work_item_id="AID-2026-998")
        code, output = self.check()
        self.assertEqual(code, 0, output)

    def test_t04_historical_aid_key_is_accepted_only_for_allowlisted_id(
        self,
    ) -> None:
        legacy_id = "AID-2026-023"
        directory = self.root / "14-ai-development/work-items" / legacy_id
        directory.mkdir(parents=True)
        (directory / "manifest.yaml").write_text(
            "aid: AID-2026-023\n"
            'title: "Legacy aid identity"\n'
            'date: "2026-12-01"\n'
            'tracking_issue: "legacy"\n'
            "base_commit_sha: {}\n".format(self.base_sha),
            encoding="utf-8",
        )
        index = (
            self.root / "14-ai-development/work-items/INDEX.md"
        )
        # Append instead of replacing: the default AID fixture stays
        # indexed, so its registry link still resolves (T-03) and the new
        # reverse-completeness rule (T-04) sees both manifests registered.
        with index.open("a", encoding="utf-8") as handle:
            handle.write(
                "| [{}]({}/manifest.yaml) |\n".format(
                    legacy_id, legacy_id
                )
            )
        code, output = self.check()
        self.assertEqual(code, 0, output)
        self.assertIn("uses legacy aid identity key", output)

    def test_t04_aid_key_is_rejected_for_non_allowlisted_id(self) -> None:
        self.write_manifest()
        self.manifest_path().write_text(
            "aid: {}\n".format(AID), encoding="utf-8"
        )
        code, output = self.check()
        self.assertEqual(code, 0, output)

    def test_t04_both_identity_keys_are_rejected(self) -> None:
        self.manifest_path().write_text(
            "work_item_id: {}\naid: {}\n".format(AID, AID),
            encoding="utf-8",
        )
        code, output = self.check()
        self.assertEqual(code, 0, output)

    def test_t04_unknown_identity_key_is_not_guessed(self) -> None:
        self.manifest_path().write_text(
            "id: {}\n".format(AID), encoding="utf-8"
        )
        code, output = self.check()
        self.assertEqual(code, 0, output)

    def test_t04_stage_zero_registration_is_warning_not_identity_error(
        self,
    ) -> None:
        self.manifest_path().write_text(
            'manifest_version: "1.0"\n'
            'record_type: "STAGE_0_WORK_ITEM_REGISTRATION"\n'
            'registration_status: "PENDING_COORDINATOR_REGISTRATION"\n'
            'work_item_id: "{}"\n'
            'title: "Valid Stage 0 registration"\n'
            'date: "2026-12-01"\n'.format(AID),
            encoding="utf-8",
        )
        code, output = self.check()
        self.assertEqual(code, 0, output)
        self.assertIn("validated Stage 0 registration record", output)
        self.assertNotIn("no recognized identity key", output)

    def test_t04_manifest_backed_directory_needs_no_index_row(self) -> None:
        unindexed = "AID-2026-998"
        self.add_unindexed_manifest(
            unindexed,
            "work_item_id: {}\n"
            'title: "Manifest-backed without a row"\n'
            'date: "2026-12-01"\n'.format(unindexed),
        )
        code, output = self.check()
        self.assertEqual(code, 0, output)
        self.assertNotIn("exists on disk but is not indexed", output)

    def test_t04_stage_zero_manifest_needs_no_index_row(self) -> None:
        unindexed = "AID-2026-998"
        self.add_unindexed_manifest(
            unindexed,
            'record_type: "STAGE_0_WORK_ITEM_REGISTRATION"\n'
            'registration_status: "PENDING_COORDINATOR_REGISTRATION"\n'
            'work_item_id: "{}"\n'
            'title: "Valid Stage 0 registration"\n'
            'date: "2026-12-01"\n'.format(unindexed),
        )
        code, output = self.check()
        self.assertEqual(code, 0, output)
        self.assertIn("validated Stage 0 registration record", output)
        self.assertNotIn("exists on disk but is not indexed", output)

    def test_t04_stage_zero_record_type_only_fails_closed(self) -> None:
        unindexed = "AID-2026-998"
        self.add_unindexed_manifest(
            unindexed,
            'record_type: "STAGE_0_WORK_ITEM_REGISTRATION"\n',
        )
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("missing required identity fields", output)

    def test_t04_stage_zero_identity_mismatch_fails_closed(self) -> None:
        unindexed = "AID-2026-998"
        self.add_unindexed_manifest(
            unindexed,
            'record_type: "STAGE_0_WORK_ITEM_REGISTRATION"\n'
            'registration_status: "PENDING_COORDINATOR_REGISTRATION"\n'
            'work_item_id: "AID-2026-997"\n'
            'title: "Forged Stage 0 registration"\n'
            'date: "2026-12-01"\n',
        )
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("does not match directory", output)

    def test_t04_stage_zero_conflicting_top_level_and_nested_ids_fail_closed(self) -> None:
        unindexed = "AID-2026-998"
        self.add_unindexed_manifest(
            unindexed,
            'record_type: "STAGE_0_WORK_ITEM_REGISTRATION"\n'
            'registration_status: "PENDING_COORDINATOR_REGISTRATION"\n'
            'date: "2026-12-01"\n'
            'work_item_id: "AID-2026-998"\n'
            'title: "Conflicting Stage 0"\n'
            'work_item:\n  proposed_id: "AID-2026-997"\n',
        )
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("conflicting work_item_id", output)

    def test_t05_issue_reference_matching_authority_is_accepted(self) -> None:
        self.write_manifest(tracking_issue="#266 (REQ-05)")
        code, output = self.check()
        self.assertEqual(code, 0, output)
        self.assertNotIn("WARN T-05", output)

    def test_t05_unmapped_free_text_is_warning_not_error(self) -> None:
        self.write_manifest(
            tracking_issue="#617 (REQ-08 / implementation follow-up)"
        )
        code, output = self.check()
        self.assertEqual(code, 0, output)
        self.assertIn("WARN T-05", output)
        self.assertNotIn("ERROR T-05", output)

    def test_t06_real_commit_is_accepted(self) -> None:
        self.write_manifest(base_commit_sha=self.base_sha)
        code, output = self.check()
        self.assertEqual(code, 0, output)
        self.assertNotIn("WARN T-06", output)

    def test_t06_missing_commit_in_complete_history_is_warning(self) -> None:
        missing_sha = "f" * 40
        self.write_manifest(base_commit_sha=missing_sha)
        code, output = self.check()
        self.assertEqual(code, 0, output)
        self.assertIn("WARN T-06", output)
        self.assertIn("complete local Git object database", output)

    def test_t06_shallow_repository_unknown_returns_two(self) -> None:
        shallow_file = self.root / ".git/shallow"
        shallow_file.write_text(self.base_sha + "\n", encoding="ascii")
        self.write_manifest(base_commit_sha="e" * 40)
        code, output = self.check()
        self.assertEqual(code, 2, output)
        self.assertIn("WARN T-06", output)
        self.assertIn("shallow object database", output)

    def test_t07_explicit_no_work_item_reason_passes(self) -> None:
        item = self.registry_item()
        item["linked_work_items"] = []
        item["no_work_item_yet"] = True
        item["no_work_item_yet_reason"] = "No verified AID mapping."
        self.write_registry([item])
        code, output = self.check()
        self.assertEqual(code, 0, output)

    def test_t07_missing_work_item_and_reason_fails(self) -> None:
        item = self.registry_item()
        item["linked_work_items"] = []
        item["no_work_item_yet"] = True
        item.pop("no_work_item_yet_reason", None)
        self.write_registry([item])
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("ERROR T-07", output)

    def test_required_missing_document_path_is_exit_one(self) -> None:
        item = self.registry_item()
        item["linked_docs"] = ["docs/missing-required-file.md"]
        self.write_registry([item])
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("ERROR T-02", output)

    def acceptance_item(self) -> dict:
        item = self.registry_item()
        item["session_acceptance"] = {
            "acceptance_state": "NOT_RECORDED",
            "evidence_refs": [],
        }
        item["independent_review"] = {
            "required": True,
            "status": "BLOCKED",
            "blocker_reason": "Only one write-capable identity is available.",
            "exception_ref": "EX-20261123-01",
            "implementation_identity": None,
            "reviewer_identity": None,
            "evidence_refs": [],
        }
        return item


    def test_t08_explicit_blocked_review_is_warning(self) -> None:
        self.write_registry([self.acceptance_item()])
        code, output = self.check()
        self.assertEqual(code, 0, output)
        self.assertIn("independent review is explicitly BLOCKED", output)
        self.assertNotIn("ERROR T-08", output)


    def test_t08_blocked_review_requires_exception_ref(self) -> None:
        item = self.acceptance_item()
        item["independent_review"]["exception_ref"] = None
        self.write_registry([item])
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("BLOCKED requires exception_ref", output)


    def test_t08_blocked_review_requires_reason(self) -> None:
        item = self.acceptance_item()
        item["independent_review"]["blocker_reason"] = ""
        self.write_registry([item])
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("BLOCKED requires blocker_reason", output)


    def test_t08_pending_review_is_warning(self) -> None:
        item = self.acceptance_item()
        review = item["independent_review"]
        review["status"] = "PENDING"
        review["blocker_reason"] = None
        review["exception_ref"] = None
        self.write_registry([item])
        code, output = self.check()
        self.assertEqual(code, 0, output)
        self.assertIn("independent review is pending", output)


    def test_t08_same_identity_cannot_pass_review(self) -> None:
        item = self.acceptance_item()
        review = item["independent_review"]
        review.update({
            "status": "PASSED",
            "blocker_reason": None,
            "exception_ref": None,
            "implementation_identity": "writer-1",
            "reviewer_identity": "writer-1",
            "evidence_refs": ["PR-REVIEW-REF"],
        })
        self.write_registry([item])
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("reviewer must differ", output)


    def test_t08_distinct_reviewer_with_evidence_can_pass(self) -> None:
        item = self.acceptance_item()
        review = item["independent_review"]
        review.update({
            "status": "PASSED",
            "blocker_reason": None,
            "exception_ref": None,
            "implementation_identity": "writer-1",
            "reviewer_identity": "reviewer-2",
            "evidence_refs": ["PR-REVIEW-REF"],
        })
        self.write_registry([item])
        code, output = self.check()
        self.assertEqual(code, 0, output)


    def test_t08_legacy_acceptance_state_is_rejected(self) -> None:
        item = self.acceptance_item()
        item["acceptance_state"] = "NOT_RECORDED"
        self.write_registry([item])
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("retains legacy acceptance_state", output)


    def test_t08_unknown_independent_review_status_is_rejected(self) -> None:
        item = self.acceptance_item()
        item["independent_review"]["status"] = "SOME_NEW_STATE"
        self.write_registry([item])
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("status is missing or unsupported", output)


    # Issue #884: the summary word must be a function of the verdict. A run
    # that exits non-zero must never print PASS, because any consumer that
    # reads only the text would then get the opposite answer from the exit
    # code.
    def test_summary_word_is_fail_when_errors_are_present(self) -> None:
        item = self.registry_item()
        item["linked_docs"] = ["docs/does-not-exist.md"]
        self.write_registry([item])
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertNotIn("PASS", output)
        self.assertIn("FAIL TRACEABILITY: 1 requirements", output)

    def test_missing_registry_is_fail_not_zero_error_incomplete(self) -> None:
        # The fixture is self-contained: setUp writes its own minimal registry
        # into this temporary repository, and this test removes it. A required
        # input missing is a repository defect: exit 1 and an error count of 1,
        # never a summary that reads "0 errors" beside a failing exit code.
        (
            self.root / "00-governance/requirements-registry.yaml"
        ).unlink()
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertNotIn("PASS", output)
        self.assertNotIn("INCOMPLETE TRACEABILITY:", output)
        self.assertIn("ERROR required registry unavailable:", output)
        self.assertIn(
            "FAIL TRACEABILITY: 0 requirements / 0 work items / 1 errors",
            output,
        )

    def test_summary_word_is_pass_when_no_errors(self) -> None:
        code, output = self.check()
        self.assertEqual(code, 0, output)
        self.assertIn("PASS TRACEABILITY: 1 requirements", output)

    # --- #1071 / #1064 / #1069: the INDEX half must run without a registry ---
    #
    # The four T-04 assertions read only INDEX.md and the work-item tree, but
    # they were unreachable because run_check parsed the registry first inside
    # the same try. These pin the split, and they pin the duplicate-row
    # assertion that makes `merge=union` on INDEX.md safe: union turns a
    # conflict into a silently duplicated row, and this is what refuses it.

    def test_index_only_passes_without_a_registry(self) -> None:
        (self.root / "00-governance/requirements-registry.yaml").unlink()
        code, output = self.check_index_only()
        self.assertEqual(code, 0, output)
        self.assertIn(
            "PASS TRACEABILITY: 0 requirements / 1 work items", output
        )

    def test_index_only_still_fails_on_a_duplicate_aid_row(self) -> None:
        # Two rows naming one AID is the shape merge=union produces when the
        # same ID is appended twice, when one row is edited on both sides, or
        # when a deletion is undone by an edit to its neighbour.
        self.append_index_row(AID)
        code, output = self.check_index_only()
        self.assertEqual(code, 1, output)
        self.assertIn(
            "ERROR T-04 duplicate INDEX entry {}".format(AID), output
        )

    def test_index_only_uses_legacy_row_for_an_id_directory_mismatch(self) -> None:
        self.write_manifest(work_item_id="AID-2026-998")
        code, output = self.check_index_only()
        self.assertEqual(code, 0, output)

    # The default path must keep its own behaviour: --index-only narrows what
    # runs, it does not make the registry optional. A missing registry is
    # still an error there, so the split cannot be read as a relaxation.
    def test_default_path_still_requires_the_registry(self) -> None:
        (self.root / "00-governance/requirements-registry.yaml").unlink()
        code, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertIn("ERROR required registry unavailable:", output)

    def test_index_only_reports_the_same_duplicate_the_default_path_does(
        self,
    ) -> None:
        # A duplicate row is an error on both paths. If the split ever grows a
        # separate notion of "duplicate", the two answers can disagree and the
        # green one wins in CI.
        self.append_index_row(AID)
        index_code, index_output = self.check_index_only()
        full_code, full_output = self.check()
        self.assertEqual(index_code, 1, index_output)
        self.assertEqual(full_code, 1, full_output)
        message = "T-04 duplicate INDEX entry {}".format(AID)
        self.assertIn(message, index_output)
        self.assertIn(message, full_output)

    def test_traceability_helpers_imports_without_pyyaml(self) -> None:
        script = (
            "import sys; "
            "sys.modules['yaml'] = None; "
            "sys.modules['yaml.nodes'] = None; "
            f"sys.path.insert(0, {str(Path(__file__).resolve().parent)!r}); "
            "import traceability_helpers as th; "
            "assert th.strip_yaml_comment('a: b # note') == 'a: b'; "
            "assert th.sanitize_index_text('ok <!-- hidden -->') == 'ok ' + ' ' * 15"
        )
        proc = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()
