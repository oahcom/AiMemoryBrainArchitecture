---
document_metadata:
  domain: memory-brain
  role: work-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Verified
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

# Authoritative Forget Fence vs Cognitive Decay & Consolidation

## 双轨遗忘机制的架构分离与领域状态收敛建议

**Steward:** Architecture Governance  
**Domain:** memory-domain  
**Decision Status:** Draft  
**Document Type:** Architecture Research & Convergence Proposal

---

## 1. Executive Summary

### 1.1 核心问题

记忆系统中的「遗忘」并不是一种统一的生命周期操作。

至少存在两种在业务目的、授权来源、数据生命周期和安全保证方面完全不同的行为：

1. **Authoritative Forget（权威安全遗忘）**

   因用户明确撤回授权、安全策略、合规义务或其他具有权威性的删除指令，要求系统停止使用指定记忆，并最终删除或使相关内容不可恢复。

2. **Cognitive Decay & Consolidation（认知自然衰减与归纳合并）**

   因记忆使用频率、时间、上下文相关性和认知价值发生变化，对记忆进行降权、归档、归纳和结构转换，以改善长期记忆的组织效率。

两者虽然都可能导致某条 Episodic Memory 不再出现在正常检索结果中，但它们具有完全不同的语义：

- Authoritative Forget 表示数据继续存在或被重新生成都是被禁止的。
- Cognitive Decay 表示数据仍然合法存在，只是不再具有较高的当前检索优先级。

因此，不能将两者统一实现为一个含义模糊的 `forgotten`、`inactive` 或 `deleted` 状态。

### 1.2 核心架构裁决建议

建议在 AMBA 中确立以下架构原则：

**L2 权威存储必须严格分离安全合规遗忘与认知自然衰减。**

| 维度 | Authoritative Forget | Cognitive Decay |
|---|---|---|
| 目的 | 安全、隐私、合规与授权撤销 | 认知优化与记忆组织 |
| 权威来源 | 用户授权、治理策略、安全控制 | activation-policy-engine |
| 语义 | 永久禁止继续使用及复活 | 降低当前使用优先级 |
| 是否触发 Forget Fence | 必须 | 绝不 |
| 物理删除 | 按适用策略执行 | 不执行 |
| 原始事件保留 | 按删除义务处理 | 保留 |
| 派生记忆处理 | 沿 provenance 传播吊销 | 按归纳策略重新组织 |
| 历史溯源 | 保留允许保留的最小审计证据 | 保留 event-store 因果链 |
| 恢复机制 | 不允许普通流程恢复 | 可以重新激活 |
| 主要控制组件 | Forget / Revocation Governance | activation-policy-engine |

最终形成两条独立生命周期：

```text
                    L2 Memory Domain
                           |
              +------------+------------+
              |                         |
              v                         v
     Authoritative Forget       Cognitive Lifecycle
              |                         |
       Forget Fence             Activation Policy
              |                         |
       Revocation Closure        Decay / Consolidation
              |                         |
       Physical Erasure           Semantic Derivation
              |                         |
       Non-Resurrection            Episodic Archive
              |                         |
              v                         v
       Revoked Permanently        Re-activatable Memory
```

两条生命周期可以相互作用，但不得互相替代。

---

## 2. 为什么必须在 L2 权威存储层分离

### 2.1 L2 的职责不是简单保存记忆

L2 是记忆领域的权威状态边界。

它需要回答的不只是：

- 一条记忆是否存在？
- 一条记忆是否可检索？
- 一条记忆是否具有较高权重？

还必须回答：

- 谁授权这条记忆继续存在？
- 哪些来源支持这条记忆？
- 这条记忆是否已经被安全或合规策略吊销？
- 是否允许从历史事件重新构建它？
- 它的派生记忆是否仍然具有合法来源？
- 是否可以在未来重新激活？

因此，L2 必须能够区分：

**不值得优先使用的记忆**与**已经不允许继续存在的记忆**。

这是两种不同的权威状态。

如果 L2 仅使用一个 `active/inactive/deleted` 生命周期字段，就容易将认知优化操作错误地解释为安全删除，或者反过来将已经吊销的内容当成普通归档数据。

### 2.2 Authoritative Forget 是权限和安全边界

Authoritative Forget 不是普通的记忆管理操作。

它意味着系统收到了具有权威性的撤销指令，指定的数据或数据依赖关系不再允许被正常使用。

例如：

- 用户要求删除一段个人信息。
- 用户撤回某项记忆的保存授权。
- 某条记忆被判定为违反数据保留政策。
- 上游权威来源撤销了某条记忆的使用许可。
- 安全治理要求撤销某个记忆范围及其派生结果。

这些操作不能依赖记忆激活度、检索频率或语义相似度进行判断。

一旦 Forget Fence 生效：

1. 相关内容必须立即退出正常读取路径。
2. 所有已知派生内容必须进入吊销传播流程。
3. 新的归纳、索引构建和异步处理必须遵守撤销状态。
4. 物理删除、加密擦除或适用的不可恢复处理必须按照治理策略执行。
5. 任何历史回放、备份恢复或重新同步都不能使被禁止的内容重新进入有效记忆。

这里需要区分两个完成条件：

- **Logical Revocation:** 已经无法通过系统正常读取路径访问。
- **Physical Erasure:** 适用范围内的数据已经删除或达到经定义的不可恢复条件。

Logical Revocation 必须先于后台物理清理完成。

不能因为物理清理尚未完成，就允许被撤销内容继续参与检索。

### 2.3 Cognitive Decay 是认知价值调整

认知自然衰减处理的是记忆价值随时间和使用情况发生的变化。

一条记忆可能：

