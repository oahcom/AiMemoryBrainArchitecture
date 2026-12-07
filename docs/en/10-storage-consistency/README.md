---
document_metadata:
  domain: consistency-recovery
  role: index
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-07"
      last_verification_note: "The directory inventory, indexed document and bilingual counterpart paths were checked against locked origin/main SHA 52dd4e8b09740348825ac8e340dbf07493340f06. This verifies index coverage only; it does not establish backend conformance or production durability."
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
    canonical_scope: "Storage-consistency layer entry index and document navigation"
    canonical_scope_id: "consistency-recovery/storage-consistency-index"
    canonical_scope_keywords:
      - storage-consistency
      - physical-consistency
      - evidence-contract
      - index
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: NO_AUTHORITATIVE_SOURCE
    source_absence_reason: "This bilingual index pair is created directly under the language mirror roots. No authoritative root-level 10-storage-consistency/README.md exists at the locked baseline, so neither language version is designated as the source."
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/README.md"
---

# Storage Consistency — Reading Guide

- Chinese counterpart: [Storage Consistency — 阅读指南](../../zh-CN/10-storage-consistency/README.md)

## Scope

This layer owns the documentation of physical storage consistency and the evidence contract used to demonstrate it. Its scope covers physical transaction consistency, persistence and durability, visibility, recovery, anti-rollback obligations, and the evidence needed to assess whether those obligations are satisfied.

This index provides navigation to the documents that define that scope. It does not independently establish backend implementation conformance, crash-recovery correctness, power-loss safety, restore correctness, or production durability.

## Recommended reading order

1. [Storage Physical Consistency Contract — Candidate](storage-physical-consistency-contract.md) — Defines the candidate physical transaction, durability, visibility, recovery, and anti-rollback obligations, together with the evidence boundaries used to assess physical consistency.

## Indexing convention

Only documents that actually exist in this directory at the locked baseline are listed above. Planned documents are not represented as existing documents and must not be invented as index entries. An entry may be added when its corresponding document actually exists.
