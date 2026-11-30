---
document_metadata:
  domain: ai-development
  role: decision-record
  steward: Architecture Governance
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Owner ruling recorded 2026-11-30"
      decision_date: "2026-11-30"
      approved_version:
        scheme: content-hash
        value: "__BODY_SHA256__"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/adr/OWNER-RULING-GATES-22-23-25-AND-ADR10.md"
        - "PR #1733 merged baseline 58668e08f967b5a3190786e3840f5c9d3c1c5159"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-30"
      last_verification_note: "The #1733 DUAL-AUTHORITY contract is present in the checked-out baseline."
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Canonical
    canonical_scope: "Work-item ID allocation authority, projection and historical reservation"
    canonical_scope_id: ai-development/adr-010-dual-authority-work-item-claims
    canonical_scope_keywords:
      - work-item-claims
      - aid-claims
      - HISTORICAL_RESERVED
      - create-only
    canonical_conflict_status: None
    normative_status: Normative
---

# ADR-10: DUAL-AUTHORITY Work-Item Claim Protocol

- **Status:** Accepted
- **Date:** 2026-11-30
- **Decision baseline:** `58668e08f967b5a3190786e3840f5c9d3c1c5159` (PR #1733)

## Context

Work-item claims have two representations: per-ID refs under `refs/heads/aid-claims/` and a YAML ledger on `refs/heads/work-item-claims`. Treating both as independent writers creates competing allocation authorities. PR #1733 defines the boundary: the per-ID ref allocates; the YAML ledger projects that allocation and preserves historical reservations.

## Decision

Dual authority means two coordinated representations, not two independent allocators.

### A — create-only allocation authority

1. `refs/heads/aid-claims/<AID>` is the sole authority for allocating a new ID.
2. Create A using exactly one create-only `POST /git/refs`.
3. HTTP 201 is the only successful allocation response. HTTP 409, 422, and all other non-201 responses are not success.
4. Existing A refs are never overwritten, force-updated, or reused.

### B — read-only projection and historical ledger

1. `refs/heads/work-item-claims` carries `14-ai-development/work-items/registry/work-item-claims.yaml`.
2. For a new allocation, project B only after A returns 201.
3. B is a projection, not a second allocator. Manual B-only creation cannot allocate an ID.
4. Preserve historical reservations, including `HISTORICAL_RESERVED`, even when no current A ref exists.

### D — base-tree reservation

An ID already present in the base tree remains reserved even if a current A or B representation is absent. D is a historical safety check, not an alternative allocator.

## State and recovery

| Observed state | Meaning | Required action |
|---|---|---|
| A, B and D absent | Candidate may be allocated | Validate, then create A |
| A created (201), B not projected | `WORK_ITEM_PROJECTION_INCOMPLETE` | Repair B; do not recreate A |
| A exists and B readback matches | `READY` | Allocation complete |
| A already exists | `WORK_ITEM_ID_ALREADY_RESERVED` | Refuse |
| B-only historical reservation | `WORK_ITEM_ID_ALREADY_RESERVED` | Preserve as `HISTORICAL_RESERVED`; refuse |
| D-only reservation | `WORK_ITEM_ID_ALREADY_RESERVED` | Preserve history; refuse |
| A/B disagreement cannot be classified | Incomplete/undecided | Fail closed; investigate without mutation |

## Controlled writer

`scripts/ci/claim_work_item.py` is the single controlled writer:

1. Read and validate A, B and D.
2. Create A with create-only `POST /git/refs`.
3. Only after HTTP 201, append the B projection using compare-and-swap.
4. Read back A and B.
5. Report `READY` only after both are verified.

GitHub does not provide a cross-ref transaction. This operation is a saga: if B projection or readback fails after A succeeds, A remains allocated and B must be repaired. Never roll back A or allocate the same ID again.

## Invariants

- A is the sole create authority.
- B is a read-only projection for new claims and a durable historical ledger.
- D is checked before allocation.
- `HISTORICAL_RESERVED` records are preserved.
- `READY` requires verified A and B readback.
- B-only and D-only reservations are unavailable.
- A-only is incomplete, not free.
- No force push or destructive rewrite is permitted on claim refs or the ledger.
- Outcomes distinguish claimed, refused, and incomplete states.

## Operational verification

Use the official entry point:

`python3 scripts/ci/claim_work_item.py --id <AID> --pull-request <PR>`

A local directory, manifest, or INDEX row is not evidence that A or B was created. Never hand-edit remote authority refs or the B ledger instead of using the official writer.

## Supersession

This ADR supersedes earlier proposals assigning sole allocation authority to `refs/heads/work-item-claims` or treating `refs/heads/aid-claims/<AID>` as optional. It does not erase historical records or retroactively reinterpret completed claims.
