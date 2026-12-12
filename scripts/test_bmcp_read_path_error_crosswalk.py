"""Conformance test verifying production read-path §5.1 wire-error crosswalk
against BMCP operation registry §4.2 SSOT across root, EN, and zh-CN mirrors.
"""
from __future__ import annotations

from pathlib import Path
import re
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = REPO_ROOT / "08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md"
READ_PATH_MIRRORS = [
    REPO_ROOT / "08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md",
    REPO_ROOT / "docs/en/08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md",
    REPO_ROOT / "docs/zh-CN/08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md",
]


def _extract_code_token(cell: str) -> str:
    m = re.search(r"`([^`]+)`", cell)
    return m.group(1).strip() if m else cell.strip()


def _parse_registry_table(text: str) -> dict[str, dict[str, str]]:
    in_sec = False
    rows: dict[str, dict[str, str]] = {}
    for line in text.splitlines():
        if line.startswith("### 4.2 "):
            in_sec = True
            continue
        if in_sec and line.startswith("### "):
            break
        if not in_sec or not line.startswith("|"):
            continue
        parts = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(parts) < 7 or not parts[0].startswith("`-320"):
            continue
        code = _extract_code_token(parts[0])
        rows[code] = {
            "category": _extract_code_token(parts[1]),
            "urn": _extract_code_token(parts[2]),
            "retry": _extract_code_token(parts[4]),
            "certainty": _extract_code_token(parts[5]),
        }
    return rows


def _parse_read_path_table(text: str) -> dict[str, dict[str, str]]:
    in_sec = False
    rows: dict[str, dict[str, str]] = {}
    for line in text.splitlines():
        if line.startswith("### 5.1 "):
            in_sec = True
            continue
        if in_sec and line.startswith("## "):
            break
        if not in_sec or not line.startswith("|"):
            continue
        parts = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(parts) < 8 or not parts[1].startswith("`-320"):
            continue
        code = _extract_code_token(parts[1])
        rows[code] = {
            "failure_class": parts[0],
            "category": _extract_code_token(parts[2]),
            "urn": _extract_code_token(parts[3]),
            "retry": _extract_code_token(parts[5]),
            "certainty": _extract_code_token(parts[6]),
        }
    return rows


class BmcpReadPathErrorCrosswalkTest(unittest.TestCase):
    def test_mirrors_match_registry_ssot(self) -> None:
        registry = _parse_registry_table(REGISTRY_PATH.read_text(encoding="utf-8"))
        expected_codes = {"-32030", "-32033", "-32035", "-32036"}
        self.assertTrue(expected_codes.issubset(registry.keys()))

        for path in READ_PATH_MIRRORS:
            rows = _parse_read_path_table(path.read_text(encoding="utf-8"))
            self.assertEqual(set(rows.keys()), expected_codes, f"Code set mismatch in {path}")
            for code in expected_codes:
                for field in ("category", "urn", "retry", "certainty"):
                    self.assertEqual(
                        rows[code][field],
                        registry[code][field],
                        f"{path} {code} {field} diverged from registry SSOT",
                    )
            # -32035 must NOT overload stale commit / snapshot conflict / stale fencing_token
            row_35 = rows["-32035"]["failure_class"].lower()
            self.assertNotIn("fencing_token", row_35, f"{path} -32035 must not include fencing_token")
            self.assertNotIn("snapshot", row_35, f"{path} -32035 must not include snapshot conflict")
            # -32036 must be reserved for indeterminate downstream/stream outcomes, not pre-disclosure RESTORE_FENCED
            row_36 = rows["-32036"]["failure_class"]
            self.assertNotIn("RESTORE_FENCED", row_36, f"{path} -32036 must not include pre-disclosure RESTORE_FENCED")
            self.assertIn("Streamable HTTP", row_36, f"{path} -32036 must align with broken Streamable HTTP stream")


if __name__ == "__main__":
    unittest.main()
