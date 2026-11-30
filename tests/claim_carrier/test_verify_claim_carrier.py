import copy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts" / "ci"))

from verify_claim_carrier import DEFAULT_DATA, validate  # noqa: E402

CARRIER = REPO_ROOT / DEFAULT_DATA
SCRIPT = REPO_ROOT / "scripts" / "ci" / "verify_claim_carrier.py"


def load():
    return yaml.safe_load(CARRIER.read_text(encoding="utf-8"))


def claim(data, claim_id):
    return next(c for c in data["claims"] if c["id"] == claim_id)


def rules(problems):
    return {p.split()[0] for p in problems}


class CarrierTest(unittest.TestCase):
    def test_shipped_carrier_passes(self):
        self.assertEqual(validate(REPO_ROOT, load()), [])

    def test_mutation_quote_changed_fails(self):
        data = load()
        claim(data, "C-01")["quote"] = "pub struct ContextEntryZ {"
        self.assertIn("C4_QUOTE_MATCHES_LINE", rules(validate(REPO_ROOT, data)))

    def test_mutation_quote_true_prefix_fails(self):
        """A true prefix must not survive: C4 is whole-line, not containment."""
        data = load()
        claim(data, "C-01")["quote"] = "pub struct Context"
        self.assertIn("C4_QUOTE_MATCHES_LINE", rules(validate(REPO_ROOT, data)))

    def test_mutation_line_out_of_range_fails(self):
        data = load()
        claim(data, "C-01")["path_line"] = "crates/memory-context/src/lib.rs:999999"
        self.assertIn("C3_LINE_IN_RANGE", rules(validate(REPO_ROOT, data)))

    def test_mutation_missing_path_fails(self):
        data = load()
        claim(data, "C-01")["path_line"] = "nope/not-here.md:1"
        self.assertIn("C2_PATH_EXISTS", rules(validate(REPO_ROOT, data)))

    def test_mutation_illegal_verdict_fails(self):
        data = load()
        claim(data, "C-01")["verdict"] = "LOOKS_FINE"
        self.assertIn("C1_SCHEMA", rules(validate(REPO_ROOT, data)))

    def test_mutation_counts_mismatch_fails(self):
        data = load()
        data["counts"]["verified"] += 1
        self.assertIn("C6_COUNTS_DECLARED", rules(validate(REPO_ROOT, data)))

    def test_mutation_verified_without_path_line_fails(self):
        data = load()
        row = claim(data, "C-01")
        row["path_line"] = "NO_PATH"
        row["quote"] = ""
        self.assertIn("C5_VERDICT_CONSISTENCY", rules(validate(REPO_ROOT, data)))

    def test_mutation_not_reproducible_without_note_fails(self):
        data = load()
        # The row is constructed here rather than taken from the shipped carrier:
        # C-26 and C-28 are excluded from the denominator, so no shipped row
        # carries this verdict any more, while C5 still requires a note for any
        # row that does.
        row = claim(data, "C-01")
        row["verdict"] = "NOT_REPRODUCIBLE"
        row["path_line"] = "NO_PATH"
        row["quote"] = ""
        row["note"] = ""
        self.assertIn("C5_VERDICT_CONSISTENCY", rules(validate(REPO_ROOT, data)))

    def test_mutation_anchor_rows_mismatch_fails(self):
        data = load()
        data["anchor_rows"] = len(data["claims"]) + 1
        self.assertIn("C7_COMMENT_DECLARATION", rules(validate(REPO_ROOT, data)))

    def test_mutation_dropped_claim_is_caught_by_counts(self):
        data = load()
        data["claims"] = [c for c in data["claims"] if c["id"] != "C-01"]
        self.assertIn("C6_COUNTS_DECLARED", rules(validate(REPO_ROOT, data)))

    def test_cli_exits_1_on_mutated_carrier(self):
        data = load()
        claim(data, "C-01")["quote"] = "THIS LINE DOES NOT EXIST IN THE REPOSITORY AT ALL"
        with tempfile.TemporaryDirectory() as tmp:
            mutated = Path(tmp) / "claims.yaml"
            mutated.write_text(
                yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8"
            )
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(REPO_ROOT), "--data", str(mutated)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertIn("C4_QUOTE_MATCHES_LINE C-01", proc.stdout)

    def test_cli_exits_0_on_shipped_carrier(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(REPO_ROOT)],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("CLAIM CARRIER PASS", proc.stdout)


if __name__ == "__main__":
    unittest.main()
