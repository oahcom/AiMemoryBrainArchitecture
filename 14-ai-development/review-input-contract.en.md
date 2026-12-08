---
document_metadata:
  domain: ai-development
  role: guide
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The contract text and bilingual counterpart are supplied for repository review. Structural gate acceptance, bilingual parity-gate acceptance, and approval have not been verified."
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
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Independent Review Input Contract

## Purpose

This document defines the permitted evidence boundary for an independent review of an AI development work item. It is an informative repository review protocol. It does not create or rename a CI check, add a required status context, alter branch protection, or authorize an administrative bypass.

## Permitted review inputs

An independent reviewer may base a verdict only on the following evidence:

1. **Frozen work-item prompt:** the exact prompt version identified for the work item, including its recorded digest where available.
2. **Exact implementation diff:** the implementation changes between the declared base commit and the exact head commit under review.
3. **Deterministic check-run evidence:** check names, conclusions, and available run evidence demonstrably associated with that exact reviewed head commit.

The reviewer must identify the exact base and head commit SHAs used for the review. A check result or implementation diff from another head must not be treated as evidence for the reviewed head.

Before evaluating or issuing a verdict on the implementation diff, the reviewer must inspect the surrounding base-commit source context to understand the original code's design intent, boundary contracts, and invariants, ensuring the change does not silently erode existing contracts or invariants.

## Excluded evidence

Implementer self-report is not independent review evidence. This exclusion includes, but is not limited to:

- implementer-authored session-evidence files;
- pull-request descriptions and comments authored by the implementer;
- implementer assertions, summaries, or claims about what was changed, tested, or approved.

Such material may provide navigation or context, but it must not establish a review finding, substitute for permitted evidence, or be used to infer a passing result.

## Exact-head binding

Every review verdict must be bound to both:

- the exact base commit SHA against which the implementation diff was evaluated; and
- the exact head commit SHA whose implementation and deterministic check-run evidence were evaluated.

A verdict does not transfer to a later or otherwise different head. If the head changes, the reviewer must reassess the changed diff and the applicable deterministic check evidence for the new exact head before issuing or retaining a verdict for it.

Check-run evidence is usable only when its association with the reviewed head is established. Evidence from a pull-request head must not be represented as evidence from a later merge commit, or vice versa.

## Insufficient evidence

The reviewer must record **INCOMPLETE** whenever the permitted evidence is missing, inaccessible, ambiguous, not bound to the exact reviewed commits, or otherwise insufficient to support a conclusion.

The reviewer must not infer approval, a passing check, or satisfaction of an acceptance criterion from excluded implementer self-report or from evidence associated with a different commit. Missing evidence must remain explicitly missing.

## Document size ceiling

The complete review-input contract document must not exceed **8 KiB**. The ceiling applies to this document's content, not to the evidence artifacts referenced by a review.

## Scope and non-effects

This contract defines an evidence boundary and review-recording rule only. It:

- does not add a CI workflow or required status context;
- does not change existing check names, check implementations, baselines, or branch-protection settings;
- does not modify work-item claim records or claim-ledger state;
- does not grant Owner acceptance or merge authority; and
- does not permit an administrative bypass.

A repository or work-item policy that separately defines required checks, approvals, or acceptance authority remains controlling.
