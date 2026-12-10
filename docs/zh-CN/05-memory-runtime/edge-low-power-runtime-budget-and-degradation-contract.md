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
    canonical_scope: "Memory Runtime normative contract: edge-low-power-runtime-budget-and-degradation-contract"
    canonical_scope_id: "memory-runtime/edge-low-power-runtime-budget-and-degradation-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "edge-low-power-runtime-budget-and-degradation-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/edge-low-power-runtime-budget-and-degradation-contract.md"
---

# 边缘低功耗运行时预算与降级契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/edge-low-power-runtime-budget-and-degradation-contract.md](../../../05-memory-runtime/edge-low-power-runtime-budget-and-degradation-contract.md)
- Source revision: c9dc350065c45858f068366addcbc3c952fe22a9

## 1. 范围与规范性权威

本规范契约用于闭环 `SR18-05`，定义三档本地硬件资源配置、由操作系统热/内存信号驱动的四级降级状态机与防抖迟滞窗口，以及不可降级的安全底线。计划在 Stage-2 回链的锚点：`05-memory-runtime/runtime-overview.md`（§Memory Runtime Overview）、`05-memory-runtime/runtime-scheduling.md`（§Memory Runtime Scheduling、§7. Candidate and Latency Budgets）与 `05-memory-runtime/working-set-and-cache.md`（§Runtime Working Set and Cache、§13. Performance Budget）。

## 2. 三档运行时资源配置（`I-22`）

| 配置档位（`RuntimeResourceProfile`） | 宿主规格 | RSS 预算 (MB) | `security_gate_reserved_mb` | Working Set (MB) | 本地存储页缓存 (MB) | MMap 上限 (MB) | 最大并发召回 | 候选上限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `EDGE_CONSTRAINED` | 8 GB 边缘/移动 | `256` | `16` | `16` | `8` | `0`（显式开启 `<= 32`） | `2` | `32` |
| `DESKTOP_BALANCED` | 16 GB 桌面 | `768` | `32` | `48` | `32` | `128` | `6` | `100` |
| `WORKSTATION_FULL` | `>= 32 GB` 工作站 | `2048` | `64` | `128` | `128` | `512` | `16` | `256` |

## 3. 四级降级状态机与操作系统信号绑定

运行时 MUST 将 `RuntimeDegradationLevel` 状态迁移绑定至原生 OS 压力信号：macOS（`ProcessInfo.ThermalState`、`isLowPowerModeEnabled`）、Android（ADPF Thermal API、`lmkd`）与 Linux（cgroup v2 PSI `memory`/`cpu`/`io`）：

1. `L0: NOMINAL`：启用全档位预算；词法、本地神经编码器与重排路径全部活跃。
2. `L1: FAIR_THROTTLED`：限流后台回填与压缩，并将非关键召回并发减半。
3. `L2: SERIOUS_LEXICAL_ONLY`：在 `<= 5s` 内释放本地神经编码器与重排器常驻内存；仅提供有界词法召回。
4. `L3: CRITICAL_READONLY_MINIMAL`：冻结非必要缓存填充与非遗忘写入；仅提供最小只读元数据/词法路径，同时保留强制遗忘写入。

### 迟滞与防抖动边界

- 降级确认窗口：`L0 -> L1` 为 `5s`，`L1 -> L2` 为 `3s`，`L2 -> L3` 为 `0s`（立即进入）。
- 升级恢复浸泡窗口：`L3 -> L2` 为 `180s`，`L2 -> L1` 为 `120s`，`L1 -> L0` 为 `60s`。
- 切换速率上限：`max_transitions_per_10m = 4`（不含紧急 `0s` 进入 `L3`）。

## 4. 不可降级安全底线（`I-13`、`I-20`）

1. `security_gate_reserved_mb` MUST 独占预留，在任何降级等级（`L0`-`L3`）下均不得被缓存、向量或查询缓冲区回收。
2. 即使处于 `L3: CRITICAL_READONLY_MINIMAL`，`I-13` Scope/`PermissionEpoch` 校验、`I-20` `ForgetFence` 强制执行与主动遗忘写入 MUST 绝不跳过、延迟或降级。
3. 若安全门禁无法在 `security_gate_reserved_mb` 内完成分配或校验，运行时 MUST 按 fail-closed 返回 `ERR_SECURITY_GATE_UNAVAILABLE`。

## 5. 一致性验证门禁

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-SR-EDGE-01` | 运行时对 `EDGE_CONSTRAINED`、`DESKTOP_BALANCED` 与 `WORKSTATION_FULL` 严格执行第 2 节内存、并发与候选上限。 |
| `GATE-SR-EDGE-02` | OS 热/内存信号（macOS、Android ADPF/`lmkd`、Linux cgroup v2 PSI）确定性映射至 `L0`-`L3`。 |
| `GATE-SR-EDGE-03` | 切入 `L2: SERIOUS_LEXICAL_ONLY` 时在 `<= 5s` 内释放神经编码器与重排器内存。 |
| `GATE-SR-EDGE-04` | 降级窗口（`5s`/`3s`/`0s`）、升级窗口（`60s`/`120s`/`180s`）与 `max_transitions_per_10m = 4` 有效阻断振荡。 |
| `GATE-SR-EDGE-05` | OOM/热压力下 `security_gate_reserved_mb` 保持隔离，`L3` 下 `I-13` Scope/`PermissionEpoch` 与 `I-20` `ForgetFence`/遗忘写入 100% 强制执行。 |
| `GATE-SR-EDGE-06` | 安全门禁资源耗尽或不可用时按 fail-closed 返回 `ERR_SECURITY_GATE_UNAVAILABLE`，零未授权读取。 |
