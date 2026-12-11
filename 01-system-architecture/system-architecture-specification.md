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

Agent Telemetry → Protocol Gateway → Memory Observer → Activation & Retrieval → Context Planner / Editor → Versioned Change Set → Adapter → Next Inference Boundary → Acknowledgement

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

Intent and plan fields are prospective state, not proof of outcomes. The Brain owns activation policy; Adapters translate Agent-native signals into the canonical schema.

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
## Closed-Enum Metadata Compatibility Matrix (#3116 SSOT)

> Pure-architecture governance rule (`GOV-DOC-002`): `document_metadata:` only permits top-level keys `domain`, `role`, `lifecycle`, `authority`, `bilingual_counterpart`, `steward`. Any `Draft + DECIDED` combination or unauthorized `Non-Canonical + Normative` combination MUST fail closed and MUST be treated as `Non-Normative` (`Informative`).
>
> **Closed Enum Domains (Total Space = 3 × 5 × 3 × 2 = 90 Tuples, 0 Undefined Cells)**:
> - `DocumentStatus` (`usage_status`) ∈ `{Active, Superseded, Deprecated}`
> - `DecisionStatus` (`decision_status`) ∈ `{Draft, Under-Review, Approved, Deprecated, Rejected}`
> - `CanonicalStatus` (`canonical_status`) ∈ `{Canonical, Candidate, Non-Canonical}`
> - `Normativity` (`normative_status`) ∈ `{Normative, Informative}`
>
> **Bilingual Mirror Exception (`GOV-DOC-002 DM-12`)**: Registered bilingual mirrors under `docs/{en,zh-CN}/` declaring `bilingual_counterpart.source` MUST retain `canonical_status: Non-Canonical` while inheriting the root canonical document's `normative_status` (for example, `Normative`) to satisfy `DM-12` metadata parity. Outside `docs/{en,zh-CN}/` bilingual mirrors governed by `DM-12`, `Non-Canonical + Normative` remains strictly illegal and MUST fail closed as `Non-Normative` (`Informative`).
>
> **Transitional Re-Approval Rule (`GOV-DOC-002` / Governance Review + Validator Scope)**: When a previously approved canonical/normative document undergoes revision without a newly recorded Owner approval (`APR-YYYY-NNNN`), its frontmatter transitions to `usage_status: Active` and `decision_status: Under-Review` paired with `modification_status: Pending-Reapproval` and `approval_applicability: Not-Applicable-To-Current-Version`, while preserving its prior `approved_version` pin from the immutable historical `APR-YYYY-NNNN` record (or prior approved baseline). During that re-approval transition, the root document retains `Canonical` + `Normative` (or `Informative`), and its registered `docs/{en,zh-CN}/` mirrors inherit `normative_status` under `DM-12`; newly authored unratified documents without a prior approved baseline are not eligible for this transition. Automated enforcement boundary: `check_document_management.py` enforces `DM-01..DM-09`/`DM-12` and `DM-10` version binding on `Approved` documents, and `check_approved_status_provenance.py` enforces immutable `APR-YYYY-NNNN` provenance on `Approved` documents (retiring records upon transition to `Under-Review`); because neither validator currently enforces historical `APR-YYYY-NNNN` binding while `decision_status` is `Under-Review`, eligibility for this transitional state is currently verified via governance review (cross-checking `approved_version` against `APR-YYYY-NNNN` or the base-branch `Approved` baseline) pending dedicated CI validator hardening.

