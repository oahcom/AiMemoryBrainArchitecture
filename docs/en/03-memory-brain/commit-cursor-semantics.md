---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-brain
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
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
- Source revision: 1a71be62e5f939377ae2957065f04d31176ed101
- Source branch head audited: 6b654d5cffaeb71b01f2b0750daa0abc14eb64b3
- Source: [Normative source specification](../../../03-memory-brain/commit-cursor-semantics.md)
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
| IndexWatermark | (index_id, partition_id, applied_through: CanonicalCommitCursor, coverage_version, schema_version) *(Draft / Candidate `SR17-02`, `#3411`, `Unverified` / `SPECIFIED / NOT RUN`: see [`canonical-delta-api-and-snapshot-replay-contract.md`](./canonical-delta-api-and-snapshot-replay-contract.md) for the extended 6-tuple shape adding `watermark_health` with unified 5-state FSM `HEALTHY \| LAGGING \| GAP_HEALING \| STALLED_GAP \| REBUILDING` shared with `SR18-02`)* | F | Contiguous canonical commit prefix accounted for by one index partition | That every target is deleted/suppressed or that Forget is complete |
| ForgetFenceCursor | (fence_scope_key, forget_operation_id, fence_generation, target_set_digest) | D | Monotonic suppression fence for exact target set/lineage | A commit position, index progress, G ContextVersion or I policy epoch |
| ContextVersion | G-owned immutable version ref/sequence | G | Desired managed Context state | Canonical Memory revision or Adapter application |
| DeliveryId / AdapterEpoch / InferenceRequestId | H/C-owned identifiers | H/C | Delivery and final inference-boundary correlation | Canonical commit order |

Fields shown are semantic components for agreement, not final serialized schemas. B/H/I must align common typed reference and identity definitions; H alone defines wire encoding.

## 3. Commit and transaction visibility

A canonical transaction validates scope/domain invariants and expected aggregate heads, then commits all canonical writes, new aggregate revisions, aggregate-head updates, LifecycleEvent appends (if any), CanonicalCommit record and outbox intent atomically or through a proven recoverable equivalent. The successful transaction receives the next commit sequence only within the exact `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` partition; no sequence order is defined across any differing identity component. Cursor assignment and durable commit are one atomic visibility boundary. Rejected, aborted or rolled-back transactions receive no committed cursor.

A read at cursor N is scoped to the exact authority, epoch and tenant/shard partition and sees all canonical effects in that partition through N, never a partial multi-object transaction. No scalar N defines a cut across other partitions. A MemoryVersion has its own per-Memory revision sequence and stores the transaction cursor; an EntityVersion and RelationRevision do likewise.

### 3.1 Isolation boundary, structured concurrency/lease errors, and HLC partition limits

1. **Serializable Snapshot Isolation (SSI) conflict boundary (`I-01`, `I-16`, `I-17`):** Plain Snapshot Isolation permits cross-key Write Skew anomalies. Any canonical transaction that performs causal multi-key reads and writes within a partition MUST enforce SSI conflict detection (via SIRead/rw-antidependency tracking or equivalent serializable CAS validation on expected aggregate heads) before committing. Conflicting transactions MUST abort without consuming a `CanonicalCommitCursor` or `AggregateRevision`.
2. **Read snapshot TTL bound (`max_read_snapshot_ttl`):** To prevent long-lived read transactions from pinning transaction-log checkpoints and causing unbounded commit-log growth (aligned with SR15-06 log-retention bounds and `03-memory-brain/canonical-read-snapshot-and-bounded-suppression-traversal-contract.md` §1), every read transaction and assembled read snapshot enforces a **No-Renewal Policy** with default lease `default_read_snapshot_lease_ms = 5000 [TO_VALIDATE]` and authoritative hard ceiling `max_read_snapshot_ttl = 30s` (`30000 ms`, never exceeded). When a read transaction or snapshot exceeds its lease or the `30s` hard ceiling, the authority MUST immediately invalidate the snapshot and reject further reads with canonical class `SNAPSHOT_EXPIRED` (specific sub-code `ERR_SNAP_EXPIRED_REACQUIRE`). Silent fallback to latest state (`READ COMMITTED`), implicit cursor refresh, or unbounded log pinning is forbidden.
3. **Structured concurrency and lease error enumeration:**

