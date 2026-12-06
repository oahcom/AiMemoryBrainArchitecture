---
document_metadata:
  domain: system-architecture
  role: architecture-roadmap
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Approved
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: content-hash
        value: "4d0530c2957aa04ede121c6fdaac934aa51913c549a5669104fb7ef6bedd480f"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-905/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-05"
      last_verification_note: "Architecture-roadmap scope realignment only. No implementation or production verification is claimed."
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
    canonical_scope: "Informative staged architecture roadmap and module navigation. Normative contract authority remains with the applicable approved architecture specifications and decision records."
    canonical_scope_id: "system-architecture/architecture-roadmap"
    canonical_scope_keywords:
      - "architecture-roadmap"
      - "architecture-milestones"
      - "module-navigation"
      - "contract-authority-separation"
      - "architecture-status"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Architecture Roadmap

## 1. Purpose and Architecture-First Principle

This document is an informative roadmap for the architecture-design and specification-convergence work of AI Memory Brain.

AI Memory Brain is an architecture-first project. Product-level runtime implementation, integrated product delivery, and production validation are outside the completion claims of this roadmap.

The roadmap defines:

- Architecture-design milestones.
- The intended order of specification convergence.
- Logical module navigation.
- The relationship between normative architecture contracts and implementation-specific mappings.
- The status vocabulary used to communicate architectural maturity.

It does not define a Rust implementation schedule, prescribe Cargo compilation order, authorize code changes, or claim that a documented capability has been implemented.

### 1.1 Architecture Contract Authority

Architecture contract authority belongs to the applicable approved normative specifications and their formally recorded decisions.

The V3 Architecture Freeze Contract, including its stated scope and authority rules, remains normative for the decisions it covers.

A contract establishes the required semantics, responsibilities, boundaries, invariants, state transitions, and failure behavior within its approved scope.

This roadmap does not amend, duplicate, or supersede those requirements.

### 1.2 Implementation Mapping

Implementation mapping describes how a particular implementation realizes an architecture contract.

Examples include:

- Physical source-code and package boundaries.
- Crate dependency graphs.
- Language-specific module organization.
- Database adapter placement and DDL ownership.
- Feature-gated dependencies.
- Build and compilation ordering.
- CI jobs, executable tests, and implementation evidence.

These details must not be inferred from logical architecture diagrams or roadmap milestones.

Where an approved normative contract explicitly freezes an implementation boundary, that requirement remains authoritative within its stated scope. This roadmap neither weakens nor independently extends it.

Implementation mappings and evidence records cannot create new contract authority, declare a canonical current version, or turn an unverified capability into an accepted architectural fact.

### 1.3 Architectural Progression

Progress is measured by the maturity and consistency of architecture specifications, not by the number of crates, source files, tests, or completed engineering tasks.

A milestone is complete only when its architecture-level deliverables have an explicit status, identifiable authority source, documented boundaries, and reviewable acceptance criteria.

Implementation completion and production readiness are separate claims requiring their own evidence.

## 2. Strategic Architecture Pillars

### Pillar A — Architecture and Domain Contract Convergence

Establish consistent domain semantics, system boundaries, ownership, lifecycle rules, and cross-module invariants.

Resolve contradictions between specifications without silently promoting proposals or unresolved decisions into normative requirements.

### Pillar B — Canonical Memory Architecture

Define the conceptual and contractual model for durable memory, events, claims, entities, evidence, provenance, versioning, revision, and conflict handling.

Establish the relationships between canonical memory authority and its derived representations.

### Pillar C — Runtime, Context, and Governance Architecture

Specify retrieval, activation, working context, synchronization, applied-context evidence, forgetting, retention, authorization, consistency, and recovery.

Keep lifecycle and authority invariants independent of any particular implementation language or package layout.

### Pillar D — Interoperability Architecture

Define the boundaries between Memory Brain, BMCP, and external Agent Adapters.

Specify capability negotiation, protocol semantics, versioning, delivery, application acknowledgement, reconciliation, and cross-agent portability.

### 2.1 Logical Module Navigation

The following modules describe architecture responsibilities. They are not physical deployment units, Cargo packages, or dependency-order instructions.

| Logical area | Architecture responsibility | Navigation |
|---|---|---|
| System architecture | Mission, boundaries, logical components, and data flows | `01-system-architecture/` |
| Memory domain | Canonical identity, semantics, lifecycle, and evidence | `02-memory-domain/` |
| Memory compiler | Ingestion, extraction, normalization, and consolidation | `03-memory-compiler/` |
| Memory runtime | Retrieval, activation, and working-context planning | `04-memory-runtime/` |
| Agent integration | Context application and adapter boundaries | `07-agent-integration/` |
| BMCP protocol | Protocol contracts and interoperability | `08-bmcp-protocol/` |
| Storage consistency | Persistence, transaction semantics, recovery, and consistency | `10-storage-consistency/` |

