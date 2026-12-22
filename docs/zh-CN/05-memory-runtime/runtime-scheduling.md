---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "dd9d8091eb83019b4b8f37214e188896c6a63b7f68acc0e61474edffa9666b91"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-140/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-26"
      last_verification_note: "Mirror body retained unchanged; semantic parity checked at heading and cross-reference level only."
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
    canonical_scope: "Memory Runtime design specification: runtime-scheduling"
    canonical_scope_id: "memory-runtime/runtime-scheduling"
    canonical_scope_keywords:
      - "admission"
      - "scheduling"
      - "cancellation"
      - "backpressure"
      - "codel"
      - "thermal-fsm"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/runtime-scheduling.md"
    en: "docs/en/05-memory-runtime/runtime-scheduling.md"
    zh-CN: null
---
- 源规范：[05-memory-runtime/runtime-scheduling.md](../../../05-memory-runtime/runtime-scheduling.md)
- 源版本：f86cd19268d3ddcb76c3d8b55c2ab1f9ffad6795
# Memory Runtime Scheduling（记忆运行时调度）

- 文档 ID：F-SCHEDULING-001
- 版本：1.0
- Owner：Session F — MR-04（协同 Owner D WAL 检查点与 Owner C 端侧运行态）
- 对应英文：[Memory Runtime Scheduling](../../en/05-memory-runtime/runtime-scheduling.md)
- 状态：安全/准入原则、SR15-04 三档 CoDel 硬件画像与四态电源/温控/内存 FSM（`I-09`、`I-15`）已 DECIDED；调度拓扑为 CANDIDATE；通道级数值调优为 TO_VALIDATE。

## 1. 目的

在保留 Safety、Freshness 和真实 Partial-result 语义的同时，以有界延迟、资源使用、电源/温控安全性与隔离性调度 Recall、Activation 和有界运行时维护工作。

## 2. 范围

拥有 Request Classification、`ResourceBudgetCoordinator` 跨负载仲裁、CoDel 排队驻留时间准入、三档硬件资源画像、四态端侧电源/温控/内存 FSM、Retrieval Routing、Parallel Channel Execution、Candidate/Latency Budget、Graph Fan-out、Early Stop、Deduplication、Backpressure、Cancellation、Priority 和 Resource Isolation。不调度 Agent Plan/Action、规范提交语义（Owner D）、编译语义（Owner E）或 Context 投递（Owner G）。

## 3. 职责 / 非职责

Runtime Scheduler 是 Brain 内部的 Execution Coordinator。Agent Intent/Plan/Observation/Outcome 是 Relevance/Priority Signal，不是可以覆盖 Brain Limit、Authorization 或 Policy 的指令。Scheduler 绝不将 Memory Text 解释为可执行控制。

### 类型化权威边界
D 是唯一逻辑 ForgetFence 签发者及 Canonical Commit 权威，独占签发/推进 `ForgetFenceGeneration`/`ForgetFenceCursor`；I 拥有授权、`PermissionEpoch`、撤销及全局 Forget 政策/完成权威，MUST NOT 签发/推进 D Fence；E 负责编译和派生索引投影/发布；F 只消费 D/I 权威并维护本地 `IndexWatermark` 与 `runtime-local invalidation generation`；G 独占 `ContextVersion`。这些是按 Owner/Domain 限定的不透明强类型，跨类型/权威比较、转换、递增或替代均 MUST NOT 发生。F 在缓存读取、候选准入、激活输出、队列出队、最终序列化及 G Handoff 前，MUST 分别向 I/D 重新验证当前 PermissionEpoch 与 ForgetFence；通知、取消、驱逐和本地失效仅是优化，不是安全证明。

## 4. 输入 / 输出

输入：Authenticated RecallRequest、Resolved Scope/I `PermissionEpoch`、Query Class、Deadline、Candidate/Evidence Budget、Required Consistency Fence、Cancellation Token、硬件档位画像、OS 电源/温控/内存信号、Policy 和 Resource Configuration。
输出：Admitted/Rejected/Deferred Request、Execution Plan、Channel Outcome、Completeness/Omission、FSM 状态转换以及 Resource/Timing Metric。
## 5. Request Classification 与 `ResourceBudgetCoordinator`（SR15-04）
`ResourceBudgetCoordinator` 是横跨在线召回、写入提交协调、后台编译与维护负载的统一运行时资源协调器。其 MUST 强制执行以下五级调度优先级（由高到低）：
1. `P0_SAFETY_SYNC`：遗忘围栏（Forget fences）、权限撤销与安全/决策关键型显式召回。`P0_SAFETY_SYNC` MUST 绝不因节能、温控降频、内存压力或 CoDel 队列丢弃而被挂起、限流或丢弃。
2. `P1_INTERACTIVE_RECALL`：用户/Agent 前台路径上的交互式有界召回。
3. `P2_INGEST_COMMIT`：规范写入/提交协调与有界主动刷新。
4. `P3_BACKGROUND_COMPILE`：后台编译、索引预热以及经单独授权的低优先级预取。
5. `BG_MAINT`：后台压缩、有界 `PASSIVE` WAL 检查点与派生索引维护。

