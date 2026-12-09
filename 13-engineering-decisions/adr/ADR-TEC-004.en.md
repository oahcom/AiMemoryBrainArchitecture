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

# ADR-TEC-004: Vector Index, Hybrid Retrieval, and Temporal Graph Architecture

- **Status**: `PROPOSED` (candidate only; pending independent Owner review and freeze sign-off; authoring implies neither approval nor implementation)
- **Related Issue**: `#3142`, `#1865`; register §6

## Context

Architecture must balance lightweight local hybrid retrieval with scalable cloud graph association while avoiding unmaintained graph engines.

## Decision

Archived read-only KuzuDB is prohibited. Lexical retrieval follows ADR-TEC-003; Phase 1 vector retrieval uses sqlite-vec (<=100k vectors) or LanceDB (>100k) with SQLite bitemporal adjacency tables/recursive CTEs. Phase 2 uses PostgreSQL `pgvectorscale` (StreamingDiskANN) or Qdrant 1.20+ (native BM25 + weighted RRF) + Graphiti, incorporating HippoRAG 2 passage-fact PPR.

## Considered Options

- **Rejected:** KuzuDB (archived read-only 2025-10-10, unmaintained); standalone Neo4j for Phase 1 (heavyweight ops).

## Consequences

External vector projections MUST follow Owner F’s one-way `IndexWatermark` dependency (`01-system-architecture/system-boundaries.md` §16.5; mapped to `VectorWatermark` in the SQLite vector adapter); Forget visibility/erasure follows D’s canonical contract in `01-system-architecture/forget-fence-and-completion-contract.md` §§10.1–10.3. A watermark is not Forget proof.

`VectorWatermark` is only a derived, rebuildable, non-authoritative adapter projection of the `IndexWatermark` event published by Owner F. The vector adapter MUST NOT issue, advance, renumber, or replace any authoritative D/E/F watermark value. Upstream producers MUST NOT read `VectorWatermark` or treat it as a precondition for publication; publication preconditions remain governed solely by the authoritative D/E/F contracts.

## Assumptions

Phase 1 bitemporal traversal depth is bounded for SQLite recursive CTEs; hybrid fusion scores never bypass hard authorization or ForgetFence filters.
