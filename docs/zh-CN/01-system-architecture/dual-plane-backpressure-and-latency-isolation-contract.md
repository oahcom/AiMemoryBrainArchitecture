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
      last_verification_note: "Issue #3439（PR #3593）中文镜像；已锁定 Root blob 109840932a8aa00bdb79df4b6a9b7c5155498016。"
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
    source: "01-system-architecture/dual-plane-backpressure-and-latency-isolation-contract.md"
    en: "docs/en/01-system-architecture/dual-plane-backpressure-and-latency-isolation-contract.md"
    zh-CN: null
---

- 源规范：[01-system-architecture/dual-plane-backpressure-and-latency-isolation-contract.md](../../../01-system-architecture/dual-plane-backpressure-and-latency-isolation-contract.md)
- 源版本：109840932a8aa00bdb79df4b6a9b7c5155498016

# 双平面拓扑隔离、背压信号与读 P99 放大隔离契约（SR18-01）

## 1. 范围、责任方、不变量与跨层对齐
- **范围**：闭环 `#3439`（`SR18-01`）在 `01-system-architecture/data-flows.md` 中的工程契约缺口，定义读写双平面分级拓扑隔离、写入积压硬上限与规范 `BackpressureSignal` 及读平面自适应并发控制；与 `#3377`、`#3414`、`#3419` 零重叠。
- **责任方**：主责 `Owner A`（System Architecture / Release Governance）；联审 `Owner F`（Memory Runtime）、`Owner G`（Storage / Context）、`Owner D`（Memory Brain / ForgetFence）。
- **不变量**：强制满足 `I-01`、`I-13`（背压与降级期间 Scope 隔离零妥协）、`I-16`（幂等重试与退避安全）、`I-20`（ForgetFence MUST NOT 在背压下跳过或延迟）、`I-22` 及 `I-23`/`I-24`。
- **跨层口径对齐与阶段二延后**：
  - **与 `SR18-04` 读快照时长分层对齐**：`max_read_snapshot_ms <= 2 * B_read_p99`（参考基线 `<= 300 ms`）仅适用于**交互式读平面**；非交互式/批量读快照由 `SR18-04` 的 `max_read_snapshot_age_ms = 30_000 ms` 统一防日志截断饥饿硬驱逐兜底。
  - **与 `SR18-06` 读 P99 放大预算分层对齐**：`read_p99_amplification <= 1.50x`（`1.35x` 告警）针对外部 `10x` 批量写入洪峰；后台索引 Vacuum 须遵守 `SR18-06` 更严格预算（`CPU <= 20%`、读 P99 增幅 `<= 1.15x`）。
  - 向 `01-system-architecture/data-flows.md` 增补单向回链延后至重叠 Open PR 合入后的阶段二执行。

## 2. 三级隔离拓扑演进模型（`IsolationTopologyTier`）
- `TIER_0_LOGICAL_QUEUE`：默认轻量模式，读写共享进程与连接池，通过逻辑优先级队列分离。
- `TIER_1_POOL_AND_IO_ISOLATION`：当 `read_p99_amplification > 1.35x` 或 `wal_checkpoint_lag > 256 MiB` 持续 `60 s` 时触发，强制拆分独立读写连接池并对低优先级后台写 IO 限速。
- `TIER_2_PHYSICAL_PROCESS_SPLIT`：当 `read_p99_amplification > 1.50x` 且伴随 CPU `runq` 延迟 `> 10 ms` 或写停顿率 `> 2%` 时触发，要求读写物理进程/容器级隔离。

## 3. 准入裁决、背压信号与写积压硬上限
- **`AdmissionDecision` 与 `BackpressureSignal` 必填字段**：`decision`（`ACCEPT | DEGRADE_L1 | DEGRADE_L2 | SHED`）、`retry_after_ms`、`queue_depth_ratio`、`sojourn_time_p95_ms`、`shed_reason`（`NONE | WRITE_BACKLOG_HARD_CAP | READ_CONCURRENCY_LIMIT | CODEL_SOJOURN_EXCEEDED | WAL_CHECKPOINT_LAG`）及 `active_isolation_tier`。
  - **裁决与原因/退避耦合规则**：`ACCEPT` MUST 置 `shed_reason = NONE` 且 `retry_after_ms = 0`；`DEGRADE_L1` 与 `DEGRADE_L2` MUST 置非 `NONE` 的 `shed_reason` 且 `retry_after_ms >= 0`（`0` 表示立即降级执行，`> 0` 表示建议限速重试）；`SHED` MUST 置非 `NONE` 的 `shed_reason` 且 `retry_after_ms > 0`。
- **写平面积压硬上限与水位阶梯**：
  - 持久化写积压上限：`<= 25%` 可用磁盘空间（参考基线上限 `512 MiB`）；内存写缓冲上限：`<= 64 MiB`。
  - 水位阈值：`0.70`（告警与后台任务降速）、`0.90`（拒绝非关键批写入并下发 `retry_after_ms`）、`1.00`（硬拒收非遗忘写入，严格保留 `I-20` Forget 通道与安全元数据通道）。

## 4. 读平面自适应并发控制与分级降级
- **自适应管控**：采用 `Gradient2` 并发限制器配合 CoDel 主动队列管理（`TARGET = min(5 ms, 0.10 * B_read_p95)`，`INTERVAL = 100 ms`），交互式读快照上限 `max_read_snapshot_ms <= 2 * B_read_p99`。
- **分级降级**：`DEGRADE_L1` 裁剪重排与多路召回深度；`DEGRADE_L2` 快速返回词法最小集；任何降级均不得（ MAY ）削弱 `I-13` Scope 鉴权与 `I-20` ForgetFence 过滤。

## 5. 可证伪验收门禁（`GATE-SR-DF-01..06`）
| 门禁编号 | 验证场景 | 通过判据 |
| --- | --- | --- |
| `GATE-SR-DF-01` | 外部 `10x` 批量写入洪峰 | 交互式读 P99 放大倍率 `<= 1.50x`；超过 `1.35x` MUST 产出拓扑升级告警事件。 |
| `GATE-SR-DF-02` | 常态及写积压 `0.70` / `0.90` / `1.00` 覆盖 `ACCEPT` / `DEGRADE_L1` / `DEGRADE_L2` / `SHED` | 四类裁决下 `BackpressureSignal` 字段完整率及 `decision`/`shed_reason`/`retry_after_ms` 耦合不变量满足 `100%`；`1.00` 水位普通写入返回 `SHED`（`shed_reason != NONE`、`retry_after_ms > 0`），`I-20` Forget `100%` 放行。 |
| `GATE-SR-DF-03` | 交互式读快照超过 `2 * B_read_p99` | 触发超时中止与指标上报，`0` 个长读事务拖死日志截断检查点。 |
| `GATE-SR-DF-04` | `Gradient2` + CoDel 下 `5x` 突发读并发 | 队列 sojourn P95 控制在 `<= 2 * TARGET` 内且无级联雪崩。 |
| `GATE-SR-DF-05` | `DEGRADE_L1`/`L2` 降级注入跨 Scope 与已遗忘集 | `I-13` 跨 Scope 泄漏率为 `0`，`I-20` 已遗忘记忆泄漏率为 `0`。 |
| `GATE-SR-DF-06` | 双语镜像结构与字段一致性 | `docs/en/` 与 `docs/zh-CN/` 章节、字段名与门禁编号 `100%` 一致（`I-23`/`I-24`）。 |
