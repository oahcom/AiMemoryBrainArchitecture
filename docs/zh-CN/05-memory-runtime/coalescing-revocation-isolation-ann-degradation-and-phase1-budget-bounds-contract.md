---
document_metadata:
  steward: "F — Memory Runtime"
  domain: memory-runtime
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Runtime normative contract: coalescing-revocation-isolation-ann-degradation-and-phase1-budget-bounds-contract"
    canonical_scope_id: "memory-runtime/coalescing-revocation-isolation-ann-degradation-and-phase1-budget-bounds-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "coalescing-revocation-isolation-ann-degradation-and-phase1-budget-bounds-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/coalescing-revocation-isolation-ann-degradation-and-phase1-budget-bounds-contract.md"
---

# 请求合并撤销隔离、ANN 降级与 Phase-1 预算边界契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/coalescing-revocation-isolation-ann-degradation-and-phase1-budget-bounds-contract.md](../../../05-memory-runtime/coalescing-revocation-isolation-ann-degradation-and-phase1-budget-bounds-contract.md)
- Source revision: e6e6305979be9c638b9c0de0fd727c4802568294

## 1. 范围与规范性权威

本独立规范契约用于闭环 Layer-05 架构在请求合并撤销隔离、CAS 冲突确定性丢弃、无泄漏 ANN 精确路径降级以及 Phase-1 Local-first（`12-16 GB` RAM/VRAM）有限正边界方面的缺口。计划在 Stage-2 回链的锚点：`05-memory-runtime/runtime-scheduling.md`（§7、§14、§16）、`05-memory-runtime/working-set-and-cache.md`（§11、§13、§18）与 `05-memory-runtime/retrieval-engine.md`（§6、§9、§14）。

## 2. 请求合并期间的单等待者本地解离

1. 当合并请求组包含多个共享在途检索的等待者且其中单个等待者发生会话关闭或权限撤销（`I-13`、`I-20`）时，运行时 MUST 执行**单等待者本地解离**，不得取消共享上游执行。
2. 被解离的等待者 MUST 立即按 fail-closed 返回撤销/取消错误，MUST 接收零条共享结果载荷，且 MUST NOT 触发或填充任何 `Working Set`。
3. 同一合并组内其余已授权等待者 MUST 继续接收共享执行结果，避免跨会话拒绝服务。
4. 仅当剩余已授权等待者数量降至 `0` 时，才 MUST 取消共享在途任务。

## 3. 缓存填充发布门禁的确定性 CAS 冲突丢弃

1. 在 `Cache Fill Publication Gate`（§18）下，向缓存发布计算完成的填充结果 MUST 使用受当前 `PermissionEpoch` 与 `ForgetFence` 代际保护的单次原子比较并交换（CAS）。
2. 发生 CAS 冲突（陈旧 epoch、遗忘栅栏推进或并发失效）时，本次填充 MUST **确定性丢弃**（`max_cas_retries = 0`）；严禁无界重试或自旋 CAS 重试。
3. 被丢弃的填充 MUST NOT 覆盖更新的失效墓碑，也不得重新暴露已删除或已撤销的记忆对象。

## 4. 无泄漏 ANN 精确路径降级完备性真值表

当 ANN 索引检索因 `candidate_budget` 或 `wall_clock_deadline` 耗尽而降级为精确路径扫描时，`Completeness` 报告 MUST NOT 泄露扫描边界之外是否存在未授权或已遗忘记录（零侧信道计数预言机）：

| 扫描结果 | 返回已授权命中数 | 耗尽条件（`candidate_budget` 或 `wall_clock_deadline`） | 规范 `Completeness` 值 | 禁止的侧信道泄露 |
| :--- | :--- | :--- | :--- | :--- |
| 完整已授权扫描 | `0` | 未耗尽 | `empty_complete` | 不得暴露被过滤的未授权计数 |
| 完整已授权扫描 | `>= 1` | 未耗尽 | `complete` | 不得暴露被过滤的未授权计数 |
| 截断扫描 | `0` | 已耗尽 | `partial` | 不得区分“0 条未授权”与“>0 条未授权” |
| 截断扫描 | `>= 1` | 已耗尽 | `partial` | 不得报告跳过的未授权基数 |

## 5. Phase-1 Local-First 有限正预算边界（`12-16 GB` RAM/VRAM）

在 Phase-1 Local-first 配置（`I-22`）中，严禁对运行时队列、并发度、TTL、图遍历或超时采用 `0`、负数或无界（`null` / `INF`）默认值：

| 参数 | 规范有限正边界 | 非法值（Fail-Closed 拒绝） |
| :--- | :--- | :--- |
| `max_queue_depth` | `1 <= max_queue_depth <= 256` | `<= 0`、无界 |
| `max_concurrent_recalls` | `1 <= max_concurrent_recalls <= 16` | `<= 0`、无界 |
| `max_non_restricted_ttl` | `1s <= max_non_restricted_ttl <= 300s` | `<= 0s`、无界（Restricted/Secret 仍为 `0s`） |
| `graph_max_depth` | `1 <= graph_max_depth <= 3` | `<= 0`、`> 3`、无界 |
| `candidate_budget` | `1 <= candidate_budget <= 1000` | `<= 0`、无界 |
| `wall_clock_deadline` | `10ms <= wall_clock_deadline <= 5000ms` | `< 10ms`、`<= 0ms`、无界 |

## 6. 一致性验证门禁

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-L05-3098-01` | 合并撤销仅解离被撤销等待者（0 载荷、0 `Working Set` 填充）；其余已授权等待者成功；仅当已授权等待者为 `0` 时取消共享任务。 |
| `GATE-L05-3098-02` | `Cache Fill Publication Gate` 强制执行 `max_cas_retries = 0`，并在 CAS 冲突时确定性丢弃陈旧填充。 |
| `GATE-L05-3098-03` | ANN 精确路径降级严格按第 4 节真值表输出 `empty_complete` 与 `partial`，且零未授权基数泄露。 |
| `GATE-L05-3098-04` | 配置校验在运行时准入前拒绝任何超出第 5 节 Phase-1 有限正边界的 `0`、负数或无界值。 |
