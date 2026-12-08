#!/usr/bin/env python3
"""Unit tests for scripts/ci/check_branch_protection_change_records.py (AID-2026-552)."""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

import yaml

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import check_branch_protection_change_records as pcr  # noqa: E402


def _git(repo: Path, *args: str) -> None:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr}")


def _write_yaml(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


def _write_baseline(repo: Path, contexts: list[str]) -> None:
    baseline = {
        "schema_version": 4,
        "fingerprint": {
            "contexts": sorted(contexts),
            "enforce_admins": True,
            "strict": False,
        },
        "summary_fingerprint": {
            "contexts": sorted(contexts),
            "enabled": True,
            "enforcement_level": "everyone",
        },
    }
    path = repo / pcr.DEFAULT_BASELINE_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(baseline, indent=2) + "\n", encoding="utf-8")


def _init_fixture_repo(tmp: str) -> Path:
    repo = Path(tmp)
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test User")

    manifest = repo / pcr.DEFAULT_WORK_ITEMS_REL / "AID-2026-552" / "manifest.yaml"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text("work_item_id: AID-2026-552\n", encoding="utf-8")

    _write_baseline(repo, ["ctx-a", "ctx-b"])
    _write_yaml(
        repo / pcr.DEFAULT_RECORDS_DIR / "PCR-2026-001.yaml",
        {
            "record_id": "PCR-2026-001",
            "change_type": "retrospective_unattributed",
            "attribution": "unattributable",
            "completeness": "partial",
            "actor": None,
            "changed_at": None,
            "work_item_id": "AID-2026-552",
            "summary": "Historical drift",
            "baseline_contexts_before": None,
            "baseline_contexts_after": None,
        },
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "base")
    return repo


class ProtectionChangeRecordsTests(unittest.TestCase):
    def _run_main(self, argv: list[str]) -> tuple[int, str, str]:
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = pcr.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_clean_fixture_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            code, out, _ = self._run_main(
                ["--repo-root", str(repo), "--base-ref", "HEAD"]
            )
        self.assertEqual(code, 0)
        self.assertIn("PROTECTION CHANGE RECORDS: PASS", out)

    def test_unattributable_with_actor_or_timestamp_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            _write_yaml(
                repo / pcr.DEFAULT_RECORDS_DIR / "PCR-2026-002.yaml",
                {
                    "record_id": "PCR-2026-002",
                    "change_type": "retrospective_unattributed",
                    "attribution": "unattributable",
                    "completeness": "partial",
                    "actor": "someone",
                    "changed_at": "2026-12-01T00:00:00Z",
                    "work_item_id": "AID-2026-552",
                    "summary": "Fabricated actor",
                    "baseline_contexts_before": 16,
                    "baseline_contexts_after": 19,
                },
            )
            code, out, _ = self._run_main(
                ["--repo-root", str(repo), "--base-ref", "HEAD"]
            )
        self.assertEqual(code, 1)
        self.assertIn("ATTRIBUTION_ERROR", out)

    def test_partial_record_with_fingerprint_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            _write_yaml(
                repo / pcr.DEFAULT_RECORDS_DIR / "PCR-2026-002.yaml",
                {
                    "record_id": "PCR-2026-002",
                    "change_type": "retrospective_unattributed",
                    "attribution": "unattributable",
                    "completeness": "partial",
                    "actor": None,
                    "changed_at": None,
                    "work_item_id": "AID-2026-552",
                    "summary": "Partial with fingerprint",
                    "baseline_contexts_before": 16,
                    "baseline_contexts_after": 19,
                    "fingerprint": {"contexts": ["ctx-a"]},
                },
            )
            code, out, _ = self._run_main(
                ["--repo-root", str(repo), "--base-ref", "HEAD"]
            )
        self.assertEqual(code, 1)
        self.assertIn("COMPLETENESS_ERROR", out)

    def test_modifying_existing_record_violates_append_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            rec = repo / pcr.DEFAULT_RECORDS_DIR / "PCR-2026-001.yaml"
            rec.write_text(rec.read_text(encoding="utf-8") + "# tampered\n", encoding="utf-8")
            code, out, _ = self._run_main(
                ["--repo-root", str(repo), "--base-ref", "HEAD"]
            )
        self.assertEqual(code, 1)
        self.assertIn("APPEND_ONLY_VIOLATION", out)

    def test_deleting_existing_record_violates_append_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            (repo / pcr.DEFAULT_RECORDS_DIR / "PCR-2026-001.yaml").unlink()
            code, out, _ = self._run_main(
                ["--repo-root", str(repo), "--base-ref", "HEAD"]
            )
        self.assertEqual(code, 1)
        self.assertIn("APPEND_ONLY_VIOLATION", out)

    def test_new_record_with_missing_work_item_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            _write_yaml(
                repo / pcr.DEFAULT_RECORDS_DIR / "PCR-2026-002.yaml",
                {
                    "record_id": "PCR-2026-002",
                    "change_type": "planned_authorized",
                    "attribution": "attributable",
                    "completeness": "complete",
                    "actor": "oahcom",
                    "changed_at": "2026-12-09T00:00:00Z",
                    "work_item_id": "AID-2026-999999",
                    "summary": "Missing AID manifest",
                    "baseline_contexts_before": 2,
                    "baseline_contexts_after": 2,
                    "fingerprint": {"contexts": ["ctx-a", "ctx-b"]},
                },
            )
            code, out, _ = self._run_main(
                ["--repo-root", str(repo), "--base-ref", "HEAD"]
            )
        self.assertEqual(code, 1)
        self.assertIn("WORK_ITEM_MISSING", out)

    def test_baseline_edit_without_matching_new_record_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            _write_baseline(repo, ["ctx-a", "ctx-b", "ctx-c"])
            code, out, _ = self._run_main(
                ["--repo-root", str(repo), "--base-ref", "HEAD"]
            )
        self.assertEqual(code, 1)
        self.assertIn("BASELINE_EDIT:", out)
        self.assertIn("3-context baseline", out)

    def test_baseline_edit_with_matching_attributable_complete_record_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            new_contexts = ["ctx-a", "ctx-b", "ctx-c"]
            _write_baseline(repo, new_contexts)
            _write_yaml(
                repo / pcr.DEFAULT_RECORDS_DIR / "PCR-2026-002.yaml",
                {
                    "record_id": "PCR-2026-002",
                    "change_type": "planned_authorized",
                    "attribution": "attributable",
                    "completeness": "complete",
                    "actor": "oahcom",
                    "changed_at": "2026-12-09T01:00:00Z",
                    "work_item_id": "AID-2026-552",
                    "summary": "Authorized addition of ctx-c",
                    "baseline_contexts_before": 2,
                    "baseline_contexts_after": 3,
                    "fingerprint": {"contexts": new_contexts},
                },
            )
            code, out, _ = self._run_main(
                ["--repo-root", str(repo), "--base-ref", "HEAD"]
            )
        self.assertEqual(code, 0)
        self.assertIn("PROTECTION CHANGE RECORDS: PASS", out)

    def test_invalid_base_ref_returns_exit_two(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            code, _, err = self._run_main(
                ["--repo-root", str(repo), "--base-ref", "refs/heads/does-not-exist"]
            )
        self.assertEqual(code, 2)
        self.assertIn("INCOMPLETE:", err)

    def test_real_repository_records_pass(self) -> None:
        code, out, _ = self._run_main(["--repo-root", str(pcr.REPO_ROOT)])
        self.assertEqual(code, 0)
        self.assertIn("PROTECTION CHANGE RECORDS: PASS", out)


if __name__ == "__main__":
    unittest.main()
