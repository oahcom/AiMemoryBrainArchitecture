#!/usr/bin/env python3
"""Deterministic Git-history and workflow tests for the work-item uniqueness gate.

The gate's contract: a candidate merge tree is rejected when it contains
multiple canonical record paths declaring the same work-item id. A newly
introduced id is also rejected when the target tree's claim ledger contains a
blocking claim owned by another pull request. Modifying or deleting a record
the target branch already owns is not a duplicate declaration.

Two layers of evidence:

  * synthetic repositories for each accept/reject row, including the three
    duplicate/claim shapes and the supported legacy identity shapes;
  * a pinned regression over the eight most recent first-parent commits of
    main, comparing the old rule (verbatim copy of the #1413 implementation in
    ``fixtures/legacy_shared_id_rule_1413.py``) with the current rule on the
    same base/head pair.

Run: python scripts/ci/test_work_item_uniqueness.py
"""
from __future__ import annotations

import subprocess
import sys
import os
import tempfile
import unittest
import unittest.mock
import contextlib
import io
from pathlib import Path

import check_work_item_uniqueness as checker
from check_work_item_uniqueness import a_claim_authorises

SCRIPT = Path(__file__).with_name("check_work_item_uniqueness.py")
LEGACY = Path(__file__).with_name("fixtures") / "legacy_shared_id_rule_1413.py"
REPO = Path(__file__).resolve().parents[2]
WORKFLOW = REPO / ".github" / "workflows" / "document-management.yml"

ITEM = "14-ai-development/work-items/AID-2026-279"
OTHER_ITEM = "14-ai-development/work-items/AID-2026-280"
RECORD = f"{ITEM}/manifest.yaml"
OTHER_RECORD = f"{OTHER_ITEM}/manifest.yaml"
LEDGER = "14-ai-development/work-items/registry/work-item-claims.yaml"
REPOSITORY = "oahcom/AiMemoryBrainArchitecture"

# Eight most recent first-parent commits of origin/main when this window was
# pinned, each paired with its first parent. Immutable: this is history.
FIRST_PARENT_WINDOW = (
    ("31c1e5d83e7dad326dbd4b69d4a8e19534718ff1", "159095f3cc5dca9d40ad3856aaa493b164c0ca2e"),
    ("159095f3cc5dca9d40ad3856aaa493b164c0ca2e", "56c3fe1b2e3859fdd713a6dece3a959943b8a20a"),
    ("56c3fe1b2e3859fdd713a6dece3a959943b8a20a", "561e9f2471d09828cf7a91dc5b24bbfe82b2e213"),
    ("561e9f2471d09828cf7a91dc5b24bbfe82b2e213", "981397d99b76123678382bcbdd298333a72176c9"),
    ("981397d99b76123678382bcbdd298333a72176c9", "460f437eb3496e10737b9ef20f4b816e34d155c4"),
    ("460f437eb3496e10737b9ef20f4b816e34d155c4", "6482901cbc55e98d4a53f2203e6864b34a888b26"),
    ("6482901cbc55e98d4a53f2203e6864b34a888b26", "da69e43f8be029a5d13c2e4781b7c84c64e3aa42"),
    ("da69e43f8be029a5d13c2e4781b7c84c64e3aa42", "cd1722e753a429247d91f990caa2defac565e308"),
)

# Old rule verdicts on this window, measured with base = first parent. The
# numbers are work-item ids the old rule reported as competing declarations,
# not path counts. Pinned so that a drift in the oracle or in the window fails
# loudly instead of quietly widening or narrowing the claim.
OLD_RULE_FALSE_POSITIVE_IDS = {
    "31c1e5d83e7dad326dbd4b69d4a8e19534718ff1": 45,
    "6482901cbc55e98d4a53f2203e6864b34a888b26": 1,
}


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout.strip()


def record(work_item_id: str, title: str = "t") -> str:
    return f"work_item_id: {work_item_id}\ntitle: {title}\n"


def ledger(*claims: tuple[str, str, int, str]) -> str:
    lines = ["schema_version: 1", "claims:"]
    for work_item_id, status, number, repository in claims:
        lines += [
            f"  - work_item_id: {work_item_id}",
            f"    status: {status}",
            f"    pull_request: {number}",
            f"    repository: {repository}",
        ]
    return "\n".join(lines) + "\n"


def commit_file(
    repo: Path,
    path: str,
    content: str,
    message: str,
) -> str:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")

    git(repo, "add", path)
    git(repo, "commit", "-m", message)

    return git(repo, "rev-parse", "HEAD")


