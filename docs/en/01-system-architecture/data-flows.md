---
document_metadata:
  domain: architecture
  role: design-specification
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-200/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-27"
      last_verification_note: "GOV-DOC-002 classification of a mirror that carried no front-matter: records domain, role, status and the canonical source path only (basis, the document's own statement: Status: DECIDED for ownership and semantic boundaries). Claims no canonical authority and does not verify semantic parity with the source. Pre-metadata content blob: 6b4220fe1a1015446ab98ea6065faaaae34ba8b7."
    usage_status: Active
    modification_status: Modified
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
    source: "01-system-architecture/data-flows.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/data-flows.md"
---
# System Data Flows

- Document ID: SYS-DATA-FLOWS-001
- Version: 1.0
- Source: [Normative source specification](../../../01-system-architecture/data-flows.md)
- Source revision: 278f31e7eaf5c50bde9c421719880ab687448015
- Chinese counterpart: [系统数据流](../../zh-CN/01-system-architecture/data-flows.md)
- Status: DECIDED for ownership and semantic boundaries; CANDIDATE for scheduling/transport choices; TO_VALIDATE for quantitative targets

**Scope:** End-to-end logical data paths. Internal extraction, retrieval, lifecycle, and BMCP algorithms are delegated to their subsystem specifications.

## 1. Design rules

1. Durable Event acceptance is separate from semantic compilation.
2. Event Ingestion and Runtime Recall have distinct latency, reliability, and authorization profiles.
3. Canonical Memory changes only through Brain-owned lifecycle/canonical workflows.
4. Memory Context changes are versioned and owned by MCM.
5. Delivery and application are distinct; Applied requires Adapter acknowledgement.
6. No in-flight inference mutation is assumed; updates take effect at the next inference assembly boundary.
7. Every flow carries Scope, Permission context, provenance/correlation, and idempotency where state-changing.
8. Async work must be observable, retryable, and replay-safe; accepted source data must not be lost because a downstream stage is unavailable.

## 2. Event Ingestion versus Runtime Recall

**DECIDED:** They are logically distinct channels even if a first deployment shares a process, transport, or storage engine.

| Dimension | Event Ingestion channel | Runtime Recall channel |
|---|---|---|
| Purpose | Accept source occurrences/observations for durable processing | Answer a scoped memory query or activation request |
| Typical caller | Agent Adapter, Environment Adapter, authorized import/source | Agent Adapter / Runtime integration |
| Latency contract | Durable acceptance; semantic work may be deferred | Bounded interactive response |
| Durability | Accepted Event survives compiler/model/index outage | Query is read-oriented; derived caches may be disposable |
| Processing | Validate → authorize → deduplicate → persist → enqueue compile | Authenticate → authorize → route retrieval → filter/rank → return candidates |
| Failure policy | Do not acknowledge accepted until durable commit; retry idempotently | Return explicit timeout/degraded/partial result; never invent results |
| Ordering | Per source/stream ordering where declared; global order not assumed | Query snapshot/version semantics declared per request |
| Backpressure | Queue limits, admission control, durable backlog | Concurrency/latency budgets, bounded candidate/graph expansion |
| Side effects | Creates immutable source Event and processing work | Must not mutate Canonical Memory merely by reading |

**CANDIDATE:** Separate logical API endpoints and queue classes; physical isolation is decided only after load and failure testing.

## 3. Memory formation flow

```mermaid
sequenceDiagram
  participant S as Agent / Environment Adapter
  participant G as BMCP Gateway
  participant I as Event Ingestion
  participant L as Durable Event Log
  participant C as Memory Compiler
  participant B as Canonical Memory Authority
  participant X as Index Workers
  S->>G: Event + source identity + scope + idempotency key
  G->>G: Authenticate, schema, scope and permission checks
  G->>I: Authorized normalized ingress
  I->>L: Atomic durable acceptance (event + processing intent)
  L-->>S: Accepted(event_id, ingestion_receipt)
  L-->>C: Async accepted-event reference
  C->>C: Extract / normalize / evidence / provenance
  C->>B: Candidate proposal
  B->>B: Lifecycle, conflict and authorization decision
  B-->>C: Accepted / deferred / rejected + canonical refs
  B-->>X: Canonical change notification
  X->>X: Update derived indexes
```

### 3.1 Input contract

