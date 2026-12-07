#!/usr/bin/env python3
"""Tests for scripts/render_work_item_index.py and the INDEX gate it feeds.

The renderer is only worth its bytes if the tree it renders is also the tree
the existing `check_traceability.py --index-only` refuses when it drifts, so
the last two tests drive that checker as a subprocess and the mutation test
proves the fixture would catch a checker that stopped refusing.
"""

from __future__ import annotations

import datetime
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECKER = HERE / "check_traceability.py"

sys.path.insert(0, str(HERE))
import render_work_item_index as renderer  # noqa: E402

HEADER = """---
role: index
---

# AI Work Items Index

"""

MANIFEST = """work_item_id: {aid}
title: "{title}"
date: "2026-12-01"
class: GATE/CI/TEST
risk: R1
status: DISPATCHED
sponsor: USER-PRINCIPAL-DELEGATED
prompt_file: "{aid}/prompt-v1.md"
prompt_sha256: "{digest}"
"""

ROW = (
    "| [{aid}]({aid}/manifest.yaml) | {title} | USER-PRINCIPAL-DELEGATED | "
    "GATE/CI/TEST / R1 | DISPATCHED \u2014 hand-written editorial prose | "
    "`prompt-v1.md` \u2014 SHA-256 `{digest}`; provenance NOT_VERIFIED | "
    "hand-written note | NOT_ASSIGNED \u2014 review pending | "
    "PENDING \u2014 no acceptance |\n"
)