The module names are navigation aids. Their detailed responsibilities and normative constraints must be read from the corresponding authoritative specifications.

## 3. Five Architecture Milestones

The five milestones below correspond directly to the five stages in `README.md` §6.

They describe specification maturity, not implementation phases or delivery commitments.

### Stage 1 — Architecture and Domain Contracts

**Objective**

Converge the foundational architecture and domain contracts.

**Architecture scope**

- System boundaries and logical responsibilities.
- Canonical identity and domain semantics.
- Memory lifecycle and revision principles.
- Ownership and authority boundaries.
- Scope, permissions, and critical invariants.
- Explicit classification of decided and unresolved requirements.

**Architecture deliverables**

- Consistent system and domain architecture specifications.
- Traceable ownership and responsibility definitions.
- Identified contradictions, dependencies, and unresolved decisions.
- Explicit acceptance criteria for subsequent architecture stages.

**Milestone exit condition**

The foundational contracts are mutually consistent, their authority sources are identifiable, and remaining OPEN or CANDIDATE items are explicitly recorded.

### Stage 2 — Canonical Memory Architecture

**Objective**

Converge the architecture governing canonical memory and its lifecycle.

**Architecture scope**

- Event and memory semantics.
- Claims, entities, relations, evidence, and provenance.
- Canonical identity and versioning.
- Revision, supersession, and conflict handling.
- Canonical commit and authority boundaries.
- Relationships between canonical records and derived representations.

**Architecture deliverables**

- Canonical memory conceptual model.
- Lifecycle and state-transition specifications.
- Evidence and provenance requirements.
- Canonical authority and consistency contracts.

**Milestone exit condition**

Canonical memory concepts, lifecycle transitions, and authority boundaries are specified consistently, with unresolved semantics explicitly classified.

### Stage 3 — Runtime and Context Application Architecture

**Objective**

Converge the architecture connecting canonical memory to agent execution contexts.

**Architecture scope**

- Retrieval and activation semantics.
- Working-set and context planning.
- Context versioning and synchronization.
- Snapshot and delta semantics.
- Delivery and application acknowledgement.
- Adapter application boundaries and reconciliation.

**Architecture deliverables**

- Runtime responsibility and interface contracts.
- Context lifecycle and synchronization specifications.
- Applied-context evidence requirements.
- Explicit failure and reconciliation semantics.

**Milestone exit condition**

The architecture distinguishes context preparation, delivery, application, and acknowledgement, and defines the corresponding authority and version relationships.

### Stage 4 — Governance and Recovery Architecture

**Objective**

Converge the architecture governing memory safety, lifecycle enforcement, and recovery.

**Architecture scope**

- Authorization and scope enforcement.
- Forgetting and retention semantics.
- Derived-data invalidation.
- Publication and consistency boundaries.
- Recovery and restoration invariants.
- Auditability and security requirements.
- Failure, retry, replay, and non-resurrection properties.

**Architecture deliverables**

- Governance and lifecycle contracts.
- Forget and derived-data consistency specifications.
- Recovery and failure-state definitions.
- Security invariants and architecture-level acceptance criteria.

**Milestone exit condition**

The relevant governance and recovery contracts identify their authority sources, failure boundaries, and required evidence without claiming that implementation verification has passed.

### Stage 5 — Interoperability and Adoption Architecture

**Objective**

Converge the architecture needed for independent integrations and cross-agent portability.

**Architecture scope**

- BMCP protocol boundaries and compatibility.
- Agent Adapter responsibilities.
- Capability negotiation and version semantics.
- Delivery, acknowledgement, and reconciliation.
- Independent conformance requirements.
- Integration boundaries and portability criteria.

**Architecture deliverables**

- Interoperability architecture specifications.
- Protocol and adapter responsibility definitions.
- Versioning and compatibility requirements.
- Independent conformance and adoption criteria.

**Milestone exit condition**

The architecture defines how independent integrations can use the same canonical memory authority without depending on one model vendor or Agent framework.

A milestone does not declare a BMCP canonical current version, publish a protocol release, or establish production conformance. Those matters remain governed by their respective authority records and acceptance requirements.

## 4. Architecture Authority and Evidence Boundaries

The following hierarchy prevents a roadmap statement, implementation detail, or evidence summary from being mistaken for a normative decision.

| Information category | Authority and permitted use |
|---|---|
| Approved normative architecture contracts | Establish binding requirements within their approved scope |
| Formal architecture and Owner decision records | Establish the decisions and limitations explicitly recorded in those records |
| This architecture roadmap | Provides informative milestone sequencing and module navigation |
| Implementation mappings | Describe implementation-specific realization of approved contracts |
| RT evidence ledger | Records validation evidence and gaps; does not replace the normative V3 contract |
| README | Provides an informative bilingual project overview and navigation entry point |

