"""Trusted-base CI entry point for the pure architecture policy."""
from __future__ import annotations

import os
import re
import subprocess
import sys

import pure_arch_policy as policy

_SHA = re.compile(r"^[0-9a-f]{40,64}$")


def _git(*args: str) -> bytes:
    result = subprocess.run(["git", *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if result.returncode:
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise RuntimeError(f"git {' '.join(args)} failed ({result.returncode}): {detail}")
    return result.stdout


def _paths(raw: bytes):
    if not raw:
        return []
    if not raw.endswith(b"\0"):
        raise ValueError("unterminated git diff --name-status -z output")
    fields = raw[:-1].split(b"\0")
    entries, index = [], 0
    while index < len(fields):
        status = fields[index].decode("ascii", "strict")
        kind, count = status[:1], 2 if status[:1] in {"R", "C"} else 1
        if (
            kind not in {"A", "D", "M", "T", "R", "C"}
            or (count == 1 and len(status) != 1)
            or (count == 2 and not status[1:].isdigit())
        ):
            raise ValueError(f"unsupported git diff status: {status!r}")
        index += 1
        if index + count > len(fields):
            raise ValueError("truncated git diff --name-status -z output")
        entries.append((kind, [os.fsdecode(p) for p in fields[index:index + count]]))
        index += count
    return entries


def enforce(base: str, head: str) -> int:
    if not _SHA.fullmatch(base) or not _SHA.fullmatch(head):
        raise ValueError("BASE_SHA and HEAD_SHA must be full lowercase commit SHAs")
    checked_out = _git("rev-parse", "HEAD").decode("ascii").strip()
    if checked_out != base:
        raise RuntimeError(f"trusted checkout mismatch: HEAD={checked_out}, base={base}")
    _git("fetch", "--no-tags", "origin", head)
    merge_base = _git("merge-base", base, head).decode("ascii").strip()
    if not _SHA.fullmatch(merge_base):
        raise RuntimeError("git merge-base returned an invalid commit SHA")
    diff = _git("diff", "--name-status", "-z", "--find-renames", "--find-copies-harder", merge_base, head)
    violations = []
    for status, paths in _paths(diff):
        for path in paths:
            forbidden = policy.is_forbidden_path(path)
            if status == "D":
                continue
            if forbidden:
                violations.append(f"{status} {path}")
    if violations:
        print("Pure architecture guard failed:\n" + "\n".join(violations), file=sys.stderr)
        return 1
    print(f"Pure architecture guard passed (base={base}, merge-base={merge_base}, head={head})")
    return 0


def main() -> int:
    try:
        return enforce(os.environ.get("BASE_SHA", ""), os.environ.get("HEAD_SHA", ""))
    except (OSError, RuntimeError, ValueError, UnicodeError) as exc:
        print(f"Pure architecture guard error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
