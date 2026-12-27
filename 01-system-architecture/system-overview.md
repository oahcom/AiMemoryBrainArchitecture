---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: guide
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "6f37bda295b319308ad48e2b44eb998c13233fa788f876e648304dd205b165ed"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: Verified
      last_verification_note: "Classified Informative because the existing EN/ZH guides explicitly state they are explanatory and do not replace Owner specifications or ADRs. Owner-authorized source/mirror topology for AID-2026-11-26-GOV-DOC-01; not a formal approval record. Pre-metadata content blob: 6cbd73f33293041bf50d61995a4617f7064885f9. Approval remains Draft; evidence verification remains Unverified."
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Canonical
    canonical_scope: "System architecture overview guide"
    canonical_scope_id: architecture/system-overview-guide
    canonical_scope_keywords:
      - system-overview
      - architecture-guide
      - logical-components
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "docs/en/01-system-architecture/system-overview.md"
    zh-CN: "docs/zh-CN/01-system-architecture/system-overview.md"
---
# System Architecture Overview

**Status:** DECIDED baseline with explicitly marked candidates and validation items  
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
- Canonical Forget identity/lifecycle/fence mechanics (Owner D); global authorization, retention/legal-hold, external-copy policy, global target inventory and global completion criteria (Owner I).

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

`Agent / Environment → Event Ingress → Durable Event Log → Memory Compiler → Canonical Memory Store → Index Updates → Runtime Availability`

### 5.2 Memory-to-inference-context path

`Agent Telemetry → Protocol Gateway → Memory Observer (Owner F subcomponent) → Activation & Retrieval → Context Planner / Editor → Versioned Change Set → Adapter → Next Inference Boundary → Acknowledgement`

### 5.3 Governance path

`Authorized Request → Scope & Permission Check → Governance Policy → Canonical / Derived Data Actions → Index & Cache Reconciliation → Audit Record`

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

**Memory Observer ownership and boundary (D-9 / Issue `#1181`):** `Memory Observer` is a **named subcomponent of Owner F (Memory Runtime)**, not an independent owner, new deployment service, or diagram-only shorthand. It consumes normalized telemetry, observed state changes, retrieval/activation triggers, and freshness/uncertainty signals, and emits only bounded signals to F's activation/ranking pipeline and, when an observation would change canonical memory, to Owner E's normal Event ingress route. Durable, memory-producing observations route to E as Events through normal ingress; transient interaction-time signals stay inside F/G and are never persisted as Events. Memory Observer MUST NOT persist Events of its own authority, infer facts, mint canonical IDs, commit canonical Memory, mutate `ContextVersion`, or issue deliveries (red case: `observer_emits_no_canonical_write`). C telemetry mapping, E durable Event ingress/compilation, F runtime observation/retrieval/activation, and G Context management remain distinct.

**CANDIDATE:** combine asynchronous pre-activation during Agent work with synchronous checks before high-impact or irreversible actions. Trigger thresholds and scoring weights require validation.

**Normative Preflight, Stage-0 Throttling, Attention-Cost Ledger, and SufficiencyReport v2 (`#3201` / `COG-20261209-05` / `GATE-AC-02`):** Action risk (`action_risk_class`) and Adapter capability (`adapter_tier`) are orthogonal axes governed by `05-memory-runtime/preflight-matrix-and-stage0-transition-gate-contract.md`, `05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md`, and `01-system-architecture/ATTENTION-COST-001.en.md` §2.6. `Irreversible-External` and `Policy-Sensitive` actions fail closed as `FAIL_CLOSED_UNSUPPORTED` (`enforcement_guarantee = NONE`) on `Tier-3` or bypassed `Tier-2`; Stage-0 enforces a zero-LLM five-class transition gate with three backoff layers (`one_shot_retirement`, `rejection_backoff`, `slow_path_band`); `SufficiencyReport` v2 is strictly read-only and advisory.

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

## 13. Implementation Mapping

| Implementation location | Evidence | Status |
|---|---|---|
| `01-system-architecture/` | Architecture source documents exist; this does not establish implementation conformance. | ASSET PRESENT |
| `02-domain-model/` | Domain specifications provide the intended memory and lifecycle model. | DOCUMENTED |
| `03-memory-brain/` | Canonical source index and reading companions exist. | ASSET PRESENT |
| `crates/` | Repository implementation requires component-level and commit-pinned verification. | UNKNOWN |
| `crates/memory-runtime/` | Runtime retrieval/activation implementation mapping; completeness remains subject to the Runtime evidence register. | PARTIAL |
| `benchmarks/brain-bench/` | Benchmark-only workspace package; it is outside the 14-crate architecture-layer count. | REFERENCE ONLY |

