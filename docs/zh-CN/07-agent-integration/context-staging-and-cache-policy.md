---
document_metadata:
  domain: "agent-integration"
  role: "design-specification"
  steward: "USER-PRINCIPAL-DELEGATED"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "4c64bc07cbc60c46ac49ed84256101d4c891c423122842a0da35cc61f1f0cd77"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Owner 阶段/退化方向，2026-12-01"
        - "Owner C/G/H 共同设计方向审批，2026-12-02（已批准不变量；OPEN 实现细节与验证仍为 Unverified）"
        - "Issue #3144 验收标准 3 是需求来源，不构成当前版本审批证据"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "2026-12-02 Owner C/G/H 设计方向审批仅覆盖已批准不变量；当前全文版本待独立重新审签，运行时实现与供应商特定防护仍未验证。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Agent integration context staging and cache policy"
    canonical_scope_id: null
    canonical_scope_keywords:
      - "context-staging"
      - "cache-policy"
      - "degradation"
      - "applied-evidence"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "07-agent-integration/context-staging-and-cache-policy.md"
    en: "docs/en/07-agent-integration/context-staging-and-cache-policy.md"
---


# 上下文分级退化与缓存策略档位

**Context Staging and Cache Policy**

- 源规范：[规范性原文](../../../07-agent-integration/context-staging-and-cache-policy.md)
- 源版本： d507b2c0276df732b5961b41edb5ea6998a9e6f9
- 对应英文：[Context Staging and Cache Policy](../../en/07-agent-integration/context-staging-and-cache-policy.md)
<!-- bilingual-pair: ../../en/07-agent-integration/context-staging-and-cache-policy.md -->

**状态：** 稳定前缀与布局不变量为 Normative；供应商特定防护及 CCL/L0–L3 策略仍为候选；实现未验证
**所属领域：** Agent Integration
**决策依据：** Owner direction, 2026-12-01

## 1. 目的与基本原则

[CANDIDATE] 上下文注入（Context Injection）与上下文擦除（Context Erasure）是相互配合的操作。随着任务相关性、注意力需求和冷却条件发生变化，记忆的表示形态及其在活跃上下文中的存在状态可以逐级退化。这是一项拟议的生命周期设计，并非对现有实现行为的描述。

[CANDIDATE] 本设计提出四个概念性阶段，用于描述单条记忆在活跃上下文中的表示形态和存在状态：Stage 0 至 Stage 3。

[DECIDED] KV-Cache 布局 MUST 保持稳定前缀，并将请求级/时间变化信息放在其后；同时必须服从第 4 节与第 12.1 节规定的确定性上下文构建和排序规则。

[CANDIDATE] Cache Policy Tiers 提出三种运行策略：High-Cache / Low-Cost、Balanced 和 Low-Cache / High-Freedom。

[UNVERIFIED] 本文的概念状态图、Stage 迁移、缓存策略、运行阈值和操作保证均未被证明为现有运行时行为。本文不声称 Stage 已经实现。

## 2. 四级上下文退化阶梯

以下 Token 数量以同一条记忆的 Stage 0 渲染结果为基准。比例仅用于设计预算，不是实际运行测量结果，也不是供应商保证。

| Stage | 表示形态 | 预期存在状态 | 相对 Token 数量 |
|---|---|---|---:|
| S0 | 完整内容、适用证据和限定信息 | 存在于活跃上下文 | 100% |
| S1 | 主要结论和必要限定信息 | 以精简表示存在于活跃上下文 | 20–40% |
| S2 | `[mem_id:标题/标签]` 指针 | 仅保留指针 | 5–15% |
| S3 | 不再存在于活跃上下文，记忆保留在存储中 | 完全退出活跃上下文 | 0% |

[CANDIDATE] S0 保留完整渲染表示，包括适用的 Evidence References 和 Epistemic Qualifiers。

