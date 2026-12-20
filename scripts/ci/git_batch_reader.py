#!/usr/bin/env python3
"""Bounded, process-group-safe reader for Git's persistent cat-file protocols."""
from __future__ import annotations

import atexit
import ctypes
import os
import selectors
import signal
import subprocess
import sys
import time
from pathlib import Path

READ_TIMEOUT_ENV = "GIT_BATCH_READ_TIMEOUT_SECONDS"
CLOSE_GRACE_ENV = "GIT_BATCH_CLOSE_GRACE_SECONDS"


class GitBatchEOFError(EOFError, RuntimeError):
    """Unexpected cat-file EOF preserving I/O and fail-closed contracts."""


def _bounded_float(name: str, default: float, minimum: float, maximum: float) -> float:
    raw = os.environ.get(name)
    try:
        value = default if raw is None else float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a number in [{minimum}, {maximum}]") from exc
    if not minimum <= value <= maximum:
        raise ValueError(f"{name} must be in [{minimum}, {maximum}]")
    return value


def _parent_death_signal() -> None:
    """Ask Linux to terminate the child if this process disappears."""
    if sys.platform.startswith("linux"):
        libc = ctypes.CDLL(None, use_errno=True)
        if libc.prctl(1, signal.SIGTERM, 0, 0, 0) != 0:  # PR_SET_PDEATHSIG
            os._exit(127)
        if os.getppid() == 1:
            os.kill(os.getpid(), signal.SIGTERM)


