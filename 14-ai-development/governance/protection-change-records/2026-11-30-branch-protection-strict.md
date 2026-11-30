---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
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
        - "STRICT-LIVELOCK 裁定，2026-11-30，chatgpt-session-ops 账号 acct1，会话 6b0d3afd-c5ec-83ec-82fd-4d55f6004e5b，replies/reply-6b0d3afd-170300.md，Q5：必须留下记录；本记录正文为该回复中给出的记录原文的忠实中文译本，英文原文见同名 .en.md 且以其为准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - branch-protection
      - required-status-checks
      - strict
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
---

# 分支保护变更记录 — 2026-11-30

> 本文件是裁定原文（英文）的中文译本，英文原文见同目录 `2026-11-30-branch-protection-strict.en.md`，冲突时以英文原文为准。

## 1. 范围

仓库：`oahcom/AiMemoryBrainArchitecture`

配置：GitHub 对 `main` 的分支保护

属性：`required_status_checks.strict`

## 2. 观察到的变更

- 此前观察到的值：`false`
- 当前观察到的值：`true`
- 最后一次「落后 > 0 个提交却仍然合并成功」：PR #1754，07:33:13Z
- 首次观察到 strict 实际生效：介于 07:33:13Z 与 07:48:37Z 之间
- 本次核验：2026-11-30 16:45 +08
- 当前值：`true`

变更时刻是一个推断出来的区间，不是精确的写入时间戳。

## 3. 执行者与授权

- 执行者：UNKNOWN
- 写入时间戳：UNKNOWN
- 写入途径：UNKNOWN
- 授权记录：NOT LOCATED
- 授权该变更的治理裁定：NOT VERIFIED

GitHub audit-log API 在所尝试的端点上不可用（HTTP 404）。这不能证明不存在执行者或审计记录。

## 4. 仓库基线

基线文件：

`scripts/ci/baselines/protection-fingerprint.json`

自 2026-11-28 09:27 +08 起已提交的基线：

- strict: true
- required contexts: 16

当前观察到的线上配置：

- strict: true
- required contexts: 19

strict 属性与已提交基线一致。

required context 的数量不一致，需要单独做基线对账。

## 5. 治理评估

维持 `strict=true`。

理由：

1. 它与仓库已提交的基线一致。
2. `Branch freshness vs base` 使用的是事件时冻结的 base SHA。
3. 它的祖先关系强制是路径限定的。
4. 它不保证所有 PR head 在合并瞬间都包含当前 main 尖端。
5. 关闭 strict 会移除平台级的「当前 base 同步」保证。
6. 观察到的合并争用是调度与集成并发问题，不构成 strict 不变量失效的证据。

## 6. 决定

- 维持 `required_status_checks.strict = true`。
- 不放宽 19 项 required context 中的任何一项。
- 不推断配置执行者的身份或意图。
- 通过 Owner 可控的记录继续调查此次配置变更。
- 将本记录作为仅追加（append-only）的治理事件保存。

## 7. 后续动作

1. Owner 核实该变更是否经过授权。
2. 若可恢复，Owner 提供执行者与理由。
3. 通过单独受审的变更对账「16 项的已提交基线」与「19 项的线上配置」。
4. 评估 19 项 required context 对 merge queue 的兼容性。
5. 后续每一次保护配置变更都另立记录保存。

## 8. 证据

- 线上 protection GET：2026-11-30 16:45 +08
- 历史合并观察：PR #1754、#1685、#1756
- 仓库基线：`scripts/ci/baselines/protection-fingerprint.json`
- audit-log 端点尝试：HTTP 404
- 本地对 protection 的访问：仅 GET；未执行任何 PATCH