[CANDIDATE] S1 保留主要结论及必要限定条件。被省略的辅助证据细节仍然保留在权威记忆记录中。摘要不得使结论表现出超过现有证据支持程度的确定性，也不得因为减少 Token 而丢失必要语义。

[CANDIDATE] S2 只保留紧凑的记忆标识、标题和标签。展开指针必须执行显式 Retrieval，并核验返回内容的身份与来源。指针本身不等于完整记忆，也不能代替权威内容。

[CANDIDATE] S3 将记忆条目从活跃上下文移除，但不执行 Forget。底层记忆仍然保留，并继续受权威记忆存储和检索机制约束。

[OPEN] 各阶段迁移所需的注意力阈值、任务相关性评分、冷却阈值以及最低语义保真判据尚未定义。

## 3. 概念生命周期状态机与 context_version

[CANDIDATE] 以下关系仅为概念性设计图，不代表仓库中已经存在相应状态机，也不代表当前运行时支持这些迁移。

```text
S0 <-> S1 <-> S2 <-> S3
```

| 迁移 | 最低拟议条件 | 检索要求 |
|---|---|---|
| S0 → S1 | 注意力或任务相关性下降，且结论仍然充分 | 不要求新检索 |
| S1 → S0 | 任务相关性重新提高，权威完整内容可用 | 必须成功检索 |
| S1 → S2 | 详细表示已不再具有必要性 | 不要求新检索 |
| S2 → S1 | 显式请求展开指针 | 必须成功检索并核验身份 |
| S2 → S3 | 指针也不再具有保留价值 | 不要求新检索 |
| S3 → S2 | 显式检索重新发现该记忆 | 必须成功检索并核验身份 |
| S3 → S0 | 显式请求恢复完整表示 | 必须成功检索并核验权威证据 |

[CANDIDATE] 不得仅凭历史记忆标识、过期缓存条目或以前生成的快照授权 S3 → S0。必须重新取得当前权威内容，并核验适用证据。检索失败、来源不明或权威内容不可用时，不得将历史渲染结果当作完整恢复依据。

[CANDIDATE] 每次实际发生的 Stage 迁移都应具有可审计的 `operation_records` 记录。最低字段包括：条目身份、迁移前 Stage、迁移后 Stage、迁移原因、触发操作、证据或检索引用，以及产生的 `context_version`。

### 3.1 context_version 唯一递增规则

[CANDIDATE] `context_version` 使用唯一规则：只有当一个新的活跃上下文快照成功发布，并且其可观察的渲染内容、条目成员关系、顺序、放置位置或快照语义相对于当前已发布快照发生变化时，才递增一次。

| 事件 | 是否递增 | 判定规则 |
|---|---|---|
| 仅 Stage metadata 变化 | 不递增 | Stage 元数据变化，但渲染条目、顺序、位置和快照语义均未改变 |
| Stage 迁移改变渲染表示 | 递增 | 改变后的快照成功发布 |
| 发布的快照改变可观察内容或语义 | 递增 | 每次成功发布一个变化后的快照，递增一次 |
| 发布的快照与当前快照完全相同 | 不递增 | 仅重新发布相同快照不构成变化 |
| 实际 placement change | 递增 | 条目的实际放置位置或最终顺序发生变化，即使渲染文字相同 |
| 提出位置变化但没有改变最终顺序 | 不递增 | 实际发布的快照保持等价 |
| 仅更新内部生命周期观察 | 不递增 | 没有可观察的快照变化 |

[CANDIDATE] `context_version` 必须在成功发布时分配，而不是在提出迁移请求或构造快照时提前分配。多个内部修改如果被合并到同一次快照发布中，只递增一次，不按内部修改数量分别递增。

该规则同时覆盖以下三种容易混淆的情况：

