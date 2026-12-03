#!/usr/bin/env python3
"""Check whether a work-item ID appears available before writing its manifest.

This script performs three read-only probes:
1. The configured remote's exact AID claim ref.
2. The local repository's HEAD tree work-item directory.
3. The local repository's HEAD work-item INDEX.md registration.

It does not create, delete, or atomically claim refs. The authoritative
race-safe decision remains claim_work_item_id.py claim.

Exit codes:
    0: AVAILABLE (all three probes completed successfully).
    3: TAKEN (at least one probe found a definite collision).
    2: UNVERIFIABLE or invalid command-line arguments.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


AID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3,4}\Z")
REPOSITORY_RE = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z")

CLAIM_REF_PREFIX = "refs/heads/aid-claims/"
TREE_MANIFEST_ROOT = "14-ai-development/work-items"
TREE_INDEX_PATH = f"{TREE_MANIFEST_ROOT}/INDEX.md"

INDEX_ID_RE = re.compile(
    r"\[(AID-[0-9]{4}-[0-9]{3,4})\]"
    r"\((AID-[0-9]{4}-[0-9]{3,4})/manifest\.ya?ml\)"
)
DEFAULT_TIMEOUT = 15.0


@dataclass(frozen=True)
class ProbeResult:
    """One probe's outcome."""

    state: str
    reason: str | None = None
    detail: str | None = None

    def __post_init__(self) -> None:
        if self.state not in {"present", "absent", "unverifiable"}:
            raise ValueError(f"Invalid probe state: {self.state}")


@dataclass(frozen=True)
class Verdict:
    """Combined availability verdict."""

    status: str
    reasons: tuple[str, ...]
    message: str


def run_git(
    args: list[str],
    *,
    cwd: Path | None = None,
    timeout: float = DEFAULT_TIMEOUT,
) -> subprocess.CompletedProcess[str]:
    """Run Git without a shell and capture complete text output."""

    return subprocess.run(
        ["git", *args],
        cwd=str(cwd) if cwd is not None else None,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
        check=False,
    )


def probe_remote_claim_ref(
    remote: str,
    work_item_id: str,
    *,
    cwd: Path | None = None,
    timeout: float = DEFAULT_TIMEOUT,
) -> ProbeResult:
    """Check one exact remote claim ref using read-only ls-remote."""

    ref = CLAIM_REF_PREFIX + work_item_id

    try:
        result = run_git(
            [
                "ls-remote",
                "--heads",
                "--refs",
                remote,
                ref,
            ],
            cwd=cwd,
            timeout=timeout,
        )
    except FileNotFoundError:
        return ProbeResult(
            "unverifiable",
            "remote_probe_failed",
            "Git executable not found",
        )
    except subprocess.TimeoutExpired:
        return ProbeResult(
            "unverifiable",
            "remote_probe_failed",
            "git ls-remote timed out",
        )
    except OSError as exc:
        return ProbeResult(
            "unverifiable",
            "remote_probe_failed",
            str(exc),
        )

    if result.returncode != 0:
        detail = result.stderr.strip() or (
            f"git ls-remote exited with {result.returncode}"
        )
        return ProbeResult(
            "unverifiable",
            "remote_probe_failed",
            detail,
        )

    found = False

    for line in result.stdout.splitlines():
        fields = line.split("\t")

        if len(fields) != 2:
            return ProbeResult(
                "unverifiable",
                "remote_probe_malformed",
                "Unexpected ls-remote output format",
            )

        returned_ref = fields[1]

        if returned_ref == ref:
            found = True

    if found:
        return ProbeResult(
            "present",
            "remote_claim_ref_exists",
            ref,
        )

    return ProbeResult("absent")


def probe_tree(
    repo_root: Path,
    work_item_id: str,
    *,
    timeout: float = DEFAULT_TIMEOUT,
) -> ProbeResult:
    """Check whether the exact work-item path exists in HEAD's Git tree."""

    target = f"{TREE_MANIFEST_ROOT}/{work_item_id}"

    try:
        root_result = run_git(
            ["rev-parse", "--show-toplevel"],
            cwd=repo_root,
            timeout=timeout,
        )

        if root_result.returncode != 0:
            return ProbeResult(
                "unverifiable",
                "tree_probe_failed",
                root_result.stderr.strip() or "Not a valid Git worktree",
            )

        tree_result = run_git(
            ["ls-tree", "-z", "HEAD", "--", target],
            cwd=repo_root,
            timeout=timeout,
        )

    except FileNotFoundError:
        return ProbeResult(
            "unverifiable",
            "tree_probe_failed",
            "Git executable not found",
        )
    except subprocess.TimeoutExpired:
        return ProbeResult(
            "unverifiable",
            "tree_probe_failed",
            "Git tree probe timed out",
        )
    except OSError as exc:
        return ProbeResult(
            "unverifiable",
            "tree_probe_failed",
            str(exc),
        )

    if tree_result.returncode != 0:
        return ProbeResult(
            "unverifiable",
            "tree_probe_failed",
            tree_result.stderr.strip() or "Unable to read HEAD tree",
        )

    if not tree_result.stdout:
        return ProbeResult("absent")

    entries = tree_result.stdout.split("\0")

    for entry in entries:
        if not entry:
            continue

        metadata, separator, path = entry.partition("\t")

        if not separator:
            return ProbeResult(
                "unverifiable",
                "tree_probe_malformed",
                "Unexpected git ls-tree output",
            )

        if path == target:
            return ProbeResult(
                "present",
                "tree_path_exists",
                target,
            )

        return ProbeResult(
            "unverifiable",
            "tree_probe_malformed",
            f"Unexpected path returned by git ls-tree: {path}",
        )

    return ProbeResult("absent")


