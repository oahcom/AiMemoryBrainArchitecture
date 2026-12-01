---
document_metadata:
  domain: agent-integration
  role: design-specification
  steward: USER-PRINCIPAL-DELEGATED
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Owner stage/degradation direction, 2026-12-01"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Owner direction recorded; no implementation or independent verification."
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "Agent integration context staging and cache policy"
    canonical_scope_id: null
    canonical_scope_keywords:
      - context-staging
      - cache-policy
      - degradation
      - applied-evidence
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "07-agent-integration/context-staging-and-cache-policy.md"
    en: "docs/en/07-agent-integration/context-staging-and-cache-policy.md"
---

# 上下文分级退化与缓存策略档位
**Context Staging and Cache Policy**

**状态：** Draft / Informative / Unverified  
**所属领域：** Agent Integration  
**决策依据：** Owner direction, 2026-12-01

## 1. 目的与基本原则

[DECIDED] 上下文注入（Context Injection）与上下文擦除（Context Erasure）是同时进行的操作。记忆不能被建模为只有全量保留和彻底删除两种状态，而必须根据任务推进、注意力需求和冷却状态逐级退化。

[DECIDED] 每条记忆在活跃上下文中的生命周期采用四个阶段：Stage 0、Stage 1、Stage 2 和 Stage 3。阶段描述的是记忆当前被注入时的表示形态与存在状态，不等同于记忆本身的权威生命周期。

[DECIDED] 缓存布局遵循单调稳定性原则：越固定、越不容易变化的信息越靠前；越容易变化、越容易退化的信息越靠后。该原则要求稳定前缀与动态尾部具有明确边界，不能为了局部排序方便而任意重排已经建立的缓存前缀。

[CANDIDATE] Cache Policy Tiers 提供三种可配置运行档位：High-Cache / Low-Cost、Balanced、Low-Cache / High-Freedom。每个档位分别约束位置变化、内容替换、压缩和退场操作。

[TO_VALIDATE] 本文规定的是目标设计与操作边界，不代表仓库已经实现，也不代表相关运行时行为已经经过独立验证。

## 2. 四级上下文退化阶梯

以下 Token 数量以同一条记忆的 Stage 0 渲染结果为基准。比例是设计预算区间，不是已经测量的实际运行结果。

| 阶段 | 表示形态 | 活跃上下文位置 | 相对 Token 数量 | 典型迁移条件 |
|---|---|---|---:|---|
| S0 | 完整内容、详细证据与认知限定信息 | 高注意力、高优先级区域 | 100% | 初次激活；有证据支持的重新激活 |
| S1 | 单行结论，减少辅助证据细节 | 向低优先级区域移动，位于稳定前缀之后 | 20–40% | 注意力下降；任务推进；结论可以在不损害必要语义的前提下独立表达 |
| S2 | 极简指针索引 `[mem_id:标题/标签]` | 低优先级尾部或引用区域 | 5–15% | 不再需要详细内容，但仍需要保留可发现性 |
| S3 | 活跃上下文中不再存在该条目，记忆留在记忆库 | 完全退出活跃上下文 | 0% | 冷却完成，任务结束，连指针也不再值得占用上下文 |

[DECIDED] S0 保留完整渲染内容，包括适用的证据引用（Evidence References）和认识限定信息（Epistemic Qualifiers）。

[CANDIDATE] S1 保留主要结论和必要限定条件。详细证据不再出现在当前渲染结果中，但不意味着权威记忆记录中的证据被删除。表示简化必须保证结论不会因为省略证据而产生错误的确定性。

[CANDIDATE] S2 只保留紧凑的记忆标识、标题和标签。Agent 必须通过显式 Retrieval 操作才能展开完整内容，不得将指针误认为完整记忆。

[DECIDED] S3 将条目从活跃上下文移除，但不执行 Forget。原始记忆仍保留在记忆库中，可以通过主动检索工具重新发现。

[TO_VALIDATE] 所有阶段迁移必须保留记忆身份和足够的来源信息，防止退化后的渲染结果被误认为新的权威记忆。

## 3. 生命周期状态机

[DECIDED] 四级状态的概念迁移关系如下：

```text
S0 <-> S1 <-> S2 <-> S3
```

