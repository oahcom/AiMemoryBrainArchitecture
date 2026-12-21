#!/usr/bin/env python3
"""Unit tests for scripts/ci/markdown_strip.py."""

from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import markdown_strip as ms


class MarkdownStripTests(unittest.TestCase):
    def test_fenced_code_blocks_unclosed_and_longer_closer(self) -> None:
        text = "before\n```md\ninside1\n````\nafter1\n~~~\ninside2\n~~~~~\nafter2\n```\nunclosed"
        self.assertEqual(ms.strip_markdown_blocks(text), ["before", "after1", "after2"])

    def test_indented_code_blocks_spaces_and_tabs(self) -> None:
        text = "    code1\n\tcode2\n\n    code3\nplain"
        self.assertEqual(ms.strip_markdown_blocks(text), ["", "plain"])

    def test_blockquote_and_lazy_continuation_and_breaks(self) -> None:
        text = "> quoted\nlazy line\n\ntop1\n> quoted2\n>\ntop2\n> quoted3\n1. list item\ntop3"
        self.assertEqual(ms.strip_markdown_blocks(text), ["", "top1", "top2", "1. list item", "top3"])

    def test_blockquote_list_lazy_continuation_and_nested_fence(self) -> None:
        # Unordered and ordered list items inside a blockquote keep lazy continuations stripped.
        self.assertEqual(ms.strip_markdown_blocks("> - item\nRemediates: #123"), [])
        self.assertEqual(ms.strip_markdown_blocks("> 1. item\nRemediates: #123"), [])
        # Deeper nested fence closes when returning to a shallower blockquote line,
        # preserving outer paragraph lazy-continuation stripping.
        self.assertEqual(ms.strip_markdown_blocks("> > ```\n> plain\nRemediates: #123"), [])
        # A blank line or top-level list item still breaks out of the blockquote.
        self.assertEqual(ms.strip_markdown_blocks("> - item\n\nRemediates: #123"), ["", "Remediates: #123"])
        self.assertEqual(ms.strip_markdown_blocks("> quoted3\n1. list item\ntop3"), ["1. list item", "top3"])

    def test_unicode_line_separators_do_not_split_lines(self) -> None:
        for sep in ("\u2028", "\u2029", "\u0085", "\x0b", "\x0c"):
            with self.subTest(sep=repr(sep)):
                # Inside a blockquote line, Unicode separator must NOT break out of blockquote.
                self.assertEqual(ms.strip_markdown_blocks(f"> quoted{sep}forged line"), [])
                # Inside an indented code block, Unicode separator must NOT break out.
                self.assertEqual(ms.strip_markdown_blocks(f"    code{sep}forged line"), [])
                # Inside a fenced block, Unicode separator must NOT close the fence.
                self.assertEqual(ms.strip_markdown_blocks(f"```\n```{sep}forged\nstill inside"), [])

    def test_parse_iso_calendar_date(self) -> None:
        self.assertEqual(ms.parse_iso_calendar_date("2026-12-13"), date(2026, 12, 13))
        for bad in ("2026-02-30", "2026-99-99", "2026-1-1", "2026-12-13T00:00:00", ""):
            with self.subTest(bad=bad):
                self.assertIsNone(ms.parse_iso_calendar_date(bad))


if __name__ == "__main__":
    unittest.main(verbosity=2)
