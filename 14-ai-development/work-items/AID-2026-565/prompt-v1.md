# AID-2026-565 task book — read `PR_BOUND` events when authorising a claim binding

Operator-supplied work package `CLAIM-REBIND`. Reproduced verbatim in substance.

## Defect

`scripts/ci/check_work_item_claims.py` decides which pull request may use an AID
by reading only the static `claim.pull_request_number` in the create-only claim
record. Because the record can never be rewritten, a work item whose claim was
bound to a pull request that was then closed unmerged can never be carried by a
successor pull request: the gate reports `CLAIM_INVALID` with no code path that
can clear it.

The append-only `PR_BOUND` event family already exists for exactly this case
(`refs/heads/aid-claim-events/<AID>/<event_id>`, written by
`scripts/ci/bind_claim_to_pull_request.py`), and
`scripts/ci/check_work_item_uniqueness.py` already consumes it. The claims
checker does not.

## Required behaviour (adjudicated)

- Zero valid `PR_BOUND` events: the record's own binding stands.
- Exactly one valid event whose `claim_ref_sha` equals the current claim ref
  object SHA: that event's `related_pr` is the binding.
- Two or more: ambiguous, fail closed, never fall back to the record.
- A transfer is authorised only when the previously bound pull request is
  verified closed and unmerged. Open, merged, or unverifiable all refuse.
- At most one transfer per claim lifecycle.
- Binding changes must remain append-only and auditable.
- Occupancy stays durable: `Occupied(x) = A_ever(x) or B(x) or D(x)`; a transfer
  never releases the id.
- Do not widen any binding rule to make a gate green. Do not change branch
  protection. Do not call `PUT /merge`.

## Evidence required

Raw output for a merged-predecessor fixture (must fail) and a
closed-unmerged-predecessor fixture (must pass), plus the full offline suite.

## Environment

Windows PowerShell 5.1, no WSL. Repository `oahcom/AiMemoryBrainArchitecture`.
Work in a worktree derived from `origin/main`.
