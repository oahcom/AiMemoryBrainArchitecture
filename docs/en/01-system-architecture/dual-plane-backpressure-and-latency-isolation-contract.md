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
      last_verification_note: "English mirror for #3439 (PR #3593); verified against root blob 64036f2c193706e71789d22f017c7a6d9d54b5e5."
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
- Source revision: f017e7610a8adce0beb14e03a201615b8ff50c11

# Dual-Plane Topology Isolation, Backpressure Signal & Read P99 Amplification Isolation Contract (SR18-01)

## 1. Scope, Owners, Invariants & Cross-Layer Alignment
- **Scope**: Closes the engineering contract gaps in `01-system-architecture/data-flows.md` for `#3439` (`SR18-01`): tiered Write/Read plane isolation, hard write-backlog caps with canonical `BackpressureSignal`, and adaptive read concurrency control. Orthogonal to `#3377`, `#3414`, and `#3419`.
- **Owners**: Primary `Owner A` (System Architecture / Release Governance); Co-Owners `Owner F` (Memory Runtime), `Owner G` (Storage / Context), `Owner D` (Memory Brain / ForgetFence).
- **Invariants**: Enforces `I-01`, `I-13` (zero Scope relaxation under backpressure/degradation), `I-16` (idempotent retry/backoff), `I-20` (ForgetFence MUST NOT be skipped or delayed under backpressure), `I-22`, and `I-23`/`I-24`.
- **Baseline Measurement Protocol**: After a dedicated warm-up period (`>= 60 s`) reaches steady state, `B_read_p99` and `B_read_p95` MUST be sampled over a subsequent `5 min` steady-state measurement window with `0` concurrent background write bursts under a fixed representative interactive read query mix (`>= 1_000` samples); `read_p99_amplification = P99_under_load / B_read_p99`.
- **Cross-Layer Alignment & Stage-2 Deferral**:
  - **`SR18-04` Read Snapshot Alignment**: `max_read_snapshot_ms <= 2 * B_read_p99` (reference baseline `<= 300 ms`) governs the **Interactive Read Plane**; non-interactive/batch read snapshots remain bounded by `SR18-04`'s `max_read_snapshot_age_ms = 30_000 ms` log-truncation starvation hard eviction.
  - **`SR18-06` Amplification Alignment**: `read_p99_amplification <= 1.50x` (`1.35x` alert) applies to external `10x` batch write bursts; background index Vacuum obeys `SR18-06`'s stricter budget (`CPU <= 20%`, read P99 `<= 1.15x`).
  - Stage-2 back-pointer insertion into `01-system-architecture/data-flows.md` is deferred until overlapping Open PRs merge.

## 2. Tiered Isolation Topology (`IsolationTopologyTier`)
- `TIER_0_LOGICAL_QUEUE`: Default lightweight mode; shared process/pool separated by logical priority queues.
- `TIER_1_POOL_AND_IO_ISOLATION`: Triggered when `read_p99_amplification > 1.35x` or `wal_checkpoint_lag > 256 MiB` persists for `60 s`; mandates dedicated read/write connection pools and low-priority background write IO throttling.
- `TIER_2_PHYSICAL_PROCESS_SPLIT`: Triggered when `read_p99_amplification > 1.50x` accompanied by CPU `runq` delay `> 10 ms` or write stall rate `> 2%`; mandates physical process/container-level read/write separation.

## 3. Admission Decision, Backpressure Signal & Write Backlog Caps
- **`AdmissionDecision` & `BackpressureSignal` Required Fields**: `decision` (`ACCEPT | DEGRADE_L1 | DEGRADE_L2 | SHED`), `retry_after_ms`, `queue_depth_ratio`, `sojourn_time_p95_ms`, `shed_reason` (`NONE | WRITE_BACKLOG_HARD_CAP | READ_CONCURRENCY_LIMIT | CODEL_SOJOURN_EXCEEDED | WAL_CHECKPOINT_LAG | READ_P99_AMPLIFICATION`), and `active_isolation_tier`.
  - **Decision-to-Reason & Retry Coupling**: `ACCEPT` MUST set `shed_reason = NONE` and `retry_after_ms = 0`; `DEGRADE_L1` and `DEGRADE_L2` MUST set a non-`NONE` `shed_reason` with `retry_after_ms >= 0` (`0` for immediate degraded execution, `> 0` when advising paced retry); `SHED` MUST set a non-`NONE` `shed_reason` and `retry_after_ms > 0`.
