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
        - "14-ai-development/work-items/AID-2026-403/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Records the narrowed preventive-rule and regression-test scope. No final-head test, repository-hygiene, ratchet, or independent-review result is asserted here."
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
    canonical_scope: "Preventive documentation and regression-test evidence for AID-2026-403"
    canonical_scope_id: "ai-development/aid-2026-403-evidence"
    canonical_scope_keywords:
      - "manifest"
      - "blob-pin"
      - "ledger"
      - "squash-merge"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
# AID-2026-403 evidence

**Attribution:** user-authorized operator (delegated by account owner)  
**Date:** 2026-11-29  
**Repository:** `oahcom/AiMemoryBrainArchitecture`  
**Related issue:** #1547  
**Carrier PR:** #1629  
**Prior correction:** PR #1543

## Scope

Document and test the existing manifest pin-ledger rule for squash merges.

The underlying ledger locator defect described by issue #1547 was corrected separately by PR #1543. This work item does not claim that correction and does not reimplement the checker change.

The remaining preventive requirement is that a ledger record's `repin_commit` identify a commit that is an ancestor of the commit being verified. When a pull request is squash-merged, the ledger must therefore reference the resulting squash commit on the target branch, not the original pull-request branch commit.

The work item is limited to:

- `scripts/ci/manifest-pin-ledger.md`
- `tests/test_manifest_pin_ledger.py`
- The AID-2026-403 work-item record and its index entry

The existing `scripts/ci/check_manifest_blob_pins.py` implementation is preserved unchanged. No checker rewrite, non-ancestor transition equivalence, manifest Git blob equivalence authorization, workflow, branch-protection, baseline, or unrelated manifest change is in scope.

## Implementation

The ledger documentation's validity rule 4 is clarified to state both parts of the existing contract:

1. `repin_commit` must be a valid full commit SHA and an ancestor of the commit being verified.
2. After a squash merge, `repin_commit` must identify the resulting squash commit on the target branch, not the original pull-request branch commit, even when the squash commit contains the same changes.

Two regression tests are added against the existing checker implementation.

The ancestor-squash positive test constructs a target-branch history containing a squash commit that introduces the recorded pin transition. The ledger references that squash commit. Because the referenced commit is an ancestor of the target and represents the actual first-parent transition, verification is expected to accept the record.

The unmerged-PR negative test constructs an original repin commit on a separate pull-request branch, then creates a distinct squash commit from the baseline with the same pin transition on the target branch. The ledger deliberately references the original pull-request branch SHA. That SHA is not an ancestor of the target. The existing checker is expected to report `NON_ANCESTOR_REPIN` and reject the candidate; the matching squash content does not authorize the unmerged SHA.

No change is made to `verify_ledger()`, `verify_unledgered_history()`, `verify_reference_modes()`, or the checker CLI.

## User-reported local verification

No final-head verification output for the narrowed two-test change is recorded in this evidence file.

Earlier local test results supplied for the superseded checker-rewrite implementation do not validate this narrowed change and are not carried forward as evidence of success.

The following results remain pending until executed against the final rebased PR head:

- manifest pin-ledger regression tests;
- manifest blob-pin checker verification;
- repository hygiene;
- the existing ratchet comparison;
- independent exact-Head review.

## Evidence limitations

This work item distinguishes the prior correction from the present preventive contribution:

- PR #1543 corrected the underlying ledger locator defect.
- AID-2026-403 documents the squash-merge `repin_commit` rule and adds regression coverage for the accepted ancestor squash SHA and rejected unmerged pull-request SHA.
- The work item does not claim that the current PR has merged, that CI has passed, that an independent reviewer has completed an exact-Head review, or that Owner acceptance has been granted.
