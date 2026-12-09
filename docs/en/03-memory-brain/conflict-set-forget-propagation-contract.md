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
- Source revision: ab4d8a74ac6779d4b6d6b07b97944003023a7752
- Scope: logical authority, ConflictSet semantics, Intent/Lease, and Forget T1 propagation; no implementation conformance is claimed.
- Issues: #3248 and the logical-authority side of #3118.

## 1. Purpose and authority boundary

This contract closes the logical gaps tracked by #3248 and #3118. Owner D is the sole logical authority for `CanonicalCommitCursor`, `ForgetFence`, `ConflictSet` state and transitions, and logical `Intent/Lease`. Owner I remains the authority for authorization and `PermissionEpoch`; it does not issue or own a Forget fence, canonical commit cursor, ConflictSet decision, or logical lease outcome. Storage adapters persist and enforce D-issued values but MUST NOT mint, reinterpret, lower, or independently advance them. A storage receipt proves local durability only.

This is an explicit normative correction to the conflicting Owner-I attribution in `03-memory-brain/canonical-memory-store.md` §17 (reported at line 55 in the reviewed revision). It also establishes this document as the intended target for the broken relative reference reported at `03-memory-brain/memory-lifecycle-manager.md` line 216. Those existing files are intentionally not edited by this change. This contract does not silently rewrite their contents; downstream reconciliation is a separate change.

`CanonicalCommitCursor` is D-issued, strictly monotonic in its declared stream/partition scope, and identifies committed canonical order. A timestamp, SQLite rowid, local sequence, lease epoch, or storage receipt MUST NOT substitute for it. `ForgetFence` is D-issued and monotonically scoped to its exact target/scope key. Unrelated scopes are not comparable.

## 2. Logical Intent/Lease state machine

Owner D defines and decides the complete logical state machine. Owner E MUST only adapt D-authorized transitions to SQLite compare-and-swap (CAS); it MUST NOT copy, fork, or independently decide a second logical state machine. `lease_epoch` is scoped to one immutable `intent_id`, starts at 0 before the first lease, and increases by exactly one for every successful lease acquisition.

| From | To | Sole authority and guard |
|---|---|---|
| `PENDING` | `LEASED(epoch)` | D grants the first eligible lease; persist epoch 1 and a D-issued logical lease deadline. |
| `PENDING` | `ABORTED` | D explicitly aborts an orphaned intent during recovery or by an authorized cancellation. |
| `PENDING` | `EXPIRED` | D recovery expires an orphan only after its persisted pending-claim deadline plus the grace window. |
| `LEASED(epoch)` | `COMMITTED` | D accepts the commit by atomic CAS matching `intent_id`, state, exact `lease_epoch`, and `request_digest`, with D logical time strictly before the lease deadline. |
| `LEASED(epoch)` | `ABORTED` | D explicitly aborts the current attempt; the holder cannot self-assert this transition. |
| `LEASED(epoch)` | `EXPIRED` | D recovery marks the attempt expired only after its deadline plus the grace window. |
| `EXPIRED` | `LEASED(epoch+1)` | D grants a new lease only after the prior deadline plus grace; the new epoch MUST be strictly greater than the expired epoch. |
| `EXPIRED` | `ABORTED` | D explicitly terminates the expired intent; no lease can be reacquired afterward. |
| `COMMITTED` or `ABORTED` | — | Terminal states; no outgoing transition is legal. |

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

T1 is the logical linearization and immediate visibility boundary. In one failure-atomic transaction for the participating local database, the mandatory effect set is:

1. Install/read the D-issued `ForgetFence` for the exact target (D4).
2. Project `Forgotten` lifecycle state, tombstone the target payload, and erase affected ConflictSet aggregate payload/invalidate its decision as specified in §4 (D1).
3. Purge target FTS5 content and reindex affected terms (D2).
4. Invalidate co-located vector-index rows (`invalidate_vector_index`) when co-located in the participating SQLite database (D3); when D3 is a detached vector shard (per `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md`), do NOT attempt a cross-file pseudo-atomic UOW or treat absence of a co-located `vector_documents` table as proof of D3 deletion—instead, durably persist the D-issued `ForgetFence` and a fence-bound detached-D3 purge debt (outbox) inside the same `brain.sqlite` transaction. D2 FTS5 purge MUST precede this D3 invalidation/debt handoff.
5. Invalidate every `TypedSupersedes` edge whose source or target is forgotten; preserve unrelated edges (D5).
6. Enqueue or refresh the durable T2 cleanup and detached-D3 physical-purge debt bound to the same fence generation (D5).

The first execution and every idempotent re-entry MUST execute the same effect set in the global logical order `D4 → D1 → D2 → D3 → D5`: fence, local lifecycle/payload projections, FTS5 purge, vector-index invalidation or detached-D3 purge-debt handoff, then remaining relation/cleanup effects. In particular, D2 FTS5 purge MUST precede every D3 vector invalidation or detached-D3 purge-debt handoff on both first execution and re-entry. Re-entry MUST NOT mint a new fence or advance D authority, but it MUST repair any missing projection, FTS5 purge, index invalidation, aggregate erasure, edge invalidation, and cleanup debt in that same order. A pre-existing fence is not proof that these effects completed. Any failed mandatory effect aborts the local transaction and leaves the global read/admission fence effective; it MUST NOT report T1 complete.

