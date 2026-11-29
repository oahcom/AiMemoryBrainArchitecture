#!/usr/bin/env python3
"""Pure-function tests for the Markdown link integrity ratchet."""

import tempfile
import unittest
from pathlib import Path

from scripts.ci.check_markdown_link_integrity import (
    check_ratchet,
    dangling_references,
    extract_markdown_references,
    read_baseline,
    resolve_markdown_target,
)


class MarkdownExtractionTests(unittest.TestCase):

    def test_fenced_code_links_are_ignored(self):
        markdown = (
            "```markdown\n"
            "[ignored](missing.md)\n"
            "```\n"
            "~~~text\n"
            "[also ignored](missing2.md)\n"
            "~~~\n"
            "[real](present.md)\n"
        )
        self.assertEqual(
            extract_markdown_references(markdown),
            {"present.md"},
        )

    def test_inline_code_links_are_ignored(self):
        markdown = (
            "A `[ignored](missing.md)` example.\n"
            "Another ``[ignored](missing2.md)`` example.\n"
            "[real](present.md)\n"
        )
        self.assertEqual(
            extract_markdown_references(markdown),
            {"present.md"},
        )

    def test_external_and_template_targets_are_skipped(self):
        markdown = (
            "[http](https://example.com/a.md)\n"
            "[https](http://example.com/a.md)\n"
            "[mail](mailto:test@example.com)\n"
            "[anchor](#anchor)\n"
            "[template](<template>)\n"
            "[placeholder]({target})\n"
            "[real](missing.md)\n"
        )
        files = {"source.md"}
        directories = set()
        findings = dangling_references(
            {"source.md": markdown}, files, directories
        )
        self.assertEqual(
            findings,
            {"source.md\tmissing.md"},
        )

    def test_unquoted_trailing_text_is_not_a_link(self):
        markdown = (
            "Write it as [file name](documentation-gaps 里) in prose.\n"
            "[quoted](missing.md \"title\")\n"
            "[single](missing2.md 'title')\n"
            "[paren](missing3.md (title))\n"
        )
        self.assertEqual(
            extract_markdown_references(markdown),
            {"missing.md", "missing2.md", "missing3.md"},
        )

    def test_reference_definitions_are_extracted(self):
        markdown = (
            "[example]: missing.md \"title\"\n"
            "[another]: <missing2.md>\n"
        )
        self.assertEqual(
            extract_markdown_references(markdown),
            {"missing.md", "missing2.md"},
        )


class PathResolutionTests(unittest.TestCase):

    def test_relative_path_uses_reference_directory(self):
        files = {
            "a/target.md",
            "b/source.md",
        }
        directories = {"a", "b"}

        self.assertIsNone(
            resolve_markdown_target(
                "a/source.md", "target.md", files, directories
            )
        )
        self.assertEqual(
            resolve_markdown_target(
                "b/source.md", "target.md", files, directories
            ),
            "b/target.md",
        )

    def test_escape_from_repository_root_is_dangling(self):
        self.assertEqual(
            resolve_markdown_target(
                "a/b/source.md",
                "../../../outside.md",
                set(),
                {"a", "a/b"},
            ),
            "../outside.md",
        )

    def test_root_relative_path_uses_repository_root(self):
        self.assertIsNone(
            resolve_markdown_target(
                "a/source.md",
                "/target.md",
                {"target.md"},
                {"a"},
            )
        )

    def test_query_fragment_and_percent_encoding(self):
        self.assertIsNone(
            resolve_markdown_target(
                "docs/source.md",
                "../target%20file.md?mode=1#section",
                {"target file.md"},
                {"docs"},
            )
        )


class RatchetTests(unittest.TestCase):

    def test_new_dangling_reference_is_reported(self):
        errors = check_ratchet(
            {"a.md\tnew.md"},
            {"a.md\told.md"},
        )
        self.assertEqual(len(errors), 2)
        self.assertTrue(
            any("new dangling Markdown reference" in item for item in errors)
        )
        self.assertTrue(
            any("remove it from the baseline" in item for item in errors)
        )

    def test_existing_dangling_reference_passes(self):
        entry = "a.md\tmissing.md"
        self.assertEqual(
            check_ratchet({entry}, {entry}),
            [],
        )

    def test_disappeared_baseline_entry_is_reported(self):
        errors = check_ratchet(
            set(),
            {"a.md\tmissing.md"},
        )
        self.assertEqual(len(errors), 1)
        self.assertIn("remove it from the baseline", errors[0])

    def test_empty_baseline_is_incomplete(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.txt"
            path.write_text("", encoding="utf-8")
            entries, error = read_baseline(path)
            self.assertIsNone(entries)
            self.assertIn("empty", error)

    def test_missing_baseline_is_incomplete(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.txt"
            entries, error = read_baseline(path)
            self.assertIsNone(entries)
            self.assertIn("missing", error)

    def test_duplicate_baseline_is_incomplete(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.txt"
            path.write_text(
                "a.md\tmissing.md\n"
                "a.md\tmissing.md\n",
                encoding="utf-8",
            )
            entries, error = read_baseline(path)
            self.assertIsNone(entries)
            self.assertIn("duplicate", error)

    def test_valid_baseline_is_read(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.txt"
            path.write_text(
                "a.md\tmissing.md\n"
                "b.md\tother.md\n",
                encoding="utf-8",
            )
            entries, error = read_baseline(path)
            self.assertIsNone(error)
            self.assertEqual(
                entries,
                {"a.md\tmissing.md", "b.md\tother.md"},
            )


if __name__ == "__main__":
    unittest.main()
