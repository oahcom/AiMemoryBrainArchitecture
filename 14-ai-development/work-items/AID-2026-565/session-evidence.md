---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Local measurements and the pre-existing-failure comparison are coordinator-reported. The implementing platform session identifier was not supplied to this lane, and original platform-transmitted prompt bytes are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-565 Session Evidence

## Session role / use case

IMPLEMENTER — converge three gate false kills on one bounded branch: the repository-hygiene review-contract ratchet running over changes that touch no review-contract input, the required-context snapshot listing two contexts the platform does not require, and the claim-authority drift checker reporting whole-repository drift against changes that never touched a claim.

The implementing platform session identifier was not supplied to this lane; the manifest records `implementing_ai_session: NOT_RECORDED` and `session_reference_status: NOT_RECORDED`. No session identity is asserted here.

## Actual AI input

The task snapshot is recorded at `14-ai-development/work-items/AID-2026-565/prompt-v1.md` (SHA-256 `3fd3ae02991068a12a4e5810e250fc52ce7eb588006b4341e01ff5de1f714102`, 3105 bytes).

The authorized task required, in three parts:

1. `scripts/ci/check_repository_hygiene.py`: run `check_review_contract` only when a changed path is a work-item manifest or `REVIEW_BASELINE_PATH`; leave every other check unconditional. Extend the existing `scripts/test_check_repository_hygiene.py` with a `crates/**`-only case and a manifest-or-baseline case; do not add a new `test_*.py`.
2. `scripts/ci/config/main-required-contexts.json` and `14-ai-development/PR-GOVERNANCE-001.md`: remove `Session Evidence` and `Required context drift`; add nothing to `scripts/ci/baselines/required-context-drift-baseline.yaml`.
3. `scripts/ci/check_claim_authority_drift.py`: add a repeatable `--scope-work-item` that limits the PR verdict without changing the no-scope default; wire the call site so `pull_request` passes its declared Work Item ID, `merge_group` passes the union of member declarations, and an empty scope is passed explicitly rather than omitted.

Out of scope by instruction: `scripts/ci/check_base_branch_health.py`, every assertion in `scripts/check_session_evidence_workflow_shape.py`, new `test_*.py` files, new governance policy, new baseline entries, and any platform required-context change.

## AI-visible output

- `scripts/ci/check_repository_hygiene.py`: the ranged branch computes `git diff --name-only <base>...<head>` and runs the ratchet only when the changed set intersects `WORK_ITEM_MANIFEST_RE` or `REVIEW_BASELINE_PATH`.
- `scripts/test_check_repository_hygiene.py`: `test_crates_only_change_skips_the_review_ratchet` (base carries an unrecorded violation, head touches only `crates/`, exit 0 and no `review_contract_` line), `test_manifest_or_baseline_change_still_runs_the_review_ratchet` (manifest case: `review_contract_new_findings=1`; baseline case: `review_contract_baseline_growth=1`), and `test_absent_review_baseline_is_incomplete` now moves a manifest so the ratchet still runs.
- `scripts/ci/config/main-required-contexts.json`: `contexts` drops `Session Evidence` and `Required context drift` (23 → 21 entries, order otherwise unchanged).
- `14-ai-development/PR-GOVERNANCE-001.md`: the `declared-check-contexts` block drops the same two lines (24 → 22 entries).
- `scripts/ci/check_claim_authority_drift.py`: `--scope-work-item` (append, default `None`) and the filter applied to `drift` before the baseline/violation split.
- `scripts/ci/scope_claim_authority_drift.py`: reads `PR_BODY`, extracts the `Work Item ID:` declaration, and forwards `--scope-work-item` per ID, or `--scope-work-item ""` when the body declares none.
- `.github/workflows/claim-authority-drift.yml`: resolves the pull-request context, then runs the scoped wrapper — directly for `pull_request`, through `scripts/governance/merge_group/candidate.py --exec` for `merge_group`.

## Local execution evidence

### Repository hygiene self-check

```text
python scripts/test_check_repository_hygiene.py
Ran 141 tests in 278.029s
OK (skipped=1)
```

### Claim authority drift self-check

```text
python scripts/ci/test_check_claim_authority_drift.py
25/25 passed
```

### Required-context gates

```text
python scripts/ci/check_required_context_drift.py --offline
mode=absolute
source=offline
declared_only=Protection fingerprint
REQUIRED CONTEXT DRIFT: PASS      (exit 0)

python scripts/test_check_declared_check_contexts.py
Ran 19 tests in 0.129s
OK                                (exit 0)

python scripts/ci/test_check_required_context_drift.py
Ran 41 tests in 0.243s
OK                                (exit 0)
```

### Pre-existing platform observation (not caused by this change)

Running the two online gates against the live platform fails on both `main` at `d448fd6f6` and this branch, with the same root cause: the protection payload currently reports the required contexts `Architecture consistency`, `Protocol consistency`, and `rust-clippy`, which no workflow in this tree produces.

```text
python scripts/check_declared_check_contexts.py
CONTEXT COUNTS: declared=24 required=4 produced=78      (clean main)
CONTEXT COUNTS: declared=22 required=4 produced=78      (this branch)
required_not_declared=['Architecture consistency', 'Protocol consistency', 'rust-clippy']
DECLARED CHECK CONTEXTS: VIOLATION

python scripts/check_required_contexts_merge_group.py
REQUIRED CONTEXT MERGE_GROUP WIRING: FAIL (3 violation(s))
```

The measured difference between the two trees is only the declared count (24 → 22); the violation set is identical, so this repair does not address it and does not claim to.

## What this change does not claim

- No claim is made that the branch has merged or received independent review or Owner acceptance.
- The exact-Head CI result of the three claim-drift cases is not recorded here.
- The live platform required-context disagreement recorded above is left open; only the two snapshot entries named by the Owner were removed.
