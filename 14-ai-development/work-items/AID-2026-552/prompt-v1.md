---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-552 — 让 branch protection 变更必须留可追溯记录

Implement work item AID-2026-552 in `oahcom/AiMemoryBrainArchitecture`, based on
`main` commit `224630c34c334beae3882bd6ff9f2ee85c3e0fda`. Sponsor and accountable
owner: `USER-PRINCIPAL-DELEGATED`; attribution: `user-authorized operator
(delegated by account owner)`. Work-item date: 2026-12-01.

## 背景事实（实测，非推测）

- `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection` 返回
  `strict=true`、`enforce_admins=true`、23 条 required contexts，23 条
  `checks[].app_id` 全为 `15368`。
- `GET /orgs/oahcom/audit-log` 返回 404（个人账号无 audit log API），
  **无法建立任何 protection 变更的执行者**。
- 发生过三次完全没有记录的 protection 变更：`strict` true→false→true、
  contexts 16→19、19→22、22→23。每次都是事后有人在 PR 里把
  `scripts/ci/baselines/protection-fingerprint.json` 追平，PATCH 本身无记录。
- `check_protection_fingerprint.py:854` 仍是 `return 1 if loosened else 0`，
  即未经批准的收紧（tightened）不失败。#1840 曾修复该判据，但已 CLOSED 未合并，
  修复丢失。

## 四项交付行为

1. **恢复 #1840 的判据**：`main()` 的 full 分支（REST 与 GraphQL 两条路径）
   统一改为 `changed > 0 → exit 1`，`changed == 0 → exit 0`；summary 分支保持
   `return 2`（fail-closed）。新增逐条 drift 报告，输出 `ONLY_BASE`、
   `ONLY_LIVE`、`BASE_COUNT`、`LIVE_COUNT`、`RESULT: PASS|FAIL`，
   REST 与 GraphQL 路径一致。不得改变 `compare()` 的 TIGHTENED/LOOSENED 分类。

2. **append-only 变更记录**：新增
   `14-ai-development/governance/protection-change-records/`（`README.md`、
   `schema.json`、`records/PCR-*.yaml`）与
   `scripts/ci/check_protection_change_records.py`。记录必须区分
   `changed_at` / `detected_at` / `recorded_at`；无法归因时
   `attribution.status: unattributable`、`actor: null`、`changed_at: null`；
   **绝不允许把检测者写成变更者**，也绝不允许用 PR 合并时间冒充 protection
   变更时间。

3. **基线变更治理**：`scripts/ci/baselines/protection-fingerprint.json` 的
   `fingerprint` 一旦相对 base ref 变化，就必须在同一 PR 内新增一条
   `change.after.contexts_count` 与新基线条目数一致的 record，并引用真实存在的
   `14-ai-development/work-items/<AID>/manifest.yaml`。只改 JSON 数字必须判红。

4. **历史补录**：`records/` 补录 4 条发现时间可验证、归因不可知的事件
   （strict 翻转、16→19、19→22、22→23），标记
   `authorization_status: retrospective_unattributed`，`completeness: partial`
   者不得携带 fingerprint。

## 边界

- 不 PATCH branch protection、不写 ruleset。
- 不把 `Protection fingerprint` 或新检查器加成 required context。
- 不改 `PR-GOVERNANCE-001.md` 的声明块正文（由 DECLARATION-SYNC 负责）。
- 不把 403 改成 fail-open；不把 tightened 排除出 drift 检测。
- 不伪造 AID、actor、时间戳或审查结论。