- 在短时间内被频繁使用；
- 随后逐渐失去当前上下文相关性；
- 与其他相似事件形成重复模式；
- 被提炼为更稳定的语义知识；
- 最终不再需要以原始高权重 Episodic 形式参与常规检索。

这并不意味着原始事件不再具有合法存在价值。

例如：

```text
Episodic Memory:

2026-10-03:
用户连续三次要求生成 Markdown 架构文档。

2026-10-07:
用户再次要求生成结构化架构文档。

2026-10-11:
用户继续采用相同的文档组织方式。
```

经过归纳后，可以形成：

```text
Semantic Fact-Claim:

用户在架构协作任务中倾向于使用结构化、
可直接提交仓库的 Markdown 文档。
```

此时：

- Semantic Fact-Claim 成为主要检索对象。
- 原始 Episodic Memory 降低激活权重。
- 原始事件进入归档状态。
- 原始事件的时间、来源和因果关系继续保留。
- 后续可以根据上下文重新激活原始事件。

这是认知结构优化，而不是数据删除。

### 2.4 两者混淆产生的四类系统风险

| 风险 | 混淆方式 | 结果 |
|---|---|---|
| 误删除 | 将低激活度视为删除条件 | 合法历史数据被错误清除 |
| 违规复活 | 将安全吊销视为普通归档 | 已撤销信息重新进入检索 |
| 溯源丢失 | 归纳后删除全部原始事件 | 无法解释语义结论的来源 |
| 归纳污染 | 忽略被撤销来源的派生依赖 | 非法信息以新语义记忆形式继续存在 |

这四类风险说明：两种机制不能共享同一个生命周期转换接口。

---

## 3. 双轨架构模型

### 3.1 Track A：Authoritative Forget

建议将 Authoritative Forget 定义为具有最高优先级的记忆撤销机制。

```text
Forget Request
      |
      v
Authority Validation
      |
      v
Scope Resolution
      |
      v
Forget Fence
      |
      +-----------------------+
      |                       |
      v                       v
Read-path Denial       Derivation Traversal
      |                       |
      |                       v
      |                Revocation Closure
      |                       |
      +-----------+-----------+
                  |
                  v
          Physical Erasure
                  |
                  v
         Non-Resurrection
                  |
                  v
         Completion Evidence
```

#### 3.1.1 Authority Validation

必须验证撤销请求的权威性。

至少区分：

- User-authorized forget。
- Policy-mandated forget。
- Security-initiated revocation。
- Upstream authority revocation。

不能允许普通认知组件直接创建具有安全删除效力的 Forget Fence。

#### 3.1.2 Scope Resolution

撤销范围不能只依赖单条记忆 ID。

必须支持：

- Memory ID。
- Source Event ID。
- Source Principal。
- Memory Collection。
- Source Generation。
- 明确授权范围。
- 与指定来源存在派生关系的记忆集合。

范围解析需要考虑一条语义记忆可能由多个 Episodic 来源共同构成。

#### 3.1.3 Forget Fence

Forget Fence 是本轨道的核心安全机制。

建议将其定义为：

> 一种由权威撤销事件建立的、具有持久性和单调性的禁止使用屏障，用于阻止被撤销来源及其受影响派生内容重新进入有效记忆系统。

Forget Fence 必须具有以下特征：

1. 持久化。
2. 幂等。
3. 可按来源和作用域查询。
4. 对所有正常读取路径生效。
5. 对异步任务和派生任务生效。
6. 对事件回放、索引重建和备份恢复生效。
7. 不允许普通认知操作撤销。

特别需要注意：

**Forget Fence 不能只存在于应用层的一个布尔字段中。**

它必须位于所有记忆读取和派生操作都能够检查的权威控制边界。

#### 3.1.4 Revocation Closure

撤销传播必须沿着记忆派生关系进行，而不是只删除原始记录。

例如：

```text
Source Event E1
      |
      v
Episodic Memory M1
      |
      v
Consolidation Job C1
      |
      v
Semantic Fact S1
      |
      +----------+
      |          |
      v          v
Embedding V1   Graph Edge G1
      |
      v
Retrieval Cache R1
```

如果 E1 被权威撤销，系统必须识别整个派生闭包。

处理结果至少包括：

- M1：撤销。
- C1：取消或标记为失效。
- S1：重新评估其来源合法性。
- V1：删除或重建。
- G1：删除或重新计算。
- R1：失效。
- 其他缓存、导出和副本：按照相应保留策略处理。

需要特别区分：

如果 S1 同时依赖 E1 和其他独立合法来源，不能简单地因为 E1 被撤销就永久删除整个 S1。

正确处理方式是：

1. 撤销 E1 对 S1 的贡献。
2. 检查其他来源是否仍然独立支持 S1。
3. 在可验证的情况下重新归纳。
4. 生成具有新 provenance 的语义记忆。
5. 否则撤销整个 S1。

但如果语义内容本身仍然包含已经被禁止保留的信息，即使存在其他来源，也不能仅凭来源数量保留它。必须同时进行内容级合规判断。

### 3.2 Track B：Cognitive Decay & Consolidation

本轨道由 `activation-policy-engine` 驱动。

其职责是根据记忆的认知价值，调整激活程度并推动记忆结构优化。

```text
Episodic Memories
       |
       v
Activation Evaluation
       |
       v
Decay Policy
       |
       +--------------------+
       |                    |
       v                    v
Low Activation        High Relevance
       |                    |
       v                    v
Archive Candidate     Active Retrieval
       |
       v
Pattern Detection
       |
       v
Consolidation
       |
       v
Semantic Fact-Claim
       |
       v
Provenance Linking
       |
       v
Original Episodic Archive
```

#### 3.2.1 Activation Evaluation