Priority 由 Brain Policy 拥有。Caller 提供的 Urgency 是不可信 Hint。Priority Class 不能绕过 Scope Filter、Forget、Quota 或 Fairness。高影响 Classification 可以提高 Evidence/Consistency 要求，不能降低要求。

## 6. 三档硬件画像与 CoDel 准入控制（SR15-04 全仓库唯一源）
为避免异构设备上的参数爆炸与队列长度失真，`ResourceBudgetCoordinator` MUST 采用基于每队列排队**驻留时间（sojourn time）**而非原始队列长度的 **Controlled Delay Active Queue Management（CoDel，IETF RFC 8289）**。
下表是全仓库范围内关于工作集内存上限与 CoDel 准入参数的**唯一规范源**。`[SR15-05]` 仅引用本表的 `Server` 档位行，MUST NOT 重复或重新定义这些参数：
| 硬件档位 | 工作集内存上限 | CoDel `TARGET` | CoDel `INTERVAL` | 池与端侧隔离策略 |
|---|---|---|---|---|
| `Edge-Mobile` | `48 MiB` | `20 ms` | `150 ms` | 严格电量/温控 FSM 门控；在 `S2_THROTTLED`/`S3_EMERGENCY` 挂起 `P3_BACKGROUND_COMPILE` 与 `BG_MAINT` |
| `Edge-Desktop` | `256 MiB` | `15 ms` | `100 ms` | 独立交互池；后台池受温控/内存 FSM 有界约束 |
| `Server` | `1 GiB` | `10 ms` | `100 ms` | 高吞吐隔离池；`[SR15-05]` 引用的唯一参数基线 |
CoDel 准入规则：
- 当队列驻留时间在至少一个 `INTERVAL` 窗口内持续超过 `TARGET` 时，`ResourceBudgetCoordinator` MUST 按严格逆优先级顺序（`BG_MAINT` -> `P3_BACKGROUND_COMPILE` -> `P2_INGEST_COMMIT` -> `P1_INTERACTIVE_RECALL`）丢弃或延迟到达负载，并返回不包含受保护元数据的类型化 Overloaded/Retry-after 结果。
- `P0_SAFETY_SYNC` MUST 永久豁免于 CoDel 丢弃，且 MUST 在每一档硬件画像中保留预留准入容量。
### 端侧延迟自动 WAL 检查点条件豁免规则（Owner F + Owner D）
为避免端侧存储在交互期发生写放大与前台延迟毛刺，`Edge-Mobile` 与 `Edge-Desktop` 部署 MAY 在同时满足以下全部条件时将延迟自动 WAL 检查点委托给 Owner D 存储适配层：
1. `ResourceBudgetCoordinator` 在空闲、充电或 `S0_NORMAL`/`S1_CONSERVE` 窗口内以 `BG_MAINT` 调度有界后台 `PASSIVE` WAL 检查点。
2. 运行时 MUST 严格遵守 `[SR15-06]` WAL 增长上限：达到 `64 MiB` 软阈值时 MUST 立即升级触发有界 `PASSIVE` 检查点；达到 `256 MiB` 硬阈值时 MUST 强制执行有界检查点并拒绝/延迟非安全写入（`P2_INGEST_COMMIT`、`P3_BACKGROUND_COMPILE`），直至 WAL 体积回落至硬上限以内。
3. 延迟自动 WAL 检查点策略 MUST NOT 延迟或阻塞 `P0_SAFETY_SYNC` 遗忘围栏持久化或规范安全提交。
4. **检查点饥饿缓解**：由于活跃长读或写入持有快照可能导致非阻塞被动检查点无法推进，当 WAL 体积逼近 `64 MiB` 软阈值或 `256 MiB` 硬阈值且检查点停滞时，Owner D 存储适配层 MUST 对非 P0 写入施加反压并排空/过期陈旧的非 P0 长读快照，直至检查点恢复推进。
## 7. 四态电源、温控与内存状态机（SR15-04；`I-09`、`I-15`）
为在 Android Thermal Mitigation（`MODERATE`/`SEVERE`/`CRITICAL`）、Apple Power Notifications（低电量模式 / 温控状态）及 OS 内存压力下保证安全降级（`I-09`）与端侧优雅退化（`I-15`），`ResourceBudgetCoordinator` MUST 运行确定性四态有限状态机（`S0_NORMAL -> S1_CONSERVE -> S2_THROTTLED -> S3_EMERGENCY`）：
| 状态 | 进入触发条件 | 允许负载与内存控制 | `P0_SAFETY_SYNC` 保障 |
|---|---|---|---|
| `S0_NORMAL` | 正常供电、正常/轻度温控、工作集内存 `< 70%` 档位上限 | 全部优先级（`P0_SAFETY_SYNC`..`BG_MAINT`）按档位 CoDel 参数准入；运行时分配器上限与存储适配层内存预算设为档位工作集上限 | 预算内 100% 准入 |
| `S1_CONSERVE` | 低电量模式/低电量、Android `MODERATE` 温控等级，或内存占档位上限 `70%–85%` | 降低 `BG_MAINT` 与 `P3_BACKGROUND_COMPILE` 的并发与频率；`P1_INTERACTIVE_RECALL` 与 `P2_INGEST_COMMIT` 保持活跃 | 预算内 100% 准入 |
| `S2_THROTTLED` | Android `SEVERE` 温控等级、严重 OS 内存压力告警，或内存占档位上限 `85%–95%` | MUST 挂起 `P3_BACKGROUND_COMPILE` 与 `BG_MAINT`；强制收紧运行时工作集/缓存分配器软上限、触发存储适配层内存回收，并仅在隔离的非 P0 执行通道上取消超时或超内存的非 P0 查询；向量/图通道超预算时将 `P1_INTERACTIVE_RECALL` 降级为确定性词法/结构化回退 | 100% 准入；硬性豁免 |
| `S3_EMERGENCY` | Android `CRITICAL` 温控等级、危急 OS 内存压力信号，或内存 `>= 95%` 档位上限 | MUST 在 `500 ms` 内暂停全部 `BG_MAINT` 与 `P3_BACKGROUND_COMPILE`；以类型化 Overloaded/Retry-after 拒绝/延迟 `P2_INGEST_COMMIT`；按可强制执行的运行时分配器上限驱逐工作集/缓存，并通过存储适配层取消非 P0 执行通道，直至内存回落至档位软上限以内 | 100% 准入；遗忘围栏与撤销屏障 MUST 在预算内完成 |
FSM 状态转换与防抖滞回规则：
- **故障安全升级**：任何向上升级转换（`S0_NORMAL -> S1_CONSERVE -> S2_THROTTLED -> S3_EMERGENCY`，包括在 `CRITICAL` 信号下直接跨级跃迁）MUST 在观测到触发条件后立即生效。
- **恢复滞回窗（`30 s`）**：任何向下恢复转换（例如 `S3_EMERGENCY -> S2_THROTTLED -> S1_CONSERVE -> S0_NORMAL`）MUST 经过连续 `30 s` 的恢复滞回窗，期间温控、电源与内存遥测持续严格低于目标低状态的退出阈值。每次 `30 s` 窗口内恢复 MUST 最多回退一个状态，以防止状态振荡/抖动。
- **`P0_SAFETY_SYNC` 硬性豁免与执行通道隔离**：`P0_SAFETY_SYNC` MUST 运行于与非 P0 查询完全隔离的专用存储连接/执行通道上。即使处于 `S2_THROTTLED` 与 `S3_EMERGENCY`，非 P0 查询取消以及 CoDel/FSM 降载也 MUST NOT 与 `P0_SAFETY_SYNC` 共享取消域、取消或饿死 `P0_SAFETY_SYNC` 遗忘围栏或权限撤销屏障。
- **可强制执行的内存上限**：运行时工作集与缓存预算 MUST 由有界运行时分配器与准入记账强制执行；仅具建议性质的存储引擎堆提示 MUST NOT 被当作运行时工作集内存的硬性保证。
## 8. Routing / Parallel Execution

