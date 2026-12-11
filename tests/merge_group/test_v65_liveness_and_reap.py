from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "governance" / "merge_group"))

from candidate_isolation import (
    ISOLATION_UNAVAILABLE_EXIT_CODE,
    ISOLATION_UNAVAILABLE_TOKEN,
)


class CandidateLivenessAndReapTests(unittest.TestCase):
    def test_unshare_pid_fork_parent_liveness_adversarial(self) -> None:
        import shutil, time
        from candidate_isolation import _WRAPPER_SCRIPT
        if sys.platform != "linux" or not shutil.which("unshare"):
            self.skipTest("unshare --pid --fork requires Linux with unshare")
        probe_cmd = ["unshare", "--user", "--map-current-user", "--pid", "--fork", "--mount-proc", "true"]
        if os.geteuid() == 0:
            probe_cmd = ["unshare", "--pid", "--fork", "--mount-proc", "true"]
        probe = subprocess.run(probe_cmd, capture_output=True, text=True, check=False, timeout=5)
        if probe.returncode != 0:
            self.skipTest(f"host does not permit unshare --pid --fork: {probe.stderr.strip()}")

        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "ready"
            side_effect = Path(tmp) / "adversarial_ran"
            cand_cmd = [sys.executable, "-c", f"open({str(side_effect)!r}, 'w').write('RAN')"]
            ns_harness = "\n".join([
                "import os, sys, time",
                "wrapper_src, marker_path, work, *cmd = sys.argv[1:]",
                "assert os.getpid() == 1, os.getpid()",
                "ns = {'__name__': 'wrapper_under_test'}",
                "exec(compile(wrapper_src, '<wrapper>', 'exec'), ns)",
                "ready_fd = os.open(marker_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)",
                "if ns['_parent_eof'](): os.close(ready_fd); ns['fail']()",
                "os.write(ready_fd, b'READY\\n'); os.close(ready_fd)",
                "time.sleep(0.15)",
                "proc = ns['_launch_candidate'](cmd, work, dict(os.environ), True)",
                "ns['reap'](proc.wait())",
            ])
            r_fd, w_fd = os.pipe()
            try:
                ns_cmd = probe_cmd[:-1] + [
                    sys.executable, "-c", ns_harness, _WRAPPER_SCRIPT, str(marker), tmp, *cand_cmd,
                ]
                proc = subprocess.Popen(ns_cmd, stdin=r_fd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                os.close(r_fd); r_fd = -1
                deadline = time.monotonic() + 5
                while not marker.exists() or marker.read_text(encoding="utf-8") != "READY\n":
                    if time.monotonic() > deadline:
                        self.fail("PID 1 wrapper did not write READY in time")
                    time.sleep(0.01)
                os.close(w_fd); w_fd = -1
                _out, err = proc.communicate(timeout=10)
                self.assertEqual(proc.returncode, ISOLATION_UNAVAILABLE_EXIT_CODE, msg=err)
                self.assertIn(ISOLATION_UNAVAILABLE_TOKEN, err)
                self.assertFalse(side_effect.exists(), "PID 1 wrapper must not execute candidate after parent death")
            finally:
                if r_fd >= 0: os.close(r_fd)
                if w_fd >= 0: os.close(w_fd)

    def test_unshare_pid_fork_candidate_exit_with_parent_death_immediate_reap(self) -> None:
        import shutil, time
        from candidate_isolation import _WRAPPER_SCRIPT
        if sys.platform != "linux" or not shutil.which("unshare"):
            self.skipTest("unshare --pid --fork requires Linux with unshare")
        probe_cmd = ["unshare", "--user", "--map-current-user", "--pid", "--fork", "--mount-proc", "true"]
        if os.geteuid() == 0:
            probe_cmd = ["unshare", "--pid", "--fork", "--mount-proc", "true"]
        probe = subprocess.run(probe_cmd, capture_output=True, text=True, check=False, timeout=5)
        if probe.returncode != 0:
            self.skipTest(f"host does not permit unshare --pid --fork: {probe.stderr.strip()}")

        with tempfile.TemporaryDirectory() as tmp:
            desc_ready = Path(tmp) / "desc_ready"
            cand_py = (
                "import signal, subprocess, sys, time; "
                "subprocess.Popen([sys.executable, '-c', "
                f"\"import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); "
                f"open({str(desc_ready)!r}, 'w').write('UP'); time.sleep(30)\"], start_new_session=True)"
            )
            ns_harness = "\n".join([
                "import os, sys, time",
                "wrapper_src, ready_path, work, cand_py = sys.argv[1:5]",
                "assert os.getpid() == 1, os.getpid()",
                "ns = {'__name__': 'wrapper_under_test'}",
                "exec(compile(wrapper_src, '<wrapper>', 'exec'), ns)",
                "ns['_LIVENESS'] = True",
                "proc = ns['_launch_candidate']([sys.executable, '-c', cand_py], work, dict(os.environ), True)",
                "code = proc.wait()",
                "while not os.path.exists(ready_path): time.sleep(0.01)",
                "ns['reap'](code)",
            ])
            r_fd, w_fd = os.pipe()
            try:
                ns_cmd = probe_cmd[:-1] + [sys.executable, "-c", ns_harness, _WRAPPER_SCRIPT, str(desc_ready), tmp, cand_py]
                proc = subprocess.Popen(ns_cmd, stdin=r_fd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                os.close(r_fd); r_fd = -1
                deadline = time.monotonic() + 5
                while not desc_ready.exists():
                    if time.monotonic() > deadline:
                        self.fail("detached descendant did not start in time")
                    time.sleep(0.01)
                time.sleep(0.1)
                t0 = time.monotonic()
                os.close(w_fd); w_fd = -1
                _out, err = proc.communicate(timeout=10)
                elapsed = time.monotonic() - t0
                self.assertEqual(proc.returncode, ISOLATION_UNAVAILABLE_EXIT_CODE, msg=err)
                self.assertIn(ISOLATION_UNAVAILABLE_TOKEN, err)
                self.assertLess(elapsed, 2.5, f"expected immediate SIGKILL on parent EOF, took {elapsed:.2f}s")
            finally:
                if r_fd >= 0: os.close(r_fd)
                if w_fd >= 0: os.close(w_fd)

    def test_pdeathsig_and_cross_pid_namespace_parent_liveness_pipe_close_race(self) -> None:
        if sys.platform != "linux":
            self.skipTest("PR_SET_PDEATHSIG is Linux-specific")
        probe = "\n".join([
            "import ctypes, os, select, signal, stat, sys",
            "expected_ppid = os.getppid()",
            "libc = ctypes.CDLL(None, use_errno=True)",
            "libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]",
            "libc.prctl.restype = ctypes.c_int",
            "if libc.prctl(4, 0, 0, 0, 0) != 0: raise SystemExit(2)",
            "if libc.prctl(1, signal.SIGKILL, 0, 0, 0) != 0: raise SystemExit(2)",
            "sig = ctypes.c_int(0)",
            "if libc.prctl(2, ctypes.addressof(sig), 0, 0, 0) != 0 or sig.value != signal.SIGKILL: raise SystemExit(2)",
            "if os.getppid() != expected_ppid: raise SystemExit(2)",
            "if not stat.S_ISFIFO(os.fstat(0).st_mode): raise SystemExit(2)",
            "if select.select([0], [], [], 0)[0]: raise SystemExit(2)",
            "print('PDEATHSIG_VERIFIED')",
        ])
        # Case A: live parent holds pipe write-end open -> passes
        r_fd, w_fd = os.pipe()
        try:
            proc = subprocess.run([sys.executable, "-c", probe], stdin=r_fd, capture_output=True, text=True, check=False, timeout=10)
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertIn("PDEATHSIG_VERIFIED", proc.stdout)
        finally:
            os.close(r_fd)
            os.close(w_fd)

        # Case B: parent exits/closes pipe write-end before post-priv-drop check (cross-PID-ns race where getppid stays unchanged) -> fails closed with exit 2
        r_fd2, w_fd2 = os.pipe()
        os.close(w_fd2)
        try:
            race_proc = subprocess.run([sys.executable, "-c", probe], stdin=r_fd2, capture_output=True, text=True, check=False, timeout=10)
            self.assertEqual(race_proc.returncode, ISOLATION_UNAVAILABLE_EXIT_CODE)
            self.assertNotIn("PDEATHSIG_VERIFIED", race_proc.stdout)
        finally:
            os.close(r_fd2)

        # Case C: non-FIFO stdin fails closed with exit 2
        devnull_proc = subprocess.run([sys.executable, "-c", probe], stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False, timeout=10)
        self.assertEqual(devnull_proc.returncode, ISOLATION_UNAVAILABLE_EXIT_CODE)
        self.assertNotIn("PDEATHSIG_VERIFIED", devnull_proc.stdout)

        # Case D: continuous monitoring kills running candidate when parent dies post-startup
        live_monitor = "\n".join([
            "import os, select, signal, subprocess, sys, time",
            "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], stdin=subprocess.DEVNULL, start_new_session=True)",
            "print(child.pid, flush=True)",
            "deadline = time.monotonic() + 10",
            "while child.poll() is None:",
            "    rem = deadline - time.monotonic()",
            "    if rem <= 0: raise SystemExit(124)",
            "    if select.select([0], [], [], min(0.05, rem))[0]:",
            "        try: os.killpg(child.pid, signal.SIGKILL)",
            "        except OSError: pass",
            "        child.wait()",
            "        raise SystemExit(2)",
            "raise SystemExit(child.returncode)",
        ])
        r_fd3, w_fd3 = os.pipe()
        try:
            mon = subprocess.Popen([sys.executable, "-c", live_monitor], stdin=r_fd3, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            os.close(r_fd3); r_fd3 = -1
            assert mon.stdout is not None
            grandchild_pid = int(mon.stdout.readline().strip())
            # Simulate parent death AFTER candidate startup
            os.close(w_fd3); w_fd3 = -1
            rc = mon.wait(timeout=5)
            self.assertEqual(rc, ISOLATION_UNAVAILABLE_EXIT_CODE)
            with self.assertRaises(ProcessLookupError):
                os.kill(grandchild_pid, 0)
        finally:
            if r_fd3 >= 0: os.close(r_fd3)
            if w_fd3 >= 0: os.close(w_fd3)

    def test_reap_ignores_sigterm_before_setting_reaping_flag(self) -> None:
        from candidate_isolation import _WRAPPER_SCRIPT

        # Real subprocess: verify SIGTERM arriving during reap() does not re-enter
        # via _REAPING=True and skip cleanup/message flushing.
        harness = "\n".join([
            "import os, signal, sys",
            "wrapper_src = sys.argv[1]",
            "ns = {'__name__': 'wrapper_under_test'}",
            "exec(compile(wrapper_src, '<wrapper>', 'exec'), ns)",
            "reap = ns['reap']",
            "real_signal = signal.signal",
            "seen_reaping_in_signal_call = []",
            "def probe_signal(sig, handler):",
            "    if sig == signal.SIGTERM and handler == signal.SIG_IGN:",
            "        seen_reaping_in_signal_call.append(ns['_REAPING'])",
            "    return real_signal(sig, handler)",
            "ns['signal'].signal = probe_signal",
            "real_signal(signal.SIGTERM, lambda *_: reap(124, 'CANDIDATE_TIMEOUT: outer SIGTERM received\\n'))",
            "# Send SIGTERM right after reap() installs SIG_IGN via a real stderr write hook.",
            "orig_write = sys.stderr.write",
            "def write_and_kill(msg):",
            "    os.kill(os.getpid(), signal.SIGTERM)",
            "    return orig_write(msg)",
            "sys.stderr.write = write_and_kill",
            "reap(0, f'CLEAN_REAP_OK:{seen_reaping_in_signal_call}\\n')",
        ])
        proc = subprocess.run(
            [sys.executable, "-c", harness, _WRAPPER_SCRIPT],
            capture_output=True, text=True, check=False, timeout=10,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("CLEAN_REAP_OK:[]", proc.stderr)
        self.assertNotIn("CANDIDATE_TIMEOUT", proc.stderr)

        # Verify ordering directly in AST/runtime: _REAPING must still be False when SIG_IGN is installed.
        harness_order = "\n".join([
            "import signal, sys",
            "wrapper_src = sys.argv[1]",
            "ns = {'__name__': 'wrapper_under_test'}",
            "exec(compile(wrapper_src, '<wrapper>', 'exec'), ns)",
            "real_signal = signal.signal",
            "def check_order(sig, handler):",
            "    if sig == signal.SIGTERM and handler == signal.SIG_IGN:",
            "        assert ns['_REAPING'] is False, '_REAPING must be False before SIG_IGN is installed'",
            "    return real_signal(sig, handler)",
            "ns['signal'].signal = check_order",
            "ns['reap'](7, 'ORDER_OK\\n')",
        ])
        proc2 = subprocess.run(
            [sys.executable, "-c", harness_order, _WRAPPER_SCRIPT],
            capture_output=True, text=True, check=False, timeout=10,
        )
        self.assertEqual(proc2.returncode, 7, msg=proc2.stderr)
        self.assertIn("ORDER_OK", proc2.stderr)

    def test_parent_eof_ignores_spurious_stdin_bytes_while_pipe_open(self) -> None:
        from candidate_isolation import _WRAPPER_SCRIPT

        harness = "\n".join([
            "import os, sys, time",
            "wrapper_src, work, *cmd = sys.argv[1:]",
            "ns = {'__name__': 'wrapper_under_test'}",
            "exec(compile(wrapper_src, '<wrapper>', 'exec'), ns)",
            "assert ns['_parent_eof'](0.02) is False",
            "proc = ns['_launch_candidate'](cmd, work, dict(os.environ), True)",
            "while proc.poll() is None:",
            "    assert ns['_parent_eof'](0.02) is False",
            "assert ns['_parent_eof'](0) is False",
            "ns['reap'](proc.returncode)",
        ])
        with tempfile.TemporaryDirectory() as tmp:
            # Case 1: parent writes spurious bytes before and during candidate execution, keeping w_fd open.
            r_fd, w_fd = os.pipe()
            try:
                os.write(w_fd, b"spurious-pre-bytes\n" * 64)
                cand_cmd = [sys.executable, "-c", "import time; time.sleep(0.05); print('SPURIOUS_BYTES_SURVIVED')"]
                proc = subprocess.Popen(
                    [sys.executable, "-c", harness, _WRAPPER_SCRIPT, tmp, *cand_cmd],
                    stdin=r_fd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                os.close(r_fd); r_fd = -1
                os.write(w_fd, b"spurious-mid-bytes\n")
                out, err = proc.communicate(timeout=10)
                self.assertEqual(proc.returncode, 0, msg=err)
                self.assertIn("SPURIOUS_BYTES_SURVIVED", out)
                self.assertNotIn(ISOLATION_UNAVAILABLE_TOKEN, err)
            finally:
                if r_fd >= 0: os.close(r_fd)
                if w_fd >= 0: os.close(w_fd)

            # Case 2: parent writes bytes AND closes write-end -> true EOF must fail closed with exit 2.
            r_fd2, w_fd2 = os.pipe()
            os.write(w_fd2, b"final-bytes-before-close\n")
            os.close(w_fd2)
            try:
                eof_harness = "\n".join([
                    "import sys",
                    "wrapper_src, work, *cmd = sys.argv[1:]",
                    "ns = {'__name__': 'wrapper_under_test'}",
                    "exec(compile(wrapper_src, '<wrapper>', 'exec'), ns)",
                    "assert ns['_parent_eof'](0) is True",
                    "ns['_launch_candidate'](cmd, work, {}, True)",
                ])
                proc2 = subprocess.run(
                    [sys.executable, "-c", eof_harness, _WRAPPER_SCRIPT, tmp, sys.executable, "-c", "print('SHOULD_NOT_RUN')"],
                    stdin=r_fd2, capture_output=True, text=True, check=False, timeout=10,
                )
                self.assertEqual(proc2.returncode, ISOLATION_UNAVAILABLE_EXIT_CODE, msg=proc2.stderr)
                self.assertIn(ISOLATION_UNAVAILABLE_TOKEN, proc2.stderr)
                self.assertNotIn("SHOULD_NOT_RUN", proc2.stdout)
            finally:
                os.close(r_fd2)

            # Case 3: non-FIFO /dev/null stdin -> true EOF must fail closed.
            devnull_harness = "\n".join([
                "import sys",
                "ns = {'__name__': 'wrapper_under_test'}",
                "exec(compile(sys.argv[1], '<wrapper>', 'exec'), ns)",
                "assert ns['_parent_eof'](0) is True",
            ])
            proc3 = subprocess.run(
                [sys.executable, "-c", devnull_harness, _WRAPPER_SCRIPT],
                stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False, timeout=10,
            )
            self.assertEqual(proc3.returncode, 0, msg=proc3.stderr)

    def test_parent_eof_high_volume_spurious_stdin_fails_closed_without_spin(self) -> None:
        import threading, time
        from candidate_isolation import _WRAPPER_SCRIPT

        loop_harness = "\n".join([
            "import os, sys, time",
            "wrapper_src, work, *cmd = sys.argv[1:]",
            "ns = {'__name__': 'wrapper_under_test'}",
            "exec(compile(wrapper_src, '<wrapper>', 'exec'), ns)",
            "proc = ns['_launch_candidate'](cmd, work, dict(os.environ), True)",
            "deadline = time.monotonic() + 5.0",
            "iters = 0",
            "while proc.poll() is None:",
            "    iters += 1",
            "    if ns['_parent_eof'](min(0.05, max(0.0, deadline - time.monotonic()))):",
            "        proc.kill()",
            "        proc.wait()",
            "        ns['reap'](2, f'ISOLATION_UNAVAILABLE:iters={iters}\\n', immediate=True)",
            "    if time.monotonic() >= deadline:",
            "        proc.kill()",
            "        proc.wait()",
            "        ns['reap'](124, f'TIMEOUT:iters={iters}\\n', immediate=True)",
            "ns['reap'](proc.returncode)",
        ])

        with tempfile.TemporaryDirectory() as tmp:
            # Case A: continuous high-frequency 1-byte spurious trickle while pipe stays open.
            # Must fail closed via cumulative chunk cap instead of busy-spinning until timeout.
            r_fd, w_fd = os.pipe()
            stop_evt = threading.Event()
            def _trickle() -> None:
                while not stop_evt.is_set():
                    try:
                        os.write(w_fd, b"x")
                    except OSError:
                        break
                    time.sleep(0.0005)
            writer = threading.Thread(target=_trickle, daemon=True)
            try:
                cand_cmd = [sys.executable, "-c", "import time; time.sleep(5)"]
                proc = subprocess.Popen(
                    [sys.executable, "-c", loop_harness, _WRAPPER_SCRIPT, tmp, *cand_cmd],
                    stdin=r_fd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                os.close(r_fd); r_fd = -1
                writer.start()
                out, err = proc.communicate(timeout=5)
                self.assertEqual(proc.returncode, ISOLATION_UNAVAILABLE_EXIT_CODE, msg=err)
                self.assertIn(ISOLATION_UNAVAILABLE_TOKEN, err)
                self.assertNotIn("TIMEOUT", err)
            finally:
                stop_evt.set()
                if r_fd >= 0: os.close(r_fd)
                if w_fd >= 0: os.close(w_fd)
                writer.join(timeout=2)
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=2)

            # Case B: large burst exceeding 256 KiB (64 * 4096) in a single flood while pipe stays open.
            r_fd2, w_fd2 = os.pipe()
            stop_evt2 = threading.Event()
            def _burst() -> None:
                payload = b"y" * 4096
                for _ in range(96):
                    if stop_evt2.is_set():
                        break
                    try:
                        os.write(w_fd2, payload)
                    except OSError:
                        break
            writer2 = threading.Thread(target=_burst, daemon=True)
            try:
                burst_harness = "\n".join([
                    "import sys",
                    "ns = {'__name__': 'wrapper_under_test'}",
                    "exec(compile(sys.argv[1], '<wrapper>', 'exec'), ns)",
                    "hit = False",
                    "for _ in range(128):",
                    "    if ns['_parent_eof'](0.05):",
                    "        hit = True",
                    "        break",
                    "assert hit, 'high-volume spurious burst must fail closed'",
                ])
                proc2 = subprocess.Popen(
                    [sys.executable, "-c", burst_harness, _WRAPPER_SCRIPT],
                    stdin=r_fd2, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                os.close(r_fd2); r_fd2 = -1
                writer2.start()
                out2, err2 = proc2.communicate(timeout=5)
                self.assertEqual(proc2.returncode, 0, msg=err2)
            finally:
                stop_evt2.set()
                if r_fd2 >= 0: os.close(r_fd2)
                if w_fd2 >= 0: os.close(w_fd2)
                writer2.join(timeout=2)
                if proc2.poll() is None:
                    proc2.kill()
                    proc2.wait(timeout=2)


if __name__ == "__main__":
    unittest.main()
