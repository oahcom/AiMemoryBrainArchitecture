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

_CI_DIR = str(Path(__file__).resolve().parent)
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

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

class _UniquenessTestBase(unittest.TestCase):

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
