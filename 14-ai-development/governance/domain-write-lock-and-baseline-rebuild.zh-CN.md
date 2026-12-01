---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: design-specification
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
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
      approval_applicability: Applicable-To-Current-Version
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
---

# 域级写锁租约与下游基线重建

## 1. 状态与权限

本文定义 `oahcom/AiMemoryBrainArchitecture` 的 Advisory 协调机制。

版本：1.0.0

权限：仅 Advisory。

本机制不新增 required check，不修改 branch protection，也不取代既有工作项 claim authority。

## 2. 架构

协调模型分为三层：

1. Owner：A–I 架构责任命名空间。
2. Domain：租约竞争命名空间。
3. Paths：实际 Git 路径。

不同 Domain 名称不能证明其路径互不相交。

权威冲突算法：

- Unicode NFC 规范化。
- Unicode casefold。
- 精确匹配或路径段边界前缀重叠。

例如：

- `src/a` 与 `src/ab` 不冲突。
- `src/a` 与 `src/a/b` 冲突。

非法路径必须拒绝，不能静默忽略。

## 3. Domain 注册表

机器可读注册表：

`14-ai-development/governance/write-domains.json`

显式映射：

- Domain ID。
- Owner。
- 路径前缀。

未登记路径必须拒绝。

修改多个 Domain 时必须声明所有受影响 Domain。

Workspace 和治理文件必须具有明确的 Domain 归属。

## 4. 租约状态

状态快照：

`14-ai-development/governance/domain-write-lock-state.json`

使用 schema version 1 和单调递增 revision。

租约包含 MA 兼容字段：

- repo
- pr_number
- owner_pr
- mode
- paths
- base_sha
- status

AIMB 扩展字段：

- lease_id
- owner
- domain_ids
- acquired_at
- last_push_at
- expires_at
- revision
- release_reason

`owner_pr` 必须等于 `pr_number`。

过期的 active write lease 不再具有写入冲突计算中的有效权威。

租约记录保留用于审计。

## 5. 租约生命周期

获取租约必须具有完整声明，且路径集合可用。

续期必须验证原租约身份和期望 revision。

释放必须具有明确生命周期事件。

过期会使租约失去冲突计算中的有效权威，但不删除审计记录。

PR closed、分支删除和长期无 push 是 reconciliation 信号。

仅凭分支删除不能认定 PR 已关闭。

第一版不实现自动抢占。

## 6. 并发和 CAS

每次状态修改先读取 revision，再校验 expected revision。

revision 不匹配返回退出码 7。

不自动重试。

状态文件是 Git 跟踪的审计快照，不是分布式锁服务。

Advisory 检查器不能保证同时未合并 PR 之间的强互斥。

## 7. 父合并事件

只接受：

`WORK_ITEM_MERGED`

确定性事件键：

`evt-<sha256(work_item_id:event_type)>`

事件只有在 ID 和 payload 都相同时才具有幂等性。

相同 ID 使用不同 payload 必须拒绝。

未知工作项和乱序事件进入死信。

死信不自动丢弃。

## 8. 下游状态转换

确认父项合并后，将其 READY 和 ACTIVE 子项变为：

`REBASE_REQUIRED`

其他子项状态不自动改变。

该转换不代表 rebase 已完成。

## 9. 文件集完整性

原始文件集：

`git diff --name-only --no-renames original_base original_head`

当前文件集：

`git diff --name-only --no-renames new_base new_head`

原始文件集中但当前文件集中不存在的每个路径必须分类：

- ALREADY_IN_BASE
- INTENTIONALLY_DROPPED
- UNEXPECTEDLY_MISSING

有意删除必须具备完整 waiver：

- reason
- approved_by
- event_id

只要存在 UNEXPECTEDLY_MISSING，结果就是 FAIL。

## 10. Blob pin 完整性

文件集完整性和 manifest blob pin 完整性是两项独立控制。

rebase 后执行：

`scripts/ci/check_manifest_blob_pins.py --commit HEAD_SHA`

同时检查原始和当前文件集的双向差异。

文件集检查通过不代表 manifest blob pin 一定正确。

## 11. Advisory workflow

Workflow：

`.github/workflows/domain-governance-advisory.yml`

Job：

`domain-governance-advisory`

它不属于现有 required contexts。

失败只提供信息，不单独阻止合并。

## 12. 转为 required 的门槛

必须满足：

- 至少观察 30 个自然日。
- 至少 20 次独立快照。
- 连续 20 次无误报。
- 人工复核一致率至少 95%。
- 维护者单独批准。

转 required 必须另行审查 required-context 治理变更。

禁止自动升级。

## 13. 事故预防

MA 的 `eb43519` 事故说明：仅存在于功能分支的变更，不代表 main 已具有相应 CI 覆盖。

rebase 或 squash 后，比较：

`git diff --name-only ORIGINAL_BASE...ORIGINAL_PR_HEAD`

与：

`git diff --name-only TARGET_BASE..REBASED_HEAD`

检查两个方向的差集。

使用 `git cherry -v` 和 `git range-diff` 核对 commit 是否保留。

不能把此前功能分支的绿色检查推断为 main 已有覆盖。

## 14. 安全与运行边界

本机制：

- 不使用管理员绕过。
- 不修改 branch protection。
- 不改变现有 required job 名称。
- 不引入第三方 Python 依赖。
- 不修改既有 Owner governance traceability 检查。
- 不授予 workflow 仓库写权限。

AID 分配仍以受控 claim 工具为准。

## 15. 兼容性

MA 七个基础租约字段保持兼容核心。

AIMB 扩展字段不得重新定义基础字段。

未来双方实现相同状态模型时，迁移必须保留租约身份、revision 历史、事件 ID 和审计记录。
