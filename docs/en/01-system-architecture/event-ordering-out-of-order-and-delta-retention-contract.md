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
  steward: "Architecture Governance"
---
- Source: [`01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md`](../../../01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md)
- Source revision: db1768cf607a5c0237362aef3b7b37af1bfb0510

# Per-Source Event Ordering, Out-of-Order Observations, and Delta/Snapshot Retention Contract (`SR19-01` / `DF-01`, `DF-03`)

> **Status**: `Under-Review` / `Unverified` (`Non-Canonical` Pure-Architecture Stage-1 Normative Contract for Issue `#3455` / `SR19-01`)
> **Authority & Boundaries**: Closes the `DF-01`, `DF-03`, and delta-retention `OPEN` items anchored in `01-system-architecture/data-flows.md` (deferred Stage-2 back-link for zero file collision), aligned with `SR19-02` (`authoritative_forget_fence_generation`) and `SR18-01` (`DF-02`). Strictly binds to canonical invariants `I-09`, `I-15`, `I-16`, `I-17`, `I-20`, `I-23`, and `I-24` plus `GOV-DOC-001`/`GOV-DOC-002`; does **not** introduce new top-level invariants beyond `I-24`.

## 1. Per-Source Total Ordering and Three-Timestamp Separation (`I-15`)

- **Per-Source Total Order Key & Authoritative Context Sequencing (`I-15`, `I-17`)**: Within each `source_stream_key`, `(source_stream_key, source_seq)` is unique and events are totally ordered solely by `(source_stream_key, source_seq, idempotency_key)`; each source stream advances its own `committed_source_seq` watermark independently of the context-version authoritative sequence and `Applied` cursor. No cross-source global sequence or timestamp-derived ordering is implied. The key is strictly decoupled from `event_time`, `observed_time`, and `valid_time` so cross-source clock skew cannot perturb commit ordering or temporal validity semantics (`I-15`). Each context version has one authoritative sequence, and concurrent updates, compensating compiles, or side-path recomputations targeting a context version MUST be serialized or resolved with explicit concurrency control (`I-17`).
- **Out-of-Order & Sequence-Gap Recovery State Machine**:
  - **Replay identity & sequence uniqueness before ordering (`I-16`)**: An exact `(source_stream_key, source_seq, idempotency_key)` replay with the same `payload_digest` is an idempotent no-op; reusing an already-committed `(source_stream_key, source_seq)` with a different `idempotency_key` or a different `payload_digest` MUST fail closed with `ERR_IDEMPOTENCY_PAYLOAD_CONFLICT` before any cursor or compile side effect (`I-16`).
  - **`IN_ORDER`**: When `source_seq == committed_source_seq + 1`, immediately advances `committed_source_seq` watermark monotonically.
  - **`GAP_WAIT` / `BOUNDED_LATE_REORDER`**: When `source_seq > committed_source_seq + 1`, enters `GAP_WAIT` and buffers the event without advancing `committed_source_seq`; if the missing predecessor(s) arrive within `allowed_lateness_ms` (normative default `5000 ms`; bounded override `1000..60000 ms`, missing/invalid fails closed with `ERR_INVALID_LATENESS_CONFIG`), the buffered events are reordered by the total-order key, `committed_source_seq` advances monotonically only through the newly contiguous prefix (never beyond an open gap), and a deterministic compensating compile event is emitted. Neither path may silently discard an accepted event.
  - **`EXCESSIVELY_LATE_SIDE_PATH`**: If an open gap remains unfilled beyond `allowed_lateness_ms`, each unfilled `source_seq` slot is explicitly recorded as `GAP_EXPIRED` in the isolated side-path audit stream (preventing unbounded stall while preserving zero silent drops), allowing `committed_source_seq` to advance monotonically past the expired slot through the next contiguous buffered prefix without rewinding. A previously unseen tuple with `source_seq <= committed_source_seq` is valid **only** when its `(source_stream_key, source_seq)` slot is in `GAP_EXPIRED` (never an already-committed slot, which fails closed with `ERR_IDEMPOTENCY_PAYLOAD_CONFLICT`); when such a late arrival fills a `GAP_EXPIRED` slot, it MUST be durably written to the isolated side-path audit stream, mark the slot resolved in the side-path log, and trigger asynchronous recomputation serialized under the context version's explicit concurrency control (`I-17`). It MUST NOT be silently dropped and MUST NOT regress `committed_source_seq`, the authoritative context-version sequence, or `Applied` cursors (`I-16`).
