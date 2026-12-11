"""Per-commit release train verifier delegating receipt validation to receipt_signer."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hmac
import json
import os
import subprocess
from typing import Any, Callable, Mapping, Protocol, Sequence

from scripts.ci.fast_track.receipt_signer import (
    FastTrackReceipt,
    RECEIPT_REF_PREFIX,
    RELEASE_BRANCH_RE as RELEASE_BRANCH_PATTERN,
    ReceiptError,
    SCHEMA_VERSION as SCHEMA_VERSION_V1,
    build_receipt_ref,
    compute_hmac_sha256 as _signer_compute_hmac_sha256,
    compute_payload_sha256 as _signer_compute_payload_sha256,
    parse_utc_timestamp as parse_iso_utc,
    validate_hmac_secret,
    verify_fast_track_receipt,
)

DEFAULT_CONTROLLED_AUTOMERGE_ACTOR_ID = os.environ.get(
    "FAST_TRACK_AUTOMERGE_ACTOR_ID", "41898282"
)

REASON_VERIFIED = "FAST_TRACK_VERIFIED"
REASON_L04_DIRECT_PUSH = "L04_DIRECT_PUSH_OR_UNBOUND_COMMIT"
REASON_L04_DIFF_TAMPERED = "L04_COMMIT_DIFF_TAMPERED"
REASON_L06_NO_RECEIPT = "L06_RECEIPT_NOT_FOUND"
REASON_L06_INVALID_RECEIPT = "L06_INVALID_RECEIPT_PAYLOAD"
REASON_L06_MANUAL_MERGE = "L06_MANUAL_MERGE_FORBIDDEN"
REASON_L06_HMAC_MISMATCH = "L06_HMAC_SIGNATURE_INVALID"
REASON_L01_OWNER_INCOMPLETE = "L01_REQUIRED_OWNERS_INCOMPLETE"
REASON_L07_BRANCH_MISMATCH = "L07_TARGET_BRANCH_MISMATCH"
REASON_L07_REPO_MISMATCH = "L07_REPO_MISMATCH"
REASON_L07_RECEIPT_EXPIRED = "L07_RECEIPT_EXPIRED"
REASON_L07_HEAD_SHA_MISMATCH = "L07_HEAD_SHA_MISMATCH"

_RECEIPT_ERROR_CODE_MAP: dict[str, str] = {
    "WEAK_HMAC_SECRET": REASON_L06_HMAC_MISMATCH,
    "INVALID_SECRET_TYPE": REASON_L06_HMAC_MISMATCH,
    "PAYLOAD_HASH_MISMATCH": REASON_L06_HMAC_MISMATCH,
    "INVALID_HMAC_SIGNATURE": REASON_L06_HMAC_MISMATCH,
    "OWNER_COVERAGE_INCOMPLETE": REASON_L01_OWNER_INCOMPLETE,
    "MISSING_REQUIRED_OWNERS": REASON_L01_OWNER_INCOMPLETE,
    "INVALID_ACK_ENTRY": REASON_L01_OWNER_INCOMPLETE,
    "INVALID_ACK_SHA": REASON_L01_OWNER_INCOMPLETE,
    "ACK_SHA_MISMATCH": REASON_L01_OWNER_INCOMPLETE,
    "MISSING_OWNER_SESSION_ID": REASON_L01_OWNER_INCOMPLETE,
    "ACK_NOT_APPROVED": REASON_L01_OWNER_INCOMPLETE,
    "INVALID_OWNER": REASON_L01_OWNER_INCOMPLETE,
    "REPO_MISMATCH": REASON_L07_REPO_MISMATCH,
    "INVALID_REPO": REASON_L07_REPO_MISMATCH,
    "BASE_BRANCH_MISMATCH": REASON_L07_BRANCH_MISMATCH,
    "INVALID_BASE_BRANCH": REASON_L07_BRANCH_MISMATCH,
    "PR_NUMBER_MISMATCH": REASON_L07_HEAD_SHA_MISMATCH,
    "HEAD_SHA_MISMATCH": REASON_L07_HEAD_SHA_MISMATCH,
    "L07_RECEIPT_EXPIRED": REASON_L07_RECEIPT_EXPIRED,
}


def compute_payload_sha256(payload_dict: Mapping[str, Any]) -> str:
    """Compute canonical payload SHA-256 via receipt_signer."""
    filtered = {
        k: v
        for k, v in payload_dict.items()
        if k not in ("payload_sha256", "hmac_sha256")
    }
    return _signer_compute_payload_sha256(filtered)


def compute_receipt_hmac_from_payload_sha256(
    payload_sha256: str, secret: bytes | str
) -> str:
    """Compute receipt HMAC-SHA256 via receipt_signer (>=32-byte secret enforced)."""
    secret_bytes = validate_hmac_secret(secret)
    return _signer_compute_hmac_sha256(secret_bytes, payload_sha256)


def _map_receipt_error_reason(exc: ReceiptError) -> str:
    if exc.code == "INVALID_SHA40" and "merge_commit_sha" in str(exc):
        return REASON_L04_DIRECT_PUSH
    return _RECEIPT_ERROR_CODE_MAP.get(exc.code, REASON_L06_INVALID_RECEIPT)


@dataclass(frozen=True)
class PullRequestInfo:
    pr_number: int
    head_sha: str
    merged_by_id: str
    base_branch: str = ""
    title: str = ""
    merge_commit_sha: str = ""


@dataclass(frozen=True)
class CommitVerificationResult:
    commit_sha: str
    pr_number: int | None
    verified: bool
    reason_code: str
    detail: str
    head_sha: str | None = None
    target_branch: str | None = None
    receipt_ref: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "commit_sha": self.commit_sha,
            "pr_number": self.pr_number,
            "verified": self.verified,
            "reason_code": self.reason_code,
            "detail": self.detail,
            "head_sha": self.head_sha,
            "target_branch": self.target_branch,
            "receipt_ref": self.receipt_ref,
        }


class TrainGitClient(Protocol):
    def list_first_parent_commits(self, base_ref: str, head_ref: str) -> list[str]:
        ...

    def get_associated_prs(self, commit_sha: str) -> list[PullRequestInfo]:
        ...

    def read_receipt_ref(self, ref_name: str) -> str | None:
        ...

    def compute_patch_id(self, commit_sha: str) -> str:
        ...


class SubprocessGitClient:
    """Git + GitHub CLI adapter using Python standard library subprocess."""

    def __init__(self, repo_dir: str = ".", github_repo: str | None = None) -> None:
        self.repo_dir = repo_dir
        self.github_repo = github_repo or os.environ.get("GITHUB_REPOSITORY", "")

    def _run(
        self, args: Sequence[str], *, input_text: str | None = None, check: bool = True
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            list(args),
            cwd=self.repo_dir,
            input=input_text,
            text=True,
            capture_output=True,
            check=check,
        )

    def list_first_parent_commits(self, base_ref: str, head_ref: str) -> list[str]:
        proc = self._run(
            ["git", "rev-list", "--first-parent", "--reverse", f"{base_ref}..{head_ref}"]
        )
        return [line.strip() for line in proc.stdout.splitlines() if line.strip()]

    def get_associated_prs(self, commit_sha: str) -> list[PullRequestInfo]:
        if not self.github_repo:
            return []
        proc = self._run(
            [
                "gh",
                "api",
                f"repos/{self.github_repo}/commits/{commit_sha}/pulls",
                "-H",
                "Accept: application/vnd.github+json",
            ],
            check=False,
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return []
        raw_prs = json.loads(proc.stdout)
        results: list[PullRequestInfo] = []
        for item in raw_prs:
            if not item.get("merged_at"):
                continue
            merged_by = item.get("merged_by") or {}
            merged_by_id = str(merged_by.get("id") or "")
            if not merged_by_id:
                merged_by_id = self._fetch_pr_merged_by_id(int(item["number"]))
            head = item.get("head") or {}
            base = item.get("base") or {}
            results.append(
                PullRequestInfo(
                    pr_number=int(item["number"]),
                    head_sha=str(head.get("sha") or ""),
                    merged_by_id=merged_by_id,
                    base_branch=str(base.get("ref") or ""),
                    title=str(item.get("title") or ""),
                    merge_commit_sha=str(item.get("merge_commit_sha") or commit_sha),
                )
            )
        return results

    def _fetch_pr_merged_by_id(self, pr_number: int) -> str:
        proc = self._run(
            [
                "gh",
                "api",
                f"repos/{self.github_repo}/pulls/{pr_number}",
                "-H",
                "Accept: application/vnd.github+json",
            ],
            check=False,
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return ""
        pr_data = json.loads(proc.stdout)
        merged_by = pr_data.get("merged_by") or {}
        return str(merged_by.get("id") or "")

    def read_receipt_ref(self, ref_name: str) -> str | None:
        proc = self._run(
            ["git", "show", f"{ref_name}:receipt.json"], check=False
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return None
        return proc.stdout

    def compute_patch_id(self, commit_sha: str) -> str:
        # `-m --first-parent` handles both single-parent squash commits and merge
        # commits consistently against the first parent (the target train branch).
        show_proc = self._run(
            [
                "git",
                "diff-tree",
                "--no-commit-id",
                "-p",
                "-m",
                "--first-parent",
                "--binary",
                commit_sha,
            ]
        )
        patch_proc = self._run(
            ["git", "patch-id", "--stable"], input_text=show_proc.stdout
        )
        output = patch_proc.stdout.strip()
        if not output:
            return ""
        return output.split()[0]


class TrainCommitVerifier:
    """Verifies release train commits at per-commit granularity with fail-closed semantics."""

    def __init__(
        self,
        git_client: TrainGitClient,
        hmac_secret: bytes | str,
        controlled_automerge_actor_id: str = DEFAULT_CONTROLLED_AUTOMERGE_ACTOR_ID,
        expected_repo: str = "",
        now_provider: Callable[[], datetime] | None = None,
    ) -> None:
        self.git_client = git_client
        self.hmac_secret = (
            hmac_secret.encode("utf-8") if isinstance(hmac_secret, str) else hmac_secret
        )
        self.controlled_automerge_actor_id = str(controlled_automerge_actor_id).strip()
        self.expected_repo = (
            expected_repo.strip() or os.environ.get("GITHUB_REPOSITORY", "").strip()
        )
        self.now_provider = now_provider or (lambda: datetime.now(timezone.utc))

    def verify_train(
        self, base_ref: str, head_ref: str, target_branch: str
    ) -> list[CommitVerificationResult]:
        commits = self.git_client.list_first_parent_commits(base_ref, head_ref)
        return [self.verify_commit(commit_sha, target_branch) for commit_sha in commits]

    def verify_commit(
        self, commit_sha: str, target_branch: str
    ) -> CommitVerificationResult:
        prs = self.git_client.get_associated_prs(commit_sha)
        if len(prs) == 0:
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=None,
                verified=False,
                reason_code=REASON_L04_DIRECT_PUSH,
                detail="Commit has no associated merged PR (direct push or unbound commit).",
                target_branch=target_branch,
            )
        if len(prs) > 1:
            pr_nums = ", ".join(f"#{p.pr_number}" for p in prs)
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=None,
                verified=False,
                reason_code=REASON_L04_DIRECT_PUSH,
                detail=f"Commit maps to multiple merged PRs ({pr_nums}); ambiguous provenance.",
                target_branch=target_branch,
            )

        pr = prs[0]
        receipt_ref = build_receipt_ref(pr.pr_number, pr.head_sha)

        if (
            not pr.merged_by_id
            or not self.controlled_automerge_actor_id
            or pr.merged_by_id != self.controlled_automerge_actor_id
        ):
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=pr.pr_number,
                verified=False,
                reason_code=REASON_L06_MANUAL_MERGE,
                detail=(
                    f"PR #{pr.pr_number} merged_by_id={pr.merged_by_id!r} does not match "
                    f"CONTROLLED_AUTOMERGE_ACTOR_ID={self.controlled_automerge_actor_id!r}."
                ),
                head_sha=pr.head_sha,
                target_branch=target_branch,
                receipt_ref=receipt_ref,
            )

        if not self.expected_repo:
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=pr.pr_number,
                verified=False,
                reason_code=REASON_L07_REPO_MISMATCH,
                detail="expected_repo is not configured; fail-closed.",
                head_sha=pr.head_sha,
                target_branch=target_branch,
                receipt_ref=receipt_ref,
            )

        if not RELEASE_BRANCH_PATTERN.fullmatch(target_branch):
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=pr.pr_number,
                verified=False,
                reason_code=REASON_L07_BRANCH_MISMATCH,
                detail=f"Invalid target_branch={target_branch!r}; expected ^release/YYYY-MM-DD$.",
                head_sha=pr.head_sha,
                target_branch=target_branch,
                receipt_ref=receipt_ref,
            )

        raw_receipt = self.git_client.read_receipt_ref(receipt_ref)
        if raw_receipt is None or not raw_receipt.strip():
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=pr.pr_number,
                verified=False,
                reason_code=REASON_L06_NO_RECEIPT,
                detail=f"No fast-track receipt found at {receipt_ref}.",
                head_sha=pr.head_sha,
                target_branch=target_branch,
                receipt_ref=receipt_ref,
            )

        now_utc = self.now_provider()
        if now_utc.tzinfo is None:
            now_utc = now_utc.replace(tzinfo=timezone.utc)
        else:
            now_utc = now_utc.astimezone(timezone.utc)

        try:
            receipt: FastTrackReceipt = verify_fast_track_receipt(
                raw_receipt,
                secret=self.hmac_secret,
                now=now_utc,
                expected_repo=self.expected_repo,
                expected_base_branch=target_branch,
                expected_pr_number=pr.pr_number,
                expected_head_sha=pr.head_sha,
            )
        except ReceiptError as exc:
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=pr.pr_number,
                verified=False,
                reason_code=_map_receipt_error_reason(exc),
                detail=f"Receipt verification failed for {receipt_ref}: {exc}",
                head_sha=pr.head_sha,
                target_branch=target_branch,
                receipt_ref=receipt_ref,
            )

        if receipt.automerge_actor_id != self.controlled_automerge_actor_id:
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=pr.pr_number,
                verified=False,
                reason_code=REASON_L06_MANUAL_MERGE,
                detail=(
                    f"Receipt automerge_actor_id={receipt.automerge_actor_id!r} does not match "
                    f"CONTROLLED_AUTOMERGE_ACTOR_ID={self.controlled_automerge_actor_id!r}."
                ),
                head_sha=pr.head_sha,
                target_branch=target_branch,
                receipt_ref=receipt_ref,
            )

        if receipt.merge_commit_sha.lower() != commit_sha.lower():
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=pr.pr_number,
                verified=False,
                reason_code=REASON_L04_DIRECT_PUSH,
                detail=(
                    f"Receipt merge_commit_sha={receipt.merge_commit_sha!r} does not match "
                    f"scanned commit {commit_sha!r}; receipt replay or direct push."
                ),
                head_sha=pr.head_sha,
                target_branch=target_branch,
                receipt_ref=receipt_ref,
            )

        actual_patch_id = self.git_client.compute_patch_id(commit_sha)
        if not actual_patch_id or not hmac.compare_digest(
            actual_patch_id, receipt.expected_patch_id
        ):
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=pr.pr_number,
                verified=False,
                reason_code=REASON_L04_DIFF_TAMPERED,
                detail=(
                    f"Commit patch-id {actual_patch_id!r} != receipt expected_patch_id "
                    f"{receipt.expected_patch_id!r}."
                ),
                head_sha=pr.head_sha,
                target_branch=target_branch,
                receipt_ref=receipt_ref,
            )

        return CommitVerificationResult(
            commit_sha=commit_sha,
            pr_number=pr.pr_number,
            verified=True,
            reason_code=REASON_VERIFIED,
            detail=f"PR #{pr.pr_number} verified for fast-track owner review exemption.",
            head_sha=pr.head_sha,
            target_branch=target_branch,
            receipt_ref=receipt_ref,
        )
