#!/usr/bin/env python3
"""Fail-closed incremental Owner approval cache for AMBA release trains."""

from __future__ import annotations

import hashlib
import hmac
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Literal, Mapping, Sequence, TYPE_CHECKING

if TYPE_CHECKING:
    from release_approval import OwnerApproval

CACHE_SCHEMA_VERSION = 1
DEFAULT_TTL_SECONDS = 21600
NON_CACHEABLE_ROLES = frozenset({"BRAKE_GATE", "BRAKE", "CHIEF_OWNER"})
CACHE_STATUSES = frozenset({"HIT", "MISS", "INVALID", "EXPIRED", "BYPASSED", "ERROR"})
DEFAULT_GOVERNANCE_PATH = "scripts/ci/config/release-owners.json"


@dataclass(frozen=True)
class CacheKeyInputs:
    owner_id: str
    release_candidate: str
    base_sha_or_tree_fingerprint: str
    owner_touched_files_tree_sha: str
    shared_governance_fingerprint: str
    prompt_policy_version: str


@dataclass(frozen=True)
class CacheLookupResult:
    status: Literal["HIT", "MISS", "INVALID", "EXPIRED", "BYPASSED", "ERROR"]
    approval: OwnerApproval | None
    cache_key: str
    original_release_sha: str
    current_release_sha: str
    reason: str

    def __post_init__(self) -> None:
        if self.status not in CACHE_STATUSES:
            raise ValueError(f"Invalid cache status: {self.status!r}")


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"Non-standard JSON numeric constant: {value}")


