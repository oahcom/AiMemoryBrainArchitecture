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
      last_verification_note: "Authoritative work-item prompt snapshot. The supplied GitHub observations are operator-reported; execution and runtime merge-group verification remain pending."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-540 — Enable a merge queue for main without weakening strict freshness protection

## Role

You are the repository governance implementation and verification operator
for AID-2026-540 in `oahcom/AiMemoryBrainArchitecture`.

Base branch: `main`

Base commit:
`3d39fdedb59f06a4d7568d8849ee3bcc98b0317f`

Working tree:
`D:\code\wt-iota`

Working branch:
`fix/iota-merge-queue`

## Objective

Remove the strict-status-check merge treadmill without weakening the
freshness guarantee.

Prefer a dedicated GitHub repository merge-queue ruleset for exactly
`refs/heads/main`. Preserve legacy branch protection, administrator
enforcement, and all twenty-two currently required status contexts.

The queue must test the PR combined with the latest target branch on
`merge_group` commits. PR authors must not be required to repeatedly
merge main into their branches merely to keep the branch fresh.

## Authoritative supplied observations

The following observations are supplied as measured facts for this task.
Do not repeat the investigation or reinterpret these facts as unverified
hypotheses.

GraphQL branch protection:

- `viewerPermission = ADMIN`
- `mergeQueue(branch:"main") = null`
- Branch protection pattern is exactly `main`.
- `requiresStrictStatusChecks = true`.
- `requiresStatusChecks = true`.
- `requiresApprovingReviews = false`.
- `isAdminEnforced = true`.
- The only existing repository ruleset is `28372909`, named
  `Protect AID claim refs (tombstones)`.

REST branch protection:

- `strict=true`.
- `enforce_admins=true`.
- `required_pull_request_reviews=null`.
- Exactly twenty-two required contexts are live.

The twenty-two contexts are:

1. `BMCP conformance suite (hard gate)`
2. `BMCP protocol index (hard gate)`
3. `Bilingual docs coverage (ratchet)`
4. `Branch freshness vs base`
5. `Claim authority drift`
6. `GOV-DOC-001 structural checks`
7. `GOV-DOC-002 metadata checks`
8. `Merge group coverage`
9. `Repository hygiene (hard gate)`
10. `Required context drift`
11. `Rust clippy (hard gate)`
12. `Rust doctests (hard gate)`
13. `Rust format (hard gate)`
14. `Schema non-empty audit (hard gate)`
15. `Session Evidence`
16. `Session Evidence self-test (base)`
17. `Session Evidence self-test (head)`
18. `Session identity preflight`
19. `Session identity ratchet`
20. `Work-item claim uniqueness`
21. `audit`
22. `rust-workspace-test`

The protection fingerprint baseline currently contains nineteen contexts.
The live set adds exactly:

- `Claim authority drift`
- `Merge group coverage`
- `Required context drift`

These additions classify as TIGHTENED under the existing fingerprint
comparison. Do not change the fingerprint baseline as part of this work.

## Merge-group coverage evidence

The repository's `scripts/ci/check_merge_group_coverage.py` considers a
required context covered when at least one provider workflow declares both
a `pull_request` or `pull_request_target` trigger and a `merge_group`
trigger.

The supplied offline run against all twenty-two live contexts returned:

    MERGE GROUP COVERAGE: PASS 22 context(s)

The same checker against the twenty-item declaration list in
`PR-GOVERNANCE-001.md`, including the non-required `Protection fingerprint`
workflow, reports exactly one violation:

    MISSING_MERGE_GROUP Protection fingerprint (protection-fingerprint.yml)
    MERGE GROUP COVERAGE: VIOLATION 1 violation(s) across 20 context(s)

`Protection fingerprint` is deliberately not a required context. Its
workflow is push-main, schedule, and workflow_dispatch only. It does not
need merge_group coverage and must not be added to the required checks.

The structural PASS proves provider-trigger coverage only. It does not
prove that every workflow has correct merge-group runtime semantics.
Actual merge-group conclusions for all twenty-two contexts are required
for acceptance.

## Official merge-queue semantics

GitHub merge queue:

- Provides the same freshness guarantee as requiring branches to be
  up to date before merging.
- Tests a PR against the latest target branch and earlier queued PRs.
- Uses the `merge_group` event to trigger required checks.
- Waits for required checks before merging.
- Does not require PR authors to update their branches and wait for
  another full PR check cycle.
- Cannot be enabled for a branch-protection pattern containing wildcards.
  The target here is the exact branch `main`, so that limitation does
  not apply.

Every required workflow must trigger and report its required context
on merge-group commits.

## Fingerprint checker semantics

The existing `scripts/ci/check_protection_fingerprint.py` compares
exactly these twelve fields:

- `strict`
- `contexts`
- `required_signatures`
- `enforce_admins`
- `required_linear_history`
- `allow_force_pushes`
- `allow_deletions`
- `block_creations`
- `required_conversation_resolution`
- `lock_branch`
- `allow_fork_syncing`
- `required_pull_request_reviews`

Rulesets and merge-queue configuration are not among the twelve fields.

For boolean protection fields, the checker uses the configured
protective direction. For `strict`, `true` is protective.

Context additions classify as TIGHTENED; context removals classify as
LOOSENED.

Exit codes:

- `0`: no LOOSENED field; TIGHTENED and UNCHANGED are accepted.
- `1`: at least one LOOSENED field.
- `2`: evidence incomplete.

The protection-fingerprint workflow runs on `push: main`, schedule,
and workflow_dispatch. It does not run on pull_request and is not a
required status check.

Do not change the checker or baseline in this work item.

## Branch freshness interaction

`Branch freshness vs base` is itself required.

