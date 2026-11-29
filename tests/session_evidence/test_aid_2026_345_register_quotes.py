"""Recheck every §4 register citation against its source line.

The AC8 review found that a register citation can drift from its source while
both language versions stay identical (R-08 cited a table separator line at
`01-system-architecture/system-boundaries.md:239` instead of the entry at
`:240`). Bilingual agreement therefore does not verify a citation. This test
re-reads every `path:line` — "quote" pair in §4 of both registers and requires
the quote to equal the cited source line after the validator's own
normalization.
"""
import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts" / "ci"))

from aid_2026_345_carrier_validation import norm

REGISTERS = (
    "reviews/architecture/SYS-RISK-001.en.md",
    "reviews/architecture/SYS-RISK-001.zh-CN.md",
)
CITATION = re.compile(r"`([^`]+?):(\d+)`\s*—\s*\"(.*)\"\s*$", re.S)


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
        match = re.match(r"\| (R-\d{2}) \|", line)
        if inside and match:
            rows[match.group(1)] = line
    return rows


class RegisterCitationTest(unittest.TestCase):
    def test_every_section4_quote_equals_its_cited_line(self):
        checked = 0
        for register in REGISTERS:
            rows = section4_rows(register)
            self.assertEqual(len(rows), 10, f"{register}: expected R-01..R-10 in §4")

            for risk, row in rows.items():
                cells = [cell.strip() for cell in row.strip().strip("|").split(" | ")]
                self.assertEqual(len(cells), 9, f"{register} {risk}: expected 9 columns")

                for segment in cells[7].split("<br>"):
                    found = CITATION.search(segment)
                    if not found:
                        continue
                    path, number, quote = found.group(1), int(found.group(2)), found.group(3)

                    source = REPO_ROOT / path
                    self.assertTrue(source.is_file(), f"{register} {risk}: {path} is missing")
                    lines = source.read_text(encoding="utf-8").splitlines()
                    self.assertTrue(
                        1 <= number <= len(lines),
                        f"{register} {risk}: {path}:{number} is outside 1..{len(lines)}",
                    )
                    self.assertEqual(
                        norm(quote.replace(r"\|", "|")),
                        norm(lines[number - 1]),
                        f"{register} {risk}: quote does not equal {path}:{number}",
                    )
                    checked += 1

        self.assertGreaterEqual(checked, 12, "expected 12 quoted citation segments in §4")


if __name__ == "__main__":
    unittest.main()
