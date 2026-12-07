from __future__ import annotations

import errno
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping, Sequence

ISOLATION_UNAVAILABLE_EXIT_CODE = 2
ISOLATION_UNAVAILABLE_TOKEN = "ISOLATION_UNAVAILABLE"
DEFAULT_CANDIDATE_TIMEOUT_S = 300

PR_READONLY_ENV_KEYS: tuple[str, ...] = (
    "PR_NUMBER",
    "PR_BODY",
    "PR_BASE_REF",
    "PR_HEAD_REF",
    "PR_BASE_SHA",
    "PR_HEAD_SHA",
    "PR_AUTHOR",
    "PR_TITLE",
    "PR_LABELS",
)

FORBIDDEN_ENV_KEYS: frozenset[str] = frozenset(
    {
        "GITHUB_TOKEN",
        "GH_TOKEN",
        "CARGO_TARGET_DIR",
        "GITHUB_ENV",
        "GITHUB_PATH",
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_COMMON_DIR",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        "GIT_CONFIG_GLOBAL",
        "GIT_CONFIG_SYSTEM",
    }
)

_WRAPPER_SCRIPT = r"""
import errno
import fcntl
import json
import os
import signal
import socket
import struct
import subprocess
import sys
import time

def _fail() -> None:
    sys.stderr.write("ISOLATION_UNAVAILABLE\n")
    sys.stderr.flush()
    raise SystemExit(2)

def _bring_up_loopback() -> None:
    SIOCGIFFLAGS = 0x8913
    SIOCSIFFLAGS = 0x8914
    IFF_UP = 0x1
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        ifreq = struct.pack("16sH14s", b"lo", 0, b"")
        res = fcntl.ioctl(sock.fileno(), SIOCGIFFLAGS, ifreq)
        flags = struct.unpack("16sH14s", res)[1]
        if not (flags & IFF_UP):
            req = struct.pack("16sH14s", b"lo", flags | IFF_UP, b"")
            fcntl.ioctl(sock.fileno(), SIOCSIFFLAGS, req)
            res_after = fcntl.ioctl(sock.fileno(), SIOCGIFFLAGS, ifreq)
            flags = struct.unpack("16sH14s", res_after)[1]
        if not (flags & IFF_UP):
            _fail()
    except OSError:
        _fail()
    finally:
        sock.close()

def _terminate_process_group(proc: subprocess.Popen, grace_s: float = 5.0) -> None:
    pgid = proc.pid
    try:
        os.killpg(pgid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    deadline = time.monotonic() + grace_s
    while time.monotonic() < deadline:
        proc.poll()
        try:
            os.killpg(pgid, 0)
        except ProcessLookupError:
            break
        time.sleep(0.05)
    try:
        os.killpg(pgid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass
    while True:
        try:
            pid, _ = os.waitpid(-1, os.WNOHANG)
            if pid == 0:
                break
        except ChildProcessError:
            break

def main() -> None:
    if len(sys.argv) < 3:
        _fail()
    cfg_path = sys.argv[1]
    cmd = sys.argv[2:]
    try:
        with open(cfg_path, "r", encoding="utf-8") as fh:
            cfg = json.load(fh)
    except (OSError, ValueError):
        _fail()
    try:
        os.unlink(cfg_path)
    except OSError:
        _fail()

    parent_net_ns = cfg.get("parent_net_ns", "")
    parent_pid_ns = cfg.get("parent_pid_ns", "")
    target_uid = int(cfg.get("target_uid", -1))
    target_gid = int(cfg.get("target_gid", -1))
    drop_privs = bool(cfg.get("drop_privs", False))
    timeout_s = float(cfg.get("timeout_s", 300))
    cwd = cfg.get("cwd", "/")
    env = cfg.get("env", {})

    if not cmd or not isinstance(cmd, list):
        _fail()

    # Initialize loopback while privileged (if applicable) so local tests work without external network.
    _bring_up_loopback()

    # Irreversibly drop privileges back to the original non-root user before verification & execution.
    if drop_privs:
        if target_uid <= 0 or target_gid <= 0:
            _fail()
        try:
            os.setgroups([])
            os.setgid(target_gid)
            os.setuid(target_uid)
        except OSError:
            _fail()

    # Four hard isolation assertions after privilege drop.
    if os.getpid() != 1:
        _fail()
    if drop_privs and (os.getuid() == 0 or os.geteuid() == 0):
        _fail()
    try:
        current_net_ns = os.readlink("/proc/self/ns/net")
        current_pid_ns = os.readlink("/proc/self/ns/pid")
    except OSError:
        _fail()
    if not parent_net_ns or not current_net_ns or current_net_ns == parent_net_ns:
        _fail()
    if not parent_pid_ns or not current_pid_ns or current_pid_ns == parent_pid_ns:
        _fail()

    # Verify external network is unreachable.
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.settimeout(0.5)
        try:
            sock.connect(("1.1.1.1", 53))
            _fail()
        except OSError as exc:
            if exc.errno not in (errno.ENETUNREACH, errno.EHOSTUNREACH, errno.EACCES, errno.EPERM):
                _fail()
    finally:
        sock.close()

    # Run candidate in its own session (PID 2+) so timeout kills entire process group cleanly.
    proc = subprocess.Popen(cmd, cwd=cwd, env=env, start_new_session=True)
    try:
        rc = proc.wait(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        _terminate_process_group(proc, grace_s=5.0)
        sys.stderr.write(f"CANDIDATE_TIMEOUT: exceeded {timeout_s}s\n")
        sys.stderr.flush()
        raise SystemExit(124)
    raise SystemExit(rc)

if __name__ == "__main__":
    main()
""".strip()


