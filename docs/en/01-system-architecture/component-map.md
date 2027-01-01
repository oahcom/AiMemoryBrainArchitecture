---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "1bebae99383e342f0b6bf1d2cd21c9bf5e48a9c9e2fcd1563dffd0fa4c99a273"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: Verified
      last_verification_note: "Owner-authorized classification direction for AID-2026-11-26-GOV-DOC-01; not a formal approval record. Pre-metadata content blob: 062e1a2f74690b24ff56365e964c31a4c506d929. Earlier repository revisions recorded decision_status as Approved by Architecture Governance. The current record is Under-Review with Pending-Reapproval, while verification_status remains Verified. None of these historical or current classification and evidence-verification states constitutes a formal approval or substantive verification proof; they do not establish natural-person Owner acceptance or exact-version A-I plus Storage composition acceptance. Issue #1865 remains OPEN."
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Logical system component map"
    canonical_scope_id: architecture/logical-system-component-map
    canonical_scope_keywords:
      - subsystem
      - owner
      - capability
      - component-boundary
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "01-system-architecture/component-map.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/component-map.md"
---
# Logical System Component Map

- Document ID: SYS-COMP-001
- Version: 1.0
- Source: [Normative source specification](../../../01-system-architecture/component-map.md)
- Chinese counterpart: [逻辑系统组件图](../../zh-CN/01-system-architecture/component-map.md)
- Status: DECIDED logical responsibility baseline; implementation boundaries remain design-dependent

This map describes responsibility boundaries. It does not prescribe process, service, or crate boundaries.

## Level 0 — System

**AI Memory Brain** — model- and Agent-independent memory infrastructure.

## Level 1 — Subsystems

### SYS-MEMORY-BRAIN — canonical memory authority

| ID | Logical subsystem | Primary responsibility |
|---|---|---|
| MB-01 | Memory Domain Model | Canonical object semantics, identifiers, typed relations, temporal and epistemic metadata |
| MB-02 | Canonical Memory Store | Durable persistence, version history, canonical reads/writes |
| MB-03 | Memory Lifecycle Manager | Candidate, Consolidated, Active, Superseded, Archived, Rejected, Forgotten lifecycle transitions and policy (Claim epistemic status is separate) |
| MB-04 | Entity & Relationship Manager | Entity identity, resolution, typed relations, graph consistency |

### SYS-MEMORY-COMPILER — experience-to-memory transformation

| ID | Logical subsystem | Primary responsibility |
|---|---|---|
| MC-01 | Event Ingestion Engine | Validate, scope, deduplicate, and durably accept events |
| MC-02 | Extraction & Normalization Engine | Extract candidate memories/claims and normalize structure |
| MC-03 | Evidence & Provenance Manager | Attach source spans, evidence, derivation lineage, and trust metadata |
| MC-04 | Consolidation & Conflict Resolver | Deduplicate, merge, version, qualify, and preserve conflicting claims |

### SYS-MEMORY-RUNTIME — memory serving and context control

| ID | Logical subsystem | Primary responsibility |
|---|---|---|
| MR-01 | Memory Retrieval Engine | Route queries and retrieve candidates across structured, lexical, semantic, temporal, and relational indexes |
| MR-02 | Memory Activation Policy Engine | Decide what memory should be activated, when, and why |
| MR-03 | Memory Context Manager (MCM) | Plan, edit, version, budget, and reconcile scoped memory contexts |
| MR-04 | Context Synchronization Engine | Deliver snapshots/deltas and track adapter acknowledgements and applied versions |

### SYS-CROSS-CUTTING — cross-cutting infrastructure

| ID | Logical subsystem | Primary responsibility |
|---|---|---|
| XF-01 | Storage, Index & Cache Infrastructure | Persistence primitives, index maintenance, cache and runtime working-set support |
| XF-02 | Scope, Permission & Governance Engine | Authorization, isolation, retention, forgetting, audit policy |
| XF-03 | Protocol Gateway & Adapter Contracts | BMCP validation, capability negotiation, telemetry and context message boundaries |
| XF-04 | Consistency, Recovery & Observability | Idempotency, replay, reconciliation support, health, tracing, metrics, audit correlation |

## Owner A–I authority crosswalk

The Level-1 groups below are logical aggregations, not Owner identities and not one-to-one ownership assignments. The Owner namespace is exclusively A–I:

