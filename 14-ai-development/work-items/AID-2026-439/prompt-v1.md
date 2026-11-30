---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-439/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authoring record; repository application, local tests, CI, independent review and Owner acceptance are not verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-439"
      - "Issue #1702"
      - "DUAL-AUTHORITY A-to-B projection registration"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# RECONSTRUCTED SNAPSHOT

> This document is a reconstructed task snapshot.
> It is NOT the original prompt transmission or an
> authenticated record of the original AI input.
>
> Reconstruction sources:
> - PR #1733 description
> - PR #1733 commit diff
> - Available CI and validation outputs
>
> Original execution prompt: NOT_RETRIEVED
> Original prompt provenance: NOT_VERIFIED

## Work item

- Work item ID: AID-2026-439
- Repository: oahcom/AiMemoryBrainArchitecture
- Pull request: #1733 — fix(ci): link the A claim ref to the B ledger projection (DUAL-AUTHORITY)
- Branch: feat/dual-authority-linkage
- Tracking Issue: #1702 — [CI] Unify Work Item ID Claim Ownership Across Required Checks
- Task class: GATE/TEST, risk R2

## Objective (as reconstructed from PR #1733)

Make the A claim ref (`refs/heads/aid-claims/*`, create-only) the single allocation
authority and treat the `work-item-claims` ledger (B) as a read-only historical
projection. A new allocation must be verifiable on both sides before a work item can
be READY, so an "A ref only, no ledger row" state (the `AID-2026-427` incident shape)
is detected instead of silently accepted.

Historically B-only or D-only records are preserved as `HISTORICAL_RESERVED`; no
historical SHA, claim ref or ledger row is rewritten or backfilled.

## In-scope deliverables (as reconstructed from the PR file list)

- scripts/ci/claim_work_item.py — single controlled writer: A create-only, then B projection; no rollback of A when B fails.
- scripts/ci/check_work_item_uniqueness.py — four-state permanent occupancy; `--remote` / `--aid-claims-prefix`; A∪B∪D verdicts; fail closed with exit 3 when the external source cannot be enumerated.
- scripts/ci/check_work_item_claims.py — structure validation for the four states; `AID_ALREADY_CLAIMED` terminal state.
- scripts/ci/claim_work_item_id.py — `--pull-request` records `claim.pull_request_number`; explicit `provenance.claim_ref`.
- .github/workflows/document-management.yml — required job and GOV-DOC-002 job read ledger + A refs fail-closed.
- scripts/ci/test_work_item_claims.py, scripts/ci/test_work_item_uniqueness.py — regression coverage for the A/B/D judgements and the writer saga.

## Constraints (as reconstructed from PR #1733)

- No deletion of claim refs or ledger rows; no rewriting of historical SHAs.
- No bulk backfill of historical A refs; missing-A historical rows stay classified, not repaired.
- No change to branch protection, rulesets or the required-context list.
- The permission layer (only a controlled identity may create `aid-claims/*`) is out of scope for this PR.

## Verification expected by the PR

- The `scripts/ci/test_*.py` suites pass locally.
- The required work-item checks judge A∪B∪D and report `WORK_ITEM_PROJECTION_INCOMPLETE` for the A-only shape.

## Evidence limits

The original prompt text, its session identifier, and the transmission timestamps
were not retrievable by the recorder of this work item; they are recorded as
NOT_RECORDED rather than reconstructed.
