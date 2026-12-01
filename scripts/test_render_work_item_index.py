#!/usr/bin/env python3
"""Tests for scripts/render_work_item_index.py and the INDEX gate it feeds.

The renderer is only worth its bytes if the tree it renders is also the tree
the existing `check_traceability.py --index-only` refuses when it drifts, so
the last two tests drive that checker as a subprocess and the mutation test
proves the fixture would catch a checker that stopped refusing.
"""

from __future__ import annotations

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


if __name__ == "__main__":
    unittest.main()
