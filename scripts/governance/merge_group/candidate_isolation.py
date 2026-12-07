from __future__ import annotations

import errno
import io
import json
import os
import pwd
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
import ctypes
import errno
import fcntl
import json
import os
import platform
import signal
import socket
import struct
import subprocess
import sys
import time

MS_RDONLY = 1
MS_NOSUID = 2
MS_NODEV = 4
MS_NOEXEC = 8
MS_REMOUNT = 32
MS_BIND = 4096
MS_REC = 1 << 14
MS_PRIVATE = 1 << 18
MNT_DETACH = 2
PR_SET_NO_NEW_PRIVS = 38
PR_GET_NO_NEW_PRIVS = 39

def _fail() -> None:
    sys.stderr.write("ISOLATION_UNAVAILABLE\n")
    sys.stderr.flush()
    os._exit(2)

def _pivot_root_syscall_nr() -> int:
    arch = platform.machine().lower()
    if arch in ("x86_64", "amd64"):
        return 155
    if arch in ("aarch64", "arm64"):
        return 41
    _fail()
    return -1

def _load_libc() -> ctypes.CDLL:
    libc = ctypes.CDLL(None, use_errno=True)
    libc.mount.argtypes = [
        ctypes.c_char_p,
        ctypes.c_char_p,
        ctypes.c_char_p,
        ctypes.c_ulong,
        ctypes.c_char_p,
    ]
    libc.mount.restype = ctypes.c_int
    libc.umount2.argtypes = [ctypes.c_char_p, ctypes.c_int]
    libc.umount2.restype = ctypes.c_int
    libc.syscall.argtypes = [ctypes.c_long, ctypes.c_char_p, ctypes.c_char_p]
    libc.syscall.restype = ctypes.c_long
    libc.prctl.argtypes = [
        ctypes.c_int,
        ctypes.c_ulong,
        ctypes.c_ulong,
        ctypes.c_ulong,
        ctypes.c_ulong,
    ]
    libc.prctl.restype = ctypes.c_int
    return libc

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
    except OSError:
        pass
    finally:
        sock.close()

def _bind_ro(libc: ctypes.CDLL, src: str, dst: str) -> None:
    if os.path.islink(src):
        os.symlink(os.readlink(src), dst)
        return
    if os.path.isdir(src):
        os.makedirs(dst, mode=0o755, exist_ok=True)
    else:
        os.makedirs(os.path.dirname(dst), mode=0o755, exist_ok=True)
        fd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o444)
        os.close(fd)
    if libc.mount(src.encode("utf-8"), dst.encode("utf-8"), None, MS_BIND, None) != 0:
        _fail()
    if libc.mount(None, dst.encode("utf-8"), None, MS_BIND | MS_REMOUNT | MS_RDONLY | MS_NOSUID | MS_NODEV, None) != 0:
        _fail()

def _setup_pivot_rootfs(
    libc: ctypes.CDLL,
    new_root: str,
    src_dir: str,
    target_uid: int,
    target_gid: int,
) -> None:
    # Make mount propagation private so nothing ever propagates to host.
    if libc.mount(None, b"/", None, MS_REC | MS_PRIVATE, None) != 0:
        _fail()

    # Fresh minimal rootfs tmpfs.
    os.makedirs(new_root, mode=0o755, exist_ok=True)
    if libc.mount(b"tmpfs", new_root.encode("utf-8"), b"tmpfs", MS_NOSUID | MS_NODEV, b"size=64m,mode=0755") != 0:
        _fail()

    # Bind-mount read-only system runtime trees at identical paths.
    for entry in ("usr", "opt", "bin", "sbin", "lib", "lib64"):
        host_p = f"/{entry}"
        if os.path.lexists(host_p):
            _bind_ro(libc, host_p, os.path.join(new_root, entry))

    # Minimal read-only /etc containing only runtime resolution/cert files (no shadow/sudoers/ssh).
    etc_dir = os.path.join(new_root, "etc")
    os.makedirs(etc_dir, mode=0o755, exist_ok=True)
    for etc_entry in (
        "ld.so.cache",
        "ld.so.conf",
        "ld.so.conf.d",
        "alternatives",
        "ssl",
        "ca-certificates",
        "nsswitch.conf",
        "passwd",
        "group",
        "localtime",
        "timezone",
    ):
        host_e = f"/etc/{etc_entry}"
        if os.path.lexists(host_e):
            _bind_ro(libc, host_e, os.path.join(etc_dir, etc_entry))

    # Minimal /dev with standard virtual devices only.
    dev_dir = os.path.join(new_root, "dev")
    os.makedirs(dev_dir, mode=0o755, exist_ok=True)
    for dev_name in ("null", "zero", "full", "random", "urandom"):
        host_d = f"/dev/{dev_name}"
        if os.path.exists(host_d):
            dst_d = os.path.join(dev_dir, dev_name)
            fd = os.open(dst_d, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o666)
            os.close(fd)
            if libc.mount(host_d.encode("utf-8"), dst_d.encode("utf-8"), None, MS_BIND, None) != 0:
                _fail()
    for link_name, target in (
        ("fd", "/proc/self/fd"),
        ("stdin", "/proc/self/fd/0"),
        ("stdout", "/proc/self/fd/1"),
        ("stderr", "/proc/self/fd/2"),
    ):
        os.symlink(target, os.path.join(dev_dir, link_name))

    # Private /proc for this PID namespace.
    proc_dir = os.path.join(new_root, "proc")
    os.makedirs(proc_dir, mode=0o555, exist_ok=True)
    if libc.mount(b"proc", proc_dir.encode("utf-8"), b"proc", MS_NOSUID | MS_NODEV | MS_NOEXEC, None) != 0:
        _fail()

    # Read-only candidate source tree at /work.
    work_dir = os.path.join(new_root, "work")
    _bind_ro(libc, src_dir, work_dir)

    # Ephemeral private in-memory /home/sandbox and /tmp owned by target_uid:target_gid.
    sandbox_home = os.path.join(new_root, "home", "sandbox")
    os.makedirs(sandbox_home, mode=0o700, exist_ok=True)
    home_opts = f"size=128m,mode=0700,uid={target_uid},gid={target_gid}".encode("utf-8")
    if libc.mount(b"tmpfs", sandbox_home.encode("utf-8"), b"tmpfs", MS_NOSUID | MS_NODEV, home_opts) != 0:
        _fail()

    sandbox_tmp = os.path.join(new_root, "tmp")
    os.makedirs(sandbox_tmp, mode=0o700, exist_ok=True)
    tmp_opts = f"size=256m,mode=0700,uid={target_uid},gid={target_gid}".encode("utf-8")
    if libc.mount(b"tmpfs", sandbox_tmp.encode("utf-8"), b"tmpfs", MS_NOSUID | MS_NODEV, tmp_opts) != 0:
        _fail()

    # Pivot root and detach/remove old host root completely.
    old_root = os.path.join(new_root, ".old_root")
    os.makedirs(old_root, mode=0o700, exist_ok=True)
    os.chdir(new_root)
    nr = _pivot_root_syscall_nr()
    if libc.syscall(nr, new_root.encode("utf-8"), old_root.encode("utf-8")) != 0:
        _fail()
    os.chdir("/work")
    if libc.umount2(b"/.old_root", MNT_DETACH) != 0:
        _fail()
    try:
        os.rmdir("/.old_root")
    except OSError:
        _fail()

def _reap_namespace_and_exit(exit_code: int, message: str | None = None) -> None:
    try:
        os.kill(-1, signal.SIGTERM)
    except OSError:
        pass
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline:
        try:
            pid, _ = os.waitpid(-1, os.WNOHANG)
            if pid == 0:
                time.sleep(0.05)
        except ChildProcessError:
            break
        except OSError:
            break
    try:
        os.kill(-1, signal.SIGKILL)
    except OSError:
        pass
    if message:
        sys.stderr.write(message)
        sys.stderr.flush()
    os._exit(exit_code)

