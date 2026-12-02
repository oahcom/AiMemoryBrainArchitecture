# AID-2026-565 Task Snapshot — Scope the review-contract ratchet and converge two gate false kills

Repository: `oahcom/AiMemoryBrainArchitecture`
Lane: M20
Branch: `fix/m20-review-ratchet-scope`
Date: 2026-12-01
Implementing session: this executor session (`NOT_RECORDED` in the manifest; the platform session identifier was not supplied to this lane).

## Assignment (delegated by the Owner session)

The Owner已裁定「允许 1 个严格限界的门禁 defect-fix PR」for lane M20: the repository-hygiene review-contract ratchet must stop failing pull requests that touch neither a work-item manifest nor the review baseline, and two further gate false kills (required-context drift and claim-authority drift) must be converged in the same pull request.

## Change 1 — review-contract ratchet scope

`scripts/ci/check_repository_hygiene.py`, in `main()`: before running `check_review_contract`, compute the changed paths with `git diff --name-only <base>...<head>` and run the ratchet only when at least one changed path is a work-item manifest (`WORK_ITEM_MANIFEST_RE`) or `REVIEW_BASELINE_PATH`.

Every other check (prohibited paths, index membership, manifest consistency, new-file admission, line endings, test reachability) keeps running unconditionally.

Test requirement: no new `test_*.py` file; extend `scripts/test_check_repository_hygiene.py` with

1. a pure `crates/**.rs` change that does not run the ratchet, and
2. a change to `14-ai-development/work-items/*/manifest.yaml` or `scripts/ci/baselines/review-contract.txt` that still runs it and keeps the existing failure behaviour.

## Change 2 — required-context drift snapshot and declaration

Defect: `extra_in_snapshot: Session Evidence` and `extra_in_snapshot: Required context drift` — the snapshot disagrees with the platform's required-context set. Fix the snapshot and the §7 declaration; do not add debt to `scripts/ci/baselines/required-context-drift-baseline.yaml`.

- `scripts/ci/config/main-required-contexts.json`: remove `Session Evidence` and `Required context drift` from `contexts`.
- `14-ai-development/PR-GOVERNANCE-001.md`: remove the same two lines from the `declared-check-contexts` block.

## Change 3 — claim-authority drift scope

Defect: the gate reports whole-repository claim drift on a change that never touched a claim, so unrelated historical claims fail an untouched pull request.

- `scripts/ci/check_claim_authority_drift.py`: add `--scope-work-item` (repeatable). When provided, the PR verdict is limited to the named Work Item IDs. When not provided, the whole-repository behaviour is unchanged.
- Call site: `pull_request` passes the Work Item ID its body declares; `merge_group` passes the union of queue-member declarations; an explicitly empty scope is passed when the body declares none.

## Constraints

- Do not modify `scripts/ci/check_base_branch_health.py`.
- Do not modify any assertion in `scripts/check_session_evidence_workflow_shape.py`.
- Do not add new `test_*.py` files.
- No new governance policy, no new baseline entries, no required-context change on the platform.