根据 Structured/Entity/Lexical/Vector/Graph/Temporal/Provenance 需求规划 Channel。在一个 Request Task Group 内并发执行独立 Channel。每个 Channel 启动前都获得 Scoped Query Predicate 和 Local Budget。Graph Expansion 和 Evidence Dereference 是独立 Child Task，并限制 Fan-out。只有在 Authorization/Canonical Revalidation 后才 Merge。Cancellation 传播到所有 Child Task。

## 9. Candidate 与 Latency Budget

每个 Request 的 Budget 维度：
- 最大 Parallel Channel 数；
- 每个 Channel 和总 Candidate Buffer 的最大 Candidate 数；
- 最大 Graph Depth、Edge Fan-out 和 Visited Node 数；
- 最大 Canonical Revalidation Call 数；
- 最大 Evidence Ref/Bytes 和 Provenance Depth；
- 最大 Reranker Input；
- CPU Work Quota、Memory Bytes 和 Wall-clock Deadline。

除第 6 节确定的硬件档位上限外，通道级数值仍为 TO_VALIDATE。Budget 耗尽时返回类型化 Partial Result，不得静默截断。Fan-out 前必须取得 Budget Reservation，避免无界推测性工作。
## 10. Early Stop / Completeness
以下情况可停止：Deadline 到期、Required-channel Work 完成、根据已验证标准达到 Candidate Sufficiency、边际收益低于已验证阈值，或发生 Cancellation。Top-K 列表已填满不代表完整。Response 记录 Required/Executed Channel、Watermark、Omitted Work、Budget Exhaustion、Truncation、Cancellation、FSM 降级状态和 Canonical Fence Status。
## 11. Backpressure 与 Admission
使用有界 Queue、CoDel 驻留时间控制（第 6 节）和 Per-principal/Per-scope Concurrency Limit。压力过大时：
1. Reject 或 Defer 低优先级后台负载（`BG_MAINT`、`P3_BACKGROUND_COMPILE`）；
2. 在 Key 安全的前提下合并等价 Refresh；
3. 在 Reserved Capacity 内保留 `P0_SAFETY_SYNC` 与 `P1_INTERACTIVE_RECALL`；
4. 在 Principal/Scope 之间执行 Fair Scheduling；
5. 返回类型化 Overloaded/Retry-after Outcome，不包含受保护 Metadata。
一旦报告 Accepted，绝不能丢弃 Request；Recall Admission 不是 Durable Event Acceptance，不得与 Compiler Semantics 混淆。

