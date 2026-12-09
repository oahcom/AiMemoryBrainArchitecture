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

# ADR-TEC-001: Primary Transactional Database and Transaction Model

- **Status**: `PROPOSED` (candidate only; pending independent Owner review and freeze sign-off; authoring implies neither approval nor implementation)
- **Related Issue**: `#3142`, `#1865`; register §6

## Context

Phase 1 requires local ACID transactions without external services; Phase 2 multi-writer cloud deployment requires mature MVCC and HA tooling.

## Decision

Phase 1 selects SQLite WAL, short physical transactions (`BEGIN IMMEDIATE`), and a same-database Transactional Outbox; Phase 2 selects PostgreSQL (mature MVCC, partitioning, and HA). Turso/libSQL is not a core dependency.

## Considered Options

- **Rejected:** Neither libSQL (the separate SQLite fork) nor Turso Database (the distinct Rust rewrite) is adopted as a core dependency: Turso Database remains pre-1.0, its individual features are experimental, and it has not reached 1.0 GA. Its maturity and stability risks, together with post-acquisition roadmap and governance uncertainty, make it unsuitable as a core dependency; raw embedded KV stores are also rejected (lack relational constraints and atomic transactional outbox).

## Consequences

Phase 1 strictly prohibits holding SQLite write locks across network or coordinator waits, decoupling via persistent Intent/Lease state machines; Phase 2 relies on port abstraction for clean PostgreSQL migration.

## Assumptions

Single-node write concurrency is bounded by SQLite's single-writer model (acceptable for Phase 1); PostgreSQL migration preserves upper-layer domain contracts.
