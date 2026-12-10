from __future__ import annotations

import errno
import io
import json
import os
import pwd
import shutil
import signal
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
MS_RDONLY, MS_NOSUID, MS_NODEV, MS_NOEXEC = 1, 2, 4, 8
MS_SYNCHRONOUS, MS_REMOUNT, MS_BIND = 16, 32, 4096
MS_NOATIME, MS_NODIRATIME, MS_RELATIME = 1024, 2048, 1 << 21
PRESERVE_MOUNT_FLAGS = MS_NOSUID | MS_NODEV | MS_NOEXEC | MS_SYNCHRONOUS | MS_NOATIME | MS_NODIRATIME | MS_RELATIME
ST_RELATIME = 4096

PR_READONLY_ENV_KEYS = (
    "PR_NUMBER", "PR_BODY", "PR_BASE_REF", "PR_HEAD_REF", "PR_BASE_SHA",
    "PR_HEAD_SHA", "PR_AUTHOR", "PR_TITLE", "PR_LABELS",
)
FORBIDDEN_ENV_KEYS = frozenset({
    "GITHUB_TOKEN", "GH_TOKEN", "CARGO_TARGET_DIR", "GITHUB_ENV", "GITHUB_PATH",
    "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM",
})

_WRAPPER_SCRIPT = r'''
import ctypes, errno, fcntl, json, os, select, signal, socket, stat, struct, subprocess, sys, time
MS_RDONLY, MS_NOSUID, MS_NODEV, MS_NOEXEC = 1, 2, 4, 8
MS_SYNCHRONOUS, MS_REMOUNT, MS_BIND = 16, 32, 4096
MS_NOATIME, MS_NODIRATIME, MS_RELATIME = 1024, 2048, 1 << 21
ST_RELATIME = 4096
MS_MOVE, MS_REC, MS_PRIVATE = 8192, 1 << 14, 1 << 18
PR_SET_PDEATHSIG, PR_GET_PDEATHSIG, PR_GET_DUMPABLE, PR_SET_DUMPABLE, PR_SET_NO_NEW_PRIVS, PR_GET_NO_NEW_PRIVS = 1, 2, 3, 4, 38, 39

def fail():
    sys.stderr.write("ISOLATION_UNAVAILABLE\n"); sys.stderr.flush(); os._exit(2)

def mount(libc, src, dst, fstype=None, flags=0, data=None):
    if libc.mount(src, dst, fstype, flags, data) != 0: fail()

def remount_ro(libc, target):
    flags = os.statvfs(target).f_flag
    keep = flags & (MS_NOSUID | MS_NODEV | MS_NOEXEC | MS_SYNCHRONOUS | MS_NOATIME | MS_NODIRATIME)
    if flags & ST_RELATIME: keep |= MS_RELATIME
    mount(libc, None, os.fsencode(target), None, MS_BIND | MS_REMOUNT | MS_RDONLY | keep, None)

def mapped(path, wanted):
    try:
        for line in open(path, encoding="ascii"):
            inside, _outside, length = map(int, line.split())
            if inside <= wanted < inside + length: return True
    except (OSError, ValueError): pass
    return False

def reap(code, message=None):
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    if os.getpid() == 1:
        try: os.kill(-1, signal.SIGTERM)
        except OSError: pass
        until = time.monotonic() + 5
        while time.monotonic() < until:
            try:
                pid, _ = os.waitpid(-1, os.WNOHANG)
                if pid == 0: time.sleep(.05)
            except (ChildProcessError, OSError): break
        try: os.kill(-1, signal.SIGKILL)
        except OSError: pass
    if message: sys.stderr.write(message); sys.stderr.flush()
    os._exit(code)

def main():
    if len(sys.argv) < 3: fail()
    expected_ppid = os.getppid()
    cfg_path, cmd = sys.argv[1], sys.argv[2:]
    try:
        with open(cfg_path, encoding="utf-8") as fh: cfg = json.load(fh)
        os.unlink(cfg_path)
    except (OSError, ValueError): fail()
    src, scratch, work, marker = cfg["src_dir"], cfg["scratch_dir"], cfg["work_dir"], cfg["ready_marker"]
    uid, gid = cfg["target_uid"], cfg["target_gid"]
    parent_uid, parent_gid = cfg["parent_uid"], cfg["parent_gid"]
    env, timeout_s = dict(cfg["env"]), float(cfg["timeout_s"])
    try:
        ready_fd = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
        if os.geteuid() == 0:
            os.fchown(ready_fd, parent_uid, parent_gid)
    except OSError: fail()
    libc = ctypes.CDLL(None, use_errno=True)
    libc.mount.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_ulong, ctypes.c_char_p]
    libc.mount.restype = ctypes.c_int
    libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
    libc.prctl.restype = ctypes.c_int
    if libc.prctl(PR_SET_PDEATHSIG, signal.SIGKILL, 0, 0, 0) != 0: fail()
    mount(libc, None, b"/", None, MS_REC | MS_PRIVATE, None)
    scratch_uid = uid if mapped("/proc/self/uid_map", uid) else os.getuid()
    scratch_gid = gid if mapped("/proc/self/gid_map", gid) else os.getgid()
    mount(libc, b"tmpfs", os.fsencode(scratch), b"tmpfs", MS_NOSUID | MS_NODEV | MS_NOEXEC,
          (f"size=128m,mode=0755,uid={scratch_uid},gid={scratch_gid}").encode())
    os.mkdir(work, 0o755)
    preserve = [p for p in cfg.get("preserve_ro_targets", []) if os.path.isdir(p)]
    for target in cfg["mask_targets"]:
        if not os.path.isdir(target): continue
        kept = [p for p in preserve if p != target and p.startswith(target.rstrip("/") + "/")]
        if not kept:
            mount(libc, b"tmpfs", os.fsencode(target), b"tmpfs", MS_NOSUID | MS_NODEV | MS_NOEXEC | MS_RDONLY, b"size=1m,mode=000")
            continue
        staged = []
        for idx, path in enumerate(kept):
            stage = os.path.join(scratch, f".keep_{idx}")
            os.mkdir(stage, 0o755)
            mount(libc, os.fsencode(path), os.fsencode(stage), None, MS_BIND, None)
            staged.append((stage, path))
        mount(libc, b"tmpfs", os.fsencode(target), b"tmpfs", MS_NOSUID | MS_NODEV | MS_NOEXEC,
              f"size=1m,mode=0755,uid={scratch_uid},gid={scratch_gid}".encode())
        for stage, path in staged:
            os.makedirs(path, 0o755, exist_ok=True)
            mount(libc, os.fsencode(stage), os.fsencode(path), None, MS_MOVE, None)
            os.rmdir(stage)
            remount_ro(libc, path)
        if target not in kept:
            os.chmod(target, 0o555)
            remount_ro(libc, target)
    mount(libc, os.fsencode(src), os.fsencode(work), None, MS_BIND, None)
    remount_ro(libc, work)
    mount(libc, os.fsencode(scratch), b"/tmp", None, MS_MOVE, None)
    work, home, tmp = "/tmp/work", "/tmp/scratch/home", "/tmp/scratch/tmp"
    os.chdir(work)
    _bring = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        try:
            import struct
            req = struct.pack("16sH14s", b"lo", 0, b"")
            flags = struct.unpack("16sH14s", fcntl.ioctl(_bring.fileno(), 0x8913, req))[1]
            if not flags & 1: fcntl.ioctl(_bring.fileno(), 0x8914, struct.pack("16sH14s", b"lo", flags | 1, b""))
        except OSError: pass
    finally: _bring.close()
    if cfg["drop_privs"]:
        if not mapped("/proc/self/uid_map", uid) or not mapped("/proc/self/gid_map", gid): fail()
        try: os.setgroups([]); os.setgid(gid); os.setuid(uid)
        except OSError: fail()
    os.mkdir("/tmp/scratch", 0o755); os.mkdir(home, 0o700); os.mkdir(tmp, 0o700)
    class CapHeader(ctypes.Structure): _fields_ = [("version", ctypes.c_uint32), ("pid", ctypes.c_int)]
    class CapData(ctypes.Structure): _fields_ = [("effective", ctypes.c_uint32), ("permitted", ctypes.c_uint32), ("inheritable", ctypes.c_uint32)]
    header, data = CapHeader(0x20080522, 0), (CapData * 2)()
    libc.capset.argtypes = [ctypes.POINTER(CapHeader), ctypes.POINTER(CapData)]
    libc.capset.restype = ctypes.c_int
    if libc.capset(ctypes.byref(header), data) != 0: fail()
    if libc.prctl(PR_SET_DUMPABLE, 0, 0, 0, 0) != 0 or libc.prctl(PR_GET_DUMPABLE, 0, 0, 0, 0) != 0: fail()
    if libc.prctl(PR_SET_PDEATHSIG, signal.SIGKILL, 0, 0, 0) != 0: fail()
    pdeathsig = ctypes.c_int(0)
    if libc.prctl(PR_GET_PDEATHSIG, ctypes.addressof(pdeathsig), 0, 0, 0) != 0 or pdeathsig.value != signal.SIGKILL: fail()
    # Inside a new PID namespace (unshare --pid --fork), PID 1 always has ppid == 0;
    # cross-PID-ns parent death relies on the parent_liveness_stdin FIFO guard below.
    if expected_ppid > 0 and os.getppid() != expected_ppid: fail()
    if cfg.get("parent_liveness_stdin"):
        try:
            if not stat.S_ISFIFO(os.fstat(0).st_mode): fail()
            if select.select([0], [], [], 0)[0]: fail()
        except OSError: fail()
    if libc.prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0 or libc.prctl(PR_GET_NO_NEW_PRIVS, 0, 0, 0, 0) != 1: fail()
    if os.getpid() != 1: fail()
    try:
        if os.readlink("/proc/self") != "1": fail()
    except OSError: fail()
    if 0 in os.getresuid() or 0 in os.getresgid(): fail()
    if cfg["drop_privs"] and (os.getresuid() != (uid, uid, uid) or os.getresgid() != (gid, gid, gid) or os.getgroups()): fail()
    for name, parent in cfg["parent_ns"].items():
        try: current = os.readlink("/proc/self/ns/" + name)
        except OSError: fail()
        if not parent or current == parent: fail()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.settimeout(.5)
        try: sock.connect(("1.1.1.1", 53)); fail()
        except OSError as exc:
            if exc.errno not in (errno.ENETUNREACH, errno.EHOSTUNREACH, errno.EACCES, errno.EPERM): fail()
    finally: sock.close()
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    signal.signal(signal.SIGTERM, lambda *_: reap(124, "CANDIDATE_TIMEOUT: outer SIGTERM received\n"))
    env["HOME"], env["TMPDIR"] = home, tmp
    try: os.write(ready_fd, b"READY\n"); os.close(ready_fd)
    except OSError: fail()
    proc = subprocess.Popen(cmd, cwd=work, env=env, stdin=subprocess.DEVNULL, start_new_session=True)
    deadline = time.monotonic() + timeout_s
    while True:
        code = proc.poll()
        if code is not None:
            break
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            reap(124, f"CANDIDATE_TIMEOUT: exceeded {timeout_s}s\n")
        if cfg.get("parent_liveness_stdin"):
            if select.select([0], [], [], min(0.05, remaining))[0]:
                reap(2, "ISOLATION_UNAVAILABLE\n")
        else:
            time.sleep(min(0.05, remaining))
    reap(code)

if __name__ == "__main__": main()
'''.strip()


