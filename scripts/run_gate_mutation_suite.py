#!/usr/bin/env python3
"""Layer-12 Anti-Vacuous CI Meta-Gate Mutation Suite (#3328).

Injects deterministic source mutations into core CI gate validators inside
isolated temporary workspaces and proves that each gate's test suite turns red
(100% mutation kill rate, executed > 0).

Covered core gate families:
  1. check_declared_check_contexts
  2. check_required_contexts_merge_group
  3. check_rt_contract
  4. check_rt_gates
  5. check_traceability
  6. check_governance_operation_traceability

Exit codes:
  0  PASS        executed > 0 and kill_rate == 100%
  1  FAIL        at least one mutant survived or baseline failed
  2  ERROR       invalid configuration, non-unique anchor, or zero executed
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Iterable, Sequence

REPO_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class MutationSpec:
    """Declarative specification for a single anti-vacuous gate mutant."""

    mutant_id: str
    gate: str
    description: str
    target_rel: str
    anchor: str
    replacement: str
    test_args: tuple[str, ...]
    cwd_rel: str = "."
    copy_paths: tuple[str, ...] = ("scripts",)
    symlink_repo_siblings: bool = False
    timeout_seconds: int = 120


@dataclass
class MutationResult:
    """Outcome of running baseline + mutated test command for one mutant."""

    mutant_id: str
    gate: str
    description: str
    target_rel: str
    status: str  # KILLED | SURVIVED | BASELINE_FAILED | ANCHOR_ERROR | TIMEOUT
    baseline_rc: int | None
    mutated_rc: int | None
    duration_ms: int
    detail: str = ""


DEFAULT_MUTATIONS: tuple[MutationSpec, ...] = (
    MutationSpec(
        mutant_id="declared-ctx-01-required-minus-declared-empty",
        gate="check_declared_check_contexts",
        description="Force required_not_declared empty so undocumented required contexts pass",
        target_rel="scripts/check_declared_check_contexts.py",
        anchor="required_not_declared = sorted(set(protection) - set(contexts))",
        replacement="required_not_declared = []",
        test_args=(
            "-m",
            "unittest",
            "-v",
            "test_check_declared_check_contexts.DeclaredCheckContextsTest."
            "test_violation_when_the_platform_requires_more_than_the_document",
        ),
        cwd_rel="scripts",
        copy_paths=(
            "scripts/check_declared_check_contexts.py",
            "scripts/test_check_declared_check_contexts.py",
        ),
    ),
    MutationSpec(
        mutant_id="declared-ctx-02-incomplete-returns-zero",
        gate="check_declared_check_contexts",
        description="Change INCOMPLETE exception return 2 to 0 (vacuous pass on API failure)",
        target_rel="scripts/check_declared_check_contexts.py",
        anchor=(
            '                f"{type(error).__name__}: {error}",\n'
            "                file=sys.stderr,\n"
            "            )\n"
            "            return 2\n"
        ),
        replacement=(
            '                f"{type(error).__name__}: {error}",\n'
            "                file=sys.stderr,\n"
            "            )\n"
            "            return 0\n"
        ),
        test_args=(
            "-m",
            "unittest",
            "-v",
            "test_check_declared_check_contexts.DeclaredCheckContextsTest."
            "test_incomplete_when_the_payload_cannot_be_read",
        ),
        cwd_rel="scripts",
        copy_paths=(
            "scripts/check_declared_check_contexts.py",
            "scripts/test_check_declared_check_contexts.py",
        ),
    ),
    MutationSpec(
        mutant_id="merge-group-01-constant-false-if-bypass",
        gate="check_required_contexts_merge_group",
        description="Disable AST constant-false `if:` detection on required-context jobs",
        target_rel="scripts/check_required_contexts_merge_group.py",
        anchor="if self.job is not None and is_constant_false_if(self.job.if_expr):",
        replacement="if False and self.job is not None and is_constant_false_if(self.job.if_expr):",
        test_args=(
            "-m",
            "unittest",
            "-v",
            "test_check_required_contexts_merge_group.GateTest."
            "test_constant_false_if_condition_is_rejected",
        ),
        cwd_rel="scripts",
        copy_paths=(
            "scripts/check_declared_check_contexts.py",
            "scripts/check_required_contexts_merge_group.py",
            "scripts/test_check_required_contexts_merge_group.py",
        ),
    ),
    MutationSpec(
        mutant_id="merge-group-02-pr-paths-bypass",
        gate="check_required_contexts_merge_group",
        description="Disable AST `pull_request.paths` silent-skip detection",
        target_rel="scripts/check_required_contexts_merge_group.py",
        anchor="if self.ast.pr_paths_line is not None:",
        replacement="if False and self.ast.pr_paths_line is not None:",
        test_args=(
            "-m",
            "unittest",
            "-v",
            "test_check_required_contexts_merge_group.GateTest."
            "test_pull_request_paths_bypass_is_rejected",
        ),
        cwd_rel="scripts",
        copy_paths=(
            "scripts/check_declared_check_contexts.py",
            "scripts/check_required_contexts_merge_group.py",
            "scripts/test_check_required_contexts_merge_group.py",
        ),
    ),
    MutationSpec(
        mutant_id="merge-group-03-release-branch-exclusion-bypass",
        gate="check_required_contexts_merge_group",
        description="Disable `release/*` branch exclusion check on `pull_request` triggers",
        target_rel="scripts/check_required_contexts_merge_group.py",
        anchor="if self.ast.pr_excludes_release_line is not None:",
        replacement="if False and self.ast.pr_excludes_release_line is not None:",
        test_args=(
            "-m",
            "unittest",
            "-v",
            "test_check_required_contexts_merge_group.GateTest."
            "test_pull_request_branches_excluding_release_is_rejected",
        ),
        cwd_rel="scripts",
        copy_paths=(
            "scripts/check_declared_check_contexts.py",
            "scripts/check_required_contexts_merge_group.py",
            "scripts/test_check_required_contexts_merge_group.py",
        ),
    ),
    MutationSpec(
        mutant_id="rt-contract-01-fail-returns-pass",
        gate="check_rt_contract",
        description="Return EXIT_PASS even when RT contract reports FAIL or unexpected_unverified",
        target_rel="scripts/ci/check_rt_contract.py",
        anchor=(
            '    if counts["FAIL"] or counts["unexpected_unverified"]:\n'
            "        return EXIT_FAIL, counts"
        ),
        replacement=(
            '    if counts["FAIL"] or counts["unexpected_unverified"]:\n'
            "        return EXIT_PASS, counts"
        ),
        test_args=(
            "-m",
            "pytest",
            "-q",
            "scripts/ci/test_check_rt_contract.py",
        ),
        cwd_rel=".",
        copy_paths=(
            "scripts/ci/check_rt_contract.py",
            "scripts/ci/libtest_stdout_parser.py",
            "scripts/ci/rt_contract.json",
            "scripts/ci/test_check_rt_contract.py",
        ),
    ),
    MutationSpec(
        mutant_id="rt-gates-01-state-exit-code-always-ok",
        gate="check_rt_gates",
        description="Force state_exit_code to return EXIT_OK even when gates FAILED or PATH_MISSING",
        target_rel="scripts/ci/rt_gates/evaluation.py",
        anchor=(
            "    for state, code in EXIT_CODE_BY_STATE:\n"
            "        if counts[state.lower()]:\n"
            "            return code"
        ),
        replacement=(
            "    for state, code in EXIT_CODE_BY_STATE:\n"
            "        if counts[state.lower()]:\n"
            "            return EXIT_OK"
        ),
        test_args=(
            "-m",
            "pytest",
            "-q",
            "scripts/ci/test_check_rt_gates.py",
            "-k",
            "test_real_failing_test_is_failed_and_exits_three",
        ),
        cwd_rel=".",
        copy_paths=(
            "scripts/ci/check_rt_gates.py",
            "scripts/ci/libtest_stdout_parser.py",
            "scripts/ci/rt_gates",
            "scripts/ci/rt_gates.json",
            "scripts/ci/test_check_rt_gates.py",
        ),
    ),
    MutationSpec(
        mutant_id="traceability-01-drop-error-increment",
        gate="check_traceability",
        description="Stop incrementing Reporter.errors so traceability violations pass vacuously",
        target_rel="scripts/check_traceability.py",
        anchor="        self.errors += 1\n        if path:",
        replacement="        if path:",
        test_args=(
            "-m",
            "pytest",
            "-q",
            "scripts/test_check_traceability_rules.py",
        ),
        cwd_rel=".",
        copy_paths=(
            "scripts/check_traceability.py",
            "scripts/traceability_helpers.py",
            "scripts/test_check_traceability.py",
            "scripts/test_check_traceability_rules.py",
        ),
    ),
    MutationSpec(
        mutant_id="gov-op-traceability-01-unassigned-always-false",
        gate="check_governance_operation_traceability",
        description="Force is_unassigned() to return False so NOT_ASSIGNED rows pass vacuously",
        target_rel="scripts/check_governance_operation_traceability.py",
        anchor="return bool(UNASSIGNED_DECLARATION.search(value))",
        replacement="return False",
        test_args=(
            "-m",
            "pytest",
            "-q",
            "tests/test_check_governance_operation_traceability.py",
        ),
        cwd_rel=".",
        copy_paths=(
            "scripts",
            "tests/test_check_governance_operation_traceability.py",
        ),
        symlink_repo_siblings=True,
    ),
)


def _ignore_bytecode(_directory: str, entries: list[str]) -> set[str]:
    return {
        name for name in entries if name == "__pycache__" or name.endswith(".pyc")
    }


def _stage_workspace(repo_root: Path, dst_root: Path, copy_paths: Sequence[str]) -> None:
    for rel in copy_paths:
        src = repo_root / rel
        dst = dst_root / rel
        if not src.exists():
            continue
        if src.is_dir():
            shutil.copytree(src, dst, ignore=_ignore_bytecode, dirs_exist_ok=True)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)


def _purge_pycache(root: Path) -> None:
    for cache_dir in root.rglob("__pycache__"):
        if cache_dir.is_dir():
            shutil.rmtree(cache_dir, ignore_errors=True)


def run_mutant(
    spec: MutationSpec,
    repo_root: Path = REPO_ROOT,
    python_executable: str = sys.executable,
) -> MutationResult:
    """Execute one baseline + mutated test cycle in an isolated temp workspace."""
    started = time.monotonic()
    target_src_path = repo_root / spec.target_rel
    if not target_src_path.is_file():
        return MutationResult(
            mutant_id=spec.mutant_id,
            gate=spec.gate,
            description=spec.description,
            target_rel=spec.target_rel,
            status="ANCHOR_ERROR",
            baseline_rc=None,
            mutated_rc=None,
            duration_ms=int((time.monotonic() - started) * 1000),
            detail=f"target file not found: {spec.target_rel}",
        )

    original_source = target_src_path.read_text(encoding="utf-8")
    anchor_count = original_source.count(spec.anchor)
    if anchor_count != 1:
        return MutationResult(
            mutant_id=spec.mutant_id,
            gate=spec.gate,
            description=spec.description,
            target_rel=spec.target_rel,
            status="ANCHOR_ERROR",
            baseline_rc=None,
            mutated_rc=None,
            duration_ms=int((time.monotonic() - started) * 1000),
            detail=f"anchor expected count=1, found count={anchor_count}",
        )

    mutated_source = original_source.replace(spec.anchor, spec.replacement, 1)
    if mutated_source == original_source:
        return MutationResult(
            mutant_id=spec.mutant_id,
            gate=spec.gate,
            description=spec.description,
            target_rel=spec.target_rel,
            status="ANCHOR_ERROR",
            baseline_rc=None,
            mutated_rc=None,
            duration_ms=int((time.monotonic() - started) * 1000),
            detail="mutated source is identical to original source",
        )

    command = [python_executable, *spec.test_args]
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    with tempfile.TemporaryDirectory(prefix=f"gate-mutant-{spec.mutant_id}-") as tmp:
        tmp_root = Path(tmp)
        _stage_workspace(repo_root, tmp_root, spec.copy_paths)
        if spec.symlink_repo_siblings:
            for entry in repo_root.iterdir():
                if entry.name == ".git":
                    continue
                link_dst = tmp_root / entry.name
                if not link_dst.exists():
                    link_dst.symlink_to(entry)
        target_tmp = tmp_root / spec.target_rel
        target_tmp.parent.mkdir(parents=True, exist_ok=True)
        target_tmp.write_text(original_source, encoding="utf-8")
        run_cwd = tmp_root / spec.cwd_rel

        try:
            baseline = subprocess.run(
                command,
                cwd=str(run_cwd),
                env=env,
                text=True,
                capture_output=True,
                timeout=spec.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return MutationResult(
                mutant_id=spec.mutant_id,
                gate=spec.gate,
                description=spec.description,
                target_rel=spec.target_rel,
                status="TIMEOUT",
                baseline_rc=None,
                mutated_rc=None,
                duration_ms=int((time.monotonic() - started) * 1000),
                detail=f"baseline test timed out after {spec.timeout_seconds}s",
            )

        if baseline.returncode != 0:
            tail = "\n".join((baseline.stdout + "\n" + baseline.stderr).splitlines()[-10:])
            return MutationResult(
                mutant_id=spec.mutant_id,
                gate=spec.gate,
                description=spec.description,
                target_rel=spec.target_rel,
                status="BASELINE_FAILED",
                baseline_rc=baseline.returncode,
                mutated_rc=None,
                duration_ms=int((time.monotonic() - started) * 1000),
                detail=tail,
            )

        target_tmp.write_text(mutated_source, encoding="utf-8")
        _purge_pycache(tmp_root)

        try:
            mutated = subprocess.run(
                command,
                cwd=str(run_cwd),
                env=env,
                text=True,
                capture_output=True,
                timeout=spec.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return MutationResult(
                mutant_id=spec.mutant_id,
                gate=spec.gate,
                description=spec.description,
                target_rel=spec.target_rel,
                status="TIMEOUT",
                baseline_rc=baseline.returncode,
                mutated_rc=None,
                duration_ms=int((time.monotonic() - started) * 1000),
                detail=f"mutated test timed out after {spec.timeout_seconds}s",
            )

        elapsed_ms = int((time.monotonic() - started) * 1000)
        if mutated.returncode == 0:
            return MutationResult(
                mutant_id=spec.mutant_id,
                gate=spec.gate,
                description=spec.description,
                target_rel=spec.target_rel,
                status="SURVIVED",
                baseline_rc=baseline.returncode,
                mutated_rc=0,
                duration_ms=elapsed_ms,
                detail="mutation survived: test exited 0 against mutated gate",
            )

        return MutationResult(
            mutant_id=spec.mutant_id,
            gate=spec.gate,
            description=spec.description,
            target_rel=spec.target_rel,
            status="KILLED",
            baseline_rc=baseline.returncode,
            mutated_rc=mutated.returncode,
            duration_ms=elapsed_ms,
        )


def select_mutations(
    specs: Sequence[MutationSpec],
    gates: Iterable[str] | None = None,
) -> list[MutationSpec]:
    """Filter mutation specs by gate name (case-sensitive)."""
    gate_set = {g.strip() for g in (gates or []) if g.strip()}
    if not gate_set:
        return list(specs)
    return [spec for spec in specs if spec.gate in gate_set]


def run_suite(
    specs: Sequence[MutationSpec] = DEFAULT_MUTATIONS,
    *,
    repo_root: Path = REPO_ROOT,
    gates: Iterable[str] | None = None,
    python_executable: str = sys.executable,
) -> dict[str, object]:
    """Run all selected mutants and return a structured summary report."""
    selected = select_mutations(specs, gates=gates)
    results = [
        run_mutant(spec, repo_root=repo_root, python_executable=python_executable)
        for spec in selected
    ]
    executed = len(results)
    killed = sum(1 for item in results if item.status == "KILLED")
    survived = sum(1 for item in results if item.status == "SURVIVED")
    errors = sum(
        1
        for item in results
        if item.status in {"BASELINE_FAILED", "ANCHOR_ERROR", "TIMEOUT"}
    )
    kill_rate = (killed / executed) if executed > 0 else 0.0
    if executed == 0:
        status = "ERROR_ZERO_EXECUTED"
        exit_code = 2
    elif errors > 0 and killed + survived == 0:
        status = "ERROR"
        exit_code = 2
    elif killed == executed:
        status = "PASS"
        exit_code = 0
    else:
        status = "FAIL"
        exit_code = 1

    return {
        "status": status,
        "exit_code": exit_code,
        "executed": executed,
        "killed": killed,
        "survived": survived,
        "errors": errors,
        "kill_rate": round(kill_rate, 4),
        "gates_covered": sorted({item.gate for item in results}),
        "results": [asdict(item) for item in results],
    }


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Layer-12 anti-vacuous CI meta-gate mutation test suite."
    )
    parser.add_argument(
        "--gate",
        action="append",
        default=[],
        help="Run only mutants for the named gate (repeatable).",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=REPO_ROOT,
        help="Repository root directory.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit machine-readable JSON summary to stdout.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        dest="list_only",
        help="List registered mutants and exit 0.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    if args.list_only:
        selected = select_mutations(DEFAULT_MUTATIONS, gates=args.gate)
        for spec in selected:
            print(f"{spec.mutant_id}\t{spec.gate}\t{spec.target_rel}")
        return 0

    report = run_suite(
        DEFAULT_MUTATIONS,
        repo_root=args.repo_root.resolve(),
        gates=args.gate,
    )
    if args.as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        for item in report["results"]:
            print(
                f"[{item['status']:15s}] {item['mutant_id']} "
                f"(gate={item['gate']}, baseline_rc={item['baseline_rc']}, "
                f"mutated_rc={item['mutated_rc']}, {item['duration_ms']}ms)"
            )
            if item["detail"]:
                print(f"    detail: {item['detail']}")
        pct = float(report["kill_rate"]) * 100.0
        print(
            f"GATE MUTATION SUITE: {report['status']} "
            f"(killed={report['killed']}/{report['executed']}, "
            f"survived={report['survived']}, errors={report['errors']}, "
            f"kill_rate={pct:.1f}%)"
        )
    return int(report["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