建议综合考虑：

- 最近一次激活时间。
- 历史使用频率。
- 使用频率的时间衰减。
- 当前上下文相关性。
- 记忆稳定性。
- 重复内容程度。
- 语义归纳价值。
- 来源可信度。
- 记忆所属类别及其保留策略。

激活度仅决定认知使用优先级。

不得将激活度直接解释为数据保留授权。

#### 3.2.2 Cognitive Decay

认知衰减应当是可逆的权重调整。

例如：

```text
activation_score = f(
    recency,
    frequency,
    relevance,
    stability,
    context_match
)
```

可以采用时间衰减模型作为初始实现：

```text
decayed_activation =
    initial_activation * exp(-lambda * elapsed_time)
```

其中：

- `initial_activation`：初始激活权重。
- `lambda`：衰减系数。
- `elapsed_time`：距离最近一次有效激活的时间。

实际策略应允许不同记忆类别具有不同衰减参数。

例如，长期稳定的语义事实不应与临时情景记忆使用完全相同的衰减策略。

无论采用何种计算模型，都必须满足：

```text
Cognitive Decay != Authoritative Forget
```

#### 3.2.3 Consolidation

Consolidation 将多个具有共同模式的情景记忆提炼为更稳定的语义记忆。

建议遵循以下步骤：

1. 选择具有足够相关性和来源合法性的 Episodic 候选。
2. 建立候选之间的关系。
3. 识别重复模式与稳定事实。
4. 生成 Semantic Fact-Claim。
5. 建立 Semantic Memory 到 Episodic Sources 的 provenance。
6. 验证生成内容没有超出来源支持范围。
7. 将原始 Episodic Memory 降权或归档。

必须强调：

**Consolidation 不能被实现为删除原始来源的替代操作。**

原始事件的因果溯源仍然属于系统的长期治理能力。

---

## 4. 双轨交互边界与核心不变量

本节是整个设计中最重要的约束。

### 4.1 不变量一：Forget Fence 具有最高优先级

当一条记忆已经进入权威撤销范围时：

- Activation Policy 不得重新激活它。
- Consolidation 不得继续使用它。
- Archive 不得使它脱离撤销范围。
- Retrieval 不得返回它。
- Event Replay 不得重新创建有效副本。
- Backup Restore 不得使它重新生效。

统一规则：

```text
Authoritative Revocation
    overrides
Cognitive Lifecycle State
```

Forget Fence 不应通过普通状态转换删除。

只有经过独立授权、明确证明适用条件已变化的治理流程，才能处理撤销记录本身；普通记忆生命周期不能解除它。

### 4.2 不变量二：归档不构成安全隔离

归档只是认知状态。

它不代表：

- 取消来源依赖。
- 退出安全撤销范围。
- 获得永久保留豁免。
- 脱离 Forget Fence 检查。

例如：

```text
Episodic E1
    |
    v
Archived E1
    |
    v
Semantic S1
```

如果 E1 在归档后收到权威遗忘请求：

```text
Forget E1
    |
    v
Forget Fence
    |
    +---- Archived E1
    |
    +---- Semantic S1
    |
    +---- Embeddings
    |
    +---- Indexes
    |
    +---- Caches
```

因此，Forget Fence 必须穿透归档层，按照 provenance 传播到所有受影响派生内容。

不能因为某条记忆已经不参与正常检索，就跳过它的撤销处理。

### 4.3 不变量三：认知降权绝不触发物理擦除

以下操作必须被视为纯认知生命周期操作：

- 降低 activation score。
- 降低 retrieval priority。
- 移入 archived collection。
- Consolidation。
- Semantic replacement。
- Episodic deduplication。
- 基于时间的衰减。
- 暂时停止主动检索。

它们不得直接调用：

- Forget Fence creation。
- Authoritative revocation。
- Physical erasure。
- Key destruction。
- Compliance deletion workflow。

如果某项认知优化需要释放存储空间，应使用独立的、经过保留策略验证的存储压缩或非权威副本清理机制。

不能借助认知归档绕过安全删除流程。

### 4.4 不变量四：派生记忆必须保留来源可追踪性

任何 Consolidation 结果必须能够回答：

- 它由哪些 Episodic Memory 派生？
- 原始来源对应哪些 Event ID？
- 使用了什么归纳策略？
- 归纳发生在什么时间？
- 归纳时使用了哪个策略版本？
- 来源后来是否被撤销？
- 当前 Semantic Fact-Claim 是否仍然具有有效支持？

建议将来源依赖建模为有向派生图：

```text
Source Event
     |
     v
Episodic Memory
     |
     v
Consolidation Operation
     |
     v
Semantic Fact-Claim
     |
     +------> Embedding
     |
     +------> Knowledge Graph
     |
     +------> Retrieval Projection
```

其中，所有派生节点都应保留可供撤销传播使用的来源标识。

不应仅依赖自然语言描述或相似度搜索来推断来源关系。

### 4.5 不变量五：Event Store 的因果保留不等于内容永久保留

这里存在一个需要特别谨慎处理的问题。

Cognitive Decay 要求保留 `event-store` 因果溯源。

Authoritative Forget 则可能要求删除事件中的受保护内容。

两者并不矛盾。

建议将事件拆分为：

```text
Event Envelope
    |
    +---- Event ID
    +---- Causal Reference
    +---- Event Type
    +---- Sequence / Version
    +---- Non-sensitive Metadata
    |
    v
Protected Event Payload
    |
    +---- Sensitive Content
    +---- Personal Data
    +---- Source Material
```

发生权威遗忘时：