Minimum logical fields:
- source principal and source type;
- explicit Scope including relevant Agent/session/environment dimensions;
- event payload or durable source reference;
- event time when known, recorded-at assigned by Brain;
- schema version and idempotency key;
- provenance metadata and correlation/causation identifiers where available.

Optional fields include source confidence/quality, content type, locale, source retention constraints, and structured observation metadata. Exact wire schema belongs to BMCP/domain specs.

### 3.2 Acceptance semantics

**DECIDED:** `Accepted` means the Event and its processing intent are durably recorded, not that a Memory has been created, verified, indexed, or activated.

**DECIDED (logical acceptance contract):** `Accepted` requires both the Event and a recoverable compile-intent record to be durably recorded before acknowledgement. The Event and compile intent share one atomic durable acceptance boundary (or an equivalent protocol with the same crash semantics); duplicate retries return the original receipt and do not create duplicate Events or intents. This does not imply dispatch, worker lease/delivery, compiler execution, or Canonical Memory creation.

**IMPLEMENTED / bounded evidence:** PR #246 merged at `fcdecf0a4e638c8b3c9ac0e4623f97c98ed21291`; exact PR-head Rust Workspace Tests run `44261068522` SUCCESS, GOV-DOC-001 run `44261068531` SUCCESS, and post-merge Main Rust Workspace Tests run `44261208110` SUCCESS. The verified implementation is the SQLite Event Store compile-intent ledger and startup backfill. It does not prove dispatcher/worker execution, payload-byte custody/hash verification, multi-process/production topology, or production readiness.

### 3.3 Asynchronous compilation

Compiler work is asynchronous by default and may include deterministic validation, model-assisted extraction, entity resolution, evidence linking, consolidation, and canonical proposal. Each stage records status and retryability. Raw accepted input remains recoverable if a model is unavailable or a stage fails.

A compiler proposal is not automatically canonical truth. Lifecycle/canonical authority may accept, defer, reject, or request more evidence. Intent/plan telemetry remains prospective unless an outcome Event supports a completed outcome.

## 4. Runtime recall and activation flow

```mermaid
sequenceDiagram
  participant A as Agent
  participant AD as Agent Adapter
  participant G as BMCP Gateway
  participant O as Memory Observer
  participant R as Retrieval Engine
  participant P as Activation Policy
  participant M as MCM
  participant S as Context Sync
  A->>AD: Task / environment telemetry
  AD->>G: Scoped telemetry message
  G->>O: Validated telemetry
  O->>P: State delta + freshness + uncertainty
  P->>R: Recall request / candidate constraints
  R->>R: Structured, lexical, semantic, temporal, relation retrieval
  R-->>P: Authorized candidates + evidence + freshness
  P->>M: Activation proposal with reasons
  M->>M: Budget, edit, version and reconcile
  M->>S: New version / Change Set
  S-->>AD: Delta or full snapshot
  AD->>AD: Validate and queue for next inference boundary
  AD-->>S: Received / accepted / rejected
  AD->>AD: Apply while assembling next inference request
  AD-->>S: Applied(context_id, version, boundary_receipt)
  S-->>M: Validated acknowledgement state
```

### 4.1 Telemetry-to-context semantics

Telemetry is evidence about Agent-reported state, not direct Brain introspection. Brain may update its task/environment model and assess memory needs. Brain cannot infer that an intended action happened solely from a plan or pending-action field.

**CANDIDATE:** Asynchronous pre-activation for ordinary task progression plus synchronous preflight Recall for declared high-impact/high-risk transitions. Thresholds and trigger classes require validation; no scoring weights are fixed here.

### 4.2 Context Change Set delivery

MCM owns the desired Context version and semantic changes. Sync owns delivery attempts and delivery lifecycle. A delivery envelope identifies context, base version, target version, protocol version, and delta or full snapshot.

Adapter processing stages are distinct:
- **Received:** transport payload arrived.
- **Accepted:** Adapter validated and can apply/queue it.
- **Applied:** Adapter installed exactly the specified version in the Brain-managed region at the agreed inference assembly boundary.
- **Rejected / Expired / Superseded:** explicit non-application outcome.

Applied is protocol-level evidence only; it does not prove the model attended to, understood, or followed the memory.

### 4.3 Reconnect, offline, and version mismatch

