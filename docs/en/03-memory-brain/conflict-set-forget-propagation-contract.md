---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-brain
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Normative architecture target; implementation and crash-injection conformance remain deferred."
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
    canonical_status: Candidate
    canonical_scope: "Owner-D logical authority, ConflictSet lifecycle, Intent/Lease, and complete Forget T1 propagation"
    canonical_scope_id: "memory-brain/conflict-set-forget-propagation"
    canonical_scope_keywords:
      - conflict-set
      - forget-propagation
      - canonical-commit-cursor
      - intent-lease
      - typed-supersedes
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "03-memory-brain/conflict-set-forget-propagation-contract.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/conflict-set-forget-propagation-contract.md"
---

# ConflictSet and Forget Propagation Contract

- Version: 1.0.0-draft
- Status: **Draft / Normative architecture target**
- Source: [Canonical specification](../../../03-memory-brain/conflict-set-forget-propagation-contract.md)
- Source revision: 900b1ebd5817e2c77ba2ba225d23b2d9e5514122
- Scope: logical authority, ConflictSet semantics, Intent/Lease, and Forget T1 propagation; no implementation conformance is claimed.
- Issues: #3248 and the logical-authority side of #3118.

## 1. Purpose and authority boundary

This contract closes the logical gaps tracked by #3248 and #3118. Owner D is the sole logical authority for `CanonicalCommitCursor`, `ForgetFence`, `ConflictSet` state and transitions, and logical `Intent/Lease`. Owner I remains the authority for authorization, `PermissionEpoch`, global policy, and Global Forget Completion; it does not issue or own a Forget fence, canonical commit cursor, ConflictSet decision, or logical lease outcome. Storage adapters persist and enforce D-issued values but MUST NOT mint, reinterpret, lower, or independently advance them. A storage receipt proves local durability only.