- 可以在政策允许的情况下保留不包含被禁止内容的事件信封。
- 需要删除的 payload 必须被物理删除或通过适用的加密擦除机制变得不可恢复。
- 必须清除或处理所有包含相同受保护内容的派生副本。
- 因果关系标识本身也需要接受隐私和保留策略审查。

不能因为 event-store 具有 append-only 特性，就将敏感内容永久保存在其中。

同样，不能为了满足删除要求而无条件破坏所有事件关系，导致合法的系统级因果审计完全丢失。

保留内容必须满足独立的授权和保留依据。

---

## 5. 领域状态机收敛建议

### 5.1 不建议使用单一生命周期枚举

不推荐：

```text
ACTIVE
INACTIVE
ARCHIVED
FORGOTTEN
DELETED
```

原因：

该设计将不同维度的状态混合在同一个字段中。

例如：

- `ARCHIVED` 表示认知状态。
- `FORGOTTEN` 表示权威撤销状态。
- `DELETED` 表示物理存储结果。
- `INACTIVE` 可能表示检索权重不足，也可能表示访问被禁止。

单一枚举难以表达这些状态之间的组合关系。

### 5.2 建议采用正交状态维度

建议将记忆状态拆分为三个相互独立的维度。

#### A. Cognitive Lifecycle

```text
ACTIVE
    |
    v
DECAYING
    |
    v
ARCHIVED
    |
    +----> REACTIVATED
    |
    +----> CONSOLIDATED
```

语义：

| 状态 | 说明 |
|---|---|
| ACTIVE | 当前参与正常认知检索 |
| DECAYING | 激活权重正在下降 |
| ARCHIVED | 已归档，默认不参与高优先级检索 |
| REACTIVATED | 根据新上下文重新激活 |
| CONSOLIDATED | 已被归纳处理，原始来源仍然保留 |

`CONSOLIDATED` 不应被解释为原始数据已删除。

如果原始记忆同时进入归档状态，应通过独立的 cognitive lifecycle 字段表达，或者将 `CONSOLIDATED` 作为归纳关系而不是生命周期状态。

#### B. Authority / Revocation Lifecycle

```text
PERMITTED
    |
    v
REVOCATION_PENDING
    |
    v
FENCED
    |
    v
ERASURE_PENDING
    |
    v
ERASURE_VERIFIED
```

建议语义：

| 状态 | 说明 |
|---|---|
| PERMITTED | 当前没有有效撤销约束 |
| REVOCATION_PENDING | 已收到请求，正在验证权威性及范围 |
| FENCED | Forget Fence 已建立，禁止继续使用 |
| ERASURE_PENDING | 正在处理所有存储及派生副本 |
| ERASURE_VERIFIED | 已在声明的系统边界内验证删除完成 |

注意：

`REVOCATION_PENDING` 不代表已完成权威撤销。对于尚未完成验证的请求，应根据风险策略决定是否采取临时隔离措施。

对于已确认的撤销，必须先建立有效读取屏障，再进行后台清理。

#### C. Storage Lifecycle

```text
PRESENT
    |
    v
PURGE_PENDING
    |
    v
PURGED
```

该维度只描述存储处理情况，不代表认知价值或授权状态。

例如：

```text
cognitive_state = ARCHIVED
authority_state = FENCED
storage_state = PURGE_PENDING
```

这是完全合理的状态组合。

它表示：

一条已经归档的记忆被权威撤销，目前已禁止读取，但物理清理尚未完成。

### 5.3 状态优先级

建议建立如下优先级：

```text
Authoritative Revocation
          >
Cognitive Lifecycle
          >
Retrieval Optimization
```

其中：

- 权威撤销决定是否允许存在和使用。
- 认知生命周期决定合法记忆如何组织。
- 检索优化决定合法记忆如何排序。

三个维度不能相互覆盖。

---

## 6. L2 存储字段收敛建议

以下是建议的逻辑字段模型，不代表已经核实 AMBA 当前数据库结构。

### 6.1 Memory Record

| 字段 | 类型建议 | 作用 |
|---|---|---|
| `memory_id` | UUID | 记忆唯一标识 |
| `memory_type` | Enum | EPISODIC / SEMANTIC |
| `cognitive_state` | Enum | 认知生命周期 |
| `activation_score` | Float | 当前激活权重 |
| `last_activated_at` | Timestamp | 最近激活时间 |
| `activation_policy_version` | String | 激活策略版本 |
| `authority_state` | Enum | 权威授权与撤销状态 |
| `storage_state` | Enum | 物理存储状态 |
| `source_event_ids` | Collection | 原始来源事件 |
| `derivation_ids` | Collection | 派生关系 |
| `created_at` | Timestamp | 创建时间 |
| `updated_at` | Timestamp | 最近更新时间 |

注意：

`source_event_ids` 可以作为便于查询的投影，但不能替代权威的派生关系记录。

### 6.2 Forget Fence Record

建议独立保存 Forget Fence。

| 字段 | 类型建议 | 作用 |
|---|---|---|
| `fence_id` | UUID | Fence 唯一标识 |
| `forget_request_id` | UUID | 原始撤销请求 |
| `authority_type` | Enum | 撤销权威类型 |
| `authority_reference` | String | 授权或治理依据引用 |
| `scope_type` | Enum | 撤销范围类型 |
| `scope_id` | String | 目标范围 |
| `source_generation` | Integer | 被撤销的来源代次 |
| `fence_generation` | Integer | 单调递增的撤销代次 |
| `reason_code` | Enum | 撤销原因分类 |
| `created_at` | Timestamp | Fence 建立时间 |
| `propagation_state` | Enum | 传播处理状态 |
| `completion_state` | Enum | 删除完成状态 |
| `verified_at` | Timestamp | 验证完成时间 |

建议：