| 迁移 | 触发条件 | 是否要求检索证据 | Context Version |
|---|---|---|---|
| S0 → S1 | 注意力下降，但结论仍然足够 | 不要求新检索 | 渲染快照发生变化时递增 |
| S1 → S0 | 任务相关性或注意力重新提高 | 是，必须能够取得权威内容 | 渲染快照发生变化时递增 |
| S1 → S2 | 不再需要详细内容 | 否 | 新版本 |
| S2 → S1 | Agent 请求展开指针并成功检索 | 是 | 新版本 |
| S2 → S3 | 指针也不再具有保留价值 | 否 | 新版本 |
| S3 → S2 | 显式检索重新发现该记忆 | 是 | 新版本 |
| S3 → S0 | 直接恢复完整表示 | 是，必须成功检索并核验权威证据 | 新版本 |

[DECIDED] 不允许没有检索证据的 S3 → S0。历史记忆标识、过期缓存条目或以前生成的上下文快照，都不能单独构成直接恢复完整内容的有效依据。

[DECIDED] 每次 Stage 迁移必须写入 `operation_records`，保证状态变化能够被审计和重放。

[CANDIDATE] 每条迁移记录至少包含以下信息：条目身份、迁移前阶段、迁移后阶段、迁移原因、触发操作、证据或检索引用，以及产生的 Context Version。

[DECIDED] 如果 Stage 迁移改变了实际渲染的活跃上下文快照，就必须产生新的 `context_version`。如果仅更新内部生命周期观察信息，既不改变渲染条目，也不改变快照语义，则不要求仅为该观察信息单独增加版本。

[DECIDED] S3 是上下文层面的 Remove，而不是 Forget。Forget 必须遵循独立的权威擦除和 ForgetFence 语义。上下文移除不能被当作记忆已经从权威存储中擦除的证明。

[TO_VALIDATE] Stage 迁移、快照发布、`operation_records` 写入和 ForgetFence currentness 之间的原子性与执行顺序，需要独立验证。

## 4. 与仓库既有三套阶梯的关系

仓库已经存在两套不同的 Tier 系统。本设计新增的是正交的记忆生命周期维度，不能把三套概念合并成一套编号。

| 维度 | 状态 | 含义 | 主要职责 |
|---|---|---|---|
| `ContextTier P0..P3` | 已有 | 上下文排序维度 | 决定位置和排序 |
| `CapabilityTier Tier1..3` | 已有 | Adapter 能力等级 | 决定交付、证明和快照对账能力 |
| `Stage 0..3` | 新增设计 | 记忆条目生命周期及表示形态 | 决定渐进退化和活跃上下文退场 |

[DECIDED] Stage 不是 `ContextTier`。

[DECIDED] Stage 不是 `CapabilityTier`。

[DECIDED] 三套维度之间不存在隐含的一对一映射，也不得因为编号相似而推导能力、优先级或生命周期关系。

**仓库既有事实基线：**

- `crates/memory-context/src/lib.rs:63`：存在 `ContextTier { P0, P1, P2, P3 }`。
- `crates/memory-context/src/lib.rs:1560`：`build_context` 的排序顺序为 tier 升序、priority 降序、entry_id 升序。
- `crates/memory-context/src/lib.rs:71`：`ContextCandidate` 已包含身份、生命周期、tier、priority、渲染内容、证据、限定信息和 content hash，但没有明确的退化阶段或寿命字段。
- `crates/memory-context/src/lib.rs:169-202`：已有 `ContextSnapshot`、`ChangeSetDelta`、`EntryExpiry` 和 `ContextAcknowledgements` 等快照与对账结构。
- 当前 crate 内没有 Compaction 类型。
- `06-memory-context/context-edit-operations.md:64-67,86,88`：文档已经描述 Compact 的输入输出；Compact 不等于 canonical consolidation；Remove 不等于 Forget；保真度仍为 TO_VALIDATE。
- `06-memory-context/context-budget-and-sufficiency.md:22,52,75,79`：已有 per-tier reserved capacity、protected-entry、P0–P2 放置、P3 延后、冗余清理和 Insufficient 语义。
- `07-agent-integration/adapter-capability-tiers.md:62-63,85,104,122,157-174,187,212,226`：已有 Adapter Capability 保证、状态机、Session H 清单及 OPEN wire-level 问题。
- `07-agent-integration/applied-evidence-contract.md`：已有 Minimum immutable AppliedAttestation record、Verification rules，以及 Candidate delivery-side ForgetFence currentness carrier。

[CANDIDATE] Stage 决定条目以何种表示形态参与上下文构建，`ContextTier` 决定表示完成后的放置位置。因此，一条 Stage 1 记忆仍然可以因为当前任务的重要性而位于 P0；一条 Stage 0 记忆也可以因为优先级较低而位于较低 ContextTier。

[CANDIDATE] `CapabilityTier` 只决定 Adapter 对快照交付和对账能够提供什么保证，不决定记忆自身处于哪个 Stage。

