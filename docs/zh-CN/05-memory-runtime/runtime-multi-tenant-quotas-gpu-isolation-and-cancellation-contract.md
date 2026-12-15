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
      last_verified_date: null
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Candidate
    canonical_scope: "Memory Runtime normative contract: runtime-multi-tenant-quotas-gpu-isolation-and-cancellation-contract"
    canonical_scope_id: "memory-runtime/runtime-multi-tenant-quotas-gpu-isolation-and-cancellation-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "runtime-multi-tenant-quotas-gpu-isolation-and-cancellation-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/runtime-multi-tenant-quotas-gpu-isolation-and-cancellation-contract.md"
---

# 运行时多租户配额、线程池舱壁隔离、无 GPU 确定性回退与取消传播契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/runtime-multi-tenant-quotas-gpu-isolation-and-cancellation-contract.md](../../../05-memory-runtime/runtime-multi-tenant-quotas-gpu-isolation-and-cancellation-contract.md)
- Source revision: b7145512ecdd2e472a114d3dd859dc5c219e4697

## 1. 范围与规范性权威

本规范契约用于闭环 `SR20-04`（`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`），定义双层多租户并发配额、交互/后台线程池物理舱壁隔离、扇出前原子预算预留、可选 GPU 旁路熔断以及绑定 Owner I `i_permission_epoch` 的全链路取消传播。计划在 Stage-2 回链的锚点：`05-memory-runtime/runtime-scheduling.md`。

## 2. 双层配额与物理线程池舱壁隔离

0. **权威租户配额身份**：配额记账 MUST 严格以经验证传输/鉴权上下文派生的 `QuotaPrincipalKey = (authenticated_tenant_id, authenticated_principal_id)` 为键，对齐 `05-memory-runtime/runtime-scheduling.md` §21–22（`authenticated principal` 与规范化 `Scope` 引用；对 Owner I 的 `per-principal quota identity` 开放边界采取 fail-closed 绑定）。严禁（MUST NOT）采信未验证载荷中的租户/主体字段。
1. 并发度 MUST 受 `per_principal_concurrency_cap`（默认 `<= 25%` 交互池容量）与 `per_session_inflight_cap`（默认 `<= 4`）双层约束。
2. 当交互池利用率达到 `>= 70%` 拥塞水位时，MUST 立即收回弹性借用配额。
3. 超配额请求 MUST 快速返回 `QUOTA_EXCEEDED_FAST_FAIL` 及带抖动的 `retry_after_ms`（单请求客户端重试 `<= 3` 次，全局重试占比 `< 10%`，守护 `I-16`）。
4. `interactive_recall_pool`（默认 `85%`，可配 `80-90%`）与 `background_refresh_pool`（默认 `15%`，可配 `10-20%`）MUST 物理隔离，严禁共享线程或等待队列。

## 3. 扇出前原子 `BudgetReservationToken` 与 GPU 旁路熔断

1. 任意多通道扇出前 MUST 先获取 `BudgetReservationToken`（含 `reservation_id`、`QuotaPrincipalKey`、`session_id`、`pool_class`、`reserved_concurrency_slots`、`reserved_memory_bytes`、`reserved_channel_budget`、`expires_at_utc_ms`、`state` 属于 `{RESERVED, COMMITTED, RELEASED, EXPIRED}`）。任一维度不足 MUST 零扇出快速拒绝。**生命周期与竞态裁决**：状态迁移（`RESERVED -> COMMITTED`、`RESERVED -> RELEASED`、`RESERVED -> EXPIRED`）MUST 在 `state` 的单写者原子 CAS 线性化点串行裁决；对 `RELEASED`/`EXPIRED`/`COMMITTED` 的重复 `RELEASE` MUST 幂等空操作（`0` 重复返还）；过期与提交竞态中，若 `EXPIRED` CAS 胜出或提交线性化时 `now_utc_ms >= expires_at_utc_ms`，`COMMIT` MUST fail-closed 返回 `RESERVATION_EXPIRED` 且零扇出，若 `COMMITTED` 严格先于过期胜出则清理器 MUST NOT 回收。
2. 词法与结构化检索通道 MUST 零 GPU 依赖。可选 GPU/重排器任务 MUST 使用独立有界队列 `gpu_optional_queue` 及等待预算 `gpu_queue_wait_budget_ms`（默认 `<= 15 ms` 或剩余截止时间 `<= 25%`）；超限 MUST 立即触发 `GPU_QUEUE_SATURATED_BYPASS` 旁路跳过，绝不阻塞主路径。

## 4. 取消传播、截止时间衰减与类型化完备性信封

1. 每一跳 MUST 计算 `remaining_deadline_ms = deadline_utc_ms - now_utc_ms - hop_overhead_ms`，若 `<= 0` 则立即终止。
2. 层次化 `CancellationToken` MUST 在 `<= 10 ms` 宽限窗内中止全部子通道，统一响应客户端取消、超时、`I-20` 遗忘及出队/执行 `i_permission_epoch` 变更。严格 fail-closed 绑定 `09-security-governance/scope-and-revocation-policy.md` §7 `PermissionEpoch`（`(policy_domain_id, issuer, generation, policy_version, effective_time, revocation_stream_pos)`）：代次仅在同 `(policy_domain_id, issuer)` 内单调（严禁跨域比较或算术）；消费端仅可（MAY）在持有连续已认证撤销流视图或同步向 Owner I 重校验后信任缓存 epoch，缺失 epoch、分区失联或未知域/签发者 MUST fail-closed。
3. `RecallCompletenessEnvelope` MUST 显式上报 `completeness_status`、`required_channels`、`executed_channels`、`omitted_channels_with_reason`、`watermarks`、`canonical_fence_status`、`policy_replan_triggered` 与 `i_permission_epoch_checked`；发生任意 `PermissionEpoch` 失败或递增时 `policy_replan_triggered` MUST 为 `true` 且失权泄露 `= 0`，存在任何省略、降级或重规划时严禁标记 `COMPLETE`。

## 5. 一致性验证门禁

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-SR20-04-01` | 单恶意重租户 10x 压测下正常租户交互 `p99` 增幅 `<= 15%`、成功率 `>= 99.9%`，超额 100% 快速拒绝。 |
| `GATE-SR20-04-02` | 后台池 200% 过载下交互召回 `p95` 偏差 `<= 10%`，零线程串用。 |
| `GATE-SR20-04-03` | 5x 突发下被拒请求下游扇出 `= 0`、峰值 RSS `<= 1.05x` 预算，结束后 5s 内未归还 `BudgetReservationToken = 0`。 |
| `GATE-SR20-04-04` | GPU 延迟注入 `2000 ms` 时词法/结构化 `p99` 增幅 `<= 5%`，信封准确标记 `PARTIAL_DEGRADED` + `GPU_QUEUE_SATURATED_BYPASS`。 |
| `GATE-SR20-04-05` | 取消、超时或 `i_permission_epoch` 撤销在 `<= 10 ms` 内传播至全部子通道，孤儿任务 `= 0`、失权数据泄露 `= 0`。 |
| `GATE-SR20-04-06` | 纯架构边界与 `docs/{en,zh-CN}/` 1:1 双语镜像对齐通过（`I-23`、`I-24`）。 |
