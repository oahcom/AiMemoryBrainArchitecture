---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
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
      last_verification_note: "English mirror for #3439 (PR #3593); verified against root blob 109840932a8aa00bdb79df4b6a9b7c5155498016."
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "01-system-architecture/dual-plane-backpressure-and-latency-isolation-contract.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/dual-plane-backpressure-and-latency-isolation-contract.md"
---

- Source: [01-system-architecture/dual-plane-backpressure-and-latency-isolation-contract.md](../../../01-system-architecture/dual-plane-backpressure-and-latency-isolation-contract.md)
- Source revision: 109840932a8aa00bdb79df4b6a9b7c5155498016

# Dual-Plane Topology Isolation, Backpressure Signal & Read P99 Amplification Isolation Contract (SR18-01)

## 1. Scope, Owners, Invariants & Cross-Layer Alignment
- **Scope**: Closes the engineering contract gaps in `01-system-architecture/data-flows.md` for `#3439` (`SR18-01`): tiered Write/Read plane isolation, hard write-backlog caps with canonical `BackpressureSignal`, and adaptive read concurrency control. Orthogonal to `#3377`, `#3414`, and `#3419`.
- **Owners**: Primary `Owner A` (System Architecture / Release Governance); Co-Owners `Owner F` (Memory Runtime), `Owner G` (Storage / Context), `Owner D` (Memory Brain / ForgetFence).
- **Invariants**: Enforces `I-01`, `I-13` (zero Scope relaxation under backpressure/degradation), `I-16` (idempotent retry/backoff), `I-20` (ForgetFence MUST NOT be skipped or delayed under backpressure), `I-22`, and `I-23`/`I-24`.
- **Cross-Layer Alignment & Stage-2 Deferral**:
  - **`SR18-04` Read Snapshot Alignment**: `max_read_snapshot_ms <= 2 * B_read_p99` (reference baseline `<= 300 ms`) governs the **Interactive Read Plane**; non-interactive/batch read snapshots remain bounded by `SR18-04`'s `max_read_snapshot_age_ms = 30_000 ms` log-truncation starvation hard eviction.
  - **`SR18-06` Amplification Alignment**: `read_p99_amplification <= 1.50x` (`1.35x` alert) applies to external `10x` batch write bursts; background index Vacuum obeys `SR18-06`'s stricter budget (`CPU <= 20%`, read P99 `<= 1.15x`).
  - Stage-2 back-pointer insertion into `01-system-architecture/data-flows.md` is deferred until overlapping Open PRs merge.

## 2. Tiered Isolation Topology (`IsolationTopologyTier`)
- `TIER_0_LOGICAL_QUEUE`: Default lightweight mode; shared process/pool separated by logical priority queues.
- `TIER_1_POOL_AND_IO_ISOLATION`: Triggered when `read_p99_amplification > 1.35x` or `wal_checkpoint_lag > 256 MiB` persists for `60 s`; mandates dedicated read/write connection pools and low-priority background write IO throttling.
- `TIER_2_PHYSICAL_PROCESS_SPLIT`: Triggered when `read_p99_amplification > 1.50x` accompanied by CPU `runq` delay `> 10 ms` or write stall rate `> 2%`; mandates physical process/container-level read/write separation.

## 3. Admission Decision, Backpressure Signal & Write Backlog Caps
- **`AdmissionDecision` & `BackpressureSignal` Required Fields**: `decision` (`ACCEPT | DEGRADE_L1 | DEGRADE_L2 | SHED`), `retry_after_ms`, `queue_depth_ratio`, `sojourn_time_p95_ms`, `shed_reason` (`NONE | WRITE_BACKLOG_HARD_CAP | READ_CONCURRENCY_LIMIT | CODEL_SOJOURN_EXCEEDED | WAL_CHECKPOINT_LAG`), and `active_isolation_tier`.
  - **Decision-to-Reason & Retry Coupling**: `ACCEPT` MUST set `shed_reason = NONE` and `retry_after_ms = 0`; `DEGRADE_L1` and `DEGRADE_L2` MUST set a non-`NONE` `shed_reason` with `retry_after_ms >= 0` (`0` for immediate degraded execution, `> 0` when advising paced retry); `SHED` MUST set a non-`NONE` `shed_reason` and `retry_after_ms > 0`.
- **Write-Plane Hard Caps & Watermarks**:
  - Persistent write backlog cap: `<= 25%` free disk space (reference cap `512 MiB`); in-memory write buffer cap: `<= 64 MiB`.
  - Watermarks: `0.70` (alert + throttle background tasks), `0.90` (reject non-critical batch writes with `retry_after_ms`), `1.00` (hard-shed all non-forget writes while strictly preserving `I-20` Forget and security metadata lanes).

## 4. Read-Plane Adaptive Concurrency & Tiered Degradation
- **Adaptive Control**: Uses `Gradient2` concurrency limiting paired with CoDel active queue management (`TARGET = min(5 ms, 0.10 * B_read_p95)`, `INTERVAL = 100 ms`) and interactive snapshot cap `max_read_snapshot_ms <= 2 * B_read_p99`.
- **Tiered Degradation**: `DEGRADE_L1` trims reranking and multi-branch recall depth; `DEGRADE_L2` returns minimal fast lexical recall. Neither tier MAY weaken `I-13` Scope enforcement or `I-20` ForgetFence filtering.

## 5. Falsifiable Verification Gates (`GATE-SR-DF-01..06`)
| Gate ID | Scenario | Pass Criterion |
| --- | --- | --- |
| `GATE-SR-DF-01` | External `10x` batch write burst | Interactive read P99 amplification `<= 1.50x`; exceeding `1.35x` MUST emit topology-upgrade alert. |
| `GATE-SR-DF-02` | Normal + write backlog at `0.70` / `0.90` / `1.00` across `ACCEPT` / `DEGRADE_L1` / `DEGRADE_L2` / `SHED` | `100%` `BackpressureSignal` field completeness and `decision`/`shed_reason`/`retry_after_ms` coupling invariants across all 4 decisions; at `1.00`, normal writes return `SHED` (`shed_reason != NONE`, `retry_after_ms > 0`) while `I-20` Forget passes `100%`. |
| `GATE-SR-DF-03` | Interactive read snapshot exceeding `2 * B_read_p99` | Timeout abort + metric emission triggered; `0` long read transactions stalling log-truncation checkpoint. |
| `GATE-SR-DF-04` | `5x` read concurrency burst under `Gradient2` + CoDel | Queue sojourn P95 stays `<= 2 * TARGET` with zero cascading collapse. |
| `GATE-SR-DF-05` | `DEGRADE_L1`/`L2` drill with cross-scope & forgotten fixtures | `0` `I-13` Scope leakage and `0` `I-20` forgotten-memory leakage. |
| `GATE-SR-DF-06` | Bilingual mirror structural & field parity | `100%` section, field-name, and gate-ID parity across `docs/en/` and `docs/zh-CN/` (`I-23`/`I-24`). |
