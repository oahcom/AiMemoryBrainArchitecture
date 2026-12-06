from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

INCOMPLETE_STATUS = "INCOMPLETE"
OK_STATUS = "OK"

_FORBIDDEN_GIT_ENV_KEYS: frozenset[str] = frozenset(
    {"GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM"}
)


@dataclass(frozen=True)
class V14StatsResult:
    status: str
    commit_count: int
    files: frozenset[str]
    file_count: int
    reason: str = ""


def _clean_git_env(source_env: Mapping[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ if source_env is None else source_env)
    for key in _FORBIDDEN_GIT_ENV_KEYS:
        env.pop(key, None)
    return env


def _parse_diff_tree_name_status_z(raw: bytes) -> set[str]:
    if not raw:
        return set()
    tokens = raw.decode("utf-8", errors="surrogateescape").split("\0")
    if tokens and tokens[-1] == "":
        tokens.pop()
    files: set[str] = set()
    idx = 0
    total = len(tokens)
    while idx < total:
        status_code = tokens[idx]
        if status_code.startswith(("R", "C")):
            if idx + 2 >= total:
                raise ValueError(f"Malformed rename/copy record in diff-tree output: {tokens[idx:]}")
            if tokens[idx + 1]:
                files.add(tokens[idx + 1])
            if tokens[idx + 2]:
                files.add(tokens[idx + 2])
            idx += 3
        else:
            if idx + 1 >= total:
                raise ValueError(f"Malformed record in diff-tree output: {tokens[idx:]}")
            if tokens[idx + 1]:
                files.add(tokens[idx + 1])
            idx += 2
    return files


def _run_git(repo_dir: Path, args: list[str], env: dict[str, str]) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["git", "-C", str(repo_dir), *args], env=env, capture_output=True, check=False)


def compute_v14_stats(repo_dir: Path, base_sha: str, head_sha: str, source_env: Mapping[str, str] | None = None) -> V14StatsResult:
    repo = Path(repo_dir)
    git_env = _clean_git_env(source_env)
    rev_proc = _run_git(repo, ["rev-list", "--parents", f"{base_sha}..{head_sha}"], git_env)
    if rev_proc.returncode != 0:
        return V14StatsResult(status=INCOMPLETE_STATUS, commit_count=0, files=frozenset(), file_count=0, reason=rev_proc.stderr.decode("utf-8", errors="replace").strip())
    rev_lines = [line.strip() for line in rev_proc.stdout.decode("utf-8", errors="replace").splitlines() if line.strip()]
    changed_files: set[str] = set()
    for line in rev_lines:
        parts = line.split()
        commit_sha, parents = parts[0], parts[1:]
        if not parents:
            diff_proc = _run_git(repo, ["diff-tree", "--no-commit-id", "-r", "-M", "--name-status", "-z", "--root", commit_sha], git_env)
            if diff_proc.returncode != 0:
                return V14StatsResult(status=INCOMPLETE_STATUS, commit_count=0, files=frozenset(), file_count=0, reason=diff_proc.stderr.decode("utf-8", errors="replace").strip())
            try:
                changed_files.update(_parse_diff_tree_name_status_z(diff_proc.stdout))
            except ValueError as exc:
                return V14StatsResult(status=INCOMPLETE_STATUS, commit_count=0, files=frozenset(), file_count=0, reason=str(exc))
        else:
            for parent_sha in parents:
                diff_proc = _run_git(repo, ["diff-tree", "--no-commit-id", "-r", "-M", "--name-status", "-z", parent_sha, commit_sha], git_env)
                if diff_proc.returncode != 0:
                    return V14StatsResult(status=INCOMPLETE_STATUS, commit_count=0, files=frozenset(), file_count=0, reason=diff_proc.stderr.decode("utf-8", errors="replace").strip())
                try:
                    changed_files.update(_parse_diff_tree_name_status_z(diff_proc.stdout))
                except ValueError as exc:
                    return V14StatsResult(status=INCOMPLETE_STATUS, commit_count=0, files=frozenset(), file_count=0, reason=str(exc))
    frozen_files = frozenset(changed_files)
    return V14StatsResult(status=OK_STATUS, commit_count=len(rev_lines), files=frozen_files, file_count=len(frozen_files))