Forget Fence 应具有独立于 Memory Record 的生命周期。

不能在 Memory Record 被物理删除时，同时删除防止未来重新生成该记录所必需的撤销信息。

但是，Fence 本身不得包含被禁止保留的原始敏感内容。

### 6.3 Derivation Provenance Record

建议建立独立的派生关系模型。

| 字段 | 类型建议 | 作用 |
|---|---|---|
| `derivation_id` | UUID | 派生操作标识 |
| `parent_memory_id` | UUID | 上游来源记忆 |
| `parent_event_id` | UUID | 原始事件引用 |
| `child_memory_id` | UUID | 派生记忆 |
| `derivation_type` | Enum | CONSOLIDATION / EXTRACTION / SUMMARY |
| `transformation_version` | String | 转换策略版本 |
| `created_at` | Timestamp | 派生时间 |
| `dependency_state` | Enum | 依赖有效性 |
| `source_generation` | Integer | 来源代次 |

对于多来源归纳：

```text
E1 ----+
       |
E2 ----+----> Semantic S1
       |
E3 ----+
```

必须保留每一个来源的独立依赖关系。

当 E1 被撤销时，系统才有能力判断 E2 和 E3 是否仍足以支持 S1。

### 6.4 Event Store Record

建议区分：

| 字段 | 作用 |
|---|---|
| `event_id` | 事件标识 |
| `causation_id` | 直接因果来源 |
| `correlation_id` | 业务关联标识 |
| `event_type` | 事件类型 |
| `payload_reference` | 受保护 payload 引用 |
| `payload_generation` | payload 代次 |
| `payload_retention_state` | payload 保留状态 |
| `occurred_at` | 事件发生时间 |
| `recorded_at` | 系统记录时间 |

特别建议：

event-store 的事件因果关系与事件内容应具有不同的删除语义。

如果系统使用内容寻址、哈希或事件签名，需要评估其是否会保留敏感信息的可识别性或可验证性。

不能默认哈希值天然不属于需要治理的数据。

---

## 7. activation-policy-engine 的职责边界

### 7.1 应负责的工作

`activation-policy-engine` 应当负责：

1. 计算记忆激活权重。
2. 执行认知衰减策略。
3. 识别重复或高度相关的 Episodic Memory。
4. 生成 Consolidation 候选。
5. 调度语义归纳。
6. 管理归档和重新激活。
7. 更新认知生命周期状态。
8. 生成认知优化事件。

### 7.2 不应负责的工作

不得直接负责：

1. 创建 Authoritative Forget Fence。
2. 判定用户删除请求的最终合法性。
3. 执行合规授权撤销。
4. 直接销毁加密密钥。
5. 绕过权威存储执行物理擦除。
6. 删除来源事件以替代认知归纳。
7. 修改已经建立的 Forget Fence。
8. 将认知归档解释为永久禁止读取。

建议采用明确的接口分离：

```text
activation-policy-engine
          |
          v
Cognitive Lifecycle API
          |
          v
L2 Memory Authority
```

与：

```text
Forget Governance
          |
          v
Forget Fence API
          |
          v
L2 Memory Authority
```

两个接口不能共享具有隐式删除副作用的状态更新操作。

### 7.3 归纳前的权威状态检查

每次 Consolidation 开始前，应检查：

- 来源记忆是否允许使用。
- 来源事件是否存在有效 Forget Fence。
- 来源代次是否仍然有效。
- 是否存在未完成的撤销请求。
- 参与归纳的其他来源是否具有独立授权。

在提交归纳结果时，必须再次检查。

这是为了处理以下竞态：

```text
T1: Consolidation reads E1
T2: Forget Fence is established for E1
T3: Consolidation generates S1
T4: Consolidation attempts to commit S1
```

如果只在 T1 检查一次，就可能在 T2 之后生成新的受撤销内容。

因此，建议采用提交时重新验证或基于 generation 的条件提交机制。

例如：

```text
commit_allowed =
    all_sources_authorized
    AND source_generations_unchanged
    AND no_applicable_forget_fence
```

如果条件不满足：

```text
ConsolidationResult = REJECTED
```

不得将结果写入有效语义记忆。

---

## 8. 非复活机制：从单点删除升级为全链路治理

### 8.1 为什么删除原始记录还不够

现代记忆系统可能同时存在：

- L2 权威记忆。
- Event Store。
- Semantic Memory。
- Embedding Store。
- Vector Index。
- Knowledge Graph。
- Retrieval Cache。
- Background Job。
- Snapshot。
- Backup。
- 外部同步副本。

因此：

```text
DELETE(memory_id)
```

并不等于：

```text
FORGET(memory_id)
```

如果原始内容已经被总结、向量化或复制到其他存储，仅删除原始记录不能阻止其继续被使用。

2026 年的 IETF Agent Memory Erasure 草案特别强调了派生记忆来源传播、非复活和跨存储处理问题，可以作为这一设计的直接参考。

### 8.2 建议建立 Non-Resurrection Registry

Forget Fence 应当具有能够跨存储和任务生命周期查询的权威撤销注册表。

建议支持：

```text
is_revoked(source_id, generation)
is_revoked(memory_id)
is_revoked(scope_id)
is_derivation_allowed(source_set)
```

所有可能产生新记忆的操作都必须遵守：

- Event Replay。
- Snapshot Restore。
- Consolidation。
- Embedding Rebuild。
- Index Rebuild。
- Cache Warmup。
- Background Retry。
- Cross-node Synchronization。
- Export / Import。

### 8.3 Generation Fence

仅依赖记忆 ID 可能不足以解决旧任务和新任务之间的竞争。

建议为来源维护单调递增的 generation。

示例：

