---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# ADR-TEC-009: Local Deployment Topology and Seven Hexagonal Evolution Ports

- **Status**: `PROPOSED` (candidate only; pending independent Owner review and freeze sign-off; authoring implies neither approval nor implementation)
- **Related Issue**: `#3142`, `#1865`, `#3373`; register §6
- **Bilingual Counterpart**: [ADR-TEC-009.md](./ADR-TEC-009.md) (Shape-3 co-located 1:1 bilingual pair; `document_metadata.bilingual_counterpart` remains `null` per GOV-DOC-002 DM-12 until `docs/{en,zh-CN}/` mirrors are established)

## Context

Architecture must run reliably on a single host with zero external services while enabling Phase 2 substitution of distributed storage, external retrieval, and independent policy planes without rewriting core domain logic. Merely naming seven ports is insufficient to prevent cross-layer leakage and transaction-boundary drift; without a strongly typed 7-field boundary contract, unified transaction ownership (Application Unit of Work), monotonic deadline/cancellation propagation, and staged cutover gates, evolving from a local monolith to cloud-native deployments risks hidden coupling, cascading timeouts, and contract regressions.

## Decision

Proposes seven hexagonal ports and their strongly typed boundary contracts for Owner review in the Local-First to Cloud-Native evolution; the Phase 1 candidate topology (`CANDIDATE`) uses a local modular monolith plus an optional isolated inference worker spanning all seven ports: `ActorContext/PolicyGate`, `AdmissionJournal`, `CanonicalStore + ProjectionOwner`, `MemoryCompiler/ModelProvider`, `RetrievalChannel/ContextAssembler`, `AuditAndErasureLedger`, and `StatelessProtocolAdapter`.

### 1. Cross-Port Invariants and Five-Class Standard Error Taxonomy

1. **Transaction Ownership (`tx_ownership`)**: Transaction boundaries and the lifecycle (begin, commit, rollback) of `TxContext` (defined in `ADR-TEC-001`) belong exclusively to the **Application UoW (Unit of Work)**; inbound adapters and non-storage outbound ports are prohibited from implicitly starting or committing cross-port physical transactions. Persistence ports act strictly as controlled participants joining the caller-supplied `TxContext`.
2. **Monotonic Budget and Cooperative Cancellation (`remaining_budget_ms` & `cancel_token`)**: Every cross-port invocation must propagate a monotonically decreasing `remaining_budget_ms` and `cancel_token`; downstream ports must subtract elapsed time before forwarding or retrying and must never reset or extend upstream budgets. Upon cancellation or `remaining_budget_ms == 0`, execution must abort promptly and release locks/connections.
3. **Five-Class Standard Error Taxonomy (`error_taxonomy`)**: All port errors must normalize into the following five closed variants; leaking raw driver exceptions across port boundaries is prohibited:
   - `AUTHZ_DENIED`: Authorization, scope, or policy denial (fail-closed, non-retryable).
   - `VALIDATION_INVALID`: Schema, argument, or contract precondition violation (non-retryable).
   - `CONFLICT_RETRYABLE`: Serialization conflict (e.g. `40001`/`40P01`/`517`) or transient lease/fence contention (idempotently retryable by the UoW within `remaining_budget_ms`).
   - `DEPENDENCY_UNAVAILABLE`: Downstream timeout, `OPEN` circuit breaker, backpressure rejection, or unreachable dependency (controlled backoff or explicit degradation).
   - `INVARIANT_FATAL`: Unrecoverable invariant breach, corruption, or poison error (immediate fail-closed with audit logging; silent degradation forbidden).

### 2. Seven-Field Strongly Typed Boundary Contracts for All Seven Hexagonal Ports

