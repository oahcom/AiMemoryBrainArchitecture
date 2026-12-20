#!/usr/bin/env python3
"""Git subprocess, cat-file batch reader, and manifest discovery helpers.

Extracted from ``scripts/ci/check_prompt_commit_trace.py`` to keep production
modules strictly below the 1,000-line cap while preserving all public and
internal exports on ``check_prompt_commit_trace``.
"""
from __future__ import annotations

import re
import subprocess

try:
    from .git_batch_reader import GitBatchReader
except ImportError:
    from git_batch_reader import GitBatchReader
from pathlib import Path

_VALID_GIT_KINDS = frozenset({"blob", "tree", "commit", "tag"})
HEX40 = re.compile(r"^[0-9a-f]{40}$")
PLACEHOLDERS = {
    "", "PENDING", "NOT_STARTED", "NOT_VERIFIED", "NOT_RECORDED",
    "NOT_APPLICABLE", "N/A", "NULL", "NONE",
}


def git(root: Path, *args: str, check: bool = True) -> bytes:
    proc = subprocess.run(
        ["git", *args],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check and proc.returncode:
        raise RuntimeError(
            proc.stderr.decode("utf-8", "replace").strip()
            or f"git {' '.join(args)} exited {proc.returncode}"
        )
    return proc.stdout


def real(value: object) -> bool:
    return (
        isinstance(value, str)
        and value.strip().upper() not in PLACEHOLDERS
    )


def resolve_commit(root: Path, value: object) -> str | None:
    if not real(value) or not re.fullmatch(r"[0-9a-fA-F]{7,40}", str(value)):
        return None
    resolved = git(
        root, "rev-parse", "--verify", f"{value}^{{commit}}", check=False
    ).decode("ascii", "replace").strip().lower()
    return resolved if HEX40.fullmatch(resolved) else None


def is_ancestor(root: Path, ancestor: str | None, descendant: str | None) -> bool:
    if not ancestor or not descendant:
        return False
    proc = subprocess.run(
        ["git", "merge-base", "--is-ancestor", ancestor, descendant],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proc.returncode not in (0, 1):
        raise RuntimeError(
            proc.stderr.decode("utf-8", "replace").strip()
            or "git merge-base --is-ancestor failed"
        )
    return proc.returncode == 0


def read_path_at_commit(
    root: Path, commit: str, path: object
) -> bytes | None:
    if not real(path):
        return None
    raw = str(path)
    if "\\" in raw or raw.startswith("/") or ".." in Path(raw).parts:
        raise ValueError(f"manifest path is not repository-relative: {path}")
    proc = subprocess.run(
        ["git", "show", f"{commit}:{raw}"],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    return proc.stdout if proc.returncode == 0 else None


def read_git_blob(root: Path, oid: object) -> bytes | None:
    if not isinstance(oid, str) or not HEX40.fullmatch(oid.lower()):
        return None
    kind = git(root, "cat-file", "-t", oid, check=False).decode().strip()
    if kind != "blob":
        return None
    proc = subprocess.run(
        ["git", "cat-file", "blob", oid],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    return proc.stdout if proc.returncode == 0 else None


class _GitBatchReader:
    """Persistent git cat-file --batch / --batch-check reader with caches."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self._reader = GitBatchReader(root)
        self._resolve_commit_cache: dict[str, str | None] = {}
        self._is_ancestor_cache: dict[tuple[str, str], bool] = {}
        self._path_cache: dict[tuple[str, str], bytes | None] = {}
        self._blob_cache: dict[str, bytes | None] = {}
        self._path_oid_cache: dict[tuple[str, str], str] = {}

    @staticmethod
    def _parse_header(header_line: bytes, spec: str) -> tuple[str, str, int] | None:
        return GitBatchReader._parse_header(header_line, spec)

    def batch_check(self, spec: str) -> tuple[str, str, int] | None:
        return self._reader.batch_check(spec)

    def batch_read(self, spec: str) -> tuple[str, str, bytes] | None:
        return self._reader.batch_read(spec)

    def resolve_commit(self, value: object) -> str | None:
        if not real(value) or not re.fullmatch(r"[0-9a-fA-F]{7,40}", str(value)):
            return None
        key = str(value)
        if key in self._resolve_commit_cache:
            return self._resolve_commit_cache[key]
        info = self.batch_check(f"{key}^{{commit}}")
        resolved = info[0] if info is not None and info[1] == "commit" and HEX40.fullmatch(info[0]) else None
        self._resolve_commit_cache[key] = resolved
        return resolved

    def is_ancestor(self, ancestor: str | None, descendant: str | None) -> bool:
        if not ancestor or not descendant:
            return False
        key = (ancestor, descendant)
        if key in self._is_ancestor_cache:
            return self._is_ancestor_cache[key]
        if ancestor == descendant:
            self._is_ancestor_cache[key] = True
            return True
        result = is_ancestor(self.root, ancestor, descendant)
        self._is_ancestor_cache[key] = result
        return result

    def read_path_at_commit(self, commit: str, path: object) -> bytes | None:
        if not real(path):
            return None
        raw = str(path)
        if "\x00" in raw or "\\" in raw:
            raise ValueError(f"unsupported character in path: {path}")
        if raw.startswith("/") or ".." in Path(raw).parts:
            raise ValueError(f"manifest path is not repository-relative: {path}")
        key = (commit, raw)
        if key in self._path_cache:
            return self._path_cache[key]
        entry = self.batch_read(f"{commit}:{raw}")
        if entry is None:
            self._path_cache[key] = None
            return None
        _oid, kind, payload = entry
        if kind == "blob":
            self._path_cache[key] = payload
            return payload
        fallback = read_path_at_commit(self.root, commit, raw)
        self._path_cache[key] = fallback
        return fallback

    def read_git_blob(self, oid: object) -> bytes | None:
        if not isinstance(oid, str) or not HEX40.fullmatch(oid.lower()):
            return None
        norm_oid = oid.lower()
        if norm_oid in self._blob_cache:
            return self._blob_cache[norm_oid]
        entry = self.batch_read(norm_oid)
        payload = entry[2] if entry is not None and entry[1] == "blob" else None
        self._blob_cache[norm_oid] = payload
        return payload

    def resolve_path_blob_oid(self, commit: str, path: object) -> str:
        key = (commit, str(path))
        if key in self._path_oid_cache:
            return self._path_oid_cache[key]
        info = self.batch_check(f"{commit}:{path}")
        oid = info[0] if info is not None else ""
        self._path_oid_cache[key] = oid
        return oid

    def close(self) -> None:
        self._reader.close()

    def __enter__(self) -> "_GitBatchReader":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


def manifest_paths(root: Path, commit: str) -> list[str]:
    raw = git(root, "ls-tree", "-r", "-z", "--name-only", commit).split(b"\x00")
    paths = sorted(
        p for p in (b.decode("utf-8", "replace") for b in raw if b)
        if p.startswith("14-ai-development/work-items/") and p.endswith("/manifest.yaml")
    )
    if any("\n" in p or "\r" in p or "\\" in p for p in paths):
        raise RuntimeError("unsupported newline or backslash in manifest path")
    return paths

