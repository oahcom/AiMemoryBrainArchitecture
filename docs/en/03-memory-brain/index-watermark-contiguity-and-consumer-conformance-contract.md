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

- Source specification: [Canonical root contract](../../../03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md)
- Source revision: d8809bf8050c86f5ad9860485ee691d903c6ad30
- Chinese counterpart: [索引水位线连续性（无空洞推进）、消费者合规矩阵与 RYW 围栏契约](../../zh-CN/03-memory-brain/index-watermark-contiguity-and-consumer-conformance-contract.md)
- Status: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3440` / `SR18-02`; binds to `I-01`, `I-13`, `I-16`, `I-20`, `GOV-DOC-001`/`002`; does not introduce `I-25`).

## 1. `IndexWatermark` State Machine and Strict No-Gap-Skipping

- Keyed by `(scope_key, index_channel_id, partition_id)` with `highest_contiguous_cursor` (sole visible watermark), `highest_observed_applied_cursor` (diagnostic only), `in_flight_gaps` (`OPEN | RESOLVED_APPLIED | RESOLVED_TOMBSTONE | TIMED_OUT`), `max_gap_wait_ms`, `forget_fence_cursor`, and `watermark_health` (`HEALTHY | GAP_WAITING | STALLED_GAP | REBUILDING`).
- Consumers MUST NEVER skip an unresolved gap on timeout. Gaps close ONLY via idempotent event application or an `Owner D`-signed `ABORTED / NO_OP` tombstone; timeout transitions to `STALLED_GAP` and triggers `REBUILDING`.

## 2. E/F/G Conformance Matrix and RYW vs. ForgetFence Arbitration

- All `Owner E`, `Owner F`, and `Owner G` consumers MUST enforce: atomic durable checkpoints, monotonic `highest_contiguous_cursor`, `I-16` idempotent replay, `I-20` priority forget application, and `I-13` zero cross-`scope_key` gap/cursor sharing.
- **Fail-Closed ForgetFence Gate**: Regardless of `ryw_mode` (`STRICT_RYW | BOUNDED_WAIT_OR_STALE_FLAG`), if `partition.forget_fence_cursor < active_forget_fence`, reads MUST immediately return `REJECTED_FORGET_FENCE` (never downgrade to `STALE_FLAG`).

## 3. Falsifiable Acceptance Gates (`GATE-SR-WMK-01`..`06`)

- `GATE-SR-WMK-01`: Out-of-order `seq=102, 103` with delayed `seq=101` holds `highest_contiguous_cursor == 100` and records `[101, 101]`.
- `GATE-SR-WMK-02`: Gap timeout enters `STALLED_GAP` without skipping past `100` until `NO_OP` tombstone or `REBUILDING`.
- `GATE-SR-WMK-03`: `3x` crash-replay produces byte-identical index state and watermark (`I-16`).
- `GATE-SR-WMK-04`: `forget_fence_cursor < active_forget_fence` returns `REJECTED_FORGET_FENCE` 100% under both RYW modes.
- `GATE-SR-WMK-05`: Single-scope `STALLED_GAP` causes zero stall on other `scope_key` partitions (`I-13`).
- `GATE-SR-WMK-06`: 100% EN/zh-CN parity on fields, rules, and gate IDs (`GOV-DOC-001`/`002`).
