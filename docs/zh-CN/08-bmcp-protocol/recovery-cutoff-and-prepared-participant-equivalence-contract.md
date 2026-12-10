---
document_metadata:
  domain: "protocol"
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
        - "Issue #3726 (PG7-03)：BMCP Recovery-Cutoff（1.0.5）与统一族（1.2.17）跨族等价与 PreparedParticipant 语义验证契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3726（PG7-03）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "三态 BMCP-EQ-RC105-U1217-v1 跨族等价映射、21 字段 Storage.PreparedParticipantReceipt/StorageResolutionProof 验证器与孤儿 SCHEMA PRESENT 生命周期门禁"
    canonical_scope_id: "protocol/recovery-cutoff-prepared-participant-equivalence"
    canonical_scope_keywords:
      - "recovery-cutoff"
      - "prepared-participant"
      - "cross-family-equivalence"
      - "pg7-03"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "08-bmcp-protocol/recovery-cutoff-and-prepared-participant-equivalence-contract.md"
    en: "docs/en/08-bmcp-protocol/recovery-cutoff-and-prepared-participant-equivalence-contract.md"
    zh-CN: null
  steward: "Owner H（主责：BMCP 协议）、Owner A、Owner D、Owner I、Owner G"
---

# BMCP Recovery-Cutoff（`1.0.5`）与统一族（`1.2.17`）跨族等价与 `Storage.PreparedParticipantReceipt` / `StorageResolutionProof` 语义验证契约（`PG7-03`）

- 源规范：[根级完整规范文档](../../../08-bmcp-protocol/recovery-cutoff-and-prepared-participant-equivalence-contract.md)
- 源文件版本：f446d020741ef61e154a1e1e4ee32d6d5ccbec7f
- 英文对应：[BMCP Recovery-Cutoff (1.0.5) <-> Unified (1.2.17) Cross-Family Equivalence and Storage.PreparedParticipantReceipt / StorageResolutionProof Validator Contract](../../en/08-bmcp-protocol/recovery-cutoff-and-prepared-participant-equivalence-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3726` / `PG7-03` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-05`、`I-14`、`I-16`、`I-17`、`I-20`、`I-22`、`I-23`、`I-24`，严禁新增 `I-25`）。

## 1. 跨族三态等价映射与 21 字段语义验证器

- `BMCP-EQ-RC105-U1217-v1`（`EQUIVALENT | SUPERSEDED_BY_UNIFIED | OPEN`）标定 `1.0.5` `secondary_high_waters` 不可满足冲突与 `RECOVERY_EPOCH_COMPLETED` 漂移，强制将 `storage-prepared-participant-proof` 纳入 `equivalence_required_families` 并闭合 6 处类型/键名/枚举漂移（`non_publication_proof_ref`、`IN_DOUBT`）。
- 强制 21 字段锚点校验，Owner I/G 裁决权威不可达必返 `UNKNOWN`（`BMCP-SPP-004`）且 Fail-Closed。

## 2. 孤儿消息生命周期门禁与验收门禁（`GATE-PG7-03-01`..`06`）

- 6 个孤儿 `SCHEMA PRESENT` 消息须齐备规范章节 + 确定性验证规则 + `>=1` 正向 / `>=3` 负向向量 + `Owner H + Owner A` 双签；定义 `BMCP-EQ-001..003`、`BMCP-SPP-001..005` 及 `GATE-PG7-03-01..06`。