| Error code | Trigger condition | Retry / recovery contract |
|---|---|---|
| `SERIALIZATION_CONFLICT` | Lost CAS, expected aggregate-head mismatch, or SSI rw-antidependency conflict on a canonical write. | Caller MAY retry only under the original idempotency key (`commit_identity` / operation ID) after re-reading fresh state; MUST NOT consume a cursor or aggregate revision. |
| `SNAPSHOT_EXPIRED` | Read transaction or snapshot exceeded its lease / `max_read_snapshot_ttl` (`30s`), its history retention window expired (sub-code `ERR_SNAP_EXPIRED_REACQUIRE`), or its cut was invalidated by `ForgetFenceCursor` advancement (sub-code `ERR_SNAP_FENCE_ADVANCE_ABORT`). | Caller MUST obtain a fresh cursor/snapshot handle and retry; silent downgrade to latest or log pinning is forbidden. |
| `EPOCH_FENCED` | Authority `epoch_or_incarnation`, writer lease, or governing `PermissionEpoch` advanced past the caller's stale epoch (read-snapshot sub-code `ERR_SNAP_PERM_EPOCH_REVOKED`). | Permanently rejected for the fenced lease/epoch; automatic blind retry under the stale epoch is **strictly forbidden** (caller must re-acquire current authority/policy epoch). |

4. **Hybrid Logical Clock (HLC) partition boundaries:** Where HLC timestamps `(physical_ms, logical_counter)` are attached as auxiliary causal/observability metadata, each partition MUST enforce local HLC monotonicity and reject updates whose physical clock skew exceeds the configured `max_clock_skew` bound. HLC values are NEVER a substitute for `CanonicalCommitCursor`, MUST NOT be truncated to a bare physical scalar for cross-partition ordering, and MUST NOT be used to synthesize a global total order across unaligned partitions.

## 4. Gaps, replay, resume and outbox

Within each exact `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` partition, the committed sequence is contiguous; no authority-wide or cross-partition continuity is defined. A gap observed by a consumer means it has not accounted for every committed transaction, not that the canonical authority skipped an aborted transaction. Consumers persist the last contiguous applied cursor and resume exclusively after it. Delivery is at-least-once; stable event/operation IDs make replay idempotent. An out-of-order event can be staged, but the contiguous watermark cannot advance over it.

Outbox intent is committed with canonical data. Publication can be delayed, duplicated or retried; publication order is not allowed to redefine canonical order. A consumer's private transport offset is not a CanonicalCommitCursor. If an event is missing, the consumer requests replay/reconciliation; if canonical history retention prevents replay, it loads a consistent snapshot tagged with its base cursor and continues after that cursor. No consumer may silently reset to latest while claiming continuity. For the Draft / Candidate (`Unverified`, `SPECIFIED / NOT RUN`, pending Owner D/F/E acceptance) specification of `CanonicalDeltaRead`, the 4-phase `SnapshotBootstrapHandshake` (`reset to latest` forbidden), and typed fail-closed errors (`HISTORY_COMPACTED`, `GAP_DETECTED`, `EPOCH_MISMATCH`, `CURSOR_DIGEST_MISMATCH`, `PARTITION_MISMATCH`, `FUTURE_CURSOR`), see [`canonical-delta-api-and-snapshot-replay-contract.md`](./canonical-delta-api-and-snapshot-replay-contract.md) (`SR17-02`, `#3411`).

### 4.1 Cold compaction watermark, cursor monotonicity, and tombstone decoupling

1. **Cold compaction watermark and no-cursor-reset contract (`I-01`, `I-16`, `I-17`):** Cold compaction MAY fold committed historical records into Snapshot Stripes only strictly below an explicit partition-local `compaction_watermark_seq`. Cold compaction MUST NOT reset, zero, or decrement `CanonicalCommitCursor.sequence` — including across full-history compaction or node restart. All post-compaction commits MUST continue strictly monotonically above the highest previously committed sequence in that partition.
2. **Anti-resurrection Canonical Forget Tombstone decoupling (`I-20`):** Canonical Forget Tombstones (governed by the `#3329` / `#3333` anti-resurrection invariants and `ForgetFenceCursor`) MUST remain strictly decoupled from cold-compaction Snapshot Stripes and derived ANN/index soft-delete tombstones. Cold compaction MUST NOT physically purge or drop a protected Canonical Forget Tombstone before its statutory/policy retention window and anti-resurrection barrier conditions are satisfied. Replaying compacted Snapshot Stripes together with post-watermark commits MUST guarantee zero resurrection of forgotten targets.

## 5. LifecycleEvent semantics

LifecycleEvent is append-only and authoritative for lifecycle transitions. Its sequence is contiguous per Memory ID, not global. It records its enclosing CanonicalCommitCursor. Multiple lifecycle events for one Memory are ordered by LifecycleEventCursor; events across Memories are ordered by CanonicalCommitCursor only when they belong to the same tenant/shard partition; events across partitions are incomparable. A LifecycleProjection is rebuildable and records the last LifecycleEventCursor folded; that field is not an index watermark.

