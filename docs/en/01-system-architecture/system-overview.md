---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: guide
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "54abfd57d86f288ee6b5d040dc2c297eef37c57ebe473dec6950b4ba351511b2"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: Verified
      last_verification_note: "Classified Informative because the existing EN/ZH guides explicitly state they are explanatory and do not replace Owner specifications or ADRs. Owner-authorized source/mirror topology for AID-2026-11-26-GOV-DOC-01; not a formal approval record. Pre-metadata content blob: c372dc0f8a725ccfd972887c6c8631542c94665d. Approval remains Draft; evidence verification remains Unverified."
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "System architecture overview guide"
    canonical_scope_id: architecture/system-overview-guide
    canonical_scope_keywords:
      - system-overview
      - architecture-guide
      - logical-components
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "01-system-architecture/system-overview.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/system-overview.md"
---
# AI Memory Brain — System Architecture Overview

- Document ID: DOC-SYS-001
- Version: 1.0
- Chinese counterpart: [系统架构总览](../../zh-CN/01-system-architecture/system-overview.md)
- Status: Explanatory architecture guide; does not replace Owner specifications or ADRs

## Canonical-source structure mapping (explanatory mirror)

This document is an explanatory guide, not a section-by-section replacement for the canonical source at `01-system-architecture/system-overview.md`. Its nine-section reader-oriented structure intentionally regroups the source's twelve sections. This mapping records the editorial difference; the canonical source remains authoritative for complete wording and semantics.

| Canonical source section | Coverage in this explanatory guide |
|---|---|
| 1. Product definition | 1. The project in one sentence |
| 2. Goals | 1. The project in one sentence; 5. Three primary workflows |
| 3. Non-goals | 2. What does the Brain own—and what does it not own? |
| 4. Logical architecture | 3. System at a glance; 4. The six major parts; 7. A–I architecture ownership |
| 5. Logical data paths | 3. System at a glance; 5. Three primary workflows |
| 6. Memory and context separation | 6. Five distinctions that must remain clear |
| 7. Observation and activation model | 4.3. Memory Runtime; 5.2. From memory to inference context |
| 8. Context application boundary | 4.4. Memory Context; 4.5. BMCP and Agent Adapter |
| 9. Isolation model | 2. What does the Brain own—and what does it not own?; 4.6. Security & Governance |
| 10. Deployment and implementation neutrality | 3. System at a glance; 8. Current architecture status |
| 11. Primary quality attributes | 8. Current architecture status |
| 12. Open architecture questions | 8. Current architecture status |

The regrouping is editorial only. It does not remove, narrow, or replace any canonical-source decision, candidate, validation item, or open question. Where this guide is shorter, consult the canonical source.

## 1. The project in one sentence

**AI Memory Brain is an Agent- and model-independent long-term memory infrastructure. It turns experience into traceable, manageable memory assets, then organizes relevant memories into context an Agent can use at an inference boundary.**

The central goal is continuity: Agents, models, sessions, and execution environments may change, but valuable memory should not disappear with them or remain trapped inside one Agent's prompt or private database.

## 2. What does the Brain own—and what does it not own?

### The Brain owns
- Receiving memory sources such as conversations, observations, documents, and events.
- Organizing sources into structured memories while preserving evidence and provenance.
- Managing canonical Memory identity, versions, relationships, conflicts, lifecycle and Forget Fence mechanics (Owner D); global authorization, retention/legal-hold, external-copy policy, target inventory and completion criteria belong to Owner I.
- Retrieving and activating relevant memories according to task and environment.
- Managing its dedicated Memory Context: add, update, remove, reorder, compact, and version changes.
- Recording whether an Adapter applied a context version at the agreed inference boundary.
- Enforcing Scope, Permission, security, audit, and recovery constraints.

### The Brain does not own
- Agent reasoning, planning, task decomposition, or action selection.
- Tool, browser, terminal, or environment execution.
- Authorization for an Agent to perform external actions.
- A specific LLM, model vendor, or Agent framework.
- Automatic conversion of model-generated content into facts.

**In short: the Agent decides what to think and do; the Brain manages what is remembered, why it is believed, when it is offered, and how it is governed or forgotten.**

## 3. System at a glance

~~~mermaid
flowchart TB
    Agent[Agent: reason, plan, act]
    Adapter[Agent Adapter: telemetry mapping and inference-boundary application]
    Protocol[BMCP: memory context protocol]
    Compiler[Memory Compiler: compile experience into memory]
    Brain[Memory Brain: canonical memory and lifecycle]
    Runtime[Memory Runtime: retrieval and activation]
    Context[Memory Context: task-oriented context]
    Governance[Security & Governance: identity, permission, forgetting, audit]
    Storage[Storage / Index / Cache: persistence and derived indexes]
    Agent <--> Adapter
    Adapter <--> Protocol
    Protocol <--> Compiler
    Protocol <--> Runtime
    Compiler --> Brain
    Brain --> Storage
    Storage --> Runtime
    Runtime --> Context
    Context --> Protocol
    Governance -. governs .-> Compiler
    Governance -. governs .-> Brain
    Governance -. governs .-> Runtime
    Governance -. governs .-> Context
