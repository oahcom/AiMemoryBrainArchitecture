---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Task snapshot reconstructed from the authorized work-item instructions and coordinator-reported implementation facts. Original platform-transmitted prompt bytes and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-530 — Historical claim classification (executed task snapshot)

Repository: `oahcom/AiMemoryBrainArchitecture`
Assigned baseline: `main` at `3d39fdedb59f06a4d7568d8849ee3bcc98b0317f`
Date: 2026-12-01

## Assignment

Correct the Work Item ID claim checker so that an immutable claim reference does not cause a false violation after the work item has legitimately merged into the base tree.

The checker currently treats a claim for an AID already present in the base tree as `CLAIM_TREE_MISMATCH`, without distinguishing an active claim from a historical claim whose owning pull request has already merged. This makes a legitimate follow-up change fail because the historical claim reference is protected against deletion.

Implement the distinction between the following two cases:

1. **Historical claim — permitted.** The AID directory is already present in the base tree, and the pull request that owns the claim is confirmed merged. The claim reference is historical evidence. Count it as historical and do not report a tree-mismatch violation.
2. **Active or competing claim — rejected.** The claim-owning pull request is still open, or is closed without merging. Keep the claim blocking. This includes a pull request attempting to reuse its own still-open claim for an AID already present in the base tree.

## Mandatory two-fact condition

The historical exemption MUST require both independent facts:

- The AID directory exists in the base tree.
- The pull request owning the claim is confirmed merged.

Neither condition is sufficient by itself. In particular, do not implement a blanket exemption for every claim whose AID appears in the base tree. Always inspect the owning pull request's merge state before accepting a base-tree-owned claim as historical.

## Implementation requirements

1. Resolve the owning pull request using `claim.pull_request_number` when it is non-null.
2. For legacy records with a null PR number, resolve the PR using `claim.source_branch`. Select the highest-numbered matching pull request returned by the repository lookup.
3. Read pull-request state through GitHub REST:
   - `merged_at` non-null means `MERGED`.
   - `state == "open"` means `OPEN`.
   - Otherwise classify it as `CLOSED`.
4. If the PR cannot be identified, its state cannot be read, or the lookup fails, return `CLAIM_UNVERIFIED` and fail closed. Never infer that an unreadable PR has merged.
5. For a base-tree-owned AID:
   - `MERGED`: record the claim as historical and continue without `CLAIM_TREE_MISMATCH`.
   - `OPEN` or `CLOSED`: retain `CLAIM_TREE_MISMATCH`, identify the holding PR and its state, and exit nonzero.
6. Preserve the existing behavior when the AID is absent from the base tree. A merged claim must not create an exemption for an ID that the base tree does not own.
7. Preserve `verify-all` behavior and every unrelated validation path.
8. Pass `GH_TOKEN` to the workflow verification step for read-only PR-state inspection. Retain the existing `contents: read` and `pull-requests: read` permissions.
9. Make the PR-state and source-branch resolution injectable so tests can use offline fixtures without network access.

## Required regression proof

Add offline tests proving all of the following:

- A base-tree-owned AID with a claim whose owning PR is merged is accepted and counted as historical.
- A legacy claim with a null PR number resolves through its source branch and accepts only after the resolved PR is confirmed merged.
- A base-tree-owned AID whose claim is held by another open PR remains rejected.
- A base-tree-owned AID whose claim is held by the current open PR remains rejected.
- A merged claim for an AID absent from the base tree remains rejected.
- An open competing claim remains rejected, while the same PR succeeds when it is the current PR and no competing claim exists.
- An unreadable or unresolvable owning PR produces `CLAIM_UNVERIFIED` and a nonzero exit.

The tests must exercise injected PR-state and branch-to-PR fixtures. They must not require live GitHub access.

## Strict scope boundary

Do not weaken the claim gate to make the tests pass. Do not treat base-tree presence as sufficient evidence of a historical claim. The owning pull request's merged state is a mandatory second check.

Do not:
- Modify ruleset `28372909`.
- Delete or rewrite any immutable claim reference.
- Change the claim record format, schema, or existing record fields.
- Relax fail-closed behavior.
- Change `verify-all` behavior.
- Change branch protection, required contexts, or unrelated workflows.
- Expand the implementation into claim creation, claim mutation, or unrelated ledger redesign.

## Verification and reporting

Run the complete test command:

`python scripts/ci/test_claim_work_item_id.py`

Report the exact test count and result. Include the seven new historical-claim regression cases and their observed outcomes. Record the real remote reproduction for PR #1830, including the pre-fix violation and post-fix PASS output. Do not claim GitHub CI, independent review, or Owner acceptance unless separately verified.

The work-item manifest and Session Evidence must preserve the distinction between locally measured evidence and unverified execution-session provenance.