## 5. Cache Policy Tiers 与操作边界

三种档位分别定义缓存前缀保护程度与允许的上下文修改自由度。

| 档位 | 主要目标 | 前缀规则 | 修改自由度 |
|---|---|---|---|
| High-Cache / Low-Cost | 最大化已有前缀复用 | 严格保护已建立前缀 | 仅尾部轮替 |
| Balanced | 平衡前缀复用和上下文新鲜度 | 尽可能保留稳定前缀 | 有条件地移动和替换 |
| Low-Cache / High-Freedom | 最大化表示与位置准确性 | 允许主动牺牲前缀命中 | 允许受控的大范围修改 |

### 5.1 操作边界矩阵

下表针对活跃上下文的实际渲染布局。这里的缓存前缀是已经建立并希望复用的稳定前缀。

| 操作 | High-Cache / Low-Cost | Balanced | Low-Cache / High-Freedom |
|---|---|---|---|
| 追加尾部 | 允许 | 允许 | 允许 |
| 尾部轮替 | 允许，仅限尾部 | 允许 | 允许 |
| 原位替换 | 禁止修改受保护前缀；尾部有条件允许 | 有条件：保持原位置且渲染兼容 | 允许，但必须产生版本化快照 |
| 跨区位置降级 | 禁止修改缓存前缀内部的位置；前缀外允许 | 有条件：必须说明移动理由并尽量保留稳定前缀 | 允许 |
| 精细重排 | 禁止修改缓存前缀内部顺序 | 有条件：保留稳定前缀 | 允许 |
| 删除中段 | 禁止删除缓存前缀内部条目 | 有条件：仅在确有必要且产生版本化快照时允许 | 允许 |
| 压缩改写 | 有条件：仅限前缀之外，或建立新的缓存边界 | 有条件：保留必要证据并记录修改 | 允许，但必须保留来源信息并版本化 |
| S3 退场 | 有条件：只允许尾部退场，禁止删除前缀中段 | 允许，必须产生版本化快照 | 允许，必须产生版本化快照 |

[DECIDED] High-Cache / Low-Cost 下，禁止缓存前缀内部的位置降级。

[DECIDED] High-Cache / Low-Cost 下，禁止缓存前缀内部的中段删除。

[CANDIDATE] 在 High-Cache / Low-Cost 档位，如果某条记忆需要退化，必须先通过独立允许的布局操作使其处于受保护前缀之外，或者等待建立新的缓存边界。不得通过静默重排或中段删除破坏现有前缀。

[CANDIDATE] Balanced 允许在明确的准确性或新鲜度收益足以抵消缓存成本时修改前缀。每次修改必须显式记录并产生版本变化。

[CANDIDATE] Low-Cache / High-Freedom 允许在正确性、当前任务相关性或表示保真度优先于缓存复用时，主动修改缓存前缀。

[TO_VALIDATE] 缓存边界的识别、前缀保护机制和修改成本统计仍需明确的实现级定义。

## 6. 缓存击穿成本模型

定义：

- `H`：相关缓存前缀成功复用的概率。
- `r`：缓存前缀读取成本倍率。
- `w`：未命中后重新写入前缀的成本倍率。
- `B`：基础输入 Token 单位成本。
- `P`：受影响缓存前缀经过渲染后的 Token 数量。

[CANDIDATE] 期望归一化前缀成本公式：

```text
C/B = H·r + (1-H)·w
```

对于指定的 Anthropic 5-minute cache 档位成本假设：

```text
r = 0.1
w = 1.25

C/B = 0.1H + 1.25(1-H)
```

[CANDIDATE] 一次缓存前缀失配的近似成本：

```text
MismatchCost ≈ P × 1.25 × B
```

[TO_VALIDATE] 上述系数是指定 Anthropic 5-minute cache 档位的成本假设，不是所有模型供应商的通用保证，也不能直接外推到其他缓存周期或定价方案。

[DECIDED] 该成本模型只计算缓存前缀 Token 的期望成本，不包括动态尾部 Token、模型输出 Token 和其他无关供应商费用。

[CANDIDATE] Cache Policy 档位选择应同时考虑预期前缀复用概率，以及一次失配所影响的实际 Token 数量和成本，而不能仅以缓存命中率作为孤立优化指标。

## 7. Stage 3 退场后的低 Token 召回

[DECIDED] Stage 3 条目不再存在于活跃上下文，但仍然保留在记忆库中，通过显式 Retrieval 工具进行主动搜索。

