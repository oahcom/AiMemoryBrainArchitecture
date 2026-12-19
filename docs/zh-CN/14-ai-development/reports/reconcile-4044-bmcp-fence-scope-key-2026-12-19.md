---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/reconcile-4044-bmcp-fence-scope-key-2026-12-19.md"
    en: "docs/en/14-ai-development/reports/reconcile-4044-bmcp-fence-scope-key-2026-12-19.md"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/reports/reconcile-4044-bmcp-fence-scope-key-2026-12-19.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-19"
      last_verification_note: "已核验 #4044 涉及的四份 BMCP 合约文件在 origin/main 与 origin/release/2026-12-19 逐字节一致。"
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
    canonical_scope: "release/2026-12-19 上 PR #4044 的 supersedes 对账审计记录。"
    canonical_scope_id: "ai-development/reconcile-4044-bmcp-fence-scope-key-2026-12-19"
    canonical_scope_keywords:
      - "conflict-reconciliation"
      - "supersedes"
      - "release-train"
      - "release-2026-12-19"
      - "pr-4044"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Supersedes 对账审计记录 — `#4044`（`release/2026-12-19`）

## 1. 核验基线

- 已在 `vm-43-ubuntu` 的隔离 `/tmp` 工作区中，针对 `origin/release/2026-12-19`（`c862553ea3ad53339837afb3aa94e633b6776de3`）与 `origin/main`（`b1a7655e65f71af5e8c4ae68e69ef16acb66e988`）完成核验。
- 被替代合并提交：`858b0ca823d97bb715ff71c214cf31b658b41359`（`#4044`，`docs(08-bmcp-protocol): align ForgetFenceCursor 4-tuple across H-RJ-HW-01 contracts`）。

## 2. 冲突分析与语义保留

- 四份核心协议文件（`08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md`、`.zh-CN.md`、`-derivation-appendix.md`、`-derivation-appendix.zh-CN.md`）在 `origin/main` 与 `origin/release/2026-12-19` 之间的差异为 `0` 字节（逐字节一致）。
- 直接检查 `origin/main` 正文确认 `#4044` 全部语义均已落地：包含 `fence_scope_key` 的 `ForgetFenceCursor` 四元组、schema 与证明绑定规则、判定顺序第 2 步，以及一致性测试向量 `V01–V27`（`V25`、`V26`、`V27`）。

## 3. 被替代提交清单

| PR | 被替代 SHA | 处置结论 |
|---|---|---|
| `#4044` | `858b0ca823d97bb715ff71c214cf31b658b41359` | 已 100% 落地，且 `origin/main` 与 `origin/release/2026-12-19` 逐字节一致。 |

## 4. 范围与重放安全性

- 本次仅新增规范报告及 EN/zh-CN 镜像，零冲突路径，确保干净 cherry-pick 到 `origin/main`。
