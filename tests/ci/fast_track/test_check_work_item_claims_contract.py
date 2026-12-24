#!/usr/bin/env python3
"""Contract unit tests for scripts/ci/check_work_item_claims.py.

Invokes the real CLI against isolated temporary git repositories (a bare
remote plus a local checkout) using only Python standard-library imports at
top level so ``python3 -S -m unittest discover -s tests/ci/fast_track`` runs
with zero failures and zero skipped tests.
"""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT_PATH = REPO_ROOT / "scripts" / "ci" / "check_work_item_claims.py"
MANIFEST_ROOT = "14-ai-development/work-items"
INDEX_PATH = f"{MANIFEST_ROOT}/INDEX.md"
STAGE0_STATUS = "coordinator_verified_unique_see_identifier_evidence"


def _clean_env() -> dict[str, str]:
    env = dict(os.environ)
    for key in ("GITHUB_TOKEN", "GH_TOKEN", "GITHUB_EVENT_PATH"):
        env.pop(key, None)
    return env


def _git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args], capture_output=True, text=True, check=False
    )
    if proc.returncode != 0:
        raise AssertionError(
            f"git {' '.join(args)} failed ({proc.returncode}): "
            f"stdout={proc.stdout!r} stderr={proc.stderr!r}"
        )
    return proc.stdout.strip()


def _valid_claim_yaml(
    aid: str,
    *,
    status: str = "CLAIMED",
    schema_version: object = 1,
    manifest_path: str | None = None,
    claim_commit: str = "SELF",
    created_at: str = "2026-12-24T01:00:00Z",
    expires_at: str = "2026-12-31T01:00:00Z",
    pull_request_number: int | None = None,
    source_branch: str | None = None,
    include_nonce: bool = True,
) -> str:
    target_manifest = manifest_path or f"{MANIFEST_ROOT}/{aid}/manifest.yaml"
    lines = [
        f"schema_version: {schema_version}",
        f"work_item_id: {aid}",
        f"status: {status}",
        "claim:",
        "  principal: owner-a",
        "  actor: ci-contract-test",
        f"  created_at: '{created_at}'",
        f"  expires_at: '{expires_at}'",
    ]
    if include_nonce:
        lines.append("  nonce: nonce-contract-001")
    if pull_request_number is not None:
        lines.append(f"  pull_request_number: {pull_request_number}")
    if source_branch is not None:
        lines.append(f"  source_branch: {source_branch}")
    lines.extend(
        [
            "target:",
            f"  manifest_path: {target_manifest}",
            "provenance:",
            f"  claim_commit: {claim_commit}",
        ]
    )
    return "\n".join(lines) + "\n"