1. **Stage-only metadata 变化：** 如果只修改 Stage 状态字段，而没有改变最终渲染内容、成员关系、位置或快照语义，则不递增。
2. **Snapshot publication：** 如果发布的新快照与当前已发布快照存在可观察差异，则恰好递增一次；如果完全相同，则不递增。
3. **Placement change：** 如果实际位置或排序发生变化，则即使每个条目的渲染文本都没有变化，也必须递增。仅提出 placement change、但最终排序没有变化，则不递增。

[OPEN] 快照原子发布、并发发布者协调、版本持久化，以及与 ForgetFence currentness 的关系仍需要独立的实现契约。

## 4. 与仓库既有 Tier 系统的关系

Stage 是新增的概念维度，与仓库已有的两套 Tier 系统正交。三者不得合并，也不得因为编号相似而推导映射关系。

| 维度 | 状态 | 主要职责 |
|---|---|---|
| `ContextTier P0..P3` | 已有 | 上下文放置和排序 |
| `CapabilityTier Tier1..3` | 已有 | Adapter 交付、证明和对账保证 |
| Stage 0..3 | 拟议设计 | 记忆表示形态和活跃上下文存在状态 |

[CANDIDATE] Stage 不得修改、替代或隐式推导 `ContextTier` 与 `CapabilityTier`。仅发生 Stage 迁移，不能自动提升或降低条目的 ContextTier，也不能改变 Adapter 的 CapabilityTier。

**仓库既有事实：**

- `crates/memory-context/src/lib.rs:63`：存在 `ContextTier { P0, P1, P2, P3 }`。
- `crates/memory-context/src/lib.rs:1560`：`build_context` 的排序规则为 tier 升序、priority 降序、entry_id 升序。
- `crates/memory-context/src/lib.rs:71`：`ContextCandidate` 当前没有明确的 Stage 或 lifetime 字段。
- `crates/memory-context/src/lib.rs:169-202`：已有 `ContextSnapshot`、`ChangeSetDelta`、`EntryExpiry` 和 `ContextAcknowledgements` 等快照与对账结构。
- 当前 crate 没有 Compaction 类型。
- `06-memory-context/context-edit-operations.md`：Compact 不等于 canonical consolidation；Remove 不等于 Forget；保真度仍需验证。
- `06-memory-context/context-budget-and-sufficiency.md`：已有 per-tier reserved capacity、protected entries、P0–P2 放置、P3 延后、冗余清理和 Insufficient 语义。
- `07-agent-integration/adapter-capability-tiers.md`：已有 Adapter 能力保证、状态机及尚未解决的 wire-level 问题。
- `07-agent-integration/applied-evidence-contract.md`：已有 AppliedAttestation、Verification rules，以及候选 delivery-side ForgetFence currentness carrier。

[CANDIDATE] Stage 负责选择条目参与上下文构建时拟采用的表示形态，不负责决定最终排序和放置位置。

[DECIDED] Context 条目 MUST 保留 `06-memory-context/context-versioning.md` 定义的完整 Context Snapshot 权威提交顺序；缓存层 MUST NOT 派生第二套排序规则。

```text
tier 升序 → priority 降序 → entry_id 升序
```

这条规则是实际上下文构建的排序依据。Stage 的精简表示不能改变上述排序规则，Cache Policy Tiers 也不能通过固定缓存前缀绕过该规则。

[DECIDED] KV-Cache 前缀构建 MUST 以完整 Snapshot 顺序为基础。缓存机制 MUST NOT 为制造可复用前缀而固定、重排、提升、降低或以其他方式移动 Context 条目。

[DECIDED] 缓存边界 MAY 仅识别该权威提交顺序中保持不变的前缀；MUST NOT 覆盖 Snapshot 成员关系、条目位置或规范序列化。

[CANDIDATE] CapabilityTier 决定 Adapter 可以对交付和对账提供什么保证，不决定记忆自身处于哪个 Stage。

## 5. Cache Policy Tiers 与操作边界

三种 Cache Policy Tiers 分别定义缓存前缀保护程度与上下文修改自由度，但所有策略都必须服从第 4 节的实际构建规则和第 8 节的预算约束。