```text
Source E1:
    generation = 7

Forget Fence:
    revoked_generation = 7

Old Job:
    source_generation = 7

New Job:
    source_generation = 8
```

旧任务不能继续提交依赖 generation 7 的内容。

但是 generation 8 是否允许创建，必须取决于新的独立授权是否真实存在，而不能通过简单增加版本号绕过原来的撤销范围。

Generation 的作用是识别数据代次，不是赋予重新收集或重新创建被禁止内容的权限。

### 8.4 备份恢复保护

备份恢复必须在数据重新进入服务前执行撤销状态校验。

推荐顺序：

```text
Restore Backup
      |
      v
Load Revocation Registry
      |
      v
Apply Forget Fences
      |
      v
Validate Derived Dependencies
      |
      v
Rebuild Permitted Projections
      |
      v
Enable Retrieval
```

禁止：

```text
Restore Backup
      |
      v
Enable Retrieval
      |
      v
Apply Forget Fences Later
```

否则备份可能在短时间内使已撤销内容重新暴露。

---

## 9. 并发、事务与故障恢复要求

### 9.1 Forget 与 Consolidation 并发

Forget Fence 必须具有比认知归纳更高的提交优先级。

建议以权威存储中的事务或等效一致性机制完成：

1. 校验来源 generation。
2. 检查适用 Forget Fence。
3. 创建或确认派生关系。
4. 提交派生记忆。

撤销操作必须能够使已经开始但尚未提交的派生任务失效。

### 9.2 幂等性

Forget Request 应支持幂等处理。

同一撤销请求被重复提交时：

- 不得重复生成相互矛盾的状态。
- 不得降低已有撤销代次。
- 不得重新允许已撤销来源。
- 不得因为重试而重新生成被禁止的派生内容。

### 9.3 部分失败

Forget 传播可能跨多个存储系统，无法假定一个全局数据库事务可以覆盖所有组件。

建议采用：

- 权威 Fence 先提交。
- 各存储执行独立清理任务。
- 记录每个目标的处理状态。
- 失败任务可重试。
- 重试不能撤销 Fence。
- 最终执行完成性验证。

建议区分：

```text
FENCED
PROPAGATION_PENDING
PROPAGATION_PARTIAL
ERASURE_PENDING
ERASURE_VERIFIED
```

部分失败不能被标记为删除完成。

### 9.4 事件溯源与合规审计

建议保留最小化的操作证据：

- Forget Request ID。
- 权威来源类型。
- 处理时间。
- 撤销范围标识。
- 受影响存储类别。
- 传播结果。
- 验证结果。

但是，审计日志不能成为敏感内容的第二份永久副本。

审计证据本身必须遵守适用的数据最小化、保留和访问控制要求。

---

## 10. 推荐领域事件

建议将两条轨道的领域事件明确区分。

### 10.1 Authoritative Forget Events

```text
ForgetRequested
ForgetAuthorityValidated
ForgetScopeResolved
ForgetFenceEstablished
MemoryRevocationPropagated
DerivedMemoryInvalidated
PhysicalErasureRequested
PhysicalErasureCompleted
ForgetCompletionVerified
```

这些事件描述权威撤销生命周期。

### 10.2 Cognitive Lifecycle Events

```text
MemoryActivationUpdated
MemoryDecayStarted
MemoryDecayUpdated
ConsolidationCandidateDetected
ConsolidationStarted
SemanticMemoryCreated
ProvenanceLinked
EpisodicMemoryArchived
MemoryReactivated
```

这些事件描述认知生命周期。

### 10.3 事件语义隔离

必须遵守：

```text
MemoryDecayStarted
    !=
ForgetRequested
```

```text
EpisodicMemoryArchived
    !=
ForgetFenceEstablished
```

```text
SemanticMemoryCreated
    !=
OriginalEpisodicDeleted
```

```text
PhysicalErasureCompleted
    !=
MemoryArchived
```

建议禁止通过事件名称相似性或通用生命周期事件处理器，将两类事件映射到同一删除逻辑。

---

## 11. 关键架构场景与预期行为

### Scenario A：普通情景记忆自然衰减

```text
E1: ACTIVE
    |
    v
Low Activation
    |
    v
E1: DECAYING
    |
    v
E1: ARCHIVED
```

预期：

- 不创建 Forget Fence。
- 不执行物理删除。
- 保留 event-store 因果关系。
- 允许在合法条件下重新激活。

### Scenario B：多个情景记忆归纳成语义记忆

```text
E1 ----+
       |
E2 ----+----> S1
       |
E3 ----+
```

预期：

- S1 保存来源依赖关系。
- E1、E2、E3 保持可追溯。
- Episodic 可以降低激活权重。
- 原始事件不会因归纳而自动删除。

### Scenario C：已归档情景记忆收到权威遗忘

```text
E1: ARCHIVED
    |
    v
Forget Requested
    |
    v
Forget Fence
    |
    v
E1: REVOKED
    |
    v
Derived Dependency Traversal
```

预期：

- 归档状态不影响撤销效力。
- Fence 必须穿透归档。
- 所有派生内容都必须接受撤销检查。
- 物理清理完成后，不能从历史事件恢复有效副本。

### Scenario D：语义记忆有多个来源，其中一个被撤销

```text
E1 ----+
       |
E2 ----+----> S1
       |
E3 ----+
```

E1 被撤销。

预期：

1. E1 立即进入 Fence。
2. 检查 S1 对 E1 的依赖。
3. 评估 E2、E3 是否独立支持 S1。
4. 对 S1 执行内容级合规检查。
5. 满足条件时重新生成不依赖 E1 的 S1。
6. 不满足条件时撤销 S1。
7. 清理受影响的向量、图和缓存。

