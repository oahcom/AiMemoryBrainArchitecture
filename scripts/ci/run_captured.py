#!/usr/bin/env python3
"""Run a command, save stdout to a file, and expose failures in CI logs.

The output file retains stdout exactly, including when the child exits
non-zero. Successful stdout is not duplicated into the job log. Stderr is
forwarded on success; on failure both streams and the exit code are logged.
On POSIX, the command runs in its own process group so timeouts and outer
termination signals clean up the complete subprocess tree.
"""

import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

DEFAULT_TIMEOUT_SECONDS = 600.0
MAX_TIMEOUT_SECONDS = 3600.0
DEFAULT_KILL_GRACE_SECONDS = 2.0
MAX_KILL_GRACE_SECONDS = 10.0
DEFAULT_DRAIN_TIMEOUT_SECONDS = 1.0
MAX_DRAIN_TIMEOUT_SECONDS = 5.0


class _CapturedSignal(Exception):
    def __init__(self, signum: int) -> None:
        super().__init__(signum)
        self.signum = signum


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
    if not math.isfinite(value) or value <= 0 or value > MAX_TIMEOUT_SECONDS:
        print(
            f"INVALID RUN_CAPTURED_TIMEOUT_SECONDS: {raw!r} (must be in (0, {MAX_TIMEOUT_SECONDS}])",
            file=sys.stderr,
        )
        return None
    return value


def _resolve_kill_grace_seconds() -> float:
    raw = os.environ.get("RUN_CAPTURED_KILL_GRACE_SECONDS")
    if raw is None or not raw.strip():
        return DEFAULT_KILL_GRACE_SECONDS
    try:
        value = float(raw.strip())
    except ValueError:
        return DEFAULT_KILL_GRACE_SECONDS
    if not math.isfinite(value):
        return DEFAULT_KILL_GRACE_SECONDS
    return min(max(value, 0.0), MAX_KILL_GRACE_SECONDS)


def _resolve_drain_timeout_seconds() -> float:
    raw = os.environ.get("RUN_CAPTURED_DRAIN_TIMEOUT_SECONDS")
    if raw is None or not raw.strip():
        return DEFAULT_DRAIN_TIMEOUT_SECONDS
    try:
        value = float(raw.strip())
    except ValueError:
        return DEFAULT_DRAIN_TIMEOUT_SECONDS
    if not math.isfinite(value):
        return DEFAULT_DRAIN_TIMEOUT_SECONDS
    return min(max(value, 0.1), MAX_DRAIN_TIMEOUT_SECONDS)


def _signal_process_group(proc: subprocess.Popen[bytes], signum: int) -> None:
    if os.name == "posix":
        try:
            os.killpg(proc.pid, signum)
        except ProcessLookupError:
            pass
    elif proc.poll() is None:
        try:
            proc.send_signal(signum)
        except ProcessLookupError:
            pass


def _process_group_exists(pgid: int) -> bool:
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _terminate_process_group(
    proc: subprocess.Popen[bytes],
    grace_seconds: float,
    drain_timeout_seconds: float,
) -> tuple[bytes, bytes]:
    deadline = time.monotonic() + grace_seconds
    _signal_process_group(proc, signal.SIGTERM)
    try:
        proc.communicate(timeout=grace_seconds)
    except subprocess.TimeoutExpired:
        _signal_process_group(proc, signal.SIGKILL)
    else:
        # A descendant may close inherited pipes and outlive the direct child.
        if os.name == "posix" and _process_group_exists(proc.pid):
            remaining = deadline - time.monotonic()
            if remaining > 0:
                time.sleep(remaining)
            if _process_group_exists(proc.pid):
                _signal_process_group(proc, signal.SIGKILL)

    stdout = b""
    stderr = b""
    try:
        stdout, stderr = proc.communicate(timeout=drain_timeout_seconds)
    except subprocess.TimeoutExpired as exc:
        # An escaped descendant (for example, one that called setsid()) can
        # keep inherited pipes open after the original process group is dead.
        stdout = exc.output or b""
        stderr = exc.stderr or b""
        print(
            "WARNING: subprocess pipes remained open after process-group "
            f"SIGKILL; closing captured pipes after {drain_timeout_seconds:g}s "
            "(an escaped descendant may still be running)",
            file=sys.stderr,
            flush=True,
        )
        for pipe in (proc.stdout, proc.stderr):
            if pipe is not None:
                try:
                    pipe.close()
                except OSError:
                    pass

    # Never let pipe EOF or an escaped descendant make direct-child reaping
    # unbounded. SIGKILL has already been sent to the original process group.
    try:
        proc.wait(timeout=drain_timeout_seconds)
    except subprocess.TimeoutExpired:
        try:
            proc.kill()
        except ProcessLookupError:
            pass
        proc.wait(timeout=drain_timeout_seconds)
    return stdout, stderr


