#!/usr/bin/env python3
"""Layer-12 three-axis RT verdict v2 helpers and ledger freshness checks (#3328)."""

from __future__ import annotations

import argparse
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

try:
    from rt_gates_provenance import (
        CommitShaResolutionError,
        resolve_commit_sha_strict,
        validate_commit_sha,
    )
except ImportError:  # pragma: no cover
    from scripts.ci.rt_gates_provenance import (
        CommitShaResolutionError,
        resolve_commit_sha_strict,
        validate_commit_sha,
    )

VERDICT_SCHEMA_VERSION = 2
DEFAULT_LEDGER_RELPATH = "13-engineering-decisions/rt-evidence-ledger.md"
EXPECTED_RT_GATE_IDS: frozenset[str] = frozenset(
    f"RT-{idx:02d}" for idx in range(1, 21)
)

RT_SCOPE_PREFIXES: tuple[str, ...] = (
    "scripts/ci/check_rt_",
    "scripts/ci/rt_",
    "scripts/ci/test_rt_",
    "scripts/ci/test_check_rt_",
    "scripts/check_required_contexts_merge_group.py",
    "scripts/check_declared_check_contexts.py",
    "scripts/check_governance_operation_traceability.py",
    "scripts/check_traceability.py",
    "scripts/traceability_helpers.py",
    "scripts/test_check_traceability.py",
    "scripts/gov_doc_fail_closed.py",
    "scripts/check_document_management.py",
    "tests/test_ac3_fail_closed_fixtures.py",
    "scripts/test_check_required_contexts_merge_group.py",
    "scripts/test_check_declared_check_contexts.py",
    "tests/test_check_governance_operation_traceability.py",
    "scripts/run_gate_mutation_suite.py",
    "tests/merge_group/",
    "scripts/ci/schemas/rt_verdict_v2.schema.json",
    "benchmarks/brain-bench/",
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
        normalized_ledger = Path(ledger_relpath).as_posix().lstrip("./")
        rt_changed = [
            path
            for path in changed
            if path != normalized_ledger
            and any(path.startswith(pfx) for pfx in RT_SCOPE_PREFIXES)
        ]
        if rt_changed:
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


def _safe_nonbool_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int) and value >= 0:
        return value
    return None


