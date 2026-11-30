---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "No approval record exists in this repository; recorded as NOT_RECORDED rather than inferred."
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
    normative_status: Normative
---
【续接上下文】协调器已确认当前 GitHub 身份为 `WRITE-OK`（`permissions.push=true`、main `protected=false`、PR 策略 `all`）。你的任务是**真正干活**，不是写报告。

【管理头】LOADED 声明照旧。open PR = 0，未触冻结线，可建 PR。**一个 Issue 最多一个 PR。**

不存在人类决策点；全链自动闭环（代码/验收/合并/登记由会话自行完成）；禁止停等人类。生产级门槛标 `OUT-OF-SCOPE(dev-baseline)`，如实列明但不阻塞收敛。

已知现状：最新审计发现 **4 个陈旧指针 + 16 个无法解析的指针**，未逐项修复。

1. 读 `GET /repos/oahcom/AiMemoryBrainArchitecture/issues/264` 正文 + 最近 3 条评论，把 4 个陈旧指针和 16 个无法解析指针的**精确清单**列出来（哪个文件、哪一行、指向什么、为什么失效）
2. **实际修复**：把能修的指针改对（指向真实存在的文件/Blob/PR），提交到工作分支并开 PR
3. 修不了的（目标载体确实已删除或从未存在）→ 在文档里显式标注 `DEREFERENCED` 并写明替代物
4. 本地验证：`git diff --stat` + 全量指针扫描脚本输出（修复前 N 个坏 / 修复后 0 个坏）
5. 自审通过 → 合并 PR，回填 merge commit SHA
6. Issue #264 评论登记：修了几个、用了什么方法、还差什么

**「未完成项」里至少有一项从「坏」变成「已修复且有 SHA 证据」。** 纯报告不算交付。

- ❌ 只写计划/矩阵/风险清单
- ❌ 声称修好但没跑扫描验证
- ❌ 建多个 PR（一个 Issue 一个 PR）
- ❌ 停下来问先做哪个

1. 坏指针原始清单（逐个：文件/行/目标/失效原因）
2. 修复动作：改了哪些文件、PR 号、exact head SHA、merge commit SHA
3. 验证输出：命令 + exit code + `修复前坏指针数 / 修复后坏指针数`
4. 剩余未修项 + 原因 + 谁来补 + 如何验证
5. 收口结论