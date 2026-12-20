#!/usr/bin/env python3
"""Regression coverage for shared GitBatchReader process-group cleanup."""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from git_batch_reader import GitBatchReader

_STUBBORN_CHILD = (
    "import signal, sys, time\n"
    "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
    "sys.stdout.write('READY\\n')\n"
    "sys.stdout.flush()\n"
    "time.sleep(60)\n"
)


class GitCloseReapTests(unittest.TestCase):
    def test_close_reaps_stubborn_real_child(self) -> None:
        proc = subprocess.Popen(
            [sys.executable, "-c", _STUBBORN_CHILD], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True,
        )
        assert proc.stdout is not None
        self.assertEqual(proc.stdout.readline(), b"READY\n")
        reader = GitBatchReader(Path.cwd())
        reader._processes["batch"] = proc
        pid = proc.pid
        reader.close()
        self.assertIsNone(reader._processes["batch"])
        self.assertEqual(proc.returncode, -signal.SIGKILL)
        with self.assertRaises(ChildProcessError):
            os.waitpid(pid, os.WNOHANG)


if __name__ == "__main__":
    unittest.main(verbosity=2)
