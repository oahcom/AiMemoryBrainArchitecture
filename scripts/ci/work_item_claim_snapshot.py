"""Snapshot-boundary helpers for work-item claim reconciliation."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Callable, Mapping, Type


class AuthorityIncompleteError(RuntimeError):
    """Authority evidence cannot be read or held at one consistent snapshot."""


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def bounded_env_int(
    environ: Mapping[str, str],
    name: str,
    default: int,
    minimum: int,
    maximum: int,
    error_cls: Type[RuntimeError],
) -> int:
    """Read one bounded integer setting and fail closed on invalid input."""
    raw = environ.get(name)
    try:
        value = default if raw is None else int(raw)
    except ValueError as exc:
        raise error_cls(f"{name} must be an integer") from exc
    if not minimum <= value <= maximum:
        raise error_cls(f"{name} must be between {minimum} and {maximum}")
    return value


def snapshot_digest(
    repo_root: Path,
    a_prefix: str,
    events_prefix: str,
    b_ref: str,
    tree_ref: str,
    git_runner: Callable,
    incomplete_error: Type[RuntimeError],
) -> str:
    """Fingerprint every ref consumed by the three-way read."""
    lines: list[str] = []
    for prefix in (a_prefix, events_prefix):
        result = git_runner(repo_root, "for-each-ref", "--format=%(refname) %(objectname)", prefix)
        if result.returncode:
            raise incomplete_error(f"SNAPSHOT_REF_ENUMERATION_FAILED: {prefix}: {result.stderr.strip()}")
        lines.extend(result.stdout.splitlines())
    for label, ref in (("B", b_ref), ("TREE", tree_ref)):
        result = git_runner(repo_root, "rev-parse", "--verify", f"{ref}^{{commit}}")
        if result.returncode:
            raise incomplete_error(f"SNAPSHOT_REF_UNREADABLE: {label} {ref}: {result.stderr.strip()}")
        lines.append(f"{label} {ref} {result.stdout.strip()}")
    return hashlib.sha256("\n".join(sorted(lines)).encode("utf-8")).hexdigest()


def reconcile_settings(environ: Mapping[str, str], incomplete_error: Type[RuntimeError]) -> tuple[int, float]:
    """Read bounded retries and backoff; reject unsafe or malformed values."""
    return (
        bounded_env_int(environ, "AIMBA_RECONCILE_RETRIES", 3, 1, 5, incomplete_error),
        bounded_env_int(environ, "AIMBA_RECONCILE_BACKOFF_MS", 100, 0, 3000, incomplete_error) / 1000,
    )