- **Write-Plane Hard Caps & Capacity Normalization**:
  - Persistent write backlog cap: `persistent_backlog_cap_bytes = min(0.25 * free_disk_bytes, 512 MiB)` (reference cap `512 MiB`); in-memory write buffer cap: `mem_buffer_cap_bytes = 64 MiB`.
  - Normalized ratio: if `persistent_backlog_cap_bytes == 0` (i.e., `free_disk_bytes == 0`), `queue_depth_ratio` MUST fail closed to `1.00` without division; otherwise `queue_depth_ratio = clamp(max(mem_write_buffer_bytes / mem_buffer_cap_bytes, persistent_write_backlog_bytes / persistent_backlog_cap_bytes), 0.0, 1.0)`.
- **Read-Plane Concurrency Limit (`hard_limit`)**:
  - `hard_limit = clamp(active_gradient2_limit, min_concurrency_limit, max_concurrency_limit)` per read worker instance (reference defaults: `min_concurrency_limit = 4`, `max_concurrency_limit = 256`), where `active_gradient2_limit` is the live limit computed by the Section 4 `Gradient2` controller.
- **Exempt Critical Write Lanes (`I-20` Forget & Security Metadata Lanes)**:
  - **Operation Taxonomy**: `security metadata lanes` are strictly limited to `I-13` Scope/ACL policy and revocation updates, cryptographic key rotation/sealing records, `I-20` ForgetFence state/tombstone metadata, and tamper-evident security audit log appends.
  - **Authoritative Classification & Anti-Spoofing**: Lane membership MUST be assigned exclusively by the trusted server-side policy enforcement point (PEP) / authoritative security layer after principal authentication and authorization; caller-supplied headers, labels, or priority flags claiming exemption MUST be ignored and evaluated as normal writes subject to standard shedding.
  - **Reserved Bounded Capacity Pool**: Both `I-20` Forget and authenticated `security metadata lanes` MUST draw from a dedicated, pre-allocated bounded durable admission pool (`critical_lane_reserved_bytes`, reference default `16 MiB`, carved outside general `persistent_backlog_cap_bytes` and `mem_buffer_cap_bytes` budgets) so normal write backlog pressure at `queue_depth_ratio >= 1.00` cannot starve exempt lanes.
  - **Exhaustion Fail-Closed Semantics**: When `critical_lane_reserved_bytes` is exhausted or physical storage cannot accept durable writes (`free_disk_bytes == 0` with no remaining pre-allocated reserved space), the runtime MUST fail closed: continue shedding all non-exempt writes (`SHED`, `WRITE_BACKLOG_HARD_CAP`), trip a critical storage-exhaustion circuit breaker and alert, and reject further exempt writes explicitly (`HTTP 503 Service Unavailable` / gRPC `UNAVAILABLE`, `CRITICAL_LANE_CAPACITY_EXHAUSTED`) while preserving deterministic security state rather than silently dropping writes or relaxing `I-13`/`I-20`.