class IndexFixture(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.work_items = self.root / "14-ai-development" / "work-items"
        self.work_items.mkdir(parents=True)
        self.add_item("AID-2026-001", "First item", "a" * 64)
        self.write_index(
            HEADER + ROW.format(aid="AID-2026-001", title="First item",
                                digest="a" * 64)
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def add_item(self, aid: str, title: str, digest: str) -> None:
        directory = self.work_items / aid
        directory.mkdir(exist_ok=True)
        (directory / "manifest.yaml").write_text(
            MANIFEST.format(aid=aid, title=title, digest=digest),
            encoding="utf-8",
        )

    def write_index(self, text: str) -> None:
        with (self.work_items / "INDEX.md").open(
            "w", encoding="utf-8", newline=""
        ) as handle:
            handle.write(text)

    def read_index(self) -> str:
        with (self.work_items / "INDEX.md").open(
            encoding="utf-8", newline=""
        ) as handle:
            return handle.read()

    def run_checker(self, checker: Path = CHECKER):
        return subprocess.run(
            [sys.executable, str(checker), "--index-only"],
            cwd=str(self.root),
            capture_output=True,
            text=True,
            env={
                **os.environ,
                "PYTHONPATH": str(HERE) + os.pathsep + os.environ.get(
                    "PYTHONPATH", ""
                ),
            },
        )

    def run_main(self, *argv: str) -> int:
        """Drive the CLI from the fixture root; `main()` reads `Path.cwd()`."""
        previous = os.getcwd()
        os.chdir(self.root)
        try:
            return renderer.main(list(argv))
        finally:
            os.chdir(previous)

    def run_cli(self, *argv: str):
        return subprocess.run(
            [sys.executable, str(HERE / "render_work_item_index.py"), *argv],
            cwd=str(self.root), capture_output=True, text=True,
        )

    def row(self, aid: str) -> str:
        return ROW.format(aid=aid, title="Phantom", digest="c" * 64)


class RenderTest(IndexFixture):
    def test_unchanged_tree_renders_byte_identical(self) -> None:
        self.assertEqual(renderer.render(self.root), self.read_index())

    def test_write_rejects_legacy_directory_without_index_row(self) -> None:
        legacy = self.work_items / "AID-2026-002"
        legacy.mkdir()
        before = self.read_index()

        result = self.run_cli("--write")

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "directory has neither manifest.yaml nor INDEX row",
            result.stderr,
        )
        self.assertEqual(self.read_index(), before)

    def test_existing_editorial_cells_are_not_rewritten(self) -> None:
        self.add_item("AID-2026-002", "Second item", "b" * 64)
        rendered = renderer.render(self.root)
        self.assertIn(ROW.format(aid="AID-2026-001", title="First item",
                                 digest="a" * 64), rendered)
        self.assertIn("hand-written editorial prose", rendered)

    def test_new_directory_emits_one_nine_cell_row(self) -> None:
        self.add_item("AID-2026-002", "Second item", "b" * 64)
        rendered = renderer.render(self.root)
        added = [line for line in rendered.splitlines()
                 if line.startswith("| [AID-2026-002]")]
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0].count(" | "), 8, added[0])
        self.assertIn("Second item", added[0])
        self.assertIn("b" * 64, added[0])

    def test_load_manifest_rejects_stage0_work_item_yaml_merge_key(self) -> None:
        aid = "AID-2026-002"
        directory = self.work_items / aid
        directory.mkdir()
        manifest = directory / "manifest.yaml"
        manifest.write_text(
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
            "  <<: *nested_bad\n",
            encoding="utf-8",
        )
        with self.assertRaisesRegex(
            ValueError,
            "work_item YAML merge keys are not supported for identity validation",
        ):
            renderer._load_manifest(manifest, aid)

    def test_load_manifest_rejects_empty_and_whitespace_stage0_block_title(self) -> None:
        aid = "AID-2026-002"
        directory = self.work_items / aid
        directory.mkdir()
        manifest = directory / "manifest.yaml"
        for block_title in ("title: |\n", "title: |\n  \n"):
            with self.subTest(block_title=block_title):
                manifest.write_text(
                    "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
                    "registration_status: PENDING_COORDINATOR_REGISTRATION\n"
                    'date: "2026-12-01"\n'
                    "work_item_id: {}\n".format(aid)
                    + block_title,
                    encoding="utf-8",
                )
                with self.assertRaisesRegex(
                    ValueError,
                    "missing required identity fields: title/work_item.title",
                ):
                    renderer._load_manifest(manifest, aid)

    def test_render_is_idempotent(self) -> None:
        self.add_item("AID-2026-002", "Second item", "b" * 64)
        once = renderer.render(self.root)
        self.write_index(once)
        self.assertEqual(renderer.render(self.root), once)

    def test_check_rejects_symlink_work_items_root(self) -> None:
        real = self.root / "real-work-items"
        self.work_items.rename(real)
        self.work_items.symlink_to(real, target_is_directory=True)
        result = self.run_cli("--check")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("refusing symlink work-items directory", result.stderr)

    def test_write_rejects_symlink_work_items_root_without_following_it(self) -> None:
        real = self.root / "real-work-items"
        self.work_items.rename(real)
        original = (real / "INDEX.md").read_bytes()
        self.work_items.symlink_to(real, target_is_directory=True)
        result = self.run_cli("--write")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("refusing symlink work-items directory", result.stderr)
        self.assertEqual((real / "INDEX.md").read_bytes(), original)

    def test_check_rejects_symlink_ancestor_directory(self) -> None:
        self.add_item("AID-2026-002", "Second item", "b" * 64)
        external = tempfile.TemporaryDirectory(prefix="renderer-outside-")
        self.addCleanup(external.cleanup)
        outside = Path(external.name) / "14-ai-development"
        (self.root / "14-ai-development").rename(outside)
        original = (outside / "work-items/INDEX.md").read_bytes()
        (self.root / "14-ai-development").symlink_to(
            outside, target_is_directory=True
        )
        result = self.run_cli("--check")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("refusing symlink work-items directory", result.stderr)
        self.assertEqual((outside / "work-items/INDEX.md").read_bytes(), original)

    def test_write_rejects_symlink_ancestor_without_external_write(self) -> None:
        self.add_item("AID-2026-002", "Second item", "b" * 64)
        external = tempfile.TemporaryDirectory(prefix="renderer-outside-")
        self.addCleanup(external.cleanup)
        outside = Path(external.name) / "14-ai-development"
        (self.root / "14-ai-development").rename(outside)
        index = outside / "work-items/INDEX.md"
        original = index.read_bytes()
        (self.root / "14-ai-development").symlink_to(
            outside, target_is_directory=True
        )
        result = self.run_cli("--write")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("refusing symlink work-items directory", result.stderr)
        self.assertEqual(index.read_bytes(), original)

    def test_check_rejects_symlink_index(self) -> None:
        index = self.work_items / "INDEX.md"
        outside = self.root / "outside-INDEX.md"
        outside.write_bytes(index.read_bytes())
        index.unlink()
        index.symlink_to(outside)
        result = self.run_cli("--check")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("refusing symlink INDEX.md", result.stderr)

    def test_write_rejects_symlink_index_without_following_it(self) -> None:
        index = self.work_items / "INDEX.md"
        outside = self.root / "outside-INDEX.md"
        outside.write_bytes(index.read_bytes())
        original = outside.read_bytes()
        index.unlink()
        index.symlink_to(outside)
        result = self.run_cli("--write")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("refusing symlink INDEX.md", result.stderr)
        self.assertEqual(outside.read_bytes(), original)

    def test_write_rejects_non_mapping_manifest_without_mutating_index(self) -> None:
        aid = "AID-2026-002"
        directory = self.work_items / aid
        directory.mkdir()
        (directory / "manifest.yaml").write_text("- not-a-mapping\n", encoding="utf-8")
        before = self.read_index()
        self.assertEqual(self.run_main("--write"), 1)
        self.assertEqual(self.read_index(), before)

    def test_check_rejects_symlink_aid_directory(self) -> None:
        outside = self.root / "outside-AID"
        outside.mkdir()
        (outside / "manifest.yaml").write_text(
            MANIFEST.format(aid="AID-2026-002", title="Outside", digest="b" * 64),
            encoding="utf-8",
        )
        (self.work_items / "AID-2026-002").symlink_to(outside, target_is_directory=True)
        result = self.run_cli("--check")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("refusing symlink AID directory", result.stderr)

    def test_check_rejects_symlink_manifest(self) -> None:
        directory = self.work_items / "AID-2026-002"
        directory.mkdir()
        outside = self.root / "outside-manifest.yaml"
        outside.write_text(
            MANIFEST.format(aid="AID-2026-002", title="Outside", digest="b" * 64),
            encoding="utf-8",
        )
        (directory / "manifest.yaml").symlink_to(outside)
        result = self.run_cli("--check")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("refusing symlink manifest", result.stderr)

    def test_validate_snapshot_rejects_internal_symlink_in_index_target(self) -> None:
        first = self.work_items / "AID-2026-002"
        second = self.work_items / "AID-2026-003"
        first.mkdir()
        second.mkdir()
        (first / "manifest.yaml").write_text(
            MANIFEST.format(aid="AID-2026-002", title="First", digest="a" * 64),
            encoding="utf-8",
        )
        (second / "manifest.yaml").write_text(
            MANIFEST.format(aid="AID-2026-003", title="Second", digest="b" * 64),
            encoding="utf-8",
        )
        (first / "nested").symlink_to(second, target_is_directory=True)

        text = HEADER + (
            "| [AID-2026-002](AID-2026-002/nested/manifest.yaml) |\n"
        )
        errors = renderer.validate_snapshot(self.root, text)
        self.assertTrue(
            any("symlink" in error for error in errors),
            errors,
        )

    def test_concurrent_manifest_branches_merge_without_index_conflict(self) -> None:
        repo = self.root / "concurrent-repo"
        repo.mkdir()

        def git(*args: str):
            return subprocess.run(
                ["git", *args], cwd=str(repo), capture_output=True, text=True,
                check=True,
            )

        git("init", "-b", "main")
        git("config", "user.name", "Renderer Test")
        git("config", "user.email", "renderer-test@example.invalid")
        work_items = repo / "14-ai-development" / "work-items"
        work_items.mkdir(parents=True)
        index = work_items / "INDEX.md"
        index.write_text("# AI Work Items Index\n", encoding="utf-8")
        git("add", "14-ai-development/work-items/INDEX.md")
        git("commit", "-m", "common baseline")
        baseline_index = index.read_bytes()

        for branch, aid in (("branch-a", "AID-2026-101"), ("branch-b", "AID-2026-102")):
            git("switch", "-c", branch)
            directory = work_items / aid
            directory.mkdir()
            (directory / "manifest.yaml").write_text(
                MANIFEST.format(aid=aid, title=aid, digest=("b" if branch == "branch-b" else "a") * 64),
                encoding="utf-8",
            )
            git("add", f"14-ai-development/work-items/{aid}/manifest.yaml")
            git("commit", "-m", f"register {aid} by manifest")
            self.assertEqual(index.read_bytes(), baseline_index)
            git("switch", "main")

        git("merge", "--no-edit", "branch-a")
        merge = git("merge", "--no-edit", "branch-b")
        self.assertEqual(merge.returncode, 0)
        parents = git("rev-list", "--parents", "-n", "1", "HEAD").stdout.split()
        self.assertEqual(len(parents), 3, "second branch must merge as a two-parent commit")
        self.assertEqual(index.read_bytes(), baseline_index)
        result = subprocess.run(
            [sys.executable, str(HERE / "render_work_item_index.py"), "--check"],
            cwd=str(repo), capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_render_rejects_symlink_manifest(self) -> None:
        aid = "AID-2026-002"
        directory = self.work_items / aid
        directory.mkdir()
        outside = self.root / "outside-manifest.yaml"
        outside.write_text(
            MANIFEST.format(aid=aid, title="Outside", digest="b" * 64),
            encoding="utf-8",
        )
        (directory / "manifest.yaml").symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "symlink manifest"):
            renderer.render(self.root)

    def test_write_rejects_manifest_parse_error_without_mutating_index(self) -> None:
        aid = "AID-2026-002"
        directory = self.work_items / aid
        directory.mkdir()
        (directory / "manifest.yaml").write_text(
            'work_item_id: "AID-2026-002"\ntitle: [unterminated\n', encoding="utf-8"
        )
        before = self.read_index()
        self.assertEqual(self.run_main("--write"), 1)
        self.assertEqual(self.read_index(), before)

    def test_write_rejects_manifest_identity_mismatch_without_mutating_index(self) -> None:
        aid = "AID-2026-002"
        directory = self.work_items / aid
        directory.mkdir()
        (directory / "manifest.yaml").write_text(
            MANIFEST.format(aid="AID-2026-998", title="Forged", digest="b" * 64),
            encoding="utf-8",
        )
        before = self.read_index()
        self.assertEqual(self.run_main("--write"), 1)
        self.assertEqual(self.read_index(), before)

    def test_identity_invalid_manifest_with_valid_index_row_is_legacy(self) -> None:
        manifest = self.work_items / "AID-2026-001" / "manifest.yaml"
        manifest.write_text(
            MANIFEST.format(aid="AID-2026-998", title="Legacy", digest="b" * 64),
            encoding="utf-8",
        )
        result = self.run_cli("--check")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(renderer.render(self.root), self.read_index())

    def test_write_rejects_stage_zero_missing_identity_without_mutating_index(self) -> None:
        aid = "AID-2026-002"
        directory = self.work_items / aid
        directory.mkdir()
        (directory / "manifest.yaml").write_text(
            'record_type: "STAGE_0_WORK_ITEM_REGISTRATION"\n', encoding="utf-8"
        )
        before = self.read_index()
        self.assertEqual(self.run_main("--write"), 1)
        self.assertEqual(self.read_index(), before)

    def test_renderer_rejects_duplicate_identity_key(self) -> None:
        aid = "AID-2026-002"
        directory = self.work_items / aid
        directory.mkdir()
        manifest = directory / "manifest.yaml"
        manifest.write_text(
            "work_item_id: AID-2026-002\n"
            "work_item_id: AID-2026-998\n",
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "duplicate top-level manifest key"):
            renderer._load_manifest(manifest, aid)

    def test_renderer_rejects_non_mapping_stage_zero_work_item(self) -> None:
        aid = "AID-2026-002"
        directory = self.work_items / aid
        directory.mkdir()
        manifest = directory / "manifest.yaml"
        for value in ("not-a-mapping", "[unexpected, sequence]"):
            with self.subTest(value=value):
                manifest.write_text(
                    'record_type: "STAGE_0_WORK_ITEM_REGISTRATION"\n'
                    'registration_status: "PENDING_COORDINATOR_REGISTRATION"\n'
                    'date: "2026-12-01"\n'
                    'work_item_id: "AID-2026-002"\n'
                    'title: "Stage 0"\n'
                    "work_item: {}\n".format(value),
                    encoding="utf-8",
                )
                with self.assertRaisesRegex(
                    ValueError, "work_item must be a YAML mapping"
                ):
                    renderer._load_manifest(manifest, aid)

    def test_renderer_rejects_null_stage_zero_identity_scalars(self) -> None:
        aid = "AID-2026-002"
        directory = self.work_items / aid
        directory.mkdir()
        manifest = directory / "manifest.yaml"
        for key in ("proposed_id", "title"):
            with self.subTest(key=key):
                manifest.write_text(
                    'record_type: "STAGE_0_WORK_ITEM_REGISTRATION"\n'
                    'registration_status: "PENDING_COORDINATOR_REGISTRATION"\n'
                    'date: "2026-12-01"\n'
                    'work_item_id: "AID-2026-002"\n'
                    'title: "Stage 0"\n'
                    "work_item:\n"
                    "  {}: null\n".format(key),
                    encoding="utf-8",
                )
                with self.assertRaisesRegex(
                    ValueError, "must be a non-null string scalar"
                ):
                    renderer._load_manifest(manifest, aid)

    def test_renderer_rejects_top_level_null_with_valid_nested_stage_zero_identity(self) -> None:
        aid = "AID-2026-002"
        directory = self.work_items / aid
        directory.mkdir()
        manifest = directory / "manifest.yaml"
        manifest.write_text(
            'record_type: "STAGE_0_WORK_ITEM_REGISTRATION"\n'
            'registration_status: "PENDING_COORDINATOR_REGISTRATION"\n'
            'date: "2026-12-01"\n'
            "work_item_id: null\n"
            "title: null\n"
            "work_item:\n"
            '  proposed_id: "AID-2026-002"\n'
            '  title: "Valid nested title"\n',
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "explicit top-level work_item_id"):
            renderer._load_manifest(manifest, aid)

    def test_renderer_rejects_empty_top_level_stage_zero_scalars_with_valid_nested_values(self) -> None:
        aid = "AID-2026-002"
        directory = self.work_items / aid
        directory.mkdir()
        manifest = directory / "manifest.yaml"
        for key in ("work_item_id", "title"):
            with self.subTest(key=key):
                manifest.write_text(
                    'record_type: "STAGE_0_WORK_ITEM_REGISTRATION"\n'
                    'registration_status: "PENDING_COORDINATOR_REGISTRATION"\n'
                    'date: "2026-12-01"\n'
                    "work_item_id: {}\n"
                    "title: {}\n"
                    "work_item:\n"
                    '  proposed_id: "AID-2026-002"\n'
                    '  title: "Valid nested title"\n'.format(
                        '""' if key == "work_item_id" else '"AID-2026-002"',
                        '""' if key == "title" else '"Valid top-level title"',
                    ),
                    encoding="utf-8",
                )
                with self.assertRaisesRegex(ValueError, "explicit top-level work_item_id|missing required identity fields"):
                    renderer._load_manifest(manifest, aid)

    def test_renderer_rejects_nested_null_with_valid_top_level_stage_zero_identity(self) -> None:
        aid = "AID-2026-002"
        directory = self.work_items / aid
        directory.mkdir()
        manifest = directory / "manifest.yaml"
        for key in ("proposed_id", "title"):
            with self.subTest(key=key):
                manifest.write_text(
                    'record_type: "STAGE_0_WORK_ITEM_REGISTRATION"\n'
                    'registration_status: "PENDING_COORDINATOR_REGISTRATION"\n'
                    'date: "2026-12-01"\n'
                    'work_item_id: "AID-2026-002"\n'
                    'title: "Valid top-level title"\n'
                    "work_item:\n"
                    "  proposed_id: {}\n"
                    "  title: {}\n".format(
                        "null" if key == "proposed_id" else '"AID-2026-002"',
                        "null" if key == "title" else '"Valid nested title"',
                    ),
                    encoding="utf-8",
                )
                with self.assertRaisesRegex(
                    ValueError, "must be a non-null string scalar"
                ):
                    renderer._load_manifest(manifest, aid)

    def test_stage_zero_nested_legacy_identity_is_accepted(self) -> None:
        aid = "AID-2026-002"
        directory = self.work_items / aid
        directory.mkdir()
        (directory / "manifest.yaml").write_text(
            'record_type: "STAGE_0_WORK_ITEM_REGISTRATION"\n'
            'registration_status: "PENDING_COORDINATOR_REGISTRATION"\n'
            'date: "2026-12-01"\n'
            'work_item:\n'
            '  proposed_id: "AID-2026-002"\n'
            '  title: "Nested Stage 0"\n', encoding="utf-8"
        )
        self.assertEqual(renderer._load_manifest(directory / "manifest.yaml", aid)["record_type"],
                         "STAGE_0_WORK_ITEM_REGISTRATION")

    def test_renderer_rejects_both_ordinary_identity_keys(self) -> None:
        aid = "AID-2026-002"
        directory = self.work_items / aid
        directory.mkdir()
        (directory / "manifest.yaml").write_text(
            "work_item_id: {}\naid: {}\n".format(aid, aid), encoding="utf-8"
        )
        with self.assertRaisesRegex(ValueError, "contains both work_item_id and aid"):
            renderer._load_manifest(directory / "manifest.yaml", aid)

    def test_renderer_rejects_non_allowlisted_aid_identity_key(self) -> None:
        aid = "AID-2026-002"
        directory = self.work_items / aid
        directory.mkdir()
        (directory / "manifest.yaml").write_text("aid: {}\n".format(aid), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "non-normative aid key"):
            renderer._load_manifest(directory / "manifest.yaml", aid)

    def test_load_manifest_accepts_unquoted_yaml_date(self) -> None:
        aid = "AID-2026-999"
        directory = self.work_items / aid
        directory.mkdir()
        manifest = directory / "manifest.yaml"
        manifest.write_text(
            "work_item_id: {}\n"
            "title: Valid title\n"
            "date: 2026-12-01\n".format(aid),
            encoding="utf-8",
        )
        self.assertEqual(
            renderer._load_manifest(manifest, aid)["date"],
            datetime.date(2026, 12, 1),
        )

    def test_load_manifest_rejects_non_scalar_title(self) -> None:
        aid = "AID-2026-999"
        directory = self.work_items / aid
        directory.mkdir()
        manifest = directory / "manifest.yaml"
        manifest.write_text(
            "work_item_id: {}\n"
            "title:\n"
            "  - malformed\n"
            "date: 2026-12-01\n".format(aid),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "title must be a YAML scalar"):
            renderer._load_manifest(manifest, aid)

    def test_renderer_accepts_allowlisted_aid_identity_key(self) -> None:
        aid = "AID-2026-023"
        directory = self.work_items / aid
        directory.mkdir()
        (directory / "manifest.yaml").write_text(
            "aid: {}\n"
            'title: "Legacy aid identity"\n'
            'date: "2026-12-01"\n'.format(aid),
            encoding="utf-8",
        )
        self.assertEqual(renderer._load_manifest(directory / "manifest.yaml", aid)["aid"], aid)

    def test_renderer_rejects_conflicting_stage_zero_identity_fields(self) -> None:
        aid = "AID-2026-002"
        directory = self.work_items / aid
        directory.mkdir()
        (directory / "manifest.yaml").write_text(
            'record_type: "STAGE_0_WORK_ITEM_REGISTRATION"\n'
            'registration_status: "PENDING"\ndate: "2026-12-01"\n'
            'work_item_id: "AID-2026-002"\ntitle: "Stage 0"\n'
            'work_item:\n  proposed_id: "AID-2026-003"\n', encoding="utf-8"
        )
        with self.assertRaisesRegex(ValueError, "conflicting work_item_id"):
            renderer._load_manifest(directory / "manifest.yaml", aid)


