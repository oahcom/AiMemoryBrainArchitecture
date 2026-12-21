#!/usr/bin/env python3
"""Real subprocess and temporary-Git-repository tests for GitBatchReader."""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from git_batch_reader import GitBatchReader, READ_TIMEOUT_ENV, CLOSE_GRACE_ENV


class GitBatchReaderTests(unittest.TestCase):
    def _repo(self, root: Path) -> tuple[str, str]:
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        subprocess.run(["git", "-C", str(root), "config", "user.email", "test@example.invalid"], check=True)
        subprocess.run(["git", "-C", str(root), "config", "user.name", "Test"], check=True)
        (root / "payload.txt").write_bytes(b"real git batch payload\x00\n")
        subprocess.run(["git", "-C", str(root), "add", "payload.txt"], check=True)
        subprocess.run(["git", "-C", str(root), "commit", "-qm", "fixture"], check=True)
        commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
        blob = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD:payload.txt"], text=True).strip()
        return commit, blob

    def _fake_git(self, root: Path, body: str) -> dict[str, str]:
        bindir = root / "bin"
        bindir.mkdir()
        executable = bindir / "git"
        executable.write_text("#!/usr/bin/env python3\n" + body)
        executable.chmod(0o755)
        return {"PATH": str(bindir) + os.pathsep + os.environ["PATH"]}

    def test_real_git_batch_and_batch_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            commit, blob = self._repo(root)
            with GitBatchReader(root) as reader:
                checked = reader.batch_check(commit)
                self.assertEqual(checked, (commit, "commit", checked[2]))
                read = reader.batch_read(blob)
                self.assertEqual(read, (blob, "blob", b"real git batch payload\x00\n"))
                proc = reader._processes["batch"]
                self.assertIsNotNone(proc)
                self.assertIsNone(proc.poll())
                self.assertEqual(proc.stderr, None)
                self.assertEqual(os.getpgid(proc.pid), proc.pid)
            self.assertIsNone(reader._processes["batch"])
            self.assertFalse(reader._atexit_registered)
            reader.close()  # idempotent after context-manager cleanup

    def test_environment_bounds_fail_closed(self) -> None:
        with mock.patch.dict(os.environ, {READ_TIMEOUT_ENV: "0"}):
            with self.assertRaises(ValueError):
                GitBatchReader(Path.cwd())
        with mock.patch.dict(os.environ, {CLOSE_GRACE_ENV: "11"}):
            with self.assertRaises(ValueError):
                GitBatchReader(Path.cwd())
        with mock.patch.dict(os.environ, {READ_TIMEOUT_ENV: "not-a-number"}):
            with self.assertRaises(ValueError):
                GitBatchReader(Path.cwd())

    def test_timeout_fails_closed_and_discards_process(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = self._fake_git(root, "import sys, time\nsys.stderr.write('x' * 200000)\nsys.stderr.flush()\ntime.sleep(60)\n")
            with mock.patch.dict(os.environ, {**env, READ_TIMEOUT_ENV: "0.05", CLOSE_GRACE_ENV: "0.05"}):
                reader = GitBatchReader(root)
                with self.assertRaises(TimeoutError):
                    reader.batch_check("deadbeef")
                self.assertIsNone(reader._processes["check"])
                reader.close()

    def test_eof_and_malformed_header_close_child(self) -> None:
        for body, error in (("import sys\nsys.exit(0)\n", EOFError), ("import sys\nsys.stdout.write('bad header\\n')\nsys.stdout.flush()\n", RuntimeError)):
            with self.subTest(error=error), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                env = self._fake_git(root, body)
                with mock.patch.dict(os.environ, {**env, READ_TIMEOUT_ENV: "1", CLOSE_GRACE_ENV: "0.05"}):
                    reader = GitBatchReader(root)
                    with self.assertRaises(error):
                        reader.batch_check("object")
                    self.assertIsNone(reader._processes["check"])
                    reader.close()

    def test_broken_pipe_closes_child(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = self._fake_git(root, "import os, signal\nos.kill(os.getpid(), signal.SIGKILL)\n")
            with mock.patch.dict(os.environ, {**env, READ_TIMEOUT_ENV: "1", CLOSE_GRACE_ENV: "0.05"}):
                reader = GitBatchReader(root)
                with self.assertRaises((BrokenPipeError, EOFError, OSError)):
                    reader.batch_check("object")
                self.assertIsNone(reader._processes["check"])
                reader.close()

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux process-group semantics")
    def test_close_kills_real_child_and_grandchild_process_group(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pidfile = root / "grandchild.pid"
            child_script = "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)"
            script = (
                "import pathlib, signal, subprocess, sys, time\n"
                f"child = subprocess.Popen([sys.executable, '-c', {child_script!r}])\n"
                f"pathlib.Path({str(pidfile)!r}).write_text(str(child.pid))\n"
                "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
                "time.sleep(60)\n"
            )
            env = self._fake_git(root, script)
            with mock.patch.dict(os.environ, {**env, READ_TIMEOUT_ENV: "2", CLOSE_GRACE_ENV: "0.05"}):
                reader = GitBatchReader(root)
                with self.assertRaises(TimeoutError):
                    reader.batch_check("hang")
                self.assertIsNone(reader._processes["check"])
            self.assertTrue(pidfile.exists(), "fake git never reported its grandchild PID")
            pid = int(pidfile.read_text())
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline:
                try:
                    state = Path(f"/proc/{pid}/stat").read_text().split()[2]
                except FileNotFoundError:
                    break
                if state == "Z":
                    break
                time.sleep(0.02)
            else:
                self.fail(f"grandchild {pid} survived process-group SIGKILL")


if __name__ == "__main__":
    unittest.main(verbosity=2)