| Port Name | `direction` | Request / Response Schema Boundary | `tx_ownership` | `remaining_budget_ms` & `cancel_token` | `error_taxonomy` Coverage | `idempotency_contract` | `backpressure_policy` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `ActorContext/PolicyGate` | Driven (Outbound) | Req: `PolicyEvalRequest(actor_ctx, scope, action, resource_ref)` / Resp: `PolicyDecision(allow\|deny, decision_id, obligations, ttl_ms)` | No physical transaction ownership (invoked by Application UoW outside or prior to DB transactions; read-only, zero write side effects) | Propagates remaining budget and `cancel_token`; timeouts always fail closed as deny | `AUTHZ_DENIED`, `VALIDATION_INVALID`, `DEPENDENCY_UNAVAILABLE`, `INVARIANT_FATAL` | Purely idempotent and stateless for the same `(actor_ctx, resource_ref, policy_version)` | Bounded policy cache plus concurrency cap; overload fails closed immediately without bypassing authorization |
| `AdmissionJournal` | Driven (Outbound) | Req: `AdmissionAppendReq(tx_ctx, producer_id, fence_epoch, event_envelope)` / Resp: `AdmissionReceipt(commit_cursor, journal_seq, idempotent_hit)` | Controlled participant: must join the Application UoW's `TxContext(SERIALIZABLE_RW)`; self-managed transactions prohibited | Inherits `tx_ctx.tx_deadline_ms` and `cancel_token`; aborts immediately on expiry for UoW rollback | `VALIDATION_INVALID`, `CONFLICT_RETRYABLE`, `DEPENDENCY_UNAVAILABLE`, `INVARIANT_FATAL` | Strongly idempotent deduplication by `tx_ctx.idempotency_key` and `fence_epoch`; duplicate submits return the original `AdmissionReceipt` | Governed by `ADR-TEC-001` WAL 64/256 MiB and `SQLITE_FULL` breakers; rejects new non-safety writes when tripped |
| `CanonicalStore + ProjectionOwner` | Driven (Outbound) | Req: `StoreMutateReq \| StoreReadReq(tx_ctx, entity_key, version_guard)` / Resp: `StoreMutateResp(commit_cursor, new_version) \| StoreSnapshotResp` | Controlled participant: Application UoW exclusively owns transaction lifecycle; projection updates obey same-transaction or outbox eventual-consistency boundaries | Write path bounded by `tx_ctx.tx_deadline_ms`; read path additionally bounded by `max_read_snapshot_ttl = 30s` and honors `cancel_token` | `VALIDATION_INVALID`, `CONFLICT_RETRYABLE`, `DEPENDENCY_UNAVAILABLE`, `INVARIANT_FATAL` | Writes bind `idempotency_key` and `fence_epoch` against replay/split-brain; reads are naturally idempotent | Bounded read/write pool queues, WAL hard breaker, and `READ_ONLY_DEGRADED` below `< 10%` free disk space |
| `MemoryCompiler/ModelProvider` | Driven (Outbound) | Req: `CompileTaskReq(task_id, input_digest, policy_tags, budget_ms)` / Resp: `CompileArtifactResp(candidate_claims, provenance, model_meta)` | No transaction ownership (strictly prohibited inside physical DB write locks; asynchronously decoupled by Application UoW via Intent/Lease state machine) | Caps inference/compilation timeouts to remaining budget and cancels local/remote inference immediately on `cancel_token` | `VALIDATION_INVALID`, `DEPENDENCY_UNAVAILABLE`, `INVARIANT_FATAL` | Idempotent and re-entrant by `(task_id, input_digest, compiler_version)`; outputs require upstream UoW fence verification before commit | Bounded worker concurrency slots and token/time quota queues; queue saturation fails fast with `DEPENDENCY_UNAVAILABLE` |
| `RetrievalChannel/ContextAssembler` | Driven (Outbound) | Req: `RetrievalQueryReq(actor_ctx, query_spec, scope_filter, limit)` / Resp: `AssembledContextResp(items, completeness_state, provenance_refs)` | Read-only snapshot participant: accepts only Application UoW `SNAPSHOT_RO` / `SNAPSHOT_RO_DEFERRABLE` or read replicas; mutating state is prohibited | Slices multi-channel fan-out strictly within `remaining_budget_ms`; aborts pending sub-channels immediately on cancellation | `AUTHZ_DENIED`, `VALIDATION_INVALID`, `DEPENDENCY_UNAVAILABLE`, `INVARIANT_FATAL` | Pure read-only query; naturally idempotent with zero observable write side effects | Fan-out concurrency caps, per-query candidate bounds, and explicit timeout degradation (must surface completeness state; never silently truncate as complete) |
| `AuditAndErasureLedger` | Driven (Outbound) | Req: `AuditAppendReq \| ErasureFenceReq(tx_ctx, subject_ref, fence_epoch, proof_digest)` / Resp: `LedgerReceipt(ledger_seq, hash_chain_head)` | Controlled participant: joins Application UoW's `TxContext` atomically with authoritative writes or follows atomic two-phase erasure-fence contracts | Honors `tx_ctx.tx_deadline_ms`; erasure and safety-audit traffic holds highest priority and must never be silently dropped under routine backpressure | `VALIDATION_INVALID`, `CONFLICT_RETRYABLE`, `DEPENDENCY_UNAVAILABLE`, `INVARIANT_FATAL` | Strongly idempotent append by `(event_id \| erasure_id, idempotency_key)`; duplicate entries or chain-head mutation prohibited | Dedicated reserved safety-write quota plus a dedicated reserved safety partition / independent durable audit channel (aligned with `ADR-TEC-001`: even when routine writes trip the WAL hard breaker or primary-volume exhaustion triggers `READ_ONLY_DEGRADED`, safety-audit records persist via the isolated channel and erasure-metadata reclamation remains admitted; if even the independent audit channel is unwritable, fail closed and block all writes and sensitive operations—silent dropping is strictly prohibited) |
| `StatelessProtocolAdapter` | Driving (Inbound) | Req: external protocol frames (e.g. BMCP/MCP/HTTP/CLI payloads) → strongly typed `Command \| Query` / Resp: protocol response frames and mapped error codes | Prohibited from holding or spanning any transaction or write-session state across requests; delegates each request independently to Application UoW | Parses caller deadlines at ingress to initialize `remaining_budget_ms` and `cancel_token`; client disconnect immediately triggers cancellation propagation | Deterministically maps all 5 error classes to protocol error codes (never leaking internal stack traces or existence oracles) | Propagates or requires caller-supplied `idempotency_key` on writes; never silently replays non-idempotent writes at the protocol layer | Ingress connection/rate limits and maximum payload byte caps; overload immediately returns explicit throttling rejection |

