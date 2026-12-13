"""Regression tests for --from-audit-cache fail-closed integrity checks."""
from __future__ import annotations

import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from scripts.ci.check_prompt_commit_trace import main as pct_main


def _init_repo_with_manifest(root: Path) -> tuple[str, Path, Path]:
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.email", "t@example.invalid"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)

    item_dir = root / "14-ai-development" / "work-items" / "AID-2026-001"
    item_dir.mkdir(parents=True)
    prompt_file = item_dir / "prompt-v1.md"
    prompt_bytes = b"Execute deterministic trace audit.\n"
    prompt_file.write_bytes(prompt_bytes)
    subprocess.run(["git", "add", str(prompt_file)], cwd=root, check=True)
    prompt_blob_sha = subprocess.check_output(
        ["git", "hash-object", str(prompt_file)], cwd=root, text=True
    ).strip()
    prompt_sha256 = hashlib.sha256(prompt_bytes).hexdigest()

    manifest = item_dir / "manifest.yaml"
    manifest.write_text(
        "\n".join([
            "work_item_id: AID-2026-001",
            f"prompt_file: 14-ai-development/work-items/AID-2026-001/prompt-v1.md",
            f"prompt_sha256: {prompt_sha256}",
            f"prompt_file_blob_sha: {prompt_blob_sha}",
            "implementation:",
            "  status: NOT_STARTED",
        ]) + "\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=root, check=True)
    c1 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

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
    if rc != 0:
        raise AssertionError(f"failed to emit baseline/cache: rc={rc}")
    return c1, baseline_path, cache_path


class AuditCacheIntegrityTests(unittest.TestCase):
    def _run_with_cache(self, root: Path, c1: str, baseline_path: Path, cache_path: Path) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = pct_main([
                "--root", str(root),
                "--commit", c1,
                "--base", c1,
                "--from-audit-cache", str(cache_path),
                "--baseline", str(baseline_path),
                "--base-snapshot", str(baseline_path),
                "--json",
            ])
        return rc, out.getvalue(), err.getvalue()

    def test_valid_cache_roundtrip_with_manifest_succeeds(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c1, baseline_path, cache_path = _init_repo_with_manifest(root)
            rc, out, err = self._run_with_cache(root, c1, baseline_path, cache_path)
            self.assertEqual(rc, 0, msg=err)
            parsed = json.loads(out)
            self.assertEqual(parsed["manifest_count"], 1)
            self.assertEqual(len(parsed["manifests"]), 1)

    def test_tampered_empty_manifests_with_nonzero_count_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c1, baseline_path, cache_path = _init_repo_with_manifest(root)
            payload = json.loads(cache_path.read_text(encoding="utf-8"))
            payload["summary"]["manifests"] = []
            cache_path.write_text(json.dumps(payload), encoding="utf-8")

            rc, _out, err = self._run_with_cache(root, c1, baseline_path, cache_path)
            self.assertEqual(rc, 2)
            self.assertIn("manifest_count", err)

    def test_tampered_empty_manifests_and_zero_count_still_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c1, baseline_path, cache_path = _init_repo_with_manifest(root)
            payload = json.loads(cache_path.read_text(encoding="utf-8"))
            payload["summary"]["manifest_count"] = 0
            payload["summary"]["manifests"] = []
            for k in payload["summary"]["primary_status"]:
                payload["summary"]["primary_status"][k] = 0
            for row in payload["summary"]["matrix"].values():
                for k in row:
                    row[k] = 0
            for k in payload["summary"]["findings"]:
                payload["summary"]["findings"][k] = 0
            cache_path.write_text(json.dumps(payload), encoding="utf-8")

            rc, _out, err = self._run_with_cache(root, c1, baseline_path, cache_path)
            self.assertEqual(rc, 2)
            self.assertIn("do not match repository manifests", err)

    def test_forged_manifest_count_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c1, baseline_path, cache_path = _init_repo_with_manifest(root)
            payload = json.loads(cache_path.read_text(encoding="utf-8"))
            payload["summary"]["manifest_count"] = 2
            cache_path.write_text(json.dumps(payload), encoding="utf-8")

            rc, _out, err = self._run_with_cache(root, c1, baseline_path, cache_path)
            self.assertEqual(rc, 2)
            self.assertIn("manifest_count", err)

    def test_boolean_manifest_count_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c1, baseline_path, cache_path = _init_repo_with_manifest(root)
            payload = json.loads(cache_path.read_text(encoding="utf-8"))
            payload["summary"]["manifest_count"] = True
            cache_path.write_text(json.dumps(payload), encoding="utf-8")

            rc, _out, err = self._run_with_cache(root, c1, baseline_path, cache_path)
            self.assertEqual(rc, 2)
            self.assertIn("invalid audit-cache summary payload", err)

    def test_missing_required_manifest_field_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c1, baseline_path, cache_path = _init_repo_with_manifest(root)
            for field in (
                "manifest",
                "work_item_id",
                "primary_status",
                "findings",
                "prompt_dimension",
                "commit_dimension",
                "initial_registration_eligible",
            ):
                payload = json.loads(cache_path.read_text(encoding="utf-8"))
                del payload["summary"]["manifests"][0][field]
                tampered = root / f"missing-{field}.json"
                tampered.write_text(json.dumps(payload), encoding="utf-8")
                rc, _out, err = self._run_with_cache(root, c1, baseline_path, tampered)
                self.assertEqual(rc, 2, msg=f"expected exit 2 when missing {field}: {err}")

    def test_invalid_enum_values_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c1, baseline_path, cache_path = _init_repo_with_manifest(root)
            cases = [
                ("primary_status", "BOGUS_STATUS"),
                ("prompt_dimension", "BOGUS_PROMPT"),
                ("commit_dimension", "BOGUS_COMMIT"),
                ("findings", ["bogus_finding"]),
                ("initial_registration_eligible", "false"),
            ]
            for field, bad_val in cases:
                payload = json.loads(cache_path.read_text(encoding="utf-8"))
                payload["summary"]["manifests"][0][field] = bad_val
                tampered = root / f"bad-{field}.json"
                tampered.write_text(json.dumps(payload), encoding="utf-8")
                rc, _out, err = self._run_with_cache(root, c1, baseline_path, tampered)
                self.assertEqual(rc, 2, msg=f"expected exit 2 for {field}={bad_val!r}: {err}")

    def test_aggregate_mismatch_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c1, baseline_path, cache_path = _init_repo_with_manifest(root)

            for key in ("primary_status", "findings"):
                payload = json.loads(cache_path.read_text(encoding="utf-8"))
                first_subkey = next(iter(payload["summary"][key]))
                payload["summary"][key][first_subkey] += 1
                tampered = root / f"agg-{key}.json"
                tampered.write_text(json.dumps(payload), encoding="utf-8")
                rc, _out, err = self._run_with_cache(root, c1, baseline_path, tampered)
                self.assertEqual(rc, 2, msg=f"expected exit 2 for aggregate {key}: {err}")
                self.assertIn(key, err)

            payload = json.loads(cache_path.read_text(encoding="utf-8"))
            payload["summary"]["matrix"]["ABSENT"]["ABSENT"] += 1
            tampered_matrix = root / "agg-matrix.json"
            tampered_matrix.write_text(json.dumps(payload), encoding="utf-8")
            rc, _out, err = self._run_with_cache(root, c1, baseline_path, tampered_matrix)
            self.assertEqual(rc, 2)
            self.assertIn("matrix", err)

    def test_cli_subprocess_exits_2_on_tampered_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c1, baseline_path, cache_path = _init_repo_with_manifest(root)
            payload = json.loads(cache_path.read_text(encoding="utf-8"))
            payload["summary"]["manifests"] = []
            cache_path.write_text(json.dumps(payload), encoding="utf-8")

            script = Path(__file__).resolve().with_name("check_prompt_commit_trace.py")
            proc = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--root", str(root),
                    "--commit", c1,
                    "--base", c1,
                    "--from-audit-cache", str(cache_path),
                    "--baseline", str(baseline_path),
                    "--base-snapshot", str(baseline_path),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 2)
            self.assertIn("INCOMPLETE:", proc.stderr)


if __name__ == "__main__":
    unittest.main()
