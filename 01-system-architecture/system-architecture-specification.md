---
document_metadata:
  domain: architecture
  role: design-specification
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: "content-hash"
        value: "630ad0ad3a047489112f96e18d255c62023ce31149ecdd8d1de9e5d67d6dbe2d"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: "Verified"
      last_verified_date: "2026-12-09"
      last_verification_note: "Verified on 2026-12-09 under Issue #3116 architecture SSOT convergence; canonical system architecture specification baseline verified for contract/metadata consistency and awaiting Owner re-approval (modification_status: Pending-Reapproval)."
    usage_status: "Active"
    modification_status: Pending-Reapproval
  authority:
    canonical_status: "Canonical"
    canonical_scope: "System architecture specification"
    canonical_scope_id: architecture/system-architecture-specification
    canonical_scope_keywords:
      - architecture
      - specification
      - forget
      - completion
    canonical_conflict_status: None
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/01-system-architecture/system-architecture-specification.md"
    zh-CN: "docs/zh-CN/01-system-architecture/system-architecture-specification.md"
  steward: "user-authorized operator (delegated by account owner)"
---

# System Architecture Specification

- Document ID: SYS-ARCH-001
- Version: 1.0
- Source: [Normative source specification](system-overview.md)
- Source revision: 39ecb8710d4dfdce3811594cf7e57b456bca6287
- English counterpart: [System Architecture Specification](../docs/en/01-system-architecture/system-architecture-specification.md)
- Chinese counterpart: [系统架构规范](../docs/zh-CN/01-system-architecture/system-architecture-specification.md)
- Status: DECIDED baseline with explicitly marked candidates and validation items

**Scope:** Logical system architecture; not a deployment or code-level design.

## 1. Product definition

AI Memory Brain is an independent memory infrastructure that captures experience, compiles durable memory assets, retrieves and activates relevant knowledge, and manages versioned memory context for Agents across sessions, models, and environments.

It is designed to preserve memory continuity even when the Agent implementation or underlying LLM changes.

## 2. Goals

- Durable, structured, traceable memory assets.
- Cross-session and cross-Agent memory reuse under explicit scope and permission.
- Memory formation from events, observations, documents, and user-provided information.
- Retrieval combining structured, lexical, semantic, temporal, and relational signals.
- Proactive memory activation based on structured Agent/environment telemetry.
- Brain-authoritative, versioned management of a dedicated memory region in Agent inference context.
- Explicit lifecycle, conflict, retention, forgetting, audit, and recovery semantics.
- Local-first operation with resource-aware model-assisted components where needed.

## 3. Non-goals

The Brain does not own:

- Agent planning, task decomposition, or action selection.
- Tool execution, browser/terminal control, or environment actuation.
- Agent safety policy, permission to perform external actions, or model guardrails.
- A specific LLM, Agent framework, prompt template, or proprietary hidden reasoning format.
- Skill execution. A Skill Library may be a separate subsystem that references memories.

## 4. Logical architecture

### 4.1 Memory Brain

Owns canonical memory identity and lifecycle:

- Domain semantics and canonical identifiers.
- Canonical memory persistence and version history.
- Entity and relationship management.
- Epistemic and temporal qualification.
- Provenance and evidence references.
- Canonical Forget identity/lifecycle/Fence mechanics (Owner D); global authorization, retention/legal-hold, external-copy policy, global target inventory and global completion criteria (Owner I).

Global Forget Completion must be jointly determined by Owner D and every relevant execution Owner under a completion-evidence contract accepted by those Owners. Neither D nor I may declare global completion unilaterally. The contract remains pending the relevant Owners' acceptance; this direction is not evidence of that acceptance.

### 4.2 Memory Compiler

Transforms inputs into candidate and consolidated memory assets:

- Durable event ingress.
- Extraction and normalization.
- Entity resolution and relation proposals.
- Evidence and provenance attachment.
- Duplicate detection, consolidation, and conflict handling.
- Index/update event production.

The ingestion acknowledgement should not require synchronous LLM inference. Durable acceptance and semantic consolidation are separate stages.

### 4.3 Memory Runtime

Serves memory at interaction time:

- Retrieval routing and candidate generation.
- Activation policy evaluation.
- Bounded runtime working sets and caches.
- Context planning and sufficiency assessment.
- Context edits, versioning, reconciliation, and synchronization.

### 4.4 Agent Integration