## 6. IndexWatermark semantics

F owns IndexWatermark. It is scoped to a named index/channel partition and records the highest contiguous CanonicalCommitCursor for which all relevant changes have been accounted for, including explicit no-op/irrelevant coverage. If a relevant commit is delayed, failed or schema-incompatible, the watermark stops before it. Rebuild starts from a consistent snapshot cursor and replays subsequent canonical commits. The index must not emit a candidate from a segment until canonical eligibility and current ForgetFence are rechecked.

A watermark is a freshness/completeness signal only. It is not a proof that a target is absent, that a cache was cleared, that Context was reconciled, or that physical erasure occurred. For the Draft / Candidate (`Unverified`, `SPECIFIED / NOT RUN`, pending Owner D/F/E acceptance) 6-tuple `IndexWatermark` (`watermark_health` unified 5-state FSM `HEALTHY | LAGGING | GAP_HEALING | STALLED_GAP | REBUILDING` shared with `SR18-02`, orthogonal to read-response `freshness_status = DEGRADED_STALE`), `CanonicalDeltaRead`, 4-phase `SnapshotBootstrapHandshake` (`reset to latest` forbidden), and typed fail-closed errors (`HISTORY_COMPACTED`, `GAP_DETECTED`, `EPOCH_MISMATCH`, `CURSOR_DIGEST_MISMATCH`, `PARTITION_MISMATCH`, `FUTURE_CURSOR`), see [`canonical-delta-api-and-snapshot-replay-contract.md`](./canonical-delta-api-and-snapshot-replay-contract.md) (`SR17-02`, `#3411`).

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
- IndexWatermark is partition-scoped and cannot be passed as ForgetFenceCursor.
- Fence installation has a commit cursor for audit, but its generation is not computed from that cursor.

**Acceptance status:** domain semantics decided; storage/recovery implementation and E/F/G cursor conformance remain OPEN. No SLO or implementation result is asserted.

## 10. Cross-partition snapshot contract

This section is a downstream implementation contract that references and carries forward the sole normative authority for the commit-cursor model and cross-partition snapshot protocol: §15 of `01-system-architecture/system-boundaries.md`. It does not establish a separate or competing normative authority. CanonicalCommitCursor is the tuple `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)`.  Sequence is strictly increasing only within that exact authority, epoch and tenant/shard partition. Cursors from different partitions, authorities or epochs are incomparable and MUST NOT be compared, sorted into a synthetic total order, or coerced to a scalar. Cross-partition comparison MUST return CROSS_PARTITION_CURSOR_NOT_COMPARABLE.

MemoryVersion identifies an immutable content snapshot and its parent/content lineage for one Memory. It is not a commit position, is not globally or cross-Memory comparable, and MUST NOT be substituted for or numerically compared with CanonicalCommitCursor. A committed MemoryVersion records the exact partition-scoped cursor that made it visible.

Six mandatory contracts:
1. **Partition-local total order:** D assigns a strictly increasing cursor only to durably committed transactions within one tenant/shard. Identity includes authority, epoch/incarnation, partition and sequence. Aborted transactions receive no committed cursor; observed gaps require replay/reconciliation and MUST NOT be silently skipped.
2. **Cross-partition rejection:** Cursors from different tenant/shard partitions are incomparable regardless of numeric values. APIs, consumers and diagnostics MUST explicitly reject comparison.
3. **Snapshot identity and cut proof:** A multi-partition snapshot MUST carry one immutable `snapshot_id`, the complete participant partition/cursor set, and a verifiable `common-cut proof` issued exclusively by Owner D (see §10.3). Independently sampled cursors are not a snapshot. Missing, mismatched, stale, or unverifiable proof—or any `ForgetFenceCursor` / `PermissionEpoch` advancement during the assembly window—immediately invalidates the snapshot and fails closed.
4. **Atomic commit envelope:** A cross-partition atomic transaction MUST carry one globally unique immutable commit_identity binding every participating partition to its exact target cursor. Visibility is all-or-none. This identity is not a global ordering cursor.
5. **Fail-closed recovery:** Snapshot assembly and recovery MUST reject any missing participant cursor, partition identity or cut-proof component. No participant may be skipped and no partial view may be returned as a complete snapshot.
6. **Idempotent replay and three-way outcome:** Replay MUST key on the original commit_identity and return the original per-partition cursor set without duplicate writes. Recovery MUST distinguish Committed, Aborted/Failed and Unknown; Unknown remains unresolved and MUST NOT be guessed as success or failure.

