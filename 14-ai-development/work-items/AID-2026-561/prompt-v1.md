---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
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
---

# Work Item: AID-2026-561

## Objective

Implement an advisory domain-level write lease coordination mechanism and
deterministic downstream baseline rebuild mechanism in
`oahcom/AiMemoryBrainArchitecture`.

## Authority

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Baseline: `origin/main`
- Measured abbreviated baseline: `224630c3`
- Work Item ID: `AID-2026-561`
- Owner: I
- PR: PR_NUMBER

The actual Work Item ID must be assigned by:

`scripts/ci/claim_work_item_id.py claim --work-item-id AID-2026-561`

The claim operation has not yet completed because the GitHub API quota
was exhausted. Do not manually assign or replace the identifier.
Use the real identifier returned by the controlled claim writer.

## Constraints

1. Do not modify the main working tree.
2. Add files and make only minimal necessary modifications.
3. Keep the first version advisory.
4. Do not add required contexts.
5. Do not change existing check or job names.
6. Do not modify branch protection or rulesets.
7. Do not modify Owner governance traceability (advisory).
8. Do not use administrator bypass.
9. Do not introduce third-party Python dependencies.
10. Use Python 3.12 and UTF-8 without BOM, LF line endings.
11. Do not invent AID identifiers.
12. Preserve existing manifest blob pin and ledger semantics.
13. Follow the measured AIMB metadata v3 and work-item manifest v2 schemas.

## Implementation

Implement:

- Machine-readable Owner/Domain/path registry.
- Revisioned lease and event state snapshot.
- MA-compatible path normalization and overlap.
- Fail-closed metadata validation.
- Domain-level write-lock checker.
- WORK_ITEM_MERGED event processing.
- CAS revision protection.
- Deterministic event idempotency.
- Dead-letter retention.
- Downstream REBASE_REQUIRED transition.
- Three-class file-set verification.
- Standard-library unittest coverage.
- Independent advisory GitHub Actions workflow.
- Bilingual architecture documentation.

## Architecture decisions

Owner is not the lease unit.

Domain is the lease competition namespace.

Paths determine actual conflicts.

Different Domain IDs do not imply disjoint paths.

Public files require explicit Domain ownership.

The first version does not claim distributed-lock guarantees.

GitHub labels and issue states are not authoritative scheduler state.

## Validation

Run:

- Python unittest.
- Domain write-lock checker.
- Document management gate.
- Repository hygiene gate.
- Manifest blob pin gate.

Do not treat a passing local test as proof that a change has reached main.

After rebasing or squashing, inspect the bidirectional file-set difference and
verify commits using `git cherry` and `git range-diff`.

## Required-context baseline

The measured AIMB main branch has 23 required contexts.

This implementation must leave all 23 unchanged.

The advisory job is `domain-governance-advisory` and is not a required context.

## Acceptance

No undocumented required-check changes.

No unapproved branch-protection changes.

No untracked dependency.

No unexpected file-set loss.

No unverified AID assignment.
