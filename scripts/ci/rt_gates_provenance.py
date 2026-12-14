#!/usr/bin/env python3
"""Fail-closed Git commit SHA provenance helpers for RT gate runners (#3328)."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

UNKNOWN_COMMIT_SHA = "UNKNOWN"
COMMIT_SHA_RE = re.compile(r"^[0-9a-f]{40}$")


class CommitShaResolutionError(RuntimeError):
    """Raised when HEAD commit SHA cannot be resolved to a valid 40-hex SHA."""


def validate_commit_sha(sha: object) -> str:
    """Validate that `sha` is a concrete 40-char lowercase hex commit SHA.

    Rejects `UNKNOWN`, empty strings, non-strings, and non-40-hex values.
    """
    if not isinstance(sha, str):
        raise CommitShaResolutionError(
            f"commit SHA must be a 40-character lowercase hex string, got {type(sha).__name__}"
        )
    cleaned = sha.strip()
    if not cleaned or cleaned.upper() == UNKNOWN_COMMIT_SHA:
        raise CommitShaResolutionError(
            "UNKNOWN commit SHA is forbidden; fail-closed provenance requires a concrete Git HEAD SHA"
        )
    if not COMMIT_SHA_RE.fullmatch(cleaned):
        raise CommitShaResolutionError(
            f"invalid commit SHA {cleaned!r}; expected 40 lowercase hex characters"
        )
    if cleaned == "0" * 40:
        raise CommitShaResolutionError(
            "all-zero commit SHA is forbidden; fail-closed provenance requires a concrete Git HEAD SHA"
        )
    return cleaned


def resolve_commit_sha_strict(repo_root: Path, timeout: int = 60) -> str:
    """Resolve `git rev-parse HEAD` fail-closed; never returns `UNKNOWN`."""
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise CommitShaResolutionError(
            f"cannot resolve HEAD commit SHA in {repo_root}: {exc}"
        ) from exc

    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()
        raise CommitShaResolutionError(
            f"git rev-parse HEAD failed (rc={completed.returncode}) in {repo_root}: {detail}"
        )

    return validate_commit_sha(completed.stdout)