@dataclass(frozen=True)
class CandidateResult:
    returncode: int
    stdout: str
    stderr: str


def _readonly_remount_flags(statvfs_flags: int) -> int:
    keep = statvfs_flags & (PRESERVE_MOUNT_FLAGS & ~MS_RELATIME)
    if statvfs_flags & ST_RELATIME:
        keep |= MS_RELATIME
    return MS_BIND | MS_REMOUNT | MS_RDONLY | keep


def _mask_targets(repo_dir: Path, export_dir: Path, scratch_dir: Path, env: Mapping[str, str], marker_dir: Path | None = None) -> list[str]:
    protected = (Path(os.path.realpath(export_dir)), Path(os.path.realpath(scratch_dir)))
    mandatory = {Path(os.path.realpath(repo_dir))}
    if env.get("GITHUB_WORKSPACE"):
        mandatory.add(Path(os.path.realpath(env["GITHUB_WORKSPACE"])))
    if marker_dir is not None:
        mandatory.add(Path(os.path.realpath(marker_dir)))
    for mpath in mandatory:
        if str(mpath) == "/" or any(mpath == item or mpath in item.parents for item in protected):
            raise ValueError(f"mandatory mask target collides with sandbox root: {mpath}")
    candidates = [Path("/home/runner"), Path("/root"), Path("/run"), Path("/var/run"), Path("/var/tmp"), Path("/var/crash"), Path("/var/metrics"), Path("/dev/shm"), repo_dir]
    if marker_dir is not None:
        candidates.append(marker_dir)
    candidates.extend(Path(env[key]) for key in ("RUNNER_TEMP", "GITHUB_WORKSPACE", "HOME") if env.get(key))
    try:
        pw_home = pwd.getpwuid(os.getuid()).pw_dir
        if pw_home:
            candidates.append(Path(pw_home))
    except KeyError:
        pass
    paths = sorted({Path(os.path.realpath(path)) for path in candidates}, key=lambda p: (len(p.parts), str(p)))
    result: list[Path] = []
    for path in paths:
        if str(path) == "/" or any(path == item or path in item.parents for item in protected):
            continue
        if any(path == parent or parent in path.parents for parent in result):
            continue
        result.append(path)
    return [str(path) for path in result]


