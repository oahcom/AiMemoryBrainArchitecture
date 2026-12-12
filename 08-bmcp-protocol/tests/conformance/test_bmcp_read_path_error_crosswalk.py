"""Conformance test verifying production read-path §5.1 wire-error crosswalk
against BMCP operation registry §§4.2–4.3 SSOT across root, EN, and zh-CN mirrors.
"""
from __future__ import annotations

import subprocess

from pathlib import Path
import re
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]
REGISTRY_MIRRORS = [
    REPO_ROOT / "08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md",
    REPO_ROOT / "docs/en/08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md",
    REPO_ROOT / "docs/zh-CN/08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md",
]
READ_PATH_MIRRORS = [
    REPO_ROOT / "08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md",
    REPO_ROOT / "docs/en/08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md",
    REPO_ROOT / "docs/zh-CN/08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md",
]


def _extract_code_token(cell: str) -> str:
    m = re.search(r"`([^`]+)`", cell)
    return m.group(1).strip() if m else cell.strip()


def _classify_channel(cell: str) -> str:
    if "JSON-RPC `error`" in cell:
        return "PROTOCOL_ERROR"
    if "`result.isError: true`" in cell and "`structuredContent.bmcp_error`" in cell:
        return "TOOL_EXECUTION_ERROR"
    raise AssertionError(f"Unrecognized MCP Error Channel cell: {cell!r}")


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
        if code in rows:
            raise AssertionError(f"Duplicate registry code row: {code}")
        rows[code] = {
            "category": _extract_code_token(parts[1]),
            "urn": _extract_code_token(parts[2]),
            "retry": _extract_code_token(parts[4]),
            "certainty": _extract_code_token(parts[5]),
            "trigger": parts[6],
        }
    return rows


def _parse_read_path_rows(text: str) -> list[dict[str, str]]:
    in_sec = False
    rows: list[dict[str, str]] = []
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
        rows.append(
            {
                "failure_class": parts[0],
                "code": _extract_code_token(parts[1]),
                "category": _extract_code_token(parts[2]),
                "urn": _extract_code_token(parts[3]),
                "channel": _classify_channel(parts[4]),
                "retry": _extract_code_token(parts[5]),
                "certainty": _extract_code_token(parts[6]),
                "disclosure": parts[7],
            }
        )
    return rows


class BmcpReadPathErrorCrosswalkTest(unittest.TestCase):
    def test_registry_and_read_path_mirrors_conform_to_ssot(self) -> None:
        expected_row_keys = [
            ("-32030", "PROTOCOL_ERROR"),
            ("-32033", "PROTOCOL_ERROR"),
            ("-32033", "TOOL_EXECUTION_ERROR"),
            ("-32035", "TOOL_EXECUTION_ERROR"),
            ("-32036", "TOOL_EXECUTION_ERROR"),
        ]

        # 1. Verify all 3 registry mirrors match identically on enums and trigger anchors.
        registries = [_parse_registry_table(p.read_text(encoding="utf-8")) for p in REGISTRY_MIRRORS]
        base_reg = registries[0]
        for reg, path in zip(registries, REGISTRY_MIRRORS):
            self.assertEqual(set(reg.keys()), set(base_reg.keys()), f"Registry code set mismatch in {path}")
            for code in ("-32030", "-32033", "-32035", "-32036"):
                for field in ("category", "urn", "retry", "certainty"):
                    self.assertEqual(reg[code][field], base_reg[code][field], f"Registry mirror drift in {path} {code}")
            self.assertIn("STORAGE_BUSY_RETRYABLE", reg["-32035"]["trigger"], f"{path} -32035 missing STORAGE_BUSY_RETRYABLE")
            self.assertIn("Streamable HTTP", reg["-32036"]["trigger"], f"{path} -32036 missing Streamable HTTP")

        # 2. Verify all 3 read-path mirrors match registry enums, §4.3 channel separation, and trigger rules.
        for path in READ_PATH_MIRRORS:
            rows = _parse_read_path_rows(path.read_text(encoding="utf-8"))
            keys = [(r["code"], r["channel"]) for r in rows]
            self.assertEqual(keys, expected_row_keys, f"Unexpected (code, channel) rows or duplicates in {path}")

            by_key = {(r["code"], r["channel"]): r for r in rows}
            for (code, _chan), row in by_key.items():
                for field in ("category", "urn", "retry", "certainty"):
                    self.assertEqual(
                        row[field],
                        base_reg[code][field],
                        f"{path} {code} {field} diverged from registry SSOT",
                    )
                self.assertTrue(row["disclosure"], f"{path} {code} missing disclosure rule")

            # -32033 Protocol Error covers PermissionEpoch / ForgetFence / RESTORE_FENCED
            p33 = by_key[("-32033", "PROTOCOL_ERROR")]["failure_class"]
            self.assertIn("PermissionEpoch", p33)
            self.assertIn("ForgetFence", p33)
            self.assertIn("RESTORE_FENCED", p33)
            # -32033 Tool Execution Error covers in-tool pre-disclosure stale fencing_token / snapshot conflict
            t33 = by_key[("-32033", "TOOL_EXECUTION_ERROR")]["failure_class"]
            self.assertIn("fencing_token", t33)
            # -32035 covers STORAGE_BUSY_RETRYABLE lock timeout and MUST NOT overload fencing_token / snapshot
            t35 = by_key[("-32035", "TOOL_EXECUTION_ERROR")]["failure_class"]
            self.assertIn("STORAGE_BUSY_RETRYABLE", t35)
            self.assertNotIn("fencing_token", t35.lower())
            self.assertNotIn("snapshot", t35.lower())
            # -32036 reserved strictly for Streamable HTTP / downstream indeterminate outcomes
            t36 = by_key[("-32036", "TOOL_EXECUTION_ERROR")]["failure_class"]
            self.assertIn("Streamable HTTP", t36)
            self.assertNotIn("RESTORE_FENCED", t36)

            # Non-disclosure / fail-closed invariants on disclosure column
            for (code, _chan), row in by_key.items():
                disc_lower = row["disclosure"].lower()
                self.assertTrue(
                    any(tok in disc_lower for tok in ("zero-byte", "零字节", "no payload", "不得泄露", "non-disclosure", "不泄露", "forbidden", "禁止", "不得", "must not", "never")),
                    f"{path} {code} disclosure rule missing fail-closed/non-disclosure constraint: {row['disclosure']}",
                )

    def test_registry_mirror_metadata_tracks_root_blob_sha(self) -> None:
        root_sha = subprocess.check_output(
            ["git", "hash-object", str(REGISTRY_MIRRORS[0])], text=True
        ).strip()
        for mirror_path in REGISTRY_MIRRORS[1:]:
            text = mirror_path.read_text(encoding="utf-8")
            self.assertNotIn(
                "4ebaaead135a4da3d818652117d33b6713efa122",
                text,
                f"{mirror_path} still references stale pre-PR root blob SHA",
            )
            self.assertIn(
                root_sha,
                text,
                f"{mirror_path} metadata does not reference current root blob SHA {root_sha}",
            )


if __name__ == "__main__":
    unittest.main()