def delete_path(repo: Path, path: str, message: str) -> str:
    git(repo, "rm", "-q", path)
    git(repo, "commit", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def init_repo(root: Path) -> tuple[Path, str]:
    repo = root / "repo"
    repo.mkdir()

    git(repo, "init", "-q")
    git(repo, "config", "user.email", "gate-test@example.invalid")
    git(repo, "config", "user.name", "Gate Test")

    base = commit_file(repo, "README.md", "base\n", "base")
    return repo, base


def run_checker(
    script: Path,
    repo: Path,
    base: str | None,
    head: str,
    *,
    extra: list[str] | None = None,
    echo: bool = True,
) -> subprocess.CompletedProcess[str]:
    args = [sys.executable, str(script), "--head", head]

    if base is not None:
        args += ["--base", base]

    if extra:
        args += extra

    if echo:
        print("$ " + " ".join(args), flush=True)

    result = subprocess.run(
        args,
        cwd=repo,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )

    if echo:
        print(result.stdout.strip())

        if result.stderr.strip():
            print(result.stderr.strip())

    return result


def invoke(
    repo: Path,
    base: str | None,
    head: str,
    *,
    extra: list[str] | None = None,
) -> subprocess.CompletedProcess[str]:
    return run_checker(SCRIPT, repo, base, head, extra=extra)


def check_with_authority(
    repo: Path,
    base: str,
    head: str,
    *,
    a_records: dict | None = None,
    a_claims: dict | None = None,
    claims: list | None = None,
    maintenance_authorized: bool = False,
) -> tuple[int, str]:
    """Run the authoritative gate with deterministic allocation evidence."""
    a_records = a_records or {}
    a_claims = a_claims or {}
    claims = claims or []
    output = io.StringIO()

    previous = Path.cwd()
    try:
        import os
        os.chdir(repo)
        with (
            contextlib.redirect_stdout(output),
            unittest.mock.patch.object(
                checker, "load_authoritative_registry",
                return_value=(claims, "test authoritative registry"),
            ),
            unittest.mock.patch.object(
                checker, "list_aid_claim_refs", return_value=a_claims,
            ),
            unittest.mock.patch.object(
                checker, "fetch_aid_claim_refs",
            ),
            unittest.mock.patch.object(
                checker, "list_aid_event_refs", return_value={},
            ),
            unittest.mock.patch.object(
                checker, "fetch_aid_event_refs",
            ),
            unittest.mock.patch.object(
                checker, "read_aid_claim_events",
                return_value=({}, []),
            ),
            unittest.mock.patch.object(
                checker, "read_aid_claim_records",
                return_value=(a_records, []),
            ),
        ):
            result = checker.check(
                base,
                head,
                pull_request=42,
                repository=REPOSITORY,
                registry_ref="test-registry",
                remote="origin",
                maintenance_authorized=maintenance_authorized,
            )
    finally:
        os.chdir(previous)

    return result, output.getvalue()


def claimed_record(work_item_id: str, pull_request: int) -> dict:
    return {
        "work_item_id": work_item_id,
        "status": "CLAIMED",
        "claim": {
            "pull_request_number": pull_request,
            "source_branch": "fix/example",
        },
    }


def allocated_projection(work_item_id: str, sha: str) -> dict:
    return {
        "work_item_id": work_item_id,
        "status": "CLAIMED",
        "pull_request": 42,
        "repository": REPOSITORY,
        "reservation": {
            "ref": f"refs/heads/aid-claims/{work_item_id}",
            "ref_commit_sha": sha,
        },
    }


class WorkItemUniquenessTests(unittest.TestCase):

    def assertPass(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(
            result.returncode,
            0,
            result.stdout + result.stderr,
        )
        self.assertIn("PASS", result.stdout)

    def assertViolation(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(
            result.returncode,
            1,
            result.stdout + result.stderr,
        )
        self.assertIn("VIOLATION", result.stdout)

    def assertIncomplete(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(
            result.returncode,
            2,
            result.stdout + result.stderr,
        )
        self.assertIn("INCOMPLETE", result.stdout)

    def test_new_unoccupied_record_passes(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "new item",
            )

            result = invoke(repo, base, head)

            self.assertPass(result)
            self.assertIn("introduced=1", result.stdout)

    def test_additive_file_under_existing_record_passes(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "existing",
            )

            head = commit_file(
                repo,
                f"{ITEM}/evidence.md",
                "additive\n",
                "add evidence",
            )

            result = invoke(repo, base, head)

            self.assertPass(result)
            self.assertIn("introduced=0", result.stdout)
            self.assertIn("shared=1", result.stdout)

    # The same record path, same id, content changed, is a legal modification.
    def test_same_path_modification_passes(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                RECORD,
                record("AID-2026-279", "before"),
                "existing",
            )

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279", "after"),
                "retitle",
            )

            result = invoke(repo, base, head)

            self.assertPass(result)
            self.assertIn("introduced=0", result.stdout)
            self.assertIn("duplicate_declarations=0", result.stdout)

    # A deletion removes a declaration. It does not create one.
    def test_deletion_of_shared_record_passes(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "existing",
            )

            head = delete_path(repo, RECORD, "remove record")

            result = invoke(repo, base, head)

            self.assertPass(result)
            self.assertIn("candidate_ids=0", result.stdout)
            self.assertIn("shared=0", result.stdout)

    # Legacy identity shapes are supported, and are read from content.
    def test_legacy_aid_field_is_read(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                "aid: AID-2026-279\ntitle: t\n",
                "legacy aid field",
            )

            result = invoke(repo, base, head)

            self.assertPass(result)
            self.assertIn("candidate_ids=1", result.stdout)

    def test_approved_nested_proposed_id_is_read(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                (
                    "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
                    "work_item:\n"
                    "  proposed_id: AID-2026-279\n"
                    "  identifier_status: "
                    "coordinator_verified_unique_see_identifier_evidence\n"
                ),
                "approved nested identity",
            )

            result = invoke(repo, base, head)

            self.assertPass(result)
            self.assertIn("candidate_ids=1", result.stdout)
            self.assertIn("introduced=1", result.stdout)

    def test_nested_proposed_id_without_identifier_status_is_violation(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                (
                    "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
                    "work_item:\n"
                    "  proposed_id: AID-2026-279\n"
                ),
                "nested identity without approval status",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("WORK_ITEM_ID_MISSING", result.stdout)
            self.assertIn("work_item.proposed_id", result.stdout)
            self.assertIn("identifier_status is missing", result.stdout)
            self.assertNotIn("candidate_ids=1", result.stdout)

    def test_nested_proposed_id_with_wrong_identifier_status_is_violation(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                (
                    "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
                    "work_item:\n"
                    "  proposed_id: AID-2026-279\n"
                    "  identifier_status: pending_review\n"
                ),
                "nested identity with unapproved status",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("WORK_ITEM_ID_MISSING", result.stdout)
            self.assertIn("work_item.proposed_id", result.stdout)
            self.assertIn("identifier_status must equal", result.stdout)
            self.assertNotIn("candidate_ids=1", result.stdout)

    def test_top_level_identity_ignores_unapproved_nested_proposed_id(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                (
                    "work_item_id: AID-2026-279\n"
                    "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
                    "work_item:\n"
                    "  proposed_id: AID-2026-280\n"
                    "  identifier_status: pending_review\n"
                ),
                "top-level identity with unapproved nested candidate",
            )

            result = invoke(repo, base, head)

            self.assertPass(result)
            self.assertIn("candidate_ids=1", result.stdout)
            self.assertIn("introduced=1", result.stdout)
            self.assertNotIn("WORK_ITEM_ID_MISSING", result.stdout)
            self.assertNotIn("WORK_ITEM_PATH_ID_MISMATCH", result.stdout)

    def test_flat_work_item_id_and_aid_remain_supported(self):
        cases = (
            (
                "work_item_id: AID-2026-279\n",
                "flat work_item_id",
            ),
            (
                "aid: AID-2026-279\n",
                "flat aid",
            ),
            (
                "work_item_id: AID-2026-279\n"
                "aid: AID-2026-279\n",
                "matching flat identity aliases",
            ),
        )

        for manifest, message in cases:
            with self.subTest(message=message):
                with tempfile.TemporaryDirectory() as temp:
                    repo, base = init_repo(Path(temp))

                    head = commit_file(
                        repo,
                        RECORD,
                        manifest,
                        message,
                    )

                    result = invoke(repo, base, head)

                    self.assertPass(result)
                    self.assertIn("candidate_ids=1", result.stdout)

    def test_duplicate_flat_identity_is_still_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                "work_item_id: AID-2026-279\n",
                "first declaration",
            )

            head = commit_file(
                repo,
                OTHER_RECORD,
                "aid: AID-2026-279\n",
                "second declaration",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("DUPLICATE_WORK_ITEM_ID", result.stdout)
            self.assertIn("duplicate_declarations=1", result.stdout)
            self.assertIn(RECORD, result.stdout)
            self.assertIn(OTHER_RECORD, result.stdout)

    def test_fix_identifier_is_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                "14-ai-development/work-items/FIX-2026-P1-T1/manifest.yaml",
                record("FIX-2026-P1-T1"),
                "fix record",
            )

            result = invoke(repo, base, head)

            self.assertPass(result)
            self.assertIn("candidate_ids=1", result.stdout)

    def test_record_without_identity_is_a_violation(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                "title: no identity here\n",
                "missing identity",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("WORK_ITEM_ID_MISSING", result.stdout)

    def test_directory_identity_mismatch_is_a_violation(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-280"),
                "mislabelled directory",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("WORK_ITEM_PATH_ID_MISMATCH", result.stdout)

    # Duplicate detection and path-identity detection are independent and are
    # both reported for one input.
    def test_duplicate_and_path_mismatch_are_both_reported(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "correct record",
            )
            head = commit_file(
                repo,
                OTHER_RECORD,
                record("AID-2026-279"),
                "second path, wrong directory",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("DUPLICATE_WORK_ITEM_ID", result.stdout)
            self.assertIn("WORK_ITEM_PATH_ID_MISMATCH", result.stdout)

    # Positive case: two different work-item directories declaring one id.
    def test_two_work_item_directories_declaring_one_id_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "first directory",
            )
            head = commit_file(
                repo,
                OTHER_RECORD,
                record("AID-2026-279"),
                "second directory, same id",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("duplicate_declarations=1", result.stdout)

    # Positive case: the id is already owned by the base tip and the candidate
    # adds a second record path for it. The evaluated tree is the merge
    # candidate the workflow checks, so it contains both records.
    def test_merge_candidate_with_two_paths_for_one_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "target owns the id",
            )

            git(repo, "checkout", "-b", "topic")
            commit_file(
                repo,
                OTHER_RECORD,
                record("AID-2026-279"),
                "candidate re-declares it elsewhere",
            )

            git(repo, "checkout", "-")
            git(repo, "merge", "--no-ff", "topic", "-m", "merge candidate")

            candidate = git(repo, "rev-parse", "HEAD")

            result = invoke(repo, base, candidate)

            self.assertViolation(result)
            self.assertIn("duplicate_declarations=1", result.stdout)
            self.assertIn(RECORD, result.stdout)
            self.assertIn(OTHER_RECORD, result.stdout)

    def test_race_replay_rejects_second_candidate_on_fresh_base(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, old_base = init_repo(Path(temp))

            git(repo, "branch", "candidate-a", old_base)
            git(repo, "branch", "candidate-b", old_base)

            git(repo, "checkout", "candidate-a")
            head_a = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate A",
            )

            git(repo, "checkout", "candidate-b")
            commit_file(
                repo,
                OTHER_RECORD,
                record("AID-2026-279"),
                "candidate B",
            )

            first = invoke(repo, old_base, head_a)
            self.assertPass(first)

            git(repo, "checkout", "-b", "main-after-a", head_a)
            latest = git(repo, "rev-parse", "HEAD")

            git(repo, "merge", "--no-ff", "candidate-b", "-m", "merge candidate B")
            merged = git(repo, "rev-parse", "HEAD")

            fresh_second = invoke(repo, latest, merged)

            self.assertViolation(fresh_second)
            self.assertIn("duplicate_declarations=1", fresh_second.stdout)

    # Positive case: a blocking claim owned by another pull request.
    def test_id_claimed_by_another_pull_request_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                LEDGER,
                ledger(("AID-2026-279", "CLAIMED", 9999, REPOSITORY)),
                "ledger",
            )

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate declares a claimed id",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("is already CLAIMED in the claim ledger", result.stdout)

    # ABANDONED is a permanent tombstone, not a release: the id is never
    # reissued (DUAL-AUTHORITY Q1/Q5).
    def test_abandoned_claim_blocks_forever(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                LEDGER,
                ledger(("AID-2026-279", "ABANDONED", 9999, REPOSITORY)),
                "ledger",
            )

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("ABANDONED", result.stdout)

    def test_own_claim_is_not_a_conflict(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                LEDGER,
                ledger(("AID-2026-279", "CLAIMED", 42, REPOSITORY)),
                "ledger",
            )

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate",
            )

            result = invoke(
                repo,
                base,
                head,
                extra=["--pull-request", "42", "--repository", REPOSITORY],
            )

            self.assertPass(result)

    def test_same_pull_request_number_in_another_repository_is_not_exempt(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                LEDGER,
                ledger(("AID-2026-279", "CLAIMED", 42, REPOSITORY)),
                "ledger",
            )

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate",
            )

            result = invoke(
                repo,
                base,
                head,
                extra=["--pull-request", "42", "--repository", "other/repo"],
            )

            self.assertViolation(result)

    def test_post_merge_push_skips_ownership_but_keeps_authoritative_projection(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            repo, base = init_repo(root)

            work_item_id = "AID-2026-471"
            pull_request = 42
            prefix = "refs/heads/test-aid-claims/"

            # The candidate introduces one new canonical record.
            head = commit_file(
                repo,
                f"14-ai-development/work-items/{work_item_id}/manifest.yaml",
                record(work_item_id),
                "introduce candidate work item",
            )

            # Construct the actual bare remote consumed by the checker.
            bare = root / "claims.git"
            git(repo, "init", "--bare", str(bare))

            # Build an A-claim commit on an independent repository.
            a_repo = root / "a-claim"
            a_repo.mkdir()
            git(a_repo, "init", "-q")
            git(a_repo, "config", "user.email", "gate-test@example.invalid")
            git(a_repo, "config", "user.name", "Gate Test")

            a_sha = commit_file(
                a_repo,
                f"scripts/ci/aid-claims/records/{work_item_id}.yaml",
                (
                    f"work_item_id: {work_item_id}\n"
                    "status: CLAIMED\n"
                    "claim:\n"
                    f"  pull_request_number: {pull_request}\n"
                ),
                "create A allocation",
            )

            git(a_repo, "remote", "add", "origin", str(bare))
            git(
                a_repo,
                "push",
                "origin",
                f"{a_sha}:{prefix}{work_item_id}",
            )

            # Build the B projection, pointing at the exact A commit.
            ledger_repo = root / "ledger"
            ledger_repo.mkdir()
            git(ledger_repo, "init", "-q")
            git(
                ledger_repo,
                "config",
                "user.email",
                "gate-test@example.invalid",
            )
            git(ledger_repo, "config", "user.name", "Gate Test")

            ledger_content = (
                "schema_version: 1\n"
                "claims:\n"
                f"  - work_item_id: {work_item_id}\n"
                "    status: CLAIMED\n"
                f"    pull_request: {pull_request}\n"
                f"    repository: {REPOSITORY}\n"
                "    reservation:\n"
                f"      ref: {prefix}{work_item_id}\n"
                f"      ref_commit_sha: {a_sha}\n"
            )

            ledger_sha = commit_file(
                ledger_repo,
                LEDGER,
                ledger_content,
                "create B projection",
            )

            git(ledger_repo, "remote", "add", "origin", str(bare))
            git(
                ledger_repo,
                "push",
                "origin",
                f"{ledger_sha}:refs/heads/work-item-claims",
            )

            # Make the authoritative ledger available under the exact
            # remote-tracking ref used by the production workflow.
            git(repo, "remote", "add", "origin", str(bare))
            git(
                repo,
                "fetch",
                "origin",
                "+refs/heads/work-item-claims:"
                "refs/remotes/origin/work-item-claims",
            )

            authoritative_args = [
                "--registry-ref",
                "refs/remotes/origin/work-item-claims",
                "--remote",
                "origin",
                "--aid-claims-prefix",
                prefix,
            ]

            # PUSH: no PR identity, but both authoritative sources remain
            # enabled. This is the invocation shape used after a merge.
            push_result = invoke(
                repo,
                base,
                head,
                extra=authoritative_args,
            )

            self.assertPass(push_result)
            self.assertIn("introduced=1", push_result.stdout)
            self.assertIn("claim_refs=1", push_result.stdout)
            self.assertIn(
                "refs/remotes/origin/work-item-claims",
                push_result.stdout,
            )
            self.assertNotIn(
                "is already CLAIMED in the claim ledger",
                push_result.stdout,
            )

            # Exact PR identity and repository: still authorised.
            own_pr_result = invoke(
                repo,
                base,
                head,
                extra=authoritative_args + [
                    "--pull-request",
                    str(pull_request),
                    "--repository",
                    REPOSITORY,
                ],
            )

            self.assertPass(own_pr_result)

            # Same PR number, wrong repository: must remain rejected.
            foreign_pr_result = invoke(
                repo,
                base,
                head,
                extra=authoritative_args + [
                    "--pull-request",
                    str(pull_request),
                    "--repository",
                    "other/repository",
                ],
            )

            self.assertViolation(foreign_pr_result)
            self.assertIn(
                f"{work_item_id} is already CLAIMED in the claim ledger",
                foreign_pr_result.stdout,
            )

    def test_pull_request_without_repository_is_incomplete(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))
            head = commit_file(repo, RECORD, record("AID-2026-279"), "item")

            result = invoke(repo, base, head, extra=["--pull-request", "42"])

            self.assertIncomplete(result)
            self.assertIn("requires --repository", result.stdout)

    # The candidate may not supply the ledger that decides its own occupancy.
    def test_candidate_supplied_ledger_is_not_authoritative(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                LEDGER,
                ledger(("AID-2026-279", "CLAIMED", 9999, REPOSITORY)),
                "candidate adds a ledger",
            )
            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate record",
            )

            result = invoke(repo, base, head)

            self.assertIncomplete(result)
            self.assertIn("bootstrap requires explicit authorization", result.stdout)

    def test_missing_base_is_incomplete(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            head = git(repo, "rev-parse", "HEAD")

            result = invoke(repo, None, head)

            self.assertIncomplete(result)
            self.assertIn("missing required ref(s): --base", result.stdout)

    # Acceptance row 2: the workflow must fetch the target branch before making
    # its decision, and serialize per candidate. Serializing by target branch
    # let one pending slot replace queued runs, so a stale verdict could
    # outlive the base it was computed against.
    def test_workflow_serializes_by_target_and_fetches_latest_base(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")

        self.assertIn(
            "group: ${{ github.workflow }}-${{ github.event_name }}-${{ "
            "github.event.pull_request.number || github.ref_name }}",
            workflow,
        )
        self.assertIn("cancel-in-progress: false", workflow)

        enforcement_marker = (
            "- name: Enforce work-item uniqueness against the current target base"
        )
        enforcement_position = workflow.index(enforcement_marker)

        run_marker = "run: |"
        run_position = workflow.index(run_marker, enforcement_position)
        run_start = run_position + len(run_marker)

        next_step = workflow.find("\n      - name:", run_start)
        self.assertNotEqual(
            next_step,
            -1,
            "The enforcement step must be followed by another workflow step",
        )

        run_script = workflow[run_start:next_step]

        fetch = (
            'git fetch origin '
            '"+refs/heads/${BASE_REF}:refs/remotes/origin/${BASE_REF}"'
        )
        checker = "scripts/ci/check_work_item_uniqueness.py"

        self.assertIn(fetch, run_script)
        self.assertIn(checker, run_script)
        self.assertIn(
            '--base "refs/remotes/origin/$BASE_REF"',
            run_script,
        )

        # The fetch and decision intentionally share one step. Compare their
        # positions inside that step's target-branch branch, not against the
        # step name: the push branch legitimately has no fetch.
        branch_start = run_script.index(
            'if [ "$EVENT_NAME" = "pull_request" ]; then'
        )
        branch_end = run_script.index("\n          else", branch_start)
        branch = run_script[branch_start:branch_end]

        self.assertIn(fetch, branch)
        self.assertIn(checker, branch)
        self.assertLess(branch.index(fetch), branch.index(checker))

    # Acceptance row 7: the pull_request enforcement command must use
    # github.sha, which identifies the generated merge candidate. Reverting
    # to github.event.pull_request.head.sha makes this assertion fail.
    def test_workflow_checks_github_merge_candidate_not_pr_head(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")

        self.assertIn(
            "CANDIDATE_SHA: ${{ github.sha }}",
            workflow,
        )
        self.assertIn(
            '--head "$CANDIDATE_SHA"',
            workflow,
        )
        self.assertNotIn(
            "github.event.pull_request.head.sha",
            workflow,
        )

        self.assertIn(
            "github.event.pull_request.base.ref",
            workflow,
        )

        enforcement_step = workflow.split("Enforce work-item uniqueness")[1].split(
            "- name:"
        )[0]
        # The event payload's base SHA can be stale by the time the job runs.
        # The step may export it for other steps, but the decision itself must
        # diff against the freshly fetched branch ref.
        self.assertNotIn("$PR_BASE", enforcement_step.split("run: |", 1)[-1])

        self.assertLess(
            workflow.index("- name: Self-check the gate"),
            workflow.index("- name: Self-test work-item uniqueness gate"),
        )
        self.assertLess(
            workflow.index("- name: Self-test work-item uniqueness gate"),
            workflow.index(
                "- name: Enforce work-item uniqueness against the current target base"
            ),
        )

    # The merge-group path must evaluate the queue's candidate SHA and
    # serialize on the queue's target branch, not on the candidate ref.
    def test_merge_group_uses_head_sha_and_base_ref(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")

        self.assertIn(
            "  merge_group:\n    types: [checks_requested]",
            workflow,
        )
        self.assertIn(
            "MG_BASE: ${{ github.event.merge_group.base_sha }}",
            workflow,
        )
        self.assertIn(
            "MG_HEAD: ${{ github.event.merge_group.head_sha }}",
            workflow,
        )
        self.assertIn(
            '--base "$MG_BASE" \\\n              --head "$MG_HEAD"',
            workflow,
        )
        self.assertIn(
            "EVENT_NAME: ${{ github.event_name }}",
            workflow,
        )
        self.assertNotIn(
            "group: ${{ github.workflow }}-${{ github.ref }}",
            workflow,
        )

    # Acceptance row 7: the checker must evaluate a GitHub-style merge
    # candidate whose first parent is the target base, not merely the PR head.
    def test_merge_candidate_sha_is_checked(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            git(repo, "checkout", "-b", "topic")

            commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate item",
            )

            git(repo, "checkout", "-")
            git(repo, "merge", "--no-ff", "topic", "-m", "merge candidate")

            candidate = git(repo, "rev-parse", "HEAD")

            self.assertEqual(
                git(repo, "rev-parse", f"{candidate}^1"),
                base,
            )

            result = invoke(repo, base, candidate)

            self.assertPass(result)
            self.assertIn(f"head={candidate}", result.stdout)
            self.assertIn("introduced=1", result.stdout)


class SharedIdHistoryRegression(unittest.TestCase):
    """Old rule versus new rule on the pinned first-parent window of main.

    The old rule counted a modified or deleted path under a shared id as a
    competing declaration. The new rule must pass those commits and must still
    reject a candidate tree that declares one id twice.
    """

    @classmethod
    def setUpClass(cls):
        missing = [
            sha
            for head, base in FIRST_PARENT_WINDOW
            for sha in (head, base)
            if subprocess.run(
                ["git", "cat-file", "-e", f"{sha}^{{commit}}"],
                cwd=REPO,
                capture_output=True,
            ).returncode
        ]
        if missing:
            raise RuntimeError(
                "the pinned regression window is not present in this clone "
                f"(missing {missing[0]}); CI must fetch full history with "
                "fetch-depth: 0 rather than skip this regression"
            )

        cls.rows = []

        for head, base in FIRST_PARENT_WINDOW:
            old = run_checker(LEGACY, REPO, base, head, echo=False)
            new = run_checker(SCRIPT, REPO, base, head, echo=False)
            cls.rows.append((head, base, old, new))

        print("\ncommit     base       verdict_old  verdict_new  triggering_ids")
        for head, base, old, new in cls.rows:
            ids = [
                line.split(": ", 1)[1].split(" ", 1)[0]
                for line in old.stdout.splitlines()
                if line.startswith("VIOLATION: ")
            ]
            print(
                f"{head[:9]}  {base[:9]}  "
                f"{'VIOLATION' if old.returncode == 1 else 'PASS':<12}"
                f"{'VIOLATION' if new.returncode == 1 else 'PASS':<12}"
                f"{len(ids)} id(s)"
            )
            for work_item_id in ids:
                print(f"    {work_item_id}")

        cls.old_red = {
            head: old
            for head, _, old, _ in cls.rows
            if old.returncode != 0
        }
        cls.new_red = {
            head: new
            for head, _, _, new in cls.rows
            if new.returncode != 0
        }

        print(
            f"[regression] rows={len(cls.rows)} "
            f"old_red={len(cls.old_red)} old_pass={len(cls.rows) - len(cls.old_red)} "
            f"new_red={len(cls.new_red)} new_pass={len(cls.rows) - len(cls.new_red)}"
        )

    def test_old_rule_rejected_exactly_the_pinned_commits(self):
        self.assertEqual(
            set(self.old_red),
            set(OLD_RULE_FALSE_POSITIVE_IDS),
            "the old rule's verdicts on this window changed; re-measure before "
            "trusting the comparison",
        )

    def test_old_rule_false_positives_are_shared_id_changes(self):
        for head, output in self.old_red.items():
            self.assertEqual(
                output.returncode,
                1,
                f"{head}: expected the old rule to reject",
            )
            self.assertIn(
                "modifies or deletes a record the target branch already owns",
                output.stdout,
                f"{head}: expected a shared-id M/D verdict",
            )

    def test_new_rule_passes_every_commit_in_the_window(self):
        self.assertEqual(
            self.new_red,
            {},
            "the new rule rejected a commit: "
            + "; ".join(
                f"{head}: {output.stdout.strip()}"
                for head, output in self.new_red.items()
            ),
        )

    def test_new_rule_reports_no_duplicate_declarations(self):
        for head, _, _, new in self.rows:
            self.assertIn("duplicate_declarations=0", new.stdout)
        self.assertNotIn(
            "VIOLATION",
            "".join(new.stdout for _, _, _, new in self.rows),
        )


class AClaimBranchAuthorisationTests(unittest.TestCase):
    """A claims use explicit PR identity or exact PR_BOUND event evidence."""

    WORK_ITEM_ID = "AID-2026-279"
    CLAIM_REF_SHA = "1" * 40

    def make_record(
        self,
        *,
        status: str = "CLAIMED",
        pull_request_number: int | None = None,
        source_branch: str | None = "fix/example",
    ) -> dict:
        return {
            "work_item_id": self.WORK_ITEM_ID,
            "status": status,
            "claim": {
                "pull_request_number": pull_request_number,
                "source_branch": source_branch,
            },
        }

    def make_event(
        self,
        *,
        pull_request: int = 42,
        claim_ref_sha: str | None = None,
        event_type: str = "PR_BOUND",
        work_item_id: str | None = None,
        created_at: str | None = None,
    ) -> dict:
        event = {
            "event_type": event_type,
            "work_item_id": work_item_id or self.WORK_ITEM_ID,
            "related_pr": pull_request,
            "claim_ref_sha": claim_ref_sha or self.CLAIM_REF_SHA,
        }
        if created_at is not None:
            event["created_at"] = created_at
        return event

    def test_explicit_matching_pr_binding_authorises(self):
        record = self.make_record(pull_request_number=42)

        self.assertTrue(
            a_claim_authorises(
                record,
                42,
                events=None,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_unbound_claim_is_not_authorised_by_source_branch_alone(self):
        record = self.make_record(
            pull_request_number=None,
            source_branch="fix/example",
        )

        self.assertFalse(
            a_claim_authorises(
                record,
                42,
                events=None,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_exact_pr_bound_event_authorises_unbound_claim(self):
        record = self.make_record(pull_request_number=None)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(),
            ],
        }

        self.assertTrue(
            a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_event_for_another_pr_does_not_authorise(self):
        record = self.make_record(pull_request_number=None)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(pull_request=41),
            ],
        }

        self.assertFalse(
            a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_event_for_another_claim_sha_does_not_authorise(self):
        record = self.make_record(pull_request_number=None)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(claim_ref_sha="2" * 40),
            ],
        }

        self.assertFalse(
            a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_event_for_another_work_item_does_not_authorise(self):
        record = self.make_record(pull_request_number=None)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(work_item_id="AID-2026-280"),
            ],
        }

        self.assertFalse(
            a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_non_pr_bound_event_does_not_authorise(self):
        record = self.make_record(pull_request_number=None)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(event_type="RENEWED"),
            ],
        }

        self.assertFalse(
            a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_duplicate_matching_events_are_ambiguous(self):
        record = self.make_record(pull_request_number=None)
        event = self.make_event()
        events = {
            self.WORK_ITEM_ID: [
                event,
                dict(event),
            ],
        }

        self.assertFalse(
            a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_terminal_claim_never_authorises(self):
        for status in ("MERGED", "ABANDONED", "EXPIRED"):
            with self.subTest(status=status):
                record = self.make_record(
                    status=status,
                    pull_request_number=None,
                )
                events = {
                    self.WORK_ITEM_ID: [
                        self.make_event(),
                    ],
                }

                self.assertFalse(
                    a_claim_authorises(
                        record,
                        42,
                        events=events,
                        claim_ref_sha=self.CLAIM_REF_SHA,
                    )
                )

    def test_post_merge_push_preserves_existing_authorisation(self):
        record = self.make_record(
            pull_request_number=None,
            source_branch=None,
        )

        self.assertTrue(
            a_claim_authorises(
                record,
                None,
                events=None,
                claim_ref_sha=None,
            )
        )

    def test_post_merge_push_still_rejects_terminal_claim(self):
        record = self.make_record(
            status="MERGED",
            pull_request_number=None,
            source_branch=None,
        )

        self.assertFalse(
            a_claim_authorises(
                record,
                None,
                events=None,
                claim_ref_sha=None,
            )
        )

    def test_claim_released_revokes_recorded_pr_binding(self):
        record = self.make_record(pull_request_number=42)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(pull_request=42, event_type="CLAIM_RELEASED"),
            ],
        }

        self.assertFalse(
            a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_claim_released_then_pr_bound_authorises_replacement_only(self):
        record = self.make_record(pull_request_number=42)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(pull_request=42, event_type="CLAIM_RELEASED"),
                self.make_event(pull_request=99, event_type="PR_BOUND"),
            ],
        }

        self.assertFalse(
            a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )
        self.assertTrue(
            a_claim_authorises(
                record,
                99,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_claim_released_for_other_sha_or_pr_does_not_revoke(self):
        record = self.make_record(pull_request_number=42)
        events_other_sha = {
            self.WORK_ITEM_ID: [
                self.make_event(
                    pull_request=42,
                    claim_ref_sha="2" * 40,
                    event_type="CLAIM_RELEASED",
                ),
            ],
        }
        events_other_pr = {
            self.WORK_ITEM_ID: [
                self.make_event(pull_request=41, event_type="CLAIM_RELEASED"),
            ],
        }

        self.assertTrue(
            a_claim_authorises(
                record,
                42,
                events=events_other_sha,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )
        self.assertTrue(
            a_claim_authorises(
                record,
                42,
                events=events_other_pr,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_read_aid_claim_events_accepts_claim_released(self):
        from unittest import mock
        import subprocess
        import check_work_item_uniqueness as mod

        event_yaml = (
            f"work_item_id: {self.WORK_ITEM_ID}\n"
            "event_type: CLAIM_RELEASED\n"
            "actor: oahcom\n"
            "created_at: '2026-12-12T00:00:00Z'\n"
            "reason: 'PR #42 closed unmerged'\n"
            "related_pr: 42\n"
            f"claim_ref_sha: '{self.CLAIM_REF_SHA}'\n"
        )
        fake_proc = subprocess.CompletedProcess(
            args=["git", "show"],
            returncode=0,
            stdout=event_yaml.encode("utf-8"),
            stderr=b"",
        )
        with mock.patch.object(mod, "run_git", return_value=fake_proc):
            parsed, problems = mod.read_aid_claim_events(
                {self.WORK_ITEM_ID: {"20261212T000000Z-rel001": "a" * 40}},
                {self.WORK_ITEM_ID: self.CLAIM_REF_SHA},
            )
        self.assertEqual(problems, [])
        self.assertEqual(len(parsed[self.WORK_ITEM_ID]), 1)
        self.assertEqual(parsed[self.WORK_ITEM_ID][0]["event_type"], "CLAIM_RELEASED")

    def test_pr_bound_transfer_revokes_reopened_predecessor_without_release(self):
        """A PR_BOUND transfer to #99 revokes #42 even if #42 is later reopened."""
        record = self.make_record(pull_request_number=42)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(
                    pull_request=99,
                    event_type="PR_BOUND",
                    created_at="2026-12-12T01:00:00Z",
                ),
            ],
        }

        self.assertFalse(
            a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )
        self.assertTrue(
            a_claim_authorises(
                record,
                99,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_claim_released_after_pr_bound_revokes_event_bound_pr(self):
        """A CLAIM_RELEASED after PR_BOUND(99) revokes #99 even if list is unordered."""
        record = self.make_record(pull_request_number=42)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(
                    pull_request=99,
                    event_type="CLAIM_RELEASED",
                    created_at="2026-12-12T02:00:00Z",
                ),
                self.make_event(
                    pull_request=99,
                    event_type="PR_BOUND",
                    created_at="2026-12-12T01:00:00Z",
                ),
            ],
        }

        self.assertFalse(
            a_claim_authorises(
                record,
                99,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )
        self.assertFalse(
            a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_competing_pr_bound_events_without_release_fail_closed(self):
        """Two PR_BOUND events without an intervening CLAIM_RELEASED fail closed."""
        record = self.make_record(pull_request_number=42)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(
                    pull_request=99,
                    event_type="PR_BOUND",
                    created_at="2026-12-12T01:00:00Z",
                ),
                self.make_event(
                    pull_request=100,
                    event_type="PR_BOUND",
                    created_at="2026-12-12T02:00:00Z",
                ),
            ],
        }

        for candidate in (42, 99, 100):
            self.assertFalse(
                a_claim_authorises(
                    record,
                    candidate,
                    events=events,
                    claim_ref_sha=self.CLAIM_REF_SHA,
                )
            )

class AClaimBranchWorkflowTests(unittest.TestCase):
    """Both uniqueness workflow jobs pass head-ref identity for PR candidates."""

    def test_both_jobs_pass_head_ref_for_pr_and_merge_group(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")

        self.assertIn(
            "PR_HEAD_REF: ${{ github.event.pull_request.head.ref || github.event.merge_group.head_ref }}",
            workflow,
        )
        self.assertIn(
            'BRANCH="${MG_HEAD_REF#refs/heads/}"',
            workflow,
        )

        # document-management and work-item-uniqueness each invoke the
        # checker once for pull_request and once for merge_group.
        self.assertEqual(
            workflow.count('--pull-request-head-ref "$PR_HEAD_REF"'),
            2,
        )
        self.assertEqual(
            workflow.count('--pull-request-head-ref "$BRANCH"'),
            2,
        )
        self.assertEqual(
            workflow.count("--pull-request-head-ref"),
            4,
        )

        # Both required-context jobs independently validate and resolve
        # the PR context before their business steps.
        self.assertEqual(
            workflow.count("python3 scripts/ci/pr_context.py --github-env"),
            2,
        )
        self.assertEqual(
            workflow.count("Self-check PR context resolution"),
            2,
        )

        # The helper must forward optional arguments to the checker.
        self.assertIn(
            '"$@"',
            workflow,
        )

def test_push_paths_do_not_pass_head_ref(self):
    workflow = WORKFLOW.read_text(encoding="utf-8")

    # Job 1: work-item-uniqueness uses a shell case statement.
    case_dispatches = workflow.split('case "$EVENT_NAME" in')[1:]
    self.assertEqual(len(case_dispatches), 1)

    case_push = case_dispatches[0].split("            push)", 1)
    self.assertEqual(len(case_push), 2)
    case_push_block = case_push[1].split("            *)", 1)[0]

    self.assertNotIn(
        "--pull-request-head-ref",
        case_push_block,
        "work-item-uniqueness push path must not pass --pull-request-head-ref",
    )

    # Job 2: document-management uses an if/elif event dispatch chain.
    if_dispatches = workflow.split(
        'if [ "$EVENT_NAME" = "pull_request" ]; then'
    )[1:]
    self.assertEqual(len(if_dispatches), 1)

    if_dispatch = if_dispatches[0]
    push_branch = if_dispatch.split(
        'elif [ "$EVENT_NAME" = "push" ]; then',
        1,
    )
    self.assertEqual(len(push_branch), 2)

    # Stop at the next event branch or the end of this dispatch block.
    push_block = push_branch[1].split(
        'elif [ "$EVENT_NAME" =',
        1,
    )[0]

    self.assertNotIn(
        "--pull-request-head-ref",
        push_block,
        "document-management push path must not pass --pull-request-head-ref",
    )


class BProjectionOwnershipTests(unittest.TestCase):
    """Null-bound B projections require exact corresponding A-branch evidence."""

    _UNSET = object()

    def setUp(self):
        from check_work_item_uniqueness import is_own_claim

        self.is_own_claim = is_own_claim
        self.pull_request = 1840
        self.head_ref = "fix/claim-null-pr-authorization"
        self.work_item_id = "AID-2026-491"

        self.b_claim = {
            "work_item_id": self.work_item_id,
            "status": "CLAIMED",
            "repository": REPOSITORY,
            "pull_request": None,
            "reservation": {
                "method": "git-ref",
                "ref": f"refs/heads/aid-claims/{self.work_item_id}",
            },
        }

        self.a_record = {
            "work_item_id": self.work_item_id,
            "status": "CLAIMED",
            "claim": {
                "pull_request_number": None,
                "source_branch": self.head_ref,
            },
        }

    def owns(
        self,
        *,
        claim=_UNSET,
        a_record=_UNSET,
        pull_request=_UNSET,
        repository=_UNSET,
        head_ref=_UNSET,
    ):
        return self.is_own_claim(
            self.b_claim if claim is self._UNSET else claim,
            self.pull_request if pull_request is self._UNSET else pull_request,
            REPOSITORY if repository is self._UNSET else repository,
            self.a_record if a_record is self._UNSET else a_record,
            self.head_ref if head_ref is self._UNSET else head_ref,
        )

    def test_explicit_b_binding_to_current_pr_is_own_without_a_fallback(self):
        claim = {
            **self.b_claim,
            "pull_request": self.pull_request,
        }

        self.assertTrue(
            self.is_own_claim(
                claim,
                self.pull_request,
                REPOSITORY,
                None,
                None,
            )
        )

    def test_explicit_b_binding_to_another_pr_is_not_overridden_by_branch(self):
        claim = {
            **self.b_claim,
            "pull_request": 1818,
        }

        self.assertFalse(self.owns(claim=claim))

    def test_null_bound_projection_with_matching_a_branch_is_own(self):
        self.assertTrue(self.owns())

    def test_null_bound_projection_with_mismatched_a_branch_is_not_own(self):
        a_record = {
            **self.a_record,
            "claim": {
                **self.a_record["claim"],
                "source_branch": "fix/some-other-branch",
            },
        }

        self.assertFalse(self.owns(a_record=a_record))

    def test_null_bound_projection_with_missing_or_empty_a_branch_is_not_own(self):
        for source_branch in (None, ""):
            with self.subTest(source_branch=source_branch):
                a_record = {
                    **self.a_record,
                    "claim": {
                        **self.a_record["claim"],
                        "source_branch": source_branch,
                    },
                }

                self.assertFalse(self.owns(a_record=a_record))

    def test_null_bound_projection_with_manual_a_branch_is_not_own(self):
        a_record = {
            **self.a_record,
            "claim": {
                **self.a_record["claim"],
                "source_branch": "manual",
            },
        }

        self.assertFalse(self.owns(a_record=a_record))

    def test_null_bound_projection_with_non_string_a_branch_is_not_own(self):
        a_record = {
            **self.a_record,
            "claim": {
                **self.a_record["claim"],
                "source_branch": 42,
            },
        }

        self.assertFalse(self.owns(a_record=a_record))

    def test_null_bound_projection_without_a_record_is_not_own(self):
        self.assertFalse(self.owns(a_record=None))

    def test_null_bound_projection_with_wrong_a_record_id_is_not_own(self):
        a_record = {
            **self.a_record,
            "work_item_id": "AID-2026-999",
        }

        self.assertFalse(self.owns(a_record=a_record))

    def test_null_bound_projection_with_terminal_a_record_is_not_own(self):
        a_record = {
            **self.a_record,
            "status": "MERGED",
        }

        self.assertFalse(self.owns(a_record=a_record))

    def test_null_bound_projection_without_a_claim_mapping_is_not_own(self):
        a_record = {
            **self.a_record,
            "claim": None,
        }

        self.assertFalse(self.owns(a_record=a_record))

    def test_null_bound_projection_with_conflicting_a_pr_binding_is_not_own(self):
        a_record = {
            **self.a_record,
            "claim": {
                **self.a_record["claim"],
                "pull_request_number": 1818,
            },
        }

        self.assertFalse(self.owns(a_record=a_record))

    def test_null_bound_projection_with_matching_a_pr_binding_is_own(self):
        a_record = {
            **self.a_record,
            "claim": {
                **self.a_record["claim"],
                "pull_request_number": self.pull_request,
            },
        }

        self.assertTrue(self.owns(a_record=a_record))

    def test_null_bound_projection_with_wrong_reservation_ref_is_not_own(self):
        claim = {
            **self.b_claim,
            "reservation": {
                "method": "git-ref",
                "ref": "refs/heads/work-item-claims",
            },
        }

        self.assertFalse(self.owns(claim=claim))

    def test_null_bound_projection_without_reservation_mapping_is_not_own(self):
        claim = {
            **self.b_claim,
            "reservation": None,
        }

        self.assertFalse(self.owns(claim=claim))

    def test_null_bound_projection_from_another_repository_is_not_own(self):
        self.assertFalse(
            self.owns(repository="another-owner/another-repository")
        )

    def test_null_bound_projection_without_pull_request_identity_is_not_own(self):
        self.assertFalse(self.owns(pull_request=None))

    def test_null_bound_projection_without_head_ref_is_not_own(self):
        for head_ref in (None, ""):
            with self.subTest(head_ref=head_ref):
                self.assertFalse(self.owns(head_ref=head_ref))


class TouchedManifestOwnershipTests(unittest.TestCase):
    """Ownership is required only for touched existing manifests in PR mode."""

    def make_existing(self, repo: Path) -> tuple[str, str]:
        base = commit_file(
            repo, RECORD, record("AID-2026-279"), "existing manifest",
        )
        return base, "AID-2026-279"

    def test_non_owner_pr_cannot_modify_shared_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, work_item_id = self.make_existing(repo)
            head = commit_file(
                repo, RECORD, record(work_item_id, "changed"), "modify",
            )
            result, output = check_with_authority(
                repo, base, head,
                a_records={work_item_id: claimed_record(work_item_id, 7)},
                a_claims={work_item_id: "a" * 40},
            )
            self.assertEqual(result, 1, output)
            self.assertIn("WORK_ITEM_MANIFEST_NOT_OWNED", output)

    def test_unclaimed_pr_cannot_modify_legacy_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, work_item_id = self.make_existing(repo)
            head = commit_file(
                repo, RECORD, record(work_item_id, "changed"), "modify",
            )
            result, output = check_with_authority(repo, base, head)
            self.assertEqual(result, 1, output)
            self.assertIn("WORK_ITEM_MANIFEST_NOT_OWNED", output)

    def test_non_owner_pr_cannot_delete_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, work_item_id = self.make_existing(repo)
            head = delete_path(repo, RECORD, "delete")
            result, output = check_with_authority(
                repo, base, head,
                a_records={work_item_id: claimed_record(work_item_id, 7)},
                a_claims={work_item_id: "a" * 40},
            )
            self.assertEqual(result, 1, output)
            self.assertIn("WORK_ITEM_MANIFEST_NOT_OWNED", output)
            self.assertIn("action=D", output)

    def test_rename_requires_old_owner_and_new_allocation(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, old_id = self.make_existing(repo)
            new_id = "AID-2026-280"
            new_path = f"14-ai-development/work-items/{new_id}/manifest.yaml"
            (repo / new_path).parent.mkdir(parents=True, exist_ok=True)
            git(repo, "mv", RECORD, new_path)
            git(repo, "commit", "-m", "rename manifest")
            head = git(repo, "rev-parse", "HEAD")
            sha = "b" * 40
            result, output = check_with_authority(
                repo, base, head,
                a_records={new_id: claimed_record(new_id, 42)},
                a_claims={new_id: sha},
                claims=[allocated_projection(new_id, sha)],
            )
            self.assertEqual(result, 1, output)
            self.assertIn("WORK_ITEM_MANIFEST_NOT_OWNED", output)
            self.assertIn(old_id, output)

    def test_owner_pr_can_modify_its_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, work_item_id = self.make_existing(repo)
            head = commit_file(
                repo, RECORD, record(work_item_id, "changed"), "modify",
            )
            result, output = check_with_authority(
                repo, base, head,
                a_records={work_item_id: claimed_record(work_item_id, 42)},
                a_claims={work_item_id: "a" * 40},
            )
            self.assertEqual(result, 0, output)

    def test_owner_pr_can_delete_its_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, work_item_id = self.make_existing(repo)
            head = delete_path(repo, RECORD, "delete")
            result, output = check_with_authority(
                repo, base, head,
                a_records={work_item_id: claimed_record(work_item_id, 42)},
                a_claims={work_item_id: "a" * 40},
            )
            self.assertEqual(result, 0, output)

    def test_trusted_write_maintainer_can_make_existing_manifest_maintenance_edit(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, work_item_id = self.make_existing(repo)
            head = commit_file(
                repo, RECORD, record(work_item_id, "maintenance"), "maintain",
            )
            result, output = check_with_authority(
                repo, base, head,
                a_records={work_item_id: claimed_record(work_item_id, 7)},
                a_claims={work_item_id: "a" * 40},
                maintenance_authorized=True,
            )
            self.assertEqual(result, 0, output)

    def test_unchanged_manifest_does_not_require_ownership_check(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, _ = self.make_existing(repo)
            result, output = check_with_authority(repo, base, base)
            self.assertEqual(result, 0, output)


class OrphanClaimRefBaselineTests(unittest.TestCase):
    """A claim ref that never carried a record is exempt only when pinned."""

    def read_records(
        self, repo: Path, sha: str, baseline: str
    ) -> tuple[dict, list[str]]:
        path = repo / checker.ORPHAN_BASELINE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(baseline, encoding="utf-8")
        previous = Path.cwd()
        os.chdir(repo)
        try:
            return checker.read_aid_claim_records({"AID-2026-279": sha})
        finally:
            os.chdir(previous)

    def orphan_tip(self, repo: Path) -> str:
        sha = commit_file(repo, "marker.txt", "orphan\n", "orphan tip")
        git(repo, "update-ref", "refs/heads/aid-claims/AID-2026-279", sha)
        return sha

    def test_registered_orphan_ref_is_skipped(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            sha = self.orphan_tip(repo)
            records, problems = self.read_records(
                repo, sha, f"AID-2026-279 {sha}\n"
            )
            self.assertEqual(problems, [])
            self.assertEqual(records, {})

    def test_unregistered_orphan_ref_is_still_invalid(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            sha = self.orphan_tip(repo)
            records, problems = self.read_records(repo, sha, "")
            self.assertEqual(records, {})
            self.assertTrue(
                any("exactly one of records/" in p for p in problems), problems
            )

    def test_orphan_exemption_pinned_to_the_wrong_tip_is_invalid(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            sha = self.orphan_tip(repo)
            records, problems = self.read_records(
                repo, sha, f"AID-2026-279 {'0' * 40}\n"
            )
            self.assertEqual(records, {})
            self.assertTrue(
                any("exactly one of records/" in p for p in problems), problems
            )

    def test_aid_2027_1054_exact_sha_pin_passes_and_wrong_sha_fails_closed(self):
        pinned_sha = "6981b9e68e08f44008cd4b823d2a2f4e0d14cde4"
        baseline = f"AID-2027-1054 {pinned_sha}\n"
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            real_sha = commit_file(repo, "marker.txt", "orphan-1054\n", "orphan 1054")
            git(repo, "update-ref", "refs/heads/aid-claims/AID-2027-1054", real_sha)
            path = repo / checker.ORPHAN_BASELINE
            path.parent.mkdir(parents=True, exist_ok=True)
            previous = Path.cwd()
            os.chdir(repo)
            try:
                # Exact tip SHA pin passes cleanly.
                path.write_text(f"AID-2027-1054 {real_sha}\n", encoding="utf-8")
                records, problems = checker.read_aid_claim_records(
                    {"AID-2027-1054": real_sha}
                )
                self.assertEqual(problems, [])
                self.assertEqual(records, {})

                # Any different tip SHA still fails closed with CLAIM_INVALID.
                path.write_text(baseline, encoding="utf-8")
                self.assertNotEqual(real_sha, pinned_sha)
                records_bad, problems_bad = checker.read_aid_claim_records(
                    {"AID-2027-1054": real_sha}
                )
                self.assertEqual(records_bad, {})
                self.assertTrue(
                    any(
                        "CLAIM_INVALID AID-2027-1054" in p
                        and "exactly one of records/" in p
                        for p in problems_bad
                    ),
                    problems_bad,
                )
            finally:
                os.chdir(previous)



    def test_aid_2027_1066_exact_sha_pin_passes_and_wrong_sha_fails_closed(self):
        pinned_sha = "c72d25639571977d978ce85e9683b10e2ee5b4bd"
        baseline = f"AID-2027-1066 {pinned_sha}\n"
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            real_sha = commit_file(repo, "marker.txt", "orphan-1066\n", "orphan 1066")
            git(repo, "update-ref", "refs/heads/aid-claims/AID-2027-1066", real_sha)
            path = repo / checker.ORPHAN_BASELINE
            path.parent.mkdir(parents=True, exist_ok=True)
            previous = Path.cwd()
            os.chdir(repo)
            try:
                path.write_text(f"AID-2027-1066 {real_sha}\n", encoding="utf-8")
                records, problems = checker.read_aid_claim_records(
                    {"AID-2027-1066": real_sha}
                )
                self.assertEqual(problems, [])
                self.assertEqual(records, {})

                path.write_text(baseline, encoding="utf-8")
                self.assertNotEqual(real_sha, pinned_sha)
                records_bad, problems_bad = checker.read_aid_claim_records(
                    {"AID-2027-1066": real_sha}
                )
                self.assertEqual(records_bad, {})
                self.assertTrue(
                    any(
                        "CLAIM_INVALID AID-2027-1066" in p
                        and "exactly one of records/" in p
                        for p in problems_bad
                    ),
                    problems_bad,
                )
            finally:
                os.chdir(previous)


    def test_production_orphan_baseline_pins_aid_2027_1054_and_1066(self):
        baseline_path = (
            Path(__file__).resolve().parent / "baselines" / "aid-claim-orphan-refs.txt"
        )
        entries = {}
        for raw_line in baseline_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            self.assertEqual(len(parts), 2, f"Malformed baseline entry: {raw_line!r}")
            entries[parts[0]] = parts[1]
        self.assertEqual(
            entries.get("AID-2027-1054"),
            "6981b9e68e08f44008cd4b823d2a2f4e0d14cde4",
        )
        self.assertEqual(
            entries.get("AID-2027-1066"),
            "c72d25639571977d978ce85e9683b10e2ee5b4bd",
        )


class LegacyLowercaseClaimedBaselineTests(unittest.TestCase):
    """Legacy lowercase status: claimed is exempt only when exact SHA is pinned."""

    def read_records(
        self, repo: Path, work_item_id: str, sha: str, baseline: dict[str, str]
    ) -> tuple[dict, list[str]]:
        previous = Path.cwd()
        os.chdir(repo)
        try:
            with unittest.mock.patch.dict(
                checker.LEGACY_LOWERCASE_CLAIMED_BASELINE, baseline, clear=True
            ):
                return checker.read_aid_claim_records({work_item_id: sha})
        finally:
            os.chdir(previous)

    def lowercase_claimed_tip(self, repo: Path, work_item_id: str) -> str:
        record_path = f"scripts/ci/aid-claims/records/{work_item_id}.yaml"
        sha = commit_file(
            repo,
            record_path,
            f"work_item_id: {work_item_id}\nstatus: claimed\npull_request: 17\n",
            "legacy lowercase claimed tip",
        )
        git(repo, "update-ref", f"refs/heads/aid-claims/{work_item_id}", sha)
        return sha

    def test_pinned_lowercase_claimed_ref_is_normalized_and_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            work_item_id = "AID-2027-201"
            sha = self.lowercase_claimed_tip(repo, work_item_id)
            records, problems = self.read_records(
                repo, work_item_id, sha, {work_item_id: sha}
            )
            self.assertEqual(problems, [])
            self.assertEqual(records[work_item_id]["status"], "CLAIMED")

    def test_wrong_sha_for_lowercase_claimed_ref_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            work_item_id = "AID-2027-201"
            sha = self.lowercase_claimed_tip(repo, work_item_id)
            records, problems = self.read_records(
                repo, work_item_id, sha, {work_item_id: "0" * 40}
            )
            self.assertEqual(records, {})
            self.assertTrue(
                any("unknown status 'claimed'" in p for p in problems), problems
            )

    def test_unregistered_lowercase_claimed_ref_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            work_item_id = "AID-2026-279"
            sha = self.lowercase_claimed_tip(repo, work_item_id)
            records, problems = self.read_records(repo, work_item_id, sha, {})
            self.assertEqual(records, {})
            self.assertTrue(
                any("unknown status 'claimed'" in p for p in problems), problems
            )


    def test_pinned_aid_2027_902_lowercase_claimed_ref_is_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            work_item_id = "AID-2027-902"
            sha = self.lowercase_claimed_tip(repo, work_item_id)
            records, problems = self.read_records(
                repo, work_item_id, sha, {work_item_id: sha}
            )
            self.assertEqual(problems, [])
            self.assertEqual(records[work_item_id]["status"], "CLAIMED")

    def test_wrong_sha_for_aid_2027_902_lowercase_claimed_ref_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            work_item_id = "AID-2027-902"
            sha = self.lowercase_claimed_tip(repo, work_item_id)
            records, problems = self.read_records(
                repo, work_item_id, sha, {work_item_id: "1" * 40}
            )
            self.assertEqual(records, {})
            self.assertTrue(
                any("unknown status 'claimed'" in p for p in problems), problems
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
