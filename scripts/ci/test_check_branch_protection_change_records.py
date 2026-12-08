#!/usr/bin/env python3
"""Unit tests for scripts/ci/check_branch_protection_change_records.py (AID-2026-2857)."""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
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


def _recent_utc_iso(offset_minutes: int = -10) -> str:
    return (
        datetime.now(timezone.utc) + timedelta(minutes=offset_minutes)
    ).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write_baseline(
    repo: Path,
    contexts: list[str],
    *,
    enforce_admins: bool = True,
    allow_force_pushes: bool = False,
    strict: bool = False,
) -> str:
    baseline = {
        "schema_version": 4,
        "fingerprint": {
            "allow_force_pushes": allow_force_pushes,
            "contexts": sorted(contexts),
            "enforce_admins": enforce_admins,
            "strict": strict,
        },
        "summary_fingerprint": {
            "contexts": sorted(contexts),
            "enabled": True,
            "enforcement_level": "everyone",
        },
    }
    path = repo / pcr.DEFAULT_BASELINE_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(baseline, indent=2) + "\n").encode("utf-8")
    path.write_bytes(raw)
    return pcr.compute_baseline_sha256(raw)


def _init_fixture_repo(tmp: str) -> Path:
    repo = Path(tmp)
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test User")

    manifest = repo / pcr.DEFAULT_WORK_ITEMS_REL / "AID-2026-2857" / "manifest.yaml"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text("work_item_id: AID-2026-2857\n", encoding="utf-8")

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
            "work_item_id": "AID-2026-2857",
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
                    "work_item_id": "AID-2026-2857",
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
                    "work_item_id": "AID-2026-2857",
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
            sha = pcr.compute_baseline_sha256(
                (repo / pcr.DEFAULT_BASELINE_REL).read_bytes()
            )
            _write_yaml(
                repo / pcr.DEFAULT_RECORDS_DIR / "PCR-2026-002.yaml",
                {
                    "record_id": "PCR-2026-002",
                    "change_type": "planned_authorized",
                    "attribution": "attributable",
                    "completeness": "complete",
                    "actor": "oahcom",
                    "changed_at": _recent_utc_iso(-15),
                    "work_item_id": "AID-2026-999999",
                    "summary": "Missing AID manifest",
                    "baseline_contexts_before": 2,
                    "baseline_contexts_after": 2,
                    "fingerprint": {"contexts": ["ctx-a", "ctx-b"], "sha256": sha},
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
        self.assertIn("after=3", out)

    def test_baseline_edit_with_matching_attributable_complete_record_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            new_contexts = ["ctx-a", "ctx-b", "ctx-c"]
            new_sha = _write_baseline(repo, new_contexts)
            _write_yaml(
                repo / pcr.DEFAULT_RECORDS_DIR / "PCR-2026-002.yaml",
                {
                    "record_id": "PCR-2026-002",
                    "change_type": "planned_authorized",
                    "attribution": "attributable",
                    "completeness": "complete",
                    "actor": "oahcom",
                    "changed_at": _recent_utc_iso(-5),
                    "work_item_id": "AID-2026-2857",
                    "summary": "Authorized addition of ctx-c",
                    "baseline_contexts_before": 2,
                    "baseline_contexts_after": 3,
                    "fingerprint": {"contexts": new_contexts, "sha256": new_sha},
                },
            )
            code, out, _ = self._run_main(
                ["--repo-root", str(repo), "--base-ref", "HEAD"]
            )
        self.assertEqual(code, 0)
        self.assertIn("PROTECTION CHANGE RECORDS: PASS", out)

    def test_baseline_deleted_returns_exit_one(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            (repo / pcr.DEFAULT_BASELINE_REL).unlink()
            code, out, _ = self._run_main(
                ["--repo-root", str(repo), "--base-ref", "HEAD"]
            )
        self.assertEqual(code, 1)
        self.assertIn("BASELINE_DELETED:", out)

    def test_baseline_tamper_non_context_fields_copying_contexts_only_fails(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            old_sha = pcr.compute_baseline_sha256(
                (repo / pcr.DEFAULT_BASELINE_REL).read_bytes()
            )
            # Tamper enforce_admins and allow_force_pushes without changing contexts
            _write_baseline(
                repo,
                ["ctx-a", "ctx-b"],
                enforce_admins=False,
                allow_force_pushes=True,
            )
            _write_yaml(
                repo / pcr.DEFAULT_RECORDS_DIR / "PCR-2026-002.yaml",
                {
                    "record_id": "PCR-2026-002",
                    "change_type": "planned_authorized",
                    "attribution": "attributable",
                    "completeness": "complete",
                    "actor": "oahcom",
                    "changed_at": _recent_utc_iso(-5),
                    "work_item_id": "AID-2026-2857",
                    "summary": "Only copied contexts with stale sha256",
                    "baseline_contexts_before": 2,
                    "baseline_contexts_after": 2,
                    "fingerprint": {"contexts": ["ctx-a", "ctx-b"], "sha256": old_sha},
                },
            )
            code, out, _ = self._run_main(
                ["--repo-root", str(repo), "--base-ref", "HEAD"]
            )
        self.assertEqual(code, 1)
        self.assertIn("BASELINE_EDIT:", out)

    def test_baseline_non_context_change_with_exact_sha256_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            new_sha = _write_baseline(
                repo,
                ["ctx-a", "ctx-b"],
                enforce_admins=True,
                strict=True,
            )
            _write_yaml(
                repo / pcr.DEFAULT_RECORDS_DIR / "PCR-2026-002.yaml",
                {
                    "record_id": "PCR-2026-002",
                    "change_type": "planned_authorized",
                    "attribution": "attributable",
                    "completeness": "complete",
                    "actor": "oahcom",
                    "changed_at": _recent_utc_iso(-5),
                    "work_item_id": "AID-2026-2857",
                    "summary": "Authorized strict=true update",
                    "baseline_contexts_before": 2,
                    "baseline_contexts_after": 2,
                    "fingerprint": {"contexts": ["ctx-a", "ctx-b"], "sha256": new_sha},
                },
            )
            code, out, _ = self._run_main(
                ["--repo-root", str(repo), "--base-ref", "HEAD"]
            )
        self.assertEqual(code, 0)
        self.assertIn("PROTECTION CHANGE RECORDS: PASS", out)

    def test_nested_subdir_pcr_ignored_consistently_with_top_level_scan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            _write_yaml(
                repo / pcr.DEFAULT_RECORDS_DIR / "nested" / "PCR-2026-999.yaml",
                {"record_id": "PCR-2026-999"},
            )
            _git(repo, "add", ".")
            _git(repo, "commit", "-m", "add nested file")
            code, out, _ = self._run_main(
                ["--repo-root", str(repo), "--base-ref", "HEAD"]
            )
        self.assertEqual(code, 0)
        self.assertIn("PROTECTION CHANGE RECORDS: PASS", out)

    def test_planned_authorized_with_unattributable_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            _write_yaml(
                repo / pcr.DEFAULT_RECORDS_DIR / "PCR-2026-002.yaml",
                {
                    "record_id": "PCR-2026-002",
                    "change_type": "planned_authorized",
                    "attribution": "unattributable",
                    "completeness": "partial",
                    "actor": None,
                    "changed_at": None,
                    "work_item_id": "AID-2026-2857",
                    "summary": "Planned change cannot be unattributable",
                    "baseline_contexts_before": 2,
                    "baseline_contexts_after": 2,
                },
            )
            code, out, _ = self._run_main(
                ["--repo-root", str(repo), "--base-ref", "HEAD"]
            )
        self.assertEqual(code, 1)
        self.assertIn("ATTRIBUTION_ERROR", out)

    def test_placeholder_actor_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            sha = pcr.compute_baseline_sha256(
                (repo / pcr.DEFAULT_BASELINE_REL).read_bytes()
            )
            for placeholder in ("unknown", "TBD", "N/A", "none", "null"):
                _write_yaml(
                    repo / pcr.DEFAULT_RECORDS_DIR / "PCR-2026-002.yaml",
                    {
                        "record_id": "PCR-2026-002",
                        "change_type": "emergency_remediation",
                        "attribution": "attributable",
                        "completeness": "complete",
                        "actor": placeholder,
                        "changed_at": _recent_utc_iso(-5),
                        "work_item_id": "AID-2026-2857",
                        "summary": f"Placeholder actor {placeholder}",
                        "baseline_contexts_before": 2,
                        "baseline_contexts_after": 2,
                        "fingerprint": {"contexts": ["ctx-a", "ctx-b"], "sha256": sha},
                    },
                )
                code, out, _ = self._run_main(
                    ["--repo-root", str(repo), "--base-ref", "HEAD"]
                )
                self.assertEqual(code, 1, msg=f"placeholder {placeholder!r} must fail")
                self.assertIn("ATTRIBUTION_ERROR", out)

    def test_non_utc_offset_and_future_timestamp_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            sha = pcr.compute_baseline_sha256(
                (repo / pcr.DEFAULT_BASELINE_REL).read_bytes()
            )
            for bad_ts in (
                "2026-12-08T10:00:00+09:00",
                "2026-12-08T10:00:00",
                _recent_utc_iso(15),
            ):
                _write_yaml(
                    repo / pcr.DEFAULT_RECORDS_DIR / "PCR-2026-002.yaml",
                    {
                        "record_id": "PCR-2026-002",
                        "change_type": "planned_authorized",
                        "attribution": "attributable",
                        "completeness": "complete",
                        "actor": "oahcom",
                        "changed_at": bad_ts,
                        "work_item_id": "AID-2026-2857",
                        "summary": f"Bad timestamp {bad_ts}",
                        "baseline_contexts_before": 2,
                        "baseline_contexts_after": 2,
                        "fingerprint": {"contexts": ["ctx-a", "ctx-b"], "sha256": sha},
                    },
                )
                code, out, _ = self._run_main(
                    ["--repo-root", str(repo), "--base-ref", "HEAD"]
                )
                self.assertEqual(code, 1, msg=f"timestamp {bad_ts!r} must fail")
                self.assertIn("ATTRIBUTION_ERROR", out)

    def test_path_escape_and_symlink_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            code, _, err = self._run_main(
                [
                    "--repo-root",
                    str(repo),
                    "--base-ref",
                    "HEAD",
                    "--baseline",
                    "../outside.json",
                ]
            )
            self.assertEqual(code, 2)
            self.assertIn("PATH_ERROR", err)

            code, _, err = self._run_main(
                [
                    "--repo-root",
                    str(repo),
                    "--base-ref",
                    "HEAD",
                    "--records-dir",
                    "../outside-dir",
                ]
            )
            self.assertEqual(code, 2)
            self.assertIn("PATH_ERROR", err)

            symlink_path = repo / "symlink-baseline.json"
            symlink_path.symlink_to(repo / pcr.DEFAULT_BASELINE_REL)
            code, _, err = self._run_main(
                [
                    "--repo-root",
                    str(repo),
                    "--base-ref",
                    "HEAD",
                    "--baseline",
                    "symlink-baseline.json",
                ]
            )
            self.assertEqual(code, 2)
            self.assertIn("PATH_ERROR", err)

    def test_leading_dash_base_ref_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _init_fixture_repo(tmp)
            code, _, err = self._run_main(
                ["--repo-root", str(repo), "--base-ref=-HEAD"]
            )
        self.assertEqual(code, 2)
        self.assertIn("INVALID_BASE_REF", err)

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