ForgetFence authority is already established by AID-2026-089 (PR #1232, merge commit d914e8a1f8a1ba24c21c41a9249489d544388185): D is the sole logical issuer of ForgetOperation identity/state and ForgetFence generation/cursor; Storage-local fence rows are D-derived, rebuildable projections; I owns authorization, global policy and Global Forget Completion. The historical Owner-I Fence attribution in canonical-memory-store.md §17 was superseded before this PR's base; §17 does not assign Fence issuance to I. This contract does not modify canonical-memory-store.md or memory-lifecycle-manager.md; both remain unchanged by this PR. The existing dangling relative reference in memory-lifecycle-manager.md is intentionally deferred because its repair requires a coordinated scripts/ci baseline change outside this PR.

`CanonicalCommitCursor` is D-issued, strictly monotonic in its declared stream/partition scope, and identifies committed canonical order. A timestamp, SQLite rowid, local sequence, lease epoch, or storage receipt MUST NOT substitute for it. `ForgetFence` is D-issued and monotonically scoped to its exact target/scope key. Unrelated scopes are not comparable.

## 2. Logical Intent/Lease state machine

Owner D defines and decides the logical state machine for D-owned canonical commit/publication Intent and Lease only. Owner E retains ownership of compiler work state, including compiler work items, attempts, execution leases, retry, DLQ, and replay state; `AttemptId`, `LeaseId`, and `DerivationRunId` remain E-owned execution identities. E MUST only adapt D-authorized canonical Intent/Lease transitions where applicable and MUST NOT copy, fork, or independently decide D's canonical state machine. The `lease_epoch` below is scoped only to one immutable D-owned canonical `intent_id`, starts at 0 before its first lease, and increases by exactly one for every successful D-owned lease acquisition.

| From | To | Sole authority and guard |
|---|---|---|
| `PENDING` | `LEASED(epoch)` | D grants the first eligible lease; persist epoch 1 and a D-issued logical lease deadline. |
| `PENDING` | `ABORTED` | D explicitly aborts an orphaned intent during recovery or by an authorized cancellation. |
| `PENDING` | `EXPIRED` | D recovery expires an orphan only after its persisted pending-claim deadline plus the grace window. |
| `LEASED(epoch)` | `COMMITTED` | D accepts the commit by atomic CAS matching `intent_id`, state, exact `lease_epoch`, `request_digest`, the bound I-issued authorization-decision reference, and the bound `PermissionEpoch`; at the same commit linearization boundary, independently revalidate that I authorization is current, valid for the exact actor/scope/operation, and that the bound PermissionEpoch is still current, while D logical time remains strictly before the lease deadline. Unknown, stale, revoked, or unverifiable I state MUST fail closed. |
| `LEASED(epoch)` | `ABORTED` | D explicitly aborts the current attempt; the holder cannot self-assert this transition. |
| `LEASED(epoch)` | `EXPIRED` | D recovery marks the attempt expired only after its deadline plus the grace window. |
| `EXPIRED` | `LEASED(epoch+1)` | D grants a new lease only after the prior deadline plus grace; the new epoch MUST be strictly greater than the expired epoch. |
| `EXPIRED` | `ABORTED` | D explicitly terminates the expired intent; no lease can be reacquired afterward. |
| `COMMITTED` or `ABORTED` | — | Terminal states; no outgoing transition is legal. |

Every canonical commit Intent MUST bind an I-issued authorization-decision reference and the PermissionEpoch under which that decision was granted. At the `LEASED(epoch) → COMMITTED` linearization boundary, D MUST independently revalidate the current I authorization decision and PermissionEpoch for the exact actor, scope, operation, and request digest; a previously valid decision or cached epoch is insufficient if it is stale, revoked, unknown, or cannot be verified. D lease validity and I authorization validity are independent mandatory guards; success of one MUST NOT imply success of the other.

A duplicate commit returns `ALREADY_COMMITTED` only after exact durable read-back confirms the same intent, digest, commit identity, and epoch. A stale epoch deterministically returns `LEASE_FENCED`; a matching epoch whose deadline has passed returns `LEASE_EXPIRED`; every other illegal transition returns `INVALID_INTENT_TRANSITION`. `COMMITTED` and `ABORTED` are terminal even when a caller retries.

### Lease clock authority and bounded skew grace

D issues and owns a durable monotonic logical lease clock. Every `PENDING` claim deadline and `LEASED` lease deadline is persisted as a `lease_deadline_tick` in that D clock domain, together with its clock-domain/anchor generation. The durable logical clock floor MUST never move backward across process restart or recovery. Owner D, not SQLite or Owner E, compares the current logical tick and signs/authorizes deadline decisions. A local wall clock, wall-clock timestamp, process-local monotonic counter without a durable D anchor, SQLite rowid, or caller-supplied time MUST NOT determine expiry.

The `clock-skew grace window` is fixed and bounded: `G = 5 seconds` in the D logical clock domain; it MUST NOT be extended dynamically or treated as unbounded. The grace value is also the maximum admitted inter-node clock-skew bound; observed or unprovable skew greater than `G` MUST fail closed and MUST NOT trigger expiry or lease takeover. Before or at `deadline + G`, no recovery worker may transition the old attempt to `EXPIRED` or acquire a replacement lease. Reacquisition `EXPIRED → LEASED(epoch+1)` is allowed only when `now_D > deadline + G`. The old holder is nevertheless forbidden to commit at or after `deadline` (the grace window delays takeover; it does not extend commit authority). If D cannot prove continuity of its durable monotonic clock anchor, expiry and re-leasing fail closed until the anchor is re-established. SQLite persists D-issued deadline/anchor values and applies D's CAS decision; it MUST NOT derive deadlines from its own clock.

Transitions are guarded by D authority and compare-and-swap over `(intent_id, state, lease_epoch, request_digest)`. A stale holder MUST receive the deterministic fencing failure above and MUST NOT commit. Physical rows, indexes, and recovery markers are projections of D's decision.

## 3. ConflictSet identity and canonical state space

A `ConflictSet` has a stable opaque ID, tenant/scope, canonical member IDs, evidence digest, decision provenance, and monotonic D-issued revision. Membership is a set: duplicate members, unknown members, cross-tenant members, and dangling references are rejected. Every decision binds the exact sorted member set and evidence digest; changing either invalidates the decision proof.

The only normative states are:

| Canonical state | Meaning | Deterministic SQLite encoding | Required `resolution_disposition` / `winning_member_id` |
|---|---|---|---|
| `open` | Evidence is unresolved; no final adjudication is in force. | `Open` | `NULL` / `NULL` |
| `resolved` | D accepted a substantive supported resolution, or the set fell below the two-member quorum after Forget. | `Closed` | `adjudicated_winner` with the selected winner ID, or `non_actionable_below_quorum` with `NULL` winner, respectively |
| `accepted_coexistence` | D accepted coexistence for the exact current membership/evidence. | `Adjudicated` | `NULL` / `NULL` |

Persisted ConflictSet records MUST carry the `resolution_disposition` field. Its only non-NULL values are `adjudicated_winner` and `non_actionable_below_quorum`; it is `NULL` for `open` and `accepted_coexistence`. When fewer than two non-forgotten eligible members remain, D MUST deterministically transition the set to `resolved` with `resolution_disposition = non_actionable_below_quorum` and `winning_member_id = NULL`. This terminal disposition MUST NOT be interpreted as substantive adjudication or as selecting a winner. A substantive `resolved` adjudication instead uses `resolution_disposition = adjudicated_winner` and a non-NULL `winning_member_id`. The three-state enum remains strictly closed to `open`, `resolved`, and `accepted_coexistence`; no fourth state is introduced.

The encoding is a serialization mapping, not a second state machine. Reads decode to the canonical lower-case value; writes accept only the canonical value and encode exactly as shown. Unknown, mixed-case, legacy-only, or ambiguous values fail closed as `INVALID_CONFLICT_STATE`; they MUST NOT be guessed or silently normalized. The former SQLite vocabulary `Open / Adjudicated / Closed` is retired as an independent semantic vocabulary.

## 4. Member Forget transition

When any member is forgotten, D first fences that member and invalidates the ConflictSet's decision evidence. The member's identifying payload and all member-derived evidence are erased from the aggregate. All remaining membership is revalidated against current canonical visibility and tenant scope. If fewer than two non-forgotten eligible members remain, the set MUST deterministically transition to `resolved` with `resolution_disposition = non_actionable_below_quorum` and `winning_member_id = NULL`; it MUST NOT be returned as an active conflict. This is a terminal non-actionable disposition, not a substantive adjudication and not a winning-member selection. A substantive `resolved` decision instead requires `resolution_disposition = adjudicated_winner` and a non-NULL `winning_member_id`. If at least two eligible members remain, any prior `resolved` or `accepted_coexistence` decision is invalidated and the set returns to `open` for fresh adjudication with `resolution_disposition = NULL` and `winning_member_id = NULL`. An already-open set remains `open` with a new revision and evidence digest. No prior adjudication is inherited across a changed member set.

The aggregate MUST not retain forgotten plaintext, identifying metadata, embeddings, snippets, or reversible evidence. An audit record may retain only the minimum non-identifying proof needed to demonstrate the transition, bound to the D fence and protected from ordinary retrieval.

## 5. Forget T1 synchronous propagation

T1 has two durable boundaries: first, D4 records the Forget request's authoritative source-event custody and idempotency evidence, then D1 durably commits the D-issued ForgetFence as the logical linearization point; second, only after that fence commit succeeds, a separate rollbackable local projection transaction applies the remaining T1 effects. Phase 1 physical co-location of D1, D2, and D4 in `brain.sqlite` does not require all T1 effects to share one `SqliteUnitOfWork`: the D4 custody evidence and D1 ForgetFence persistence are committed at the pre-projection durable boundary, and the remaining T1 projections execute in a subsequent rollbackable `SqliteUnitOfWork`; rollback of that later unit of work MUST NOT undo the already committed D1 ForgetFence. The mandatory effect order is:

1. Record/confirm the Forget request's authoritative source-event custody and idempotency evidence in D4; D4 is event/audit evidence only and MUST NOT install, persist, mint, or advance the ForgetFence.
2. Before any rollbackable T1 projection begins, durably commit/read the D-issued ForgetFence at the D1 boundary. After that commit succeeds, apply the fence to reads, tombstone the target payload, erase affected ConflictSet aggregate payload/invalidate its decision as specified in §4, and invalidate in D1 every canonical `TypedSupersedes` edge whose source or target is the Forget target while preserving unrelated edges; do not transition the Memory lifecycle state to `Forgotten` in T1 (D1).
3. Purge target FTS5 content and reindex affected terms (D2).
4. Invalidate co-located vector-index rows (`invalidate_vector_index`) when co-located in the participating SQLite database (D3); when D3 is a detached vector shard (per `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md`), do NOT attempt a cross-file pseudo-atomic UOW or treat absence of a co-located `vector_documents` table as proof of D3 deletion—instead, durably persist the fence-bound detached-D3 purge debt (outbox) in the subsequent rollbackable projection transaction, referencing the D1 ForgetFence already durably committed before that transaction began. D2 FTS5 purge MUST precede this D3 invalidation/debt handoff.
5. Enqueue or refresh the durable T2 cleanup and detached-D3 physical-purge debt bound to the same fence generation (D5).

The first execution and every idempotent re-entry MUST preserve the global logical order `D4 → D1 → D2 → D3 → D5`: D4 source-event custody/idempotency evidence; durable D1 ForgetFence commit followed by D1 suppression, payload/aggregate erasure, and canonical `TypedSupersedes` invalidation; D2 FTS5 purge; D3 vector-index invalidation or detached-D3 purge-debt handoff; then D5 carrier/cleanup effects. D2 FTS5 purge MUST precede every D3 vector invalidation or detached-D3 purge-debt handoff. Re-entry MUST NOT mint a new fence or advance D authority, but MUST repair missing effects in the same order. If any mandatory Phase 2 projection effect fails, abort only the rollbackable projection transaction; the previously committed D1 fence MUST remain durable and effective, and every read/admission path MUST continue to enforce it fail-closed. Such a failure MUST NOT report T1 complete. For Phase 2+ deployments where D1 and D4 commit independently, retain the same stable operation identity and request digest, use the prescribed fencing-epoch recovery, retry the failed store without rolling back the store that already committed, and keep the operation incomplete and all affected visibility fail-closed until D1 and D4 hold matching durable outcomes. No D5 external visibility or cleanup completion may be inferred from a one-sided commit.

T1 establishes immediate logical invisibility through the D-issued fence, payload tombstones, aggregate erasure, and canonical relation invalidation; it does not set the Memory lifecycle state to `Forgotten`. Only after I supplies the applicable governance completion criterion may the distinct I-authorized canonical lifecycle transition to `Forgotten` occur, as specified in `memory-lifecycle-manager.md` §7. T2 performs bounded physical reclaim (WAL checkpoint, truncation, VACUUM or backend-equivalent) and drives detached-D3 physical deletion to explicit shard confirmation, recording verifiable completion. T2 and detached-D3 physical purge may be asynchronous; no ordinary read, search, export, context build, or derived publication may expose suppressed content while they are pending. Physical reclaim success MUST NOT be used as a substitute for the T1 fence, and absence of a co-located vector table MUST NOT be reported as detached-D3 purge completion.

## 6. TypedSupersedes and retrieval rules

`TypedSupersedes` is a typed directed relation with explicit source, target, relation kind, scope, and provenance. Both endpoints must be visible canonical identities at admission. Forget of either endpoint invalidates the edge and any derived traversal/index projection. A dangling edge is never interpreted as evidence that the target remains valid. Retrieval MUST filter by the current D fence and lifecycle projection before returning nodes or traversing relations; cached relation results are invalidated by the fence generation.

## 8. Failure semantics and negative test vectors

All failures are fail-closed and deterministic. At minimum, implementations MUST test:

| Vector | Injected condition | Required result |
|---|---|---|
| F-01 | Existing D fence, stale vector row remains (co-located or detached D3) | Co-located: re-entry deletes the stale row in the rollbackable projection transaction before T1 reports success. Detached D3: re-entry verifies/refreshes the already committed D fence and durable detached-D3 purge debt without treating table absence as D3 purge proof; D3 retrieval stays fail-closed fenced until confirmed physical deletion. |
| F-02 | ConflictSet contains forgotten member | Aggregate payload erased; decision invalidated; remaining set re-evaluated. |
| F-03 | Canonical `TypedSupersedes` edge has a source or target matching the Forget target | D1 invalidates the canonical edge in the rollbackable projection transaction; derived traversal/index projections remain fail-closed; unrelated canonical edges are retained. |
| F-04 | Legacy `Adjudicated`/`Closed` cannot be mapped unambiguously | Reject with `INVALID_CONFLICT_STATE`; no guessed conversion. |
| F-05 | Lease holder commits with stale `lease_epoch` | Reject with `LEASE_FENCED`; cursor and canonical data unchanged. |
| F-06 | D1 fence commit succeeds but payload/aggregate suppression or purge fails in the subsequent projection transaction | Abort only the rollbackable projection transaction; the previously committed D1 fence remains durable and effective, visibility remains fenced, and lifecycle state is not advanced to `Forgotten`; retry repairs the failed projection effects without removing or weakening the fence. |
| F-07 | Duplicate T1 request after complete T1, before I supplies the governance completion criterion | Same fence returned; no authority increment; all T1 effects remain idempotent; Memory lifecycle state is not prematurely advanced to `Forgotten`. |
| F-08 | Cross-tenant member or relation injected | Reject before mutation; no cross-scope data disclosed. |

## 9. Seven-question engineering gate (Q1-Q7)

| Gate | Required answer / evidence |
|---|---|
| Q1 Authority | D alone owns cursor, fence, ConflictSet decisions, and logical Intent/Lease; I owns authorization, PermissionEpoch, global policy, and Global Forget Completion. |
| Q2 State space | One canonical ConflictSet enum and one Intent/Lease state machine; storage encodings are projections. |
| Q3 Atomic boundary | D4 records source-event custody/idempotency evidence only and MUST NOT install, persist, mint, or advance the ForgetFence. D1 durably commits the D-issued ForgetFence before any rollbackable projection begins. The subsequent projection transaction is failure-atomic for exactly the projection effects it contains (D1 suppression/payload/aggregate/canonical TypedSupersedes updates, D2, co-located vector rows, and durable detached-D3 purge debt); its rollback MUST NOT remove or weaken the already committed D1 fence. Detached-D3 physical purge remains asynchronous behind that committed fail-closed fence and durable purge debt; never use cross-file pseudo-atomicity. |
| Q4 Failure closure | Unknown state, stale lease, or incomplete propagation never opens visibility. |
| Q5 Idempotency | First execution and re-entry execute the identical mandatory effect set without a new fence on re-entry. |
| Q6 Proof | Transition table, read-back evidence, crash matrix, and F-01…F-08 negative tests. |
| Q7 Complexity | No second authority, no second state machine, no parallel legacy enum, and no duplicated relation cleanup path. |

## 10. Deferred implementation and acceptance

This document defines target behavior, not deployed behavior. Acceptance requires a separately reviewed implementation that adds all T1 projection effects to both paths, proves the ordered D4 custody and D1 fence durability boundaries before the rollbackable projection transaction, demonstrates that projection rollback is failure-atomic only for the effects in that transaction and cannot remove or weaken the committed fence, tests crash recovery and detached-D3 purge-debt handling, tests old schema conversion without ambiguous guessing, and demonstrates that all retrieval surfaces honor D fences. No Rust source or runtime gate is changed by this document-only delivery.
