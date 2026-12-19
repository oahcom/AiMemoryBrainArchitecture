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

- **Status**: `PROPOSED` (candidate only; pending independent Owner review and freeze sign-off; authoring implies neither approval nor implementation)
- **Related Issue**: `#3142`, `#1865`; register §6

## Context

Local disaster recovery needs low-ops continuous WAL archiving and an explicit recovery-point objective.

## Decision

Phase 1 uses content-addressed local files, lease-claimed idempotent workers, and Litestream v0.5 asynchronous WAL PITR (RPO > 0); SQLite Outbox atomicity follows ADR-TEC-001. PostgreSQL CDC / a durable message queue remain Phase 2 candidates pending Owner review, not settled choices; backend selection remains open under Storage contract §2.3.

## Considered Options

- **Rejected:** Dual-writing an external queue (non-atomic, ghost jobs); marketing Litestream as zero-loss HA (contradicts async WAL shipping physics).

## Consequences

Retains versioned SQL migrations and compatibility checks; cross-authority D/E/Storage atomic publication remains governed by its normative contracts.

## Assumptions

Local filesystem honors `fsync` semantics; object storage hosts Litestream WAL archives in an independent failure domain.
