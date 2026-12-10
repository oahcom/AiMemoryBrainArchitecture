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
        - "Issue #3455 (SR19-01): Per-source event ordering, out-of-order observations, and delta/snapshot retention contract (DF-01/DF-03)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3455 (SR19-01); runtime conformance remains OPEN/Unverified."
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
- Source: [`01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md`](../../../01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md)
- Source revision: 01ec0bb90591590bca12d68d357d1cbab4d27786

# Per-Source Event Ordering, Out-of-Order Observations, and Delta/Snapshot Retention Contract (`SR19-01` / `DF-01`, `DF-03`)

> **Status**: `Under-Review` / `Unverified` (`Non-Canonical` Pure-Architecture Stage-1 Normative Contract for Issue `#3455` / `SR19-01`)
> **Authority & Boundaries**: Closes the `DF-01`, `DF-03`, and delta-retention `OPEN` items anchored in `01-system-architecture/data-flows.md` (deferred Stage-2 back-link for zero file collision), aligned with `SR19-02` (`authoritative_forget_fence_generation`) and `SR18-01` (`DF-02`). Strictly binds to canonical invariants `I-09`, `I-15`, `I-16`, `I-20`, `I-22`, and `GOV-DOC-001`/`GOV-DOC-002`; does **not** introduce `I-25`.

## 1. Per-Source Total Ordering and Three-Timestamp Separation (`I-15`)

- **Total Order Key**: Every authoritative source stream is totally ordered solely by `(source_stream_key, source_seq, idempotency_key)`, strictly decoupled from `event_time`, `observed_time`, and `valid_time` so cross-source clock skew cannot perturb commit ordering or temporal validity semantics.
- **Out-of-Order & Sequence-Gap Recovery State Machine**:
  - **`IN_ORDER`**: When `source_seq == committed_source_seq + 1`, immediately advances `committed_source_seq` watermark monotonically.
  - **`GAP_WAIT` / `BOUNDED_LATE_REORDER`**: When `source_seq > committed_source_seq + 1`, enters `GAP_WAIT` buffering out-of-order events within `allowed_lateness_ms [TO_VALIDATE]` without advancing `committed_source_seq` past the gap, then reorders and emits a deterministic compensating compile event once gaps close.
  - **`EXCESSIVELY_LATE_SIDE_PATH` & Idempotent Replay**: Events exceeding `allowed_lateness_ms [TO_VALIDATE]` MUST persist to an isolated side-path audit stream triggering asynchronous recomputation; they MUST NEVER be silently dropped and MUST NEVER regress `committed_source_seq` or `Applied` cursors (`I-16`). Duplicate `(source_stream_key, source_seq, idempotency_key)` replays with identical `payload_digest` MUST execute as idempotent no-ops, whereas differing `payload_digest` MUST fail closed with `ERR_IDEMPOTENCY_PAYLOAD_CONFLICT`.

## 2. Dual Lower-Bound + Hard Upper-Bound Delta Retention

- **Mandatory Full-Snapshot Precondition**: Evicting or compacting any delta range is FORBIDDEN unless a verified, readable full snapshot covering that evicted range already exists (`ERR_DELTA_EVICTION_NO_VERIFIED_SNAPSHOT` fail-closed).
- **Retention Lower Bound (`AND` logic)**: Compaction/pruning of Context Compiler delta history is permitted ONLY when the verified snapshot precondition holds **AND** **both** conditions hold: `age >= min_delta_retention_hours` (default `24h [TO_VALIDATE]`; production HA `72h [TO_VALIDATE]`) **AND** `retained_versions >= min_delta_versions` (`min_delta_versions >= 128 [TO_VALIDATE]`).
- **Retention Hard Upper Bound (`OR` logic)**: To prevent unbounded disk exhaustion, forced pruning MUST trigger whenever **either** condition holds: `age >= max_delta_retention_hours` (`168h [TO_VALIDATE]`) **OR** `delta_chain_bytes >= max_delta_chain_bytes [TO_VALIDATE]`.

## 3. Deterministic `FALLBACK_FULL_SNAPSHOT` Priority Matrix

| Priority | Trigger Code | Normative Rule |
|---|---|---|
| 1 (Highest) | `FORGET_FENCE_CROSSED` | Whenever `client_forget_fence_generation < authoritative_forget_fence_generation` (or `authoritative_forget_fence_generation` is `UNKNOWN`/`UNAVAILABLE` -> `FORGET_FENCE_AUTHORITY_UNKNOWN`), MUST force full snapshot unconditionally, overriding delta retention windows (`I-20`) |
| 2 | `DELTA_HISTORY_EVICTED` | Requested client cursor precedes the oldest retained delta version |
| 3 | `DELTA_BYTE_RATIO_EXCEEDED` | Cumulative delta chain size / full snapshot size exceeds `0.75 [TO_VALIDATE]` |
| 4 | `DELTA_CHAIN_INTEGRITY_GAP` | Sequence gap or checksum mismatch detected along the delta chain |

## 4. Falsifiable Acceptance Gates (`GATE-SR19-01-01`..`06`)

1. **`GATE-SR19-01-01`**: Under out-of-order, duplicate, and conflicting-digest event injection (`ERR_IDEMPOTENCY_PAYLOAD_CONFLICT`), `committed_source_seq` remains strictly monotonic with zero silent drops.
2. **`GATE-SR19-01-02`**: Cross-source clock drift (`±5 min`) has zero effect on per-source total order or `valid_time` semantics (`I-15`).
3. **`GATE-SR19-01-03`**: Boundary pruning regression verifies `AND` lower bound (`127` vs `128 [TO_VALIDATE]` versions) and `OR` hard upper bound (`168h [TO_VALIDATE]` cap).
4. **`GATE-SR19-01-04`**: After `ForgetFence` advancement (or `UNKNOWN`/`UNAVAILABLE` fence authority), stale client cursors return `FALLBACK_FULL_SNAPSHOT(FORGET_FENCE_CROSSED)` / `FORGET_FENCE_AUTHORITY_UNKNOWN` 100% of the time.
5. **`GATE-SR19-01-05`**: Delta byte ratio `> 0.75 [TO_VALIDATE]` and integrity-gap injections deterministically fall back to full snapshot.
6. **`GATE-SR19-01-06`**: `docs/en/` and `docs/zh-CN/` mirrors pass bilingual parity, `[TO_VALIDATE]` (`I-22`), and anchor integrity checks (`GOV-DOC-001`/`GOV-DOC-002`).
