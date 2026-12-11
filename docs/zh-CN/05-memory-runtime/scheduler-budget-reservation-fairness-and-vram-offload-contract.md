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
      last_verification_note: "Issue #3414（SR17-05）的 Draft/Candidate 规范性架构契约；尚未证明运行时实现或混沌门禁执行。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Scheduler pre-fan-out budget reservation, DRR fairness, safe coalescing, and 12-16 GB VRAM zero-block CPU fallback contract (Issue #3414 / SR17-05)"
    canonical_scope_id: "memory-runtime/scheduler-budget-reservation-fairness-vram-offload"
    canonical_scope_keywords:
      - scheduler-budget-reservation
      - drr-fairness
      - safe-coalescing
      - vram-offload
      - sr17-05
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/scheduler-budget-reservation-fairness-and-vram-offload-contract.md"
    en: "docs/en/05-memory-runtime/scheduler-budget-reservation-fairness-and-vram-offload-contract.md"
    zh-CN: null
---

# 调度器扇出前预算预留、DRR 公平量子安全合并与 12–16 GB VRAM 零阻塞 CPU 回退契约

- 版本：1.0.0-draft
- 状态：**Draft / Candidate**（Issue #3414 / `SR17-05` 拟议规范性架构目标；合入并通过 Owner 批准前非最终 SSOT）
- 源规范：[规范性原文](../../../05-memory-runtime/scheduler-budget-reservation-fairness-and-vram-offload-contract.md)
- 源版本：1b9ef7ddec77db505094ee8e6b63fab53c761ee7
- 范围：`05-memory-runtime` 阶段 1 零碰撞规范性契约与可证伪门禁（`GATE-SR-SCH-01..06`）；阶段 2 对 `05-memory-runtime/runtime-scheduling.md`（§11–§22）的交叉引用更新滞后于在途 PR 合入后单开小 PR。零 `crates/**`、CI、`INDEX.md` 或超出 `I-01..I-24` 的新增不变量改动。

## 1. 权威边界、不变量与正交性

1. **不变量与责任域**：严格遵守 `I-13`（经 `CoalescingKey` 实现 Scope 与权限隔离）、`I-16`（`SchedulerLease` 原子状态机至多归还一次幂等性）、`I-20`（经 Owner D 签发的 `ForgetFenceGeneration` / `ForgetFenceCursor` 将 Forget 覆盖至派生在途任务）、`I-22`（12–16 GB 显存/统一内存可复现度量包络）与 `I-23`/`I-24`（双语对等，严格限定于 `I-01..I-24`）。主责：**Owner F**（运行时调度与本地 GPU 卸载）；协同：**Owner H**（规范化取消与过载错误码）与 **Owner I**（每主体配额身份与安全合并键）。
2. **强类型权威与正交边界**：运行时（F）消费 D 的 `ForgetFence` 与 I 的 `PermissionEpoch`，严禁（MUST NOT）自行铸造、降低或绕过任一权威。本契约仅只读消费 `SR15-04`（`#3338`）温控/电源信号，与 `SR15-04` 及 `SR15-05`（`#3339`）零重叠。具体运行时数据结构、执行器与线程池实现由实现自行定义。

## 2. `PreFanOutBudgetReservation` 与 `SchedulerLease`（先预扣、后扇出）

