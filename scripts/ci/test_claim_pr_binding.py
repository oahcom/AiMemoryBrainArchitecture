#!/usr/bin/env python3
"""The eleven rows of the append-only claim -> pull-request binding protocol.

The protocol's contract:

  * the A claim record (``refs/heads/aid-claims/<AID>``) is create-only and is
    never rewritten; ``pull_request_number: null`` stays the historical fact
    "no pull request existed at claim time";
  * a pull request is authorised by a *second* record,
    ``refs/heads/aid-claim-bindings/<AID>``, created once, whose commit parent is
    the exact A ref object SHA it cites;
  * the checker accepts a binding only when the record is complete, addressed to
    this claim, parented on the claim commit, addressed to this pull request and
    repository, branch-consistent with the claim, and unexpired;
  * with no binding the pre-binding verdict is unchanged, byte for byte.

Rows 1-10 exercise the writer and the checker against real Git objects in a
throwaway repository and bare "remote". Row 11 pins the regression: the old
decision function and the old ``AID_ALREADY_CLAIMED`` line are reproduced
verbatim and compared.

Run: python scripts/ci/test_claim_pr_binding.py
"""
from __future__ import annotations

import datetime as dt
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import check_work_item_uniqueness as checker  # noqa: E402
import claim_pr_binding as binder  # noqa: E402

SCRIPT = HERE / "check_work_item_uniqueness.py"
AID = "AID-2026-471"
OTHER_AID = "AID-2026-472"
REPOSITORY = "oahcom/AiMemoryBrainArchitecture"
ISSUE = 1845
PR = 1848
OTHER_PR = 1849
BRANCH = "fix/aid-2026-471-pr-binding"
LEDGER = "14-ai-development/work-items/registry/work-item-claims.yaml"
MANIFEST = f"14-ai-development/work-items/{AID}/manifest.yaml"
CLAIM_PATH = f"scripts/ci/aid-claims/records/{AID}.yaml"
BINDING_PATH = f"scripts/ci/aid-claim-bindings/{AID}.yaml"
BINDING_REF = f"refs/heads/aid-claim-bindings/{AID}"
CLAIM_REF = f"refs/heads/aid-claims/{AID}"


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=str(repo),
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout.strip()


