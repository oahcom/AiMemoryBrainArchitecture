---
document_metadata:
  domain: "memory-runtime"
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
        - "Issue #3498 (SEC17-03)：围栏感知检索收敛状态机与多通道绕过防御契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3498（SEC17-03）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "四态围栏感知检索收敛状态机、四方联签晋升门禁、全局可见性谓词与多跳/重建/重放防绕过契约"
    canonical_scope_id: "memory-runtime/fence-aware-retrieval-convergence-bypass-prevention"
    canonical_scope_keywords:
      - "fence-aware-retrieval"
      - "convergence-state-machine"
      - "visibility-predicate"
      - "bypass-prevention"
      - "sec17-03"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "05-memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md"
    en: "docs/en/05-memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md"
    zh-CN: null
  steward: "Owner F（主责：记忆运行时）、Owner I（安全与授权）、Owner D（记忆大脑）、Owner G（存储与上下文）"
---

# 围栏感知检索收敛状态机与多通道绕过防御契约（`SEC17-03`）

- 源规范：[根级完整规范文档](../../../05-memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md)
- 源文件版本：8824c421fbde4351c39d5f687e5c0925c485cb68
- 英文对应：[Fence-Aware Retrieval Convergence State Machine and Multi-Channel Bypass Prevention Contract](../../en/05-memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3498` / `SEC17-03` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-12`、`I-13`、`I-20`、`I-22`、`I-23`、`I-24`，严禁新增 `I-25`）。

## 1. 收敛状态机与全局可见性谓词

- `FenceAwareConvergenceStateMachine` 定义 4 个规范态（`CONVERGED_CURRENT`、`CONVERGING_FENCE_FILTERED`、`REBUILD_IN_PROGRESS_FENCED`、`STALE_FENCE_BLOCKED_FAIL_CLOSED`），严禁 `STALE_FENCE_BLOCKED_FAIL_CLOSED -> CONVERGED_CURRENT` 跃迁，并冻结四方（`Owner F/I/D/G`）同 SHA 联签晋升门禁（`silent_promotion_prohibited: true`）。
- `UniversalVisibilityPredicateContract` 强制统一失败封闭合取谓词 `V(item, active_forget_fence_gen, current_permission_epoch, scope_acl)` 覆盖 FTS/ANN、逐跳图扩展、索引重建追赶与 Adapter 重放四大路径（`I-12`/`I-13`/`I-20`）。

## 2. 防绕过错误码、脱敏遥测与门禁（`GATE-SEC17-03-01`..`06`）

- 错误码：`ERR_STALE_INDEX_BEHIND_FORGET_FENCE`、`ERR_FENCED_HOP_TRAVERSAL_BLOCKED`、`ERR_REPLAY_FENCE_VIOLATION`；硬不变量 `forgotten_item_leakage_rate == 0.0`；时延/滞后指标标 `[TO_VALIDATE]`（`I-22`）；遥测零明文/向量/已删标题泄漏。
- `GATE-SEC17-03-01..06` 验证非法跃迁与联签晋升、陈旧索引阻断、2-hop 图 Pivot 剪枝、重建与重放零泄漏、遥测脱敏及 `I-22`/`I-23`/`I-24`。