def compute_three_axis_verdict(
    results: Any,
    counts: Any,
    *,
    head_sha: str | None,
    ledger_sha: str | None,
    freshness: str,
    freshness_reason: str = "",
    strict_unverified: bool = True,
    allow_stale_ledger: bool = False,
    require_full_rt_suite: bool = True,
    dst_provenance: Any = None,
    spec_commit_sha: str | None = None,
    expected_spec_sha: str | None = None,
    require_spec_binding: bool = True,
) -> tuple[int, dict[str, Any]]:
    """Compute fail-closed release verdict, reconciled process exit code, and rt_verdict_v2 payload."""
    normalized_head_sha: str | None = None
    invalid_head_sha = False
    if head_sha is None:
        invalid_head_sha = True
    else:
        try:
            candidate_sha = validate_commit_sha(head_sha)
            if candidate_sha == "0" * 40:
                invalid_head_sha = True
            else:
                normalized_head_sha = candidate_sha
        except CommitShaResolutionError:
            invalid_head_sha = True

    normalized_ledger_sha: str | None = None
    invalid_ledger_sha = False
    if ledger_sha is None:
        invalid_ledger_sha = True
    else:
        try:
            normalized_ledger_sha = validate_commit_sha(ledger_sha)
        except CommitShaResolutionError:
            invalid_ledger_sha = True

    invalid_dst_provenance = False
    dst_provenance_reason = ""
    normalized_dst_provenance: dict[str, Any] | None = None
    if dst_provenance is not None:
        if not isinstance(dst_provenance, dict):
            invalid_dst_provenance = True
            dst_provenance_reason = "dst_provenance must be a mapping (fail-closed)"
        else:
            raw_dst_sha = dst_provenance.get("commit_sha")
            try:
                dst_sha = validate_commit_sha(raw_dst_sha)
            except CommitShaResolutionError:
                invalid_dst_provenance = True
                dst_provenance_reason = f"dst_provenance.commit_sha missing or invalid: {raw_dst_sha!r} (fail-closed)"
            else:
                if normalized_head_sha is None or dst_sha != normalized_head_sha:
                    invalid_dst_provenance = True
                    dst_provenance_reason = (
                        f"dst_provenance.commit_sha ({dst_sha[:12]}) does not match "
                        f"HEAD commit_sha ({(normalized_head_sha or 'none')[:12]}) (fail-closed)"
                    )
                else:
                    normalized_dst_provenance = dict(dst_provenance)
                    normalized_dst_provenance["commit_sha"] = dst_sha

    invalid_spec_binding = False
    spec_binding_reason = ""
    if require_spec_binding or expected_spec_sha is not None or spec_commit_sha is not None:
        try:
            norm_expected_spec = validate_commit_sha(expected_spec_sha)
            norm_spec_sha = validate_commit_sha(spec_commit_sha)
        except CommitShaResolutionError as exc:
            invalid_spec_binding = True
            spec_binding_reason = f"spec_commit_sha/expected_spec_sha missing or invalid (fail-closed): {exc}"
        else:
            if norm_spec_sha != norm_expected_spec:
                invalid_spec_binding = True
                spec_binding_reason = (
                    f"spec_commit_sha ({norm_spec_sha[:12]}) does not match "
                    f"expected_spec_sha ({norm_expected_spec[:12]}) (fail-closed)"
                )

    invalid_provenance_sha = invalid_head_sha or invalid_ledger_sha or invalid_dst_provenance or invalid_spec_binding
    effective_freshness = FRESHNESS_STALE if invalid_provenance_sha else freshness
    effective_freshness_reason = freshness_reason
    if invalid_head_sha and not effective_freshness_reason:
        effective_freshness_reason = "HEAD commit SHA unresolvable or invalid (fail-closed)"
    elif invalid_ledger_sha and not effective_freshness_reason:
        effective_freshness_reason = "ledger baseline SHA missing or invalid (fail-closed)"
    elif invalid_dst_provenance:
        effective_freshness_reason = dst_provenance_reason
    elif invalid_spec_binding:
        effective_freshness_reason = spec_binding_reason

    malformed_input = not isinstance(results, list) or not isinstance(counts, dict)
    gates_payload: list[dict[str, Any]] = []
    actual_pass = 0
    actual_fail = 0
    actual_unverified = 0
    seen_gate_ids: set[str] = set()
    duplicate_gate_ids = False

    if isinstance(results, list):
        for idx, item in enumerate(results):
            if not isinstance(item, dict):
                malformed_input = True
                actual_unverified += 1
                gates_payload.append(
                    {
                        "id": f"malformed_gate_{idx}",
                        "state": "UNVERIFIED",
                        "claim_status": CLAIM_UNVERIFIED,
                        "reason": f"malformed gate entry type: {type(item).__name__}",
                    }
                )
                continue
            gate_id = item.get("id")
            gate_state = item.get("state")
            if not isinstance(gate_id, str) or not gate_id.strip():
                malformed_input = True
                actual_unverified += 1
                gates_payload.append(
                    {
                        "id": f"malformed_gate_{idx}",
                        "state": "UNVERIFIED",
                        "claim_status": CLAIM_UNVERIFIED,
                        "reason": "malformed gate entry: missing or non-string id",
                    }
                )
                continue
            if not isinstance(gate_state, str) or gate_state not in _STATE_TO_CLAIM:
                malformed_input = True
                actual_unverified += 1
                gates_payload.append(
                    {
                        "id": gate_id,
                        "state": "UNVERIFIED",
                        "claim_status": CLAIM_UNVERIFIED,
                        "reason": f"malformed gate entry: invalid state {gate_state!r}",
                    }
                )
                continue
            if gate_state == "PASS":
                actual_pass += 1
            elif gate_state == "FAIL":
                actual_fail += 1
            else:
                actual_unverified += 1
            if gate_id in seen_gate_ids:
                duplicate_gate_ids = True
            seen_gate_ids.add(gate_id)
            reason_val = item.get("reason")
            gates_payload.append(
                {
                    "id": gate_id,
                    "state": gate_state,
                    "claim_status": _STATE_TO_CLAIM.get(gate_state, CLAIM_UNVERIFIED),
                    "reason": reason_val if isinstance(reason_val, str) and reason_val else "no reason recorded",
                }
            )
    else:
        gates_payload.append(
            {
                "id": "malformed_results",
                "state": "UNVERIFIED",
                "claim_status": CLAIM_UNVERIFIED,
                "reason": f"malformed results type: {type(results).__name__}",
            }
        )

    c_pass = _safe_nonbool_int(counts.get("PASS", 0)) if isinstance(counts, dict) else None
    c_fail = _safe_nonbool_int(counts.get("FAIL", 0)) if isinstance(counts, dict) else None
    c_unv = _safe_nonbool_int(counts.get("UNVERIFIED", 0)) if isinstance(counts, dict) else None
    c_unexp = _safe_nonbool_int(counts.get("unexpected_unverified", 0)) if isinstance(counts, dict) else None
    if c_pass is None or c_fail is None or c_unv is None or c_unexp is None:
        malformed_input = True
    pass_count = c_pass if c_pass is not None else 0
    fail_count = c_fail if c_fail is not None else 0
    unverified_count = c_unv if c_unv is not None else 0
    unexpected_unverified = c_unexp if c_unexp is not None else 0

    empty_results = isinstance(results, list) and len(results) == 0
    incomplete_rt_suite = require_full_rt_suite and (seen_gate_ids != EXPECTED_RT_GATE_IDS)
    counts_mismatch = (
        pass_count != actual_pass
        or fail_count != actual_fail
        or unverified_count != actual_unverified
    )

    if malformed_input or invalid_provenance_sha or duplicate_gate_ids:
        claim_status = CLAIM_UNVERIFIED
        gate_action = ACTION_BLOCK_RELEASE
        exit_code = EXIT_UNVERIFIED
    elif fail_count > 0 or actual_fail > 0:
        claim_status = CLAIM_FALSIFIED
        gate_action = ACTION_FAIL
        exit_code = EXIT_FAIL
    elif unexpected_unverified > 0:
        claim_status = CLAIM_UNVERIFIED
        gate_action = ACTION_FAIL
        exit_code = EXIT_FAIL
    elif empty_results or counts_mismatch or incomplete_rt_suite:
        claim_status = CLAIM_UNVERIFIED
        gate_action = ACTION_BLOCK_RELEASE
        exit_code = EXIT_UNVERIFIED
    elif counts.get("UNVERIFIED", 0) > 0:
        claim_status = CLAIM_UNVERIFIED
        gate_action = ACTION_BLOCK_RELEASE
        exit_code = EXIT_UNVERIFIED
    elif effective_freshness != FRESHNESS_FRESH:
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
    elif (
        malformed_input
        or invalid_provenance_sha
        or duplicate_gate_ids
        or empty_results
        or counts_mismatch
        or incomplete_rt_suite
    ):
        process_exit_code = EXIT_UNVERIFIED
        effective_ci_action = ACTION_BLOCK_RELEASE
    elif effective_freshness != FRESHNESS_FRESH and not allow_stale_ledger:
        process_exit_code = EXIT_UNVERIFIED
        effective_ci_action = ACTION_BLOCK_RELEASE
    elif counts.get("UNVERIFIED", 0) > 0 and strict_unverified:
        process_exit_code = EXIT_UNVERIFIED
        effective_ci_action = ACTION_BLOCK_RELEASE
    elif exit_code == EXIT_PASS:
        process_exit_code = EXIT_PASS
        effective_ci_action = ACTION_PASS
    elif effective_freshness != FRESHNESS_FRESH:
        process_exit_code = EXIT_PASS
        effective_ci_action = "ALLOW_STALE_LEDGER"
    else:
        process_exit_code = EXIT_PASS
        effective_ci_action = "ALLOW_EXPECTED_UNVERIFIED"

    payload: dict[str, Any] = {
        "schema_version": VERDICT_SCHEMA_VERSION,
        "commit_sha": normalized_head_sha,
        "ledger_baseline_sha": normalized_ledger_sha,
        "generated_at": (
            datetime.datetime.now(datetime.timezone.utc)
            .replace(microsecond=0)
            .isoformat()
            .replace("+00:00", "Z")
        ),
        "claim_status": claim_status,
        "evidence_freshness": effective_freshness,
        "gate_action": gate_action,
        "exit_code": exit_code,
        "process_exit_code": process_exit_code,
        "ci_policy": {
            "strict_unverified": bool(strict_unverified),
            "allow_stale_ledger": bool(allow_stale_ledger),
            "effective_ci_action": effective_ci_action,
        },
        "freshness_reason": effective_freshness_reason,
        "summary": {
            "pass": pass_count,
            "fail": fail_count,
            "unverified": unverified_count,
            "unexpected_unverified": unexpected_unverified,
        },
        "gates": gates_payload,
    }
    if normalized_dst_provenance is not None:
        payload["dst_provenance"] = normalized_dst_provenance
    return process_exit_code, payload


