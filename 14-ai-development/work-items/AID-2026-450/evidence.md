---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-450/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Records supplied measurements and the intended integrity model; it does not claim that the post-resolution branch has passed CI or received independent review."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Evidence for AID-2026-450 claim-ref durability"
    canonical_scope_id: "ai-development/aid-2026-450-evidence"
    canonical_scope_keywords:
      - "claim-ref-durability"
      - "deleted-refs"
      - "historical-occupancy"
      - "integrity-detector"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Evidence — AID-2026-450

## Purpose

This record captures the supplied repository measurements, the technical
changes represented by PR #1752, the merge-conflict resolution required for
the uniqueness checker, and the verification status known at authoring time.

It distinguishes measured repository facts from proposed post-resolution
verification. It does not assert that the operator has applied this document,
resolved the conflict, pushed a new head, or obtained successful CI.

## Repository and branch facts

- Repository: `oahcom/AiMemoryBrainArchitecture`.
- Base branch: `main`.
- Supplied base tip: `58668e08f`.
- Branch: `fix/aid-claim-ref-durability`.
- Supplied current head: `be89a16f1f4efe00d182cbf499e3b1bada0048cb`.
- The supplied head is a merge commit containing `main` at `68ea15d87`.
- PR: #1752.
- PR title: `feat(governance): keep AID occupancy durable when a claim ref is deleted`.
- The supplied PR state is DIRTY, with a content conflict in
  `scripts/ci/check_work_item_uniqueness.py`.

## Observed claim-ref deletion evidence

Measurements supplied for 2026-11-30, collected using Git without REST:

- The live `aid-claims/*` ref count was 20 and then 21 twenty-one minutes
  later, when AID-2026-438 appeared.
- `git fetch --prune` reported deletion of remote-tracking refs for
  AID-2026-420, AID-2026-421, AID-2026-422, AID-2026-423, and
  AID-2026-426 during the recorded session.
- Twenty-two refs that previously existed were observed to be gone:
  034, 336, 382, 383, 387, 388, 396, 408, 410, 411, 413, 414, 415,
  416, 417, 418, 419, 420, 421, 422, 423, and 426.
- The evidence for these refs is a 42-ref snapshot already cached by the
  repository.
- Nineteen of the twenty-two original claim commits are reachable from no
  origin ref. AID-2026-034 is reachable only through `aid-claim-candidates/`.
- No repository code deleting these refs was found by the supplied
  `git grep` over `.github` and `scripts`.
- Twenty-one of the twenty-two identifiers have merged PRs. AID-2026-409
  and AID-2026-412 also have merged PRs while their refs survive.
- These observations do not identify the actor responsible for deletion.

## Authority model

The corrected model distinguishes:

- A: allocation linearization authority, implemented by the create-only
  `refs/heads/aid-claims/<AID>` ref.
- B: durable occupancy record in the work-item-claims ledger.
- D: durable main-tree manifest.

A is not independently durable. B and D preserve durable occupancy.
A_ever preserves historical evidence that an A ref was previously observed
or was otherwise recorded as a historical missing-ref exception.

The resulting candidate rule is:

`Candidate(x) ∩ (A_ever ∪ B ∪ D) != ∅ => REJECT`

A missing ref does not establish availability and must never be recreated
as a recovery action.

## Implemented change inventory as supplied

The supplied PR changes:

- `.github/workflows/aid-claim-integrity.yml`: scheduled detector and
  manual dispatch.
- `scripts/ci/aid-claims/AUTHORITY.md`: corrected authority model.
- `scripts/ci/aid-claims/ever-seen.json`: append-only historical snapshot.
- `scripts/ci/check_aid_claim_integrity.py`: reconciliation of current refs,
  historical snapshot, B ledger, and D manifests.
- `scripts/ci/check_repository_hygiene.py`: exact-path admission for the
  snapshot data file.
- `scripts/ci/check_work_item_uniqueness.py`: historical snapshot occupancy
  protection, to be merged with main's newer live claim-ref mechanisms.
- `scripts/ci/test_check_aid_claim_integrity.py`: detector regression tests.

The measured change sizes supplied for the seven changed paths were:
+88, +90, +379, +276, +3, +42/-1, and +112 respectively.

The authority document is to be moved to
`14-ai-development/adr/aid-claim-ref-durability.md`. The ADR destination is
inside a governed root and under the pair-exempt `adr/` prefix. Its document
management metadata is included in that destination.

## Detector findings

The supplied live detector run reported:

- `A_NOW_COUNT: 21`
- `A_EVER_COUNT: 52`
- `B_COUNT: 219`
- `D_COUNT: 217`

It reported four pre-existing `A_ONLY_ALLOCATION` findings:

- AID-2026-424
- AID-2026-425
- AID-2026-428
- AID-2026-438

These identifiers have a claim ref but no corresponding ledger row and no
main manifest. The detector reports this existing debt rather than hiding it.
The findings are not automatically repaired by this work.

The detector's violation vocabulary includes:

- `MISSING_A`
- `CHANGED_SHA`
- `UNREGISTERED_A`
- `A_ONLY_ALLOCATION`
- `DUPLICATE_OCCUPANCY`
- `MISSING_B`
- `MISSING_D`
- `STATE_MISMATCH`

The scheduled workflow is configured to run at minute 17 of every hour
(`17 * * * *`) and supports `workflow_dispatch`. Its supplied permissions
are `contents: read` and `issues: write`. It does not create, update, or
delete refs and does not modify the ledger or manifests. On failure it
files one fixed issue.

## Verification status

The supplied PR head has the following reported required-check state:

- Session Evidence: red because `Related issue(s)` names #1733, which is
  a pull request rather than an Issue.
- GOV-DOC-001 structural checks: red because
  `scripts/ci/aid-claims/AUTHORITY.md` is a new Markdown file outside the
  governed roots.

The following checks were reported green on the supplied head:

- Repository hygiene (hard gate).
- Work Item ID claim.
- Work-item claim uniqueness.
- Work Item manifest schema.
- Prompt-to-commit trace.
- Session identity preflight/ratchet.
- Branch freshness versus base.

The supplied test and command results include:

- `python scripts/ci/test_check_aid_claim_integrity.py`: 10 tests, OK.
- `python scripts/ci/test_work_item_uniqueness.py`: 28 tests, OK.
- Repository hygiene admission: 5 new paths checked, passed.
- Line endings: 2,410 files inspected, zero violations.
- Live integrity detector: FAIL, with the four A_ONLY_ALLOCATION findings
  listed above.

These are results reported for the supplied pre-resolution head and must
not be represented as post-resolution or final-head CI results.

## Deliberately not done

- No deleted claim ref is recreated.
- No live claim ref is deleted.
- No historical ledger row is rewritten.
- No existing work-item manifest is modified.
- No branch protection or repository ruleset change is applied.
- The recommended `Restrict deletions` rule for `aid-claims/*` remains an
  Owner decision.
- No deletion actor is identified. The available evidence does not include
  the required organization audit-log access; a hand-run deletion is an
  inference, not an established attribution.

## Outstanding verification

The operator must apply the conflict resolution and document move, calculate
the actual prompt digest, byte count and Git blob SHA, update the manifest
pins, and run the required gates against the resulting exact head.

The post-resolution checker must preserve both live claim-ref and
base-snapshot protections. The integrity detector's existing findings must
remain visible; no baseline or test may be weakened to obtain a passing
result.

No final-head CI pass, independent review, merge, or Owner acceptance is
asserted in this evidence record.
