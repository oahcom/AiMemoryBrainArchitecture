"""Fixture tests for the docs/{en,zh-CN} mirror exception to the
outside-NORMATIVE_ROOTS addition rule.

The mirror exception is only about the existence of the normative source a
mirror renders: a newly added docs/en/<root>/... or docs/zh-CN/<root>/...
file must never be rejected when the corresponding <root>/... document
is real, and must still be rejected when it is not.
"""
import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().with_name("check_bilingual_docs.py")
SPEC = importlib.util.spec_from_file_location("check_bilingual_docs", SCRIPT_PATH)
if SPEC is None or SPEC.loader is None:
    raise ImportError(f"Cannot load module from {SCRIPT_PATH}")

MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

outside_root_additions = MODULE.outside_root_additions

ROOTS = {"00-governance", "06-memory-context", "14-ai-development"}


class MirrorExceptionFixtureTests(unittest.TestCase):
    """ROOT is redirected at a temporary tree so each fixture owns its files."""

    def setUp(self):
        self._saved_root = MODULE.ROOT
        self._temporary = tempfile.TemporaryDirectory()
        MODULE.ROOT = Path(self._temporary.name)

    def tearDown(self):
        MODULE.ROOT = self._saved_root
        self._temporary.cleanup()

    def _touch(self, relative):
        path = MODULE.ROOT / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# fixture\n", encoding="utf-8")

    def test_a_mirror_of_an_existing_root_source_is_allowed(self):
        # Fixture A: the root source is in the tree, the mirror is new.
        self._touch("06-memory-context/x.md")
        changed = {"docs/en/06-memory-context/x.md": "A"}

        self.assertEqual(outside_root_additions(changed, ROOTS), [])

    def test_a_mirror_of_a_root_source_added_in_this_change_is_allowed(self):
        # Fixture A': the root source arrives in the same PR; no file on disk yet.
        changed = {
            "06-memory-context/x.md": "A",
            "docs/zh-CN/06-memory-context/x.md": "A",
        }

        self.assertEqual(outside_root_additions(changed, ROOTS), [])

    def test_b_mirror_without_a_root_source_is_rejected(self):
        # Fixture B: 06-memory-context/x.md exists nowhere.
        changed = {"docs/en/06-memory-context/x.md": "A"}

        self.assertEqual(
            outside_root_additions(changed, ROOTS),
            ["docs/en/06-memory-context/x.md"],
        )

    def test_c_mirror_namespace_outside_normative_roots_is_rejected(self):
        # Fixture C: docs/en/notes/y.md -- notes is not a normative root.
        self._touch("notes/y.md")
        changed = {"docs/en/notes/y.md": "A"}

        self.assertEqual(
            outside_root_additions(changed, ROOTS),
            ["docs/en/notes/y.md"],
        )

    def test_d_non_mirror_addition_outside_roots_is_rejected(self):
        # Fixture D: an unrelated new Markdown file must still fail.
        self._touch("reviews/existing.md")
        changed = {
            "reviews/existing.md": "M",
            "reviews/new-review.md": "A",
        }

        self.assertEqual(
            outside_root_additions(changed, ROOTS),
            ["reviews/new-review.md"],
        )

    def test_mirror_of_a_root_source_without_the_mirror_subpath_is_rejected(self):
        # The mirror must resolve to the exact source-relative path.
        self._touch("06-memory-context/x.md")
        changed = {"docs/en/06-memory-context/different.md": "A"}

        self.assertEqual(
            outside_root_additions(changed, ROOTS),
            ["docs/en/06-memory-context/different.md"],
        )


if __name__ == "__main__":
    unittest.main()