### 4.1 Contract Precedence

Where an informative roadmap statement conflicts with an applicable normative contract, the normative contract governs.

Where a decision record explicitly limits its scope or lists exclusions, those exclusions remain effective.

In particular:

- A Phase 1 protocol baseline decision does not independently declare a canonical current schema version.
- A documented architecture does not establish implementation completeness.
- A test result does not automatically establish the full acceptance of a contract.
- An implementation mapping does not independently transfer contract ownership.
- Documentation-only approval does not replace outstanding implementation-side obligations.

### 4.2 Evidence Separation

Architecture maturity, implementation maturity, and validation maturity must be reported separately.

The following are distinct claims:

1. A requirement has been specified.
2. A decision has been formally accepted.
3. An implementation realizes the requirement.
4. Required tests have been executed.
5. The acceptance criteria have been satisfied.
6. Production behavior has been validated.

Evidence for one claim must not be used as a substitute for another.

## 5. Normalized Architecture Specification Queue

Maintain one traceable specification queue organized around architecture questions rather than implementation tasks.

The queue has five categories:

1. **Foundational contracts:** system boundaries, domain semantics, identity, ownership, and authority.
2. **Lifecycle contracts:** canonical memory, revision, conflict, forgetting, and retention.
3. **Cross-module contracts:** runtime, context, storage consistency, protocol, and adapter interactions.
4. **Safety and failure contracts:** authorization, security, concurrency, recovery, and non-resurrection.
5. **Conformance requirements:** architecture-level acceptance criteria and the evidence needed to establish them.

Every queue item must identify:

- A stable identifier.
- Its architecture topic and scope.
- The responsible specification or decision authority.
- Its current status.
- Related contracts and dependencies.
- Its acceptance criteria.
- Relevant evidence or unresolved questions.

The queue is an index of architecture work. It does not authorize implementation or independently change a source document's authority.

## 6. Architecture Status Vocabulary

Use the following vocabulary consistently.

- `DECIDED`: A decision has been explicitly accepted within a defined scope.
- `CANDIDATE`: A proposed design awaiting the required decision.
- `TO_VALIDATE`: A specified property or requirement awaiting the required validation evidence.
- `OPEN`: An unresolved question without an authoritative decision.
- `BLOCKED`: Progress is prevented by an identified prerequisite or unresolved dependency.

These labels describe decision or specification status. They do not describe production readiness.

Evidence status must remain separate from architecture status. Where the RT evidence ledger uses `PROVEN`, `PARTIAL`, `NO-TEST-EXISTS`, or `PENDING`, those labels retain their own evidence-specific meanings.

A `DECIDED` contract does not imply that its implementation is complete or validated.

A `TO_VALIDATE` requirement must not be promoted to validated merely because its conceptual design has been documented.

A `CANDIDATE` item must not be represented as an approved requirement.

Phase 2 proposals must remain explicitly distinguished from applicable Phase 1 decisions.

## 7. Architecture Change Control

Changes to this roadmap may update:

- Architecture milestone descriptions.
- Specification convergence priorities.
- Logical module navigation.
- References to applicable normative contracts and decision records.
- Informative descriptions of architecture maturity.

Such changes must not independently:

- Amend an approved architecture contract.
- Reassign normative ownership.
- Change a decision's approval status.
- Declare a canonical current protocol or schema version.
- Authorize physical package restructuring.
- Approve implementation completion or production acceptance.
- Weaken security, authorization, consistency, forgetting, or recovery invariants.

A substantive contract change must be made in the specification that owns the affected requirement and must follow the applicable decision and approval process.

Implementation mappings must be reconciled with accepted contract changes, but must not be used to redefine those contracts.

The README remains an informative project entry point. Its five-stage roadmap must preserve the same milestone meanings and ordering as this document.

## 8. Reference Documents

The following documents provide the principal navigation and authority references:

- `README.md` — project positioning and the five-stage architecture roadmap.
- `docs/README.md` — documentation portal and reading paths.
- `01-system-architecture/system-overview.md` — system mission and boundaries.
- `01-system-architecture/component-map.md` — logical component responsibilities.
- `01-system-architecture/responsibility-matrix.md` — responsibility boundaries.
- `13-engineering-decisions/architecture-freeze-v3-contract.md` — normative V3 architecture decisions.
- `13-engineering-decisions/rt-evidence-ledger.md` — informative RT validation evidence and outstanding gaps.
- `14-ai-development/adr/` — formal architecture and engineering decision records.

References are navigation aids. Their presence does not change the approval status or authority of the referenced document.

---

**Document status:** Informative architecture roadmap.

**Implementation status:** Not established by this document.

**Production validation status:** Not established by this document.
