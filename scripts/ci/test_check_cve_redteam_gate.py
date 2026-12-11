#!/usr/bin/env python3
"""Unit tests for scripts/ci/check_cve_redteam_gate.py."""
from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_cve_redteam_gate as gate


class TestCheckCveRedteamGate(unittest.TestCase):
    def test_all_nine_self_test_vectors_pass(self) -> None:
        results = gate.run_self_test()
        self.assertEqual(len(results), 9)
        for vid, passed, code in results:
            self.assertTrue(passed, f"{vid} failed ({code})")

    def test_sqlite_filter_key_regex_boundaries(self) -> None:
        self.assertTrue(gate.validate_sqlite_filter_key("a")[0])
        self.assertTrue(gate.validate_sqlite_filter_key("_valid_key_64_" + "x" * 50)[0])
        self.assertFalse(gate.validate_sqlite_filter_key("x" * 65)[0])
        self.assertFalse(gate.validate_sqlite_filter_key("1starts_with_digit")[0])
        self.assertFalse(gate.validate_sqlite_filter_key("key;DROP TABLE")[0])
        self.assertFalse(gate.validate_sqlite_filter_key("")[0])

    def test_prefix_bypass_without_separator_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            root = base / "aimba"
            evil = base / "aimba-evil"
            root.mkdir()
            evil.mkdir()
            ok, code = gate.validate_safe_subpath(root, evil / "data.sqlite")
            self.assertFalse(ok)
            self.assertEqual(code, "DENY_PATH_TRAVERSAL_SYMLINK")

    def test_oauth_url_and_mcp_config_drift(self) -> None:
        self.assertFalse(gate.validate_oauth_metadata_url("http://insecure.example/meta")[0])
        self.assertFalse(gate.validate_oauth_metadata_url("https://ok.example/meta;rm -rf /")[0])
        digest = hashlib.sha256(b"approved").hexdigest()
        self.assertTrue(gate.validate_mcp_config_integrity(b"approved", digest)[0])
        self.assertFalse(gate.validate_mcp_config_integrity(b"drifted", digest)[0])

    def test_mcp_origin_and_stdio_fail_closed_on_missing_headers(self) -> None:
        origins = {"http://127.0.0.1:6274"}
        hosts = {"127.0.0.1:6277"}
        stdio = {"aimba-mcp"}
        ok_all_none, code_all_none = gate.validate_mcp_origin_and_stdio(None, None, None, origins, hosts, stdio)
        self.assertFalse(ok_all_none)
        self.assertEqual(code_all_none, "DENY_UNTRUSTED_ORIGIN")
        ok_no_origin, code_no_origin = gate.validate_mcp_origin_and_stdio(None, "127.0.0.1:6277", None, origins, hosts, stdio)
        self.assertFalse(ok_no_origin)
        self.assertEqual(code_no_origin, "DENY_UNTRUSTED_ORIGIN")
        ok_no_host, code_no_host = gate.validate_mcp_origin_and_stdio("http://127.0.0.1:6274", None, None, origins, hosts, stdio)
        self.assertFalse(ok_no_host)
        self.assertEqual(code_no_host, "DENY_UNTRUSTED_ORIGIN")
        ok_stdio_only, _ = gate.validate_mcp_origin_and_stdio(None, None, "aimba-mcp", origins, hosts, stdio)
        self.assertTrue(ok_stdio_only)

    def test_repo_spec_registration_passes(self) -> None:
        repo_root = Path(__file__).resolve().parents[2]
        self.assertEqual(gate.check_spec_registration(repo_root), [])

    def test_cli_self_test_exit_zero(self) -> None:
        repo_root = Path(__file__).resolve().parents[2]
        self.assertEqual(gate.main(["--root", str(repo_root), "--self-test"]), 0)


if __name__ == "__main__":
    unittest.main()
