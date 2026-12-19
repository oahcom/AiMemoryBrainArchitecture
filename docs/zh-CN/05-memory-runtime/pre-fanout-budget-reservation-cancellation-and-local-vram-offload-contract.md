---
document_metadata:
  steward: "Architecture Governance"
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
    canonical_scope: "Memory Runtime normative contract: pre-fanout-budget-reservation-cancellation-and-local-vram-offload-contract"
    canonical_scope_id: "memory-runtime/pre-fanout-budget-reservation-cancellation-and-local-vram-offload-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "pre-fanout-budget-reservation-cancellation-and-local-vram-offload-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/pre-fanout-budget-reservation-cancellation-and-local-vram-offload-contract.md"
---

# 扇出前预算预留、协作取消传播与端侧 12-16 GB VRAM 卸载准入契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/pre-fanout-budget-reservation-cancellation-and-local-vram-offload-contract.md](../../../05-memory-runtime/pre-fanout-budget-reservation-cancellation-and-local-vram-offload-contract.md)
- Source revision: c59b1a87d9d23ad3e48330fc6aaccd07f292111e

## 1. 范围与规范性权威

本规范契约用于闭环 `SR22-04`（`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`），定义先获取后扇出（Acquire-before-Fanout）的原子预算预留、跨 `H <-> F` 协议边界的六点协作取消检查点 `C1..C6`，以及端侧 `12-16 GB VRAM` 防换页抖动卸载准入控制。计划在 Stage-2 回链的锚点：`05-memory-runtime/runtime-scheduling.md`（§5 Request Classification、§7 Candidate and Latency Budgets、§9 Backpressure and Admission、§10 Cancellation and Supersession、§14 Cache Semantics、§16 Performance Budget）。

## 2. `PreFanoutBudgetReservationContract`（`I-13`、`I-16`、`I-20`）

1. 每次多通道扇出在派发前 MUST 原子获取处于 `RESERVED` 状态的 `BudgetReservationToken`：
   `reservation_id`、`workload_class`、`principal_quota_id`、`scope_id`、`reserved_cpu_units`、`reserved_ram_bytes`、`reserved_vram_bytes`、`reserved_io_ops`、`deadline_utc`、`lease_ttl_ms`（`TO_VALIDATE`），以及取自 `{RESERVED, RELEASED, EXPIRED_RECLAIMED}` 的 `state`。
2. 对于可卸载至 GPU 的请求，`reserved_vram_bytes` 的预留 MUST 在第 4 节定义的单一原子 VRAM 准入线性化点执行，确保余量检查与配额累加之间不存在竞态窗口。
3. 令牌释放 MUST 采用 RAII + CAS 幂等语义；重复释放或租约过期后释放 MUST 返回 `ALREADY_RELEASED` 且保持零配额泄漏（`I-16`）。
4. 预算耗尽时 MUST 返回带类型的 `BUDGET_EXHAUSTED_PARTIAL`（`exhausted_dimension`、`omitted_stages[]`、`completed_stages[]`、`safety_fence_verified: true`）；严禁通过跳过 `I-13`/`I-20` 围栏来返回未经校验的结果。

## 3. `CooperativeCancellationPropagationContract`（`H <-> F`）

