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
    en: "docs/en/10-storage-consistency/README.md"
    zh-CN: null
---

# Storage Consistency — 阅读指南

- 英文对应：[Storage Consistency — Reading Guide](../../en/10-storage-consistency/README.md)

## 范围

本层负责物理存储一致性文档及用于证明该一致性的证据契约。其范围涵盖物理事务一致性、持久化与耐久性、可见性、恢复、防回滚义务，以及评估这些义务是否得到满足所需的证据。

本索引为定义上述范围的文档提供导航。本索引本身不独立证明后端实现符合性、崩溃恢复正确性、断电安全性、恢复操作正确性或生产环境耐久性。

## 推荐阅读顺序

1. [Storage 物理一致性合同——候选规范](storage-physical-consistency-contract.md) — 定义物理事务、耐久性、可见性、恢复及防回滚方面的候选义务，以及用于评估物理一致性的证据边界。

## 索引约定

以上仅列出锁定基线时该目录中实际存在的文档。计划中的文档不会被表示为已经存在的文档，也不得虚构为索引条目。只有在相应文档实际存在后，才可以添加对应索引条目。
