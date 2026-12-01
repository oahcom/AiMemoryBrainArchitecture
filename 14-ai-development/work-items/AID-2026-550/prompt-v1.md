---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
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

Implement deep architectural convergence for AID-2026-550: establish D as the sole issuer of logical Fence generation and commit cursor, I as the sole issuer of PermissionEpoch, and prohibit SQLite Storage from minting local logical sequences. Implement fail-closed authoritative projection validation, regression/conflict rejection, authority watermarks, and staged anti-resurrection backup restoration across event-store and storage crates. Integrate authoritative fences into all canonical read, mutation, and idempotency gates. Deliver executable E2E-VS-01 coverage across canonical storage, context construction, delivery adapter, forget suppression, anti-rollback, and real-schema SQLite backup restoration. Validate with workspace tests, Clippy with warnings denied, and formatting checks.