1. 标准取消码：`CANCELLED_CLIENT_ABORT`、`CANCELLED_DEADLINE_EXCEEDED` 与 `CANCELLED_PREEMPTED_BY_SAFETY`。
2. 六个强制协作取消检查点（`C1..C6`）覆盖协议入口（`C1`）、扇出前准入（`C2`）、逐通道派发（`C3`）、融合/水合（`C4`）、激活打包（`C5`）与发送前交接（`C6`），并受 `cancellation_delay_ms`（`TO_VALIDATE`）约束。
3. **等待者作用域取消与共享任务取消区分（`05-memory-runtime/runtime-scheduling.md` §10 & §14）**：
   - 当相同且安全的在途任务在多个已授权等待者之间合并执行时，取消单个等待者（`CANCELLED_CLIENT_ABORT`）MUST 仅解绑该等待者的本地响应句柄，且在其他已授权等待者仍需该任务时 MUST NOT 终止共享任务或释放其共享 `BudgetReservationToken`；逐等待者响应前授权复核仍为强制要求。
   - 当且仅当活跃已授权等待者数量归 `0`、共享截止时间到期（`CANCELLED_DEADLINE_EXCEEDED`）或发生安全/遗忘/撤销抢占（`CANCELLED_PREEMPTED_BY_SAFETY`）时，运行时才 MUST 沿 `C1..C6` 取消共享任务并通过 CAS 原子释放其 `BudgetReservationToken`（重复释放或过期后释放返回 `ALREADY_RELEASED`）。
   - 取消或截止时间到期后产生的迟到结果 MUST 被丢弃，除非经独立校验且策略允许，否则 MUST NOT 写入 Working Set 或缓存。
4. 取消中止路径 MUST 原子释放所持令牌，且 MUST NEVER 绕过 `I-13`/`I-20` 安全检查或泄漏未过围栏的部分载荷。

## 4. `LocalVramOffloadAdmissionContract`（`12-16 GB VRAM`、`I-22`）

1. 端侧 GPU VRAM 卸载严格为可选项，并受 `vram_headroom_reserve_bytes`（`TO_VALIDATE`）门控。
2. **单一原子准入线性化点**：VRAM 余量检查与 `requested_vram_bytes` 并发预留 MUST 在共享预留账本下作为单一原子准入步骤执行：
   - 当且仅当 `free_vram_bytes - total_reserved_vram_bytes - requested_vram_bytes >= vram_headroom_reserve_bytes` 时，才准入 GPU 卸载并原子累加 `total_reserved_vram_bytes += requested_vram_bytes`（绑定至 `BudgetReservationToken.reserved_vram_bytes`）。
   - 否则，运行时 MUST 预留 `0` VRAM，并 MUST 确定性、零错误地降级至 `OFFLOAD_FALLBACK_CPU_ONLY`，防止宿主机内存换页抖动。
3. 令牌释放或租约过期时，运行时 MUST 通过 CAS 精确扣减一次 `total_reserved_vram_bytes` 中的对应 `reserved_vram_bytes`。

## 5. 一致性验证门禁

| Gate ID | 验证标准 |
| :--- | :--- |
| `GATE-SR22-04-01` | 每次多通道扇出在派发前均持有有效的 `RESERVED` 状态 `BudgetReservationToken`。 |
| `GATE-SR22-04-02` | 并发重复释放与租约过期竞态均幂等返回 `ALREADY_RELEASED` 且零配额泄漏（`I-16`）。 |
| `GATE-SR22-04-03` | `BUDGET_EXHAUSTED_PARTIAL` 响应始终维持 `safety_fence_verified == true`（`I-13`、`I-20`）。 |
| `GATE-SR22-04-04` | 在任意 `C1..C6` 检查点注入取消均在有界 `cancellation_delay_ms` 内终止；单等待者取消保留其他已授权等待者仍需的合并共享任务及 `BudgetReservationToken`，仅当活跃等待者归 `0`、共享截止时间到期或安全抢占时通过 CAS 回收令牌。 |
| `GATE-SR22-04-05` | 并发 VRAM 准入强制执行原子条件 `free_vram_bytes - total_reserved_vram_bytes - requested_vram_bytes >= vram_headroom_reserve_bytes`，不满足时零错误降级为 `OFFLOAD_FALLBACK_CPU_ONLY`；所有未标定阈值均携带 `TO_VALIDATE`（`I-22`）。 |
| `GATE-SR22-04-06` | EN/zh-CN 双语镜像与 Stage-1 零碰撞检查 100% 通过（`I-23`、`I-24`）。 |
