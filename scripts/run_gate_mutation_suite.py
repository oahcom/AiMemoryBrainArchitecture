#!/usr/bin/env python3
"""Anti-vacuous mutation test suite for core AMBA CI/governance gates.

Executes real source mutations in isolated temporary directories against:
1. scripts/ci/check_rt_contract.py
2. scripts/check_declared_check_contexts.py
3. scripts/check_required_contexts_merge_group.py
4. scripts/check_governance_operation_traceability.py
5. scripts/ci/check_layer12_verdict.py

Requires 100% mutation kill rate (killed == total and total > 0).
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class GateMutation:
    name: str
    source_rel: str
    test_rel: str
    extra_copies: tuple[str, ...]
    unittest_target: str
    anchor: str
    replacement: str


MUTATIONS: tuple[GateMutation, ...] = (
    GateMutation(
        name="RT_CONTRACT_UNVERIFIED_MUST_NOT_PASS",
        source_rel="scripts/ci/check_rt_contract.py",
        test_rel="scripts/ci/test_check_rt_contract.py",
        extra_copies=("scripts/ci/libtest_stdout_parser.py",),
        unittest_target="test_check_rt_contract.RtContractTests.test_only_unverified_returns_two",
        anchor='    if counts["UNVERIFIED"]:\n        return EXIT_UNVERIFIED, counts',
        replacement='    if counts["UNVERIFIED"]:\n        return EXIT_PASS, counts',
    ),
    GateMutation(
        name="DECLARED_CONTEXTS_SUBSET_VIOLATION",
        source_rel="scripts/check_declared_check_contexts.py",
        test_rel="scripts/test_check_declared_check_contexts.py",
        extra_copies=(),
        unittest_target="test_check_declared_check_contexts.DeclaredCheckContextsTest.test_violation_when_the_platform_requires_more_than_the_document",
        anchor="required_not_declared = sorted(set(protection) - set(contexts))",
        replacement="required_not_declared = []",
    ),
    GateMutation(
        name="MERGE_GROUP_AST_IF_FALSE_BYPASS",
        source_rel="scripts/check_required_contexts_merge_group.py",
        test_rel="scripts/test_check_required_contexts_merge_group.py",
        extra_copies=("scripts/check_declared_check_contexts.py",),
        unittest_target="test_check_required_contexts_merge_group.TestStandardizedWorkflowConcurrency.test_ast_catches_if_false_paths_bypass_and_invalid_yaml",
        anchor="        if _is_constant_false_if(job_cfg):\n            continue",
        replacement="        if False:\n            continue",
    ),
    GateMutation(
        name="GOV_OP_TRACEABILITY_UNASSIGNED_CHECK",
        source_rel="scripts/check_governance_operation_traceability.py",
        test_rel="tests/test_check_governance_operation_traceability.py",
        extra_copies=("scripts/gov_doc_fail_closed.py",),
        unittest_target="test_check_governance_operation_traceability.GovernanceTraceabilityTests.test_unassigned_role_is_open_finding",
        anchor="    return bool(UNASSIGNED_DECLARATION.search(value))",
        replacement="    return False",
    ),
    GateMutation(
        name="LAYER12_AV01_ZERO_TESTS_BLOCK",
        source_rel="scripts/ci/check_layer12_verdict.py",
        test_rel="scripts/ci/test_check_layer12_verdict.py",
        extra_copies=(),
        unittest_target="test_check_layer12_verdict.Layer12VerdictTests.test_av01_zero_executed_tests_blocks",
        anchor="    if not _is_nonneg_int(executed) or executed < 1:",
        replacement="    if False:",
    ),
)


def _execute_mutation(mutation: GateMutation, repo_root: Path) -> bool:
    src_path = repo_root / mutation.source_rel
    test_path = repo_root / mutation.test_rel
    original = src_path.read_text(encoding="utf-8")
    if original.count(mutation.anchor) != 1:
        raise RuntimeError(f"{mutation.name}: anchor not unique in {mutation.source_rel}")
    mutated = original.replace(mutation.anchor, mutation.replacement, 1)

    with tempfile.TemporaryDirectory(prefix="amba-gate-mut-") as tmp:
        tmp_root = Path(tmp)
        for rel in (mutation.source_rel, mutation.test_rel, *mutation.extra_copies):
            dst = tmp_root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(repo_root / rel, dst)

        test_dir = (tmp_root / mutation.test_rel).parent
        src_dir = (tmp_root / mutation.source_rel).parent
        env_pythonpath = f"{src_dir}:{tmp_root / 'scripts'}:{tmp_root}:{repo_root / 'scripts'}:{repo_root / 'scripts' / 'ci'}"
        cmd = [sys.executable, "-m", "unittest", mutation.unittest_target]
        env = {"PYTHONPATH": env_pythonpath, "PATH": "/usr/local/bin:/usr/bin:/bin"}

        baseline = subprocess.run(cmd, cwd=test_dir, env=env, text=True, capture_output=True)
        if baseline.returncode != 0:
            raise RuntimeError(
                f"{mutation.name}: baseline test failed (rc={baseline.returncode}):\n{baseline.stderr}"
            )

        (tmp_root / mutation.source_rel).write_text(mutated, encoding="utf-8")
        shutil.rmtree(src_dir / "__pycache__", ignore_errors=True)
        shutil.rmtree(test_dir / "__pycache__", ignore_errors=True)

        after = subprocess.run(cmd, cwd=test_dir, env=env, text=True, capture_output=True)
        return after.returncode != 0


def run_suite(repo_root: Path = REPO_ROOT) -> tuple[int, int]:
    killed = 0
    total = len(MUTATIONS)
    for mutation in MUTATIONS:
        was_killed = _execute_mutation(mutation, repo_root)
        status = "KILLED" if was_killed else "SURVIVED"
        print(f"[{status}] {mutation.name}")
        if was_killed:
            killed += 1
    print(f"GATE MUTATION SUITE: killed={killed}/{total}")
    return killed, total


def main() -> int:
    killed, total = run_suite()
    if total == 0 or killed != total:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
