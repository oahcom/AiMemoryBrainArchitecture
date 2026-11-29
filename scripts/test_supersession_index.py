#!/usr/bin/env python3
"""Self-tests for the generated supersession index gate."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve().with_name(
    "supersession_index.py"
)

SPEC = importlib.util.spec_from_file_location(
    "supersession_index",
    SCRIPT_PATH,
)
if SPEC is None or SPEC.loader is None:
    raise ImportError(f"Cannot load module from {SCRIPT_PATH}")

MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class SupersessionIndexTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

        # collect_governed() includes this individually governed file.
        # Omitting it would make the scan incomplete, not empty.
        (self.root / "docs/governance").mkdir(parents=True)
        (
            self.root / "docs/governance/documentation-gaps.md"
        ).write_text(
            "# Documentation gaps\n",
            encoding="utf-8",
        )

        (self.root / "14-ai-development").mkdir(parents=True)
        (self.root / ".governance").mkdir(parents=True)

    def tearDown(self):
        self.temp.cleanup()

    def document(self, name, targets=None):
        path = self.root / "14-ai-development" / name
        path.parent.mkdir(parents=True, exist_ok=True)

        if targets is None:
            target_yaml = "      supersedes: []\n"
        else:
            target_yaml = "      supersedes:\n"
            for target in targets:
                target_yaml += f'        - "{target}"\n'

        content = (
            "---\n"
            "document_metadata:\n"
            "  lifecycle:\n"
            "    supersession:\n"
            f"{target_yaml}"
            "---\n"
            f"# {name}\n"
        )

        path.write_text(content, encoding="utf-8")
        return path

    def write_plain_file(self, rel):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# Target\n", encoding="utf-8")
        return path

    def run_gate(self, *args):
        stdout = io.StringIO()
        stderr = io.StringIO()

        with (
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            status = MODULE.main([
                *args,
                "--root",
                str(self.root),
            ])

        return status, stdout.getvalue(), stderr.getvalue()

    def artifact(self):
        return self.root / MODULE.ARTIFACT_REL

    def read_artifact(self):
        return json.loads(self.artifact().read_text(encoding="utf-8"))

    def write_artifact(self, value):
        self.artifact().write_text(
            json.dumps(
                value,
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )

    def test_empty_supersession_index(self):
        self.document("current.md")
        self.document("other.md")

        # Verify the fixture really gives a complete governed scan.
        files, problems = MODULE.dm.collect_governed(self.root)
        self.assertEqual(problems, [])
        self.assertGreaterEqual(len(files), 3)

        status, stdout, stderr = self.run_gate("--write")

        self.assertEqual(status, 0, stderr)
        self.assertIn("PASS", stdout)

        index = self.read_artifact()
        self.assertEqual(index["index_version"], MODULE.INDEX_VERSION)
        self.assertEqual(index["superseded_by"], {})
        self.assertEqual(
            set(index),
            {"marker", "index_version", "superseded_by"},
        )

        status, stdout, stderr = self.run_gate("--check")
        self.assertEqual(status, 0, stderr)
        self.assertIn("PASS", stdout)

    def test_new_declaration_without_regeneration_fails(self):
        self.write_plain_file("14-ai-development/old.md")
        successor = self.document("new.md")

        status, _, stderr = self.run_gate("--write")
        self.assertEqual(status, 0, stderr)

        successor.write_text(
            successor.read_text(encoding="utf-8").replace(
                "      supersedes: []\n",
                '      supersedes:\n        - '
                '"14-ai-development/old.md"\n',
            ),
            encoding="utf-8",
        )

        status, stdout, stderr = self.run_gate("--check")

        self.assertEqual(status, 1)
        diagnostic = stdout + stderr
        self.assertIn(
            "missing in artifact: "
            "14-ai-development/new.md supersedes "
            "14-ai-development/old.md",
            diagnostic,
        )

    def test_nonexistent_target_fails_artifact_consistency(self):
        # This is artifact/tree consistency, not a duplicate DM-13 rule.
        # DM-13 checks target existence, self-reference and cycles earlier
        # in the same document-management job.
        missing = "14-ai-development/does-not-exist.md"
        self.document("new.md", [missing])

        status, _, stderr = self.run_gate("--write")
        self.assertEqual(status, 0, stderr)

        status, stdout, stderr = self.run_gate("--check")

        self.assertEqual(status, 1)
        self.assertIn(missing, stdout + stderr)
        self.assertIn("ordinary repository file", stdout + stderr)

    def test_consistent_artifact_passes(self):
        target = "14-ai-development/old.md"
        self.write_plain_file(target)
        self.document("new.md", [target])

        status, _, stderr = self.run_gate("--write")
        self.assertEqual(status, 0, stderr)

        status, stdout, stderr = self.run_gate("--check")
        self.assertEqual(status, 0, stderr)
        self.assertIn("PASS", stdout)

    def test_reverse_projection_and_stable_order(self):
        target = "14-ai-development/old.md"
        self.write_plain_file(target)

        self.document("z-successor.md", [target])
        self.document("a-successor.md", [target])

        status, _, stderr = self.run_gate("--write")
        self.assertEqual(status, 0, stderr)

        index = self.read_artifact()

        self.assertEqual(
            index["superseded_by"][target],
            [
                "14-ai-development/a-successor.md",
                "14-ai-development/z-successor.md",
            ],
        )

        self.assertEqual(
            set(index),
            {"marker", "index_version", "superseded_by"},
        )

    def test_write_is_idempotent_and_deterministic(self):
        target = "14-ai-development/old.md"
        self.write_plain_file(target)

        self.document("z-successor.md", [target])
        self.document("a-successor.md", [target])

        status, _, stderr = self.run_gate("--write")
        self.assertEqual(status, 0, stderr)
        first = self.artifact().read_bytes()

        status, _, stderr = self.run_gate("--write")
        self.assertEqual(status, 0, stderr)
        second = self.artifact().read_bytes()

        self.assertEqual(first, second)

    def test_manual_successor_edit_is_reported(self):
        target = "14-ai-development/old.md"
        self.write_plain_file(target)
        self.document("new.md", [target])

        status, _, stderr = self.run_gate("--write")
        self.assertEqual(status, 0, stderr)

        index = self.read_artifact()
        index["superseded_by"][target] = [
            "14-ai-development/changed.md"
        ]
        self.write_artifact(index)

        status, stdout, stderr = self.run_gate("--check")

        self.assertEqual(status, 1)
        diagnostic = stdout + stderr
        self.assertIn(
            "missing in artifact: "
            "14-ai-development/new.md supersedes "
            "14-ai-development/old.md",
            diagnostic,
        )
        self.assertIn(
            "extra in artifact: "
            "14-ai-development/changed.md supersedes "
            "14-ai-development/old.md",
            diagnostic,
        )

    def test_missing_artifact_fails_closed(self):
        self.document("current.md")

        status, stdout, stderr = self.run_gate("--check")

        self.assertEqual(status, 1)
        diagnostic = stdout + stderr
        self.assertIn("artifact absent", diagnostic)
        self.assertIn(MODULE.ARTIFACT_REL, diagnostic)
        self.assertIn(MODULE.FIX_COMMAND, diagnostic)

    def test_unrelated_governed_document_change_does_not_fail(self):
        target = "14-ai-development/old.md"
        self.write_plain_file(target)
        self.document("successor.md", [target])

        status, _, stderr = self.run_gate("--write")
        self.assertEqual(status, 0, stderr)

        # Add a governed Markdown document with no supersedes declaration.
        # The generated relationship set is unchanged, so --check must pass
        # without regenerating the artifact.
        self.document("unrelated.md")

        status, stdout, stderr = self.run_gate("--check")

        self.assertEqual(status, 0, stderr)
        self.assertIn("PASS", stdout)

    def test_extra_artifact_successor_without_tree_declaration_fails(self):
        target = "14-ai-development/old.md"
        self.write_plain_file(target)

        self.document("declared-successor.md", [target])
        self.document("undeclared-successor.md")

        status, _, stderr = self.run_gate("--write")
        self.assertEqual(status, 0, stderr)

        index = self.read_artifact()

        # Preserve the legitimate successor and add one extra successor
        # whose file exists but whose frontmatter declares no such relation.
        index["superseded_by"][target].append(
            "14-ai-development/undeclared-successor.md"
        )
        self.write_artifact(index)

        status, stdout, stderr = self.run_gate("--check")

        self.assertEqual(status, 1)
        diagnostic = stdout + stderr

        self.assertIn(
            "extra in artifact: "
            "14-ai-development/undeclared-successor.md supersedes "
            "14-ai-development/old.md",
            diagnostic,
        )
        self.assertNotIn("missing in artifact", diagnostic)

    def test_legacy_version_one_artifact_fails_closed(self):
        target = "14-ai-development/old.md"
        self.write_plain_file(target)
        self.document("successor.md", [target])

        status, _, stderr = self.run_gate("--write")
        self.assertEqual(status, 0, stderr)

        legacy_artifact = {
            "declarations": 1,
            "governed_documents": 3,
            "index_version": 1,
            "marker": MODULE.MARKER,
            "superseded_by": {
                target: ["14-ai-development/successor.md"],
            },
            "supersedes": {
                "14-ai-development/successor.md": [target],
            },
        }
        self.write_artifact(legacy_artifact)

        status, stdout, stderr = self.run_gate("--check")

        self.assertEqual(status, 1)
        diagnostic = stdout + stderr
        self.assertIn("unsupported index_version 1", diagnostic)
        self.assertIn("expected 2", diagnostic)
        self.assertIn(MODULE.FIX_COMMAND, diagnostic)


if __name__ == "__main__":
    unittest.main(verbosity=2)