def _preserve_ro_targets(mask_targets: Sequence[str], prefixes: Sequence[str] | None = None) -> list[str]:
    roots = tuple(Path(os.path.realpath(target)) for target in mask_targets)
    candidates: set[Path] = set()
    for item in (sys.prefix, sys.base_prefix) if prefixes is None else prefixes:
        if not item:
            continue
        raw = Path(item)
        # Only preserve the canonical target when it is actually inside a
        # masked root. A lexical symlink path can point outside that root.
        candidates.add(Path(os.path.realpath(raw)))
    inside = sorted(
        (path for path in candidates if any(root in path.parents for root in roots)),
        key=lambda p: (len(p.parts), str(p)),
    )
    result: list[Path] = []
    for path in inside:
        if any(path == parent or parent in path.parents for parent in result):
            continue
        result.append(path)
    return [str(path) for path in result]


def _clean_host_git_env(source_env: Mapping[str, str] | None = None) -> dict[str, str]:
    base = dict(os.environ if source_env is None else source_env)
    return {k: v for k, v in base.items() if k not in FORBIDDEN_ENV_KEYS and not k.startswith("GIT_")}


def build_sanitized_env(source_env: Mapping[str, str], base_sha: str, head_sha: str, home_dir: Path, tmp_dir: Path) -> dict[str, str]:
    env = {"BASE_SHA": base_sha, "HEAD_SHA": head_sha, "PATH": source_env.get("PATH", "/usr/local/bin:/usr/bin:/bin"), "HOME": str(home_dir), "TMPDIR": str(tmp_dir)}
    env.update({k: source_env[k] for k in PR_READONLY_ENV_KEYS if k in source_env})
    if any(k in FORBIDDEN_ENV_KEYS or k.startswith("GIT_") for k in env):
        raise RuntimeError("forbidden environment variable leaked")
    return env


