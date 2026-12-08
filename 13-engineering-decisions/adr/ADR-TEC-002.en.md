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

# ADR-TEC-002: Canonical Persistence, Outbox, and Disaster-Recovery Layout

- **Status**: `PROPOSED` (Candidate 2026 selection baseline pending independent Owner review and freeze sign-off; authoring this record does not constitute approval or runtime implementation)
- **Related Issue**: `#3142` (Refs `#1865`, `13-engineering-decisions/decision-register.en.md` §6)

## Context

Event ingress and compile intent must commit atomically to prevent accepted-but-lost work; local DR needs lightweight continuous WAL archiving while honestly distinguishing async PITR from zero-loss HA.

## Decision

Single-transaction atomic persistence + lease-claimed idempotent consumption + Litestream v0.5 async PITR (explicitly async DR, not zero-loss HA); cloud evolution switches to PostgreSQL CDC / message queue.

## Considered Options

- **Selected (Phase 1):** Content-addressed local storage + same-DB SQLite Transactional Outbox + lease-claimed idempotent workers + Litestream v0.5 async PITR.
- **Selected (Phase 2):** PostgreSQL CDC / durable message queue.
- **Rejected:** Dual-writing an external queue (non-atomic, ghost jobs); marketing Litestream as zero-loss HA (contradicts async WAL shipping physics).

## Consequences

Explicitly documents RPO > 0 async DR semantics; retains versioned SQL migration and compatibility checks; cross-authority D/E/Storage atomic publication remains governed by its normative contracts.

## Assumptions

Local filesystem honors `fsync` semantics; object storage hosts Litestream WAL archives in an independent failure domain.