| 策略 | 主要目标 | 前缀规则 | 修改自由度 |
|---|---|---|---|
| High-Cache / Low-Cost | 最大化已有前缀复用 | 保护已建立的稳定前缀 | 仅尾部修改 |
| Balanced | 平衡前缀复用与上下文新鲜度 | 条件允许时保留稳定前缀 | 有控制的修改 |
| Low-Cache / High-Freedom | 优先保证当前正确性 | 允许牺牲缓存命中 | 较大范围的受控修改 |

### 5.1 操作边界矩阵

以下矩阵是拟议的策略边界。任何操作均不能绕过 `build_context` 的排序规则、现有 placement 约束或 protected-entry 规则。

| 操作 | High-Cache / Low-Cost | Balanced | Low-Cache / High-Freedom |
|---|---|---|---|
| 追加尾部 | 允许 | 允许 | 允许 |
| 尾部轮替 | 仅允许尾部 | 有条件允许 | 允许 |
| 原位替换 | 仅允许修改受保护前缀之外的内容 | 有条件允许 | 必须使用版本化快照 |
| 跨区移动 | 仅允许在受保护前缀之外操作 | 有条件允许 | 仍须遵守 build_context |
| 精细重排 | 不允许修改受保护前缀 | 有条件允许，仍须服从实际排序 | 不得绕过实际排序规则 |
| 中段删除 | 禁止删除受保护前缀内部条目 | 有条件允许 | 仍须服从预算规则 |
| Compaction / 表示改写 | 仅限前缀之外或建立新边界 | 保留必要证据 | 必须保留来源并版本化 |
| S3 退场 | 仅允许尾部退场 | 必须发布版本化快照 | 必须发布版本化快照 |

[CANDIDATE] High-Cache / Low-Cost 禁止对受保护缓存前缀内部的条目执行位置降级和中段删除。

[CANDIDATE] 如果某条记忆需要退化，不得为了维持或制造缓存前缀而静默地跨越其他条目移动它。只有通过现有上下文构建和放置规则允许的布局操作，才可以改变其最终位置。

[CANDIDATE] Balanced 允许在准确性或新鲜度收益足以抵消预期缓存成本时使缓存前缀失效。修改必须明确记录，并按第 3.1 节的规则处理 `context_version`。

[CANDIDATE] Low-Cache / High-Freedom 允许更大的缓存修改自由度，但不代表可以绕过 `build_context`、protected-entry 或上下文预算约束。

[OPEN] 供应商特定的缓存边界、前缀身份判定、相等性定义和失效成本统计尚未规范。

[UNVERIFIED] 本文不声称运行时已经存在缓存边界识别或前缀保护机制。

## 6. 缓存经济模型与失效成本

定义：

- `H`：相关缓存前缀成功复用的概率。
- `r`：缓存前缀读取成本倍率。
- `w`：未命中后重新写入前缀的成本倍率。
- `B`：每个 Token 的基础输入成本。
- `P`：受影响缓存前缀经过渲染后的 Token 数量。

[CANDIDATE] 期望归一化前缀成本：

```text
C/B = H·r + (1-H)·w
```

对于指定 Anthropic 5-minute cache 档位的成本假设：

```text
r = 0.1
w = 1.25

C/B = 0.1H + 1.25(1-H)
```

[CANDIDATE] 一次缓存前缀失配的近似成本：

```text
MismatchCost ≈ P × 1.25 × B
```

[TO_VALIDATE] 上述系数仅为指定 Anthropic 5-minute cache 档位的定价假设，不是所有供应商的通用保证，也不能直接外推到其他缓存周期或定价方案。

[CANDIDATE] 该模型只计算缓存前缀 Token 的成本，不包括动态尾部 Token、模型输出 Token 和其他无关供应商费用。

[CANDIDATE] Cache Policy Tiers 的选择应同时考虑预期前缀复用概率，以及一次失配实际影响的 Token 数量和成本，不得只把缓存命中率作为孤立优化指标。

