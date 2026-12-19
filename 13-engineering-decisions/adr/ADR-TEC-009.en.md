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
- **Related Issue**: `#3142`, `#1865`; register §6

## Context

Architecture must run reliably on a single host with zero external services while enabling Phase 2 substitution of distributed storage, external retrieval, and independent policy planes without rewriting core domain logic.

## Decision

Proposes seven hexagonal ports for Owner review in the Local-First to Cloud-Native evolution; Phase 1 uses a local modular monolith plus optional isolated inference worker: `ActorContext/PolicyGate`, `AdmissionJournal`, `CanonicalStore + ProjectionOwner`, `MemoryCompiler/ModelProvider`, `RetrievalChannel/ContextAssembler`, `AuditAndErasureLedger`, and `StatelessProtocolAdapter`.

## Considered Options

- **Rejected:** Premature Phase 1 microservice decomposition (unnecessary network faults and ops overhead); unabstracted direct SQLite coupling across domain layers.

## Consequences

Preserves evolution seams without distributed-ops cost; this ADR covers blueprint TEC-016 and is distinct from, and non-substitutable for, C-DEC-005.

## Assumptions

All cross-layer calls traverse typed port contracts; bypassing `PolicyGate` or `AuditAndErasureLedger` is prohibited.
