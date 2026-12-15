#!/usr/bin/env python3
"""Tests for the A allocation authority, the B projection and the gate wiring.

Run: python scripts/ci/test_work_item_claims.py
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import copy
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

CI = Path(__file__).resolve().parent
CHECKER = CI / "check_work_item_uniqueness.py"
CLAIM = CI / "claim_work_item.py"
REGISTRY = "14-ai-development/work-items/registry/work-item-claims.yaml"
ROOT = "14-ai-development/work-items"
REPOSITORY = "oahcom/AiMemoryBrainArchitecture"
REF = "work-item-claims"
AID = "AID-2026-500"

MANIFEST = "work_item_id: {id}\ntitle: t\n"


def load_checker():
    spec = importlib.util.spec_from_file_location("check_work_item_uniqueness", CHECKER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHECKER_MODULE = load_checker()


def run(cwd, *args, env=None):
    return subprocess.run(
        [sys.executable, *map(str, args)],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        env=env,
    )


def git(cwd, *args):
    result = subprocess.run(
        ["git", *args], cwd=str(cwd), capture_output=True, text=True
    )
    if result.returncode:
        raise AssertionError(f"git {' '.join(args)}: {result.stderr}")
    return result.stdout.strip()


def init_repo(root: Path):
    repo = root / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "t@example.com")
    git(repo, "config", "user.name", "t")
    (repo / "seed.txt").write_text("seed\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "seed")
    return repo


def commit_file(repo: Path, path: str, text: str, message: str) -> str:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


def ledger(claims: list[dict], schema_version: int = 2) -> str:
    return yaml.safe_dump(
        {"schema_version": schema_version, "claims": claims},
        sort_keys=False,
        allow_unicode=True,
    )


def claim(work_item_id: str, status: str, pull_request=None, **extra) -> dict:
    record = {
        "work_item_id": work_item_id,
        "status": status,
        "repository": REPOSITORY,
        "pull_request": pull_request,
        "owner_work_item": work_item_id,
        "claimed_at": "2026-11-28T00:00:00Z",
        "updated_at": "2026-11-28T00:00:00Z",
    }
    record.update(extra)
    return record


def projection(work_item_id: str, a_sha: str, status: str = "CLAIMED", pr=42) -> dict:
    """The B row the writer produces for an A claim."""
    return claim(
        work_item_id,
        status,
        pr,
        reservation={
            "method": "migration",
            "ref": f"refs/heads/aid-claims/{work_item_id}",
            "ref_commit_sha": a_sha,
        },
    )


def historical(work_item_id: str, pr) -> dict:
    """A pre-migration B row: a permanent reservation, not an A projection."""
    return claim(
        work_item_id,
        "CLAIMED",
        pr,
        reservation={
            "method": "git-ref",
            "ref": "refs/heads/work-item-claims",
            "ref_commit_sha": None,
        },
    )


def a_record(work_item_id: str, status: str = "CLAIMED", pr=42) -> str:
    pull_request = "null" if pr is None else str(pr)
    return (
        "schema_version: 1\n"
        f"work_item_id: {work_item_id}\n"
        f"status: {status}\n"
        "\n"
        "claim:\n"
        "  principal: tester\n"
        "  actor: tester\n"
        "  issue_number: null\n"
        f"  pull_request_number: {pull_request}\n"
        "  source_branch: test\n"
        '  created_at: "2026-11-28T00:00:00Z"\n'
        '  expires_at: "2026-12-12T00:00:00Z"\n'
        '  nonce: "deadbeef"\n'
        "\n"
        "target:\n"
        f"  manifest_path: {ROOT}/{work_item_id}/manifest.yaml\n"
        "\n"
        "provenance:\n"
        "  kind: live_claim\n"
        f"  claim_ref: refs/heads/aid-claims/{work_item_id}\n"
        "  claim_commit: SELF\n"
        "  claim_commit_derivation: ref_object_sha\n"
    )


def publish_file_ref(repo: Path, ref: str, path: str, text: str, message: str) -> str:
    """Create a commit that carries one file and point refs/heads/<ref> at it.

    The commit is based on the current tip of the same ref when it exists
    (locally or as a remote-tracking ref), otherwise on HEAD, so repeated
    publishes stay fast-forward.
    """
    parent = None
    for candidate in (f"refs/heads/{ref}", f"refs/remotes/origin/{ref}"):
        probe = subprocess.run(
            ["git", "rev-parse", "--verify", "-q", f"{candidate}^{{commit}}"],
            cwd=str(repo),
            capture_output=True,
            text=True,
        )
        if probe.returncode == 0:
            parent = probe.stdout.strip()
            break
    if parent is None:
        parent = git(repo, "rev-parse", "HEAD")
    blob = subprocess.run(
        ["git", "hash-object", "-w", "--stdin"],
        cwd=str(repo),
        input=text,
        capture_output=True,
        text=True,
    ).stdout.strip()
    index = os.path.join(str(repo), ".git", "tmp-index")
    env = dict(os.environ, GIT_INDEX_FILE=index)
    subprocess.run(["git", "read-tree", parent], cwd=str(repo), env=env, check=True)
    subprocess.run(
        ["git", "update-index", "--add", "--cacheinfo", f"100644,{blob},{path}"],
        cwd=str(repo),
        env=env,
        check=True,
    )
    tree = subprocess.run(
        ["git", "write-tree"], cwd=str(repo), env=env, capture_output=True, text=True
    ).stdout.strip()
    os.remove(index)
    commit = subprocess.run(
        ["git", "commit-tree", tree, "-p", parent, "-m", message],
        cwd=str(repo),
        capture_output=True,
        text=True,
    ).stdout.strip()
    git(repo, "update-ref", f"refs/heads/{ref}", commit)
    return commit


def publish_ledger(repo: Path, text: str) -> str:
    return publish_file_ref(repo, REF, REGISTRY, text, "ledger")


def publish_a_claim(repo: Path, work_item_id: str, status: str = "CLAIMED", pr=42) -> str:
    return publish_file_ref(
        repo,
        f"aid-claims/{work_item_id}",
        f"scripts/ci/aid-claims/records/{work_item_id}.yaml",
        a_record(work_item_id, status=status, pr=pr),
        f"claim {work_item_id}",
    )


def invoke(repo: Path, base: str, head: str, *extra):
    return run(repo, CHECKER, "--base", base, "--head", head, *extra)


class AuthoritativeLedgerTests(unittest.TestCase):
    def build(self, *, a_claims=(), rows=(), schema_version=2, ledger_file=True):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = init_repo(Path(self.temp.name))
        self.base = git(self.repo, "rev-parse", "HEAD")
        for work_item_id, status, pr in a_claims:
            publish_a_claim(self.repo, work_item_id, status=status, pr=pr)
        if ledger_file:
            publish_ledger(self.repo, ledger(list(rows), schema_version))
        self.head = commit_file(
            self.repo,
            f"{ROOT}/{AID}/manifest.yaml",
            MANIFEST.format(id=AID),
            "item",
        )
        return self.repo

    def authoritative(self, repo, *extra):
        return invoke(repo, self.base, self.head, "--registry-ref", REF, "--remote", ".", *extra)

    def test_unallocated_id_is_a_violation(self):
        repo = self.build()
        result = self.authoritative(repo)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(f"WORK_ITEM_ID_UNALLOCATED {AID}", result.stdout)

    def test_ledger_only_id_is_reserved_and_never_allocates(self):
        repo = self.build(rows=[claim(AID, "CLAIMED", 41)])
        result = self.authoritative(repo, "--pull-request", "41", "--repository", REPOSITORY)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(f"WORK_ITEM_ID_ALREADY_RESERVED {AID}", result.stdout)

    def test_claim_ref_without_projection_is_incomplete_projection(self):
        repo = self.build(a_claims=[(AID, "CLAIMED", 42)])
        result = self.authoritative(repo, "--pull-request", "42", "--repository", REPOSITORY)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(f"WORK_ITEM_PROJECTION_INCOMPLETE {AID}", result.stdout)

    def test_consistent_allocation_by_this_pull_request_passes(self):
        repo = self.build(a_claims=[(AID, "CLAIMED", 42)])
        a_sha = git(repo, "rev-parse", f"refs/heads/aid-claims/{AID}")
        publish_ledger(repo, ledger([projection(AID, a_sha)]))
        result = self.authoritative(repo, "--pull-request", "42", "--repository", REPOSITORY)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS", result.stdout)
        self.assertIn("claim_refs=1", result.stdout)

    def test_consistent_allocation_by_another_pull_request_blocks(self):
        repo = self.build(a_claims=[(AID, "CLAIMED", 41)])
        a_sha = git(repo, "rev-parse", f"refs/heads/aid-claims/{AID}")
        publish_ledger(repo, ledger([projection(AID, a_sha, pr=41)]))
        result = self.authoritative(repo, "--pull-request", "42", "--repository", REPOSITORY)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(f"AID_ALREADY_CLAIMED {AID}", result.stdout)

    def test_merged_claim_is_never_exempted(self):
        repo = self.build(a_claims=[(AID, "MERGED", 42)])
        a_sha = git(repo, "rev-parse", f"refs/heads/aid-claims/{AID}")
        publish_ledger(repo, ledger([projection(AID, a_sha, status="MERGED")]))
        result = self.authoritative(repo, "--pull-request", "42", "--repository", REPOSITORY)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("AID_ALREADY_CLAIMED", result.stdout)

    def test_projection_sha_mismatch_is_a_violation(self):
        repo = self.build(a_claims=[(AID, "CLAIMED", 42)])
        publish_ledger(repo, ledger([projection(AID, "0" * 40)]))
        result = self.authoritative(repo, "--pull-request", "42", "--repository", REPOSITORY)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("A_B_PROJECTION_MISMATCH", result.stdout)

    def test_historical_ledger_row_is_reserved_not_a_projection(self):
        repo = self.build(a_claims=[(AID, "CLAIMED", 42)])
        publish_ledger(
            repo,
            ledger(
                [
                    claim(
                        AID,
                        "CLAIMED",
                        42,
                        reservation={
                            "method": "git-ref",
                            "ref": "refs/heads/work-item-claims",
                            "ref_commit_sha": None,
                        },
                    )
                ]
            ),
        )
        result = self.authoritative(repo, "--pull-request", "42", "--repository", REPOSITORY)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f"NOTE: HISTORICAL_RESERVED {AID}", result.stdout)
        self.assertIn("historical_reserved=1", result.stdout)

    def test_historical_ledger_row_of_another_pull_request_blocks(self):
        repo = self.build(a_claims=[(AID, "CLAIMED", 42)])
        publish_ledger(
            repo,
            ledger(
                [
                    claim(
                        AID,
                        "CLAIMED",
                        41,
                        reservation={
                            "method": "git-ref",
                            "ref": "refs/heads/work-item-claims",
                            "ref_commit_sha": None,
                        },
                    )
                ]
            ),
        )
        result = self.authoritative(repo, "--pull-request", "42", "--repository", REPOSITORY)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(f"AID_ALREADY_CLAIMED {AID}", result.stdout)

    # Regression: a push event has pull_request=None, so is_own_claim() cannot
    # exempt a historical B row. In authoritative mode the A/B/D verdict is the
    # only decider; the legacy blocking loop must not run a second time.
    def test_authoritative_mode_does_not_double_block_historical_ledger_row(self):
        repo = self.build(a_claims=[(AID, "CLAIMED", 41)], rows=[historical(AID, 41)])
        result = self.authoritative(repo)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f"HISTORICAL_RESERVED {AID}", result.stdout)
        self.assertNotIn("already CLAIMED in the claim ledger", result.stdout)
        self.assertIn("WORK-ITEM UNIQUENESS: PASS", result.stdout)

    # Same data without --registry-ref: the base-tree ledger is the only claim
    # source, so the original blocking behavior is unchanged.
    def test_legacy_mode_still_blocks_historical_ledger_row(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        repo = init_repo(Path(temp.name))
        base = commit_file(
            repo, REGISTRY, ledger([historical(AID, 41)], schema_version=1), "ledger"
        )
        head = commit_file(
            repo, f"{ROOT}/{AID}/manifest.yaml", MANIFEST.format(id=AID), "item"
        )
        result = invoke(repo, base, head)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("already CLAIMED in the claim ledger", result.stdout)
        self.assertIn("WORK-ITEM UNIQUENESS: VIOLATION", result.stdout)

    def test_authoritative_mode_still_rejects_historical_claim_owned_by_other_pr(self):
        repo = self.build(a_claims=[(AID, "CLAIMED", 41)], rows=[historical(AID, 41)])
        result = self.authoritative(repo, "--pull-request", "42", "--repository", REPOSITORY)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(f"AID_ALREADY_CLAIMED {AID}", result.stdout)

    def test_authoritative_mode_still_rejects_a_b_projection_mismatch(self):
        repo = self.build(a_claims=[(AID, "CLAIMED", 42)])
        publish_ledger(repo, ledger([projection(AID, "0" * 40)]))
        result = self.authoritative(repo, "--pull-request", "42", "--repository", REPOSITORY)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("A_B_PROJECTION_MISMATCH", result.stdout)

    def test_authoritative_mode_fails_closed_when_claim_ref_enumeration_fails(self):
        repo = self.build()
        output = io.StringIO()
        with contextlib.chdir(repo), mock.patch.object(
            CHECKER_MODULE,
            "list_aid_claim_refs",
            side_effect=CHECKER_MODULE.SourceUnavailable(
                "A_REF_ENUMERATION_FAILED: mocked git ls-remote failure"
            ),
        ), contextlib.redirect_stdout(output):
            rc = CHECKER_MODULE.check(
                self.base, self.head, registry_ref=REF, remote="."
            )
        self.assertEqual(rc, 3, output.getvalue())
        self.assertIn("INCOMPLETE", output.getvalue())
        self.assertNotIn("WORK-ITEM UNIQUENESS: PASS", output.getvalue())

    def test_unreachable_remote_is_exit_3(self):
        repo = self.build()
        result = invoke(
            repo,
            self.base,
            self.head,
            "--registry-ref",
            REF,
            "--remote",
            "does-not-exist",
        )
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertIn("ERROR: A_REF_ENUMERATION_FAILED", result.stdout)

    def test_missing_authoritative_ref_is_incomplete(self):
        repo = self.build(ledger_file=False)
        result = self.authoritative(repo)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("cannot be resolved", result.stdout)

    def test_missing_registry_file_is_incomplete(self):
        repo = self.build()
        publish_ledger(repo, "schema_version: 2\n")
        result = self.authoritative(repo)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("declares no claims list", result.stdout)

    def test_duplicate_current_claims_are_a_violation(self):
        repo = self.build(
            rows=[claim(AID, "CLAIMED", 41), claim(AID, "CLAIMED", 42)]
        )
        result = self.authoritative(repo)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("DUPLICATE_CURRENT_CLAIM", result.stdout)

    def test_unknown_schema_version_is_incomplete(self):
        repo = self.build(rows=[claim(AID, "CLAIMED", 42)], schema_version=9)
        result = self.authoritative(repo)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("unsupported", result.stdout)

    def test_claim_missing_required_field_is_incomplete(self):
        broken = claim(AID, "CLAIMED", 42)
        broken.pop("owner_work_item")
        repo = self.build(rows=[broken])
        result = self.authoritative(repo)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("owner_work_item", result.stdout)

    def test_candidate_cannot_supply_the_ledger(self):
        repo = self.build(ledger_file=False)
        head = commit_file(repo, REGISTRY, ledger([]), "candidate ledger")
        result = invoke(repo, self.base, head)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("in-tree ledger bootstrap is retired", result.stdout)
        self.assertIn("origin/work-item-claims", result.stdout)

    def test_authoritative_mode_rejects_candidate_in_tree_ledger_bootstrap(self):
        repo = self.build(a_claims=[(AID, "CLAIMED", 42)])
        a_sha = git(repo, "rev-parse", f"refs/heads/aid-claims/{AID}")
        publish_ledger(repo, ledger([projection(AID, a_sha)]))
        self.head = commit_file(repo, REGISTRY, ledger([]), "candidate in-tree ledger")
        result = self.authoritative(
            repo, "--pull-request", "42", "--repository", REPOSITORY
        )
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("in-tree ledger bootstrap is retired", result.stdout)
        self.assertIn("origin/work-item-claims", result.stdout)


FAKE_A = """\
import json, os, sys
marker = os.environ.get("FAKE_A_MARKER")
if marker:
    open(marker, "w").write(" ".join(sys.argv))