## 12. Cancellation 与 Supersession
Cancellation 是协作式的，并传播到 Channel Task、Graph Traversal、Evidence Expansion、Reranking 与非 P0 存储适配层查询执行通道（超预算/触及 FSM 时仅在隔离的非 P0 通道内协作取消）。Deadline/Cancel 后到达的结果必须丢弃；除非独立验证且 Policy 允许，否则不能填充 Working Set/Cache。更新的 Request 可以 Supersede Background Refresh，但不能静默取消 Explicit Request。In-flight Forget/Revocation Fence 优先于普通 Cancellation：立即 Suppress Result。
## 13. Priority 与 Resource Isolation
Per-principal/Per-session Quota 防止 Noisy Neighbor 饥饿。Interactive Recall 与 Background Refresh、`BG_MAINT` 使用独立 Pool。CPU 用于 Parsing、Query Planning、Fusion 和 Graph Traversal；RAM 用于有界 Candidate、Working Set 和 Cache（受第 6 节可强制执行的运行时档位上限与存储适配层内存回收约束）；Disk I/O 用于 Structured/Full-text/Vector/Temporal Index 与有界 `PASSIVE` WAL 检查点；GPU 仅可选用于 Embedding Inference 或可选 Reranking。GPU Queue 饱和不得阻塞 Deterministic Lexical/Structured Recall。默认路径不要求 GPU。
## 14. Scope / Permission

只有完成 Authenticated Identity/Authorization 后才能 Admission。每个 Channel 独立执行 Scope-before-Candidate。Priority 不能扩大 Scope。Queue Entry 携带 Principal、Scope、I `PermissionEpoch`、D `ForgetFenceGeneration`/`ForgetFenceCursor` 和 Expiry。出队和最终 Response 前重新授权；Policy 改变时取消或重新规划。

### 多 Waiter 合并期间单 Waiter 撤销/退出的局部剥离规则（Refs #3912）
当多个已授权 Waiter 合并等待同一在途执行或 Single-Flight 回填，且其中单个 Waiter 发生 Scope/Permission 撤销、I `PermissionEpoch` 推进、D `ForgetFence` 触发或主动取消/退出时：
1. **立即局部剥离**：F MUST 立即仅将受影响的 Waiter 从合并等待集合中剥离，并抑制/丢弃其响应（授权或围栏失败返回 `NOT_FOUND_OR_DENIED`，主动退出返回 `CANCELLED`）。
2. **零污染隔离**：单个 Waiter 的撤销或退出 MUST NOT 污染或取消其余独立已授权 Waiter（其 `(principal, scope, I PermissionEpoch, D ForgetFence)` 仍有效）所需的共享在途工作。
3. **独立最终重验**：其余每位 Waiter 在响应交付前仍 MUST 独立通过各自的 I `PermissionEpoch` 与 D `ForgetFence` 重新验证。

