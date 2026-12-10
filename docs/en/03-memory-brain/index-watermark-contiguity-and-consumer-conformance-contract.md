---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3440 (SR18-02): English mirror of index watermark contiguity, consumer conformance matrix, and RYW ForgetFence contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3440 (SR18-02); runtime verification remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Downstream index watermark contiguity (no-gap-skipping), E/F/G consumer conformance matrix, and Read-Your-Writes vs ForgetFence fail-closed arbitration"
    canonical_scope_id: "memory-brain/index-watermark-contiguity-consumer-conformance"
    canonical_scope_keywords:
      - "memory-brain"
      - "index-watermark"
      - "no-gap-skipping"
      - "ryw-forget-fence"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md"
  steward: "Owner D (Primary: Memory Brain / Governance / ForgetFence), Owner F (Memory Runtime), Owner E (Memory Compiler), Owner G (Storage / Context)"
---

# Index Watermark Contiguity, Consumer Conformance Matrix, and RYW ForgetFence Contract (`SR18-02`)

- Source: [Canonical root contract](../../../03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md)
- Source revision: `7f9b734e0199e42facb91c71615b28c8a24d0f7b`
- Chinese counterpart: [索引水位线连续性（无空洞推进）、消费者合规矩阵与 RYW 围栏契约](../../zh-CN/03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md)
- Status: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3440` / `SR18-02`; complements `03-memory-brain/commit-cursor-semantics.md` while preserving §2/§3/§6/§7/§8 ownership and typed-cursor invariants; zero overlap with `#3411`, `#3374`, and `#3254`; binds strictly to `I-01`, `I-13`, `I-16`, `I-20`, `I-23`/`I-24`, and `GOV-DOC-001`/`GOV-DOC-002`; does **not** introduce `traceability-invariant`).

## 1. Partition Watermark State Machine (`IndexWatermark`) and Ownership

Consistent with `03-memory-brain/commit-cursor-semantics.md` §2, §6, and §8, **`Owner F` (Memory Runtime) is the sole authoritative owner of `IndexWatermark`**. `Owner E` (Memory Compiler) supplies source/outbox progress separately without owning `IndexWatermark`, and `Owner G` (Storage / Context) consumes `Owner F`'s authoritative `IndexWatermark` while maintaining its own `ContextVersion` and durable projection checkpoints.

Every authoritative `IndexWatermark` maintained by `Owner F` MUST carry the established canonical tuple `(index_id, partition_id, applied_through: CanonicalCommitCursor, coverage_version, schema_version)` keyed strictly by `(scope_key, index_channel_id, partition_id)` (where `index_channel_id` maps 1:1 to `index_id` and `highest_contiguous_cursor` is the `applied_through` `CanonicalCommitCursor` within one exact `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` partition):
- **`highest_contiguous_cursor`** (`applied_through: CanonicalCommitCursor`): Highest contiguously applied commit cursor with zero missing predecessors; this is the **sole authoritative visible watermark** (`I-01`). Advancing by `max(applied_cursor)` or comparing cursors across distinct partitions is strictly forbidden.
- **`highest_observed_applied_cursor`**: Highest out-of-order applied `CanonicalCommitCursor` within the same partition; diagnostic and gap-tracking only, NEVER exposed as a safe read watermark.
- **`coverage_version` & `schema_version`**: Established `IndexWatermark` metadata identifying the index coverage generation and schema version for which `highest_contiguous_cursor` is valid.
- **`in_flight_gaps`**: Ordered list of `{ gap_start_seq, gap_end_seq, opened_at_ms, gap_state }`, where `gap_state` is one of `OPEN | RESOLVED_APPLIED | RESOLVED_TOMBSTONE | TIMED_OUT`.
- **`max_gap_wait_ms`**: Finite positive wait budget before an unresolved `OPEN` gap transitions the partition to `STALLED_GAP`.
- **`forget_fence_cursor`**: Highest typed `ForgetFenceCursor` `(forget_operation_id, fence_generation, target_set_digest)` physically applied and durably acknowledged on this partition (`I-20`; never derived from or numerically equated to `CanonicalCommitCursor`).
- **`watermark_health`**: `HEALTHY | GAP_WAITING | STALLED_GAP | REBUILDING`.

## 2. Strict No-Gap-Skipping Rule and Tombstone Semantics

Consumers MUST NEVER advance `highest_contiguous_cursor` across an unresolved gap on timeout. Consistent with `03-memory-brain/commit-cursor-semantics.md` §3, **rejected, aborted, or rolled-back canonical transactions receive no committed `CanonicalCommitCursor`**. A gap `[gap_start_seq, gap_end_seq]` within `(scope_key, index_channel_id, partition_id)` may close ONLY via two legal paths:
1. Receiving and idempotently applying the missing committed event(s) (`RESOLVED_APPLIED`), or
2. Receiving an explicit `Owner D`-signed `ABORTED / NO_OP` tombstone coverage credential (`RESOLVED_TOMBSTONE`) bound to the exact `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` partition and sequence range `[gap_start_seq, gap_end_seq]`. This credential MUST NOT allocate a committed cursor to an aborted transaction; it strictly attests that the covered committed/non-emitted sequence range produces no relevant index mutation for this consumer partition. Unsigned, cross-partition, or unverifiable tombstones MUST be rejected fail-closed.