On reconnect, Adapter reports its last known applied context/version and supported capabilities. Brain compares that state with MCM's authoritative desired version:
- If equal, resume incremental sync.
- If behind but the delta chain is retained and compatible, send contiguous deltas.
- If there is a gap, unknown base, incompatible schema, or history compaction, send a full snapshot.
- If Adapter reports a version ahead or conflicting context identity, stop incremental application and reconcile explicitly.
- If an old delivery is no longer current, mark it Superseded and send current state.

**DECIDED:** Version gaps never silently advance Applied. **OPEN:** Exact retention horizon for delta history and full-snapshot fallback threshold.

## 5. Forget / retention data flow

Sources consolidated from: docs/en/06-memory-context/phase-3.6-applied-forget-reconciliation-contract.md

```mermaid
flowchart TD
  Q[Authorized Forget / Retention Request] --> AUTH[Authenticate + Scope + Permission]
  AUTH -->|Denied| DENY[Reject + audit denial]
  AUTH -->|Allowed| PLAN[Governance impact plan]
  PLAN --> CAN[Canonical lifecycle / forget action]
  CAN --> DER[Find derived memories, claims, evidence links]
  DER --> IDX[Invalidate / rebuild indexes]
  DER --> CACHE[Invalidate caches and working sets]
  DER --> CTX[Reconcile affected Memory Contexts]
  CTX --> SYNC[Versioned Context Remove / Replace delivery]
  DER --> BACK[Apply backup / replica retention policy]
  IDX --> AUD[Audit completion and residual status]
  CACHE --> AUD
  SYNC --> AUD
  BACK --> AUD
```

### 5.1 Semantics

- Context Remove only removes a Context Entry from a particular Memory Context; it does not alter Canonical Memory.
- Forget is a governed operation against canonical assets and applicable derivatives.
- Forget must identify provenance descendants, evidence, indexes, caches, working sets, context entries, replicas, and backups in scope.
- Where immediate physical erasure is impossible, the system records pending erasure, access suppression, deadline, and residual location; it must not claim complete deletion prematurely.
- Audit records must avoid retaining the sensitive payload that the Forget operation is intended to remove; exact tombstone/minimal metadata policy is OPEN for governance design.

### 5.2 Ordering and failure windows

**CANDIDATE:** First authorize and durably record a Forget job/fence; then prevent new reads/activations of the target; then mutate canonical state and enumerate derivatives; then invalidate/rebuild secondary representations; reconcile contexts; finally execute backup/replica policy and mark completion only when all required targets report success.

A crash after the fence but before derivative cleanup must leave the job resumable. A crash after canonical mutation but before index invalidation must not expose stale data: readers must consult a generation/fence or reject stale index results. Exact transactional mechanism belongs to consistency/storage specs.

### 5.3 Applied-aware Forget and reconciliation

Sources consolidated from: docs/en/06-memory-context/phase-3.6-applied-forget-reconciliation-contract.md

| Stage | Required candidate behavior |
|---|---|
| Fence admission | Validate current D ForgetFence generation/cursor, canonical lineage and transitive descendants; persist deny tombstone and target identity before cleanup. |
| Authorization | Validate current I PermissionEpoch/decision, exact Principal, Scope and Environment; unchanged ContextVersion does not establish permission. |
| Delivery | Cancel/supersede pending attempts; stale Snapshot/Delta is non-sendable; bind Adapter, Runtime Session and CapabilityEpoch. |
| Materialization | Record exact Managed Region identity, revision/inventory and complete digest; materialization is not Applied. |
| Submission | Require immutable C final-request evidence, unique InferenceRequestId/BoundaryId and authenticated H delivery/ACK evidence. |
| Applied | G validates the complete request-bound predicate and records immutable per-request Applied; transport ACK or materialization alone cannot promote it. |
| Current-use | Recompute against Context head, PermissionEpoch, Fence/lineage, Scope/Environment, Session and Capability; preserve valid historical Applied while suppressing invalid current use. |
| Derivatives | Track ContextEntry, ContextVersion, ChangeSet, Snapshot, Delta, Delivery, Applied projection, cache, reconnect state, index, replica and backup separately. |
| Recovery | Enumerate unresolved participants/attempts and owner high-water/cutoff evidence; resume durable work without clearing UNKNOWN or IN_DOUBT states. |
| Audit/residual | Retain non-reconstructive identity, provenance, disposition, target acknowledgements, deadlines and residual locations; never claim physical erasure without proof. |

**CANDIDATE — ordering and failure windows:**

