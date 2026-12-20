import os
import signal
import subprocess
import sys
import tempfile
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
