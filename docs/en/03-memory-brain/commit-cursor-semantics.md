---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-brain
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "ca34fe4409b6e9f5a22852a0cb52a719d53e9dec17591275d34a9a2bd03efc0f"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-150/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-26"
      last_verification_note: "Metadata and three-way counterpart links added; mirror body is unchanged. Structural correspondence reviewed; this is not a certified line-by-line translation review."
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_scope: "D canonical commit cursor, aggregate revision and lifecycle cursor semantics"
    canonical_scope_id: "memory-brain/commit-cursor-semantics"
    canonical_scope_keywords:
      - "memory-brain"
      - "canonical-commit-cursor"
      - "aggregate-revision"
      - "index-watermark"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "03-memory-brain/commit-cursor-semantics.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/commit-cursor-semantics.md"
---
# Canonical Commit and Cursor Semantics

- Document ID: D-CURSOR-001
- Version: 1.0
- Source branch: session-d-memory-brain-2026-11-16
- Source revision: Current source: ../../../03-memory-brain/commit-cursor-semantics.md; source revision b9d04b21050c07f2d65b8e609103c7aa8de40242.
- Source branch head audited: 6b654d5cffaeb71b01f2b0750daa0abc14eb64b3
- Source: [03-memory-brain/commit-cursor-semantics.md](../../../03-memory-brain/commit-cursor-semantics.md) (canonical root source).
- Chinese counterpart: [Canonical Commit 与 Cursor 语义](../../zh-CN/03-memory-brain/commit-cursor-semantics.md)
- Owner: Session D — Memory Brain Principal Architect (canonical cursor authority only)
- Status: D canonical semantics DECIDED; storage-engine implementation and E/F/G consumer conformance OPEN
- Related: D-REV-P1-002, INT-P1-06, INT-P0-03

## 1. Decision

D issues CanonicalCommitCursor independently within each tenant/shard partition. Its identity includes authority, epoch/incarnation, tenant_id, shard_id and sequence; cursors from different partitions, authorities or epochs are incomparable. MemoryVersion is a content version, not a commit position.

## 2. Typed cursor registry

| Type | Shape (domain-level, not wire schema) | Owner | What it orders / proves | What it does not prove |
|---|---|---|---|---|
| CanonicalCommitCursor | (authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence) | D | Successful canonical transactions ordered only within the exact tenant/shard partition under the same authority and epoch | Cross-partition/authority/epoch order, Index application, Context state, Forget suppression or physical deletion |
| AggregateRevision | (aggregate_type, aggregate_id, revision_sequence) | D | Immutable revisions of one aggregate | Global order across aggregates |
| LifecycleEventCursor | (memory_id, lifecycle_event_sequence, event_id) | D | Append-only lifecycle events for one Memory | Aggregate revision or cross-aggregate order without its commit cursor |
| IndexWatermark (`PersistedIndexWatermark` / `DerivedIndexWatermark`) | (index_id, partition_id, applied_through: CanonicalCommitCursor, coverage_version, schema_version) | L1 `memory-storage` (`PersistedIndexWatermark`, alias `IndexWatermark`) / F `memory-runtime` (`DerivedIndexWatermark`) | Contiguous canonical commit prefix accounted for by one index partition | That every target is deleted/suppressed, that Forget is complete, or that historical records fail on `PermissionEpoch` increment |
| ForgetFenceCursor | (forget_operation_id, fence_generation, target_set_digest) | D | Monotonic suppression fence for exact target set/lineage | A commit position, index progress, G ContextVersion or I policy epoch |
| ContextVersion | G-owned immutable version ref/sequence | G | Desired managed Context state | Canonical Memory revision or Adapter application |
| DeliveryId / AdapterEpoch / InferenceRequestId | H/C-owned identifiers | H/C | Delivery and final inference-boundary correlation | Canonical commit order |

Fields shown are semantic components for agreement, not final serialized schemas. B/H/I must align common typed reference and identity definitions; H alone defines wire encoding.

## 3. Commit and transaction visibility

A canonical transaction validates scope/domain invariants and expected aggregate heads, then commits all canonical writes, new aggregate revisions, aggregate-head updates, LifecycleEvent appends (if any), CanonicalCommit record and outbox intent atomically or through a proven recoverable equivalent. The successful transaction receives the next commit sequence only within the exact `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` partition; no sequence order is defined across any differing identity component. Cursor assignment and durable commit are one atomic visibility boundary. Rejected, aborted or rolled-back transactions receive no committed cursor.

A read at cursor N is scoped to the exact authority, epoch and tenant/shard partition and sees all canonical effects in that partition through N, never a partial multi-object transaction. No scalar N defines a cut across other partitions. A MemoryVersion has its own per-Memory revision sequence and stores the transaction cursor; an EntityVersion and RelationRevision do likewise.