def git_try(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def write(repo: Path, path: str, text: str) -> None:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def commit_file(repo: Path, path: str, text: str, message: str) -> str:
    write(repo, path, text)
    git(repo, "add", path)
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def init_repo(root: Path) -> Path:
    repo = root / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.email", "binding-test@example.invalid")
    git(repo, "config", "user.name", "Binding Test")
    git(repo, "config", "commit.gpgsign", "false")
    return repo


def init_bare(root: Path) -> Path:
    bare = root / "claims.git"
    git(root, "init", "--bare", "-q", str(bare))
    return bare


def scratch_repo(root: Path, name: str) -> Path:
    """A throwaway repository used to author a commit pushed to the bare remote."""
    repo = root / name
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.email", "binding-test@example.invalid")
    git(repo, "config", "user.name", "Binding Test")
    git(repo, "config", "commit.gpgsign", "false")
    return repo


def claim_record_text(
    *,
    work_item_id: str = AID,
    pull_request: int | None = None,
    source_branch: str = BRANCH,
    issue_number: int | None = ISSUE,
    expires_days: int = 14,
) -> str:
    created = dt.datetime(2026, 11, 30, 16, 39, 50, tzinfo=dt.timezone.utc)
    expires = created + dt.timedelta(days=expires_days)
    if expires_days < 0:
        expires = created - dt.timedelta(days=1)
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    return (
        "schema_version: 1\n"
        f"work_item_id: {work_item_id}\n"
        "status: CLAIMED\n"
        "\n"
        "claim:\n"
        "  principal: oahcom\n"
        "  actor: oahcom\n"
        f"  issue_number: {issue_number if issue_number is not None else 'null'}\n"
        f"  pull_request_number: {pull_request if pull_request is not None else 'null'}\n"
        f"  source_branch: {source_branch}\n"
        f'  created_at: "{created.strftime(fmt)}"\n'
        f'  expires_at: "{expires.strftime(fmt)}"\n'
        '  nonce: "00112233445566778899aabbccddeeff"\n'
        "\n"
        "target:\n"
        f"  manifest_path: {MANIFEST}\n"
        "\n"
        "provenance:\n"
        "  kind: live_claim\n"
        f"  claim_ref: {CLAIM_REF}\n"
        "  claim_commit: SELF\n"
        "  claim_commit_derivation: ref_object_sha\n"
    )


def ledger_text(claim_sha: str) -> str:
    """The B projection row; the ledger never allocates, it only projects."""
    return (
        "schema_version: 1\n"
        "claims:\n"
        f"  - work_item_id: {AID}\n"
        "    status: CLAIMED\n"
        f"    repository: {REPOSITORY}\n"
        "    pull_request: null\n"
        "    owner_work_item: " + AID + "\n"
        "    claimed_at: '2026-11-30T16:39:50Z'\n"
        "    updated_at: '2026-11-30T16:39:50Z'\n"
        "    reservation:\n"
        "      method: projection\n"
        f"      ref: {CLAIM_REF}\n"
        f"      ref_commit_sha: {claim_sha}\n"
    )


class Fixture:
    """One candidate repository, one bare claim remote, one A claim."""

    counter = 0

    def __init__(self, root: Path) -> None:
        self.root = root
        self.repo = init_repo(root)
        self.bare = init_bare(root)
        git(self.repo, "remote", "add", "origin", str(self.bare))
        self.base = commit_file(self.repo, "README.md", "base\n", "base")

    def scratch(self, label: str) -> Path:
        Fixture.counter += 1
        repo = scratch_repo(self.root, f"{label}-{Fixture.counter}")
        git(repo, "remote", "add", "origin", str(self.bare))
        return repo

    def author_claim(self, *, text: str | None = None, message: str = "claim") -> str:
        scratch = self.scratch("claim")
        sha = commit_file(
            scratch, CLAIM_PATH, text or claim_record_text(), message
        )
        git(scratch, "push", "origin", f"{sha}:{CLAIM_REF}")
        return sha

    def move_claim(self, *, text: str) -> str:
        """Replace the A ref: the tampering row only; the writer never does this."""
        scratch = self.scratch("reclaim")
        sha = commit_file(scratch, CLAIM_PATH, text, "replace claim")
        git(scratch, "push", "--force", "origin", f"{sha}:{CLAIM_REF}")
        return sha

    def author_ledger(self, claim_sha: str, *, force: bool = False) -> str:
        scratch = self.scratch("ledger")
        sha = commit_file(scratch, LEDGER, ledger_text(claim_sha), "ledger")
        git(
            scratch,
            "push",
            *(["--force"] if force else []),
            "origin",
            f"{sha}:refs/heads/work-item-claims",
        )
        git(
            self.repo,
            "fetch",
            "origin",
            "+refs/heads/work-item-claims:refs/remotes/origin/work-item-claims",
        )
        return sha

    def author_candidate(self) -> str:
        head = commit_file(
            self.repo,
            MANIFEST,
            f"work_item_id: {AID}\ntitle: pr binding protocol\n",
            "introduce work item",
        )
        return head

    def bind(self, *, pull_request: int = PR, facts=None, now=None):
        return binder.bind(
            work_item_id=AID,
            pull_request=pull_request,
            repository=REPOSITORY,
            facts=facts if facts is not None else pr_facts(),
            remote="origin",
            now=now,
            cwd=str(self.repo),
        )

    def binding_ref_sha(self) -> str | None:
        return binder.remote_ref("origin", BINDING_REF, cwd=str(self.repo))

    def forge_binding(
        self,
        *,
        text: str,
        parent: str,
        message: str = "hand-built binding",
    ) -> str:
        """A binding ref that the controlled writer would never have produced."""
        if git_try(self.repo, "cat-file", "-e", parent).returncode:
            binder.fetch_into(
                "origin",
                CLAIM_REF,
                binder.WORK_REF_PREFIX + AID,
                cwd=str(self.repo),
            )
        sha = binder.write_binding_commit(
            claim_record_sha=parent,
            path=BINDING_PATH,
            text=text,
            message=message,
            actor="intruder",
            bound_at=dt.datetime(2026, 12, 1, 0, 0, 0, tzinfo=dt.timezone.utc),
            cwd=str(self.repo),
        )
        git(self.repo, "push", "origin", f"{sha}:{BINDING_REF}")
        return sha

    def run_checker(self, head: str, *extra: str) -> subprocess.CompletedProcess[str]:
        args = [
            sys.executable,
            str(SCRIPT),
            "--base",
            self.base,
            "--head",
            head,
            "--registry-ref",
            "refs/remotes/origin/work-item-claims",
            "--remote",
            "origin",
        ]
        args += list(extra)
        result = subprocess.run(
            args,
            cwd=str(self.repo),
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        print("$ " + " ".join(args[-6:]), flush=True)
        print(result.stdout.strip(), flush=True)
        return result


def pr_facts(
    *,
    number: int = PR,
    repository: str = REPOSITORY,
    head_repository: str = REPOSITORY,
    head_branch: str = BRANCH,
    state: str = "OPEN",
    closing_issues: tuple[int, ...] = (ISSUE,),
):
    def facts(_number: int) -> dict:
        return {
            "number": number,
            "state": state,
            "head_branch": head_branch,
            "head_repository": head_repository,
            "repository": repository,
            "closing_issues": list(closing_issues),
            "viewer": "oahcom",
        }

    return facts


def pr_missing(_number: int):
    return None


def binding_text(
    *,
    claim_sha: str,
    pull_request: int = PR,
    repository: str = REPOSITORY,
    source_branch: str = BRANCH,
    issue_number: int = ISSUE,
    drop: tuple[str, ...] = (),
    claim_ref: str = CLAIM_REF,
) -> str:
    fields = [
        ("schema_version", 1),
        ("kind", "pr_binding"),
        ("work_item_id", AID),
        ("claim_ref", claim_ref),
        ("claim_record_sha", claim_sha),
        ("pull_request_number", pull_request),
        ("repository", repository),
        ("source_branch", source_branch),
        ("bound_at", '"2026-12-01T00:00:00Z"'),
        ("actor", "oahcom"),
        ("issue_number", issue_number),
    ]
    return "".join(
        f"{name}: {value}\n" for name, value in fields if name not in drop
    )


def legacy_a_claim_authorises(record: dict, pull_request: int | None) -> bool:
    """Verbatim copy of the pre-binding decision (row 11's oracle)."""
    if record.get("status") != "CLAIMED":
        return False
    if pull_request is None:
        return True
    claim = record.get("claim")
    return isinstance(claim, dict) and claim.get("pull_request_number") == pull_request


class BindingProtocolTests(unittest.TestCase):
    maxDiff = None

    def assertBound(self, report: dict, code: int) -> None:
        self.assertEqual(code, 0, report)
        self.assertIn(report["result"], {"BOUND", "IDEMPOTENT"}, report)

    def assertRefused(self, report: dict, code: int, expected: str) -> None:
        self.assertEqual(code, 1, report)
        self.assertEqual(report["result"], "REFUSED", report)
        self.assertEqual(report["code"], expected, report)

    def test_01_bind_unbound_claim_then_checker_authorises(self):
        with tempfile.TemporaryDirectory() as temp:
            fx = Fixture(Path(temp))
            head = fx.author_candidate()
            claim_sha = fx.author_claim()
            fx.author_ledger(claim_sha)

            # The repository really is a remote: the claim ref is readable.
            self.assertEqual(
                binder.remote_ref("origin", CLAIM_REF, cwd=str(fx.repo)), claim_sha
            )

            code, report = fx.bind()
            self.assertBound(report, code)
            self.assertEqual(report["result"], "BOUND")
            self.assertEqual(report["claim_record_sha"], claim_sha)
            self.assertEqual(report["issue_number"], ISSUE)
            self.assertEqual(report["source_branch"], BRANCH)

            # The A claim record was not touched by the binding.
            self.assertEqual(
                binder.remote_ref("origin", CLAIM_REF, cwd=str(fx.repo)), claim_sha
            )
            claimed = binder.read_yaml_at(claim_sha, CLAIM_PATH, cwd=str(fx.repo))
            self.assertIsNone(claimed["claim"]["pull_request_number"])

            result = fx.run_checker(
                head,
                "--pull-request",
                str(PR),
                "--repository",
                REPOSITORY,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("PASS", result.stdout)
            self.assertIn("bindings=1", result.stdout)

    def test_02_repeating_the_same_binding_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            fx = Fixture(Path(temp))
            head = fx.author_candidate()
            claim_sha = fx.author_claim()
            fx.author_ledger(claim_sha)

            first_code, first = fx.bind()
            self.assertBound(first, first_code)
            first_sha = fx.binding_ref_sha()
            self.assertIsNotNone(first_sha)

            second_code, second = fx.bind(
                now=dt.datetime(2026, 12, 2, 0, 0, 0, tzinfo=dt.timezone.utc)
            )
            self.assertBound(second, second_code)
            self.assertEqual(second["result"], "IDEMPOTENT")
            self.assertEqual(second["existing_binding_sha"], first_sha)
            self.assertEqual(fx.binding_ref_sha(), first_sha)

            listing = git(fx.repo, "ls-remote", "--heads", "origin", BINDING_REF)
            self.assertEqual(len(listing.splitlines()), 1, listing)

            result = fx.run_checker(
                head, "--pull-request", str(PR), "--repository", REPOSITORY
            )
            self.assertEqual(result.returncode, 0, result.stdout)

    def test_03_second_binding_to_another_pull_request_is_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            fx = Fixture(Path(temp))
            head = fx.author_candidate()
            claim_sha = fx.author_claim()
            fx.author_ledger(claim_sha)

            code, _ = fx.bind()
            self.assertBound(_, code)
            first_sha = fx.binding_ref_sha()

            code, report = fx.bind(
                pull_request=OTHER_PR, facts=pr_facts(number=OTHER_PR)
            )
            self.assertRefused(report, code, "ALREADY_BOUND")
            self.assertEqual(fx.binding_ref_sha(), first_sha)

            result = fx.run_checker(
                head, "--pull-request", str(OTHER_PR), "--repository", REPOSITORY
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("AID_ALREADY_CLAIMED", result.stdout)
            self.assertNotIn("PASS", result.stdout)

    def test_04_expired_claim_cannot_be_bound(self):
        with tempfile.TemporaryDirectory() as temp:
            fx = Fixture(Path(temp))
            head = fx.author_candidate()
            claim_sha = fx.author_claim(text=claim_record_text(expires_days=-1))
            fx.author_ledger(claim_sha)

            code, report = fx.bind()
            self.assertRefused(report, code, "CLAIM_EXPIRED")
            self.assertIsNone(fx.binding_ref_sha())

            # A binding that already exists for an expired claim is not an
            # authorisation either.
            fx.forge_binding(
                text=binding_text(claim_sha=claim_sha),
                parent=claim_sha,
            )
            result = fx.run_checker(
                head, "--pull-request", str(PR), "--repository", REPOSITORY
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("CLAIM_BINDING_INVALID", result.stdout)
            self.assertIn("expired", result.stdout)
            self.assertNotIn("PASS", result.stdout)

    def test_05_repository_mismatch_is_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            fx = Fixture(Path(temp))
            head = fx.author_candidate()
            claim_sha = fx.author_claim()
            fx.author_ledger(claim_sha)

            code, report = fx.bind(
                facts=pr_facts(repository="other/repository")
            )
            self.assertRefused(report, code, "PULL_REQUEST_REPOSITORY_MISMATCH")
            self.assertIsNone(fx.binding_ref_sha())

            code, report = fx.bind(facts=pr_facts(head_repository="fork/repository"))
            self.assertRefused(
                report, code, "PULL_REQUEST_HEAD_REPOSITORY_MISMATCH"
            )

            # A binding whose repository field names another repository cannot
            # authorise this one, even with the right pull request number.
            fx.forge_binding(
                text=binding_text(claim_sha=claim_sha, repository="other/repository"),
                parent=claim_sha,
            )
            result = fx.run_checker(
                head, "--pull-request", str(PR), "--repository", REPOSITORY
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("repository is 'other/repository'", result.stdout)
            self.assertNotIn("PASS", result.stdout)

    def test_06_branch_mismatch_is_refused_and_branch_name_is_not_authority(self):
        with tempfile.TemporaryDirectory() as temp:
            fx = Fixture(Path(temp))
            head = fx.author_candidate()
            claim_sha = fx.author_claim()
            fx.author_ledger(claim_sha)

            code, report = fx.bind(facts=pr_facts(head_branch="someone-elses-branch"))
            self.assertRefused(report, code, "SOURCE_BRANCH_MISMATCH")
            self.assertIsNone(fx.binding_ref_sha())

            # The same branch name on a pull request the claim is not bound to
            # is not authorisation: the branch is not the pull request identity.
            code, _ = fx.bind()
            self.assertBound(_, code)
            result = fx.run_checker(
                head, "--pull-request", str(OTHER_PR), "--repository", REPOSITORY
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("CLAIM_BINDING_INVALID", result.stdout)
            self.assertIn("this change is 1849", result.stdout)
            self.assertNotIn("PASS", result.stdout)

    def test_07_missing_pull_request_is_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            fx = Fixture(Path(temp))
            fx.author_candidate()
            claim_sha = fx.author_claim()
            fx.author_ledger(claim_sha)

            code, report = fx.bind(facts=pr_missing)
            self.assertRefused(report, code, "PULL_REQUEST_NOT_FOUND")
            self.assertIsNone(fx.binding_ref_sha())

    def test_08_forged_binding_is_rejected_and_never_becomes_pass(self):
        with tempfile.TemporaryDirectory() as temp:
            head_a = None
            # (a) a record missing a required field
            with tempfile.TemporaryDirectory() as temp:
                fx = Fixture(Path(temp))
                head_a = fx.author_candidate()
                claim_sha = fx.author_claim()
                fx.author_ledger(claim_sha)
                fx.forge_binding(
                    text=binding_text(claim_sha=claim_sha, drop=("actor",)),
                    parent=claim_sha,
                )
                result = fx.run_checker(
                    head_a, "--pull-request", str(PR), "--repository", REPOSITORY
                )
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("CLAIM_BINDING_INVALID", result.stdout)
                self.assertIn("actor is missing", result.stdout)
                self.assertNotIn("PASS", result.stdout)

            # (b) a complete record whose commit is not parented on the claim
            with tempfile.TemporaryDirectory() as temp:
                fx = Fixture(Path(temp))
                head = fx.author_candidate()
                claim_sha = fx.author_claim()
                fx.author_ledger(claim_sha)
                fx.forge_binding(
                    text=binding_text(claim_sha=claim_sha),
                    parent=fx.base,
                )
                result = fx.run_checker(
                    head, "--pull-request", str(PR), "--repository", REPOSITORY
                )
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("expected exactly", result.stdout)
                self.assertNotIn("PASS", result.stdout)

            # (c) a record addressed to a different claim ref
            with tempfile.TemporaryDirectory() as temp:
                fx = Fixture(Path(temp))
                head = fx.author_candidate()
                claim_sha = fx.author_claim()
                fx.author_ledger(claim_sha)
                fx.forge_binding(
                    text=binding_text(
                        claim_sha=claim_sha,
                        claim_ref=f"refs/heads/aid-claims/{OTHER_AID}",
                    ),
                    parent=claim_sha,
                )
                result = fx.run_checker(
                    head, "--pull-request", str(PR), "--repository", REPOSITORY
                )
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("claim_ref is", result.stdout)
                self.assertNotIn("PASS", result.stdout)

    def test_09_claim_record_sha_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            fx = Fixture(Path(temp))
            head = fx.author_candidate()
            claim_sha = fx.author_claim()
            fx.author_ledger(claim_sha)
            code, _ = fx.bind()
            self.assertBound(_, code)

            # Tamper with the A ref: same id, different record content. The
            # projection is moved with it so the binding check is the one under
            # test, not the A/B projection check.
            moved = fx.move_claim(text=claim_record_text(source_branch="evil/branch"))
            self.assertNotEqual(moved, claim_sha)
            fx.author_ledger(moved, force=True)

            result = fx.run_checker(
                head, "--pull-request", str(PR), "--repository", REPOSITORY
            )
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn("CLAIM_BINDING_INVALID", result.stdout)
            self.assertIn("claim_record_sha is", result.stdout)
            self.assertNotIn("PASS", result.stdout)

    def test_10_pull_request_without_a_real_issue_link_is_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            fx = Fixture(Path(temp))
            fx.author_candidate()
            claim_sha = fx.author_claim()
            fx.author_ledger(claim_sha)

            code, report = fx.bind(facts=pr_facts(closing_issues=()))
            self.assertRefused(report, code, "ISSUE_NOT_LINKED")
            self.assertIsNone(fx.binding_ref_sha())

            # A claim that records no issue cannot prove the link either.
            with tempfile.TemporaryDirectory() as temp2:
                fx2 = Fixture(Path(temp2))
                fx2.author_candidate()
                claim_sha2 = fx2.author_claim(
                    text=claim_record_text(issue_number=None)
                )
                fx2.author_ledger(claim_sha2)
                code, report = fx2.bind()
                self.assertRefused(report, code, "CLAIM_HAS_NO_ISSUE")
                self.assertIsNone(fx2.binding_ref_sha())

    def test_11_no_binding_keeps_the_pre_binding_verdict(self):
        # The decision function is unchanged when no binding is validated.
        records = [
            {"status": "CLAIMED", "claim": {"pull_request_number": None}},
            {"status": "CLAIMED", "claim": {"pull_request_number": 7}},
            {"status": "CLAIMED", "claim": {}},
            {"status": "CLAIMED", "claim": None},
            {"status": "CLAIMED"},
            {"status": "MERGED", "claim": {"pull_request_number": 7}},
            {"status": "ABANDONED", "claim": {"pull_request_number": None}},
            {"status": "EXPIRED"},
        ]
        for record in records:
            for pull_request in (None, 7, 8):
                self.assertEqual(
                    checker.a_claim_authorises(record, pull_request),
                    legacy_a_claim_authorises(record, pull_request),
                    f"{record!r} {pull_request!r}",
                )
                self.assertFalse(
                    checker.a_claim_authorises(record, pull_request, False)
                    ^ legacy_a_claim_authorises(record, pull_request)
                )

        # The verdict and the message are unchanged end to end.
        with tempfile.TemporaryDirectory() as temp:
            fx = Fixture(Path(temp))
            head = fx.author_candidate()
            claim_sha = fx.author_claim()
            fx.author_ledger(claim_sha)

            result = fx.run_checker(
                head, "--pull-request", str(PR), "--repository", REPOSITORY
            )
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn(
                f"VIOLATION: AID_ALREADY_CLAIMED {AID} is claimed by {CLAIM_REF} "
                "(pull request None); only the claiming pull request may "
                "introduce the record",
                result.stdout,
            )
            self.assertIn("bindings=0", result.stdout)
            self.assertNotIn("CLAIM_BINDING_INVALID", result.stdout)
            self.assertNotIn("PASS", result.stdout)

            # The same change with the binding is the only difference.
            code, _ = fx.bind()
            self.assertBound(_, code)
            again = fx.run_checker(
                head, "--pull-request", str(PR), "--repository", REPOSITORY
            )
            self.assertEqual(again.returncode, 0, again.stdout)
            self.assertIn("PASS", again.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
