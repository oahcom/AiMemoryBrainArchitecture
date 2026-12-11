from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import hmac
import json
import os
import re
import subprocess
from typing import Any, Callable, Mapping, Protocol, Sequence

try:
    from .owner_ack_models import normalize_hmac_secret_bytes
except ImportError:  # pragma: no cover - direct script execution fallback
    from owner_ack_models import normalize_hmac_secret_bytes  # type: ignore[no-redef]

SCHEMA_VERSION_V1 = "aimba.fast_track.receipt.v1"
DEFAULT_CONTROLLED_AUTOMERGE_ACTOR_ID = os.environ.get(
    "FAST_TRACK_AUTOMERGE_ACTOR_ID", "41898282"
)
RELEASE_BRANCH_PATTERN = re.compile(r"^release/\d{4}-\d{2}-\d{2}$")
RECEIPT_REF_PREFIX = "refs/fast-track/receipts"

REQUIRED_RECEIPT_FIELDS = (
    "schema_version",
    "repo",
    "base_branch",
    "pr_number",
    "head_sha",
    "merge_commit_sha",
    "expected_patch_id",
    "worker_session_id",
    "required_owners",
    "acks",
    "automerge_actor_id",
    "issued_at",
    "expires_at",
    "payload_sha256",
    "hmac_sha256",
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


def parse_iso_utc(value: str) -> datetime:
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _normalize_owner(owner: str) -> str:
    s = str(owner).strip().lstrip("@").lower()
    return s[6:] if s.startswith("owner:") else s

def _normalize_owners(owners: Sequence[str]) -> tuple[str, ...]:
    seen: set[str] = set()
    ordered: list[str] = []
    for owner in owners:
        cleaned = _normalize_owner(owner)
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            ordered.append(cleaned)
    return tuple(ordered)


def extract_approved_ack_owners(
    acks: Sequence[Any], expected_head_sha: str
) -> tuple[str, ...]:
    """Return owners from ACK records that satisfy L-01/L-02.

    Only mapping ACK records are accepted. Each record must carry an owner
    identifier, a head_sha equal to the receipt head_sha, a non-empty
    owner_session_id, and approved is True. Anything else is not an approval
    and therefore cannot cover a required owner.
    """
    approved: list[str] = []
    seen: set[str] = set()
    for ack in acks:
        if not isinstance(ack, Mapping):
            continue
        if ack.get("approved") is not True:
            continue
        ack_head = ack.get("head_sha")
        if not isinstance(ack_head, str) or ack_head.lower() != expected_head_sha.lower():
            continue
        owner_session_id = ack.get("owner_session_id")
        if not isinstance(owner_session_id, str) or not owner_session_id.strip():
            continue
        owner = ""
        for key in ("owner", "login", "actor", "reviewer"):
            candidate = ack.get(key)
            if isinstance(candidate, str) and candidate.strip():
                owner = _normalize_owner(candidate)
                break
        if owner and owner not in seen:
            seen.add(owner)
            approved.append(owner)
    return tuple(approved)


def canonicalize_payload_dict(payload_dict: Mapping[str, Any]) -> bytes:
    filtered = {
        k: v
        for k, v in payload_dict.items()
        if k not in ("payload_sha256", "hmac_sha256")
    }
    return json.dumps(
        filtered, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def compute_payload_sha256(payload_dict: Mapping[str, Any]) -> str:
    return hashlib.sha256(canonicalize_payload_dict(payload_dict)).hexdigest()


def compute_receipt_hmac_from_payload_sha256(
    payload_sha256: str, secret: bytes | str
) -> str:
    secret_bytes = normalize_hmac_secret_bytes(secret)
    return hmac.new(
        secret_bytes, payload_sha256.encode("ascii"), hashlib.sha256
    ).hexdigest()


@dataclass(frozen=True)
class PullRequestInfo:
    pr_number: int
    head_sha: str
    merged_by_id: str
    base_branch: str = ""
    title: str = ""
    merge_commit_sha: str = ""


@dataclass(frozen=True)
class FastTrackReceipt:
    schema_version: str
    repo: str
    base_branch: str
    pr_number: int
    head_sha: str
    merge_commit_sha: str
    expected_patch_id: str
    worker_session_id: str
    required_owners: tuple[str, ...]
    acks: tuple[Any, ...]
    automerge_actor_id: str
    issued_at: str
    expires_at: str
    payload_sha256: str
    hmac_sha256: str
    raw_payload: Mapping[str, Any]

    def approved_owners(self) -> tuple[str, ...]:
        return extract_approved_ack_owners(self.acks, self.head_sha)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> FastTrackReceipt:
        for field_name in REQUIRED_RECEIPT_FIELDS:
            if field_name not in data:
                raise ValueError(f"Missing required receipt field: {field_name}")

        schema_version = str(data["schema_version"]).strip()
        if schema_version != SCHEMA_VERSION_V1:
            raise ValueError(
                f"Unsupported schema_version={schema_version!r}, expected {SCHEMA_VERSION_V1!r}"
            )

        pr_number = int(data["pr_number"])
        if pr_number <= 0:
            raise ValueError("pr_number must be positive")

        required_owners_raw = data["required_owners"]
        acks_raw = data["acks"]
        if not isinstance(required_owners_raw, (list, tuple)) or not isinstance(
            acks_raw, (list, tuple)
        ):
            raise ValueError("required_owners and acks must be lists")

        payload_dict = {
            k: v for k, v in data.items() if k not in ("payload_sha256", "hmac_sha256")
        }

        return cls(
            schema_version=schema_version,
            repo=str(data["repo"]).strip(),
            base_branch=str(data["base_branch"]).strip(),
            pr_number=pr_number,
            head_sha=str(data["head_sha"]).strip(),
            merge_commit_sha=str(data["merge_commit_sha"]).strip(),
            expected_patch_id=str(data["expected_patch_id"]).strip(),
            worker_session_id=str(data["worker_session_id"]).strip(),
            required_owners=_normalize_owners([str(x) for x in required_owners_raw]),
            acks=tuple(acks_raw),
            automerge_actor_id=str(data["automerge_actor_id"]).strip(),
            issued_at=str(data["issued_at"]).strip(),
            expires_at=str(data["expires_at"]).strip(),
            payload_sha256=str(data["payload_sha256"]).strip(),
            hmac_sha256=str(data["hmac_sha256"]).strip(),
            raw_payload=payload_dict,
        )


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


def build_receipt_ref(pr_number: int, head_sha: str) -> str:
    return f"{RECEIPT_REF_PREFIX}/{pr_number}-{head_sha}"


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
        show_proc = self._run(
            ["git", "diff-tree", "--no-commit-id", "-p", "--binary", commit_sha]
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
        try:
            self.hmac_secret = normalize_hmac_secret_bytes(hmac_secret)
        except ValueError:
            self.hmac_secret = b""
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

        try:
            receipt_data = json.loads(raw_receipt)
            if not isinstance(receipt_data, Mapping):
                raise ValueError("Receipt JSON root must be an object")
            receipt = FastTrackReceipt.from_dict(receipt_data)
        except (json.JSONDecodeError, ValueError, TypeError) as exc:
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=pr.pr_number,
                verified=False,
                reason_code=REASON_L06_INVALID_RECEIPT,
                detail=f"Malformed receipt at {receipt_ref}: {exc}",
                head_sha=pr.head_sha,
                target_branch=target_branch,
                receipt_ref=receipt_ref,
            )

        try:
            secret_bytes = normalize_hmac_secret_bytes(self.hmac_secret)
        except ValueError:
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=pr.pr_number,
                verified=False,
                reason_code=REASON_L06_HMAC_MISMATCH,
                detail="FAST_TRACK_HMAC_SECRET is not configured; fail-closed.",
                head_sha=pr.head_sha,
                target_branch=target_branch,
                receipt_ref=receipt_ref,
            )

        actual_payload_sha256 = compute_payload_sha256(receipt.raw_payload)
        if not hmac.compare_digest(actual_payload_sha256, receipt.payload_sha256):
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=pr.pr_number,
                verified=False,
                reason_code=REASON_L06_HMAC_MISMATCH,
                detail=f"payload_sha256 mismatch for receipt {receipt_ref}.",
                head_sha=pr.head_sha,
                target_branch=target_branch,
                receipt_ref=receipt_ref,
            )

        expected_hmac = compute_receipt_hmac_from_payload_sha256(
            actual_payload_sha256, secret_bytes
        )
        if not hmac.compare_digest(expected_hmac, receipt.hmac_sha256):
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=pr.pr_number,
                verified=False,
                reason_code=REASON_L06_HMAC_MISMATCH,
                detail=f"hmac_sha256 signature mismatch for receipt {receipt_ref}.",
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

        if receipt.pr_number != pr.pr_number or receipt.head_sha != pr.head_sha:
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=pr.pr_number,
                verified=False,
                reason_code=REASON_L07_HEAD_SHA_MISMATCH,
                detail=(
                    f"Receipt identity ({receipt.pr_number}, {receipt.head_sha}) does not "
                    f"match PR ({pr.pr_number}, {pr.head_sha})."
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

        if self.expected_repo and receipt.repo != self.expected_repo:
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=pr.pr_number,
                verified=False,
                reason_code=REASON_L07_REPO_MISMATCH,
                detail=(
                    f"Receipt repo={receipt.repo!r} does not match "
                    f"expected_repo={self.expected_repo!r}."
                ),
                head_sha=pr.head_sha,
                target_branch=target_branch,
                receipt_ref=receipt_ref,
            )

        if (
            not RELEASE_BRANCH_PATTERN.match(target_branch)
            or not RELEASE_BRANCH_PATTERN.match(receipt.base_branch)
            or receipt.base_branch != target_branch
        ):
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=pr.pr_number,
                verified=False,
                reason_code=REASON_L07_BRANCH_MISMATCH,
                detail=(
                    f"Receipt base_branch={receipt.base_branch!r} does not match "
                    f"train target_branch={target_branch!r}."
                ),
                head_sha=pr.head_sha,
                target_branch=target_branch,
                receipt_ref=receipt_ref,
            )

        try:
            expires_at = parse_iso_utc(receipt.expires_at)
        except ValueError as exc:
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=pr.pr_number,
                verified=False,
                reason_code=REASON_L06_INVALID_RECEIPT,
                detail=f"Invalid receipt expires_at timestamp: {exc}",
                head_sha=pr.head_sha,
                target_branch=target_branch,
                receipt_ref=receipt_ref,
            )

        now_utc = self.now_provider()
        if now_utc.tzinfo is None:
            now_utc = now_utc.replace(tzinfo=timezone.utc)
        else:
            now_utc = now_utc.astimezone(timezone.utc)

        if now_utc > expires_at:
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=pr.pr_number,
                verified=False,
                reason_code=REASON_L07_RECEIPT_EXPIRED,
                detail=(
                    f"Receipt expired at {expires_at.isoformat()} "
                    f"(current UTC {now_utc.isoformat()})."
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

        approved_set = set(receipt.approved_owners())
        missing_owners = [o for o in receipt.required_owners if o not in approved_set]
        if missing_owners:
            return CommitVerificationResult(
                commit_sha=commit_sha,
                pr_number=pr.pr_number,
                verified=False,
                reason_code=REASON_L01_OWNER_INCOMPLETE,
                detail=f"Missing required owner approvals in acks: {', '.join(missing_owners)}.",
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
