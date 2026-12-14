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



class ComparisonBaseTests(unittest.TestCase):
    """A stale branch must not be blamed for fixes main landed after it forked."""

    def _git(self, root, *args):
        import subprocess

        return subprocess.run(
            ["git", "-c", "user.email=test@example.invalid",
             "-c", "user.name=test", *args],
            cwd=root, check=True, stdout=subprocess.PIPE,
        ).stdout.decode().strip()

    def test_live_main_base_misattributes_later_fixes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            work = root / "14-ai-development/work-items/AID-2026-999"
            work.mkdir(parents=True)
            (work / "prompt-v1.md").write_bytes(b"prompt\n")
            (work / "manifest.yaml").write_text(
                yaml.safe_dump({
                    "work_item_id": "AID-2026-999",
                    "implementation": {"status": "DISPATCHED"},
                }, sort_keys=False),
                encoding="utf-8",
            )
            (root / "README.md").write_text("base\n", encoding="utf-8")
            self._git(root, "init", "-q", "-b", "main")
            self._git(root, "add", "-A")
            self._git(root, "commit", "-qm", "B0")
            base = self._git(root, "rev-parse", "HEAD")

            (work / "manifest.yaml").write_text(
                yaml.safe_dump({
                    "work_item_id": "AID-2026-999",
                    "prompt_file": (
                        "14-ai-development/work-items/AID-2026-999/prompt-v1.md"
                    ),
                    "prompt_sha256": hashlib.sha256(b"prompt\n").hexdigest(),
                    "implementation": {"status": "DISPATCHED"},
                }, sort_keys=False),
                encoding="utf-8",
            )
            self._git(root, "add", "-A")
            self._git(root, "commit", "-qm", "M2 fixes the digest")
            main_tip = self._git(root, "rev-parse", "HEAD")

            self._git(root, "checkout", "-q", "-b", "pr", base)
            (root / "README.md").write_text("base\npr\n", encoding="utf-8")
            self._git(root, "add", "-A")
            self._git(root, "commit", "-qm", "P2 unrelated edit")
            head = self._git(root, "rev-parse", "HEAD")

            rows = summarize(audit(root, head, base))
            live = summarize(audit(root, main_tip, main_tip))
            merge_base = summarize(audit(root, base, base))

            # rebuild the snapshot shape ratchet_violations expects
            live_snapshot = {"manifests": {
                row["work_item_id"]: {
                    "primary_status": row["primary_status"],
                    "findings": row["findings"],
                }
                for row in live["manifests"]
            }}
            base_snapshot = {"manifests": {
                row["work_item_id"]: {
                    "primary_status": row["primary_status"],
                    "findings": row["findings"],
                }
                for row in merge_base["manifests"]
            }}
            live_ids = {row["work_item_id"] for row in live["manifests"]}
            base_ids = {row["work_item_id"] for row in merge_base["manifests"]}

            self.assertIn(
                "NEW_FINDINGS:AID-2026-999:digest_absent",
                ratchet_violations(
                    rows,
                    live_snapshot,
                    live_ids,
                    {
                        row["work_item_id"]: row["findings"]
                        for row in live["manifests"]
                    },
                ),
            )
            self.assertEqual(
                ratchet_violations(
                    rows,
                    base_snapshot,
                    base_ids,
                    {
                        row["work_item_id"]: row["findings"]
                        for row in merge_base["manifests"]
                    },
                ),
                [],
            )

    def test_historical_base_snapshot_prevents_stale_baseline_false_findings(self):
        work_ids = ("AID-2026-101", "AID-2026-102")

        stale_findings = ["digest_unpinned", "commit_absent"]
        measured_findings = [
            "digest_unpinned",
            "commit_absent",
            "digest_head_mismatch",
            "digest_pinned_mismatch",
        ]

        stale_committed_baseline = {
            "manifests": {
                work_id: {
                    "primary_status": "NO_TRACE",
                    "findings": stale_findings,
                }
                for work_id in work_ids
            }
        }

        # This is the snapshot produced by the current checker at the
        # historical comparison base, not a newly committed baseline.
        measured_historical_base = {
            "manifests": {
                work_id: {
                    "primary_status": "NO_TRACE",
                    "findings": measured_findings,
                }
                for work_id in work_ids
            }
        }

        historical_head_result = {
            "manifests": [
                {
                    "work_item_id": work_id,
                    "primary_status": "NO_TRACE",
                    "findings": measured_findings,
                }
                for work_id in work_ids
            ]
        }

        base_manifest_ids = set(work_ids)

        # The measured base snapshot carries the same findings, so neither
        # manifest is a new finding.
        self.assertEqual(
            ratchet_violations(
                historical_head_result,
                stale_committed_baseline,
                base_manifest_ids,
                {
                    work_id: measured_findings
                    for work_id in work_ids
                },
            ),
            [],
        )

        # The historical regression must compare against the current
        # checker's measured state at the historical base.
        self.assertEqual(
            ratchet_violations(
                historical_head_result,
                measured_historical_base,
                base_manifest_ids,
                {
                    work_id: measured_findings
                    for work_id in work_ids
                },
            ),
            [],
        )


