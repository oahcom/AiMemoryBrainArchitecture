---
document_metadata:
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
        - "14-ai-development/work-items/AID-2026-450/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "This is an authored task snapshot; it is not represented as an independently retrieved platform prompt or verified execution transcript."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Authored implementation task snapshot for AID-2026-450: post-merge ownership evaluation in the work-item uniqueness checker."
    canonical_scope_id: "ai-development/aid-2026-450-prompt-snapshot"
    canonical_scope_keywords:
      - "AID-2026-450"
      - "CI gate repair"
      - "work-item uniqueness"
      - "claim ownership"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-450 — Implementation task snapshot

## 1. Objective

Repair the post-merge false positive in
`scripts/ci/check_work_item_uniqueness.py`.

An identity-free push to main must not re-evaluate ownership against the
pull request whose atomic allocation already succeeded before the merge.

The checker must continue loading the authoritative ledger and enumerating
the A-claim refs.

## 2. Required production change

Change only the B-ledger ownership-conflict construction.

Current:

```python
blocked: dict[str, dict] = {}
for claim in claims:
    if claim["status"] not in BLOCKING_STATUSES:
        continue
    if is_own_claim(claim, pull_request, repository):
        continue
    blocked.setdefault(claim["work_item_id"], claim)
```

Replacement:

```python
blocked: dict[str, dict] = {}
if pull_request is not None:
    for claim in claims:
        if claim["status"] not in BLOCKING_STATUSES:
            continue
        if is_own_claim(claim, pull_request, repository):
            continue
        blocked.setdefault(claim["work_item_id"], claim)
```

Do not modify `is_own_claim()`.

Do not modify `a_claim_authorises()`.

Do not change the workflow's authoritative-ledger arguments.

## 3. Mandatory invariants

Pull-request and merge-group ownership enforcement remains strict.

A newly introduced identifier must be authorized by the exact PR
number and repository.

`MERGED` remains non-exempt.

`ABANDONED` and `EXPIRED` remain permanent reservations.

Missing identity must never default to PR ownership.

The duplicate-declaration rule remains unchanged.

The A∪B∪D allocation and projection rules remain unchanged.

The following findings remain active:

- WORK_ITEM_ID_ALREADY_RESERVED
- WORK_ITEM_PROJECTION_INCOMPLETE
- WORK_ITEM_ID_UNALLOCATED
- A_B_PROJECTION_MISMATCH
- HISTORICAL_RESERVED

## 4. Regression coverage

Add an authoritative-ledger integration test to
`scripts/ci/test_work_item_uniqueness.py`.

Construct a bare Git remote containing:

- A work-item-claims ledger branch;
- An A-claim ref;
- The corresponding A-claim record;
- A ledger row projecting the exact A commit.

Run the checker three ways:

1. Identity-free push: PASS.
2. Exact owning PR and repository: PASS.
3. Same PR number and different repository: VIOLATION.

The test must fail before the production patch and pass afterward.

It must continue to exercise both authoritative sources.

## 5. Workflow disposition

Do not change `.github/workflows/document-management.yml`.

Preserve `--registry-ref` and `--remote` on push.

The existing post-merge comment is correct and must remain.

The `GOV-DOC-002 metadata checks` context and
`Work-item claim uniqueness` context share the same checker defect.

## 6. Competing PR disposition

Do not incorporate PR #1780's removal of authoritative-ledger arguments
from the push invocation.

That change disables projection checks and is not an acceptable repair.

## 7. Verification requirements

Capture pre-patch red evidence using the new authoritative-ledger test.

Capture post-patch green evidence using the same test.

Run the complete existing uniqueness test suite.

Run both required CI contexts on the implementation PR.

Record exact base and head commits, test run identifiers and full CI run ID.

Do not claim independent review, merge or Owner acceptance without
corresponding evidence.

## 8. Delivery

Work item: AID-2026-450

Tracking issue: #1796

Implementation PR: NOT_YET_OPENED

Repository: oahcom/AiMemoryBrainArchitecture

Base: 267733e311cff37c1c852d49343bdabfa1c1b0b0

Head: NOT_YET_RECORDED