T1 establishes logical invisibility (including fail-closed D-fence filtering on detached D3) and durable cleanup debt within the single-file `brain.sqlite` boundary. T2 performs bounded physical reclaim (WAL checkpoint, truncation, VACUUM or backend-equivalent) and drives detached-D3 physical deletion to explicit shard confirmation, recording verifiable completion. T2 and detached-D3 physical purge may be asynchronous; no ordinary read, search, export, context build, or derived publication may expose forgotten content while they are pending. Physical reclaim success MUST NOT be used as a substitute for the T1 fence, and absence of a co-located vector table MUST NOT be reported as detached-D3 purge completion.

## 6. TypedSupersedes and retrieval rules

`TypedSupersedes` is a typed directed relation with explicit source, target, relation kind, scope, and provenance. Both endpoints must be visible canonical identities at admission. Forget of either endpoint invalidates the edge and any derived traversal/index projection. A dangling edge is never interpreted as evidence that the target remains valid. Retrieval MUST filter by the current D fence and lifecycle projection before returning nodes or traversing relations; cached relation results are invalidated by the fence generation.

## 7. Read-only implementation evidence and known drift

The following is a read-only snapshot of the reviewed baseline, not a claim that this PR changes Rust code:

| Evidence | Observed implementation | Contract gap |
|---|---|---|
| `crates/memory-storage-sqlite/src/conflict_store.rs:102-114` | Creates `conflict_sets` and `typed_supersedes`. | Persistence exists; Forget propagation is not established by table creation. |
| `.../conflict_store.rs:130-136` | Maps `Open / Adjudicated / Closed`. | Competes with canonical `open / resolved / accepted_coexistence`. |
| `.../conflict_store.rs:230-271` | Persists ConflictSet data. | Aggregate payload erasure must join T1. |
| `.../conflict_store.rs:477+` | Persists TypedSupersedes relations. | Endpoint Forget invalidation must join T1. |
| `crates/memory-storage-sqlite/src/forget.rs:236+` | Implements `forget_t1_in_tx`. | Shared effect set must cover first execution and re-entry. |
| `.../forget.rs:273-284` | Existing-fence branch projects lifecycle, purges artifacts, enqueues cleanup, then returns. | It skips `invalidate_vector_index`. |
| `.../forget.rs:305` | First-fence path calls `invalidate_vector_index`. | Asymmetric behavior is the concrete re-entry defect. |
| `.../forget.rs:706+` | `purge_artifacts_in_tx` invokes FTS5 erase/reindex and payload tombstone. | ConflictSet and TypedSupersedes effects are not included in this helper. |

The implementation paths above are evidence pointers only. This architecture-only change modifies no `crates/**`; code changes, migration strategy, fault injection, and compatibility tests belong to a separately authorized implementation track.

## 8. Failure semantics and negative test vectors

All failures are fail-closed and deterministic. At minimum, implementations MUST test:

| Vector | Injected condition | Required result |
|---|---|---|
| F-01 | Existing D fence, stale vector row remains (co-located or detached D3) | Co-located: re-entry deletes the stale row in the T1 transaction before T1 reports success. Detached D3: re-entry verifies/refreshes the durable D fence and detached-D3 purge debt without treating table absence as D3 purge proof; D3 retrieval stays fail-closed fenced until confirmed physical deletion. |
| F-02 | ConflictSet contains forgotten member | Aggregate payload erased; decision invalidated; remaining set re-evaluated. |
| F-03 | TypedSupersedes edge points to forgotten endpoint | Edge and derived traversal invalidated; unrelated edges retained. |
| F-04 | Legacy `Adjudicated`/`Closed` cannot be mapped unambiguously | Reject with `INVALID_CONFLICT_STATE`; no guessed conversion. |
| F-05 | Lease holder commits with stale `lease_epoch` | Reject with `LEASE_FENCED`; cursor and canonical data unchanged. |
| F-06 | Fence write succeeds but projection/purge fails | Transaction aborts; visibility remains fenced; retry repairs all effects. |
| F-07 | Duplicate T1 request after complete T1 | Same fence returned; no authority increment; all effects remain idempotent. |
| F-08 | Cross-tenant member or relation injected | Reject before mutation; no cross-scope data disclosed. |

## 9. Seven-question engineering gate (Q1-Q7)

| Gate | Required answer / evidence |
|---|---|
| Q1 Authority | D alone owns cursor, fence, ConflictSet decisions, and logical Intent/Lease; I owns permission epoch only. |
| Q2 State space | One canonical ConflictSet enum and one Intent/Lease state machine; storage encodings are projections. |
| Q3 Atomic boundary | T1 local effects (D1/D2/D4 + co-located vector rows + durable detached-D3 purge debt) are transactionally failure-atomic within single-file `brain.sqlite`; detached D3 physical purge is asynchronous behind the fail-closed D fence, never cross-file pseudo-atomic. |
| Q4 Failure closure | Unknown state, stale lease, or incomplete propagation never opens visibility. |
| Q5 Idempotency | First execution and re-entry execute the identical mandatory effect set without a new fence on re-entry. |
| Q6 Proof | Transition table, read-back evidence, crash matrix, and F-01…F-08 negative tests. |
| Q7 Complexity | No second authority, no second state machine, no parallel legacy enum, and no duplicated relation cleanup path. |

## 10. Deferred implementation and acceptance

This document defines target behavior, not deployed behavior. Acceptance requires a separately reviewed implementation that adds all T1 effects to both paths, proves transaction rollback and crash recovery, tests old schema conversion without ambiguous guessing, and demonstrates that all retrieval surfaces honor D fences. No Rust source or runtime gate is changed by this document-only delivery.