[OPEN] H 的实际测量窗口、估算方法以及不同策略档位的选择阈值尚未明确。

## 7. Stage 3 退场后的低 Token 召回

[CANDIDATE] Stage 3 条目不再存在于活跃上下文，但可以通过显式 Retrieval 重新发现。检索发现不等于自动恢复完整内容。

[CANDIDATE] 当检索机制发现与当前任务相关的 Stage 3 记忆时，可以发出一行紧凑通知：

```text
Available memory: [mem_id:title/tags]
```

[CANDIDATE] 成功检索至少要求返回权威记忆记录，并核验其身份和来源。只有搜索命中或历史记忆标识，不构成成功展开。

[CANDIDATE] 检索通知不属于完整内容自动注入，也不能单独授权 S3 → S0。

### 7.1 去重规则

[CANDIDATE] 拟议的通知去重键：

```text
context_version + scope + tag
```

[CANDIDATE] 同一个去重键最多产生一条通知。`context_version`、scope 或 tag 任意一项发生变化，均构成新的去重键，可以独立触发通知。

[OPEN] Scope 的规范化方式、tag 的大小写敏感性、空标签处理方式以及通知键的持久化范围尚未定义。

### 7.2 Cooling 规则

[CANDIDATE] 如果通知没有产生成功展开或相关使用，可以针对对应候选记忆和检索 scope 建立 cooling 记录，避免同一候选在适用冷却区间内反复出现。

[CANDIDATE] 以下结果必须分别记录，不得合并成一个笼统的失败状态：

- 没有发现匹配的记忆。
- 已发现记忆，但权威检索失败。
- 权威检索成功，但没有请求展开。
- 展开成功，但后续没有发生相关使用。
- 展开成功，并且产生了相关使用。

[CANDIDATE] Cooling 只能在适用的 scope 和时间区间内抑制重复通知。它不得阻止用户明确请求的检索，也不得覆盖权威检索规则或 ForgetFence 语义。

[OPEN] Cooling duration、冷却起始事件、过期行为、重置条件，以及跨 context_version 是否持续有效，仍需要独立规范。

### 7.3 Token 目标

[CANDIDATE] Stage 2 指针索引的目标预算为每条约 8–16 Tokens，包含紧凑的记忆标识和标题或标签表示。

[UNVERIFIED] 实际 Token 数量受到供应商、Tokenizer、序列化方式和语言影响。8–16 Tokens 是设计目标，不是运行时保证，也不应被当作硬性截断依据。

[CANDIDATE] Stage 3 的查找应保持 demand-driven。后台检索不得在没有明确请求和必要授权的情况下，静默地将完整 Stage 0 内容重新注入活跃上下文。

## 8. 与上下文预算和 protected-entry 的关系

[CANDIDATE] Stage 退化必须服从现有上下文预算和充分性规则，不得替代、削弱或绕过以下既有约束：

- Per-tier reserved capacity：每个 Tier 的预留容量约束。
- Protected-entry：受保护条目的保留要求。
- P0–P2 placement：P0–P2 的放置和选择规则。
- P3 deferral：P3 延后处理规则。
- Redundancy cleanup：冗余清理约束。
- Insufficient：必要上下文无法满足预算时的不足报告机制。

[CANDIDATE] 预算压力可以提出 S0 → S1 → S2 → S3 的候选迁移，但只有在迁移语义成立、且不会违反现有约束时才可以考虑执行。Token 减少本身不是删除必要证据或受保护内容的授权依据。

[CANDIDATE] Stage 退化不得被用来静默丢弃必要的 P0–P2 放置要求、protected-entry 或必要证据。

[CANDIDATE] Stage 退化不得成为将受保护条目移动到 P3、绕过 P3 deferral 语义或压制 Insufficient 结果的理由。

