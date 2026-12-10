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
        - "Issue #3633 (PG6-05)：跨 Owner E2E 组合验收包、防 CI 空过证明与分阶段晋升状态机契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3633（PG6-05）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "三方签收与 SHA 绑定的 CrossOwnerAcceptanceBundleV1、含金丝雀缺陷注入的防 CI 空过证明与飘移自动失效分阶段晋升状态机"
    canonical_scope_id: "security-governance/cross-owner-e2e-acceptance-anti-vacuous-ci"
    canonical_scope_keywords:
      - "cross-owner-acceptance"
      - "anti-vacuous-ci"
      - "staged-graduation"
      - "pg6-05"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "00-governance/cross-owner-e2e-composition-acceptance-and-anti-vacuous-ci-contract.md"
    en: "docs/en/00-governance/cross-owner-e2e-composition-acceptance-and-anti-vacuous-ci-contract.md"
    zh-CN: null
  steward: "Owner A（主责：发布治理）、Owner B–I"
---

# 跨 Owner E2E 组合验收包、防 CI 空过证明与分阶段晋升状态机契约（`PG6-05`）

- 源规范：[根级完整规范文档](../../../00-governance/cross-owner-e2e-composition-acceptance-and-anti-vacuous-ci-contract.md)
- 源文件版本：be49fe7b5c02b1b630a23236e5f3fbc9106e9609
- 英文对应：[Cross-Owner E2E Composition Acceptance Bundle, Anti-Vacuous CI Proof, and Staged Graduation Contract](../../en/00-governance/cross-owner-e2e-composition-acceptance-and-anti-vacuous-ci-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3633` / `PG6-05` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-05`、`I-10`、`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`，严禁新增 `I-25`）。

## 1. 三方签收验收包与防 CI 空过证明

- `CrossOwnerAcceptanceBundleV1` 绑定 `DEC-01..09`/`HC-01..08`/`E2E-COMP-01..09`、40 位 `target_commit_sha`、`producer/consumer/Owner A` 三方签收（仅 `A–I`，禁 `ABSTAIN`）与 `#1212` 关闭守卫。
- `AntiVacuousCiProofPredicateV1` 强制新鲜执行、禁缓存回放与路径过滤绕过、`executed_test_count >= 1`、负向/崩溃向量配额、金丝雀缺陷检出与 `[TO_VALIDATE]` 时效阈值。

## 2. 分阶段晋升状态机、错误码与门禁（`GATE-PG6-05-01`..`06`）

- `OPEN -> SPEC_READY -> EVIDENCE_SUBMITTED -> PRODUCER_SIGNED -> CONSUMER_SIGNED -> VERIFIED` 及 `BLOCKED` / `INVALIDATED_ON_DRIFT` 飘移自动失效；定义 9 项 `ERR_ACCEPT_E2E_*` 错误码及 `GATE-PG6-05-01..06`。
