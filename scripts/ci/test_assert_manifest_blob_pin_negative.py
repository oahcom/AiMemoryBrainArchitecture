#!/usr/bin/env python3
"""Tests for the immutable phase-one manifest blob-pin negative assertion."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = (
    Path(__file__).resolve().parent
    / "assert_manifest_blob_pin_negative.py"
)

COMMIT = "9a2063ae1fa5d905b3817cd4eddba065a06daa73"

SUMMARY = (
    "manifests=108 candidate_instances=168 verified=82 mismatch=86 "
    "path_missing=0 unresolved=0 non_blob=0 unclassified=0"
)
CLASSIFICATION_CONSERVATION = (
    "conservation_classifications=168=82+86+0+0+0+0"
)
OCCURRENCE_CONSERVATION = (
    "conservation_occurrences=NOT_APPLICABLE_PHASE_ONE"
)
SILENT_LINE = (
    "silent=0 duplicate_classifications=0 duplicate_occurrence_ids=0"
)


class NegativeAssertionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        checker_dir = self.root / "scripts" / "ci"
        checker_dir.mkdir(parents=True)
        self.checker = checker_dir / "check_manifest_blob_pins.py"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write_checker(self, body: str) -> None:
        self.checker.write_text(body, encoding="utf-8")

    def run_assertion(self, commit: str = COMMIT) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--commit",
                commit,
                "--root",
                str(self.root),
            ],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    def valid_negative_checker(self) -> str:
        lines = [
            "#!/usr/bin/env python3",
            "import sys",
            f"print({SUMMARY!r})",
            f"print({CLASSIFICATION_CONSERVATION!r})",
            f"print({OCCURRENCE_CONSERVATION!r})",
            f"print({SILENT_LINE!r})",
        ]
        lines.extend(
            "print("
            f"'MISMATCH manifest=fixture-{i} field=index.root "
            "classification=MISMATCH reason=VALUE_MISMATCH "
            "declared=old actual=new'"
            ")"
            for i in range(86)
        )
        lines.append("sys.exit(1)")
        return "\n".join(lines) + "\n"

    def test_exact_phase_one_negative_evidence_passes(self) -> None:
        self.write_checker(self.valid_negative_checker())
        result = self.run_assertion()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("NEGATIVE_ASSERTION_PASS", result.stdout)
        self.assertIn(SUMMARY, result.stdout)

    def test_checker_exit_zero_is_a_violation(self) -> None:
        self.write_checker(
            "import sys\n"
            f"print({SUMMARY!r})\n"
            "sys.exit(0)\n"
        )
        result = self.run_assertion()
        self.assertEqual(result.returncode, 1)
        self.assertIn("was not rejected", result.stderr)

    def test_exit_two_preserves_incomplete_taxonomy(self) -> None:
        self.write_checker("import sys\nsys.exit(2)\n")
        result = self.run_assertion()
        self.assertEqual(result.returncode, 2)
        self.assertIn("INCOMPLETE", result.stderr)

    def test_wrong_candidate_count_is_a_violation(self) -> None:
        wrong = SUMMARY.replace("candidate_instances=168", "candidate_instances=172")
        self.write_checker(
            "import sys\n"
            f"print({wrong!r})\n"
            "sys.exit(1)\n"
        )
        result = self.run_assertion()
        self.assertEqual(result.returncode, 1)
        self.assertIn("expected immutable phase-one evidence", result.stderr)

    def test_wrong_mismatch_count_is_a_violation(self) -> None:
        lines = [
            "import sys",
            f"print({SUMMARY!r})",
            f"print({CLASSIFICATION_CONSERVATION!r})",
            f"print({OCCURRENCE_CONSERVATION!r})",
            f"print({SILENT_LINE!r})",
            "print('MISMATCH only-one')",
            "sys.exit(1)",
        ]
        self.write_checker("\n".join(lines) + "\n")
        result = self.run_assertion()
        self.assertEqual(result.returncode, 1)
        self.assertIn("expected immutable phase-one evidence", result.stderr)

    def test_path_missing_is_wrong_negative_evidence(self) -> None:
        lines = [
            "import sys",
            f"print({SUMMARY!r})",
            f"print({CLASSIFICATION_CONSERVATION!r})",
            f"print({OCCURRENCE_CONSERVATION!r})",
            f"print({SILENT_LINE!r})",
            "print('PATH_MISSING fixture path=missing declared=old')",
            "sys.exit(1)",
        ]
        lines.extend("print('MISMATCH fixture')" for _ in range(86))
        self.write_checker("\n".join(lines) + "\n")
        result = self.run_assertion()
        self.assertEqual(result.returncode, 1)
        self.assertIn("expected immutable phase-one evidence", result.stderr)

    def test_unresolved_is_wrong_negative_evidence(self) -> None:
        lines = [
            "import sys",
            f"print({SUMMARY!r})",
            f"print({CLASSIFICATION_CONSERVATION!r})",
            f"print({OCCURRENCE_CONSERVATION!r})",
            f"print({SILENT_LINE!r})",
            "print('UNRESOLVED fixture classification=UNRESOLVED')",
            "sys.exit(1)",
        ]
        lines.extend("print('MISMATCH fixture')" for _ in range(86))
        self.write_checker("\n".join(lines) + "\n")
        result = self.run_assertion()
        self.assertEqual(result.returncode, 1)
        self.assertIn("expected immutable phase-one evidence", result.stderr)

    def test_missing_conservation_line_is_a_violation(self) -> None:
        lines = [
            "import sys",
            f"print({SUMMARY!r})",
            f"print({OCCURRENCE_CONSERVATION!r})",
            f"print({SILENT_LINE!r})",
        ]
        lines.extend("print('MISMATCH fixture')" for _ in range(86))
        lines.append("sys.exit(1)")
        self.write_checker("\n".join(lines) + "\n")
        result = self.run_assertion()
        self.assertEqual(result.returncode, 1)
        self.assertIn("expected immutable phase-one evidence", result.stderr)

    def test_nonzero_unclassified_count_is_not_accepted(self) -> None:
        wrong = SUMMARY.replace("unclassified=0", "unclassified=1")
        lines = [
            "import sys",
            f"print({wrong!r})",
            f"print({CLASSIFICATION_CONSERVATION!r})",
            f"print({OCCURRENCE_CONSERVATION!r})",
            f"print({SILENT_LINE!r})",
        ]
        lines.extend("print('MISMATCH fixture')" for _ in range(86))
        lines.append("sys.exit(1)")
        self.write_checker("\n".join(lines) + "\n")
        result = self.run_assertion()
        self.assertEqual(result.returncode, 1)
        self.assertIn("expected immutable phase-one evidence", result.stderr)

    def test_wrong_commit_is_incomplete(self) -> None:
        result = self.run_assertion("0" * 40)
        self.assertEqual(result.returncode, 2)
        self.assertIn("INCOMPLETE", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
