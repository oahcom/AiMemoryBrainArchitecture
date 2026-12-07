
# Memory Operating System — 架构研究

- 修订轮次：M21 Round 1
- 状态：CANDIDATE / TO_VALIDATE
- 审计基线：`40afc35eb83761aa0f64dac893198bb064542a49`
- 规范依据：V3 架构冻结契约

## 1. 核心论点

现有证据不足以证明项目需要完整 Memory OS Kernel。研究应聚焦共享资源控制机制，在并发任务间分配有限的计算、检索、缓存和上下文容量。它不得拥有 Memory 身份、生命周期、Permission、Forget、Context 成员关系、Verified Read 或 Adapter Application 权威。

## 2. 主要发现

### 2.1 Retrieval 与 Activation

Retrieval 发现符合条件的候选并报告证据与完整性；Activation 决定推荐、延后、排除或要求显式 Recall 的候选。两者都不转移 Canonical Authority 或最终 Context Membership。

### 2.2 Context Budget 与 Cache Eviction

两者可共享记账原语，不可混同语义：Context Budget 限制语义覆盖；Cache Eviction 回收可丢弃投影。Context 缩减须遵循获授权的 Context 操作。Canonical Memory 不得作为普通缓存回收目标。共享 ResourceVector 可研究，统一 Eviction 状态机没有依据。

### 2.3 Working Memory 与 Residency

Working Memory 保持为 Runtime View，而非 Canonical Store。以下维度须独立：Canonical Lifecycle、Index Generation、Cache Presence、Working Set Membership、Context Membership、Adapter Application。证据不足以支持持久化全局 Residency 状态。

### 2.4 公平性与资源分配

可研究按 Principal/Task 预留、加权公平调度、最低保障、有界借用、等待老化、Deadline、Cancellation 和安全阶段回收。单一任务不得耗尽共享容量；借用容量须可回收且不违反活动领域操作。

### 2.5 权威优先级

Forget、Permission、Security、Scope 和 Authority 是独立于资源优先级的硬门禁。分配器 Grant 不是授权；资源预留不能使过期或未知的权威状态变得可用。

### 2.6 资源类别

调度可区分交互式 Recall、显式 Recall、Context Planning、后台刷新、缓存回收、Compaction 和 Maintenance。这些是调度输入，不是领域权限。

提交 MemoryResourceRequest 前，必须将调度输入规范化为 RM 的 resource_class 枚举，映射如下：

- 交互式 Recall 和显式 Recall -> interactive_recall。
- Context Planning -> context_plan。
- 后台刷新 -> background_refresh。
- 缓存回收、Compaction 和 Maintenance -> maintenance。

RM 契约仅接受以上四种 resource_class 值。未知或未映射的资源类别必须拒绝，不得静默转换为其他类别。此映射不授予领域权限，也不改变 Forget、Permission、Security、Scope 和 Authority 的独立硬门禁。

## 3. 三种架构方案

| 方案 | 描述 | 评估 |
|---|---|---|
| A | 保留 F/G 各自资源机制 | 当前架构；迁移风险最低 |
| B | 共享 Runtime Resource Manager，保留 F/G 权威 | 可 Shadow 评估的 CANDIDATE |
| C | 完整 Memory OS Kernel | 缺乏复杂度依据，REJECTED |

### 3.1 方案 A — 保留现有所有权

资源策略留在现有模块。改动最小且权威边界清晰，但相似记账或调度机制可能漂移。

### 3.2 方案 B — 共享 Resource Manager

以 Shadow 方式评估进程内、非权威机制，范围可含资源账本、分层预算、预留、准入/调度、公平性、取消及可丢弃投影回收。

### 3.3 方案 C — 完整 Kernel

完整 Kernel 增加共享状态、协调成本和故障影响范围。没有证据证明其复杂度必要，故不作为当前采用方向。

## 4. 候选资源合同

窄范围原型可评估两个概念结构。

### 4.1 MemoryResourceRequest

潜在字段：Request Identity；Principal/Scope 引用；Task Class；Deadline；Freshness Requirement；Resource Budget Vector；Minimum Reservation；Maximum Cap；Cancellation Reference；以及独立验证的 Permission/Forget 状态引用。这些字段均不构成授权。

### 4.2 ResourceDecision

结果为 Grant、Reduce、Defer 或 Reject。说明可包含 Reservation Reference、已分配资源向量、公平性理由及过期/取消条件。它不是可复用授权凭证。

## 5. 安全、故障与定量证据

### 5.1 安全规则

1. 资源分配不能覆盖 Forget 或 Permission。
2. Context 缩减遵循 Context 所有权。
3. Canonical Memory 不是普通回收目标。
4. Reservation 不得跨越使其失效的权威变化。
5. 受保护状态未知时 fail closed。
6. 管理器故障不能隐式授予无限容量。

### 5.2 故障行为

管理器不可用时，受保护任务应延后或拒绝，除非有明确批准的有界回退。F/G 须在受保护读取、Context Commit 和 Delivery 边界独立重验适用权威。Canonical Memory 与 Context 必须能独立于分配器状态恢复。

### 5.3 历史合成实验

固定种子合成实验报告：30 个任务、720 个候选、9,000-token 预算。

| 策略 | Recall | Precision | Jain 公平度 | 饥饿 |
|---|---:|---:|---:|---|
| Direct Top-K | 0.5333 | 0.4741 | 0.8325 | 1 个任务 |
| Rerank+Budget | 0.5417 | 0.2863 | 0.8141 | 无 |
| Unified RM | 0.5083 | 0.2699 | 0.8554 | 无 |

历史中位选择延迟标记为 TO_VALIDATE。Unified RM 报告值 0.324 ms 与 Direct Top-K 报告值 0.099 ms，分别与 prototype-and-benchmarks.md 中对应的 0.306 ms 和 0.095 ms 不一致。现有文档没有提供共同的实验 ID，无法证明这些数值来自同一实验，也无法确定哪组数值应作为权威结果。因此，延迟比较必须保持未验证状态。以上仅为历史合成结果，不是生产测量，也不足以支持替换现有架构。

## 6. 未决问题

**OQ-01 — 记账复用**

F/G 哪些记账职责确有重叠，而非仅术语相似？

**OQ-02 — 故障隔离**

共享分配器能否独立故障，而不削弱授权、Forget、Context 或恢复保证？

**OQ-03 — 可测量收益**

公平性或资源效率至少改善多少，才足以承担额外协调和维护成本，同时不造成不可接受的检索质量下降？

## 7. 最终建议

| 决策 | 状态 |
|---|---|
| 保留现有 F/G 权威 | DECIDED |
| Canonical Memory 不可驱逐 | DECIDED |
| 共享资源记账 | CANDIDATE |
| Shadow Mode 评估 | RECOMMENDED |
| 生产 Resource Manager | NOT APPROVED |
| 完整 Memory OS Kernel | REJECTED |

当前保留现有架构。共享机制仅可在 Shadow Mode 下，按可测量的质量、公平性、延迟和故障隔离标准评估。
