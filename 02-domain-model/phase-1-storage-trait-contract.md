---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "c4714731169e704a25f6a3557eee0349dbf026ac97fa55ddaec1ce9454415d82"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-200/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-27"
      last_verification_note: "GOV-DOC-002 classification of a normative root that carried no front-matter: records domain, role and the status the document states in its own body (Status: CANDIDATE implementation seam; no backend is selected). Claims no canonical authority (canonical_status stays Non-Canonical) and records no Owner approval. Pre-metadata content blob: 22ca7cd3777e0132e25f084084610f1e90b60d21."
    usage_status: Active
    modification_status: Modified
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "docs/en/02-domain-model/phase-1-storage-trait-contract.md"
    zh-CN: "docs/zh-CN/02-domain-model/phase-1-storage-trait-contract.md"
---
# Phase 1 Storage Trait Contract

Status: DECIDED (per 14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md)

## Purpose

Define the backend-neutral application port between the pure memory-domain crate and future persistent implementations.

## Operations

- create_memory (with resolved scope)
- read_current
- read_version
- commit_version
- list_changes
- resolve_idempotency

## Commit boundary

A backend implementation MUST treat the immutable version, current-version CAS, idempotency record and canonical commit sequence as one recoverable commit boundary. This trait does not prescribe SQLite DDL or a distributed transaction protocol.

## Safety

Every read/write receives resolved scope, including create_memory. A backend MUST authorize Scope before resolving an idempotency receipt and MUST reject memory_id != new_version.memory_id. A backend MUST NOT use a stale projection as canonical state. expected_current_version is an optimistic-concurrency guard.

## Idempotency

The same idempotency key and request digest may return the original receipt. The same key with a different digest MUST return IdempotencyConflict.

## Explicit non-goals

No SQLite adapter, Event Store, Memory Store facade, network transport, vector/graph index, physical Forget implementation, or production durability claim is included.

## Verification

The crate contains pure Rust contract-shape tests only. They do not prove backend atomicity, crash recovery, serialization, concurrency across processes, or durability.
