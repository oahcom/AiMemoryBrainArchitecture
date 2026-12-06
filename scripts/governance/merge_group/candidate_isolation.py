from __future__ import annotations

import errno
import io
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
import os
import socket
import sys

def _fail() -> None:
    sys.stderr.write("ISOLATION_UNAVAILABLE\n")
    sys.stderr.flush()
    raise SystemExit(2)

def main() -> None:
    if len(sys.argv) < 3:
        _fail()
    parent_ns = sys.argv[1]
    cmd = sys.argv[2:]
    try:
        current_ns = os.readlink("/proc/self/ns/net")
    except OSError:
        current_ns = ""
    if not parent_ns or not current_ns or current_ns == parent_ns:
        _fail()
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
    os.execvpe(cmd[0], cmd, os.environ)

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


def _read_current_net_ns() -> str:
    try:
        return os.readlink("/proc/self/ns/net")
    except OSError:
        return ""


def _is_isolation_error(returncode: int, stderr: str, stdout: str) -> bool:
    combined = f"{stdout}\n{stderr}"
    if ISOLATION_UNAVAILABLE_TOKEN in combined:
        return True
    if returncode != 0:
        lower = combined.lower()
        markers = ("operation not permitted", "function not implemented", "eperm", "enosys", "unshare failed", "cannot change network namespace")
        if any(m in lower for m in markers):
            return True
    return False


def run_isolated_candidate(
    repo_dir: Path,
    base_sha: str,
    head_sha: str,
    command: Sequence[str],
    source_env: Mapping[str, str] | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] | None = None,
) -> CandidateResult:
    if not command:
        raise ValueError("command must not be empty")
    env_source = os.environ if source_env is None else source_env
    exec_runner = subprocess.run if runner is None else runner
    temp_root = Path(tempfile.mkdtemp(prefix="candidate_iso_"))
    try:
        src_dir = temp_root / "src"
        home_dir = temp_root / "home"
        tmp_dir = temp_root / "tmp"
        home_dir.mkdir(parents=True, exist_ok=True)
        tmp_dir.mkdir(parents=True, exist_ok=True)
        export_readonly_source(Path(repo_dir), head_sha, src_dir)
        sanitized_env = build_sanitized_env(env_source, base_sha, head_sha, home_dir, tmp_dir)
        parent_net_ns = _read_current_net_ns()
        wrapped_cmd = ["unshare", "--net", "--", sys.executable, "-c", _WRAPPER_SCRIPT, parent_net_ns, *command]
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
