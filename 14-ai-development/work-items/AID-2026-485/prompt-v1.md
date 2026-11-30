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
      last_verification_note: "Execution and validation results are recorded in the companion session-evidence.md; independent review and Owner acceptance are not recorded."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-485 — executed prompt snapshot

## Role

Act as the design and implementation owner for the offline PR-body preflight correction in `oahcom/AiMemoryBrainArchitecture`, Issue #1772.

Produce the implementation and regression tests. The operator is responsible for applying the supplied changes, running commands, committing, and reporting raw execution results.

## Objective

Align `scripts/ci/precheck_pr_body.py` with the authoritative work-item claim model implemented by `scripts/ci/check_work_item_claims.py`.

The offline preflight must determine work-item ownership from the selected base tree and the local A claim snapshot. It must not treat the B projection cache as authorization.

## Fixed contract

### Refs and authority

- D is the manifest identity mapping in the tree resolved from `--base-ref`.
- The default base ref is `origin/main`.
- A is the local remote-tracking claim snapshot:
  `refs/remotes/origin/aid-claims/<AID>`.
- B is the rebuildable projection cache:
  `refs/aid-claims-check/<AID>`.
- B is never an authorization source.
- The authoritative checker’s server-side namespace
  `refs/heads/aid-claims/<AID>` is not the local offline A ref.

### Decision matrix

1. If the base ref cannot be resolved or its tree cannot be read, report `WORK_ITEM_ID_BASE_INCOMPLETE` and exit 2. Do not infer ownership.
2. If D contains the work-item ID and A is absent, pass the ownership check. Report that no claim is required for a base-owned ID. A-ref absence means only that the local snapshot has no corresponding ref; it does not prove remote absence.
3. If D contains the work-item ID and A exists, report `CLAIM_TREE_MISMATCH`. A claim cannot authorize an ID already owned by the base tree.
4. If D does not contain the ID and A is absent, report `WORK_ITEM_ID_UNREGISTERED` and exit 1. B must not change this result.
5. If D does not contain the ID and A exists, read the record from A using the authoritative checker and validate it using the checker’s validation semantics.
6. If the A record cannot be read, report `WORK_ITEM_ID_CLAIM_INCOMPLETE` and exit 2.
7. Invalid schema, invalid binding, or terminal claim state must retain the authoritative checker’s failure semantics, including `CLAIM_INVALID` and `AID_ALREADY_CLAIMED` where applicable.
8. Pass the requested pull-request number to the authoritative record validator so PR binding is checked by the existing contract.

### Implementation constraints

- Reuse the authoritative checker’s pure functions and constants where applicable:
  `manifest_map_at`, `manifest_ids_at`, `read_record`, `validate_record`,
  `AID_RE`, `MANIFEST_ROOT`, `RECORD_PATH_TEMPLATE`, and `CLAIM_REF_PREFIX`.
- Set the checker module’s `_GIT_CWD` to the resolved repository root while invoking checker functions, so repository-relative Git operations work when the caller’s current directory differs from the repository root.
- Do not modify `scripts/ci/check_work_item_claims.py`.
- Do not change workflows, branch protection, required checks, claim writers, or remote claim protocol.
- Do not weaken gates, convert failures into warnings, or use B as a fallback authorization source.
- Keep the preflight offline. A-ref freshness is bounded by the latest fetch and must be described accurately.

## Required regression coverage

The tests must cover:

- Base-tree ownership without an A claim passes.
- Base-tree ownership with an A claim produces `CLAIM_TREE_MISMATCH`.
- An unresolved base ref fails closed with exit 2.
- An unreadable A record fails closed with exit 2.
- Pull-request binding is validated by the authoritative checker.
- B-only presence does not authorize an unregistered ID and does not cause the A record reader to be called.
- A valid `CLAIMED` record in A is accepted even when B points to a different SHA.
- D+A conflict is detected before attempting to read or validate the A record.

## Validation and deliverables

Deliver the preflight implementation and its regression tests. Preserve the authoritative checker unchanged. Record actual test and gate results in the companion session evidence; do not claim CI, independent review, or Owner acceptance unless those events have actually occurred.