def main() -> None:
    if len(sys.argv) < 3:
        _fail()
    cfg_path = sys.argv[1]
    cmd = sys.argv[2:]
    try:
        with open(cfg_path, "r", encoding="utf-8") as fh:
            cfg = json.load(fh)
    except OSError:
        _fail()
    try:
        os.unlink(cfg_path)
    except OSError:
        pass

    parent_net_ns = cfg.get("parent_net_ns", "")
    parent_pid_ns = cfg.get("parent_pid_ns", "")
    parent_mnt_ns = cfg.get("parent_mnt_ns", "")
    target_uid = int(cfg.get("target_uid", -1))
    target_gid = int(cfg.get("target_gid", -1))
    parent_uid = int(cfg.get("parent_uid", -1))
    parent_gid = int(cfg.get("parent_gid", -1))
    drop_privs = bool(cfg.get("drop_privs", False))
    timeout_s = float(cfg.get("timeout_s", 300))
    src_dir = cfg.get("src_dir", "")
    rootfs_dir = cfg.get("rootfs_dir", "")
    env = dict(cfg.get("env", {}))
    ready_marker = cfg.get("ready_marker", "")

    if not cmd or not isinstance(cmd, list) or not ready_marker or not src_dir or not rootfs_dir:
        _fail()
    if target_uid <= 0 or target_gid <= 0:
        _fail()

    libc = _load_libc()

    # Open ready_marker with O_NOFOLLOW|O_CLOEXEC BEFORE pivot_root detaches host filesystem.
    try:
        ready_fd = os.open(
            ready_marker,
            os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
        )
        if parent_uid >= 0 and parent_gid >= 0:
            os.fchown(ready_fd, parent_uid, parent_gid)
    except OSError:
        _fail()

    # Initialize loopback and pivot into minimal isolated rootfs (detaching host filesystem completely).
    _bring_up_loopback()
    _setup_pivot_rootfs(libc, rootfs_dir, src_dir, target_uid, target_gid)

    # Irreversibly drop privileges to unprivileged sandbox user (nobody).
    if drop_privs:
        try:
            os.setgroups([])
            os.setgid(target_gid)
            os.setuid(target_uid)
        except OSError:
            _fail()

    # Kernel-enforced lock preventing any setuid/sudo privilege re-escalation.
    if libc.prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0:
        _fail()
    if libc.prctl(PR_GET_NO_NEW_PRIVS, 0, 0, 0, 0) != 1:
        _fail()

    # Hard isolation assertions after pivot_root and privilege drop.
    if os.getpid() != 1:
        _fail()
    if os.getuid() == 0 or os.geteuid() == 0 or os.getgid() == 0 or os.getegid() == 0:
        _fail()
    if os.path.exists("/.old_root") or os.path.exists("/home/runner") or os.path.exists("/etc/shadow"):
        _fail()
    try:
        current_net_ns = os.readlink("/proc/self/ns/net")
        current_pid_ns = os.readlink("/proc/self/ns/pid")
        current_mnt_ns = os.readlink("/proc/self/ns/mnt")
    except OSError:
        _fail()
    if not parent_net_ns or not current_net_ns or current_net_ns == parent_net_ns:
        _fail()
    if not parent_pid_ns or not current_pid_ns or current_pid_ns == parent_pid_ns:
        _fail()
    if not parent_mnt_ns or not current_mnt_ns or current_mnt_ns == parent_mnt_ns:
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

    # Register SIGTERM handler on PID 1 so outer timeout cleanly reaps entire PID namespace.
    def _on_sigterm(_signum: int, _frame: object) -> None:
        _reap_namespace_and_exit(124, "CANDIDATE_TIMEOUT: outer SIGTERM received\n")

    signal.signal(signal.SIGTERM, _on_sigterm)

    # Mark isolation setup complete via pre-opened host FD (unreachable by candidate after pivot_root).
    try:
        os.write(ready_fd, b"READY\n")
        os.close(ready_fd)
    except OSError:
        _fail()

    env["HOME"] = "/home/sandbox"
    env["TMPDIR"] = "/tmp"

    proc = subprocess.Popen(cmd, cwd="/work", env=env, start_new_session=True)
    try:
        rc = proc.wait(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        _reap_namespace_and_exit(124, f"CANDIDATE_TIMEOUT: exceeded {timeout_s}s\n")
    _reap_namespace_and_exit(rc)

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


def _clear_dir_fd(dir_fd: int) -> None:
    try:
        os.fchmod(dir_fd, stat.S_IRWXU)
    except OSError:
        pass
    for name in os.listdir(dir_fd):
        try:
            st = os.lstat(name, dir_fd=dir_fd)
        except OSError:
            continue
        if stat.S_ISDIR(st.st_mode):
            try:
                sub_fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=dir_fd)
            except OSError:
                continue
            try:
                _clear_dir_fd(sub_fd)
            finally:
                os.close(sub_fd)
            try:
                os.rmdir(name, dir_fd=dir_fd)
            except OSError:
                pass
        else:
            try:
                os.unlink(name, dir_fd=dir_fd)
            except OSError:
                pass