### 3. Local-First Monolith to Cloud-Native `L0–L3` Evolution Cutover Gates

Evolution must advance stage by stage through `L0–L3`; no transition may rewrite core domain logic or bypass `PolicyGate` or `AuditAndErasureLedger`:

| Level | Topology Shape | Port Binding Mode | Promotion / Cutover Gate Criteria |
| --- | --- | --- | --- |
| `L0` | **Local Modular Monolith** (Phase 1 baseline, `CANDIDATE`) | All 7 ports bound in-process via strongly typed traits/interfaces; primary store uses `SQLiteDurabilityProfile-V1` (`ADR-TEC-001`) | Static visibility checks prove zero direct cross-port SQLite leakage; 100% unit tests and 5-class error-mapping parity pass; boots offline with zero external services |
| `L1` | **Local Monolith + Isolated Inference Worker** (Phase 1 optional) | `MemoryCompiler/ModelProvider` isolated into a separate process over typed local IPC/RPC; remaining 6 ports stay in-process | Zero cross-process inference calls while holding physical DB write locks (`0 ms` lock wait); 100% verified cross-process propagation of `remaining_budget_ms` and `cancel_token` |
| `L2` | **Hybrid / Externalized Retrieval & Control Plane** (Phase 2 transition, `CANDIDATE`) | `RetrievalChannel/ContextAssembler` and `ActorContext/PolicyGate` swappable to remote service adapters; primary store may remain single-primary | Externalized ports pass the 7-field contract compatibility regression suite; `PolicyGate` unreachable triggers 100% fail-closed; shadow traffic shows zero authorization bypass and zero completeness spoofing |
| `L3` | **Cloud-Native Multi-Writer** (Phase 2+ target, `CANDIDATE`) | `CanonicalStore + ProjectionOwner`, `AdmissionJournal`, and `AuditAndErasureLedger` cut over via `ADR-TEC-001` `G0..G4` gates to a distributed multi-writer backend (e.g. PostgreSQL `CANDIDATE`); `StatelessProtocolAdapter` scales horizontally stateless | Full passage of `ADR-TEC-001` `G0..G4` migration gates (`RPO = 0`, `RTO <= 30s`, `fence_epoch = E + 1`, `72h` soak); multi-instance stateless restarts and fault injection preserve 100% of `TxContext` and `I-05`/`I-14`/`I-16`/`I-17` invariants |

## Considered Options

- **Rejected:** Premature Phase 1 microservice decomposition (unnecessary network faults and ops overhead).
- **Rejected:** Unabstracted direct SQLite coupling across domain layers (locks in single-node storage and breaks transaction-boundary encapsulation).
- **Rejected:** Allowing outbound adapters to start/commit implicit transactions or reset upstream deadline budgets (causes partial cross-port commits and cascading timeout storms).

## Consequences

Preserves evolution seams without distributed-ops cost; this ADR covers blueprint TEC-016 and is distinct from, and non-substitutable for, `C-DEC-005`. Every new port adapter must implement the complete 7-field strongly typed boundary contract and pass its corresponding `L0–L3` cutover gate.

## Assumptions & Verification Gates

- All cross-layer calls traverse typed port contracts; bypassing `PolicyGate` or `AuditAndErasureLedger` is prohibited.
- **Falsifiable Verification Gates**:
  - `G-VAL-04`: All seven port names match the original list verbatim (`ActorContext/PolicyGate`, `AdmissionJournal`, `CanonicalStore + ProjectionOwner`, `MemoryCompiler/ModelProvider`, `RetrievalChannel/ContextAssembler`, `AuditAndErasureLedger`, `StatelessProtocolAdapter`), each with a complete 7-field strongly typed contract, Application UoW ownership, and `L0–L3` evolution gates.
