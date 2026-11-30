---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: ai-development
  role: decision-record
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
      last_verified_date: "2026-11-30"
      last_verification_note: "Records the corrected claim-ref durability model and its implementation requirements; no Owner approval or independent review is asserted."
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
    canonical_scope: "AID claim-ref allocation linearization and permanent occupancy"
    canonical_scope_id: "ai-development/aid-claim-ref-durability"
    canonical_scope_keywords:
      - "aid-claims"
      - "allocation"
      - "permanent-occupancy"
      - "claim-ref"
      - "durability"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID claim-ref durability and permanent occupancy

## Decision

A claim ref is the allocation linearization authority, not an independently
durable allocation record.

The namespace `refs/heads/aid-claims/<AID>` supplies the atomic create-only
operation that serializes competing allocation attempts. A GitHub branch ref
can nevertheless be deleted by an authorized external actor. Deletion can make
the claim record unreachable from the origin repository.

Consequently, neither the existence nor the absence of a current claim ref is
sufficient to establish permanent occupancy or availability.

The authority model distinguishes three responsibilities:

1. **A — Allocation Linearization Authority:** the create-only claim ref
   establishes the allocation-time uniqueness point.
2. **B — Durable Occupancy Record:** the work-item-claims ledger preserves
   permanent occupancy and lifecycle information.
3. **D — Durable Main-Tree Record:** the main-branch manifest preserves the
   permanent work-item identity and its delivery record.

B and D are durable occupancy records. A is the allocation-time concurrency
primitive.

## Mandatory invariants

For every AID `x`:

- A historical allocation recorded in A, B, or D permanently occupies `x`.
- `Occupied(x)` implies `NeverReallocate(x)`, regardless of lifecycle state or
  current claim-ref existence.
- A candidate must be rejected if its identifier occurs in A_ever, B, or D.
- Every new protocol-compliant allocation must establish its A claim ref and
  durable B/D occupancy records.
- CLAIMED, MERGED, ABANDONED, and EXPIRED do not release an identifier.
- A missing historical claim ref must never be recreated as a recovery action.
- READY additionally requires a valid D manifest and all applicable required
  checks to pass.

The allocation rejection rule is:

`Candidate(x) ∩ (A_ever ∪ B ∪ D) != ∅ => REJECT`

The occupancy rule is:

`Occupied(x) => NeverReallocate(x)`

## Historical occupancy

The repository maintains an append-only snapshot of A claim refs.

The snapshot records:

- Every claim ref observed as live, with its observed object SHA.
- Every observed-and-deleted ref, retaining its original SHA.
- Historical missing-ref exceptions for which the original SHA was never
  observed, explicitly marked as unobserved rather than assigned an invented
  SHA.

The snapshot is an occupancy record, not an alternative mechanism for creating
or restoring refs.

A candidate cannot release an identifier by editing its own snapshot. The
allocation uniqueness checker therefore reads the snapshot from the target
base tree.

A snapshot entry for an introduced identifier produces
`WORK_ITEM_ID_ALREADY_RESERVED`.

## Integrity detection

The integrity detector reconciles:

- A_now: the currently enumerated remote claim refs.
- A_ever: the append-only historical snapshot.
- B: the durable work-item-claims ledger.
- D: the main-tree work-item manifests.

The detector distinguishes missing and changed refs, unregistered allocations,
A-only allocations, duplicate occupancy, missing durable records, and
cross-authority state mismatches.

Its violation vocabulary includes:

- `MISSING_A`
- `CHANGED_SHA`
- `UNREGISTERED_A`
- `A_ONLY_ALLOCATION`
- `DUPLICATE_OCCUPANCY`
- `MISSING_B`
- `MISSING_D`
- `STATE_MISMATCH`

An incomplete authoritative source must not be interpreted as an empty source.
A failed enumeration or fetch must not produce a passing verdict.

## Preventive and compensating controls

A scheduled integrity detector provides detection, not automatic repair.

A repository ruleset targeting `aid-claims/*` with Restrict deletions is
recommended as a preventive control. Bypass permissions should be limited to
explicitly authorized security administrators.

Applying branch protection or ruleset changes is an Owner decision and is
outside this work item's implementation.

## Prohibited recovery behavior

A missing historical claim ref must NOT be recreated automatically or
manually as a recovery action.

Recreating a deleted ref with an old SHA would create a new ref-creation event
under an identifier already allocated. It would not restore the original
deletion event or prove continuity of the original remote reference.

Only a separately authorized architecture decision may establish a different
recovery protocol.

Until then, missing refs remain historical integrity exceptions. They are
never silently recreated and never treated as available identifiers.

## Known residual risk

An actor with sufficient repository or ruleset bypass permissions can still
delete a claim ref. Detection may be delayed until the next scheduled
integrity-detector execution.

Git history and reviewed occupancy records provide additional evidence but do
not make a deleted remote ref independently recoverable.

The 22 previously existing but currently absent refs remain permanently
occupied. Their original SHAs and associated B/D records must be retained in
the integrity evidence.

## Operating references

| File | Role |
|---|---|
| `scripts/ci/aid-claims/ever-seen.json` | Append-only A_ever snapshot |
| `scripts/ci/check_aid_claim_integrity.py` | A_now/A_ever/B/D reconciliation |
| `scripts/ci/test_check_aid_claim_integrity.py` | Integrity-detector regression tests |
| `.github/workflows/aid-claim-integrity.yml` | Scheduled detector |
| `scripts/ci/check_work_item_uniqueness.py` | Candidate allocation uniqueness enforcement |