def _safe_extract_tar(data: bytes, dest: Path) -> None:
    root = dest.resolve()
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as tf:
        for member in tf.getmembers():
            target = (root / member.name).resolve()
            if target != root and root not in target.parents: raise ValueError(f"unsafe archive path: {member.name}")
            if member.issym() or member.islnk():
                link = (target.parent / member.linkname).resolve()
                if link != root and root not in link.parents: raise ValueError(f"unsafe archive link: {member.name}")
        if sys.version_info >= (3, 12): tf.extractall(root, filter="data")
        else: tf.extractall(root)


def _set_tree_readonly(root: Path) -> None:
    for current, dirs, files in os.walk(root, topdown=False):
        base = Path(current)
        for name in files:
            path = base / name
            if not path.is_symlink(): os.chmod(path, 0o555 if path.stat().st_mode & 0o111 else 0o444)
        for name in dirs:
            path = base / name
            if not path.is_symlink(): os.chmod(path, 0o555)
    os.chmod(root, 0o555)


def _clear_dir_fd(fd: int) -> None:
    try: os.fchmod(fd, stat.S_IRWXU)
    except OSError: pass
    for name in os.listdir(fd):
        try: st = os.stat(name, dir_fd=fd, follow_symlinks=False)
        except OSError: continue
        if stat.S_ISDIR(st.st_mode):
            try: child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            except OSError: continue
            try: _clear_dir_fd(child)
            finally: os.close(child)
            try: os.rmdir(name, dir_fd=fd)
            except OSError: pass
        else:
            try: os.unlink(name, dir_fd=fd)
            except OSError: pass


def _cleanup_readonly_tree(root: Path, expected_dev: int | None = None, expected_ino: int | None = None) -> None:
    try: fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError: return
    try:
        st = os.fstat(fd)
        if expected_dev is not None and st.st_dev != expected_dev: return
        if expected_ino is not None and st.st_ino != expected_ino: return
        _clear_dir_fd(fd)
    finally: os.close(fd)
    try: os.rmdir(root)
    except OSError: pass


