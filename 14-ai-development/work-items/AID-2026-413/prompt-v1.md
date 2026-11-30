---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "This file reproduces the Owner ruling that authorised the data pull request. It is the authorising instruction, not a platform conversation export; provenance remains NOT_VERIFIED."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-413 — the authorising instruction for the 71-record `/date` data pull request

The text below is reproduced from the Owner ruling that answered prompt 112
(`14-ai-development/work-items/AID-2026-411/prompt-v1.md`). It is the
instruction this pull request executes, recorded here because the data change
is a separate pull request from the tool change it depends on.

## Approval

> **批准 71 条 `/date` 迁移，AID-2026-047 和 AID-2026-092 保持 OPEN。**
>
> **PR 必须拆分：**
>
> 1. 第一 PR：Stage-1/Stage-2 工具能力及测试，另有该工具变更自己的 Work Item
>    记录。
> 2. 第一 PR 合并后，重新生成 71 条 Stage-1 proposals。
> 3. 第二 PR：71 个 manifest 的 date 插入和对应 ledger disposition。
> 4. 第二 PR 使用 `merge_method: merge`。

## Value definition and constraints

> **取值定义：该 Work Item manifest 首次进入本仓库 Git 历史的日期。** 它是登记日期，
> 不是实现完成日期、PR 合并日期或 Owner 验收日期。
>
> - 以首次新增该 manifest 的 commit 为准。
> - 使用该 commit 的 committer timestamp，转换为 UTC 日历日期。
> - 写入双引号包围的 `YYYY-MM-DD` 字符串。
> - 不使用文件修改时间、当前日期或后续修改 commit 日期替代。
>
> 约束：
>
> 1. 仍然是单一 `rule_id` 批次，最多 100 条。
> 2. 只修改 `date` 字段，不顺带修改其他字段。
> 3. Stage-1 提案必须逐条给出 first-add commit SHA 和日期来源。
> 4. Stage-2 必须保留原 YAML 其他字节，不能整文件重排。
> 5. 两条无法推导的记录不得猜测日期或使用统一占位值。
> 6. ledger 只对实际成功迁移的 finding 更新 disposition。

## Execution order

> 1. 工具 PR：增加 date source validator、operation、byte-splice writer、
>    Stage-1 resolver 和回归测试。
> 2. 工具 PR CI 全绿，合并。
> 3. 从新 main 重新生成 71 条 proposals，保留完整 SHA、committer timestamp 和
>    UTC date。
> 4. Stage-2 dry-run，确认 71 PROPOSED、0 BLOCKED（针对这 71 条输入），无文件写入。
> 5. 应用后验证每个 manifest 仅增加一行、其他字节完全相同。
> 6. 重建 ledger，确认只有 71 条本批 finding 更新 disposition。
> 7. 第二 PR 独立运行全部门禁，确认 ledger_errors=0、legacy_regressions=0、
>    coverage=100%。
> 8. 使用 `merge_method: merge` 合并第二 PR，核对 resolution commit 可达。

## Two records that stay OPEN

> `AID-2026-047` 和 `AID-2026-092`：
>
> - 不生成 PROPOSED。
> - 保持 OPEN。
> - 不写 manifest。
> - 不修改 ledger disposition。
