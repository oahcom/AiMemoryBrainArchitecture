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
        - "14-ai-development/work-items/AID-2026-484/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authoring snapshot supplied by the Owner session. Repository application, local verification and CI are recorded separately in manifest.yaml and session-evidence.md; independent review and Owner acceptance are not recorded."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-484"
      - "work-item claim projection repair"
      - "A claim / B ledger"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-484 — Repair existing A claims with incomplete B projections

## Role and authority

You are the implementation author for this Work Item. The operator applies
the patch, runs repository checks, opens the pull request, and records
measured results.

The A claim ref is the sole allocation authority. The B
`work-item-claims` ledger is its projection and historical reservation
record. Do not introduce a second ledger or an alternative allocation path.

## Objective

Repair `scripts/ci/claim_work_item.py` so a valid existing A claim can be
projected into the authoritative B ledger even when the work-item ID is
already present in the base tree.

The current create-only path can reject an already-claimed ID before
repairing a missing B projection. The repair path must inspect the A ref
first and must never rewrite the A claim.

## Required behavior

1. Read `refs/heads/aid-claims/<AID>` without creating or mutating it.
2. Fail closed if the ref cannot be read, its object cannot be fetched, or
   the claim record cannot be parsed and validated.
3. Read the claim record from the canonical path emitted by
   `claim_work_item_id.py`.
4. Validate the actual A record schema. Do not require fields that the
   canonical claim writer does not emit.
5. Preserve the immutable A record's principal, issue, PR binding,
   source branch, timestamps, nonce, target and provenance.
6. Preserve a null PR binding as null. Do not bind an unowned A claim to
   the repair PR.
7. If the B ledger already contains exactly one matching row for the same
   A ref and claim commit SHA, return idempotently.
8. If B contains a conflicting row or duplicate rows for the work-item ID,
   fail closed without overwriting or deleting anything.
9. If B has no row, append exactly one projection row using the existing
   ledger schema and compare-and-swap push behavior.
10. If no A ref exists, and only then, invoke the existing create-only A
    allocator.
11. If the allocator reports ALREADY_CLAIMED after the initial probe,
    re-read A and repair B only from the authoritative record.
12. Never infer A ownership from a PR title, PR body, branch name, or
    caller-supplied PR number.

## Command output semantics

A successful run must distinguish three outcomes, and the owner must be
taken from the A record, never from the caller's arguments:

- `CLAIM_CREATED <AID>; owner=<owner>` — this invocation created a new A
  claim and projected it into B.
- `PROJECTION_REPAIRED <AID>; owner=<owner>` — an existing A claim was
  preserved and its missing B projection was restored.
- `PROJECTION_VERIFIED <AID>; owner=<owner>` — the existing A claim and its
  B projection were already consistent.

`owner` is one of `PR#<n>`, `ISSUE#<n>`, `principal:<name>`, or `UNBOUND`.
A repaired projection must never be reported as a created claim.

## Regression tests

Add tests that exercise the real claim-record schema produced by
`claim_work_item_id.py`, including the absence or presence of optional
fields exactly as emitted by that writer.

Cover:
- Existing A claim with missing B row.
- Idempotent repair of an already matching B row.
- Conflicting B row is preserved and rejected.
- Duplicate B rows are preserved and rejected.
- Invalid or mismatched A record is rejected.
- A record with null PR binding remains null in B.
- A record bound to another PR cannot be reassigned.
- No A ref invokes the create-only allocator.
- A claim created in the race between probe and allocator response is
  re-read before any projection repair.
- Repair success output never reports a created claim.

## Explicit exclusions

Do not rewrite A claim refs or records.
Do not change historical claim ownership.
Do not overwrite conflicting or duplicate B ledger rows.
Do not modify branch protection, required contexts, or unrelated workflows.
Do not modify or close other pull requests.
Do not claim CI success, independent review, or Owner acceptance without
corresponding evidence.

## Acceptance

The repair must preserve A as the sole allocation authority, preserve the
existing B ledger as the sole projection ledger, and pass the regression
tests against canonical A records. Conflicts and unreadable evidence must
remain fail-closed.