def _cleanup_readonly_tree(
    root: Path,
    expected_dev: int | None = None,
    expected_ino: int | None = None,
) -> None:
    try:
        root_fd = os.open(str(root), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError:
        return
    try:
        st = os.fstat(root_fd)
        if expected_dev is not None and st.st_dev != expected_dev:
            return
        if expected_ino is not None and st.st_ino != expected_ino:
            return
        _clear_dir_fd(root_fd)
    finally:
        os.close(root_fd)
    try:
        os.rmdir(str(root))
    except OSError:
        pass


def _read_ready_marker(marker_path: Path) -> bool:
    try:
        fd = os.open(str(marker_path), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return False
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            return False
        data = os.read(fd, 64)
        return data.decode("utf-8", errors="ignore").strip() == "READY"
    except OSError:
        return False
    finally:
        os.close(fd)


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


def _compute_timeouts(timeout_s: float) -> tuple[int, float]:
    # Stagger root-side timeout (with --kill-after=5) strictly before Python exec_runner timeout
    # so non-root parent never races to signal a setuid sudo process.
    sudo_timeout = max(int(timeout_s) + 10, 15)
    py_outer_timeout = float(sudo_timeout) + 10.0
    return sudo_timeout, py_outer_timeout


def _build_isolation_command(
    command: Sequence[str],
    *,
    config_path: Path,
    timeout_s: float,
    use_sudo: bool,
    is_root: bool,
) -> list[str]:
    sudo_timeout, _ = _compute_timeouts(timeout_s)
    timeout_prefix = (
        ["timeout", "--signal=TERM", "--kill-after=5", str(sudo_timeout)]
        if shutil.which("timeout")
        else []
    )
    wrapper_tail = [sys.executable, "-c", _WRAPPER_SCRIPT, str(config_path), *command]
    if is_root:
        return [*timeout_prefix, "unshare", "--mount", "--pid", "--fork", "--mount-proc", "--net", "--", *wrapper_tail]
    if use_sudo:
        return ["sudo", "-n", *timeout_prefix, "unshare", "--mount", "--pid", "--fork", "--mount-proc", "--net", "--", *wrapper_tail]
    return [
        *timeout_prefix,
        "unshare",
        "--user",
        "--map-current-user",
        "--mount",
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

    # Always allocate temp dirs under /tmp (never caller-controlled TMPDIR).
    temp_root = Path(tempfile.mkdtemp(prefix="candidate_iso_", dir="/tmp"))
    temp_st = os.lstat(temp_root)
    marker_dir = Path(tempfile.mkdtemp(prefix="candidate_iso_meta_", dir="/tmp"))
    marker_st = os.lstat(marker_dir)
    try:
        orig_uid = os.getuid()
        orig_gid = os.getgid()
        is_root = os.geteuid() == 0
        use_sudo = (not is_root) and (runner is None) and _can_passwordless_sudo()

        # In privileged modes (root or sudo), always drop to `nobody` so candidate never shares UID
        # with the host parent process.
        if is_root or use_sudo:
            try:
                nobody = pwd.getpwnam("nobody")
            except KeyError:
                return CandidateResult(
                    returncode=ISOLATION_UNAVAILABLE_EXIT_CODE,
                    stdout="",
                    stderr=f"{ISOLATION_UNAVAILABLE_TOKEN}\n",
                )
            target_uid = nobody.pw_uid
            target_gid = nobody.pw_gid
            drop_privs = True
            os.chmod(temp_root, 0o755)
        else:
            target_uid = orig_uid
            target_gid = orig_gid
            drop_privs = False
            os.chmod(temp_root, 0o700)

        os.chmod(marker_dir, 0o700)
        src_dir = temp_root / "src"
        rootfs_dir = temp_root / "rootfs"
        home_dir = temp_root / "home"
        tmp_dir = temp_root / "tmp"
        rootfs_dir.mkdir(parents=True, exist_ok=True)
        home_dir.mkdir(parents=True, exist_ok=True)
        tmp_dir.mkdir(parents=True, exist_ok=True)

        export_readonly_source(Path(repo_dir), head_sha, src_dir)
        sanitized_env = build_sanitized_env(env_source, base_sha, head_sha, home_dir, tmp_dir)

        ready_marker = marker_dir / "ready"
        cfg_path = marker_dir / "iso_cfg.json"
        cfg_data = {
            "parent_net_ns": _read_ns("net"),
            "parent_pid_ns": _read_ns("pid"),
            "parent_mnt_ns": _read_ns("mnt"),
            "target_uid": target_uid,
            "target_gid": target_gid,
            "parent_uid": orig_uid,
            "parent_gid": orig_gid,
            "drop_privs": drop_privs,
            "timeout_s": float(timeout_s),
            "src_dir": str(src_dir),
            "rootfs_dir": str(rootfs_dir),
            "command": list(command),
            "env": sanitized_env,
            "ready_marker": str(ready_marker),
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
        _, py_outer_timeout = _compute_timeouts(timeout_s)
        import time as _time
        _started_at = _time.monotonic()
        try:
            proc = exec_runner(
                wrapped_cmd,
                cwd=str(src_dir),
                env=sanitized_env,
                capture_output=True,
                text=True,
                check=False,
                timeout=py_outer_timeout,
            )
        except subprocess.TimeoutExpired:
            return CandidateResult(
                returncode=124,
                stdout="",
                stderr=f"CANDIDATE_TIMEOUT: outer timeout exceeded {py_outer_timeout}s\n",
            )
        except OSError as exc:
            if exc.errno == errno.EPERM and (_time.monotonic() - _started_at) >= max(py_outer_timeout - 1.0, 1.0):
                return CandidateResult(
                    returncode=124,
                    stdout="",
                    stderr=f"CANDIDATE_TIMEOUT: outer timeout exceeded {py_outer_timeout}s\n",
                )
            if exc.errno in (errno.EPERM, errno.ENOSYS, errno.ENOENT):
                return CandidateResult(
                    returncode=ISOLATION_UNAVAILABLE_EXIT_CODE,
                    stdout="",
                    stderr=f"{ISOLATION_UNAVAILABLE_TOKEN}\n",
                )
            raise

        isolation_ready = _read_ready_marker(ready_marker)
        if (not isolation_ready) and _is_isolation_error(proc.returncode, proc.stderr, proc.stdout):
            return CandidateResult(
                returncode=ISOLATION_UNAVAILABLE_EXIT_CODE,
                stdout="",
                stderr=f"{ISOLATION_UNAVAILABLE_TOKEN}\n",
            )
        return CandidateResult(returncode=proc.returncode, stdout=proc.stdout, stderr=proc.stderr)
    finally:
        _cleanup_readonly_tree(marker_dir, marker_st.st_dev, marker_st.st_ino)
        _cleanup_readonly_tree(temp_root, temp_st.st_dev, temp_st.st_ino)
