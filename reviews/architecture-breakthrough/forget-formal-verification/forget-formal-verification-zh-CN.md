
# Forget 协议形式化验证报告

**裁决：尚未达到生产安全认证条件。**

- 修订轮次：M21 Round 1
- 审计基线：`40afc35eb83761aa0f64dac893198bb064542a49`
- 规范依据：V3 架构冻结契约
- 研究范围：跨权威 Forget 安全性及模型到实现的证据

## 1. 执行摘要

V3 契约已经确定 Forget 的规范性架构。

G 的 Applied 持久化产物仍是有待跨 Owner 接受的规范设计草案。只有经 G 的 Owner 按当前适用契约接受的最新 Applied 状态才可复用；传输 ACK 不等于 Applied，历史 Applied 状态不得被视为当前可复用状态。

本报告评估剩余验证问题，不将历史模型结果当作当前实现证明。

核心区别：

- T1 建立即时逻辑抑制与失效。
- T2 执行异步物理清理。
- T1 完成不依赖 T2 完成。
- 物理擦除声明必须符合已验证的保证等级。

历史决策集曾获 Owner 批准；当前修订后的 V3 契约文本仍为 Draft，待 Owner 重新批准。这并不意味着生产安全认证已经完成。

## 2. 冻结的 Forget 合同

### 2.1 T1 — 原子逻辑抑制与失效

T1 必须原子提交：

1. D Fence 推进。
2. 对应 Storage Projection 同步。
3. Index 失效。
4. 持久化物理清理任务入队。

只有上述事务提交后，才能认定 T1 完成。

T1 提交后，受影响的读取和写入必须立即 fail closed。

T1 不得等待：

- `VACUUM`。
- WAL checkpoint `TRUNCATE`。
- 全局连接关闭。
- 异步物理维护完成。

### 2.2 T2 — 异步物理清理

T2 通过独立管理的维护流程执行物理清理。

其范围包括适用的：

- SQLite 文件产物。
- WAL 及相关文件。
- Backup 和 Snapshot 保留范围。
- Index 和 Projection 清理。

T2 必须以已经提交的 T1 Fence 为前置条件。

T2 必须支持重试，并且能够独立审计。

### 2.3 保证等级

| 等级 | 含义 |
|---|---|
| L1 | 逻辑抑制 |
| L2 | 逻辑抑制与失效保证 |
| L3 | 在批准清理范围内完成 SQLite 产物清理 |
| L4 | 通过经过验证的加密和密钥销毁实现介质级不可恢复 |

明文 SQLite 不得声明 L4。

### 2.4 权威与事务约束

V3 契约要求：

- D Fence 唯一持久化权威归属于 `memory-event-store-sqlite`。
- 使用共享 `SqliteUnitOfWork`。
- Phase 1 使用单一物理 SQLite 数据库。
- Adapter 不得独立开启事务。
- 本地投影不得成为另一套 Fence 权威。
- 未知或过期控制状态必须 fail closed。

## 3. 形式化验证证据

### 3.1 历史有界模型

早期研究使用 Python 广度优先显式状态枚举器。

其报告的抽象包含：

- 一个对象。
- 一条 Lineage。
- 一个 Producer。
- 一个 Fence Generation。
- 一个 Index。
- 一个 Cache。
- 一次 Terminalization/Receipt。
- 一次 Restore。

历史安全规则模型报告在深度 10 内探索了 606 个状态/深度组合，没有发现模型内不变量违反。

历史模型变体产生的反例包括：

- 旧 Worker 发布。
- Fence 安装后仍然准入。
- Forget 后重新构建 Index。
- Forget 后重新填充 Cache。
- 从旧 Backup 恢复。

这些结果仅属于历史模型。

它们不能证明：

- 当前实现符合 V3。
- SQLite 事务具有所需原子性。
- T1/T2 运行正确。
- 全局 Producer 或 Recipient 完整性。
- 跨进程崩溃安全。
- 物理擦除保证。

### 3.2 必需的模型覆盖

下一轮模型扩展应明确区分：

1. Fence Generation。
2. Permission Epoch。
3. Producer Registration High-Water。
4. Canonical Commit Cursor。
5. Index Watermark。
6. Context Version。
7. T1 Completion。
8. T2 Completion。
9. Durable Cleanup Work。
10. Restore Control-State Overlay。

这些值不得跨命名空间比较或互相替代。

### 3.3 必需的安全属性

| ID | 属性 | 必须满足的解释 |
|---|---|---|
| F1 | No resurrection | 已抑制目标不能通过旧 Restore 或 Replay 重新变为可用 |
| F2 | No stale publication | 派生内容不能跨越失效 Fence 变为可见 |
| F3 | Admission safety | Fence 推进前后的工作必须遵守权威登记规则 |
| F4 | Dependency completeness | 所有必需依赖必须在可见之前完成登记 |
| F5 | Visibility safety | 受保护读取与投递必须遵守当前权威状态 |
| F6 | Idempotency | 重试和重复清理不得建立虚假的完成状态 |
| F7 | Restore fencing | 旧 Snapshot 不得回滚控制高水位 |
| F8 | Crash consistency | T1 原子性和 T2 可恢复性必须跨越相关故障边界 |

模型通过仅是对已建模状态空间的条件性证据。

## 4. 实现与验收边界

仍然需要以下证据：

### 4.1 Storage

- 真实共享事务参与。
- 不存在嵌套或独立提交的 Adapter 写入。
- Rollback 验证。
- WAL 和锁行为。
- Crash Recovery 和 Restore 测试。

### 4.2 Compiler 与 Publication

- 完整依赖登记。
- 使用当前权威状态执行最终发布检查。
- 不复用过期 Authorization 或 Fence Receipt。
- 恢复和重试语义。

### 4.3 Authorization 与消费者

- 当前 Permission 验证。
- Retrieval Disclosure 强制执行。
- Context Commit 和 Delivery 强制执行。
- Adapter Reconnect 与 Applied State 语义。

### 4.4 物理清理

- 可独立审计的 T2 执行。
- 重试行为。
- Backup 和 Snapshot 清理范围。
- 支撑 L1–L4 声明的证据。

V3 的 Verification Status 和 RT 验收表仍然是完成状态的权威依据。

## 5. 未决问题

**OQ-01 — 模型范围**

为了建立有意义的 V3 Forget 模型，还需要增加哪些状态维度和并发边界？

**OQ-02 — 原子性证据**

需要哪些可复现测试，才能证明 D Fence 推进、Projection 同步、Index 失效和清理任务入队参与同一个物理事务？

**OQ-03 — 物理擦除**

需要哪些证据证明 T2 实际清理范围，并区分 L3 和 L4？

## 6. 最终判断

| 领域 | 裁决 |
|---|---|
| V3 T1/T2 架构 | DECIDED |
| D Fence 唯一权威 | DECIDED |
| 共享 SQLite UoW | DECIDED |
| 历史有界模型 | 有限历史证据 |
| 完整跨模块模型 | TO_VALIDATE |
| 生产事务符合性 | TO_VALIDATE |
| 物理清理完成情况 | TO_VALIDATE |
| 生产安全认证 | NOT ESTABLISHED |

**最终判断：冻结架构已经定义了连贯的 Forget 安全合同，但架构批准和历史模型结果都不能证明生产安全已经成立。**
