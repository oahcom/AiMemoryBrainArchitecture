#!/usr/bin/env python3
"""Tests for check_work_item_placeholders.py, including counterexamples.

Each case builds a throwaway tree and asserts the exit code, so the gate cannot
pass by never firing. The negative cases pin the ceiling as well: a diff hunk
header and a placeholder embedded in prose are not value slots.
"""
from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_work_item_placeholders as gate  # noqa: E402

WORK_ITEMS = Path("14-ai-development/work-items")


def run(root: Path) -> int:
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return gate.main(["--root", str(root)])


class PlaceholderGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / WORK_ITEMS / "AID-TEST").mkdir(parents=True)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write(self, name: str, text: str) -> None:
        (self.root / WORK_ITEMS / "AID-TEST" / name).write_text(text, encoding="utf-8")

    def test_placeholder_session_value_is_rejected(self) -> None:
        self.write("session-evidence.md", "## implementing_ai_session\n\n`@@SESSION@@`\n")
        self.assertEqual(run(self.root), 1)

    def test_inline_key_placeholder_is_rejected(self) -> None:
        self.write("session-evidence.md", "implementing_ai_session: @@SESSION@@\n")
        self.assertEqual(run(self.root), 1)

    def test_placeholder_in_prompt_is_rejected(self) -> None:
        self.write("prompt-v1.md", "implementing_ai_session: `@@SESSION_ID@@`\n")
        self.assertEqual(run(self.root), 1)

    def test_resolved_value_passes(self) -> None:
        self.write(
            "session-evidence.md",
            "## implementing_ai_session\n\nimplementing_ai_session: 6b0e7b83-580c-83ec-b0fb-7cab7a335e60\n",
        )
        self.assertEqual(run(self.root), 0)

    def test_diff_hunk_header_is_not_a_placeholder(self) -> None:
        self.write("session-evidence.md", "```diff\n@@ -387,7 +387,7 @@ def check(\n```\n")
        self.assertEqual(run(self.root), 0)

    def test_prose_protocol_token_is_not_a_value_slot(self) -> None:
        self.write(
            "prompt-v1.md",
            "- Each file starts with `@@FILE@@ <repo-relative-path>`\n",
        )
        self.assertEqual(run(self.root), 0)

    def test_missing_work_items_directory_is_incomplete(self) -> None:
        empty = self.root / "empty"
        empty.mkdir()
        self.assertEqual(run(empty), 2)

    def test_violation_message_names_file_and_line(self) -> None:
        text = "# t\n\nx\n\n`@@OWNER@@`\n"
        found = gate.violations_in(Path("14-ai-development/work-items/AID-TEST/session-evidence.md"), text)
        self.assertEqual(len(found), 1)
        self.assertIn("session-evidence.md:5", found[0])


if __name__ == "__main__":
    unittest.main()
