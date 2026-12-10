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
- Source revision: 337274e27c17b4e9e69022a0966f7faa3a366462

## 1. 范围与规范性权威

本规范契约用于闭环 `SR22-04`（`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`），定义先获取后扇出（Acquire-before-Fanout）的原子预算预留、跨 `H <-> F` 协议边界的六点协作取消检查点 `C1..C6`，以及端侧 `12-16 GB VRAM` 防换页抖动卸载准入控制。计划在 Stage-2 回链的锚点：`05-memory-runtime/runtime-scheduling.md`（L54、L69、L90、L123、L138）。

## 2. `PreFanoutBudgetReservationContract`（`I-13`、`I-16`、`I-20`）

1. 任意多通道扇出分发前 MUST 先原子获取处于 `RESERVED` 态的 `BudgetReservationToken`：
   `reservation_id`、`workload_class`、`principal_quota_id`、`scope_id`、`reserved_cpu_units`、`reserved_ram_bytes`、`reserved_vram_bytes`、`reserved_io_ops`、`deadline_utc`、`lease_ttl_ms`（`TO_VALIDATE`）与 `state` 属于 `{RESERVED, RELEASED, EXPIRED_RECLAIMED}`。
2. 令牌释放 MUST 采用 RAII + CAS 幂等机制；重复释放或与租约过期并发竞态时 MUST 返回 `ALREADY_RELEASED`，零配额泄漏（`I-16`）。
3. 预算耗尽时 MUST 返回强类型 `BUDGET_EXHAUSTED_PARTIAL`（含 `exhausted_dimension`、`omitted_stages[]`、`completed_stages[]`、`safety_fence_verified: true`）；严禁跳过 `I-13`/`I-20` 安全围栏返回未验结果。

## 3. `CooperativeCancellationPropagationContract`（`H <-> F`）

1. 标准取消码：`CANCELLED_CLIENT_ABORT`、`CANCELLED_DEADLINE_EXCEEDED` 与 `CANCELLED_PREEMPTED_BY_SAFETY`。
2. 定义 6 个强制协作取消检查点 `C1..C6`，依次覆盖协议入口（`C1`）、扇出前准入（`C2`）、逐通道分发（`C3`）、融合/水合（`C4`）、激活装包（`C5`）与输出前交接（`C6`），并受有界 `cancellation_delay_ms`（`TO_VALIDATE`）约束。
3. 取消中止路径 MUST 原子回收令牌，且 MUST 绝不绕过 `I-13`/`I-20` 安全校验或泄漏未围栏部分数据。

## 4. `LocalVramOffloadAdmissionContract`（端侧 `12-16 GB VRAM`，`I-22`）

1. 本地 GPU VRAM 卸载严格为可选能力，并受 `vram_headroom_reserve_bytes`（`TO_VALIDATE`）准入门禁保护。
2. 卸载准入 MUST 防止主机 RAM 换页抖动；当剩余 VRAM 低于 `vram_headroom_reserve_bytes` 时，运行时 MUST 确定性零报错降级为 `OFFLOAD_FALLBACK_CPU_ONLY`。

## 5. 一致性验证门禁

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-SR22-04-01` | 任意多路扇出分发前均持有处于 `RESERVED` 态的 `BudgetReservationToken`。 |
| `GATE-SR22-04-02` | 重复释放与租约到期并发竞态下 CAS 幂等返回 `ALREADY_RELEASED`，零配额泄漏（`I-16`）。 |
| `GATE-SR22-04-03` | `BUDGET_EXHAUSTED_PARTIAL` 响应中 `safety_fence_verified` 恒为 `true`（`I-13`、`I-20`）。 |
| `GATE-SR22-04-04` | `C1..C6` 任一检查点注入取消信号均在有界 `cancellation_delay_ms` 内终止并回收令牌。 |
| `GATE-SR22-04-05` | 剩余 VRAM 低于 `vram_headroom_reserve_bytes` 时必触发零报错 `OFFLOAD_FALLBACK_CPU_ONLY`，未校准阈值均标注 `TO_VALIDATE`（`I-22`）。 |
| `GATE-SR22-04-06` | 英文/中文双语镜像与 Stage-1 零写冲突检查 100% 通过（`I-23`、`I-24`）。 |
