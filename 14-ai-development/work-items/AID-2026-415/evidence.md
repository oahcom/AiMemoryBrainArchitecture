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
        - "14-ai-development/work-items/AID-2026-415/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Records the authorized scope and intended fail-closed behavior for AID-2026-415. No implementation, final-head test, workflow, CI, or independent-review result is asserted."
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
    canonical_scope: "Fail-closed branch-protection fingerprint verification and regression-test evidence for AID-2026-415"
    canonical_scope_id: "ai-development/aid-2026-415-evidence"
    canonical_scope_keywords:
      - "branch-protection"
      - "protection-fingerprint"
      - "fail-closed"
      - "unverifiable-fields"
      - "API-permission"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2026-415 evidence

**Attribution:** user-authorized operator (delegated by account owner)  
**Date:** 2026-11-29  
**Repository:** `oahcom/AiMemoryBrainArchitecture`  
**Base commit:** `9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`  
**Related issue:** #1555  
**Work item:** AID-2026-415  
**Implementation branch:** `fix/2026-11-29-aid415-protection-fingerprint-fail-closed`

## Scope

Make branch-protection fingerprint verification fail closed whenever
the complete branch-protection fingerprint cannot be retrieved and
verified.

The existing checker is:

- `scripts/ci/check_protection_fingerprint.py`

The implementation and regression-test scope is:

- `scripts/ci/check_protection_fingerprint.py`
- `scripts/ci/test_check_protection_fingerprint.py`, the checker's actual regression-test file.
- The GitHub Actions workflow that invokes the checker.
- The AID-2026-415 work-item records and index entry.

The exact invoking workflow must be identified from the repository before
modification. No workflow path is assumed or invented in this record.

The objective is to ensure that a branch-summary fallback can provide
diagnostic information without being treated as evidence of complete
branch-protection compliance.

Protected fields include `strict`, `required_pull_request_reviews`, and
the other fields belonging to the recorded full fingerprint.

The live `strict=false` value differs from the recorded `strict=true`
baseline and is classified as `LOOSENED`. This work item does not eliminate
that discrepancy by changing the recorded baseline.

## Required verification behavior

### Incomplete full-fingerprint retrieval

The full `/protection` endpoint is authoritative for complete fingerprint
verification.

When the endpoint returns HTTP 401, 403, or 404:

1. Verification must be reported as incomplete.
2. The result must be non-successful.
3. Every fingerprint field that remains unverifiable must be explicitly
   identified.
4. A branch-summary fallback may provide diagnostic information.
5. Summary-only comparison must never produce full-compliance success.
6. The checker must not silently substitute defaults, null values, or
   assumed values for unavailable protected fields.

An HTTP 401, 403, or 404 response must not be transformed into a successful
verification merely because a branch-summary endpoint remains accessible.

### Complete full-fingerprint retrieval

When the full `/protection` endpoint returns HTTP 200 with a complete
response, the checker must validate every field in the recorded fingerprint.

This includes, at minimum:

- `strict`
- `required_pull_request_reviews`
- Every other field represented in the existing full-fingerprint baseline.

The comparison must detect:

- `strict: true` changing to `false`.
- Removal of required pull-request reviews.
- Weakening of required review requirements.
- Changes to any other recorded fingerprint field.

The implementation must not limit successful verification to a subset
of the recorded fingerprint.

## Credential and permission handling

The checker must use an explicitly authorized credential with the minimum
required read access when such a credential is available.

The implementation must not:

- Assume that an unrelated token automatically has the required permission.
- Treat an API permission failure as successful verification.
- Claim that full protection verification occurred when the required
  permission is unavailable.
- Expose credentials or sensitive authentication material in diagnostic
  output.

When full retrieval cannot be authorized or completed, the checker must
report incomplete, non-successful verification.

## Workflow behavior

The GitHub Actions workflow invoking the checker must preserve its
verification result.

An incomplete or degraded checker result must not be converted into
successful CI by:

- Ignoring the checker exit status.
- Using an unconditional success fallback.
- Masking a failed verification step.
- Treating summary-only diagnostic output as full compliance.
- Allowing a subsequent step to overwrite the unsuccessful result.

The workflow must not claim full protection verification when the required
API permission is unavailable.

The final exact-head workflow evidence must identify:

- The exact tested commit SHA.
- The GitHub Actions run ID.
- The complete workflow/checker result.
- The process exit status.

No final-head workflow result is asserted until the actual run evidence
is available.

## Baseline preservation

The existing protection fingerprint baseline is an invariant of this
work item.

The baseline must not be modified merely to suppress an unverifiable
result.

In particular, implementation must not:

- Remove `strict` from the recorded fingerprint.
- Remove `required_pull_request_reviews` from the recorded fingerprint.
- Weaken expected review requirements.
- Replace unavailable values with permissive defaults.
- Re-record the baseline using an incomplete summary response.

Any baseline modification outside the existing authorized scope is
prohibited.

## Regression coverage

Regression tests must cover all of the following:

1. HTTP 401 from the full `/protection` endpoint produces incomplete,
   non-successful verification and identifies all unverifiable fields.
2. HTTP 403 produces the same fail-closed behavior.
3. HTTP 404 produces the same fail-closed behavior.
4. Summary-only diagnostic information cannot produce full-compliance
   success.
5. A complete HTTP 200 response validates every recorded fingerprint field.
6. A `strict` transition from `true` to `false` is detected.
7. Removal of required pull-request reviews is detected.
8. Weakening of required pull-request review requirements is detected.
9. The workflow preserves incomplete and unsuccessful outcomes.
10. The existing protection fingerprint baseline remains unchanged.

Tests must establish the actual behavior of the checker rather than merely
asserting that particular diagnostic strings exist.

## Verification status

This work item is in implementation-in-progress status.

The following verification activities remain pending until executed
against the actual final implementation and exact final commit:

- Branch-protection fingerprint regression tests.
- HTTP 401, 403, 404, and 200 response coverage.
- Strict-mode drift regression coverage.
- Review-requirement removal and weakening regression coverage.
- Workflow exit-status and incomplete-result propagation verification.
- Existing fingerprint baseline preservation verification.
- Final exact-head GitHub Actions workflow run.
- Independent exact-head review.

No CI success, final-head test success, workflow run ID, independent
review completion, pull-request creation, merge, or Owner acceptance
is asserted by this evidence record.

## Evidence limitations

This record establishes the authorized work-item scope, required
verification semantics, and acceptance requirements.

It does not establish that implementation has been completed or that
the acceptance criteria have passed.

The final verification record must be populated from actual execution
evidence. In particular, the exact tested SHA, workflow run ID, complete
result, and exit status must not be guessed or fabricated.

The existing baseline must remain intact throughout the implementation
and verification process.
