---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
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
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "SR15-06（#3340）规范中文镜像；Owner 批准与实现符合性属于独立证据门禁。"
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "EventStore Schema Upcasting, Outbox Poison-Pill Isolation, and SQLite Production Guardrails Contract"
    canonical_scope_id: "memory-compiler/eventstore-upcasting-outbox-poison-pill-and-sqlite-guardrails-contract"
    canonical_scope_keywords:
      - "eventstore-upcasting"
      - "outbox-poison-pill"
      - "dlq-circuit-breaker"
      - "sqlite-wal-guardrails"
      - "sr15-06"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/eventstore-upcasting-outbox-poison-pill-and-sqlite-guardrails-contract.md"
    en: "docs/en/04-memory-compiler/eventstore-upcasting-outbox-poison-pill-and-sqlite-guardrails-contract.md"
    zh-CN: null
---
# EventStore Schema Upcasting、Outbox 毒丸快速隔离与 SQLite 四大生产事故硬防线契约
- Source: [`04-memory-compiler/eventstore-upcasting-outbox-poison-pill-and-sqlite-guardrails-contract.md`](../../../04-memory-compiler/eventstore-upcasting-outbox-poison-pill-and-sqlite-guardrails-contract.md)
- Source revision: 6ebd7478957e1ab20e2cc43e51f72375de2ce9c7
- 契约 ID：`MC-SR15-06-001`（v1.0.0）| 议题追踪：`SR15-06`（`#3340`）| 建议 Owner：`Owner D`（主责）+ `Owner E`（编译器/Outbox）+ `Owner A`（Roadmap/ADR 治理）；关联不变量：`I-03`（确定性可重放性）、`I-19`（故障安全闭环）、`I-23` / `I-24`（双语语义对等）。
## 1. 权威边界、零碰撞交付范围与 Roadmap 治理对齐
- 本文是以下三类架构契约的唯一规范性权威（Normative SSOT）：；1. 事件溯源不可变信封与纯函数 Schema 升版链（`EventEnvelopeV1` 与 `v -> v+1` Upcaster Chain）；；2. 事务性 Outbox 毒丸快速隔离（`POISON_*`）与 DLQ 重放风暴断路器；；3. SQLite 生产 WAL 体积、读快照 TTL、锁升级死锁（`SQLITE_BUSY_SNAPSHOT(517)`）、异步 WAL 复制 RPO/双主脑裂围栏以及磁盘耗尽（`SQLITE_FULL`）四大硬防线。
### 1.1 跨层生产阈值独占权威
- 本契约独占定义生产 WAL 与锁阈值（`64 MiB` 软阈值 / `256 MiB` 硬熔断、`max_read_snapshot_ttl = 30s`、`PRAGMA busy_timeout = 5000`、`SQLITE_BUSY_SNAPSHOT(517)` 全量 `ROLLBACK` 并从 `BEGIN IMMEDIATE` 重试），`[SR15-01]` 与 `[SR15-04]` MUST 统一遵守，禁止各模块另行定义分叉默认值。
### 1.2 Roadmap `CANDIDATE` 治理裁决与 Stage 1–5 ↔ Phase 1/2 映射
- 依据 `ARCHITECTURE_ROADMAP.md`（L383/L756）治理红线，任何仍处于 `CANDIDATE` 状态的技术方案均不得表述为 Phase 1 已批准强制要求。任何异步 WAL PITR 复制方案（包括 Litestream v0.5）在获得明确 Owner 批准前，MUST 严格标记为「待批准候选方案（`PROPOSED/CANDIDATE`）」；`13-engineering-decisions/adr/ADR-TEC-002.md` L34 将 Litestream v0.5 表述为既定采用方案的历史措辞属于非规范表述，由本裁决覆盖。
- Stage 1 | 交付阶段（Phase）=Phase 1 | 范围对齐=本地单写者 EventStore、纯函数 Upcasting 链、Outbox 毒丸隔离与 SQLite 生产硬防线；Stage 2 | 交付阶段（Phase）=Phase 1 | 范围对齐=事务性 Outbox 投递、确定性重放验证与 DLQ 断路器强制执行；Stage 3 | 交付阶段（Phase）=Phase 1 → Phase 2 边界 | 范围对齐=可选 `PROPOSED/CANDIDATE` 异步 WAL 复制，强制声明显式 RPO 与 `writer_lease_epoch` 单写者围栏；Stage 4 | 交付阶段（Phase）=Phase 2 | 范围对齐=严格代际租约围栏下的多节点只读副本 / 备库提升；Stage 5 | 交付阶段（Phase）=Phase 2+ | 范围对齐=全量混沌验证容灾与跨版本长周期重放认证
### 1.3 热点文件零碰撞延迟回指边界
- 为确保与 `release/2026-12-10` 上全部在途 OPEN PR 保持 0 文件重叠，热点既有文件的反向指针与目录索引更新从本独立契约中剥离并分阶段协调：；`13-engineering-decisions/adr/ADR-TEC-001.md` / `ADR-TEC-002.md`（与 `#3453` 协同）；；`ARCHITECTURE_ROADMAP.md` §8 与 `13-engineering-decisions/decision-register.md`（与 `#3379` 协同）；；`04-memory-compiler/compiler-state-and-producer-admission.md`（与 `#3060` 协同）。
## 2. 事件溯源纯函数 Schema Upcasting 契约
- 已提交至 EventStore 的历史事件严格不可变；严禁对已提交事件日志执行原地篡改或破坏性迁移（`I-03`）。
### 2.1 不可变历史事件信封（`EventEnvelopeV1`）
- 每条持久化事件记录 MUST 满足 `EventEnvelopeV1` 结构：
- `event_id` | 类型=稳定带类型 ID | 规范性约束=分区内全局唯一；提交后不可变。；`event_type` | 类型=已注册 UTF-8 标识 | 规范性约束=封闭注册表键；未知类型 Fail-Closed 拒绝。；`schema_version` | 类型=正整数（`>= 1`） | 规范性约束=生产者写入时的精确 Schema 版本；禁止原地改写。；`payload` | 类型=不可变规范字节/JSON | 规范性约束=对应 `schema_version` 的精确序列化载荷。；`upcaster_registry_digest` | 类型=小写 SHA-256 十六进制 | 规范性约束=重放与校验期钉死的活跃 Upcaster 注册表图摘要。
### 2.2 纯函数 Upcaster 链规则
- 1. **严格纯函数约束**：每个升版器 `U_{v -> v+1}(payload) -> payload'` MUST 为确定性纯函数，严禁任何 I/O、网络/存储读取、墙钟调用或非确定性随机源。；2. **严格链式执行**：从 `v_src` 重放至 `v_target`（`v_src < v_target`）MUST 严格按 `v_src -> v_src+1 -> ... -> v_target` 链式执行；未经显式注册的无损直达变换不得跳过中间版本。；3. **未知版本 Fail-Closed 阻断**：若任意 `(event_type, schema_version)` 缺少通往 `v_target` 的已注册升版路径（含未来/未知版本如 `v99`），EventStore MUST 返回 `UPCAST_UNSUPPORTED` 并 Fail-Closed 中止重放（`I-19`）。严禁静默丢弃字段、隐式拼凑默认值或有损强转。
## 3. Outbox 毒丸快速隔离与 DLQ 重放风暴断路器
### 3.1 瞬态错与不可恢复毒丸（`POISON_*`）分类
- Outbox 派发器 MUST 严格区分可重试瞬态错（如临时锁争用、下游超时）与不可恢复毒丸错（`POISON_*`，如 Schema 校验永败、规范载荷畸形或契约不变量违例）：；凡触发 `POISON_*` 错误的 Outbox 记录，MUST 在 `attempt = 1` 立即转入死信队列（DLQ）。；严禁对 `POISON_*` 记录执行指数退避或反复重试投递。
### 3.2 DLQ 重放配额与断路器状态机
- DLQ 批量回放 MUST NOT 饿死或打垮正常写入通道（`I-19`）：；1. **双上限回放速率配额**：DLQ 回放速率 MUST 同时满足 `replay_rate <= 20%` 实时写入吞吐配额 AND `replay_rate <= 20 items/s` 绝对上限。；2. **滑动窗口断路器**：；`CLOSED -> OPEN`：当 DLQ 回放滑动窗口错误率 `>= 30%` 时，断路器 MUST 立即切至 `OPEN` 并暂停 DLQ 回放。；`OPEN -> HALF_OPEN`：冷却期结束后进入 `HALF_OPEN`，仅允许放行 `1-canary` 探针条目。；`HALF_OPEN -> CLOSED | OPEN`：`1-canary` 探针成功则恢复 `CLOSED`（继续受双上限配额约束）；失败则立即重回 `OPEN` 并重置冷却期。；3. **主写入路径隔离**：DLQ 回放及下游故障注入期间，正常写入路径 p99 延迟退化 MUST 保持 `< 10%`。
## 4. 四大 SQLite 生产事故硬防线
### 4.1 防线一 — WAL 膨胀失控防线
- 默认 Pragma 与阈值：`PRAGMA wal_autocheckpoint = 1000`（4 KiB 页约 4 MiB）、`PRAGMA journal_size_limit = 67108864`（`64 MiB`）、`max_read_snapshot_ttl = 30s`。；超过 `max_read_snapshot_ttl = 30s` 仍钉住快照的长读事务 MUST 被中断/回收，防止无限期阻塞检查点。；**软阈值（`wal_bytes >= 64 MiB`）**：触发高优先级运维告警并立即执行强制 `PASSIVE`/`RESTART` 检查点清扫。；**硬熔断（`wal_bytes >= 256 MiB`）**：Fail-Closed 拒绝全部新非安全写，直至 WAL 体积回落至 `64 MiB` 以下；安全关键的遗忘/擦除元数据写入与检查点回收仍保持放行。
### 4.2 防线二 — 锁争用与 `SQLITE_BUSY_SNAPSHOT(517)` 死锁防线
- 全部 SQLite 连接 MUST 统一配置 `PRAGMA busy_timeout = 5000`（5000 ms）。；写事务 SHOULD 使用 `BEGIN IMMEDIATE` 启动，避免读事务升级写锁引发死锁。；一旦捕获 `SQLITE_BUSY_SNAPSHOT`（扩展错误码 `517`），调用方 MUST NOT 继续写或依赖 `busy_timeout` 原地等待，MUST 执行完整 `ROLLBACK` 后在有界重试预算内从 `BEGIN IMMEDIATE` 重新开启事务。
### 4.3 防线三 — 异步 WAL 复制 RPO 与脑裂租约围栏
- 任何 `PROPOSED/CANDIDATE` 异步 WAL 复制方案（如 Litestream）均存在非零复制延迟（`RPO > 0`），且单份 WAL 严格仅支持单写者。；启用 `CANDIDATE` 异步复制器的部署 MUST 显式声明 RPO 目标：常规运行 `10s`、降级态 `60s`。；**单写者代际租约围栏（`writer_lease_epoch`）**：写者 MUST 持有单调递增并在提交期校验的 `writer_lease_epoch`；任何携带过期 `writer_lease_epoch` 的写入 MUST 被 Fail-Closed 拒绝。严禁双主并发写同一 SQLite WAL。
### 4.4 防线四 — 磁盘耗尽（`SQLITE_FULL`）与启动死循环防线
- 当可用磁盘空间 `< 10%` 或捕获 `SQLITE_FULL` 时，存储引擎 MUST 立即切换至 `READ_ONLY_DEGRADED`。；在 `READ_ONLY_DEGRADED` 模式下，所有常规记忆/事件写入均 Fail-Closed 拒绝；仅放行本地空间清理与强制遗忘/擦除元数据回收路径，杜绝 WAL 满盘导致的启动死循环。
## 5. 可证伪压测与混沌 CI 门禁
- `Gate-SR15-06-A` | 场景与故障注入=对 `v1 -> v3` 历史事件语料执行两次独立重放；注入未知 `v99` 事件 | 通过 / 失败判据=两次独立重放状态哈希 100% 一致；`v99` 100% 返回 `UPCAST_UNSUPPORTED`（0 静默丢字段）。；`Gate-SR15-06-B` | 场景与故障注入=向 Outbox 注入 10% `POISON_*` 载荷；DLQ 回放期注入 40% 下游失败 | 通过 / 失败判据=`POISON_*` 100% 在 `attempt = 1` 进入 DLQ；错误率 `>= 30%` 时断路器切 `OPEN`（`HALF_OPEN` 仅 `1-canary`）；主写入路径 p99 退化 `< 10%`。；`Gate-SR15-06-C` | 场景与故障注入=分别注入 (1) 钉死读事务致 WAL `> 64/256 MiB`、(2) 并发 `DEFERRED` 升级触发 `SQLITE_BUSY_SNAPSHOT(517)`、(3) 旧 `writer_lease_epoch` 脑裂写、(4) 小分区填满触发 `SQLITE_FULL` | 通过 / 失败判据=四类故障 100% 触发预期检查点/硬熔断、全量 `ROLLBACK` + `BEGIN IMMEDIATE` 重试、旧代际 Fail-Closed 拒写与 `READ_ONLY_DEGRADED`；重启后 0 损坏。
## 6. 外部权威一手参考基准
- 1. Greg Young, *Versioning in an Event Sourced System*: `https://leanpub.com/esversioning`；2. Microsoft Azure Architecture Center, *Event Sourcing Pattern*: `https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing`；3. Chris Richardson, *Transactional Outbox Pattern*: `https://microservices.io/patterns/data/transactional-outbox.html`；4. SQLite Official Documentation, *Result and Error Codes (`SQLITE_BUSY`, `SQLITE_BUSY_SNAPSHOT`, `SQLITE_FULL`)*: `https://www.sqlite.org/rescode.html`；5. Litestream Documentation, *How It Works* & *Configuration Reference*: `https://litestream.io/how-it-works/` 与 `https://litestream.io/reference/config/`；6. Production Postmortem, *Resolving Ignition Gateway `SQLITE_FULL` Error on Startup*: `https://industrialmonitordirect.com/blogs/knowledgebase/resolving-ignition-gateway-sqlite-full-error-on-startup`
