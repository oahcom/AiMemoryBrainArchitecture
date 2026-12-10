---
document_metadata:
  domain: "agent-integration"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3725 (PG7-02): English mirror of atomic context_version publication, S3 notification dedup canonicalization, and OD-03 cache economics contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3725 (PG7-02); runtime verification remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "CAS-guarded context_version publication with JCS SnapshotEquivalenceDigest, UAX #15 NFC S3 dedup canonicalization, and provider-agnostic OD-03 cache economics"
    canonical_scope_id: "agent-integration/context-staging-atomic-publication-cache-economics"
    canonical_scope_keywords:
      - "context-staging"
      - "atomic-publication"
      - "s3-dedup"
      - "od-03"
      - "pg7-02"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "07-agent-integration/context-staging-atomic-publication-and-cache-economics-contract.md"
    en: null
    zh-CN: "docs/zh-CN/07-agent-integration/context-staging-atomic-publication-and-cache-economics-contract.md"
  steward: "Owner C (Primary: Agent Integration), Owner G, Owner D, Owner F"
---

# Context Staging Atomic `context_version` Publication, S3 Notification Dedup Canonicalization, and `OD-03` Cache Economics Contract (`PG7-02`)

- Source specification: [Canonical root contract](../../../07-agent-integration/context-staging-atomic-publication-and-cache-economics-contract.md)
- Source revision: da9900a931cdac5b73890425ae0c2cd9cbd860cf
- Chinese counterpart: [原子 context_version 发布、S3 通知去重键规范化与 OD-03 缓存经济学契约](../../zh-CN/07-agent-integration/context-staging-atomic-publication-and-cache-economics-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3725` / `PG7-02`; binds to `I-07`, `I-08`, `I-09`, `I-17`, `I-19`, `I-20`, `I-22`, `I-23`, `I-24`; no `I-25`).

## 1. Atomic Publication & S3 Notification Dedup

- `ContextPublicationContract` enforces `(expected_prior_context_version, writer_lease_epoch)` CAS, `tier asc -> priority desc -> entry_id asc` precheck, RFC 8785 JCS `SnapshotEquivalenceDigest`, and verbatim `PG7-01` `ForgetFence` freshness validation.
- `S3NotificationAndCoolingContract` canonicalizes dedup keys via `UAX #15 NFC -> casefold -> trim -> UTF-16 sorted tags` (`tags_empty_sentinel: true`), defines 5 result classes, and forbids cooling from suppressing user retrieval or `ForgetFence` invalidation.

## 2. `OD-03` Cache Economics & Gates (`GATE-PG7-02-01`..`06`)

- `C/B = H * r + (1 - H) * w + S_amortized / B`, excludes `security_invalidation_excluded_tokens`, marks Schmitt-trigger thresholds `[TO_VALIDATE]`, and verifies `GATE-PG7-02-01..06`.
