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

- **Status**: `PROPOSED` (Candidate 2026 selection baseline pending independent Owner review and freeze sign-off; authoring this record does not constitute approval or runtime implementation)
- **Related Issue**: `#3142` (Refs `#1865`, `13-engineering-decisions/decision-register.en.md` §6)

## Context

Upstream KuzuDB was officially archived read-only on 2025-10-10, making dependency an unacceptable supply-chain hazard; architecture must balance lightweight local hybrid retrieval with scalable cloud graph association.

## Decision

Strict prohibition on archived read-only KuzuDB; Phase 1 uses FTS5 + LanceDB (>100k vectors) / sqlite-vec (<=100k) + SQLite bitemporal adjacency tables/recursive CTEs; Phase 2 uses PostgreSQL pgvectorscale or Qdrant 1.20+ + Graphiti, incorporating HippoRAG 2 PPR association.

## Considered Options

- **Selected (Phase 1):** SQLite FTS5 + LanceDB (>100k vectors) / sqlite-vec (<=100k) + SQLite bitemporal adjacency tables and recursive CTEs.
- **Selected (Phase 2):** PostgreSQL `pgvectorscale` (StreamingDiskANN) or Qdrant 1.20+ (native BM25 + weighted RRF) + Graphiti, incorporating HippoRAG 2 passage-fact PPR association.
- **Rejected:** KuzuDB (archived read-only 2025-10-10, unmaintained); standalone Neo4j for Phase 1 (heavyweight ops).

## Consequences

Eliminates KuzuDB abandonment risk; external vector indexes (LanceDB/Qdrant) MUST enforce `VectorWatermark` and Forget erasure gates to prevent ghost-vector leakage.

## Assumptions

Phase 1 bitemporal traversal depth is bounded for SQLite recursive CTEs; hybrid fusion scores never bypass hard authorization or ForgetFence filters.