def probe_index(
    repo_root: Path,
    work_item_id: str,
    *,
    timeout: float = DEFAULT_TIMEOUT,
) -> ProbeResult:
    """Check exact work-item registration in HEAD's INDEX.md."""

    try:
        result = run_git(
            ["show", f"HEAD:{TREE_INDEX_PATH}"],
            cwd=repo_root,
            timeout=timeout,
        )
    except FileNotFoundError:
        return ProbeResult(
            "unverifiable",
            "index_probe_failed",
            "Git executable not found",
        )
    except subprocess.TimeoutExpired:
        return ProbeResult(
            "unverifiable",
            "index_probe_failed",
            "Git INDEX read timed out",
        )
    except OSError as exc:
        return ProbeResult(
            "unverifiable",
            "index_probe_failed",
            str(exc),
        )

    if result.returncode != 0:
        return ProbeResult(
            "unverifiable",
            "index_probe_failed",
            result.stderr.strip() or "Unable to read INDEX.md from HEAD",
        )

    try:
        result.stdout.encode("utf-8")
    except UnicodeEncodeError:
        return ProbeResult(
            "unverifiable",
            "index_probe_malformed",
            "INDEX.md contains invalid text",
        )

    for match in INDEX_ID_RE.finditer(result.stdout):
        first_id, second_id = match.groups()

        if first_id == work_item_id and second_id == work_item_id:
            return ProbeResult(
                "present",
                "index_entry_exists",
                work_item_id,
            )

    return ProbeResult("absent")


def verdict(
    remote_probe: ProbeResult,
    tree_probe: ProbeResult,
    index_probe: ProbeResult,
) -> Verdict:
    """Combine independent probes using conservative collision precedence."""

    probes = (
        remote_probe,
        tree_probe,
        index_probe,
    )

    reasons = tuple(
        probe.reason
        for probe in probes
        if probe.state == "present" and probe.reason is not None
    )

    if reasons:
        return Verdict(
            "TAKEN",
            reasons,
            "发现确定的 AID 占用信号。",
        )

    failures = [
        probe.reason or "probe_failed"
        for probe in probes
        if probe.state == "unverifiable"
    ]

    if failures:
        return Verdict(
            "UNVERIFIABLE",
            tuple(failures),
            "至少一路探测无法可靠完成，不能确认该 ID 可用。",
        )

    return Verdict(
        "AVAILABLE",
        (),
        "三路探测均未发现占用。",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Read-only preflight check for work-item ID availability."
    )

    parser.add_argument(
        "--work-item-id",
        required=True,
        help="Work-item ID, e.g. AID-2026-982",
    )
    parser.add_argument(
        "--repository",
        required=True,
        help="Repository identity, e.g. oahcom/AiMemoryBrainArchitecture",
    )
    parser.add_argument(
        "--remote",
        default="origin",
        help="Git remote name or URL (default: origin)",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path.cwd(),
        help="Local Git worktree root (default: current directory)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit one JSON result line.",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not AID_RE.fullmatch(args.work_item_id):
        parser.error("--work-item-id must match AID-YYYY-NNN")

    if not REPOSITORY_RE.fullmatch(args.repository):
        parser.error("--repository must match owner/repo")

    if not args.remote.strip():
        parser.error("--remote must not be empty")

    repo_root = args.repo_root.resolve()

    remote_probe = probe_remote_claim_ref(
        args.remote,
        args.work_item_id,
        cwd=repo_root,
    )

    tree_probe = probe_tree(
        repo_root,
        args.work_item_id,
    )

    index_probe = probe_index(
        repo_root,
        args.work_item_id,
    )

    result = verdict(
        remote_probe,
        tree_probe,
        index_probe,
    )

    payload = {
        "status": result.status,
        "reasons": list(result.reasons),
        "repository": args.repository,
        "work_item_id": args.work_item_id,
        "message": result.message,
    }

    if args.json:
        print(json.dumps(payload, ensure_ascii=False))
    else:
        reason_text = ",".join(result.reasons) if result.reasons else "-"
        print(f"RESULT\t{result.status}\t{reason_text}")
        print(f"结论：{result.status}，{result.message}")

    if result.status == "AVAILABLE":
        return 0

    if result.status == "TAKEN":
        return 3

    return 2


if __name__ == "__main__":
    sys.exit(main())
