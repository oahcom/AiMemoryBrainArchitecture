"""Extended regression tests for prompt-to-commit trace checker."""
from __future__ import annotations

import hashlib
import io
import json
import os
from unittest import mock
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import yaml

from scripts.ci._audit_cache_validation import validate_audit_cache_summary
from scripts.ci.check_prompt_commit_trace import (
    _GitBatchReader,
    audit,
    classify_primary,
    main as pct_main,
    ratchet_violations,
    summarize,
)


class BatchReaderAndAuditCacheTests(unittest.TestCase):
    def test_parse_header_fails_closed_on_malformed_lines(self):
        self.assertIsNone(_GitBatchReader._parse_header(b"deadbeef missing\n", "deadbeef"))
        for bad in (
            b"",
            b"not-terminated",
            b"onlytwo blob\n",
            b"zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz blob 5\n",
            b"a" * 40 + b" unknown 5\n",
            b"a" * 40 + b" blob -1\n",
            b"a" * 40 + b" blob notanint\n",
        ):
            with self.assertRaises(RuntimeError):
                _GitBatchReader._parse_header(bad, "spec")

    def test_audit_cache_roundtrip_and_mismatch_fail_closed(self):
        import io
        import json
        import subprocess
        from contextlib import redirect_stderr, redirect_stdout

        with mock.patch.dict(os.environ, {"AIMBA_AUDIT_CACHE_HMAC_KEY": "test-hmac-key-roundtrip"}), tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "t@example.invalid"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            (root / "README.md").write_text("init\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
            subprocess.run(["git", "commit", "-qm", "c1"], cwd=root, check=True)
            c1 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
            (root / "README.md").write_text("init2\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
            subprocess.run(["git", "commit", "-qm", "c2"], cwd=root, check=True)
            c2 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            baseline_path = root / "baseline.json"
            cache_path = root / "audit-cache.json"
            with redirect_stdout(io.StringIO()):
                rc = pct_main([
                    "--root", str(root),
                    "--commit", c1,
                    "--base", c1,
                    "--emit-baseline", str(baseline_path),
                    "--emit-audit-cache", str(cache_path),
                ])
            self.assertEqual(rc, 0)
            self.assertTrue(cache_path.is_file())

            direct_out, cached_out = io.StringIO(), io.StringIO()
            with redirect_stdout(direct_out):
                rc_direct = pct_main([
                    "--root", str(root),
                    "--commit", c1,
                    "--base", c1,
                    "--baseline", str(baseline_path),
                    "--base-snapshot", str(baseline_path),
                    "--json",
                ])
            with redirect_stdout(cached_out):
                rc_cached = pct_main([
                    "--root", str(root),
                    "--commit", c1,
                    "--base", c1,
                    "--from-audit-cache", str(cache_path),
                    "--baseline", str(baseline_path),
                    "--base-snapshot", str(baseline_path),
                    "--json",
                ])
            self.assertEqual(rc_direct, 0)
            self.assertEqual(rc_cached, 0)
            self.assertEqual(direct_out.getvalue(), cached_out.getvalue())
            self.assertEqual(json.loads(cached_out.getvalue())["manifest_count"], 0)

            # Commit mismatch must fail closed with exit 2.
            err_buf = io.StringIO()
            with redirect_stderr(err_buf):
                rc_mismatch = pct_main([
                    "--root", str(root),
                    "--commit", c2,
                    "--base", c1,
                    "--from-audit-cache", str(cache_path),
                    "--baseline", str(baseline_path),
                    "--base-snapshot", str(baseline_path),
                    "--json",
                ])
            self.assertEqual(rc_mismatch, 2)
            self.assertIn("does not match", err_buf.getvalue())

    def test_nul_byte_in_path_or_spec_fails_closed(self):
        import subprocess

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "t@example.invalid"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            (root / "secret.txt").write_bytes(b"top-secret\n")
            subprocess.run(["git", "add", "secret.txt"], cwd=root, check=True)
            subprocess.run(["git", "commit", "-qm", "c1"], cwd=root, check=True)
            c1 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            reader = _GitBatchReader(root)
            try:
                self.assertEqual(reader.read_path_at_commit(c1, "secret.txt"), b"top-secret\n")
                secret_oid = reader.resolve_path_blob_oid(c1, "secret.txt")
                self.assertEqual(len(secret_oid), 40)

                with self.assertRaises(ValueError):
                    reader.read_path_at_commit(c1, "secret.txt\x00ignored.txt")
                self.assertIsNone(reader.batch_check(f"{c1}:secret.txt\x00ignored.txt"))
                self.assertIsNone(reader.batch_read(f"{c1}:secret.txt\x00ignored.txt"))
                self.assertEqual(reader.resolve_path_blob_oid(c1, "secret.txt\x00ignored.txt"), "")
            finally:
                reader.close()