def _canonical_json(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("utf-8")


def _require_nonblank(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _finite_nonnegative(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite non-negative number")
    result = float(value)
    if not math.isfinite(result) or result < 0:
        raise ValueError(f"{name} must be a finite non-negative number")
    return result


def _normalize_forbidden_sessions(
    forbidden_sessions: Sequence[str],
) -> frozenset[str]:
    if isinstance(forbidden_sessions, (str, bytes)):
        raise ValueError("forbidden_sessions must be a sequence of strings")
    return frozenset(
        session.strip()
        for session in forbidden_sessions
        if isinstance(session, str) and session and session.strip()
    )


def _validate_inputs(inputs: CacheKeyInputs) -> dict[str, str]:
    if not isinstance(inputs, CacheKeyInputs):
        raise TypeError("inputs must be CacheKeyInputs")
    return {
        "owner_id": _require_nonblank(inputs.owner_id, "owner_id").upper(),
        "release_candidate": _require_nonblank(
            inputs.release_candidate, "release_candidate"
        ),
        "base_sha_or_tree_fingerprint": _require_nonblank(
            inputs.base_sha_or_tree_fingerprint,
            "base_sha_or_tree_fingerprint",
        ),
        "owner_touched_files_tree_sha": _require_nonblank(
            inputs.owner_touched_files_tree_sha,
            "owner_touched_files_tree_sha",
        ),
        "shared_governance_fingerprint": _require_nonblank(
            inputs.shared_governance_fingerprint,
            "shared_governance_fingerprint",
        ),
        "prompt_policy_version": _require_nonblank(
            inputs.prompt_policy_version, "prompt_policy_version"
        ),
    }


def compute_cache_key(inputs: CacheKeyInputs) -> str:
    """Compute a deterministic SHA-256 key over all six dimensions."""
    payload: dict[str, Any] = _validate_inputs(inputs)
    payload["schema_version"] = CACHE_SCHEMA_VERSION
    return hashlib.sha256(_canonical_json(payload)).hexdigest()


def _normalize_owner_path(raw_path: str) -> str:
    """Mirror resolve_impacted_owners path normalization exactly."""
    if not isinstance(raw_path, str):
        raise ValueError("Owner path must be a string")
    norm = raw_path.strip()
    while norm.startswith("./"):
        norm = norm[2:]
    norm = norm.lstrip("/")
    if not norm or "\x00" in norm or "\\" in norm:
        raise ValueError(f"Invalid owner path: {raw_path!r}")
    if ".." in Path(norm).parts:
        raise ValueError(f"Path traversal forbidden: {raw_path!r}")
    return norm


def filter_owner_paths(
    paths: Sequence[str],
    owner_id: str,
    config: Mapping[str, Any],
) -> tuple[str, ...]:
    """Apply the same prefix and bilateral keyword rules as release approval."""
    oid = _require_nonblank(owner_id, "owner_id").upper()
    owners = config.get("owners")
    if not isinstance(owners, Mapping) or oid not in {
        str(key).upper() for key in owners
    }:
        return ()

    spec = next(
        value for key, value in owners.items() if str(key).upper() == oid
    )
    if not isinstance(spec, Mapping):
        raise ValueError(f"Invalid owner configuration: {oid}")

    prefixes = spec.get("path_prefixes") or []
    keywords = spec.get("bilateral_path_keywords") or []
    if not isinstance(prefixes, (list, tuple)):
        raise ValueError(f"Invalid path_prefixes for Owner {oid}")
    if not isinstance(keywords, (list, tuple)):
        raise ValueError(f"Invalid bilateral_path_keywords for Owner {oid}")

    normalized_prefixes = [
        _require_nonblank(item, "path_prefix").replace("\\", "/")
        for item in prefixes
    ]
    normalized_keywords = [
        _require_nonblank(item, "bilateral_path_keyword").lower()
        for item in keywords
    ]

    result: set[str] = set()
    for raw in paths:
        path = _normalize_owner_path(raw)
        lower = path.lower()
        if any(path.startswith(prefix) for prefix in normalized_prefixes):
            result.add(path)
        if any(keyword in lower for keyword in normalized_keywords):
            result.add(path)

    return tuple(sorted(result))


def compute_owner_tree_fingerprint(
    entries: Mapping[str, str | None],
) -> str:
    """Fingerprint paths and their Git object identities, including modes and gitlinks."""
    manifest: list[tuple[str, str]] = []
    for raw_path, blob_sha in entries.items():
        path = _normalize_owner_path(raw_path)
        if blob_sha is not None:
            blob_sha = _require_nonblank(blob_sha, "blob_sha")
            if re.fullmatch(r"[0-9a-fA-F]+", blob_sha):
                state = f"BLOB:{blob_sha.lower()}"
            else:
                parts = blob_sha.split(":")
                if len(parts) != 3:
                    raise ValueError(f"Invalid Git object identity for {path}")
                mode, obj_type, sha = parts
                if (
                    re.fullmatch(r"[0-7]{6}", mode) is None
                    or obj_type not in {"blob", "commit"}
                    or re.fullmatch(r"[0-9a-fA-F]+", sha) is None
                ):
                    raise ValueError(f"Invalid Git object identity for {path}")
                state = f"{mode}:{obj_type}:{sha.lower()}"
        else:
            state = "DELETED"
        manifest.append((path, state))

    manifest.sort()
    return hashlib.sha256(_canonical_json(manifest)).hexdigest()


def _git(
    repo_root: Path,
    *args: str,
) -> bytes:
    root = Path(repo_root).resolve(strict=True)
    proc = subprocess.run(
        ["git", *args],
        cwd=str(root),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )
    return proc.stdout


def _git_changed_paths(
    repo_root: Path,
    base_ref: str,
    target_ref: str,
) -> tuple[str, ...]:
    base = _require_nonblank(base_ref, "base_ref")
    target = _require_nonblank(target_ref, "target_ref")
    if base.startswith("-") or target.startswith("-"):
        raise ValueError("Invalid Git ref")
    raw = _git(
        repo_root,
        "diff",
        "--no-renames",
        "--name-only",
        "-z",
        f"{base}..{target}",
    )
    return tuple(
        item.decode("utf-8", errors="strict")
        for item in raw.split(b"\x00")
        if item
    )


def _git_blob_entries(
    repo_root: Path,
    ref: str,
    paths: Sequence[str],
) -> dict[str, str | None]:
    """Resolve exact target-tree blob IDs without reading the worktree."""
    clean_ref = _require_nonblank(ref, "ref")
    if clean_ref.startswith("-"):
        raise ValueError("Invalid Git ref")

    normalized = tuple(sorted({_normalize_owner_path(p) for p in paths}))
    if not normalized:
        return {}

    raw = _git(
        repo_root,
        "--literal-pathspecs",
        "ls-tree",
        "-z",
        clean_ref,
        "--",
        *normalized,
    )

    found: dict[str, str] = {}
    for record in raw.split(b"\x00"):
        if not record:
            continue
        metadata, path_bytes = record.split(b"\t", 1)
        mode, obj_type, sha = metadata.decode("ascii").split(" ")
        path = path_bytes.decode("utf-8", errors="strict")
        if obj_type in {"blob", "commit"}:
            found[_normalize_owner_path(path)] = (
                f"{mode}:{obj_type}:{sha.lower()}"
            )

    return {path: found.get(path) for path in normalized}


def compute_owner_tree_fingerprint_from_git(
    repo_root: Path,
    base_ref: str,
    target_ref: str,
    owner_id: str,
    config: Mapping[str, Any],
) -> str:
    changed = _git_changed_paths(repo_root, base_ref, target_ref)
    owner_paths = filter_owner_paths(changed, owner_id, config)
    entries = _git_blob_entries(repo_root, target_ref, owner_paths)
    return compute_owner_tree_fingerprint(entries)


def compute_shared_governance_fingerprint(
    entries: Mapping[str, str | None],
) -> str:
    return compute_owner_tree_fingerprint(entries)


def compute_shared_governance_fingerprint_from_git(
    repo_root: Path,
    ref: str,
    owner_id: str,
    config: Mapping[str, Any],
    extra_paths: Sequence[str] = (),
) -> str:
    oid = _require_nonblank(owner_id, "owner_id").upper()
    owners = config.get("owners")
    if not isinstance(owners, Mapping):
        raise ValueError("Invalid owners configuration")

    spec = next(
        (value for key, value in owners.items() if str(key).upper() == oid),
        None,
    )
    if not isinstance(spec, Mapping):
        raise ValueError(f"Unknown Owner {oid}")

    prompt_path = _require_nonblank(spec.get("prompt_path"), "prompt_path")
    paths = {
        DEFAULT_GOVERNANCE_PATH,
        _normalize_owner_path(prompt_path),
    }
    paths.update(_normalize_owner_path(p) for p in extra_paths)
    source_baseline = config.get("source_baseline")
    if source_baseline is not None:
        if not isinstance(source_baseline, (list, tuple)):
            raise ValueError("source_baseline must be a list or tuple")
        paths.update(
            _normalize_owner_path(path) for path in source_baseline
        )
    entries = _git_blob_entries(repo_root, ref, tuple(sorted(paths)))
    return compute_shared_governance_fingerprint(entries)


def is_owner_cacheable(
    owner_id: str,
    config: Mapping[str, Any],
) -> tuple[bool, str]:
    try:
        oid = _require_nonblank(owner_id, "owner_id").upper()
        owners = config.get("owners")
        if not isinstance(owners, Mapping):
            return False, "Invalid owners configuration"

        spec = next(
            (v for k, v in owners.items() if str(k).upper() == oid),
            None,
        )
        if not isinstance(spec, Mapping):
            return False, f"Unknown Owner {oid}"

        chief = str(config.get("chief_owner", "")).upper()
        if oid == chief or bool(spec.get("is_chief_owner")):
            return False, "Chief Owner approvals are never cacheable"

        role = str(spec.get("role", "")).strip().upper()
        if oid in NON_CACHEABLE_ROLES or role in NON_CACHEABLE_ROLES:
            return False, f"Non-cacheable role: {role or oid}"

        return True, "Cacheable module Owner"
    except Exception as exc:
        return False, f"Cache eligibility validation failed: {exc}"


def _approval_type() -> type:
    try:
        from scripts.ci.release_approval import OwnerApproval
    except ImportError:
        from release_approval import OwnerApproval
    return OwnerApproval


def _approval_types() -> tuple[type, ...]:
    """Recognize OwnerApproval classes loaded through either supported import path."""
    found: list[type] = []
    for module_name in (
        "scripts.ci.release_approval",
        "release_approval",
    ):
        module = sys.modules.get(module_name)
        if module is not None:
            candidate = getattr(module, "OwnerApproval", None)
            if isinstance(candidate, type) and candidate not in found:
                found.append(candidate)
        try:
            module = __import__(module_name, fromlist=["OwnerApproval"])
        except ImportError:
            continue
        candidate = getattr(module, "OwnerApproval", None)
        if isinstance(candidate, type) and candidate not in found:
            found.append(candidate)
    if not found:
        found.append(_approval_type())
    return tuple(found)


def _safe_cache_directory(cache_dir: Path) -> Path:
    path = Path(cache_dir).expanduser().absolute()
    current = Path(path.anchor)
    for part in path.parts[1:]:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"Symlink in cache directory path: {current}")
    path.mkdir(parents=True, exist_ok=True)
    resolved = path.resolve(strict=True)
    if not resolved.is_dir():
        raise ValueError("Cache path is not a directory")
    return resolved


class ApprovalCache:
    """Atomic, fail-closed file-backed Owner approval cache."""

    def __init__(
        self,
        cache_dir: Path,
        ttl_seconds: int = DEFAULT_TTL_SECONDS,
        hmac_key: bytes | None = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int):
            raise ValueError("ttl_seconds must be an integer")
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        if hmac_key is not None and not isinstance(hmac_key, bytes):
            raise TypeError("hmac_key must be bytes or None")
        self.cache_dir = Path(cache_dir)
        self.ttl_seconds = ttl_seconds
        self.hmac_key = hmac_key
        self.clock = clock

    def _path(self, cache_key: str) -> Path:
        if len(cache_key) != 64 or any(
            char not in "0123456789abcdef" for char in cache_key
        ):
            raise ValueError("Invalid cache key")
        root = _safe_cache_directory(self.cache_dir)
        path = root / f"{cache_key}.json"
        if path.is_symlink():
            raise ValueError("Cache record must not be a symlink")
        if path.parent != root:
            raise ValueError("Cache record escapes cache directory")
        return path

    def _seal(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        record = dict(payload)
        raw = _canonical_json(record)
        record["integrity_sha256"] = hashlib.sha256(raw).hexdigest()
        record["integrity_hmac"] = (
            hmac.new(self.hmac_key, raw, hashlib.sha256).hexdigest()
            if self.hmac_key is not None
            else None
        )
        return record

    def _verify_integrity(self, record: Mapping[str, Any]) -> bool:
        digest = record.get("integrity_sha256")
        signature = record.get("integrity_hmac")
        if not isinstance(digest, str) or len(digest) != 64:
            return False
        payload = {
            key: value
            for key, value in record.items()
            if key not in {"integrity_sha256", "integrity_hmac"}
        }
        raw = _canonical_json(payload)
        expected = hashlib.sha256(raw).hexdigest()
        if not hmac.compare_digest(digest, expected):
            return False

        if self.hmac_key is None:
            return signature is None
        if not isinstance(signature, str) or len(signature) != 64:
            return False
        expected_hmac = hmac.new(
            self.hmac_key, raw, hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(signature, expected_hmac)

    def store(
        self,
        inputs: CacheKeyInputs,
        approval: OwnerApproval,
        config: Mapping[str, Any],
        *,
        now: float | None = None,
        forbidden_sessions: Sequence[str] = (),
    ) -> bool:
        """Persist only a valid APPROVE; failures never block real approval."""
        try:
            allowed, _ = is_owner_cacheable(inputs.owner_id, config)
            if not allowed:
                return False
            if not isinstance(approval, _approval_types()):
                return False
            normalized = _validate_inputs(inputs)
            owner_id = normalized["owner_id"]
            if (
                not isinstance(approval.owner, str)
                or approval.owner.strip().upper() != owner_id
            ):
                return False
            if approval.verdict != "APPROVE" or approval.rejected_prs:
                return False
            if not isinstance(approval.session_id, str) or not approval.session_id.strip():
                return False
            session_id = approval.session_id.strip()
            forbidden = _normalize_forbidden_sessions(forbidden_sessions)
            if session_id in forbidden:
                return False
            original_sha = _require_nonblank(
                approval.release_sha, "original_release_sha"
            )
            timestamp = _finite_nonnegative(
                self.clock() if now is None else now, "now"
            )
            key = compute_cache_key(inputs)

            payload = {
                "schema_version": CACHE_SCHEMA_VERSION,
                "cache_key": key,
                "inputs": normalized,
                "owner_id": owner_id,
                "release_candidate": normalized["release_candidate"],
                "policy_version": normalized["prompt_policy_version"],
                "verdict": "APPROVE",
                "rejected_prs": [],
                "summary": str(approval.summary),
                "original_release_sha": original_sha,
                "original_session_id": session_id,
                "created_at_epoch": timestamp,
                "ttl_seconds": self.ttl_seconds,
            }
            record = self._seal(payload)
            path = self._path(key)
            temp_name = ""
            try:
                with tempfile.NamedTemporaryFile(
                    mode="w",
                    encoding="utf-8",
                    dir=path.parent,
                    prefix=f".{key}.",
                    suffix=".tmp",
                    delete=False,
                ) as handle:
                    temp_name = handle.name
                    json.dump(
                        record,
                        handle,
                        sort_keys=True,
                        separators=(",", ":"),
                        allow_nan=False,
                    )
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(temp_name, path)
                temp_name = ""
                return True
            finally:
                if temp_name:
                    try:
                        os.unlink(temp_name)
                    except OSError:
                        pass
        except Exception:
            return False

    def lookup(
        self,
        inputs: CacheKeyInputs,
        config: Mapping[str, Any],
        current_release_sha: str,
        *,
        now: float | None = None,
        forbidden_sessions: Sequence[str] = (),
    ) -> CacheLookupResult:
        """Return HIT only after every identity, integrity and TTL check passes."""
        current_sha = (
            current_release_sha.strip()
            if isinstance(current_release_sha, str)
            else ""
        )
        key = ""
        try:
            normalized = _validate_inputs(inputs)
            forbidden = _normalize_forbidden_sessions(forbidden_sessions)
            key = compute_cache_key(inputs)
            allowed, reason = is_owner_cacheable(inputs.owner_id, config)
            if not allowed:
                return CacheLookupResult(
                    "BYPASSED", None, key, "", current_sha, reason
                )
            if not current_sha:
                return CacheLookupResult(
                    "INVALID", None, key, "", current_sha,
                    "Missing current release SHA",
                )

            path = self._path(key)
            if not path.exists():
                return CacheLookupResult(
                    "MISS", None, key, "", current_sha, "Cache record not found"
                )
            if path.is_symlink():
                return CacheLookupResult(
                    "INVALID", None, key, "", current_sha,
                    "Cache record is a symlink",
                )

            record = json.loads(
                path.read_text(encoding="utf-8"),
                parse_constant=_reject_json_constant,
            )
            if not isinstance(record, dict):
                raise ValueError("Cache record must be a JSON object")

            required = {
                "schema_version", "cache_key", "inputs", "owner_id",
                "release_candidate", "policy_version", "verdict",
                "rejected_prs", "summary", "original_release_sha",
                "original_session_id", "created_at_epoch", "ttl_seconds",
                "integrity_sha256", "integrity_hmac",
            }
            if set(record) != required:
                raise ValueError("Unexpected or missing cache record fields")
            if type(record["schema_version"]) is not int:
                raise ValueError("Invalid schema version type")
            if record["schema_version"] != CACHE_SCHEMA_VERSION:
                raise ValueError("Unsupported cache schema version")
            if record["cache_key"] != key:
                raise ValueError("Cache key mismatch")
            if record["inputs"] != normalized:
                raise ValueError("Cache key inputs mismatch")
            if record["owner_id"] != normalized["owner_id"]:
                raise ValueError("Owner identity mismatch")
            if record["release_candidate"] != normalized["release_candidate"]:
                raise ValueError("Release candidate mismatch")
            if record["policy_version"] != normalized["prompt_policy_version"]:
                raise ValueError("Policy version mismatch")
            if record["verdict"] != "APPROVE" or record["rejected_prs"] != []:
                raise ValueError("Non-APPROVE cache record")
            if not isinstance(record["summary"], str):
                raise ValueError("Invalid approval summary")
            original_sha = _require_nonblank(
                record["original_release_sha"], "original_release_sha"
            )
            session_id = _require_nonblank(
                record["original_session_id"], "original_session_id"
            )
            if not self._verify_integrity(record):
                raise ValueError("Cache integrity verification failed")

            created = record["created_at_epoch"]
            ttl = record["ttl_seconds"]
            if (
                isinstance(created, bool)
                or not isinstance(created, (int, float))
                or isinstance(ttl, bool)
                or not isinstance(ttl, int)
                or ttl != self.ttl_seconds
            ):
                raise ValueError("Invalid cache timestamp or TTL")
            created_at = _finite_nonnegative(created, "created_at_epoch")
            _finite_nonnegative(ttl, "ttl_seconds")
            current_time = _finite_nonnegative(
                self.clock() if now is None else now, "now"
            )
            age = current_time - created_at
            if not math.isfinite(age):
                raise ValueError("age must be finite")
            if not (0 <= age <= ttl):
                return CacheLookupResult(
                    "EXPIRED", None, key, original_sha, current_sha,
                    "Cache expired or system clock moved backwards",
                )
            if session_id.strip() in forbidden:
                return CacheLookupResult(
                    "INVALID", None, key, original_sha, current_sha,
                    "Cached session conflicts with forbidden sessions",
                )

            approval_type = _approval_type()
            view = approval_type(
                owner=normalized["owner_id"],
                release_sha=current_sha,
                session_id=session_id,
                verdict="APPROVE",
                rejected_prs=(),
                summary=(
                    f"{record['summary']} "
                    f"[cached_from_sha={original_sha[:12]} "
                    f"cache_key={key[:12]}]"
                ),
            )
            return CacheLookupResult(
                "HIT", view, key, original_sha, current_sha,
                "Verified cached APPROVE",
            )
        except FileNotFoundError:
            return CacheLookupResult(
                "MISS", None, key, "", current_sha, "Cache record not found"
            )
        except Exception as exc:
            return CacheLookupResult(
                "INVALID", None, key, "", current_sha,
                f"Fail-closed cache validation: {type(exc).__name__}: {exc}",
            )


def evaluate_owner_with_cache(
    owner_id: str,
    config: Mapping[str, Any],
    cache: ApprovalCache,
    cache_inputs: CacheKeyInputs,
    current_release_sha: str,
    approval_evaluator: Callable[[], OwnerApproval],
    *,
    forbidden_sessions: Sequence[str] = (),
) -> CacheLookupResult:
    """Reuse a verified APPROVE or run the supplied real approval evaluator."""
    current_sha = (
        current_release_sha.strip()
        if isinstance(current_release_sha, str)
        else ""
    )
    try:
        normalized_owner = _require_nonblank(owner_id, "owner_id").upper()
        inputs_owner = _validate_inputs(cache_inputs)["owner_id"]
        owner_matches = normalized_owner == inputs_owner
        mismatch_reason = (
            "Owner ID does not match cache inputs" if not owner_matches else ""
        )
    except Exception as exc:
        owner_matches = False
        mismatch_reason = (
            f"Owner identity validation failed: {type(exc).__name__}: {exc}"
        )

    if owner_matches:
        result = cache.lookup(
            cache_inputs,
            config,
            current_sha,
            forbidden_sessions=forbidden_sessions,
        )
        if result.status == "HIT":
            return result
    else:
        result = CacheLookupResult(
            "INVALID", None, "", "", current_sha,
            mismatch_reason,
        )

    try:
        approval = approval_evaluator()
    except Exception as exc:
        return CacheLookupResult(
            "ERROR", None, result.cache_key,
            result.original_release_sha, current_sha,
            f"Real approval evaluation failed: {type(exc).__name__}: {exc}",
        )

    if approval is None:
        return CacheLookupResult(
            "ERROR", None, result.cache_key,
            result.original_release_sha, current_sha,
            "Real approval evaluator returned no approval",
        )

    if not owner_matches:
        return CacheLookupResult(
            "INVALID", approval, result.cache_key,
            result.original_release_sha, current_sha,
            f"{mismatch_reason}; real approval executed without cache access",
        )

    try:
        forbidden = _normalize_forbidden_sessions(forbidden_sessions)
        approval_is_cacheable = (
            isinstance(approval, _approval_types())
            and isinstance(approval.owner, str)
            and approval.owner.strip().upper() == normalized_owner
            and approval.verdict == "APPROVE"
            and not approval.rejected_prs
            and isinstance(approval.release_sha, str)
            and bool(approval.release_sha.strip())
            and approval.release_sha.strip() == current_sha
            and isinstance(approval.session_id, str)
            and bool(approval.session_id.strip())
            and approval.session_id.strip() not in forbidden
        )
        if approval_is_cacheable:
            cache.store(
                cache_inputs,
                approval,
                config,
                forbidden_sessions=forbidden_sessions,
            )
    except Exception:
        pass

    return CacheLookupResult(
        result.status,
        approval,
        result.cache_key,
        result.original_release_sha,
        current_sha,
        f"Real approval executed after cache {result.status}",
    )
