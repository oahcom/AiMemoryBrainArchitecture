---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Local preflight tests, authoritative claim-checker tests, real-repository preflight cases, and manifest blob-pin validation passed. PR CI, independent review, Owner acceptance, and merge are not recorded."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# Session Evidence — AID-2026-485

## Session role / use case

- **Role:** IMPLEMENTER
- **Work item:** `AID-2026-485`
- **Repository:** `oahcom/AiMemoryBrainArchitecture`
- **Related issue:** #1772
- **Base commit:** `203d3dec0ff983251c13e54fa0b7867fb6679420`
- **Implementation commit reported by operator:** `14f0d3732`
- **Implementation file:** `scripts/ci/precheck_pr_body.py`
- **Test file:** `scripts/ci/test_precheck_pr_body.py`
- **Authoritative checker:** `scripts/ci/check_work_item_claims.py`

The implementation aligns offline PR-body preflight ownership decisions with the authoritative work-item claim model. The operator applied the changes, committed them, and executed the validation commands recorded below.

## Actual AI input

The implementation task required the offline PR-body preflight to use:

- **D:** the work-item manifest identity mapping from the selected base tree, defaulting to `origin/main`.
- **A:** the local remote-tracking claim snapshot at `refs/remotes/origin/aid-claims/<AID>`.
- **B:** the rebuildable projection cache at `refs/aid-claims-check/<AID>`, which must never authorize a work-item ID.

The required decision semantics were:

1. If the base ref cannot be resolved or read, fail closed with `WORK_ITEM_ID_BASE_INCOMPLETE` and exit 2.
2. If D owns the ID and A is absent, pass because no claim is required for a base-owned ID.
3. If D owns the ID and A exists, reject with `CLAIM_TREE_MISMATCH`.
4. If D does not own the ID and A is absent, reject with `WORK_ITEM_ID_UNREGISTERED`; B must not change this result.
5. If D does not own the ID and A exists, read and validate the record through the authoritative checker, including pull-request binding.
6. If the A record cannot be read, fail closed with `WORK_ITEM_ID_CLAIM_INCOMPLETE` and exit 2.

The task explicitly prohibited modifying `scripts/ci/check_work_item_claims.py`, weakening existing gates, or changing the claim writer, workflows, branch protection, required checks, or remote claim protocol.

Regression coverage was required for B-only non-authorization, A taking precedence over a different B SHA, and D+A conflict detection. Validation evidence was to include only commands and outcomes actually reported as executed.

## AI-visible output

### Preflight test suite

Command:

