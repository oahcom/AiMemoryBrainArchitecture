---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# ADR-TEC-002：规范持久化、Outbox 与容灾布局

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#3142`、`#1865`、`#3340`；登记表 §6
- **双语对应文档**：[ADR-TEC-002.en.md](./ADR-TEC-002.en.md)（Shape-3 同目录 1:1 双语配对；`document_metadata.bilingual_counterpart` 遵循 GOV-DOC-002 DM-12 保持 `null` 直至设立 `docs/{en,zh-CN}/` 镜像）

## Context

本地规范持久化与容灾布局需要在低运维开销下同时满足三项硬约束：(1) 权威数据与事务 Outbox 原子提交；(2) 事件溯源日志在 Schema 跨版本演进后仍可 100% 确定性重放（对齐 `I-05`、`I-14`）；(3) 异步 WAL 容灾归档必须诚实声明 `RPO > 0` 与单写者脑裂边界（对齐 `I-16`、`I-17`），并严格遵守 `ARCHITECTURE_ROADMAP.md` 治理红线——不得将仍处于 `CANDIDATE` 状态的技术组件表述为已批准要求。

## Decision

本 ADR 遵循 `ARCHITECTURE_ROADMAP.md`（L383/L756）与登记表 §6 的治理红线，将所有尚未经 Owner 冻结签批的后端与容灾方案严格限定为 **`PROPOSED / CANDIDATE` 待批准候选方案**（非已批准要求）：

- **Phase 1 本地单节点候选布局（`PROPOSED / CANDIDATE`）**：拟采用内容寻址本地文件与元数据索引（登记表 `RECOMMENDED`）、事务 Outbox 加租约认领的幂等 Worker（`CANDIDATE`），以及可选的异步 WAL PITR 候选方案（例如 Litestream v0.5，`CANDIDATE`，明确 `RPO > 0`）。SQLite Outbox 原子边界与四大 SQLite 生产事故硬防线（WAL `64/256 MiB`、`max_read_snapshot_ttl = 30s`、`busy_timeout = 5000`、`SQLITE_BUSY_SNAPSHOT(517)` 完整回滚、`SQLITE_FULL` 切入 `READ_ONLY_DEGRADED`）统一遵循 `ADR-TEC-001`。
- **Phase 2 演进候选布局（`CANDIDATE`）**：PostgreSQL CDC / 持久消息队列仅为 Phase 2 待 Owner 评审的候选，并非既定选择；后端选型仍保持开放，遵循 Storage 候选契约 §2.3。

### 1. 事件溯源纯函数 Schema Upcasting 契约（对齐 `I-05`、`I-14`）

为确保历史事件日志在 Schema 长期演进中保持不可变性与 100% 可重放性，所有持久化事件必须遵循以下不可变信封与读取期纯函数升版契约：

1. **历史事件严格不可变**：已落盘的历史事件记录为只追加（append-only），严禁原地修改、覆写或删除历史事件载荷以适配新 Schema。
2. **标准不可变信封 `EventEnvelopeV1`**：

| 字段 | 类型 | 语义约束 |
| --- | --- | --- |
| `event_id` | 全局唯一不可变标识 | 幂等去重与审计追踪主键，跨重放保持不变 |
| `event_type` | 非空规范事件类型名 | 与 `schema_version` 共同构成 Upcaster 链路由键 |
| `schema_version` | 单调正整数（`u32 >= 1`） | 标识写入时载荷的精确 Schema 版本，落盘后永不更改 |
| `payload` | 不可变版本化载荷字节/对象 | 写入时经对应版本 Schema 校验通过的原始事件体 |
| `upcaster_registry_digest` | 确定性密码学摘要 | 标识当前重放所绑定 Upcaster 注册表快照，用于验证多次重放的规则一致性 |

3. **纯函数升版链（Upcaster Chain）规则**：
   - 每个 Upcaster 必须为严格纯函数：禁止任何磁盘/网络 I/O、禁止读取系统墙钟（wall-clock）、禁止使用非确定性随机数或可变外部全局状态。
   - 读取与重放路径必须按 `v -> v + 1` 严格单步链式执行，直至升版到目标运行版本，严禁跨版本跳跃式隐式转换。
   - **未知版本 Fail-Closed**：遇到未注册或断链的 `(event_type, schema_version)` 时，必须立即返回 `UPCAST_UNSUPPORTED` 并阻断消费/重放，严禁静默丢弃未知字段或以隐式默认值吞错。
   - **确定性断言**：在相同 `upcaster_registry_digest` 下，对任意历史语料（如 `v1 -> v3`）执行两次独立重放，产出状态哈希必须 100% 一致。

