"""Cryptographic receipt signer and verifier for release/* fast-track automerge."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import hmac
import json
import re
from typing import Any, Mapping, Sequence

SCHEMA_VERSION = "aimba.fast_track.receipt.v1"
MIN_HMAC_SECRET_BYTES = 32
RELEASE_BRANCH_RE = re.compile(r"^release/\d{4}-\d{2}-\d{2}$")
SHA40_RE = re.compile(r"^[0-9a-fA-F]{40}$")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
RECEIPT_REF_PREFIX = "refs/fast-track/receipts"


def build_receipt_ref(pr_number: int, head_sha: str) -> str:
    """Return the protected Git Ref path for a fast-track receipt."""
    return f"{RECEIPT_REF_PREFIX}/{pr_number}-{head_sha.lower()}"


class ReceiptError(ValueError):
    """Base error for fast-track receipt validation and verification."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(f"[{code}] {message}")


class ReceiptValidationError(ReceiptError):
    """Raised when receipt fields violate schema or policy invariants."""


class ReceiptVerificationError(ReceiptError):
    """Raised when receipt signature, hash, branch, or TTL verification fails."""


def canonical_json_bytes(data: Mapping[str, Any]) -> bytes:
    """Serialize a mapping to canonical UTF-8 JSON bytes."""
    return json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def canonical_json_str(data: Mapping[str, Any]) -> str:
    """Serialize a mapping to a canonical JSON string."""
    return canonical_json_bytes(data).decode("utf-8")


def _coerce_secret(secret: bytes | str) -> bytes:
    if isinstance(secret, str):
        secret_bytes = secret.encode("utf-8")
    elif isinstance(secret, (bytes, bytearray)):
        secret_bytes = bytes(secret)
    else:
        raise ReceiptValidationError(
            "INVALID_SECRET_TYPE",
            "HMAC secret must be bytes or str.",
        )
    if len(secret_bytes) < MIN_HMAC_SECRET_BYTES:
        raise ReceiptValidationError(
            "WEAK_HMAC_SECRET",
            f"HMAC secret must be at least {MIN_HMAC_SECRET_BYTES} bytes (got {len(secret_bytes)}).",
        )
    return secret_bytes


def parse_utc_timestamp(value: str) -> datetime:
    """Parse an ISO-8601 timestamp and require timezone awareness (UTC-normalized)."""
    if not isinstance(value, str) or not value.strip():
        raise ReceiptValidationError("INVALID_TIMESTAMP", "Timestamp must be a non-empty ISO-8601 string.")
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ReceiptValidationError("INVALID_TIMESTAMP", f"Invalid ISO-8601 timestamp: {value!r}") from exc
    if dt.tzinfo is None:
        raise ReceiptValidationError(
            "NAIVE_TIMESTAMP",
            f"Timestamp must include explicit timezone offset or 'Z': {value!r}",
        )
    return dt.astimezone(timezone.utc)


