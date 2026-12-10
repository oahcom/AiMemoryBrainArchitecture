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
        - "Issue #3440 (SR18-02): Index watermark contiguity (no-gap-skipping), E/F/G consumer conformance matrix, and RYW vs ForgetFence contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3440 (SR18-02); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Canonical"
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
    source: null
    en: "docs/en/03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md"
    zh-CN: "docs/zh-CN/03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md"
  steward: "Owner D (Primary: Memory Brain / Governance / ForgetFence), Owner F (Memory Runtime), Owner E (Memory Compiler), Owner G (Storage / Context)"
---

# Index Watermark Contiguity, Consumer Conformance Matrix, and RYW ForgetFence Contract (`SR18-02`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3440` / `SR18-02`)
> **Authority & Boundaries**: Complements `03-memory-brain/commit-cursor-semantics.md` (deferred Stage-2 back-link for zero file collision) with zero overlap against `#3411` (event log schema evolution), `#3374` (global ForgetFence propagation), and `#3254`. Strictly binds to canonical invariants `I-01`, `I-13`, `I-16`, `I-20`, and `GOV-DOC-001`/`GOV-DOC-002`; does **not** introduce `I-25`.

## 1. Partition Watermark State Machine (`IndexWatermark`)

Every downstream index consumer (Compiler `Owner E`, Runtime Retrieval `Owner F`, Storage/Context Projection `Owner G`) MUST maintain a durable `IndexWatermark` keyed strictly by `(scope_key, index_channel_id, partition_id)`:
- **`highest_contiguous_cursor`**: Highest contiguously applied commit cursor with zero missing predecessors; this is the **sole authoritative visible watermark** (`I-01`). Advancing by `max(applied_cursor)` is strictly forbidden.
- **`highest_observed_applied_cursor`**: Highest out-of-order applied cursor; diagnostic and gap-tracking only, NEVER exposed as a safe read watermark.
- **`in_flight_gaps`**: Ordered list of `{ gap_start_seq, gap_end_seq, opened_at_ms, gap_state }`, where `gap_state` is one of `OPEN | RESOLVED_APPLIED | RESOLVED_TOMBSTONE | TIMED_OUT`.
- **`max_gap_wait_ms`**: Bounded wait budget before an unresolved `OPEN` gap transitions the partition to `STALLED_GAP`.
- **`forget_fence_cursor`**: Highest `ForgetFence` cursor physically applied and durably acknowledged on this partition (`I-20`).
- **`watermark_health`**: `HEALTHY | GAP_WAITING | STALLED_GAP | REBUILDING`.

## 2. Strict No-Gap-Skipping Rule

Consumers MUST NEVER advance `highest_contiguous_cursor` across an unresolved gap on timeout. A gap `[gap_start_seq, gap_end_seq]` may close ONLY via two legal paths:
1. Receiving and idempotently applying the missing committed event(s) (`RESOLVED_APPLIED`), or
2. Receiving an explicit `Owner D`-signed `ABORTED / NO_OP` tombstone credential covering the missing sequence(s) (`RESOLVED_TOMBSTONE`).

If `opened_at_ms + max_gap_wait_ms` expires without either path, `watermark_health` MUST transition to `STALLED_GAP` (freezing `highest_contiguous_cursor`) and trigger full or range `REBUILDING` from canonical storage.

## 3. E / F / G Downstream Consumer Conformance Matrix

| Obligation | Normative Requirement across `Owner E`, `Owner F`, and `Owner G` |
|---|---|
| Durable Checkpoint | Atomically commit index state delta and `IndexWatermark` checkpoint |
| Monotonicity (`I-01`) | `highest_contiguous_cursor` MUST be strictly non-decreasing across restarts |
| Idempotent Replay (`I-16`) | Replaying duplicate or crash-recovered batches yields byte-identical index state and watermark |
| Forget Priority (`I-20`) | Forget events MUST be applied with priority and `forget_fence_cursor` MUST NEVER lag behind visible reads |
| Scope Isolation (`I-13`) | Consumers MUST NEVER share `in_flight_gaps` or reuse cursors across distinct `scope_key` values |

## 4. Read-Your-Writes (RYW) and Fail-Closed ForgetFence Arbitration

Read requests may supply `min_required_commit_cursor` and `ryw_mode` (`STRICT_RYW | BOUNDED_WAIT_OR_STALE_FLAG`):
- **Unconditional ForgetFence Hard Reject (`I-20`)**: Regardless of `ryw_mode`, whenever `partition.forget_fence_cursor < active_forget_fence`, the partition read MUST fail closed immediately with `REJECTED_FORGET_FENCE`. Downgrading to `STALE_FLAG` to serve stale results is strictly prohibited.
- **RYW Wait/Degrade Semantics (only when `forget_fence_cursor >= active_forget_fence`)**: `STRICT_RYW` waits up to request deadline for `highest_contiguous_cursor >= min_required_commit_cursor` else returns retryable lag error; `BOUNDED_WAIT_OR_STALE_FLAG` may return results tagged `STALE_FLAG` only after bounded wait expires and ForgetFence parity holds.

## 5. Falsifiable Acceptance Gates (`GATE-SR-WMK-01`..`06`)

1. **`GATE-SR-WMK-01`**: Injecting out-of-order `seq=102, 103` while delaying `seq=101` keeps `highest_contiguous_cursor == 100` and records `in_flight_gaps = [[101, 101]]`.
2. **`GATE-SR-WMK-02`**: Letting `seq=101` exceed `max_gap_wait_ms` transitions to `STALLED_GAP` without advancing past `100` until an `Owner D` `NO_OP` tombstone or `REBUILDING` completes.
3. **`GATE-SR-WMK-03`**: Replaying a batch `3x` across crash restarts yields byte-identical index state and `highest_contiguous_cursor` (`I-16`).
4. **`GATE-SR-WMK-04`**: When `partition.forget_fence_cursor < active_forget_fence`, both `STRICT_RYW` and `BOUNDED_WAIT_OR_STALE_FLAG` return `REJECTED_FORGET_FENCE` 100% of the time.
5. **`GATE-SR-WMK-05`**: Stalling one `scope_key` in `STALLED_GAP` causes zero watermark stall on all other `scope_key` partitions (`I-13`).
6. **`GATE-SR-WMK-06`**: `docs/en/` and `docs/zh-CN/` mirrors achieve 100% parity on fields, rules, and gate IDs (`GOV-DOC-001`/`GOV-DOC-002`).