### 2. Outbox 毒丸快速隔离与 DLQ 重放风暴熔断边界（对齐 `I-16`、`I-17`）

在事务 Outbox 持久化与投递层建立以下故障安全边界（完整编译器投递状态机细则由 `04-memory-compiler/compiler-state-and-producer-admission.md` 承接）：

- **毒丸快速隔离**：明确区分可重试瞬态错与不可恢复毒丸错（`POISON_*`，例如载荷 Schema 校验永败、契约不变量违例或 `UPCAST_UNSUPPORTED`）；凡命中 `POISON_*` 的记录必须在 `attempt = 1` 立即隔离转入 DLQ，严禁执行指数退避反复重试。
- **DLQ 重放风暴熔断**：DLQ 批量回放强制受限于正常写入通道总吞吐的 `<= 20%` 配额且绝对速率 `<= 20 items/s`；若回放滑动窗口错误率 `>= 30%`，断路器立即切换至 `OPEN` 暂停回放，冷却期满后仅允许 `1-canary` 单条探针进入 `HALF_OPEN` 验证恢复。

### 3. 异步 WAL 复制 RPO 与单写者脑裂防线（`CANDIDATE` 约束）

若 Owner 批准启用基于异步 WAL 归档的容灾候选方案（例如 Litestream v0.5 `CANDIDATE`），必须同时满足以下两项物理防线：

- **显式非零 RPO 声明**：严禁将异步 WAL 复制宣称为零丢失 HA；必须明确配置并告警监控 RPO 目标（常规 `<= 10s`、降级 `<= 60s`）。
- **单写者租约代际围栏（`writer_lease_epoch`）**：多实例或主备切换场景必须通过单调递增的 `writer_lease_epoch` 强约束同一时刻仅存在唯一合法写者，严禁双主同时写入同一 WAL 或向同一远端 WAL 归档前缀并发推送。

## Considered Options

- **否决**：双写独立队列（缺乏与主事务库的原子性，易产生幽灵任务或状态漂移）。
- **否决**：将 Litestream 等异步 WAL 复制候选方案宣称为零丢失 HA（违背异步 WAL 复制的物理事实）。
- **否决**：原地覆写历史事件表进行 Schema 迁移（破坏 `I-05`/`I-14` 不可变溯源审计与确定性重放性，且回滚不可逆）。
- **否决**：对 `POISON_*` 载荷执行常规指数退避重试或无配额批量重放 DLQ（易引发 Outbox 队列饥饿与正常写入通道级联雪崩）。

## Consequences

保留版本化 SQL 迁移与兼容性校验义务；D/E/Storage 跨权威原子发布仍受对应规范门禁约束。将 `CANDIDATE` 方案恢复为显式候选定性后，消除与 `ARCHITECTURE_ROADMAP.md` L383/L756 的治理冲突；同时引入 `EventEnvelopeV1` 与纯函数 Upcaster 契约会要求所有新增事件 Schema 变更同步注册确定性升版器。

## Assumptions & Verification Gates

- 本地文件系统支持 `fsync` 语义；若启用异步 WAL 归档候选方案，远端对象存储必须位于独立于主宿主的故障域。
- **可证伪验收门禁**：
  - `Gate-SR15-06-A`：对 `v1 -> v3` 历史事件语料执行两次独立重放并比对状态哈希，断言 100% 一致；注入 `v99` 未知版本事件，断言 100% 返回 `UPCAST_UNSUPPORTED`。
  - `Gate-SR15-06-B`：向 Outbox 注入 `10%` `POISON_*` 载荷，断言毒丸 100% 在 `attempt = 1` 进入 DLQ；回放期注入 `40%` 下游失败，断言断路器切至 `OPEN` 且主写入路径 p99 退化 `< 10%`。
  - `Gate-SR15-06-C`：注入旧 `writer_lease_epoch` 脑裂写与 `ADR-TEC-001` 四大 SQLite 故障场景，断言 100% 触发预期拒绝/熔断且重启后零损坏。
