---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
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
      last_verification_note: "Issue #3439（PR #3593）中文镜像；已锁定 Root blob 64036f2c193706e71789d22f017c7a6d9d54b5e5。"
    usage_status: Active
    modification_status: Pending-Reapproval
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archived_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "01-system-architecture/dual-plane-backpressure-and-latency-isolation-contract.md"
    en: "docs/en/01-system-architecture/dual-plane-backpressure-and-latency-isolation-contract.md"
    zh-CN: null
---

- 源规范：[01-system-architecture/dual-plane-backpressure-and-latency-isolation-contract.md](../../../01-system-architecture/dual-plane-backpressure-and-latency-isolation-contract.md)
- 源版本：381547186c9c6aca863e807f53b754336b88c7bb

# 双平面拓扑隔离、背压信号与读 P99 放大隔离契约（SR18-01）

## 1. 范围、责任方、不变量与跨层对齐
- **范围**：闭环 `#3439`（`SR18-01`）在 `01-system-architecture/data-flows.md` 中的工程契约缺口，定义读写双平面分级拓扑隔离、写入积压硬上限与规范 `BackpressureSignal` 及读平面自适应并发控制；与 `#3377`、`#3414`、`#3419` 零重叠。
- **责任方**：主责 `Owner A`（System Architecture / Release Governance）；联审 `Owner F`（Memory Runtime）、`Owner G`（Storage / Context）、`Owner D`（Memory Brain / ForgetFence）。
- **不变量**：强制满足 `I-01`、`I-13`（背压与降级期间 Scope 隔离零妥协）、`I-16`（幂等重试与退避安全）、`I-20`（ForgetFence MUST NOT 在背压下跳过或延迟）、`I-22` 及 `I-23`/`I-24`。
- **基线测量口径**：经专用预热期（`>= 60 s`）进入稳态后，`B_read_p99` 与 `B_read_p95` MUST 在随后的 `5 min` 稳态采样窗口内，于 `0` 并发后台写入洪峰及固定代表性交互式读查询组合下（`>= 1_000` 样本）测量；`read_p99_amplification = P99_under_load / B_read_p99`。
- **跨层口径对齐与阶段二延后**：
  - **与 `SR18-04` 读快照时长分层对齐**：`max_read_snapshot_ms <= 2 * B_read_p99`（参考基线 `<= 300 ms`）仅适用于**交互式读平面**；非交互式/批量读快照由 `SR18-04` 的 `max_read_snapshot_age_ms = 30_000 ms` 统一防日志截断饥饿硬驱逐兜底。
  - **与 `SR18-06` 读 P99 放大预算分层对齐**：`read_p99_amplification <= 1.50x`（`1.35x` 告警）针对外部 `10x` 批量写入洪峰；后台索引 Vacuum 须遵守 `SR18-06` 更严格预算（`CPU <= 20%`、读 P99 增幅 `<= 1.15x`）。
  - 向 `01-system-architecture/data-flows.md` 增补单向回链延后至重叠 Open PR 合入后的阶段二执行。

## 2. 三级隔离拓扑演进模型（`IsolationTopologyTier`）
- `TIER_0_LOGICAL_QUEUE`：默认轻量模式，读写共享进程与连接池，通过逻辑优先级队列分离。
- `TIER_1_POOL_AND_IO_ISOLATION`：当 `read_p99_amplification > 1.35x` 或 `wal_checkpoint_lag > 256 MiB` 持续 `60 s` 时触发，强制拆分独立读写连接池并对低优先级后台写 IO 限速。
- `TIER_2_PHYSICAL_PROCESS_SPLIT`：当 `read_p99_amplification > 1.50x` 且伴随 CPU `runq` 延迟 `> 10 ms` 或写停顿率 `> 2%` 时触发，要求读写物理进程/容器级隔离。

## 3. 准入裁决、背压信号与写积压硬上限
- **`AdmissionDecision` 与 `BackpressureSignal` 必填字段**：`decision`（`ACCEPT | DEGRADE_L1 | DEGRADE_L2 | SHED`）、`retry_after_ms`、`queue_depth_ratio`、`sojourn_time_p95_ms`、`shed_reason`（`NONE | WRITE_BACKLOG_HARD_CAP | READ_CONCURRENCY_LIMIT | CODEL_SOJOURN_EXCEEDED | WAL_CHECKPOINT_LAG | READ_P99_AMPLIFICATION`）及 `active_isolation_tier`。
  - **裁决与原因/退避耦合规则**：`ACCEPT` MUST 置 `shed_reason = NONE` 且 `retry_after_ms = 0`；`DEGRADE_L1` 与 `DEGRADE_L2` MUST 置非 `NONE` 的 `shed_reason` 且 `retry_after_ms >= 0`（`0` 表示立即降级执行，`> 0` 表示建议限速重试）；`SHED` MUST 置非 `NONE` 的 `shed_reason` 且 `retry_after_ms > 0`。
