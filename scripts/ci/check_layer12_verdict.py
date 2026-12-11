#!/usr/bin/env python3
"""Layer-12 three-axis verdict, AV-01..AV-06 anti-vacuous & DST provenance gate.

Enforces the machine-verifiable Layer-12 contract defined in:
- 13-engineering-decisions/layer-12-testing-and-acceptance-governance.md
- 00-governance/schemas/verification-evidence-envelope.schema.yaml
- 13-engineering-decisions/core-invariants-formal-verification-and-dst-contract.md

Exit codes:
    0  PASS      Envelope / DST provenance valid and consistent.
    1  FAIL      Execution recorded FAIL or invariant violation.
    2  BLOCKED   Any AV-01..AV-06 redline violated, UNKNOWN/non-40-hex SHA,
                 stale spec SHA, or invalid Dual-Key PROVEN promotion.
    3  ERROR     Malformed input or unreadable file.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_BLOCKED = 2
EXIT_ERROR = 3

HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
INVARIANT_RE = re.compile(r"^I-(0[1-9]|1[0-9]|2[0-4])$")

AXIS_1_VALUES = frozenset({"TO_VALIDATE", "DESIGN_FROZEN"})
AXIS_2_VALUES = frozenset({"NOT_RUN", "BLOCKED", "FAIL", "PASS"})
AXIS_3_VALUES = frozenset({"UNVERIFIED", "TESTED", "DST_CHECKED", "PROVEN"})

AV_KEYS = (
    "AV-01_nonzero_executed_tests",
    "AV-02_zero_skipped_tests",
    "AV-03_exact_40hex_commit_sha",
    "AV-04_assertions_negative_and_reachability_witnesses",
    "AV-05_no_production_boundary_bypass",
    "AV-06_spec_commit_sha_fresh",
)

DST_PROVENANCE_KEYS = (
    "commit_sha",
    "dst_seed_u64",
    "fault_profile_id",
    "invariant_suite_version",
    "trace_digest_sha256",
    "replay_cmd",
)


def _is_nonempty_str(val: Any) -> bool:
    return isinstance(val, str) and bool(val.strip())


def _is_nonneg_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool) and val >= 0


def validate_dst_provenance(envelope: dict[str, Any]) -> list[str]:
    """Validate DST seed & environment provenance fields (SLSA v1.2 aligned)."""
    errors: list[str] = []
    if not isinstance(envelope, dict):
        return ["DST provenance must be a JSON/YAML object"]

    for key in DST_PROVENANCE_KEYS:
        if key not in envelope:
            errors.append(f"DST provenance missing required field: {key}")

    commit_sha = envelope.get("commit_sha")
    if not isinstance(commit_sha, str) or not HEX40_RE.fullmatch(commit_sha):
        errors.append(
            f"AV-03 violation: DST commit_sha must be 40-char lowercase hex (got {commit_sha!r})"
        )

    seed = envelope.get("dst_seed_u64")
    if not _is_nonneg_int(seed) or seed >= (1 << 64):
        errors.append(
            f"DST provenance dst_seed_u64 must be uint64 in [0, 2^64) (got {seed!r})"
        )

    if not _is_nonempty_str(envelope.get("fault_profile_id")):
        errors.append("DST provenance fault_profile_id must be a non-empty string")

    if not _is_nonempty_str(envelope.get("invariant_suite_version")):
        errors.append("DST provenance invariant_suite_version must be a non-empty string")

    digest = envelope.get("trace_digest_sha256")
    if not isinstance(digest, str) or not HEX64_RE.fullmatch(digest):
        errors.append(
            f"DST provenance trace_digest_sha256 must be 64-char hex (got {digest!r})"
        )

    if not _is_nonempty_str(envelope.get("replay_cmd")):
        errors.append("DST provenance replay_cmd must be a non-empty string")

    return errors


def evaluate_layer12_evidence(evidence: dict[str, Any]) -> tuple[int, str, list[str]]:
    """Evaluate a Layer-12 evidence object and return (exit_code, effective_axis_2, violations)."""
    if not isinstance(evidence, dict):
        return EXIT_ERROR, "BLOCKED", ["layer12_evidence must be an object"]

    violations: list[str] = []
    blocked_reasons: list[str] = []

    subject_sha = evidence.get("subject_commit_sha")
    spec_sha = evidence.get("spec_commit_sha")
    if not isinstance(subject_sha, str) or not HEX40_RE.fullmatch(subject_sha):
        blocked_reasons.append(
            f"AV-03: subject_commit_sha must be 40-char lowercase hex, not {subject_sha!r}"
        )
    if not isinstance(spec_sha, str) or not HEX40_RE.fullmatch(spec_sha):
        blocked_reasons.append(
            f"AV-06: spec_commit_sha must be 40-char lowercase hex, not {spec_sha!r}"
        )

    invariants = evidence.get("target_invariants")
    if not isinstance(invariants, list) or not invariants:
        violations.append("target_invariants must be a non-empty list")
    elif any(not isinstance(inv, str) or not INVARIANT_RE.fullmatch(inv) for inv in invariants):
        violations.append("target_invariants must contain only I-01..I-24")

    if evidence.get("redaction_verified") is not True:
        blocked_reasons.append("Layer-11 redaction_verified must be true")

    axes = evidence.get("axis_verdicts")
    if not isinstance(axes, dict):
        return EXIT_ERROR, "BLOCKED", ["axis_verdicts must be an object"]

    a1 = axes.get("axis_1_spec_readiness")
    a2 = axes.get("axis_2_execution_integrity")
    a3 = axes.get("axis_3_proof_depth")
    if a1 not in AXIS_1_VALUES:
        violations.append(f"invalid axis_1_spec_readiness: {a1!r}")
    if a2 not in AXIS_2_VALUES:
        violations.append(f"invalid axis_2_execution_integrity: {a2!r}")
    if a3 not in AXIS_3_VALUES:
        violations.append(f"invalid axis_3_proof_depth: {a3!r}")
    if violations:
        return EXIT_ERROR, "BLOCKED", violations

    av = evidence.get("anti_vacuous_checks")
    metrics = evidence.get("execution_metrics")
    if not isinstance(av, dict) or not isinstance(metrics, dict):
        return EXIT_ERROR, "BLOCKED", ["anti_vacuous_checks and execution_metrics must be objects"]

    for key in AV_KEYS:
        if av.get(key) is not True:
            blocked_reasons.append(f"anti-vacuous check failed: {key}={av.get(key)!r}")

    executed = metrics.get("executed_test_count")
    skipped = metrics.get("skipped_test_count")
    assertions = metrics.get("assertion_count")
    neg_w = metrics.get("negative_witness_count")
    reach_w = metrics.get("reachability_witness_count")
    bypass = metrics.get("production_boundary_bypass_detected")
    spec_fresh = metrics.get("spec_sha_fresh")

    if not _is_nonneg_int(executed) or executed < 1:
        blocked_reasons.append(f"AV-01: executed_test_count={executed!r} must be >= 1")
    if not _is_nonneg_int(skipped) or skipped != 0:
        blocked_reasons.append(f"AV-02: skipped_test_count={skipped!r} must be == 0")
    if not _is_nonneg_int(assertions) or assertions < 1:
        blocked_reasons.append(f"AV-04: assertion_count={assertions!r} must be >= 1")
    if not _is_nonneg_int(neg_w) or neg_w < 1:
        blocked_reasons.append(f"AV-04: negative_witness_count={neg_w!r} must be >= 1")
    if not _is_nonneg_int(reach_w) or reach_w < 1:
        blocked_reasons.append(f"AV-04: reachability_witness_count={reach_w!r} must be >= 1")
    if bypass is not False:
        blocked_reasons.append("AV-05: production_boundary_bypass_detected must be false")
    if spec_fresh is not True:
        blocked_reasons.append("AV-06: spec_sha_fresh must be true")

    dst_prov = evidence.get("dst_provenance")
    if dst_prov is not None:
        for err in validate_dst_provenance(dst_prov):
            blocked_reasons.append(err)
        if isinstance(dst_prov, dict) and isinstance(subject_sha, str) and dst_prov.get("commit_sha") != subject_sha:
            blocked_reasons.append("DST provenance commit_sha does not match subject_commit_sha")

    if a3 == "PROVEN":
        if a1 != "DESIGN_FROZEN":
            blocked_reasons.append("Axis 3 PROVEN requires Axis 1 DESIGN_FROZEN")
        if a2 != "PASS":
            blocked_reasons.append("Axis 3 PROVEN requires Axis 2 PASS")
        formal = evidence.get("formal_proof_ref")
        dst_sim = evidence.get("dst_simulation_ref")
        if not isinstance(formal, dict) or formal.get("counterexample_count") != 0 or not _is_nonneg_int(formal.get("reachability_properties_witnessed")) or formal.get("reachability_properties_witnessed", 0) < 1:
            blocked_reasons.append("Axis 3 PROVEN requires formal_proof_ref with 0 counterexamples and >=1 reachability witness")
        if not isinstance(dst_sim, dict) or dst_sim.get("invariant_violation_count") != 0 or not _is_nonneg_int(dst_sim.get("reachability_witness_count")) or dst_sim.get("reachability_witness_count", 0) < 1:
            blocked_reasons.append("Axis 3 PROVEN requires dst_simulation_ref with 0 violations and >=1 reachability witness")

    if a2 == "FAIL":
        return EXIT_FAIL, "FAIL", blocked_reasons or ["axis_2_execution_integrity is FAIL"]

    if blocked_reasons or a2 == "BLOCKED":
        return EXIT_BLOCKED, "BLOCKED", blocked_reasons or ["axis_2_execution_integrity is BLOCKED"]

    if a2 == "NOT_RUN":
        return EXIT_BLOCKED, "NOT_RUN", ["axis_2_execution_integrity is NOT_RUN"]

    return EXIT_PASS, "PASS", []


def _sample_evidence() -> dict[str, Any]:
    sha = "a" * 40
    return {
        "subject_commit_sha": sha,
        "spec_commit_sha": sha,
        "target_invariants": ["I-07", "I-10"],
        "redaction_verified": True,
        "axis_verdicts": {
            "axis_1_spec_readiness": "DESIGN_FROZEN",
            "axis_2_execution_integrity": "PASS",
            "axis_3_proof_depth": "PROVEN",
        },
        "anti_vacuous_checks": {k: True for k in AV_KEYS},
        "execution_metrics": {
            "executed_test_count": 12,
            "skipped_test_count": 0,
            "assertion_count": 24,
            "negative_witness_count": 3,
            "reachability_witness_count": 2,
            "production_boundary_bypass_detected": False,
            "spec_sha_fresh": True,
        },
        "formal_proof_ref": {
            "tool": "Quint",
            "spec_path": "13-engineering-decisions/core-invariants-formal-verification-and-dst-contract.md",
            "spec_blob_sha": "b" * 40,
            "counterexample_count": 0,
            "reachability_properties_witnessed": 2,
        },
        "dst_simulation_ref": {
            "harness": "dst-harness",
            "seed_range": "0..1000",
            "fault_profiles": ["crash_mid_purge"],
            "invariant_violation_count": 0,
            "reachability_witness_count": 2,
        },
        "dst_provenance": {
            "commit_sha": sha,
            "dst_seed_u64": 42,
            "fault_profile_id": "crash_mid_purge",
            "invariant_suite_version": "v3.0.0",
            "trace_digest_sha256": "c" * 64,
            "replay_cmd": "cargo test --test dst_replay -- --seed 42",
        },
    }


def self_test() -> int:
    """Run built-in positive and negative anti-vacuous self-tests."""
    base = _sample_evidence()
    code, axis2, errs = evaluate_layer12_evidence(base)
    if code != EXIT_PASS or axis2 != "PASS" or errs:
        print(f"SELF-TEST FAIL (valid): code={code} axis2={axis2} errs={errs}", file=sys.stderr)
        return 1

    # Negative 1: UNKNOWN commit SHA -> BLOCKED (2)
    bad_sha = _sample_evidence()
    bad_sha["subject_commit_sha"] = "UNKNOWN"
    code, axis2, _ = evaluate_layer12_evidence(bad_sha)
    if code != EXIT_BLOCKED or axis2 != "BLOCKED":
        print("SELF-TEST FAIL (UNKNOWN sha did not block)", file=sys.stderr)
        return 1

    # Negative 2: AV-01 0 executed tests -> BLOCKED (2)
    zero_tests = _sample_evidence()
    zero_tests["execution_metrics"]["executed_test_count"] = 0
    code, axis2, _ = evaluate_layer12_evidence(zero_tests)
    if code != EXIT_BLOCKED or axis2 != "BLOCKED":
        print("SELF-TEST FAIL (0 executed tests did not block)", file=sys.stderr)
        return 1

    # Negative 3: PROVEN without formal_proof_ref -> BLOCKED (2)
    no_formal = _sample_evidence()
    no_formal["formal_proof_ref"] = None
    code, axis2, _ = evaluate_layer12_evidence(no_formal)
    if code != EXIT_BLOCKED or axis2 != "BLOCKED":
        print("SELF-TEST FAIL (PROVEN without formal_proof_ref did not block)", file=sys.stderr)
        return 1

    print("LAYER12 VERDICT SELF-TEST: PASS (4/4 checks)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Layer-12 verdict & DST provenance.")
    parser.add_argument("--evidence", type=Path, help="Path to JSON evidence envelope.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-tests.")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.evidence:
        parser.error("either --evidence or --self-test is required")
    try:
        payload = json.loads(args.evidence.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot read evidence {args.evidence}: {exc}", file=sys.stderr)
        return EXIT_ERROR

    evidence = payload.get("statement", {}).get("predicate", {}).get("layer12_evidence", payload)
    code, axis2, reasons = evaluate_layer12_evidence(evidence)
    for reason in reasons:
        print(f"LAYER12 [{axis2}]: {reason}", file=sys.stderr)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
