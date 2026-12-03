#!/usr/bin/env python3
"""Tests for the create-only claim tool, the claim checker and the workflow.

Offline: a fake API exercises the six-step claim flow including the race, and a
throwaway local Git repository is the "remote" for the checker. The real
GitHub concurrency proof is scripts/ci/test_aid_claim_race.ps1, run manually
against a disposable repository; it is not part of this file.
"""
from __future__ import annotations

import base64
import contextlib
import hashlib
import http.client
import io
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import check_work_item_claims as checker  # noqa: E402
import claim_work_item_id as claim_tool  # noqa: E402

REPO_ROOT = os.path.dirname(os.path.dirname(HERE))
WORKFLOW = os.path.join(REPO_ROOT, ".github", "workflows", "architecture-consistency.yml")


class FakeApi:
    """In-memory GitHub git-data API with create-only ref semantics."""

    def __init__(
        self,
        refs: dict[str, str] | None = None,
        login: str = "alice",
        tree: dict[str, str] | None = None,
        truncated: bool = False,
    ) -> None:
        self.refs = dict(refs or {})
        self.login = login
        self.tree = dict(tree or {})
        self.truncated = truncated
        self.lock = threading.Lock()
        self.create_calls: list[tuple[str, str]] = []
        self.deleted: list[str] = []
        self.blobs: dict[str, str] = {}
        self._objects: dict[str, dict] = {}
        self._trees: dict[str, list[dict]] = {}
        self._commits: dict[str, dict] = {}

        base_entries = [
            {"path": name, "type": "blob", "sha": self._blob_sha(text)}
            for name, text in self.tree.items()
        ]
        self._trees["tree-base"] = base_entries

    def _store(self, kind: str, payload: dict) -> str:
        digest = hashlib.sha1(
            (kind + repr(sorted(payload.items()))).encode("utf-8")
        ).hexdigest()
        self._objects[digest] = payload
        return digest

    def _blob_sha(self, text: str) -> str:
        digest = hashlib.sha1(text.encode("utf-8")).hexdigest()
        self.blobs[digest] = text
        return digest

    def repo_path(self, suffix: str) -> str:
        return "/repos/o/r" + suffix

    def call(self, method: str, path: str, body: dict | None = None):
        body = body or {}

        if method == "GET" and path == "/user":
            return 200, {"login": self.login}

        if path.startswith("/repos/o/r/git/trees/") and method == "GET":
            sha = path.split("/git/trees/", 1)[1].split("?", 1)[0]
            entries = self._trees.get(sha)
            if entries is None:
                return 404, {"message": "Not Found"}
            return 200, {
                "sha": sha,
                "tree": [dict(entry) for entry in entries],
                "truncated": self.truncated,
            }

        if path.startswith("/repos/o/r/git/blobs/") and method == "GET":
            sha = path.rsplit("/", 1)[1]
            text = self.blobs.get(sha)
            if text is None:
                return 404, {"message": "Not Found"}
            return 200, {
                "sha": sha,
                "content": base64.b64encode(text.encode("utf-8")).decode("ascii"),
                "encoding": "base64",
            }

        if path.startswith("/repos/o/r/git/ref/heads/"):
            suffix = path[len("/repos/o/r/git/ref/heads/") :]
            sha = self.refs.get("refs/heads/" + suffix)
            if sha is None:
                return 404, {"message": "Not Found"}
            return 200, {
                "ref": "refs/heads/" + suffix,
                "object": {"sha": sha},
            }

        if (
            path.startswith("/repos/o/r/git/commits/")
            and method == "GET"
        ):
            sha = path.rsplit("/", 1)[1]
            commit = self._commits.get(sha)
            if commit is None:
                # 夹具仅模拟 base commit；生产代码必须 fail-closed。
                return 200, {"sha": sha, "tree": {"sha": "tree-base"}}
            return 200, dict(commit)

        if path == "/repos/o/r/git/blobs" and method == "POST":
            sha = self._blob_sha(body["content"])
            self._store("blob", body)
            return 201, {"sha": sha}

        if path == "/repos/o/r/git/trees" and method == "POST":
            base_sha = body.get("base_tree", "tree-base")
            base_entries = self._trees.get(base_sha)
            if base_entries is None:
                return 422, {"message": "Unknown base tree"}

            entries = {entry["path"]: dict(entry) for entry in base_entries}
            for item in body.get("tree", []):
                item = dict(item)
                if item.get("sha") is None:
                    entries.pop(item["path"], None)
                else:
                    entries[item["path"]] = item

            sha = self._store("tree", body)
            self._trees[sha] = sorted(
                entries.values(), key=lambda entry: entry["path"]
            )
            return 201, {"sha": sha}

        if path == "/repos/o/r/git/commits" and method == "POST":
            sha = self._store("commit", body)
            commit = {
                "sha": sha,
                "tree": {"sha": body["tree"]},
                "parents": [{"sha": parent} for parent in body.get("parents", [])],
            }
            self._commits[sha] = commit
            return 201, {"sha": sha}

        if path == "/repos/o/r/git/refs" and method == "POST":
            with self.lock:
                self.create_calls.append((body["ref"], body["sha"]))
                if body["ref"] in self.refs:
                    return 422, {"message": "Reference already exists"}
                self.refs[body["ref"]] = body["sha"]
                return 201, {
                    "ref": body["ref"],
                    "object": {"sha": body["sha"]},
                }

        if method == "DELETE" and path.startswith("/repos/o/r/git/refs/"):
            ref = "refs/" + path[len("/repos/o/r/git/refs/") :]
            with self.lock:
                self.deleted.append(ref)
                self.refs.pop(ref, None)
            return 204, None

        raise AssertionError(f"unexpected call {method} {path}")


