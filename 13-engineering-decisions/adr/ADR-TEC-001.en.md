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

- **Status**: `PROPOSED` (Candidate 2026 selection baseline pending independent Owner review and freeze sign-off; authoring this record does not constitute approval or runtime implementation)
- **Related Issue**: `#3142` (Refs `#1865`, `13-engineering-decisions/decision-register.en.md` §6)

## Context

Phase 1 Local-First requires zero-ops ACID with same-DB atomic outbox; Phase 2 multi-writer cloud requires mature MVCC and HA tooling. Turso/libSQL was acquired by Supabase in 2026-10 and its Rust engine remains beta, introducing stability and governance risk.

## Decision

Phase 1 Local-First locks SQLite WAL with same-database Transactional Outbox; Phase 2 cloud evolution locks PostgreSQL (Turso/libSQL is rejected as a core dependency).

## Considered Options

- **Selected (Phase 1):** SQLite WAL with short physical transactions (`BEGIN IMMEDIATE`) and same-DB Transactional Outbox.
- **Selected (Phase 2):** PostgreSQL (mature MVCC, partitioning, and HA ecosystem).
- **Rejected:** Turso/libSQL (post-acquisition roadmap uncertainty and beta Rust engine); raw embedded KV stores (lack relational constraints and atomic transactional outbox).

## Consequences

Phase 1 strictly prohibits holding SQLite write locks across network or coordinator waits, decoupling via persistent Intent/Lease state machines; Phase 2 relies on port abstraction for clean PostgreSQL migration.

## Assumptions

Single-node write concurrency is bounded by SQLite's single-writer model (acceptable for Phase 1); PostgreSQL migration preserves upper-layer domain contracts.
