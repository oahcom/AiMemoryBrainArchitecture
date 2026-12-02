#!/usr/bin/env python3
"""Tests for scripts/render_work_item_index.py and the INDEX gate it feeds.

The renderer is only worth its bytes if the tree it renders is also the tree
the existing `check_traceability.py --index-only` refuses when it drifts, so
the last two tests drive that checker as a subprocess and the mutation test
proves the fixture would catch a checker that stopped refusing.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECKER = HERE / "check_traceability.py"
RENDERER = HERE / "render_work_item_index.py"

sys.path.insert(0, str(HERE))
import render_work_item_index as renderer  # noqa: E402

HEADER = """---
role: index
---

# AI Work Items Index

"""

MANIFEST = """work_item_id: {aid}
title: "{title}"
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
        )

    def run_renderer(self, *args: str):
        return subprocess.run(
            [sys.executable, str(RENDERER), *args],
            cwd=str(self.root),
            capture_output=True,
            text=True,
        )

    def run_main(self, *argv: str) -> int:
        """Drive the CLI from the fixture root; `main()` reads `Path.cwd()`."""
        previous = os.getcwd()
        os.chdir(self.root)
        try:
            return renderer.main(list(argv))
        finally:
            os.chdir(previous)

    def row(self, aid: str) -> str:
        return ROW.format(aid=aid, title="Phantom", digest="c" * 64)


class RenderTest(IndexFixture):
    def test_unchanged_tree_renders_byte_identical(self) -> None:
        self.assertEqual(renderer.render(self.root), self.read_index())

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

    def test_render_is_idempotent(self) -> None:
        self.add_item("AID-2026-002", "Second item", "b" * 64)
        once = renderer.render(self.root)
        self.write_index(once)
        self.assertEqual(renderer.render(self.root), once)


class ConflictMarkerCheckTest(IndexFixture):
    """`--check` refuses a file that still has merge conflict markers.

    #2177 shipped 11 marker lines and every gate stayed green until #2239, so
    these tests pin the failure mode, its line number, and the absence of a
    false positive on the same characters inside a cell.
    """

    MARKER_LINE = 7  # HEADER is six lines, so the seventh is ours

    def write_index_with_marker(self, marker: str) -> None:
        self.write_index(
            HEADER
            + marker
            + "\n"
            + ROW.format(aid="AID-2026-001", title="First item", digest="a" * 64)
        )

    def test_clean_index_passes(self) -> None:
        result = self.run_renderer("--check")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_ours_marker_fails_and_reports_line(self) -> None:
        self.write_index_with_marker("<<<<<<< HEAD")
        result = self.run_renderer("--check")
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(":%d:" % self.MARKER_LINE, result.stdout)
        self.assertIn("<<<<<<< HEAD", result.stdout)

    def test_equals_marker_fails_with_trailing_space(self) -> None:
        self.write_index_with_marker("=======   ")
        result = self.run_renderer("--check")
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(":%d:" % self.MARKER_LINE, result.stdout)

    def test_theirs_marker_fails_with_label(self) -> None:
        self.write_index_with_marker(">>>>>>> abc123 (msg)")
        result = self.run_renderer("--check")
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(":%d:" % self.MARKER_LINE, result.stdout)

    def test_inline_marker_characters_are_not_reported(self) -> None:
        row = ROW.format(aid="AID-2026-001", title="First item",
                         digest="a" * 64).replace(
            "hand-written editorial prose",
            "prose containing <<<<<<< and ======= inline",
        )
        self.write_index(HEADER + row)
        result = self.run_renderer("--check")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_write_is_byte_identical_on_a_clean_tree(self) -> None:
        path = self.work_items / "INDEX.md"
        before = path.read_bytes()
        result = self.run_renderer("--write")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(path.read_bytes(), before)


class GateTest(IndexFixture):
    def test_missing_row_fails_traceability(self) -> None:
        self.add_item("AID-2026-002", "Second item", "b" * 64)
        result = self.run_checker()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("exists on disk but is not indexed", result.stdout)

    def test_duplicate_row_fails_traceability(self) -> None:
        index = self.read_index()
        duplicated = index + index.splitlines(keepends=True)[-1]
        self.write_index(duplicated)
        result = self.run_checker()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("duplicate INDEX entry", result.stdout)

    def test_missing_row_mutation_is_load_bearing(self) -> None:
        """Mask the missing-row error and the same tree must stop failing."""
        self.add_item("AID-2026-002", "Second item", "b" * 64)
        real = self.run_checker()
        self.assertEqual(real.returncode, 1)

        with CHECKER.open(encoding="utf-8") as handle:
            source = handle.read()
        needle = '"T-04 manifest {} exists on disk but is not indexed"'
        self.assertIn(needle, source, "checker text moved; update this test")
        mutated = source.replace(needle, '"T-04 manifest {} (mutation)"')
        mutated = mutated.replace(
            "if aid not in index_entries:", "if False:", 1
        )
        checker_copy = self.root / "mutated_check_traceability.py"
        checker_copy.write_text(mutated, encoding="utf-8")

        masked = self.run_checker(checker_copy)
        self.assertEqual(
            masked.returncode, 0,
            "mutation did not take effect: the test would pass on a lazy check",
        )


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
