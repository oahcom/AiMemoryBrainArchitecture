
# AI Memory Brain — 架构突破研究总览

- 研究编号：ABR-SESSION-0-2026-11-18
- 修订轮次：M21 Round 1
- 状态：**CANDIDATE / TO_VALIDATE；不构成架构批准**
- 审计基线：`40afc35eb83761aa0f64dac893198bb064542a49`
- 架构权威依据：V3 契约仍是规范性治理依据；历史决策集曾获 Owner 批准，当前修订契约文本为 Draft，待 Owner 重新批准
- 范围：Forget 形式化验证、Memory IR / Compiler、Memory Operating System

## 1. 执行摘要

本研究评估 Memory Brain 架构中三个可能的简化方向：

1. **Forget 形式化验证：** 验证独立 Owner 所负责的准入、依赖登记、发布、可见性和物理清理机制能否组合成安全协议。
2. **Memory IR：** 验证类型化、版本化的中间表示能否减少现有 Compiler 阶段之间的重复解释，同时避免创建第二套领域模型或规范权威。
3. **Runtime 资源管理：** 验证统一资源记账与调度能否减少重复资源策略，同时保留现有领域所有权。

以上研究方向均不构成实现授权。

V3 架构冻结契约是唯一规范性依据。研究建议不得覆盖其中的架构决策、扩大已批准的实现范围，或将尚未验证的要求描述成已完成能力。

核心结论：

**保留冻结的权威模型。只有在可测量收益足以证明新增复杂度合理时，才考虑复用局部机制。**

## 2. 权威、基线与证据

### 2.1 规范性依据

V3 决策集此前已获得 Owner 批准，并在其已批准的范围内继续具有规范性。当前修订后的契约文本标记为 `decision_status: Draft`（`approver: null`），仍待 Owner 重新批准；历史批准不代表当前这份修订文本已经获得批准。

历史批准确立了架构决策基线，但不代表实现完成。

本研究尤其需要遵守以下约束：

- Phase 1 使用单一物理文件 `brain.sqlite`。
- 所有协调写入使用同一个 `SqliteUnitOfWork`。
- `memory-event-store-sqlite` 是 D Fence 唯一持久化权威。
- `memory-runtime` 是 `VerifiedReadAuthority` 唯一验证边界。
- Forget 严格区分 T1 逻辑抑制与 T2 物理清理。
- 明文 SQLite 的物理擦除保证最高为 L3。
- Phase 1 使用最小时间语义及只读 BMCP。
- 完整双时态查询和 BMCP 写操作保留至 Phase 2。
- Runtime 校准数值必须保持待实测状态。

### 2.2 证据分类

| 分类 | 含义 |
|---|---|
| DECIDED | V3 契约明确确定 |
| CANDIDATE | 需要 Owner 审查的研究提案 |
| TO_VALIDATE | 需要可复现实现或实证 |
| UNRESOLVED | 证据不足或仍存在未决决策 |
| REJECTED | 与冻结架构冲突或没有合理复杂度收益 |

### 2.3 历史证据限制

原始研究报告基于 2026 年 11 月的历史源码快照。

历史实验和观察仍然是历史证据，不得将其描述为对 2026 年 12 月 V3 基线的验证。

特别注意：

- 有界模型通过不证明实现正确。
- 合成实验不证明生产性能。
- 文档定义接口不证明对应实现已经存在。
- 架构契约获得批准不代表验收测试已经通过。

## 3. 工作流 A — Forget 形式化验证

### 3.1 研究问题

Forget 协议能否在并发准入、发布、索引、缓存、恢复和物理清理过程中，阻止数据复活及未经授权的可见性？

关键边界包括：

- D：Canonical Forget Fence 与抑制权威。
- E：Compiler Work、派生登记和发布。
- I：授权、Permission 和全局治理。
- Storage：原子持久化和恢复。
- F/G/H：检索、Context 和 Adapter 投递及应用。

这些职责不能被合并成一套可相互替代的状态机。

### 3.2 冻结架构约束

V3 契约明确：

1. T1 原子提交逻辑抑制、投影同步、索引失效和持久化清理任务入队。
2. T2 执行异步物理清理。
3. T1 不得等待 `VACUUM`、WAL checkpoint 截断或全局连接关闭。
4. T1 与 T2 具有独立完成条件。
5. D Fence 只有一个持久化权威。
6. 参与写入必须遵守共享事务边界。
7. 未知或过期的权威状态必须 fail closed。
8. 物理擦除保证不得超过已经验证的 L1–L4 保证等级。

研究模型不能代替真实数据库、恢复和故障测试。

### 3.3 研究裁决

<badge color="success">DECIDED</badge> 保留 V3 T1/T2 和权威边界。

<badge color="warning">CANDIDATE</badge> 扩展形式化模型，覆盖并发准入、发布、依赖登记、恢复和重放。

<badge color="warning">TO_VALIDATE</badge> 建立模型与真实 SQLite 事务行为、跨模块执行之间的 refinement 证据。

### 3.4 主要风险

- 依赖登记不完整。
- 发布与 Fence 推进竞争。
- Lease 过期后旧 Worker 仍然执行。
- ACK 丢失。
- 从控制状态更旧的快照恢复。
- 物理清理被错误报告为完成。
- 将本地投影误认为权威 Fence 状态。

