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


class AuditCacheIntegrityFixtures:
    def setUp(self):
        patcher = mock.patch.dict(os.environ, {"AIMBA_AUDIT_CACHE_HMAC_KEY": "test-hmac-key-integrity"})
        patcher.start()
        self.addCleanup(patcher.stop)


    def _setup_repo_with_manifest(self, root: Path):
        def git(*args):
            return subprocess.run(
                [
                    "git",
                    "-c", "user.email=test@example.invalid",
                    "-c", "user.name=Test",
                    *args,
                ],
                cwd=root,
                check=True,
                stdout=subprocess.PIPE,
                text=True,
            ).stdout.strip()

        git("init", "-q", "-b", "main")
        work = root / "14-ai-development/work-items/AID-2026-999"
        work.mkdir(parents=True)
        (work / "prompt-v1.md").write_bytes(b"prompt\n")
        (work / "manifest.yaml").write_text(
            yaml.safe_dump(
                {
                    "work_item_id": "AID-2026-999",
                    "implementation": {"status": "DISPATCHED"},
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )
        git("add", "-A")
        git("commit", "-qm", "base")
        c1 = git("rev-parse", "HEAD")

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
        return c1, baseline_path, cache_path


    def _run_from_cache(self, root: Path, c1: str, baseline_path: Path, payload: dict):
        return self._run_from_cache_signed(root, c1, baseline_path, payload, resign=True)


    def _resign(self, payload: dict) -> dict:
        from scripts.ci._audit_cache_validation import compute_audit_cache_hmac, require_audit_cache_hmac_key
        signed = json.loads(json.dumps(payload))
        signed["hmac_sha256"] = compute_audit_cache_hmac(signed, require_audit_cache_hmac_key())
        return signed


    def _run_from_cache_signed(self, root: Path, c1: str, baseline_path: Path, payload: dict, *, resign: bool):
        to_write = self._resign(payload) if resign else payload
        tampered = root / "tampered-cache.json"
        tampered.write_text(json.dumps(to_write), encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = pct_main([
                "--root", str(root),
                "--commit", c1,
                "--base", c1,
                "--from-audit-cache", str(tampered),
                "--baseline", str(baseline_path),
                "--base-snapshot", str(baseline_path),
                "--json",
            ])
        return rc, out.getvalue(), err.getvalue()