### Scenario E：备份恢复后发生旧记忆复活风险

```text
Backup Snapshot
      |
      v
Restore
      |
      v
Forget Registry Check
      |
      v
Revoked Data Excluded
      |
      v
Safe Projection Rebuild
```

预期：

- 先加载撤销状态。
- 再允许数据恢复到正常读取路径。
- 不允许旧快照覆盖新的撤销状态。

### Scenario F：Consolidation 与 Forget 并发

```text
Consolidation Started
          |
          v
Read Source E1
          |
          +------ Forget Fence Established
          |
          v
Commit Validation
          |
          v
REJECTED
```

预期：

- 不能提交使用已撤销来源生成的语义结果。
- 任务重试不能绕过 Fence。
- 生成的临时内容必须进入清理流程。

---

## 12. 架构验证与测试矩阵

建议将双轨分离作为独立的架构不变量纳入回归测试。

| ID | 测试场景 | 预期结果 |
|---|---|---|
| AF-01 | 正常 Forget Request | 创建 Forget Fence |
| AF-02 | 重复 Forget Request | 幂等处理 |
| AF-03 | 删除归档记忆 | Fence 穿透归档 |
| AF-04 | 删除已有语义派生结果的来源 | 传播到派生闭包 |
| AF-05 | 多来源语义记忆 | 保留合法独立来源支持的内容 |
| AF-06 | Forget 后执行 Event Replay | 不允许复活 |
| AF-07 | Forget 后执行 Backup Restore | 不允许复活 |
| AF-08 | Forget 传播部分失败 | Fence 继续有效 |
| AF-09 | Forget 后执行 Embedding Rebuild | 排除撤销来源 |
| AF-10 | Forget 后执行 Cache Warmup | 不返回撤销内容 |
| CD-01 | 激活度自然下降 | 仅降低权重 |
| CD-02 | Episodic 归档 | 不创建 Forget Fence |
| CD-03 | Episodic Consolidation | 生成语义记忆及 provenance |
| CD-04 | 归档记忆重新激活 | 合法条件下允许 |
| CD-05 | 认知降权 | 不执行物理删除 |
| CD-06 | 重复情景记忆合并 | 保留原始因果关系 |
| CD-07 | 不同记忆类别衰减 | 应用对应策略 |
| CD-08 | 归纳结果来源不完整 | 拒绝提交或隔离 |
| IX-01 | Forget 与 Consolidation 并发 | 撤销优先 |
| IX-02 | Forget 与 Reactivation 并发 | 不允许重新激活 |
| IX-03 | 归档后收到 Forget | 正确传播 |
| IX-04 | 部分来源被撤销 | 重新评估语义记忆 |
| IX-05 | 旧 generation 任务提交 | 拒绝提交 |
| IX-06 | 旧快照覆盖撤销状态 | 必须阻止 |
| IX-07 | 撤销状态检查不可用 | Fail Closed |
| IX-08 | 派生关系缺失 | 隔离并禁止宣称删除完成 |

### 12.1 必须具备的负向测试

尤其需要验证以下条件：

```text
assert(cognitive_decay != physical_erasure);
```

```text
assert(archive != revocation_exemption);
```

```text
assert(forgotten_source != retrievable);
```

```text
assert(forgotten_source != consolidatable);
```

```text
assert(forgotten_source != replayable_as_active_memory);
```

```text
assert(derived_memory_checks_all_source_fences);
```

```text
assert(restored_snapshot_respects_current_fences);
```

这些测试应覆盖正常操作、异常恢复和并发操作，而不能仅依赖单元测试中的简单状态转换验证。

---

## 13. 外部研究与架构依据

本方案采用的设计原则与以下研究方向一致。

### 13.1 Derived-Memory Provenance Erasure and Non-Revival

IETF Internet-Draft：