| usage_status | decision_status | canonical_status | normative_status | Compatibility | Fail-Closed Rule |
| --- | --- | --- | --- | --- | --- |
| Active | Draft | Non-Canonical / Candidate | Informative | LEGAL | Allowed working draft or unratified candidate |
| Active | Draft | Canonical | Any (`Normative` / `Informative`) | ILLEGAL | Fail-Closed -> Non-Normative (unapproved draft MUST NOT claim `Canonical`) |
| Active | Draft | Any | Normative | ILLEGAL | Fail-Closed -> Non-Normative (unapproved draft MUST NOT claim `Normative`) |
| Active | Under-Review | Non-Canonical / Candidate | Informative | LEGAL | Allowed review candidate awaiting Owner ratification |
| Active | Under-Review | Canonical | Normative / Informative | LEGAL (Pending-Reapproval Transition) | Previously approved canonical baseline under revision (`modification_status: Pending-Reapproval` + `approval_applicability: Not-Applicable-To-Current-Version`); newly authored unratified docs MUST NOT claim `Canonical` or `Normative` (Fail-Closed -> Non-Normative) |
| Active | Under-Review | Non-Canonical | Normative | LEGAL (DM-12 + Pending-Reapproval Exception) | `docs/{en,zh-CN}/` bilingual mirror declaring `bilingual_counterpart.source` inheriting root `normative_status` during `Pending-Reapproval` per `GOV-DOC-002 DM-12` |
| Active | Under-Review | Non-Canonical | Normative | ILLEGAL (Non-Mirror) | Fail-Closed -> Non-Normative (forbids `Non-Canonical + Normative` outside `GOV-DOC-002 DM-12` bilingual mirrors) |
| Active | Under-Review | Candidate | Normative | ILLEGAL | Fail-Closed -> Non-Normative (unratified `Candidate` MUST NOT claim `Normative`) |
| Active | Approved | Canonical | Normative | LEGAL | Canonical normative specification |
| Active | Approved | Canonical | Informative | LEGAL | Canonical informative reference document |
| Active | Approved | Non-Canonical | Informative | LEGAL | Standalone informative spec or non-normative mirror |
| Active | Approved | Non-Canonical | Normative | LEGAL (DM-12 Exception) | `docs/{en,zh-CN}/` bilingual mirror inheriting root `normative_status` per `GOV-DOC-002 DM-12` |
| Active | Approved | Non-Canonical | Normative | ILLEGAL (Non-Mirror) | Fail-Closed -> Non-Normative (forbids `Non-Canonical + Normative` outside `GOV-DOC-002 DM-12` bilingual mirrors) |
| Active | Approved | Candidate | Any (`Normative` / `Informative`) | ILLEGAL | Fail-Closed -> Non-Normative (approved doc MUST resolve `Candidate` to `Canonical` or `Non-Canonical`) |
| Active | Deprecated / Rejected | Any | Any | ILLEGAL | Fail-Closed -> Non-Normative (`Active` usage conflicts with `Deprecated`/`Rejected` decision) |
| Superseded | Approved / Deprecated | Non-Canonical | Informative | LEGAL | Archived superseded stub; `Canonical`, `Candidate`, and `Normative` forbidden |
| Superseded | Any | Canonical / Candidate | Any | ILLEGAL | Fail-Closed -> Non-Normative (superseded doc MUST be `Non-Canonical`) |
| Superseded | Any | Any | Normative | ILLEGAL | Fail-Closed -> Non-Normative (superseded doc MUST be `Informative`) |
| Superseded | Draft / Under-Review / Rejected | Non-Canonical | Informative | ILLEGAL | Fail-Closed -> Non-Normative (superseded doc MUST have `Approved` or `Deprecated` decision status) |
| Deprecated | Deprecated / Rejected | Non-Canonical | Informative | LEGAL | Retired or rejected archive; `Canonical`, `Candidate`, and `Normative` forbidden |
| Deprecated | Any | Canonical / Candidate | Any | ILLEGAL | Fail-Closed -> Non-Normative (deprecated doc MUST be `Non-Canonical`) |
| Deprecated | Any | Any | Normative | ILLEGAL | Fail-Closed -> Non-Normative (deprecated doc MUST be `Informative`) |
| Deprecated | Draft / Under-Review / Approved | Non-Canonical | Informative | ILLEGAL | Fail-Closed -> Non-Normative (deprecated doc MUST have `Deprecated` or `Rejected` decision status) |
| Any | Draft + DECIDED (mixed) | Any | Any | ILLEGAL | Fail-Closed -> Non-Normative (forbids `Draft + DECIDED`) |
| Any other tuple / undeclared enum | Any | Any | Any | ILLEGAL | Default Fail-Closed -> Non-Normative (`Informative`); 0 undefined cells permitted |
<!-- END PURE-ARCH-3116-C1:METADATA-MATRIX -->

<!-- BEGIN PURE-ARCH-3116-C1:ERROR-REGISTRY -->
## Canonical Error Code Registry SSOT (#3116 — 32 Canonical Codes)