[CANDIDATE] 如果所有允许的操作完成后，必要上下文仍然无法满足预算，必须保留现有 Insufficient 行为。不得通过强制退化、静默省略或删除受保护内容制造表面上的预算满足。

[CANDIDATE] P0–P2 放置、protected-entry、P3 延后和 Insufficient 的既有规则具有优先约束地位。Stage 只描述表示形态和生命周期，不具备修改这些规则的权限。

[OPEN] Stage 感知的预算分配、预算压力下的迁移资格，以及生命周期 cooling 与 protected-entry 的交互，仍需明确的独立验证。

## 9. Applied Evidence 与状态对账

[CANDIDATE] 经过 Stage 处理的快照仍然必须遵守现有 AppliedAttestation 和 Verification Contract。提出目标 Stage 或生成上下文快照，都不能证明 Adapter 已经实际应用该快照。

[CANDIDATE] Applied Evidence 应明确标识实际应用的快照版本及其最终渲染表示，使系统能够区分精简表示交付和完整内容交付。

[CANDIDATE] Stage 迁移不得削弱权威 ForgetFence 语义。通过 S3 将记忆从活跃上下文移除，不构成该记忆已经从权威存储中擦除的证明。

[OPEN] Stage 的在线协议表示、Cache Policy Tiers 选择、迁移操作和对账证据格式仍未解决。

[OPEN] Delivery-side ForgetFence currentness 与缓存前缀复用之间的关系仍需独立的契约裁决。本文不修改 `applied-evidence-contract.md`。

## 10. Metadata usage_status 的含义边界

本文 front matter 保留：

```yaml
usage_status: Active
```

[CANDIDATE] `usage_status: Active` 只表示该文档当前可用于持续设计工作、审查、参考和提出修改。它是文档使用生命周期字段，仅用于描述文档是否仍处于可使用状态。

[CANDIDATE] `usage_status: Active` 不表示本文已经 Approved，不表示本文具有规范效力或 Canonical Authority，也不表示本文已经实现、经过独立验证，或者对运行时行为具有强制约束力。

2026-12-02 年的设计方向已获批准；该历史审批不适用于当前修订版本，当前修订版本的修改状态为 Pending-Reapproval（审批适用性：Not-Applicable-To-Current-Version）。本文规范状态为 Normative；实现验证状态仍为 Unverified，Canonical 状态仍为 Non-Canonical。

因此，不得根据 `usage_status: Active` 推导功能已实现、设计已批准、规则已生效或其他权威状态发生变化。

## 11. 状态汇总与非声明事项

| 条目 | 状态 |
|---|---|
| 四级概念退化模型 | CANDIDATE |
| 注入与擦除作为互补操作 | CANDIDATE |
| 缓存稳定前缀布局原则 | DECIDED / Normative（Issue #3144） |
| 三种 Cache Policy Tiers | CANDIDATE |
| Stage 与 context_version 递增规则 | CANDIDATE |
| Stage 与 ContextTier、CapabilityTier 的独立性 | CANDIDATE |
| Context Snapshot 提交顺序优先于缓存优化 | DECIDED / Normative |
| 检索通知和去重规则 | CANDIDATE |
| Stage 2 每条 8–16 Token 目标 | CANDIDATE / UNVERIFIED |
| 缓存成本系数 | CANDIDATE / TO_VALIDATE |
| Cooling duration 和运行阈值 | OPEN |
| 缓存边界实现 | OPEN |
| Stage-aware 预算集成 | OPEN |
| Stage 实现和 Wire Format | OPEN |
| Adapter 端到端行为 | UNVERIFIED |
| KV-Cache 稳定前缀布局（§12.1）与完整性优先级（§12.2） | DECIDED / Normative（Issue #3144）；供应商特定防护及其余 CCL/L0–L3 策略仍为 CANDIDATE |

本文包含规范性的稳定前缀/布局不变量，以及单独标记的候选设计内容；不声明运行时功能已经实现、经过独立验证或取得 Canonical Authority。