Defines Brain-owned contracts and Agent-side execution:

- Structured telemetry mapping into a canonical schema.
- Context package delivery and capability negotiation.
- Adapter-side validation and application at inference boundaries.
- Explicit acknowledgement, rejection, and version reconciliation.

### 4.5 Cross-cutting infrastructure

- Storage and index infrastructure.
- Scope and permission enforcement.
- Consistency, idempotency, event replay, and recovery.
- Audit, observability, and performance measurement.

## 5. Logical data paths

### 5.1 Experience-to-memory path

Agent / Environment → Event Ingress → Durable Event Log → Memory Compiler → Canonical Memory Store → Index Updates → Runtime Availability

### 5.2 Memory-to-inference-context path

Agent Telemetry → Protocol Gateway → Memory Observer (Owner F subcomponent) → Activation & Retrieval → Context Planner / Editor → Versioned Change Set → Adapter → Next Inference Boundary → Acknowledgement

### 5.3 Governance path

Authorized Request → Scope & Permission Check → Governance Policy → Canonical / Derived Data Actions → Index & Cache Reconciliation → Audit Record

## 6. Memory and context separation

- Canonical Memory is durable and authoritative.
- Memory Context is a scoped, versioned view for a particular Agent instance/task/environment.
- Applied Context records what the Adapter confirms it has installed at the agreed boundary.
- A memory may exist without being activated into any context.
- One canonical memory may appear in multiple contexts with different task-specific renderings.
- Removing a Context Entry does not delete its Canonical Memory.
- The Brain cannot assume that changing its managed memory region erases content already processed by a model.

## 7. Observation and activation model

The Brain uses structured telemetry as evidence of task state and likely memory needs. It does not require complete hidden chain-of-thought.

Canonical telemetry may include task state, intent, plan summary, active entities, pending actions, observations, outcomes, uncertainty, risk signals, and environment-state deltas.

Intent and plan fields are prospective state, not proof of outcomes. The Brain owns activation policy; Adapters translate Agent-native signals into the canonical schema. Per Owner D-9 (`#1181`), **Memory Observer** is a named subcomponent of **Owner F (Memory Runtime)**—neither an independent owner nor diagram-only shorthand—consuming normalized telemetry, observed state changes, retrieval/activation triggers, and freshness/uncertainty signals and emitting only bounded signals to F's ranking/activation path (transient) and E's normal Event ingress route (durable memory-producing observations); it MUST NOT persist Events of its own authority, infer facts, mint canonical IDs, commit canonical Memory, mutate `ContextVersion`, or issue deliveries (`observer_emits_no_canonical_write`).

**CANDIDATE:** combine asynchronous pre-activation during Agent work with synchronous checks before high-impact or irreversible actions. Trigger thresholds and scoring weights require validation.

## 8. Context application boundary

The Brain is the logical authority for the memory context it manages. The Adapter is the execution point that applies a package or change set.

The managed memory region must be explicitly delimited. It must not overwrite system/developer instructions, user-originated input, or Agent security policy. Changes are applied when the next inference context is assembled, not by assuming an in-flight inference can be rewritten.

## 9. Isolation model

Scope and permission are separate:

- Scope establishes ownership/namespace (user, project, Agent, Agent instance, session, environment).
- Permission determines allowed operations on resources within that scope.
- Environment identifiers must distinguish separate worlds, save files, tenants, or simulations where state can collide.
- Shared canonical memory does not imply shared working context or unrestricted access.

## 10. Deployment and implementation neutrality

**DECIDED:** logical subsystems do not imply separate processes, services, or Rust crates.

**CANDIDATE:** begin implementation as a modular monolith with clear internal contracts; split processes only when isolation, scaling, reliability, or deployment evidence justifies it.

## 11. Primary quality attributes

- Correctness and provenance integrity.
- Scope and permission isolation.
- Context version consistency and recoverability.
- Low and predictable retrieval/synchronization latency.
- Bounded CPU, memory, disk, and optional GPU consumption.
- Adapter interoperability and protocol evolution.
- Observable, reproducible Agent-level benefit.

Quantitative targets are **OPEN** until representative workloads and hardware baselines are defined.

## 12. Open architecture questions

