#!/usr/bin/env python3
"""Git subprocess, cat-file batch reader, and manifest discovery helpers.

Extracted from ``scripts/ci/check_prompt_commit_trace.py`` to keep production
modules strictly below the 1,000-line cap while preserving all public and
internal exports on ``check_prompt_commit_trace``.
"""
from __future__ import annotations

import re
import subprocess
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
        self._batch_proc: subprocess.Popen[bytes] | None = None
        self._check_proc: subprocess.Popen[bytes] | None = None
        self._resolve_commit_cache: dict[str, str | None] = {}
        self._is_ancestor_cache: dict[tuple[str, str], bool] = {}
        self._path_cache: dict[tuple[str, str], bytes | None] = {}
        self._blob_cache: dict[str, bytes | None] = {}
        self._path_oid_cache: dict[tuple[str, str], str] = {}

    def _ensure_batch(self) -> subprocess.Popen[bytes]:
        if self._batch_proc is None:
            self._batch_proc = subprocess.Popen(
                ["git", "cat-file", "--batch"], cwd=self.root,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            )
        return self._batch_proc

    def _ensure_check(self) -> subprocess.Popen[bytes]:
        if self._check_proc is None:
            self._check_proc = subprocess.Popen(
                ["git", "cat-file", "--batch-check"], cwd=self.root,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            )
        return self._check_proc

    @staticmethod
    def _parse_header(header_line: bytes, spec: str) -> tuple[str, str, int] | None:
        if not header_line or not header_line.endswith(b"\n"):
            raise RuntimeError(f"unexpected EOF from git cat-file for {spec!r}")
        line = header_line.rstrip(b"\r\n")
        parts = line.split()
        if len(parts) >= 2 and parts[-1] == b"missing":
            return None
        if len(parts) != 3:
            raise RuntimeError(f"malformed git cat-file header for {spec!r}: {line!r}")
        try:
            oid = parts[0].decode("ascii").lower()
            kind = parts[1].decode("ascii")
            size = int(parts[2])
        except (UnicodeDecodeError, ValueError) as exc:
            raise RuntimeError(f"malformed git cat-file header for {spec!r}: {line!r}") from exc
        if not HEX40.fullmatch(oid) or kind not in _VALID_GIT_KINDS or size < 0:
            raise RuntimeError(f"malformed git cat-file header for {spec!r}: {line!r}")
        return oid, kind, size

    @staticmethod
    def _read_exact(stream, size: int, spec: str) -> bytes:
        chunks: list[bytes] = []
        remaining = size
        while remaining > 0:
            chunk = stream.read(remaining)
            if not chunk:
                raise RuntimeError(f"truncated git cat-file payload for {spec!r}")
            chunks.append(chunk)
            remaining -= len(chunk)
        return b"".join(chunks)

    def batch_check(self, spec: str) -> tuple[str, str, int] | None:
        if "\n" in spec or "\r" in spec or "\x00" in spec:
            return None
        proc = self._ensure_check()
        assert proc.stdin is not None and proc.stdout is not None
        proc.stdin.write((spec + "\n").encode("utf-8"))
        proc.stdin.flush()
        return self._parse_header(proc.stdout.readline(), spec)

    def batch_read(self, spec: str) -> tuple[str, str, bytes] | None:
        if "\n" in spec or "\r" in spec or "\x00" in spec:
            return None
        proc = self._ensure_batch()
        assert proc.stdin is not None and proc.stdout is not None
        proc.stdin.write((spec + "\n").encode("utf-8"))
        proc.stdin.flush()
        parsed = self._parse_header(proc.stdout.readline(), spec)
        if parsed is None:
            return None
        oid, kind, size = parsed
        payload = self._read_exact(proc.stdout, size, spec)
        if proc.stdout.read(1) != b"\n":
            raise RuntimeError(f"malformed git cat-file terminator for {spec!r}")
        return oid, kind, payload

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
        for proc in (self._batch_proc, self._check_proc):
            if proc is None:
                continue
            try:
                if proc.stdin is not None:
                    proc.stdin.close()
            except OSError:
                pass
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
                try:
                    if proc.stdout is not None:
                        proc.stdout.close()
                except OSError:
                    pass
        self._batch_proc = None
        self._check_proc = None


def manifest_paths(root: Path, commit: str) -> list[str]:
    raw = git(root, "ls-tree", "-r", "-z", "--name-only", commit).split(b"\x00")
    paths = sorted(
        p for p in (b.decode("utf-8", "replace") for b in raw if b)
        if p.startswith("14-ai-development/work-items/") and p.endswith("/manifest.yaml")
    )
    if any("\n" in p or "\r" in p or "\\" in p for p in paths):
        raise RuntimeError("unsupported newline or backslash in manifest path")
    return paths

