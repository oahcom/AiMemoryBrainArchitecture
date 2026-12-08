"""Require SYS-RISK-001-REVIEW.md citations to be a subset of the register's.

`test_aid_2026_345_register_quotes.py` rechecks every `path:line` — "quote"
pair in §4 of the two registers, but it applies only to register rows: the
summary table in `reviews/architecture/SYS-RISK-001-REVIEW.md` cites line
numbers without quoting them, so nothing recomputed those numbers and they
stayed behind a source-file line shift (R-01, R-03 and R-05 all drifted by
three lines while the registers had already been corrected).

This test does not re-derive the lines. It requires every citation in the
review table to also appear in the same risk's register row, so a review
citation can only ever point at a line the register test has verified.
"""

import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

REVIEW = "reviews/architecture/SYS-RISK-001-REVIEW.md"
REGISTER = "reviews/architecture/SYS-RISK-001.en.md"
CITATION = re.compile(r"`([^`]+?):(\d+)`")
ROW = re.compile(r"^\| (R-\d{2}) \|")


def section4_rows(register):
    """Return {risk id: row} for the §4 risk-register table only."""
    rows = {}
    inside = False
    for line in (REPO_ROOT / register).read_text(encoding="utf-8").splitlines():
        if re.match(r"^## 4\.", line):
            inside = True
            continue
        if inside and line.startswith("## "):
            break
        match = ROW.match(line)
        if inside and match:
            rows[match.group(1)] = line
    return rows


def citations(row):
    return {f"{path}:{number}" for path, number in CITATION.findall(row)}


class ReviewCitationSubsetTest(unittest.TestCase):
    def test_every_review_citation_is_a_verified_register_citation(self):
        register_rows = section4_rows(REGISTER)
        self.assertEqual(len(register_rows), 10, f"{REGISTER}: expected R-01..R-10")

        review_rows = {}
        for line in (REPO_ROOT / REVIEW).read_text(encoding="utf-8").splitlines():
            match = ROW.match(line)
            if match:
                review_rows[match.group(1)] = line
        self.assertEqual(len(review_rows), 10, f"{REVIEW}: expected R-01..R-10")

        checked = 0
        for risk, row in review_rows.items():
            cited = citations(row)
            self.assertTrue(cited, f"{REVIEW} {risk}: no `path:line` citation found")
            verified = citations(register_rows[risk])
            for citation in sorted(cited):
                self.assertIn(
                    citation,
                    verified,
                    f"{REVIEW} {risk}: {citation} is not a verified citation of "
                    f"{REGISTER} {risk}; fix the line number instead of adding it here",
                )
                checked += 1

        self.assertGreaterEqual(checked, 12, "expected 12 review citation segments")


if __name__ == "__main__":
    unittest.main()
