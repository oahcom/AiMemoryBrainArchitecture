---
document_metadata:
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
        - "14-ai-development/work-items/AID-2026-459/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Supplied PR and gate evidence recorded; final CI and independent review pending."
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
    canonical_scope: null
    canonical_scope_id: "ai-development/work-items/AID-2026-459/evidence"
    canonical_scope_keywords:
      - "branch-freshness"
      - "merge-first"
      - "ci-evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Evidence — AID-2026-459

## Objective

Record the branch-freshness gate's actual ancestry semantics and correct
operator-facing guidance without changing the gate's decision behavior.

## Supplied repository state

Repository: `oahcom/AiMemoryBrainArchitecture`

PR: #1751

Branch: `fix/branch-freshness-doctrine`

Implementation head: `b545d0e8a`

Base branch: `main`

The PR changes the warning and error messages in
`scripts/ci/check_branch_freshness.py`, adds regression cases 9 and 10 in
`scripts/ci/test_check_branch_freshness.py`, and adds the doctrine record.

## Gate behavior

The freshness decision is based on:

    git merge-base --is-ancestor BASE HEAD

A successful ancestry result is sufficient for freshness. The gate does not
require linear history and does not require a rebase.

A merge of the latest base can satisfy the predicate. A merge of a stale
base cannot establish ancestry of the current base tip.

The guarded-path and exit-code behavior is unchanged.

## Supplied verification

The supplied original PR evidence reports:

- Case 9: merging the latest base with `--no-ff` returns exit 0 and `fresh:`.
- Case 10: merging a base that is already stale returns exit 1 and reports
  the merge-first instruction.
- The existing test suite contains the earlier linear-history and stale
  branch cases.

These are operator-supplied measurements, not independent executions by
this specification session.

## Required gate corrections

The supplied head had two failures:

1. Session Evidence reported a missing Work Item ID.
2. GOV-DOC-001 rejected the newly added doctrine Markdown file because
   `scripts/ci/` is outside NORMATIVE_ROOTS.

The disposition is to register AID-2026-459, move the doctrine record to
this work-item directory, add the required document metadata, and use the
Work Item ID in the PR body.

The work-item directory is excluded from normative counterpart pairing.
The PR body must nevertheless declare `BILINGUAL-MANIFEST: COMPLETE`
because the moved document is added beneath a normative root.

## Verification status

- Original branch-freshness test measurements: supplied, not independently rerun.
- Session Evidence after registration: NOT RUN.
- GOV-DOC-001 after relocation: NOT RUN.
- Full required CI: NOT VERIFIED.
- Independent exact-head review: NOT RECORDED.
- Owner acceptance: NOT RECORDED.
- Merge: NOT MERGED.

No successful CI result or approval is claimed by this evidence record.

## Work Item identity migration

AID-2026-447 is the historical source identity.
AID-2026-459 is the replacement identity introduced by PR #1751.

The original AID-2026-447 A claim and B projection are preserved
unchanged. The AID-2026-459 claim is independently allocated and
explicitly bound to PR #1751.

The replacement identity does not rewrite the historical claim
or session provenance of AID-2026-447.