class GateTest(IndexFixture):
    def test_manifest_backed_directory_passes_without_physical_row(self) -> None:
        self.add_item("AID-2026-002", "Second item", "b" * 64)
        result = self.run_checker()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_duplicate_row_fails_traceability(self) -> None:
        index = self.read_index()
        duplicated = index + index.splitlines(keepends=True)[-1]
        self.write_index(duplicated)
        result = self.run_checker()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("duplicate INDEX entry", result.stdout)

    def test_manifest_identity_mutation_is_load_bearing(self) -> None:
        self.add_item("AID-2026-002", "Second item", "b" * 64)
        result = self.run_checker()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        helper = HERE / "traceability_helpers.py"
        with helper.open(encoding="utf-8") as handle:
            source = handle.read()
        needle = 'return "work_item_id={!r} does not match directory".format(manifest_id)'
        self.assertIn(needle, source)
        mutated = source.replace(needle, 'return "mutation"', 1)
        helper_copy = self.root / "traceability_helpers.py"
        helper_copy.write_text(mutated, encoding="utf-8")
        checker_copy = self.root / "mutated_check_traceability.py"
        checker_copy.write_text(CHECKER.read_text(encoding="utf-8"), encoding="utf-8")
        # A manifest-backed directory is accepted without an INDEX row, but
        # an identity mismatch remains a hard failure.
        manifest = self.work_items / "AID-2026-002" / "manifest.yaml"
        manifest.write_text(MANIFEST.format(
            aid="AID-2026-998", title="Second item", digest="b" * 64
        ), encoding="utf-8")
        real = self.run_checker(checker_copy)
        self.assertEqual(real.returncode, 1, real.stdout + real.stderr)
        output = real.stdout + real.stderr
        self.assertRegex(output, r"ERROR T-04 manifest .+ mutation(?:\r?\n|$)")
        summary_lines = [
            line for line in output.splitlines()
            if line.startswith("FAIL TRACEABILITY: ")
        ]
        self.assertEqual(len(summary_lines), 1, output)
        self.assertRegex(
            summary_lines[0],
            r"^FAIL TRACEABILITY: \d+ requirements / \d+ work items / "
            r"\d+ errors / \d+ warnings$",
        )
        self.assertTrue(output.rstrip().endswith(summary_lines[0]), output)
        self.assertNotIn("Traceback (most recent call last):", output)
        self.assertNotIn("ModuleNotFoundError", output)