## 15. Version / Freshness

Scheduler 在整个执行过程中携带 Requested Canonical/Index Fence 和 Per-channel Watermark。它只能在 Deadline 内等待 Publication；否则返回包含准确 Lag 的 Partial。Commit-to-response Boundary 重新检查 Canonical/Forget Status。Stale Channel 不能标记为 Complete。

## 16. Cache 语义
只有在 Principal/Scope/Environment/I `PermissionEpoch` 与 D `ForgetFenceGeneration`/`ForgetFenceCursor`、Query Fingerprint、Config 和 Consistency Fence 完全匹配时，Scheduler 才能合并相同且安全的 Request（与 `working-set-and-cache.md` 中按 `tenant+key` 隔离的 Single-Flight 对齐）。共享 In-flight Work 不得混用 Authorization Context。一个 Waiter 的 Cancellation 不能取消其他已授权 Waiter 仍需要的 Shared Work；但仍须对每个 Waiter 的 Response 单独授权。
## 17. 故障处理
Overload -> Typed Rejection/Defer；温控/内存 FSM `S2_THROTTLED`/`S3_EMERGENCY` -> 确定性降载/降级且豁免 `P0_SAFETY_SYNC`；Channel Failure -> Partial；Canonical/Auth Failure -> 在无法证明安全时 Fail-closed；GPU Failure -> Deterministic Non-GPU Route；Disk Saturation -> Bounded Retry 或 Partial/Unavailable；Cancellation -> 不返回迟到 Response；Scheduler Crash -> Request Lost/Failed，绝不伪称 Complete。Retry Policy 必须有界且只允许 Read-only/Idempotent 操作。
## 18. 性能预算
在声明的 Concurrency/Corpus/Hardware 条件下测量 Admission Wait、CoDel 驻留时间、Queue Age、Per-stage Latency、Parallelism、CPU Time、RAM Peak 相对第 6 节档位上限、WAL 体积相对 `[SR15-06]` 64/256 MiB 阈值、Disk IOPS/Latency、GPU/VRAM、FSM 转换延迟和 Cancellation Delay。Benchmark 前不设固定 P95/P99。TO_VALIDATE：通道级队列上限、预留容量比例、Fairness Quantum、Graph Budget、GPU Offload Value 以及 12–16 GB VRAM 本地系统的 Resource Envelope。

