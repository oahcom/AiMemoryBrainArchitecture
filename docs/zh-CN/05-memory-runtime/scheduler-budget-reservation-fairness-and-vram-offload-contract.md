---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
  role: design-specification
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
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/scheduler-budget-reservation-fairness-and-vram-offload-contract.md"
    en: "docs/en/05-memory-runtime/scheduler-budget-reservation-fairness-and-vram-offload-contract.md"
    zh-CN: null
---

- 源规范：[05-memory-runtime/scheduler-budget-reservation-fairness-and-vram-offload-contract.md](../../../05-memory-runtime/scheduler-budget-reservation-fairness-and-vram-offload-contract.md)
- 源版本：bfc65e77da08264d541237110189c4c052b65a4f

# 调度器扇出前预算预留、DRR 公平量子安全合并与 12–16 GB VRAM 零阻塞 CPU 回退契约（SR17-05）

## 1. 范围、不变量与无重叠边界
- **范围**：定义扇出前预算预留、原子租约生命周期、赤字轮询（DRR）按主体公平调度、ACL/代际隔离安全 Singleflight 合并，以及 12–16 GB 本地 VRAM 卸载与零阻塞 CPU 回退的规范契约（`#3414` / `SR17-05`）。
- **责任方**：Owner F（主责）、Owner H（规范取消与过载错误码）及 Owner I（按主体配额身份与安全合并键）。
- **不变量**：强制满足 `I-13`（通过强 `CoalescingKey` 实现 Scope/ACL 隔离）、`I-16`（至多一次幂等取消与租约归还）、`I-20`（通过 `forget_fence_seq` 确保遗忘覆盖派生与在途表示）、`I-22`（可复现性能与包络声明）及 `I-23`/`I-24`（双语一致性）。
- **无重叠与阶段二延后**：与 `SR15-04`（`#3338`，仅消费其热状态信号）及 `SR15-05`（`#3339`）正交；向 `05-memory-runtime/runtime-scheduling.md` 添加回链延后至在途 PR 合入后的阶段二执行。

## 2. `PreFanOutBudgetReservation` 与 `SchedulerLease`（扇出前预留）
- **保障预留池**：所有多分支召回或编译任务在派生分支前必须完成预算预留：
  - `P0`（交互关键）：`25%` 专属保底，峰值突发 `100%`。
  - `P1`（标准交互）：`40%` 专属保底，峰值突发 `75%`。
  - `P2`（后台/批处理）：`20%` 专属保底，峰值突发 `50%`。
  - `P3`（维护/索引）：`15%` 专属保底，空闲借用上限 `40%`，`P0`/`P1` 到达时必须在 `10 ms` 内让出。
- **必需预留字段**：`fanout_branch_count`、`requested_ram_bytes`、`requested_graph_nodes`（`P1 <= 2048`，`P2 <= 8192`）、`requested_graph_hops`（`P1 <= 2`，`P2 <= 3`）、`requested_vram_bytes`、`deadline_mono_ns`。
- **原子 `SchedulerLease` 状态机（`I-16`）**：状态迁移严格限定为 `ACTIVE -> COMMITTED | CANCELLED | TIMED_OUT_RECLAIMED`；租约归还必须采用至多一次幂等 CAS 防护以杜绝双重释放；看门狗必须在超过 `deadline_mono_ns` 时硬回收挂起子任务。
- **规范错误码（关闭 `OPEN: H`）**：
  - `ERR_CANCEL_CLIENT_ABORTED`
  - `ERR_CANCEL_DEADLINE_EXCEEDED`
  - `ERR_CANCEL_PREEMPTED_BY_HIGHER_CLASS`
  - `ERR_CANCEL_EPOCH_FENCE_INVALIDATED`
  - `ERR_SCHED_SHED_OVERLOAD`

## 3. `PrincipalFairnessAndSafeCoalescingContract`（DRR 与安全合并）
- **按主体 DRR 公平调度（关闭 `OPEN: I`）**：
  - `PrincipalQuotaId = (tenant_id, principal_id, session_isolation_key, weight_class)`。
  - `base_quantum_units = 64 >= max_single_request_cost` 以保证 $O(1)$ 出队与有界吞吐偏差；`max_deficit_carryover = 128`；非空闲状态下单一主体并发上限 `<= 35%`。
