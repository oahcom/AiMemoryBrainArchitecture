
#!/usr/bin/env python3
"""Run a command, save stdout to a file, and expose failures in CI logs.

The output file retains stdout exactly, including when the child exits
non-zero. Successful stdout is not duplicated into the job log. Stderr is
forwarded on success; on failure both streams and the exit code are logged.
"""

import os
from pathlib import Path
import subprocess
import sys

DEFAULT_TIMEOUT_SECONDS = 600.0
MAX_TIMEOUT_SECONDS = 3600.0


def _resolve_timeout_seconds() -> float | None:
    raw = os.environ.get("RUN_CAPTURED_TIMEOUT_SECONDS")
    if raw is None or not raw.strip():
        return DEFAULT_TIMEOUT_SECONDS
    try:
        value = float(raw.strip())
    except ValueError:
        print(
            f"INVALID RUN_CAPTURED_TIMEOUT_SECONDS: {raw!r} (must be a positive number)",
            file=sys.stderr,
        )
        return None
    if value <= 0 or value > MAX_TIMEOUT_SECONDS or value != value:
        print(
            f"INVALID RUN_CAPTURED_TIMEOUT_SECONDS: {raw!r} (must be in (0, {MAX_TIMEOUT_SECONDS}])",
            file=sys.stderr,
        )
        return None
    return value


def _to_bytes(data) -> bytes:
    if data is None:
        return b""
    if isinstance(data, bytes):
        return data
    return str(data).encode("utf-8", errors="replace")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) < 3 or argv[1] != "--":
        print(
            "usage: run_captured.py OUTPUT_FILE -- COMMAND [ARG ...]",
            file=sys.stderr,
        )
        return 2

    output_path = Path(argv[0])
    command = argv[2:]
    timeout_seconds = _resolve_timeout_seconds()
    if timeout_seconds is None:
        return 2

    try:
        completed = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=timeout_seconds,
        )
    except subprocess.TimeoutExpired as exc:
        stdout_bytes = _to_bytes(exc.stdout)
        stderr_bytes = _to_bytes(exc.stderr)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(stdout_bytes)
        sys.stdout.write(
            f"CAPTURED COMMAND TIMED OUT AFTER {timeout_seconds:g}s\n"
        )
        sys.stdout.write("----- CAPTURED COMMAND STDOUT BEGIN -----\n")
        sys.stdout.flush()
        if stdout_bytes:
            sys.stdout.buffer.write(stdout_bytes)
            if not stdout_bytes.endswith(b"\n"):
                sys.stdout.buffer.write(b"\n")
        sys.stdout.write("----- CAPTURED COMMAND STDOUT END -----\n")
        sys.stdout.write("----- CAPTURED COMMAND STDERR BEGIN -----\n")
        sys.stdout.flush()
        if stderr_bytes:
            sys.stdout.buffer.write(stderr_bytes)
            if not stderr_bytes.endswith(b"\n"):
                sys.stdout.buffer.write(b"\n")
        sys.stdout.write("----- CAPTURED COMMAND STDERR END -----\n")
        sys.stdout.flush()
        return 124
    except OSError as exc:
        print(f"CAPTURED COMMAND COULD NOT START: {exc}", file=sys.stderr)
        return 127

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(completed.stdout)

    if completed.returncode == 0:
        if completed.stderr:
            sys.stderr.buffer.write(completed.stderr)
            sys.stderr.buffer.flush()
        return 0

    sys.stdout.write(
        f"CAPTURED COMMAND EXIT CODE: {completed.returncode}\n"
    )
    sys.stdout.write("----- CAPTURED COMMAND STDOUT BEGIN -----\n")
    sys.stdout.flush()
    if completed.stdout:
        sys.stdout.buffer.write(completed.stdout)
        if not completed.stdout.endswith(b"\n"):
            sys.stdout.buffer.write(b"\n")
    sys.stdout.write("----- CAPTURED COMMAND STDOUT END -----\n")
    sys.stdout.write("----- CAPTURED COMMAND STDERR BEGIN -----\n")
    sys.stdout.flush()
    if completed.stderr:
        sys.stdout.buffer.write(completed.stderr)
        if not completed.stderr.endswith(b"\n"):
            sys.stdout.buffer.write(b"\n")
    sys.stdout.write("----- CAPTURED COMMAND STDERR END -----\n")
    sys.stdout.flush()

    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