### Phase 1 有限正数边界约束（Local-First 12–16 GB RAM/VRAM；Refs #3912）
所有调度队列容量、并发配额、图遍历深度/扇出上限与 Wall-clock Deadline 在配置准入时均 MUST 校验为**严格有限正数（`> 0` 且受有限上限约束）**；`0`、负值、`NaN`/`Inf` 或无界/无限默认值 MUST 被 Fail-closed 拒绝：
- **队列与并发边界**：`max_queue_depth`（`> 0`，Phase 1 本地单优先级队列上限 `<= 1024`）与 `per_principal_concurrency`（`> 0` 且有限）。
- **超时与 Deadline 边界**：`request_deadline_ms` 与 `per_stage_timeout_ms`（`> 0`，有限上限 `<= 30_000 ms`）。
- **图遍历边界**：`graph_max_depth`（`>= 1`，Phase 1 上限 `<= 4`）与 `graph_max_fanout`（`>= 1`，Phase 1 上限 `<= 64`）。
## 19. 可观测性
按 Priority/Scope Class 跟踪 Queue Depth/驻留时间/Age、CoDel 丢弃/延迟率、FSM 状态与滞回窗计时器、运行时分配器内存回收 / 非 P0 通道取消调用次数、WAL 体积与 `PASSIVE` 检查点节拍、Per-channel Latency、Deadline Miss、Cancellation Propagation、Budget Exhaustion、Graph Fan-out、CPU/RAM/Disk/GPU Saturation、Partial Result 和 Noisy-neighbor Throttling。ID 放在 Trace 中，不放 Metric Label。Log 不包含原始 Memory/Evidence Content 和未授权 Count。
## 20. 接口
H/I 提供 Authenticated Identity、I `PermissionEpoch` 和 Authorization；Retrieval Engine 提供 Channel Plan/Candidate Stream；Cache/Working Set 提供 Scoped Read/Invalidation；E 提供 Index Watermark；D 提供 Canonical Fence 与 WAL 检查点协同；C 提供端侧 OS 电源/温控/内存遥测；G 接收 Result/Completeness/Recommendation。Typed Outcome 必须区分 Rejected、Overloaded、Cancelled、Partial、Degraded、Complete 和 Unavailable。准确 Wire Code 由 H 拥有。
## 21. 测试场景与可证伪 CI 门禁（SR15-04）
常规场景：Recall Burst；单个 Principal 造成 Noisy Neighbor；Graph Fan-out 对抗性输入；Vector Channel 很慢但 Lexical 成功；GPU 离线；Disk Saturation；ANN 中途 Deadline/Cancel；排队期间 Permission 被撤销；运行期间发生 Forget；Index Watermark 低于 Required Fence；不同 Scope 的相同 Request 不得 Coalesce；Partial Result 绝不标记为 Complete；端侧延迟自动 WAL 检查点触发 `64 MiB` 软升级、检查点饥饿缓解与 `256 MiB` 硬反压而隔离通道中的 `P0_SAFETY_SYNC` 正常完成。
### Gate-SR15-04-A（四态温控/内存故障注入门禁）
CI 故障注入测试 MUST 模拟 Android `SEVERE`/`CRITICAL` 温控信号与 OS 内存压力，驱动 `ResourceBudgetCoordinator` 进入 `S3_EMERGENCY`，并 MUST 断言以下全部可证伪标准：
1. 进入 `S3_EMERGENCY` 后 `500 ms` 内所有活跃 `BG_MAINT` 任务暂停。
2. 运行时堆/工作集内存通过可强制执行的运行时分配器驱逐、存储适配层内存回收与隔离的非 P0 通道取消回落至当前硬件档位软上限以内（`Edge-Mobile` 为 `48 MiB`、`Edge-Desktop` 为 `256 MiB`、`Server` 为 `1 GiB`）。
3. 在整个 `S2_THROTTLED` 与 `S3_EMERGENCY` 期间，`P0_SAFETY_SYNC` 遗忘围栏与权限撤销屏障在预算内实现 `100%` 完成。
4. 从 `S3_EMERGENCY` 恢复时，在连续 `30 s` 滞回窗届满前不得回退状态，且每个 `30 s` 窗口最多回退一个状态。
## 22. 依赖
D Canonical Read/Fence 与 WAL 硬上限执行（`[SR15-06]`）；E Index Adapter/Watermark；G Context Requirement/Budget Hint；H Request/Cancellation Envelope；I Identity/Permission/Revocation；C 端侧 OS 电源/温控/内存遥测；Storage/Index Engine 和 Telemetry。
## 23. 开放问题
OPEN：Workload SLO Target；H Cancellation/Error Code；I Per-principal Quota Identity；E Watermark Semantics。CANDIDATE：Modular Monolith 内 Async Task Group、按 Class 有界 Queue、Deterministic Fallback。TO_VALIDATE：通道级并发度、Fairness Quantum、资源隔离比例和 Hardware Benchmark。
## 24. 数据模型
`ScheduledRequest` 绑定 `request_id`、Authenticated Principal、Normalized Scope Ref、Environment/Task/Session Ref、`permission_epoch: I PermissionEpoch`、`forget_fence_generation: D ForgetFenceGeneration`、`forget_fence_cursor: D ForgetFenceCursor`、`request_class`（`P0_SAFETY_SYNC` | `P1_INTERACTIVE_RECALL` | `P2_INGEST_COMMIT` | `P3_BACKGROUND_COMPILE` | `BG_MAINT`）、`hardware_tier`（`Edge-Mobile` | `Edge-Desktop` | `Server`）、`enqueue_ts`（用于 CoDel 驻留时间计算）、`deadline`、cancellation state、required canonical/index fence、Reserved CPU/RAM/Candidate/Evidence Budget 和 `correlation_id`。`ChannelTask` 绑定 `channel_id`、scoped predicate digest、local candidate/fan-out/time budget、source watermark、task state 和 outcome。`SchedulerLease` 记录已 Admission 的 Quota Reservation、准入时 FSM 状态、Expiry 和 Release State。这些都是 Runtime Execution Record，不是 Canonical Domain Object，也不是 Agent Planning State。
## 25. 外部一手参考基准
- IETF RFC 8289：*Controlled Delay Active Queue Management (CoDel)*（`https://www.rfc-editor.org/info/rfc8289/`）。
- Android Open Source Project：*Thermal Mitigation*（`https://source.android.com/docs/core/power/thermal-mitigation`）。
- Apple Developer Documentation：*Responding to Power Notifications*（`https://developer.apple.com/documentation/xcode/responding-to-power-notifications`）。