@dataclass(frozen=True)
class CandidateResult:
    returncode: int
    stdout: str
    stderr: str


def _clean_host_git_env(source_env: Mapping[str, str] | None = None) -> dict[str, str]:
    base = dict(os.environ if source_env is None else source_env)
    for key in list(base.keys()):
        if key in FORBIDDEN_ENV_KEYS or key.startswith("GIT_"):
            del base[key]
    return base


def build_sanitized_env(
    source_env: Mapping[str, str],
    base_sha: str,
    head_sha: str,
    home_dir: Path,
    tmp_dir: Path,
) -> dict[str, str]:
    env: dict[str, str] = {
        "BASE_SHA": base_sha,
        "HEAD_SHA": head_sha,
        "PATH": source_env.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
        "HOME": str(home_dir),
        "TMPDIR": str(tmp_dir),
    }
    for key in PR_READONLY_ENV_KEYS:
        if key in source_env:
            env[key] = source_env[key]
    for key in env:
        if key in FORBIDDEN_ENV_KEYS or key.startswith("GIT_"):
            raise RuntimeError(f"Forbidden environment variable leaked: {key}")
    return env


def _safe_extract_tar(tar_bytes: bytes, dest_dir: Path) -> None:
    dest_resolved = dest_dir.resolve()
    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:*") as tf:
        for member in tf.getmembers():
            member_path = (dest_resolved / member.name).resolve()
            if member_path != dest_resolved and dest_resolved not in member_path.parents:
                raise ValueError(f"Unsafe tar member path: {member.name}")
            if member.issym() or member.islnk():
                link_target = (member_path.parent / member.linkname).resolve()
                if link_target != dest_resolved and dest_resolved not in link_target.parents:
                    raise ValueError(f"Unsafe tar link target: {member.name} -> {member.linkname}")
        if sys.version_info >= (3, 12):
            tf.extractall(path=dest_resolved, filter="data")
        else:
            tf.extractall(path=dest_resolved)


