---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Records the implementation scope and the five local commands and results supplied for PR #1876. PR CI, independent review, Owner acceptance, and merge are not established by this evidence."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-487 — executed prompt snapshot

## Role

Act as the implementation engineer for the salvaged Issue #1772 work in
`oahcom/AiMemoryBrainArchitecture`.

The replacement pull request is #1876:

- Branch: `fix/1772-preflight-base-ownership-r2`
- Base branch: `main`
- Base commit: `3d39fdedb59f06a4d7568d8849ee3bcc98b0317f`
- Head commit: `ccd10125a921617b0b0abbca0e4d152f76b82bcd`

The previous PR #1852 was closed by the Owner with a SALVAGE instruction.
Retain the independent implementation and regression tests, revalidate the
base-tree ownership behavior against the current base, and continue through
the new PR.

## Objective

Maintain the offline PR-body preflight implementation in
`scripts/ci/precheck_pr_body.py` and its regression tests in
`scripts/ci/test_precheck_pr_body.py`.

The purpose of this change is to evaluate work-item ID ownership against the
selected base-tree manifest and to validate applicable A claim records through
the existing authoritative checker.

This PR implements base-tree ownership preflight only. It does not provide
the A+B dual-authority consistency guarantee associated with Issue #1823.

## Fixed contract

Use the following definitions:

- D: the manifest identity mapping in the selected base tree.
- A: the local remote-tracking claim snapshot at
  `refs/remotes/origin/aid-claims/<AID>`.
- B: the rebuildable projection/cache at `refs/aid-claims-check/<AID>`.

The server-side namespace
`refs/heads/aid-claims/<AID>` is not the local A snapshot namespace.

The B projection is never an authorization source. Its presence or absence
must not override D or a valid A record.

The absence of a local A ref means only that the local snapshot lacks that ref;
it does not prove that the remote claim is absent.

## Decision matrix

1. If the selected base ref cannot be resolved or read, fail closed with
   `WORK_ITEM_ID_BASE_INCOMPLETE` and exit 2. Do not infer ownership.
2. If D owns the ID and A is absent, pass without requiring a claim. State
   accurately that only the local A snapshot was checked.
3. If D owns the ID and A is present, report `CLAIM_TREE_MISMATCH`.
4. If D does not own the ID and A is absent, report
   `WORK_ITEM_ID_UNREGISTERED` and exit 1, regardless of B.
5. If D does not own the ID and A is present, read and validate the A record
   through the authoritative checker, including the current PR number.
   An unreadable or incomplete record fails closed with
   `WORK_ITEM_ID_CLAIM_INCOMPLETE` and exit 2. Preserve the authoritative
   schema, binding, and terminal-state errors.

## Implementation boundaries

- Keep the implementation limited to
  `scripts/ci/precheck_pr_body.py` and
  `scripts/ci/test_precheck_pr_body.py`.
- Do not modify `scripts/ci/check_work_item_claims.py`.
- Do not modify `scripts/ci/check_work_item_uniqueness.py`.
- Do not modify the claim writer, claim creation protocol, workflows,
  required checks, branch protection, or remote behavior.
- Keep manifest lookup and ID enumeration as pure Git operations.
- Do not claim that missing local refs prove remote absence.
- Do not treat B as authorization or as a substitute for A.
- Do not bypass PR-number binding.
- Do not claim that this PR implements the A+B dual-authority consistency
  guarantee associated with Issue #1823.

## Required regression coverage

Cover these cases:

- B exists while A is absent: B must not authorize the ID.
- A contains a valid claim while B points to a different record: A must be
  authoritative.
- D and A both contain the same ID: report `CLAIM_TREE_MISMATCH`.
- D owns the ID while A is absent: pass without requiring a claim.

## Validation and deliverables

Record only commands actually executed and their observed results. Distinguish
successful checks from failed checks. Do not claim PR CI, independent review,
Owner acceptance, or merge unless supported by observed evidence.

The replacement claim for PR #1876 is AID-2026-487. It must be created through
the repository's existing claim mechanism with the PR number and source branch
for this pull request. Do not reuse or rewrite create-only claims from the
previous PR.

The deliverables are the work-item manifest, this prompt snapshot, session
evidence, the INDEX entry, and the PR #1876 body.

## Explicit non-goal

This PR addresses base-tree ownership preflight. It does not implement,
replace, or assert the A+B dual-authority consistency guarantee associated
with Issue #1823.