- **Atomic Commit & Durable Outbox Crash Recovery (`I-16`)**: Event persistence, `(source_stream_key, source_seq, idempotency_key)` + `payload_digest` persistence, `committed_source_seq` advancement, compensating compile-event emission, and `Applied` cursor update MUST execute either inside a single atomic transaction or via a durable Outbox two-phase protocol (event, idempotency tuple/digest, `committed_source_seq`, and Outbox intent committed atomically; crash recovery idempotently replays pending Outbox entries before advancing `Applied`, without regressing `committed_source_seq`).

## 2. Dual Lower-Bound + Hard Upper-Bound Delta Retention

- **Mandatory Full-Snapshot Precondition**: Evicting or compacting any delta range is FORBIDDEN unless a verified, readable full snapshot covering that evicted range already exists (`ERR_DELTA_EVICTION_NO_VERIFIED_SNAPSHOT` fail-closed).
- **SSOT Arbitration & Mode Precedence (`DF-03` Default Ceiling vs HA Compaction-Floor Profile, Issue `#4246`)**: Default Context-Sync `DF-03` delta retention (**100 entries**, **24 hours**, **`max(4 * full_snapshot_bytes, 16 MiB)`**, earliest applicable limit wins) is governed normatively by `01-system-architecture/data-flows.md` §4.3 and `06-memory-context/context-versioning.md` §7.1 (`#3200`). Under **default `DF-03` mode**, those three caps act as the active upper ceiling (taking precedence over any `24h` age floor): once a verified covering full snapshot exists, exceeding `100` entries—even when `age < 24h` under burst writes—or exceeding `24h` or the byte cap MUST prune down to the cap; if no verified covering snapshot exists yet, eviction MUST fail closed (`ERR_DELTA_EVICTION_NO_VERIFIED_SNAPSHOT`) and apply bounded producer admission/backpressure. The **HA extended compaction-floor profile (`AND` logic)** applies ONLY when an HA Context Compiler deployment explicitly opts out of the default `DF-03` ceiling to configure extended floors: routine pruning is permitted ONLY when the verified snapshot precondition holds **AND** both `age >= min_delta_retention_hours` (HA floor `72h`) **AND** `retained_versions_after_prune >= min_delta_versions` (HA floor `>= 128`) hold, subject to the HA hard upper bound below. Missing or invalid retention config (`<= 0` hours, default cap `< 100` entries, or HA floor `< 128` versions / `< 72h`) MUST fail closed (`ERR_INVALID_RETENTION_CONFIG`) and forbid pruning.
- **Retention Hard Upper Bound (`OR` logic)**: To prevent unbounded disk exhaustion, forced pruning MUST trigger whenever **either** condition holds: `age >= max_delta_retention_hours` (`168h`) **OR** `delta_chain_bytes >= max_delta_chain_bytes` (normative default `64 MiB` / `67108864` bytes). Missing or invalid upper-bound config MUST fail closed (`ERR_INVALID_RETENTION_CONFIG`).
- **Upper-Bound Precedence and Missing-Snapshot Behavior**: The hard upper bound overrides the lower-bound age/version gates, but NEVER overrides the mandatory verified-snapshot precondition. An upper-bound trigger MUST start the forced snapshot/eviction workflow; if no verified, readable covering snapshot exists, the operation MUST fail closed with `ERR_DELTA_EVICTION_NO_VERIFIED_SNAPSHOT`, retain existing deltas, and apply bounded producer admission/backpressure so the chain cannot continue growing without bound. Once the covering snapshot is verified, forced pruning may proceed even when the lower-bound age/version gates are not met.

## 3. Deterministic `FALLBACK_FULL_SNAPSHOT` Priority Matrix

