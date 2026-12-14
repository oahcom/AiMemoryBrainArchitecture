#!/usr/bin/env python3
"""Normalized Git diff fingerprint and ancestry helpers for release PR gates.

Byte-for-byte aligned with `oahcom/aimba-release-train`
`scripts/ci/_release_train_diff_fingerprint.py`, including fail-closed guards for:
1. Non-unique merge-base (`git merge-base --all` count != 1, e.g. criss-cross merges).
2. Empty diff (`git diff --raw` produces 0 change records).
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
import time
from pathlib import Path

DIFF_FINGERPRINT_HEX_LEN = 32
DIFF_FP_RE = re.compile(r"^[0-9a-f]{16,64}$")
FP_RE = re.compile(r"^[0-9a-fA-F]{16,64}$")
_GIT_SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")
_SAFE_REF_RE = re.compile(r"^(?!-)(?!.*\.\.)[^\s\x00-\x1f\x7f]+$")
_FP_DOMAIN_PREFIX = b"aimba-pr-diff-fingerprint-v1\n"
_GIT_SAFE_FLAGS = ("--no-replace-objects", "-c", "core.fsmonitor=false", "-c", "diff.external=")


def _git_env() -> dict[str, str]:
    """Return sanitized environment isolating git from mutable global/replace metadata."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_NO_REPLACE_OBJECTS"] = "1"
    env["GIT_CONFIG_GLOBAL"] = "/dev/null"
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def _remaining_timeout(deadline: float) -> float | None:
    rem = deadline - time.monotonic()
    return rem if rem > 0.0 else None


def normalize_diff_fingerprint(fp: str | None) -> str:
    """Normalize a diff fingerprint hex string, or return '' if invalid/empty."""
    raw = str(fp or "").strip().lower()
    return raw if DIFF_FP_RE.fullmatch(raw) else ""


def pr_diff_fingerprint_matches(expected_fp: str | None, actual_fp: str | None) -> bool:
    """Return True iff both fingerprints are valid non-empty hex strings and match exactly."""
    norm_exp = normalize_diff_fingerprint(expected_fp)
    norm_act = normalize_diff_fingerprint(actual_fp)
    return bool(norm_exp and norm_act and norm_exp == norm_act)