class HistoricalWorkflowContractTests(unittest.TestCase):
    def test_historical_ratchet_uses_measured_base_snapshot(self):
        workflow = (
            Path(__file__).resolve().parents[2]
            / ".github/workflows/gates.yml"
        )
        content = workflow.read_text(encoding="utf-8")

        marker = (
            "- name: Reproduce the historical "
            "#1453 false-new-manifest failure"
        )
        start = content.index(marker)
        next_step = content.find("\n      - name:", start + len(marker))
        step = content[start:] if next_step == -1 else content[start:next_step]

        self.assertIn(
            '--baseline "$RUNNER_TEMP/historical-base-snapshot.json"',
            step,
        )
        self.assertIn(
            '--base-snapshot "$RUNNER_TEMP/historical-base-snapshot.json"',
            step,
        )
        self.assertNotIn("historical-committed-baseline.json", step)
        self.assertIn(
            'grep -Eq "RATCHET NEW_FINDINGS:AID-2026-10(1|2):"',
            step,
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




class RatchetBaseSnapshotTests(unittest.TestCase):
    def _run(
        self,
        *,
        old_findings,
        base_findings,
        head_findings,
        old_status="NO_TRACE",
        head_status="NO_TRACE",
    ):
        work_id = "AID-2026-064"
        result = {"manifests": [{
            "work_item_id": work_id,
            "primary_status": head_status,
            "findings": head_findings,
        }]}
        baseline = {"manifests": {work_id: {
            "primary_status": old_status,
            "findings": old_findings,
        }}}
        return ratchet_violations(
            result,
            baseline,
            {work_id},
            {work_id: base_findings},
        )

    def test_finding_already_present_on_base_is_not_new(self):
        violations = self._run(
            old_findings=["digest_unpinned", "commit_absent"],
            base_findings=[
                "digest_unpinned",
                "digest_head_mismatch",
                "digest_pinned_mismatch",
                "commit_absent",
            ],
            head_findings=[
                "digest_unpinned",
                "digest_head_mismatch",
                "digest_pinned_mismatch",
                "commit_absent",
            ],
        )
        self.assertEqual(violations, [])

    def test_finding_absent_from_base_remains_new(self):
        violations = self._run(
            old_findings=["digest_unpinned", "commit_absent"],
            base_findings=["digest_unpinned", "commit_absent"],
            head_findings=[
                "digest_unpinned",
                "commit_absent",
                "commit_unresolvable",
            ],
        )
        self.assertEqual(
            violations,
            ["NEW_FINDINGS:AID-2026-064:commit_unresolvable"],
        )

    def test_severity_regression_remains_red(self):
        violations = self._run(
            old_findings=["digest_not_verified"],
            base_findings=["digest_not_verified"],
            head_findings=["digest_not_verified"],
            old_status="TRACEABLE",
            head_status="DIGEST_UNPINNED",
        )
        self.assertEqual(
            violations,
            ["REGRESSION:AID-2026-064:TRACEABLE->DIGEST_UNPINNED"],
        )

    def test_unpinned_migration_still_suppressed_when_absent_from_base(self):
        violations = self._run(
            old_findings=["digest_not_verified"],
            base_findings=["digest_not_verified"],
            head_findings=["digest_not_verified", "digest_unpinned"],
        )
        self.assertEqual(violations, [])

    def test_unpinned_migration_does_not_hide_other_new_findings(self):
        violations = self._run(
            old_findings=["digest_not_verified"],
            base_findings=["digest_not_verified"],
            head_findings=[
                "digest_not_verified",
                "digest_unpinned",
                "commit_unresolvable",
            ],
        )
        self.assertEqual(
            violations,
            ["NEW_FINDINGS:AID-2026-064:commit_unresolvable"],
        )

    def test_unpinned_is_not_migration_after_prior_pin_failure(self):
        violations = self._run(
            old_findings=[
                "digest_not_verified",
                "digest_pinned_mismatch",
            ],
            base_findings=[
                "digest_not_verified",
                "digest_pinned_mismatch",
            ],
            head_findings=[
                "digest_not_verified",
                "digest_pinned_mismatch",
                "digest_unpinned",
            ],
        )
        self.assertEqual(
            violations,
            ["NEW_FINDINGS:AID-2026-064:digest_unpinned"],
        )


class Wave3NestedPinCompletenessTests(unittest.TestCase):
    def _classify(self, **overrides):
        args = {
            "digest_present": True,
            "implementation_present": True,
            "any_pin": True,
            "pinned_ok": True,
            "unpinned_mismatch": False,
            "commit_reachable": True,
            "all_pinned": True,
            "has_invalid_digest": False,
        }
        args.update(overrides)
        return classify_primary(**args)

    def test_mixed_top_level_pinned_and_nested_unpinned_matching_head(self):
        self.assertEqual(
            self._classify(all_pinned=False),
            "DIGEST_UNPINNED",
        )

    def test_malformed_nested_digest_is_digest_mismatch(self):
        self.assertEqual(
            self._classify(has_invalid_digest=True),
            "DIGEST_MISMATCH",
        )

    def test_missing_nested_digest_is_digest_mismatch(self):
        self.assertEqual(
            self._classify(pinned_ok=False),
            "DIGEST_MISMATCH",
        )

    def test_nested_pinned_bytes_mismatch_is_digest_mismatch(self):
        self.assertEqual(
            self._classify(unpinned_mismatch=True),
            "DIGEST_MISMATCH",
        )

    def test_all_pinned_matching_is_traceable_and_pinned_ok(self):
        self.assertEqual(self._classify(), "TRACEABLE")




class AuditCacheIntegrityTests(unittest.TestCase):
    """Fail-closed validation tests for --from-audit-cache."""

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

    def test_tampered_empty_manifests_fails_closed_with_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c1, baseline_path, cache_path = self._setup_repo_with_manifest(root)
            payload = json.loads(cache_path.read_text(encoding="utf-8"))

            # Case A: manifests=[] while manifest_count stays 1.
            case_a = json.loads(json.dumps(payload))
            case_a["summary"]["manifests"] = []
            rc_a, _, err_a = self._run_from_cache(root, c1, baseline_path, case_a)
            self.assertEqual(rc_a, 2)
            self.assertIn("INCOMPLETE:", err_a)

            # Case B: manifests=[] and manifest_count=0 with zeroed aggregates on non-empty repo.
            case_b = json.loads(json.dumps(payload))
            case_b["summary"]["manifests"] = []
            case_b["summary"]["manifest_count"] = 0
            for k in case_b["summary"]["primary_status"]:
                case_b["summary"]["primary_status"][k] = 0
            for p in case_b["summary"]["matrix"]:
                for c in case_b["summary"]["matrix"][p]:
                    case_b["summary"]["matrix"][p][c] = 0
            for f in case_b["summary"]["findings"]:
                case_b["summary"]["findings"][f] = 0
            rc_b, _, err_b = self._run_from_cache(root, c1, baseline_path, case_b)
            self.assertEqual(rc_b, 2)
            self.assertIn("INCOMPLETE:", err_b)

    def test_forged_manifest_count_and_bool_schema_version_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c1, baseline_path, cache_path = self._setup_repo_with_manifest(root)
            payload = json.loads(cache_path.read_text(encoding="utf-8"))

            for bad_count in (0, 2, True, "1"):
                mutated = json.loads(json.dumps(payload))
                mutated["summary"]["manifest_count"] = bad_count
                rc, _, _ = self._run_from_cache(root, c1, baseline_path, mutated)
                self.assertEqual(rc, 2)

            bool_schema = json.loads(json.dumps(payload))
            bool_schema["schema_version"] = True
            rc, _, _ = self._run_from_cache(root, c1, baseline_path, bool_schema)
            self.assertEqual(rc, 2)

    def test_invalid_enum_and_missing_fields_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c1, baseline_path, cache_path = self._setup_repo_with_manifest(root)
            payload = json.loads(cache_path.read_text(encoding="utf-8"))

            mutations = [
                ("primary_status", "BOGUS_STATUS"),
                ("prompt_dimension", "BOGUS_PROMPT"),
                ("commit_dimension", "BOGUS_COMMIT"),
                ("findings", ["bogus_finding"]),
                ("findings", "digest_absent"),
                ("work_item_id", ""),
                ("manifest", ""),
                ("initial_registration_eligible", "false"),
            ]
            for key, bad_val in mutations:
                mutated = json.loads(json.dumps(payload))
                mutated["summary"]["manifests"][0][key] = bad_val
                rc, _, _ = self._run_from_cache(root, c1, baseline_path, mutated)
                self.assertEqual(rc, 2, f"expected exit 2 for {key}={bad_val!r}")

            missing_field = json.loads(json.dumps(payload))
            del missing_field["summary"]["manifests"][0]["primary_status"]
            rc, _, _ = self._run_from_cache(root, c1, baseline_path, missing_field)
            self.assertEqual(rc, 2)

    def test_aggregate_statistics_mismatch_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c1, baseline_path, cache_path = self._setup_repo_with_manifest(root)
            payload = json.loads(cache_path.read_text(encoding="utf-8"))

            # Tamper primary_status count.
            m1 = json.loads(json.dumps(payload))
            m1["summary"]["primary_status"]["TRACEABLE"] += 1
            self.assertEqual(self._run_from_cache(root, c1, baseline_path, m1)[0], 2)

            # Tamper matrix count.
            m2 = json.loads(json.dumps(payload))
            m2["summary"]["matrix"]["PINNED_OK"]["REACHABLE"] += 1
            self.assertEqual(self._run_from_cache(root, c1, baseline_path, m2)[0], 2)

            # Tamper findings count.
            m3 = json.loads(json.dumps(payload))
            m3["summary"]["findings"]["commit_unreachable"] += 1
            self.assertEqual(self._run_from_cache(root, c1, baseline_path, m3)[0], 2)

            # Bool count must not pass equality check with 1.
            m4 = json.loads(json.dumps(payload))
            m4["summary"]["primary_status"]["NO_TRACE"] = True
            self.assertEqual(self._run_from_cache(root, c1, baseline_path, m4)[0], 2)

    def test_cli_subprocess_exits_2_on_tampered_cache_and_0_on_valid_cache(self):
        script = Path(__file__).resolve().parent / "check_prompt_commit_trace.py"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c1, baseline_path, cache_path = self._setup_repo_with_manifest(root)

            ok_proc = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--root", str(root),
                    "--commit", c1,
                    "--base", c1,
                    "--from-audit-cache", str(cache_path),
                    "--baseline", str(baseline_path),
                    "--base-snapshot", str(baseline_path),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(ok_proc.returncode, 0, ok_proc.stderr)

            payload = json.loads(cache_path.read_text(encoding="utf-8"))
            payload["summary"]["manifests"] = []
            tampered = root / "tampered-subproc.json"
            tampered.write_text(json.dumps(self._resign(payload)), encoding="utf-8")

            bad_proc = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--root", str(root),
                    "--commit", c1,
                    "--base", c1,
                    "--from-audit-cache", str(tampered),
                    "--baseline", str(baseline_path),
                    "--base-snapshot", str(baseline_path),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(bad_proc.returncode, 2)
            self.assertIn("INCOMPLETE:", bad_proc.stderr)

    def test_validate_audit_cache_summary_direct_call(self):
        row = {
            "manifest": "14-ai-development/work-items/AID-2026-999/manifest.yaml",
            "work_item_id": "AID-2026-999",
            "primary_status": "TRACEABLE",
            "findings": [],
            "prompt_dimension": "PINNED_OK",
            "commit_dimension": "REACHABLE",
            "initial_registration_eligible": False,
        }
        valid_summary = summarize([row])
        validate_audit_cache_summary(valid_summary)

        bad_summary = json.loads(json.dumps(valid_summary))
        bad_summary["manifests"] = []
        with self.assertRaises(RuntimeError):
            validate_audit_cache_summary(bad_summary)

    def test_forged_traceable_status_with_recomputed_aggregates_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c1, baseline_path, cache_path = self._setup_repo_with_manifest(root)
            payload = json.loads(cache_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["summary"]["manifests"][0]["primary_status"], "NO_TRACE")
            self.assertIn("manifest_blobs", payload)

            # Forge failing manifest to TRACEABLE and recompute all aggregates consistently.
            forged = json.loads(json.dumps(payload))
            row = forged["summary"]["manifests"][0]
            row["primary_status"] = "TRACEABLE"
            row["prompt_dimension"] = "PINNED_OK"
            row["commit_dimension"] = "REACHABLE"
            row["findings"] = []
            for k in forged["summary"]["primary_status"]:
                forged["summary"]["primary_status"][k] = 0
            forged["summary"]["primary_status"]["TRACEABLE"] = 1
            for p in forged["summary"]["matrix"]:
                for c in forged["summary"]["matrix"][p]:
                    forged["summary"]["matrix"][p][c] = 0
            forged["summary"]["matrix"]["PINNED_OK"]["REACHABLE"] = 1
            for f in forged["summary"]["findings"]:
                forged["summary"]["findings"][f] = 0
            rc, _, err = self._run_from_cache_signed(root, c1, baseline_path, forged, resign=False)
            self.assertEqual(rc, 2)
            self.assertIn("hmac_sha256 verification failed", err)

            # Tamper manifest_blobs SHA while keeping summary untouched.
            bad_blob = json.loads(json.dumps(payload))
            for k in bad_blob["manifest_blobs"]:
                bad_blob["manifest_blobs"][k] = "0" * 40
            rc_blob, _, err_blob = self._run_from_cache(root, c1, baseline_path, bad_blob)
            self.assertEqual(rc_blob, 2)
            self.assertIn("manifest blob SHA mismatch", err_blob)

            # Missing manifest_blobs binding must also fail closed.
            no_blobs = json.loads(json.dumps(payload))
            del no_blobs["manifest_blobs"]
            rc_missing, _, err_missing = self._run_from_cache(root, c1, baseline_path, no_blobs)
            self.assertEqual(rc_missing, 2)
            self.assertIn("INCOMPLETE:", err_missing)

    def test_newline_manifest_path_fails_closed_on_emit_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "t@example.invalid"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            bad_dir = root / "14-ai-development" / "work-items" / "AID-2026-999\nshadow"
            bad_dir.mkdir(parents=True, exist_ok=True)
            (bad_dir / "manifest.yaml").write_text("work_item_id: AID-2026-999\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(["git", "commit", "-qm", "add newline manifest"], cwd=root, check=True)
            c1 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            baseline_path = root / "baseline.json"
            cache_path = root / "audit-cache.json"
            err_emit = io.StringIO()
            with redirect_stderr(err_emit):
                rc_emit = pct_main([
                    "--root", str(root),
                    "--commit", c1,
                    "--base", c1,
                    "--emit-baseline", str(baseline_path),
                    "--emit-audit-cache", str(cache_path),
                ])
            self.assertEqual(rc_emit, 2)
            self.assertIn("INCOMPLETE:", err_emit.getvalue())

            # Forged empty cache must also fail closed with exit 2 against the newline-path commit.
            baseline_path.write_text(
                json.dumps({"schema_version": 1, "commit": c1, "manifests": {}}),
                encoding="utf-8",
            )
            forged_empty = {
                "schema_version": 1,
                "commit": c1,
                "base": c1,
                "manifest_blobs": {},
                "summary": summarize([]),
            }
            rc_replay, _, err_replay = self._run_from_cache(root, c1, baseline_path, forged_empty)
            self.assertEqual(rc_replay, 2)
            self.assertIn("INCOMPLETE:", err_replay)

    def test_backslash_manifest_path_collision_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            normal_dir = root / "14-ai-development" / "work-items" / "a" / "b"
            normal_dir.mkdir(parents=True, exist_ok=True)
            (normal_dir / "manifest.yaml").write_text("work_item_id: AID-2026-101\n", encoding="utf-8")
            bs_dir = root / "14-ai-development" / "work-items" / "a\\b"
            bs_dir.mkdir(parents=True, exist_ok=True)
            (bs_dir / "manifest.yaml").write_text("work_item_id: AID-2026-102\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(["git", "commit", "-qm", "add colliding backslash and slash manifests"], cwd=root, check=True)
            c1 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            from scripts.ci.check_prompt_commit_trace import _GitBatchReader, manifest_paths, read_path_at_commit
            with self.assertRaises(RuntimeError):
                manifest_paths(root, c1)
            with self.assertRaises(ValueError):
                read_path_at_commit(root, c1, "14-ai-development/work-items/a\\b/manifest.yaml")
            reader = _GitBatchReader(root)
            try:
                with self.assertRaises(ValueError):
                    reader.read_path_at_commit(c1, "14-ai-development/work-items/a\\b/manifest.yaml")
            finally:
                reader.close()

            baseline_path = root / "baseline.json"
            cache_path = root / "audit-cache.json"
            err_emit = io.StringIO()
            with redirect_stderr(err_emit):
                rc_emit = pct_main([
                    "--root", str(root),
                    "--commit", c1,
                    "--base", c1,
                    "--emit-baseline", str(baseline_path),
                    "--emit-audit-cache", str(cache_path),
                ])
            self.assertEqual(rc_emit, 2)
            self.assertIn("INCOMPLETE:", err_emit.getvalue())

            baseline_path.write_text(
                json.dumps({"schema_version": 1, "commit": c1, "manifests": {}}),
                encoding="utf-8",
            )
            forged_empty = {
                "schema_version": 1,
                "commit": c1,
                "base": c1,
                "manifest_blobs": {},
                "summary": summarize([]),
            }
            rc_replay, _, err_replay = self._run_from_cache(root, c1, baseline_path, forged_empty)
            self.assertEqual(rc_replay, 2)
            self.assertIn("INCOMPLETE:", err_replay)

    def test_valid_hmac_replay_skips_audit_and_missing_or_wrong_key_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c1, baseline_path, cache_path = self._setup_repo_with_manifest(root)
            payload = json.loads(cache_path.read_text(encoding="utf-8"))
            self.assertIn("hmac_sha256", payload)

            out, err = io.StringIO(), io.StringIO()
            with mock.patch(
                "scripts.ci.check_prompt_commit_trace.audit",
                side_effect=AssertionError("audit() must not run on valid HMAC replay"),
            ), redirect_stdout(out), redirect_stderr(err):
                rc_ok = pct_main([
                    "--root", str(root),
                    "--commit", c1,
                    "--base", c1,
                    "--from-audit-cache", str(cache_path),
                    "--baseline", str(baseline_path),
                    "--base-snapshot", str(baseline_path),
                    "--json",
                ])
            self.assertEqual(rc_ok, 0, err.getvalue())

            bad_blobs = json.loads(json.dumps(payload))
            for k in bad_blobs["manifest_blobs"]:
                bad_blobs["manifest_blobs"][k] = "0" * 40
            rc_blobs, _, err_blobs = self._run_from_cache(root, c1, baseline_path, bad_blobs)
            self.assertEqual(rc_blobs, 2)
            self.assertIn("manifest blob SHA mismatch", err_blobs)

            for bad_env in ({}, {"AIMBA_AUDIT_CACHE_HMAC_KEY": "   "}, {"AIMBA_AUDIT_CACHE_HMAC_KEY": "wrong-key"}):
                with mock.patch.dict(os.environ, bad_env, clear=True):
                    err_k = io.StringIO()
                    with redirect_stderr(err_k):
                        rc_k = pct_main([
                            "--root", str(root),
                            "--commit", c1,
                            "--base", c1,
                            "--from-audit-cache", str(cache_path),
                            "--baseline", str(baseline_path),
                            "--base-snapshot", str(baseline_path),
                        ])
                    self.assertEqual(rc_k, 2)
                    self.assertIn("INCOMPLETE:", err_k.getvalue())
            with mock.patch.dict(os.environ, {}, clear=True):
                err_e = io.StringIO()
                with redirect_stderr(err_e):
                    rc_e = pct_main([
                        "--root", str(root),
                        "--commit", c1,
                        "--base", c1,
                        "--emit-baseline", str(root / "b2.json"),
                        "--emit-audit-cache", str(root / "c2.json"),
                    ])
                self.assertEqual(rc_e, 2)
                self.assertIn("INCOMPLETE:", err_e.getvalue())