1. **扇出前原子预扣**：为消除 $N \times K \times W$ Check-Then-Act OOM 雪崩，每个多路扇出请求在派生任何子分支前必须（MUST）获取原子 `PreFanOutBudgetReservation` 并签发 `ACTIVE` 状态的 `SchedulerLease`。
2. **P0–P3 保底预留池**：`P0` 独占 25% 保底（峰值 100%）；`P1` 独占 40% 保底（峰值 75%）；`P2` 保底 20%（峰值 50%）；`P3` 保底 15%（空闲可借至 40%），且 `P3` 空闲借用配额在 `P0`/`P1` 到达时必须（MUST）于 `10 ms` 内让渡。
3. **预扣字段契约**：`PreFanOutBudgetReservation` 申报 `fanout_branch_count`、`requested_ram_bytes`、`requested_graph_nodes`（`P1 <= 2048`，`P2 <= 8192`）、`requested_graph_hops`（`P1 <= 2`，`P2 <= 3`）、`requested_vram_bytes` 与 `deadline_mono_ns`。
4. **租约状态机与规范化错误码（收敛 `OPEN: H`）**：每张 `SchedulerLease` 必须（MUST）遵循原子状态机 `ACTIVE -> COMMITTED | CANCELLED | TIMED_OUT_RECLAIMED` 并至多归还一次预扣配额（`I-16`）。超时租约必须（MUST）由看门狗硬回收并输出规范化错误码：`ERR_CANCEL_CLIENT_ABORTED`、`ERR_CANCEL_DEADLINE_EXCEEDED`、`ERR_CANCEL_PREEMPTED_BY_HIGHER_CLASS`、`ERR_CANCEL_EPOCH_FENCE_INVALIDATED` 或 `ERR_SCHED_SHED_OVERLOAD`。
5. **Fail-Closed 反例断言**：任何无 `ACTIVE` 租约的扇出、超限请求或重复归还必须（MUST）执行 Fail-Closed 拒绝，且重复归还严禁（MUST NOT）虚增配额池容量。

## 3. `PrincipalFairnessAndSafeCoalescingContract`（DRR 与 64 分片安全合并）

1. **DRR 公平排队（收敛 `OPEN: I`）**：公平排队必须（MUST）按 `PrincipalQuotaId = (tenant_id, principal_id, session_isolation_key, weight_class)` 调度，设定 `base_quantum_units = 64 >= max_single_request_cost`（保证 $O(1)$ 出队与有界吞吐偏差）、`max_deficit_carryover = 128`，非空闲态单主体并发上限 `<= 35%`。
2. **64 分片安全合并（守 `I-13` / `I-20`）**：64 分片合并器必须（MUST）严格以 `CoalescingKey = (canonical_query_digest, index_snapshot_epoch, tenant_id, principal_id, session_isolation_key, ScopeRef, Environment, acl_policy_digest, permission_epoch, forget_fence_generation: ForgetFenceGeneration, forget_fence_cursor: ForgetFenceCursor, execution_mode_tag)`（由 Owner D 签发 `ForgetFenceGeneration` / `ForgetFenceCursor`，Owner I 签发 `PermissionEpoch`） 为键，严禁（MUST NOT）在任一安全或围栏字段不同时复用在途任务。
3. **解耦取消与优先级继承**：共享在途任务必须（MUST）绑定独立 `DetachedCancelToken` 与原子 `active_waiter_count`（不绑定首位等待者上下文）；底层任务仅在 `active_waiter_count == 0` 或 `permission_epoch` 或 Owner D `ForgetFenceGeneration` / `ForgetFenceCursor` 推进（`ERR_CANCEL_EPOCH_FENCE_INVALIDATED`）时可（MAY）取消。高优先级等待者挂载低优先级在途任务时，共享任务必须（MUST）继承更高优先级以防止优先级反转。

## 4. `LocalVramOffloadEnvelope`（12–16 GB 显存包络与零阻塞 CPU 回退）

