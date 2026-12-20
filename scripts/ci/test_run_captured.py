import contextlib
import ctypes
import io
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
RUNNER = REPOSITORY_ROOT / "scripts" / "ci" / "run_captured.py"
sys.path.insert(0, str(RUNNER.parent))
import run_captured


class RunCapturedTests(unittest.TestCase):
    def test_nonzero_exit_logs_both_streams_and_preserves_stdout_file(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "captured.json"
            child = (
                "import sys; "
                "sys.stdout.write('RATCHET NEW_FINDINGS:AID-2026-350:NO_TRACE\\n'); "
                "sys.stderr.write('checker stderr diagnostic\\n'); "
                "sys.exit(1)"
            )

            result = subprocess.run(
                [
                    sys.executable,
                    str(RUNNER),
                    str(output_path),
                    "--",
                    sys.executable,
                    "-c",
                    child,
                ],
                cwd=REPOSITORY_ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 1)
            self.assertIn(
                "RATCHET NEW_FINDINGS:AID-2026-350:NO_TRACE",
                result.stdout,
            )
            self.assertIn("checker stderr diagnostic", result.stdout)
            self.assertIn("CAPTURED COMMAND EXIT CODE: 1", result.stdout)
            self.assertEqual(
                output_path.read_text(encoding="utf-8"),
                "RATCHET NEW_FINDINGS:AID-2026-350:NO_TRACE\n",
            )

    def test_zero_exit_saves_stdout_and_forwards_stderr(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "captured.json"
            child = (
                "import sys; "
                "sys.stdout.write('{\\\"ok\\\": true}\\n'); "
                "sys.stderr.write('non-fatal diagnostic\\n')"
            )

            result = subprocess.run(
                [
                    sys.executable,
                    str(RUNNER),
                    str(output_path),
                    "--",
                    sys.executable,
                    "-c",
                    child,
                ],
                cwd=REPOSITORY_ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertIn("non-fatal diagnostic", result.stderr)
            self.assertEqual(
                output_path.read_text(encoding="utf-8"),
                '{"ok": true}\n',
            )

    def test_timeout_env_bounds_child_and_returns_124(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "captured.json"
            child = (
                "import sys, time; "
                "sys.stdout.write('partial\\n'); sys.stdout.flush(); "
                "time.sleep(10)"
            )
            env = dict(os.environ)
            env["RUN_CAPTURED_TIMEOUT_SECONDS"] = "0.5"

            result = subprocess.run(
                [
                    sys.executable,
                    str(RUNNER),
                    str(output_path),
                    "--",
                    sys.executable,
                    "-c",
                    child,
                ],
                cwd=REPOSITORY_ROOT,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=10,
                check=False,
            )

            self.assertEqual(result.returncode, 124)
            self.assertIn("CAPTURED COMMAND TIMED OUT AFTER 0.5s", result.stdout)
            self.assertIn("partial", output_path.read_text(encoding="utf-8"))

    def test_invalid_timeout_env_fails_closed_with_exit_2(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "captured.json"
            env = dict(os.environ)
            env["RUN_CAPTURED_TIMEOUT_SECONDS"] = "0"

            result = subprocess.run(
                [
                    sys.executable,
                    str(RUNNER),
                    str(output_path),
                    "--",
                    sys.executable,
                    "-c",
                    "print('should not run')",
                ],
                cwd=REPOSITORY_ROOT,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=10,
                check=False,
            )

            self.assertEqual(result.returncode, 2)
            self.assertIn("INVALID RUN_CAPTURED_TIMEOUT_SECONDS", result.stderr)
            self.assertFalse(output_path.exists())


    def test_timeout_kills_and_reaps_real_grandchild_process(self):
        if os.name != "posix":
            self.skipTest("process-group assertions require POSIX")
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "captured.txt"
            child = r"""
import os, signal, subprocess, sys, time
grandchild_code = "import time; time.sleep(60)"
grandchild = subprocess.Popen([sys.executable, "-c", grandchild_code])
print(grandchild.pid, flush=True)
signal.signal(signal.SIGTERM, signal.SIG_IGN)
def reap_grandchild(_signum, _frame):
    try:
        os.waitpid(grandchild.pid, os.WNOHANG)
    except ChildProcessError:
        pass
signal.signal(signal.SIGCHLD, reap_grandchild)
time.sleep(60)
"""
            env = dict(os.environ)
            env["RUN_CAPTURED_TIMEOUT_SECONDS"] = "0.4"
            env["RUN_CAPTURED_KILL_GRACE_SECONDS"] = "0.2"
            result = subprocess.run(
                [
                    sys.executable,
                    str(RUNNER),
                    str(output_path),
                    "--",
                    sys.executable,
                    "-c",
                    child,
                ],
                cwd=REPOSITORY_ROOT,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=8,
                check=False,
            )

            self.assertEqual(result.returncode, 124, result.stdout + result.stderr)
            self.assertIn("CAPTURED COMMAND TIMED OUT", result.stdout)
            grandchild_pid = int(output_path.read_text(encoding="utf-8").strip())
            deadline = time.monotonic() + 2
            while True:
                try:
                    os.kill(grandchild_pid, 0)
                except ProcessLookupError:
                    break
                if time.monotonic() >= deadline:
                    self.fail(f"grandchild PID {grandchild_pid} is still alive or unreaped")
                time.sleep(0.02)
            print(f"GRANDCHILD_REAPED pid={grandchild_pid} after process-group timeout")


    def test_sigterm_during_normal_output_write_is_deferred_and_reported(self):
        if os.name != "posix":
            self.skipTest("FIFO and signal assertions require POSIX")
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "captured.fifo"
            captured_path = Path(temporary_directory) / "captured.bin"
            os.mkfifo(output_path)
            payload = b"deferred-signal-regression\n" + (b"x" * (2 * 1024 * 1024))
            env = dict(os.environ)
            env["RUN_CAPTURED_TIMEOUT_SECONDS"] = "30"
            runner = subprocess.Popen(
                [
                    sys.executable,
                    str(RUNNER),
                    str(output_path),
                    "--",
                    sys.executable,
                    "-c",
                    "import sys; sys.stdout.buffer.write(b'deferred-signal-regression\\n' + b'x' * (2 * 1024 * 1024))",
                ],
                cwd=REPOSITORY_ROOT,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            reader_errors = []

            def read_fifo_and_signal():
                try:
                    with output_path.open("rb") as fifo, captured_path.open("wb") as captured:
                        first_chunk = fifo.read(4096)
                        self.assertTrue(first_chunk, "runner did not write captured stdout")
                        captured.write(first_chunk)
                        # Opening the FIFO is only possible after communicate()
                        # returned and normal finalization began. Keep the
                        # writer blocked while delivering the real OS signal.
                        runner.send_signal(signal.SIGTERM)
                        time.sleep(0.1)
                        while True:
                            chunk = fifo.read(65536)
                            if not chunk:
                                break
                            captured.write(chunk)
                except BaseException as exc:
                    reader_errors.append(exc)

            reader = threading.Thread(target=read_fifo_and_signal, daemon=True)
            reader.start()
            try:
                stdout, stderr = runner.communicate(timeout=10)
                reader.join(timeout=5)
                self.assertFalse(reader.is_alive(), "FIFO reader did not finish")
                self.assertEqual(reader_errors, [])
                self.assertEqual(runner.returncode, 128 + signal.SIGTERM, stdout + stderr)
                self.assertIn(
                    f"CAPTURED COMMAND INTERRUPTED BY SIGNAL {signal.SIGTERM}",
                    stdout,
                )
                self.assertEqual(captured_path.read_bytes(), payload)
            finally:
                if runner.poll() is None:
                    runner.kill()
                    runner.wait(timeout=3)
                reader.join(timeout=2)


    def test_sigterm_during_stderr_forwarding_is_deferred_and_reported(self):
        if os.name != "posix":
            self.skipTest("signal assertions require POSIX")
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "captured.txt"
            stderr_payload = b"large-stderr-forwarding-regression\n" + (b"x" * (2 * 1024 * 1024))
            env = dict(os.environ)
            env["RUN_CAPTURED_TIMEOUT_SECONDS"] = "30"
            runner = subprocess.Popen(
                [
                    sys.executable,
                    str(RUNNER),
                    str(output_path),
                    "--",
                    sys.executable,
                    "-c",
                    "import sys; sys.stderr.buffer.write(b'large-stderr-forwarding-regression\\n' + b'x' * (2 * 1024 * 1024)); sys.stderr.buffer.flush()",
                ],
                cwd=REPOSITORY_ROOT,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            try:
                stderr_prefix = os.read(runner.stderr.fileno(), 4096)
                self.assertTrue(stderr_prefix, "wrapper did not begin forwarding child stderr")
                # The 2 MiB write cannot fit in the pipe. Leave it undrained
                # long enough for the wrapper to block, then deliver SIGTERM.
                time.sleep(0.1)
                runner.send_signal(signal.SIGTERM)
                stdout, stderr_tail = runner.communicate(timeout=10)
                self.assertEqual(
                    runner.returncode,
                    128 + signal.SIGTERM,
                    stdout.decode(errors="replace") + (stderr_prefix + stderr_tail).decode(errors="replace"),
                )
                self.assertIn(
                    f"CAPTURED COMMAND INTERRUPTED BY SIGNAL {signal.SIGTERM}".encode(),
                    stdout,
                )
                self.assertEqual(stderr_prefix + stderr_tail, stderr_payload)
                self.assertEqual(output_path.read_bytes(), b"")
            finally:
                if runner.poll() is None:
                    runner.kill()
                    runner.wait(timeout=3)

    def test_sigterm_during_stderr_forwarding_kills_detached_grandchild(self):
        if os.name != "posix":
            self.skipTest("process-group and signal assertions require POSIX")
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "captured.txt"
            pid_path = Path(temporary_directory) / "grandchild.pid"
            stdout_payload = b"captured-stdout-intact\n"
            stderr_payload = b"large-stderr-grandchild-leak\n" + (b"y" * (2 * 1024 * 1024))
            child = r"""
import subprocess, sys
pid_path = sys.argv[1]
grandchild = subprocess.Popen(
    [sys.executable, "-c", "import time; time.sleep(60)"],
    stdin=subprocess.DEVNULL,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)
with open(pid_path, "w", encoding="utf-8") as pid_file:
    pid_file.write(str(grandchild.pid))
sys.stdout.buffer.write(b"captured-stdout-intact\n")
sys.stdout.buffer.flush()
sys.stderr.buffer.write(b"large-stderr-grandchild-leak\n" + b"y" * (2 * 1024 * 1024))
sys.stderr.buffer.flush()
"""
            libc = ctypes.CDLL(None, use_errno=True)
            previous_subreaper = ctypes.c_int()
            if libc.prctl(37, ctypes.byref(previous_subreaper), 0, 0, 0) != 0:
                self.skipTest("Linux child-subreaper state query is unavailable")
            if libc.prctl(36, 1, 0, 0, 0) != 0:
                self.skipTest("Linux child-subreaper support is required")
            env = dict(os.environ)
            env["RUN_CAPTURED_TIMEOUT_SECONDS"] = "30"
            env["RUN_CAPTURED_KILL_GRACE_SECONDS"] = "0.2"
            env["RUN_CAPTURED_DRAIN_TIMEOUT_SECONDS"] = "0.2"
            grandchild_pid = None
            runner = None
            try:
                runner = subprocess.Popen(
                    [
                        sys.executable,
                        str(RUNNER),
                        str(output_path),
                        "--",
                        sys.executable,
                        "-c",
                        child,
                        str(pid_path),
                    ],
                    cwd=REPOSITORY_ROOT,
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                stderr_prefix = os.read(runner.stderr.fileno(), 4096)
                self.assertTrue(stderr_prefix, "wrapper did not begin forwarding child stderr")
                self.assertTrue(pid_path.exists(), "child did not publish grandchild PID")
                grandchild_pid = int(pid_path.read_text(encoding="utf-8").strip())
                # Let the wrapper block forwarding the remaining 2 MiB stderr,
                # then send SIGTERM and resume draining stderr.
                time.sleep(0.1)
                runner.send_signal(signal.SIGTERM)
                stdout, stderr_tail = runner.communicate(timeout=10)
                self.assertEqual(
                    runner.returncode,
                    128 + signal.SIGTERM,
                    stdout.decode(errors="replace")
                    + (stderr_prefix + stderr_tail).decode(errors="replace"),
                )
                self.assertIn(
                    f"CAPTURED COMMAND INTERRUPTED BY SIGNAL {signal.SIGTERM}".encode(),
                    stdout,
                )
                self.assertEqual(stderr_prefix + stderr_tail, stderr_payload)
                self.assertEqual(output_path.read_bytes(), stdout_payload)
                deadline = time.monotonic() + 2.0
                while True:
                    try:
                        waited_pid, _ = os.waitpid(grandchild_pid, os.WNOHANG)
                    except ChildProcessError:
                        waited_pid = 0
                    if waited_pid == grandchild_pid:
                        break
                    try:
                        os.kill(grandchild_pid, 0)
                    except ProcessLookupError:
                        break
                    if time.monotonic() >= deadline:
                        self.fail(
                            f"grandchild PID {grandchild_pid} survived deferred SIGTERM "
                            "during stderr forwarding"
                        )
                    time.sleep(0.02)
                with self.assertRaises(ProcessLookupError):
                    os.kill(grandchild_pid, 0)
            finally:
                if runner is not None and runner.poll() is None:
                    runner.kill()
                    runner.wait(timeout=3)
                if grandchild_pid is None and pid_path.exists():
                    try:
                        grandchild_pid = int(pid_path.read_text(encoding="utf-8").strip())
                    except ValueError:
                        grandchild_pid = None
                if grandchild_pid is not None:
                    try:
                        os.kill(grandchild_pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    try:
                        os.waitpid(grandchild_pid, os.WNOHANG)
                    except ChildProcessError:
                        pass
                libc.prctl(36, previous_subreaper.value, 0, 0, 0)



    def test_signal_during_popen_is_deferred_until_child_can_be_reaped(self):
        if os.name != "posix":
            self.skipTest("signal race assertion requires POSIX")
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "captured.txt"
            real_popen = subprocess.Popen
            env = dict(os.environ)
            env["RUN_CAPTURED_TIMEOUT_SECONDS"] = "30"
            env["RUN_CAPTURED_KILL_GRACE_SECONDS"] = "0.1"
            env["RUN_CAPTURED_DRAIN_TIMEOUT_SECONDS"] = "0.2"

            def signal_before_popen_returns(*args, **kwargs):
                proc = real_popen(*args, **kwargs)
                # The OS child exists, but main() has not received its Popen
                # object yet: this reproduces the original race window.
                os.kill(os.getpid(), signal.SIGTERM)
                return proc

            with mock.patch.dict(os.environ, env):
                with mock.patch.object(
                    run_captured.subprocess,
                    "Popen",
                    side_effect=signal_before_popen_returns,
                ):
                    with contextlib.redirect_stdout(io.StringIO()):
                        with contextlib.redirect_stderr(io.StringIO()):
                            returncode = run_captured.main(
                                [
                                    str(output_path),
                                    "--",
                                    sys.executable,
                                    "-c",
                                    "import time; time.sleep(60)",
                                ]
                            )

            self.assertEqual(returncode, 128 + signal.SIGTERM)
            self.assertTrue(output_path.exists())


    def test_timeout_bounds_drain_when_grandchild_escapes_with_setsid(self):
        if os.name != "posix":
            self.skipTest("setsid process assertions require POSIX")
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "captured.txt"
            pid_path = Path(temporary_directory) / "escaped.pid"
            ready_path = Path(temporary_directory) / "escaped.ready"
            child = r"""
import os, subprocess, sys, time
pid_path, ready_path = sys.argv[1:3]
grandchild_code = (
    "import os,time; os.setsid(); "
    f"open({ready_path!r}, 'w').write('ready'); time.sleep(60)"
)
grandchild = subprocess.Popen([sys.executable, "-c", grandchild_code])
with open(pid_path, "w", encoding="utf-8") as pid_file:
    pid_file.write(str(grandchild.pid))
deadline = time.monotonic() + 3
while not os.path.exists(ready_path) and time.monotonic() < deadline:
    time.sleep(0.01)
if not os.path.exists(ready_path):
    raise RuntimeError("setsid grandchild did not become ready")
print(grandchild.pid, flush=True)
time.sleep(60)
"""
            env = dict(os.environ)
            env["RUN_CAPTURED_TIMEOUT_SECONDS"] = "0.35"
            env["RUN_CAPTURED_KILL_GRACE_SECONDS"] = "0.15"
            env["RUN_CAPTURED_DRAIN_TIMEOUT_SECONDS"] = "0.3"
            started = time.monotonic()
            grandchild_pid = None
            libc = ctypes.CDLL(None, use_errno=True)
            if libc.prctl(36, 1, 0, 0, 0) != 0:  # PR_SET_CHILD_SUBREAPER
                self.skipTest("Linux child-subreaper support is required for deterministic cleanup")
            try:
                result = subprocess.run(
                    [
                        sys.executable,
                        str(RUNNER),
                        str(output_path),
                        "--",
                        sys.executable,
                        "-c",
                        child,
                        str(pid_path),
                        str(ready_path),
                    ],
                    cwd=REPOSITORY_ROOT,
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    timeout=5,
                    check=False,
                )
                elapsed = time.monotonic() - started
                if pid_path.exists():
                    grandchild_pid = int(pid_path.read_text(encoding="utf-8"))
                self.assertIsNotNone(grandchild_pid, "escaped grandchild PID was not recorded")
                self.assertEqual(result.returncode, 124, result.stdout + result.stderr)
                self.assertLess(elapsed, 4.0, result.stdout + result.stderr)
                self.assertIn("CAPTURED COMMAND TIMED OUT", result.stdout)
                self.assertIn("pipes remained open after process-group SIGKILL", result.stderr)
                self.assertIn("escaped descendant may still be running", result.stderr)
            finally:
                if grandchild_pid is None and pid_path.exists():
                    grandchild_pid = int(pid_path.read_text(encoding="utf-8"))
                if grandchild_pid is not None:
                    try:
                        os.kill(grandchild_pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    deadline = time.monotonic() + 3
                    while time.monotonic() < deadline:
                        try:
                            waited_pid, _ = os.waitpid(grandchild_pid, os.WNOHANG)
                        except ChildProcessError:
                            break
                        if waited_pid == grandchild_pid:
                            break
                        time.sleep(0.02)
                    else:
                        self.fail(f"escaped grandchild PID {grandchild_pid} was not reaped")
                libc.prctl(36, 0, 0, 0, 0)  # Restore PR_SET_CHILD_SUBREAPER.

    def test_drain_timeout_env_is_clamped_to_five_seconds(self):
        with mock.patch.dict(os.environ, {"RUN_CAPTURED_DRAIN_TIMEOUT_SECONDS": "999"}):
            self.assertEqual(
                run_captured._resolve_drain_timeout_seconds(),
                5.0,
            )
        with mock.patch.dict(os.environ, {"RUN_CAPTURED_DRAIN_TIMEOUT_SECONDS": "-1"}):
            self.assertEqual(run_captured._resolve_drain_timeout_seconds(), 0.1)


    def test_outer_sigterm_kills_and_reaps_real_process_tree(self):
        if os.name != "posix":
            self.skipTest("process-group assertions require POSIX")
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "captured.txt"
            pid_path = Path(temporary_directory) / "grandchild.pid"
            child = r"""
import os, signal, subprocess, sys, time
grandchild = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
with open(sys.argv[1], "w", encoding="utf-8") as pid_file:
    pid_file.write(str(grandchild.pid))
print(grandchild.pid, flush=True)
signal.signal(signal.SIGTERM, signal.SIG_IGN)
def reap_grandchild(_signum, _frame):
    try:
        os.waitpid(grandchild.pid, os.WNOHANG)
    except ChildProcessError:
        pass
signal.signal(signal.SIGCHLD, reap_grandchild)
time.sleep(60)
"""
            env = dict(os.environ)
            env["RUN_CAPTURED_TIMEOUT_SECONDS"] = "30"
            env["RUN_CAPTURED_KILL_GRACE_SECONDS"] = "0.2"
            runner = subprocess.Popen(
                [
                    sys.executable,
                    str(RUNNER),
                    str(output_path),
                    "--",
                    sys.executable,
                    "-c",
                    child,
                    str(pid_path),
                ],
                cwd=REPOSITORY_ROOT,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                if pid_path.exists() and pid_path.stat().st_size:
                    break
                time.sleep(0.02)
            else:
                runner.kill()
                runner.wait(timeout=2)
                self.fail("runner did not publish grandchild PID before outer signal")

            grandchild_pid = int(pid_path.read_text(encoding="utf-8").strip())
            runner.send_signal(signal.SIGTERM)
            stdout, stderr = runner.communicate(timeout=8)
            self.assertEqual(runner.returncode, 128 + signal.SIGTERM, stdout + stderr)
            self.assertIn("INTERRUPTED BY SIGNAL", stdout)
            with self.assertRaises(ProcessLookupError):
                os.kill(grandchild_pid, 0)

    def test_second_sigterm_during_cleanup_does_not_interrupt_reaping_or_output(self):
        if os.name != "posix":
            self.skipTest("process-group assertions require POSIX")
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "captured.txt"
            pid_path = Path(temporary_directory) / "processes.txt"
            cleanup_path = Path(temporary_directory) / "cleanup.started"
            child = r"""
import os, signal, subprocess, sys, time
child_pid = os.getpid()
grandchild = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
with open(sys.argv[1], "w", encoding="utf-8") as stream:
    stream.write(f"{child_pid} {grandchild.pid}")
print(f"captured-before-cleanup {grandchild.pid}", flush=True)
def on_term(_signum, _frame):
    with open(sys.argv[2], "w", encoding="utf-8") as stream:
        stream.write("cleanup")
    time.sleep(60)
signal.signal(signal.SIGTERM, on_term)
time.sleep(60)
"""
            libc = ctypes.CDLL(None, use_errno=True)
            previous_subreaper = ctypes.c_int()
            if libc.prctl(37, ctypes.byref(previous_subreaper), 0, 0, 0) != 0:
                self.skipTest("Linux child-subreaper state query is unavailable")
            if libc.prctl(36, 1, 0, 0, 0) != 0:
                self.skipTest("Linux child-subreaper support is required")
            runner = None
            grandchild_pid = None
            try:
                env = dict(os.environ)
                env["RUN_CAPTURED_TIMEOUT_SECONDS"] = "30"
                env["RUN_CAPTURED_KILL_GRACE_SECONDS"] = "0.35"
                env["RUN_CAPTURED_DRAIN_TIMEOUT_SECONDS"] = "0.2"
                runner = subprocess.Popen(
                    [sys.executable, str(RUNNER), str(output_path), "--",
                     sys.executable, "-c", child, str(pid_path), str(cleanup_path)],
                    cwd=REPOSITORY_ROOT, env=env,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline and not pid_path.exists():
                    time.sleep(0.01)
                self.assertTrue(pid_path.exists(), "child did not publish process IDs")
                child_pid, grandchild_pid = map(int, pid_path.read_text().split())
                runner.send_signal(signal.SIGTERM)
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline and not cleanup_path.exists():
                    time.sleep(0.01)
                self.assertTrue(cleanup_path.exists(), "first signal did not enter process cleanup")
                runner.send_signal(signal.SIGTERM)
                stdout, stderr = runner.communicate(timeout=8)
                self.assertEqual(runner.returncode, 128 + signal.SIGTERM, stdout + stderr)
                self.assertIn("INTERRUPTED BY SIGNAL", stdout)
                self.assertIn("captured-before-cleanup", output_path.read_text(encoding="utf-8"))
                with self.assertRaises(ProcessLookupError):
                    os.kill(child_pid, 0)
                deadline = time.monotonic() + 3
                while time.monotonic() < deadline:
                    try:
                        waited_pid, _ = os.waitpid(grandchild_pid, os.WNOHANG)
                    except ChildProcessError:
                        waited_pid = 0
                    if waited_pid == grandchild_pid:
                        break
                    try:
                        os.kill(grandchild_pid, 0)
                    except ProcessLookupError:
                        break
                    time.sleep(0.02)
                else:
                    self.fail(f"grandchild PID {grandchild_pid} remained alive or unreaped")
                print(f"SECOND_SIGTERM_CLEANUP_REAPED child={child_pid} grandchild={grandchild_pid}")
            finally:
                if runner is not None and runner.poll() is None:
                    runner.kill()
                    runner.wait(timeout=3)
                if grandchild_pid is not None:
                    try:
                        os.kill(grandchild_pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    try:
                        os.waitpid(grandchild_pid, os.WNOHANG)
                    except ChildProcessError:
                        pass
                libc.prctl(36, previous_subreaper.value, 0, 0, 0)

    def test_kill_grace_env_is_clamped_to_safe_upper_bound(self):
        with mock.patch.dict(os.environ, {"RUN_CAPTURED_KILL_GRACE_SECONDS": "9999"}):
            self.assertEqual(
                run_captured._resolve_kill_grace_seconds(),
                run_captured.MAX_KILL_GRACE_SECONDS,
            )
        with mock.patch.dict(os.environ, {"RUN_CAPTURED_KILL_GRACE_SECONDS": "-5"}):
            self.assertEqual(run_captured._resolve_kill_grace_seconds(), 0.0)


if __name__ == "__main__":
    unittest.main()
