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
    def test_sudo_command_builder_uses_pid_mount_proc_net_and_timeout(self) -> None:
        from candidate_isolation import _build_isolation_command

        cmd = _build_isolation_command(
            command=["python3", "-c", "print(1)"],
            config_path=Path("/tmp/cfg.json"),
            timeout_s=30,
            use_sudo=True,
            is_root=False,
        )
        self.assertEqual(cmd[:2], ["sudo", "-n"])
        self.assertIn("unshare", cmd)
        for flag in ("--pid", "--fork", "--mount-proc", "--net"):
            self.assertIn(flag, cmd)
        self.assertNotIn("--map-root-user", cmd)

    def test_real_namespace_isolation_on_capable_runner(self) -> None:
        from candidate_isolation import _can_passwordless_sudo

        can_sudo = _can_passwordless_sudo()
        can_userns = False
        if not can_sudo:
            probe = subprocess.run(
                ["unshare", "--user", "--map-current-user", "--pid", "--fork", "--mount-proc", "--net", "--", "true"],
                capture_output=True,
                check=False,
            )
            can_userns = probe.returncode == 0
        if not (can_sudo or can_userns):
            self.skipTest("Runner lacks both passwordless sudo and unprivileged userns")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            repo.mkdir()
            base_sha = _init_repo(repo)
            parent_pid = os.getpid()
            parent_uid = os.getuid()
            probe_py = (
                "import os, socket, sys; "
                "assert os.getuid() != 0; "
                f"assert os.getuid() == {parent_uid}; "
                "assert 'GITHUB_TOKEN' not in os.environ; "
                "assert os.environ.get('PR_NUMBER') == '2810'; "
                f"assert not os.path.exists('/proc/{parent_pid}/environ') or os.getpid() == {parent_pid}; "
                "s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); "
                "s.bind(('127.0.0.1', 0)); s.close(); "
                "print('ISOLATION_OK')"
            )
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

            # Verify timeout kills entire process group and returns 124
            res_to = run_isolated_candidate(
                repo,
                base_sha,
                base_sha,
                ["sh", "-c", "sleep 30 & wait"],
                source_env={"PR_NUMBER": "2810"},
                timeout_s=1.0,
            )
            self.assertEqual(res_to.returncode, 124, msg=res_to.stderr)
            self.assertIn("CANDIDATE_TIMEOUT", res_to.stderr)

    def test_wrapper_fails_closed_on_unlink_and_loopback_errors(self) -> None:
        from candidate_isolation import _WRAPPER_SCRIPT

        self.assertIn("os.unlink(cfg_path)", _WRAPPER_SCRIPT)
        self.assertIn("if not (flags & IFF_UP):\n            _fail()", _WRAPPER_SCRIPT)
        self.assertNotIn("os.unlink(cfg_path)\n    except OSError:\n        pass", _WRAPPER_SCRIPT)

    def test_terminate_process_group_kills_sigterm_ignoring_descendant(self) -> None:
        import time
        from candidate_isolation import _WRAPPER_SCRIPT

        ns: dict[str, object] = {}
        exec(compile(_WRAPPER_SCRIPT, "<wrapper>", "exec"), ns)
        terminate_pg = ns["_terminate_process_group"]

        # Leader exits on SIGTERM; descendant ignores SIGTERM and sleeps.
        script = (
            "import os, signal, subprocess, sys, time; "
            "child = subprocess.Popen("
            "[sys.executable, '-c', 'import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)']); "
            "print(child.pid, flush=True); "
            "time.sleep(60)"
        )
        proc = subprocess.Popen(
            [sys.executable, "-c", script],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        assert proc.stdout is not None
        descendant_pid = int(proc.stdout.readline().strip())
        try:
            terminate_pg(proc, grace_s=0.3)
            deadline = time.monotonic() + 2.0
            alive = True
            while time.monotonic() < deadline:
                try:
                    os.kill(descendant_pid, 0)
                    time.sleep(0.05)
                except ProcessLookupError:
                    alive = False
                    break
            self.assertFalse(alive, f"descendant {descendant_pid} survived process-group termination")
        finally:
            try:
                os.killpg(proc.pid, 9)
            except ProcessLookupError:
                pass
            proc.wait()
            if proc.stdout is not None:
                proc.stdout.close()
            if proc.stderr is not None:
                proc.stderr.close()


if __name__ == "__main__":
    unittest.main()