class GitFixture:
    """A throwaway repository that is also the 'origin' for the checker."""

    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.path = self._tmp.name
        self.git("init", "-b", "main")
        self.git("config", "user.email", "t@example.invalid")
        self.git("config", "user.name", "t")
        # Every fixture is a repository that registered its legacy debt: the
        # census fails closed without a ledger, and the pre-existing tests are
        # about the rule they were written for. A test that exercises the
        # ledger writes its own registration. Excluded from git so the file
        # never lands in a candidate tree.
        self.write(
            ".git/info/exclude",
            "scripts/ci/baselines/claim-unclaimed-in-base.txt\n",
        )
        self.register_unclaimed_in_base(99)

    def git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", *args], cwd=self.path, capture_output=True, text=True
        )
        if result.returncode:
            raise AssertionError(f"git {' '.join(args)}: {result.stderr}")
        return result.stdout.strip()

    def write(self, relative: str, text: str) -> None:
        target = os.path.join(self.path, relative)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)

    def commit(self, message: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def register_unclaimed_in_base(
        self, count: int, expires_on: str = "2099-12-31"
    ) -> None:
        """Write the census registration the checker reads from the checkout.

        Uncommitted on purpose: the ledger is read from disk, so writing it must
        not change the candidate tree the test is judging.
        """
        self.write(
            "scripts/ci/baselines/claim-unclaimed-in-base.txt",
            f"registered_count={count}\nas_of=2026-12-03\nexpires_on={expires_on}\n",
        )

    def unregister_unclaimed_in_base(self) -> None:
        os.remove(
            os.path.join(
                self.path, "scripts/ci/baselines/claim-unclaimed-in-base.txt"
            )
        )

    def claim(self, work_item_id: str, record: str) -> str:
        path = f"scripts/ci/aid-claims/records/{work_item_id}.yaml"
        self.write(path, record)
        sha = self.commit(f"claim {work_item_id}")
        self.git("update-ref", f"refs/heads/aid-claims/{work_item_id}", sha)
        # Leave the claim commit behind so the next commit is the candidate head.
        self.git("reset", "-q", "--hard", "HEAD~1")
        return sha

    def write_event(self, work_item_id: str, event_id: str, event: dict) -> str:
        path = f"scripts/ci/aid-claims/events/{work_item_id}/{event_id}.yaml"
        self.write(path, yaml.safe_dump(event, sort_keys=False))
        sha = self.commit(f"event {event_id}")
        self.git(
            "update-ref",
            f"refs/heads/aid-claim-events/{work_item_id}/{event_id}",
            sha,
        )
        self.git("reset", "-q", "--hard", "HEAD~1")
        return sha

    def attest(self, work_item_id: str, attestation: dict) -> str:
        """Point the claim ref at a commit that carries only the attestation.

        Quarantine replaces records/<AID>.yaml with attestations/<AID>.yaml;
        the two never coexist.
        """
        path = f"scripts/ci/aid-claims/attestations/{work_item_id}.yaml"
        self.write(path, yaml.safe_dump(attestation, sort_keys=False))
        sha = self.commit(f"quarantine {work_item_id}")
        self.git("update-ref", f"refs/heads/aid-claims/{work_item_id}", sha)
        self.git("reset", "-q", "--hard", "HEAD~1")
        return sha

    def close(self) -> None:
        self._tmp.cleanup()


def record_for(work_item_id: str, **overrides) -> str:
    base = {
        "schema_version": 1,
        "work_item_id": work_item_id,
        "status": "CLAIMED",
        "claim": {
            "principal": "alice",
            "actor": "alice",
            "issue_number": 1,
            "pull_request_number": None,
            "source_branch": "work/x",
            "created_at": "2026-11-29T00:00:00Z",
            "expires_at": "2026-12-13T00:00:00Z",
            "nonce": "n",
        },
        "target": {
            "manifest_path": f"14-ai-development/work-items/{work_item_id}/manifest.yaml"
        },
        "provenance": {"kind": "live_claim", "claim_commit": "SELF"},
    }
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            base[key] = {**base[key], **value}
        else:
            base[key] = value
    return yaml.safe_dump(base, sort_keys=False)


def manifest(work_item_id: str) -> str:
    return f"work_item_id: {work_item_id}\ntitle: t\n"


def quarantine_for(work_item_id: str) -> dict:
    """The attestation shape a quarantine commit publishes (AID-2026-566)."""
    return {
        "schema_version": 1,
        "work_item_id": work_item_id,
        "status": "QUARANTINED",
        "authorization_established": False,
        "approved_issue": "oahcom/AiMemoryBrainArchitecture#2204",
        "attestation": {
            "original_tip_sha": "8fa5cd42d3b12695e5586721822bdfe48819e34d",
            "reason": "UNUSED_CLAIM_NO_PROJECTION",
            "quarantined_at": "2026-12-02T10:33:57Z",
        },
    }

def stage0_manifest(
    proposed_id: str,
    identifier_status: str | None = (
        "coordinator_verified_unique_see_identifier_evidence"
    ),
) -> str:
    identifier_status_line = (
        f'  identifier_status: "{identifier_status}"\n'
        if identifier_status is not None
        else ""
    )
    return (
        'manifest_version: "1.0"\n'
        'record_type: "STAGE_0_WORK_ITEM_REGISTRATION"\n'
        'registration_stage: "STAGE_0"\n'
        'registration_status: "PENDING_COORDINATOR_REGISTRATION"\n'
        '\n'
        'work_item:\n'
        f'  proposed_id: "{proposed_id}"\n'
        f'{identifier_status_line}'
        '  title: "Stage 0 registration fixture"\n'
        '  requirement_id: "REQ-08"\n'
        '  requirement_issue: '
        '"https://github.com/oahcom/AiMemoryBrainArchitecture/issues/348"\n'
        '  coordination_issue: '
        '"https://github.com/oahcom/AiMemoryBrainArchitecture/issues/345"\n'
        '  work_class: "ARCHITECTURE_DESIGN"\n'
        '  risk_level: "R3_SECURITY_AND_PROTOCOL"\n'
        '  priority: "PENDING_AUTHORITY_DECISION"\n'
        '\n'
        'repository:\n'
        '  name: "oahcom/AiMemoryBrainArchitecture"\n'
        '  url: "https://github.com/oahcom/AiMemoryBrainArchitecture"\n'
        '  baseline_branch: "main"\n'
        '  baseline_commit: '
        '"c970c4a61b623c1f127624f60666b0a27e7e0594"\n'
        '  known_architecture_invariants: '
        '"33b037318e459ebb73bea33b3186f31a41d5dcfe"\n'
    )


class ClaimToolTests(unittest.TestCase):
    def claim(self, api, **overrides):
        kwargs = dict(
            work_item_id="AID-2026-381",
            manifest_path="14-ai-development/work-items/AID-2026-381/manifest.yaml",
            issue_number=1,
            source_branch="work/x",
            expires_days=14,
            base_ref="main",
        )
        kwargs.update(overrides)
        return claim_tool.claim(api, **kwargs)

    def test_create_status_classification(self):
        self.assertEqual(claim_tool.classify_create(201), "CLAIMED")
        self.assertEqual(claim_tool.classify_create(409), "ALREADY_CLAIMED")
        self.assertEqual(claim_tool.classify_create(422), "ALREADY_CLAIMED")
        with self.assertRaises(claim_tool.ApiError):
            claim_tool.classify_create(500)

    def test_record_is_utc_rfc3339_and_complete(self):
        text = claim_tool.render_record(
            work_item_id="AID-2026-381",
            principal="alice",
            actor="alice",
            issue_number=None,
            source_branch="work/x",
            created_at=claim_tool.utc_now(),
            expires_at=claim_tool.utc_now(),
            nonce="abc",
            manifest_path="14-ai-development/work-items/AID-2026-381/manifest.yaml",
        )
        data = yaml.safe_load(text)
        self.assertEqual(data["schema_version"], 1)
        self.assertEqual(data["status"], "CLAIMED")
        self.assertIsNone(data["claim"]["issue_number"])
        self.assertRegex(data["claim"]["created_at"], r"Z$")
        self.assertRegex(data["claim"]["expires_at"], r"Z$")
        self.assertEqual(data["provenance"]["claim_commit"], "SELF")
        # This null-binding record is only the historical tombstone shape. The
        # claim flow itself must now refuse to create one: claim refs are
        # immutable, so an unbound record can never be bound later.
        self.assertTrue(
            claim_tool.validate_request(
                "AID-2026-381",
                "14-ai-development/work-items/AID-2026-381/manifest.yaml",
                None,
                "work/x",
                14,
                "alice",
                None,
                None,
            )
        )

    def test_claim_happy_path_creates_ref_and_cleans_candidate(self):
        api = FakeApi({"refs/heads/main": "base"})
        code, report = self.claim(api, nonce="a" * 32)
        self.assertEqual(code, 0, report)
        self.assertEqual(report["result"], "CLAIMED")
        self.assertIn("refs/heads/aid-claims/AID-2026-381", api.refs)
        self.assertEqual(report["candidate_cleanup_status"], 204)
        self.assertNotIn(report["candidate_ref"], api.refs)

    def test_already_claimed_is_read_only(self):
        api = FakeApi(
            {
                "refs/heads/main": "base",
                "refs/heads/aid-claims/AID-2026-381": "existing",
            }
        )
        code, report = self.claim(api, nonce="b" * 32)
        self.assertEqual(code, 3)
        self.assertEqual(report["result"], "ALREADY_CLAIMED")
        self.assertEqual(api.refs["refs/heads/aid-claims/AID-2026-381"], "existing")
        self.assertEqual(report["existing"]["sha"], "existing")

    def test_race_has_exactly_one_winner_and_never_a_third_sha(self):
        api = FakeApi({"refs/heads/main": "base"})
        results: list[tuple[int, dict]] = []
        lock = threading.Lock()

        def run(nonce: str) -> None:
            outcome = self.claim(api, nonce=nonce)
            with lock:
                results.append(outcome)

        threads = [
            threading.Thread(target=run, args=("1" * 32,)),
            threading.Thread(target=run, args=("2" * 32,)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        codes = sorted(code for code, _ in results)
        self.assertEqual(codes, [0, 3], results)
        winner = next(report for code, report in results if code == 0)
        loser = next(report for code, report in results if code == 3)
        final = api.refs["refs/heads/aid-claims/AID-2026-381"]
        self.assertIn(final, {winner["candidate_sha"], loser["candidate_sha"]})
        self.assertEqual(final, winner["candidate_sha"])
        # A third attempt with a different base cannot move the ref.
        before = dict(api.refs)
        code, _ = self.claim(api, nonce="3" * 32)
        self.assertEqual(code, 3)
        self.assertEqual(api.refs, before)

    def test_principal_mismatch_is_rejected_before_any_write(self):
        api = FakeApi({"refs/heads/main": "base"})
        code, report = self.claim(api, declared_principal="mallory")
        self.assertEqual(code, 2)
        self.assertEqual(report["result"], "ERROR")
        self.assertEqual(api.create_calls, [])

    def test_invalid_id_and_manifest_path_are_rejected(self):
        api = FakeApi({"refs/heads/main": "base"})
        code, _ = self.claim(api, work_item_id="AID-26-1")
        self.assertEqual(code, 2)
        code, _ = self.claim(
            api,
            manifest_path="14-ai-development/work-items/AID-2026-999/manifest.yaml",
        )
        self.assertEqual(code, 2)
        self.assertEqual(api.create_calls, [])

    def test_claim_without_binding_target_writes_nothing(self):
        """The orphan-claim source: no PR and no issue must be refused."""
        api = FakeApi({"refs/heads/main": "base"})
        code, report = self.claim(
            api, issue_number=None, pull_request_number=None
        )
        self.assertEqual(code, 2, report)
        self.assertEqual(report["result"], "ERROR")
        self.assertTrue(
            any("immutable" in problem for problem in report["problems"]), report
        )
        self.assertNotIn("record", report)
        self.assertEqual(api.create_calls, [])
        self.assertEqual(api.blobs, {})
        self.assertEqual(api.refs, {"refs/heads/main": "base"})

    def test_pull_request_only_claim_records_the_binding(self):
        api = FakeApi({"refs/heads/main": "base"})
        code, report = self.claim(
            api, issue_number=None, pull_request_number=1843
        )
        self.assertEqual(code, 0, report)
        data = yaml.safe_load(report["record"])
        self.assertEqual(data["claim"]["pull_request_number"], 1843)
        self.assertIsNone(data["claim"]["issue_number"])

    def test_issue_only_claim_keeps_issue_origin_shape(self):
        api = FakeApi({"refs/heads/main": "base"})
        code, report = self.claim(
            api, issue_number=1532, pull_request_number=None
        )
        self.assertEqual(code, 0, report)
        data = yaml.safe_load(report["record"])
        self.assertEqual(data["claim"]["issue_number"], 1532)
        self.assertIsNone(data["claim"]["pull_request_number"])

    def test_tree_preflight_recognizes_approved_stage0_nested_proposed_id(self):
        work_item_id = "AID-2026-381"
        api = FakeApi(
            tree={
                (
                    "14-ai-development/work-items/"
                    "AID-2026-900/manifest.yaml"
                ): stage0_manifest(
                    work_item_id,
                    identifier_status=(
                        "coordinator_verified_unique_see_identifier_evidence"
                    ),
                )
            }
        )

        with self.assertRaises(claim_tool.IdAlreadyPresentInTree) as raised:
            claim_tool.check_id_absent_from_tree(
                api,
                base_sha="base",
                work_item_id=work_item_id,
            )

        self.assertIn(work_item_id, str(raised.exception))
        self.assertIn("AID-2026-900/manifest.yaml", str(raised.exception))


    def test_tree_preflight_rejects_matching_stage0_nested_id_without_identifier_status(self):
        work_item_id = "AID-2026-381"
        api = FakeApi(
            tree={
                (
                    "14-ai-development/work-items/"
                    "AID-2026-900/manifest.yaml"
                ): stage0_manifest(
                    work_item_id,
                    identifier_status=None,
                )
            }
        )

        with self.assertRaises(claim_tool.ApiError) as raised:
            claim_tool.check_id_absent_from_tree(
                api,
                base_sha="base",
                work_item_id=work_item_id,
            )

        self.assertIn("unverified STAGE_0 work_item.proposed_id", str(raised.exception))
        self.assertIn("identifier_status", str(raised.exception))
        self.assertNotIn(
            "ID_ALREADY_PRESENT_IN_BASE_TREE",
            str(raised.exception),
        )
        self.assertEqual(api.create_calls, [])


    def test_tree_preflight_rejects_matching_stage0_nested_id_with_wrong_identifier_status(self):
        work_item_id = "AID-2026-381"
        api = FakeApi(
            tree={
                (
                    "14-ai-development/work-items/"
                    "AID-2026-900/manifest.yaml"
                ): stage0_manifest(
                    work_item_id,
                    identifier_status="unverified",
                )
            }
        )

        with self.assertRaises(claim_tool.ApiError) as raised:
            claim_tool.check_id_absent_from_tree(
                api,
                base_sha="base",
                work_item_id=work_item_id,
            )

        self.assertIn("unverified STAGE_0 work_item.proposed_id", str(raised.exception))
        self.assertIn("identifier_status", str(raised.exception))
        self.assertNotIn(
            "ID_ALREADY_PRESENT_IN_BASE_TREE",
            str(raised.exception),
        )
        self.assertEqual(api.create_calls, [])


    def test_tree_preflight_preserves_flat_manifest_work_item_id_and_aid_behavior(self):
        work_item_id = "AID-2026-381"

        flat_manifests = (
            (
                "14-ai-development/work-items/"
                "AID-2026-900/manifest.yaml",
                f"work_item_id: {work_item_id}\ntitle: flat work_item_id\n",
            ),
            (
                "14-ai-development/work-items/"
                "AID-2026-901/manifest.yaml",
                f"aid: {work_item_id}\ntitle: flat aid\n",
            ),
        )

        for path, content in flat_manifests:
            with self.subTest(path=path):
                api = FakeApi(tree={path: content})

                with self.assertRaises(claim_tool.IdAlreadyPresentInTree) as raised:
                    claim_tool.check_id_absent_from_tree(
                        api,
                        base_sha="base",
                        work_item_id=work_item_id,
                    )

                self.assertIn(work_item_id, str(raised.exception))
                self.assertIn(path, str(raised.exception))

class CheckerTests(unittest.TestCase):
    def setUp(self):
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.base = self.fixture.commit("base")
        self.aid = "AID-2026-381"

    def tearDown(self):
        self.fixture.close()

    def head_with_manifest(self, work_item_id: str | None = None) -> str:
        work_item_id = work_item_id or self.aid
        self.fixture.write(
            f"14-ai-development/work-items/{work_item_id}/manifest.yaml",
            manifest(work_item_id),
        )
        return self.fixture.commit("add manifest")

    def run_checker(self, head: str, **kwargs) -> int:
        args = dict(
            base_ref=self.base,
            head_ref=head,
            remote=self.fixture.path,
            pull_request=None,
            verify_all=False,
            repo=self.fixture.path,
        )
        args.update(kwargs)
        return checker.check(**args)

    def test_valid_claim_passes(self):
        self.fixture.claim(self.aid, record_for(self.aid))
        head = self.head_with_manifest()
        self.assertEqual(self.run_checker(head), 0)

    def test_unclaimed_id_fails(self):
        head = self.head_with_manifest()
        self.assertEqual(self.run_checker(head), 1)

    def test_terminal_status_is_not_reusable(self):
        for status in ("ABANDONED", "EXPIRED", "MERGED"):
            with self.subTest(status=status):
                fixture = GitFixture()
                try:
                    fixture.write("README.md", "base\n")
                    base = fixture.commit("base")
                    fixture.claim(self.aid, record_for(self.aid, status=status))
                    fixture.write(
                        f"14-ai-development/work-items/{self.aid}/manifest.yaml",
                        manifest(self.aid),
                    )
                    head = fixture.commit("add manifest")
                    code = checker.check(
                        base_ref=base,
                        head_ref=head,
                        remote=fixture.path,
                        pull_request=None,
                        verify_all=False,
                        repo=fixture.path,
                    )
                    self.assertEqual(code, 1, status)
                finally:
                    fixture.close()

    def test_record_id_mismatch_is_invalid(self):
        self.fixture.claim(self.aid, record_for("AID-2026-999"))
        head = self.head_with_manifest()
        self.assertEqual(self.run_checker(head), 1)

    def test_manifest_path_mismatch_is_invalid(self):
        self.fixture.claim(
            self.aid,
            record_for(
                self.aid,
                target={"manifest_path": "14-ai-development/work-items/AID-2026-999/manifest.yaml"},
            ),
        )
        head = self.head_with_manifest()
        self.assertEqual(self.run_checker(head), 1)

    def test_pull_request_binding_mismatch_is_invalid(self):
        self.fixture.claim(
            self.aid,
            record_for(self.aid, claim={"pull_request_number": 111}),
        )
        head = self.head_with_manifest()
        self.assertEqual(
            self.run_checker(head, pull_request=222), 1
        )
        self.assertEqual(
            self.run_checker(head, pull_request=111), 0
        )

    def test_missing_record_on_claim_commit_is_invalid(self):
        self.fixture.write("other.txt", "x\n")
        sha = self.fixture.commit("claim without record")
        self.fixture.git("update-ref", f"refs/heads/aid-claims/{self.aid}", sha)
        head = self.head_with_manifest()
        self.assertEqual(self.run_checker(head), 1)

    def test_unreadable_ledger_fails_closed(self):
        head = self.head_with_manifest()
        code = checker.check(
            base_ref=self.base,
            head_ref=head,
            remote=os.path.join(self.fixture.path, "does-not-exist"),
            pull_request=None,
            verify_all=False,
            repo=self.fixture.path,
        )
        self.assertEqual(code, 2)

    def test_verify_all_requires_every_manifest_to_be_claimed(self):
        self.fixture.claim(self.aid, record_for(self.aid))
        head = self.head_with_manifest()
        self.assertEqual(self.run_checker(head, verify_all=True), 0)
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-382/manifest.yaml",
            manifest("AID-2026-382"),
        )
        head2 = self.fixture.commit("second manifest")
        self.assertEqual(self.run_checker(head2, verify_all=True), 1)


class TreeOccupancyTests(unittest.TestCase):
    """p77: the id must be absent from the authoritative tree, not just unref'd."""

    def setUp(self):
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.base = self.fixture.commit("base")

    def tearDown(self):
        self.fixture.close()

    def request(self, api, work_item_id="AID-2026-382", **overrides):
        kwargs = dict(
            work_item_id=work_item_id,
            manifest_path=f"14-ai-development/work-items/{work_item_id}/manifest.yaml",
            issue_number=1532,
            source_branch="work/x",
            expires_days=14,
            base_ref="main",
        )
        kwargs.update(overrides)
        return claim_tool.claim(api, **kwargs)

    def check(self, head, **overrides):
        kwargs = dict(
            base_ref=self.base,
            head_ref=head,
            remote=self.fixture.path,
            pull_request=None,
            verify_all=False,
            repo=self.fixture.path,
        )
        kwargs.update(overrides)
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = checker.check(**kwargs)
        return code, buffer.getvalue()

    # ---- writer -------------------------------------------------------

    def test_claim_rejected_when_manifest_exists_in_base_tree(self):
        """Regression for the real AID-2026-382 accident."""
        api = FakeApi(
            {"refs/heads/main": "base"},
            tree={
                "14-ai-development/work-items/AID-2026-382/manifest.yaml":
                    "work_item_id: AID-2026-382\ntitle: t\n",
                "14-ai-development/work-items/INDEX.md":
                    "| [AID-2026-382](AID-2026-382/manifest.yaml) | t |\n",
            },
        )
        code, report = self.request(api, nonce="4" * 32)
        self.assertEqual(code, 4)
        self.assertEqual(report["result"], "ID_ALREADY_PRESENT_IN_BASE_TREE")
        self.assertIn("ID_ALREADY_PRESENT_IN_BASE_TREE", report["reason"])
        self.assertEqual(api.create_calls, [])
        self.assertEqual(api.deleted, [])
        self.assertNotIn("refs/heads/aid-claims/AID-2026-382", api.refs)

    def test_claim_rejected_when_index_already_registers_id(self):
        api = FakeApi(
            {"refs/heads/main": "base"},
            tree={
                "14-ai-development/work-items/INDEX.md":
                    "| [AID-2026-382](AID-2026-382/manifest.yaml) | t |\n",
            },
        )
        code, report = self.request(api, nonce="5" * 32)
        self.assertEqual(code, 4)
        self.assertIn("INDEX.md", report["reason"])
        self.assertEqual(api.create_calls, [])

    def test_claim_rejected_when_manifest_declares_id_under_wrong_directory(self):
        api = FakeApi(
            {"refs/heads/main": "base"},
            tree={
                "14-ai-development/work-items/AID-2026-999/manifest.yaml":
                    "work_item_id: AID-2026-382\ntitle: t\n",
            },
        )
        code, report = self.request(api, nonce="6" * 32)
        self.assertEqual(code, 4)
        self.assertIn("AID-2026-999", report["reason"])
        self.assertEqual(api.create_calls, [])

    def test_claim_rejected_when_tree_response_is_truncated(self):
        api = FakeApi({"refs/heads/main": "base"}, truncated=True)
        with self.assertRaises(claim_tool.ApiError):
            self.request(api, nonce="7" * 32)
        self.assertEqual(api.create_calls, [])

    # ---- checker ------------------------------------------------------

    def test_claim_for_existing_base_manifest_is_history_when_merged(self):
        """Regression: base owns the id, a claim exists, the PR registers it.

        Rewritten on 2026-12-01. This test used to assert CLAIM_TREE_MISMATCH
        for any claim whose id was already on the base tree. The claim refs are
        protected against deletion (ruleset 28372909), so a ref whose pull
        request has merged can never be removed and made every later pull
        request that touched the same work item fail. The claim is now history
        when its pull request merged, and a contest only when it is still held.
        """
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-382/manifest.yaml",
            manifest("AID-2026-382"),
        )
        base = self.fixture.commit("base owns 382")
        self.fixture.claim(
            "AID-2026-382",
            record_for("AID-2026-382", claim={"pull_request_number": 42}),
        )
        self.fixture.write(
            "14-ai-development/work-items/INDEX.md",
            "| [AID-2026-382](AID-2026-382/manifest.yaml) | t |\n",
        )
        head = self.fixture.commit("register 382 again")
        code, output = self.check(
            head, base_ref=base, pull_request=43, pr_states={42: "MERGED"}
        )
        self.assertEqual(code, 0, output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_updating_existing_claimed_manifest_does_not_trigger_tree_mismatch(self):
        """Maintaining a manifest whose id the base tree already owns is not a claim.

        Since #1889 the checker needs a readable merge state for a claim on a
        base-tree id, so the fixture carries one: merged is history, not a
        contest. Every assertion below is unchanged.
        """
        aid = "AID-2026-382"
        self.fixture.write(
            f"14-ai-development/work-items/{aid}/manifest.yaml",
            manifest(aid),
        )
        base = self.fixture.commit("base owns the id")
        self.fixture.claim(aid, record_for(aid, claim={"pull_request_number": 42}))
        self.fixture.write(
            f"14-ai-development/work-items/{aid}/manifest.yaml",
            manifest(aid) + "carrier:\n  merge_method: merge_commit\n",
        )
        head = self.fixture.commit("update carrier")
        code, output = self.check(
            head, base_ref=base, pull_request=43, pr_states={42: "MERGED"}
        )
        self.assertEqual(code, 0, output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_index_adding_existing_claimed_id_still_triggers_tree_mismatch(self):
        aid = "AID-2026-382"
        self.fixture.write(
            f"14-ai-development/work-items/{aid}/manifest.yaml",
            manifest(aid),
        )
        base = self.fixture.commit("base owns the id")
        self.fixture.claim(aid, record_for(aid, claim={"pull_request_number": 41}))
        self.fixture.write(
            "14-ai-development/work-items/INDEX.md",
            f"| [{aid}]({aid}/manifest.yaml) | t |\n",
        )
        head = self.fixture.commit("register the id again")
        code, output = self.check(
            head, base_ref=base, pull_request=42, pr_states={41: "OPEN"}
        )
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)

    def test_adding_duplicate_manifest_for_existing_claimed_id_triggers_mismatch(self):
        aid = "AID-2026-382"
        self.fixture.write(
            f"14-ai-development/work-items/{aid}/manifest.yaml",
            manifest(aid),
        )
        base = self.fixture.commit("base owns the id")
        self.fixture.claim(aid, record_for(aid, claim={"pull_request_number": 41}))
        self.fixture.write(
            f"14-ai-development/work-items/{aid}/manifest.yml",
            manifest(aid),
        )
        head = self.fixture.commit("duplicate manifest")
        code, output = self.check(
            head, base_ref=base, pull_request=42, pr_states={41: "OPEN"}
        )
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)

    def test_checker_rejects_claim_without_candidate_manifest(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            manifest("AID-2026-381"),
        )
        base = self.fixture.commit("base owns 381")
        self.fixture.claim("AID-2026-381", record_for("AID-2026-381"))
        os.remove(
            os.path.join(
                self.fixture.path,
                "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            )
        )
        head = self.fixture.commit("delete 381 manifest")
        code, output = self.check(head, base_ref=base)
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)

    def test_checker_rejects_manifest_without_claim(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            manifest("AID-2026-381"),
        )
        head = self.fixture.commit("add 381 without claim")
        code, output = self.check(head)
        self.assertEqual(code, 1, output)
        self.assertIn("UNCLAIMED_ID", output)

    def test_checker_rejects_manifest_directory_id_mismatch(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-999/manifest.yaml",
            manifest("AID-2026-381"),
        )
        head = self.fixture.commit("wrong directory")
        code, output = self.check(head)
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)

    def test_checker_rejects_claim_target_path_mismatch(self):
        self.fixture.claim(
            "AID-2026-381",
            record_for(
                "AID-2026-381",
                target={
                    "manifest_path":
                        "14-ai-development/work-items/AID-2026-999/manifest.yaml"
                },
            ),
        )
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            manifest("AID-2026-381"),
        )
        head = self.fixture.commit("add 381")
        code, output = self.check(head)
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)

    def test_checker_ignores_base_edits_to_an_untouched_manifest(self):
        """A stale branch must not look like it reverted main's own edits."""
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            manifest("AID-2026-381"),
        )
        fork = self.fixture.commit("base owns 381")
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            manifest("AID-2026-381") + "note: edited on main after the fork\n",
        )
        self.fixture.commit("main edits 381 after the fork")
        self.fixture.git("checkout", "-q", "-b", "topic", fork)
        self.fixture.claim("AID-2026-382", record_for("AID-2026-382"))
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-382/manifest.yaml",
            manifest("AID-2026-382"),
        )
        head = self.fixture.commit("add 382 on a stale branch")
        code, output = self.check(head, base_ref="main")
        self.assertEqual(code, 0, output)
        self.assertIn("PASS", output)

    def test_checker_ignores_manifests_inherited_from_base(self):
        """A merged-in base manifest is not this change's registration."""
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            manifest("AID-2026-381"),
        )
        fork = self.fixture.commit("fork")
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-382/manifest.yaml",
            manifest("AID-2026-382"),
        )
        self.fixture.write(
            "14-ai-development/work-items/INDEX.md",
            "| [AID-2026-382](AID-2026-382/manifest.yaml) | t |\n",
        )
        self.fixture.commit("main registers 382 after the fork")
        self.fixture.git("checkout", "-q", "-b", "topic", fork)
        self.fixture.claim("AID-2026-383", record_for("AID-2026-383"))
        # The branch carries main's files unchanged, as a merge would.
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-382/manifest.yaml",
            manifest("AID-2026-382"),
        )
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-383/manifest.yaml",
            manifest("AID-2026-383"),
        )
        self.fixture.write(
            "14-ai-development/work-items/INDEX.md",
            "| [AID-2026-382](AID-2026-382/manifest.yaml) | t |\n"
            "| [AID-2026-383](AID-2026-383/manifest.yaml) | t |\n",
        )
        head = self.fixture.commit("add 383")
        code, output = self.check(head, base_ref="main")
        self.assertEqual(code, 0, output)
        self.assertIn("PASS", output)

    def test_checker_accepts_one_new_manifest_with_matching_claim(self):
        self.fixture.claim("AID-2026-381", record_for("AID-2026-381"))
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            manifest("AID-2026-381"),
        )
        head = self.fixture.commit("add 381 with claim")
        code, output = self.check(head)
        self.assertEqual(code, 0, output)
        self.assertIn("PASS", output)

    def test_legacy_aid_only_manifest_can_be_updated(self):
        path = "14-ai-development/work-items/AID-2026-381/manifest.yaml"
        self.fixture.write(path, "aid: AID-2026-381\ntitle: before\n")
        self.base = self.fixture.commit("legacy aid-only base")

        self.fixture.write(path, "aid: AID-2026-381\ntitle: after\n")
        head = self.fixture.commit("update legacy manifest")

        code, output = self.check(head)
        self.assertEqual(code, 0, output)
        self.assertNotIn("declares None", output)

    def test_legacy_aid_only_manifest_with_matching_directory_has_no_mismatch(self):
        path = "14-ai-development/work-items/AID-2026-381/manifest.yaml"
        self.fixture.write(path, "aid: AID-2026-381\ntitle: t\n")
        self.base = self.fixture.commit("legacy aid-only manifest on base")

        self.fixture.write(path, "aid: AID-2026-381\ntitle: t2\n")
        head = self.fixture.commit("edit legacy aid-only manifest")
        code, output = self.check(head)
        self.assertEqual(code, 0, output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_matching_work_item_id_and_aid_are_accepted(self):
        path = "14-ai-development/work-items/AID-2026-381/manifest.yaml"
        self.fixture.write(
            path, "work_item_id: AID-2026-381\naid: AID-2026-381\ntitle: t\n"
        )
        self.base = self.fixture.commit("matching identity fields on base")

        self.fixture.write(
            path, "work_item_id: AID-2026-381\naid: AID-2026-381\ntitle: t2\n"
        )
        head = self.fixture.commit("edit matching identity fields")
        code, output = self.check(head)
        self.assertEqual(code, 0, output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_conflicting_work_item_id_and_aid_are_rejected(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            "work_item_id: AID-2026-381\naid: AID-2026-382\ntitle: t\n",
        )
        head = self.fixture.commit("conflicting identity fields")
        code, output = self.check(head)
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn("identity conflict", output)

    def test_manifest_without_both_identity_fields_is_rejected(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            "title: t\n",
        )
        head = self.fixture.commit("manifest without identity")
        code, output = self.check(head)
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)

    def test_new_legacy_aid_only_id_still_requires_claim(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            "aid: AID-2026-381\ntitle: t\n",
        )
        head = self.fixture.commit("new legacy aid-only manifest")
        code, output = self.check(head)
        self.assertEqual(code, 1, output)
        self.assertIn("UNCLAIMED_ID", output)


    def test_stage0_proposed_id_is_accepted_without_tree_mismatch(self):
        path = "14-ai-development/work-items/AID-2026-381/manifest.yaml"
        self.fixture.write(path, stage0_manifest("AID-2026-381"))
        self.base = self.fixture.commit("stage0 registration base")

        self.fixture.write(
            path,
            stage0_manifest("AID-2026-381").replace(
                'registration_status: "PENDING_COORDINATOR_REGISTRATION"',
                'registration_status: "UPDATED_REGISTRATION"',
            ),
        )
        head = self.fixture.commit("update stage0 registration")

        code, output = self.check(head)
        self.assertEqual(code, 0, output)
        # The change holds no claim ref, so nothing was verified: the verdict
        # must not read as a PASS. What this fixture proves is the absence of a
        # tree mismatch, which is asserted directly.
        self.assertNotIn("VIOLATION", output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_stage0_missing_proposed_id_is_rejected(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            """manifest_version: "1.0"
record_type: "STAGE_0_WORK_ITEM_REGISTRATION"
registration_stage: "STAGE_0"
registration_status: "PENDING_COORDINATOR_REGISTRATION"
work_item:
  title: "Missing proposed identity"
""",
        )
        head = self.fixture.commit("stage0 registration without proposed id")

        code, output = self.check(head)
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn("None", output)

    def test_stage0_invalid_proposed_id_is_rejected(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            stage0_manifest("NOT-A-VALID-AID"),
        )
        head = self.fixture.commit("stage0 registration with invalid proposed id")

        code, output = self.check(head)
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn("NOT-A-VALID-AID", output)

    def test_ordinary_manifest_does_not_fall_back_to_nested_proposed_id(self):
        path = "14-ai-development/work-items/AID-2026-381/manifest.yaml"
        self.fixture.write(
            path,
            """work_item_id: AID-2026-381
aid: AID-2026-381
title: Ordinary manifest
work_item:
  proposed_id: AID-2026-382
""",
        )
        self.base = self.fixture.commit("ordinary flat identity base")

        self.fixture.write(
            path,
            """work_item_id: AID-2026-381
aid: AID-2026-381
title: Updated ordinary manifest
work_item:
  proposed_id: AID-2026-382
""",
        )
        head = self.fixture.commit("update ordinary flat identity")

        code, output = self.check(head)
        self.assertEqual(code, 0, output)
        # No claim ref: nothing was verified, so no PASS may be printed.
        self.assertNotIn("VIOLATION", output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_stage0_top_level_identity_ignores_unapproved_nested_identity(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            """work_item_id: AID-2026-381
record_type: "STAGE_0_WORK_ITEM_REGISTRATION"
work_item:
  proposed_id: AID-2026-382
  title: Unapproved nested identity candidate
""",
        )
        head = self.fixture.commit("stage0 unapproved nested identity")

        code, output = self.check(head)
        self.assertEqual(code, 0, output)
        self.assertIn("PASS", output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)
        self.assertNotIn("INCOMPLETE", output)

    def test_stage0_approved_proposed_id_conflicting_with_top_level_is_rejected(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-381/manifest.yaml",
            """work_item_id: AID-2026-381
record_type: "STAGE_0_WORK_ITEM_REGISTRATION"
work_item:
  proposed_id: AID-2026-382
  identifier_status: coordinator_verified_unique_see_identifier_evidence
  title: Approved but conflicting nested identity
""",
        )
        head = self.fixture.commit("stage0 approved conflicting identity fields")

        code, output = self.check(head)
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn("AID-2026-381", output)
        self.assertIn("AID-2026-382", output)

    def test_stage0_aid_2026_025_date_only_change_has_no_tree_mismatch(self):
        path = (
            "14-ai-development/work-items/AID-2026-025/manifest.yaml"
        )
        original = """manifest_version: "1.0"
record_type: "STAGE_0_WORK_ITEM_REGISTRATION"
registration_stage: "STAGE_0"
registration_status: "PENDING_COORDINATOR_REGISTRATION"

work_item:
  proposed_id: "AID-2026-025"
  identifier_status: "coordinator_verified_unique_see_identifier_evidence"
  title: "REQ-08 Identity and Security Contract Before Portable Memory Exchange"
  requirement_id: "REQ-08"
  requirement_issue: "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/348"
  related_requirements:
    - id: "REQ-07"
      issue: "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/347"
    - id: "REQ-09"
      issue: "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/349"
  coordination_issue: "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/345"
  work_class: "ARCHITECTURE_DESIGN"
  risk_level: "R3_SECURITY_AND_PROTOCOL"
  priority: "PENDING_AUTHORITY_DECISION"

repository:
  name: "oahcom/AiMemoryBrainArchitecture"
  url: "https://github.com/oahcom/AiMemoryBrainArchitecture"
  baseline_branch: "main"
  baseline_commit: "c970c4a61b623c1f127624f60666b0a27e7e0594"
  known_architecture_invariants: "33b037318e459ebb73bea33b3186f31a41d5dcfe"
"""
        self.fixture.write(path, original)
        self.base = self.fixture.commit("AID-2026-025 Stage 0 base")

        updated = original.replace(
            '\nrepository:\n',
            '\ndate: "2026-11-20"\nrepository:\n',
            1,
        )
        self.fixture.write(path, updated)
        head = self.fixture.commit("insert date into AID-2026-025")

        code, output = self.check(head)
        self.assertEqual(code, 0, output)
        # No claim ref: nothing was verified, so no PASS may be printed.
        self.assertNotIn("VIOLATION", output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_stage0_missing_identifier_status_fails_incomplete(self):
        work_item_id = "AID-2026-422"
        path = (
            "14-ai-development/work-items/"
            f"{work_item_id}/manifest.yaml"
        )
        self.fixture.write(
            path,
            stage0_manifest(work_item_id, identifier_status=None),
        )
        head = self.fixture.commit("stage0 without identifier status")

        code, output = self.check(head)

        self.assertEqual(code, 2, output)
        self.assertIn("WORK ITEM ID CLAIM: INCOMPLETE", output)
        self.assertIn("identifier_status", output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_stage0_wrong_identifier_status_fails_incomplete(self):
        work_item_id = "AID-2026-422"
        path = (
            "14-ai-development/work-items/"
            f"{work_item_id}/manifest.yaml"
        )
        self.fixture.write(
            path,
            stage0_manifest(
                work_item_id,
                identifier_status="unverified",
            ),
        )
        head = self.fixture.commit("stage0 with unverified identifier status")

        code, output = self.check(head)

        self.assertEqual(code, 2, output)
        self.assertIn("WORK ITEM ID CLAIM: INCOMPLETE", output)
        self.assertIn("identifier_status", output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_stage0_top_level_identity_ignores_unapproved_nested_identity(self):
        work_item_id = "AID-2026-422"
        path = (
            "14-ai-development/work-items/"
            f"{work_item_id}/manifest.yaml"
        )
        content = (
            f"work_item_id: {work_item_id}\n"
            + stage0_manifest(
                "AID-2026-999",
                identifier_status="unverified",
            )
        )
        self.fixture.claim(work_item_id, record_for(work_item_id))
        self.fixture.write(path, content)
        head = self.fixture.commit(
            "stage0 top-level identity with unapproved nested declaration"
        )

        code, output = self.check(head)

        self.assertEqual(code, 0, output)
        self.assertIn("PASS", output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)
        self.assertNotIn("INCOMPLETE", output)

    def test_stage0_approved_nested_invalid_id_is_rejected(self):
        work_item_id = "AID-2026-422"
        path = (
            "14-ai-development/work-items/"
            f"{work_item_id}/manifest.yaml"
        )
        self.fixture.write(
            path,
            stage0_manifest(
                "NOT-AN-AID",
                identifier_status=(
                    "coordinator_verified_unique_see_identifier_evidence"
                ),
            ),
        )
        head = self.fixture.commit(
            "stage0 with approved but invalid proposed identity"
        )

        code, output = self.check(head)

        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn("NOT-AN-AID", output)
        self.assertNotIn("WORK ITEM ID CLAIM: INCOMPLETE", output)

class HistoricalClaimTests(unittest.TestCase):
    """2026-12-01 semantic correction: history versus a contested id.

    ``refs/heads/aid-claims/*`` is protected so that no ref can be deleted
    (ruleset 28372909). A ref whose pull request has already merged therefore
    stays on the remote forever and used to fail every later pull request that
    touched the same work item (AID-2026-442 on #1830, CLAIM_TREE_MISMATCH on
    #1704). Such a ref is history, not a claim.

    The exemption is deliberately narrow: it is keyed on the merge state of the
    pull request the claim names, never on the base tree alone. An open holder
    keeps the check red, and an id that is absent from the base tree keeps the
    original rule untouched, so re-grabbing a merged number still fails.
    """

    AID = "AID-2026-382"
    ITEM = "14-ai-development/work-items"

    def setUp(self):
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.base = self.fixture.commit("base")

    def tearDown(self):
        self.fixture.close()

    def row(self, suffix: str = "") -> str:
        return f"| [{self.AID}]({self.AID}/manifest.yaml) | t{suffix} |\n"

    def base_owns_the_id(self, claim: dict) -> str:
        """Base tree already carries the id; the candidate re-registers its row."""
        self.fixture.write(f"{self.ITEM}/{self.AID}/manifest.yaml", manifest(self.AID))
        self.fixture.write(f"{self.ITEM}/INDEX.md", self.row())
        self.base = self.fixture.commit("base owns the id")
        self.fixture.claim(self.AID, record_for(self.AID, claim=claim))
        self.fixture.write(f"{self.ITEM}/INDEX.md", self.row(" merged"))
        return self.fixture.commit("re-register the merged id")

    def introduces_the_id(self, claim: dict) -> str:
        """The id is new; the claim was created by somebody else."""
        self.fixture.claim(self.AID, record_for(self.AID, claim=claim))
        self.fixture.write(f"{self.ITEM}/{self.AID}/manifest.yaml", manifest(self.AID))
        return self.fixture.commit("introduce the id")

    def check(self, head, **overrides):
        kwargs = dict(
            base_ref=self.base,
            head_ref=head,
            remote=self.fixture.path,
            pull_request=None,
            verify_all=False,
            repo=self.fixture.path,
        )
        kwargs.update(overrides)
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = checker.check(**kwargs)
        return code, buffer.getvalue()

    def test_merged_claim_on_a_base_owned_id_is_history(self):
        head = self.base_owns_the_id({"pull_request_number": 42})
        code, output = self.check(head, pull_request=99, pr_states={42: "MERGED"})
        self.assertEqual(code, 0, output)
        self.assertIn("HISTORICAL_CLAIM 1", output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_legacy_record_without_a_pr_number_resolves_its_source_branch(self):
        """AID-2026-442 shape: pull_request_number is null, the branch decides."""
        head = self.base_owns_the_id(
            {"pull_request_number": None, "source_branch": "work/x"}
        )
        code, output = self.check(
            head, pull_request=99, branch_prs={"work/x": 1778}, pr_states={1778: "MERGED"}
        )
        self.assertEqual(code, 0, output)
        self.assertIn("HISTORICAL_CLAIM 1", output)

    def test_claim_still_held_by_another_open_pull_request_is_rejected(self):
        head = self.base_owns_the_id({"pull_request_number": 41})
        code, output = self.check(head, pull_request=42, pr_states={41: "OPEN"})
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn("pull request #41 still holds it", output)

    def test_modifying_existing_manifest_without_index_edit_checks_open_claim(self):
        self.fixture.write(
            f"{self.ITEM}/{self.AID}/manifest.yaml",
            manifest(self.AID),
        )
        self.fixture.write(f"{self.ITEM}/INDEX.md", self.row())
        self.base = self.fixture.commit("base owns the id")
        self.fixture.claim(
            self.AID,
            record_for(
                self.AID,
                claim={"pull_request_number": 41},
            ),
        )

        self.fixture.write(
            f"{self.ITEM}/{self.AID}/manifest.yaml",
            manifest(self.AID) + "note: updated\n",
        )
        head = self.fixture.commit("modify existing manifest without INDEX edit")

        code, output = self.check(
            head,
            pull_request=42,
            pr_states={41: "OPEN"},
        )
        self.assertEqual(code, 1)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn("pull request #41 still holds it", output)

        code, output = self.check(
            head,
            pull_request=42,
            pr_states={41: "MERGED"},
        )
        self.assertEqual(code, 0)
        self.assertIn("HISTORICAL_CLAIM 1", output)

    def test_this_pull_request_cannot_reclaim_a_base_owned_id(self):
        head = self.base_owns_the_id({"pull_request_number": 42})
        code, output = self.check(head, pull_request=42, pr_states={42: "OPEN"})
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn("this change still holds it", output)

    def test_id_absent_from_the_base_tree_has_no_historical_exemption(self):
        """A merged claim does not excuse an id the base tree never owned."""
        head = self.introduces_the_id({"pull_request_number": 41})
        code, output = self.check(head, pull_request=42, pr_states={41: "MERGED"})
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_INVALID", output)
        self.assertIn("bound to pull request 41", output)

    def test_one_id_declared_by_the_current_and_another_open_pull_request(self):
        head = self.introduces_the_id({"pull_request_number": 41})
        code, output = self.check(head, pull_request=42, pr_states={41: "OPEN"})
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_INVALID", output)
        self.assertIn("41", output)
        # The holder itself is not in a contest; only the second declaration is.
        code, output = self.check(head, pull_request=41, pr_states={41: "OPEN"})
        self.assertEqual(code, 0, output)

    def test_unreadable_claim_pull_request_fails_closed(self):
        head = self.base_owns_the_id(
            {"pull_request_number": None, "source_branch": "work/gone"}
        )
        code, output = self.check(head, pull_request=99)
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_UNVERIFIED", output)

class BindingTransferTests(unittest.TestCase):
    """A binding moves only from a verified closed-unmerged predecessor.

    The claim record is create-only, so a salvaged work item can never rewrite
    its ``pull_request_number``. The append-only ``PR_BOUND`` event family is the
    only way the binding moves, and these fixtures pin what it may and may not
    authorise: a merged predecessor, a still-open predecessor, a duplicate event
    and unverifiable evidence all stay red, and only a closed-unmerged
    predecessor hands the binding on.
    """

    AID = "AID-2026-466"
    OLD = 1818
    NEW = 1881
    ITEM = "14-ai-development/work-items"

    def setUp(self):
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.base = self.fixture.commit("base")

    def tearDown(self):
        self.fixture.close()

    def make_event(
        self, event_id: str, related_pr: int, event_type: str = "PR_BOUND"
    ) -> dict:
        return {
            "schema_version": 1,
            "event_type": event_type,
            "event_id": event_id,
            "work_item_id": self.AID,
            "actor": "oahcom",
            "created_at": "2026-11-30T20:38:02Z",
            "reason": "SALVAGE carrier replaces the closed predecessor",
            "related_pr": related_pr,
            "claim_ref_sha": self.claim_sha,
            "repository": "oahcom/AiMemoryBrainArchitecture",
        }

    def bind(self, event_id: str, related_pr: int) -> str:
        return self.fixture.write_event(
            self.AID, event_id, self.make_event(event_id, related_pr)
        )

    def head(self, bound: int) -> str:
        self.claim_sha = self.fixture.claim(
            self.AID, record_for(self.AID, claim={"pull_request_number": bound})
        )
        self.fixture.write(f"{self.ITEM}/{self.AID}/manifest.yaml", manifest(self.AID))
        return self.fixture.commit("add manifest")

    def check(self, head: str, pull_request: int, **kwargs):
        kwargs.setdefault("repository", "oahcom/AiMemoryBrainArchitecture")
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = checker.check(
                base_ref=self.base,
                head_ref=head,
                remote=self.fixture.path,
                pull_request=pull_request,
                verify_all=False,
                repo=self.fixture.path,
                **kwargs,
            )
        return code, buffer.getvalue()

    def test_closed_unmerged_predecessor_hands_the_binding_on(self):
        head = self.head(self.OLD)
        event_id = "20261130T203802Z-aaaaaaaaaaaa"
        sha = self.bind(event_id, self.NEW)

        code, output = self.check(head, self.NEW, pr_states={self.OLD: "CLOSED"})

        self.assertEqual(code, 0, output)
        self.assertIn("PASS", output)
        # The claim record is create-only, so the transferred binding can only
        # come from the event ref. Read it back rather than trusting the PASS
        # line: the event must carry the new PR, not the closed predecessor.
        written = yaml.safe_load(self.fixture.git(
            "show",
            f"{sha}:scripts/ci/aid-claims/events/{self.AID}/{event_id}.yaml",
        ))
        self.assertEqual(written["event_type"], "PR_BOUND")
        self.assertEqual(written["related_pr"], self.NEW)
        self.assertNotEqual(written["related_pr"], self.OLD)

    def test_merged_predecessor_may_not_hand_the_binding_on(self):
        head = self.head(self.OLD)
        self.bind("20261130T203802Z-bbbbbbbbbbbb", self.NEW)

        code, output = self.check(head, self.NEW, pr_states={self.OLD: "MERGED"})

        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_INVALID", output)
        self.assertIn("binding transfer", output)
        self.assertIn("MERGED", output)
        self.assertIn(
            "only a closed, unmerged pull request may hand the binding on", output
        )

    def test_open_predecessor_may_not_hand_the_binding_on(self):
        head = self.head(self.OLD)
        self.bind("20261130T203802Z-cccccccccccc", self.NEW)

        code, output = self.check(head, self.NEW, pr_states={self.OLD: "OPEN"})

        self.assertEqual(code, 1, output)
        self.assertIn("OPEN", output)

    def test_two_events_binding_one_claim_ref_are_ambiguous(self):
        head = self.head(self.OLD)
        self.bind("20261130T203802Z-dddddddddddd", self.NEW)
        self.bind("20261201T061232Z-eeeeeeeeeeee", self.NEW)

        code, output = self.check(head, self.NEW, pr_states={self.OLD: "CLOSED"})

        self.assertEqual(code, 1, output)
        self.assertIn("2 PR_BOUND events", output)
        self.assertIn("ambiguous", output)

    def test_unverifiable_predecessor_state_fails_incomplete(self):
        head = self.head(self.OLD)
        self.bind("20261130T203802Z-ffffffffffff", self.NEW)

        # No injected state and no token: the state cannot be read at all.
        code, output = self.check(head, self.NEW, pr_states={})

        self.assertEqual(code, 2, output)
        self.assertIn("INCOMPLETE", output)

    def test_v2_event_matching_claim_identity_binds(self):
        head = self.head(self.OLD)
        event = self.make_event("20261201T080000Z-111111111111", self.NEW)
        event.update(
            {"schema_version": 2, "issue_number": 1, "source_branch": "work/x"}
        )
        self.fixture.write_event(self.AID, event["event_id"], event)

        code, output = self.check(head, self.NEW, pr_states={self.OLD: "CLOSED"})

        self.assertEqual(code, 0, output)

    def test_v2_event_contradicting_claim_identity_does_not_bind(self):
        head = self.head(self.OLD)
        event = self.make_event("20261201T080000Z-222222222222", self.NEW)
        event.update(
            {"schema_version": 2, "issue_number": 999, "source_branch": "other/x"}
        )
        self.fixture.write_event(self.AID, event["event_id"], event)

        code, output = self.check(head, self.NEW, pr_states={self.OLD: "CLOSED"})

        # The event is not evidence, so the record's own binding still decides.
        self.assertEqual(code, 1, output)
        self.assertIn(f"bound to pull request {self.OLD}", output)

    def test_v2_event_without_identity_fields_is_malformed(self):
        head = self.head(self.OLD)
        event = self.make_event("20261201T080000Z-333333333333", self.NEW)
        event["schema_version"] = 2
        self.fixture.write_event(self.AID, event["event_id"], event)

        code, output = self.check(head, self.NEW, pr_states={self.OLD: "CLOSED"})

        self.assertEqual(code, 1, output)
        self.assertIn("violates the event contract", output)

    def test_claim_released_on_closed_unmerged_pr_allows_unrelated_pr(self):
        head = self.head(self.OLD)
        event = self.make_event(
            "20261201T080000Z-444444444444",
            self.OLD,
            event_type="CLAIM_RELEASED",
        )
        self.fixture.write_event(self.AID, event["event_id"], event)

        code, output = self.check(
            head, self.NEW, pr_states={self.OLD: "CLOSED"}
        )

        self.assertEqual(code, 0, output)

    def test_claim_released_on_open_or_merged_pr_fails_closed(self):
        head = self.head(self.OLD)
        event = self.make_event(
            "20261201T080000Z-555555555555",
            self.OLD,
            event_type="CLAIM_RELEASED",
        )
        self.fixture.write_event(self.AID, event["event_id"], event)

        for state in ("OPEN", "MERGED"):
            with self.subTest(state=state):
                code, output = self.check(
                    head, self.NEW, pr_states={self.OLD: state}
                )
                self.assertEqual(code, 1, output)
                self.assertIn("CLAIM_RELEASED", output)

    def test_pr_bound_after_claim_released_still_binds_new_pr(self):
        head = self.head(self.OLD)
        released = self.make_event(
            "20261201T080000Z-666666666666",
            self.OLD,
            event_type="CLAIM_RELEASED",
        )
        self.fixture.write_event(
            self.AID, released["event_id"], released
        )
        bound = self.make_event(
            "20261201T080000Z-777777777777", self.NEW
        )
        self.fixture.write_event(self.AID, bound["event_id"], bound)

        code, output = self.check(
            head, self.NEW, pr_states={self.OLD: "CLOSED"}
        )

        self.assertEqual(code, 0, output)


class TreeFallbackTests(unittest.TestCase):
    """The REST tree read truncates at ~1MB in practice; local git finishes it.

    Live failure (2026-12-02): ``GET /git/trees/{sha}?recursive=1`` raised
    ``http.client.IncompleteRead: IncompleteRead(981463 bytes read, 28940 more
    expected)`` 6/6 times with quota to spare. A truncated listing must never
    become a partial tree, so the read falls back to the local object database.
    """

    manifest_path = "14-ai-development/work-items/AID-2026-833/manifest.yaml"

    def setUp(self):
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.fixture.write(self.manifest_path, "work_item_id: AID-2026-833\n")
        self.base = self.fixture.commit("base")

    def tearDown(self):
        self.fixture.close()

    def entries(self, api):
        return claim_tool.base_tree_entries(
            api, self.base, repo_root=self.fixture.path
        )

    def test_unreadable_rest_tree_falls_back_to_a_complete_local_tree(self):
        class UnreadableCommitApi(FakeApi):
            def call(self, method, path, body=None):
                if "/git/commits/" in path:
                    return 502, {"message": "Bad Gateway"}
                return super().call(method, path, body)

        for api in (
            FakeApi({"refs/heads/main": "base"}, truncated=True),
            UnreadableCommitApi({"refs/heads/main": "base"}),
        ):
            with self.subTest(api=type(api).__name__):
                entries = self.entries(api)
                self.assertEqual(
                    sorted(entries), sorted(["README.md", self.manifest_path])
                )
                self.assertEqual(
                    entries[self.manifest_path],
                    self.fixture.git(
                        "rev-parse", f"{self.base}:{self.manifest_path}"
                    ),
                )

    def test_a_body_that_stops_mid_read_is_an_error_not_a_tree(self):
        class TruncatedResponse:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def read(self):
                raise http.client.IncompleteRead(b"x" * 100, 28940)

        original = claim_tool.urllib.request.urlopen
        claim_tool.urllib.request.urlopen = lambda *a, **k: TruncatedResponse()
        try:
            with self.assertRaises(claim_tool.ApiError) as caught:
                claim_tool.GitHub("https://api.invalid", "o/r", "t").call(
                    "GET", "/repos/o/r/git/trees/tree-base?recursive=1"
                )
        finally:
            claim_tool.urllib.request.urlopen = original

        self.assertIn("IncompleteRead", str(caught.exception))

    def test_missing_local_object_fails_instead_of_returning_an_empty_tree(self):
        absent = "0" * 40
        api = FakeApi({"refs/heads/main": "base"}, truncated=True)

        with self.assertRaises(claim_tool.ApiError) as caught:
            claim_tool.base_tree_entries(api, absent, repo_root=self.fixture.path)

        self.assertIn("not present in the local repository", str(caught.exception))

    def test_blob_content_is_never_accepted_as_a_partial_body(self):
        class UnencodedBlobApi:
            def repo_path(self, suffix):
                return "/repos/o/r" + suffix

            def call(self, method, path, body=None):
                if path.endswith("/deadbeef"):
                    return 200, {
                        "sha": "deadbeef",
                        "encoding": "none",
                        "content": "",
                    }
                return 200, {
                    "sha": "cafe",
                    "encoding": "base64",
                    "content": "@@@@",
                }

        with self.assertRaises(claim_tool.ApiError):
            claim_tool._blob_text(UnencodedBlobApi(), "deadbeef")
        with self.assertRaises(claim_tool.ApiError):
            claim_tool._blob_text(UnencodedBlobApi(), "cafe")


class CountingApi(FakeApi):
    """FakeApi that records how many HTTP calls actually reached it."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.calls = 0

    def call(self, method, path, body=None):
        self.calls += 1
        return super().call(method, path, body)


class LocalBlobTests(unittest.TestCase):
    """Blob reads come from the local object database; REST is the fallback.

    Live failure (2026-12-02): a claim reads every matching manifest plus
    INDEX.md at the base commit, ~350-400 blobs per claim, 8 at a time. Those
    reads raised ``http.client.IncompleteRead(510885 bytes read, 5297 more
    expected)`` and ``RemoteDisconnected``, and burned the 5000/hour REST core.
    Git blobs are content-addressed, so the local object is the same bytes.
    """

    def setUp(self):
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-833/manifest.yaml",
            "work_item_id: AID-2026-833\n",
        )
        self.base = self.fixture.commit("base")

    def tearDown(self):
        self.fixture.close()

    def blob_sha(self, relative: str) -> str:
        return self.fixture.git("rev-parse", f"{self.base}:{relative}")

    def test_present_local_blob_is_read_without_any_http_call(self):
        sha = self.blob_sha("README.md")
        api = CountingApi({"refs/heads/main": self.base})

        text = claim_tool._blob_text(api, sha, repo_root=self.fixture.path)

        self.assertEqual(text, "base\n")
        self.assertEqual(
            text, self.fixture.git("cat-file", "blob", sha) + "\n"
        )
        self.assertEqual(api.calls, 0)

    def test_absent_local_blob_falls_back_to_the_remote_exactly_once(self):
        api = CountingApi({"refs/heads/main": self.base})
        text = "remote only\n"
        sha = api._blob_sha(text)

        self.assertEqual(
            claim_tool._blob_text(api, sha, repo_root=self.fixture.path), text
        )
        self.assertEqual(api.calls, 1)

    def test_remote_blob_must_still_be_base64(self):
        class UnencodedBlobApi:
            def repo_path(self, suffix):
                return "/repos/o/r" + suffix

            def call(self, method, path, body=None):
                return 200, {"sha": "cafe", "encoding": "none", "content": ""}

        with self.assertRaises(claim_tool.ApiError) as caught:
            claim_tool._blob_text(
                UnencodedBlobApi(), "c" * 40, repo_root=self.fixture.path
            )

        self.assertIn("base64", str(caught.exception))

    def test_non_ascii_local_blob_decodes_as_utf8(self):
        text = "标题：本地对象 🚀\n第二行：中文\n"
        self.fixture.write("notes/zh.md", text)
        base = self.fixture.commit("zh")
        sha = self.fixture.git("rev-parse", f"{base}:notes/zh.md")
        api = CountingApi({"refs/heads/main": base})

        self.assertEqual(
            claim_tool._blob_text(api, sha, repo_root=self.fixture.path), text
        )
        self.assertEqual(api.calls, 0)

    def test_occupancy_verdict_survives_with_zero_http_blob_reads(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-834/manifest.yaml",
            "work_item_id: AID-2026-899\n",
        )
        self.fixture.write(
            "14-ai-development/work-items/INDEX.md",
            "# Index\n\n- [AID-2026-898](AID-2026-898/manifest.yaml)\n",
        )
        base = self.fixture.commit("occupancy fixtures")

        class OfflineApi:
            """Every REST read fails; only the local object database answers."""

            def __init__(self):
                self.calls = 0

            def repo_path(self, suffix):
                return "/repos/o/r" + suffix

            def call(self, method, path, body=None):
                self.calls += 1
                raise claim_tool.ApiError("offline")

        cases = {
            "AID-2026-833": "canonical manifest",
            "AID-2026-899": "declared by",
            "AID-2026-898": "registered in",
        }
        for work_item_id, reason in cases.items():
            with self.subTest(work_item_id=work_item_id):
                api = OfflineApi()
                with self.assertRaises(claim_tool.IdAlreadyPresentInTree) as caught:
                    claim_tool.check_id_absent_from_tree(
                        api,
                        base_sha=base,
                        work_item_id=work_item_id,
                        repo_root=self.fixture.path,
                    )
                self.assertIn(reason, str(caught.exception))
                # Only the tree listing tried REST; every blob was local.
                self.assertEqual(api.calls, 1)


class QuarantineVerdictTests(unittest.TestCase):
    """A quarantined id must not read as "no record at all" (defect 2)."""

    def setUp(self):
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.base = self.fixture.commit("base")
        self.aid = "AID-2026-566"

    def tearDown(self):
        self.fixture.close()

    def run_checker(self) -> tuple[int, str]:
        self.fixture.write(
            f"14-ai-development/work-items/{self.aid}/manifest.yaml",
            manifest(self.aid),
        )
        head = self.fixture.commit("add manifest")
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = checker.check(
                base_ref=self.base,
                head_ref=head,
                remote=self.fixture.path,
                pull_request=None,
                verify_all=False,
                repo=self.fixture.path,
            )
        return code, buffer.getvalue()

    def test_quarantine_is_its_own_verdict_and_still_fails(self):
        self.fixture.attest(self.aid, quarantine_for(self.aid))
        code, output = self.run_checker()
        # The direction is unchanged: a quarantined id never authorises a use.
        self.assertEqual(code, 1, output)
        self.assertIn(f"QUARANTINED {self.aid}", output)
        self.assertIn("reason=UNUSED_CLAIM_NO_PROJECTION", output)
        self.assertIn("quarantined_at=2026-12-02T10:33:57Z", output)
        self.assertIn("quarantined=1", output)
        # The whole point: it is no longer the generic unreadable-record verdict.
        self.assertNotIn(f"CLAIM_INVALID {self.aid}", output)

    def test_unreadable_record_without_attestation_stays_claim_invalid(self):
        self.fixture.write("other.txt", "x\n")
        sha = self.fixture.commit("claim without record")
        self.fixture.git("update-ref", f"refs/heads/aid-claims/{self.aid}", sha)
        self.fixture.git("reset", "-q", "--hard", "HEAD~1")
        code, output = self.run_checker()
        self.assertEqual(code, 1, output)
        self.assertIn(f"CLAIM_INVALID {self.aid}", output)
        self.assertNotIn("QUARANTINED", output)
        self.assertIn("quarantined=0", output)


class EmptyRunVerdictTests(unittest.TestCase):
    """A run that checked nothing must not print PASS (defect 3)."""

    def setUp(self):
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.base = self.fixture.commit("base")

    def tearDown(self):
        self.fixture.close()

    def test_empty_changed_set_is_not_applicable(self):
        self.fixture.write("docs/note.md", "no work item here\n")
        head = self.fixture.commit("unrelated")
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = checker.check(
                base_ref=self.base,
                head_ref=head,
                remote=self.fixture.path,
                pull_request=None,
                verify_all=False,
                repo=self.fixture.path,
            )
        output = buffer.getvalue()
        # Nothing to check is not a failure, but it is not a pass either.
        self.assertEqual(code, 0, output)
        self.assertIn("NOT_APPLICABLE (checked=0)", output)
        self.assertNotIn("PASS", output)


class UnclaimedInBaseTests(unittest.TestCase):
    """An id the base tree owns with no claim ref is counted, never skipped.

    It cannot be claimed retroactively, so touching it must stay green; but the
    skip used to be silent and unbounded, which made ``checked=0`` the normal
    outcome instead of the exception. The census makes the population visible
    and caps it with a registration that may only shrink.
    """

    aid = "AID-2026-410"

    def setUp(self):
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.fixture.write(
            f"14-ai-development/work-items/{self.aid}/manifest.yaml",
            manifest(self.aid),
        )
        self.base = self.fixture.commit("base owns an unclaimed id")

    def tearDown(self):
        self.fixture.close()

    def run_checker(self, *, touch: bool = False) -> tuple[int, str]:
        if touch:
            self.fixture.write(
                f"14-ai-development/work-items/{self.aid}/manifest.yaml",
                manifest(self.aid) + "# touched\n",
            )
        else:
            self.fixture.write("docs/note.md", "unrelated\n")
        head = self.fixture.commit("candidate")
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = checker.check(
                base_ref=self.base,
                head_ref=head,
                remote=self.fixture.path,
                pull_request=None,
                verify_all=False,
                repo=self.fixture.path,
            )
        return code, buffer.getvalue()

    def test_touching_an_unclaimed_base_id_is_counted_and_named(self):
        self.fixture.register_unclaimed_in_base(1)
        code, output = self.run_checker(touch=True)
        self.assertEqual(code, 0, output)
        self.assertIn(f"NOTE: UNCLAIMED_IN_BASE {self.aid}", output)
        self.assertIn("unclaimed_in_base=1", output)
        self.assertNotIn("UNCLAIMED_ID", output)

    def test_the_census_is_reported_even_when_nothing_is_touched(self):
        self.fixture.register_unclaimed_in_base(1)
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)
        self.assertIn("unclaimed_in_base=1", output)

    def test_a_missing_registration_fails_closed(self):
        self.fixture.unregister_unclaimed_in_base()
        code, output = self.run_checker()
        self.assertEqual(code, 1, output)
        self.assertIn("UNCLAIMED_IN_BASE 1", output)
        self.assertIn("claim-unclaimed-in-base.txt", output)

    def test_an_expired_registration_fails(self):
        self.fixture.register_unclaimed_in_base(1, expires_on="2026-01-01")
        code, output = self.run_checker()
        self.assertEqual(code, 1, output)
        self.assertIn("expires_on '2026-01-01' is not a live date", output)

    def test_a_population_above_the_registration_fails(self):
        self.fixture.register_unclaimed_in_base(0)
        code, output = self.run_checker(touch=True)
        self.assertEqual(code, 1, output)
        self.assertIn("UNCLAIMED_IN_BASE 1 exceeds the registered 0", output)

    def test_a_population_below_the_registration_asks_for_a_shrink(self):
        self.fixture.register_unclaimed_in_base(5)
        code, output = self.run_checker()
        self.assertEqual(code, 0, output)
        self.assertIn("is below the registered 5; shrink", output)


class WorkflowTests(unittest.TestCase):
    def test_the_self_test_step_runs_the_tests(self):
        """The step is `python scripts/ci/test_claim_work_item_id.py`.

        Without a `__main__` guard that file defines every test class and runs
        none of them, so the step reported success while executing zero tests.
        """
        text = (
            Path(__file__).resolve().parents[2]
            / "scripts/ci/test_claim_work_item_id.py"
        ).read_text(encoding="utf-8")
        self.assertIn("if __name__ == \"__main__\":", text)
        self.assertIn("unittest.main()", text)

    def test_required_wiring(self):
        workflow = (
            Path(__file__).resolve().parents[2]
            / ".github/workflows/work-item-id-claim.yml"
        )
        text = workflow.read_text(encoding="utf-8")
        data = yaml.safe_load(text)
        job = data["jobs"]["work-item-id-claim"]

        self.assertEqual(job["name"], "Work item ID claim")
        self.assertEqual(job["steps"][0]["with"]["fetch-depth"], 0)
        self.assertIn("refs/heads/aid-claims/*", text)
        self.assertIn("check_work_item_claims.py", text)
        # A binding transfer needs read-only pull-request state, which only the
        # API can supply; without the token every transfer fails closed.
        self.assertIn("GITHUB_TOKEN", text)
        self.assertNotIn("continue-on-error", text)

        triggers = data.get("on", data.get(True, {}))
        self.assertIn("pull_request", triggers)
        self.assertIn("merge_group", triggers)

    def test_merge_group_actually_runs_the_job(self):
        """A merge queue reports only merge_group runs (defect 1).

        A job whose `if` excludes the event is skipped, and a skipped job
        reports no context: the queue then validates the candidate with this
        check absent, which is exactly the bypass this test forbids.
        """
        data = yaml.safe_load(
            (
                Path(__file__).resolve().parents[2]
                / ".github/workflows/work-item-id-claim.yml"
            ).read_text(encoding="utf-8")
        )
        job = data["jobs"]["work-item-id-claim"]
        condition = job["if"]
        self.assertIn("merge_group", condition)
        self.assertIn("pull_request", condition)
        self.assertNotIn("!=", condition)

        triggers = data.get("on", data.get(True, {}))
        self.assertEqual(triggers["merge_group"]["types"], ["checks_requested"])

        steps = {step.get("name"): step for step in job["steps"]}
        # merge_group has no pull_request object and no pull_requests array, so
        # the queued number must be resolved, and the run must branch on the
        # group's own base_sha rather than on a pull_request-only field.
        resolver = steps["Resolve the pull request under test"]
        self.assertIn("pr_context.py", resolver["run"])
        self.assertIn("merge_group", resolver["if"])
        verify = steps["Verify work-item ID claims"]
        self.assertIn("merge_group", verify["run"])
        self.assertIn("MERGE_GROUP_BASE_SHA", verify["env"])
        self.assertNotIn("PR_NUMBER", verify["env"])


if __name__ == "__main__":
    # The workflow runs this file directly. Without this block the step
    # imported every test class and executed none of them, which is how the
    # claim suite could stay green while the checker was red on real data.
    unittest.main()