### 10.1 Snapshot assembly budget

`max_snapshot_assembly_wait` is a required explicit configuration in milliseconds and MUST parse as a finite positive number. Missing, zero, negative, non-finite or unparseable values MUST be rejected before assembly starts. Aligned with `01-system-architecture/system-boundaries.md` §15.7, the budget starts immediately when the cross-partition snapshot request is received, before any queueing or acceptance step; queueing or acceptance MUST NOT defer the timer start. If all participants and the `common-cut proof` are not available before expiry, assembly MUST immediately fail closed with a timeout diagnostic and return no partial snapshot. No infinite default, silent downgrade or unbounded wait is permitted.

Once assembled, the resulting read snapshot is additionally bounded by `max_read_snapshot_ttl = 30s` (see §3.1). Exceeding `30s` MUST immediately invalidate `snapshot_id` and return `SNAPSHOT_EXPIRED` so read snapshots cannot pin transaction-log checkpoints.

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
| A3-10 | Verify `common-cut proof` fields and issuer authority | Proof contains all §10.3 minimal fields and is issued exclusively by Owner D; F/G-synthesized or incomplete proof is rejected fail-closed. |
| A3-11 | `ForgetFenceCursor` or `PermissionEpoch` advances during `max_snapshot_assembly_wait` | In-flight or newly assembled `snapshot_id` is immediately invalidated fail-closed (`EPOCH_FENCED` or `SNAPSHOT_EXPIRED`); no partial or pre-fence view is served. |
| A3-12 | Long-lived read snapshot exceeds `max_read_snapshot_ttl = 30s` | Read snapshot terminates deterministically with `SNAPSHOT_EXPIRED`; transaction-log checkpoint pinning is prevented. |
| A3-13 | Cold compaction below `compaction_watermark_seq` and restart recovery | `CanonicalCommitCursor.sequence` remains strictly monotonic (never zeroed/decremented) and protected Canonical Forget Tombstones remain 100% intact with zero resurrection. |

### 10.3 Common-cut proof structure, issuing authority, and assembly-window invalidation

1. **Sole issuing authority:** **Owner D** (the canonical Memory Brain authority, sole final adjudicator for budget B2 in `01-system-architecture/system-boundaries.md` §16.1) is the **exclusive issuing authority** for a cross-partition `common-cut proof`. Participating partitions supply partition-local cursor, fence, and epoch attestations to Owner D; Owner F and Owner G are consumers only and MUST NOT issue, synthesize, or self-sign a `common-cut proof`.
2. **Minimal required semantic fields (domain-level, not wire encoding):** Every valid `common-cut proof` MUST carry:
   - `snapshot_id`: globally unique, immutable snapshot identifier;
   - `issuer_authority`: `(authority_identity, epoch_or_incarnation)` identifying the Owner D snapshot authority that issued the proof;
   - `participant_cursors`: complete, non-empty mapping of every participating `(tenant_id, shard_id)` to its exact `CanonicalCommitCursor`;
   - `fence_and_epoch_watermarks`: per-partition `ForgetFenceCursor` (`fence_scope_key`, `forget_operation_id`, `fence_generation`, `target_set_digest`) and governing `PermissionEpoch` observed at cut establishment;
   - `cut_window`: `request_received_at`, `cut_established_at`, and `expires_at` (`<= cut_established_at + max_read_snapshot_ttl`, where `max_read_snapshot_ttl = 30s`), proving compliance with both `max_snapshot_assembly_wait` and read snapshot TTL;
   - `proof_attestation`: verifiable Owner D integrity digest/signature binding all fields above so consumers can fail-closed on any tampering, omission, or participant mismatch.
3. **Hard invalidation rule on Fence or Epoch advancement during assembly:** If, at any point during the `max_snapshot_assembly_wait` assembly window (between request receipt and cut establishment/issuance), **any** participating partition advances its `ForgetFenceCursor` (a new or higher `fence_generation`) OR its governing `PermissionEpoch`, the current `snapshot_id` MUST be **immediately invalidated and fail closed**. Owner D MUST NOT issue the proof, MUST NOT return a partial or pre-advancement cut, and MUST reject the request with `EPOCH_FENCED` (for `PermissionEpoch` or authority-epoch advancement) or `SNAPSHOT_EXPIRED` (for `ForgetFenceCursor` advancement) so the caller re-initiates assembly against the newer fence/epoch state.

**Non-goals:** No Raft/Paxos algorithm design; no Phase 1 multi-policy-domain cross-tenant atomic transaction; no ForgetFence/Bug-07 changes; no Prepare-Hidden/Bug-08 changes.
