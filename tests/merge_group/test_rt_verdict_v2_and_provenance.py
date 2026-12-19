#!/usr/bin/env python3
"""Unit tests for Layer-12 rt_verdict_v2 schema, CLI, ledger freshness, and SHA provenance (#3328)."""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
CI_DIR = REPO / "scripts" / "ci"
if str(CI_DIR) not in sys.path:
    sys.path.insert(0, str(CI_DIR))

import rt_gates_provenance as prov  # noqa: E402
import rt_verdict_v2 as verdict_v2  # noqa: E402


class RtVerdictV2AndProvenanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    @staticmethod
    def _all_20_pass_gates() -> tuple[list[dict[str, str]], dict[str, int]]:
        results = [
            {"id": f"RT-{idx:02d}", "state": "PASS", "reason": "proven"}
            for idx in range(1, 21)
        ]
        counts = {"PASS": 20, "FAIL": 0, "UNVERIFIED": 0, "unexpected_unverified": 0}
        return results, counts

    def _write_ledger(self, sha: str) -> None:
        ledger = self.root / verdict_v2.DEFAULT_LEDGER_RELPATH
        ledger.parent.mkdir(parents=True, exist_ok=True)
        ledger.write_text(
            f"# RT Ledger\n- **锚定基线 SHA**：`{sha}`\n",
            encoding="utf-8",
        )

    def test_schema_file_exists_and_declares_three_axes(self) -> None:
        schema_path = CI_DIR / "schemas" / "rt_verdict_v2.schema.json"
        self.assertTrue(schema_path.is_file())
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        props = schema["properties"]
        self.assertEqual(props["claim_status"]["enum"], ["VERIFIED", "UNVERIFIED", "FALSIFIED"])
        self.assertEqual(props["evidence_freshness"]["enum"], ["FRESH", "STALE"])
        self.assertEqual(props["gate_action"]["enum"], ["PASS", "BLOCK_RELEASE", "FAIL"])
        self.assertEqual(props["commit_sha"]["pattern"], "^[0-9a-f]{40}$")

    def test_provenance_rejects_unknown_and_non_hex_sha(self) -> None:
        for bad in ("UNKNOWN", "unknown", "", "abc123", "z" * 40, None):
            with self.subTest(bad=bad):
                with self.assertRaises(prov.CommitShaResolutionError):
                    prov.validate_commit_sha(bad)
        self.assertEqual(prov.validate_commit_sha("a" * 40), "a" * 40)

    def test_provenance_fails_closed_in_non_git_directory(self) -> None:
        with self.assertRaises(prov.CommitShaResolutionError):
            prov.resolve_commit_sha_strict(self.root)

    def test_check_ledger_freshness_stale_when_sha_lags(self) -> None:
        def _git(*args: str) -> str:
            proc = subprocess.run(
                ["git", *args],
                cwd=self.root,
                check=True,
                capture_output=True,
                text=True,
            )
            return proc.stdout.strip()

        _git("init", "-q")
        _git("config", "user.email", "test@example.com")
        _git("config", "user.name", "Test")
        (self.root / "README.md").write_text("baseline\n", encoding="utf-8")
        _git("add", "README.md")
        _git("commit", "-q", "-m", "baseline")
        stale_sha = _git("rev-parse", "HEAD")

        # Docs-only descendant commit so bypassing allow_ancestor_when_rt_unchanged
        # would fail open and return FRESH unless default strictness is enforced.
        self._write_ledger(stale_sha)
        (self.root / "docs-note.md").write_text("docs-only update\n", encoding="utf-8")
        _git("add", "docs-note.md", verdict_v2.DEFAULT_LEDGER_RELPATH)
        _git("commit", "-q", "-m", "docs-only descendant")
        head_sha = _git("rev-parse", "HEAD")

        freshness, h, l, reason = verdict_v2.check_ledger_freshness(self.root)
        self.assertEqual(freshness, verdict_v2.FRESHNESS_STALE)
        self.assertEqual(h, head_sha)
        self.assertEqual(l, stale_sha)
        self.assertIn("lags behind HEAD", reason)
        rc, payload = verdict_v2.compute_three_axis_verdict(
            [{"id": "RT-01", "state": "PASS", "reason": "ok"}],
            {"PASS": 1, "FAIL": 0, "UNVERIFIED": 0, "unexpected_unverified": 0},
            head_sha=h,
            ledger_sha=l,
            freshness=freshness,
            freshness_reason=reason,
        )
        self.assertEqual(rc, verdict_v2.EXIT_UNVERIFIED)
        self.assertEqual(payload["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)

    def test_check_ledger_freshness_stale_when_head_unresolvable(self) -> None:
        self._write_ledger("a" * 40)
        freshness, h, l, reason = verdict_v2.check_ledger_freshness(self.root)
        self.assertEqual(freshness, verdict_v2.FRESHNESS_STALE)
        self.assertIsNone(h)
        self.assertIsNone(l)
        self.assertIn("fail-closed", reason)

    def test_check_ledger_freshness_fresh_when_sha_matches(self) -> None:
        head_sha = "c" * 40
        self._write_ledger(head_sha)
        with mock.patch.object(verdict_v2, "resolve_commit_sha_strict", return_value=head_sha):
            freshness, h, l, _ = verdict_v2.check_ledger_freshness(self.root)
        self.assertEqual(freshness, verdict_v2.FRESHNESS_FRESH)
        self.assertEqual(h, head_sha)
        self.assertEqual(l, head_sha)

    def test_compute_three_axis_verdict_fail_closed_exit_codes(self) -> None:
        results = [{"id": "RT-01", "state": "PASS", "reason": "ok"}]
        code, payload = verdict_v2.compute_three_axis_verdict(
            results,
            {"PASS": 1, "FAIL": 0, "UNVERIFIED": 0, "unexpected_unverified": 0},
            head_sha="a" * 40,
            ledger_sha="b" * 40,
            freshness=verdict_v2.FRESHNESS_STALE,
            freshness_reason="stale",
        )
        self.assertEqual(code, verdict_v2.EXIT_UNVERIFIED)
        self.assertEqual(payload["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)
        self.assertEqual(payload["exit_code"], 2)

        unv_results, unv_counts = self._all_20_pass_gates()
        unv_results[1] = {"id": "RT-02", "state": "UNVERIFIED", "reason": "pending"}
        unv_counts = {"PASS": 19, "FAIL": 0, "UNVERIFIED": 1, "unexpected_unverified": 0}
        code_unv, payload_unv = verdict_v2.compute_three_axis_verdict(
            unv_results,
            unv_counts,
            head_sha="a" * 40,
            ledger_sha="a" * 40,
            freshness=verdict_v2.FRESHNESS_FRESH,
            strict_unverified=True,
            spec_commit_sha="a" * 40,
            expected_spec_sha="a" * 40,
        )
        self.assertEqual(code_unv, verdict_v2.EXIT_UNVERIFIED)
        self.assertEqual(payload_unv["claim_status"], verdict_v2.CLAIM_UNVERIFIED)

        code_fail, payload_fail = verdict_v2.compute_three_axis_verdict(
            [{"id": "RT-03", "state": "FAIL", "reason": "broken"}],
            {"PASS": 0, "FAIL": 1, "UNVERIFIED": 0, "unexpected_unverified": 0},
            head_sha="a" * 40,
            ledger_sha="a" * 40,
            freshness=verdict_v2.FRESHNESS_FRESH,
            spec_commit_sha="a" * 40,
            expected_spec_sha="a" * 40,
        )
        self.assertEqual(code_fail, verdict_v2.EXIT_FAIL)
        self.assertEqual(payload_fail["claim_status"], verdict_v2.CLAIM_FALSIFIED)

    def test_schema_exit_code_enums_match_verdict_v2_constants(self) -> None:
        schema_path = Path(__file__).resolve().parents[2] / "scripts" / "ci" / "schemas" / "rt_verdict_v2.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        expected_codes = [verdict_v2.EXIT_PASS, verdict_v2.EXIT_FAIL, verdict_v2.EXIT_UNVERIFIED]
        self.assertEqual(schema["properties"]["exit_code"]["enum"], expected_codes)
        self.assertEqual(schema["properties"]["process_exit_code"]["enum"], expected_codes)
        self.assertNotIn(3, schema["properties"]["exit_code"]["enum"])
        self.assertNotIn(3, schema["properties"]["process_exit_code"]["enum"])

    def test_empty_or_mismatched_results_fail_closed(self) -> None:
        code_empty, payload_empty = verdict_v2.compute_three_axis_verdict(
            [],
            {"PASS": 0, "FAIL": 0, "UNVERIFIED": 0, "unexpected_unverified": 0},
            head_sha="a" * 40,
            ledger_sha="a" * 40,
            freshness=verdict_v2.FRESHNESS_FRESH,
            strict_unverified=False,
        )
        self.assertEqual(code_empty, verdict_v2.EXIT_UNVERIFIED)
        self.assertEqual(payload_empty["claim_status"], verdict_v2.CLAIM_UNVERIFIED)
        self.assertEqual(payload_empty["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)

        code_mismatch, payload_mismatch = verdict_v2.compute_three_axis_verdict(
            [{"id": "RT-01", "state": "UNVERIFIED", "reason": "pending"}],
            {"PASS": 1, "FAIL": 0, "UNVERIFIED": 0, "unexpected_unverified": 0},
            head_sha="a" * 40,
            ledger_sha="a" * 40,
            freshness=verdict_v2.FRESHNESS_FRESH,
            strict_unverified=False,
        )
        self.assertEqual(code_mismatch, verdict_v2.EXIT_UNVERIFIED)
        self.assertEqual(payload_mismatch["claim_status"], verdict_v2.CLAIM_UNVERIFIED)
        self.assertEqual(payload_mismatch["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)

    def test_cli_main_writes_verdict_and_enforces_exit_codes(self) -> None:
        head_sha = "d" * 40
        spec_sha = "c" * 40
        self._write_ledger(head_sha)
        results_json = self.root / "results.json"
        all_results, all_counts = self._all_20_pass_gates()
        results_json.write_text(
            json.dumps({"results": all_results, "counts": all_counts, "spec_commit_sha": spec_sha}),
            encoding="utf-8",
        )
        verdict_out = self.root / "out" / "verdict.json"
        buf = io.StringIO()
        with mock.patch.object(verdict_v2, "resolve_commit_sha_strict", return_value=head_sha):
            with contextlib.redirect_stdout(buf):
                rc = verdict_v2.main([
                    "--repo-root", str(self.root),
                    "--results-json", str(results_json),
                    "--verdict-out", str(verdict_out),
                    "--expected-spec-sha", spec_sha,
                ])
        self.assertEqual(rc, verdict_v2.EXIT_PASS)
        written = json.loads(verdict_out.read_text(encoding="utf-8"))
        self.assertEqual(written["claim_status"], verdict_v2.CLAIM_VERIFIED)
        self.assertEqual(written["evidence_freshness"], verdict_v2.FRESHNESS_FRESH)
        self.assertEqual(written["gate_action"], verdict_v2.ACTION_PASS)

        # Default CLI mode omitting --expected-spec-sha must fail-closed with EXIT_UNVERIFIED (2)
        results_no_spec = self.root / "results_no_spec.json"
        results_no_spec.write_text(
            json.dumps({"results": all_results, "counts": all_counts}),
            encoding="utf-8",
        )
        no_spec_verdict_out = self.root / "out" / "verdict_no_spec.json"
        buf_no_spec = io.StringIO()
        with mock.patch.object(verdict_v2, "resolve_commit_sha_strict", return_value=head_sha):
            with contextlib.redirect_stdout(buf_no_spec):
                rc_no_spec = verdict_v2.main([
                    "--repo-root", str(self.root),
                    "--results-json", str(results_no_spec),
                    "--verdict-out", str(no_spec_verdict_out),
                    "--allow-stale-ledger",
                    "--no-strict-unverified",
                ])
        self.assertEqual(rc_no_spec, verdict_v2.EXIT_UNVERIFIED)
        self.assertIn("gate_action=BLOCK_RELEASE", buf_no_spec.getvalue())
        no_spec_written = json.loads(no_spec_verdict_out.read_text(encoding="utf-8"))
        self.assertEqual(no_spec_written["claim_status"], verdict_v2.CLAIM_UNVERIFIED)
        self.assertEqual(no_spec_written["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)
        self.assertIn("spec_commit_sha/expected_spec_sha", no_spec_written["freshness_reason"])

        # Omitting --expected-spec-sha even when results JSON carries spec_commit_sha must fail-closed
        buf_missing_expected = io.StringIO()
        with mock.patch.object(verdict_v2, "resolve_commit_sha_strict", return_value=head_sha):
            with contextlib.redirect_stdout(buf_missing_expected):
                rc_missing_expected = verdict_v2.main([
                    "--repo-root", str(self.root),
                    "--results-json", str(results_json),
                    "--allow-stale-ledger",
                    "--no-strict-unverified",
                ])
        self.assertEqual(rc_missing_expected, verdict_v2.EXIT_UNVERIFIED)
        self.assertIn("gate_action=BLOCK_RELEASE", buf_missing_expected.getvalue())

        # Removed --allow-unbound-spec-sha bypass flag must be rejected by CLI parser
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as cm:
                verdict_v2.main([
                    "--repo-root", str(self.root),
                    "--results-json", str(results_no_spec),
                    "--allow-unbound-spec-sha",
                ])
        self.assertNotEqual(cm.exception.code, 0)

        # Missing --results-json (empty results) must fail-closed with EXIT_UNVERIFIED (2)
        buf_empty = io.StringIO()
        with mock.patch.object(verdict_v2, "resolve_commit_sha_strict", return_value=head_sha):
            with contextlib.redirect_stdout(buf_empty):
                rc_empty = verdict_v2.main(["--repo-root", str(self.root), "--no-strict-unverified"])
        self.assertEqual(rc_empty, verdict_v2.EXIT_UNVERIFIED)
        self.assertIn("gate_action=BLOCK_RELEASE", buf_empty.getvalue())

        # Stale ledger via CLI (with valid matching --expected-spec-sha) must fail-closed due to ledger staleness
        self._write_ledger("e" * 40)
        stale_verdict_out = self.root / "out" / "verdict_stale.json"
        buf2 = io.StringIO()
        with mock.patch.object(verdict_v2, "resolve_commit_sha_strict", return_value=head_sha):
            with contextlib.redirect_stdout(buf2):
                rc2 = verdict_v2.main([
                    "--repo-root", str(self.root),
                    "--results-json", str(results_json),
                    "--expected-spec-sha", spec_sha,
                    "--verdict-out", str(stale_verdict_out),
                ])
        self.assertEqual(rc2, verdict_v2.EXIT_UNVERIFIED)
        self.assertIn("gate_action=BLOCK_RELEASE", buf2.getvalue())
        stale_written = json.loads(stale_verdict_out.read_text(encoding="utf-8"))
        self.assertEqual(stale_written["claim_status"], verdict_v2.CLAIM_VERIFIED)
        self.assertEqual(stale_written["evidence_freshness"], verdict_v2.FRESHNESS_STALE)
        self.assertEqual(stale_written["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)
        self.assertIn("lags behind HEAD", stale_written["freshness_reason"])
        self.assertNotIn("spec_commit_sha", stale_written["freshness_reason"])

    def test_allow_unchanged_rt_ancestor_with_real_git_repo(self) -> None:
        subprocess.run(["git", "init", "-q"], cwd=str(self.root), check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(self.root), check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=str(self.root), check=True)
        (self.root / "README.md").write_text("v1\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=str(self.root), check=True)
        subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=str(self.root), check=True)
        base_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(self.root), text=True).strip()
        self._write_ledger(base_sha)
        (self.root / "README.md").write_text("v2\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=str(self.root), check=True)
        subprocess.run(["git", "commit", "-q", "-m", "docs"], cwd=str(self.root), check=True)
        freshness, _, _, _ = verdict_v2.check_ledger_freshness(
            self.root, allow_ancestor_when_rt_unchanged=True
        )
        self.assertEqual(freshness, verdict_v2.FRESHNESS_FRESH)


    def test_verdict_v2_fresh_stale_and_empty_fail_closed(self) -> None:
        head_sha = "c" * 40
        self._write_ledger(head_sha)
        passing_results, passing_counts = self._all_20_pass_gates()

        # 1. Passing results + FRESH ledger -> EXIT_PASS + ACTION_PASS
        with mock.patch.object(verdict_v2, "resolve_commit_sha_strict", return_value=head_sha):
            freshness, resolved_head, ledger_sha, reason = verdict_v2.check_ledger_freshness(
                self.root, allow_ancestor_when_rt_unchanged=True
            )
        rc_pass, payload_pass = verdict_v2.compute_three_axis_verdict(
            passing_results,
            passing_counts,
            head_sha=resolved_head,
            ledger_sha=ledger_sha,
            freshness=freshness,
            freshness_reason=reason,
            spec_commit_sha=head_sha,
            expected_spec_sha=head_sha,
        )
        self.assertEqual(rc_pass, verdict_v2.EXIT_PASS)
        self.assertEqual(payload_pass["gate_action"], verdict_v2.ACTION_PASS)
        self.assertEqual(payload_pass["evidence_freshness"], verdict_v2.FRESHNESS_FRESH)

        # 2. Passing results + STALE ledger -> fail-closed BLOCK_RELEASE + exit 2
        self._write_ledger("d" * 40)
        with mock.patch.object(verdict_v2, "resolve_commit_sha_strict", return_value=head_sha):
            freshness_s, resolved_head_s, ledger_sha_s, reason_s = verdict_v2.check_ledger_freshness(
                self.root, allow_ancestor_when_rt_unchanged=True
            )
        self.assertEqual(freshness_s, verdict_v2.FRESHNESS_STALE)
        rc_stale, payload_stale = verdict_v2.compute_three_axis_verdict(
            passing_results,
            passing_counts,
            head_sha=resolved_head_s,
            ledger_sha=ledger_sha_s,
            freshness=freshness_s,
            freshness_reason=reason_s,
            spec_commit_sha=head_sha,
            expected_spec_sha=head_sha,
        )
        self.assertEqual(rc_stale, verdict_v2.EXIT_UNVERIFIED)
        self.assertEqual(payload_stale["claim_status"], verdict_v2.CLAIM_VERIFIED)
        self.assertEqual(payload_stale["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)
        self.assertEqual(payload_stale["evidence_freshness"], verdict_v2.FRESHNESS_STALE)
        self.assertIn("ledger baseline SHA", payload_stale["freshness_reason"])
        self.assertNotIn("spec_commit_sha", payload_stale["freshness_reason"])

        # 3. Empty results list -> fail-closed BLOCK_RELEASE + exit 2
        self._write_ledger(head_sha)
        with mock.patch.object(verdict_v2, "resolve_commit_sha_strict", return_value=head_sha):
            freshness_e, resolved_head_e, ledger_sha_e, reason_e = verdict_v2.check_ledger_freshness(
                self.root, allow_ancestor_when_rt_unchanged=True
            )
        rc_empty, payload_empty = verdict_v2.compute_three_axis_verdict(
            [],
            {"PASS": 0, "FAIL": 0, "UNVERIFIED": 0, "unexpected_unverified": 0},
            head_sha=resolved_head_e,
            ledger_sha=ledger_sha_e,
            freshness=freshness_e,
            freshness_reason=reason_e,
        )
        self.assertEqual(rc_empty, verdict_v2.EXIT_UNVERIFIED)
        self.assertEqual(payload_empty["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)


    def test_ledger_only_edit_after_rt_change_fails_closed(self) -> None:
        subprocess.run(["git", "init", "-q"], cwd=str(self.root), check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(self.root), check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=str(self.root), check=True)

        # 1. Baseline commit + anchor ledger to baseline SHA
        (self.root / "README.md").write_text("v1\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=str(self.root), check=True)
        subprocess.run(["git", "commit", "-q", "-m", "baseline"], cwd=str(self.root), check=True)
        base_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(self.root), text=True).strip()
        self._write_ledger(base_sha)
        subprocess.run(["git", "add", verdict_v2.DEFAULT_LEDGER_RELPATH], cwd=str(self.root), check=True)
        subprocess.run(["git", "commit", "-q", "-m", "anchor ledger"], cwd=str(self.root), check=True)

        # 2. Modify an RT-scoped implementation file without refreshing ledger
        rt_file = self.root / "scripts" / "ci" / "rt_dummy_impl.py"
        rt_file.parent.mkdir(parents=True, exist_ok=True)
        rt_file.write_text("VALUE = 1\n", encoding="utf-8")
        subprocess.run(["git", "add", "scripts/ci/rt_dummy_impl.py"], cwd=str(self.root), check=True)
        subprocess.run(["git", "commit", "-q", "-m", "rt impl change"], cwd=str(self.root), check=True)
        rt_commit_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(self.root), text=True).strip()

        # 3. Make a ledger-only editorial edit leaving anchored baseline SHA unchanged
        ledger_path = self.root / verdict_v2.DEFAULT_LEDGER_RELPATH
        ledger_path.write_text(
            ledger_path.read_text(encoding="utf-8") + "\nEditorial note without advancing anchor.\n",
            encoding="utf-8",
        )
        subprocess.run(["git", "add", verdict_v2.DEFAULT_LEDGER_RELPATH], cwd=str(self.root), check=True)
        subprocess.run(["git", "commit", "-q", "-m", "ledger-only edit"], cwd=str(self.root), check=True)

        # 4. Must fail closed (STALE + EXIT_UNVERIFIED)
        freshness, head_sha, ledger_sha, reason = verdict_v2.check_ledger_freshness(
            self.root, allow_ancestor_when_rt_unchanged=True
        )
        self.assertEqual(freshness, verdict_v2.FRESHNESS_STALE)
        self.assertEqual(ledger_sha, base_sha)
        self.assertIn("scripts/ci/rt_dummy_impl.py", reason)

        all_pass_results, all_pass_counts = self._all_20_pass_gates()
        rc, payload = verdict_v2.compute_three_axis_verdict(
            all_pass_results,
            all_pass_counts,
            head_sha=head_sha,
            ledger_sha=ledger_sha,
            freshness=freshness,
            freshness_reason=reason,
            spec_commit_sha=head_sha,
            expected_spec_sha=head_sha,
        )
        self.assertEqual(rc, verdict_v2.EXIT_UNVERIFIED)
        self.assertEqual(payload["claim_status"], verdict_v2.CLAIM_VERIFIED)
        self.assertEqual(payload["evidence_freshness"], verdict_v2.FRESHNESS_STALE)
        self.assertEqual(payload["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)
        self.assertIn("scripts/ci/rt_dummy_impl.py", payload["freshness_reason"])
        self.assertNotIn("spec_commit_sha", payload["freshness_reason"])

        # 5. Advancing anchored baseline SHA to the RT commit restores FRESH / PASS
        self._write_ledger(rt_commit_sha)
        subprocess.run(["git", "add", verdict_v2.DEFAULT_LEDGER_RELPATH], cwd=str(self.root), check=True)
        subprocess.run(["git", "commit", "-q", "-m", "advance ledger anchor"], cwd=str(self.root), check=True)
        freshness_ok, head_sha_ok, ledger_sha_ok, reason_ok = verdict_v2.check_ledger_freshness(
            self.root, allow_ancestor_when_rt_unchanged=True
        )
        self.assertEqual(freshness_ok, verdict_v2.FRESHNESS_FRESH)
        self.assertEqual(ledger_sha_ok, rt_commit_sha)
        rc_ok, payload_ok = verdict_v2.compute_three_axis_verdict(
            all_pass_results,
            all_pass_counts,
            head_sha=head_sha_ok,
            ledger_sha=ledger_sha_ok,
            freshness=freshness_ok,
            freshness_reason=reason_ok,
            spec_commit_sha=head_sha_ok,
            expected_spec_sha=head_sha_ok,
        )
        self.assertEqual(rc_ok, verdict_v2.EXIT_PASS)
        self.assertEqual(payload_ok["evidence_freshness"], verdict_v2.FRESHNESS_FRESH)
        self.assertEqual(payload_ok["gate_action"], verdict_v2.ACTION_PASS)


    def test_malformed_results_inputs_fail_closed_to_unverified(self) -> None:
        bad_cases = [
            ("non_list_results", "not-a-list", {"PASS": 0, "FAIL": 0, "UNVERIFIED": 0}),
            ("none_results", None, {"PASS": 0, "FAIL": 0, "UNVERIFIED": 0}),
            ("non_dict_element", [123, {"id": "t1", "state": "PASS"}], {"PASS": 1, "FAIL": 0, "UNVERIFIED": 1}),
            ("missing_id", [{"state": "PASS"}], {"PASS": 1, "FAIL": 0, "UNVERIFIED": 0}),
            ("non_string_id", [{"id": 999, "state": "PASS"}], {"PASS": 1, "FAIL": 0, "UNVERIFIED": 0}),
            ("empty_id", [{"id": "   ", "state": "PASS"}], {"PASS": 1, "FAIL": 0, "UNVERIFIED": 0}),
            ("missing_state", [{"id": "t1"}], {"PASS": 0, "FAIL": 0, "UNVERIFIED": 1}),
            ("non_string_state", [{"id": "t1", "state": 1}], {"PASS": 0, "FAIL": 0, "UNVERIFIED": 1}),
            ("non_dict_counts", [{"id": "t1", "state": "PASS"}], ["bad"]),
            ("bool_counts", [{"id": "t1", "state": "PASS"}], {"PASS": True, "FAIL": 0, "UNVERIFIED": 0}),
        ]
        for label, bad_results, bad_counts in bad_cases:
            with self.subTest(label=label):
                rc, payload = verdict_v2.compute_three_axis_verdict(
                    bad_results,
                    bad_counts,
                    head_sha="a" * 40,
                    ledger_sha="a" * 40,
                    freshness=verdict_v2.FRESHNESS_FRESH,
                    strict_unverified=False,
                    allow_stale_ledger=True,
                )
                self.assertEqual(rc, verdict_v2.EXIT_UNVERIFIED)
                self.assertEqual(payload["claim_status"], verdict_v2.CLAIM_UNVERIFIED)
                self.assertEqual(payload["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)
                self.assertEqual(payload["exit_code"], verdict_v2.EXIT_UNVERIFIED)

    def test_main_malformed_results_json_fails_closed_to_unverified(self) -> None:
        subprocess.run(["git", "init", "-q"], cwd=str(self.root), check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(self.root), check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=str(self.root), check=True)
        self._write_ledger("a" * 40)
        subprocess.run(["git", "add", verdict_v2.DEFAULT_LEDGER_RELPATH], cwd=str(self.root), check=True)
        subprocess.run(["git", "commit", "-q", "-m", "anchor"], cwd=str(self.root), check=True)
        head_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(self.root), text=True).strip()
        self._write_ledger(head_sha)
        subprocess.run(["git", "add", verdict_v2.DEFAULT_LEDGER_RELPATH], cwd=str(self.root), check=True)
        subprocess.run(["git", "commit", "-q", "-m", "sync"], cwd=str(self.root), check=True)

        for idx, raw_text in enumerate([
            '{"results": "not-a-list", "counts": {}}',
            '{"results": [42, {"state": "PASS"}], "counts": {"PASS": 1}}',
            'not valid json {',
        ]):
            with self.subTest(idx=idx):
                res_path = self.root / f"bad_results_{idx}.json"
                out_path = self.root / f"verdict_{idx}.json"
                res_path.write_text(raw_text, encoding="utf-8")
                rc = verdict_v2.main([
                    "--repo-root", str(self.root),
                    "--results-json", str(res_path),
                    "--verdict-out", str(out_path),
                    "--allow-unchanged-rt-ancestor",
                ])
                self.assertEqual(rc, verdict_v2.EXIT_UNVERIFIED)
                verdict = json.loads(out_path.read_text(encoding="utf-8"))
                self.assertEqual(verdict["claim_status"], verdict_v2.CLAIM_UNVERIFIED)
                self.assertEqual(verdict["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)

    def test_unresolvable_or_invalid_head_sha_fails_closed_even_with_allow_stale_ledger(self) -> None:
        results = [{"id": "RT-04", "state": "PASS", "reason": "verified"}]
        counts = {"PASS": 1, "FAIL": 0, "UNVERIFIED": 0, "unexpected_unverified": 0}
        for label, bad_sha in [
            ("none", None),
            ("unknown", "UNKNOWN"),
            ("all_zeros", "0" * 40),
            ("malformed", "not-a-sha"),
        ]:
            with self.subTest(label=label):
                rc, payload = verdict_v2.compute_three_axis_verdict(
                    results,
                    counts,
                    head_sha=bad_sha,
                    ledger_sha="a" * 40,
                    freshness=verdict_v2.FRESHNESS_STALE,
                    freshness_reason="HEAD commit SHA unresolvable (fail-closed)",
                    strict_unverified=False,
                    allow_stale_ledger=True,
                )
                self.assertEqual(rc, verdict_v2.EXIT_UNVERIFIED)
                self.assertIsNone(payload["commit_sha"])
                self.assertEqual(payload["claim_status"], verdict_v2.CLAIM_UNVERIFIED)
                self.assertEqual(payload["evidence_freshness"], verdict_v2.FRESHNESS_STALE)
                self.assertEqual(payload["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)
                self.assertEqual(payload["exit_code"], verdict_v2.EXIT_UNVERIFIED)
                self.assertEqual(payload["process_exit_code"], verdict_v2.EXIT_UNVERIFIED)
                self.assertEqual(
                    payload["ci_policy"]["effective_ci_action"],
                    verdict_v2.ACTION_BLOCK_RELEASE,
                )

    def test_main_unresolvable_git_head_fails_closed_with_allow_stale_ledger(self) -> None:
        out_path = self.root / "verdict_no_git.json"
        res_path = self.root / "results_ok.json"
        res_path.write_text(
            json.dumps(
                {
                    "results": [{"id": "RT-04", "state": "PASS", "reason": "ok"}],
                    "counts": {"PASS": 1, "FAIL": 0, "UNVERIFIED": 0},
                }
            ),
            encoding="utf-8",
        )
        rc = verdict_v2.main([
            "--repo-root", str(self.root),
            "--results-json", str(res_path),
            "--verdict-out", str(out_path),
            "--allow-stale-ledger",
        ])
        self.assertEqual(rc, verdict_v2.EXIT_UNVERIFIED)
        verdict = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertIsNone(verdict["commit_sha"])
        self.assertEqual(verdict["claim_status"], verdict_v2.CLAIM_UNVERIFIED)
        self.assertEqual(verdict["evidence_freshness"], verdict_v2.FRESHNESS_STALE)
        self.assertEqual(verdict["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)
        self.assertEqual(verdict["exit_code"], verdict_v2.EXIT_UNVERIFIED)
        self.assertEqual(verdict["process_exit_code"], verdict_v2.EXIT_UNVERIFIED)

    def test_negative_counts_and_unexpected_unverified_fail_closed(self) -> None:
        results = [{"id": "RT-01", "state": "PASS", "reason": "ok"}]
        for label, bad_counts in [
            ("negative_unexpected_unverified", {"PASS": 1, "FAIL": 0, "UNVERIFIED": 0, "unexpected_unverified": -1}),
            ("negative_pass", {"PASS": -1, "FAIL": 0, "UNVERIFIED": 0}),
            ("negative_fail", {"PASS": 1, "FAIL": -1, "UNVERIFIED": 0}),
            ("negative_unverified", {"PASS": 1, "FAIL": 0, "UNVERIFIED": -1}),
        ]:
            with self.subTest(label=label):
                rc, payload = verdict_v2.compute_three_axis_verdict(
                    results,
                    bad_counts,
                    head_sha="a" * 40,
                    ledger_sha="a" * 40,
                    freshness=verdict_v2.FRESHNESS_FRESH,
                    strict_unverified=True,
                    allow_stale_ledger=False,
                )
                self.assertEqual(rc, verdict_v2.EXIT_UNVERIFIED)
                self.assertEqual(payload["claim_status"], verdict_v2.CLAIM_UNVERIFIED)
                self.assertEqual(payload["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)
                self.assertEqual(payload["exit_code"], verdict_v2.EXIT_UNVERIFIED)
                self.assertEqual(payload["process_exit_code"], verdict_v2.EXIT_UNVERIFIED)

    def test_validate_commit_sha_rejects_all_zero_sha(self) -> None:
        with self.assertRaises(prov.CommitShaResolutionError):
            prov.validate_commit_sha("0" * 40)

    def test_invalid_or_all_zero_ledger_sha_fails_closed(self) -> None:
        results = [{"id": "RT-01", "state": "PASS", "reason": "ok"}]
        counts = {"PASS": 1, "FAIL": 0, "UNVERIFIED": 0, "unexpected_unverified": 0}
        for label, bad_ledger in [
            ("all_zeros", "0" * 40),
            ("unknown", "UNKNOWN"),
            ("malformed", "not-a-sha"),
        ]:
            with self.subTest(label=label):
                rc, payload = verdict_v2.compute_three_axis_verdict(
                    results,
                    counts,
                    head_sha="a" * 40,
                    ledger_sha=bad_ledger,
                    freshness=verdict_v2.FRESHNESS_FRESH,
                    strict_unverified=False,
                    allow_stale_ledger=True,
                )
                self.assertEqual(rc, verdict_v2.EXIT_UNVERIFIED)
                self.assertIsNone(payload["ledger_baseline_sha"])
                self.assertEqual(payload["claim_status"], verdict_v2.CLAIM_UNVERIFIED)
                self.assertEqual(payload["evidence_freshness"], verdict_v2.FRESHNESS_STALE)
                self.assertEqual(payload["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)
                self.assertEqual(payload["exit_code"], verdict_v2.EXIT_UNVERIFIED)
                self.assertEqual(payload["process_exit_code"], verdict_v2.EXIT_UNVERIFIED)

    def test_schema_forbids_all_zero_sha_on_all_commit_sha_fields(self) -> None:
        schema_path = REPO / "scripts" / "ci" / "schemas" / "rt_verdict_v2.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        zero_const = {"const": "0" * 40}
        self.assertEqual(schema["properties"]["commit_sha"]["not"], zero_const)
        self.assertEqual(schema["properties"]["ledger_baseline_sha"]["not"], zero_const)
        self.assertEqual(
            schema["properties"]["dst_provenance"]["properties"]["commit_sha"]["not"],
            zero_const,
        )
        try:
            import jsonschema
        except ImportError:
            return
        validator = jsonschema.Draft202012Validator(schema)
        base = {
            "schema_version": 2,
            "commit_sha": "a" * 40,
            "ledger_baseline_sha": "a" * 40,
            "generated_at": "2026-12-14T00:00:00Z",
            "claim_status": "VERIFIED",
            "evidence_freshness": "FRESH",
            "gate_action": "PASS",
            "exit_code": 0,
            "process_exit_code": 0,
            "ci_policy": {
                "strict_unverified": True,
                "allow_stale_ledger": False,
                "effective_ci_action": "PASS",
            },
            "summary": {"pass": 20, "fail": 0, "unverified": 0, "unexpected_unverified": 0},
            "dst_provenance": {
                "commit_sha": "a" * 40,
                "dst_seed_u64": 42,
                "fault_profile_id": "fp-1",
                "invariant_suite_version": "v1",
                "trace_digest_sha256": "b" * 64,
                "replay_cmd": "cargo test",
            },
            "gates": [
                {"id": f"RT-{idx:02d}", "state": "PASS", "claim_status": "VERIFIED", "reason": "ok"}
                for idx in range(1, 21)
            ],
        }
        self.assertEqual(list(validator.iter_errors(base)), [])
        for field_name, mutator in [
            ("commit_sha", lambda d: d.__setitem__("commit_sha", "0" * 40)),
            ("ledger_baseline_sha", lambda d: d.__setitem__("ledger_baseline_sha", "0" * 40)),
            ("dst_provenance.commit_sha", lambda d: d["dst_provenance"].__setitem__("commit_sha", "0" * 40)),
        ]:
            with self.subTest(field=field_name):
                candidate = json.loads(json.dumps(base))
                mutator(candidate)
                self.assertTrue(list(validator.iter_errors(candidate)))

    def test_missing_ledger_sha_with_fresh_flag_fails_closed(self) -> None:
        results = [{"id": "RT-01", "state": "PASS", "reason": "ok"}]
        counts = {"PASS": 1, "FAIL": 0, "UNVERIFIED": 0, "unexpected_unverified": 0}
        rc, payload = verdict_v2.compute_three_axis_verdict(
            results,
            counts,
            head_sha="a" * 40,
            ledger_sha=None,
            freshness=verdict_v2.FRESHNESS_FRESH,
        )
        self.assertEqual(rc, verdict_v2.EXIT_UNVERIFIED)
        self.assertEqual(payload["exit_code"], verdict_v2.EXIT_UNVERIFIED)
        self.assertEqual(payload["process_exit_code"], verdict_v2.EXIT_UNVERIFIED)
        self.assertEqual(payload["evidence_freshness"], verdict_v2.FRESHNESS_STALE)
        self.assertEqual(payload["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)
        self.assertIsNone(payload["ledger_baseline_sha"])

    def test_schema_forbids_null_provenance_sha_with_pass_fresh_or_zero_exit(self) -> None:
        from jsonschema import Draft202012Validator

        schema = json.loads(
            (REPO / "scripts/ci/schemas/rt_verdict_v2.schema.json").read_text(encoding="utf-8")
        )
        validator = Draft202012Validator(schema)
        results, counts = self._all_20_pass_gates()
        _, valid_payload = verdict_v2.compute_three_axis_verdict(
            results,
            counts,
            head_sha="a" * 40,
            ledger_sha="b" * 40,
            freshness=verdict_v2.FRESHNESS_FRESH,
            spec_commit_sha="a" * 40,
            expected_spec_sha="a" * 40,
        )
        self.assertEqual(list(validator.iter_errors(valid_payload)), [])
        for field in ("commit_sha", "ledger_baseline_sha"):
            with self.subTest(field=field):
                bad = dict(valid_payload)
                bad[field] = None
                self.assertTrue(
                    list(validator.iter_errors(bad)),
                    f"Schema must reject null {field} on PASS/FRESH/process_exit_code=0 payload",
                )

    def test_incomplete_rt_suite_fails_closed_and_schema_rejects_partial_pass(self) -> None:
        from jsonschema import Draft202012Validator

        schema = json.loads(
            (REPO / "scripts/ci/schemas/rt_verdict_v2.schema.json").read_text(encoding="utf-8")
        )
        validator = Draft202012Validator(schema)
        rc, payload = verdict_v2.compute_three_axis_verdict(
            [{"id": "RT-01", "state": "PASS", "reason": "single gate passed"}],
            {"PASS": 1, "FAIL": 0, "UNVERIFIED": 0, "unexpected_unverified": 0},
            head_sha="a" * 40,
            ledger_sha="a" * 40,
            freshness=verdict_v2.FRESHNESS_FRESH,
            spec_commit_sha="a" * 40,
            expected_spec_sha="a" * 40,
        )
        self.assertEqual(rc, verdict_v2.EXIT_UNVERIFIED)
        self.assertEqual(payload["claim_status"], verdict_v2.CLAIM_UNVERIFIED)
        self.assertEqual(payload["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)
        self.assertEqual(payload["exit_code"], verdict_v2.EXIT_UNVERIFIED)
        self.assertEqual(payload["process_exit_code"], verdict_v2.EXIT_UNVERIFIED)

        forged_pass = dict(payload)
        forged_pass["claim_status"] = verdict_v2.CLAIM_VERIFIED
        forged_pass["gate_action"] = verdict_v2.ACTION_PASS
        forged_pass["exit_code"] = 0
        forged_pass["process_exit_code"] = 0
        self.assertTrue(list(validator.iter_errors(forged_pass)))

    def test_duplicate_rt_gate_ids_fail_closed(self) -> None:
        dup_results = [
            {"id": "RT-01", "state": "PASS", "reason": "dup"},
            {"id": "RT-01", "state": "PASS", "reason": "dup"},
        ] + [
            {"id": f"RT-{idx:02d}", "state": "PASS", "reason": "ok"}
            for idx in range(2, 20)
        ]
        counts = {"PASS": 20, "FAIL": 0, "UNVERIFIED": 0, "unexpected_unverified": 0}
        rc, payload = verdict_v2.compute_three_axis_verdict(
            dup_results,
            counts,
            head_sha="a" * 40,
            ledger_sha="a" * 40,
            freshness=verdict_v2.FRESHNESS_FRESH,
        )
        self.assertEqual(rc, verdict_v2.EXIT_UNVERIFIED)
        self.assertEqual(payload["claim_status"], verdict_v2.CLAIM_UNVERIFIED)
        self.assertEqual(payload["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)
        self.assertEqual(payload["process_exit_code"], verdict_v2.EXIT_UNVERIFIED)

    def test_meta_gate_script_changes_invalidate_ledger_freshness(self) -> None:
        meta_gate_paths = (
            "scripts/check_required_contexts_merge_group.py",
            "scripts/check_declared_check_contexts.py",
            "scripts/check_governance_operation_traceability.py",
            "scripts/check_traceability.py",
            "scripts/gov_doc_fail_closed.py",
        )
        for relpath in meta_gate_paths:
            with self.subTest(relpath=relpath):
                with tempfile.TemporaryDirectory() as raw_tmp:
                    repo = Path(raw_tmp)
                    subprocess.run(["git", "init", "-q"], cwd=str(repo), check=True)
                    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(repo), check=True)
                    subprocess.run(["git", "config", "user.name", "Test"], cwd=str(repo), check=True)
                    target = repo / relpath
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text("# v1\n", encoding="utf-8")
                    subprocess.run(["git", "add", relpath], cwd=str(repo), check=True)
                    subprocess.run(["git", "commit", "-q", "-m", "base"], cwd=str(repo), check=True)
                    base_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(repo), text=True).strip()

                    ledger = repo / verdict_v2.DEFAULT_LEDGER_RELPATH
                    ledger.parent.mkdir(parents=True, exist_ok=True)
                    ledger.write_text(f"- **锚定基线 SHA**：`{base_sha}`\n", encoding="utf-8")
                    target.write_text("# v2\n", encoding="utf-8")
                    subprocess.run(["git", "add", relpath, verdict_v2.DEFAULT_LEDGER_RELPATH], cwd=str(repo), check=True)
                    subprocess.run(["git", "commit", "-q", "-m", f"edit {relpath}"], cwd=str(repo), check=True)

                    freshness, head_sha, ledger_sha, reason = verdict_v2.check_ledger_freshness(
                        repo, allow_ancestor_when_rt_unchanged=True
                    )
                    rc, payload = verdict_v2.compute_three_axis_verdict(
                        [{"id": "t1", "state": "PASS", "reason": "ok"}],
                        {"PASS": 1, "FAIL": 0, "UNVERIFIED": 0, "unexpected_unverified": 0},
                        head_sha=head_sha,
                        ledger_sha=ledger_sha,
                        freshness=freshness,
                        freshness_reason=reason,
                    )
                    self.assertEqual(rc, verdict_v2.EXIT_UNVERIFIED)
                    self.assertEqual(payload["evidence_freshness"], verdict_v2.FRESHNESS_STALE)
                    self.assertEqual(payload["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)
                    self.assertEqual(payload["process_exit_code"], verdict_v2.EXIT_UNVERIFIED)

    def test_schema_rejects_duplicate_id_with_distinct_reason_on_pass_payload(self) -> None:
        from jsonschema import Draft202012Validator

        schema = json.loads(
            (REPO / "scripts/ci/schemas/rt_verdict_v2.schema.json").read_text(encoding="utf-8")
        )
        validator = Draft202012Validator(schema)
        results, counts = self._all_20_pass_gates()
        _, valid_payload = verdict_v2.compute_three_axis_verdict(
            results,
            counts,
            head_sha="a" * 40,
            ledger_sha="a" * 40,
            freshness=verdict_v2.FRESHNESS_FRESH,
            spec_commit_sha="a" * 40,
            expected_spec_sha="a" * 40,
        )
        self.assertEqual(list(validator.iter_errors(valid_payload)), [])

        # Duplicate RT-01 with distinct reason replacing RT-20 keeps 20 unique objects
        dup_id_payload = json.loads(json.dumps(valid_payload))
        dup_id_payload["gates"][-1] = {
            "id": "RT-01",
            "state": "PASS",
            "claim_status": "VERIFIED",
            "reason": "duplicate-id-distinct-reason",
        }
        errors = list(validator.iter_errors(dup_id_payload))
        self.assertTrue(
            errors,
            "Schema must reject PASS payload with duplicate RT-01 and missing RT-20",
        )

    def test_schema_enforces_pass_gate_state_claim_and_unexpected_unverified(self) -> None:
        from jsonschema import Draft202012Validator

        schema = json.loads(
            (REPO / "scripts/ci/schemas/rt_verdict_v2.schema.json").read_text(encoding="utf-8")
        )
        validator = Draft202012Validator(schema)
        results, counts = self._all_20_pass_gates()
        _, valid_payload = verdict_v2.compute_three_axis_verdict(
            results,
            counts,
            head_sha="a" * 40,
            ledger_sha="a" * 40,
            freshness=verdict_v2.FRESHNESS_FRESH,
            spec_commit_sha="a" * 40,
            expected_spec_sha="a" * 40,
        )
        self.assertEqual(list(validator.iter_errors(valid_payload)), [])

        bad_state = json.loads(json.dumps(valid_payload))
        bad_state["gates"][0]["state"] = "UNVERIFIED"
        self.assertTrue(list(validator.iter_errors(bad_state)))

        bad_claim = json.loads(json.dumps(valid_payload))
        bad_claim["gates"][0]["claim_status"] = "UNVERIFIED"
        self.assertTrue(list(validator.iter_errors(bad_claim)))

        for bad_gate_state, bad_gate_claim in (
            ("FAIL", "FALSIFIED"),
            ("PASS", "FALSIFIED"),
            ("FAIL", "VERIFIED"),
        ):
            forged = json.loads(json.dumps(valid_payload))
            forged["gates"][0]["state"] = bad_gate_state
            forged["gates"][0]["claim_status"] = bad_gate_claim
            self.assertTrue(list(validator.iter_errors(forged)))

        bad_unexp = json.loads(json.dumps(valid_payload))
        bad_unexp["summary"]["unexpected_unverified"] = 1
        self.assertTrue(list(validator.iter_errors(bad_unexp)))

        missing_unexp = json.loads(json.dumps(valid_payload))
        del missing_unexp["summary"]["unexpected_unverified"]
        self.assertTrue(list(validator.iter_errors(missing_unexp)))

    def test_rt_scope_prefixes_cover_all_mutation_suite_targets(self) -> None:
        scripts_dir = str(REPO / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import run_gate_mutation_suite as mutation_suite

        for mutant in mutation_suite.DEFAULT_MUTANTS:
            with self.subTest(mutant=mutant.mutant_id, target=mutant.target_relpath):
                self.assertTrue(
                    any(mutant.target_relpath.startswith(pfx) for pfx in verdict_v2.RT_SCOPE_PREFIXES),
                    f"{mutant.target_relpath} is not covered by RT_SCOPE_PREFIXES",
                )

    def test_dst_provenance_and_expected_spec_sha_binding_fail_closed(self) -> None:
        results, counts = self._all_20_pass_gates()
        head_sha = "a" * 40
        spec_sha = "c" * 40
        other_sha = "b" * 40

        rc_ok, payload_ok = verdict_v2.compute_three_axis_verdict(
            results,
            counts,
            head_sha=head_sha,
            ledger_sha=head_sha,
            freshness=verdict_v2.FRESHNESS_FRESH,
            dst_provenance={
                "commit_sha": head_sha,
                "dst_seed_u64": 7,
                "fault_profile_id": "fp-1",
                "invariant_suite_version": "v1",
                "trace_digest_sha256": "f" * 64,
                "replay_cmd": "dst-run",
            },
            spec_commit_sha=spec_sha,
            expected_spec_sha=spec_sha,
        )
        self.assertEqual(rc_ok, verdict_v2.EXIT_PASS)
        self.assertEqual(payload_ok["dst_provenance"]["commit_sha"], head_sha)

        for label, kwargs in (
            ("dst_commit_mismatch", {"dst_provenance": {"commit_sha": other_sha}}),
            ("dst_commit_zero", {"dst_provenance": {"commit_sha": "0" * 40}}),
            ("dst_non_dict", {"dst_provenance": "bad"}),
            ("spec_sha_mismatch", {"spec_commit_sha": other_sha, "expected_spec_sha": spec_sha}),
            ("spec_sha_missing", {"spec_commit_sha": None, "expected_spec_sha": spec_sha}),
            ("expected_spec_missing", {"spec_commit_sha": spec_sha, "expected_spec_sha": None}),
            ("both_spec_shas_omitted_default_fail_closed", {}),
        ):
            with self.subTest(label=label):
                rc_bad, payload_bad = verdict_v2.compute_three_axis_verdict(
                    results,
                    counts,
                    head_sha=head_sha,
                    ledger_sha=head_sha,
                    freshness=verdict_v2.FRESHNESS_FRESH,
                    strict_unverified=False,
                    allow_stale_ledger=True,
                    **kwargs,
                )
                self.assertEqual(rc_bad, verdict_v2.EXIT_UNVERIFIED)
                self.assertEqual(payload_bad["evidence_freshness"], verdict_v2.FRESHNESS_STALE)
                self.assertEqual(payload_bad["gate_action"], verdict_v2.ACTION_BLOCK_RELEASE)

if __name__ == "__main__":
    unittest.main()