def _write_output(path: Path, stdout: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(stdout)


def _log_failure(message: str, stdout: bytes, stderr: bytes) -> None:
    sys.stdout.write(f"{message}\n")
    sys.stdout.write("----- CAPTURED COMMAND STDOUT BEGIN -----\n")
    sys.stdout.flush()
    if stdout:
        sys.stdout.buffer.write(stdout)
        if not stdout.endswith(b"\n"):
            sys.stdout.buffer.write(b"\n")
    sys.stdout.write("----- CAPTURED COMMAND STDOUT END -----\n")
    sys.stdout.write("----- CAPTURED COMMAND STDERR BEGIN -----\n")
    sys.stdout.flush()
    if stderr:
        sys.stdout.buffer.write(stderr)
        if not stderr.endswith(b"\n"):
            sys.stdout.buffer.write(b"\n")
    sys.stdout.write("----- CAPTURED COMMAND STDERR END -----\n")
    sys.stdout.flush()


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
    grace_seconds = _resolve_kill_grace_seconds()
    drain_timeout_seconds = _resolve_drain_timeout_seconds()
    previous_handlers = {}
    process_ref = [None]
    deferred_signals = []
    cleanup_started = [False]
    proc = None

    def handle_outer_signal(signum, _frame):
        if process_ref[0] is None or cleanup_started[0]:
            deferred_signals.append(signum)
            return
        raise _CapturedSignal(signum)

    def deferred_signal_exit_code(stdout, stderr):
        if not deferred_signals:
            return None
        signum = deferred_signals[0]
        for sig in previous_handlers:
            signal.signal(sig, signal.SIG_IGN)
        if proc is not None:
            _terminate_process_group(proc, grace_seconds, drain_timeout_seconds)
        _log_failure(
            f"CAPTURED COMMAND INTERRUPTED BY SIGNAL {signum}",
            stdout,
            stderr,
        )
        return 128 + signum

    # Install handlers before Popen: a signal delivered while Popen is
    # creating the new session is remembered and handled immediately after
    # the process reference becomes available.
    for signum in (signal.SIGTERM, signal.SIGINT):
        try:
            previous_handlers[signum] = signal.getsignal(signum)
            signal.signal(signum, handle_outer_signal)
        except ValueError:
            # signal.signal is only available from the main interpreter thread.
            previous_handlers.pop(signum, None)

    try:
        try:
            proc = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=(os.name == "posix"),
            )
        except OSError as exc:
            print(f"CAPTURED COMMAND COULD NOT START: {exc}", file=sys.stderr)
            return 127

        try:
            # Keep assignment inside the signal-catching region. A signal
            # between Popen returning and this assignment is deferred above.
            process_ref[0] = proc
            if deferred_signals:
                raise _CapturedSignal(deferred_signals[0])
            stdout, stderr = proc.communicate(timeout=timeout_seconds)
        except subprocess.TimeoutExpired:
            cleanup_started[0] = True
            for signum in previous_handlers:
                signal.signal(signum, signal.SIG_IGN)
            stdout, stderr = _terminate_process_group(
                proc, grace_seconds, drain_timeout_seconds
            )
            _write_output(output_path, stdout)
            _log_failure(
                f"CAPTURED COMMAND TIMED OUT AFTER {timeout_seconds:g}s",
                stdout,
                stderr,
            )
            return 124
        except _CapturedSignal as exc:
            cleanup_started[0] = True
            for signum in previous_handlers:
                signal.signal(signum, signal.SIG_IGN)
            stdout, stderr = _terminate_process_group(
                proc, grace_seconds, drain_timeout_seconds
            )
            _write_output(output_path, stdout)
            _log_failure(
                f"CAPTURED COMMAND INTERRUPTED BY SIGNAL {exc.signum}",
                stdout,
                stderr,
            )
            return 128 + exc.signum

        # From this point onward, signals are recorded rather than raised;
        # a signal in the tiny communicate-return handoff is caught by the
        # outer _CapturedSignal handler below.
        cleanup_started[0] = True
        returncode = proc.wait()
        _write_output(output_path, stdout)

        interrupted_exit_code = deferred_signal_exit_code(stdout, stderr)
        if interrupted_exit_code is not None:
            return interrupted_exit_code

        if returncode == 0:
            if stderr:
                sys.stderr.buffer.write(stderr)
                sys.stderr.buffer.flush()
            interrupted_exit_code = deferred_signal_exit_code(stdout, stderr)
            if interrupted_exit_code is not None:
                return interrupted_exit_code
            return 0

        _log_failure(f"CAPTURED COMMAND EXIT CODE: {returncode}", stdout, stderr)
        interrupted_exit_code = deferred_signal_exit_code(stdout, stderr)
        if interrupted_exit_code is not None:
            return interrupted_exit_code
        return returncode
    except _CapturedSignal as exc:
        # Catch signals delivered after communicate() returns but before the
        # normal finalization guard is set. Never let them escape main().
        cleanup_started[0] = True
        for signum in previous_handlers:
            signal.signal(signum, signal.SIG_IGN)
        if proc is None:
            return 128 + exc.signum
        stdout, stderr = _terminate_process_group(
            proc, grace_seconds, drain_timeout_seconds
        )
        _write_output(output_path, stdout)
        _log_failure(
            f"CAPTURED COMMAND INTERRUPTED BY SIGNAL {exc.signum}",
            stdout,
            stderr,
        )
        return 128 + exc.signum
    except OSError as exc:
        print(f"CAPTURED COMMAND COULD NOT COMPLETE: {exc}", file=sys.stderr)
        return 127
    finally:
        for signum, previous in previous_handlers.items():
            signal.signal(signum, previous)


if __name__ == "__main__":
    raise SystemExit(main())