> Append-Only & Tombstone-Forever: New codes may only be appended; retired codes keep their literal forever with `DEPRECATED`. `DRIFT_BLOCKED` is a document-governance gate state and MUST NOT appear in this runtime registry. `CACHE_FENCE_OR_SCOPE_INVALIDATED` is an internal 05-memory-runtime enum and is excluded from this external SSOT.

### External 3-Level Masking Precedence

1. Level 1 (Highest): `AUTH_FAILED` (masks all internal/protocol codes on unauthenticated or invalid-credential paths).
2. Level 2: `NOT_FOUND_OR_DENIED` (masks internal existence/topology/fence leaks such as `SCOPE_CYCLE_DETECTED`, `STALE_FENCE`, `STORAGE_BUSY_RETRYABLE` on unauthorized targets).
3. Level 3 (Lowest): Business / Protocol Code emitted only after authentication and scope authorization succeed.

### Alias Consolidation Mapping

- `CAS_CONFLICT_ABORT` -> `VERSION_CONFLICT`
- `BUDGET_EXCEEDED_FAIL` -> `BUDGET_EXCEEDED`
- `STALE_FENCE_ABORT` -> `STALE_FENCE`
- `INVALID_ARGUMENT` -> `INVALID_REQUEST_SYNTAX`

### Canonical Error Code Table

