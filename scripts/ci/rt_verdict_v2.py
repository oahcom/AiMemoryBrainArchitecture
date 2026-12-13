#!/usr/bin/env python3
"""Layer-12 three-axis RT verdict v2 helpers and ledger freshness checks (#3328)."""

from __future__ import annotations

import datetime
import json
import re
import subprocess
from pathlib import Path
from typing import Any

from rt_gates_provenance import (
    CommitShaResolutionError,
    resolve_commit_sha_strict,
    validate_commit_sha,
)

VERDICT_SCHEMA_VERSION = 2
DEFAULT_LEDGER_RELPATH = "13-engineering-decisions/rt-evidence-ledger.md"
RT_SCOPE_PREFIXES: tuple[str, ...] = (
    "scripts/ci/check_rt_",
    "scripts/ci/rt_",
    "scripts/ci/test_rt_",
    "scripts/ci/test_check_rt_",
    "scripts/run_gate_mutation_suite.py",
    "tests/merge_group/",
    "scripts/ci/schemas/rt_verdict_v2.schema.json",
    "benchmarks/brain-bench/",
    ".github/workflows/arch-gates.yml",
    "13-engineering-decisions/rt-evidence-ledger",
    "crates/",
    "08-bmcp-protocol/",
)

CLAIM_VERIFIED = "VERIFIED"
CLAIM_UNVERIFIED = "UNVERIFIED"
CLAIM_FALSIFIED = "FALSIFIED"

FRESHNESS_FRESH = "FRESH"
FRESHNESS_STALE = "STALE"

ACTION_PASS = "PASS"
ACTION_BLOCK_RELEASE = "BLOCK_RELEASE"
ACTION_FAIL = "FAIL"

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_UNVERIFIED = 2

_LEDGER_BASELINE_RE = re.compile(
    r"(?:锚定基线\s*SHA|Anchored\s+baseline\s+SHA)[^0-9a-f`]*`([0-9a-f]{40})`",
    re.IGNORECASE,
)

_STATE_TO_CLAIM = {
    "PASS": CLAIM_VERIFIED,
    "UNVERIFIED": CLAIM_UNVERIFIED,
    "FAIL": CLAIM_FALSIFIED,
}


def extract_ledger_baseline_sha(ledger_path: Path) -> str | None:
    """Extract the 40-char anchored baseline SHA from the RT evidence ledger."""
    try:
        text = ledger_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    match = _LEDGER_BASELINE_RE.search(text)
    if not match:
        return None
    try:
        return validate_commit_sha(match.group(1))
    except CommitShaResolutionError:
        return None