`08-bmcp-protocol/protocol-index.md:114` 当前明确记录：

```text
canonical current version: NOT DECLARED
```

本文不改变该声明，也不将 BMCP 1.2.17 宣称为 Canonical Version。

本文与英文版本构成成对设计文档。后续修改必须保持两种语言的状态标记、context_version 递增规则、Stage 迁移条件、Cache Policy Tiers 操作边界、预算优先级、公式和非声明事项一致。

中文术语可以保留英文原文，但不得通过翻译改变 CANDIDATE、TO_VALIDATE、OPEN 和 UNVERIFIED 的含义及其权威边界。

## 12. KV-Cache 四区前缀布局、防 SpliceLeak 与 CCL/L0–L3 降级设计契约（Issue #3144）

[DECIDED] 本节冻结 Issue #3144 要求的稳定前缀布局与禁止头部截断不变量；不声称任何运行时或供应商特定机制已经实现或经过独立验证。下述供应商特定 Anti-SpliceLeak 防护及 CCL/L0–L3 策略仍为候选设计内容，除非明确标记为 DECIDED。

### 12.1 四区确定性前缀布局与多租户侧信道防护

- **Zone 0（租户/安全域隔离锚点）— DECIDED：** 每个缓存命名空间与缓存键 MUST 绑定经过认证的 `tenant_id`、`workspace_id`、`security_tier` 和策略/缓存 `epoch`。不同安全域之间 MUST NOT 复用缓存条目。实现 MUST 基于经过认证的作用域值派生域分离密钥（带密钥的 HMAC 是可接受机制）；作用域缺失或含糊时 MUST 禁用缓存复用（fail closed）。供应商特定键字段和部署配置由 Adapter 决定。
- **Zone 1（不可变前缀区，断点 BP-1）— DECIDED：** 稳定前缀 MUST 使用确定且带版本的顺序：`Tools（按字典序冻结）-> System Prompt -> 静态宪章`。动态时间戳及请求级工具增删 MUST NOT 插入 Zone 1。权限变更 MUST 在授权/解码边界执行；缓存前缀 MUST NOT 授予权限。运行时无法验证精确前缀身份/版本时 MUST 禁用该前缀的复用。
- **Zone 2（Append-Only 工作集，断点 BP-2/BP-3）— DECIDED：** 在同一缓存 epoch 内，新工作集条目 MUST 追加在既有稳定前缀之后。严禁原地修改缓存前缀字节以及滑动窗口式/头部截断。任何在缓存边界处或之前改变字节的编辑、删除、重排或压缩 MUST 在新的缓存 epoch 下，从首个变更位置开始使受影响后缀失效并重建。所有 Zone 2 条目 MUST 使用治理 Context 契约定义的规范序列化。
- **Zone 3（易变后缀区，不设缓存断点）— DECIDED：** 精确墙钟时间、请求级/临时 RAG 证据、`context_integrity_manifest` 与 `user_query` MUST 放在稳定前缀之后。仅 Zone 3 的变化 MUST NOT 修改或重排 Zone 0–2。
- **[CANDIDATE] 防 SpliceLeak 非前缀融合侧信道（`arXiv:2606.21842`）：** 启用 `LMCache`/`CacheBlend` 跨请求共享公共 RAG 文档块时，必须部署 **SpliceDefense**（**QCP 量化块填充**抹平 +104ms Step-Wave 长度神谕 + **CTBF 恒定时间边界融合**）；多租户中敏池可叠加 **PrefixWall**（`arXiv:2603.10726v2`，32B 元数据打标防深挖）或 **SafeKV**（`arXiv:2508.08438`，默认私有 + 异步隐私检测）。

### 12.2 Context Codec 承诺级压缩（CCL）与 L0–L3 预算降级状态机

