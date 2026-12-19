---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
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
    canonical_scope: "Memory Runtime normative contract: fence-aware-six-checkpoint-closure-and-skew-contract"
    canonical_scope_id: "memory-runtime/fence-aware-six-checkpoint-closure-and-skew-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "fence-aware-six-checkpoint-closure-and-skew-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/fence-aware-six-checkpoint-closure-and-skew-contract.md"
---

# 栅栏感知六检查点闭环与权威偏差契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/fence-aware-six-checkpoint-closure-and-skew-contract.md](../../../05-memory-runtime/fence-aware-six-checkpoint-closure-and-skew-contract.md)
- Source revision: de077b769b1cdd010d56dd9d981afe82b4c87405

## 1. 范围与规范性权威

本规范契约用于闭环 `SR20-03`，定义不可变 `CheckpointAuthorityEnvelope`、四类权威强类型隔离、六检查点（`CP-1` 至 `CP-6`）执行流水线、两层 `I-22` 延迟目标预算以及 `CL-01`..`CL-05` 闭环矩阵。计划在 Stage-2 回链的锚点：`05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`（L70、L103-104、L147-156、L211-226）、`05-memory-runtime/activation-policy-engine.md`（L72）与 `05-memory-runtime/retrieval-engine.md`（L68）。

## 2. `CheckpointAuthorityEnvelope` 与四类强类型隔离（`I-13`、`I-20`）

每次检索与激活尝试 MUST 携带不可变 `CheckpointAuthorityEnvelope`：
- `request_id`、`attempt_id`（`max_replan_attempts = 2`）、`scope_token_hash`；
- `i_permission_epoch`（类型 1：I 层权限权威）；
- `authoritative_forget_fence_generation`（类型 2：权威遗忘栅栏代际）；
- `d_forget_fence_cursor`（类型 3：D 层存储游标，绝不作为独立安全证明）；
- `f_local_invalidation_gen`（类型 4：F 层本地缓存失效计数，绝不作为安全证明）；
- `snapshot_captured_mono_ns` 与 `max_local_staleness_ms <= 50 ms`。

严禁在这四类权威/计数器类型之间进行跨类型比较或隐式类型转换。

## 3. 六检查点流水线（`CP-1` 至 `CP-6`）

| 检查点 | 阶段 | 规范性规则 |
| :--- | :--- | :--- |
| `CP-1` | 缓存读取 | 返回任何缓存命中前，校验完整 `CheckpointAuthorityEnvelope` 与本地原子 epoch/fence。 |
| `CP-2` | 评分前丢弃 | 在相关性评分前过滤已撤销/已遗忘候选（被丢弃项的 `relevance_scorer_invocation_count == 0`）。 |
| `CP-3` | 融合后门禁 | 在候选水合与证据装配前再次校验权限 epoch 与遗忘栅栏。 |
| `CP-4` | 激活策略 | 在上下文装包前校验 `scope_token_hash` 与信封新鲜度。 |
| `CP-5` | 输出前同步 | 在 `max_local_staleness_ms <= 50 ms` 内执行权威同步检查且 `0` 提前流式输出；偏差时触发 `SUPPRESS_AND_REPLAN`（`<= 2` 次，与 `#3121` 统一并重入 `FENCE_RESOLVED`），耗尽后以 `FAIL_CLOSED_CANCEL` 终止并返回规范错误码 `STALE_FENCE`（按 `SR23-05` 与 `SEC17-03` 适用时携带 `ERR_SNAP_FENCE_ADVANCE_ABORT` / `ERR_SNAP_PERM_EPOCH_REVOKED` / `ERR_STALE_INDEX_BEHIND_FORGET_FENCE`）。 |
| `CP-6` | G 层交接 | 仅在附带匹配已校验信封的 `VerifiedHandoffReceipt` 时允许向 G 层移交载荷。 |

## 4. 两层延迟预算（`I-22`、`TO_VALIDATE`）与闭环矩阵

- **本地快检查点（`CP-1`..`CP-4`）**：单点目标 `<= 0.50 ms`，累计和 `<= 1.50 ms`（`TO_VALIDATE`）。
- **权威同步与交接（`CP-5`..`CP-6`）**：单点目标 `<= 8.0 ms`，六点总增量 `<= 10.0 ms`（`TO_VALIDATE`）。
- **闭环矩阵（§1.3 `CL-01`..`CL-05`）**：
  - `CL-01`：四类权威强类型隔离（编译/模式层拒绝跨类型比较）。
  - `CL-02`：`CP-2` 评分前丢弃保证已撤销/已遗忘项的 `relevance_scorer_invocation_count == 0`。
  - `CL-03`：通知黑洞测试（Notification Blackhole Test）——即使 100% 丢失异步失效通知，`CP-5` `50 ms` 同步仍能捕获偏差并阻断输出。
  - `CL-04`：重规划耗尽（`attempt_id > 2`）确定性从 `SUPPRESS_AND_REPLAN` 转为 `FAIL_CLOSED_CANCEL`，且 `0` 提前刷新。
  - `CL-05`：`CP-6` 拒绝任何缺少有效 `VerifiedHandoffReceipt` 的 G 层交接。

## 5. 一致性验证门禁

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-SR20-03-01` | `CheckpointAuthorityEnvelope` 强制不可变与四类强类型隔离（绝不接受 `f_local_invalidation_gen`/`d_forget_fence_cursor` 作为安全证明）。 |
| `GATE-SR20-03-02` | `CP-2` 在评分前丢弃已撤销/已遗忘候选，满足 `relevance_scorer_invocation_count == 0`。 |
| `GATE-SR20-03-03` | `CP-5` 强制 `<= 50 ms` 权威新鲜度检查、`0` 提前输出，并通过通知黑洞测试（`CL-03`）。 |
| `GATE-SR20-03-04` | 权威偏差触发最多 `max_replan_attempts = 2` 次 `SUPPRESS_AND_REPLAN`，耗尽后确定性终止为 `FAIL_CLOSED_CANCEL`。 |
| `GATE-SR20-03-05` | `CP-6` 要求每次 G 层交接均携带匹配信封标识的 `VerifiedHandoffReceipt`。 |
| `GATE-SR20-03-06` | 基准测试跟踪两层延迟目标（`CP-1..4 <= 0.50ms / 1.50ms`、`CP-5..6 <= 8.0ms / 10.0ms`，`TO_VALIDATE`）与 `CL-01..CL-05`。 |
