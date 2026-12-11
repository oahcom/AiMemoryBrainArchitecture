---
document_metadata:
  domain: "consistency-recovery"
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
        - "Issue #3519 (SR21-06)：物理一致性跨 Owner 验收映射、FTS5 晋升三条件门禁与 DF-05 端到端延迟预算协议中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3519（SR21-06）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "废弃幽灵 Storage 标签并映射至 Owner G+D+I、5/5 同 SHA 签收、FTS5 三条件晋升门禁与 DF-05 稳态/风暴分离延迟预算协议"
    canonical_scope_id: "consistency-recovery/physical-consistency-acceptance-fts5-df05-budget"
    canonical_scope_keywords:
      - "cross-owner-acceptance"
      - "fts5-promotion-gate"
      - "df-05-latency"
      - "sr21-06"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "10-storage-consistency/physical-consistency-acceptance-fts5-promotion-and-df05-budget-contract.md"
    en: "docs/en/10-storage-consistency/physical-consistency-acceptance-fts5-promotion-and-df05-budget-contract.md"
    zh-CN: null
  steward: "Owner G（主责：存储与上下文）、Owner D（记忆脑）、Owner E（记忆编译器）、Owner F（记忆运行时）、Owner I（安全）、Owner A（系统架构）"
---

# 物理一致性跨 Owner 验收映射、FTS5 晋升三条件门禁与 `DF-05` 端到端延迟预算协议（`SR21-06`）

- 源规范：[根级完整规范文档](../../../10-storage-consistency/physical-consistency-acceptance-fts5-promotion-and-df05-budget-contract.md)
- 源文件版本：3dd089ad6c60466d4349b709e303330279c71299
- 英文对应：[Physical Consistency Cross-Owner Acceptance, FTS5 Promotion Gate, and DF-05 End-to-End Latency Budget Contract](../../en/10-storage-consistency/physical-consistency-acceptance-fts5-promotion-and-df05-budget-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3519` / `SR21-06`、闭合 `DF-05` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-16`、`I-20`、`I-22`、`I-23`、`I-24`，严禁在 `I-24` 之外新增不变量）。

## 1. 跨 Owner 验收映射与 FTS5 晋升三条件门禁

- 正式废弃非权威 `Storage` 幽灵标签（零第 10 位 Owner），映射至 **`Owner G + Owner D + Owner I`**；要求 `Owner D, E, G, I, A` 5/5 绑定同一 Commit SHA 签收、`self_approval_forbidden: true`，并抄送 `Owner F` 顾问通知。
- `FTS5PromotionGatePredicate` 三条件合取：(1) `external_content_sync_verified`（`Owner G`）；(2) `concurrent_read_write_isolation_verified`（`Owner D`，强制 `read_uncommitted = OFF`）；(3) `forget_erasure_and_integrity_check_verified`（`Owner I`，绑定 `SR19-06` 证据 SHA-256），强制 `auto_promote_only_if_all_true: true` 与 `revert_to_to_validate_on_regression: true`。

## 2. `DF-05` 延迟预算协议与可证伪验收门禁（`GATE-SR21-06-01`..`06`）

- 冻结 `acceptance`、`recall`、`sync`、`forgetting`（明确止于 `physical_purge_complete_ms`，`I-20`）4 条端到端路径起止边界，测量 MUST 分离 `STEADY_STATE` 与 `COMPACTION_OR_FORGET_STORM`（`pooling_forbidden: true`），输出 `p50/p95/p99`、`sample_count`、`tail_error_rate`，数值预算均标 `TO_VALIDATE`（`I-22`）。
- `GATE-SR21-06-01..06` 验证幽灵标签废弃与 5/5 签收、FTS5 三条件门禁、`read_uncommitted = OFF` 与 `SR19-06` 摘要、`DF-05` 边界、工况禁池化与 `TO_VALIDATE`，以及 `I-23`/`I-24` 双语对等。