## 14. Deviation Register

| ID | Requirement | Evidence | Status |
|---|---|---|---|
| A-DEV-01 | Architecture responsibilities must map to actual implementation ownership and observable evidence. | Existing architecture documents establish intended boundaries; a complete implementation crosswalk is not established. | NOT ESTABLISHED |
| A-DEV-02 | Quantitative architecture targets must be supported by representative workloads and hardware baselines. | The existing specification explicitly leaves quantitative targets OPEN. | OPEN BY DESIGN |

## 15. Unimplemented and Unverified Items

| ID | Item | Closure condition |
|---|---|---|
| A-OPEN-01 | End-to-end mapping from architecture components to implementation artifacts. | Identify exact source paths, symbols, tests and commit-pinned evidence for every component. |
| A-OPEN-02 | Cross-component consistency and runtime guarantees. | Obtain independently reviewed integration evidence covering event log, canonical store, indexes and dependent services. |
| A-OPEN-03 | Quantitative performance and hardware targets. | Define representative workloads, hardware baselines, measurement procedures and Owner acceptance. |
| A-OPEN-04 | Retention, derived-memory deletion and physical-erasure guarantees. | Obtain evidence from responsible subsystem Owners and Security Governance. |

## 16. Responsibility and Ownership

| Responsibility | Role | Human assignment |
|---|---|---|
| Overall architecture and cross-component boundaries | A — Architecture | NEEDS-HUMAN |
| Domain model and canonical memory semantics | B — Domain Model | NEEDS-HUMAN |
| Agent integration | C — Agent Integration | NEEDS-HUMAN |
| Memory Brain and lifecycle | D — Memory Brain | NEEDS-HUMAN |
| Compilation pipeline | E — Compiler | NEEDS-HUMAN |
| Retrieval, activation, working sets, and cache | F — Memory Runtime | NEEDS-HUMAN |
| Context construction and sufficiency | G — Context | NEEDS-HUMAN |
| BMCP protocol integration | H — BMCP | NEEDS-HUMAN |
| Security and governance boundaries | I — Security Governance | NEEDS-HUMAN |

## Implementation mapping
Source: Owner Ruling 2026-12-01 §1–§4; MILESTONES 2026-12-01

| Spec concern | Crate(s) | Entry point | Status |
|---|---|---|---|
| Canonical memory identity, entities, relations, evidence and temporal semantics | memory-domain | memory-domain src/lib.rs: Memory | IMPLEMENTED |
| Event ingress, compilation stages, provenance and publication admission | memory-compiler | memory-compiler src/lib.rs: accepted_event_from | IMPLEMENTED |
| Durable event acceptance and processing state | memory-event-store | memory-event-store src/lib.rs: EventStore | PARTIAL |
| Canonical memory persistence and commit lifecycle | memory-store, memory-storage, memory-storage-sqlite | memory-store src/lib.rs: MemoryStore | PARTIAL |
| Event persistence, payload recovery and authoritative Forget fences | memory-event-store-sqlite | memory-event-store-sqlite src/lib.rs: SqliteEventStore | PARTIAL |
| Scoped, versioned context, budgets and sufficiency reporting | memory-context | memory-context src/lib.rs: ContextSnapshot | IMPLEMENTED |
| Context package assembly, isolation and Adapter application | agent-integration | agent-integration src/lib.rs: RequestAssembler | IMPLEMENTED |
| BMCP protocol validation, dispatch and unified 1.2.17 envelope | bmcp-protocol, bmcp-server | bmcp-protocol src/unified_1_2_17.rs: validate_unified_1_2_17_envelope | IMPLEMENTED |
| Authorization, scope and permission decisions | memory-authorization | memory-authorization src/lib.rs: AuthorizationDecision | PARTIAL |
| CLI integration and end-to-end vertical-slice execution | brain-cli | brain-cli src/main.rs | IMPLEMENTED |

## Deviations
Source: Owner Ruling 2026-12-01 §1–§4; MILESTONES 2026-12-01