- **写平面积压硬上限与容量归一化**：
  - 持久化写积压上限：`persistent_backlog_cap_bytes = min(0.25 * free_disk_bytes, 512 MiB)`（参考上限 `512 MiB`）；内存写缓冲上限：`mem_buffer_cap_bytes = 64 MiB`。
  - 归一化水位：若 `persistent_backlog_cap_bytes == 0`（即 `free_disk_bytes == 0`），`queue_depth_ratio` MUST 不执行除法并 fail-closed 置为 `1.00`；否则 `queue_depth_ratio = clamp(max(mem_write_buffer_bytes / mem_buffer_cap_bytes, persistent_write_backlog_bytes / persistent_backlog_cap_bytes), 0.0, 1.0)`。
- **读平面并发硬上限（`hard_limit`）**：
  - 单读工作实例 `hard_limit = clamp(active_gradient2_limit, min_concurrency_limit, max_concurrency_limit)`（参考默认值：`min_concurrency_limit = 4`，`max_concurrency_limit = 256`），其中 `active_gradient2_limit` 由第 4 节 `Gradient2` 控制器实时计算。
- **豁免关键写入通道（`I-20` Forget 与安全元数据通道）**：
  - **操作分类（Operation Taxonomy）**：`security metadata lanes` 严格限定为 `I-13` Scope/ACL 策略与权限吊销更新、密码学密钥轮换/封存记录、`I-20` ForgetFence 状态/墓碑元数据以及防篡改安全审计日志追加。
  - **权威鉴权分类与防冒充**：通道归属 MUST 仅由服务端可信策略执行点（PEP）/ 权威安全层在完成主体鉴权与授权后打标；严禁信任调用方自声明的请求头、标签或优先级标志，未授权自声明请求一律按普通写入执行标准限流拒收。
  - **独立预留有界准入池**：`I-20` Forget 与经鉴权的 `security metadata lanes` MUST 共享独立预分配的有界持久化准入池（`critical_lane_reserved_bytes`，参考默认 `16 MiB`，独立于通用 `persistent_backlog_cap_bytes` 与 `mem_buffer_cap_bytes` 预算之外），确保 `queue_depth_ratio >= 1.00` 时普通写积压不会饿死豁免通道。
  - **预留耗尽/零磁盘 fail-closed 语义**：当 `critical_lane_reserved_bytes` 彻底耗尽或物理磁盘无法继续持久化写入（`free_disk_bytes == 0` 且无剩余预分配空间）时，运行时 MUST fail-closed：持续拒收全部非豁免写入（`SHED`、`WRITE_BACKLOG_HARD_CAP`），触发关键存储耗尽熔断器与告警，并向后续豁免写入返回明确错误（`HTTP 503 Service Unavailable` / gRPC `UNAVAILABLE`、`CRITICAL_LANE_CAPACITY_EXHAUSTED`），保持确定性安全状态，严禁静默丢弃或削弱 `I-13`/`I-20`。