If `opened_at_ms + max_gap_wait_ms` expires without either legal closure path, `watermark_health` MUST transition to `STALLED_GAP` (freezing `highest_contiguous_cursor`) and trigger full or range `REBUILDING` from a consistent canonical snapshot cursor plus exclusive replay.

## 3. E / F / G Downstream Consumer Conformance Matrix

| Obligation | Normative Requirement across `Owner E` (Producer/Outbox), `Owner F` (`IndexWatermark` Authority), and `Owner G` (Projection/Context Consumer) |
|---|---|
| Durable Checkpoint | Atomically commit local state/index/projection delta together with its durable cursor checkpoint (`Owner F` commits `IndexWatermark`; `Owner E`/`Owner G` commit their respective outbox/projection checkpoints) |
| Monotonicity (`I-01`) | `highest_contiguous_cursor` (and each consumer's persisted contiguous cursor) MUST be strictly non-decreasing across restarts within each partition |
| Idempotent Replay (`I-16`) | Replaying duplicate or crash-recovered batches yields byte-identical index/projection state and contiguous cursor |
| Forget Priority (`I-20`) | Forget events MUST be applied with priority and `forget_fence_cursor` MUST NEVER lag behind visible reads or downstream exposures |
| Scope Isolation (`I-13`) | Consumers MUST NEVER share `in_flight_gaps`, merge watermarks, or reuse cursors across distinct `scope_key` values or partitions |

## 4. Read-Your-Writes (RYW) and Fail-Closed Typed ForgetFence Arbitration

Read requests may supply `min_required_commit_cursor` (partition-scoped `CanonicalCommitCursor`) and `ryw_mode` (`STRICT_RYW | BOUNDED_WAIT_OR_STALE_FLAG`):
- **Unconditional Typed ForgetFence Hard Reject (`I-20`)**: `ForgetFenceCursor` is compared strictly by typed identity `(forget_operation_id, fence_generation, target_set_digest)` per `03-memory-brain/commit-cursor-semantics.md` §2/§7. Regardless of `ryw_mode`, whenever for any active fence applicable to the target partition/scope `partition.forget_fence_cursor` is missing, has an incomparable or mismatched `(forget_operation_id, target_set_digest)` lineage, is unverifiable, or satisfies `partition.forget_fence_cursor.fence_generation < active_forget_fence.fence_generation`, the partition read MUST fail closed immediately with `REJECTED_FORGET_FENCE`. Downgrading to `STALE_FLAG` to serve stale results is strictly prohibited.
- **RYW Wait/Degrade Semantics (ONLY when typed ForgetFence parity holds)**:
  - `STRICT_RYW`: Waits up to the request deadline for `highest_contiguous_cursor >= min_required_commit_cursor` (within the exact same partition); if unmet at deadline, MUST return a retryable lag error (never stale data).
  - `BOUNDED_WAIT_OR_STALE_FLAG`: Waits up to the bounded wait budget; if unmet on expiry AND typed ForgetFence parity holds, may return results explicitly tagged `STALE_FLAG`.

## 5. Falsifiable Acceptance Gates (`GATE-SR-WMK-01`..`06`)

1. **`GATE-SR-WMK-01`**: Injecting out-of-order `seq=102, 103` while delaying `seq=101` keeps `highest_contiguous_cursor == 100` and records `in_flight_gaps = [{ gap_start_seq: 101, gap_end_seq: 101, gap_state: OPEN }]`.
2. **`GATE-SR-WMK-02`**: Letting `seq=101` exceed `max_gap_wait_ms` transitions to `STALLED_GAP` without advancing past `100` until a verified `Owner D` `NO_OP` tombstone coverage credential or snapshot+replay `REBUILDING` completes.
3. **`GATE-SR-WMK-03`**: Replaying a batch `3x` across crash restarts yields byte-identical index/projection state and `highest_contiguous_cursor` (`I-16`).
4. **`GATE-SR-WMK-04`**: When `partition.forget_fence_cursor` lags `active_forget_fence.fence_generation`, is missing, or has mismatched/incomparable `(forget_operation_id, target_set_digest)`, both `STRICT_RYW` and `BOUNDED_WAIT_OR_STALE_FLAG` return `REJECTED_FORGET_FENCE` 100% of the time.
5. **`GATE-SR-WMK-05`**: Stalling one `scope_key` in `STALLED_GAP` causes zero watermark stall on all other `scope_key` partitions (`I-13`).
6. **`GATE-SR-WMK-06`**: `docs/en/` and `docs/zh-CN/` mirrors achieve 100% semantic, RFC2119, field, and gate-ID parity with the canonical root contract (`I-23`/`I-24`, `GOV-DOC-001`/`GOV-DOC-002`).