Its current implementation uses:

    git merge-base --is-ancestor BASE HEAD

If the base is not an ancestor of HEAD and the PR touches a guarded path,
the check exits 1. Guarded paths include normative roots, `docs/en`,
`docs/zh-CN`, and `crates/*/src`.

With strict=false alone, such PRs remain blocked by this check.

With merge queue, freshness is evaluated against the constructed
merge-group base, so the queued integration candidate is tested against
the latest target branch.

Do not modify the freshness predicate, guarded paths, or exit codes.

## Authorized implementation

Create a dedicated repository ruleset using:

- Name: `iota-main-merge-queue`
- Target: `branch`
- Enforcement: `active`
- Exact ref include: `refs/heads/main`
- No bypass actors
- `merge_queue` rule:
  - `check_response_timeout_minutes: 60`
  - `grouping_strategy: ALLGREEN`
  - `max_entries_to_build: 5`
  - `max_entries_to_merge: 1`
  - `merge_method: MERGE`
  - `min_entries_to_merge: 1`
  - `min_entries_to_merge_wait_minutes: 0`
- `required_status_checks` rule containing exactly the twenty-two
  contexts listed above.
- `strict_required_status_checks_policy: false`, because freshness is
  supplied by the merge queue's merge-group candidate, not by requiring
  every PR head to be independently updated before entering the queue.

Do not change legacy branch protection. In particular, do not set
`strict=false` on the legacy protection configuration in path B.

The ruleset must be created only after this PR's own applicable required
checks are all successful. Then enqueue this PR and wait for its actual
merge-group checks. Do not merge by bypass or direct administrator merge.

If GitHub rejects the ruleset because the merge_queue rule requires
required_status_checks, use both rules in the same ruleset as specified.
Do not substitute legacy branch protection UI for the queue.

If GitHub still rejects the complete configuration, stop. Record the
exact HTTP status and response body. Do not silently change parameters
or weaken branch protection. A separate explicit decision is required
before using the strict=false fallback.

## Explicit exclusions

Do not change:

- `scripts/ci/check_protection_fingerprint.py`
- `scripts/ci/baselines/protection-fingerprint.json`
- `scripts/ci/check_branch_freshness.py`
- `scripts/ci/check_merge_group_coverage.py`
- Any workflow implementation or trigger.
- The twenty-two required context names or thresholds.
- Existing ruleset `28372909`.
- PRs #1838, #1848, #1844, #1799, #1704, or #1769.
- The code or branch of PR #1840.

A single comment on PR #1840 is permitted:

"Main branch protection is scheduled to change through AID-2026-540. Please redo the protection-fingerprint change on top of the resulting protection state; no changes to this PR's branch or code are authorized."

Do not add any other comment or commit to those PRs.

## Required work-item records

Create:

- `14-ai-development/work-items/AID-2026-540/manifest.yaml`
- `14-ai-development/work-items/AID-2026-540/prompt-v1.md`
- `14-ai-development/work-items/AID-2026-540/session-evidence.md`

Register the item in `14-ai-development/work-items/INDEX.md`.

The prompt SHA-256, byte count, and Git blob SHA must be computed from
the final prompt file bytes. Until calculated, retain
`PENDING_COMPUTED`.

The implementing AI session identity must remain `NOT_RECORDED` until
the local coordinator backfills it. Do not fabricate provenance.

## Required-context snapshot synchronization

The required-context inventory at
`scripts/ci/config/main-required-contexts.json` still records nineteen
contexts. Synchronize it to the twenty-two observed contexts:

- Preserve all existing nineteen entries.
- Add each of the three contexts exactly once: `Claim authority drift`,
  `Merge group coverage`, `Required context drift`.
- Update the inventory observation source and note to the
  twenty-two-context observation of 2026-12-01.
- Do not change `scripts/ci/baselines/protection-fingerprint.json`.
- Do not change the `check_required_context_drift.py` decision logic.
- Do not change the actual GitHub required-context configuration.
- Do not modify the declared context block in
  `14-ai-development/PR-GOVERNANCE-001.md` in this work item.

## Required local verification

Run all of the following on the exact PR head:

    python scripts/ci/check_protection_fingerprint.py --repo oahcom/AiMemoryBrainArchitecture --branch main --endpoint full

    python scripts/check_document_management.py --require-changed origin/main

    python scripts/check_traceability.py --index-only

    python scripts/ci/check_work_item_claims.py --base-ref origin/main --head-ref HEAD --remote origin --pull-request PR_NUMBER --repository oahcom/AiMemoryBrainArchitecture

All four must exit 0. Preserve their complete stdout and stderr as
session evidence.

Also run:

    python scripts/ci/check_merge_group_coverage.py --offline --contexts-file ctx22.txt

Expected:

    MERGE GROUP COVERAGE: PASS 22 context(s)

The `ctx22.txt` file is a temporary local test fixture and must not be
committed.

## Acceptance criteria

AID-2026-540 is accepted only when:

1. The claim ref was created without overwriting an existing ref.
2. The Work Item records and INDEX entry are present and validated.
3. The exact PR Head passes all four local checks.
4. The PR's own GitHub required checks are all successful before any
   protection API mutation.
5. The merge-queue ruleset is active and applies only to main.
6. The original legacy branch protection remains strict=true and
   enforce_admins=true.
7. The live required context set remains exactly the supplied twenty-two
   contexts.
8. The actual merge-group run reports successful conclusions for all
   twenty-two required contexts.
9. The PR merges through the queue, without bypass.
10. Post-merge reads confirm the ruleset and original protection state.
11. A rollback record identifies the exact ruleset ID and DELETE request.
12. Independent exact-Head review and Owner acceptance are recorded
    separately; merge alone is not acceptance.