def _read_ready_marker(path: Path) -> bool:
    try: fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError: return False
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode): return False
        return os.read(fd, 64).strip() == b"READY"
    except OSError: return False
    finally: os.close(fd)


def _check_parent_traversal(path: Path) -> None:
    for parent in (path.resolve(), *path.resolve().parents):
        if not os.access(parent, os.X_OK): raise PermissionError(f"cannot traverse repository path: {parent}")


def export_readonly_source(repo_dir: Path, head_sha: str, dest_dir: Path) -> Path:
    _check_parent_traversal(repo_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(["git", "-C", str(repo_dir), "-c", "core.hooksPath=/dev/null", "archive", "--format=tar", head_sha], env=_clean_host_git_env(), capture_output=True, check=False)
    if proc.returncode: raise RuntimeError(f"git archive failed: {proc.stderr.decode(errors='replace')}")
    _safe_extract_tar(proc.stdout, dest_dir)
    if (dest_dir / ".git").exists() or (dest_dir / ".git").is_symlink(): raise RuntimeError("archive contains .git")
    _set_tree_readonly(dest_dir)
    return dest_dir


def _read_ns(name: str) -> str:
    try: return os.readlink(f"/proc/self/ns/{name}")
    except OSError: return ""


def _can_passwordless_sudo() -> bool:
    if not shutil.which("sudo"): return False
    try: return subprocess.run(["sudo", "-n", "true"], capture_output=True, check=False, timeout=5).returncode == 0
    except (OSError, subprocess.TimeoutExpired): return False


def _compute_timeouts(timeout_s: float) -> tuple[int, float]:
    sudo_timeout = max(int(timeout_s) + 10, 15)
    return sudo_timeout, float(sudo_timeout) + 10.0


def _build_isolation_command(command: Sequence[str], *, config_path: Path, timeout_s: float, use_sudo: bool, is_root: bool) -> list[str]:
    sudo_timeout, _ = _compute_timeouts(timeout_s)
    prefix = ["timeout", "--signal=TERM", "--kill-after=5", str(sudo_timeout)] if shutil.which("timeout") else []
    tail = [sys.executable, "-c", _WRAPPER_SCRIPT, str(config_path), *command]
    if is_root: return [*prefix, "unshare", "--mount", "--pid", "--ipc", "--fork", "--kill-child", "--mount-proc", "--net", "--", *tail]
    if use_sudo: return ["sudo", "-n", *prefix, "unshare", "--mount", "--pid", "--ipc", "--fork", "--kill-child", "--mount-proc", "--net", "--", *tail]
    return [*prefix, "unshare", "--user", "--map-current-user", "--keep-caps", "--mount", "--pid", "--ipc", "--fork", "--kill-child", "--mount-proc", "--net", "--", *tail]


def run_isolated_candidate(repo_dir: Path, base_sha: str, head_sha: str, command: Sequence[str], source_env: Mapping[str, str] | None = None, runner: Callable[..., subprocess.CompletedProcess[str]] | None = None, timeout_s: float = DEFAULT_CANDIDATE_TIMEOUT_S) -> CandidateResult:
    if not command: raise ValueError("command must not be empty")
    env_source = os.environ if source_env is None else source_env
    temp_root = Path(tempfile.mkdtemp(prefix="candidate_iso_", dir="/tmp"))
    root_st = os.lstat(temp_root)
    marker_dir = Path(tempfile.mkdtemp(prefix="candidate_iso_meta_", dir="/tmp"))
    marker_st = os.lstat(marker_dir)
    liveness_r: int | None = None
    liveness_w: int | None = None
    try:
        os.chmod(temp_root, 0o755); os.chmod(marker_dir, 0o700)
        src, scratch = temp_root / "src", temp_root / "scratch"
        src.mkdir(); scratch.mkdir(mode=0o755)
        marker, config = marker_dir / "ready", marker_dir / "config.json"
        is_root = os.geteuid() == 0
        use_sudo = not is_root and runner is None and _can_passwordless_sudo()
        if is_root or use_sudo:
            try: nobody = pwd.getpwnam("nobody")
            except KeyError: return CandidateResult(2, "", f"{ISOLATION_UNAVAILABLE_TOKEN}\n")
        else: nobody = None
        uid, gid = (nobody.pw_uid, nobody.pw_gid) if nobody else (os.getuid(), os.getgid())
        if nobody and (uid <= 0 or gid <= 0): return CandidateResult(2, "", f"{ISOLATION_UNAVAILABLE_TOKEN}\n")
        drop = nobody is not None
        export_readonly_source(Path(repo_dir), head_sha, src)
        home, tmp = scratch / "home", scratch / "tmp"
        env = build_sanitized_env(env_source, base_sha, head_sha, home, tmp)
        mask_env = dict(os.environ)
        mask_env.update(env_source)
        try:
            mask_targets = _mask_targets(Path(repo_dir), src, scratch, mask_env, marker_dir=marker_dir)
        except ValueError:
            return CandidateResult(2, "", f"{ISOLATION_UNAVAILABLE_TOKEN}\n")
        cfg = {
            "parent_ns": {n: _read_ns(n) for n in ("net", "pid", "mnt", "ipc")},
            "target_uid": uid, "target_gid": gid, "parent_uid": os.getuid(), "parent_gid": os.getgid(),
            "drop_privs": drop,
            "timeout_s": float(timeout_s), "src_dir": str(src), "scratch_dir": str(scratch),
            "work_dir": str(scratch / "work"),
            "mask_targets": mask_targets,
            "preserve_ro_targets": _preserve_ro_targets(mask_targets),
            "env": env, "ready_marker": str(marker),
            "parent_liveness_stdin": runner is None,
        }
        fd = os.open(config, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh: json.dump(cfg, fh)
        wrapped = _build_isolation_command(command, config_path=config, timeout_s=timeout_s, use_sudo=use_sudo, is_root=is_root)
        _, outer = _compute_timeouts(timeout_s)
        if runner is not None:
            try:
                proc = runner(wrapped, cwd=str(src), env=env, capture_output=True, text=True, check=False, timeout=outer)
            except subprocess.TimeoutExpired:
                if not _read_ready_marker(marker):
                    return CandidateResult(2, "", f"{ISOLATION_UNAVAILABLE_TOKEN}\n")
                return CandidateResult(124, "", f"CANDIDATE_TIMEOUT: outer timeout exceeded {outer}s\n")
            except OSError as exc:
                if exc.errno in (errno.EPERM, errno.ENOSYS, errno.ENOENT):
                    return CandidateResult(2, "", f"{ISOLATION_UNAVAILABLE_TOKEN}\n")
                raise
            if not _read_ready_marker(marker):
                return CandidateResult(2, "", f"{ISOLATION_UNAVAILABLE_TOKEN}\n")
            return CandidateResult(proc.returncode, proc.stdout, proc.stderr)

        liveness_r, liveness_w = os.pipe()
        try:
            popen = subprocess.Popen(
                wrapped,
                cwd=str(src),
                env=env,
                stdin=liveness_r,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
        except OSError as exc:
            if exc.errno in (errno.EPERM, errno.ENOSYS, errno.ENOENT):
                return CandidateResult(2, "", f"{ISOLATION_UNAVAILABLE_TOKEN}\n")
            raise
        os.close(liveness_r)
        liveness_r = None
        try:
            stdout, stderr = popen.communicate(timeout=outer)
        except subprocess.TimeoutExpired:
            if liveness_w is not None:
                try: os.close(liveness_w)
                except OSError: pass
                liveness_w = None
            try:
                popen.kill()
            except (PermissionError, ProcessLookupError, OSError):
                pass
            try:
                popen.communicate(timeout=5)
            except (subprocess.TimeoutExpired, OSError):
                pass
            finally:
                for stream in (popen.stdout, popen.stderr):
                    if stream is not None:
                        try: stream.close()
                        except OSError: pass
            if not _read_ready_marker(marker):
                return CandidateResult(2, "", f"{ISOLATION_UNAVAILABLE_TOKEN}\n")
            return CandidateResult(124, "", f"CANDIDATE_TIMEOUT: outer timeout exceeded {outer}s\n")
        if not _read_ready_marker(marker):
            return CandidateResult(2, "", f"{ISOLATION_UNAVAILABLE_TOKEN}\n")
        return CandidateResult(popen.returncode, stdout, stderr)
    finally:
        for lfd in (liveness_r, liveness_w):
            if lfd is not None:
                try: os.close(lfd)
                except OSError: pass
        _cleanup_readonly_tree(marker_dir, marker_st.st_dev, marker_st.st_ino)
        _cleanup_readonly_tree(temp_root, root_st.st_dev, root_st.st_ino)
