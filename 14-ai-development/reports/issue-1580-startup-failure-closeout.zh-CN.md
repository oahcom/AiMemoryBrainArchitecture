---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-30"
      last_verification_note: "全部数字取自 2026-11-30 的 GitHub REST 实测（actions/runs、actions/runs/{id}/attempts/1、commits/{sha}/check-runs、pulls/1500），未使用任何转述；本次为纯文档变更，不含代码变更。"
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Issue #1580 关闭记录 — GitHub Actions 瞬时启动失败

**仓库：** `oahcom/AiMemoryBrainArchitecture`  
**Issue：** #1580  
**关联 PR：** #1500  
**证据日期：** 2026-11-30  
**处置结论：** 已解决，关闭 issue。

## 1. 最终裁定

Issue #1580 记录了影响 PR #1500 的 head `f4ddc6a8` 的一次 GitHub Actions 瞬时启动失败事故。

原始事故确实发生过。但是，后续 GitHub API 实测证明，原 issue 关于 contexts 永久丢失、必须创建新提交的判断不正确。

该事故可以通过在同一 head 上重新运行 workflow 恢复。

本关闭记录取代原 issue 中关于 check-runs 永久缺失以及必须产生新 head 的不准确陈述。

## 2. 修正后的事故证据

### 2.1 原始 head

完整 SHA：

`f4ddc6a8b7a3ae5dd471c0b14cbfe4b9d9a5c0e4`

workflow-runs API 对该 head 返回 16 条记录。

实测当前记录的 run attempt 均为 attempt 2：

- 11 个 run 以 success 完成。
- 5 个 run 以 cancelled 完成。
- 被取消的 run 均有产生对应 context 的成功孪生 run。

抽查的三个 attempt-1 记录均独立证实为 `completed/startup_failure`：

| Run ID | Workflow | Attempt-1 结论 |
|---|---|---|
| 46219705461 | Session identity ratchet | startup_failure |
| 46219724513 | Bilingual documentation gate | startup_failure |
| 46219705399 | Runner admission policy | startup_failure |

这些实测结果证实启动失败确实发生过，且后续执行了重新运行。

### 2.2 Check-run 恢复

原始 head 的 check-runs API 返回：

`total_count = 29`

所需 contexts 均已出现，且结论为 `completed/success`。

另外，5 个 cancelled run 均存在对应的成功孪生 run。重复的取消记录不影响成功结果的有效性。

因此：

- `check-runs total=0` 已不能准确描述该 head 的实测状态。
- 所需 contexts 永久缺失的判断已被实测推翻。
- 恢复不要求必须产生新提交。
- 成功的重新运行证明原 head 本身可以恢复缺失的检查结果。

startup_failure 本身不会产生 check-run。但这不意味着缺失结果永远无法恢复：后续 workflow attempt 可以产生相应检查结果。

### 2.3 PR #1500 最终结果

PR #1500 合并时间：

`2026-11-29T03:54:25Z`

最终 head：

`d2be277a7e900eac029040e2588dd15aaeafbb07`

实测最终状态：

- PR status check rollup：`SUCCESS`
- Check-runs：28 条，全部成功
- Workflow runs：13 条，全部成功

因此，该事故已经获得可验证的成功恢复，且对应 PR 已完成合并。

## 3. 与 PR #1723、#1757 的关系

PR #1723 引入了 required-context 生产审计和 merge-ref freshness 诊断。

PR #1757 修复了 checker 对数组响应的处理缺陷。

两个 PR 都将 Issue #1580 列为关联 issue，但均未实现专门的 startup-failure / attempt-recovery 诊断能力。

PR #1723 所涉及的 merge conflict 和 stale merge-ref 解释属于另一种故障机制，不得追溯性地归因于 Issue #1580 记录的启动失败事故。

本记录不将上述两个 PR 视为 startup-failure 专项诊断能力已经实现的证明。

## 4. 历史范围边界

2026-11-30 实测的 19 个 required contexts 不得追溯性地应用于 2026-11-29 的事故。

特别是：

- `Work-item claim uniqueness`
- `Session identity preflight`

这两个 context 在事故日期之后才加入，不属于原始 16-context 事故范围。

本关闭记录不改变 Issue #1350 或 #1566 的既有验收判据。

`zesu-x64` 的 offline 状态仍然只是无关的背景信息。目前没有证据建立该 runner 与本次启动失败之间的因果关系。

## 5. 最终处置

Issue #1580 已解决，应予关闭。

关闭依据：

1. 原始 Actions 启动失败确实发生过。
2. 后续 workflow attempt 在原始 head 上恢复了所需检查结果。
3. PR #1500 最终通过检查并完成合并。
4. 原 issue 关于必须产生新 head 才能恢复的判断，已被实际 rerun 恢复结果推翻。

关闭这次历史事故不需要额外代码修改、branch protection 修改、required-context baseline 修改或新建工作项。

未来增强 required-context checker，使其能够区分 workflow 未调度与 workflow attempt 启动失败，属于独立的潜在工程任务，不构成本 issue 关闭的前置条件。

## #4265 零漂移合并一致性核验（2026-12-30）

- 在 `release/2026-12-30` 实机核验：目标提交 `1ec09af4675d9d9546445370d948c4e5dfcd9004`（PR #4265，`ORI=0`，回溯追认 `#5074` 已落地 `origin/main`）相对 `origin/main` 的全部冲突路径均满足零漂移一致性；本载体仅追加双语核验注记，零代码或 CI 改动。