print(json.dumps({{
    "result": os.environ["FAKE_A_RESULT"],
    "work_item_id": os.environ.get("FAKE_A_ID", "{aid}"),
    "claim_ref": "refs/heads/aid-claims/" + os.environ.get("FAKE_A_ID", "{aid}"),
    "claim_commit": os.environ.get("FAKE_A_COMMIT", ""),
    "create_status": 201,
}}))
sys.exit(int(os.environ["FAKE_A_EXIT"]))
""".format(aid=AID)


class ClaimWriterTests(unittest.TestCase):
    """The writer is a saga: A allocates, B is projected, A is never rolled back."""

    def setup_remote(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        remote = root / "remote.git"
        subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
        seed = init_repo(root)
        seed.rename(root / "seed")
        seed = root / "seed"
        git(seed, "remote", "add", "origin", str(remote))
        git(seed, "push", "-q", "origin", "main")
        publish_ledger(seed, ledger([]))
        git(seed, "push", "-q", "origin", f"refs/heads/{REF}")
        clone = root / "work"
        subprocess.run(
            ["git", "clone", "-q", "-b", "main", str(remote), str(clone)], check=True
        )
        git(clone, "config", "user.email", "t@example.com")
        git(clone, "config", "user.name", "t")
        fake = root / "fake_a.py"
        fake.write_text(FAKE_A, encoding="utf-8")
        self.root = root
        self.remote = remote
        self.clone = clone
        self.fake = fake
        return clone

    def write_claim(self, clone, *, result, exit_code, commit=None, extra=()):
        env = dict(
            os.environ,
            AID_CLAIM_TOOL=str(self.fake),
            FAKE_A_RESULT=result,
            FAKE_A_EXIT=str(exit_code),
            FAKE_A_COMMIT=commit if commit is not None else git(clone, "rev-parse", "HEAD"),
        )
        return run(
            clone,
            CLAIM,
            "--id",
            AID,
            "--repository",
            REPOSITORY,
            "--pull-request",
            "42",
            *extra,
            env=env,
        )

    def ledger_rows(self):
        data = yaml.safe_load(git(self.clone, "show", f"origin/{REF}:{REGISTRY}"))
        return [c for c in data["claims"] if c["work_item_id"] == AID]

    def test_a_claimed_projects_into_the_ledger(self):
        clone = self.setup_remote()
        commit = git(clone, "rev-parse", "HEAD")
        result = self.write_claim(clone, result="CLAIMED", exit_code=0, commit=commit)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("A authority; B projection updated", result.stdout)
        self.assertIn("OUTCOME: SUCCESS", result.stdout)
        git(clone, "fetch", "-q", "origin", f"refs/heads/{REF}")
        rows = self.ledger_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["reservation"]["ref"], f"refs/heads/aid-claims/{AID}")
        self.assertEqual(rows[0]["reservation"]["ref_commit_sha"], commit)

    def test_a_refusal_writes_no_projection(self):
        clone = self.setup_remote()
        result = self.write_claim(clone, result="ALREADY_CLAIMED", exit_code=3)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("CLAIM REFUSED", result.stdout)
        self.assertEqual(self.ledger_rows(), [])

    def test_id_in_base_tree_writes_no_projection(self):
        clone = self.setup_remote()
        result = self.write_claim(clone, result="ID_ALREADY_PRESENT_IN_BASE_TREE", exit_code=4)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(self.ledger_rows(), [])

    def test_a_error_is_incomplete(self):
        clone = self.setup_remote()
        result = self.write_claim(clone, result="ERROR", exit_code=2)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("CLAIM INCOMPLETE", result.stdout)
        self.assertIn("OUTCOME: PENDING", result.stdout)

    def test_a_unknown_result_emits_outcome_pending(self):
        clone = self.setup_remote()
        result = self.write_claim(clone, result="UNEXPECTED_STATE", exit_code=0)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("CLAIM INCOMPLETE", result.stdout)
        self.assertIn("OUTCOME: PENDING", result.stdout)

    def test_projection_failure_keeps_the_a_claim(self):
        clone = self.setup_remote()
        git(clone, "remote", "set-url", "origin", str(self.root / "missing.git"))
        result = self.write_claim(clone, result="CLAIMED", exit_code=0)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("A CLAIMED", result.stdout)
        self.assertIn("ERROR: B_PROJECTION_PENDING", result.stdout)
        self.assertIn("OUTCOME: PENDING", result.stdout)

    def test_projection_is_idempotent(self):
        clone = self.setup_remote()
        commit = git(clone, "rev-parse", "HEAD")
        publish_ledger(clone, ledger([projection(AID, commit)]))
        git(clone, "push", "-q", "origin", f"refs/heads/{REF}")
        result = self.write_claim(clone, result="CLAIMED", exit_code=0, commit=commit)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        git(clone, "fetch", "-q", "origin", f"refs/heads/{REF}")
        self.assertEqual(len(self.ledger_rows()), 1)

    def test_conflicting_projection_is_not_overwritten(self):
        clone = self.setup_remote()
        publish_ledger(clone, ledger([projection(AID, "0" * 40)]))
        git(clone, "push", "-q", "origin", f"refs/heads/{REF}")
        result = self.write_claim(clone, result="CLAIMED", exit_code=0)
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertIn("B PROJECTION CONFLICT", result.stdout)
        self.assertIn("ERROR: B_PROJECTION_CONFLICT", result.stdout)
        self.assertIn("OUTCOME: CONFLICT", result.stdout)
        self.assertNotIn("B_PROJECTION_PENDING", result.stdout)
        git(clone, "fetch", "-q", "origin", f"refs/heads/{REF}")
        rows = self.ledger_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["reservation"]["ref_commit_sha"], "0" * 40)

    def test_non_canonical_ref_is_configuration(self):
        clone = self.setup_remote()
        result = self.write_claim(
            clone,
            result="CLAIMED",
            exit_code=0,
            extra=("--ref", "refs/heads/other-ledger"),
        )
        self.assertEqual(result.returncode, 4, result.stdout + result.stderr)
        self.assertIn("CLAIM CONFIGURATION", result.stdout)

    def test_unbound_claim_is_configuration_and_never_calls_a(self):
        """Regression: no binding target means no record, and A is never asked."""
        clone = self.setup_remote()
        marker = self.root / "a_invoked"
        env = dict(
            os.environ,
            AID_CLAIM_TOOL=str(self.fake),
            FAKE_A_MARKER=str(marker),
        )
        result = run(clone, CLAIM, "--id", AID, "--repository", REPOSITORY, env=env)
        self.assertEqual(result.returncode, 4, result.stdout + result.stderr)
        self.assertIn("immutable", result.stdout)
        self.assertFalse(marker.exists())
        self.assertEqual(self.ledger_rows(), [])

    def test_issue_only_claim_forwards_the_issue(self):
        clone = self.setup_remote()
        marker = self.root / "a_argv"
        env = dict(
            os.environ,
            AID_CLAIM_TOOL=str(self.fake),
            FAKE_A_MARKER=str(marker),
            FAKE_A_RESULT="CLAIMED",
            FAKE_A_EXIT="0",
            FAKE_A_COMMIT=git(clone, "rev-parse", "HEAD"),
        )
        result = run(
            clone,
            CLAIM,
            "--id",
            AID,
            "--repository",
            REPOSITORY,
            "--issue",
            "1801",
            env=env,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("--issue 1801", marker.read_text(encoding="utf-8"))


class RepairProjectionTests(unittest.TestCase):
    """Regression tests for --repair-projection against a real bare git remote."""

    def setup_remote(self, *, ledger_rows: list[dict] | None = None, pr: int | None = 42):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        remote = root / "remote.git"
        subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)

        seed = init_repo(root)
        seed.rename(root / "seed")
        seed = root / "seed"
        git(seed, "remote", "add", "origin", str(remote))
        git(seed, "push", "-q", "origin", "main")

        a_sha = publish_a_claim(seed, AID, status="CLAIMED", pr=pr)
        git(seed, "push", "-q", "origin", f"refs/heads/aid-claims/{AID}")

        publish_ledger(seed, ledger(ledger_rows if ledger_rows is not None else []))
        git(seed, "push", "-q", "origin", f"refs/heads/{REF}")

        clone = root / "work"
        subprocess.run(
            ["git", "clone", "-q", "-b", "main", str(remote), str(clone)], check=True
        )
        git(clone, "config", "user.email", "t@example.com")
        git(clone, "config", "user.name", "t")

        fake = root / "fake_a.py"
        fake.write_text(FAKE_A, encoding="utf-8")
        marker = root / "a_invoked"
        self.root = root
        self.remote = remote
        self.clone = clone
        self.fake = fake
        self.marker = marker
        self.a_sha = a_sha
        return clone

    def run_repair(self, *extra):
        env = dict(
            os.environ,
            AID_CLAIM_TOOL=str(self.fake),
            FAKE_A_MARKER=str(self.marker),
            FAKE_A_RESULT="CLAIMED",
            FAKE_A_EXIT="0",
        )
        return run(
            self.clone,
            CLAIM,
            "--id",
            AID,
            "--repository",
            REPOSITORY,
            "--repair-projection",
            *extra,
            env=env,
        )

    def remote_ref_sha(self, ref: str) -> str:
        return git(self.remote, "rev-parse", "--verify", f"{ref}^{{commit}}")

    def remote_ledger_rows(self) -> list[dict]:
        data = yaml.safe_load(git(self.remote, "show", f"refs/heads/{REF}:{REGISTRY}"))
        return [c for c in data["claims"] if c.get("work_item_id") == AID]

    def test_repair_projection_recovers_missing_b_from_existing_a_and_passes_dual_authority(
        self,
    ):
        """Interrupted registration: A exists, B is missing; repair projects B without touching A."""
        clone = self.setup_remote(ledger_rows=[], pr=42)
        a_before = self.remote_ref_sha(f"refs/heads/aid-claims/{AID}")
        self.assertEqual(self.remote_ledger_rows(), [])

        result = self.run_repair()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("existing A authority; B projection updated", result.stdout)
        self.assertIn("OUTCOME: SUCCESS", result.stdout)
        self.assertFalse(self.marker.exists(), "repair must never invoke the A allocator")
        self.assertEqual(
            self.remote_ref_sha(f"refs/heads/aid-claims/{AID}"),
            a_before,
            "A claim ref must remain immutable",
        )

        rows = self.remote_ledger_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["reservation"]["ref"], f"refs/heads/aid-claims/{AID}")
        self.assertEqual(rows[0]["reservation"]["ref_commit_sha"], a_before)
        self.assertEqual(rows[0]["pull_request"], 42)

        # Verify dual-authority uniqueness gate passes after recovery.
        git(clone, "fetch", "-q", "origin", f"+refs/heads/{REF}:refs/heads/{REF}")
        base = git(clone, "rev-parse", "HEAD")
        head = commit_file(
            clone,
            f"{ROOT}/{AID}/manifest.yaml",
            MANIFEST.format(id=AID),
            f"add {AID}",
        )
        check = invoke(
            clone,
            base,
            head,
            "--registry-ref",
            f"refs/heads/{REF}",
            "--remote",
            "origin",
            "--repository",
            REPOSITORY,
            "--pull-request",
            "42",
        )
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)

    def test_repair_projection_is_idempotent_across_repeated_runs(self):
        """Repeated --repair-projection calls succeed without adding duplicate rows or commits."""
        self.setup_remote(ledger_rows=[], pr=42)
        a_before = self.remote_ref_sha(f"refs/heads/aid-claims/{AID}")

        first = self.run_repair()
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        self.assertIn("OUTCOME: SUCCESS", first.stdout)
        ledger_after_first = self.remote_ref_sha(f"refs/heads/{REF}")

        second = self.run_repair()
        self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
        self.assertIn("OUTCOME: SUCCESS", second.stdout)
        self.assertEqual(self.remote_ref_sha(f"refs/heads/{REF}"), ledger_after_first)
        self.assertEqual(self.remote_ref_sha(f"refs/heads/aid-claims/{AID}"), a_before)
        self.assertEqual(len(self.remote_ledger_rows()), 1)
        self.assertFalse(self.marker.exists())

    def test_repair_projection_conflict_sha_mismatch_fails_closed_with_conflict(self):
        """Conflicting B projection SHA fails closed with CONFLICT (exit 3), never PENDING."""
        self.setup_remote(ledger_rows=[projection(AID, "0" * 40, pr=42)], pr=42)
        a_before = self.remote_ref_sha(f"refs/heads/aid-claims/{AID}")
        ledger_before = self.remote_ref_sha(f"refs/heads/{REF}")

        result = self.run_repair()
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertIn("B PROJECTION CONFLICT", result.stdout)
        self.assertIn("ERROR: B_PROJECTION_CONFLICT", result.stdout)
        self.assertIn("OUTCOME: CONFLICT", result.stdout)
        self.assertNotIn("B_PROJECTION_PENDING", result.stdout)
        self.assertEqual(self.remote_ref_sha(f"refs/heads/{REF}"), ledger_before)
        self.assertEqual(self.remote_ref_sha(f"refs/heads/aid-claims/{AID}"), a_before)
        rows = self.remote_ledger_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["reservation"]["ref_commit_sha"], "0" * 40)
        self.assertFalse(self.marker.exists())

    def test_repair_projection_conflict_duplicate_b_rows_fails_closed_with_conflict(self):
        """Duplicate B rows for the same work-item id fail closed with CONFLICT (exit 3)."""
        self.setup_remote(
            ledger_rows=[
                projection(AID, "1" * 40, pr=42),
                projection(AID, "2" * 40, pr=42),
            ],
            pr=42,
        )
        result = self.run_repair()
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertIn("ERROR: B_PROJECTION_CONFLICT", result.stdout)
        self.assertIn("OUTCOME: CONFLICT", result.stdout)
        self.assertNotIn("B_PROJECTION_PENDING", result.stdout)
        self.assertEqual(len(self.remote_ledger_rows()), 2)

    def test_repair_projection_conflict_pr_mismatch_fails_closed_with_conflict(self):
        """Mismatched --pull-request against A ownership fails closed with CONFLICT (exit 3)."""
        self.setup_remote(ledger_rows=[], pr=42)
        result = self.run_repair("--pull-request", "99")
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertIn("ERROR: B_PROJECTION_CONFLICT", result.stdout)
        self.assertIn("OUTCOME: CONFLICT", result.stdout)
        self.assertNotIn("B_PROJECTION_PENDING", result.stdout)
        self.assertEqual(self.remote_ledger_rows(), [])

    def test_repair_projection_transient_push_failure_exhausted_reports_pending(self):
        """Exhausted transient push failures on B report PENDING (exit 2), never CONFLICT."""
        self.setup_remote(ledger_rows=[], pr=42)
        a_before = self.remote_ref_sha(f"refs/heads/aid-claims/{AID}")
        ledger_before = self.remote_ref_sha(f"refs/heads/{REF}")

        hook = self.remote / "hooks" / "pre-receive"
        hook.write_text(
            "#!/bin/sh\n"
            "echo 'simulated transient non-fast-forward rejection' >&2\n"
            "exit 1\n",
            encoding="utf-8",
        )
        hook.chmod(0o755)

        result = self.run_repair()
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("B PROJECTION INCOMPLETE", result.stdout)
        self.assertIn("ERROR: B_PROJECTION_PENDING", result.stdout)
        self.assertIn("OUTCOME: PENDING", result.stdout)
        self.assertNotIn("B_PROJECTION_CONFLICT", result.stdout)
        self.assertEqual(self.remote_ref_sha(f"refs/heads/{REF}"), ledger_before)
        self.assertEqual(self.remote_ref_sha(f"refs/heads/aid-claims/{AID}"), a_before)
        self.assertEqual(self.remote_ledger_rows(), [])
        self.assertFalse(self.marker.exists())

    def test_repair_projection_already_complete_claim_is_idempotent_noop(self):
        """An already-complete A+B registration returns SUCCESS with zero mutations."""
        self.setup_remote(ledger_rows=[], pr=42)
        a_sha = self.remote_ref_sha(f"refs/heads/aid-claims/{AID}")
        # Seed matching B projection directly before invoking --repair-projection.
        publish_ledger(self.clone, ledger([projection(AID, a_sha, pr=42)]))
        git(self.clone, "push", "-q", "origin", f"refs/heads/{REF}")
        ledger_before = self.remote_ref_sha(f"refs/heads/{REF}")

        result = self.run_repair()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("OUTCOME: SUCCESS", result.stdout)
        self.assertEqual(self.remote_ref_sha(f"refs/heads/{REF}"), ledger_before)
        self.assertEqual(self.remote_ref_sha(f"refs/heads/aid-claims/{AID}"), a_sha)
        self.assertEqual(len(self.remote_ledger_rows()), 1)
        self.assertFalse(self.marker.exists())


    def test_repair_projection_conflict_matching_sha_but_mismatched_b_pr_fails_closed(self):
        """Matching A ref/SHA with conflicting B pull_request ownership fails closed with CONFLICT."""
        self.setup_remote(ledger_rows=[], pr=42)
        a_sha = self.remote_ref_sha(f"refs/heads/aid-claims/{AID}")
        # Seed a B projection row with the exact same A ref/SHA, but owned by a different PR (99 vs 42).
        publish_ledger(self.clone, ledger([projection(AID, a_sha, pr=99)]))
        git(self.clone, "push", "-q", "origin", f"refs/heads/{REF}")
        ledger_before = self.remote_ref_sha(f"refs/heads/{REF}")

        result = self.run_repair()
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertIn("B PROJECTION CONFLICT", result.stdout)
        self.assertIn("ERROR: B_PROJECTION_CONFLICT", result.stdout)
        self.assertIn("OUTCOME: CONFLICT", result.stdout)
        self.assertIn("pull_request=99", result.stdout)
        self.assertNotIn("OUTCOME: SUCCESS", result.stdout)
        self.assertEqual(self.remote_ref_sha(f"refs/heads/{REF}"), ledger_before)
        rows = self.remote_ledger_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["pull_request"], 99)
        self.assertFalse(self.marker.exists())


    def test_repair_projection_conflict_protected_b_fields_fail_closed(self):
        """Mismatched protected B fields (reservation.ref, repository, owner_work_item, status) fail closed with CONFLICT."""
        cases = (
            ("reservation.ref", lambda row: row["reservation"].__setitem__("ref", "refs/heads/aid-claims/AID-2027-9999")),
            ("repository", lambda row: row.__setitem__("repository", "oahcom/OtherRepo")),
            ("owner_work_item", lambda row: row.__setitem__("owner_work_item", "WI-OTHER-999")),
            ("status", lambda row: row.__setitem__("status", "RELEASED")),
        )
        for field_name, mutate in cases:
            with self.subTest(field=field_name):
                self.setup_remote(ledger_rows=[], pr=42)
                a_sha = self.remote_ref_sha(f"refs/heads/aid-claims/{AID}")
                row = projection(AID, a_sha, pr=42)
                mutate(row)
                expected_row = copy.deepcopy(row)
                publish_ledger(self.clone, ledger([row]))
                git(self.clone, "push", "-q", "origin", f"refs/heads/{REF}")
                a_before = self.remote_ref_sha(f"refs/heads/aid-claims/{AID}")
                ledger_before = self.remote_ref_sha(f"refs/heads/{REF}")

                result = self.run_repair()
                self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
                self.assertIn("ERROR: B_PROJECTION_CONFLICT", result.stdout)
                self.assertIn("OUTCOME: CONFLICT", result.stdout)
                self.assertNotIn("B_PROJECTION_PENDING", result.stdout)
                self.assertNotIn("OUTCOME: SUCCESS", result.stdout)
                self.assertEqual(self.remote_ref_sha(f"refs/heads/aid-claims/{AID}"), a_before)
                self.assertEqual(self.remote_ref_sha(f"refs/heads/{REF}"), ledger_before)
                rows = self.remote_ledger_rows()
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0], expected_row)
                self.assertFalse(self.marker.exists())

    def test_repair_projection_conflict_issue_mismatch_fails_closed_with_conflict(self):
        """Mismatched --issue against A ownership fails closed with CONFLICT (exit 3)."""
        self.setup_remote(ledger_rows=[], pr=42)
        result = self.run_repair("--issue", "999")
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertIn("ERROR: B_PROJECTION_CONFLICT", result.stdout)
        self.assertIn("OUTCOME: CONFLICT", result.stdout)
        self.assertNotIn("B_PROJECTION_PENDING", result.stdout)
        self.assertEqual(self.remote_ledger_rows(), [])

    def test_repair_projection_missing_a_ref_emits_pending_outcome(self):
        """Unverifiable/missing A claim emits explicit OUTCOME: PENDING with exit 2."""
        self.setup_remote(ledger_rows=[], pr=42)
        git(self.clone, "remote", "set-url", "origin", str(self.root / "missing.git"))
        result = self.run_repair()
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("CLAIM INCOMPLETE", result.stdout)
        self.assertIn("OUTCOME: PENDING", result.stdout)
        self.assertNotIn("OUTCOME: CONFLICT", result.stdout)

    def test_repair_projection_mismatched_repository_fails_closed(self):
        """Explicit --repository that mismatches origin remote identity fails closed (exit 4)."""
        cases = (
            "https://github.com/oahcom/AiMemoryBrainArchitecture.git",
            "git@github.com:oahcom/AiMemoryBrainArchitecture.git",
        )
        for remote_url in cases:
            with self.subTest(remote_url=remote_url):
                self.setup_remote(ledger_rows=[], pr=42)
                ledger_before = self.remote_ref_sha(f"refs/heads/{REF}")
                git(self.clone, "remote", "set-url", "origin", remote_url)
                result = run(
                    self.clone,
                    CLAIM,
                    "--id",
                    AID,
                    "--repository",
                    "oahcom/OtherRepo",
                    "--repair-projection",
                    env=dict(os.environ, AID_CLAIM_TOOL=str(self.fake), FAKE_A_MARKER=str(self.marker)),
                )
                self.assertEqual(result.returncode, 4, result.stdout + result.stderr)
                self.assertIn("CLAIM CONFIGURATION", result.stdout)
                self.assertNotIn("OUTCOME: SUCCESS", result.stdout)
                self.assertEqual(self.remote_ref_sha(f"refs/heads/{REF}"), ledger_before)
                self.assertEqual(self.remote_ledger_rows(), [])
                self.assertFalse(self.marker.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