- **Deterministic 4-State Admission Matrix & Joint Arbitration** (evaluated in two steps: first select the highest-severity `decision` across all fired triggers using `SHED > DEGRADE_L2 > DEGRADE_L1 > ACCEPT`; second select the highest-precedence `shed_reason` exclusively from the triggers that produced that winning `decision`; authenticated `I-20` Forget and `security metadata lanes` MUST bypass general write shedding within their dedicated `critical_lane_reserved_bytes` pool and fail closed upon reserved-pool exhaustion):
  - **Write Plane**:
    - `queue_depth_ratio >= 1.00`: `SHED` (`WRITE_BACKLOG_HARD_CAP`, `retry_after_ms > 0`) for all writes except PEP-authenticated `I-20` Forget and `security metadata lanes` (admitted via `critical_lane_reserved_bytes`; fail closed with `HTTP 503` / `UNAVAILABLE` if reserved capacity or durable storage is exhausted).
    - `0.90 <= queue_depth_ratio < 1.00`: `SHED` (`WRITE_BACKLOG_HARD_CAP`, `retry_after_ms > 0`) for non-critical batch writes; `DEGRADE_L1` (`WRITE_BACKLOG_HARD_CAP`, `retry_after_ms >= 0`) for foreground interactive writes.
    - `0.70 <= queue_depth_ratio < 0.90`: `DEGRADE_L1` (`WRITE_BACKLOG_HARD_CAP`, `retry_after_ms = 0`) with alert and background task throttling.
    - `wal_checkpoint_lag > 256 MiB` while `queue_depth_ratio < 0.90`: `DEGRADE_L1` (`WAL_CHECKPOINT_LAG`, `retry_after_ms >= 0`).
    - `queue_depth_ratio < 0.70` and `wal_checkpoint_lag <= 256 MiB`: `ACCEPT` (`NONE`, `retry_after_ms = 0`).
  - **Read Plane**:
    - `sojourn_time_p95_ms > 2 * TARGET`: `SHED` (`CODEL_SOJOURN_EXCEEDED`, `retry_after_ms > 0`).
    - `read_concurrency > hard_limit`: `SHED` (`READ_CONCURRENCY_LIMIT`, `retry_after_ms > 0`); `read_concurrency == hard_limit` stays admitted unless another trigger fires.
    - `TARGET < sojourn_time_p95_ms <= 2 * TARGET`: `DEGRADE_L2` (`CODEL_SOJOURN_EXCEEDED`, `retry_after_ms >= 0`).
    - `read_p99_amplification > 1.50x`: `DEGRADE_L2` (`READ_P99_AMPLIFICATION`, `retry_after_ms >= 0`).
    - `1.35x < read_p99_amplification <= 1.50x`: `DEGRADE_L1` (`READ_P99_AMPLIFICATION`, `retry_after_ms = 0`).
    - `queue_depth_ratio >= 0.90` (including `1.00`, severe shared-pool pressure): `DEGRADE_L2` (`WRITE_BACKLOG_HARD_CAP`, `retry_after_ms >= 0`); interactive reads are degraded rather than shed solely for write backlog.
    - `0.70 <= queue_depth_ratio < 0.90` (shared-pool pressure): `DEGRADE_L1` (`WRITE_BACKLOG_HARD_CAP`, `retry_after_ms = 0`).
    - Otherwise (`sojourn_time_p95_ms <= TARGET`, `read_concurrency <= hard_limit`, `read_p99_amplification <= 1.35x`, `queue_depth_ratio < 0.70`): `ACCEPT` (`NONE`, `retry_after_ms = 0`).
  - **Reason Precedence (within the winning `decision` tier)**: `WRITE_BACKLOG_HARD_CAP > WAL_CHECKPOINT_LAG > CODEL_SOJOURN_EXCEEDED > READ_CONCURRENCY_LIMIT > READ_P99_AMPLIFICATION > NONE`.
- **Transport / API Error Mapping**:
  - `ACCEPT`: HTTP `200` / gRPC `OK` (normal execution).
  - `DEGRADE_L1` / `DEGRADE_L2`: HTTP `200` / gRPC `OK` with `X-AIMBA-Degrade-Level` (`L1` / `L2`) and attached `BackpressureSignal` metadata (callers MUST honor `retry_after_ms` when `> 0`).
  - `SHED`: HTTP `429 Too Many Requests` / gRPC `RESOURCE_EXHAUSTED` with HTTP `Retry-After = max(1, ceil(retry_after_ms / 1000))` seconds and full `BackpressureSignal` payload (callers MUST apply `I-16` idempotent jittered backoff).
  - **Exempt-Lane Reserved-Capacity Exhaustion**: HTTP `503 Service Unavailable` / gRPC `UNAVAILABLE` with error code `CRITICAL_LANE_CAPACITY_EXHAUSTED` and critical storage-exhaustion circuit-breaker alert (fail-closed, zero silent drops).

## 4. Read-Plane Adaptive Concurrency & Tiered Degradation
- **Adaptive Control**: Uses `Gradient2` concurrency limiting (`active_gradient2_limit` bounded by `[min_concurrency_limit, max_concurrency_limit]`) paired with CoDel active queue management (`TARGET = min(5 ms, 0.10 * B_read_p95)`, `INTERVAL = 100 ms`) and interactive snapshot cap `max_read_snapshot_ms <= 2 * B_read_p99`.
- **Tiered Degradation**: `DEGRADE_L1` trims reranking and multi-branch recall depth; `DEGRADE_L2` returns minimal fast lexical recall. Degradation tiers MUST NOT weaken `I-13` Scope enforcement or `I-20` ForgetFence filtering.