class GitBatchReader:
    """Share one bounded --batch and --batch-check process per repository."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.read_timeout = _bounded_float(READ_TIMEOUT_ENV, 10.0, 0.05, 120.0)
        self.close_grace = _bounded_float(CLOSE_GRACE_ENV, 0.5, 0.05, 10.0)
        self._processes: dict[str, subprocess.Popen[bytes] | None] = {"batch": None, "check": None}
        self._buffers: dict[str, bytearray] = {"batch": bytearray(), "check": bytearray()}
        self._atexit_registered = False

    def __enter__(self) -> "GitBatchReader":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def _ensure(self, mode: str) -> subprocess.Popen[bytes]:
        proc = self._processes[mode]
        if proc is not None and proc.poll() is None:
            return proc
        if proc is not None:
            self._drop(mode)
        option = "--batch" if mode == "batch" else "--batch-check"
        try:
            proc = subprocess.Popen(
                ["git", "cat-file", option], cwd=self.root,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, bufsize=0, start_new_session=True,
                preexec_fn=_parent_death_signal if sys.platform.startswith("linux") else None,
            )
        except OSError as exc:
            raise RuntimeError(f"cannot start git cat-file {option}: {exc}") from exc
        assert proc.stdin is not None and proc.stdout is not None
        os.set_blocking(proc.stdin.fileno(), False)
        os.set_blocking(proc.stdout.fileno(), False)
        self._processes[mode] = proc
        self._buffers[mode].clear()
        if not self._atexit_registered:
            atexit.register(self.close)
            self._atexit_registered = True
        return proc

    def _wait(self, fd: int, event: int, deadline: float) -> None:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("git cat-file operation timed out")
        with selectors.DefaultSelector() as selector:
            selector.register(fd, event)
            if not selector.select(remaining):
                raise TimeoutError("git cat-file operation timed out")

    def _write(self, mode: str, proc: subprocess.Popen[bytes], payload: bytes, deadline: float) -> None:
        assert proc.stdin is not None
        view = memoryview(payload)
        while view:
            self._wait(proc.stdin.fileno(), selectors.EVENT_WRITE, deadline)
            try:
                count = os.write(proc.stdin.fileno(), view)
            except BlockingIOError:
                continue
            if count <= 0:
                raise BrokenPipeError("git cat-file stdin closed")
            view = view[count:]

    def _read(self, mode: str, proc: subprocess.Popen[bytes], size: int, deadline: float) -> bytes:
        assert proc.stdout is not None
        result = bytearray()
        buffer = self._buffers[mode]
        while len(result) < size:
            if buffer:
                take = min(size - len(result), len(buffer))
                result.extend(buffer[:take])
                del buffer[:take]
                continue
            self._wait(proc.stdout.fileno(), selectors.EVENT_READ, deadline)
            try:
                chunk = os.read(proc.stdout.fileno(), max(4096, size - len(result)))
            except BlockingIOError:
                continue
            if not chunk:
                raise GitBatchEOFError("unexpected EOF from git cat-file")
            buffer.extend(chunk)
        return bytes(result)

    def _readline(self, mode: str, proc: subprocess.Popen[bytes], deadline: float) -> bytes:
        assert proc.stdout is not None
        buffer = self._buffers[mode]
        while True:
            newline = buffer.find(b"\n")
            if newline >= 0:
                line = bytes(buffer[:newline + 1])
                del buffer[:newline + 1]
                return line
            self._wait(proc.stdout.fileno(), selectors.EVENT_READ, deadline)
            try:
                chunk = os.read(proc.stdout.fileno(), 4096)
            except BlockingIOError:
                continue
            if not chunk:
                raise GitBatchEOFError("unexpected EOF from git cat-file")
            buffer.extend(chunk)
            if len(buffer) > 8192:
                raise RuntimeError("git cat-file header exceeded 8192 bytes")

    @staticmethod
    def _parse_header(line: bytes, spec: str) -> tuple[str, str, int] | None:
        if not line.endswith(b"\n"):
            raise RuntimeError(f"malformed git cat-file header for {spec!r}")
        parts = line.rstrip(b"\r\n").split()
        if len(parts) >= 2 and parts[-1] in (b"missing", b"ambiguous"):
            return None
        if len(parts) != 3:
            raise RuntimeError(f"malformed git cat-file header for {spec!r}: {line!r}")
        try:
            oid, kind, size = parts[0].decode("ascii"), parts[1].decode("ascii"), int(parts[2])
        except (UnicodeDecodeError, ValueError) as exc:
            raise RuntimeError(f"malformed git cat-file header for {spec!r}: {line!r}") from exc
        if len(oid) != 40 or any(ch not in "0123456789abcdefABCDEF" for ch in oid) or kind not in {"blob", "tree", "commit", "tag"} or size < 0:
            raise RuntimeError(f"malformed git cat-file header for {spec!r}: {line!r}")
        return oid.lower(), kind, size

    def _request(self, mode: str, spec: str) -> tuple[str, str, int, bytes | None] | None:
        if any(ch in spec for ch in "\r\n\x00"):
            return None
        proc = self._ensure(mode)
        deadline = time.monotonic() + self.read_timeout
        try:
            self._write(mode, proc, spec.encode("utf-8") + b"\n", deadline)
            parsed = self._parse_header(self._readline(mode, proc, deadline), spec)
            if parsed is None:
                return None
            oid, kind, size = parsed
            if mode == "check":
                return oid, kind, size, None
            payload = self._read(mode, proc, size, deadline)
            if self._read(mode, proc, 1, deadline) != b"\n":
                raise RuntimeError(f"malformed git cat-file payload terminator for {spec!r}")
            return oid, kind, size, payload
        except (OSError, EOFError, TimeoutError, RuntimeError):
            self._drop(mode)
            raise

    def batch_check(self, spec: str) -> tuple[str, str, int] | None:
        result = self._request("check", spec)
        return (result[0], result[1], result[2]) if result else None

    def batch_read(self, spec: str) -> tuple[str, str, bytes] | None:
        result = self._request("batch", spec)
        return (result[0], result[1], result[3] or b"") if result else None

    def read_blob(self, spec: str) -> bytes | None:
        result = self.batch_read(spec)
        return result[2] if result is not None and result[1] == "blob" else None

    def _drop(self, mode: str) -> None:
        proc = self._processes.get(mode)
        self._processes[mode] = None
        self._buffers[mode].clear()
        if proc is None:
            return
        if proc.stdin is not None:
            try:
                proc.stdin.close()
            except OSError:
                pass
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            proc.wait(timeout=self.close_grace)
        except subprocess.TimeoutExpired:
            pass
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            proc.wait(timeout=self.close_grace)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=self.close_grace)
        for pipe in (proc.stdout, proc.stderr):
            if pipe is not None:
                try:
                    pipe.close()
                except OSError:
                    pass

    def close(self) -> None:
        for mode in tuple(self._processes):
            self._drop(mode)
        if self._atexit_registered:
            atexit.unregister(self.close)
            self._atexit_registered = False
