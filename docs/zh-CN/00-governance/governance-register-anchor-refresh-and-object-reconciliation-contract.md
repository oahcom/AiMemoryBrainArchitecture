---
document_metadata:
  domain: "security-governance"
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
        - "Issue #3728 (PG7-05)：治理注册表只追加锚点刷新、对象级对账与 6 态认识论迁移契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3728（PG7-05）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "只追加四轴时间戳锚点刷新账本、基于 40 位 Git SHA 的对象级对账与不可变撤回记录，以及 6 态认识论迁移防静默失真契约"
    canonical_scope_id: "security-governance/governance-register-anchor-refresh-object-reconciliation"
    canonical_scope_keywords:
      - "anchor-refresh"
      - "object-reconciliation"
      - "epistemic-migration"
      - "pg7-05"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "00-governance/governance-register-anchor-refresh-and-object-reconciliation-contract.md"
    en: "docs/en/00-governance/governance-register-anchor-refresh-and-object-reconciliation-contract.md"
    zh-CN: null
  steward: "Owner A（主责：发布治理）、Owner B–I"
---

# 治理注册表只追加锚点刷新、对象级对账与 6 态认识论迁移契约（`PG7-05`）

- 源规范：[根级完整规范文档](../../../00-governance/governance-register-anchor-refresh-and-object-reconciliation-contract.md)
- 源文件版本：f102d8f0e1d2d95d1dd0e1c74e3512c5f24cce6e
- 英文对应：[Governance Register Append-Only Anchor-Refresh, Object-Level Reconciliation, and 6-State Epistemic Migration Contract](../../en/00-governance/governance-register-anchor-refresh-and-object-reconciliation-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3728` / `PG7-05` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-05`、`I-14`、`I-15`、`I-22`、`I-23`、`I-24`，严禁新增 `I-25`）。

## 1. 只追加锚点刷新与 Git-SHA 对象级对账

- `anchor_refresh_entry` 严禁原地覆写历史摘要，完整保留 `prior_body_sha256`、`new_body_sha256`、4 个 RFC 3339 UTC 时间戳（`I-15`）及 `UNCHANGED | REFERRED_OUT`。
- `ObjectReconciliationRecord` 强制 40 位 Git `sha` 主键（永久禁用 `msg_sha256` 连接）、Owner A 签批（`Accountable_Owner != NOT_ASSIGNED`）、不可变 `retraction_record` 与 `MIGRATION_DEBT_NOT_EXEMPTION`。

## 2. 6 态认识论迁移封闭契约与门禁（`GATE-PG7-05-01`..`06`）

- 严禁全部 6 类静默失真（含 `UNKNOWN -> NOT_APPLICABLE`、`UNCONFIRMED -> UNKNOWN`、私拆 `ARCH/R3`、`executed_prompt_sha256` 别名、`attribution` 回退与 YAML `#` 注释反推）；定义 `ERR-PG705-A01..A04`/`B01..B04`/`E01..E07` 及 `GATE-PG7-05-01..06`。
