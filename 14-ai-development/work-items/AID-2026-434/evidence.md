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
        - "14-ai-development/work-items/AID-2026-434/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Records the authorized scope and intended fail-closed behavior for AID-2026-434. No implementation, final-head test, workflow, CI, or independent-review result is asserted."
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
    canonical_scope: "Fail-closed branch-protection fingerprint verification and regression-test evidence for AID-2026-434"
    canonical_scope_id: "ai-development/aid-2026-434-evidence"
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

# AID-2026-434 evidence

**Attribution:** user-authorized operator (delegated by account owner)  
**Date:** 2026-11-29  
**Repository:** `oahcom/AiMemoryBrainArchitecture`  
**Base commit:** `9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`  
**Related issue:** #1555  
**Work item:** AID-2026-434  
**Implementation branch:** `fix/2026-11-29-aid433-protection-fingerprint-fail-closed`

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
- The AID-2026-434 work-item records and index entry.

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

## AID-2026-434 — Work Item ID Correction and Claim Reference Disposition Evidence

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

The identifier was subsequently corrected three more times as each candidate was
taken by a concurrent writer: `AID-2026-421` (ledger claim held by PR #1705),
`AID-2026-432` (abandoned after a concurrent claim on
`refs/heads/aid-claims/AID-2026-432`), and `AID-2026-433` (abandoned after a
concurrent claim by `fix/2026-11-30-ledger-repin-1703`). The current identifier is:

`AID-2026-434`

Claim registration (authoritative ledger entry plus create-only claim ref):

- Ledger entry: `AID-2026-434`, status `CLAIMED`, pull request #1706.
- Ledger `claimed_at`: `2026-11-30T04:52:40Z`; `expires_at`: `2026-12-14T04:52:40Z`.
- Ledger commit: `c52a089da` (`claim(AID-2026-434): registry record for PR 1706`).
- Claim ref: `refs/heads/aid-claims/AID-2026-434` at `302033d5979a78a07fa86d9c4d1aca07a711ddb2`.
- Claim record `created_at`: `2026-11-30T04:52:36Z`; `expires_at`: `2026-12-14T04:52:36Z`.
- Claim record `nonce`: `96feb17c594243aa9abf2159e76a1f4f`.
- Claim record `source_branch`: `fix/2026-11-29-aid421-protection-fingerprint-fail-closed`.

### 3. Mechanical migration and prompt repinning

The following migration has been completed:

1. Directory renamed through the chain `AID-2026-415/` → `AID-2026-421/` →
   `AID-2026-432/` → `AID-2026-433/` → `AID-2026-434/`.
2. All four work-item files received the following full replacements:
   - `AID-2026-415` → `AID-2026-434`
   - `aid-2026-415` → `aid-2026-434`
3. The corresponding INDEX entry was synchronized.
4. The prompt was repinned after the replacements.

New prompt fingerprint:

- `bytes=30067`
- `SHA-256=60d1a90ebb5b14f5c5753965f46e664998915dec52442b2e89fde38a4a2a4ce7`
- `blob=dc1da45959dedcedd7dd46b7c32270a3f52a850a`

Carrier metadata:

- `carrier.branch: fix/2026-11-29-aid421-protection-fingerprint-fail-closed`
- `carrier.pull_request: 1706`

### 4. Acceptance semantics

**The Work Item ID change from `AID-2026-415` to `AID-2026-434` does not change acceptance semantics.**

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
- replacement_work_item_id: AID-2026-434
- replacement_claim_ref: refs/heads/aid-claims/AID-2026-434
- replacement_pull_request: 1706
- protected_existing_owner: PR #1673
- deletion_http_status: 204
- verification: 404 Not Found

The original ref represented this work item's erroneous duplicate claim attempt, not legitimate ownership of `AID-2026-415`. Deleting it does not authorize deletion or modification of PR #1673's ledger entry or claim ref; the replacement claim ref `refs/heads/aid-claims/AID-2026-434` was confirmed present (`HTTP 200`) after the deletion.

The original PR #1692 was closed and its explanatory comment was recorded:

- PR: #1692
- Comment ID: `7254871387`
- Original remote branch: deleted.

### 6. Replacement PR and observed verification results

The carrier PR is:

- PR: #1706
- Head branch: `fix/2026-11-29-aid421-protection-fingerprint-fail-closed`
- State: `open`
- The exact head SHA is whatever the PR currently reports; it is not restated here.

The following checks were actually executed locally on this work item's final
tree and passed:

| Check | Observed result |
|---|---|
| `check_work_item_uniqueness` | PASS |
| `check_document_management --require-changed origin/main` | PASS |
| `check_work_item_claims` | PASS |
| `check_manifest_blob_pins` | PASS — manifests=203 pins=582 ok=582 mismatch=0 |
| `check_repository_hygiene` | PASS — violations=0 |
| `check_work_item_manifest_schema` | PASS — no AID-2026-415, AID-2026-421 or AID-2026-434 violation |
| `test_check_protection_fingerprint` | PASS — 66 tests OK |

These results document local execution only. They do not assert that any additional CI checks or unlisted validations passed.

### 7. Final disposition

- Original ID: `AID-2026-415`, already owned by PR #1673.
- Corrected ID: `AID-2026-434`.
- Replacement claim ref: `refs/heads/aid-claims/AID-2026-434`.
- Carrier PR: #1706.
- Acceptance semantics: unchanged.
- Original PR #1692: closed.
- Original remote branch: deleted.
- Original erroneous claim ref: deleted (`HTTP 204`, verified `404`); PR #1673's ledger ownership untouched.

The corrected work item proceeds exclusively under `AID-2026-434`.

## Work Item ID Collision Investigation and Corrective Actions

### 1. Root Cause

Three Work Item ID collisions occurred during previous claim attempts.

The direct root cause was using the wrong claim utility:

`scripts/ci/claim_work_item_id.py`

This utility only creates:

`refs/heads/aid-claims/<AID>`

through the GitHub Git References API.

It does not write or update the authoritative work-item claim ledger.

The uniqueness gate reads the authoritative ledger from:

`origin/work-item-claims:14-ai-development/work-items/registry/work-item-claims.yaml`

Therefore, successful creation of an `aid-claims` ref does not establish an authoritative ledger reservation.

The correct ledger-writing utility is:

`scripts/ci/claim_work_item.py`

Its atomic operation is a non-force push to the authoritative ledger ref:

`refs/heads/work-item-claims`

The script performs the ledger update and reports the resulting claim commit.

The repository's GitHub Actions workflows do not create `claim: ...` ledger commits. The document-management workflow reads the ledger, while the work-item ID claim workflow checks claim refs.

### 2. Collision Incident: AID-2026-415

- Candidate claim ref creation: 2026-11-29T09:19:20Z.
- Candidate creation result: HTTP 201.
- Existing authoritative ledger claim: AID-2026-415.
- Existing owner PR: #1673.
- Existing ledger claimed_at: 2026-11-29T08:55:29Z.
- CI classification: GOV-DOC-002 metadata checks.
- CI reported that AID-2026-415 was already CLAIMED in the claim ledger by pull request 1673.
- Our PR #1692 was subsequently closed.
- The associated implementation branch was deleted.
- An attempted claim-ref deletion returned HTTP 204, followed by HTTP 404 during verification.
- Subsequent remote inspection found refs/heads/aid-claims/AID-2026-415 at f78b6d9cb90ae9535f881d0d93d302fcb31ef3e4.

The remote ref is retained as an existing authoritative claim association. Its existence does not establish ownership by the failed candidate attempt.

### 3. Collision Incident: AID-2026-420

- Candidate claim ref creation: 2026-11-29T10:52:39Z.
- Existing authoritative ledger claim: AID-2026-420.
- Existing owner PR: #1661.
- Existing ledger claimed_at: 2026-11-29T11:13:35Z.
- CI classification: GOV-DOC-002 metadata checks.
- CI reported that AID-2026-420 was already CLAIMED in the claim ledger by pull request 1661.
- Our PR #1698 was subsequently closed.
- Its implementation branch was deleted.
- The remote claim ref refs/heads/aid-claims/AID-2026-420 exists at 02f42f2.

The existing claim belongs to PR #1661 and must be retained.

### 4. Collision Incident: AID-2026-421

- Candidate claim ref creation: 2026-11-29T11:47:01Z.
- Claim nonce: dd2e3a712a16baa9aef995ccc03a272d.
- Existing authoritative ledger claim: AID-2026-421.
- Existing owner PR: #1705.
- Existing ledger claimed_at: 2026-11-29T11:47:04Z.
- Authoritative ledger commit: 365c64f96.
- CI classification: GOV-DOC-002 metadata checks.
- CI reported that AID-2026-421 was already CLAIMED in the claim ledger by pull request 1705.
- PR #1705 is closed.
- Its ledger entry remains CLAIMED.
- The remote claim ref refs/heads/aid-claims/AID-2026-421 exists at 3e093d6.

The existing claim ref is retained because the ledger still identifies PR #1705 as the owner.

Closure of PR #1705 does not independently release its Work Item ID.

### 5. Corrective Mechanism

The claim process is corrected as follows:

1. Identify an unused Work Item ID by checking the authoritative ledger and the corresponding claim ref.
2. Obtain the actual pull request number.
3. Run scripts/ci/claim_work_item.py with the selected ID and pull request number.
4. Treat the authoritative ledger ref update as the atomic claim operation.
5. On exit code 3 (LOST_THE_RACE), fetch and reread the ledger, rescan availability, and select the next available ID.
6. On exit code 1 (REFUSED), treat the candidate as occupied and scan the next IDs.
7. Create the corresponding aid-claims ref separately when required by the repository's claim-ref checks.
8. Run the complete work-item and repository validation gates.

The ledger must not be manually edited to simulate a successful claim.

### 6. Authoritative Reservation: AID-2026-432

The selected Work Item ID is:

AID-2026-432

The authoritative ledger already contains the following claim:

- Work Item ID: AID-2026-432.
- Status: CLAIMED.
- Repository: oahcom/AiMemoryBrainArchitecture.
- Pull request: #1706.
- Owner Work Item: AID-2026-432.
- Claimed at: 2026-11-30T04:40:02Z.
- Updated at: 2026-11-30T04:40:02Z.
- Expires at: 2026-12-14T04:40:02Z.
- Ledger branch: work-item-claims.
- Ledger commit: df8050340.
- Ledger commit message: claim: AID-2026-432 for PR 1706.
- Evidence reference: https://github.com/oahcom/AiMemoryBrainArchitecture/pull/1706.

The authoritative ledger commit was created by the repository's legitimate claim process.

PR #1706 is the existing open implementation PR and remains the associated pull request.

At the time of this investigation:

- refs/heads/aid-claims/AID-2026-432 does not exist.
- The work-item directory is still AID-2026-421.
- The four existing work-item files have not yet been migrated to AID-2026-432.

The missing claim ref and directory migration are follow-up actions, not completed historical operations.

### 7. PR and Claim Ref Disposition

- PR #1692: closed.
- PR #1698: closed.
- PR #1705: closed; its authoritative ledger entry remains CLAIMED.
- PR #1706: remains open and is retained as the implementation PR for AID-2026-432.
- AID-2026-420 claim ref: retain.
- AID-2026-421 claim ref: retain.
- AID-2026-432 claim ref: absent at investigation time; creation remains a required follow-up action.

No existing authoritative claim ref is deleted as part of this corrective action.

## Post-merge verification and protection fingerprint result

### Merge

The fail-closed protection fingerprint implementation was merged
into `main`.

- Merge commit: `3c948e2d42fa20f88dff81ec1c8a3206d76259c8`
- Merge time: `2026-11-30T06:42:21Z`
- Merge PR: #1706
- Merge title: `fix(gov): fail closed when the protection fingerprint cannot be verified (AID-2026-434) (#1706)`
- Subsequent main HEAD: `cecf692f59c4525b5ba59fa90fe2c5bb137d972f`

### Regression tests

Executed after the merge against local `main`:

```text
cd scripts/ci
python -m unittest test_check_protection_fingerprint
```

Result:

```text
Ran 66 tests
OK
exit 0
```

### GitHub Actions verification

The Protection fingerprint workflow changed from success before
the merge to failure after the merge.

Relevant runs:

| Run ID | Commit | Conclusion |
|---|---|---|
| 46368172834 | 2318be1c6 | success |
| 46368250147 | 3c948e2d4 | failure |
| 46368386326 | cecf692f5 | failure |

Run `46368250147` reported:

```text
DEGRADED: /protection returned HTTP 403; using the branch summary endpoint.
UNVERIFIABLE strict (requires a successful Administration-authorized /protection read)
INCOMPLETE: full branch-protection fingerprint was not verified; summary-only results cannot establish full compliance.
PROTECTION FINGERPRINT: SUMMARY-ONLY 3 summary field(s) compared, 11 full-fingerprint field(s) unverifiable
```

The checker returned a non-zero exit status, and the workflow
conclusion was `failure`.

This is the expected fail-closed behavior. A summary-only result
cannot establish full protection compliance.

### Remaining live protection drift

Live branch protection remains unrepaired:

- `strict=false`, while the recorded baseline expects `strict=true`.
- `required_pull_request_reviews` remains null.
- The `Protection fingerprint` workflow is not among the 19 required
  status contexts.

Consequently, the workflow failure is an honest, non-blocking
indication of unverifiable protection state.

It must not be interpreted as proof that branch protection is healthy.

### Baseline

The recorded baseline continues to expect `strict=true`.

No baseline change is authorized merely to suppress the
unverifiable result.

### Acceptance evidence status

The implementation is merged and the local regression suite passes.

The following evidence remains outstanding:

- Explicit verification of HTTP 401 and HTTP 404 behavior.
- Auditable mapping of all required regression scenarios.
- Evidence that the baseline was not modified.
- Complete final exact-head workflow evidence, including tested SHA,
  run ID, full result, and exit status.

The Work Item remains open pending completion of acceptance evidence.

## 2026-11-30 — AID-2026-434 Final Implementation and Acceptance Record

### 1. Implementation merge

The implementation for AID-2026-434 was merged.

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Related issue: #1555
- Implementation PR: #1706
- Implementation merge commit: `3c948e2d42fa20f88dff81ec1c8a3206d76259c8`
- Merge timestamp: `2026-11-30T06:42:21Z`

The implementation addresses the requirement that the protection fingerprint validator must fail closed when the complete `/protection` response cannot be retrieved.

### 2. Finalization PR

The finalization PR was merged successfully.

- PR: #1761
- Merge commit: `68ea15d87f83712bf723af41c6efff4aeb6b7d49`
- Merge timestamp: `2026-11-30T08:06:04Z`
- CI result: 24/24 checks successful.

### 3. Related issue closure

Issue #1555 was closed as completed.

- Issue: #1555
- State: `closed`
- State reason: `completed`
- Closed timestamp: `2026-11-30T09:11:01Z`
- Closure comment ID: `7273851261`
- Closure comment URL: https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1555#issuecomment-7273851261
- Closure comment timestamp: `2026-11-30T09:11:00Z`
- Closure comment length: 8623 characters
- SHA-256: `6AF28B66…0EC8A5`
- Local and remote SHA-256 values matched.

### 4. Final acceptance reassessment

The six acceptance criteria were reassessed in the same session.

All six acceptance criteria are SATISFIED.

| Acceptance criterion | Recorded criterion description | Final result |
|---|---|---|
| AC1 | Fail-closed handling for HTTP 401/403/404 responses | SATISFIED |
| AC2 | Successful handling of HTTP 200 responses | SATISFIED |
| AC3 | Protection fingerprint validator test suite | SATISFIED |
| AC4 | Previously satisfied acceptance criterion | SATISFIED |
| AC5 | Protection fingerprint baseline preservation | SATISFIED |
| AC6 | CI protection fingerprint and strict-protection verification | SATISFIED |

AC1, AC2, AC3, AC5 and AC6 were reassessed from UNDETERMINED to SATISFIED. AC4 was already SATISFIED.

### 5. Supporting evidence

#### AC1 — HTTP 401/403/404 fail-closed tests

Four individual tests covering HTTP 401, 403 and 404 responses were executed.

Each test reported:

- `Ran 1 test`
- `OK`
- Exit code `0`

#### AC2 — HTTP 200 tests

Four HTTP 200 test cases were executed.

Each case completed with exit code `0`.

#### AC3 — Complete validator test suite

The complete test suite was executed successfully.

- Test file length: 854 lines
- Test definitions: 66
- Execution result: `Ran 66 tests`
- Test result: `OK`
- Exit code: `0`

#### AC5 — Protection fingerprint baseline preservation

The following comparisons were executed:

`diff 3c948e2d4^ 3c948e2d4 -- scripts/ci/baselines/protection-fingerprint.json`

`diff 3c948e2d4 f21a82040 -- scripts/ci/baselines/protection-fingerprint.json`

Both comparisons reported:

`BYTES=0`

The blob identity in both comparisons was:

`1b415ddc41d29ade86a76d244308918190c0bede`

#### AC6 — Protection fingerprint CI verification

The relevant CI run completed successfully.

- Run ID: `46384562886`
- Head: `f21a82040`
- Conclusion: `success`

The execution log recorded:

`FIELD strict: recorded=true live=true DIRECTION=UNCHANGED`

`PROTECTION FINGERPRINT: 1 field(s) changed, 0 loosened, 1 tightened`

#### Strict protection restoration and subsequent successful runs

The `strict` setting was restored to `true`.

Recorded protection configuration:

- 19 contexts
- `required_pull_request_reviews = null`
- `enforce_admins = true`

The two most recent successful Protection fingerprint runs were:

| Run ID | Commit | Result |
|---|---|---|
| `46378823888` | `68ea15d87` | success |
| `46384562886` | `f21a82040` | success |

### 6. Final acceptance disposition

The final acceptance disposition for AID-2026-434 is:

- AC1: SATISFIED
- AC2: SATISFIED
- AC3: SATISFIED
- AC4: SATISFIED
- AC5: SATISFIED
- AC6: SATISFIED

All six acceptance criteria are SATISFIED.

Issue #1555 is closed with `state_reason=completed`.

The implementation and finalization PRs are merged.

The independent review record remains PENDING. No independent review of the exact implementation head has been represented as completed or passed.