- **64 分片安全合并（`I-13`、`I-20`）**：
  - `CoalescingKey = (canonical_query_digest, index_snapshot_epoch, tenant_id, principal_id, acl_policy_digest, permission_epoch, forget_fence_seq, execution_mode_tag)`。
  - 每次合并执行持有独立 `DetachedCancelToken` 与原子 `active_waiter_count`；单个等待者取消仅递减计数而不中断同伴，仅当 `active_waiter_count == 0` 或权限/遗忘栅栏推进时才取消底层任务。
  - **优先级继承**：当高优先级等待者（如 `P1`）加入在途低优先级执行（如 `P2`）时，底层执行必须立即继承高优先级以消除优先级反转。

## 4. `LocalVramOffloadEnvelope`（12–16 GB VRAM 与零阻塞 CPU 回退）
- **分配器与系统预留上限**：强制 `arena_extend_strategy = kSameAsRequested`、`cudnn_max_workspace_cap_mb <= 128`，系统/显示预留 `>= 1.5–2.0 GiB`；Apple Silicon 统一内存工作集上限为 `recommendedMaxWorkingSetSize * 0.85`。
- **迟滞水位与队列上限**：
  - 绿线 `<= 70%` 正常派发；黄线 `70%–78%` 暂停 `P3` GPU 派发；红线 `>= 82%` 打开 GPU 熔断器；迟滞恢复阈值 `68%`。
  - GPU 队列约束：`max_inflight_batches <= 2`、`max_queue_depth_p1 <= 4`、`p1_gpu_wait_timeout_ms = 18 ms`。
- **零阻塞确定性 CPU 回退**：词法（BM25/FTS）与结构化召回必须运行在隔离的 CPU 线程池上，严禁与 GPU 队列共享锁或同步阻塞等待 CUDA/Metal 流；一旦触发熔断或等待超过 `18 ms`，立即返回确定性 CPU 召回结果并标记 `degraded_reason=GPU_VRAM_OR_QUEUE_CIRCUIT_OPEN`。

## 5. 可证伪验证门禁（`GATE-SR-SCH-01..06`）
| 门禁编号 | 验证场景 | 通过判据 |
| --- | --- | --- |
| `GATE-SR-SCH-01` | 5 倍并发多分支扇出突发 | 峰值工作集 `<= 1.05x B_total`，`0` 次 OOM，`1 s` 内 `leaked_leases == 0`。 |
| `GATE-SR-SCH-02` | 10 倍噪声邻居 `P2` 洪泛对比 8 个正常主体 | 正常主体保持 `>= 95%` 公平配额，`P0`/`P1` 预留池 `100%` 命中，P99 排队退化 `<= 15%`。 |
| `GATE-SR-SCH-03` | 交替变更 `permission_epoch` 与 `forget_fence_seq` | `0` 次跨权限合并复用且 `0` 次已遗忘记忆泄漏（`I-13`/`I-20`）。 |
| `GATE-SR-SCH-04` | 64 等待者中首个于 `5 ms` 取消、全员取消与 `P1` 加入 `P2` | 其余 63 个 `100%` 成功；全员取消后 `<= 10 ms` 停止任务并归还租约；`P1` 加入立即触发优先级继承。 |
| `GATE-SR-SCH-05` | GPU 队列饱和 / `82%` VRAM 红线压测 | `P1` 词法/结构化 P99 延迟增幅 `<= 10%`，GPU 等待 `<= 18 ms` 熔断回退，`0` 次 CUDA/Metal OOM（`I-22`）。 |
| `GATE-SR-SCH-06` | 挂起子任务看门狗回收与双语一致性 | 严格满足配额账本守恒（`I-16`，零双重释放）且 `docs/{en,zh-CN}/` 达成 `100%` 对等（`I-23`/`I-24`）。 |
