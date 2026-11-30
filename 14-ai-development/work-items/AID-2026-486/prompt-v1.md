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
      last_verification_note: "Executed prompt snapshot for Issue #1772 and PR #1852; final claim projection and PR validation remain pending."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-486 — executed prompt snapshot

## Role

Act as the implementation engineer for Issue #1772 in
`oahcom/AiMemoryBrainArchitecture`. Work on branch
`fix/1772-preflight-base-ownership`, currently at
`badd538ca17d094a6a3f2182a4f885b1cf53dee8`, rebased onto
`origin/main` at `15132adb903f9c13bb71a88176eff60684600a4f`.

## Objective

Align `scripts/ci/precheck_pr_body.py` with the authoritative work-item claim
checker so that offline PR-body preflight evaluates work-item identity against
the selected base-tree manifest and the local A claim snapshot without treating
the B projection cache as authorization.

## Fixed contract

Use the following definitions:

- D: the manifest identity mapping in the selected base tree.
- A: the local remote-tracking claim snapshot at
  `refs/remotes/origin/aid-claims/<AID>`.
- B: the rebuildable projection/cache at
  `refs/aid-claims-check/<AID>`.

The server-side namespace
`refs/heads/aid-claims/<AID>` is not the local A snapshot namespace.

The B projection is never an authorization source. Its presence or absence
must not override D or a valid A record.

The absence of a local A ref means only that the local snapshot lacks that ref;
it does not prove that the remote claim is absent.

## References and authority

The authoritative checker is
`scripts/ci/check_work_item_claims.py`.

Its existing record-reading, schema validation, PR binding, and terminal-state
semantics must remain authoritative. Do not duplicate or weaken those checks.

The selected base ref is supplied through `--base-ref`, defaulting to
`origin/main`.

The server-side claim protocol is create-only. Do not edit an existing A claim
to change `pull_request_number` or `source_branch`. Do not manually manufacture
a B projection row.

## Decision matrix

1. If the selected base ref cannot be resolved or read, fail closed with
   `WORK_ITEM_ID_BASE_INCOMPLETE` and exit 2. Do not infer ownership.
2. If D owns the ID and A is absent, pass without requiring a claim. State
   accurately that only the local A snapshot was checked.
3. If D owns the ID and A is present, report `CLAIM_TREE_MISMATCH`.
4. If D does not own the ID and A is absent, report
   `WORK_ITEM_ID_UNREGISTERED` and exit 1, regardless of B.
5. If D does not own the ID and A is present, read and validate the A record
   through the authoritative checker, including the current PR number.
   An unreadable or incomplete record fails closed with
   `WORK_ITEM_ID_CLAIM_INCOMPLETE` and exit 2. Preserve the authoritative
   schema, binding, and terminal-state errors.

## Implementation constraints

- Keep the change limited to `scripts/ci/precheck_pr_body.py` and its tests,
  plus the work-item documentation and registry entry.
- Do not modify `check_work_item_claims.py`.
- Do not modify `check_work_item_uniqueness.py`.
- Do not modify the claim writer, claim protocol, workflows, required checks,
  branch protection, or remote behavior.
- Keep manifest lookup and ID enumeration as pure Git operations.
- Do not claim that missing local refs prove remote absence.
- Do not treat B as authorization or as a substitute for A.
- Do not bypass PR-number binding.

## Required regression coverage

Cover these cases:

- B exists while A is absent: B must not authorize the ID.
- A contains a valid claim while B points to a different record: A must be
  authoritative.
- D and A both contain the same ID: report `CLAIM_TREE_MISMATCH`.
- D owns the ID while A is absent: pass without requiring a claim.

## Validation and deliverables

Record only commands actually executed and their observed results. Distinguish
failed checks from passed checks. Do not claim PR CI, independent review,
Owner acceptance, or merge unless supported by observed evidence.

For PR #1852, the new work-item claim must be created through the existing
claim mechanism using AID-2026-486 and `--pull-request 1852`. Do not reuse or
rewrite the create-only AID-2026-485 claim.

The deliverables are the implementation, regression tests, work-item manifest,
this prompt snapshot, session evidence, and the corresponding INDEX entry.
