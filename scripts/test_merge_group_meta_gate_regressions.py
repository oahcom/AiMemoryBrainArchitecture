#!/usr/bin/env python3
"""Meta-gate regression coverage added by historical PR #3976.

These six GateTest cases exercise #3976's merge_group YAML AST and path/name
bypass guards. They are kept in a separate module so the historical replay can
preserve them on both the release branch and main without deleting any tests.
"""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

import test_check_required_contexts_merge_group as _base

gate = _base.gate
DOC = _base.DOC


class MergeGroupMetaGateRegressions(unittest.TestCase):
    def run_gate(
        self,
        files: dict[str, str],
        protection: list[str] | None = None,
        fetch_error: Exception | None = None,
    ) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "14-ai-development").mkdir()
            (root / "14-ai-development/PR-GOVERNANCE-001.md").write_text(
                DOC, encoding="utf-8"
            )
            (root / ".github/workflows").mkdir(parents=True)
            for name, text in files.items():
                (root / ".github/workflows" / name).write_text(
                    textwrap.dedent(text), encoding="utf-8"
                )
            error = io.StringIO()
            with contextlib.redirect_stderr(error):
                if fetch_error is not None:
                    with mock.patch.object(
                        gate, "fetch_protected_contexts", side_effect=fetch_error
                    ):
                        code = gate.main(root)
                else:
                    code = gate.main(root, protection=protection)
            return code, error.getvalue()

    def test_pull_request_paths_bypass_is_rejected(self):
        wf = """\
        name: Bypass
        on:
          pull_request:
            paths:
              - "docs/**"
          merge_group:
            types: [checks_requested]
        jobs:
          gate:
            name: Gate one
            runs-on: ubuntu-latest
            steps:
              - run: "true"
        """
        code, error = self.run_gate({"bypass.yml": wf}, protection=["Gate one"])
        self.assertEqual(code, 1, error)
        self.assertIn("paths", error)

    def test_pull_request_paths_ignore_bypass_is_rejected(self):
        wf = """\
        name: BypassIgnore
        on:
          pull_request:
            paths-ignore:
              - "**.md"
          merge_group:
            types: [checks_requested]
        jobs:
          gate:
            name: Gate one
            runs-on: ubuntu-latest
            steps:
              - run: "true"
        """
        code, error = self.run_gate({"bypass.yml": wf}, protection=["Gate one"])
        self.assertEqual(code, 1, error)
        self.assertIn("paths-ignore", error)

    def test_constant_false_if_is_rejected(self):
        for expr in ("false", "${{ false }}", "${{ 1 == 2 }}", "${{ false && github.ref == 'main' }}"):
            with self.subTest(expr=expr):
                wf = f"""\
                name: ConstFalse
                on:
                  pull_request:
                  merge_group:
                    types: [checks_requested]
                jobs:
                  gate:
                    name: Gate one
                    if: {expr}
                    runs-on: ubuntu-latest
                    steps:
                      - run: "true"
                """
                code, error = self.run_gate({"const_false.yml": wf}, protection=["Gate one"])
                self.assertEqual(code, 1, error)
                self.assertIn("constant-false", error)

    def test_duplicate_job_display_name_is_rejected(self):
        wf = """\
        name: DupName
        on:
          pull_request:
          merge_group:
            types: [checks_requested]
        jobs:
          real_gate:
            name: Gate one
            runs-on: ubuntu-latest
            steps:
              - run: "true"
          dummy_gate:
            name: Gate one
            runs-on: ubuntu-latest
            steps:
              - run: "true"
        """
        code, error = self.run_gate({"dup.yml": wf}, protection=["Gate one"])
        self.assertEqual(code, 1, error)
        self.assertIn("duplicate job display name", error)

    def test_duplicate_job_key_is_rejected(self):
        wf = """\
        name: DupKey
        on:
          pull_request:
          merge_group:
            types: [checks_requested]
        jobs:
          gate:
            name: Gate one
            runs-on: ubuntu-latest
            steps:
              - run: "true"
          gate:
            name: Gate two
            runs-on: ubuntu-latest
            steps:
              - run: "true"
        """
        code, error = self.run_gate({"dup_key.yml": wf}, protection=["Gate one"])
        self.assertEqual(code, 1, error)
        self.assertIn("duplicate job key", error)

    def test_malformed_yaml_is_incomplete(self):
        wf = "on: [pull_request\njobs:\n  gate:\n"
        code, error = self.run_gate({"bad.yml": wf}, protection=["Gate one"])
        self.assertEqual(code, 2, error)
        self.assertIn("YAML parse failure", error)


if __name__ == "__main__":
    unittest.main()