class CheckWorkItemClaimsContractTest(unittest.TestCase):
    """End-to-end contract tests for scripts/ci/check_work_item_claims.py."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="aid_claims_contract_")
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        self.remote = root / "remote.git"
        self.work = root / "work"
        _git(root, "init", "--bare", str(self.remote))
        _git(root, "init", str(self.work))
        _git(self.work, "config", "user.name", "Contract Test")
        _git(self.work, "config", "user.email", "contract-test@example.invalid")
        _git(self.work, "remote", "add", "origin", str(self.remote))
        self._commit_files({"README.md": "base\n"}, "init base")
        _git(self.work, "branch", "-M", "main")
        _git(self.work, "push", "-u", "origin", "main")
        self.base_sha = _git(self.work, "rev-parse", "HEAD")

    def _commit_files(self, files: dict[str, str], message: str) -> str:
        for rel_path, content in files.items():
            target = self.work / rel_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        _git(self.work, "add", ".")
        _git(self.work, "commit", "-m", message)
        return _git(self.work, "rev-parse", "HEAD")

    def _checkout_candidate(self, branch: str = "candidate") -> None:
        _git(self.work, "checkout", "-B", branch, "origin/main")

    def _push_orphan_ref(
        self, ref_name: str, files: dict[str, str], message: str
    ) -> str:
        helper = Path(self._tmp.name) / f"orphan_{abs(hash(ref_name))}"
        if not helper.exists():
            _git(Path(self._tmp.name), "init", str(helper))
            _git(helper, "config", "user.name", "Claim Bot")
            _git(helper, "config", "user.email", "claim-bot@example.invalid")
            _git(helper, "remote", "add", "origin", str(self.remote))
        _git(helper, "checkout", "--orphan", "tmp-orphan")
        _git(helper, "rm", "-rf", "--ignore-unmatch", ".")
        for rel_path, content in files.items():
            target = helper / rel_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        _git(helper, "add", ".")
        _git(helper, "commit", "-m", message)
        sha = _git(helper, "rev-parse", "HEAD")
        _git(helper, "push", "origin", f"HEAD:{ref_name}")
        return sha

    def _push_claim_record(self, aid: str, yaml_text: str) -> str:
        return self._push_orphan_ref(
            f"refs/heads/aid-claims/{aid}",
            {f"scripts/ci/aid-claims/records/{aid}.yaml": yaml_text},
            f"claim {aid}",
        )

    def _run_checker(
        self,
        *extra_args: str,
        base_ref: str = "origin/main",
        head_ref: str = "HEAD",
        remote: str = "origin",
    ) -> subprocess.CompletedProcess[str]:
        cmd = [
            "python3",
            str(SCRIPT_PATH),
            "--repo",
            str(self.work),
            "--base-ref",
            base_ref,
            "--head-ref",
            head_ref,
            "--remote",
            remote,
            *extra_args,
        ]
        return subprocess.run(
            cmd, capture_output=True, text=True, env=_clean_env(), check=False
        )

    def test_not_applicable_when_no_work_item_changes(self) -> None:
        self._checkout_candidate()
        self._commit_files({"docs/note.md": "unrelated\n"}, "unrelated change")
        res = self._run_checker()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("WORK ITEM ID CLAIM: NOT_APPLICABLE (checked=0)", res.stdout)
        self.assertNotIn("WORK ITEM ID CLAIM: PASS", res.stdout)

    def test_valid_claim_passes_for_new_manifest(self) -> None:
        aid = "AID-2026-901"
        self._push_claim_record(aid, _valid_claim_yaml(aid))
        self._checkout_candidate()
        self._commit_files(
            {f"{MANIFEST_ROOT}/{aid}/manifest.yaml": f"work_item_id: {aid}\n"},
            f"add {aid}",
        )
        res = self._run_checker()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("WORK ITEM ID CLAIM: PASS", res.stdout)
        self.assertIn("checked=1", res.stdout)
        self.assertIn("violations=0", res.stdout)

    def test_valid_claim_accepts_legacy_aid_field_alias(self) -> None:
        aid = "AID-2026-902"
        self._push_claim_record(aid, _valid_claim_yaml(aid))
        self._checkout_candidate()
        self._commit_files(
            {f"{MANIFEST_ROOT}/{aid}/manifest.yaml": f"aid: {aid}\n"},
            f"add legacy {aid}",
        )
        res = self._run_checker()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("WORK ITEM ID CLAIM: PASS", res.stdout)
        self.assertIn("checked=1", res.stdout)

    def test_stage0_registration_approved_proposed_id_passes(self) -> None:
        aid = "AID-2026-903"
        self._push_claim_record(aid, _valid_claim_yaml(aid))
        self._checkout_candidate()
        manifest = (
            "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
            f"work_item:\n  proposed_id: {aid}\n  identifier_status: {STAGE0_STATUS}\n"
        )
        self._commit_files({f"{MANIFEST_ROOT}/{aid}/manifest.yaml": manifest}, f"add {aid}")
        res = self._run_checker()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("WORK ITEM ID CLAIM: PASS", res.stdout)
        self.assertIn("checked=1", res.stdout)

    def test_stage0_unapproved_proposed_id_fails_closed_incomplete(self) -> None:
        aid = "AID-2026-904"
        self._checkout_candidate()
        manifest = (
            "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
            f"work_item:\n  proposed_id: {aid}\n  identifier_status: unverified_draft\n"
        )
        self._commit_files({f"{MANIFEST_ROOT}/{aid}/manifest.yaml": manifest}, f"add {aid}")
        res = self._run_checker()
        self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
        self.assertIn("WORK ITEM ID CLAIM: INCOMPLETE", res.stdout)
        self.assertIn("identifier_status", res.stdout)

    def test_unclaimed_new_manifest_returns_unclaimed_id(self) -> None:
        aid = "AID-2026-905"
        self._checkout_candidate()
        self._commit_files(
            {f"{MANIFEST_ROOT}/{aid}/manifest.yaml": f"work_item_id: {aid}\n"},
            f"add unclaimed {aid}",
        )
        res = self._run_checker()
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn(f"VIOLATION: UNCLAIMED_ID {aid}", res.stdout)
        self.assertIn("WORK ITEM ID CLAIM: VIOLATION", res.stdout)

    def test_terminal_tombstone_statuses_return_aid_already_claimed(self) -> None:
        for idx, status in enumerate(("MERGED", "ABANDONED", "EXPIRED"), start=1):
            aid = f"AID-2026-91{idx}"
            with self.subTest(status=status, aid=aid):
                self._push_claim_record(aid, _valid_claim_yaml(aid, status=status))
                self._checkout_candidate(f"cand-{status.lower()}")
                self._commit_files(
                    {f"{MANIFEST_ROOT}/{aid}/manifest.yaml": f"work_item_id: {aid}\n"},
                    f"add tombstone {aid}",
                )
                res = self._run_checker()
                self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
                self.assertIn(f"VIOLATION: AID_ALREADY_CLAIMED {aid}", res.stdout)
                self.assertIn(f"permanent tombstone status={status}", res.stdout)

    def test_quarantined_attestation_returns_quarantined_violation(self) -> None:
        aid = "AID-2026-920"
        attestation = (
            f"work_item_id: {aid}\nstatus: QUARANTINED\nattestation:\n"
            "  reason: DUPLICATE_COLLISION\n  quarantined_at: '2026-12-24T02:00:00Z'\n"
        )
        self._push_orphan_ref(
            f"refs/heads/aid-claims/{aid}",
            {f"scripts/ci/aid-claims/attestations/{aid}.yaml": attestation},
            f"quarantine {aid}",
        )
        self._checkout_candidate()
        self._commit_files(
            {f"{MANIFEST_ROOT}/{aid}/manifest.yaml": f"work_item_id: {aid}\n"},
            f"add quarantined {aid}",
        )
        res = self._run_checker()
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn(f"VIOLATION: QUARANTINED {aid}", res.stdout)
        self.assertIn("reason=DUPLICATE_COLLISION", res.stdout)
        self.assertIn("quarantined=1", res.stdout)

    def test_invalid_record_structure_returns_claim_invalid(self) -> None:
        aid = "AID-2026-921"
        bad_record = _valid_claim_yaml(
            aid,
            schema_version=2,
            status="UNKNOWN_STATE",
            created_at="2026-12-24 01:00:00",
            claim_commit="deadbeef",
            include_nonce=False,
        )
        self._push_claim_record(aid, bad_record)
        self._checkout_candidate()
        self._commit_files(
            {f"{MANIFEST_ROOT}/{aid}/manifest.yaml": f"work_item_id: {aid}\n"},
            f"add bad record {aid}",
        )
        res = self._run_checker()
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn(f"VIOLATION: CLAIM_INVALID {aid}", res.stdout)
        self.assertIn("schema_version", res.stdout)
        self.assertIn("claim.nonce is missing", res.stdout)
        self.assertIn("not UTC RFC 3339", res.stdout)
        self.assertIn("provenance.claim_commit", res.stdout)

    def test_unreadable_claim_ref_without_attestation_returns_claim_invalid(self) -> None:
        aid = "AID-2026-922"
        self._push_orphan_ref(
            f"refs/heads/aid-claims/{aid}",
            {"README.txt": "missing claim yaml\n"},
            f"empty claim ref {aid}",
        )
        self._checkout_candidate()
        self._commit_files(
            {f"{MANIFEST_ROOT}/{aid}/manifest.yaml": f"work_item_id: {aid}\n"},
            f"add unreadable claim {aid}",
        )
        res = self._run_checker()
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn(f"VIOLATION: CLAIM_INVALID {aid}", res.stdout)
        self.assertIn("carries no readable", res.stdout)

    def test_pr_binding_mismatch_returns_claim_invalid(self) -> None:
        aid = "AID-2026-923"
        self._push_claim_record(aid, _valid_claim_yaml(aid, pull_request_number=100))
        self._checkout_candidate()
        self._commit_files(
            {f"{MANIFEST_ROOT}/{aid}/manifest.yaml": f"work_item_id: {aid}\n"},
            f"add mismatched pr {aid}",
        )
        res = self._run_checker(
            "--pull-request", "200", "--repository", "oahcom/AiMemoryBrainArchitecture"
        )
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn(f"VIOLATION: CLAIM_INVALID {aid}", res.stdout)
        self.assertIn("claim is bound to pull request 100, this change is 200", res.stdout)

    def test_malformed_claim_event_fails_with_claim_invalid(self) -> None:
        aid = "AID-2026-924"
        self._push_claim_record(aid, _valid_claim_yaml(aid, pull_request_number=200))
        event_id = "20261224T010000Z-bad001"
        self._push_orphan_ref(
            f"refs/heads/aid-claim-events/{aid}/{event_id}",
            {
                f"scripts/ci/aid-claims/events/{aid}/{event_id}.yaml": (
                    f"work_item_id: {aid}\nevent_type: PR_BOUND\n"
                )
            },
            f"malformed event {aid}",
        )
        self._checkout_candidate()
        self._commit_files(
            {f"{MANIFEST_ROOT}/{aid}/manifest.yaml": f"work_item_id: {aid}\n"},
            f"add event mismatch {aid}",
        )
        res = self._run_checker(
            "--pull-request", "200", "--repository", "oahcom/AiMemoryBrainArchitecture"
        )
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn(f"VIOLATION: CLAIM_INVALID {aid}", res.stdout)
        self.assertIn("is missing", res.stdout)

    def test_directory_and_declared_id_mismatch_returns_tree_mismatch(self) -> None:
        dir_aid, declared_aid = "AID-2026-930", "AID-2026-931"
        self._push_claim_record(declared_aid, _valid_claim_yaml(declared_aid))
        self._checkout_candidate()
        self._commit_files(
            {f"{MANIFEST_ROOT}/{dir_aid}/manifest.yaml": f"work_item_id: {declared_aid}\n"},
            "dir mismatch",
        )
        res = self._run_checker()
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn(f"VIOLATION: CLAIM_TREE_MISMATCH {dir_aid}", res.stdout)

    def test_conflicting_work_item_id_and_legacy_aid_returns_tree_mismatch(self) -> None:
        aid = "AID-2026-932"
        self._checkout_candidate()
        self._commit_files(
            {f"{MANIFEST_ROOT}/{aid}/manifest.yaml": f"work_item_id: {aid}\naid: AID-2026-999\n"},
            "conflicting ids",
        )
        res = self._run_checker()
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn(f"VIOLATION: CLAIM_TREE_MISMATCH {aid}", res.stdout)
        self.assertIn("identity conflict", res.stdout)

    def test_claim_target_manifest_path_mismatch_returns_tree_mismatch(self) -> None:
        aid = "AID-2026-933"
        self._push_claim_record(
            aid,
            _valid_claim_yaml(aid, manifest_path=f"{MANIFEST_ROOT}/AID-2026-999/manifest.yaml"),
        )
        self._checkout_candidate()
        self._commit_files(
            {f"{MANIFEST_ROOT}/{aid}/manifest.yaml": f"work_item_id: {aid}\n"},
            "target path mismatch",
        )
        res = self._run_checker()
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn(f"VIOLATION: CLAIM_TREE_MISMATCH {aid}", res.stdout)
        self.assertIn("claim target is", res.stdout)

    def test_index_registration_without_manifest_returns_tree_mismatch(self) -> None:
        aid = "AID-2026-934"
        self._push_claim_record(aid, _valid_claim_yaml(aid))
        self._checkout_candidate()
        self._commit_files(
            {INDEX_PATH: f"| [{aid}]({aid}/manifest.yaml) | test |\n"},
            f"register {aid} without manifest",
        )
        res = self._run_checker()
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn(f"VIOLATION: CLAIM_TREE_MISMATCH {aid}", res.stdout)
        self.assertIn("candidate tree has no manifest for it", res.stdout)

    def test_in_base_claim_without_pr_attribution_returns_claim_unverified(self) -> None:
        aid = "AID-2026-940"
        self._push_claim_record(aid, _valid_claim_yaml(aid))
        _git(self.work, "checkout", "main")
        self._commit_files(
            {f"{MANIFEST_ROOT}/{aid}/manifest.yaml": f"work_item_id: {aid}\n"},
            f"base has {aid}",
        )
        _git(self.work, "push", "origin", "main")
        self._checkout_candidate()
        self._commit_files(
            {f"{MANIFEST_ROOT}/{aid}/manifest.yaml": f"work_item_id: {aid}\nstatus: updated\n"},
            f"touch base {aid}",
        )
        res = self._run_checker()
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn(f"VIOLATION: CLAIM_UNVERIFIED {aid}", res.stdout)

    def test_verify_all_checks_preexisting_unclaimed_and_orphan_quarantined(self) -> None:
        unclaimed_aid, quarantined_aid = "AID-2026-950", "AID-2026-951"
        _git(self.work, "checkout", "main")
        self._commit_files(
            {f"{MANIFEST_ROOT}/{unclaimed_aid}/manifest.yaml": f"work_item_id: {unclaimed_aid}\n"},
            "preexisting unclaimed manifest",
        )
        _git(self.work, "push", "origin", "main")
        self._push_orphan_ref(
            f"refs/heads/aid-claims/{quarantined_aid}",
            {
                f"scripts/ci/aid-claims/attestations/{quarantined_aid}.yaml": (
                    f"work_item_id: {quarantined_aid}\nstatus: QUARANTINED\nreason: ORPHAN_AUDIT\n"
                )
            },
            "orphan quarantine ref",
        )
        self._checkout_candidate()
        res = self._run_checker("--verify-all")
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn(f"VIOLATION: UNCLAIMED_ID {unclaimed_aid}", res.stdout)
        self.assertIn(f"VIOLATION: QUARANTINED {quarantined_aid}", res.stdout)
        self.assertIn("mode=verify-all", res.stdout)

    def test_fail_closed_incomplete_boundaries(self) -> None:
        self._checkout_candidate()
        with self.subTest(case="pull_request_without_repository"):
            res = self._run_checker("--pull-request", "42")
            self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
            self.assertIn("--pull-request requires --repository", res.stdout)
        with self.subTest(case="missing_base_ref"):
            res = self._run_checker(base_ref="refs/heads/does-not-exist")
            self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
            self.assertIn("WORK ITEM ID CLAIM: INCOMPLETE", res.stdout)
        with self.subTest(case="unreachable_remote"):
            res = self._run_checker(remote="missing-remote")
            self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
            self.assertIn("cannot fetch claim refs", res.stdout)
        with self.subTest(case="invalid_yaml_manifest"):
            self._commit_files(
                {f"{MANIFEST_ROOT}/AID-2026-960/manifest.yaml": "work_item_id: [broken\n"},
                "invalid yaml manifest",
            )
            res = self._run_checker()
            self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
            self.assertIn("is not valid YAML", res.stdout)

    def test_malformed_claim_and_event_refs_fail_closed_incomplete(self) -> None:
        self._checkout_candidate()
        with self.subTest(case="malformed_claim_ref"):
            self._push_orphan_ref(
                "refs/heads/aid-claims/not-an-aid", {"dummy.txt": "bad\n"}, "malformed claim ref"
            )
            res = self._run_checker()
            self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
            self.assertIn("does not carry an AID suffix", res.stdout)
            _git(self.remote, "branch", "-D", "aid-claims/not-an-aid")
        with self.subTest(case="malformed_event_ref"):
            self._push_orphan_ref(
                "refs/heads/aid-claim-events/bad-only-one-segment",
                {"dummy.txt": "bad\n"},
                "malformed event ref",
            )
            res = self._run_checker()
            self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
            self.assertIn("has no <AID>/<event_id> suffix", res.stdout)


if __name__ == "__main__":
    unittest.main()
