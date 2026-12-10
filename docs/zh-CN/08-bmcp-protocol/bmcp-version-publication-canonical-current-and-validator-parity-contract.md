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
        - "Issue #3628 (PG6-01)：BMCP 版本发布、CANONICAL_CURRENT 唯一宣告与 1.2.17 校验器对齐契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3628（PG6-01）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "BMCP 1.2.17 唯一 CANONICAL_CURRENT 宣告、单链替代、Phase-2 防泄漏与 100% Fail-Closed 校验器对齐"
    canonical_scope_id: "protocol/bmcp-version-publication-canonical-current-validator-parity"
    canonical_scope_keywords:
      - "bmcp-versioning"
      - "canonical-current"
      - "validator-parity"
      - "pg6-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "08-bmcp-protocol/bmcp-version-publication-canonical-current-and-validator-parity-contract.md"
    en: "docs/en/08-bmcp-protocol/bmcp-version-publication-canonical-current-and-validator-parity-contract.md"
    zh-CN: null
  steward: "Owner H（主责：BMCP 协议）、Owner A、Owner C、Owner D、Owner G、Owner I"
---

# BMCP 版本发布、`CANONICAL_CURRENT` 唯一宣告与 `1.2.17` 校验器对齐契约（`PG6-01`）

- 源规范：[根级完整规范文档](../../../08-bmcp-protocol/bmcp-version-publication-canonical-current-and-validator-parity-contract.md)
- 源文件版本：a7fc664ca10f089d0279970d5fcc0ee41d5e9c87
- 英文对应：[BMCP Version Publication, CANONICAL_CURRENT Declaration, and 1.2.17 Validator Parity Contract](../../en/08-bmcp-protocol/bmcp-version-publication-canonical-current-and-validator-parity-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3628` / `PG6-01` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-16`、`I-22`、`I-23`、`I-24`，严禁新增 `I-25`）。

## 1. 版本发布生命周期与唯一 `CANONICAL_CURRENT` 门禁

- 锁定 Phase-1 唯一基线 `"1.2.17"`（对齐 `C-DEC-008`）、单链替代状态机、`BACKWARD_TRANSITIVE | FULL_TRANSITIVE`（禁 `NONE`）、`grace_window_days: 90 [TO_VALIDATE]`、`phase_leakage_guard_hash` 阻断 `1.3.0+` 字段渗漏及 `Owner H + Owner A` 双签。

## 2. 校验器 100% 对齐、错误码与门禁（`GATE-PG6-01-01`..`06`）

- 强制 `validator_coverage_ratio == 1.0`、`FORBID_FAIL_CLOSED` 禁止回退 `1.2.15` 校验器、`REQUIRED_BLOCKING` 索引一致性门禁、`max_adjudication_sla_hours: 48 [TO_VALIDATE]`、8 项 `ERR_BMCP_VER_*` 错误码及 `GATE-PG6-01-01..06`。