1. **有界显存分配**：12–16 GB 离散卡（如 RTX 4060 Ti 16 GB，288 GB/s）与 16 GB Apple 统一内存（wired 上限约 75%–78%，~11.5–12 GiB）本地 GPU 卸载必须（MUST）强制 `arena_extend_strategy = kSameAsRequested`、`cudnn_max_workspace_cap_mb <= 128` 与 OS/显示预留边际 `>= 1.5–2.0 GiB`（Apple Silicon 另受 `recommendedMaxWorkingSetSize * 0.85` 约束），严禁（MUST NOT）使用 `kNextPowerOfTwo`、无界 `gpu_mem_limit = SIZE_MAX` 或 `cudnn_conv_use_max_workspace=1`。
2. **水位迟滞与队列上限**：水位迟滞必须（MUST）执行绿线 `<= 70%`（正常）、黄线 `70%–78%`（暂停 `P3`）、红线 `>= 82%`（开启 GPU 熔断）与迟滞恢复 `68%`，并约束 `max_inflight_batches <= 2`、`max_queue_depth_p1 <= 4` 与 `p1_gpu_wait_timeout_ms = 18 ms`。
3. **零阻塞确定性 CPU 回退**：词法（BM25/FTS）与结构化召回必须（MUST）运行在独立 CPU 线程池，严禁（MUST NOT）与 GPU 队列共享锁或同步等待 CUDA/Metal Stream。当 GPU 熔断开启或 `P1` GPU 等待超过 `18 ms` 时，调度器必须（MUST）立即返回确定性 CPU 召回结果并标注 `degraded_reason=GPU_VRAM_OR_QUEUE_CIRCUIT_OPEN`。

## 5. 可证伪压测与混沌门禁（`GATE-SR-SCH-01..06`，`SPECIFIED / NOT RUN`）

从 `Candidate` 晋升前，全部六项可证伪压测与混沌门禁必须（MUST）在声明硬件与负载包络下通过（`I-22`）：

| 门禁 | 对抗注入条件 | 可证伪通过判据 |
| --- | --- | --- |
| `GATE-SR-SCH-01` | $5\times$ 容量并发多路扇出 | 峰值工作集 `<= 1.05x B_total`；`0` 次 OOM；`1 s` 内 `leaked_leases == 0` |
| `GATE-SR-SCH-02` | 恶意主体 $10\times$ `P2` 洪泛对比 8 个正常主体 | 正常主体 `>= 95%` 公平配额；`P0`/`P1` 保底 100% 命中；P99 排队劣化 `<= 15%` |
| `GATE-SR-SCH-03` | 交替变更 `permission_epoch` 与 Owner D `ForgetFenceGeneration` / `ForgetFenceCursor` | `0` 次跨权限复用；`0` 条已遗忘记忆泄露（`I-13`/`I-20`） |
| `GATE-SR-SCH-04` | 64 等待者首位 `5 ms` 取消；全取消与 `P1` 挂载 `P2` | 其余 63 个成功率 100%；全取消 `<= 10 ms` 终止并还租；`P1` 立即提权 `P2` |
| `GATE-SR-SCH-05` | 占满 GPU 队列 / 触发 `82%` 显存红线 | `P1` CPU 词法/结构化 P99 增幅 `<= 10%`；GPU 等待 `<= 18 ms` 回退；`0` 次 CUDA/Metal OOM |
| `GATE-SR-SCH-06` | 注入挂起子任务看门狗回收与双语审计 | 配额账本严格守恒（`I-16`，零双还）；`docs/{en,zh-CN}/` 100% 对齐（`I-23`/`I-24`） |

## 6. 权威一手参考证据

- [Shreedhar & Varghese (1996) DRR](https://web.stanford.edu/class/ee384x/EE384X/papers/DRR.pdf)；[Google SRE Ch.21](https://sre.google/sre-book/handling-overload/) / [Ch.22](https://sre.google/sre-book/addressing-cascading-failures/)；[Envoy Adaptive Concurrency](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/adaptive_concurrency_filter)。
- [Go `singleflight`](https://pkg.go.dev/golang.org/x/sync/singleflight)；[Singleflight 取消与分片实测](https://www.issoh.co.jp/tech/details/9058/)；[ONNX Runtime CUDA EP](https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html)；[vLLM Engine Args](https://docs.vllm.ai/en/v0.6.3/models/engine_args.html)；[llama.cpp Server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md?plain=1)；[Apple Metal `recommendedMaxWorkingSetSize`](https://developer.apple.com/documentation/metal/mtldevice/recommendedmaxworkingsetsize)；[RTX 4060 Ti 16 GB](https://www.techpowerup.com/310909/16gb-variant-of-geforce-rtx-4060-ti-launches-july-18)。