def _set_tree_readonly(root: Path) -> None:
    for dirpath, dirnames, filenames in os.walk(root, topdown=False):
        dp = Path(dirpath)
        for fname in filenames:
            fpath = dp / fname
            if fpath.is_symlink():
                continue
            mode = fpath.stat().st_mode
            os.chmod(fpath, stat.S_IMODE(mode) & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
        for dname in dirnames:
            sub = dp / dname
            if not sub.is_symlink():
                os.chmod(sub, stat.S_IRUSR | stat.S_IXUSR | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)
    os.chmod(root, stat.S_IRUSR | stat.S_IXUSR | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)


def _cleanup_readonly_tree(root: Path) -> None:
    if not root.exists():
        return
    for dirpath, dirnames, filenames in os.walk(root, topdown=True):
        dp = Path(dirpath)
        try:
            os.chmod(dp, stat.S_IRWXU)
        except OSError:
            pass
        for fname in filenames:
            fpath = dp / fname
            if not fpath.is_symlink():
                try:
                    os.chmod(fpath, stat.S_IRUSR | stat.S_IWUSR)
                except OSError:
                    pass
    shutil.rmtree(root, ignore_errors=True)


def export_readonly_source(repo_dir: Path, head_sha: str, dest_dir: Path) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    git_env = _clean_host_git_env()
    proc = subprocess.run(
        ["git", "-C", str(repo_dir), "-c", "core.hooksPath=/dev/null", "archive", "--format=tar", head_sha],
        env=git_env,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git archive failed: {proc.stderr.decode('utf-8', errors='replace')}")
    _safe_extract_tar(proc.stdout, dest_dir)
    git_marker = dest_dir / ".git"
    if git_marker.exists() or git_marker.is_symlink():
        raise RuntimeError("Exported source tree unexpectedly contains .git")
    _set_tree_readonly(dest_dir)
    return dest_dir


def _read_ns(name: str) -> str:
    try:
        return os.readlink(f"/proc/self/ns/{name}")
    except OSError:
        return ""


def _read_current_net_ns() -> str:
    return _read_ns("net")


def _can_passwordless_sudo() -> bool:
    if shutil.which("sudo") is None:
        return False
    try:
        r = subprocess.run(["sudo", "-n", "true"], capture_output=True, check=False, timeout=5)
        return r.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _is_isolation_error(returncode: int, stderr: str, stdout: str) -> bool:
    combined = f"{stdout}\n{stderr}"
    if ISOLATION_UNAVAILABLE_TOKEN in combined:
        return True
    if returncode != 0:
        lower = combined.lower()
        markers = (
            "operation not permitted",
            "function not implemented",
            "eperm",
            "enosys",
            "unshare failed",
            "cannot change network namespace",
            "write failed /proc/self/uid_map",
            "a password is required",
        )
        if any(m in lower for m in markers):
            return True
    return False


def _build_isolation_command(
    command: Sequence[str],
    *,
    config_path: Path,
    timeout_s: float,
    use_sudo: bool,
    is_root: bool,
) -> list[str]:
    outer_timeout = max(int(timeout_s) + 15, 20)
    timeout_prefix = (
        ["timeout", "--signal=TERM", "--kill-after=5", str(outer_timeout)]
        if shutil.which("timeout")
        else []
    )
    wrapper_tail = [sys.executable, "-c", _WRAPPER_SCRIPT, str(config_path), *command]
    if is_root:
        return [*timeout_prefix, "unshare", "--pid", "--fork", "--mount-proc", "--net", "--", *wrapper_tail]
    if use_sudo:
        return ["sudo", "-n", *timeout_prefix, "unshare", "--pid", "--fork", "--mount-proc", "--net", "--", *wrapper_tail]
    return [
        *timeout_prefix,
        "unshare",
        "--user",
        "--map-current-user",
        "--pid",
        "--fork",
        "--mount-proc",
        "--net",
        "--",
        *wrapper_tail,
    ]


def run_isolated_candidate(
    repo_dir: Path,
    base_sha: str,
    head_sha: str,
    command: Sequence[str],
    source_env: Mapping[str, str] | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] | None = None,
    timeout_s: float = DEFAULT_CANDIDATE_TIMEOUT_S,
) -> CandidateResult:
    if not command:
        raise ValueError("command must not be empty")
    env_source = os.environ if source_env is None else source_env
    exec_runner = subprocess.run if runner is None else runner
    temp_root = Path(tempfile.mkdtemp(prefix="candidate_iso_"))
    try:
        os.chmod(temp_root, 0o700)
        src_dir = temp_root / "src"
        home_dir = temp_root / "home"
        tmp_dir = temp_root / "tmp"
        home_dir.mkdir(parents=True, exist_ok=True)
        tmp_dir.mkdir(parents=True, exist_ok=True)
        export_readonly_source(Path(repo_dir), head_sha, src_dir)
        sanitized_env = build_sanitized_env(env_source, base_sha, head_sha, home_dir, tmp_dir)

        orig_uid = os.getuid()
        orig_gid = os.getgid()
        is_root = os.geteuid() == 0
        use_sudo = (not is_root) and (runner is None) and _can_passwordless_sudo()
        drop_privs = use_sudo and orig_uid > 0 and orig_gid > 0

        cfg_path = temp_root / "iso_cfg.json"
        cfg_data = {
            "parent_net_ns": _read_ns("net"),
            "parent_pid_ns": _read_ns("pid"),
            "target_uid": orig_uid,
            "target_gid": orig_gid,
            "drop_privs": drop_privs,
            "timeout_s": float(timeout_s),
            "cwd": str(src_dir),
            "command": list(command),
            "env": sanitized_env,
        }
        fd = os.open(str(cfg_path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(cfg_data, fh)

        wrapped_cmd = _build_isolation_command(
            command=command,
            config_path=cfg_path,
            timeout_s=timeout_s,
            use_sudo=use_sudo,
            is_root=is_root,
        )
        try:
            proc = exec_runner(wrapped_cmd, cwd=str(src_dir), env=sanitized_env, capture_output=True, text=True, check=False)
        except OSError as exc:
            if exc.errno in (errno.EPERM, errno.ENOSYS, errno.ENOENT):
                return CandidateResult(returncode=ISOLATION_UNAVAILABLE_EXIT_CODE, stdout="", stderr=f"{ISOLATION_UNAVAILABLE_TOKEN}\n")
            raise
        if _is_isolation_error(proc.returncode, proc.stderr, proc.stdout):
            return CandidateResult(returncode=ISOLATION_UNAVAILABLE_EXIT_CODE, stdout="", stderr=f"{ISOLATION_UNAVAILABLE_TOKEN}\n")
        return CandidateResult(returncode=proc.returncode, stdout=proc.stdout, stderr=proc.stderr)
    finally:
        _cleanup_readonly_tree(temp_root)