~~~

The diagram shows logical relationships. It does not mean every box must become a separate process, service, or Rust crate.

## 4. The six major parts

### 4.1 Memory Brain — canonical memory authority
Owner D owns canonical Memory identity, versions, evidence/provenance links, relationships, lifecycle, canonical Forget mechanics and Forget Fence. Owner I owns global authorization, retention/legal-hold, external-copy policy, the global Forget target inventory and global completion criteria. The Memory Brain logical area aggregates these responsibilities without transferring either Owner's authority. Global Forget Completion is jointly determined by Owner D and every relevant execution Owner under a completion-evidence contract accepted by those Owners; neither D nor I may declare it unilaterally. The contract remains pending the relevant Owners' acceptance. It answers: What is this memory? Where did it come from? Which version is current? What evidence supports or contradicts it? Does it conflict with other memories? Is it still valid, and should it be archived or forgotten?

Global Forget Completion is jointly determined by Owner D and every relevant execution Owner, based on a completion-evidence contract jointly accepted by those Owners. Neither D nor I may declare global completion unilaterally. The contract remains pending the relevant Owners' acceptance; this direction is not evidence of that acceptance.

### 4.2 Memory Compiler — turning experience into memory
It receives raw events and content, then validates, extracts, normalizes, resolves entities, links evidence, handles conflicts, and consolidates candidate memories.

These states are distinct:
- **Accepted:** the source was durably accepted.
- **Compiled:** the compiler workflow processed it.
- **Canonical Committed:** it was committed to authoritative memory.
- **Indexed:** retrieval indexes were updated.

Acceptance does not mean a memory has been formed, and compilation does not mean indexing has completed.

### 4.3 Memory Runtime — serving memory during interaction
It retrieves candidate memories, evaluates activation value, maintains bounded working sets, and provides recommendations to the Context Manager. Runtime does not own Canonical Memory or Context Version authority.

### 4.4 Memory Context — the memory view needed for a task
It is neither the entire memory database nor the full prompt. It is a scoped, versioned set of memories assembled by the Brain for an Agent, task, environment, permission context, and budget. The Brain applies Add, Update, Remove, Replace, Reorder, and Compact operations to the region it manages. Changes take effect at the agreed next inference-context assembly boundary.

### 4.5 BMCP and Agent Adapter — connecting the Brain to Agents
BMCP defines messages, context delivery, capability negotiation, and acknowledgement semantics. The Adapter maps structured Agent telemetry to Brain contracts and applies Brain-managed context at the Agent's inference boundary. It must not rewrite the Agent's System, Developer, or original user content, nor bypass the Agent's own safety policy.

### 4.6 Security & Governance — cross-cutting controls
Identity, Scope, Permission, retention, Forget, audit, and recovery are system-wide constraints. They apply across ingestion, compilation, storage, retrieval, context delivery, and backup restoration.

## 5. Three primary workflows

### 5.1 From experience to memory

~~~text
Agent / Environment / User
        ↓
Event Ingress
        ↓
Durable Acceptance
        ↓
Memory Compiler (extraction, normalization, evidence linking)
        ↓
Canonical Memory (authoritative commit)
        ↓
Index Updates
        ↓
Available to Memory Runtime
~~~

### 5.2 From memory to inference context

~~~text
Agent Telemetry (task and environment signals)
        ↓
BMCP
        ↓
Retrieval & Activation
        ↓
Context Planner / Editor
        ↓
Context Version / ChangeSet
        ↓
Adapter Delivery
        ↓
Next inference-context assembly boundary
        ↓
Applied Acknowledgement
~~~

Applied proves that the Adapter applied the corresponding version at the agreed boundary. It does not prove that the model noticed, understood, or followed the memory.

### 5.3 Forget and revocation

~~~text
Authorized Forget Request
        ↓
Governance Authorization
        ↓
Forget Fence + Producer Barrier
        ↓
Block old work and late derivatives from publication
        ↓
Purge or suppress Canonical / Index / Cache / Context / Adapter / Backup
        ↓
Collect evidence from every target
        ↓
Global Forget Completion Decision
~~~

**Context Remove is not Forget.** Removing a memory from the current task context does not mean its canonical memory was deleted. Forget must also prevent old work, index rebuilds, cache fills, or offline Adapters from reintroducing forgotten content.

## 6. Five distinctions that must remain clear

| Commonly confused concepts | Correct distinction |
|---|---|
| Event / Memory / Claim | An Event is a captured occurrence or input; a Memory is a retained knowledge asset; a Claim is a proposition it contains or references. |
| Canonical Memory / Memory Context | The former is authoritative memory; the latter is a task-scoped, versioned view. |
| Context Remove / Forget | The former changes current context; the latter is a governed memory revocation and cleanup workflow. |
| Accepted / Applied | Accepted means durably received; Applied means the Adapter applied context at the agreed inference boundary. |
| Confidence / Relevance | Confidence measures support; Relevance measures usefulness for the current task. |

