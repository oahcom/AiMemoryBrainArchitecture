#!/usr/bin/env python3
"""Real-subprocess tests verifying Git.close() reaps stubborn children."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _manifest_base_pointers_git as mbp_git
import manifest_blob_pin_types as mbpt_git


_STUBBORN_CHILD = (
    "import signal, sys, time\n"
    "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
    "sys.stdout.write('READY\\n')\n"
    "sys.stdout.flush()\n"
    "time.sleep(60)\n"
)


def _spawn_stubborn_child() -> subprocess.Popen[bytes]:
    proc = subprocess.Popen(
        [sys.executable, "-c", _STUBBORN_CHILD],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert proc.stdout is not None
    ready = proc.stdout.readline()
    if ready != b"READY\n":
        proc.kill()
        proc.wait(timeout=2)
        raise AssertionError(f"stubborn child failed to start: {ready!r}")
    return proc


class GitCloseReapTests(unittest.TestCase):
    def _assert_close_reaps_stubborn_child(self, git_cls) -> None:
        git = git_cls(Path("."))
        proc = _spawn_stubborn_child()
        pid = proc.pid
        git._batch_proc = proc

        git.close()

        self.assertIsNone(git._batch_proc)
        # Git.close() must reap the child; do not call poll(), which reaps it.
        self.assertEqual(proc.returncode, -signal.SIGKILL)
        # Verify no un-reaped zombie remains for this PID.
        with self.assertRaises(ChildProcessError):
            os.waitpid(pid, os.WNOHANG)

    def test_manifest_base_pointers_git_close_reaps_stubborn_child(self) -> None:
        self._assert_close_reaps_stubborn_child(mbp_git.Git)

    def test_manifest_blob_pin_types_git_close_reaps_stubborn_child(self) -> None:
        self._assert_close_reaps_stubborn_child(mbpt_git.Git)


if __name__ == "__main__":
    unittest.main(verbosity=2)