## 4. 工作流 B — Memory IR / Compiler

### 4.1 研究问题

共享的类型化中间表示能否减少阶段转换重复，提高 Provenance 完整度，并改善增量重编能力？

现有 Compiler 仍然是执行与转换领域。

IR 不得成为第二套规范数据模型。

### 4.2 冻结架构约束

- `memory-domain` 拥有规范领域值对象。
- D 拥有 Canonical Commit 和 Forget 权威。
- Compiler 必须通过批准的 Ports 协作。
- Compiler 不得建立独立 SQLite 或 D Fence 权威。
- Evidence 和 Provenance 必须保持可追溯。
- 必须遵守 V3 时间语义与 Fact/Claim 修订关系。
- 不得将 Phase 2 能力隐式引入 Phase 1。

已冻结的 Fact/Claim 关系为：

`FactRevision -> ClaimRevision 1:N`

这不再是一个未决的研究决策。

### 4.3 研究裁决

<badge color="warning">CANDIDATE</badge> 在现有 Compiler 内评估轻量、类型化、版本化的 IR。

<badge color="success">DECIDED</badge> Canonical Identity、Lifecycle、Authorization、Forget 和 Canonical Commit 不属于 IR 的权威职责。

<badge color="warning">TO_VALIDATE</badge> 引入额外表示之前，先确认现有 Compiler 契约是否已经提供等价能力。

### 4.4 主要风险

- 重复 Schema 和转换。
- 混淆候选 Assertion 与规范 Revision。
- 转换过程丢失 Provenance。
- 增量重编使用过期 Authorization 或 Fence 证据。
- 历史 IR 迁移成本。
- 没有实测收益却引入通用 Compiler Framework。

## 5. 工作流 C — Memory Operating System

### 5.1 研究问题

统一资源记账能否减少重复预算和调度逻辑，同时不合并独立领域权威？

研究目标是资源协调，不是创建新的 Memory OS Kernel。

### 5.2 冻结架构约束

- Canonical Memory 不是可驱逐缓存。
- Context Membership 和 Context Version 保留原有所有权。
- Retrieval 和 Activation 是不同概念。
- Forget、Permission、Scope 和 Security 是硬门禁。
- 资源优先级不能建立授权。
- Applied Context 不等于缓存驻留。
- Phase 1 架构和验收边界继续由 V3 管理。

### 5.3 研究裁决

<badge color="warning">CANDIDATE</badge> 评估共享的进程内 Runtime Resource Manager。

可以协调：

- 资源记账。
- 分层预算。
- 准入和调度。
- 公平性。
- 取消与有界资源预留。
- 可丢弃投影的回收。

不得拥有：

- Canonical Identity。
- Forget 或 Permission。
- Context Membership。
- Canonical Lifecycle。
- Verified Read。
- Adapter Application State。

### 5.4 主要风险

- 资源协调意外成为授权层。
- 将缓存驱逐与 Context 缩减混淆。
- 跨 Owner 状态耦合。
- 共享分配器成为新的单点故障。
- 合成公平性改善掩盖检索质量下降。

## 6. 综合架构评估

| 研究方向 | 当前裁决 | 已确定内容 | 尚未证明的内容 |
|---|---|---|---|
| Forget 验证 | 保留 V3 契约 | T1/T2 和权威边界 | 完整跨模块实现安全性 |
| Memory IR | Shadow 候选 | 现有 Compiler 权威边界 | 增量和 Provenance 收益 |
| Resource Manager | Shadow 候选 | 独立领域所有权 | 可测量的性能和复杂度改善 |
| 完整 Memory OS Kernel | REJECTED | 没有确立引入需求 | 没有证明新增 Kernel 复杂度合理 |

任何研究建议都不得覆盖 V3 契约。

## 7. 后续实验

1. **Forget：** 建模 T1/T2、登记、发布、崩溃恢复和 Restore，将反例与实际事务及恢复行为对照。
2. **Compiler：** 使用相同输入比较现有 Pipeline 与窄范围 Shadow IR，测量确定性输出、Provenance 完整度、转换数量和资源开销。
3. **Runtime：** 使用相同工作负载比较现有资源管理和共享记账原型，测量公平性、检索质量、尾延迟、资源消耗和饥饿情况。

相关 Owner 批准之前，所有实验必须保留现有生产路径。

## 8. 未决问题

**OQ-01 — Forget Refinement**

需要哪些精确的模型到实现 refinement 证据，才能证明所有参与模块共同满足 V3 Forget 不变量？

**OQ-02 — Compiler Representation**

当前详细 Compiler 契约是否已经提供等价的类型化中间表示和 Provenance 能力，以至于不再需要独立 IR？

**OQ-03 — Resource Coordination**

共享资源记账能否产生可测量收益，同时不增加可信状态、恢复复杂度和跨 Owner 耦合？

## 9. 最终裁决

- V3 架构：DECIDED。
- Forget 形式化验证扩展：CANDIDATE。
- Memory IR：CANDIDATE。
- 共享 Runtime Resource Manager：CANDIDATE。
- 完整 Memory OS Kernel：REJECTED。
- 生产实现批准：NOT GRANTED。
- 生产安全认证：NOT ESTABLISHED。

**结论：保留 V3，验证有限范围的改进，在取得 Owner 批准之前，不得将研究候选提升为规范性架构。**