- **确定性四态准入裁决矩阵与联合仲裁**（分两步裁决：第一步在全部命中触发条件中按 `SHED > DEGRADE_L2 > DEGRADE_L1 > ACCEPT` 取最高严重级 `decision`；第二步仅从产生该胜出 `decision` 的触发条件中按优先级选取 `shed_reason`；经 PEP 鉴权的 `I-20` Forget 与安全元数据通道 MUST 在独立 `critical_lane_reserved_bytes` 池内绕过通用写拒收，并在预留耗尽时 fail-closed）：
  - **写平面**：
    - `queue_depth_ratio >= 1.00`：除经 PEP 鉴权的 `I-20` Forget 与安全元数据通道外的全部写入返回 `SHED`（`WRITE_BACKLOG_HARD_CAP`，`retry_after_ms > 0`）；豁免通道通过 `critical_lane_reserved_bytes` 准入，预留配额或持久化存储耗尽时 fail-closed 返回 `HTTP 503` / `UNAVAILABLE`。
    - `0.90 <= queue_depth_ratio < 1.00`：非关键批写入返回 `SHED`（`WRITE_BACKLOG_HARD_CAP`，`retry_after_ms > 0`）；前台交互式写入返回 `DEGRADE_L1`（`WRITE_BACKLOG_HARD_CAP`，`retry_after_ms >= 0`）。
    - `0.70 <= queue_depth_ratio < 0.90`：返回 `DEGRADE_L1`（`WRITE_BACKLOG_HARD_CAP`，`retry_after_ms = 0`）并触发告警与后台任务降速。
    - `wal_checkpoint_lag > 256 MiB` 且 `queue_depth_ratio < 0.90`：返回 `DEGRADE_L1`（`WAL_CHECKPOINT_LAG`，`retry_after_ms >= 0`）。
    - `queue_depth_ratio < 0.70` 且 `wal_checkpoint_lag <= 256 MiB`：返回 `ACCEPT`（`NONE`，`retry_after_ms = 0`）。
  - **读平面**：
    - `sojourn_time_p95_ms > 2 * TARGET`：返回 `SHED`（`CODEL_SOJOURN_EXCEEDED`，`retry_after_ms > 0`）。
    - `read_concurrency > hard_limit`：返回 `SHED`（`READ_CONCURRENCY_LIMIT`，`retry_after_ms > 0`）；`read_concurrency == hard_limit` 在无其他触发条件时保持放行。
    - `TARGET < sojourn_time_p95_ms <= 2 * TARGET`：返回 `DEGRADE_L2`（`CODEL_SOJOURN_EXCEEDED`，`retry_after_ms >= 0`）。
    - `read_p99_amplification > 1.50x`：返回 `DEGRADE_L2`（`READ_P99_AMPLIFICATION`，`retry_after_ms >= 0`）。
    - `1.35x < read_p99_amplification <= 1.50x`：返回 `DEGRADE_L1`（`READ_P99_AMPLIFICATION`，`retry_after_ms = 0`）。
    - `queue_depth_ratio >= 0.90`（含 `1.00`，共享池重度压力）：返回 `DEGRADE_L2`（`WRITE_BACKLOG_HARD_CAP`，`retry_after_ms >= 0`）；交互式读仅降级而不因写积压单独拒收。
    - `0.70 <= queue_depth_ratio < 0.90`（共享池压力）：返回 `DEGRADE_L1`（`WRITE_BACKLOG_HARD_CAP`，`retry_after_ms = 0`）。
    - 其余情形（`sojourn_time_p95_ms <= TARGET`、`read_concurrency <= hard_limit`、`read_p99_amplification <= 1.35x` 且 `queue_depth_ratio < 0.70`）：返回 `ACCEPT`（`NONE`，`retry_after_ms = 0`）。
  - **胜出 `decision` 级内原因仲裁优先级**：`WRITE_BACKLOG_HARD_CAP > WAL_CHECKPOINT_LAG > CODEL_SOJOURN_EXCEEDED > READ_CONCURRENCY_LIMIT > READ_P99_AMPLIFICATION > NONE`。
- **传输层与 API 错误码映射**：
  - `ACCEPT`：HTTP `200` / gRPC `OK`（正常执行）。
  - `DEGRADE_L1` / `DEGRADE_L2`：HTTP `200` / gRPC `OK`，附带 `X-AIMBA-Degrade-Level`（`L1` / `L2`）与 `BackpressureSignal` 元数据（当 `retry_after_ms > 0` 时调用方 MUST 遵守限速建议）。
  - `SHED`：HTTP `429 Too Many Requests` / gRPC `RESOURCE_EXHAUSTED`，HTTP `Retry-After = max(1, ceil(retry_after_ms / 1000))` 秒 并返回完整 `BackpressureSignal` 载荷（调用方 MUST 执行 `I-16` 幂等抖动退避）。
  - **豁免通道预留配额耗尽**：HTTP `503 Service Unavailable` / gRPC `UNAVAILABLE`，错误码 `CRITICAL_LANE_CAPACITY_EXHAUSTED` 并触发关键存储耗尽熔断告警（fail-closed，零静默丢弃）。

## 4. 读平面自适应并发控制与分级降级
- **自适应管控**：采用 `Gradient2` 并发限制器（`active_gradient2_limit` 受 `[min_concurrency_limit, max_concurrency_limit]` 约束）配合 CoDel 主动队列管理（`TARGET = min(5 ms, 0.10 * B_read_p95)`，`INTERVAL = 100 ms`），交互式读快照上限 `max_read_snapshot_ms <= 2 * B_read_p99`。
- **分级降级**：`DEGRADE_L1` 裁剪重排与多路召回深度；`DEGRADE_L2` 快速返回词法最小集；任何降级均不得（MUST NOT）削弱 `I-13` Scope 鉴权与 `I-20` ForgetFence 过滤。

