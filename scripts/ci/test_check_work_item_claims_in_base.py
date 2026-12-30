#!/usr/bin/env python3
"""Unit tests for in-base claim-event resolution in check_work_item_claims.py.

Pins the root-cause fix for the ``if in_base:`` branch: existing base-tree work
items whose claims were transferred via ``PR_BOUND`` (or released via
``CLAIM_RELEASED``) must resolve their effective pull request through
``read_claim_events()`` + ``resolve_binding()`` instead of reading
``record["claim"]`` directly.
"""
from __future__ import annotations

import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import check_work_item_claims as checker  # noqa: E402
from test_claim_work_item_id import GitFixture, manifest, record_for  # noqa: E402

SCRIPT_PATH = Path(__file__).resolve().with_name("check_work_item_claims.py")
MANIFEST_ROOT = "14-ai-development/work-items"
INDEX_PATH = f"{MANIFEST_ROOT}/INDEX.md"
STAGE0_STATUS = "coordinator_verified_unique_see_identifier_evidence"
SUBPROCESS_TIMEOUT_SECONDS = 30


class InBaseClaimEventResolutionTests(unittest.TestCase):
    """Verify claim-event resolution when the work-item ID is already on base."""

    AID = "AID-2026-551"
    OLD_PR = 1933
    NEW_PR = 1963
    TOUCHING_PR = 2988
    ITEM = "14-ai-development/work-items"
    REPO = "oahcom/AiMemoryBrainArchitecture"

    def setUp(self) -> None:
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.base = self.fixture.commit("base")

    def tearDown(self) -> None:
        self.fixture.close()

    def _setup_base_and_touch(self, claim: dict) -> tuple[str, str]:
        """Put AID on base, create claim ref, then edit the manifest on head."""
        self.fixture.write(
            f"{self.ITEM}/{self.AID}/manifest.yaml", manifest(self.AID)
        )
        self.fixture.write(
            f"{self.ITEM}/INDEX.md",
            f"| [{self.AID}]({self.AID}/manifest.yaml) | t |\n",
        )
        self.base = self.fixture.commit("base owns AID")
        claim_sha = self.fixture.claim(self.AID, record_for(self.AID, claim=claim))
        self.fixture.write(
            f"{self.ITEM}/{self.AID}/manifest.yaml",
            manifest(self.AID) + "note: refreshed\n",
        )
        head = self.fixture.commit("touch existing manifest")
        return claim_sha, head

    def _event(
        self,
        event_id: str,
        related_pr: int,
        claim_sha: str,
        event_type: str = "PR_BOUND",
    ) -> dict:
        pfx = event_id.split("-", 1)[0]
        created_at = (
            f"{pfx[0:4]}-{pfx[4:6]}-{pfx[6:8]}T{pfx[9:11]}:{pfx[11:13]}:{pfx[13:15]}Z"
            if len(pfx) == 16 and pfx[8] == "T" and pfx[15] == "Z"
            else "2026-12-01T10:00:00Z"
        )
        event = {
            "schema_version": 2 if event_type == "CLAIM_RELEASED" else 1,
            "event_type": event_type,
            "event_id": event_id,
            "work_item_id": self.AID,
            "actor": "oahcom",
            "created_at": created_at,
            "reason": "SALVAGE carrier replaces closed predecessor",
            "related_pr": related_pr,
            "claim_ref_sha": claim_sha,
            "repository": self.REPO,
        }
        if event_type == "CLAIM_RELEASED":
            event["issue_number"] = 1
            event["source_branch"] = "work/x"
        return event

    def _check(self, head: str, **overrides) -> tuple[int, str]:
        kwargs = dict(
            base_ref=self.base,
            head_ref=head,
            remote=self.fixture.path,
            pull_request=self.TOUCHING_PR,
            verify_all=False,
            repo=self.fixture.path,
            repository=self.REPO,
        )
        kwargs.update(overrides)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = checker.check(**kwargs)
        return code, buf.getvalue()

    def test_pr_bound_closed_unmerged_1933_to_merged_1963_is_historical(self) -> None:
        """Exact AID-2026-551 scenario: #1933 CLOSED -> PR_BOUND #1963 MERGED."""
        claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-aaaa1111bbbb",
            self._event("20261201T100000Z-aaaa1111bbbb", self.NEW_PR, claim_sha),
        )
        code, output = self._check(
            head, pr_states={self.OLD_PR: "CLOSED", self.NEW_PR: "MERGED"}
        )
        self.assertEqual(code, 0, output)
        self.assertIn("HISTORICAL_CLAIM 1", output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_pr_bound_transferred_to_open_pr_still_fails_tree_mismatch(self) -> None:
        claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-aaaa1111cccc",
            self._event("20261201T100000Z-aaaa1111cccc", self.NEW_PR, claim_sha),
        )
        code, output = self._check(
            head, pr_states={self.OLD_PR: "CLOSED", self.NEW_PR: "OPEN"}
        )
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn(f"pull request #{self.NEW_PR} still holds it (state=OPEN)", output)

    def test_pr_bound_from_open_predecessor_fails_claim_invalid(self) -> None:
        claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-aaaa1111dddd",
            self._event("20261201T100000Z-aaaa1111dddd", self.NEW_PR, claim_sha),
        )
        code, output = self._check(
            head, pr_states={self.OLD_PR: "OPEN", self.NEW_PR: "MERGED"}
        )
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_INVALID", output)
        self.assertIn("is not authorised", output)

    def test_pr_bound_from_merged_predecessor_fails_claim_invalid(self) -> None:
        claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-aaaa1111eeee",
            self._event("20261201T100000Z-aaaa1111eeee", self.NEW_PR, claim_sha),
        )
        code, output = self._check(
            head, pr_states={self.OLD_PR: "MERGED", self.NEW_PR: "MERGED"}
        )
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_INVALID", output)
        self.assertIn("is not authorised", output)

    def test_duplicate_pr_bound_events_fail_claim_invalid(self) -> None:
        claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-dup111111111",
            self._event("20261201T100000Z-dup111111111", self.NEW_PR, claim_sha),
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100001Z-dup222222222",
            self._event("20261201T100001Z-dup222222222", self.NEW_PR + 1, claim_sha),
        )
        code, output = self._check(
            head,
            pr_states={
                self.OLD_PR: "CLOSED",
                self.NEW_PR: "MERGED",
                self.NEW_PR + 1: "MERGED",
            },
        )
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_INVALID", output)
        self.assertIn("2 PR_BOUND events", output)

    def test_malformed_event_fails_claim_invalid(self) -> None:
        claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        broken = self._event("20261201T100000Z-bad000000000", self.NEW_PR, claim_sha)
        broken.pop("reason")
        self.fixture.write_event(self.AID, "20261201T100000Z-bad000000000", broken)
        code, output = self._check(
            head, pr_states={self.OLD_PR: "CLOSED", self.NEW_PR: "MERGED"}
        )
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_INVALID", output)
        self.assertIn("missing reason", output)

    def test_claim_released_without_replacement_fails_claim_unverified(self) -> None:
        claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-rel111111111",
            self._event(
                "20261201T100000Z-rel111111111",
                self.OLD_PR,
                claim_sha,
                event_type="CLAIM_RELEASED",
            ),
        )
        code, output = self._check(head, pr_states={self.OLD_PR: "CLOSED"})
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_UNVERIFIED", output)
        self.assertIn("released with no replacement", output)

    def test_claim_released_then_rebound_to_merged_pr_is_historical(self) -> None:
        claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-rel222222222",
            self._event(
                "20261201T100000Z-rel222222222",
                self.OLD_PR,
                claim_sha,
                event_type="CLAIM_RELEASED",
            ),
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100001Z-bnd222222222",
            self._event(
                "20261201T100001Z-bnd222222222",
                self.NEW_PR,
                claim_sha,
                event_type="PR_BOUND",
            ),
        )
        code, output = self._check(
            head, pr_states={self.OLD_PR: "CLOSED", self.NEW_PR: "MERGED"}
        )
        self.assertEqual(code, 0, output)
        self.assertIn("HISTORICAL_CLAIM 1", output)

    def test_unreadable_predecessor_state_fails_claim_unverified(self) -> None:
        claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-inc111111111",
            self._event("20261201T100000Z-inc111111111", self.NEW_PR, claim_sha),
        )
        code, output = self._check(head, repository=None, pr_states={})
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_UNVERIFIED", output)
        self.assertNotIn("CLAIM_INVALID", output)

    def test_boolean_pull_request_number_is_rejected(self) -> None:
        _claim_sha, head = self._setup_base_and_touch({"pull_request_number": True})
        code, output = self._check(head, pr_states={1: "MERGED"})
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_INVALID", output)

    def test_boolean_recorded_pr_cannot_bypass_pr_bound_for_pr_1(self) -> None:
        """Regression: True == 1 in Python must not bypass resolve_binding()."""
        claim_sha, head = self._setup_base_and_touch({"pull_request_number": True})
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-bool11111111",
            self._event("20261201T100000Z-bool11111111", 1, claim_sha),
        )
        code, output = self._check(head, pr_states={1: "MERGED"})
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_INVALID", output)
        self.assertIn("not a positive integer", output)

    def test_mismatched_claim_ref_sha_event_is_ignored(self) -> None:
        _claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-sha999999999",
            self._event("20261201T100000Z-sha999999999", self.NEW_PR, "0" * 40),
        )
        code, output = self._check(
            head, pr_states={self.OLD_PR: "CLOSED", self.NEW_PR: "MERGED"}
        )
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn(f"pull request #{self.OLD_PR} still holds it (state=CLOSED)", output)