| Order/window | Required handling |
|---|---|
| Fence before submission | Submission after the effective Forget/revocation cutoff cannot become Full Applied. |
| Submission before later fence | Preserve valid historical Applied; invalidate current-use eligibility. |
| Concurrent/unknown order | UNKNOWN; suppress protected use; do not infer absence of revocation/fence. |
| Fence committed, cleanup not started | Durable tombstone and job survive restart; resume target enumeration. |
| Canonical mutation, derivative cleanup pending | Generation/Fence blocks stale reads; resume per-target cleanup. |
| Participant completed, coordinator crashed | Recover participant evidence and monotonic high-water; do not repeat destructive effects or erase completion proof. |
| ACK delayed or duplicated | Exact identity/digest replay is idempotent; changed digest is conflict/quarantine; late ACK cannot roll back a newer target. |
| Offline/unknown Adapter continuity | Suppress/clear supported local state; require fresh authentication and authority checks before new Snapshot. |
| COC/order service unavailable | No new Full Applied promotion; preserve UNKNOWN/IN_DOUBT and suppress protected current use. |

**OPEN:** Exact coordinator deployment, participant recovery protocol, physical publication atomicity, local purge proof and backup erasure remain unverified. Reconciliation completion means only that the declared current authorized target is reconciled; it does not establish global Forget completion or physical erasure.

Status: CANDIDATE

## 6. Synchronization classes

| Flow | Default mode | Required guarantee | May be eventual? |
|---|---|---|---|
| Event durable acceptance | Synchronous acknowledgement after durable commit | No false Accepted; idempotent retry | No |
| Event → Compiler scheduling | Asynchronous | Recoverable pending work, at-least-once dispatch with idempotent processing | Yes |
| Compiler → Canonical proposal | Asynchronous | Provenance retained; lifecycle authority decides | Yes |
| Canonical → index/cache | Asynchronous | Versioned change feed; stale results detectable; rebuild possible | Yes |
| Runtime Recall | Synchronous request/response for explicit query | Scope/permission correctness; bounded deadline; explicit degraded result | No for response |
| Telemetry → Observer | Usually asynchronous stream; synchronous preflight is candidate | Ordered per declared stream or sequence; stale signals detectable | Yes, except explicit preflight contract |
| Activation → MCM | Internal call/transaction boundary | One authoritative context sequence | No within MCM commit |
| MCM → Adapter delivery | Asynchronous | Durable delivery state; retries idempotent; ordering/version checks | Yes |
| Adapter Applied acknowledgement | Async report after boundary application | Exact context/version/boundary evidence | Report may be delayed; state not inferred |
| Forget propagation | Durable workflow, staged async execution | Access suppression/fence before claiming completion; auditable residuals | Physical cleanup may be eventual under declared policy |

## 7. Data-flow identifiers and envelope metadata

**CANDIDATE** common cross-flow metadata:
- `request_id`, `correlation_id`, `causation_id`;
- `principal_id`, `scope_ref`, `permission_context`;
- `schema_version`, `occurred_at`, `recorded_at`;
- `idempotency_key` for state-changing ingress/commands;
- `source_ref`, `event_id`, `memory_ref`, `context_id`, as applicable;
- `base_version`, `target_version`, `delivery_id`, as applicable;
- deadline/expiry and payload digest where needed.

Exact naming and wire types are reserved for Domain Model and BMCP specifications.

## 8. Backpressure, retries, and idempotency

- Ingestion admission control rejects or defers before acceptance when durable capacity cannot be guaranteed; it never reports Accepted for volatile-only buffering.
- Accepted Events are retried from durable work records; retries reuse stable idempotency identity.
- Model-assisted stages use bounded retries, classified errors, and dead-letter/quarantine states; accepted raw data remains retained under policy.
- Recall uses deadlines, bounded candidate counts, graph depth, and explicit partial/degraded status.
- Context delivery retries do not create new semantic versions; duplicate acknowledgements are idempotent.
- Forget jobs are resumable and monotonic: completed targets are not undone by retry.

Exact retry schedules, queue sizing, and timeout values are **TO_VALIDATE**.

## 9. Failure and recovery scenarios