| Spec statement | Observed implementation | Deviation class (NONE / PARTIAL / DIVERGENT) | Basis |
|---|---|---|---|
| Canonical memory owns identity, lifecycle, epistemic and temporal qualification | Domain types, claim identity classification, revision registry and provenance graph are present | NONE | crates/memory-domain/tests/phase2_acceptance.rs |
| Ingestion acknowledgement is separate from synchronous semantic consolidation | Accepted events and staged compiler execution are represented; end-to-end timing guarantees are not established | PARTIAL | crates/memory-compiler/tests/authorization_authority.rs |
| Canonical memory is durable and authoritative | Store facade and SQLite storage implementations exist; complete storage conformance is not established | PARTIAL | crates/memory-store/tests/sqlite_integration.rs |
| Forget operations reconcile canonical data, derived data and authoritative fences | Event-store SQLite fences and context exclusion tests exist; global completion evidence across every execution Owner is not established | PARTIAL | crates/memory-event-store-sqlite/tests/forget_fence_real_schema.rs |
| Brain owns activation policy and Adapters translate Agent-native telemetry | Context delivery and Adapter assembly are implemented; activation-policy completeness is not demonstrated | PARTIAL | crates/agent-integration/tests/context_snapshot_delivery.rs |
| Context changes apply at the next inference boundary without overwriting protected regions | Managed-region isolation and write validation exist; complete external Agent inference-boundary behavior is not established | PARTIAL | crates/agent-integration/tests/context_snapshot_delivery.rs |

## Unimplemented items
Source: Owner Ruling 2026-12-01 §1–§4; MILESTONES 2026-12-01

| Item | Why not implemented | Owner of the gap | Blocking milestone |
|---|---|---|---|
| Post-Forget delivery revocation in agent-integration | Delivery revocation after Forget is an explicit first-crates-PR requirement; completion is not established by the supplied evidence | CRATES/C | MO-1 |
| CORE_CODE(crates) coverage threshold of at least 60% | No coverage measurement or qualifying result is supplied | Architecture Owner | MO-2 |
| Pillar B E2E-VS-01 vertical slice | A dedicated test exists, but complete milestone acceptance is not established | CRATES/B | MO-3 |
| BMCP 1.2.17 final schema, crate and conformance | Unified envelope validation and conformance tests exist; final milestone acceptance is not established | CRATES/BMCP | MO-4 |
| Four-section implementation documentation across ten entry documents | Verified complete at 4/4 across the 10 design-specification roots defined by OWNER-RULING-governance-freeze-correction-2026-12-03.md (evidence: four required sections in each module entry document) | ARCH_DOC | MO-5 |
| Governance reduction to at most one META_GOV PR | No PR-count or governance-reduction evidence is supplied | META_GOV | MO-6 |

## Responsible Owner
Source: Owner Ruling 2026-12-01 §1–§4; MILESTONES 2026-12-01

| Area | Responsible Owner | Evidence of ownership |
|---|---|---|
| Overall architecture decisions and cross-pillar consistency | Architecture Owner | 01-system-architecture/responsibility-matrix.md |
| Canonical memory domain, identity and lifecycle | CRATES/B | 01-system-architecture/responsibility-matrix.md |
| Canonical memory authority, versions and Forget Fence | D | 01-system-architecture/responsibility-matrix.md |
| Context package assembly and Adapter application | CRATES/C | 01-system-architecture/responsibility-matrix.md |
| Memory compiler, ingestion and publication lifecycle | CRATES/E | 01-system-architecture/responsibility-matrix.md |
| Memory runtime retrieval and activation | CRATES/F | 01-system-architecture/responsibility-matrix.md |
| Context management, delivery and budget | CRATES/G | 01-system-architecture/responsibility-matrix.md |
| BMCP protocol schema, envelope validation and conformance | H Owner | 08-bmcp-protocol/protocol-index.md |
| Security, authorization and governance | META_GOV | 01-system-architecture/responsibility-matrix.md |
| CLI integration and vertical-slice verification | CRATES/CLI | e2e_vs_01_vertical_slice.rs |
| Documentation synchronization and entry-document completeness | ARCH_DOC | 01-system-architecture/system-overview.md |
| Governance metadata and PR reduction | META_GOV | 01-system-architecture/responsibility-matrix.md |