## 4. Gaps, replay, resume and outbox

Within each exact `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` partition, the committed sequence is contiguous; no authority-wide or cross-partition continuity is defined. A gap observed by a consumer means it has not accounted for every committed transaction, not that the canonical authority skipped an aborted transaction. Consumers persist the last contiguous applied cursor and resume exclusively after it. Delivery is at-least-once; stable event/operation IDs make replay idempotent. An out-of-order event can be staged, but the contiguous watermark cannot advance over it.

Outbox intent is committed with canonical data. Publication can be delayed, duplicated or retried; publication order is not allowed to redefine canonical order. A consumer's private transport offset is not a CanonicalCommitCursor. If an event is missing, the consumer requests replay/reconciliation; if canonical history retention prevents replay, it loads a consistent snapshot tagged with its base cursor and continues after that cursor. No consumer may silently reset to latest while claiming continuity.

## 5. LifecycleEvent semantics

LifecycleEvent is append-only and authoritative for lifecycle transitions. Its sequence is contiguous per Memory ID, not global. It records its enclosing CanonicalCommitCursor. Multiple lifecycle events for one Memory are ordered by LifecycleEventCursor; events across Memories are ordered by CanonicalCommitCursor only when they belong to the same tenant/shard partition; events across partitions are incomparable. A LifecycleProjection is rebuildable and records the last LifecycleEventCursor folded; that field is not an index watermark.

## 6. IndexWatermark semantics

Per V3 `BR-02b` / `RT-07`, persisted prototype watermarks (`PersistedIndexWatermark`, compatibility alias `IndexWatermark`) are owned by L1 `memory-storage` (including SQLite FTS5 and Vector projections via `VectorWatermark::to_persisted_watermark()`), while Owner F (`memory-runtime`) owns the verified consumption-state `DerivedIndexWatermark` produced through the single auditable conversion boundary. It is scoped to a named index/channel partition and records the highest contiguous CanonicalCommitCursor for which all relevant changes have been accounted for, including explicit no-op/irrelevant coverage. If a relevant commit is delayed, failed or schema-incompatible, the watermark stops before it. Rebuild starts from a consistent snapshot cursor and replays subsequent canonical commits. The index must not emit a candidate from a segment until canonical eligibility and current ForgetFence are rechecked.

A watermark is a freshness/completeness signal only. It is not a proof that a target is absent, that a cache was cleared, that Context was reconciled, or that physical erasure occurred.

## 7. ForgetFence semantics

ForgetFenceCursor is a monotonic generation scoped to a ForgetOperation and its target-set digest. It is checked at admission and immediately before canonical visibility or downstream exposure. It is not derived from CanonicalCommitCursor, although fence installation itself has a commit cursor for audit/replay. A fence generation cannot be used as a LifecycleEvent sequence, aggregate revision or IndexWatermark.

## 8. Contract owner matrix

| Concern | D | E | F | G | H | I |
|---|---|---|---|---|---|---|
| CanonicalCommitCursor | Authority | Consumes D result | Consumes | Consumes | Transports opaque ref | Policy may audit |
| AggregateRevision | Authority | References | Reads exact revisions | Pins exact MemoryVersion | Transports opaque ref | Policy may audit |
| LifecycleEventCursor | Authority | Consumes signal | Consumes freshness/invalidation | Consumes reconciliation trigger | Transports opaque ref | Governance may audit |
| IndexWatermark | No ownership | Supplies source/outbox progress separately | Authority | Consumes | No ownership | No ownership |
| ForgetFenceCursor | Canonical authority | Enforces producer gates | Enforces retrieval/index/cache gates | Enforces Context/delivery gates | Enforces Adapter reconnect gates | Sets global policy/permission epochs separately |
| ContextVersion | No ownership | No ownership | No ownership | Authority | Transports | No ownership |

## 9. Failure and acceptance tests

- Atomic multi-aggregate commit is visible wholly or not at all.
- CAS/validation failure consumes neither commit cursor nor aggregate revision.
- Per-Memory LifecycleEventCursor is contiguous and replays deterministically.
- A consumer gap blocks watermark advancement; duplicate replay is idempotent.
- Snapshot bootstrap + exclusive replay reproduces the same canonical state.
- Two aggregates in one transaction share commit cursor but have independent revisions.
- IndexWatermark (`PersistedIndexWatermark` / `DerivedIndexWatermark`) is partition-scoped and cannot be passed as `ForgetFenceCursor` or `PermissionEpoch`; historical indexed documents and candidates MUST NOT be silently invalidated by static `permission_epoch ==` equality filtering and MUST instead rely on live Owner I authorization, `ScopeRef` intersection, and D `ForgetFence` gates.
- Fence installation has a commit cursor for audit, but its generation is not computed from that cursor.

