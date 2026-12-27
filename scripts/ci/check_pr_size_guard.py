#!/usr/bin/env python3
"""Fail-closed PR size hard gate for ``release/*`` PRs.

Enforces per-PR upper bounds on regular PRs targeting ``release/*`` branches:
- Logical changed files (default: 50), excluding bilingual mirror copies under
  ``docs/en/`` and ``docs/zh-CN/`` so a single document is not triple-counted.
- Logical changed lines (``additions + deletions``, default: 4,000), excluding
  bilingual mirror copies and binary files.

Exemptions:
- Any PR targeting ``main`` (``base_ref == "main"``, including ``release/* -> main``
  release-train promotion bundles and ``hotfix/* -> main``) is unconditionally
  exempt so multi-PR release promotions are never blocked.
- Any PR whose explicit ``base_ref`` is outside ``release/*`` (e.g. ``develop``).
- ``hotfix/*`` branches (emergency recovery or authorized full-architecture
  refactors).
- Explicitly authorized 5-proof verified ``main -> release/YYYY-MM-DD`` sync
  PRs (via ``--trusted-main-sync-exempt``; branch name alone is NEVER exempt).

Exit codes:
    0: PR is within limits or matches an explicit exemption.
    1: PR exceeds logical file count and/or logical line delta limits.
    2: Fail-closed inspection error (missing refs, git diff failure, or
       malformed numstat output).
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

DEFAULT_MAX_LOGICAL_FILES = 50
DEFAULT_MAX_LOGICAL_LINES = 4000
MIRROR_PREFIXES = ("docs/en/", "docs/zh-CN/")


class SizeGuardError(Exception):
    """Fail-closed error when PR diff metadata cannot be inspected."""


@dataclass(frozen=True)
class DiffEntry:
    path: str
    old_path: str | None
    added: int
    deleted: int
    is_binary: bool
    is_mirror: bool


@dataclass(frozen=True)
class DiffStats:
    logical_files: int
    total_files: int
    excluded_mirror_files: int
    logical_lines: int
    total_lines: int
    binary_files: int


def is_mirror_path(path: str) -> bool:
    """Return True iff path belongs to a bilingual mirror tree."""
    normalized = path.replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized.startswith(MIRROR_PREFIXES)


def exemption_reason(
    head_ref: str,
    base_ref: str = "",
    *,
    trusted_main_sync_exempt: bool = False,
) -> str | None:
    """Return a human-readable exemption reason if the PR branch is exempt."""
    head = (head_ref or "").strip()
    base = (base_ref or "").strip()
    if base == "main":
        return "base_ref='main' is exempt (all PRs targeting main are unrestricted)"
    if base and not base.startswith("release/"):
        return f"base_ref='{base}' is outside release/* scope (enforced on release/* targets only)"
    if head.startswith("hotfix/") and len(head) > len("hotfix/"):
        return f"head_ref='{head}' matches hotfix/*"
    if trusted_main_sync_exempt:
        return "5-proof verified trusted main->release sync PR"
    return None


def _run_git(args: Sequence[str], *, repo_root: Path | None = None) -> bytes:
    cmd = ["git"]
    if repo_root is not None:
        cmd.extend(["-C", str(repo_root)])
    cmd.extend(args)
    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except OSError as exc:
        raise SizeGuardError(f"cannot execute git: {exc}") from exc
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise SizeGuardError(
            f"git {' '.join(args)} failed (rc={result.returncode})"
            + (f": {detail}" if detail else "")
        )
    return result.stdout


def _validate_ref(ref: str, label: str) -> str:
    cleaned = (ref or "").strip()
    if not cleaned:
        raise SizeGuardError(f"missing required --{label} commit/ref")
    if cleaned.startswith("-"):
        raise SizeGuardError(f"invalid --{label} ref (cannot start with '-'): {cleaned!r}")
    return cleaned


def parse_numstat_z(raw: bytes) -> list[DiffEntry]:
    """Parse ``git diff --numstat -z`` output fail-closed."""
    if not raw:
        return []
    if not raw.endswith(b"\x00"):
        raise SizeGuardError("malformed git diff --numstat -z output: missing trailing NUL")
    parts = raw.split(b"\x00")[:-1]
    entries: list[DiffEntry] = []
    idx = 0
    while idx < len(parts):
        token = parts[idx]
        fields = token.split(b"\t", 2)
        if len(fields) != 3:
            raise SizeGuardError(f"malformed numstat record at index {idx}: {token!r}")
        added_b, deleted_b, path_b = fields

        if added_b == b"-" and deleted_b == b"-":
            is_binary = True
            added = 0
            deleted = 0
        elif added_b.isdigit() and deleted_b.isdigit():
            is_binary = False
            added = int(added_b)
            deleted = int(deleted_b)
        else:
            raise SizeGuardError(
                f"invalid numstat counts at index {idx}: added={added_b!r}, deleted={deleted_b!r}"
            )

        if path_b == b"":
            if idx + 2 >= len(parts):
                raise SizeGuardError(f"truncated rename record at index {idx}")
            old_path = parts[idx + 1].decode("utf-8", errors="surrogateescape")
            new_path = parts[idx + 2].decode("utf-8", errors="surrogateescape")
            if not old_path or not new_path:
                raise SizeGuardError(f"empty rename path at index {idx}")
            mirror = is_mirror_path(old_path) and is_mirror_path(new_path)
            entries.append(
                DiffEntry(
                    path=new_path,
                    old_path=old_path,
                    added=added,
                    deleted=deleted,
                    is_binary=is_binary,
                    is_mirror=mirror,
                )
            )
            idx += 3
        else:
            path = path_b.decode("utf-8", errors="surrogateescape")
            entries.append(
                DiffEntry(
                    path=path,
                    old_path=None,
                    added=added,
                    deleted=deleted,
                    is_binary=is_binary,
                    is_mirror=is_mirror_path(path),
                )
            )
            idx += 1
    return entries


def measure_diff(base: str, head: str, *, repo_root: Path | None = None) -> DiffStats:
    """Compute logical and total diff statistics for ``base...head``."""
    base_ref = _validate_ref(base, "base")
    head_ref = _validate_ref(head, "head")
    _run_git(["rev-parse", "--verify", "--quiet", f"{base_ref}^{{commit}}"], repo_root=repo_root)
    _run_git(["rev-parse", "--verify", "--quiet", f"{head_ref}^{{commit}}"], repo_root=repo_root)
    raw = _run_git(["diff", "--numstat", "-z", f"{base_ref}...{head_ref}"], repo_root=repo_root)
    entries = parse_numstat_z(raw)

    total_files = len(entries)
    excluded_mirror_files = sum(1 for entry in entries if entry.is_mirror)
    logical_files = total_files - excluded_mirror_files
    binary_files = sum(1 for entry in entries if entry.is_binary and not entry.is_mirror)
    total_lines = sum(entry.added + entry.deleted for entry in entries if not entry.is_binary)
    logical_lines = sum(
        entry.added + entry.deleted
        for entry in entries
        if not entry.is_mirror and not entry.is_binary
    )
    return DiffStats(
        logical_files=logical_files,
        total_files=total_files,
        excluded_mirror_files=excluded_mirror_files,
        logical_lines=logical_lines,
        total_lines=total_lines,
        binary_files=binary_files,
    )


def evaluate_pr_size(
    *,
    base: str,
    head: str,
    head_ref: str = "",
    base_ref: str = "",
    max_files: int = DEFAULT_MAX_LOGICAL_FILES,
    max_lines: int = DEFAULT_MAX_LOGICAL_LINES,
    repo_root: Path | None = None,
    trusted_main_sync_exempt: bool = False,
) -> tuple[int, str]:
    """Evaluate PR size limits and return ``(exit_code, message)``."""
    if max_files <= 0 or max_lines <= 0:
        raise SizeGuardError(f"limits must be positive: max_files={max_files}, max_lines={max_lines}")

    reason = exemption_reason(
        head_ref,
        base_ref,
        trusted_main_sync_exempt=trusted_main_sync_exempt,
    )
    if reason is not None:
        return 0, f"PR size guard PASS (exempt: {reason})."

    stats = measure_diff(base, head, repo_root=repo_root)
    metrics = (
        f"logical_files={stats.logical_files}/{max_files} "
        f"(total_files_with_mirrors={stats.total_files}, excluded_mirrors={stats.excluded_mirror_files}), "
        f"logical_lines={stats.logical_lines}/{max_lines} "
        f"(total_lines_with_mirrors={stats.total_lines}, binary_files={stats.binary_files})"
    )

    violations: list[str] = []
    if stats.logical_files > max_files:
        violations.append(
            f"logical changed files {stats.logical_files} exceeds limit {max_files}"
        )
    if stats.logical_lines > max_lines:
        violations.append(
            f"logical changed lines {stats.logical_lines} exceeds limit {max_lines}"
        )

    if violations:
        return (
            1,
            f"PR size guard FAIL: {'; '.join(violations)} [{metrics}]. "
            "Split this PR into smaller focused PRs, or use an authorized hotfix/* branch for emergency/full-architecture changes.",
        )

    return 0, f"PR size guard PASS: {metrics}"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Fail-closed PR size guard (logical file count and line delta limits)."
    )
    parser.add_argument("--base", default="", help="Base commit SHA or Git ref.")
    parser.add_argument("--head", default="", help="Head commit SHA or Git ref.")
    parser.add_argument("--head-ref", default="", help="PR head branch name (for hotfix/sync exemptions).")
    parser.add_argument("--base-ref", default="", help="PR base branch name (for release promotion exemption).")
    parser.add_argument(
        "--trusted-main-sync-exempt",
        action="store_true",
        help="Explicit 5-proof authorization from trusted_main_sync.py.",
    )
    parser.add_argument(
        "--max-files",
        type=int,
        default=DEFAULT_MAX_LOGICAL_FILES,
        help=f"Maximum logical changed files (default: {DEFAULT_MAX_LOGICAL_FILES}).",
    )
    parser.add_argument(
        "--max-lines",
        type=int,
        default=DEFAULT_MAX_LOGICAL_LINES,
        help=f"Maximum logical changed lines additions+deletions (default: {DEFAULT_MAX_LOGICAL_LINES}).",
    )
    parser.add_argument("--repo-root", default="", help="Optional Git repository root directory.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    repo_root = Path(args.repo_root) if args.repo_root else None
    try:
        code, message = evaluate_pr_size(
            base=args.base,
            head=args.head,
            head_ref=args.head_ref,
            base_ref=args.base_ref,
            max_files=args.max_files,
            max_lines=args.max_lines,
            repo_root=repo_root,
            trusted_main_sync_exempt=args.trusted_main_sync_exempt,
        )
    except SizeGuardError as exc:
        print(f"::error::PR size guard failed closed: {exc}", file=sys.stderr)
        return 2

    if code == 0:
        print(message)
    else:
        print(f"::error::{message}", file=sys.stderr)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