1. What canonical memory granularity best supports event, claim, and evidence versioning?
2. Which telemetry fields are mandatory versus optional for each Adapter capability tier?
3. How should context sufficiency be measured across tasks without overfitting to one Agent?
4. What consistency guarantees are required between event log, canonical store, and indexes?
5. What is the minimum safe and useful local model-assisted compilation pipeline on 12–16 GB VRAM?
6. Which storage/index candidates win under representative mixed retrieval workloads?
7. What are the retention and physical-erasure guarantees for derived memories, caches, and backups?

<!-- BEGIN PURE-ARCH-3116-C1:METADATA-MATRIX -->
## Closed-Enum Metadata Compatibility Matrix (#3116 SSOT; #4242 SSOT-1 Calibrated)
> `GOV-DOC-002`: `document_metadata:` permits only `domain`, `role`, `lifecycle`, `authority`, `bilingual_counterpart`, `steward`. Closed domains (`3×5×3×2 = 90` tuples, `0` undefined): `usage_status`∈`{Active, Superseded, Deprecated}`, `decision_status`∈`{Draft, Under-Review, Approved, Deprecated, Rejected}`, `canonical_status`∈`{Canonical, Candidate, Non-Canonical}`, `normative_status`∈`{Normative, Informative}`. Any `Draft + DECIDED` or unauthorized `Draft + Canonical` claim MUST fail closed.
> **DM-12, Pending-Reapproval & Stage-1 Provisional Normative Calibration (#4242 SSOT-1):** Registered `docs/{en,zh-CN}/` mirrors declaring `bilingual_counterpart.source` MUST keep `canonical_status: Non-Canonical` while inheriting root `normative_status` per `DM-12`. Root Stage-1/Under-Review normative contracts (`Active + Draft/Under-Review + Candidate/Non-Canonical + Normative`) are **LEGAL as Provisional Normative Candidates** (binding architecture design contracts pending Owner `APR` ratification; MUST NOT claim `Approved` or `Canonical`). Previously approved canonical docs under revision without a new `APR-YYYY-NNNN` transition to `Active + Under-Review` with `modification_status: Pending-Reapproval`, `approval_applicability: Not-Applicable-To-Current-Version`, and preserved historical `approved_version`.
| usage_status | decision_status | canonical_status | normative_status | Compatibility | Fail-Closed Rule |
| --- | --- | --- | --- | --- | --- |
| Active | Draft / Under-Review | Non-Canonical / Candidate | Informative | LEGAL | Allowed working draft or informative review candidate awaiting ratification |
| Active | Draft / Under-Review | Candidate / Non-Canonical | Normative | LEGAL (Provisional Normative, #4242) | Stage-1 or under-review normative design contract pending Owner ratification; MUST NOT claim `Approved` or `Canonical` |
| Active | Under-Review | Canonical | Normative / Informative | LEGAL (Pending-Reapproval) | Prior approved canonical baseline under revision; normative canonical specs MUST declare `Normative` (reverse `Canonical + Informative` on normative specs is calibrated to `Normative` per `#4242`) |
| Active | Approved | Canonical | Normative / Informative | LEGAL | Ratified canonical normative spec or canonical informative reference |
| Active | Approved | Non-Canonical | Informative | LEGAL | Standalone informative spec or non-normative mirror |
| Active | Approved | Non-Canonical | Normative | LEGAL (DM-12 Mirror or Approved Companion, #4242) | `docs/{en,zh-CN}/` mirror (machine-verifiable non-null `bilingual_counterpart.source`) inheriting root `normative_status`, or approved companion normative contract (machine-verifiable non-empty `lifecycle.approval.evidence_reference` + `canonical_scope_id` anchor) |
| Active | Draft / Approved | Illegal combos (`Draft+Canonical`, `Approved+Candidate`) | Any | ILLEGAL | Fail-Closed -> demote `Draft+Canonical` to `Candidate` (non-canonical) or `Non-Normative` (`Informative`) until ratified |
| Active | Deprecated / Rejected | Any | Any | ILLEGAL | Fail-Closed -> `Non-Normative` (`Informative`) (`Active` conflicts with `Deprecated`/`Rejected`) |
| Superseded | Approved / Deprecated | Non-Canonical | Informative | LEGAL | Archived superseded stub; any other `Superseded` tuple is ILLEGAL (Fail-Closed -> `Informative`) |
| Deprecated | Deprecated / Rejected | Non-Canonical | Informative | LEGAL | Retired/rejected archive; any other `Deprecated` tuple is ILLEGAL (Fail-Closed -> `Informative`) |
| Any | `Draft + DECIDED` / undeclared enum | Any | Any | ILLEGAL | Default Fail-Closed -> `Non-Normative` (`Informative`); 0 undefined cells permitted |
<!-- END PURE-ARCH-3116-C1:METADATA-MATRIX -->
<!-- BEGIN PURE-ARCH-3116-C1:ERROR-REGISTRY -->
## Canonical Error Code Registry SSOT (#3116 + #4242 SSOT-1 Stratified Registry — 32 Tier-1 Core + 26 Tier-2 Domain Codes)
> Append-Only & Tombstone-Forever: retired codes keep their literal with `DEPRECATED`. `DRIFT_BLOCKED` (doc-governance gate) MUST NOT appear here; `CACHE_FENCE_OR_SCOPE_INVALIDATED` (internal `05-memory-runtime`) is excluded. Under `#4242` SSOT-1 arbitration, the closed SSOT comprises **Tier-1 Core Protocol/Governance Codes (32)** plus **Tier-2 Domain-Scoped Normative Extension Codes (26)**; gateways MUST preserve Tier-2 retryability and HTTP/BMCP status codes instead of misclassifying them as `INVALID_REQUEST_SYNTAX`.
### External 3-Level Masking Precedence
1. Level 1: `AUTH_FAILED` (masks all codes on unauthenticated/invalid-credential paths). 2. Level 2: `NOT_FOUND_OR_DENIED` (masks existence/topology/fence leaks such as `SCOPE_CYCLE_DETECTED`, `STALE_FENCE`, `CROSS_TENANT_CUT_MISMATCH`, `STORAGE_BUSY_RETRYABLE` on unauthorized targets). 3. Level 3: Business/Protocol Code emitted only after auth + scope authorization succeed.
### Alias Consolidation Mapping (#3116 + #4242 Synonym Fork Closure)
- `CAS_CONFLICT_ABORT` -> `VERSION_CONFLICT` | `BUDGET_EXCEEDED_FAIL` -> `BUDGET_EXCEEDED` | `STALE_FENCE_ABORT` -> `STALE_FENCE` | `ERR_STALE_FORGET_FENCE` -> `STALE_FENCE` | `ERR_CTX_VER_FENCE_STALE` -> `STALE_FENCE` | `ERR_IDEMPOTENCY_PAYLOAD_CONFLICT` -> `IDEMPOTENCY_CONFLICT` | `INVALID_ARGUMENT` -> `INVALID_REQUEST_SYNTAX`
### Tier-1 Canonical Core Error Code Table (32 Codes)
| Owning Module | Canonical Error Codes (Retryability / HTTP-BMCP Boundary / Fail-Closed Semantics) |
| --- | --- |
| `01-system-architecture` (2) | `INVALID_REQUEST_SYNTAX` (`NO`, `400/REJECT_FRAME`, absorbs `INVALID_ARGUMENT`); `PHASE_2_CAPABILITY_DISABLED` (`NO`, `501/REJECT_FRAME`, `NOT_ACTIVE_IN_PHASE_1`) |
| `03-memory-brain` (1) | `FORGOTTEN_TOMBSTONE` (`NO`, `410 or 404/REJECT_FRAME`, permanently forgotten under AID-2026-089) |
| `04-memory-compiler` (3) | `IDEMPOTENCY_KEY_INVALID` (`NO`, `400/REJECT_FRAME`); `IDEMPOTENCY_CONFLICT` (`NO`, `409/REJECT_FRAME`, digest mismatch, absorbs `ERR_IDEMPOTENCY_PAYLOAD_CONFLICT`); `IDEMPOTENCY_WINDOW_EXPIRED` (`NO`, `409/REJECT_FRAME`, replay window elapsed) |
| `05-memory-runtime` (2) | `WATERMARK_UNAVAILABLE` (`YES_AFTER_RESYNC`, `503/REQUIRE_RESYNC`); `STALE_FENCE` (`YES_AFTER_RESYNC`, `409 or 412/REQUIRE_RESYNC`, absorbs `STALE_FENCE_ABORT`, `ERR_STALE_FORGET_FENCE`, `ERR_CTX_VER_FENCE_STALE`) |
| `06-memory-context` (4) | `VERSION_DENIED` (`NO`, `403/REJECT_FRAME`); `VERSION_CONFLICT` (`NO`, `409/ABORT_TX`, absorbs `CAS_CONFLICT_ABORT`); `BUDGET_EXCEEDED` (`NO`, `422/ABORT_TX`, absorbs `BUDGET_EXCEEDED_FAIL`); `RECONCILE_UNRESOLVABLE_CONFLICT` (`NO`, `409/ABORT_TX`, LWW forbidden) |
| `07-agent-integration` (7) | `CURSOR_OUT_OF_RANGE` (`YES_AFTER_RESYNC`, `416 or 409/REQUIRE_RESYNC`); `CURSOR_INVALID_OR_EXPIRED` (`YES_AFTER_RESYNC`, `410 or 409/REQUIRE_RESYNC`); `RESYNC_REQUIRED` (`YES_AFTER_RESYNC`, `409/REQUIRE_RESYNC`); `RESYNC_LIMIT_EXCEEDED` (`NO`, `429/CLOSE_SESSION`); `CAUSAL_ORDER_VIOLATION` (`NO`, `409/CLOSE_SESSION`); `SESSION_CLOSED` (`NO`, `410/CLOSE_SESSION`); `AUDIT_UNAVAILABLE` (`YES_WITH_BACKOFF`, `503/ABORT_TX`) |
| `09-security-governance` (9) | `AUTH_FAILED` (`NO`, `401/CLOSE_SESSION`, L1 mask); `NOT_FOUND_OR_DENIED` (`NO`, `404 or 403/REJECT_FRAME`, L2 mask); `SCOPE_INVALID` (`NO`, `400/REJECT_FRAME`); `SCOPE_DENIED` (`NO`, `403/REJECT_FRAME`); `SCOPE_CYCLE_DETECTED` (`NO`, `409/REJECT_FRAME`); `CRYPTO_PROFILE_UNAVAILABLE` (`NO`, `503/CLOSE_SESSION`); `SIGNATURE_INVALID` (`NO`, `401/CLOSE_SESSION`); `GRANT_INVALID` (`NO`, `403/REJECT_FRAME`); `GRANT_REVOCATION_UNAVAILABLE` (`YES_WITH_BACKOFF`, `503/CLOSE_SESSION`) |
| `10-storage-consistency` (4) | `LEASE_EPOCH_STALE` (`NO`, `409/REJECT_FRAME`, SQLiteDurabilityProfile-V1); `ALREADY_COMMITTED` (`NO`, `200 or 409/REJECT_FRAME`, idempotent re-entry); `STORAGE_BUSY_RETRYABLE` (`YES_WITH_BACKOFF`, `503/THROTTLE`, 5000ms busy_timeout); `COMMIT_OUTCOME_UNKNOWN` (`YES_AFTER_RESYNC`, `503/REQUIRE_RESYNC`, WAL recovery required) |
### Tier-2 Domain-Scoped Normative Extension Codes (#4242 SSOT-1 — 26 Registered Codes)
| Owning Domain | Registered Tier-2 Normative Error Codes (Retryability / HTTP-BMCP Boundary / Semantics) |
| --- | --- |
| `01-system-architecture` (`CM19-06` Boundary & Telemetry, 8) | `ERR_CM19_06_INTROSPECTION_FORBIDDEN` (`NO`, `403/REJECT_FRAME`); `ERR_CM19_06_PULL_RATE_LIMIT_EXCEEDED` (`YES_WITH_BACKOFF`, `429/THROTTLE`); `ERR_CM19_06_ENV_STATE_STALE` (`YES_AFTER_RESYNC`, `409 or 503/REQUIRE_RESYNC`); `ERR_CM19_06_DIRECT_CANONICAL_WRITE_DENIED` (`NO`, `403/REJECT_FRAME`); `ERR_CM19_06_PROSPECTIVE_PROMOTION_DENIED` (`NO`, `422/REJECT_FRAME`); `ERR_CM19_06_UNTRUSTED_DATA_ELEVATION` (`NO`, `403/REJECT_FRAME`, `I-12`); `ERR_CM19_06_ENV_ISOLATION_VIOLATION` (`NO`, `403/REJECT_FRAME`); `ERR_CM19_06_GOVERNANCE_FAIL_CLOSED` (`NO`, `503 or 403/REJECT_FRAME`, `AXIS-07`) |
| `01-system-architecture` (`SYS-QA` & Backpressure, 7) | `ERR_SYS_QA_ATTENTION_BUDGET_EXCEEDED` (`NO`, `422/REJECT_FRAME`); `ERR_SYS_QA_DISTRACTION_PENALTY_DEGRADED` (`YES_WITH_BACKOFF`, `503 or 200-DEGRADED/THROTTLE`); `ERR_SYS_QA_AUDIT_BACKEND_UNAVAILABLE_FAIL_CLOSED` (`YES_WITH_BACKOFF`, `503/ABORT_TX`, `AU-5(4)`); `ERR_SYS_QA_AUDIT_WAL_OVERFLOW` (`YES_WITH_BACKOFF`, `503/ABORT_TX`, `AU-5(4)`); `ERR_SYS_QA_SLO_PROFILE_UNDECLARED` (`NO`, `400/REJECT_FRAME`, `I-22`); `ERR_SYS_QA_VRAM_QUOTA_PREEMPTED` (`YES_WITH_BACKOFF`, `503/THROTTLE`); `CRITICAL_LANE_CAPACITY_EXHAUSTED` (`YES_WITH_BACKOFF`, `503/ABORT_TX`, exempt-lane zero-disk/reserved exhaustion) |
| `01/03/04/05` Causality Cut & Cursor Domain (6) | `CAUSALITY_CUT_STALE` (`YES_AFTER_RESYNC`, `409/REQUIRE_RESYNC`); `FENCE_GENERATION_REGRESSED` (`YES_AFTER_RESYNC`, `409/REQUIRE_RESYNC`); `PERMISSION_EPOCH_STALE` (`YES_AFTER_RESYNC`, `409 or 403/REQUIRE_RESYNC`); `WATERMARK_DISCONTINUITY` (`YES_AFTER_RESYNC`, `409/REQUIRE_RESYNC`); `CROSS_TENANT_CUT_MISMATCH` (`NO`, `403/REJECT_FRAME`, L2-masked on unauthorized targets); `CROSS_PARTITION_CURSOR_NOT_COMPARABLE` (`NO`, `400 or 409/REJECT_FRAME`, 5-tuple `CanonicalCommitCursor`) |
| `05-memory-runtime` Preflight (1) | `ERR_PREFLIGHT_CURSOR_REGRESSION` (`YES_AFTER_RESYNC`, `409/REQUIRE_RESYNC`, `L2`/`L3` `HARD_FAIL_CLOSED_BLOCK`) |
| `06-memory-context` Delta/Version (4) | `ERR_CTX_VER_GAP_COMPACTED` (`YES_AFTER_RESYNC`, `409/REQUIRE_RESYNC`); `ERR_CTX_VER_GAP_DETECTED` (`YES_AFTER_RESYNC`, `409/REQUIRE_RESYNC`); `ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED` (`YES_AFTER_RESYNC`, `409/REQUIRE_RESYNC`); `ERR_CTX_VER_FALLBACK_BUDGET_EXHAUSTED` (`YES_WITH_BACKOFF`, `429 or 503/THROTTLE`) |
### Negative Rejection Vectors (Normative)
1. **Unregistered Error Code:** Any code outside the unified **Tier-1 (32) + Tier-2 (26) + Alias Consolidation** SSOT MUST be rejected and mapped fail-closed to `INVALID_REQUEST_SYNTAX` / `REJECT_FRAME`.
2. **`Draft + DECIDED` Conflict:** Combining `decision_status: Draft` with prose `Status: DECIDED` MUST fail closed as `Non-Normative` and cannot be promoted to `Canonical`.
3. **Unauthorized `Canonical` / `Approved` Claim:** Any `Draft + Canonical` or `Approved + Candidate` tuple MUST fail closed; Stage-1/Under-Review provisional normative documents (`Draft/Under-Review + Candidate/Non-Canonical + Normative`) remain `Normative` per the `#4242` calibrated matrix above.
<!-- END PURE-ARCH-3116-C1:ERROR-REGISTRY -->

## Umbrella #3908 Convergence Ledger Pointer (Informative)

- `01-system-architecture` Umbrella `#3908` (`release/2026-12-11` -> `release/2026-12-13`) 20-PR / 24-sub-issue traceability & promotion-gate ledger: `01-system-architecture/system-architecture-umbrella-3908-convergence-and-promotion-ledger.md` (zh-CN sibling: `01-system-architecture/system-architecture-umbrella-3908-convergence-and-promotion-ledger.zh-CN.md`).