def format_utc_timestamp(dt: datetime) -> str:
    """Format a datetime as canonical UTC ISO-8601 with 'Z' suffix."""
    if dt.tzinfo is None:
        raise ReceiptValidationError("NAIVE_TIMESTAMP", "Datetime must be timezone-aware.")
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _validate_sha40(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not SHA40_RE.fullmatch(value):
        raise ReceiptValidationError(
            "INVALID_SHA40",
            f"{field_name} must be an exact 40-character hexadecimal SHA (got {value!r}).",
        )
    return value.lower()


def _validate_non_empty_str(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ReceiptValidationError("MISSING_FIELD", f"{field_name} must be a non-empty string.")
    return value.strip()


def _normalize_owner(owner: str) -> str:
    s = owner.strip().lstrip("@").lower()
    return s[6:] if s.startswith("owner:") else s


def _extract_ack_owner(ack: Any) -> str:
    if not isinstance(ack, Mapping):
        raise ReceiptValidationError(
            "INVALID_ACK_ENTRY",
            f"Ack entry must be a mapping, got {type(ack).__name__}: {ack!r}",
        )
    for key in ("owner", "login", "actor", "reviewer"):
        val = ack.get(key)
        if isinstance(val, str) and val.strip():
            return _normalize_owner(val)
    raise ReceiptValidationError("INVALID_ACK_ENTRY", f"Ack entry is missing owner identifier: {ack!r}")


def _validate_owner_coverage(
    required_owners: Sequence[str],
    acks: Sequence[Any],
    head_sha: str,
) -> None:
    if not isinstance(required_owners, (list, tuple)) or len(required_owners) == 0:
        raise ReceiptValidationError(
            "MISSING_REQUIRED_OWNERS",
            "required_owners must be a non-empty sequence of owner identifiers.",
        )
    if not isinstance(acks, (list, tuple)) or len(acks) == 0:
        raise ReceiptValidationError(
            "OWNER_COVERAGE_INCOMPLETE",
            "acks must be a non-empty sequence covering all required_owners.",
        )

    normalized_required: list[str] = []
    for owner in required_owners:
        if not isinstance(owner, str) or not owner.strip():
            raise ReceiptValidationError("INVALID_OWNER", f"Invalid owner entry: {owner!r}")
        normalized_required.append(_normalize_owner(owner))

    covered_owners: set[str] = set()
    for ack in acks:
        owner = _extract_ack_owner(ack)
        ack_sha = ack.get("head_sha")
        if not isinstance(ack_sha, str) or not SHA40_RE.fullmatch(ack_sha):
            raise ReceiptValidationError(
                "INVALID_ACK_SHA",
                f"Ack for {owner} must carry a 40-char head_sha: {ack_sha!r}",
            )
        if ack_sha.lower() != head_sha.lower():
            raise ReceiptValidationError(
                "ACK_SHA_MISMATCH",
                f"Ack for {owner} binds head_sha {ack_sha}, expected {head_sha}.",
            )
        owner_session_id = ack.get("owner_session_id")
        if not isinstance(owner_session_id, str) or not owner_session_id.strip():
            raise ReceiptValidationError(
                "MISSING_OWNER_SESSION_ID",
                f"Ack for {owner} must carry a non-empty owner_session_id.",
            )
        if ack.get("approved") is not True:
            raise ReceiptValidationError(
                "ACK_NOT_APPROVED",
                f"Ack for {owner} must set approved=true.",
            )
        covered_owners.add(owner)

    missing = [o for o in normalized_required if o not in covered_owners]
    if missing:
        raise ReceiptValidationError(
            "OWNER_COVERAGE_INCOMPLETE",
            f"Required owners not covered by acks: {', '.join(missing)}",
        )


def _validate_payload_fields(payload: Mapping[str, Any]) -> None:
    if payload.get("schema_version") != SCHEMA_VERSION:
        raise ReceiptValidationError(
            "INVALID_SCHEMA_VERSION",
            f"schema_version must be {SCHEMA_VERSION!r}, got {payload.get('schema_version')!r}.",
        )

    repo = payload.get("repo")
    if not isinstance(repo, str) or not REPO_RE.fullmatch(repo):
        raise ReceiptValidationError("INVALID_REPO", f"repo must match 'owner/name', got {repo!r}.")

    base_branch = payload.get("base_branch")
    if not isinstance(base_branch, str) or not RELEASE_BRANCH_RE.fullmatch(base_branch):
        raise ReceiptValidationError(
            "INVALID_BASE_BRANCH",
            f"base_branch must match ^release/\\d{{4}}-\\d{{2}}-\\d{{2}}$, got {base_branch!r}.",
        )

    pr_number = payload.get("pr_number")
    if isinstance(pr_number, bool) or not isinstance(pr_number, int) or pr_number <= 0:
        raise ReceiptValidationError("INVALID_PR_NUMBER", f"pr_number must be a positive int, got {pr_number!r}.")

    head_sha = _validate_sha40(payload.get("head_sha", ""), "head_sha")
    _validate_sha40(payload.get("merge_commit_sha", ""), "merge_commit_sha")
    _validate_non_empty_str(payload.get("expected_patch_id", ""), "expected_patch_id")
    _validate_non_empty_str(payload.get("worker_session_id", ""), "worker_session_id")
    _validate_non_empty_str(payload.get("automerge_actor_id", ""), "automerge_actor_id")

    issued_dt = parse_utc_timestamp(payload.get("issued_at", ""))
    expires_dt = parse_utc_timestamp(payload.get("expires_at", ""))
    if expires_dt <= issued_dt:
        raise ReceiptValidationError(
            "L07_INVALID_TTL",
            f"expires_at ({payload.get('expires_at')}) must be strictly after issued_at ({payload.get('issued_at')}).",
        )

    _validate_owner_coverage(
        payload.get("required_owners", ()),
        payload.get("acks", ()),
        head_sha,
    )


@dataclass(frozen=True)
class FastTrackReceipt:
    """Signed fast-track automerge receipt bound to release/* PR state."""

    repo: str
    base_branch: str
    pr_number: int
    head_sha: str
    merge_commit_sha: str
    expected_patch_id: str
    worker_session_id: str
    required_owners: tuple[str, ...]
    acks: tuple[dict[str, Any], ...]
    automerge_actor_id: str
    issued_at: str
    expires_at: str
    payload_sha256: str
    hmac_sha256: str
    schema_version: str = SCHEMA_VERSION

    def payload_dict(self) -> dict[str, Any]:
        """Return the unsigned canonical payload dictionary."""
        return {
            "schema_version": self.schema_version,
            "repo": self.repo,
            "base_branch": self.base_branch,
            "pr_number": self.pr_number,
            "head_sha": self.head_sha,
            "merge_commit_sha": self.merge_commit_sha,
            "expected_patch_id": self.expected_patch_id,
            "worker_session_id": self.worker_session_id,
            "required_owners": list(self.required_owners),
            "acks": [dict(a) if isinstance(a, Mapping) else a for a in self.acks],
            "automerge_actor_id": self.automerge_actor_id,
            "issued_at": self.issued_at,
            "expires_at": self.expires_at,
        }

    def to_dict(self) -> dict[str, Any]:
        """Return the complete signed receipt dictionary."""
        data = self.payload_dict()
        data["payload_sha256"] = self.payload_sha256
        data["hmac_sha256"] = self.hmac_sha256
        return data

    def to_json(self) -> str:
        """Serialize the complete signed receipt to canonical JSON."""
        return canonical_json_str(self.to_dict())

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> FastTrackReceipt:
        """Construct a FastTrackReceipt from a mapping without verifying signature."""
        if not isinstance(data, Mapping):
            raise ReceiptValidationError("INVALID_RECEIPT_TYPE", "Receipt data must be a mapping.")
        required_keys = {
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
        }
        missing = sorted(required_keys - set(data.keys()))
        if missing:
            raise ReceiptValidationError(
                "MISSING_RECEIPT_FIELDS",
                f"Receipt missing required fields: {', '.join(missing)}",
            )
        return cls(
            schema_version=str(data["schema_version"]),
            repo=str(data["repo"]),
            base_branch=str(data["base_branch"]),
            pr_number=data["pr_number"],
            head_sha=str(data["head_sha"]),
            merge_commit_sha=str(data["merge_commit_sha"]),
            expected_patch_id=str(data["expected_patch_id"]),
            worker_session_id=str(data["worker_session_id"]),
            required_owners=tuple(data["required_owners"]),
            acks=tuple(dict(a) if isinstance(a, Mapping) else a for a in data["acks"]),
            automerge_actor_id=str(data["automerge_actor_id"]),
            issued_at=str(data["issued_at"]),
            expires_at=str(data["expires_at"]),
            payload_sha256=str(data["payload_sha256"]),
            hmac_sha256=str(data["hmac_sha256"]),
        )


def _compute_payload_sha256(payload: Mapping[str, Any]) -> str:
    return hashlib.sha256(canonical_json_bytes(payload)).hexdigest()


def _compute_hmac_sha256(secret_bytes: bytes, payload_sha256: str) -> str:
    return hmac.new(secret_bytes, payload_sha256.encode("ascii"), hashlib.sha256).hexdigest()


validate_hmac_secret = _coerce_secret
compute_payload_sha256 = _compute_payload_sha256
compute_hmac_sha256 = _compute_hmac_sha256
normalize_owner = _normalize_owner


def validate_receipt_signing_inputs(
    *,
    secret: bytes | str,
    repo: str,
    base_branch: str,
    pr_number: int,
    head_sha: str,
    expected_patch_id: str,
    worker_session_id: str,
    required_owners: Sequence[str],
    acks: Sequence[Mapping[str, Any]],
    automerge_actor_id: str,
    issued_at: str,
    expires_at: str,
) -> None:
    """Validate all pre-merge receipt signing inputs fail-closed before merging."""
    _coerce_secret(secret)
    normalized_head = _validate_sha40(head_sha, "head_sha")
    payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "repo": repo,
        "base_branch": base_branch,
        "pr_number": pr_number,
        "head_sha": normalized_head,
        "merge_commit_sha": "0" * 40,
        "expected_patch_id": expected_patch_id.strip() if isinstance(expected_patch_id, str) else expected_patch_id,
        "worker_session_id": worker_session_id.strip() if isinstance(worker_session_id, str) else worker_session_id,
        "required_owners": list(required_owners),
        "acks": [dict(a) if isinstance(a, Mapping) else a for a in acks],
        "automerge_actor_id": automerge_actor_id.strip() if isinstance(automerge_actor_id, str) else automerge_actor_id,
        "issued_at": issued_at,
        "expires_at": expires_at,
    }
    _validate_payload_fields(payload)


def sign_fast_track_receipt(
    *,
    secret: bytes | str,
    repo: str,
    base_branch: str,
    pr_number: int,
    head_sha: str,
    merge_commit_sha: str,
    expected_patch_id: str,
    worker_session_id: str,
    required_owners: Sequence[str],
    acks: Sequence[Mapping[str, Any]],
    automerge_actor_id: str,
    issued_at: str,
    expires_at: str,
) -> FastTrackReceipt:
    """Validate receipt bindings and produce a signed FastTrackReceipt."""
    secret_bytes = _coerce_secret(secret)

    normalized_head = _validate_sha40(head_sha, "head_sha")
    normalized_merge = _validate_sha40(merge_commit_sha, "merge_commit_sha")

    payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "repo": repo,
        "base_branch": base_branch,
        "pr_number": pr_number,
        "head_sha": normalized_head,
        "merge_commit_sha": normalized_merge,
        "expected_patch_id": expected_patch_id.strip() if isinstance(expected_patch_id, str) else expected_patch_id,
        "worker_session_id": worker_session_id.strip() if isinstance(worker_session_id, str) else worker_session_id,
        "required_owners": list(required_owners),
        "acks": [dict(a) if isinstance(a, Mapping) else a for a in acks],
        "automerge_actor_id": automerge_actor_id.strip() if isinstance(automerge_actor_id, str) else automerge_actor_id,
        "issued_at": issued_at,
        "expires_at": expires_at,
    }
    _validate_payload_fields(payload)

    payload_sha256 = _compute_payload_sha256(payload)
    hmac_sha256 = _compute_hmac_sha256(secret_bytes, payload_sha256)

    return FastTrackReceipt(
        schema_version=SCHEMA_VERSION,
        repo=payload["repo"],
        base_branch=payload["base_branch"],
        pr_number=payload["pr_number"],
        head_sha=payload["head_sha"],
        merge_commit_sha=payload["merge_commit_sha"],
        expected_patch_id=payload["expected_patch_id"],
        worker_session_id=payload["worker_session_id"],
        required_owners=tuple(payload["required_owners"]),
        acks=tuple(payload["acks"]),
        automerge_actor_id=payload["automerge_actor_id"],
        issued_at=payload["issued_at"],
        expires_at=payload["expires_at"],
        payload_sha256=payload_sha256,
        hmac_sha256=hmac_sha256,
    )


