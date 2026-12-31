#!/usr/bin/env python3
"""Fail-closed mutation testing suite for core CI meta-gates (#3328).

Copies each target gate module and its unit test dependencies into an isolated
temporary workspace, verifies the baseline test passes (rc=0), injects a real
source mutation (clearing __pycache__), and asserts the mutant is killed (rc!=0).

Exits 0 iff at least one mutant executed and kill rate is 100% (survived == 0).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence

REPO_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class MutantSpec:
    """One deterministic source mutation against a core CI meta-gate."""

    mutant_id: str
    gate: str
    target_relpath: str
    anchor: str
    replacement: str
    support_files: tuple[str, ...]
    test_target: str
    cwd_relpath: str = "scripts"
    pythonpath_relpaths: tuple[str, ...] = ("scripts", "scripts/ci")


@dataclass
class MutantOutcome:
    """Execution result for a single mutant."""

    mutant_id: str
    gate: str
    baseline_rc: int
    mutated_rc: int
    killed: bool
    detail: str


DEFAULT_MUTANTS: tuple[MutantSpec, ...] = (
    MutantSpec(
        mutant_id="M01-rt-contract-stale-ledger-bypass",
        gate="check_rt_contract",
        target_relpath="scripts/ci/rt_verdict_v2.py",
        anchor="        if not allow_ancestor_when_rt_unchanged:",
        replacement="        if False:",
        support_files=(
            "scripts/ci/rt_verdict_v2.py",
            "scripts/ci/rt_gates_provenance.py",
            "tests/merge_group/test_rt_verdict_v2_and_provenance.py",
        ),
        test_target=(
            "test_rt_verdict_v2_and_provenance."
            "RtVerdictV2AndProvenanceTests."
            "test_check_ledger_freshness_stale_when_sha_lags"
        ),
        cwd_relpath="tests/merge_group",
        pythonpath_relpaths=("scripts/ci", "tests/merge_group"),
    ),
    MutantSpec(
        mutant_id="M02-rt-contract-unverified-exit-zero",
        gate="check_rt_contract",
        target_relpath="scripts/ci/rt_verdict_v2.py",
        anchor=(
            '    elif counts.get("UNVERIFIED", 0) > 0 and strict_unverified:\n'
            '        process_exit_code = EXIT_UNVERIFIED'
        ),
        replacement=(
            '    elif counts.get("UNVERIFIED", 0) > 0 and strict_unverified:\n'
            '        process_exit_code = EXIT_PASS'
        ),
        support_files=(
            "scripts/ci/rt_verdict_v2.py",
            "scripts/ci/rt_gates_provenance.py",
            "tests/merge_group/test_rt_verdict_v2_and_provenance.py",
        ),
        test_target=(
            "test_rt_verdict_v2_and_provenance."
            "RtVerdictV2AndProvenanceTests."
            "test_compute_three_axis_verdict_fail_closed_exit_codes"
        ),
        cwd_relpath="tests/merge_group",
        pythonpath_relpaths=("scripts/ci", "tests/merge_group"),
    ),
    MutantSpec(
        mutant_id="M03-rt-contract-unknown-sha-allowed",
        gate="check_rt_contract",
        target_relpath="scripts/ci/rt_gates_provenance.py",
        anchor=(
            '    if not cleaned or cleaned.upper() == UNKNOWN_COMMIT_SHA:\n'
            '        raise CommitShaResolutionError(\n'
            '            "UNKNOWN commit SHA is forbidden; fail-closed provenance requires a concrete Git HEAD SHA"\n'
            '        )'
        ),
        replacement=(
            '    if not cleaned or cleaned.upper() == UNKNOWN_COMMIT_SHA:\n'
            '        return UNKNOWN_COMMIT_SHA'
        ),
        support_files=(
            "scripts/ci/rt_gates_provenance.py",
            "scripts/ci/rt_verdict_v2.py",
            "tests/merge_group/test_rt_verdict_v2_and_provenance.py",
        ),
        test_target=(
            "test_rt_verdict_v2_and_provenance."
            "RtVerdictV2AndProvenanceTests."
            "test_provenance_rejects_unknown_and_non_hex_sha"
        ),
        cwd_relpath="tests/merge_group",
        pythonpath_relpaths=("scripts/ci", "tests/merge_group"),
    ),
    MutantSpec(
        mutant_id="M14-rt-contract-incomplete-suite-bypass",
        gate="check_rt_contract",
        target_relpath="scripts/ci/rt_verdict_v2.py",
        anchor="    incomplete_rt_suite = require_full_rt_suite and (seen_gate_ids != EXPECTED_RT_GATE_IDS)",
        replacement="    incomplete_rt_suite = False",
        support_files=(
            "scripts/ci/rt_verdict_v2.py",
            "scripts/ci/rt_gates_provenance.py",
            "scripts/ci/schemas/rt_verdict_v2.schema.json",
            "tests/merge_group/test_rt_verdict_v2_and_provenance.py",
        ),
        test_target=(
            "test_rt_verdict_v2_and_provenance."
            "RtVerdictV2AndProvenanceTests."
            "test_incomplete_rt_suite_fails_closed_and_schema_rejects_partial_pass"
        ),
        cwd_relpath="tests/merge_group",
        pythonpath_relpaths=("scripts/ci", "tests/merge_group"),
    ),
    MutantSpec(
        mutant_id="M04-merge-group-paths-bypass-disabled",
        gate="check_required_contexts_merge_group",
        target_relpath="scripts/check_required_contexts_merge_group.py",
        anchor='        if isinstance(cfg, dict) and ("paths" in cfg or "paths-ignore" in cfg):',
        replacement="        if False:",
        support_files=(
            "scripts/check_required_contexts_merge_group.py",
            "scripts/check_declared_check_contexts.py",
            "scripts/test_check_required_contexts_merge_group.py",
            "scripts/test_merge_group_meta_gate_regressions.py",
        ),
        test_target=(
            "test_merge_group_meta_gate_regressions."
            "MergeGroupMetaGateRegressions."
            "test_pull_request_paths_bypass_is_rejected"
        ),
        cwd_relpath="scripts",
        pythonpath_relpaths=("scripts",),
    ),
    MutantSpec(
        mutant_id="M05-merge-group-const-false-if-disabled",
        gate="check_required_contexts_merge_group",
        target_relpath="scripts/check_required_contexts_merge_group.py",
        anchor="    return not _gha_truthy(folded)",
        replacement="    return False",
        support_files=(
            "scripts/check_required_contexts_merge_group.py",
            "scripts/check_declared_check_contexts.py",
            "scripts/test_check_required_contexts_merge_group.py",
            "scripts/test_merge_group_meta_gate_regressions.py",
        ),
        test_target=(
            "test_merge_group_meta_gate_regressions."
            "MergeGroupMetaGateRegressions."
            "test_constant_false_if_is_rejected"
        ),
        cwd_relpath="scripts",
        pythonpath_relpaths=("scripts",),
    ),
    MutantSpec(
        mutant_id="M06-merge-group-dup-job-name-disabled",
        gate="check_required_contexts_merge_group",
        target_relpath="scripts/check_required_contexts_merge_group.py",
        anchor="                    if display_name in seen_display_names:",
        replacement="                    if False:",
        support_files=(
            "scripts/check_required_contexts_merge_group.py",
            "scripts/check_declared_check_contexts.py",
            "scripts/test_check_required_contexts_merge_group.py",
            "scripts/test_merge_group_meta_gate_regressions.py",
        ),
        test_target=(
            "test_merge_group_meta_gate_regressions."
            "MergeGroupMetaGateRegressions."
            "test_duplicate_job_display_name_is_rejected"
        ),
        cwd_relpath="scripts",
        pythonpath_relpaths=("scripts",),
    ),
    MutantSpec(
        mutant_id="M07-declared-contexts-main-diff-empty",
        gate="check_declared_check_contexts",
        target_relpath="scripts/check_declared_check_contexts.py",
        anchor="    required_not_declared = sorted(set(protection) - set(contexts))",
        replacement="    required_not_declared = []",
        support_files=(
            "scripts/check_declared_check_contexts.py",
            "scripts/test_check_declared_check_contexts.py",
        ),
        test_target=(
            "test_check_declared_check_contexts."
            "DeclaredCheckContextsTest."
            "test_violation_when_the_platform_requires_more_than_the_document"
        ),
        cwd_relpath="scripts",
        pythonpath_relpaths=("scripts",),
    ),
    MutantSpec(
        mutant_id="M08-declared-contexts-release-diff-empty",
        gate="check_declared_check_contexts",
        target_relpath="scripts/check_declared_check_contexts.py",
        anchor="    required_not_declared = sorted(set(branch_protection) - set(contexts))",
        replacement="    required_not_declared = []",
        support_files=(
            "scripts/check_declared_check_contexts.py",
            "scripts/test_check_declared_check_contexts.py",
        ),
        test_target=(
            "test_check_declared_check_contexts."
            "DeclaredCheckContextsTest."
            "test_release_branch_undocumented_context_is_violation"
        ),
        cwd_relpath="scripts",
        pythonpath_relpaths=("scripts",),
    ),
    MutantSpec(
        mutant_id="M09-gov-traceability-default-closure-false",
        gate="check_governance_operation_traceability",
        target_relpath="scripts/check_governance_operation_traceability.py",
        anchor="    require_group_closure: bool = True,",
        replacement="    require_group_closure: bool = False,",
        support_files=(
            "scripts/check_governance_operation_traceability.py",
            "scripts/gov_doc_fail_closed.py",
            "scripts/check_document_management.py",
            "tests/test_check_governance_operation_traceability.py",
        ),
        test_target=(
            "test_check_governance_operation_traceability."
            "GovernanceTraceabilityTests."
            "test_default_require_group_closure_is_true_and_fails_closed"
        ),
        cwd_relpath="tests",
        pythonpath_relpaths=("scripts", "tests"),
    ),
    MutantSpec(
        mutant_id="M10-gov-traceability-authority-collapse-disabled",
        gate="check_governance_operation_traceability",
        target_relpath="scripts/check_governance_operation_traceability.py",
        anchor="            if policy and canonical and policy.casefold() == canonical.casefold():",
        replacement="            if False:",
        support_files=(
            "scripts/check_governance_operation_traceability.py",
            "scripts/gov_doc_fail_closed.py",
            "scripts/check_document_management.py",
            "tests/test_check_governance_operation_traceability.py",
        ),
        test_target=(
            "test_check_governance_operation_traceability."
            "GovernanceTraceabilityTests."
            "test_policy_and_canonical_authority_cannot_be_collapsed"
        ),
        cwd_relpath="tests",
        pythonpath_relpaths=("scripts", "tests"),
    ),
    MutantSpec(
        mutant_id="M11-traceability-t01-duplicate-id-disabled",
        gate="check_traceability",
        target_relpath="scripts/check_traceability.py",
        anchor=(
            "        elif rid in seen:\n"
            '            reporter.error("T-01 duplicate requirement_id {}".format(rid))'
        ),
        replacement="        elif rid in seen:\n            pass",
        support_files=(
            "scripts/check_traceability.py",
            "scripts/traceability_helpers.py",
            "scripts/test_check_traceability.py",
        ),
        test_target=(
            "test_check_traceability."
            "TraceabilityTests."
            "test_t01_duplicate_requirement_id_fails"
        ),
        cwd_relpath="scripts",
        pythonpath_relpaths=("scripts",),
    ),
    MutantSpec(
        mutant_id="M12-bmcp-conformance-root-key-check-disabled",
        gate="bmcp-conformance",
        target_relpath="08-bmcp-protocol/scripts/check_version_release_policy.py",
        anchor='    if not _check_keys(policy, ROOT_KEYS, ROOT_KEYS, "policy", errors):',
        replacement="    if False:",
        support_files=(
            "08-bmcp-protocol/scripts/check_version_release_policy.py",
            "08-bmcp-protocol/scripts/version_release_policy_rules.py",
            "08-bmcp-protocol/tests/test_version_release_policy.py",
        ),
        test_target=(
            "test_version_release_policy."
            "VersionReleasePolicyTests."
            "test_unknown_top_level_key_fails"
        ),
        cwd_relpath="08-bmcp-protocol/tests",
        pythonpath_relpaths=("08-bmcp-protocol/scripts", "08-bmcp-protocol/tests"),
    ),
    MutantSpec(
        mutant_id="M13-gov-doc-fail-closed-missing-member-bypass",
        gate="gov_doc_fail_closed",
        target_relpath="scripts/gov_doc_fail_closed.py",
        anchor=(
            "        if not path.is_file():\n"
            "            errors.append(\n"
            '                f"FAIL_CLOSED: {relative}: registered document is missing "\n'
            '                "or is not a regular file"\n'
            "            )\n"
            "            continue"
        ),
        replacement="        if not path.is_file():\n            continue",
        support_files=(
            "scripts/gov_doc_fail_closed.py",
            "scripts/check_document_management.py",
            "scripts/check_owner_namespace_references.py",
            "scripts/check_governance_operation_traceability.py",
            "tests/test_ac3_fail_closed_fixtures.py",
            "00-governance/architecture-document-metadata.schema.yaml",
            "01-system-architecture/component-map.md",
            "01-system-architecture/responsibility-matrix.md",
            "docs/en/01-system-architecture/component-map.md",
            "docs/en/01-system-architecture/responsibility-matrix.md",
            "docs/zh-CN/01-system-architecture/component-map.md",
            "docs/zh-CN/01-system-architecture/responsibility-matrix.md",
            "01-system-architecture/component-interactions.md",
            "01-system-architecture/data-flows.md",
            "docs/en/01-system-architecture/component-interactions.md",
            "docs/en/01-system-architecture/data-flows.md",
            "docs/zh-CN/01-system-architecture/component-interactions.md",
            "docs/zh-CN/01-system-architecture/data-flows.md",
            "01-system-architecture/system-boundaries.md",
            "docs/en/01-system-architecture/system-boundaries.md",
            "docs/zh-CN/01-system-architecture/system-boundaries.md",
        ),
        test_target=(
            "test_ac3_fail_closed_fixtures."
            "FailClosedFixtureTests."
            "test_owner_namespace_missing_member_fails_closed"
        ),
        cwd_relpath="tests",
        pythonpath_relpaths=("scripts", "tests"),
    ),
)


def _clear_pycache(root: Path) -> None:
    for cache_dir in root.rglob("__pycache__"):
        shutil.rmtree(cache_dir, ignore_errors=True)


def run_mutant(spec: MutantSpec, repo_root: Path = REPO_ROOT) -> MutantOutcome:
    """Execute one mutant in an isolated temporary directory."""
    with tempfile.TemporaryDirectory(prefix="gate-mutation-") as raw_tmp:
        tmp_root = Path(raw_tmp)
        for rel in spec.support_files:
            src = repo_root / rel
            dst = tmp_root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)

        target_file = tmp_root / spec.target_relpath
        original = target_file.read_text(encoding="utf-8")
        occurrences = original.count(spec.anchor)
        if occurrences != 1:
            return MutantOutcome(
                mutant_id=spec.mutant_id,
                gate=spec.gate,
                baseline_rc=-1,
                mutated_rc=-1,
                killed=False,
                detail=f"mutation anchor expected 1 occurrence, found {occurrences}",
            )

        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        py_paths = [str(tmp_root / rel) for rel in spec.pythonpath_relpaths]
        py_paths.append(str(repo_root / "scripts"))
        env["PYTHONPATH"] = os.pathsep.join(py_paths)
        cmd = [sys.executable, "-m", "unittest", "-q", spec.test_target]
        cwd = tmp_root / spec.cwd_relpath

        before = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True)
        if before.returncode != 0:
            return MutantOutcome(
                mutant_id=spec.mutant_id,
                gate=spec.gate,
                baseline_rc=before.returncode,
                mutated_rc=-1,
                killed=False,
                detail=f"baseline test failed (rc={before.returncode}): {(before.stderr or before.stdout).strip()[:240]}",
            )

        mutated = original.replace(spec.anchor, spec.replacement, 1)
        target_file.write_text(mutated, encoding="utf-8")
        _clear_pycache(tmp_root)

        after = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True)
        killed = after.returncode != 0
        detail = "KILLED" if killed else "SURVIVED (test still returned 0)"
        return MutantOutcome(
            mutant_id=spec.mutant_id,
            gate=spec.gate,
            baseline_rc=before.returncode,
            mutated_rc=after.returncode,
            killed=killed,
            detail=detail,
        )


def run_suite(
    mutants: Sequence[MutantSpec] = DEFAULT_MUTANTS,
    repo_root: Path = REPO_ROOT,
) -> tuple[int, dict]:
    """Run all mutants and return (exit_code, summary_dict)."""
    outcomes = [run_mutant(spec, repo_root=repo_root) for spec in mutants]
    total = len(outcomes)
    killed = sum(1 for item in outcomes if item.killed)
    survived = total - killed
    kill_rate_pct = round((killed / total) * 100.0, 2) if total else 0.0
    summary = {
        "total_mutants": total,
        "killed": killed,
        "survived": survived,
        "kill_rate_pct": kill_rate_pct,
        "outcomes": [asdict(item) for item in outcomes],
    }
    exit_code = 0 if (total > 0 and survived == 0) else 1
    return exit_code, summary


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gate", action="append", help="Filter to specific gate name(s).")
    parser.add_argument("--json", action="store_true", help="Emit JSON report to stdout.")
    args = parser.parse_args(argv)

    selected = list(DEFAULT_MUTANTS)
    if args.gate:
        wanted = set(args.gate)
        selected = [spec for spec in selected if spec.gate in wanted]

    code, summary = run_suite(selected, repo_root=REPO_ROOT)
    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        for item in summary["outcomes"]:
            status = "KILLED" if item["killed"] else "SURVIVED"
            print(
                f"{status:8s} {item['mutant_id']} ({item['gate']}): "
                f"baseline_rc={item['baseline_rc']} mutated_rc={item['mutated_rc']} "
                f"- {item['detail']}"
            )
        print(
            f"GATE MUTATION SUITE: {'PASS' if code == 0 else 'FAIL'} "
            f"(killed={summary['killed']}/{summary['total_mutants']} "
            f"rate={summary['kill_rate_pct']}%)"
        )
    return code


if __name__ == "__main__":
    raise SystemExit(main())