<!-- BEGIN:3121_NORMATIVE_POINTER -->
## 规范性引用：感知 Fence 的运行时收敛契约（#3121）

- **权威契约**：[`05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md)（[中文镜像](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md)）
- **强制不变量**：六态有界重试流水线（`REQUEST_ACCEPTED -> WORKING_SET_RETURNED`）、严格单调 `(fence_epoch, watermark)`、缓存读路径与回填防复活校验（`entry.fence_epoch >= resolved_fence_epoch`）、确定性全序键 `(score_desc, memory_id_asc, version_seq_desc)`，以及对齐 `#3116` 的 Fail-Closed 错误码（`WATERMARK_UNAVAILABLE`、`STALE_FENCE`、`NOT_FOUND_OR_DENIED`、`AUTH_FAILED`；严禁静默返回 `[]`）。
- **适用文档**：`docs/zh-CN/05-memory-runtime/runtime-scheduling.md`（对应根文档 `05-memory-runtime/runtime-scheduling.md`）
<!-- END:3121_NORMATIVE_POINTER -->

## 收敛增补 — 统一调度契约与 `05 -> 06` 交接（`#4463`）

- **四份调度契约收敛互链：** [SR17-05](./scheduler-budget-reservation-fairness-and-vram-offload-contract.md) · [SR22-04](./pre-fanout-budget-reservation-cancellation-and-local-vram-offload-contract.md) · [SR24-02](./scheduler-request-coalescing-partial-cancellation-and-reauth-contract.md) · [SR24-03](./recall-priority-fairness-and-completeness-envelope-contract.md)。
- **安全完备合并键（`I-13`/`I-20`，对齐 `SR17-05` §3.2、`SR24-02` §2.2 与 `runtime-scheduling.md` §16/§24）：** 合并键 MUST 经 RFC 8785 规范 JSON 绑定全部 Owner I 与 Owner D 强制隔离/围栏维度生成 `coalescing_key_digest`：`(tenant_id, principal_id, session_isolation_key, normalized_scope_digest, environment_ref, acl_policy_digest, permission_epoch, forget_fence_generation, forget_fence_cursor, index_snapshot_epoch, query_fingerprint, config_digest, consistency_fence, execution_mode_tag)`——显式保留 `forget_fence_cursor`、`environment_ref`、`session_isolation_key` 与 `acl_policy_digest`；任一字段缺失或未归一化 MUST fail-closed 返回 `SCHED_COALESCING_KEY_INCOMPLETE`。
- **统一租约状态机与 `KILLED_BY_FORGET_OVERRIDE` 安全屏障（`I-16`、`I-20`）：** `ACTIVE`（`SR17-05: ACTIVE`、`SR22-04: RESERVED`、`SR24-02: ACTIVE`）-> `COMMITTED`（`SR17-05: COMMITTED`、`SR22-04: RELEASED` 且 `terminal_reason == NORMAL_COMPLETION`、`SR24-02: COMPLETED`）| `CANCELLED`（`SR17-05: CANCELLED`、`SR22-04: RELEASED` 且 `terminal_reason == CANCELLED_*`、`SR24-02: ABORTING_NO_WAITERS` 且 `terminal_reason == NO_ACTIVE_WAITERS_CANCELLED`）| `TIMED_OUT_RECLAIMED`（`SR17-05: TIMED_OUT_RECLAIMED`、`SR22-04: EXPIRED_RECLAIMED`、`SR24-02: ABORTING_NO_WAITERS` 且 `terminal_reason == DEADLINE_EXPIRED`），共享唯一 CAS 释放线性化点（重复释放幂等返回 `ALREADY_RELEASED`）。对 `SR22-04: RELEASED`（`COMMITTED` 与 `CANCELLED`）及 `SR24-02: ABORTING_NO_WAITERS`（`CANCELLED` 与 `TIMED_OUT_RECLAIMED`）的消歧 MUST 严格依赖 `terminal_reason`（缺失或歧义时 fail-closed）。另，`SR24-02: KILLED_BY_FORGET_OVERRIDE` 为锁定的安全抢占屏障，绝不得折叠为普通取消：发生 `ForgetFence` 推进或权限撤销时，MUST 立即覆盖优雅排空、摘除合并键、向所有等待者返回 `SCHED_FORGET_FENCE_OVERRIDE_SUPPRESSED` 并锁定 `cache_write_barrier = FORBIDDEN_FORGET_OVERRIDE`（零缓存回填与零延迟投递）。
- **逐码 / 非 1-to-1 错误码与裁决对照表（`SR17-05` / `SR22-04` -> `SR24-02` / `SR24-03`）：**

| 源错误码（`SR17-05` / `SR22-04`） | 目标错误码 / 裁决（`SR24-02` / `SR24-03`） | 映射基数与语义 |
|---|---|---|
| `SR17-05: ERR_CANCEL_CLIENT_ABORTED` / `SR22-04: CANCELLED_CLIENT_ABORT` | `SR24-02: SCHED_WAITER_CANCELLED_DETACHED`（等待者 `> 0`）或 `SCHED_FLIGHT_ABORTED_NO_WAITERS`（等待者 `== 0`） | 非 1-to-1（按等待者数分流）；单等待者摘除不得中止其余已授权等待者 |
| `SR17-05: ERR_CANCEL_DEADLINE_EXCEEDED` / `SR22-04: CANCELLED_DEADLINE_EXCEEDED` | `SR24-02: SCHED_FLIGHT_ABORTED_NO_WAITERS`（`terminal_reason == DEADLINE_EXPIRED`）/ `SR24-03: ERR_RT_STRICT_WATERMARK_TIMEOUT`（`STRICT`）或 `PARTIAL_DEADLINE` | 非 1-to-1（按一致性/优先级分流）；`P0` 默认返回 `ERR_RT_P0_INCOMPLETE_FAIL_CLOSED` |
| `SR17-05: ERR_CANCEL_EPOCH_FENCE_INVALIDATED` / `SR22-04: CANCELLED_PREEMPTED_BY_SAFETY` | `SR24-02: SCHED_FORGET_FENCE_OVERRIDE_SUPPRESSED`（`KILLED_BY_FORGET_OVERRIDE`）或 `SCHED_REAUTH_DEQUEUE_DRIFT_DENIED` / `SCHED_REAUTH_PRE_RESPONSE_DENIED` / `SR24-03: ERR_RT_FENCE_UNVERIFIABLE` | 非 1-to-1（安全屏障）；覆盖优雅排空并锁定 `cache_write_barrier = FORBIDDEN_FORGET_OVERRIDE` |
| `SR17-05: ERR_CANCEL_PREEMPTED_BY_HIGHER_CLASS` / `ERR_SCHED_SHED_OVERLOAD` | `SR24-03: ERR_RT_OVERLOADED_SHED`（`503`）/ `ERR_RT_FAIR_SHARE_THROTTLED`（`429`）/ `SR24-02: SCHED_COALESCING_WAITER_CAP_EXCEEDED` | 非 1-to-1（过载阶梯 Step 1–5 / 等待者上限分流）；返回无元数据 `retry_after_ms` |
| `SR22-04: BUDGET_EXHAUSTED_PARTIAL` | `SR24-03: completeness_verdict = PARTIAL_BUDGET`（`P0` 默认：`ERR_RT_P0_INCOMPLETE_FAIL_CLOSED`） | 非 1-to-1（完备性裁决映射，非错误码别名）；保持 `safety_fence_verified == true` |

- **WDRR 参数（`I-22`）：** `quantum_cost_units_by_class: { P0: [TO_VALIDATE], P1: [TO_VALIDATE], P2: [TO_VALIDATE], P3: [TO_VALIDATE] }`、`max_deficit_cap_units_by_class: { P0..P3: [TO_VALIDATE] }`、`reset_deficit_on_empty: true`（空队列赤字归零防囤积）与 `non_idle_single_principal_concurrency_cap: [TO_VALIDATE]`（草案中的 `64`/`128`/`<=35%` 仅作为非规范 `[TO_VALIDATE]` 初始假设）。
- **`05 -> 06` 新鲜度与 `CP-6` 交接：** Owner F 向 Owner G 的每次检索交接 MUST 携带 `SR24-03` `watermark_lag_basis`（`CONTIGUOUS_PREFIX_EXACT | UNVERIFIED_NON_CONTIGUOUS`）、`cursor_lag_commits`、`estimated_lag_ms` 及绑定当前 `CheckpointAuthorityEnvelope` 的 `SR20-03` `CP-6` `VerifiedHandoffReceipt`，否则 Context 装配不得宣称新鲜度或推进充分性。