[Derived-Memory Provenance Erasure, Non-Revival and Task-Preserving Context Minimization for AI Agents](https://datatracker.ietf.org/doc/draft-das-agent-memory-erasure-minimization/)

主要参考价值：

- 删除必须沿派生关系传播。
- 原始来源删除不能自动消除所有派生副本。
- 撤销应先于物理清理建立逻辑读取屏障。
- 备份、同步、异步任务和索引重建都必须遵守非复活约束。
- 多来源归纳需要区分仍然有效的独立来源。

该文档属于 Internet-Draft，不能视为已经正式发布的互联网标准。

### 13.2 Architecture and Data Model for Persistent Memory in Agentic Systems

IETF Internet-Draft：

[Architecture and Data Model for Persistent Memory in Agentic Systems](https://datatracker.ietf.org/doc/html/draft-infantado-agent-memory-architecture-00)

主要参考价值：

- Episodic、Semantic 等记忆类型需要不同的数据生命周期策略。
- Retention 应同时考虑权威存储和派生索引。
- Event Store 的保留与敏感 payload 的删除应当区分。
- Embedding、Graph、Summary 等派生状态不能脱离数据治理。

该文档同样属于草案，不构成正式标准。

### 13.3 Control, Confidentiality, and the Right to be Forgotten

Cohen 等，ACM CCS 2023。

[论文全文](https://aloni.net/wp-content/uploads/2023/10/Control-and-Confidentiality-and-RTBF-CCS-23-FINAL.pdf)

主要参考价值：

删除不能仅以某个数据库记录消失作为完成标准。

更重要的是，删除之后系统未来的行为和状态是否仍然依赖被撤销的信息。

这一思想支持本方案将 Non-Resurrection 作为权威不变量，而不是普通的数据清理任务。

### 13.4 Cryptographic Erasure on Public Ledgers

[SoK: Cryptographic Erasure on Public Ledgers](https://eprint.iacr.asia/2026/1109.pdf)

主要参考价值：

- 不可变存储与删除要求存在结构性冲突。
- 可以通过应用层数据隔离和密钥生命周期管理处理部分不可变存储问题。
- 加密擦除需要明确威胁模型和密钥销毁保证。
- 不能仅凭删除某个密钥引用，就无条件宣称数据已经不可恢复。

该研究可为 Event Store 中敏感 payload 与持久化因果信息的分离提供参考。

### 13.5 综合研究结论

上述资料共同支持三个重要结论：

1. 数据删除必须覆盖派生依赖，而不只是原始存储。
2. 逻辑撤销与物理擦除是不同的完成阶段。
3. 记忆系统需要独立管理内容授权、来源关系和认知生命周期。

本方案进一步将这三个结论落实为 AMBA 的双轨生命周期设计。

---

## 14. 最终架构收敛决策

建议将以下内容作为 AMBA 后续架构设计和实现的统一方向。

### Decision 1：确立双轨遗忘模型

L2 必须将：

- Authoritative Forget。
- Cognitive Decay & Consolidation。

定义为两种不同的领域操作。

不得通过同一个通用 `forget()` 或 `delete()` 接口隐式承载两者。

### Decision 2：Forget Fence 成为权威安全机制

Forget Fence 必须具备：

- 权威授权验证。
- 明确撤销范围。
- 持久化状态。
- 派生关系传播。
- 读取路径强制检查。
- generation 防复活机制。
- 物理删除完成验证。

它的生命周期不受 Cognitive Lifecycle 控制。

### Decision 3：activation-policy-engine 只管理认知生命周期

`activation-policy-engine` 只负责：

- 激活。
- 衰减。
- 归纳。
- 归档。
- 重新激活。

不得通过低激活度或归纳完成状态触发权威删除。

### Decision 4：Provenance 成为 L2 的核心治理能力

所有 Semantic Fact-Claim 必须具备可验证的来源关系。

多来源归纳必须支持：

- 来源独立识别。
- 来源授权验证。
- 撤销传播。
- 剩余来源重新评估。
- 归纳结果重新生成。

### Decision 5：Archive 必须接受 Forget Fence 穿透

Archived 不构成任何安全豁免。

已经归档的 Episodic Memory 收到权威遗忘请求时，必须进入正常撤销传播流程。

### Decision 6：Event Store 必须区分因果信息和受保护内容

允许在符合保留策略的条件下保留最小化因果证据。

但不能将 Event Store 的不可变性作为拒绝执行权威删除的理由。

### Decision 7：Non-Resurrection 必须覆盖整个记忆生命周期

所有可能重新创建、复制、恢复或派生记忆的操作，都必须在提交或发布前检查当前 Forget Fence。

不得仅在普通 Retrieval API 中实现删除过滤。

---

## 15. 建议的实施优先级

| 优先级 | 工作项 | 主要目标 |
|---|---|---|
| P0 | Forget Fence 权威边界 | 建立不可绕过的撤销机制 |
| P0 | 派生记忆 provenance | 确保撤销传播完整 |
| P0 | Retrieval Fail-Closed | 防止已撤销内容继续暴露 |
| P0 | Consolidation 提交校验 | 防止并发复活 |
| P1 | Cognitive Lifecycle 独立状态 | 分离衰减、归档和删除 |
| P1 | activation-policy-engine 边界 | 防止认知操作触发安全擦除 |
| P1 | Event Store Payload 分离 | 兼顾因果溯源与删除要求 |
| P1 | Generation Fence | 防止旧任务及旧快照复活 |
| P2 | 全存储 Non-Resurrection 验证 | 覆盖索引、缓存和备份 |
| P2 | 完整性与合规审计 | 验证撤销完成状态 |

P0 的目标不是先实现复杂的自然衰减算法，而是先建立不可被认知生命周期绕过的权威安全边界。

---

## 16. 最终结论

AMBA 应当将遗忘定义为两个具有不同权威来源和不同生命周期语义的领域机制。

**Authoritative Forget 解决的是：这条记忆是否还被允许存在和继续影响系统。**

它需要 Forget Fence、派生闭包传播、物理擦除和 Non-Resurrection。

**Cognitive Decay & Consolidation 解决的是：这条合法记忆是否还值得以当前形式被优先使用。**

它需要 activation-policy-engine、权重衰减、Episodic-to-Semantic 归纳和历史归档。

两者的关系不是先后关系，也不是同一个状态机中的两个阶段，而是两个正交的生命周期维度。

最终必须坚持以下架构原则：

> **Forget is an authority decision; decay is a cognitive decision.**

> **Authoritative Forget revokes the right to use and retain affected information. Cognitive Decay only changes how legitimate memories are activated, organized, and consolidated.**

> **No archived memory is exempt from a Forget Fence, and no cognitive decay operation may implicitly authorize physical erasure.**

因此，建议 AMBA 将：

- Forget Fence 作为 L2 权威安全治理能力；
- Provenance Graph 作为跨记忆派生关系的治理基础；
- activation-policy-engine 作为独立认知生命周期控制器；
- Non-Resurrection 作为覆盖事件回放、派生任务、索引、缓存和备份恢复的系统级不变量。

这构成安全合规遗忘与认知自然衰减双轨分离的最终架构收敛方向。

---

**Document Status:** Draft / Informative

**Steward:** Architecture Governance

**Decision Boundary:** L2 Memory Authority / Cognitive Lifecycle / Forget Governance

**Canonical Status:** Non-Canonical

**Normative Effect:** This document proposes architectural constraints and convergence directions. It does not independently establish implementation facts, schema compatibility, or legal compliance certification.
