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

PROMPT_SNAPSHOT_DIAGNOSTIC = (
    "PATH_MISSING prompt_snapshot "
    "path=14-ai-development/work-items/AID-2026-429/prompt.md "
    "field=executed_prompt_snapshot_file"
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
        """#1350: retain only the declared blob diagnostic families."""
        cases = (
            "MISMATCH manifest=x",
            "UNBOUND_BLOB_SHA256 manifest=x",
            "PATH_MISSING blob_sha path=x",
            "PATH_MISSING blob_sha256 path=x",
            "PATH_MISSING blob_bytes path=x",
            "PATH_MISSING bytes path=x",
            PROMPT_SNAPSHOT_DIAGNOSTIC,
        )

        for line in cases:
            with self.subTest(line=line):
                self.assertEqual(target.classify(line), "blob")

    def test_prompt_snapshot_path_missing_is_blob_diagnostic(self):
        self.assertEqual(
            target.classify(PROMPT_SNAPSHOT_DIAGNOSTIC),
            "blob",
        )

    def test_bare_incomplete_fails_closed_not_ledger_debt(self):
        """#1350: bare INCOMPLETE means an unfinished check, not ratchet debt."""
        self.assertIsNone(
            target.classify("INCOMPLETE manifest=x"),
        )

    def test_incomplete_unresolved_is_unresolved_ratchet_debt(self):
        self.assertEqual(
            target.classify(
                "INCOMPLETE UNRESOLVED(manifest=x field=y classification=UNRESOLVED reason=LOCATOR_MISSING)"
            ),
            "unresolved",
        )

    def test_non_blob_is_other_per_1350_not_in_failure_ledger(self):
        """#1350: NON_BLOB is counted independently, not in the failure ledger."""
        self.assertEqual(
            target.classify("NON_BLOB manifest=x"),
            "other",
        )

    def test_policy_diagnostics_are_blob_diagnostics(self):
        for line in POLICY_DIAGNOSTICS:
            with self.subTest(line=line):
                self.assertEqual(target.classify(line), "blob")

    def test_ledger_violation_fails_closed_not_ratchet_debt(self):
        """A ledger violation must fail closed, never become ratchet debt."""
        self.assertIsNone(
            target.classify("VIOLATION ledger record=x"),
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

    def test_prompt_snapshot_diagnostic_is_selected_by_blob_scope(self):
        rc, output, errors = self.run_filter(
            "blob",
            stdout=PROMPT_SNAPSHOT_DIAGNOSTIC + "\n",
            returncode=1,
        )

        self.assertEqual(rc, 1)
        self.assertEqual(
            output,
            PROMPT_SNAPSHOT_DIAGNOSTIC + "\n",
        )
        self.assertEqual(errors, "")

    def test_prompt_snapshot_diagnostic_does_not_leak_into_unresolved(self):
        rc, output, errors = self.run_filter(
            "unresolved",
            stdout=PROMPT_SNAPSHOT_DIAGNOSTIC + "\n",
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

    def test_ledger_violation_fails_closed_with_exit_two(self):
        """A ledger violation is unclassified and must fail closed."""
        rc, output, errors = self.run_filter(
            "unresolved",
            stdout="VIOLATION ledger record=x\n",
            returncode=1,
        )

        self.assertEqual(rc, 2)
        self.assertEqual(output, "")
        self.assertIn(
            "VIOLATION ledger record=x",
            errors,
        )
        self.assertIn(
            "INCOMPLETE: checker emitted unclassified output",
            errors,
        )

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