def verify_fast_track_receipt(
    receipt: FastTrackReceipt | Mapping[str, Any] | str,
    *,
    secret: bytes | str,
    now: datetime | str | None = None,
    expected_repo: str | None = None,
    expected_base_branch: str | None = None,
    expected_pr_number: int | None = None,
    expected_head_sha: str | None = None,
) -> FastTrackReceipt:
    """Verify payload hash, HMAC-SHA256 signature, branch/owner bindings, and TTL."""
    secret_bytes = _coerce_secret(secret)

    if isinstance(receipt, str):
        try:
            raw_obj = json.loads(receipt)
        except json.JSONDecodeError as exc:
            raise ReceiptVerificationError("INVALID_JSON", f"Receipt is not valid JSON: {exc}") from exc
        parsed = FastTrackReceipt.from_dict(raw_obj)
    elif isinstance(receipt, FastTrackReceipt):
        parsed = receipt
    elif isinstance(receipt, Mapping):
        parsed = FastTrackReceipt.from_dict(receipt)
    else:
        raise ReceiptVerificationError("INVALID_RECEIPT_TYPE", "Unsupported receipt type.")

    payload = parsed.payload_dict()
    _validate_payload_fields(payload)

    expected_payload_hash = _compute_payload_sha256(payload)
    if not hmac.compare_digest(parsed.payload_sha256, expected_payload_hash):
        raise ReceiptVerificationError(
            "PAYLOAD_HASH_MISMATCH",
            "Receipt payload_sha256 does not match canonical payload digest.",
        )

    expected_mac = _compute_hmac_sha256(secret_bytes, expected_payload_hash)
    if not hmac.compare_digest(parsed.hmac_sha256, expected_mac):
        raise ReceiptVerificationError(
            "INVALID_HMAC_SIGNATURE",
            "Receipt hmac_sha256 verification failed.",
        )

    if now is None:
        now_dt = datetime.now(timezone.utc)
    elif isinstance(now, str):
        now_dt = parse_utc_timestamp(now)
    elif isinstance(now, datetime):
        if now.tzinfo is None:
            raise ReceiptValidationError("NAIVE_TIMESTAMP", "now datetime must be timezone-aware.")
        now_dt = now.astimezone(timezone.utc)
    else:
        raise ReceiptValidationError("INVALID_TIMESTAMP", "Unsupported type for now.")

    expires_dt = parse_utc_timestamp(parsed.expires_at)
    if now_dt >= expires_dt:
        raise ReceiptVerificationError(
            "L07_RECEIPT_EXPIRED",
            f"Receipt expired at {parsed.expires_at} (checked at {format_utc_timestamp(now_dt)}).",
        )

    if expected_repo is not None and parsed.repo != expected_repo:
        raise ReceiptVerificationError(
            "REPO_MISMATCH",
            f"Receipt repo {parsed.repo!r} does not match expected {expected_repo!r}.",
        )
    if expected_base_branch is not None and parsed.base_branch != expected_base_branch:
        raise ReceiptVerificationError(
            "BASE_BRANCH_MISMATCH",
            f"Receipt base_branch {parsed.base_branch!r} does not match expected {expected_base_branch!r}.",
        )
    if expected_pr_number is not None and parsed.pr_number != expected_pr_number:
        raise ReceiptVerificationError(
            "PR_NUMBER_MISMATCH",
            f"Receipt pr_number {parsed.pr_number} does not match expected {expected_pr_number}.",
        )
    if expected_head_sha is not None and parsed.head_sha.lower() != expected_head_sha.lower():
        raise ReceiptVerificationError(
            "HEAD_SHA_MISMATCH",
            f"Receipt head_sha {parsed.head_sha} does not match expected {expected_head_sha}.",
        )

    return parsed
