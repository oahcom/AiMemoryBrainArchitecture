"""Fail-closed integrity validation for --from-audit-cache payloads."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import subprocess
from pathlib import Path

_HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
AUDIT_CACHE_HMAC_ENV = "AIMBA_AUDIT_CACHE_HMAC_KEY"

PRIMARY = (
    "NO_TRACE",
    "DIGEST_UNPINNED",
    "DIGEST_MISMATCH",
    "COMMIT_UNREACHABLE",
    "TRACEABLE",
)
PROMPT_DIMENSIONS = (
    "PINNED_OK",
    "HEAD_MATCH",
    "UNPINNED_MISMATCH",
    "ABSENT",
)
COMMIT_DIMENSIONS = ("REACHABLE", "UNREACHABLE", "ABSENT")
FINDINGS = (
    "digest_absent",
    "digest_not_verified",
    "digest_unpinned",
    "digest_head_mismatch",
    "digest_pinned_mismatch",
    "commit_absent",
    "commit_pending",
    "commit_unresolvable",
    "commit_unreachable",
    "commit_unexpected_for_lifecycle",
)

_PRIMARY_SET = frozenset(PRIMARY)
_PROMPT_SET = frozenset(PROMPT_DIMENSIONS)
_COMMIT_SET = frozenset(COMMIT_DIMENSIONS)
_FINDINGS_SET = frozenset(FINDINGS)


def _is_non_neg_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def manifest_blob_shas(root: Path, commit: str, paths: list[str]) -> dict[str, str]:
    """Resolve exact Git blob SHAs for all manifest paths at commit."""
    if not paths:
        return {}
    proc = subprocess.run(
        ["git", "-C", str(root), "ls-tree", "-z", commit, "--", *paths],
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"failed to resolve manifest blob SHAs at {commit}")
    blobs: dict[str, str] = {}
    for entry in proc.stdout.split(b"\x00"):
        if not entry:
            continue
        meta, _, rel = entry.partition(b"\t")
        parts = meta.decode("utf-8", errors="strict").split()
        if len(parts) != 3 or parts[1] != "blob" or not _HEX40_RE.match(parts[2]):
            raise RuntimeError("invalid git ls-tree entry for manifest blob")
        blobs[rel.decode("utf-8", errors="strict")] = parts[2]
    if set(blobs.keys()) != set(paths):
        raise RuntimeError("resolved manifest blob set does not match expected paths")
    return blobs


def _validate_manifest_row(idx: int, row: object, seen_manifests: set[str]) -> None:
    if not isinstance(row, dict):
        raise RuntimeError(f"invalid audit-cache manifest entry at index {idx}")

    manifest_path = row.get("manifest")
    if not isinstance(manifest_path, str) or not manifest_path.strip():
        raise RuntimeError(f"invalid audit-cache manifest path at index {idx}")
    if manifest_path in seen_manifests:
        raise RuntimeError(f"duplicate audit-cache manifest entry: {manifest_path}")
    seen_manifests.add(manifest_path)

    work_item_id = row.get("work_item_id")
    if not isinstance(work_item_id, str) or not work_item_id.strip():
        raise RuntimeError(f"invalid audit-cache work_item_id at index {idx}")

    primary_status = row.get("primary_status")
    if not isinstance(primary_status, str) or primary_status not in _PRIMARY_SET:
        raise RuntimeError(
            f"invalid audit-cache primary_status at index {idx}: {primary_status!r}"
        )

    prompt_dim = row.get("prompt_dimension")
    if not isinstance(prompt_dim, str) or prompt_dim not in _PROMPT_SET:
        raise RuntimeError(
            f"invalid audit-cache prompt_dimension at index {idx}: {prompt_dim!r}"
        )

    commit_dim = row.get("commit_dimension")
    if not isinstance(commit_dim, str) or commit_dim not in _COMMIT_SET:
        raise RuntimeError(
            f"invalid audit-cache commit_dimension at index {idx}: {commit_dim!r}"
        )

    findings = row.get("findings")
    if not isinstance(findings, list) or any(
        not isinstance(item, str) or item not in _FINDINGS_SET for item in findings
    ):
        raise RuntimeError(f"invalid audit-cache findings at index {idx}")

    if not isinstance(row.get("initial_registration_eligible"), bool):
        raise RuntimeError(
            f"invalid audit-cache initial_registration_eligible at index {idx}"
        )


def validate_audit_cache_summary(
    summary: object,
    *,
    expected_manifest_paths: list[str] | None = None,
    expected_summary: dict | None = None,
    cached_manifest_blobs: object = None,
    expected_manifest_blobs: dict[str, str] | None = None,
) -> None:
    """Validate audit-cache summary structure, rows, and aggregate counts."""
    if not isinstance(summary, dict):
        raise RuntimeError("invalid audit-cache summary payload")

    manifest_count = summary.get("manifest_count")
    manifests = summary.get("manifests")
    primary_status = summary.get("primary_status")
    matrix = summary.get("matrix")
    findings = summary.get("findings")

    if (
        not _is_non_neg_int(manifest_count)
        or not isinstance(manifests, list)
        or not isinstance(primary_status, dict)
        or not isinstance(matrix, dict)
        or not isinstance(findings, dict)
    ):
        raise RuntimeError("invalid audit-cache summary payload")

    if manifest_count != len(manifests):
        raise RuntimeError(
            f"audit-cache manifest_count ({manifest_count}) != len(manifests) ({len(manifests)})"
        )

    seen_manifests: set[str] = set()
    expected_primary = {status: 0 for status in PRIMARY}
    expected_matrix = {
        prompt: {commit: 0 for commit in COMMIT_DIMENSIONS}
        for prompt in PROMPT_DIMENSIONS
    }
    expected_findings = {finding: 0 for finding in FINDINGS}

    for idx, row in enumerate(manifests):
        _validate_manifest_row(idx, row, seen_manifests)
        expected_primary[row["primary_status"]] += 1
        expected_matrix[row["prompt_dimension"]][row["commit_dimension"]] += 1
        for finding in row["findings"]:
            expected_findings[finding] += 1

    if expected_manifest_paths is not None and seen_manifests != set(expected_manifest_paths):
        raise RuntimeError("audit-cache manifests do not match repository manifest set")

    if set(primary_status.keys()) != _PRIMARY_SET or any(
        not _is_non_neg_int(primary_status[k]) or primary_status[k] != expected_primary[k]
        for k in PRIMARY
    ):
        raise RuntimeError("audit-cache primary_status counts do not match manifests")

    if set(matrix.keys()) != _PROMPT_SET:
        raise RuntimeError("audit-cache matrix keys do not match expected dimensions")
    for prompt in PROMPT_DIMENSIONS:
        row_dict = matrix[prompt]
        if (
            not isinstance(row_dict, dict)
            or set(row_dict.keys()) != _COMMIT_SET
            or any(
                not _is_non_neg_int(row_dict[c]) or row_dict[c] != expected_matrix[prompt][c]
                for c in COMMIT_DIMENSIONS
            )
        ):
            raise RuntimeError("audit-cache matrix counts do not match manifests")

    if set(findings.keys()) != _FINDINGS_SET or any(
        not _is_non_neg_int(findings[k]) or findings[k] != expected_findings[k]
        for k in FINDINGS
    ):
        raise RuntimeError("audit-cache findings counts do not match manifests")

    if expected_manifest_blobs is not None:
        if not isinstance(cached_manifest_blobs, dict):
            raise RuntimeError("missing or invalid audit-cache manifest_blobs binding")
        if set(cached_manifest_blobs.keys()) != set(expected_manifest_blobs.keys()):
            raise RuntimeError("audit-cache manifest_blobs keys do not match commit")
        for path, expected_sha in expected_manifest_blobs.items():
            actual_sha = cached_manifest_blobs.get(path)
            if not isinstance(actual_sha, str) or actual_sha != expected_sha:
                raise RuntimeError(
                    f"audit-cache manifest blob SHA mismatch for {path}"
                )

    if expected_summary is not None:
        expected_rows = {
            row["manifest"]: row for row in expected_summary.get("manifests", [])
        }
        actual_rows = {row["manifest"]: row for row in manifests}
        if set(actual_rows.keys()) != set(expected_rows.keys()):
            raise RuntimeError("audit-cache manifest set does not match verified Git audit")
        bound_fields = (
            "work_item_id",
            "primary_status",
            "prompt_dimension",
            "commit_dimension",
            "findings",
            "initial_registration_eligible",
        )
        for path, exp_row in expected_rows.items():
            act_row = actual_rows[path]
            for field in bound_fields:
                if act_row.get(field) != exp_row.get(field):
                    raise RuntimeError(
                        f"audit-cache integrity mismatch for {path} field {field}"
                    )
        if (
            primary_status != expected_summary.get("primary_status")
            or matrix != expected_summary.get("matrix")
            or findings != expected_summary.get("findings")
        ):
            raise RuntimeError("audit-cache summary does not match verified Git audit")


def require_audit_cache_hmac_key() -> bytes:
    """Return the non-empty ephemeral HMAC key from environment or fail closed."""
    raw = os.environ.get(AUDIT_CACHE_HMAC_ENV, "")
    if not isinstance(raw, str) or not raw.strip():
        raise RuntimeError(
            f"missing or empty {AUDIT_CACHE_HMAC_ENV} for audit-cache authentication"
        )
    return raw.encode("utf-8")


def compute_audit_cache_hmac(payload: dict, key: bytes) -> str:
    """Compute canonical HMAC-SHA256 over the authenticated audit-cache fields."""
    signed_body = {
        "schema_version": payload.get("schema_version"),
        "commit": payload.get("commit"),
        "base": payload.get("base"),
        "manifest_blobs": payload.get("manifest_blobs"),
        "summary": payload.get("summary"),
    }
    canonical = json.dumps(
        signed_body,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hmac.new(key, canonical, hashlib.sha256).hexdigest()


def build_signed_audit_cache(
    commit: str, base: str, manifest_blobs: dict[str, str], summary: dict
) -> dict:
    """Build and HMAC-sign an audit-cache payload using the ephemeral env key."""
    key = require_audit_cache_hmac_key()
    payload = {
        "schema_version": 1,
        "commit": commit,
        "base": base,
        "manifest_blobs": manifest_blobs,
        "summary": summary,
    }
    payload["hmac_sha256"] = compute_audit_cache_hmac(payload, key)
    return payload


def verify_signed_audit_cache(cached: object) -> dict:
    """Validate audit-cache schema_version and HMAC-SHA256 before trusting payload."""
    key = require_audit_cache_hmac_key()
    if (
        not isinstance(cached, dict)
        or type(cached.get("schema_version")) is not int
        or cached.get("schema_version") != 1
    ):
        raise RuntimeError("invalid audit-cache schema_version")
    mac = cached.get("hmac_sha256")
    if not isinstance(mac, str) or not _HEX64_RE.match(mac):
        raise RuntimeError("missing or invalid audit-cache hmac_sha256")
    expected = compute_audit_cache_hmac(cached, key)
    if not hmac.compare_digest(mac, expected):
        raise RuntimeError("audit-cache hmac_sha256 verification failed")
    return cached