## 5. Falsifiable Verification Gates (`GATE-SR-DF-01..06`)
| Gate ID | Scenario | Pass Criterion |
| --- | --- | --- |
| `GATE-SR-DF-01` | External `10x` batch write burst | Interactive read P99 amplification `<= 1.50x` against `5 min` steady-state `B_read_p99`; exceeding `1.35x` MUST emit topology-upgrade alert. |
| `GATE-SR-DF-02` | Full deterministic boundary & joint-arbitration matrix: `queue_depth_ratio` at `0.69` / `0.70` / `0.90` (foreground interactive vs non-critical batch) / `1.00`; `sojourn_time_p95_ms` at `<= TARGET` / `(TARGET, 2 * TARGET]` / `> 2 * TARGET`; `read_concurrency` at `== hard_limit` vs `> hard_limit`; `read_p99_amplification` at `1.35x` / `> 1.35x` / `1.50x` / `> 1.50x`; read-plane `queue_depth_ratio >= 0.90` (including `1.00`) without read `SHED` triggers; and simultaneous dual-plane triggers: (a) asymmetric `queue_depth_ratio = 0.80` (`DEGRADE_L1`) + `sojourn_time_p95_ms > 2 * TARGET` (`SHED`), and (b) simultaneous `SHED` tie-break `queue_depth_ratio = 1.00` (`SHED`) + `sojourn_time_p95_ms > 2 * TARGET` (`SHED`) | `100%` exact `(decision, shed_reason, status_code)` match and Section 3 `retry_after_ms` bound compliance (`= 0` for `ACCEPT`, `>= 0` for `DEGRADE_L1`/`DEGRADE_L2`, `> 0` for `SHED`) against Section 3 matrix, plus `free_disk_bytes = 0` fail-closed `queue_depth_ratio = 1.00` check, read-plane `queue_depth_ratio >= 0.90` returning `DEGRADE_L2` (`WRITE_BACKLOG_HARD_CAP`, `retry_after_ms >= 0`), winning-decision joint arbitration (scenario (a): `SHED` paired with `CODEL_SOJOURN_EXCEEDED`, never a lower-tier trigger; scenario (b): simultaneous `SHED` tie-break paired with `WRITE_BACKLOG_HARD_CAP` per reason precedence), and coupling invariants across `ACCEPT` / `DEGRADE_L1` / `DEGRADE_L2` / `SHED`; at `0.90`, batch writes return `SHED` while foreground interactive writes return `DEGRADE_L1`; at `1.00` (with reserved pool available), writes outside PEP-authenticated `I-20` Forget and `security metadata lanes`—including negative-test callers attempting to spoof exemption headers/labels without PEP authorization—return `SHED` (`HTTP 429` / `RESOURCE_EXHAUSTED`, `shed_reason = WRITE_BACKLOG_HARD_CAP`, `retry_after_ms > 0`) while PEP-authenticated `I-20` Forget and `security metadata lanes` pass `100%`; in the reserved-capacity / zero-disk exhaustion negative test, non-exempt writes remain `SHED` and exempt writes fail closed with `HTTP 503` / `UNAVAILABLE` (`CRITICAL_LANE_CAPACITY_EXHAUSTED`), circuit-breaker alert emission, and `0` silent drops or `I-13`/`I-20` relaxation. |
| `GATE-SR-DF-03` | Interactive read snapshot exceeding `2 * B_read_p99` | Timeout abort + metric emission triggered; `0` long read transactions stalling log-truncation checkpoint. |
| `GATE-SR-DF-04` | `5x` read concurrency burst under `Gradient2` + CoDel | Queue sojourn P95 stays `<= 2 * TARGET` with zero cascading collapse. |
| `GATE-SR-DF-05` | `DEGRADE_L1`/`L2` drill with cross-scope & forgotten fixtures | `0` `I-13` Scope leakage and `0` `I-20` forgotten-memory leakage. |
| `GATE-SR-DF-06` | Bilingual mirror structural & field parity | `100%` section, field-name, and gate-ID parity across `docs/en/` and `docs/zh-CN/` (`I-23`/`I-24`). |