| Failure | Required behavior |
|---|---|
| LLM unavailable during ingestion | Event accepted; compilation pending |
| Compiler crashes after extraction | Resume from durable stage checkpoint or replay idempotently |
| Canonical write succeeds, index update fails | Canonical remains authoritative; index catches up/rebuilds; stale index version detectable |
| Recall exceeds deadline | Explicit timeout/partial response; no permission bypass |
| Agent goes offline | Keep desired Context version; no false Applied |
| Adapter restarts with old version | Delta replay if contiguous, otherwise snapshot |
| Adapter claims unknown future version | Quarantine/reconcile; do not overwrite blindly |
| Forget worker crashes | Resume from durable job and per-target completion records |
| Cache invalidation fails | Generation fence prevents stale cached content from being served as current |
| Environment event delayed | Preserve event time and recorded time; freshness is visible |

### 9.1 Applied-aware reconciliation recovery

Sources consolidated from: docs/en/06-memory-context/phase-3.6-applied-forget-reconciliation-contract.md

| Failure | Candidate convergence behavior |
|---|---|
| Missing C submission evidence | Retain Materialized/Unknown; never promote Full Applied. |
| Stale I PermissionEpoch or D Fence/cursor | Reject promotion; reauthorize and reconcile current target. |
| Missing lineage/owner cutoff | UNKNOWN; suppress protected use; do not infer clearance. |
| Old Session ACK or CapabilityEpoch | Reject rebinding; retain historical evidence only. |
| Stale Snapshot/Delta or superseded Delivery | Suppress and reject; reconcile against current Context head. |
| Recovery process crash | Resume from durable job, participant ledger and per-target acknowledgements. |
| Partial derivative cleanup | Keep tombstone/fence active; retry only unresolved targets. |
| Audit/physical purge evidence missing | Preserve residual status; no completion or erasure claim. |

Status: CANDIDATE

## 10. Performance measurement points

Measure separately:
- Durable Event acceptance latency and rejection rate.
- Compile queue age, stage duration, retry count, and time-to-canonical.
- Recall end-to-end and per-stage latency, timeout/partial rate, candidate count.
- Telemetry-to-context-plan delay.
- Context Change Set creation-to-delivery and delivery-to-Applied delay.
- Reconnect reconciliation duration and snapshot frequency.
- Forget time-to-access-suppression and time-to-policy-complete.

No numerical SLO is fixed until workload, hardware, data size, and Adapter tier are declared.

## 11. Acceptance scenarios

1. Submit the same Event twice with the same idempotency key; one durable Event and stable receipt result.
2. Disable LLM after Event acceptance; Event remains queryable for processing and later compiles.
3. Submit a plan without an outcome; no completed-outcome memory is asserted.
4. Force index worker outage; canonical reads remain correct and index catches up.
5. Disconnect Adapter during context update; desired version persists and Applied remains unchanged.
6. Reconnect with contiguous base; receive ordered delta chain and acknowledge target version.
7. Reconnect with a missing delta; receive full snapshot rather than silently skipping.
8. Send duplicate Applied acknowledgement; state does not regress or duplicate side effects.
9. Remove a context entry; canonical memory remains intact.
10. Execute Forget with injected crash at each stage; job resumes and never reports completion while required derivatives remain.
11. Attempt unauthorized Recall/Forget; no protected data or side effect leaks.
12. Deliver stale Environment observation; freshness/valid-time handling prevents it silently overriding newer state.

## 12. Open questions

| ID | Status | Question |
|---|---|---|
| DF-01 | OPEN | Exact event ordering guarantees per source and behavior for out-of-order observations. |
| DF-02 | CANDIDATE | Physically separate ingress and recall queues; validate under contention/failure. |
| DF-03 | OPEN | Define delta retention window and snapshot compaction policy. |
| DF-04 | OPEN | Define Forget completion semantics for offline replicas and immutable backups. |
| DF-05 | TO_VALIDATE | Set p50/p95/p99 budgets for acceptance, recall, sync, and forgetting. |
| DF-06 | OPEN | Define which risk classes require synchronous preflight Recall. |

## 13. Decision summary

- **DECIDED:** Event Ingestion and Runtime Recall are distinct logical channels with different guarantees.
- **DECIDED:** Durable acceptance precedes asynchronous compilation; Accepted is not equivalent to compiled/canonical/active.
- **DECIDED:** Recall is bounded and read-oriented; Activation/MCM own context selection and versioning.
- **DECIDED:** Context delivery and Applied are distinct; version gaps require reconciliation/full snapshot.
- **DECIDED:** Forget is a governed multi-target workflow; Context Remove is not Forget.
- **CANDIDATE:** Outbox-backed event scheduling, push-first telemetry, async context delivery, and generation-fenced secondary indexes.