**Acceptance status:** domain semantics decided; storage/recovery implementation and E/F/G cursor conformance remain OPEN. No SLO or implementation result is asserted.

## 10. Cross-partition snapshot contract

This section is a downstream implementation contract that references and carries forward the sole normative authority for the commit-cursor model and cross-partition snapshot protocol: §15 of `01-system-architecture/system-boundaries.md`. It does not establish a separate or competing normative authority. CanonicalCommitCursor is the tuple `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)`.  Sequence is strictly increasing only within that exact authority, epoch and tenant/shard partition. Cursors from different partitions, authorities or epochs are incomparable and MUST NOT be compared, sorted into a synthetic total order, or coerced to a scalar. Cross-partition comparison MUST return CROSS_PARTITION_CURSOR_NOT_COMPARABLE.

MemoryVersion identifies an immutable content snapshot and its parent/content lineage for one Memory. It is not a commit position, is not globally or cross-Memory comparable, and MUST NOT be substituted for or numerically compared with CanonicalCommitCursor. A committed MemoryVersion records the exact partition-scoped cursor that made it visible.

Six mandatory contracts:
1. **Partition-local total order:** D assigns a strictly increasing cursor only to durably committed transactions within one tenant/shard. Identity includes authority, epoch/incarnation, partition and sequence. Aborted transactions receive no committed cursor; observed gaps require replay/reconciliation and MUST NOT be silently skipped.
2. **Cross-partition rejection:** Cursors from different tenant/shard partitions are incomparable regardless of numeric values. APIs, consumers and diagnostics MUST explicitly reject comparison.
3. **Snapshot identity and cut proof:** A multi-partition snapshot MUST carry one immutable snapshot_id, the complete participant partition/cursor set, and a verifiable common-cut proof from the snapshot authority. Independently sampled cursors are not a snapshot. Missing, mismatched, stale or unverifiable proof invalidates it.
4. **Atomic commit envelope:** A cross-partition atomic transaction MUST carry one globally unique immutable commit_identity binding every participating partition to its exact target cursor. Visibility is all-or-none. This identity is not a global ordering cursor.
5. **Fail-closed recovery:** Snapshot assembly and recovery MUST reject any missing participant cursor, partition identity or cut-proof component. No participant may be skipped and no partial view may be returned as a complete snapshot.
6. **Idempotent replay and three-way outcome:** Replay MUST key on the original commit_identity and return the original per-partition cursor set without duplicate writes. Recovery MUST distinguish Committed, Aborted/Failed and Unknown; Unknown remains unresolved and MUST NOT be guessed as success or failure.

### 10.1 Snapshot assembly budget

max_snapshot_assembly_wait is a required explicit configuration in milliseconds and MUST parse as a finite positive number. Missing, zero, negative, non-finite or unparseable values MUST be rejected before assembly starts. The budget starts when the request is accepted. If all participants and the common-cut proof are not available before expiry, assembly MUST immediately fail closed with a timeout diagnostic and return no partial snapshot. No infinite default, silent downgrade or unbounded wait is permitted.

### 10.2 Phase 1 acceptance vectors

| ID | Required scenario | Pass condition |
|---|---|---|
| A3-1 | Concurrent commits in one tenant/shard, including abort | Complete cursor identity and strict partition-local order; aborted work gets no cursor; gaps trigger reconciliation. |
| A3-2 | Compare cursors from two partitions | Explicit incomparable error; no numeric/global ordering. |
| A3-3 | F/G request multi-partition snapshot | One snapshot identity, complete cursor set and verifiable common-cut proof. |
| A3-4 | Cross-partition atomic commit | One immutable commit identity binds every participant cursor; all-or-none visibility. |
| A3-5 | Recovery with missing participant cursor | Fail-closed rejection and missing-participant diagnosis; no partial view. |
| A3-6 | F and G consume same snapshot handle | Identical commit-visibility cut. |
| A3-7 | Replay same committed identity | Original cursor set returned; no duplicate write or new cursor. |
| A3-8 | Timeout/crash outcome lookup | Committed, Aborted/Failed and Unknown remain distinct; Unknown is not guessed. |
| A3-9 | Assembly timeout and invalid config | Explicit finite positive budget required; timeout/invalid config rejects immediately with no incomplete snapshot. |

**Non-goals:** No Raft/Paxos algorithm design; no Phase 1 multi-policy-domain cross-tenant atomic transaction; no ForgetFence/Bug-07 changes; no Prepare-Hidden/Bug-08 changes.
