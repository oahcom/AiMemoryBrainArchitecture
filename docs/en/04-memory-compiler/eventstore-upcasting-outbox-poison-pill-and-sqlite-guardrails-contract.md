---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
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
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Normative mirror for SR15-06 (#3340); owner ratification and implementation conformance are separate evidence gates."
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "EventStore Schema Upcasting, Outbox Poison-Pill Isolation, and SQLite Production Guardrails Contract"
    canonical_scope_id: "memory-compiler/eventstore-upcasting-outbox-poison-pill-and-sqlite-guardrails-contract"
    canonical_scope_keywords:
      - "eventstore-upcasting"
      - "outbox-poison-pill"
      - "dlq-circuit-breaker"
      - "sqlite-wal-guardrails"
      - "sr15-06"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/eventstore-upcasting-outbox-poison-pill-and-sqlite-guardrails-contract.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/eventstore-upcasting-outbox-poison-pill-and-sqlite-guardrails-contract.md"
---
# EventStore Schema Upcasting, Outbox Poison-Pill Isolation, and SQLite Production Guardrails Contract
- Source: [`04-memory-compiler/eventstore-upcasting-outbox-poison-pill-and-sqlite-guardrails-contract.md`](../../../04-memory-compiler/eventstore-upcasting-outbox-poison-pill-and-sqlite-guardrails-contract.md)
- Source revision: 6ebd7478957e1ab20e2cc43e51f72375de2ce9c7
- Contract ID: `MC-SR15-06-001` (v1.0.0) | Track: `SR15-06` (`#3340`) | Suggested Owners: `Owner D` (primary) + `Owner E` (Compiler/Outbox) + `Owner A` (Roadmap/ADR Governance); Invariants: `I-03` (Deterministic Replayability), `I-19` (Fail-Safe Closure), `I-23` / `I-24` (Bilingual Semantic Parity).
## 1. Authority, Zero-Collision Delivery Boundary, and Roadmap Governance Alignment
- This document is the sole Normative SSOT for:; 1. Event-sourcing immutable envelope and pure-function schema upcasting (`EventEnvelopeV1` and `v -> v+1` upcaster chains);; 2. Transactional Outbox poison-pill fast isolation (`POISON_*`) and DLQ replay-storm circuit breaking;; 3. Production SQLite WAL size, read-snapshot TTL, lock-contention (`SQLITE_BUSY_SNAPSHOT(517)`), async WAL replication RPO/split-brain fencing, and disk-exhaustion (`SQLITE_FULL`) guardrails.
### 1.1 Exclusive Cross-Layer Threshold Authority
- This contract holds exclusive authority over the production WAL and lock thresholds (`64 MiB` soft / `256 MiB` hard WAL ceiling, `max_read_snapshot_ttl = 30s`, `PRAGMA busy_timeout = 5000`, and `SQLITE_BUSY_SNAPSHOT(517)` full `ROLLBACK` + retry from `BEGIN IMMEDIATE`), which `[SR15-01]` and `[SR15-04]` MUST consume without redefining local divergent defaults.
### 1.2 Roadmap `CANDIDATE` Governance Ruling and Stage 1–5 ↔ Phase 1/2 Mapping
- Per `ARCHITECTURE_ROADMAP.md` (L383/L756), no `CANDIDATE` technology may be represented as an approved Phase 1 mandate. Any asynchronous WAL PITR replication mechanism (including Litestream v0.5) MUST be classified strictly as `PROPOSED/CANDIDATE` pending explicit Owner ratification; legacy wording in `13-engineering-decisions/adr/ADR-TEC-002.md` L34 treating Litestream v0.5 as an adopted Phase 1 mandate is non-normative and superseded by this ruling.
- Stage 1 | Delivery Phase=Phase 1 | Scope Alignment=Local single-writer EventStore, pure upcasting chain, Outbox poison-pill isolation, and SQLite production guardrails; Stage 2 | Delivery Phase=Phase 1 | Scope Alignment=Transactional Outbox delivery, deterministic replay verification, and DLQ circuit-breaker enforcement; Stage 3 | Delivery Phase=Phase 1 → Phase 2 Boundary | Scope Alignment=Optional `PROPOSED/CANDIDATE` async WAL replication with explicit RPO + `writer_lease_epoch` single-writer fence; Stage 4 | Delivery Phase=Phase 2 | Scope Alignment=Multi-node read-replica / standby promotion under strict generational lease fencing; Stage 5 | Delivery Phase=Phase 2+ | Scope Alignment=Full chaos-verified disaster recovery and cross-version long-horizon replay certification
### 1.3 Zero-Collision Cross-Reference Deferral
- To preserve zero file overlap with concurrent in-flight PRs on `release/2026-12-10`, back-pointer and index edits to hotspot files are intentionally staged out of this standalone contract:; `13-engineering-decisions/adr/ADR-TEC-001.md` / `ADR-TEC-002.md` (coordinated with `#3453`);; `ARCHITECTURE_ROADMAP.md` §8 and `13-engineering-decisions/decision-register.md` (coordinated with `#3379`);; `04-memory-compiler/compiler-state-and-producer-admission.md` (coordinated with `#3060`).
## 2. Pure-Function Event Sourcing Schema Upcasting Contract
- Historical events committed to the EventStore are strictly immutable; in-place rewriting or destructive migration of committed event logs is strictly prohibited (`I-03`).
### 2.1 Immutable Envelope (`EventEnvelopeV1`)
- Every persisted event record MUST conform to `EventEnvelopeV1`:
- `event_id` | Type=Stable typed ID | Normative Constraint=Globally unique within partition; immutable after commit.; `event_type` | Type=Registered UTF-8 identifier | Normative Constraint=Closed registry key; unknown types fail closed.; `schema_version` | Type=Positive integer (`>= 1`) | Normative Constraint=Exact schema revision written by producer; never mutated in place.; `payload` | Type=Immutable canonical bytes/JSON | Normative Constraint=Exact serialized event body at `schema_version`.; `upcaster_registry_digest` | Type=Lowercase SHA-256 hex | Normative Constraint=Digest of the active upcaster registry graph pinned at replay/verification time.
### 2.2 Pure Upcaster Chain Rules
- 1. **Strict Purity**: Every upcaster `U_{v -> v+1}(payload) -> payload'` MUST be a deterministic pure function with zero I/O, zero network/storage reads, zero wall-clock calls, and zero non-deterministic randomness.; 2. **Sequential Chaining**: Cross-version replay from `v_src` to `v_target` (`v_src < v_target`) MUST execute strictly step-by-step `v_src -> v_src+1 -> ... -> v_target`. Skipping intermediate versions without an explicitly registered lossless transform is forbidden.; 3. **Fail-Closed Unknown Version Handling**: If any `(event_type, schema_version)` lacks a registered upcaster path to `v_target` (including future/unknown versions such as `v99`), the EventStore MUST return `UPCAST_UNSUPPORTED` and halt replay Fail-Closed (`I-19`). Silent field dropping, implicit default fabrication, or lossy coercion is strictly prohibited.
## 3. Outbox Poison-Pill Fast Isolation and DLQ Replay-Storm Circuit Breaker
### 3.1 Transient vs. Poison-Pill (`POISON_*`) Classification
- Outbox dispatchers MUST distinguish retryable transient faults (e.g., temporary lock contention, downstream timeout) from non-recoverable poison pills (`POISON_*`, including permanent schema validation failure, malformed canonical payload, or contract invariant violation):; Any Outbox record failing with a `POISON_*` error MUST transition to the Dead-Letter Queue (DLQ) immediately on `attempt = 1`.; Exponential backoff retries or repeated redelivery attempts on `POISON_*` records are strictly prohibited.
### 3.2 DLQ Replay Quota and Circuit-Breaker State Machine
- Bulk DLQ replay MUST NOT starve or destabilize live writes (`I-19`):; 1. **Dual-Bound Replay Rate Quota**: DLQ replay MUST satisfy BOTH `replay_rate <= 20%` of live write throughput quota AND `replay_rate <= 20 items/s` absolute ceiling.; 2. **Sliding-Window Circuit Breaker**:; `CLOSED -> OPEN`: When the sliding-window DLQ replay error rate reaches `>= 30%`, the circuit breaker MUST trip to `OPEN` and immediately halt DLQ replay.; `OPEN -> HALF_OPEN`: After the configured cooldown interval elapses, the breaker transitions to `HALF_OPEN` and permits strictly `1-canary` probe item.; `HALF_OPEN -> CLOSED | OPEN`: If the `1-canary` probe succeeds, the breaker returns to `CLOSED` under the dual-bound quota; if it fails, the breaker immediately returns to `OPEN` and resets cooldown.; 3. **Main Write Path Isolation**: During active DLQ replay and fault injection, normal live write path p99 latency degradation MUST remain `< 10%`.
## 4. Four SQLite Production Incident Hard Guardrails
### 4.1 Guardrail 1 — WAL Bloat Prevention
- Default pragmas and limits: `PRAGMA wal_autocheckpoint = 1000` (~4 MiB at 4 KiB pages), `PRAGMA journal_size_limit = 67108864` (`64 MiB`), and `max_read_snapshot_ttl = 30s`.; Read transactions pinned beyond `max_read_snapshot_ttl = 30s` MUST be interrupted/reclaimed so checkpointing cannot be indefinitely blocked.; **Soft Threshold (`wal_bytes >= 64 MiB`)**: Emit high-severity operational alert and trigger immediate forced `PASSIVE`/`RESTART` checkpoint sweep.; **Hard Circuit Breaker (`wal_bytes >= 256 MiB`)**: Reject all new non-safety writes Fail-Closed until WAL size drops below `64 MiB`; safety-critical forget/erasure metadata and checkpoint reclamation remain permitted.
### 4.2 Guardrail 2 — Lock Contention and `SQLITE_BUSY_SNAPSHOT(517)` Deadlock Prevention
- All SQLite connections MUST configure `PRAGMA busy_timeout = 5000` (5000 ms).; Write transactions SHOULD begin with `BEGIN IMMEDIATE` to avoid read-to-write lock upgrade deadlocks.; Whenever `SQLITE_BUSY_SNAPSHOT` (extended error code `517`) is returned, the caller MUST NOT continue writing or wait in place under `busy_timeout`; it MUST execute a full `ROLLBACK` and retry the entire transaction from `BEGIN IMMEDIATE` within its bounded retry budget.
### 4.3 Guardrail 3 — Async WAL Replication RPO and Split-Brain Lease Fence
- Any `PROPOSED/CANDIDATE` asynchronous WAL replication mechanism (such as Litestream) has non-zero RPO (`RPO > 0`) and supports strictly one active writer per WAL.; Deployments enabling a `CANDIDATE` async replicator MUST declare explicit RPO targets: `10s` under normal operation and `60s` under degraded replication.; **Single-Writer Generational Lease Fence (`writer_lease_epoch`)**: Every writer MUST hold a monotonically increasing `writer_lease_epoch` persisted and verified on commit; any write carrying a stale `writer_lease_epoch` MUST be rejected Fail-Closed. Dual-primary concurrent writes to the same SQLite WAL are strictly prohibited.
### 4.4 Guardrail 4 — Disk Exhaustion (`SQLITE_FULL`) and Startup Loop Prevention
- When available filesystem free space drops `< 10%` OR SQLite returns `SQLITE_FULL`, the storage engine MUST immediately transition to `READ_ONLY_DEGRADED`.; In `READ_ONLY_DEGRADED`, all normal memory/event writes are rejected Fail-Closed; only local space-reclamation and mandatory forget/erasure metadata cleanup paths are permitted, eliminating WAL-full startup crash loops.
## 5. Falsifiable Chaos and Stress CI Gates
- `Gate-SR15-06-A` | Scenario & Injection=Replay historical `v1 -> v3` event corpus twice independently; inject unknown `v99` event | Pass / Fail Criterion=Independent replay state hashes are 100% identical; `v99` returns `UPCAST_UNSUPPORTED` 100% (0 silent drops).; `Gate-SR15-06-B` | Scenario & Injection=Inject 10% `POISON_*` payloads into Outbox; inject 40% downstream failure rate during DLQ replay | Pass / Fail Criterion=100% of `POISON_*` items enter DLQ on `attempt = 1`; DLQ breaker trips `OPEN` at `>= 30%` error rate (`1-canary` in `HALF_OPEN`); live write p99 latency degradation `< 10%`.; `Gate-SR15-06-C` | Scenario & Injection=Inject (1) pinned reader driving WAL `> 64/256 MiB`, (2) concurrent `DEFERRED` upgrade triggering `SQLITE_BUSY_SNAPSHOT(517)`, (3) stale `writer_lease_epoch` split-brain write, (4) full small partition triggering `SQLITE_FULL` | Pass / Fail Criterion=All 4 faults 100% trigger expected checkpoint/hard-breaker, full `ROLLBACK` + `BEGIN IMMEDIATE` retry, stale-epoch Fail-Closed rejection, and `READ_ONLY_DEGRADED`; 0 database corruption after restart.
## 6. Authoritative Primary References
- 1. Greg Young, *Versioning in an Event Sourced System*: `https://leanpub.com/esversioning`; 2. Microsoft Azure Architecture Center, *Event Sourcing Pattern*: `https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing`; 3. Chris Richardson, *Transactional Outbox Pattern*: `https://microservices.io/patterns/data/transactional-outbox.html`; 4. SQLite Official Documentation, *Result and Error Codes (`SQLITE_BUSY`, `SQLITE_BUSY_SNAPSHOT`, `SQLITE_FULL`)*: `https://www.sqlite.org/rescode.html`; 5. Litestream Documentation, *How It Works* & *Configuration Reference*: `https://litestream.io/how-it-works/` and `https://litestream.io/reference/config/`; 6. Production Postmortem, *Resolving Ignition Gateway `SQLITE_FULL` Error on Startup*: `https://industrialmonitordirect.com/blogs/knowledgebase/resolving-ignition-gateway-sqlite-full-error-on-startup`
