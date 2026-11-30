# AID claim ref durability and permanent occupancy

This document is the normative authority model for AID allocation. It supersedes
any reading of an earlier design that treated `refs/heads/aid-claims/<AID>` as an
independently durable record.

### AID Claim Ref Durability and Permanent Occupancy

**AID claim refs are allocation-time linearization points, not independently durable allocation records.**

The `refs/heads/aid-claims/<AID>` namespace provides the atomic create-only operation used to serialize competing allocation attempts. However, a GitHub branch ref can be deleted by an authorized external actor. When a claim ref is deleted, its claim record may cease to be reachable from the origin repository if no other reachable Git object retains it.

Consequently, the existence of an AID claim ref is not a permanent occupancy guarantee, and the absence of a claim ref is never evidence that an AID is available.

#### Authority and durability model

The protocol distinguishes three responsibilities:

1. **A — Allocation Linearization Authority:** The claim ref establishes the allocation-time uniqueness point through create-only ref creation.
2. **B — Durable Occupancy Record:** The work-item-claims ledger preserves permanent occupancy and lifecycle information.
3. **D — Durable Main-Tree Record:** The main-branch manifest preserves the permanent work-item identity and its delivery record.

B and D are durable occupancy evidence. A is the allocation-time concurrency primitive. The required integrity checker enforces the relationship between all three.

Historical B-only, D-only, and A-only records remain permanently occupied. They must not authorize a new allocation merely because another authority record is absent.

#### Mandatory invariants

For every AID `x`:

- `Occupied(x)` is true if and only if `x` has an established historical allocation record or appears in B or D.
- `Occupied(x)` implies `NeverReallocate(x)`, regardless of lifecycle state or current claim-ref existence.
- A candidate AID must be rejected if it appears in any of the historical A allocation records, B, or D.
- Every new protocol-compliant allocation must establish its A claim ref and durable B/D occupancy records.
- AID lifecycle states, including CLAIMED, MERGED, and ABANDONED, do not release the identifier.
- `Ready(x)` additionally requires a valid D manifest and all applicable required checks to pass.

Formally:

`Candidate(x) ∩ (A_ever ∪ B ∪ D) != ∅ => REJECT`

`Occupied(x) => NeverReallocate(x)`

#### Detection and compensation

The repository must maintain an append-only historical snapshot of A claim refs, including their original object SHAs. A scheduled integrity detector must compare this snapshot with the current remote refs and report missing or changed refs.

The detector must also reconcile A, B, and D, distinguishing historical migration exceptions from violations of the active allocation protocol.

The required allocation checker must independently reject candidates already occupied in any of the three namespaces. Ref-count checks alone are insufficient; historical identifier and SHA-set inclusion must be checked.

Where repository ruleset capabilities are available, a branch ruleset targeting `aid-claims/*` should enforce Restrict deletions, with bypass permissions limited to explicitly authorized security administrators.

#### Known residual risk

An actor with sufficient repository or ruleset bypass permissions can still delete a claim ref. Detection may be delayed until the next scheduled execution. The repository's Git history and reviewed occupancy records provide additional evidence but do not make a deleted ref independently recoverable.

The 22 claim refs identified as previously existing but currently absent are historical missing-ref exceptions. Their original SHAs and associated B/D records must be retained in the integrity evidence. They remain permanently occupied.

#### Prohibited recovery behavior

A missing historical claim ref must NOT be recreated automatically or manually as a recovery action.

Recreating a deleted ref using the old SHA would make a new create operation appear under an identifier that was already allocated. It would not restore the original ref-deletion event or prove continuity of the original remote reference.

Such recreation would undermine the semantics of create-only allocation and obscure the distinction between the original allocation and a subsequent operation.

Only a separately authorized architecture decision may establish a different recovery protocol. Until such a decision exists, missing refs are recorded as historical integrity exceptions, never silently recreated, and never treated as available identifiers.

## Operating this model

| File | Role |
|---|---|
| `scripts/ci/aid-claims/ever-seen.json` | Append-only `A_ever`: every claim ref ever observed, plus the recorded exceptions for refs that disappeared before they could be observed |
| `scripts/ci/check_aid_claim_integrity.py` | Reconciles `A_now`, `A_ever`, `B` and `D`; exit `0` pass, `1` violation, `2` cannot reach a verdict |
| `scripts/ci/test_check_aid_claim_integrity.py` | Pins each rule of the reconciliation |
| `.github/workflows/aid-claim-integrity.yml` | Scheduled detector; never writes a ref, a ledger row or a manifest |

Appending a ref to `ever-seen.json` is a normal reviewed change: add the id and
the sha of the live ref in the pull request that allocates it. Entries are never
removed and their shas are never rewritten; a sha change is reported as
`CHANGED_SHA`, not as a new allocation.

A missing entry that was never recorded because its ref was already gone is
recorded as an exception with `"original_ref_sha": null` and
`"sha_never_observed": true`. Inventing a sha would fabricate evidence.

Repository rulesets (`aid-claims/*`, *Restrict deletions*) are the only
preventive control; they are recommended here and are **not** applied by this
change, because branch protection and ruleset changes are owner decisions.