## 7. A–I architecture ownership

| Owner | Authority |
|---|---|
| A — Principal Integration | System integration, cross-module conflict resolution, final architecture decisions |
| B — Domain Model | Domain objects, identity semantics, canonical model |
| C — Agent Integration | Agent Adapter, inference boundary, final-request evidence |
| D — Memory Brain | Canonical Memory identity, versions, lifecycle, canonical Forget mechanics and Forget Fence; D-domain completion predicate |
| E — Memory Compiler | Ingestion, extraction, normalization, evidence, derivative production |
| F — Memory Runtime | Retrieval, activation, working sets, cache |
| G — Memory Context | Context Version, ChangeSet, Delivery intent |
| H — BMCP Protocol | Protocol envelope, messages, versions, acknowledgement semantics |
| I — Security & Governance | Global authorization, retention/legal-hold, external-copy policy, global target inventory and global completion criteria; policy/evidence requirements for joint completion |

Cross-module collaboration does not transfer domain authority. Storage/Consistency provides durable transaction execution; it does not replace domain owners' authority over semantics.

## 8. Current architecture status

- **DECIDED:** The Brain is independent of Agents/models; Canonical Memory and Context are separate; memory is data rather than instruction authority; Scope and Permission are separate; Forget must cover derived representations.
- **CANDIDATE:** A modular Rust monolith for the first deployment; SQLite WAL as the first storage prototype; specific indexes, vector retrieval, inference backends, and transport technologies.
- **OPEN / BLOCKED:** Fact/Claim ADR; atomic D/E/Storage producer admission, Forget Fence, dependency registration, and publication; application-level JF-10 and COC recovery; end-to-end Applied proof; complete Global Forget target closure.
- **TO_VALIDATE:** Real concurrency, crash/recovery, index anti-resurrection, cache invalidation, resource budgets, and P95/P99 performance.

This guide describes the architecture baseline and candidate implementation direction. It does not claim the system has been implemented or passed production acceptance.

## 9. Recommended reading path

1. [Architecture Invariants](../../../00-governance/architecture-invariants.md)
2. [Canonical Terminology](../../../00-governance/terminology.md)
3. [Logical Component Map](../../../01-system-architecture/component-map.md)
4. [Subsystem Responsibility Matrix](../../../01-system-architecture/responsibility-matrix.md)
5. [Domain Model Overview](../../../02-domain-model/domain-model-overview.md)
6. Detailed Owner specifications
7. [Technology Architecture Overview](../13-engineering-decisions/technology-architecture-overview.md)

## 10. Implementation Mapping

| Implementation location | Evidence | Status |
|---|---|---|
| `01-system-architecture/` | Canonical architecture source documents are available for mapping. | ASSET PRESENT |
| `02-domain-model/` | Domain specifications describe intended memory semantics and boundaries. | DOCUMENTED |
| `03-memory-brain/` | Canonical source index and reading companions are available. | ASSET PRESENT |
| `crates/` | Complete architecture-to-code conformance has not been independently established. | UNKNOWN |

## 11. Deviation Register

| ID | Requirement | Evidence | Status |
|---|---|---|---|
| A-DEV-01 | Architecture responsibilities must map to implementation evidence. | Documentation establishes intended boundaries, not complete implementation conformance. | NOT ESTABLISHED |
| A-DEV-02 | Quantitative targets require representative workloads and hardware baselines. | The canonical source explicitly leaves these targets OPEN. | OPEN BY DESIGN |

## 12. Unimplemented and Unverified Items

| ID | Item | Closure condition |
|---|---|---|
| A-OPEN-01 | Complete architecture-to-implementation crosswalk. | Record exact source paths, symbols, tests and reviewed commit evidence. |
| A-OPEN-02 | Cross-component consistency and runtime guarantees. | Obtain independently reviewed integration evidence from responsible Owners. |
| A-OPEN-03 | Quantitative performance and hardware targets. | Define representative workloads, baselines and acceptance criteria. |
| A-OPEN-04 | Retention and physical-erasure guarantees. | Obtain evidence and acceptance from the responsible subsystem Owners and Governance. |

## 13. Responsibility and Ownership

| Responsibility | Role | Human assignment |
|---|---|---|
| Architecture and cross-component boundaries | A — Architecture | NEEDS-HUMAN |
| Domain model | B — Domain Model | NEEDS-HUMAN |
| Agent integration | C — Agent Integration | NEEDS-HUMAN |
| Memory Brain | D — Memory Brain | NEEDS-HUMAN |
| Compiler | E — Compiler | NEEDS-HUMAN |
| Context | G — Context | NEEDS-HUMAN |
| BMCP | H — BMCP | NEEDS-HUMAN |
| Security Governance | I — Security Governance | NEEDS-HUMAN |

---
**Chinese counterpart:** [AI Memory Brain 系统架构总览](../../zh-CN/01-system-architecture/system-overview.md)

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