def check_ledger_freshness(
    repo_root: Path,
    ledger_relpath: str = DEFAULT_LEDGER_RELPATH,
    *,
    allow_ancestor_when_rt_unchanged: bool = False,
) -> tuple[str, str | None, str | None, str]:
    """Compare anchored ledger SHA against current Git HEAD (fail-closed).

    Returns (evidence_freshness, head_sha, ledger_sha, reason).
    """
    root = Path(repo_root).resolve()
    ledger_path = root / ledger_relpath

    try:
        head_sha = resolve_commit_sha_strict(root)
    except CommitShaResolutionError as exc:
        return FRESHNESS_STALE, None, None, f"HEAD commit SHA unresolvable (fail-closed): {exc}"

    if not ledger_path.is_file():
        return FRESHNESS_STALE, head_sha, None, f"RT evidence ledger missing: {ledger_relpath}"

    ledger_sha = extract_ledger_baseline_sha(ledger_path)
    if ledger_sha is None:
        return (
            FRESHNESS_STALE,
            head_sha,
            None,
            f"RT evidence ledger has no valid 40-hex anchored baseline SHA: {ledger_relpath}",
        )

    if ledger_sha != head_sha:
        if not allow_ancestor_when_rt_unchanged:
            return (
                FRESHNESS_STALE,
                head_sha,
                ledger_sha,
                f"ledger baseline SHA {ledger_sha[:12]} lags behind HEAD {head_sha[:12]} (strict fail-closed)",
            )
        try:
            anc = subprocess.run(
                ["git", "merge-base", "--is-ancestor", ledger_sha, head_sha],
                cwd=str(root),
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            return (
                FRESHNESS_STALE,
                head_sha,
                ledger_sha,
                f"git ancestry check failed for {ledger_sha[:12]}..{head_sha[:12]} (fail-closed): {exc}",
            )
        if anc.returncode != 0:
            return (
                FRESHNESS_STALE,
                head_sha,
                ledger_sha,
                f"ledger baseline SHA {ledger_sha[:12]} is not an ancestor of HEAD {head_sha[:12]}",
            )
        try:
            diff = subprocess.run(
                ["git", "diff", "--name-only", f"{ledger_sha}..{head_sha}"],
                cwd=str(root),
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            return (
                FRESHNESS_STALE,
                head_sha,
                ledger_sha,
                f"git diff check failed for {ledger_sha[:12]}..{head_sha[:12]} (fail-closed): {exc}",
            )
        if diff.returncode != 0:
            return (
                FRESHNESS_STALE,
                head_sha,
                ledger_sha,
                f"git diff returned rc={diff.returncode} for {ledger_sha[:12]}..{head_sha[:12]} (fail-closed)",
            )
        changed = [line.strip() for line in diff.stdout.splitlines() if line.strip()]
        rt_changed = [
            path for path in changed if any(path.startswith(pfx) for pfx in RT_SCOPE_PREFIXES)
        ]
        if rt_changed:
            try:
                ledger_log = subprocess.run(
                    [
                        "git",
                        "log",
                        "-n",
                        "1",
                        "--format=%H",
                        f"{ledger_sha}..{head_sha}",
                        "--",
                        ledger_relpath,
                    ],
                    cwd=str(root),
                    capture_output=True,
                    text=True,
                    timeout=30,
                    check=False,
                )
                rt_log = subprocess.run(
                    [
                        "git",
                        "log",
                        "-n",
                        "1",
                        "--format=%H",
                        f"{ledger_sha}..{head_sha}",
                        "--",
                        *rt_changed,
                    ],
                    cwd=str(root),
                    capture_output=True,
                    text=True,
                    timeout=30,
                    check=False,
                )
            except (OSError, subprocess.SubprocessError) as exc:
                return (
                    FRESHNESS_STALE,
                    head_sha,
                    ledger_sha,
                    f"git log check failed for {ledger_sha[:12]}..{head_sha[:12]} (fail-closed): {exc}",
                )
            if ledger_log.returncode != 0 or rt_log.returncode != 0:
                return (
                    FRESHNESS_STALE,
                    head_sha,
                    ledger_sha,
                    f"git log returned non-zero for {ledger_sha[:12]}..{head_sha[:12]} (fail-closed)",
                )
            latest_ledger_commit = ledger_log.stdout.strip()
            latest_rt_commit = rt_log.stdout.strip()
            if latest_ledger_commit and latest_rt_commit:
                if latest_ledger_commit == latest_rt_commit:
                    return (
                        FRESHNESS_FRESH,
                        head_sha,
                        ledger_sha,
                        f"ledger {ledger_relpath} was updated alongside RT-scoped changes in {latest_ledger_commit[:12]}",
                    )
                try:
                    rt_before_ledger = subprocess.run(
                        [
                            "git",
                            "merge-base",
                            "--is-ancestor",
                            latest_rt_commit,
                            latest_ledger_commit,
                        ],
                        cwd=str(root),
                        capture_output=True,
                        text=True,
                        timeout=30,
                        check=False,
                    )
                except (OSError, subprocess.SubprocessError) as exc:
                    return (
                        FRESHNESS_STALE,
                        head_sha,
                        ledger_sha,
                        f"git ancestry check failed for RT vs ledger commits (fail-closed): {exc}",
                    )
                if rt_before_ledger.returncode == 0:
                    return (
                        FRESHNESS_FRESH,
                        head_sha,
                        ledger_sha,
                        f"ledger {ledger_relpath} commit {latest_ledger_commit[:12]} is at or after RT-scoped commit {latest_rt_commit[:12]}",
                    )
            sample = ", ".join(rt_changed[:3])
            return (
                FRESHNESS_STALE,
                head_sha,
                ledger_sha,
                f"RT-scoped path(s) changed since ledger baseline {ledger_sha[:12]}: {sample}",
            )
        return (
            FRESHNESS_FRESH,
            head_sha,
            ledger_sha,
            f"ledger baseline SHA {ledger_sha[:12]} is ancestor of HEAD {head_sha[:12]} with zero RT-scoped changes",
        )

    return FRESHNESS_FRESH, head_sha, ledger_sha, "ledger baseline SHA matches HEAD"


def compute_three_axis_verdict(
    results: list[dict[str, Any]],
    counts: dict[str, int],
    *,
    head_sha: str | None,
    ledger_sha: str | None,
    freshness: str,
    freshness_reason: str = "",
    strict_unverified: bool = True,
    allow_stale_ledger: bool = False,
) -> tuple[int, dict[str, Any]]:
    """Compute fail-closed release verdict, reconciled process exit code, and rt_verdict_v2 payload."""
    unexpected_unverified = int(counts.get("unexpected_unverified", 0))
    if counts.get("FAIL", 0) > 0:
        claim_status = CLAIM_FALSIFIED
        gate_action = ACTION_FAIL
        exit_code = EXIT_FAIL
    elif unexpected_unverified > 0:
        claim_status = CLAIM_UNVERIFIED
        gate_action = ACTION_FAIL
        exit_code = EXIT_FAIL
    elif counts.get("UNVERIFIED", 0) > 0:
        claim_status = CLAIM_UNVERIFIED
        gate_action = ACTION_BLOCK_RELEASE
        exit_code = EXIT_UNVERIFIED
    elif freshness != FRESHNESS_FRESH:
        claim_status = CLAIM_VERIFIED
        gate_action = ACTION_BLOCK_RELEASE
        exit_code = EXIT_UNVERIFIED
    else:
        claim_status = CLAIM_VERIFIED
        gate_action = ACTION_PASS
        exit_code = EXIT_PASS

    if exit_code == EXIT_FAIL:
        process_exit_code = EXIT_FAIL
        effective_ci_action = ACTION_FAIL
    elif freshness != FRESHNESS_FRESH and not allow_stale_ledger:
        process_exit_code = EXIT_UNVERIFIED
        effective_ci_action = ACTION_BLOCK_RELEASE
    elif counts.get("UNVERIFIED", 0) > 0 and strict_unverified:
        process_exit_code = EXIT_UNVERIFIED
        effective_ci_action = ACTION_BLOCK_RELEASE
    elif exit_code == EXIT_PASS:
        process_exit_code = EXIT_PASS
        effective_ci_action = ACTION_PASS
    elif freshness != FRESHNESS_FRESH:
        process_exit_code = EXIT_PASS
        effective_ci_action = "ALLOW_STALE_LEDGER"
    else:
        process_exit_code = EXIT_PASS
        effective_ci_action = "ALLOW_EXPECTED_UNVERIFIED"

    payload: dict[str, Any] = {
        "schema_version": VERDICT_SCHEMA_VERSION,
        "commit_sha": head_sha or ("0" * 40),
        "ledger_baseline_sha": ledger_sha,
        "generated_at": (
            datetime.datetime.now(datetime.timezone.utc)
            .replace(microsecond=0)
            .isoformat()
            .replace("+00:00", "Z")
        ),
        "claim_status": claim_status,
        "evidence_freshness": freshness,
        "gate_action": gate_action,
        "exit_code": exit_code,
        "process_exit_code": process_exit_code,
        "ci_policy": {
            "strict_unverified": bool(strict_unverified),
            "allow_stale_ledger": bool(allow_stale_ledger),
            "effective_ci_action": effective_ci_action,
        },
        "freshness_reason": freshness_reason,
        "summary": {
            "pass": int(counts.get("PASS", 0)),
            "fail": int(counts.get("FAIL", 0)),
            "unverified": int(counts.get("UNVERIFIED", 0)),
            "unexpected_unverified": unexpected_unverified,
        },
        "gates": [
            {
                "id": item["id"],
                "state": item["state"],
                "claim_status": _STATE_TO_CLAIM.get(item["state"], CLAIM_UNVERIFIED),
                "reason": item.get("reason") or "no reason recorded",
            }
            for item in results
        ],
    }
    return process_exit_code, payload


def write_verdict_v2(path: Path, payload: dict[str, Any]) -> None:
    """Write three-axis v2 verdict JSON to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