| Priority | Trigger Code | Normative Rule |
|---|---|---|
| 1 (Highest) | `FORGET_FENCE_CROSSED` / `FORGET_FENCE_AUTHORITY_UNKNOWN` | **Universal Snapshot-Release Barrier (`I-20`)**: Snapshot selection/preparation is strictly separated from snapshot-content release; for **both** states, snapshot contents MUST NOT be released until the current applicable `authoritative_forget_fence_generation` is established and enforced against the snapshot contents (failing closed whenever enforcement cannot be established). When `client_forget_fence_generation < authoritative_forget_fence_generation` (`FORGET_FENCE_CROSSED`), MUST select a full snapshot unconditionally (overriding delta retention windows) and enforce/filter the snapshot contents against that established generation before release. When `authoritative_forget_fence_generation` is `UNKNOWN`/`UNAVAILABLE` (`FORGET_FENCE_AUTHORITY_UNKNOWN`), MUST fail closed by denying or deferring delivery without releasing snapshot contents until the applicable generation is established and enforced. |
| 2 | `DELTA_HISTORY_EVICTED` | Requested client cursor precedes the oldest retained delta version |
| 3 | `DELTA_BYTE_RATIO_EXCEEDED` | Cumulative delta chain size / full snapshot size `>= 0.70` (aligned with `DF-03` SSOT `C_bytes(>=0.70)` in `data-flows.md` §4.3 and `context-versioning.md` §7.1; unified with the 6-condition OR predicate `C_fence | C_integrity | C_schema | C_span(>50) | C_bytes(>=0.70) | C_replay(>50ms)`; missing/invalid ratio config fails closed by forcing full snapshot) |
| 4 | `DELTA_CHAIN_INTEGRITY_GAP` | Sequence gap or checksum mismatch detected along the delta chain |

## 4. Falsifiable Acceptance Gates (`GATE-SR19-01-01`..`06`)

1. **`GATE-SR19-01-01`**: Under gap-opening out-of-order events, `GAP_EXPIRED` timeouts, late arrivals filling `GAP_EXPIRED` slots at/below the committed watermark, duplicate replays, and same-sequence conflicting `idempotency_key` or conflicting-digest injection (`ERR_IDEMPOTENCY_PAYLOAD_CONFLICT`), `committed_source_seq`, authoritative context-version sequence, and `Applied` never regress under concurrent updates (`I-16`, `I-17`); each accepted event is reordered/compensated or durably side-pathed, with zero silent drops.
2. **`GATE-SR19-01-02`**: Cross-source clock drift (`±5 min`) has zero effect on per-source total order or `valid_time` semantics (`I-15`).
3. **`GATE-SR19-01-03`**: Boundary pruning regression verifies both (a) **default `DF-03` mode** (`99`/`100` entries retained without pruning vs `101` entries triggering pruning down to the `100`-entry cap, including `< 24h` burst write cap pruning once a covering snapshot is verified, plus missing-snapshot fail-closed backpressure) and (b) **HA extended-floor mode** (`AND` lower bound `127` vs `128` post-prune retained versions, `OR` hard upper bound `168h` / `64 MiB` cap, and missing-snapshot fail-closed behavior with retained deltas plus bounded admission/backpressure).
4. **`GATE-SR19-01-04`**: After `ForgetFence` advancement, stale client cursors select `FALLBACK_FULL_SNAPSHOT(FORGET_FENCE_CROSSED)` and release snapshot contents only after the current applicable `ForgetFence` generation is established and enforced against those contents 100% of the time; when `authoritative_forget_fence_generation` is `UNKNOWN`/`UNAVAILABLE`, requests fail closed with `FORGET_FENCE_AUTHORITY_UNKNOWN` (denying/deferring snapshot content release until the current applicable fence is established and enforced) 100% of the time (`I-20`).
5. **`GATE-SR19-01-05`**: Delta byte ratio `>= 0.70` (aligned with `DF-03` SSOT `C_bytes(>=0.70)`) and integrity-gap injections deterministically fall back to full snapshot.
6. **`GATE-SR19-01-06`**: `docs/en/` and `docs/zh-CN/` mirrors satisfy `I-23` same-change-set bilingual coverage and `I-24` semantic/stable-identifier/decision-status/source-revision parity, plus anchor integrity checks (`GOV-DOC-001`/`GOV-DOC-002`).