| Logical group | Primary Owner authority | Supporting Owners | Authority boundary |
|---|---|---|---|
| SYS-MEMORY-BRAIN | Owner B for domain semantics; Owner D for canonical Memory identity, persistence/lifecycle and Forget Fence; Owner I for global policy | Owner E, Owner F, Owner G as their workflows require | Aggregate group has no single Owner. Owner B defines domain meaning; Owner D owns canonical mechanics; Owner I owns authorization, retention/legal-hold, external-copy policy and global completion criteria. |
| SYS-MEMORY-COMPILER | Owner E | Owner B, Owner D, Owner I | Owner E owns ingestion/compilation and derivative production; Owner B owns semantic definitions; Owner D controls canonical acceptance/lifecycle; Owner I controls authorization and policy. |
| SYS-MEMORY-RUNTIME | Owner F for retrieval/activation; Owner G for Memory Context authority | Owner B, Owner D, Owner C, Owner H | Owner F owns retrieval/activation; Owner G owns context semantics/version; Owner D remains canonical source; Owner C applies at Agent inference boundary; Owner H owns BMCP wire/protocol semantics. |
| SYS-CROSS-CUTTING | Owner I for global security/governance policy; Owner H for BMCP protocol; Owner C for Agent-side integration | Owner A, Owner B, Owner C, Owner D, Owner E, Owner F, Owner G, Owner H, Owner I according to the specific contract | Storage/consistency execution is shared and contract-specific; no aggregate Owner is invented. Owner A retains cross-system integration/conflict-resolution authority. |

Subsystem IDs (for example, MB-01, MC-01, MR-01, XF-01) identify logical components only. They are not Owner IDs.

## External participants

| Participant | Owns | Does not delegate to Brain |
|---|---|---|
| Agent | Reasoning, planning, action selection, tool execution | Brain does not become its planner or executor |
| LLM / Inference Runtime | Model inference and token processing | Brain does not own model internals |
| Agent Adapter | Mapping telemetry and applying context at inference boundaries | Adapter does not redefine Brain memory policy |
| Environment Adapter | Environment events and state observations | Brain does not actuate the environment |
| Skill Library | Executable skills and procedures | Memory records experience; it is not automatically executable code |

## Primary relationships

- Event Ingestion writes durable events and emits accepted-event references to the Compiler.
- Compiler creates candidate memory assets through Brain-owned domain and lifecycle contracts.
- Evidence/Provenance links every derived asset to its origins.
- Consolidation updates canonical assets and publishes change events for indexes and runtime reconciliation.
- Retrieval supplies candidates to Activation and Context Planning.
- Activation Policy evaluates task/telemetry signals and requests context changes.
- MCM is authoritative for each managed context's version sequence.
- Context Synchronization transports snapshots/deltas and records Adapter acknowledgement.
- Governance applies across ingestion, reads, mutations, synchronization, retention, and forgetting.
- Consistency/Recovery coordinates replay, idempotency, repair, and observability across subsystem boundaries.

## Architectural caution

The 16 logical components above are a map of responsibilities, not a mandate to create 16 deployable units. Detailed design may merge or split implementation modules while preserving the ownership boundaries and invariants.

## Owner reference namespace and citation rule

- Formal accountability references use the exact form `Owner A` through `Owner I`. A bare letter (A–I) is not an Owner citation.
- Logical subsystem references use their `SYS-*` identifier (for example, `SYS-MEMORY-COMPILER`); do not cite a subsystem by a bare letter.
- Responsibility Matrix capability/component labels and P/S participation markers are a separate taxonomy. They do not identify an accountable Owner.
- When a sentence needs both a subsystem and an Owner, name both explicitly (for example, “SYS-MEMORY-COMPILER; accountable Owner E”). Do not infer one from the other.
- Automated checks for the Owner-reference namespace rule are implemented by `scripts/check_owner_namespace_references.py` and run in CI. The checker is read-only and scoped to registered architecture entry-point documents; Issue #1237 is closed, and passing these bounded checks is not a semantic proof of the prose.

## Local-first consistency and decision-owner crosswalk (Bug-02 / #2908)

Logical components and Owners are distinct namespaces and may map many-to-many. For each decision point below, the named Owner alone has final adjudication authority; supporting Owners retain their own domain authority and provide evidence or execute bounded steps.

| Decision point | Logical components (examples) | Sole final Owner | Supporting participation (not co-adjudication) |
|---|---|---|---|
| Canonical normative-write durability and success confirmation | MB-02 Canonical Memory Store; MC-01 Event Ingestion | Owner D | Owner E proposes/accepts source events; physical executor supplies durable receipt |
| Cross-partition snapshot cut completeness | MB-02; MR-01 Retrieval; XF-04 Consistency/Recovery | Owner D | Owner F and Owner G consume the proven cut; participating partition Owners supply cursor evidence |
| Derived-index freshness and lag decision | MR-01 Retrieval; XF-01 Storage/Index/Cache | Owner F | Owner D publishes canonical progress; Owner E publishes accepted-event progress |
| Forget anti-rollback policy gate | XF-02 Governance; XF-04 Consistency/Recovery | Owner I | Owner D supplies canonical ForgetFence state; each execution Owner supplies suppression evidence |
| Offline/restart recovery readiness | XF-04 Consistency/Recovery and affected components | Owner A (system-level readiness coordination only) | Each domain Owner attests its own evidence; Owner A cannot replace domain or policy authority |

The five budget thresholds and seven mandatory Fail-closed conditions are normatively defined in `system-boundaries.md` §16. This component map does not create a Storage/Consistency Owner or transfer canonical, policy, protocol, context, or Agent authority.