class PrStateFailClosedTests(unittest.TestCase):
    """P1 regression: pr_state() must fail closed (Incomplete) on missing/unknown state."""

    def _call_with_payload(self, payload: object) -> str:
        with (
            mock.patch.object(checker, "_PR_STATES", None),
            mock.patch.object(checker, "_token", return_value="tok"),
            mock.patch.object(checker, "_api", return_value=payload),
        ):
            return checker.pr_state(42, "oahcom/AiMemoryBrainArchitecture")

    def test_valid_open_closed_and_merged_payloads(self) -> None:
        self.assertEqual(self._call_with_payload({"state": "open", "merged_at": None}), "OPEN")
        self.assertEqual(self._call_with_payload({"state": "closed", "merged_at": None}), "CLOSED")
        self.assertEqual(
            self._call_with_payload({"state": "closed", "merged_at": "2026-12-14T00:00:00Z"}),
            "MERGED",
        )

    def test_missing_none_empty_or_unknown_state_raises_incomplete(self) -> None:
        bad_payloads = [
            {},
            {"state": None},
            {"state": ""},
            {"state": "unknown"},
            {"state": "OPEN"},
            {"state": "CLOSED"},
            {"state": 123},
            {"merged_at": None},
        ]
        for payload in bad_payloads:
            with self.subTest(payload=payload):
                with self.assertRaises(checker.Incomplete):
                    self._call_with_payload(payload)

    def test_merged_at_with_missing_invalid_or_contradictory_state_raises_incomplete(self) -> None:
        bad_payloads = [
            {"merged_at": "2026-12-14T00:00:00Z"},
            {"state": None, "merged_at": "2026-12-14T00:00:00Z"},
            {"state": "", "merged_at": "2026-12-14T00:00:00Z"},
            {"state": "unknown", "merged_at": "2026-12-14T00:00:00Z"},
            {"state": "open", "merged_at": "2026-12-14T00:00:00Z"},
            {"state": "closed", "merged_at": True},
            {"state": "closed", "merged_at": False},
            {"state": "closed", "merged_at": 0},
            {"state": "closed", "merged_at": ""},
            {"state": "closed", "merged_at": "   "},
            {"state": "closed", "merged_at": []},
            {"state": "closed", "merged_at": {}},
        ]
        for payload in bad_payloads:
            with self.subTest(payload=payload):
                with self.assertRaises(checker.Incomplete):
                    self._call_with_payload(payload)


    def test_claim_released_requires_schema_v2_and_fractional_timestamp_parity(self) -> None:
        import subprocess
        from unittest import mock
        import yaml
        import check_work_item_uniqueness as uniq_mod
        import work_item_claim_events as events_mod

        claim_sha = "a" * 40
        base_event = {
            "event_id": "20261214T000000Z-rel001",
            "work_item_id": "AID-2026-999",
            "event_type": "CLAIM_RELEASED",
            "actor": "oahcom",
            "created_at": "2026-12-14T00:00:00.500Z",
            "reason": "explicit release after close",
            "related_pr": 42,
            "claim_ref_sha": claim_sha,
        }
        v1_release = dict(base_event, event_id="20261214T000000Z-rel001-v1", schema_version=1)
        self.assertFalse(
            events_mod._event_values_valid(v1_release, "20261214T000000Z-rel001-v1")
        )

        v2_release = dict(
            base_event,
            schema_version=2,
            issue_number=1765,
            source_branch="fix/issue-1765",
        )
        self.assertTrue(
            events_mod._event_values_valid(v2_release, "20261214T000000Z-rel001")
        )

        def fake_run_git(*args):
            spec = args[-1]
            payload = v1_release if "rel001-v1" in spec else v2_release
            return subprocess.CompletedProcess(
                args=["git", *args],
                returncode=0,
                stdout=yaml.safe_dump(payload, sort_keys=False).encode("utf-8"),
                stderr=b"",
            )

        with mock.patch.object(uniq_mod, "run_git", side_effect=fake_run_git):
            parsed, problems = uniq_mod.read_aid_claim_events(
                {
                    "AID-2026-999": {
                        "20261214T000000Z-rel001-v1": "b" * 40,
                        "20261214T000000Z-rel001": "c" * 40,
                    }
                },
                {"AID-2026-999": claim_sha},
            )
        self.assertEqual(len(parsed["AID-2026-999"]), 1)
        self.assertEqual(parsed["AID-2026-999"][0]["schema_version"], 2)
        self.assertEqual(
            parsed["AID-2026-999"][0]["created_at"], "2026-12-14T00:00:00.500Z"
        )
        self.assertEqual(len(problems), 1)
        self.assertIn("CLAIM_EVENT_INVALID", problems[0])


