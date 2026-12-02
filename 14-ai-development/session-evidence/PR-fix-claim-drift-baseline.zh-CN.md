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
      evidence_reference: []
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
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: "14-ai-development/session-evidence/PR-fix-claim-drift-baseline.md"
    zh-CN: "14-ai-development/session-evidence/PR-fix-claim-drift-baseline.zh-CN.md"
---

# 会话证据 — 声明权威漂移基线

## 1. 任务输入

本项工作遵循 S8-R15 和 S8-R16 决策。

- S8-R15 将七条已确认的仅存在于 A 侧的声明记录归类为已知投影丢失，并选择显式漂移基线，而不是伪造 B 侧 CLAIMED 行。
- S8-R15 将 AID-2026-791 归类为 B_ONLY_ACTIVE，此时其 A 侧隔离证明已经创建。选定的处置方式是添加 B_ONLY_ACTIVE 基线条目，而不是执行未经批准的 B 侧墓碑变更。
- S8-R15 将 AID-2026-701 的终态投影绑定报告识别为门禁缺陷。PR 绑定比较被限制为仅针对 B 侧非墓碑状态，同时保留 PROJECTED_TERMINAL 报告。
- S8-R16 将 AID-2026-566 归类为另一条仅存在于 A 侧的已知投影丢失记录，并选择添加基线条目。没有伪造 B 侧 CLAIMED 记录。

## 2. AI 辅助工作

使用了 AI 辅助分析所提供的漂移发现结果、制定 S8-R15 和 S8-R16 处置方案、准备代码和测试变更、准备基线条目，以及起草本证据记录和拉取请求描述。

仓库贡献者应用并提交了这些变更。本记录不声称 AI 独立执行了仓库命令或进行了独立审查。

## 3. 变更

本次漂移变更包含三个现有文件和本新增证据文件。

1. `scripts/ci/check_claim_authority_drift.py`
   - PR 绑定比较跳过 B 侧墓碑状态。
   - 保留 PROJECTED_TERMINAL 报告。

2. `scripts/ci/test_check_claim_authority_drift.py`
   - 新增 `test_07b_terminal_projection_skips_pr_binding`。
   - 新增 `test_07c_active_binding_mismatch_still_fails`。

3. `scripts/ci/baselines/claim-authority-drift.txt`
   - 添加 S8-R15 中的七条 A_ONLY 条目。
   - 添加 AID-2026-791 对应的 B_ONLY_ACTIVE 条目。
   - 添加 AID-2026-566 对应的 A_ONLY 条目。
   - 据报告，基线文件保留了 CRLF 行结束符。

4. `14-ai-development/session-evidence/PR-fix-claim-drift-baseline.md`
   - 本证据文件。

未重写任何 A 侧不可变声明记录。未伪造任何 B 侧 CLAIMED 记录。未重放任何 saga。所述处置过程中未执行强制推送。

## 4. 本地验证

报告了以下本地测试结果：

`python scripts/ci/test_check_claim_authority_drift.py`

结果：

`25/25 passed`

报告了以下本地漂移门禁结果：

`python scripts/ci/check_claim_authority_drift.py --ledger-ref refs/remotes/origin/work-item-claims`

输出：

`claim authorities agree within policy: A=224 B=410 in_flight=6 baselined=44`

`CLAIM-AUTHORITY-DRIFT: PASS`

退出代码：`0`

这些结果作为本地结果报告，不代表 GitHub Actions 的运行结果。

## 5. 尚待完成的工作

- 尚未获取最终拉取请求 Head 对应的远程 CI 结果：`NOT_RUN`。
- 尚未进行独立审查：`NOT_REVIEWED`。
- 尚未记录责任 Owner 的验收：`NOT_RECORDED`。

本证据记录不声称该拉取请求已经合并、远程 CI 已通过、独立审查已批准该变更，或领域 Owner 已接受该变更。
