---
document_metadata:
  domain: ai-development
  role: work-record
  steward: Architecture Governance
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
        - "14-ai-development/work-items/AID-2026-1200/stage-0-registration.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Local provisional Stage-0 snapshot only; no authenticated A claim or B projection readback."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Provisional Stage-0 registration snapshot for Issue #1709"
    canonical_scope_id: AID-2026-1200-STAGE-0
    canonical_scope_keywords:
      - AID-2026-1200
      - Issue-1709
      - STAGE_0
    canonical_conflict_status: None
    normative_status: Informative
---

# Stage 0 Registration Snapshot — AID-2026-1200

- Tracking issue: https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1709
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Requested allocation range: `AID-2026-1200..AID-2026-1299`
- Snapshot baseline: `58668e08f967b5a3190786e3840f5c9d3c1c5159`
- Snapshot date: 2026-11-30
- Status: **PROVISIONAL — not formally allocated**

## Formal allocation protocol

After a PR number exists and authenticated GitHub access is available, run:

```bash
python3 scripts/ci/claim_work_item.py --id AID-2026-1200 --pull-request <PR_NUMBER>
```

The official writer validates A/B/D, creates A using one create-only `POST /git/refs`, projects B only after A returns HTTP 201, and reads both back. Only verified A+B may be reported as `READY`.

## DUAL-AUTHORITY invariants

- A (`refs/heads/aid-claims/AID-2026-1200`) is the sole new-allocation authority.
- B (`refs/heads/work-item-claims`) is a read-only projection and historical ledger, never an independent allocator.
- D (the base-tree historical record) is checked before allocation.
- Existing `HISTORICAL_RESERVED` records must remain intact.
- A-only means `WORK_ITEM_PROJECTION_INCOMPLETE`; do not retry allocation or roll back A.
- B-only or D-only means the ID is already reserved and must be refused.

## Current evidence

- This directory is a provisional Stage-0 snapshot; it is not evidence that AID-2026-1200 has been allocated.
- A create-only POST has not been performed.
- B has not been projected and neither side has been read back.
- The actual PR number is not yet available; therefore the official command cannot yet be invoked with a truthful `--pull-request` value.
- No implementation or merge authorization is inferred.

Stage 0 remains pending until the official writer succeeds and both A and B are verified. Do not add a formal INDEX registration row before that state is established.