## 5. 可证伪验收门禁（`GATE-SR-DF-01..06`）
| 门禁编号 | 验证场景 | 通过判据 |
| --- | --- | --- |
| `GATE-SR-DF-01` | 外部 `10x` 批量写入洪峰 | 交互式读 P99 放大倍率 `<= 1.50x`（相对 `5 min` 稳态 `B_read_p99`）；超过 `1.35x` MUST 产出拓扑升级告警事件。 |
| `GATE-SR-DF-02` | 全量确定性边界与联合仲裁矩阵：`queue_depth_ratio` 取 `0.69` / `0.70` / `0.90`（区分前台交互写与非关键批写） / `1.00`；`sojourn_time_p95_ms` 取 `<= TARGET` / `(TARGET, 2 * TARGET]` / `> 2 * TARGET`；`read_concurrency` 取 `== hard_limit` 与 `> hard_limit`；`read_p99_amplification` 取 `1.35x` / `> 1.35x` / `1.50x` / `> 1.50x`；读平面 `queue_depth_ratio >= 0.90`（含 `1.00`）且无读 `SHED` 触发；及双平面并发触发：(a) 非对称触发 `queue_depth_ratio = 0.80`（`DEGRADE_L1`）+ `sojourn_time_p95_ms > 2 * TARGET`（`SHED`），以及 (b) 同级 `SHED` 决胜触发 `queue_depth_ratio = 1.00`（`SHED`）+ `sojourn_time_p95_ms > 2 * TARGET`（`SHED`） | `ACCEPT` / `DEGRADE_L1` / `DEGRADE_L2` / `SHED` 下 `(decision, shed_reason, status_code)` 精确匹配且 `retry_after_ms` 满足第 3 节区间约束（`ACCEPT` 为 `= 0`、`DEGRADE_L1`/`L2` 为 `>= 0`、`SHED` 为 `> 0`），并覆盖 `free_disk_bytes = 0` 时 fail-closed `queue_depth_ratio = 1.00`，与第 3 节矩阵、读平面 `queue_depth_ratio >= 0.90` 返回 `DEGRADE_L2`（`WRITE_BACKLOG_HARD_CAP`，`retry_after_ms >= 0`）、胜出级联合仲裁（场景 (a)：`SHED` 绑定 `CODEL_SOJOURN_EXCEEDED`，绝不返回低级触发原因；场景 (b)：同级 `SHED` 决胜按原因优先级绑定 `WRITE_BACKLOG_HARD_CAP`）及耦合不变量 `100%` 精确匹配；`0.90` 水位非关键批写返回 `SHED` 而前台交互写返回 `DEGRADE_L1`；`1.00` 水位（预留池可用时）除经 PEP 鉴权的 `I-20` Forget 与安全元数据通道外的写入（含未授权调用方冒充豁免请求头/标签的负向用例）均返回 `SHED`（`HTTP 429` / `RESOURCE_EXHAUSTED`、`shed_reason = WRITE_BACKLOG_HARD_CAP`、`retry_after_ms > 0`），经 PEP 鉴权的 `I-20` Forget 与安全元数据通道均 `100%` 放行；在预留配额耗尽/零磁盘负向用例中，非豁免写入保持 `SHED`，豁免写入 fail-closed 返回 `HTTP 503` / `UNAVAILABLE`（`CRITICAL_LANE_CAPACITY_EXHAUSTED`）并产出熔断告警，`0` 静默丢弃且 `0` 削弱 `I-13`/`I-20`。 |
| `GATE-SR-DF-03` | 交互式读快照超过 `2 * B_read_p99` | 触发超时中止与指标上报，`0` 个长读事务拖死日志截断检查点。 |
| `GATE-SR-DF-04` | `Gradient2` + CoDel 下 `5x` 突发读并发 | 队列 sojourn P95 控制在 `<= 2 * TARGET` 内且无级联雪崩。 |
| `GATE-SR-DF-05` | `DEGRADE_L1`/`L2` 降级注入跨 Scope 与已遗忘集 | `I-13` 跨 Scope 泄漏率为 `0`，`I-20` 已遗忘记忆泄漏率为 `0`。 |
| `GATE-SR-DF-06` | 双语镜像结构与字段一致性 | `docs/en/` 与 `docs/zh-CN/` 章节、字段名与门禁编号 `100%` 一致（`I-23`/`I-24`）。 |
