---
document_metadata:
  domain: "architecture"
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
        - "Issue #3455 (SR19-01): English mirror of per-source event ordering, out-of-order observations, and delta/snapshot retention contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3455 (SR19-01); runtime verification remains OPEN/Unverified."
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
    canonical_scope: "Per-source event total ordering, three-zone out-of-order observation handling, dual-bound delta retention, and deterministic FALLBACK_FULL_SNAPSHOT priority matrix (DF-01/DF-03)"
    canonical_scope_id: "architecture/event-ordering-out-of-order-delta-retention"
    canonical_scope_keywords:
      - "architecture"
      - "event-ordering"
      - "delta-retention"
      - "fallback-full-snapshot"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md"
  steward: "Owner A (Primary: System Architecture / Release Governance), Owner D, Owner E, Owner G"
---

# Per-Source Event Ordering, Out-of-Order Observations, and Delta/Snapshot Retention Contract (`SR19-01` / `DF-01`, `DF-03`)

- Source: [Canonical root contract](../../../01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md)
- Source revision: 9d85a18c0f2d0bed287ff84b43419c94f1ffadf4
- Chinese counterpart: [单源事件全序、乱序观测与增量/快照保留契约](../../zh-CN/01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md)
- Status: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3455` / `SR19-01`; binds to `I-09`, `I-15`, `I-16`, `I-20`, `GOV-DOC-001`/`002`; does not introduce `I-25`).

## 1. Per-Source Total Ordering and Three-Zone Out-of-Order Handling

- Total order key is `(source_stream_key, source_seq, idempotency_key)`, strictly decoupled from `event_time`, `observed_time`, and `valid_time` (`I-15`).
- **Out-of-Order & Sequence-Gap Recovery State Machine**: `IN_ORDER` (`source_seq == committed_source_seq + 1`) advances `committed_source_seq` watermark monotonically; `GAP_WAIT` (`source_seq > committed_source_seq + 1`) buffers out-of-order events within `allowed_lateness_ms` without advancing `committed_source_seq` past the gap (`BOUNDED_LATE_REORDER` emits a compensating compile event); `EXCESSIVELY_LATE_SIDE_PATH` persists late events to an isolated side-path audit stream for async recomputation—they MUST NEVER be silently dropped and MUST NEVER regress `committed_source_seq` or `Applied` cursors (`I-16`), and duplicate `(source_stream_key, source_seq, idempotency_key)` replays MUST be idempotent no-ops.

## 2. Delta Retention Bounds and `FALLBACK_FULL_SNAPSHOT` Priority Matrix

- **Mandatory Full-Snapshot Precondition**: Evicting any delta range is FORBIDDEN unless a verified, readable full snapshot covering the evicted range exists (`ERR_DELTA_EVICTION_NO_VERIFIED_SNAPSHOT`).
- **Lower Bound (`AND`)**: Prune only when the verified snapshot precondition holds **AND** `age >= min_delta_retention_hours` (default `24h` / HA `72h`) **AND** `retained_versions >= min_delta_versions` (`min_delta_versions >= 128`).
- **Hard Upper Bound (`OR`)**: Force prune when `max_delta_retention_hours = 168h` **OR** `max_delta_chain_bytes` is reached.
- **Deterministic Fallback Priority**: (1) `FORGET_FENCE_CROSSED` (`client_forget_fence_generation < authoritative_forget_fence_generation`, unconditionally overrides retention, `I-20`); (2) `DELTA_HISTORY_EVICTED`; (3) `DELTA_BYTE_RATIO_EXCEEDED` (`> 0.75`); (4) `DELTA_CHAIN_INTEGRITY_GAP`.

## 3. Falsifiable Acceptance Gates (`GATE-SR19-01-01`..`06`)

- `GATE-SR19-01-01`: Monotonic `committed_source_seq` and zero silent drops under out-of-order/replay injection.
- `GATE-SR19-01-02`: `±5 min` cross-source clock drift does not perturb per-source order or `valid_time` (`I-15`).
- `GATE-SR19-01-03`: Boundary pruning verifies `127` vs `128` versions (`AND`) and `168h` cap (`OR`).
- `GATE-SR19-01-04`: Stale cursors after `ForgetFence` advancement return `FALLBACK_FULL_SNAPSHOT(FORGET_FENCE_CROSSED)` 100%.
- `GATE-SR19-01-05`: Delta byte ratio `> 0.75` and chain gaps deterministically fall back to full snapshot.
- `GATE-SR19-01-06`: Bilingual parity and anchor integrity checks pass (`GOV-DOC-001`/`002`).
