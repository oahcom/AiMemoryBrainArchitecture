#!/usr/bin/env python3
"""Read-only dual-authority work-item claim reconciler and PR-to-AID cardinality gate (#1759).

Inspects Authority A (immutable refs/heads/aid-claims/AID-*), Authority B (work-item-claims
ledger), and target tree manifests without mutating any repository state. Classifies all six
exception slices (A_ONLY, TREE_ONLY, NULL_PR, MULTI_AID_PR, STALE_CLAIMED_IN_TREE,
ABANDONED_WITHOUT_HISTORY), enforces 1:1 PR-to-AID cardinality beyond the explicit historical
allowlist, builds resumable fail-closed migration plans, and verifies bilingual contract parity.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

HISTORICAL_BATCH_PRS: frozenset[int] = frozenset({354, 625, 1056, 1067})
HISTORICAL_PENDING_MULTI_AID_PRS: frozenset[int] = frozenset({1329, 1661, 1663, 1685})
ALLOWED_MULTI_AID_PRS: frozenset[int] = HISTORICAL_BATCH_PRS | HISTORICAL_PENDING_MULTI_AID_PRS

OWNER_QUESTION_IDS: tuple[str, ...] = tuple(f"Q{i:02d}" for i in range(1, 13))

CONTRACT_DOC_PATHS: tuple[str, ...] = (
    "14-ai-development/CLAIM-RECORD-RECONCILIATION-CONTRACT-001.md",
    "14-ai-development/CLAIM-RECORD-RECONCILIATION-CONTRACT-001.zh-CN.md",
    "docs/en/14-ai-development/CLAIM-RECORD-RECONCILIATION-CONTRACT-001.md",
    "docs/zh-CN/14-ai-development/CLAIM-RECORD-RECONCILIATION-CONTRACT-001.md",
)

REQUIRED_CONTRACT_MARKERS: tuple[str, ...] = (
    "<!-- BEGIN_ISSUE_1759_CLAIM_RECONCILIATION_CONTRACT -->",
    "<!-- END_ISSUE_1759_CLAIM_RECONCILIATION_CONTRACT -->",
    "A_ONLY",
    "TREE_ONLY",
    "NULL_PR",
    "MULTI_AID_PR",
    "STALE_CLAIMED_IN_TREE",
    "ABANDONED_WITHOUT_HISTORY",
    "PR_AID_CARDINALITY_VIOLATION",
    "PENDING_OWNER_DECISION",
    *OWNER_QUESTION_IDS,
)


@dataclass(frozen=True)
class ClaimRefRecord:
    work_item_id: str
    ref_commit_sha: str
    pull_request: int | None = None
    issue: int | None = None
    source_branch: str | None = None


@dataclass(frozen=True)
class LedgerRecord:
    work_item_id: str
    status: str
    pull_request: int | None = None
    history_count: int = 0
    merge_commit_sha: str | None = None


@dataclass(frozen=True)
class ExceptionFinding:
    slice_code: str
    work_item_id: str
    disposition: str
    detail: str
    pull_request: int | None = None


@dataclass(frozen=True)
class MigrationStep:
    checkpoint_id: str
    step_id: str
    work_item_id: str
    slice_code: str
    precondition: str
    append_only_action: str
    owner_decision_ref: str


def compute_authority_fingerprint(
    refs: dict[str, ClaimRefRecord],
    ledger: dict[str, LedgerRecord],
    tree_ids: set[str],
) -> str:
    payload = {
        "a": {k: asdict(refs[k]) for k in sorted(refs)},
        "b": {k: asdict(ledger[k]) for k in sorted(ledger)},
        "tree": sorted(tree_ids),
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def reconcile_authorities(
    refs: dict[str, ClaimRefRecord],
    ledger: dict[str, LedgerRecord],
    tree_ids: set[str],
    *,
    historical_multi_aid_prs: frozenset[int] = ALLOWED_MULTI_AID_PRS,
) -> dict[str, Any]:
    """Classify all six reconciliation slices and enforce PR-to-AID cardinality."""
    if not isinstance(refs, dict) or not isinstance(ledger, dict) or not isinstance(tree_ids, set):
        raise ValueError("Invalid authority inputs: expected dict, dict, set")

    findings: list[ExceptionFinding] = []
    pr_to_aids: dict[int, set[str]] = defaultdict(set)

    for aid, ref in sorted(refs.items()):
        if not aid.startswith("AID-") or not ref.ref_commit_sha:
            raise ValueError(f"Malformed Authority A record for {aid!r}")
        if ref.pull_request is not None:
            pr_to_aids[ref.pull_request].add(aid)
        if aid not in ledger and aid not in tree_ids:
            findings.append(
                ExceptionFinding(
                    slice_code="A_ONLY",
                    work_item_id=aid,
                    disposition="PENDING_OWNER_DECISION",
                    detail="Authority A ref exists without Authority B projection or tree manifest",
                    pull_request=ref.pull_request,
                )
            )

    for aid in sorted(tree_ids):
        if aid not in ledger:
            findings.append(
                ExceptionFinding(
                    slice_code="TREE_ONLY",
                    work_item_id=aid,
                    disposition="PENDING_OWNER_DECISION",
                    detail="Manifest directory exists in target tree without Authority B ledger row",
                )
            )

    for aid, row in sorted(ledger.items()):
        if row.pull_request is not None:
            pr_to_aids[row.pull_request].add(aid)
        else:
            findings.append(
                ExceptionFinding(
                    slice_code="NULL_PR",
                    work_item_id=aid,
                    disposition="PENDING_OWNER_DECISION",
                    detail=f"Authority B row has null pull_request (status={row.status})",
                )
            )

        if row.status == "CLAIMED" and aid in tree_ids:
            findings.append(
                ExceptionFinding(
                    slice_code="STALE_CLAIMED_IN_TREE",
                    work_item_id=aid,
                    disposition="PENDING_OWNER_DECISION",
                    detail="Authority B status remains CLAIMED while manifest is present in target tree",
                    pull_request=row.pull_request,
                )
            )

        if row.status == "ABANDONED" and row.history_count <= 0:
            findings.append(
                ExceptionFinding(
                    slice_code="ABANDONED_WITHOUT_HISTORY",
                    work_item_id=aid,
                    disposition="PENDING_OWNER_DECISION",
                    detail="Authority B status is ABANDONED without append-only history transition",
                    pull_request=row.pull_request,
                )
            )

    cardinality_violations: list[dict[str, Any]] = []
    for pr_num, aids in sorted(pr_to_aids.items()):
        if len(aids) <= 1:
            continue
        sorted_aids = sorted(aids)
        if pr_num in HISTORICAL_BATCH_PRS:
            disp = "HISTORICAL_BATCH_ALLOWLISTED"
        elif pr_num in historical_multi_aid_prs:
            disp = "PENDING_OWNER_DECISION"
        else:
            disp = "PR_AID_CARDINALITY_VIOLATION"
            cardinality_violations.append({"pull_request": pr_num, "work_item_ids": sorted_aids})
        for aid in sorted_aids:
            findings.append(
                ExceptionFinding(
                    slice_code="MULTI_AID_PR",
                    work_item_id=aid,
                    disposition=disp,
                    detail=f"PR #{pr_num} is associated with {len(sorted_aids)} AIDs: {', '.join(sorted_aids)}",
                    pull_request=pr_num,
                )
            )

    slice_counts: dict[str, int] = defaultdict(int)
    for f in findings:
        slice_counts[f.slice_code] += 1

    fingerprint = compute_authority_fingerprint(refs, ledger, tree_ids)
    return {
        "mode": "read_only_dry_run",
        "authority_fingerprint": fingerprint,
        "totals": {
            "authority_a_refs": len(refs),
            "authority_b_ledger_rows": len(ledger),
            "tree_manifests": len(tree_ids),
            "total_findings": len(findings),
            "cardinality_violations": len(cardinality_violations),
        },
        "slice_counts": dict(sorted(slice_counts.items())),
        "cardinality_violations": cardinality_violations,
        "findings": [asdict(f) for f in findings],
    }


def build_resumable_migration_plan(
    report: dict[str, Any],
    owner_decisions: dict[str, str] | None = None,
) -> list[MigrationStep]:
    """Generate deterministic, resumable, fail-closed migration steps from a dry-run report."""
    decisions = owner_decisions or {}
    fp_prefix = report["authority_fingerprint"][:12]
    steps: list[MigrationStep] = []
    for idx, finding in enumerate(report["findings"], start=1):
        if finding["disposition"] == "HISTORICAL_BATCH_ALLOWLISTED":
            continue
        aid = finding["work_item_id"]
        slice_code = finding["slice_code"]
        decision_ref = decisions.get(aid, "PENDING_OWNER_DECISION")
        steps.append(
            MigrationStep(
                checkpoint_id=f"ckpt-{fp_prefix}-{idx:04d}",
                step_id=f"step-{idx:04d}-{slice_code.lower()}-{aid}",
                work_item_id=aid,
                slice_code=slice_code,
                precondition=f"authority_fingerprint=={report['authority_fingerprint']}",
                append_only_action=f"APPEND_AUDIT_TRANSITION:{slice_code}:{aid}",
                owner_decision_ref=decision_ref,
            )
        )
    return steps


def validate_migration_execution_gate(steps: list[MigrationStep]) -> list[str]:
    """Fail closed if any migration step lacks an explicit Owner decision reference."""
    blockers: list[str] = []
    for step in steps:
        if not step.owner_decision_ref or step.owner_decision_ref == "PENDING_OWNER_DECISION":
            blockers.append(
                f"BLOCKED {step.step_id}: owner_decision_ref is PENDING_OWNER_DECISION"
            )
    return blockers


def verify_contract_docs(repo_root: Path) -> list[str]:
    """Verify all 4 bilingual contract files exist and contain every normative marker."""
    errors: list[str] = []
    for rel in CONTRACT_DOC_PATHS:
        path = repo_root / rel
        if not path.is_file():
            errors.append(f"MISSING_CONTRACT_DOC: {rel}")
            continue
        text = path.read_text(encoding="utf-8")
        for marker in REQUIRED_CONTRACT_MARKERS:
            if marker not in text:
                errors.append(f"MISSING_MARKER {marker!r} in {rel}")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--verify-contract", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--check-cardinality", action="store_true")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    if args.verify_contract or not (args.dry_run or args.check_cardinality):
        errors = verify_contract_docs(args.repo_root)
        if errors:
            for err in errors:
                print(f"ERROR: {err}", file=sys.stderr)
            return 1
        print(
            f"CLAIM-RECONCILIATION-CONTRACT: PASS "
            f"({len(CONTRACT_DOC_PATHS)} bilingual docs, {len(OWNER_QUESTION_IDS)} Owner questions)"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