def write_verdict_v2(path: Path, payload: dict[str, Any]) -> None:
    """Write three-axis v2 verdict JSON to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for standalone Layer-12 three-axis RT verdict v2 evaluation."""
    parser = argparse.ArgumentParser(
        description="Compute Layer-12 three-axis RT verdict v2 and check RT ledger freshness (fail-closed)."
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="Repository root directory.",
    )
    parser.add_argument(
        "--ledger",
        default=DEFAULT_LEDGER_RELPATH,
        help="Relative path to RT evidence ledger.",
    )
    parser.add_argument(
        "--results-json",
        type=Path,
        default=None,
        help="Optional JSON file containing {'results': [...], 'counts': {...}}.",
    )
    parser.add_argument(
        "--verdict-out",
        type=Path,
        default=None,
        help="Optional output path for rt_verdict_v2 JSON.",
    )
    parser.add_argument(
        "--allow-unchanged-rt-ancestor",
        action="store_true",
        help="Treat ancestor ledger SHA as FRESH when no RT-scoped paths changed.",
    )
    parser.add_argument(
        "--allow-stale-ledger",
        action="store_true",
        help="Record STALE in verdict payload without blocking process exit code.",
    )
    parser.add_argument(
        "--no-strict-unverified",
        action="store_true",
        help="Do not fail-closed with exit code 2 on expected UNVERIFIED counts.",
    )
    parser.add_argument(
        "--expected-spec-sha",
        default=None,
        help="Expected 40-hex normative spec commit SHA to bind against results JSON spec_commit_sha (required unless --allow-unbound-spec-sha).",
    )
    parser.add_argument(
        "--allow-unbound-spec-sha",
        action="store_true",
        help="Explicitly skip fail-closed external --expected-spec-sha binding (for structural/local testing only).",
    )
    args = parser.parse_args(argv)

    results: Any = []
    counts: Any = {"PASS": 0, "FAIL": 0, "UNVERIFIED": 0, "unexpected_unverified": 0}
    dst_provenance: Any = None
    spec_commit_sha: str | None = None
    if args.results_json is not None:
        try:
            raw = json.loads(args.results_json.read_text(encoding="utf-8"))
        except Exception:
            raw = None
        if isinstance(raw, dict):
            results = raw.get("results", [])
            dst_provenance = raw.get("dst_provenance")
            raw_spec = raw.get("spec_commit_sha")
            spec_commit_sha = raw_spec if isinstance(raw_spec, str) else None
            raw_counts = raw.get("counts", {})
            if isinstance(raw_counts, dict):
                counts.update(raw_counts)
            else:
                counts = raw_counts
        else:
            results = raw

    freshness, head_sha, ledger_sha, reason = check_ledger_freshness(
        args.repo_root,
        ledger_relpath=args.ledger,
        allow_ancestor_when_rt_unchanged=args.allow_unchanged_rt_ancestor,
    )
    process_exit_code, payload = compute_three_axis_verdict(
        results,
        counts,
        head_sha=head_sha,
        ledger_sha=ledger_sha,
        freshness=freshness,
        freshness_reason=reason,
        strict_unverified=not args.no_strict_unverified,
        allow_stale_ledger=args.allow_stale_ledger,
        dst_provenance=dst_provenance,
        spec_commit_sha=spec_commit_sha,
        expected_spec_sha=args.expected_spec_sha,
        require_spec_binding=not args.allow_unbound_spec_sha,
    )
    if args.verdict_out is not None:
        write_verdict_v2(args.verdict_out, payload)
    print(
        f"claim_status={payload['claim_status']} "
        f"evidence_freshness={payload['evidence_freshness']} "
        f"gate_action={payload['gate_action']} "
        f"exit_code={payload['exit_code']} "
        f"process_exit_code={process_exit_code}"
    )
    return process_exit_code


if __name__ == "__main__":
    raise SystemExit(main())
