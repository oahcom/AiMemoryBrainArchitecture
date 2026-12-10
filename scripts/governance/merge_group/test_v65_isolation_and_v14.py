from __future__ import annotations

import errno
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

from candidate_isolation import (
    FORBIDDEN_ENV_KEYS,
    ISOLATION_UNAVAILABLE_EXIT_CODE,
    ISOLATION_UNAVAILABLE_TOKEN,
    PR_READONLY_ENV_KEYS,
    _cleanup_readonly_tree,
    _read_ready_marker,
    _readonly_remount_flags,
    _mask_targets,
    _preserve_ro_targets,
    _set_tree_readonly,
    build_sanitized_env,
    export_readonly_source,
    run_isolated_candidate,
)
from v14_stats import INCOMPLETE_STATUS, OK_STATUS, compute_v14_stats


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout.strip()


def _init_repo(repo: Path) -> str:
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.name", "Test Bot")
    _git(repo, "config", "user.email", "test@example.com")
    (repo / "README.md").write_text("init\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    _git(repo, "commit", "-m", "initial commit")
    return _git(repo, "rev-parse", "HEAD")


class CandidateIsolationTests(unittest.TestCase):
    def test_env_whitelist_and_git_var_stripping(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home_dir, tmp_dir = tmp_path / "iso_home", tmp_path / "iso_tmp"
            source_env = {
                "PATH": "/usr/bin:/bin", "HOME": "/host/home", "TMPDIR": "/host/tmp",
                "GITHUB_TOKEN": "ghp_secret", "CARGO_TARGET_DIR": "/host/cargo",
                "GITHUB_ENV": "/host/github_env", "GITHUB_PATH": "/host/github_path",
                "GIT_DIR": "/evil/.git", "GIT_WORK_TREE": "/evil/wt",
                "GIT_COMMON_DIR": "/evil/common", "GIT_ALTERNATE_OBJECT_DIRECTORIES": "/evil/alt",
                "GIT_CONFIG_GLOBAL": "/evil/gitconfig", "GIT_CONFIG_SYSTEM": "/evil/sysconfig",
                "GIT_EXEC_PATH": "/evil/exec", "UNRELATED_SECRET": "must_be_dropped",
            }
            for idx, key in enumerate(PR_READONLY_ENV_KEYS):
                source_env[key] = f"val_{idx}"
            sanitized = build_sanitized_env(source_env, "1111111", "2222222", home_dir, tmp_dir)
            self.assertEqual(sanitized["BASE_SHA"], "1111111")
            self.assertEqual(sanitized["HEAD_SHA"], "2222222")
            for forbidden in FORBIDDEN_ENV_KEYS:
                self.assertNotIn(forbidden, sanitized)
            self.assertNotIn("GIT_EXEC_PATH", sanitized)
            self.assertNotIn("UNRELATED_SECRET", sanitized)

    def test_readonly_export_has_no_dot_git_or_hooks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            head_sha = _init_repo(repo)
            (repo / "hooks").mkdir()
            (repo / "hooks" / "post-checkout").write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
            _git(repo, "config", "core.hooksPath", str(repo / "hooks"))
            (repo / ".git" / "objects" / "info" / "alternates").write_text("/nonexistent/alt\n", encoding="utf-8")
            export_dir = tmp_path / "exported"
            with mock.patch.dict(os.environ, {"GIT_DIR": "/nonexistent/.git", "GIT_ALTERNATE_OBJECT_DIRECTORIES": "/nonexistent/alt", "GIT_CONFIG_GLOBAL": "/nonexistent/global"}, clear=False):
                result_dir = export_readonly_source(repo, head_sha, export_dir)
            self.assertFalse((result_dir / ".git").exists())
            self.assertTrue((result_dir / "README.md").exists())
            self.assertEqual(stat.S_IMODE((result_dir / "README.md").stat().st_mode) & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH), 0)

    def test_unshare_eperm_and_enosys_return_isolation_unavailable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            base_sha = _init_repo(repo)
            (repo / "app.py").write_text("print('ok')\n", encoding="utf-8")
            _git(repo, "add", "app.py")
            _git(repo, "commit", "-m", "add app")
            head_sha = _git(repo, "rev-parse", "HEAD")
            for err_no in (errno.EPERM, errno.ENOSYS):
                def _raise_oserror(*_args: object, _eno: int = err_no, **_kwargs: object) -> subprocess.CompletedProcess[str]:
                    raise OSError(_eno, os.strerror(_eno))
                res = run_isolated_candidate(repo, base_sha, head_sha, ["echo", "nope"], runner=_raise_oserror)
                self.assertEqual(res.returncode, ISOLATION_UNAVAILABLE_EXIT_CODE)
                self.assertIn(ISOLATION_UNAVAILABLE_TOKEN, res.stderr)


class V14StatsTests(unittest.TestCase):
    def test_merge_commit_multi_parent_union(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            base_sha = _init_repo(repo)
            _git(repo, "checkout", "-b", "branch_a")
            (repo / "only_a.txt").write_text("a\n", encoding="utf-8")
            _git(repo, "add", "only_a.txt")
            _git(repo, "commit", "-m", "commit on a")
            _git(repo, "checkout", "main")
            _git(repo, "checkout", "-b", "branch_b")
            (repo / "only_b.txt").write_text("b\n", encoding="utf-8")
            _git(repo, "add", "only_b.txt")
            _git(repo, "commit", "-m", "commit on b")
            _git(repo, "merge", "--no-ff", "branch_a", "-m", "merge a into b")
            head_sha = _git(repo, "rev-parse", "HEAD")
            res = compute_v14_stats(repo, base_sha, head_sha)
            self.assertEqual(res.status, OK_STATUS)
            self.assertEqual(res.files, frozenset({"only_a.txt", "only_b.txt"}))

    def test_root_commit_uses_root_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            base_sha = _init_repo(repo)
            _git(repo, "checkout", "--orphan", "orphan_branch")
            _git(repo, "rm", "-rf", ".")
            (repo / "orphan_root.txt").write_text("root\n", encoding="utf-8")
            _git(repo, "add", "orphan_root.txt")
            _git(repo, "commit", "-m", "orphan root commit")
            _git(repo, "checkout", "main")
            _git(repo, "merge", "--allow-unrelated-histories", "--no-ff", "orphan_branch", "-m", "merge orphan")
            head_sha = _git(repo, "rev-parse", "HEAD")
            res = compute_v14_stats(repo, base_sha, head_sha)
            self.assertEqual(res.status, OK_STATUS)
            self.assertIn("orphan_root.txt", res.files)

    def test_rename_counts_both_source_and_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo)
            (repo / "old_name.py").write_text("def hello():\n    return 42\n", encoding="utf-8")
            _git(repo, "add", "old_name.py")
            _git(repo, "commit", "-m", "add old_name")
            base_sha = _git(repo, "rev-parse", "HEAD")
            _git(repo, "mv", "old_name.py", "new_name.py")
            _git(repo, "commit", "-m", "rename old_name to new_name")
            head_sha = _git(repo, "rev-parse", "HEAD")
            res = compute_v14_stats(repo, base_sha, head_sha)
            self.assertEqual(res.status, OK_STATUS)
            self.assertEqual(res.files, frozenset({"old_name.py", "new_name.py"}))

    def test_missing_git_object_returns_incomplete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            base_sha = _init_repo(repo)
            (repo / "secret.txt").write_text("unique content for missing object test\n", encoding="utf-8")
            _git(repo, "add", "secret.txt")
            _git(repo, "commit", "-m", "commit with tree to delete")
            head_sha = _git(repo, "rev-parse", "HEAD")
            tree_sha = _git(repo, "rev-parse", f"{head_sha}^{{tree}}")
            obj_path = repo / ".git" / "objects" / tree_sha[:2] / tree_sha[2:]
            os.chmod(obj_path, stat.S_IRUSR | stat.S_IWUSR)
            obj_path.unlink()
            res = compute_v14_stats(repo, base_sha, head_sha)
            self.assertEqual(res.status, INCOMPLETE_STATUS)
            self.assertEqual(compute_v14_stats(repo, base_sha, "deadbeef" * 5).status, INCOMPLETE_STATUS)


class CandidateIsolationHardeningTests(unittest.TestCase):
    def test_sudo_command_builder_uses_mount_pid_mount_proc_net_and_staggered_timeout(self) -> None:
        from candidate_isolation import _build_isolation_command, _compute_timeouts

        sudo_t, py_t = _compute_timeouts(30)
        self.assertEqual(sudo_t, 40)
        self.assertEqual(py_t, 50.0)
        self.assertGreaterEqual(py_t - sudo_t, 10.0)

        cmd = _build_isolation_command(
            command=["python3", "-c", "print(1)"],
            config_path=Path("/tmp/cfg.json"),
            timeout_s=30,
            use_sudo=True,
            is_root=False,
        )
        self.assertEqual(cmd[:2], ["sudo", "-n"])
        self.assertIn("unshare", cmd)
        for flag in ("--mount", "--pid", "--ipc", "--fork", "--kill-child", "--mount-proc", "--net"):
            self.assertIn(flag, cmd)
        self.assertNotIn("--map-root-user", cmd)
        for is_root, use_sudo in ((True, False), (False, False)):
            alt_cmd = _build_isolation_command(
                command=["python3", "-c", "print(1)"],
                config_path=Path("/tmp/cfg.json"),
                timeout_s=30,
                use_sudo=use_sudo,
                is_root=is_root,
            )
            self.assertIn("--kill-child", alt_cmd)

    def test_cleanup_refuses_symlink_swap_and_preserves_host_permissions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            victim = base / "victim"
            victim.mkdir()
            secret = victim / "keep.txt"
            secret.write_text("do not touch\n", encoding="utf-8")
            os.chmod(secret, 0o444)

            # Simulate symlink replacement at root path
            fake_root = base / "temp_root"
            fake_root.symlink_to(victim)
            _cleanup_readonly_tree(fake_root, expected_dev=0, expected_ino=0)
            self.assertTrue(secret.exists())
            self.assertEqual(stat.S_IMODE(secret.stat().st_mode), 0o444)

            # Simulate inode mismatch on replaced real directory
            fake_root.unlink()
            fake_root.mkdir()
            st = os.lstat(fake_root)
            _cleanup_readonly_tree(fake_root, expected_dev=st.st_dev, expected_ino=st.st_ino + 999999)
            self.assertTrue(fake_root.exists())

    def test_ready_marker_rejects_fifo_and_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            fifo = base / "fifo_marker"
            os.mkfifo(fifo)
            self.assertFalse(_read_ready_marker(fifo))

            real_ready = base / "real_ready"
            real_ready.write_text("READY\n", encoding="utf-8")
            link_ready = base / "link_ready"
            link_ready.symlink_to(real_ready)
            self.assertFalse(_read_ready_marker(link_ready))
            self.assertTrue(_read_ready_marker(real_ready))

    def test_outer_timeout_passed_to_runner_and_returns_124(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            base_sha = _init_repo(repo)
            seen_timeouts: list[float] = []

            def _pre_ready_timeout(*_args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
                seen_timeouts.append(float(kwargs["timeout"]))  # type: ignore[arg-type]
                raise subprocess.TimeoutExpired(cmd="fake", timeout=float(kwargs["timeout"]))  # type: ignore[arg-type]

            res_pre = run_isolated_candidate(repo, base_sha, base_sha, ["echo", "x"], runner=_pre_ready_timeout, timeout_s=5.0)
            self.assertEqual(res_pre.returncode, ISOLATION_UNAVAILABLE_EXIT_CODE)
            self.assertIn(ISOLATION_UNAVAILABLE_TOKEN, res_pre.stderr)

            def _post_ready_timeout(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
                cmd = list(args[0])  # type: ignore[arg-type]
                cfg_path = Path(cmd[cmd.index("-c") + 2])
                cfg = __import__("json").loads(cfg_path.read_text(encoding="utf-8"))
                Path(cfg["ready_marker"]).write_text("READY\n", encoding="utf-8")
                seen_timeouts.append(float(kwargs["timeout"]))  # type: ignore[arg-type]
                raise subprocess.TimeoutExpired(cmd="fake", timeout=float(kwargs["timeout"]))  # type: ignore[arg-type]

            res = run_isolated_candidate(repo, base_sha, base_sha, ["echo", "x"], runner=_post_ready_timeout, timeout_s=5.0)
            self.assertEqual(res.returncode, 124)
            self.assertIn("CANDIDATE_TIMEOUT", res.stderr)
            self.assertEqual(seen_timeouts, [25.0, 25.0])

    def test_readonly_bind_remount_preserves_existing_flags(self) -> None:
        from candidate_isolation import (MS_BIND, MS_REMOUNT, MS_RDONLY, MS_NOSUID, MS_NODEV,
                                         MS_NOEXEC, MS_SYNCHRONOUS, MS_NOATIME, MS_NODIRATIME,
                                         MS_RELATIME, ST_RELATIME)
        existing = MS_NOSUID | MS_NODEV | MS_NOEXEC | MS_SYNCHRONOUS | MS_NOATIME | MS_NODIRATIME | ST_RELATIME
        flags = _readonly_remount_flags(existing)
        self.assertEqual(flags & (MS_BIND | MS_REMOUNT | MS_RDONLY), MS_BIND | MS_REMOUNT | MS_RDONLY)
        self.assertEqual(flags & (MS_NOSUID | MS_NODEV | MS_NOEXEC | MS_SYNCHRONOUS | MS_NOATIME | MS_NODIRATIME | MS_RELATIME),
                         MS_NOSUID | MS_NODEV | MS_NOEXEC | MS_SYNCHRONOUS | MS_NOATIME | MS_NODIRATIME | MS_RELATIME)

    def test_mask_targets_deduplicate_ancestors_and_protect_exports(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, export, scratch = root / "runner" / "work" / "repo", root / "export", root / "scratch"
            repo.mkdir(parents=True); export.mkdir(); scratch.mkdir()
            targets = _mask_targets(repo, export, scratch, {"RUNNER_TEMP": str(repo / "_temp"), "GITHUB_WORKSPACE": str(repo)})
            self.assertEqual(targets.count(str(repo.resolve())), 1)
            self.assertNotIn(str(root.resolve()), targets)
            self.assertFalse(any(Path(p) == export or Path(p) in export.parents for p in targets))
            self.assertFalse(any(Path(p) == scratch or Path(p) in scratch.parents for p in targets))
            self.assertIn("/home/runner", targets)
            self.assertIn("/var/tmp", targets)
            self.assertIn("/dev/shm", targets)
            marker_dir = root / "marker"
            marker_dir.mkdir()
            targets_with_marker = _mask_targets(repo, export, scratch, {"HOME": str(root / "custom_home")}, marker_dir=marker_dir)
            self.assertIn(str(marker_dir.resolve()), targets_with_marker)
            self.assertIn(str((root / "custom_home").resolve()), targets_with_marker)
            with self.assertRaises(ValueError):
                _mask_targets(root, export, scratch, {})
            self.assertIn("/run", targets)
            self.assertNotIn("/var/run", targets)

    def test_mask_targets_keeps_sensitive_homes_masked_and_preserves_interpreter_ro(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, export, scratch = root / "repo", root / "export", root / "scratch"
            repo.mkdir(); export.mkdir(); scratch.mkdir()
            with (
                mock.patch.object(sys, "prefix", "/home/runner/.venv"),
                mock.patch.object(sys, "base_prefix", "/root/.pyenv/versions/3.11"),
            ):
                targets = _mask_targets(repo, export, scratch, {})
                preserved = _preserve_ro_targets(targets)
            self.assertIn("/home/runner", targets)
            self.assertIn("/root", targets)
            self.assertIn("/run", targets)
            self.assertIn(str(repo.resolve()), targets)
            self.assertEqual(preserved, ["/home/runner/.venv", "/root/.pyenv/versions/3.11"])
            self.assertEqual(
                _preserve_ro_targets(targets, ["/usr", "/home/runner/.pyenv/versions/3.11", "/home/runner/.pyenv/versions/3.11/envs/app"]),
                ["/home/runner/.pyenv/versions/3.11"],
            )

    def test_preserve_ro_targets_resolves_symlinks_before_mask_containment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            masked = root / "runner"
            outside = root / "external" / "python"
            inside = masked / ".pyenv" / "versions" / "3.11"
            outside.mkdir(parents=True)
            inside.mkdir(parents=True)
            outside_link = masked / "external-python"
            outside_link.parent.mkdir(parents=True, exist_ok=True)
            outside_link.symlink_to(outside, target_is_directory=True)
            inside_link = masked / "python-current"
            inside_link.symlink_to(inside, target_is_directory=True)

            # A symlink located under the masked root must not preserve an
            # external target merely because its lexical path is under the root.
            self.assertEqual(_preserve_ro_targets([str(masked)], [str(outside_link)]), [])
            # A symlink whose canonical target is under the masked root keeps
            # only that canonical target, not the symlink alias.
            self.assertEqual(_preserve_ro_targets([str(masked)], [str(inside_link)]), [str(inside)])

    def test_preserve_ro_targets_rejects_sensitive_roots_but_keeps_strict_children(self) -> None:
        for sensitive_root in ("/home/runner", "/root"):
            with self.subTest(sensitive_root=sensitive_root):
                self.assertEqual(_preserve_ro_targets([sensitive_root], [sensitive_root]), [])
                self.assertEqual(
                    _preserve_ro_targets([sensitive_root], [sensitive_root + "/.venv"]),
                    [sensitive_root + "/.venv"],
                )

    def test_preserve_ro_targets_rejects_symlinks_resolving_to_sensitive_roots(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, sensitive_root in (("runner", "/home/runner"), ("root", "/root")):
                with self.subTest(sensitive_root=sensitive_root):
                    link = root / name
                    link.symlink_to(sensitive_root, target_is_directory=True)
                    self.assertEqual(_preserve_ro_targets([sensitive_root], [str(link)]), [])

    def test_wrapper_script_isolates_host_tmp_via_ms_move(self) -> None:
        from candidate_isolation import _WRAPPER_SCRIPT
        self.assertIn("MS_MOVE", _WRAPPER_SCRIPT)
        self.assertIn('mount(libc, os.fsencode(scratch), b"/tmp", None, MS_MOVE, None)', _WRAPPER_SCRIPT)
        self.assertIn('mount(libc, os.fsencode(path), os.fsencode(stage), None, MS_BIND, None)', _WRAPPER_SCRIPT)
        self.assertNotIn('mount(libc, os.fsencode(path), os.fsencode(stage), None, MS_BIND | MS_REC, None)', _WRAPPER_SCRIPT)
        self.assertIn('p != target and p.startswith(target.rstrip("/") + "/")', _WRAPPER_SCRIPT)

    def test_wrapper_script_sets_pdeathsig_before_and_after_priv_drop_with_liveness_guard(self) -> None:
        from candidate_isolation import _WRAPPER_SCRIPT
        setuid_idx = _WRAPPER_SCRIPT.index("os.setgid(gid); os.setuid(uid)")
        capset_idx = _WRAPPER_SCRIPT.index("libc.capset(ctypes.byref(header), data)")
        first_pdeath_idx = _WRAPPER_SCRIPT.index("libc.prctl(PR_SET_PDEATHSIG, signal.SIGKILL, 0, 0, 0)")
        post_pdeath_idx = _WRAPPER_SCRIPT.rindex("libc.prctl(PR_SET_PDEATHSIG, signal.SIGKILL, 0, 0, 0)")
        pdeath_get_idx = _WRAPPER_SCRIPT.index("libc.prctl(PR_GET_PDEATHSIG, ctypes.addressof(pdeathsig), 0, 0, 0)")
        ppid_guard_idx = _WRAPPER_SCRIPT.index("if os.getppid() != expected_ppid: fail()")
        pipe_guard_idx = _WRAPPER_SCRIPT.index("if select.select([0], [], [], 0)[0]: fail()")
        self.assertEqual(_WRAPPER_SCRIPT.count("PR_SET_PDEATHSIG, signal.SIGKILL"), 2)
        self.assertLess(first_pdeath_idx, setuid_idx)
        self.assertGreater(post_pdeath_idx, setuid_idx)
        self.assertGreater(post_pdeath_idx, capset_idx)
        self.assertGreater(pdeath_get_idx, post_pdeath_idx)
        self.assertGreater(ppid_guard_idx, post_pdeath_idx)
        self.assertGreater(pipe_guard_idx, post_pdeath_idx)
        self.assertIn("stdin=subprocess.DEVNULL", _WRAPPER_SCRIPT)
        self.assertIn("reap(2, \"ISOLATION_UNAVAILABLE\\n\")", _WRAPPER_SCRIPT)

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
            with subprocess.Popen([sys.executable, "-c", live_monitor], stdin=r_fd3, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as mon:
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

    def test_use_sudo_unix_socket_liveness_immune_to_use_pty_and_no_locals_probe(self) -> None:
        import inspect
        import json
        import select
        import socket
        import stat
        import time
        from unittest import mock
        import candidate_isolation as ci
        from candidate_isolation import _WRAPPER_SCRIPT, _build_isolation_command, _mask_targets, _preserve_ro_targets, _read_ns, export_readonly_source, run_isolated_candidate

        src = inspect.getsource(run_isolated_candidate)
        self.assertNotIn('"liveness_fds" in locals()', src)

        # 1. Exercise run_isolated_candidate() real code paths for both use_sudo=True and use_sudo=False
        with tempfile.TemporaryDirectory(dir="/tmp") as td:
            repo = Path(td) / "repo"
            repo.mkdir()
            sha = _init_repo(repo)
            observed: dict[str, object] = {}
            orig_run = subprocess.run

            def _fake_sudo_run(cmd, **kwargs):
                if cmd and cmd[0] == "git":
                    return orig_run(cmd, **kwargs)
                cfg_path = Path(cmd[cmd.index(_WRAPPER_SCRIPT) + 1])
                cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
                observed["sudo_cmd"] = cmd
                observed["sudo_kwargs"] = kwargs
                observed["sudo_cfg"] = cfg
                sock_path = cfg["parent_liveness_sock"]
                self.assertIsNotNone(sock_path)
                self.assertFalse(cfg["parent_liveness_stdin"])
                self.assertNotIn("stdin", kwargs)
                st = os.stat(sock_path)
                self.assertTrue(stat.S_ISSOCK(st.st_mode))
                self.assertEqual(stat.S_IMODE(st.st_mode), 0o600)
                cli = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                cli.connect(sock_path)
                self.assertEqual(select.select([cli], [], [], 0)[0], [])
                observed["sudo_cli"] = cli
                Path(cfg["ready_marker"]).write_text("READY\n", encoding="utf-8")
                return subprocess.CompletedProcess(cmd, 0, "SUDO_PATH_OK\n", "")

            with mock.patch.object(ci, "_can_passwordless_sudo", return_value=True),                  mock.patch.object(ci.os, "geteuid", return_value=1000),                  mock.patch.object(ci.subprocess, "run", side_effect=_fake_sudo_run):
                res_sudo = run_isolated_candidate(repo, sha, sha, ["true"], timeout_s=5.0)
            self.assertEqual(res_sudo.returncode, 0)
            self.assertEqual(res_sudo.stdout, "SUDO_PATH_OK\n")
            self.assertEqual(observed["sudo_cmd"][:2], ["sudo", "-n"])
            # After run_isolated_candidate returns, liveness_srv must be closed -> cli sees EOF/reset
            cli = observed["sudo_cli"]
            try:
                self.assertEqual(select.select([cli], [], [], 1.0)[0], [cli])
            finally:
                cli.close()

            def _fake_nosudo_run(cmd, **kwargs):
                if cmd and cmd[0] == "git":
                    return orig_run(cmd, **kwargs)
                cfg_path = Path(cmd[cmd.index(_WRAPPER_SCRIPT) + 1])
                cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
                observed["nosudo_cfg"] = cfg
                stdin_fd = kwargs.get("stdin")
                self.assertIsInstance(stdin_fd, int)
                self.assertTrue(cfg["parent_liveness_stdin"])
                self.assertIsNone(cfg["parent_liveness_sock"])
                self.assertTrue(stat.S_ISFIFO(os.fstat(stdin_fd).st_mode))
                self.assertEqual(select.select([stdin_fd], [], [], 0)[0], [])
                Path(cfg["ready_marker"]).write_text("READY\n", encoding="utf-8")
                return subprocess.CompletedProcess(cmd, 0, "NOSUDO_PATH_OK\n", "")

            with mock.patch.object(ci, "_can_passwordless_sudo", return_value=False),                  mock.patch.object(ci.os, "geteuid", return_value=1000),                  mock.patch.object(ci.subprocess, "run", side_effect=_fake_nosudo_run):
                res_nosudo = run_isolated_candidate(repo, sha, sha, ["true"], timeout_s=5.0)
            self.assertEqual(res_nosudo.returncode, 0)
            self.assertEqual(res_nosudo.stdout, "NOSUDO_PATH_OK\n")

            if sys.platform != "linux":
                return

            # 2. Live end-to-end execution of real _WRAPPER_SCRIPT for both stdin-pipe and AF_UNIX-socket paths
            live_stdin = run_isolated_candidate(repo, sha, sha, [sys.executable, "-c", "print('STDIN_LIVE_OK')"], timeout_s=15.0)
            if live_stdin.returncode == ISOLATION_UNAVAILABLE_EXIT_CODE and ISOLATION_UNAVAILABLE_TOKEN in live_stdin.stderr:
                self.skipTest("unprivileged user+mount+pid+net namespace unavailable on this host")
            self.assertEqual(live_stdin.returncode, 0, msg=live_stdin.stderr)
            self.assertIn("STDIN_LIVE_OK", live_stdin.stdout)

            def _prepare_wrapper_run(case_dir: Path, cmd: list[str]) -> tuple[list[str], Path, Path, socket.socket]:
                src_dir = case_dir / "src"
                scratch_dir = case_dir / "scratch"
                meta_dir = case_dir / "meta"
                src_dir.mkdir(); scratch_dir.mkdir(mode=0o755); meta_dir.mkdir(mode=0o700)
                export_readonly_source(repo, sha, src_dir)
                sock_path = meta_dir / "liveness.sock"
                srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                srv.bind(str(sock_path)); os.chmod(sock_path, 0o600); srv.listen(1)
                marker = meta_dir / "ready"
                cfg_path = meta_dir / "config.json"
                mask_targets = _mask_targets(repo, src_dir, scratch_dir, os.environ, marker_dir=meta_dir)
                env = ci.build_sanitized_env(os.environ, sha, sha, scratch_dir / "home", scratch_dir / "tmp")
                cfg = {
                    "parent_ns": {n: _read_ns(n) for n in ("net", "pid", "mnt", "ipc")},
                    "target_uid": os.getuid(), "target_gid": os.getgid(),
                    "parent_uid": os.getuid(), "parent_gid": os.getgid(),
                    "drop_privs": False, "timeout_s": 10.0,
                    "src_dir": str(src_dir), "scratch_dir": str(scratch_dir),
                    "work_dir": str(scratch_dir / "work"),
                    "mask_targets": mask_targets, "preserve_ro_targets": _preserve_ro_targets(mask_targets),
                    "env": env, "ready_marker": str(marker),
                    "parent_liveness_stdin": False, "parent_liveness_sock": str(sock_path),
                }
                cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
                wrapped = _build_isolation_command(cmd, config_path=cfg_path, timeout_s=10.0, use_sudo=False, is_root=False)
                return wrapped, marker, sock_path, srv

            # Case A: live parent socket + non-FIFO stdin (DEVNULL, simulating sudo Defaults use_pty) -> passes
            case_a = Path(tempfile.mkdtemp(prefix="iso_sock_a_", dir="/tmp"))
            try:
                wrapped_a, marker_a, sock_a, srv_a = _prepare_wrapper_run(case_a, [sys.executable, "-c", "print('WRAPPER_SOCK_OK')"])
                try:
                    proc_a = subprocess.run(wrapped_a, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False, timeout=15)
                finally:
                    srv_a.close()
                self.assertEqual(proc_a.returncode, 0, msg=proc_a.stderr)
                self.assertIn("WRAPPER_SOCK_OK", proc_a.stdout)
                self.assertFalse(sock_a.exists())
                self.assertTrue(ci._read_ready_marker(marker_a))
            finally:
                ci._cleanup_readonly_tree(case_a)

            # Case B: parent closes listening socket mid-run -> real _WRAPPER_SCRIPT reaps with exit 2
            case_b = Path(tempfile.mkdtemp(prefix="iso_sock_b_", dir="/tmp"))
            try:
                wrapped_b, marker_b, _sock_b, srv_b = _prepare_wrapper_run(case_b, [sys.executable, "-c", "import time; time.sleep(30)"])
                try:
                    with subprocess.Popen(wrapped_b, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as proc_b:
                        deadline = time.monotonic() + 10.0
                        while not ci._read_ready_marker(marker_b) and time.monotonic() < deadline:
                            time.sleep(0.05)
                        self.assertTrue(ci._read_ready_marker(marker_b))
                        srv_b.close()
                        _out_b, err_b = proc_b.communicate(timeout=10)
                        self.assertEqual(proc_b.returncode, ISOLATION_UNAVAILABLE_EXIT_CODE)
                        self.assertIn(ISOLATION_UNAVAILABLE_TOKEN, err_b)
                finally:
                    srv_b.close()
            finally:
                ci._cleanup_readonly_tree(case_b)

            # Case C: parent closes listening socket before _WRAPPER_SCRIPT connects -> fails closed exit 2
            case_c = Path(tempfile.mkdtemp(prefix="iso_sock_c_", dir="/tmp"))
            try:
                wrapped_c, marker_c, _sock_c, srv_c = _prepare_wrapper_run(case_c, [sys.executable, "-c", "print('SHOULD_NOT_RUN')"])
                srv_c.close()
                proc_c = subprocess.run(wrapped_c, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False, timeout=15)
                self.assertEqual(proc_c.returncode, ISOLATION_UNAVAILABLE_EXIT_CODE)
                self.assertIn(ISOLATION_UNAVAILABLE_TOKEN, proc_c.stderr)
                self.assertNotIn("SHOULD_NOT_RUN", proc_c.stdout)
                self.assertFalse(ci._read_ready_marker(marker_c))
            finally:
                ci._cleanup_readonly_tree(case_c)

    def test_tree_readonly_uses_other_traversal_and_preserves_execute(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "export"; (root / "nested").mkdir(parents=True)
            executable, data = root / "run.sh", root / "nested" / "data.txt"
            executable.write_text("#!/bin/sh\n", encoding="utf-8"); data.write_text("data\n", encoding="utf-8")
            os.chmod(executable, 0o755); os.chmod(data, 0o644)
            _set_tree_readonly(root)
            self.assertEqual(stat.S_IMODE(root.stat().st_mode), 0o555)
            self.assertEqual(stat.S_IMODE((root / "nested").stat().st_mode), 0o555)
            self.assertEqual(stat.S_IMODE(executable.stat().st_mode), 0o555)
            self.assertEqual(stat.S_IMODE(data.stat().st_mode), 0o444)

    def test_real_root_without_nobody_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"; repo.mkdir(); sha = _init_repo(repo)
            with mock.patch("candidate_isolation.os.geteuid", return_value=0), \
                 mock.patch("candidate_isolation.pwd.getpwnam", side_effect=KeyError("nobody")):
                result = run_isolated_candidate(repo, sha, sha, ["true"], runner=lambda *_a, **_k: self.fail("runner must not start"))
            self.assertEqual(result.returncode, ISOLATION_UNAVAILABLE_EXIT_CODE)
            self.assertIn(ISOLATION_UNAVAILABLE_TOKEN, result.stderr)

    def test_runner_config_uses_tmp_masks_and_filters_credentials(self) -> None:
        import json
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"; repo.mkdir(); sha = _init_repo(repo)
            observed: dict[str, object] = {}
            def runner(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
                config_path = Path(command[command.index("-c") + 2])
                cfg = json.loads(config_path.read_text(encoding="utf-8"))
                observed.update(cfg)
                temp_root = Path(cfg["scratch_dir"]).parent
                self.assertEqual(temp_root.parent, Path("/tmp"))
                self.assertEqual(stat.S_IMODE(temp_root.stat().st_mode), 0o755)
                self.assertTrue(Path(cfg["src_dir"]).is_dir())
                self.assertTrue(Path(cfg["repo_dir"]).is_dir() if cfg.get("repo_dir") else True)
                Path(cfg["ready_marker"]).write_text("READY\n", encoding="utf-8")
                return subprocess.CompletedProcess(args=command, returncode=1, stdout="candidate failed", stderr="")
            result = run_isolated_candidate(repo, sha, sha, ["true"],
                source_env={"GITHUB_TOKEN": "secret", "GH_TOKEN": "secret2", "PR_NUMBER": "9",
                            "RUNNER_TEMP": "/home/runner/_temp", "GITHUB_WORKSPACE": "/workspace/repo"},
                runner=runner)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "candidate failed")
            self.assertNotIn("GITHUB_TOKEN", observed["env"])
            self.assertNotIn("GH_TOKEN", observed["env"])
            self.assertIn("/home/runner", observed["mask_targets"])
            self.assertIn("/workspace/repo", observed["mask_targets"])
            self.assertIn(str(repo.resolve()), observed["mask_targets"])

    def test_missing_ready_marker_is_always_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"; repo.mkdir(); sha = _init_repo(repo)
            def runner(*_args: object, **_kwargs: object) -> subprocess.CompletedProcess[str]:
                return subprocess.CompletedProcess(args=[], returncode=1, stdout="", stderr="ordinary candidate error")
            result = run_isolated_candidate(repo, sha, sha, ["true"], runner=runner)
            self.assertEqual(result.returncode, ISOLATION_UNAVAILABLE_EXIT_CODE)
            self.assertIn(ISOLATION_UNAVAILABLE_TOKEN, result.stderr)

    def test_candidate_exec_runs_real_governance_script_end_to_end(self) -> None:
        import json
        import candidate

        repo = Path(__file__).resolve().parents[3]
        sha = _git(repo, "rev-parse", "HEAD")
        probe = run_isolated_candidate(repo, sha, sha, [sys.executable, "-c", "pass"], timeout_s=10)
        if probe.returncode == ISOLATION_UNAVAILABLE_EXIT_CODE:
            self.skipTest("host does not permit user/mount/pid/network namespaces")
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "candidate.json"
            members = [{"number": 345, "body": "candidate-body-for-env-test"}]
            env = {"GITHUB_TOKEN": "parent-token-must-not-leak", "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
                   "MERGE_GROUP_HEAD_REF": "refs/heads/release/2026-12-07",
                   "MERGE_GROUP_BASE_REF": "refs/heads/release/2026-12-07",
                   "MERGE_GROUP_BASE_SHA": sha, "MERGE_GROUP_HEAD_SHA": sha, "GITHUB_REF": "refs/heads/merge-group/pr-345"}
            command = f"{sys.executable} -c \"import os,subprocess,sys; assert 'GITHUB_TOKEN' not in os.environ and 'GH_TOKEN' not in os.environ; assert os.environ['PR_NUMBER']=='345' and os.environ['PR_BODY']=='candidate-body-for-env-test'; sys.exit(subprocess.run([sys.executable,'scripts/ci/check_test_reachability.py']).returncode)\""
            old_cwd = Path.cwd()
            try:
                os.chdir(repo)
                with mock.patch.dict(os.environ, env, clear=False), \
                     mock.patch.object(candidate, "_stable_queue_snapshot", return_value=[]), \
                     mock.patch.object(candidate, "_resolve_members", return_value=members), \
                     mock.patch.object(candidate, "_load_members", return_value=members), \
                     mock.patch.object(candidate, "_require_run_environment", return_value=None), \
                     mock.patch.object(candidate, "_tail_number_from_ref", return_value=345):
                    rc = candidate.main(["--output", str(output), "--exec", command])
            finally:
                os.chdir(old_cwd)
            self.assertEqual(rc, 0)
            document = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(document["candidate_sha"], sha)
            self.assertEqual(document["members"][0]["number"], 345)

    def test_real_namespace_isolation_on_capable_runner(self) -> None:
        from candidate_isolation import _can_passwordless_sudo

        is_root = os.geteuid() == 0
        can_sudo = _can_passwordless_sudo()
        in_github_linux_ci = os.environ.get("GITHUB_ACTIONS") == "true" and sys.platform == "linux"
        if not (is_root or can_sudo):
            if in_github_linux_ci:
                self.fail("GitHub Actions Linux runner MUST execute real namespace isolation tests without skipping")
            self.skipTest("Runner lacks root or passwordless sudo for mount+pid+net namespace isolation")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            repo.mkdir()
            base_sha = _init_repo(repo)
            parent_pid = os.getpid()
            parent_uid = os.getuid()
            repo_str = str(repo.resolve())

            probe_lines = [
                "import ctypes, errno, os, shutil, socket, subprocess, sys",
                "assert os.getcwd().endswith('/work')",
                "assert os.environ.get('HOME', '').endswith('/scratch/home')",
                "assert os.environ.get('TMPDIR', '').endswith('/scratch/tmp')",
                "libc = ctypes.CDLL(None, use_errno=True)",
                "assert libc.prctl(39, 0, 0, 0, 0) == 1, 'PR_GET_NO_NEW_PRIVS must be 1'",
                "assert os.getuid() != 0 and os.geteuid() != 0 and os.getgid() != 0 and os.getegid() != 0",
                "assert os.readlink('/proc/self') == str(os.getpid())",
                "try:\n    open('/proc/1/environ', 'rb').close(); raise AssertionError('PID 1 environ readable')\nexcept PermissionError:\n    pass",
                "assert os.path.ismount('/tmp') and os.path.ismount('/var/tmp') and os.path.ismount('/dev/shm')",
                "assert int(next(line.split()[1] for line in open('/proc/self/status') if line.startswith('CapEff:')), 16) == 0",
                "assert 'GITHUB_TOKEN' not in os.environ and 'GH_TOKEN' not in os.environ",
                "assert os.environ.get('PR_NUMBER') == '2810'",
                f"assert not os.path.exists('/proc/{parent_pid}/environ') or os.getpid() == {parent_pid}",
                # Mount masking must hide only sensitive host paths, not normal runtime paths.
                f"repo_path = os.path.realpath({repo_str!r})",
                f"mask_candidates = {[repo_str, '/home/runner', '/root', '/run', '/var/run', *[os.environ[k] for k in ('RUNNER_TEMP', 'GITHUB_WORKSPACE') if os.environ.get(k)]]!r}",
                "mask_candidates = [os.path.realpath(p) for p in mask_candidates]",
                "mountpoints = [line.split()[4].replace(chr(92) + '040', ' ') for line in open('/proc/self/mountinfo')]",
                "assert any(p != '/tmp' and os.path.commonpath((p, repo_path)) == p and p in mountpoints for p in mask_candidates), 'original repo path or an ancestor must be a mountpoint'",
                "assert os.path.ismount('/root')",
                "assert os.path.ismount('/tmp')",
                f"assert not os.path.exists({repo_str!r})",
                "assert os.path.exists('/var') and os.path.exists('/etc/hosts')",
                "assert os.path.isdir('/home')",
                "assert os.listdir(os.environ['TMPDIR']) == []",
                "open('/tmp/sandbox_ephemeral_probe', 'w').write('x')",
                "if shutil.which('sudo'):",
                "    r = subprocess.run(['sudo', '-n', 'true'], capture_output=True, check=False)",
                "    assert r.returncode != 0, 'sudo -n must fail under PR_SET_NO_NEW_PRIVS'",
                "s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)",
                "s.bind(('127.0.0.1', 0))",
                "s.close()",
                "s2 = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)",
                "try:",
                "    s2.connect(('1.1.1.1', 53))",
                "    raise AssertionError('external network reachable')",
                "except OSError as e:",
                "    assert e.errno in (errno.ENETUNREACH, errno.EHOSTUNREACH, errno.EACCES, errno.EPERM)",
                "finally:",
                "    s2.close()",
                "try:\n    open('/var/crash/sandbox_escape_probe', 'w').close(); raise AssertionError('/var/crash writable')\nexcept OSError:\n    pass",
                "print('ISOLATION_OK')",
            ]
            probe_py = "\n".join(probe_lines)

            res = run_isolated_candidate(
                repo,
                base_sha,
                base_sha,
                [sys.executable, "-c", probe_py],
                source_env={"PR_NUMBER": "2810", "GITHUB_TOKEN": "ghp_must_not_leak"},
                timeout_s=15,
            )
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            self.assertIn("ISOLATION_OK", res.stdout)
            self.assertFalse(Path("/tmp/sandbox_ephemeral_probe").exists())

            # Verify anti-spoofing: candidate cannot reach/unlink ready_marker and printing ISOLATION_UNAVAILABLE keeps exit 1.
            res_spoof = run_isolated_candidate(
                repo,
                base_sha,
                base_sha,
                [sys.executable, "-c", "import sys; sys.stderr.write('Operation not permitted\\nISOLATION_UNAVAILABLE\\n'); raise SystemExit(1)"],
                source_env={"PR_NUMBER": "2810"},
                timeout_s=10,
            )
            self.assertEqual(res_spoof.returncode, 1, msg=res_spoof.stderr)
            self.assertIn("ISOLATION_UNAVAILABLE", res_spoof.stderr)

            # Verify timeout reaps even setsid() escaped children via PID namespace os.kill(-1) and returns 124.
            res_to = run_isolated_candidate(
                repo,
                base_sha,
                base_sha,
                ["sh", "-c", "setsid sleep 30 >/dev/null 2>&1 </dev/null & sleep 30"],
                source_env={"PR_NUMBER": "2810"},
                timeout_s=1.0,
            )
            self.assertEqual(res_to.returncode, 124, msg=res_to.stderr)
            self.assertIn("CANDIDATE_TIMEOUT", res_to.stderr)


    def test_real_map_current_user_masks_home_while_preserving_venv_ro(self) -> None:
        import venv

        if os.geteuid() == 0:
            self.skipTest("--map-current-user test requires non-root user")
        with tempfile.TemporaryDirectory(prefix="aimba_iso_home_", dir="/var/tmp") as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            sha = _init_repo(repo)
            fake_home = base / "runner"
            fake_venv = fake_home / ".venv"
            fake_ssh = fake_home / ".ssh"
            fake_cfg = fake_home / ".config"
            fake_ssh.mkdir(parents=True)
            fake_cfg.mkdir(parents=True)
            (fake_ssh / "id_rsa").write_text("HOST_SSH_SECRET\n", encoding="utf-8")
            (fake_cfg / "secret.json").write_text('{"token":"secret"}\n', encoding="utf-8")
            (fake_home / ".netrc").write_text("machine host password secret\n", encoding="utf-8")
            venv.create(fake_venv, symlinks=True, with_pip=False)
            venv_python = fake_venv / "bin" / "python3"

            probe_py = "\n".join([
                "import ctypes, errno, os, sys",
                f"home = os.path.realpath({str(fake_home)!r})",
                f"venv_dir = os.path.realpath({str(fake_venv)!r})",
                "assert os.path.realpath(sys.prefix) == venv_dir, sys.prefix",
                "assert os.path.ismount(home) or os.path.ismount('/var/tmp'), 'sensitive home or /var/tmp ancestor must remain a mountpoint'",
                "assert os.path.ismount(venv_dir), 'interpreter prefix must be bind-mounted'",
                "assert os.listdir(home) == ['.venv'], os.listdir(home)",
                "assert not os.path.exists(os.path.join(home, '.ssh'))",
                "assert not os.path.exists(os.path.join(home, '.config'))",
                "assert not os.path.exists(os.path.join(home, '.netrc'))",
                "for path in (os.path.join(venv_dir, 'pwn'), os.path.join(home, 'pwn')):",
                "    try:",
                "        open(path, 'w').close()",
                "        raise AssertionError(f'must be read-only: {path}')",
                "    except OSError as exc:",
                "        assert exc.errno in (errno.EROFS, errno.EACCES, errno.EPERM), exc",
                "libc = ctypes.CDLL(None, use_errno=True)",
                "assert libc.prctl(39, 0, 0, 0, 0) == 1",
                "status = dict(line.split(':', 1) for line in open('/proc/self/status') if ':' in line)",
                "assert int(status['CapEff'].strip(), 16) == 0",
                "assert int(status['CapAmb'].strip(), 16) == 0",
                "print('VENV_HOME_MASK_OK')",
            ])
            with (
                mock.patch("candidate_isolation._can_passwordless_sudo", return_value=False),
                mock.patch.object(sys, "prefix", str(fake_venv)),
            ):
                res = run_isolated_candidate(
                    repo,
                    sha,
                    sha,
                    [str(venv_python), "-c", probe_py],
                    source_env={"GITHUB_WORKSPACE": str(fake_home)},
                    timeout_s=15,
                )
            if res.returncode == ISOLATION_UNAVAILABLE_EXIT_CODE:
                self.skipTest("host does not permit unprivileged user/mount/pid/network namespaces")
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            self.assertIn("VENV_HOME_MASK_OK", res.stdout)

if __name__ == "__main__":
    unittest.main()