- **[CANDIDATE] CCL 语义原子化压缩（`arXiv:2605.17304`）：** 每个压缩语义原子必须（MUST）保留 `atom_id`、`type`、`evidence_spans`、`confidence`、`risk` 与 `conflict_set`。**高风险原子、未决冲突与低置信度关键原子严禁有损压缩或静默调解。** 大观测必须外置为 `artifact_uri + content_hash` 保持 100% Round-Trip 可恢复。
- **[CANDIDATE] 预算使用率 `u` 定义：** 基于 `06-memory-context/context-budget-and-sufficiency.md` §10.1 定义的 `budget_vector` 活跃容量维度（`token_cap`、`byte_cap`、`entry_cap`），定义 `u = max(used_tokens / token_cap, used_bytes / byte_cap, used_entries / entry_cap) * 100%`；其中 `used_tokens` 按绑定的 `tokenizer_profile` 计算，若 `tokenizer_profile == UNKNOWN` 则采用 §10.1 确定性 UTF-8 字节上界公式。`latency_cap` 作为执行期 SLA 上界独立校验，不折算入上下文窗口容量使用率 `u`。Fail-closed 规则：若任意活跃容量上限 `<= 0` 或任意维度超限（`u > 100%`），确定性归入 `L3`（若受保护 P0 锚点无法容纳则直接输出 `Insufficient`）。
- **[CANDIDATE] L0–L3 预算降级状态机（按预算使用率 `u` 严格互斥划分）：**
  - `L0 (u < 70%)`：正常追加 Zone 2 工作集。
  - `L1 (70% <= u < 82%)`：尾区工具输出外置瘦身（零 Zone 1/2 前缀破坏）。
  - `L2 (82% <= u <= 92%)`：原子换代压缩（`cache_epoch++`，牺牲 1 轮缓存未命中换取后续 10–30 轮高命中）；压缩输出必须通过 `06-memory-context/context-budget-and-sufficiency.md` 定义的两阶段 `CompactionFidelityValidator` 校验（失败即 fail-closed 返回 `COMPACTION_VALIDATION_FAILED`）。
  - `L3 (u > 92%)`：硬限显式截断 + Zone 3 强制注入 `context_integrity_manifest`（含 `completeness: FULL | COMPACTED | PARTIAL | DEGRADED`、`omitted_segments`、`unresolved_conflicts`、`epistemic_gaps`、`recoverable_handle`），配合 Compression-Aware Abstention（`arXiv:2608.29934`）阻断截断幻觉。被截断/省略片段必须携带 `TRUNCATED`/`OMITTED` 标记（`context-versioning.md` §14.7），严禁晋升为 Full `Applied`。符合性测试必须验证 `u = 70%`（`L1`）、`u = 82%`（`L2`）与 `u = 92%`（`L2`）三个精确边界的确定性归属。
- **[DECIDED] 片段状态到清单完整性的确定性映射（排他优先级）：** 聚合字段 `context_integrity_manifest.completeness` 由片段级状态（`context-versioning.md` §14.7 定义的 `FULL | COMPACTED | TRUNCATED | OMITTED`）确定性推导，按以下顺序评估并在首个匹配规则处停止：(1) 若片段清单为空/未知、发生 L3 硬限截断、未决认知/冲突缺口要求 Compression-Aware Abstention、必需 P0 锚点缺失，或必需 `recoverable_handle` 缺失/无效，则为 `DEGRADED`，且优先于所有其他值；(2) 否则，至少一个片段为 `TRUNCATED`/`OMITTED`、所有必需 P0 锚点完整且存在有效 `recoverable_handle` 时为 `PARTIAL`；(3) 否则，至少一个片段为 `COMPACTED` 且没有 `TRUNCATED`/`OMITTED` 时为 `COMPACTED`；(4) 否则，至少存在一个片段且所有片段均为 `FULL` 时为 `FULL`。这是排他的优先级：`DEGRADED > PARTIAL > COMPACTED > FULL`。`PARTIAL` 与 `DEGRADED` MUST NOT 被视为完整内容或晋升为 Full `Applied`。
