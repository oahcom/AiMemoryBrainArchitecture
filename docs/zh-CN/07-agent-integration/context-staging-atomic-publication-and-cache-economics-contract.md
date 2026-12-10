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
        - "Issue #3725 (PG7-02)：原子 context_version 发布、S3 通知去重键规范化与 OD-03 缓存经济学契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3725（PG7-02）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "CAS 保护的 context_version 原子发布与 JCS 快照等价摘要、UAX #15 NFC S3 通知去重键规范化与提供商无关 OD-03 缓存经济学契约"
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
    en: "docs/en/07-agent-integration/context-staging-atomic-publication-and-cache-economics-contract.md"
    zh-CN: null
  steward: "Owner C（主责：Agent 集成）、Owner G、Owner D、Owner F"
---

# 原子 `context_version` 发布、S3 通知去重键规范化与 `OD-03` 缓存经济学契约（`PG7-02`）

- 源规范：[根级完整规范文档](../../../07-agent-integration/context-staging-atomic-publication-and-cache-economics-contract.md)
- 源文件版本：da9900a931cdac5b73890425ae0c2cd9cbd860cf
- 英文对应：[Context Staging Atomic context_version Publication, S3 Notification Dedup Canonicalization, and OD-03 Cache Economics Contract](../../en/07-agent-integration/context-staging-atomic-publication-and-cache-economics-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3725` / `PG7-02` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-07`、`I-08`、`I-09`、`I-17`、`I-19`、`I-20`、`I-22`、`I-23`、`I-24`，严禁新增 `I-25`）。

## 1. 原子发布与 S3 通知去重键规范化

- `ContextPublicationContract` 强制 `(expected_prior_context_version, writer_lease_epoch)` CAS、`tier asc -> priority desc -> entry_id asc` 排序预检、RFC 8785 JCS `SnapshotEquivalenceDigest` 及与 `PG7-01` 逐字一致的 `ForgetFence` 新鲜度校验。
- `S3NotificationAndCoolingContract` 定义 `UAX #15 NFC -> casefold -> trim -> UTF-16 排序 tags`（空集 `tags_empty_sentinel: true`）与 5 类检索结果枚举，严禁冷却窗口压制用户显式检索或 `ForgetFence` 失效。

## 2. `OD-03` 缓存经济学与门禁（`GATE-PG7-02-01`..`06`）

- 定义单位成本公式 `C/B = H * r + (1 - H) * w + S_amortized / B`，安全失效计入 `security_invalidation_excluded_tokens` 不受经济性惩罚，Schmitt-trigger 滞回阈值标 `[TO_VALIDATE]`，并通过 `GATE-PG7-02-01..06` 验证。
