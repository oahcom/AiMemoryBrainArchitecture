#!/usr/bin/env python3
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import contextlib
import io
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

CI = Path(__file__).resolve().parent
sys.path.insert(0, str(CI))
import claim_work_item as writer  # noqa: E402

REPOSITORY = "oahcom/AiMemoryBrainArchitecture"
AID = "AID-2026-441"
A_REF = f"refs/heads/aid-claims/{AID}"
B_REF = "refs/heads/work-item-claims"
REGISTRY = writer.REGISTRY


def git(cwd, *args, check=True):
    result = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
    )
    if check and result.returncode:
        raise AssertionError(
            f"git {' '.join(args)} failed: {result.stderr}"
        )
    return result


def init_repo(root: Path):
    repo = root / "seed"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test")
    (repo / "seed.txt").write_text("seed\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "seed")
    return repo


def make_a_record(work_item_id=AID, *, status="CLAIMED", pr=None, legacy=False):
    return yaml.safe_dump(
        {
            "schema_version": 1,
            "work_item_id": work_item_id,
            "status": status,
            "claim": {
                "principal": "oahcom",
                "actor": "oahcom",
                "issue_number": 1702,
                "pull_request_number": pr,
                "source_branch": "fix/work-item-uniqueness-claim-identity-20261130",
                "created_at": "2026-11-30T07:58:53Z",
                "expires_at": "2026-12-14T07:58:53Z",
                "nonce": "a0f649a926ddb2335e9b01f3bf5f633f",
            },
            "target": {
                "manifest_path": (
                    f"14-ai-development/work-items/{work_item_id}/manifest.yaml"
                )
            },
            "provenance": (
                {
                    "kind": "live_claim",
                    "claim_commit": "SELF",
                    "claim_commit_derivation": "ref_object_sha",
                }
                if legacy
                else {
                    "kind": "live_claim",
                    "claim_ref": f"refs/heads/aid-claims/{work_item_id}",
                    "claim_commit": "SELF",
                    "claim_commit_derivation": "ref_object_sha",
                }
            ),
        },
        sort_keys=False,
    )


def commit_file(repo: Path, path: str, content: str, message: str):
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    git(repo, "add", path)
    git(repo, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD").stdout.strip()


def publish_ref_file(repo: Path, ref: str, path: str, content: str, message: str):
    parent_result = git(repo, "rev-parse", "--verify", ref, check=False)
    parent = parent_result.stdout.strip() if parent_result.returncode == 0 else (
        git(repo, "rev-parse", "HEAD").stdout.strip()
    )
    blob_result = subprocess.run(
        ["git", "hash-object", "-w", "--stdin"],
        cwd=str(repo),
        input=content.encode("utf-8"),
        capture_output=True,
        text=False,
    )
    if blob_result.returncode:
        raise AssertionError(blob_result.stderr.decode("utf-8", "replace"))
    blob_sha = blob_result.stdout.decode().strip()

    index = repo / ".git" / f"index-{os.getpid()}"
    env = dict(os.environ, GIT_INDEX_FILE=str(index))
    subprocess.run(
        ["git", "read-tree", parent],
        cwd=str(repo), env=env, check=True,
    )
    subprocess.run(
        ["git", "update-index", "--add", "--cacheinfo",
         f"100644,{blob_sha},{path}"],
        cwd=str(repo), env=env, check=True,
    )
    tree = subprocess.run(
        ["git", "write-tree"],
        cwd=str(repo), env=env, capture_output=True, text=True,
    ).stdout.strip()
    index.unlink(missing_ok=True)
    commit = subprocess.run(
        ["git", "commit-tree", tree, "-p", parent, "-m", message],
        cwd=str(repo), capture_output=True, text=True,
    ).stdout.strip()
    git(repo, "update-ref", ref, commit)
    return commit


def ledger_text(rows):
    return yaml.safe_dump(
        {"schema_version": 2, "claims": rows},
        sort_keys=False,
        allow_unicode=True,
    )


class ProjectionRepairTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.remote = root / "remote.git"
        subprocess.run(
            ["git", "init", "--bare", str(self.remote)],
            check=True, capture_output=True,
        )
        self.repo = init_repo(root)
        git(self.repo, "remote", "add", "origin", str(self.remote))
        git(self.repo, "push", "-q", "origin", "main")

        # Create an authoritative A ref containing the immutable record.
        self.a_sha = publish_ref_file(
            self.repo,
            A_REF,
            f"scripts/ci/aid-claims/records/{AID}.yaml",
            make_a_record(),
            "A claim",
        )
        git(self.repo, "push", "-q", "origin", A_REF)

        # Create an initially empty B ledger.
        publish_ref_file(
            self.repo,
            B_REF,
            REGISTRY,
            ledger_text([]),
            "empty B ledger",
        )
        git(self.repo, "push", "-q", "origin", B_REF)

        # Use a fresh clone so the writer must read the remote refs.
        clone = root / "work"
        subprocess.run(
            ["git", "clone", "-q", str(self.remote), str(clone)],
            check=True,
        )
        git(clone, "checkout", "-q", "main")
        git(clone, "config", "user.email", "test@example.com")
        git(clone, "config", "user.name", "Test")
        self.work = clone

        # The writer shells out with the process working directory, so the
        # test must run inside the clone whose origin is the fixture remote.
        self._previous_cwd = os.getcwd()
        os.chdir(self.work)
        self.addCleanup(os.chdir, self._previous_cwd)

    def args(self, **overrides):
        values = {
            "id": AID,
            "pull_request": 1780,
            "repository": REPOSITORY,
            "registry": REGISTRY,
            "ref": B_REF,
            "expires_days": 14,
            "source_branch": "fix/projection-repair",
            "note": None,
        }
        values.update(overrides)
        from argparse import Namespace
        return Namespace(**values)

    def fetch_b_rows(self):
        git(self.work, "fetch", "-q", "origin", f"+{B_REF}:{B_REF}")
        raw = git(
            self.work, "show", f"{B_REF}:{REGISTRY}"
        ).stdout
        return yaml.safe_load(raw)["claims"]

    def test_existing_a_is_read_and_projected_without_calling_allocator(self):
        args = self.args()
        with (
            patch.object(writer, "run_a_claim") as allocator,
        ):
            existing = writer.read_existing_a_claim(args)
            self.assertEqual(existing["claim_commit"], self.a_sha)
            writer.project_a_claim(args, existing)

        allocator.assert_not_called()
        self.assertEqual(
            git(self.work, "ls-remote", "origin", A_REF).stdout.split()[0],
            self.a_sha,
        )
        rows = [row for row in self.fetch_b_rows()
                if row["work_item_id"] == AID]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["pull_request"], None)
        self.assertEqual(rows[0]["reservation"]["ref"], A_REF)
        self.assertEqual(
            rows[0]["reservation"]["ref_commit_sha"], self.a_sha
        )

    def test_repair_is_idempotent(self):
        args = self.args()
        existing = writer.read_existing_a_claim(args)
        writer.project_a_claim(args, existing)
        writer.project_a_claim(args, existing)
        rows = [row for row in self.fetch_b_rows()
                if row["work_item_id"] == AID]
        self.assertEqual(len(rows), 1)

    def test_conflicting_b_row_is_not_overwritten(self):
        conflict = {
            "work_item_id": AID,
            "status": "CLAIMED",
            "repository": REPOSITORY,
            "pull_request": 1776,
            "owner_work_item": AID,
            "claimed_at": "2026-11-30T00:00:00Z",
            "updated_at": "2026-11-30T00:00:00Z",
            "reservation": {
                "method": "migration",
                "ref": A_REF,
                "ref_commit_sha": "0" * 40,
            },
        }
        publish_ref_file(
            self.repo, B_REF, REGISTRY, ledger_text([conflict]),
            "conflicting projection",
        )
        git(self.repo, "push", "-q", "origin", B_REF)

        args = self.args()
        existing = writer.read_existing_a_claim(args)
        with self.assertRaises(writer.Incomplete):
            writer.project_a_claim(args, existing)

        rows = [row for row in self.fetch_b_rows()
                if row["work_item_id"] == AID]
        self.assertEqual(len(rows), 1)
        self.assertEqual(
            rows[0]["reservation"]["ref_commit_sha"], "0" * 40
        )

    def test_duplicate_b_rows_are_not_cleaned_automatically(self):
        row = {
            "work_item_id": AID,
            "status": "CLAIMED",
            "repository": REPOSITORY,
            "pull_request": None,
            "owner_work_item": AID,
            "claimed_at": "2026-11-30T00:00:00Z",
            "updated_at": "2026-11-30T00:00:00Z",
            "reservation": {
                "method": "migration",
                "ref": A_REF,
                "ref_commit_sha": self.a_sha,
            },
        }
        publish_ref_file(
            self.repo, B_REF, REGISTRY, ledger_text([row, row]),
            "duplicate projection",
        )
        git(self.repo, "push", "-q", "origin", B_REF)

        args = self.args()
        existing = writer.read_existing_a_claim(args)
        with self.assertRaises(writer.Incomplete):
            writer.project_a_claim(args, existing)

        rows = [row for row in self.fetch_b_rows()
                if row["work_item_id"] == AID]
        self.assertEqual(len(rows), 2)

    def test_invalid_a_record_is_rejected_before_projection(self):
        bad = make_a_record().replace(
            "work_item_id: AID-2026-441",
            "work_item_id: AID-2026-442",
        )
        publish_ref_file(
            self.repo,
            A_REF,
            f"scripts/ci/aid-claims/records/{AID}.yaml",
            bad,
            "invalid A record",
        )
        git(self.repo, "push", "-q", "origin", A_REF)

        with self.assertRaises(writer.Incomplete):
            writer.read_existing_a_claim(self.args())


class LegacyRecordAndMainBranchTests(unittest.TestCase):
    """Records written before claim_ref existed, and the main() decision path."""

    def _repo_with_record(self, record_text):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        remote = root / "remote.git"
        subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
        repo = init_repo(root)
        git(repo, "remote", "add", "origin", str(remote))
        git(repo, "push", "-q", "origin", "main")
        publish_ref_file(
            repo,
            A_REF,
            f"scripts/ci/aid-claims/records/{AID}.yaml",
            record_text,
            "A claim",
        )
        git(repo, "push", "-q", "origin", A_REF)
        publish_ref_file(repo, B_REF, REGISTRY, ledger_text([]), "empty B ledger")
        git(repo, "push", "-q", "origin", B_REF)
        clone = root / "work"
        subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True)
        git(clone, "checkout", "-q", "main")
        git(clone, "config", "user.email", "test@example.com")
        git(clone, "config", "user.name", "Test")
        previous = os.getcwd()
        os.chdir(clone)
        self.addCleanup(os.chdir, previous)
        return clone

    def test_legacy_record_without_claim_ref_is_projected(self):
        self._repo_with_record(make_a_record(legacy=True))
        from argparse import Namespace
        args = Namespace(
            id=AID, pull_request=454, repository=REPOSITORY,
            registry=REGISTRY, ref=B_REF, expires_days=14,
            source_branch="fix/projection-repair", note=None,
        )
        existing = writer.read_existing_a_claim(args)
        self.assertIsNotNone(existing)
        writer.project_a_claim(args, existing)
        git(os.getcwd(), "fetch", "-q", "origin", f"+{B_REF}:{B_REF}")
        rows = yaml.safe_load(
            subprocess.run(["git", "show", f"{B_REF}:{REGISTRY}"], capture_output=True, text=True, check=True).stdout
        )["claims"]
        self.assertEqual(len([r for r in rows if r["work_item_id"] == AID]), 1)

    def test_conflicting_claim_ref_is_still_rejected(self):
        record = make_a_record().replace(
            f"claim_ref: refs/heads/aid-claims/{AID}",
            "claim_ref: refs/heads/aid-claims/AID-2026-999",
        )
        self._repo_with_record(record)
        from argparse import Namespace
        args = Namespace(
            id=AID, pull_request=None, repository=REPOSITORY,
            registry=REGISTRY, ref=B_REF, expires_days=14,
            source_branch="fix/projection-repair", note=None,
        )
        with self.assertRaises(writer.Incomplete):
            writer.read_existing_a_claim(args)

    def test_main_repairs_when_a_ref_exists(self):
        from argparse import Namespace
        captured = io.StringIO()
        with (
            patch.object(writer, "read_existing_a_claim", return_value={"claim_commit": "a" * 40}),
            patch.object(writer, "project_a_claim") as project,
            patch.object(writer, "run_a_claim") as allocator,
            contextlib.redirect_stdout(captured),
        ):
            code = writer.main(["--id", AID, "--repository", REPOSITORY])
        self.assertEqual(code, 0)
        allocator.assert_not_called()
        project.assert_called_once()

    def test_main_allocates_when_no_a_ref_exists(self):
        with (
            patch.object(writer, "read_existing_a_claim", return_value=None),
            patch.object(writer, "run_a_claim", return_value=(0, {"result": "CLAIMED", "claim_commit": "b" * 40})) as allocator,
            patch.object(writer, "project_a_claim") as project,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            code = writer.main(["--id", AID, "--repository", REPOSITORY])
        self.assertEqual(code, 0)
        allocator.assert_called_once()
        project.assert_called_once()

    def test_main_repairs_when_allocator_loses_the_race(self):
        with (
            patch.object(writer, "read_existing_a_claim", side_effect=[None, {"claim_commit": "c" * 40}]),
            patch.object(writer, "run_a_claim", return_value=(3, {"result": "ALREADY_CLAIMED"})),
            patch.object(writer, "project_a_claim") as project,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            code = writer.main(["--id", AID, "--repository", REPOSITORY])
        self.assertEqual(code, 0)
        project.assert_called_once()

    def test_main_refuses_when_probe_fails_and_a_is_already_claimed(self):
        captured = io.StringIO()
        with (
            patch.object(writer, "read_existing_a_claim", side_effect=writer.Incomplete("bad record")),
            patch.object(writer, "run_a_claim", return_value=(3, {"result": "ALREADY_CLAIMED"})),
            contextlib.redirect_stdout(captured),
        ):
            code = writer.main(["--id", AID, "--repository", REPOSITORY])
        self.assertEqual(code, 1)
        self.assertIn("CLAIM REFUSED", captured.getvalue())

    def test_main_projects_when_probe_fails_but_a_claims(self):
        captured = io.StringIO()
        with (
            patch.object(writer, "read_existing_a_claim", side_effect=writer.Incomplete("bad record")),
            patch.object(writer, "run_a_claim", return_value=(0, {"result": "CLAIMED", "claim_commit": "d" * 40})),
            patch.object(writer, "project_a_claim") as project,
            contextlib.redirect_stdout(captured),
        ):
            code = writer.main(["--id", AID, "--repository", REPOSITORY])
        self.assertEqual(code, 0)
        project.assert_called_once()

    def test_repair_success_never_reports_a_new_claim(self):
        self._repo_with_record(make_a_record())
        captured = io.StringIO()
        with contextlib.redirect_stdout(captured):
            code = writer.main(["--id", AID, "--repository", REPOSITORY])
        self.assertEqual(code, 0)
        out = captured.getvalue().strip()
        self.assertTrue(
            out.startswith("PROJECTION_REPAIRED ")
            or out.startswith("PROJECTION_VERIFIED "),
            out,
        )
        self.assertNotIn("CLAIMED", out)
        self.assertNotIn("CLAIM_CREATED", out)
        self.assertIn("owner=ISSUE#1702", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