class PruneTest(IndexFixture):
    """`--prune` drops phantom rows only, and only below its ceiling.

    A phantom row is a registration whose `AID-*` directory is gone. Before
    `--prune` the renderer only ever appended, so such a row was invisible to
    `--check`: both sides of the comparison came from the same append-only
    render.
    """

    def add_phantom(self, aid: str) -> None:
        self.write_index(self.read_index() + self.row(aid))

    def test_phantom_row_survives_the_default_render(self) -> None:
        self.add_phantom("AID-2026-999")
        text = self.read_index()
        self.assertEqual(renderer.render(self.root), text)

    def test_prune_drops_a_row_without_a_directory(self) -> None:
        self.add_phantom("AID-2026-999")
        pruned = renderer.render(self.root, prune=True)
        self.assertNotIn("AID-2026-999", pruned)
        self.assertIn("AID-2026-001", pruned)
        self.assertEqual(pruned, HEADER + ROW.format(
            aid="AID-2026-001", title="First item", digest="a" * 64))

    def test_prune_keeps_every_row_that_has_a_directory(self) -> None:
        self.add_item("AID-2026-002", "Second item", "b" * 64)
        self.add_phantom("AID-2026-999")
        pruned = renderer.render(self.root, prune=True)
        for aid in ("AID-2026-001", "AID-2026-002"):
            self.assertIn("[%s](%s/manifest.yaml)" % (aid, aid), pruned)
        self.assertNotIn("AID-2026-999", pruned)

    def test_prune_refuses_above_the_ceiling(self) -> None:
        for index in range(renderer.MAX_PRUNE_ROWS + 1):
            self.add_phantom("AID-2026-9%02d" % index)
        before = self.read_index()
        with self.assertRaises(renderer.PruneRefused):
            renderer.render(self.root, prune=True)
        self.assertEqual(self.run_main("--write", "--prune"), 3)
        self.assertEqual(self.read_index(), before)

    def test_prune_at_the_ceiling_is_allowed(self) -> None:
        phantoms = ["AID-2026-9%02d" % index
                    for index in range(renderer.MAX_PRUNE_ROWS)]
        for aid in phantoms:
            self.add_phantom(aid)
        pruned = renderer.render(self.root, prune=True)
        for aid in phantoms:
            self.assertNotIn(aid, pruned)

    def test_check_never_prunes(self) -> None:
        self.add_phantom("AID-2026-999")
        with self.assertRaises(SystemExit) as caught:
            self.run_main("--check", "--prune")
        self.assertEqual(caught.exception.code, 2)

    def test_prune_without_write_is_a_dry_run(self) -> None:
        self.add_phantom("AID-2026-999")
        before = self.read_index()
        self.assertEqual(self.run_main("--prune"), 1)
        self.assertEqual(self.read_index(), before)

    def test_write_prune_removes_the_row_on_disk(self) -> None:
        self.add_phantom("AID-2026-999")
        self.assertEqual(self.run_main("--write", "--prune"), 0)
        self.assertNotIn("AID-2026-999", self.read_index())


if __name__ == "__main__":
    unittest.main()
