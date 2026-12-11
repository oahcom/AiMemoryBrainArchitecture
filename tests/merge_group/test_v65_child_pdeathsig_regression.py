from __future__ import annotations

import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "governance" / "merge_group"))

from candidate_isolation import (
    ISOLATION_UNAVAILABLE_EXIT_CODE,
    ISOLATION_UNAVAILABLE_TOKEN,
    _WRAPPER_SCRIPT,
)


class CandidateChildPdeathsigRegressionTests(unittest.TestCase):
    def test_wrapper_script_sets_pdeathsig_before_and_after_priv_drop_with_liveness_guard(self) -> None:
        from candidate_isolation import _WRAPPER_SCRIPT
        setuid_idx = _WRAPPER_SCRIPT.index("os.setgid(gid); os.setuid(uid)")
        capset_idx = _WRAPPER_SCRIPT.index("libc.capset(ctypes.byref(header), data)")
        main_src = _WRAPPER_SCRIPT[_WRAPPER_SCRIPT.index("def main():"):]
        launch_src = _WRAPPER_SCRIPT[_WRAPPER_SCRIPT.index("def _launch_candidate("):_WRAPPER_SCRIPT.index("def main():")]
        first_pdeath_idx = _WRAPPER_SCRIPT.index("libc.prctl(PR_SET_PDEATHSIG, signal.SIGKILL, 0, 0, 0)")
        post_pdeath_idx = _WRAPPER_SCRIPT.rindex("libc.prctl(PR_SET_PDEATHSIG, signal.SIGKILL, 0, 0, 0)")
        pdeath_get_idx = _WRAPPER_SCRIPT.index("libc.prctl(PR_GET_PDEATHSIG, ctypes.addressof(pdeathsig), 0, 0, 0)")
        ppid_guard_idx = _WRAPPER_SCRIPT.index("if os.getppid() != expected_ppid: fail()")
        pipe_guard_idx = _WRAPPER_SCRIPT.index("if _parent_eof(): fail()")
        self.assertEqual(_WRAPPER_SCRIPT.count("PR_SET_PDEATHSIG, signal.SIGKILL"), 3)
        self.assertEqual(main_src.count("PR_SET_PDEATHSIG, signal.SIGKILL"), 2)
        self.assertEqual(launch_src.count("PR_SET_PDEATHSIG, signal.SIGKILL"), 1)
        self.assertIn("if os.getppid() != wrapper_pid: os._exit(2)", launch_src)
        self.assertIn("proc.kill()", launch_src)
        self.assertLess(first_pdeath_idx, setuid_idx)
        self.assertGreater(post_pdeath_idx, setuid_idx)
        self.assertGreater(post_pdeath_idx, capset_idx)
        self.assertGreater(pdeath_get_idx, post_pdeath_idx)
        self.assertGreater(ppid_guard_idx, post_pdeath_idx)
        self.assertGreater(pipe_guard_idx, post_pdeath_idx)
        self.assertNotIn("threading", _WRAPPER_SCRIPT)
        self.assertIn("def _launch_candidate(", _WRAPPER_SCRIPT)
        self.assertIn("preexec_fn=_child_liveness_gate", _WRAPPER_SCRIPT)
        self.assertIn("def _parent_eof(", _WRAPPER_SCRIPT)
        ready_idx = _WRAPPER_SCRIPT.index('os.write(ready_fd, b"READY\\n")')
        pre_ready_idx = _WRAPPER_SCRIPT.index("if liveness and _parent_eof():")
        launch_call_idx = _WRAPPER_SCRIPT.index("proc = _launch_candidate(cmd, work, env, liveness)")
        self.assertLess(pre_ready_idx, ready_idx)
        self.assertGreater(launch_call_idx, ready_idx)
        self.assertIn("stdin=subprocess.DEVNULL", _WRAPPER_SCRIPT)
        self.assertIn('reap(2, "ISOLATION_UNAVAILABLE\\n", immediate=True)', _WRAPPER_SCRIPT)

    def test_wrapper_script_startup_gate_blocks_candidate_exec_on_parent_death(self) -> None:
        import json, time
        from candidate_isolation import _WRAPPER_SCRIPT
        if sys.platform != "linux":
            self.skipTest("Linux-specific startup gate test")

        # Subtest 1: parent dies after READY, before _launch_candidate enters Popen (single-threaded).
        harness_post_ready = "\n".join([
            "import json, os, sys, time",
            "wrapper_src, cfg_raw, work, *cmd = sys.argv[1:]",
            "ns = {'__name__': 'wrapper_under_test'}",
            "exec(compile(wrapper_src, '<wrapper>', 'exec'), ns)",
            "cfg = json.loads(cfg_raw)",
            "ready_fd = os.open(cfg['ready_marker'], os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)",
            "if ns['_parent_eof'](): os.close(ready_fd); ns['fail']()",
            "os.write(ready_fd, b'READY\\n'); os.close(ready_fd)",
            "time.sleep(0.15)",
            "proc = ns['_launch_candidate'](cmd, work, dict(os.environ), True)",
            "ns['reap'](proc.wait())",
        ])
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "ready"
            side_effect = Path(tmp) / "candidate_ran"
            cfg_json = json.dumps({"ready_marker": str(marker), "parent_liveness_stdin": True})
            cand_cmd = [sys.executable, "-c", f"open({str(side_effect)!r}, 'w').write('RAN')"]
            r_fd, w_fd = os.pipe()
            try:
                proc = subprocess.Popen(
                    [sys.executable, "-c", harness_post_ready, _WRAPPER_SCRIPT, cfg_json, tmp, *cand_cmd],
                    stdin=r_fd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                os.close(r_fd); r_fd = -1
                deadline = time.monotonic() + 5
                while not marker.exists() or marker.read_text(encoding="utf-8") != "READY\n":
                    if time.monotonic() > deadline:
                        self.fail("ready marker not written in time")
                    time.sleep(0.01)
                os.close(w_fd); w_fd = -1
                _out, err = proc.communicate(timeout=5)
                self.assertEqual(proc.returncode, ISOLATION_UNAVAILABLE_EXIT_CODE, msg=err)
                self.assertIn(ISOLATION_UNAVAILABLE_TOKEN, err)
                self.assertNotIn("ValueError", err)
                self.assertFalse(side_effect.exists(), "candidate command must not execute when parent dies during startup")
            finally:
                if r_fd >= 0: os.close(r_fd)
                if w_fd >= 0: os.close(w_fd)

        # Subtest 2: adversarial check-to-fork/exec race — parent dies AFTER pre-Popen
        # check in single-threaded _launch_candidate, immediately before fork/exec.
        # Fork-safe preexec_fn _child_liveness_gate must block execve before candidate runs.
        harness_toctou = "\n".join([
            "import os, select, subprocess, sys, time",
            "wrapper_src, hit_file, work, *cmd = sys.argv[1:]",
            "ns = {'__name__': 'wrapper_under_test'}",
            "exec(compile(wrapper_src, '<wrapper>', 'exec'), ns)",
            "real_popen = subprocess.Popen",
            "def hooked_popen(*args, **kwargs):",
            "    open(hit_file, 'w').write('AT_POPEN')",
            "    deadline = time.monotonic() + 5",
            "    while not select.select([0], [], [], 0.01)[0]:",
            "        if time.monotonic() > deadline: raise RuntimeError('parent did not close')",
            "    return real_popen(*args, **kwargs)",
            "ns['subprocess'].Popen = hooked_popen",
            "proc = ns['_launch_candidate'](cmd, work, dict(os.environ), True)",
            "ns['reap'](proc.wait())",
        ])
        with tempfile.TemporaryDirectory() as tmp:
            hit_file = Path(tmp) / "at_popen"
            side_effect = Path(tmp) / "toctou_ran"
            cand_cmd = [sys.executable, "-c", f"open({str(side_effect)!r}, 'w').write('RAN')"]
            r_fd, w_fd = os.pipe()
            try:
                proc = subprocess.Popen(
                    [sys.executable, "-c", harness_toctou, _WRAPPER_SCRIPT, str(hit_file), tmp, *cand_cmd],
                    stdin=r_fd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                os.close(r_fd); r_fd = -1
                deadline = time.monotonic() + 5
                while not hit_file.exists():
                    if time.monotonic() > deadline:
                        self.fail("wrapper did not reach Popen boundary in time")
                    time.sleep(0.01)
                os.close(w_fd); w_fd = -1
                _out, err = proc.communicate(timeout=5)
                self.assertEqual(proc.returncode, ISOLATION_UNAVAILABLE_EXIT_CODE, msg=err)
                self.assertIn(ISOLATION_UNAVAILABLE_TOKEN, err)
                self.assertFalse(side_effect.exists(), "child preexec_fn gate must block execve on check-to-fork TOCTOU")
            finally:
                if r_fd >= 0: os.close(r_fd)
                if w_fd >= 0: os.close(w_fd)

        # Subtest 3: live parent allows candidate execution and never leaks liveness_fd to candidate.
        harness_live = "\n".join([
            "import os, sys",
            "wrapper_src, work, *cmd = sys.argv[1:]",
            "ns = {'__name__': 'wrapper_under_test'}",
            "exec(compile(wrapper_src, '<wrapper>', 'exec'), ns)",
            "proc = ns['_launch_candidate'](cmd, work, dict(os.environ), True)",
            "ns['reap'](proc.wait())",
        ])
        probe_no_fifo = (
            "import os, stat; "
            "fifos = [];\n"
            "for f in os.listdir('/proc/self/fd'):\n"
            "    if f.isdigit() and int(f) > 2:\n"
            "        try:\n"
            "            if stat.S_ISFIFO(os.fstat(int(f)).st_mode): fifos.append(f)\n"
            "        except OSError: pass\n"
            "assert not fifos, f'leaked fifo fds: {fifos}'; print('NO_LEAK_OK')"
        )
        with tempfile.TemporaryDirectory() as tmp:
            r_fd, w_fd = os.pipe()
            try:
                proc = subprocess.Popen(
                    [sys.executable, "-c", harness_live, _WRAPPER_SCRIPT, tmp, sys.executable, "-c", probe_no_fifo],
                    stdin=r_fd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                os.close(r_fd); r_fd = -1
                out, err = proc.communicate(timeout=5)
                self.assertEqual(proc.returncode, 0, msg=err)
                self.assertIn("NO_LEAK_OK", out)
            finally:
                if r_fd >= 0: os.close(r_fd)
                if w_fd >= 0: os.close(w_fd)


    def test_candidate_inherits_pdeathsig_sigkill_across_execve(self) -> None:
        if sys.platform != "linux":
            self.skipTest("PR_SET_PDEATHSIG is Linux-specific")
        harness = "\n".join([
            "import ctypes, os, sys",
            "wrapper_src, work, *cmd = sys.argv[1:]",
            "ns = {'__name__': 'wrapper_under_test'}",
            "exec(compile(wrapper_src, '<wrapper>', 'exec'), ns)",
            "libc = ctypes.CDLL(None, use_errno=True)",
            "libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]",
            "libc.prctl.restype = ctypes.c_int",
            "assert libc.prctl(ns['PR_SET_DUMPABLE'], 0, 0, 0, 0) == 0",
            "assert libc.prctl(ns['PR_SET_NO_NEW_PRIVS'], 1, 0, 0, 0) == 0",
            "proc = ns['_launch_candidate'](cmd, work, dict(os.environ), True)",
            "ns['reap'](proc.wait())",
        ])
        probe_child = "\n".join([
            "import ctypes, signal",
            "libc = ctypes.CDLL(None, use_errno=True)",
            "libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]",
            "libc.prctl.restype = ctypes.c_int",
            "sig = ctypes.c_int(0)",
            "rc = libc.prctl(2, ctypes.addressof(sig), 0, 0, 0)",
            "assert rc == 0, f'PR_GET_PDEATHSIG failed: {rc}'",
            "assert sig.value == signal.SIGKILL, f'expected SIGKILL ({signal.SIGKILL}), got {sig.value}'",
            "print(f'CHILD_PDEATHSIG_OK:{sig.value}')",
        ])
        with tempfile.TemporaryDirectory() as tmp:
            r_fd, w_fd = os.pipe()
            try:
                proc = subprocess.Popen(
                    [sys.executable, "-c", harness, _WRAPPER_SCRIPT, tmp, sys.executable, "-c", probe_child],
                    stdin=r_fd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                os.close(r_fd); r_fd = -1
                out, err = proc.communicate(timeout=10)
                self.assertEqual(proc.returncode, 0, msg=err)
                self.assertIn(f"CHILD_PDEATHSIG_OK:{int(signal.SIGKILL)}", out)
            finally:
                if r_fd >= 0: os.close(r_fd)
                if w_fd >= 0: os.close(w_fd)

    def test_post_popen_parent_eof_kills_candidate_and_exits_2(self) -> None:
        if sys.platform != "linux":
            self.skipTest("Linux-specific post-Popen liveness race test")
        harness = "\n".join([
            "import os, select, subprocess, sys, time",
            "wrapper_src, started_file, work, *cmd = sys.argv[1:]",
            "ns = {'__name__': 'wrapper_under_test'}",
            "exec(compile(wrapper_src, '<wrapper>', 'exec'), ns)",
            "real_popen = subprocess.Popen",
            "def hooked_popen(*args, **kwargs):",
            "    proc = real_popen(*args, **kwargs)",
            "    open(started_file, 'w', encoding='ascii').write(str(proc.pid))",
            "    deadline = time.monotonic() + 5",
            "    while not select.select([0], [], [], 0.01)[0]:",
            "        if time.monotonic() > deadline:",
            "            proc.kill()",
            "            raise RuntimeError('parent did not close pipe after Popen')",
            "    return proc",
            "ns['subprocess'].Popen = hooked_popen",
            "proc = ns['_launch_candidate'](cmd, work, dict(os.environ), True)",
            "ns['reap'](proc.wait())",
        ])
        cand_cmd = [sys.executable, "-c", "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(30)"]
        with tempfile.TemporaryDirectory() as tmp:
            started_file = Path(tmp) / "cand_pid"
            r_fd, w_fd = os.pipe()
            cand_pid = -1
            try:
                proc = subprocess.Popen(
                    [sys.executable, "-c", harness, _WRAPPER_SCRIPT, str(started_file), tmp, *cand_cmd],
                    stdin=r_fd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                os.close(r_fd); r_fd = -1
                deadline = time.monotonic() + 5
                while not started_file.exists() or not started_file.read_text(encoding="ascii").strip():
                    if time.monotonic() > deadline:
                        self.fail("candidate did not launch via hooked Popen in time")
                    time.sleep(0.01)
                cand_pid = int(started_file.read_text(encoding="ascii").strip())
                t0 = time.monotonic()
                os.close(w_fd); w_fd = -1
                _out, err = proc.communicate(timeout=5)
                elapsed = time.monotonic() - t0
                self.assertEqual(proc.returncode, ISOLATION_UNAVAILABLE_EXIT_CODE, msg=err)
                self.assertIn(ISOLATION_UNAVAILABLE_TOKEN, err)
                self.assertLess(elapsed, 2.5, f"post-Popen kill+reap took too long: {elapsed:.2f}s")
                kill_deadline = time.monotonic() + 2.0
                while time.monotonic() < kill_deadline:
                    try:
                        os.kill(cand_pid, 0)
                        time.sleep(0.02)
                    except ProcessLookupError:
                        break
                with self.assertRaises(ProcessLookupError):
                    os.kill(cand_pid, 0)
            finally:
                if r_fd >= 0: os.close(r_fd)
                if w_fd >= 0: os.close(w_fd)
                if cand_pid > 0:
                    try: os.kill(cand_pid, signal.SIGKILL)
                    except OSError: pass

    def test_wrapper_sigkill_terminates_candidate_without_orphan(self) -> None:
        if sys.platform != "linux":
            self.skipTest("PR_SET_PDEATHSIG orphan termination test requires Linux")
        harness = "\n".join([
            "import os, sys",
            "wrapper_src, work, *cmd = sys.argv[1:]",
            "ns = {'__name__': 'wrapper_under_test'}",
            "exec(compile(wrapper_src, '<wrapper>', 'exec'), ns)",
            "proc = ns['_launch_candidate'](cmd, work, dict(os.environ), True)",
            "ns['reap'](proc.wait())",
        ])
        with tempfile.TemporaryDirectory() as tmp:
            pid_file = Path(tmp) / "orphan_check_pid"
            cand_py = (
                "import os, signal, time; "
                "signal.signal(signal.SIGTERM, signal.SIG_IGN); "
                f"open({str(pid_file)!r}, 'w', encoding='ascii').write(str(os.getpid())); "
                "time.sleep(60)"
            )
            r_fd, w_fd = os.pipe()
            cand_pid = -1
            try:
                wrapper_proc = subprocess.Popen(
                    [sys.executable, "-c", harness, _WRAPPER_SCRIPT, tmp, sys.executable, "-c", cand_py],
                    stdin=r_fd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                os.close(r_fd); r_fd = -1
                deadline = time.monotonic() + 5
                while not pid_file.exists() or not pid_file.read_text(encoding="ascii").strip():
                    if time.monotonic() > deadline:
                        self.fail("candidate did not write PID file in time")
                    time.sleep(0.01)
                cand_pid = int(pid_file.read_text(encoding="ascii").strip())
                os.kill(cand_pid, 0)
                wrapper_proc.kill()
                wrapper_proc.wait(timeout=5)
                self.assertEqual(wrapper_proc.returncode, -int(signal.SIGKILL))
                reap_deadline = time.monotonic() + 2.0
                while time.monotonic() < reap_deadline:
                    try:
                        os.kill(cand_pid, 0)
                        time.sleep(0.02)
                    except ProcessLookupError:
                        break
                with self.assertRaises(ProcessLookupError):
                    os.kill(cand_pid, 0)
            finally:
                if r_fd >= 0: os.close(r_fd)
                if w_fd >= 0: os.close(w_fd)
                if wrapper_proc.stdout is not None: wrapper_proc.stdout.close()
                if wrapper_proc.stderr is not None: wrapper_proc.stderr.close()
                if cand_pid > 0:
                    try: os.kill(cand_pid, signal.SIGKILL)
                    except OSError: pass


if __name__ == "__main__":
    unittest.main()
