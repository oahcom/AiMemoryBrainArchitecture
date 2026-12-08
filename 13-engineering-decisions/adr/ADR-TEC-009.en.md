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

- **Status**: `PROPOSED` (Candidate 2026 selection baseline pending independent Owner review and freeze sign-off; authoring this record does not constitute approval or runtime implementation)
- **Related Issue**: `#3142` (Refs `#1865`, `13-engineering-decisions/decision-register.en.md` §6)

## Context

Architecture must run reliably on a single host with zero external services while enabling Phase 2 substitution of distributed storage, external retrieval, and independent policy planes without rewriting core domain logic.

## Decision

Establishes seven hexagonal port boundaries for Local-First to Cloud-Native evolution, with Phase 1 deployed as a local modular monolith plus optional isolated inference worker.

## Considered Options

- **Selected:** Phase 1 local modular monolith + optional inference worker, freezing seven hexagonal ports: `ActorContext/PolicyGate`, `AdmissionJournal`, `CanonicalStore + ProjectionOwner`, `MemoryCompiler/ModelProvider`, `RetrievalChannel/ContextAssembler`, `AuditAndErasureLedger`, and `StatelessProtocolAdapter`.
- **Rejected:** Premature Phase 1 microservice decomposition (unnecessary network faults and ops overhead); unabstracted direct SQLite coupling across domain layers.

## Consequences

Preserves clean cloud-evolution seams at zero distributed-ops cost; this ADR remains distinct from and non-substitutable for C-DEC-005.

## Assumptions

All cross-layer calls traverse typed port contracts; bypassing `PolicyGate` or `AuditAndErasureLedger` is prohibited.