| Error Code | Owning Module | Retryability | HTTP / BMCP Boundary | Fail-Closed Semantics |
| --- | --- | --- | --- | --- |
| `AUTH_FAILED` | `09-security-governance` | `NO` | `401 / CLOSE_SESSION` | Level-1 external mask; unauthenticated or invalid credential |
| `NOT_FOUND_OR_DENIED` | `09-security-governance` | `NO` | `404 or 403 / REJECT_FRAME` | Level-2 external anti-probing mask; unauthorized or hidden target |
| `SCOPE_INVALID` | `09-security-governance` | `NO` | `400 / REJECT_FRAME` | Malformed or unknown scope identifier |
| `SCOPE_DENIED` | `09-security-governance` | `NO` | `403 / REJECT_FRAME` | Authenticated principal lacks scope permission (masked externally if needed) |
| `SCOPE_CYCLE_DETECTED` | `09-security-governance` | `NO` | `409 / REJECT_FRAME` | Internal hierarchy cycle detected; masked by Level-1/2 externally |
| `LEASE_EPOCH_STALE` | `10-storage-consistency` | `NO` | `409 / REJECT_FRAME` | SQLiteDurabilityProfile-V1 lease epoch mismatch or expired lease |
| `ALREADY_COMMITTED` | `10-storage-consistency` | `NO` | `200 (idempotent) or 409 / REJECT_FRAME` | Terminal COMMITTED re-entry with matching payload digest |
| `STORAGE_BUSY_RETRYABLE` | `10-storage-consistency` | `YES_WITH_BACKOFF` | `503 / THROTTLE` | SQLITE_BUSY after bounded 5000ms busy_timeout; zero partial write |
| `IDEMPOTENCY_KEY_INVALID` | `04-memory-compiler` | `NO` | `400 / REJECT_FRAME` | Malformed or missing idempotency key / namespace |
| `IDEMPOTENCY_CONFLICT` | `04-memory-compiler` | `NO` | `409 / REJECT_FRAME` | Idempotency key reused with mismatched payload digest |
| `IDEMPOTENCY_WINDOW_EXPIRED` | `04-memory-compiler` | `NO` | `409 / REJECT_FRAME` | Idempotency replay window elapsed without retained receipt |
| `FORGOTTEN_TOMBSTONE` | `03-memory-brain` | `NO` | `410 or 404 / REJECT_FRAME` | Target permanently forgotten under AID-2026-089 tombstone |
| `CRYPTO_PROFILE_UNAVAILABLE` | `09-security-governance` | `NO` | `503 / CLOSE_SESSION` | Required Phase 1 cryptographic profile unavailable |
| `SIGNATURE_INVALID` | `09-security-governance` | `NO` | `401 / CLOSE_SESSION` | Cryptographic signature verification failed |
| `GRANT_INVALID` | `09-security-governance` | `NO` | `403 / REJECT_FRAME` | Capability grant malformed, expired, or untrusted |
| `GRANT_REVOCATION_UNAVAILABLE` | `09-security-governance` | `YES_WITH_BACKOFF` | `503 / CLOSE_SESSION` | Grant revocation status cannot be verified; fail-closed |
| `VERSION_DENIED` | `06-memory-context` | `NO` | `403 / REJECT_FRAME` | Caller not authorized to read or mutate target MVCC version |
| `VERSION_CONFLICT` | `06-memory-context` | `NO` | `409 / ABORT_TX` | Canonical MVCC CAS conflict (absorbs CAS_CONFLICT_ABORT) |
| `WATERMARK_UNAVAILABLE` | `05-memory-runtime` | `YES_AFTER_RESYNC` | `503 / REQUIRE_RESYNC` | Scanned-through watermark unavailable or unverified |
| `STALE_FENCE` | `05-memory-runtime` | `YES_AFTER_RESYNC` | `409 or 412 / REQUIRE_RESYNC` | Canonical read/write fence epoch stale (absorbs STALE_FENCE_ABORT) |
| `CURSOR_OUT_OF_RANGE` | `07-agent-integration` | `YES_AFTER_RESYNC` | `416 or 409 / REQUIRE_RESYNC` | Replay cursor outside retained stream bounds |
| `CURSOR_INVALID_OR_EXPIRED` | `07-agent-integration` | `YES_AFTER_RESYNC` | `410 or 409 / REQUIRE_RESYNC` | Replay cursor malformed or invalidated by ForgetFence |
| `RESYNC_REQUIRED` | `07-agent-integration` | `YES_AFTER_RESYNC` | `409 / REQUIRE_RESYNC` | Delta stream invalidated; full Context Snapshot resync mandatory |
| `RESYNC_LIMIT_EXCEEDED` | `07-agent-integration` | `NO` | `429 / CLOSE_SESSION` | Bounded resync attempts exhausted; session closed fail-closed |
| `BUDGET_EXCEEDED` | `06-memory-context` | `NO` | `422 / ABORT_TX` | Canonical budget failure (absorbs BUDGET_EXCEEDED_FAIL) |
| `INVALID_REQUEST_SYNTAX` | `01-system-architecture` | `NO` | `400 / REJECT_FRAME` | Canonical request/argument error (absorbs INVALID_ARGUMENT) |
| `RECONCILE_UNRESOLVABLE_CONFLICT` | `06-memory-context` | `NO` | `409 / ABORT_TX` | Three-way reconciliation hit incomparable conflict; LWW forbidden |
| `COMMIT_OUTCOME_UNKNOWN` | `10-storage-consistency` | `YES_AFTER_RESYNC` | `503 / REQUIRE_RESYNC` | Crash or I/O error during commit/fsync; WAL recovery required |
| `CAUSAL_ORDER_VIOLATION` | `07-agent-integration` | `NO` | `409 / CLOSE_SESSION` | 9-family causal partial order violated |
| `SESSION_CLOSED` | `07-agent-integration` | `NO` | `410 / CLOSE_SESSION` | Operation attempted on closed delivery session |
| `PHASE_2_CAPABILITY_DISABLED` | `01-system-architecture` | `NO` | `501 / REJECT_FRAME` | Deterministic rejection for NOT_ACTIVE_IN_PHASE_1 / deferred-phase-2 |
| `AUDIT_UNAVAILABLE` | `07-agent-integration` | `YES_WITH_BACKOFF` | `503 / ABORT_TX` | Required applied-evidence audit sink unavailable; fail-closed |

### Negative Rejection Vectors (Normative)

1. **Unregistered Error Code**: Any downstream spec or wire contract referencing a code outside this 32-code SSOT MUST be rejected at governance review and mapped fail-closed to `INVALID_REQUEST_SYNTAX` / `REJECT_FRAME`.
2. **`Draft + DECIDED` Conflict**: Any document combining `decision_status: Draft` with prose `Status: DECIDED` MUST fail closed as `Non-Normative` and cannot be promoted to `Canonical`.
3. **`Non-Canonical + Normative` Conflict**: Any standalone document or stub (outside registered `docs/{en,zh-CN}/` bilingual mirrors governed by the `GOV-DOC-002 DM-12` inheritance exception) declaring `canonical_status: Non-Canonical` alongside `normative_status: Normative` MUST fail closed as `Non-Normative`.
<!-- END PURE-ARCH-3116-C1:ERROR-REGISTRY -->
