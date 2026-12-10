#!/usr/bin/env python3
"""Self-check for scripts/ci/check_claim_authority_drift.py (#1733).

Builds real temporary Git repositories and local claim refs. No remote,
GitHub API, caller-global Git configuration, or production ref is used.

    python scripts/ci/test_check_claim_authority_drift.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
GATE = HERE / "check_claim_authority_drift.py"

LEDGER_PATH = "ledger/work-item-claims.yaml"
RECORDS_DIR = "records"
ATTESTATIONS_DIR = "attestations"

RESULTS: list[tuple[str, bool, str]] = []


def isolated_env(tmp: Path) -> dict[str, str]:
    empty_global = tmp / "empty-global.gitconfig"
    empty_system = tmp / "empty-system.gitconfig"
    empty_global.write_text("", encoding="utf-8")
    empty_system.write_text("", encoding="utf-8")
    env = dict(os.environ)
    env.update(
        {
            "GIT_CONFIG_GLOBAL": str(empty_global),
            "GIT_CONFIG_SYSTEM": str(empty_system),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "self-check",
            "GIT_AUTHOR_EMAIL": "self-check@example.invalid",
            "GIT_COMMITTER_NAME": "self-check",
            "GIT_COMMITTER_EMAIL": "self-check@example.invalid",
        }
    )
    return env


def git(repo: Path, env: dict[str, str], *args: str) -> str:
    out = subprocess.run(
        ["git", *args],
        cwd=repo,
        env=env,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=True,
    )
    return out.stdout.strip()


def record(
    work_item_id: str,
    *,
    status: str = "CLAIMED",
    created_at: str = "2026-11-30T08:00:00Z",
    pr: int | None = None,
    manifest_path: str | None = None,
    missing: str | None = None,
    unquoted_timestamps: bool = False,
) -> str:
    path = manifest_path or (
        f"14-ai-development/work-items/{work_item_id}/manifest.yaml"
    )
    created_at_line = (
        f"  created_at: {created_at}"
        if unquoted_timestamps
        else f'  created_at: "{created_at}"'
    )
    expires_at_line = (
        "  expires_at: 2026-12-14T08:00:00Z"
        if unquoted_timestamps
        else '  expires_at: "2026-12-14T08:00:00Z"'
    )
    fields = [
        "schema_version: 1",
        f"work_item_id: {work_item_id}",
        f"status: {status}",
        "",
        "claim:",
        "  principal: oahcom",
        "  actor: oahcom",
        "  issue_number: 100",
        f"  pull_request_number: {'null' if pr is None else pr}",
        "  source_branch: feat/self-check",
        created_at_line,
        expires_at_line,
        '  nonce: "0123456789abcdef"',
        "",
        "target:",
        f"  manifest_path: {path}",
        "",
        "provenance:",
        "  kind: live_claim",
        "  claim_commit: SELF",
        "  claim_commit_derivation: ref_object_sha",
    ]
    if missing == "nonce":
        fields.remove('  nonce: "0123456789abcdef"')
    if missing == "principal":
        fields.remove("  principal: oahcom")
    return "\n".join(fields) + "\n"


def ledger_row(
    work_item_id: str,
    *,
    status: str = "CLAIMED",
    pr: int | None = None,
    owner: str | None = None,
    method: str = "git-ref",
) -> str:
    return "\n".join(
        [
            f"- work_item_id: {work_item_id}",
            f"  status: {status}",
            "  repository: oahcom/AiMemoryBrainArchitecture",
            f"  pull_request: {'null' if pr is None else pr}",
            f"  owner_work_item: {owner or work_item_id}",
            "  claimed_at: '2026-11-30T08:00:00Z'",
            "  updated_at: '2026-11-30T08:00:00Z'",
            "  expires_at: null",
            "  head_sha: null",
            "  merge_commit_sha: null",
            "  reservation:",
            f"    method: {method}",
            "    ref: refs/heads/work-item-claims",
            "    ref_commit_sha: null",
            "  evidence: []",
            "  history: []",
        ]
    )


def make_ledger(rows: list[str]) -> str:
    return "\n".join(
        [
            "schema_version: 2",
            "registry:",
            "  repository: oahcom/AiMemoryBrainArchitecture",
            "  canonical_branch: work-item-claims",
            f"  canonical_path: {LEDGER_PATH}",
            "claims: []" if not rows else "claims:",
            *rows,
            "",
        ]
    )


class ClaimAuthorityDriftTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="claim-drift-"))
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.env = isolated_env(self.tmp)
        git(self.repo, self.env, "init", "-q")
        git(self.repo, self.env, "config", "user.email", "self-check@example.invalid")
        git(self.repo, self.env, "config", "user.name", "self-check")
        git(self.repo, self.env, "config", "commit.gpgsign", "false")

        (self.repo / RECORDS_DIR).mkdir()
        (self.repo / ATTESTATIONS_DIR).mkdir()
        (self.repo / "ledger").mkdir()
        (self.repo / "baseline.txt").write_text("", encoding="utf-8")
        (self.repo / LEDGER_PATH).write_text(
            make_ledger([]), encoding="utf-8"
        )
        initial_commit = self.commit("initial")
        git(
            self.repo,
            self.env,
            "update-ref",
            "refs/heads/work-item-claims",
            initial_commit,
        )
        self.now = "2026-11-30T12:00:00Z"

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def commit(self, message: str) -> str:
        git(self.repo, self.env, "add", "-A")
        git(
            self.repo,
            self.env,
            "commit",
            "--allow-empty",
            "-qm",
            message,
        )
        return git(self.repo, self.env, "rev-parse", "HEAD")

    def write_ledger(self, rows: list[str]) -> None:
        (self.repo / LEDGER_PATH).write_text(
            make_ledger(rows), encoding="utf-8"
        )
        commit = self.commit("update ledger")
        git(
            self.repo,
            self.env,
            "update-ref",
            "refs/heads/work-item-claims",
            commit,
        )

    def add_a(
        self,
        work_item_id: str,
        *,
        status: str = "CLAIMED",
        created_at: str = "2026-11-30T08:00:00Z",
        pr: int | None = None,
        manifest_path: str | None = None,
        missing: str | None = None,
        unquoted_timestamps: bool = False,
    ) -> None:
        path = self.repo / RECORDS_DIR / f"{work_item_id}.yaml"
        path.write_text(
            record(
                work_item_id,
                status=status,
                created_at=created_at,
                pr=pr,
                manifest_path=manifest_path,
                missing=missing,
                unquoted_timestamps=unquoted_timestamps,
            ),
            encoding="utf-8",
        )
        commit = self.commit(f"add {work_item_id}")
        git(
            self.repo,
            self.env,
            "update-ref",
            f"refs/heads/aid-claims/{work_item_id}",
            commit,
        )

    def add_quarantine(
        self,
        work_item_id: str,
        *,
        authorization_established: str = "false",
        original_tip_sha: str | None = None,
    ) -> None:
        parent = git(self.repo, self.env, "rev-parse", "HEAD")
        original_tip_sha = original_tip_sha or parent
        path = self.repo / ATTESTATIONS_DIR / f"{work_item_id}.yaml"
        path.write_text(
            "\n".join(
                [
                    "schema_version: 1",
                    f"work_item_id: {work_item_id}",
                    "status: QUARANTINED",
                    f"authorization_established: {authorization_established}",
                    "approved_issue: oahcom/AiMemoryBrainArchitecture#2204",
                    "attestation:",
                    f"  original_tip_sha: {original_tip_sha}",
                    "  reason: HISTORICAL_RECORD_MISSING",
                    '  quarantined_at: "2026-12-02T08:00:00Z"',
                    "",
                ]
            ),
            encoding="utf-8",
        )
        commit = self.commit(f"quarantine {work_item_id}")
        git(
            self.repo,
            self.env,
            "update-ref",
            f"refs/heads/aid-claims/{work_item_id}",
            commit,
        )

    def baseline(self, *entries: str) -> None:
        (self.repo / "baseline.txt").write_text(
            "\n".join(entries) + "\n", encoding="utf-8"
        )

    def run_gate(self, *extra: str) -> tuple[int, str]:
        args = [
            sys.executable,
            str(GATE),
            "--claims-ref-prefix",
            "refs/heads/aid-claims",
            "--ledger-ref",
            "refs/heads/work-item-claims",
            "--ledger-path",
            LEDGER_PATH,
            "--records-dir",
            RECORDS_DIR,
            "--attestations-dir",
            ATTESTATIONS_DIR,
            "--baseline",
            "baseline.txt",
            "--now",
            self.now,
            *extra,
        ]
        out = subprocess.run(
            args,
            cwd=self.repo,
            env=self.env,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            check=False,
        )
        return out.returncode, out.stdout + out.stderr

    def check_case(
        self,
        name: str,
        expected_code: int,
        expected_text: str,
        *extra: str,
    ) -> None:
        code, output = self.run_gate(*extra)
        ok = code == expected_code and expected_text in output
        RESULTS.append(
            (
                name,
                ok,
                f"exit={code} want={expected_code} "
                f"looking for {expected_text!r}\n{output}",
            )
        )
        self.assertEqual(
            code,
            expected_code,
            f"{name}\n{output}",
        )
        self.assertIn(expected_text, output, name)

    def test_00_valid_quarantine_is_excluded_from_authority(self) -> None:
        item = "AID-2026-030"
        self.add_quarantine(item)

        code, output = self.run_gate("--format", "schema")
        self.assertEqual(code, 0, output)
        self.assertIn("CLAIM-AUTHORITY-DRIFT: PASS", output)
        self.assertNotIn(f"A_ONLY {item}", output)
        self.assertNotIn(f"STATUS_MISMATCH {item}", output)

        schema_lines = [
            line
            for line in output.splitlines()
            if line.startswith("{") and '"verdict"' in line
        ]
        self.assertEqual(len(schema_lines), 1, output)
        schema = json.loads(schema_lines[0])
        self.assertEqual(schema["a_count"], 0)
        self.assertEqual(schema["violations"], [])
        self.assertEqual(schema["counts_by_kind"], {})

    def test_00_quarantine_string_false_is_rejected(self) -> None:
        item = "AID-2026-031"
        self.add_quarantine(item, authorization_established='"false"')
        self.check_case(
            "quarantine string false rejected",
            2,
            "INCOMPLETE",
        )

    def test_00_quarantine_parent_mismatch_is_rejected(self) -> None:
        item = "AID-2026-032"
        self.add_quarantine(item, original_tip_sha="0" * 40)
        self.check_case(
            "quarantine parent mismatch rejected",
            2,
            "INCOMPLETE",
        )

    def test_00_record_and_quarantine_attestation_are_rejected(self) -> None:
        item = "AID-2026-033"
        self.add_a(item)
        self.add_quarantine(item)
        self.check_case(
            "record and quarantine both present",
            2,
            "must have exactly one of",
        )

    def test_01_matching_authorities_pass(self) -> None:
        item = "AID-2026-001"
        self.add_a(item)
        self.write_ledger([ledger_row(item)])
        self.check_case("matching authorities", 0, "CLAIM-AUTHORITY-DRIFT: PASS")

    def test_02_old_a_only_fails(self) -> None:
        self.add_a(
            "AID-2026-002",
            created_at="2026-11-29T11:00:00Z",
        )
        self.check_case("old A-only claim", 1, "A_ONLY AID-2026-002")

    def test_03_recent_a_only_is_in_flight(self) -> None:
        self.add_a(
            "AID-2026-003",
            created_at="2026-11-30T11:00:00Z",
        )
        self.check_case("recent A-only claim", 0, "IN_FLIGHT AID-2026-003")

    def test_04_active_b_only_fails(self) -> None:
        self.write_ledger([ledger_row("AID-2026-004")])
        self.check_case("active B-only claim", 1, "B_ONLY_ACTIVE AID-2026-004")

    def test_05_b_tombstone_passes(self) -> None:
        self.write_ledger(
            [ledger_row("AID-2026-005", status="MERGED")]
        )
        self.check_case("B tombstone", 0, "CLAIM-AUTHORITY-DRIFT: PASS")

    def test_06_status_mismatch_fails(self) -> None:
        item = "AID-2026-006"
        self.add_a(item, status="ABANDONED")
        self.write_ledger([ledger_row(item, status="CLAIMED")])
        self.check_case(
            "reverse status mismatch",
            1,
            "STATUS_MISMATCH AID-2026-006 claim=ABANDONED ledger=CLAIMED",
        )

    def test_07_pr_binding_mismatch_fails(self) -> None:
        item = "AID-2026-007"
        self.add_a(item, pr=1770)
        self.write_ledger([ledger_row(item, pr=1771)])
        self.check_case("PR binding mismatch", 1, "BINDING_MISMATCH AID-2026-007 pr")

    def test_07b_terminal_projection_skips_pr_binding(self) -> None:
        item = "AID-2026-701"
        self.add_a(item, pr=1960)
        self.write_ledger([ledger_row(item, status="ABANDONED", pr=None)])
        code, output = self.run_gate()
        self.assertEqual(code, 0, output)
        self.assertIn(
            f"PROJECTED_TERMINAL {item} claim=CLAIMED ledger=ABANDONED",
            output,
        )
        self.assertNotIn(f"BINDING_MISMATCH {item} pr", output)

    def test_07c_active_binding_mismatch_still_fails(self) -> None:
        item = "AID-2026-702"
        self.add_a(item, pr=1960)
        self.write_ledger([ledger_row(item, status="CLAIMED", pr=None)])
        self.check_case(
            "active PR binding mismatch",
            1,
            f"BINDING_MISMATCH {item} pr claim=1960 ledger=null",
        )

    def test_08_work_item_path_mismatch_fails(self) -> None:
        item = "AID-2026-008"
        self.add_a(item)
        self.write_ledger(
            [ledger_row(item, owner="AID-2026-999")]
        )
        self.check_case(
            "work-item path mismatch",
            1,
            "BINDING_MISMATCH AID-2026-008 work_item",
        )

    def test_09_missing_a_required_field_is_incomplete(self) -> None:
        self.add_a("AID-2026-009", missing="nonce")
        self.check_case("missing A field", 2, "INCOMPLETE")

    def test_10_invalid_ledger_yaml_is_incomplete(self) -> None:
        path = self.repo / LEDGER_PATH
        path.write_text("claims: [this: is: invalid\n", encoding="utf-8")
        commit = self.commit("invalid ledger")
        git(
            self.repo,
            self.env,
            "update-ref",
            "refs/heads/work-item-claims",
            commit,
        )
        self.check_case("invalid ledger YAML", 2, "INCOMPLETE")

    def test_11_missing_ledger_ref_is_incomplete(self) -> None:
        self.check_case(
            "missing ledger ref",
            2,
            "INCOMPLETE",
            "--ledger-ref",
            "refs/heads/does-not-exist",
        )

    def test_12_offline_mismatch_is_detected(self) -> None:
        self.add_a(
            "AID-2026-012",
            created_at="2026-11-29T11:00:00Z",
        )
        self.write_ledger([])
        self.check_case(
            "offline mismatch",
            1,
            "A_ONLY AID-2026-012",
            "--offline",
        )

    def test_13_offline_without_records_directory_passes(self) -> None:
        shutil.rmtree(self.repo / RECORDS_DIR)
        self.write_ledger([])
        self.check_case(
            "offline absent records directory",
            0,
            "CLAIM-AUTHORITY-DRIFT: PASS",
            "--offline",
        )

    def test_14_baseline_absorbs_known_drift_and_not_new_drift(self) -> None:
        known_drift = "AID-2026-014"
        new_drift = "AID-2026-015"

        self.write_ledger([ledger_row(known_drift)])
        self.baseline(f"B_ONLY_ACTIVE {known_drift}")

        self.check_case(
            "baseline absorbs known drift",
            0,
            "BASELINED B_ONLY_ACTIVE AID-2026-014",
        )

        self.write_ledger(
            [
                ledger_row(known_drift),
                ledger_row(new_drift),
            ]
        )

        self.check_case(
            "new drift outside baseline fails",
            1,
            "B_ONLY_ACTIVE AID-2026-015",
        )

    def test_15_stale_baseline_does_not_fail(self) -> None:
        self.baseline("A_ONLY AID-2026-999")
        self.check_case(
            "stale baseline passes",
            0,
            "BASELINE_STALE A_ONLY AID-2026-999",
        )

    def test_16_schema_format_reports_counts(self) -> None:
        item = "AID-2026-018"
        self.add_a(item)
        code, output = self.run_gate("--format", "schema")
        self.assertEqual(code, 0, output)

        schema_lines = [
            line
            for line in output.splitlines()
            if line.startswith("{") and '"verdict"' in line
        ]
        self.assertEqual(
            len(schema_lines),
            1,
            f"expected exactly one schema JSON line:\n{output}",
        )

        schema = json.loads(schema_lines[0])
        self.assertEqual(schema["verdict"], "PASS")
        self.assertEqual(schema["a_count"], 1)
        self.assertEqual(schema["b_count"], 0)
        self.assertEqual(
            schema["in_flight"],
            [
                "IN_FLIGHT AID-2026-018 "
                "created_at=2026-11-30T08:00:00Z age_hours=4.00"
            ],
        )
        self.assertEqual(schema["violations"], [])
        self.assertEqual(schema["baselined"], [])
        self.assertEqual(schema["baseline_stale"], [])
        self.assertEqual(schema["counts_by_kind"], {})

    def test_17_claimed_a_with_merged_b_is_projected_terminal(self) -> None:
        item = "AID-2026-019"
        self.add_a(item, status="CLAIMED")
        self.write_ledger([ledger_row(item, status="MERGED")])
        self.check_case(
            "terminal status projection",
            0,
            f"PROJECTED_TERMINAL {item} claim=CLAIMED ledger=MERGED",
        )

    def test_18_unquoted_yaml_timestamps_pass(self) -> None:
        item = "AID-2026-020"
        self.add_a(item, unquoted_timestamps=True)
        self.write_ledger([ledger_row(item)])

        code, output = self.run_gate()
        self.assertEqual(code, 0, output)
        self.assertIn("CLAIM-AUTHORITY-DRIFT: PASS", output)
        self.assertNotIn("INCOMPLETE", output)

    def test_19_exactly_24_hours_a_only_remains_in_flight(self) -> None:
        self.add_a(
            "AID-2026-021",
            created_at="2026-11-29T12:00:00Z",
        )
        self.check_case(
            "A-only at exact 24-hour grace boundary",
            0,
            "IN_FLIGHT AID-2026-021",
        )

    def add_orphan(self, work_item_id: str) -> str:
        """Point a claim ref at a commit that carries no record or attestation."""
        (self.repo / "orphan-marker.txt").write_text(
            work_item_id, encoding="utf-8"
        )
        commit = self.commit(f"orphan {work_item_id}")
        git(
            self.repo,
            self.env,
            "update-ref",
            f"refs/heads/aid-claims/{work_item_id}",
            commit,
        )
        return commit

    def test_20_registered_orphan_ref_is_legacy_unbound(self) -> None:
        item = "AID-2026-777"
        tip = self.add_orphan(item)
        (self.repo / "orphan.txt").write_text(
            f"{item} {tip}\n", encoding="utf-8"
        )
        self.check_case(
            "registered orphan ref is exempt",
            0,
            f"LEGACY_UNBOUND {item}",
            "--orphan-baseline",
            "orphan.txt",
        )

    def test_21_unregistered_orphan_ref_fails_closed(self) -> None:
        item = "AID-2026-778"
        self.add_orphan(item)
        (self.repo / "orphan.txt").write_text("", encoding="utf-8")
        self.check_case(
            "unregistered orphan ref is INCOMPLETE",
            2,
            "must have exactly one of",
            "--orphan-baseline",
            "orphan.txt",
        )

    def test_22_orphan_baseline_tip_mismatch_fails_closed(self) -> None:
        item = "AID-2026-779"
        self.add_orphan(item)
        (self.repo / "orphan.txt").write_text(
            f"{item} {'0' * 40}\n", encoding="utf-8"
        )
        self.check_case(
            "orphan exemption pinned to the wrong tip is INCOMPLETE",
            2,
            "must have exactly one of",
            "--orphan-baseline",
            "orphan.txt",
        )

    def add_malformed_record(self, work_item_id: str) -> str:
        """Point a claim ref at a commit carrying a malformed legacy record."""
        path = self.repo / RECORDS_DIR / f"{work_item_id}.yaml"
        path.write_text(
            "\n".join(
                [
                    f"work_item_id: {work_item_id}",
                    'claimed_at_utc: "2026-12-10T08:29:53Z"',
                    "status: claimed",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        commit = self.commit(f"malformed {work_item_id}")
        git(
            self.repo,
            self.env,
            "update-ref",
            f"refs/heads/aid-claims/{work_item_id}",
            commit,
        )
        return commit

    def test_23_registered_malformed_orphan_record_is_legacy_unbound(self) -> None:
        item = "AID-2027-201"
        tip = self.add_malformed_record(item)
        (self.repo / "orphan.txt").write_text(
            f"{item} {tip}\n", encoding="utf-8"
        )
        self.check_case(
            "registered malformed orphan record is exempt",
            0,
            f"LEGACY_UNBOUND {item}",
            "--orphan-baseline",
            "orphan.txt",
        )

    def test_24_malformed_orphan_tip_mismatch_fails_closed(self) -> None:
        item = "AID-2027-201"
        self.add_malformed_record(item)
        (self.repo / "orphan.txt").write_text(
            f"{item} {'0' * 40}\n", encoding="utf-8"
        )
        self.check_case(
            "malformed orphan pinned to wrong tip is INCOMPLETE",
            2,
            "INCOMPLETE",
            "--orphan-baseline",
            "orphan.txt",
        )

    def test_25_unregistered_malformed_record_fails_closed(self) -> None:
        item = "AID-2027-201"
        self.add_malformed_record(item)
        (self.repo / "orphan.txt").write_text("", encoding="utf-8")
        self.check_case(
            "unregistered malformed record is INCOMPLETE",
            2,
            "INCOMPLETE",
            "--orphan-baseline",
            "orphan.txt",
        )


def main() -> int:
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        ClaimAuthorityDriftTests
    )
    result = unittest.TextTestRunner(verbosity=0).run(suite)

    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            print("  " + detail.replace("\n", "\n  "))

    total = result.testsRun
    failed = len(result.failures) + len(result.errors)
    print(f"\n{total - failed}/{total} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