def _clean_env() -> dict[str, str]:
    env = dict(os.environ)
    for key in ("GITHUB_TOKEN", "GH_TOKEN", "GITHUB_EVENT_PATH"):
        env.pop(key, None)
    return env


def _git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        text=True,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
        check=False,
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
    """End-to-end CLI contract tests for scripts/ci/check_work_item_claims.py."""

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
        safe_name = ref_name.replace("/", "_")
        helper = Path(self._tmp.name) / f"orphan_{safe_name}"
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
            sys.executable,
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
            cmd,
            capture_output=True,
            text=True,
            env=_clean_env(),
            timeout=SUBPROCESS_TIMEOUT_SECONDS,
            check=False,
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
        manifest_yaml = (
            "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
            f"work_item:\n  proposed_id: {aid}\n  identifier_status: {STAGE0_STATUS}\n"
        )
        self._commit_files(
            {f"{MANIFEST_ROOT}/{aid}/manifest.yaml": manifest_yaml}, f"add {aid}"
        )
        res = self._run_checker()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("WORK ITEM ID CLAIM: PASS", res.stdout)
        self.assertIn("checked=1", res.stdout)

    def test_stage0_unapproved_proposed_id_fails_closed_incomplete(self) -> None:
        aid = "AID-2026-904"
        self._checkout_candidate()
        manifest_yaml = (
            "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
            f"work_item:\n  proposed_id: {aid}\n  identifier_status: unverified_draft\n"
        )
        self._commit_files(
            {f"{MANIFEST_ROOT}/{aid}/manifest.yaml": manifest_yaml}, f"add {aid}"
        )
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
            self.assertIn("WORK ITEM ID CLAIM: INCOMPLETE", res.stdout)
            self.assertTrue(
                "cannot fetch claim refs" in res.stdout
                or "cannot list refs/heads/aid-claims/*" in res.stdout,
                res.stdout + res.stderr,
            )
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