[CANDIDATE] 当检索机制发现与当前任务相关的 Stage 3 记忆时，可以只发出一行显式信号：

```text
Available memory: [mem_id:title/tags]
```

[CANDIDATE] 该信号只是检索通知，不是完整内容的自动注入，也不能直接触发未经授权的 S0 恢复。

[CANDIDATE] 去重键定义为：

```text
context_version + scope + tag
```

同一个去重键最多提示一次。新的 context_version、scope 或 tag 组成新的通知键，可以独立触发新的提示。

[CANDIDATE] 如果通知没有产生成功展开或相关使用，应写入 cooling 记录，避免同一个候选记忆在冷却周期内被重复提示。未命中、未展开和展开后未使用应保留可区分的状态，避免把不同检索结果错误合并。

[TO_VALIDATE] Cooling duration、过期行为，以及未成功查找到记忆与成功查找但未展开之间的状态区分，需要独立规范。

[CANDIDATE] Stage 2 指针索引的目标 Token 预算为每条约 8–16 Tokens，包含紧凑记忆标识和标题或标签表示。实际 Token 数量受供应商和 Tokenizer 影响。

[CANDIDATE] Stage 3 的搜索必须保持 demand-driven。后台检索不得静默地将完整 Stage 0 内容重新注入活跃上下文。

## 8. 与上下文预算和充分性机制的关系

[DECIDED] 上下文退化不能覆盖现有预算充分性规则和 protected-entry 语义。

仓库既有文档已经规定 per-tier reserved capacity、protected entries、P0–P2 放置、P3 延后，以及预算不足时报告 Insufficient，而不是静默丢弃 P0 条目。

[CANDIDATE] 预算压力可以触发 S0 → S1 → S2 → S3，但前提是对应的生命周期迁移在语义上成立。Token 减少本身不是删除必要证据或受保护内容的充分理由。

[DECIDED] 不得为了满足预算而静默丢弃受保护的 P0 内容。

[TO_VALIDATE] Stage 感知的预算分配机制，以及 protected entries 与生命周期冷却之间的交互，需要明确验证。

## 9. Applied Evidence 与状态对账

[CANDIDATE] 经过 Stage 处理的上下文快照仍然必须遵守现有 AppliedAttestation 和 Verification Contract。生成了目标 Stage 或上下文快照，并不代表 Adapter 已经实际应用该快照。

[CANDIDATE] Applied Evidence 应明确标识实际应用的快照版本和最终渲染表示，使系统能够区分降级表示的交付与完整内容的交付，避免仅凭记忆 ID 或旧快照推断实际应用状态。

[DECIDED] Stage 迁移不得削弱权威 ForgetFence 语义。通过 S3 从活跃上下文移除一条记忆，不构成该记忆已经被权威擦除的证明。

[OPEN] Stage 在线协议中的表示方式、Cache Policy 档位选择、迁移操作和对账证据格式仍未解决。

[OPEN] Delivery-side ForgetFence currentness 与缓存前缀复用之间的关系仍需要独立的契约裁决。

## 10. 决策状态与非声明事项

| 条目 | 状态 |
|---|---|
| 四级渐进退化方向 | DECIDED |
| 注入与擦除同时进行的原则 | DECIDED |
| 缓存布局单调稳定性原则 | DECIDED |
| 三种可配置缓存策略档位 | CANDIDATE |
| 第 5 节操作边界 | CANDIDATE，包含明确的硬性禁止条件 |
| Stage 与 context_version 的关系 | CANDIDATE |
| 退场后的检索通知和去重规则 | CANDIDATE |
| Stage 2 每条 8–16 Token 索引预算 | CANDIDATE |
| 缓存成本公式和指定系数 | CANDIDATE / TO_VALIDATE |
| Stage 感知实现与 Wire Format | OPEN |
| Cooling Interval 和运行阈值 | TO_VALIDATE |
| Adapter 端到端行为 | TO_VALIDATE |

本文记录的是 Agent Integration 的设计提案，不声明相关功能已经实现、经过独立验证、获得正式批准或取得 Canonical Authority。

`08-bmcp-protocol/protocol-index.md:114` 当前明确记录：

```text
canonical current version: NOT DECLARED
```

本文不改变该声明，也不将 BMCP 1.2.17 宣称为 Canonical Version。

本文与英文版本构成成对设计文档，后续修改应保持两种语言的状态标记、操作边界、公式、迁移条件和非声明事项一致。中文术语可以保留英文原文，但不得通过翻译改变 DECIDED、CANDIDATE、TO_VALIDATE 和 OPEN 的权威含义。

---
