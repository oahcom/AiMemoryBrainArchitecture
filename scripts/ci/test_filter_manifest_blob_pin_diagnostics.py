#!/usr/bin/env python3
"""Tests for filter_manifest_blob_pin_diagnostics.py."""

from __future__ import annotations

import contextlib
import io
import subprocess
import unittest
from unittest.mock import patch

import filter_manifest_blob_pin_diagnostics as target


OLD_SUMMARY = (
    "main=" + "a" * 40
    + " manifests=198 pins=562 ok=562"
    + " mismatch=0 path_missing=0"
    + " incomplete=0 unbound=0"
)

NEW_SUMMARY = OLD_SUMMARY + (
    " excluded=0 invalid=0 pins_checked=562"
)

POLICY_DIAGNOSTICS = (
    "HISTORICAL_REFERENCE_NOT_FOUND ref=abc",
    "CURRENT_REFERENCE_MISMATCH ref=abc",
    "REFERENCE_MODE_MISSING_OR_INVALID ref=abc",
)


class ClassifyTests(unittest.TestCase):

    def test_old_and_new_summary_are_ignored(self):
        self.assertEqual(target.classify(OLD_SUMMARY), "other")
        self.assertEqual(target.classify(NEW_SUMMARY), "other")
        self.assertEqual(
            target.classify("ledger_records=2"),
            "other",
        )

    def test_blob_diagnostics(self):
        cases = (
            "MISMATCH manifest=x",
            "INCOMPLETE manifest=x",
            "UNBOUND_BLOB_SHA256 manifest=x",
            "NON_BLOB manifest=x",
            "PATH_MISSING blob_sha path=x",
            "PATH_MISSING blob_sha256 path=x",
            "PATH_MISSING blob_bytes path=x",
            "PATH_MISSING bytes path=x",
        )

        for line in cases:
            with self.subTest(line=line):
                self.assertEqual(target.classify(line), "blob")

    def test_policy_diagnostics_are_blob_diagnostics(self):
        for line in POLICY_DIAGNOSTICS:
            with self.subTest(line=line):
                self.assertEqual(target.classify(line), "blob")

    def test_unresolved_diagnostics(self):
        self.assertEqual(
            target.classify("VIOLATION ledger record=x"),
            "unresolved",
        )

    def test_non_blob_path_missing_is_other(self):
        self.assertEqual(
            target.classify("PATH_MISSING path=x; declared=abc"),
            "other",
        )

    def test_unknown_output_is_none(self):
        self.assertIsNone(
            target.classify("SOMETHING_NEW diagnostic=x")
        )


class MainTests(unittest.TestCase):

    def run_filter(
        self,
        scope,
        stdout="",
        stderr="",
        returncode=0,
    ):
        proc = subprocess.CompletedProcess(
            args=["checker"],
            returncode=returncode,
            stdout=stdout,
            stderr=stderr,
        )

        output = io.StringIO()
        errors = io.StringIO()

        with (
            patch.object(target.subprocess, "run", return_value=proc),
            contextlib.redirect_stdout(output),
            contextlib.redirect_stderr(errors),
        ):
            rc = target.main(
                [
                    "--scope",
                    scope,
                    "--",
                    "python3",
                    "checker.py",
                ]
            )

        return rc, output.getvalue(), errors.getvalue()

    def test_new_summary_does_not_cause_incomplete(self):
        rc, output, errors = self.run_filter(
            "blob",
            stdout=NEW_SUMMARY + "\n",
            returncode=0,
        )

        self.assertEqual(rc, 0)
        self.assertEqual(output, "")
        self.assertEqual(errors, "")

    def test_old_summary_remains_supported(self):
        rc, output, errors = self.run_filter(
            "blob",
            stdout=OLD_SUMMARY + "\n",
            returncode=0,
        )

        self.assertEqual(rc, 0)
        self.assertEqual(errors, "")

    def test_policy_diagnostics_are_selected_by_blob_scope(self):
        rc, output, errors = self.run_filter(
            "blob",
            stdout="\n".join(POLICY_DIAGNOSTICS) + "\n",
            returncode=1,
        )

        self.assertEqual(rc, 1)
        self.assertEqual(
            output.splitlines(),
            list(POLICY_DIAGNOSTICS),
        )
        self.assertEqual(errors, "")

    def test_policy_diagnostics_do_not_leak_into_unresolved(self):
        rc, output, errors = self.run_filter(
            "unresolved",
            stdout="\n".join(POLICY_DIAGNOSTICS) + "\n",
            returncode=1,
        )

        self.assertEqual(rc, 0)
        self.assertEqual(output, "")
        self.assertEqual(errors, "")

    def test_selected_blob_diagnostic_returns_one(self):
        rc, output, errors = self.run_filter(
            "blob",
            stdout="MISMATCH manifest=x\n",
            returncode=1,
        )

        self.assertEqual(rc, 1)
        self.assertEqual(output, "MISMATCH manifest=x\n")
        self.assertEqual(errors, "")

    def test_selected_unresolved_diagnostic_returns_one(self):
        rc, output, errors = self.run_filter(
            "unresolved",
            stdout="VIOLATION ledger record=x\n",
            returncode=1,
        )

        self.assertEqual(rc, 1)
        self.assertEqual(
            output,
            "VIOLATION ledger record=x\n",
        )
        self.assertEqual(errors, "")

    def test_unknown_output_returns_two(self):
        rc, output, errors = self.run_filter(
            "blob",
            stdout="UNKNOWN diagnostic=x\n",
            returncode=1,
        )

        self.assertEqual(rc, 2)
        self.assertEqual(output, "")
        self.assertIn(
            "INCOMPLETE: checker emitted unclassified output",
            errors,
        )

    def test_exit_one_without_diagnostic_returns_two(self):
        rc, output, errors = self.run_filter(
            "blob",
            stdout=NEW_SUMMARY + "\n",
            returncode=1,
        )

        self.assertEqual(rc, 2)
        self.assertIn(
            "INCOMPLETE: checker exited 1 without a recognized diagnostic",
            errors,
        )

    def test_checker_exit_two_returns_two(self):
        rc, output, errors = self.run_filter(
            "blob",
            stdout=NEW_SUMMARY + "\n",
            returncode=2,
        )

        self.assertEqual(rc, 2)
        self.assertIn(
            "INCOMPLETE: checker exited 2",
            errors,
        )

    def test_stderr_diagnostics_are_not_lost(self):
        rc, output, errors = self.run_filter(
            "blob",
            stderr=POLICY_DIAGNOSTICS[0] + "\n",
            returncode=1,
        )

        self.assertEqual(rc, 1)
        self.assertEqual(
            output,
            POLICY_DIAGNOSTICS[0] + "\n",
        )
        self.assertEqual(errors, "")

    def test_missing_command_returns_two(self):
        output = io.StringIO()
        errors = io.StringIO()

        with (
            contextlib.redirect_stdout(output),
            contextlib.redirect_stderr(errors),
        ):
            rc = target.main(["--scope", "blob"])

        self.assertEqual(rc, 2)
        self.assertIn(
            "INCOMPLETE: missing checker command",
            errors.getvalue(),
        )

    def test_invalid_scope_is_rejected(self):
        for scope in ("invalid", "policy"):
            with self.subTest(scope=scope):
                with self.assertRaises(SystemExit) as caught:
                    target.main(
                        [
                            "--scope",
                            scope,
                            "--",
                            "python3",
                            "checker.py",
                        ]
                    )

                self.assertEqual(caught.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
