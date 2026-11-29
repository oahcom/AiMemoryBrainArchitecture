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
        - "14-ai-development/work-items/AID-2026-421/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Records the authorized scope and intended fail-closed behavior for AID-2026-421. No implementation, final-head test, workflow, CI, or independent-review result is asserted."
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
    canonical_scope: "Fail-closed branch-protection fingerprint verification and regression-test evidence for AID-2026-421"
    canonical_scope_id: "ai-development/aid-2026-421-evidence"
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

# AID-2026-421 evidence

**Attribution:** user-authorized operator (delegated by account owner)  
**Date:** 2026-11-29  
**Repository:** `oahcom/AiMemoryBrainArchitecture`  
**Base commit:** `9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`  
**Related issue:** #1555  
**Work item:** AID-2026-421  
**Implementation branch:** `fix/2026-11-29-aid421-protection-fingerprint-fail-closed`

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
- The AID-2026-421 work-item records and index entry.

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

## AID-2026-421 — Work Item ID Correction and Claim Reference Disposition Evidence

### 1. Original registration and collision discovery

The work item was originally registered under `AID-2026-415`.

- Original claim ref: `refs/heads/aid-claims/AID-2026-415`
- `create_status: 201`
- `created_at: 2026-11-29T09:19:20Z`
- Original PR: #1692 (subsequently closed).

The `GOV-DOC-002 metadata checks` failed with the following actual CI output:

```text
VIOLATION: AID-2026-415 is already CLAIMED in the claim ledger by pull request 1673 (oahcom/AiMemoryBrainArchitecture)
WORK-ITEM UNIQUENESS: VIOLATION (base=928be58a74d059fdaab177d4c931bbe5339531d1 head=a5963c164b653490fd60b68bd122b749518d8f06 candidate_ids=200 target_ids=199 introduced=1 shared=199 duplicate_declarations=0 registry=refs/remotes/origin/work-item-claims (05265e6d2e1dcbfc19d632cabdec7fcb334e3079))
```

The conflicting ledger entry, retrieved verbatim from `origin/work-item-claims`, file `14-ai-development/work-items/registry/work-item-claims.yaml`, is:

```yaml
- work_item_id: AID-2026-415
  status: CLAIMED
  repository: oahcom/AiMemoryBrainArchitecture
  pull_request: 1673
  owner_work_item: AID-2026-415
  claimed_at: '2026-11-29T08:55:29Z'
```

PR #1673 is titled:

`GOVERNANCE: record PR #1617 post-merge disposition and correct review evidence (AID-2026-415)`

Its head branch is `gov/aid-2026-415`, its state is `open`, and its creation time is `2026-11-29T08:55:15Z`.

The existing claim therefore predates this work item's registration:

- PR #1673 creation: `2026-11-29T08:55:15Z`
- Existing ledger claim: `2026-11-29T08:55:29Z`
- This work item's original claim creation: `2026-11-29T09:19:20Z`

The collision was an actual prior claim, not a false-positive uniqueness check.

### 2. Corrected Work Item ID

The claim ledger was already occupied through `AID-2026-419`:

| Work Item ID | Claim status |
|---|---|
| AID-2026-415 | CLAIMED by PR #1673 |
| AID-2026-416 | CLAIMED by PR #1676 |
| AID-2026-417 | CLAIMED by PR #1679 |
| AID-2026-418 | CLAIMED |
| AID-2026-419 | CLAIMED |

The next available ID was selected:

`AID-2026-421`

New claim registration:

- Claim ref: `refs/heads/aid-claims/AID-2026-421`
- `create_status: 201`
- `created_at: 2026-11-29T10:52:39Z`
- `expires_at: 2026-12-13T10:52:39Z`
- `nonce: 49f188dcb1883fe2026b1be811b8c34c`

### 3. Mechanical migration and prompt repinning

The following migration has been completed:

1. Directory renamed from `14-ai-development/work-items/AID-2026-415/` to `14-ai-development/work-items/AID-2026-421/`.
2. All four work-item files received the following full replacements:
   - `AID-2026-415` → `AID-2026-421`
   - `aid-2026-415` → `aid-2026-421`
   - `aid415` → `aid421`
3. The corresponding INDEX entry was synchronized.
4. The prompt was repinned after the replacements.

New prompt fingerprint:

- `bytes=30067`
- `SHA-256=b02978187c5125c7a8ec5de11b3b4f7e8eac815c1df5e39c37334786b19fb72b`
- `blob=766544a53006c920eaece2ebe25b331dfc47ed5c`

Carrier metadata:

- `carrier.branch: fix/2026-11-29-aid421-protection-fingerprint-fail-closed`
- `carrier.pull_request: 1698`

### 4. Acceptance semantics

**The Work Item ID change from `AID-2026-415` to `AID-2026-421` does not change acceptance semantics.**

This is an identifier correction resulting from an independently established prior claim. It does not constitute a change to the work item's intended scope, requirements, acceptance criteria, protection obligations, or expected behavior.

The new identifier is used consistently in the migrated directory, four work-item files, INDEX entry, prompt fingerprint, and carrier metadata.

The original ID remains owned by PR #1673 in the claim ledger. This work item does not attempt to replace, modify, or supersede that existing ownership.

### 5. Original claim reference disposition

The original claim ref was:

`refs/heads/aid-claims/AID-2026-415`

#### Disposition record (executed)

- disposition: DELETED
- deleted_ref: refs/heads/aid-claims/AID-2026-415
- reason: Erroneous duplicate claim created after the ID had already been claimed by PR #1673.
- replacement_work_item_id: AID-2026-421
- replacement_claim_ref: refs/heads/aid-claims/AID-2026-421
- replacement_pull_request: 1698
- protected_existing_owner: PR #1673
- deletion_http_status: 204
- verification: 404 Not Found

The original ref represented this work item's erroneous duplicate claim attempt, not legitimate ownership of `AID-2026-415`. Deleting it does not authorize deletion or modification of PR #1673's ledger entry or claim ref; the replacement claim ref `refs/heads/aid-claims/AID-2026-421` was confirmed present (`HTTP 200`) after the deletion.

The original PR #1692 was closed and its explanatory comment was recorded:

- PR: #1692
- Comment ID: `7254871387`
- Original remote branch: deleted.

### 6. Replacement PR and observed verification results

The replacement PR is:

- PR: #1698
- Head: `bb4cc306b057220a708d315ed7ee3301da794c0a`
- Base: `928be58a74d059fdaab177d4c931bbe5339531d1`
- State: `open`

The following checks were actually executed locally against head `bb4cc306…` and passed:

| Check | Observed result |
|---|---|
| `check_work_item_uniqueness` | PASS |
| `check_document_management --require-changed origin/main` | PASS |
| `check_work_item_claims` | PASS |
| `check_manifest_blob_pins` | PASS — manifests=200 pins=573 ok=573 |
| `check_repository_hygiene` | PASS — violations=0 |
| `check_work_item_manifest_schema` | PASS — no AID-2026-415 or AID-2026-421 violation |
| `test_check_protection_fingerprint` | PASS — 66 tests OK |

These results document local execution only. They do not assert that any additional CI checks or unlisted validations passed.

### 7. Final disposition

- Original ID: `AID-2026-415`, already owned by PR #1673.
- Corrected ID: `AID-2026-421`.
- Replacement claim ref: `refs/heads/aid-claims/AID-2026-421`.
- Replacement PR: #1698.
- Acceptance semantics: unchanged.
- Original PR #1692: closed.
- Original remote branch: deleted.
- Original erroneous claim ref: deleted (`HTTP 204`, verified `404`); PR #1673's ledger ownership untouched.

The corrected work item proceeds exclusively under `AID-2026-421`.