def _resolve_commit_sha(root_path: Path, ref: str, *, timeout: float) -> str | None:
    """Resolve a safe git ref or SHA to a 40-char lowercase commit SHA, or None."""
    cleaned = str(ref or "").strip()
    if timeout <= 0.0 or not cleaned or not _SAFE_REF_RE.fullmatch(cleaned):
        return None
    try:
        proc = subprocess.run(
            ["git", *_GIT_SAFE_FLAGS, "-C", str(root_path), "rev-parse", "--verify", "--quiet", f"{cleaned}^{{commit}}"],
            capture_output=True,
            text=True,
            timeout=timeout,
            env=_git_env(),
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    resolved = (proc.stdout or "").strip().lower()
    return resolved if _GIT_SHA_RE.fullmatch(resolved) else None


def compute_pr_diff_fingerprint(
    repo_root: Path | str | None,
    base_ref: str,
    head_sha: str,
    *,
    timeout: float = 15.0,
    deadline: float | None = None,
) -> str | None:
    """Compute stable SHA-256 fingerprint of `git diff --raw --no-renames --no-abbrev --ignore-submodules=none --no-ext-diff -z <mb>..<head>`.

    Returns a 32-char lowercase hex digest when both commits exist in `repo_root`, have a
    unique merge-base, and produce a non-empty cleanly parsed raw diff; otherwise returns
    None (Fail-Closed).
    Pure `update-branch` merges (no business code or conflict edits) produce an identical digest.
    """
    if repo_root is None:
        return None
    root_path = Path(repo_root)
    if not root_path.is_dir():
        return None

    norm_head = str(head_sha or "").strip().lower()
    if not _GIT_SHA_RE.fullmatch(norm_head):
        return None

    eff_deadline = deadline if deadline is not None else (time.monotonic() + max(0.0, float(timeout)))
    rem = _remaining_timeout(eff_deadline)
    if rem is None:
        return None
    resolved_base = _resolve_commit_sha(root_path, base_ref, timeout=rem)
    if not resolved_base:
        return None
    rem = _remaining_timeout(eff_deadline)
    if rem is None:
        return None
    resolved_head = _resolve_commit_sha(root_path, norm_head, timeout=rem)
    if not resolved_head:
        return None

    rem = _remaining_timeout(eff_deadline)
    if rem is None:
        return None
    try:
        mb = subprocess.run(
            ["git", *_GIT_SAFE_FLAGS, "-C", str(root_path), "merge-base", "--all", resolved_base, resolved_head],
            capture_output=True,
            text=True,
            timeout=rem,
            env=_git_env(),
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if mb.returncode != 0:
        return None

    bases = [line.strip().lower() for line in (mb.stdout or "").splitlines() if line.strip()]
    if len(bases) != 1:
        return None
    merge_base = bases[0]
    if not _GIT_SHA_RE.fullmatch(merge_base):
        return None

    rem = _remaining_timeout(eff_deadline)
    if rem is None:
        return None
    try:
        diff = subprocess.run(
            [
                "git",
                *_GIT_SAFE_FLAGS,
                "-C",
                str(root_path),
                "diff",
                "--raw",
                "--no-renames",
                "--no-abbrev",
                "--ignore-submodules=none",
                "--no-ext-diff",
                "-z",
                f"{merge_base}..{resolved_head}",
            ],
            capture_output=True,
            timeout=rem,
            env=_git_env(),
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if diff.returncode != 0:
        return None

    raw_out = diff.stdout
    if isinstance(raw_out, str):
        raw_bytes = raw_out.encode("utf-8", errors="surrogateescape")
    elif isinstance(raw_out, (bytes, bytearray)):
        raw_bytes = bytes(raw_out)
    else:
        raw_bytes = b""

    records: list[tuple[bytes, str, str, str, str, str]] = []
    if raw_bytes:
        tokens = raw_bytes.split(b"\x00")
        if tokens and tokens[-1] == b"":
            tokens.pop()
        if len(tokens) % 2 != 0:
            return None
        for idx in range(0, len(tokens), 2):
            meta_b = tokens[idx]
            path_b = tokens[idx + 1]
            try:
                meta = meta_b.decode("ascii").strip()
            except UnicodeDecodeError:
                return None
            if not meta.startswith(":"):
                return None
            parts = meta[1:].split()
            if len(parts) != 5:
                return None
            src_mode, dst_mode, src_sha, dst_sha, status = parts
            records.append(
                (path_b, status.upper(), src_mode, dst_mode, src_sha.lower(), dst_sha.lower())
            )

    if not records:
        return None

    digest = hashlib.sha256()
    digest.update(_FP_DOMAIN_PREFIX)
    for path_b, status, src_mode, dst_mode, src_sha, dst_sha in sorted(records):
        digest.update(f"{status}\t{src_mode}\t{dst_mode}\t{src_sha}\t{dst_sha}\t".encode("ascii"))
        digest.update(path_b)
        digest.update(b"\x00")
    return digest.hexdigest()[:DIFF_FINGERPRINT_HEX_LEN]


def is_git_ancestor(
    repo_root: Path | str | None,
    ancestor_sha: str,
    descendant_sha: str,
    *,
    timeout: float = 15.0,
    deadline: float | None = None,
) -> bool:
    """Return True iff `ancestor_sha` is a Git ancestor of `descendant_sha` in `repo_root`."""
    if repo_root is None:
        return False
    root_path = Path(repo_root)
    if not root_path.is_dir():
        return False
    norm_anc = str(ancestor_sha or "").strip().lower()
    norm_desc = str(descendant_sha or "").strip().lower()
    if not (_GIT_SHA_RE.fullmatch(norm_anc) and _GIT_SHA_RE.fullmatch(norm_desc)):
        return False
    eff_timeout = (deadline - time.monotonic()) if deadline is not None else float(timeout)
    if eff_timeout <= 0.0:
        return False
    try:
        proc = subprocess.run(
            ["git", *_GIT_SAFE_FLAGS, "-C", str(root_path), "merge-base", "--is-ancestor", norm_anc, norm_desc],
            capture_output=True,
            timeout=eff_timeout,
            env=_git_env(),
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return proc.returncode == 0
