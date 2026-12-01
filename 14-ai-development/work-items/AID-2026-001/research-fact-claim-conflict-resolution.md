---
document_metadata:
  domain: memory-compiler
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

# 记忆冲突消解与真值演化规则
## Fact-Claim Supersedes / Version Replacement Architecture Research

## 1. 文档目的

本文研究 AMBA（AiMemoryBrainArchitecture）中记忆事实的冲突消解、版本替身（Version Replacement）、时间有效性及真值演化机制，为 `memory-compiler`、`memory-context` 和 Runtime 之间建立一致的架构边界。

本文重点回答四个问题：

1. 新旧 Fact-Claim 发生矛盾时，系统如何区分正常状态变化、历史事实与真实冲突？
2. 什么时候允许旧 Fact 被新 Fact 替代，什么时候必须保留多个竞争版本？
3. Compiler、Context 与 Runtime 分别承担什么职责？
4. 如何通过数据模型和确定性测试保证真值演化正确？

本文属于研究性架构收敛建议，不代表现有仓库已经实现这些机制，也不直接改变现有规范的规范性等级。

## 2. 问题背景

### 2.1 工程幂等不等于语义真值一致

`memory-compiler` 的工程幂等主要解决：

- 相同输入重复处理不产生重复结果。
- 相同内容的规范化与身份识别。
- 确定性转换及持久化。
- 重复构建时结果一致。
- 输入版本与处理版本的可追溯性。

但这些能力不能直接回答：

- 用户以前喜欢 A，现在喜欢 B，哪个才是当前偏好？
- 用户以前居住在东京，现在搬到了大阪，旧地址是否仍然有效？
- 两个来源分别声称用户目前居住在不同城市，应该采用哪个？
- 一条新事实是否只是补充历史，而不是替代现有事实？

例如：

```text
Fact-001:
  subject: user
  predicate: preferred_editor
  object: VSCode
  recorded_at: 2026-01-01

Fact-002:
  subject: user
  predicate: preferred_editor
  object: Neovim
  recorded_at: 2026-06-01
```

两条记录在工程上都可以合法存在。

但在语义层面，存在至少三种解释：

1. 用户改变了偏好，Fact-002 替代 Fact-001。
2. 用户同时使用两种编辑器，两条事实并不矛盾。
3. 用户在不同场景使用不同编辑器，必须引入作用域。

因此：

**相同 Subject + Predicate + 不同 Object，并不自动意味着旧 Fact 必须被 Supersede。**

必须先判断语义关系、时间范围和适用作用域，再决定是否演化状态。

### 2.2 必须区分三类情况

| 类型 | 示例 | 处理方式 |
|---|---|---|
| 正常演化 | 以前住东京，现在住大阪 | Supersedes |
| 并存事实 | 使用 VSCode 和 Neovim | 保留多个 Active |
| 未解决冲突 | 两个可信来源对当前住址给出不同答案 | Contested |

还需要识别第四种情况：

| 类型 | 示例 | 处理方式 |
|---|---|---|
| 历史补录或纠错 | 2024 年实际住址与之前记录不同 | 历史修正，不简单按录入顺序替代 |

这里必须区分：

- 世界中的事实何时成立。
- 系统何时获知该事实。
- 系统何时决定修正之前的认知。

这三个时间不能合并。

### 2.3 架构核心问题

现有工程幂等性解决的是：

```text
Same Input
    -> Same Compilation Result
```

但记忆真值演化需要解决：

```text
New Claim
    -> Semantic Identity
    -> Temporal Compatibility
    -> Conflict Classification
    -> Resolution Decision
    -> Version Lineage
    -> Consistent Retrieval
```

建议将两者视为不同的架构职责：

- Compilation Idempotency：保证处理结果可重复。
- Semantic Conflict Resolution：判断事实之间的关系。
- Truth Evolution：管理事实在不同时间范围内的有效性。
- Retrieval Projection：根据查询时间和事实状态选择可用证据。

## 3. 核心概念与术语

### 3.1 Fact 与 Claim

建议区分两个层次。

**Claim**

一个来源对某件事情提出的断言。

Claim 应保留：

- 原始内容。
- 来源身份。
- 提取时间。
- 来源时间。
- 置信度。
- 提取与验证状态。

**Fact**

经过身份归一化、语义处理和证据评估后形成的结构化事实。

Fact 不应简单等同于 Claim。

多个 Claim 可以支持同一个 Fact；多个 Claim 也可以对同一个 Fact 提出相互矛盾的主张。

建议关系：

```text
Source
  |
  v
Claim
  |
  +---- SUPPORTS ----> Fact
  |
  +---- CONTRADICTS -> Fact
  |
  +---- REFINES -----> Fact
  |
  +---- RETRACTS ----> Claim / Fact
```

Claim 是证据层，Fact 是事实表示层。

不能因为某个 Claim 更新，就自动将其对应的 Fact 认定为新的真值。

### 3.2 Supersedes

`Supersedes` 表示：

一个新版本在明确的事实身份和有效时间范围内，取代了旧版本的当前有效地位。

例如：

```text
Fact-001:
  preferred_editor = VSCode
  valid_from = 2025-01-01
  valid_until = 2026-06-01
  status = Superseded

Fact-002:
  preferred_editor = Neovim
  valid_from = 2026-06-01
  valid_until = null
  status = Active
```

关系：

```text
Fact-001 --SUPERSEDED_BY--> Fact-002
```

Supersedes 必须满足：

1. 新旧事实属于相同的语义身份。
2. 两者在相关作用域内存在不可兼容的断言。
3. 新事实具有足够的时间和证据依据。
4. 替代决策能够被追溯。
5. 时间有效区间不存在未经解释的冲突。

### 3.3 Contested

`Contested` 表示：

系统发现多个事实或 Claim 在相同语义范围内存在冲突，但目前没有充分依据决定哪个版本代表当前真值。

例如：

```text
Fact-001:
  residence = Tokyo
  status = Contested

Fact-002:
  residence = Osaka
  status = Contested
```

此时：

- 两条事实均保留。
- 不建立确定性的 `superseded_by`。
- 不将任何一个版本伪装成已经确认的当前真值。
- 保留来源、时间和冲突原因。
- Runtime 可以展示冲突及其证据，但不得自行修改事实生命周期。

Contested 是一种明确的知识不确定性，而不是数据处理失败。

## 4. 冲突消解状态机

### 4.1 状态定义

建议采用以下核心状态：

| 状态 | 含义 | 默认召回资格 |
|---|---|---|
| Active | 当前有效且未被替代的事实 | 是 |
| Superseded | 已被明确的新版本替代 | 否，历史查询除外 |
| Contested | 存在尚未解决的竞争事实 | 仅作为冲突证据 |
| Retracted | 事实已被明确撤回 | 否 |
| Invalidated | 事实因错误、来源失效或其他明确原因被判无效 | 否 |

其中 Active、Superseded 和 Contested 是本研究的核心状态。

Retracted 与 Invalidated 是为避免将撤回、纠错错误归入 Superseded 而建议增加的扩展状态。

### 4.2 状态迁移

```text
                 +----------------------+
                 |                      |
                 v                      |
             +--------+                 |
             | Active |                 |
             +--------+                 |
                |   |
                |   +----------------------+
                |                          |
       确认存在替代关系                 发现未解决冲突
                |                          |
                v                          v
          +------------+             +-----------+
          | Superseded |             | Contested |
          +------------+             +-----------+
                ^                          |
                |                          |
                |                     证据确认
                |                     或人工裁定
                |                          |
                +--------------------------+
```

需要强调：

Contested 并不一定意味着最终选择其中一个版本。

可能的解决结果包括：

- Fact-A 替代 Fact-B。
- Fact-B 替代 Fact-A。
- 两个 Fact 被拆分为不同作用域。
- 两个 Fact 被拆分为不同时间区间。
- 两个 Fact 均保留为 Active。
- 某个 Fact 被 Retracted 或 Invalidated。
- 冲突继续保持 Contested。

### 4.3 Active -> Superseded 的必要条件

建议设置以下判定条件：

| 条件 | 要求 |
|---|---|
| Identity Match | Subject、Predicate 和语义作用域一致 |
| Semantic Conflict | 新旧 Object 在相关语义范围内不兼容 |
| Temporal Evidence | 新 Fact 的有效时间能够确定 |
| Evidence Sufficiency | 证据足以支持替代关系 |
| Resolution Authority | 存在被授权的自动规则或人工裁定 |
| Lineage Integrity | 可以建立有效的替代因果边 |

只有全部满足，才允许完成：

```text
Active -> Superseded
```

否则必须保留 Active 或进入 Contested。

特别注意：新 Fact 的 `recorded_at` 晚于旧 Fact，不代表它在世界中发生得更晚。

不能使用以下规则：

```text
latest_recorded_at wins
```

作为通用真值裁定规则。

### 4.4 Superseded 的时间语义

建议使用左闭右开区间：

```text
[valid_from, valid_until)
```

例如：

```text
Fact-A:
  valid_from: 2025-01-01
  valid_until: 2026-06-01

Fact-B:
  valid_from: 2026-06-01
  valid_until: null
```

这样在边界时刻：

```text
2026-05-31 23:59:59 -> Fact-A
2026-06-01 00:00:00 -> Fact-B
```

不会发生时间重叠。

`valid_until` 必须表示事实在世界中的有效性结束时间，而不是系统执行替代操作的时间。

这一区分对迟到事件尤其重要。

例如：

```text
2026-01-01:
  Fact-A 被记录

2026-05-01:
  用户实际上改变偏好

2026-07-01:
  系统才获知变化
```

正确的时间表示应当是：

```text
Fact-A:
  valid_until = 2026-05-01

Fact-B:
  valid_from = 2026-05-01

Fact-B:
  recorded_at = 2026-07-01
```

不能把 `valid_until` 错误设置为 2026-07-01。

### 4.5 Contested 的状态约束

Contested 状态应具有以下约束：

1. 不允许默认选择最新录入的事实作为真值。
2. 不允许删除竞争版本。
3. 不允许伪造 `superseded_by` 关系。
4. 必须保留冲突双方的来源与证据。
5. 必须记录冲突检测时间和冲突原因。
6. 必须支持重新评估。
7. 必须能够根据后续裁定重新建立状态关系。

Contested 不应成为永久性的垃圾状态。

建议增加：

```text
conflict_id
conflict_detected_at
conflict_reason
resolution_status
resolution_evidence
resolution_actor
resolution_recorded_at
```

但不得仅凭超时自动将 Contested 转成 Superseded。

## 5. 职责分工

### 5.1 总体职责

建议采用三层职责分离：

| 组件 | 核心职责 | 不应承担的职责 |
|---|---|---|
| memory-compiler | 冲突候选检测、身份归一化、写入门禁、结构约束 | 无证据地裁定语义真值 |
| memory-context | 不可变上下文版本、事实快照、时间与版本引用 | 修改历史 Fact 内容 |
| Runtime | 召回过滤、冲突感知、排序、证据呈现 | 静默修改 Fact 状态或替代关系 |

另外，建议将真正的语义裁定定义为独立的逻辑职责：

**Conflict Resolution Policy**

它可以由 Compiler 写入流程调用，也可以接受人工裁定结果，但不能被 Runtime 的普通召回排序替代。

### 5.2 Compiler：写入门禁与冲突候选检测

建议将冲突检测放在 Compiler 写入门禁。

推荐处理流程：

```text
Incoming Claims
      |
      v
Normalize Claims
      |
      v
Resolve Semantic Identity
      |
      v
Find Existing Facts
      |
      v
Detect Contradictions
      |
      v
Classify Relationship
      |
      +---- Independent Facts
      |
      +---- Historical Extension
      |
      +---- Supersession Candidate
      |
      +---- Contested Candidate
      |
      v
Validate Resolution Policy
      |
      v
Persist Version / Conflict Relation
```

Compiler 应负责：

- Subject 归一化。
- Predicate 归一化。
- Object 类型和语义兼容性检查。
- Scope 检查。
- 时间范围检查。
- Claim 来源关联。
- 冲突候选生成。
- 状态迁移约束。
- 幂等性检查。
- 因果边完整性检查。

建议将冲突分类与最终裁定分开。

例如：

```text
Conflict Detection:
  detected = true

Conflict Classification:
  type = TemporalSupersessionCandidate

Resolution:
  status = Pending
```

检测到冲突并不意味着已经完成 Supersedes。

Compiler 可以依据明确的确定性规则自动执行替代，例如用户明确表达：

```text
我现在不再使用 VSCode，改用 Neovim。
```

但如果输入为：

```text
我可能更喜欢 Neovim。
```

则不应自动将旧偏好替代。

### 5.3 Runtime：召回过滤与冲突感知

Runtime 的主要职责是使用已建立的事实状态，而不是创造新的真值。

建议召回流程：

```text
Query
  |
  v
Load Context Snapshot
  |
  v
Apply Forget Fence
  |
  v
Filter Fact Lifecycle
  |
  v
Apply Valid-Time Predicate
  |
  v
Collect Evidence
  |
  v
Handle Contested Candidates
  |
  v
Rank Results
  |
  v
Return Context
```

建议默认规则：

| Fact 状态 | 默认 Runtime 行为 |
|---|---|
| Active | 允许召回 |
| Superseded | 排除当前视图，可用于历史查询 |
| Contested | 标记冲突，不输出未经裁定的唯一真值 |
| Retracted | 排除 |
| Invalidated | 排除 |

Runtime 可以基于：

- 来源可靠性。
- 证据数量。
- 时间相关性。
- 查询作用域。
- 用户明确确认程度。
- Fact 与 Claim 的支持关系。

进行排序。

但必须明确：

**排序权不等于真值裁定权。**

假设：

```text
Fact-A:
  residence = Tokyo
  status = Contested
  confidence = 0.90

Fact-B:
  residence = Osaka
  status = Contested
  confidence = 0.75
```

Runtime 可以将 Fact-A 排在前面，但不能因此将 Fact-B 修改为 Superseded。

返回结果必须保留：

```text
conflict_present = true
resolution_status = unresolved
```

### 5.4 memory-context：不可变上下文版本

建议将 `memory-context` 视为某一时间点、某一事实状态下的不可变上下文视图。

例如：

```text
Context-Version-001:
  Fact-A = Active
  Fact-B = absent

Context-Version-002:
  Fact-A = Superseded
  Fact-B = Active
```

两个 Context Version 应分别保留。

当新 Fact 导致旧 Fact 被替代：

1. 原有 Context Version 不修改。
2. 创建新的 Context Version。
3. 新版本引用更新后的 Fact 状态。
4. 保留 Fact 的历史关系。
5. 允许旧 Context Version 继续进行历史重建。

建议 Context Version 保存：

```text
context_version_id
parent_context_version_id
created_at
fact_version_refs
conflict_set_refs
forget_fence_version
compiler_version
resolution_policy_version
```

其中：

`fact_version_refs` 应引用不可变的 Fact 版本，而不应只保存可变的当前 Fact ID。

否则历史 Context 可能因为底层 Fact 状态变化而被重新解释。

### 5.5 Forget Fence 协同

Forget Fence 必须具有高于普通召回和版本替代的约束优先级。

建议采用以下处理顺序：

```text
Forget Fence
     |
     v
Availability / Retention Constraints
     |
     v
Fact Lifecycle
     |
     v
Temporal Validity
     |
     v
Conflict-aware Retrieval
     |
     v
Ranking
```

Forget Fence 的语义不能被 Supersedes 绕过。

例如：

```text
Fact-A:
  preferred_editor = VSCode

Forget Fence:
  subject = user
  target = preferred_editor
```

之后出现：

```text
Fact-B:
  preferred_editor = Neovim
```

不能因为 Fact-B 是新版本，就自动允许恢复已被 Forget Fence 禁止使用的信息。

建议约束：

1. Forget Fence 对其覆盖范围内的事实具有优先约束。
2. Supersedes 不能自动清除 Forget Fence。
3. 新 Fact 的录入不代表用户撤销了 Forget 意图。
4. 历史 Context 的查询同样必须经过 Forget Fence 的适用性检查。
5. 重建索引、重放事件和重新编译不得恢复被 Forget Fence 禁止的内容。
6. Forget Fence 的撤销必须经过独立、明确的授权操作。

还需要区分：

- 逻辑上的不再召回。
- 存储层面的删除。
- 审计记录的保留。
- 备份与派生索引的处置。

不能假设 Forget Fence 仅靠一个召回过滤条件就满足所有删除要求。

## 6. 推荐数据模型

### 6.1 Fact Version

建议 Fact 采用不可变版本记录。

```yaml
fact_id: fact-001
fact_version_id: fact-001-v1

identity:
  subject_id: user
  predicate: preferred_editor
  scope: global

value:
  type: string
  object: VSCode

lifecycle:
  status: Superseded
  superseded_by: fact-002-v1

temporal:
  valid_from: "2025-01-01T00:00:00Z"
  valid_until: "2026-06-01T00:00:00Z"

transaction:
  recorded_at: "2025-01-01T00:00:00Z"
  superseded_at: "2026-07-01T00:00:00Z"

provenance:
  claim_refs:
    - claim-001
  source_refs:
    - source-001

resolution:
  resolution_id: resolution-001
  resolution_reason: ExplicitPreferenceChange
  resolution_policy_version: "1"
```

说明：

- `fact_id` 表示逻辑事实身份。
- `fact_version_id` 表示不可变版本身份。
- `superseded_by` 指向新版本。
- `valid_from` 和 `valid_until` 表示世界中的有效时间。
- `recorded_at` 和 `superseded_at` 表示系统认知的时间变化。
- `claim_refs` 保留证据来源。

### 6.2 Bitemporal 时间模型

建议明确采用双时间轴。

| 字段 | 语义 |
|---|---|
| valid_from | 事实在现实世界中的起始有效时间 |
| valid_until | 事实在现实世界中的结束有效时间 |
| recorded_at | 系统首次记录事实的时间 |
| superseded_at | 系统认知中该版本被替代的时间 |

双时间轴可以回答两个不同的问题：

```text
What was true at time T?
```

以及：

```text
What did the system believe at time T?
```

例如：

用户在 5 月发生偏好变化，系统在 7 月才获知。

那么：

```text
valid_from = May
recorded_at = July
```

这两个字段不能互相替代。

建议进一步明确：如果需要严格支持历史认知重建，`superseded_at` 应纳入事务时间版本管理，而不应通过覆盖历史记录来实现。

在更完整的实现中，可以采用：

```text
valid_time:
  [valid_from, valid_until)

transaction_time:
  [transaction_from, transaction_until)
```

这样可以同时重建：

- 某个世界时间点的当前最佳事实。
- 某个历史认知时间点系统当时持有的事实版本。

### 6.3 Supersedes Edge

建议将替代关系作为独立的一等关系记录。

```yaml
edge_id: edge-001

edge_type: SUPERSEDED_BY

source_fact_version: fact-001-v1
target_fact_version: fact-002-v1

causality:
  resolution_id: resolution-001
  reason: ExplicitPreferenceChange

temporal:
  effective_at: "2026-06-01T00:00:00Z"
  recorded_at: "2026-07-01T00:00:00Z"

provenance:
  supporting_claim_refs:
    - claim-002
```

设计原则：

1. 替代边必须有明确起点和终点。
2. 目标 Fact 必须存在。
3. 不允许自指。
4. 不允许形成替代环。
5. 替代边必须关联 Resolution。
6. 不能仅凭创建时间推导替代因果关系。
7. 同一个事实版本不能同时拥有互相矛盾的唯一替代关系。

### 6.4 Conflict Record

建议独立保存冲突对象。

```yaml
conflict_id: conflict-001

identity:
  subject_id: user
  predicate: residence
  scope: global

participants:
  - fact-001-v1
  - fact-002-v1

classification:
  type: ConcurrentContradiction
  reason: IncompatibleValues

status:
  resolution_status: Contested

evidence:
  claim_refs:
    - claim-001
    - claim-002

resolution:
  selected_fact_version: null
  resolution_id: null

timestamps:
  detected_at: "2026-07-01T00:00:00Z"
  resolved_at: null
```

冲突记录与 Fact 生命周期必须分开。

因为：

- 一个 Fact 可以参与多个冲突。
- 一个冲突可以包含多个 Fact。
- 一个冲突可以在不同时间被重新评估。
- 冲突的解决不意味着原始 Claim 被删除。

### 6.5 Claim Evidence

建议 Claim 保留独立证据模型。

```yaml
claim_id: claim-002

subject_id: user
predicate: residence
object: Osaka

source:
  source_id: source-002
  source_type: ExplicitUserStatement

temporal:
  asserted_at: "2026-07-01T00:00:00Z"
  valid_from: "2026-06-01T00:00:00Z"
  valid_until: null

assessment:
  confidence: 0.98
  verification_status: Verified

relationships:
  supports:
    - fact-002-v1
  contradicts:
    - fact-001-v1
```

`confidence` 应作为证据评估属性，而不是唯一的真值选择依据。

尤其不能使用：

```text
highest_confidence = canonical_truth
```

因为来源可信度、陈述明确程度和时间适用性属于不同维度。

## 7. 冲突分类规则

建议使用以下分类体系。

| 冲突类型 | 判定特征 | 建议处理 |
|---|---|---|
| ExplicitChange | 用户明确表示改变 | Supersede |
| TemporalEvolution | 事实存在明确的时间先后变化 | Supersede |
| HistoricalCorrection | 旧记录对过去事实存在错误 | 历史修正 |
| ConcurrentContradiction | 同一时间范围内互相矛盾 | Contested |
| ScopeDifference | 事实属于不同场景 | 分离 Scope |
| IndependentFacts | 两条事实能够并存 | 保留 Active |
| SourceDisagreement | 不同来源对同一事实意见不同 | Contested |
| Retraction | 来源撤回原有断言 | Retracted |
| InsufficientEvidence | 无法确定事实关系 | Pending / Contested |

### 7.1 ExplicitChange

例如：

```text
旧：我喜欢喝咖啡。
新：我现在不喝咖啡了，改喝茶。
```

建议：

```text
Fact-A -> Superseded
Fact-B -> Active
```

需要保存：

```text
resolution_reason = ExplicitPreferenceChange
```

### 7.2 TemporalEvolution

例如：

```text
旧：我在东京工作。
新：我从 2026 年 6 月开始在大阪工作。
```

建议：

```text
Fact-A:
  valid_until = 2026-06-01

Fact-B:
  valid_from = 2026-06-01
```

这是正常时间演化，不是数据冲突。

### 7.3 HistoricalCorrection

例如：

```text
旧：用户于 2024 年住在东京。
新：用户纠正：2024 年实际住在京都。
```

不能把新记录直接解释为用户在 2026 年搬家。

应该：

1. 保留原始 Fact Version。
2. 保留原始 Claim。
3. 建立 Correction 关系。
4. 修正相应历史有效区间的当前认知。
5. 保留事务时间，支持历史认知重建。

### 7.4 ConcurrentContradiction

例如：

```text
Source-A:
  residence = Tokyo
  valid_from = 2026-06-01

Source-B:
  residence = Osaka
  valid_from = 2026-06-01
```

两者时间重叠且语义不兼容。

建议：

```text
Fact-A -> Contested
Fact-B -> Contested
```

等待更多证据，不允许简单使用最新录入时间裁定。

### 7.5 ScopeDifference

例如：

```text
preferred_editor:
  global = VSCode

preferred_editor:
  programming = Neovim
```

如果两条事实在作用域上不同，则不构成冲突。

建议 Identity 至少支持：

```text
subject
predicate
scope
qualifiers
```

不能仅依靠 Subject + Predicate 判断事实身份。

## 8. 真值演化与一致性不变量

建议将以下规则作为后续实现的架构不变量。

### INV-001：Fact Version 不可变

已提交的 Fact Version 不得被静默覆盖。

任何内容纠正、时间修正或状态变化必须通过新的版本或独立生命周期事件表达。

### INV-002：Supersedes 必须有明确因果边

任何 `Superseded` Fact 必须满足：

```text
superseded_by != null
```

目标版本必须真实存在且可访问。

### INV-003：Superseded 不等于删除

历史版本必须保留其可追溯关系。

历史召回与当前召回应采用不同的过滤条件。

### INV-004：Contested 不得伪造唯一真值

尚未解决的冲突不能通过 Runtime 排序或置信度比较自动变成已确认替代关系。

### INV-005：时间区间必须可解释

对于相同身份、相同作用域、互斥的 Active Facts，不允许出现未经解释的有效时间重叠。

### INV-006：记录时间不等于有效时间

```text
recorded_at != valid_from
```

不能默认使用录入时间推断世界中的状态变化时间。

### INV-007：Context Version 不可变

新 Fact 的写入不能改变历史 Context Version 所引用的事实版本。

### INV-008：Forget Fence 优先

任何 Fact 的替代、重新编译、重新索引或历史重放，都不能绕过 Forget Fence。

### INV-009：冲突检测具有幂等性

同一批输入重复处理，不应创建重复 Conflict Record、重复 Supersedes Edge 或重复 Fact Version。

### INV-010：裁定过程可追溯

每次状态迁移都应关联：

```text
resolution_id
resolution_reason
resolution_actor
resolution_policy_version
evidence_refs
recorded_at
```

### INV-011：不得自动恢复历史版本

Superseded Fact 不得仅因为新 Fact 被撤回、删除或失效，就自动重新变为 Active。

恢复必须产生显式的新状态转换和新的裁定依据。

### INV-012：多版本并存必须合法

不同 Scope、不同有效时间或不同事实维度下的多个 Active Facts 不得被错误合并。

## 9. Test Vectors：测试验收建议

建议建立独立的 `fact-claim-supersession` 测试集。

测试应同时覆盖 Compiler 写入、Fact 状态迁移、Context 版本及 Runtime 召回。

### TV-001：明确偏好变更

输入：

```yaml
old:
  predicate: preferred_editor
  object: VSCode
  status: Active

new:
  predicate: preferred_editor
  object: Neovim
  explicit_change: true
```

预期：

```yaml
old:
  status: Superseded
  superseded_by: new

new:
  status: Active
```

验收：

- 旧版本不删除。
- 替代边存在。
- 新旧版本时间关系正确。
- 当前召回只返回新版本。

### TV-002：重复输入幂等

输入：

```text
第一次写入 Fact-B
第二次重复写入 Fact-B
第三次重复写入 Fact-B
```

预期：

```text
Fact-B count = 1
Supersedes Edge count = 1
Conflict Record count = 1
```

验收：

- 不产生重复版本。
- 不产生重复替代边。
- Context 不产生无意义的新版本。

### TV-003：同时间范围冲突

输入：

```yaml
fact_a:
  object: Tokyo
  valid_from: 2026-06-01
  valid_until: null

fact_b:
  object: Osaka
  valid_from: 2026-06-01
  valid_until: null
```

预期：

```yaml
fact_a:
  status: Contested

fact_b:
  status: Contested

superseded_by: null
```

验收：

- 不使用录入时间自动选择胜者。
- Runtime 返回冲突信息。
- 历史 Claim 完整保留。

### TV-004：不同 Scope 并存

输入：

```yaml
fact_a:
  predicate: preferred_editor
  object: VSCode
  scope: general

fact_b:
  predicate: preferred_editor
  object: Neovim
  scope: programming
```

预期：

```text
Fact-A = Active
Fact-B = Active
Conflict = none
```

验收：

- 不发生错误替代。
- 查询不同 Scope 时返回对应事实。

### TV-005：迟到的历史事实

输入：

```yaml
fact_a:
  object: Tokyo
  valid_from: 2025-01-01
  recorded_at: 2025-01-01

fact_b:
  object: Osaka
  valid_from: 2026-06-01
  recorded_at: 2026-07-01
```

预期：

```text
Fact-A.valid_until = 2026-06-01
Fact-B.valid_from = 2026-06-01
```

验收：

- 不能把 Fact-B 的 `recorded_at` 当作 `valid_from`。
- 2026-05 查询返回 Fact-A。
- 2026-06-01 查询返回 Fact-B。

### TV-006：历史事实纠错

输入：

```text
Original:
  residence = Tokyo
  valid_from = 2024-01-01

Correction:
  residence = Kyoto
  valid_from = 2024-01-01
  correction = true
```

预期：

```text
Original Version:
  preserved = true

Correction Version:
  recorded_at = correction_time

Historical Belief:
  reconstructable = true
```

验收：

- 可以查询系统纠错前的认知。
- 可以查询系统纠错后的认知。
- 不将历史纠错错误识别为当前状态变化。

### TV-007：Contested 后获得明确证据

输入：

```text
Fact-A = Tokyo
Fact-B = Osaka
Both = Contested

New Claim:
  ExplicitUserConfirmation = Osaka
```

预期：

```text
Fact-A = Superseded
Fact-B = Active
Conflict = Resolved
```

验收：

- Resolution 有明确证据。
- Fact-A 指向 Fact-B。
- 冲突历史仍可查询。
- 新 Context Version 正确生成。

### TV-008：Forget Fence 阻止重新召回

输入：

```text
Fact-A = Active

Forget Fence:
  target = preferred_editor

New Fact:
  preferred_editor = Neovim
```

预期：

```text
Forget Fence = effective
Runtime Recall = blocked
```

验收：

- 新 Fact 不得绕过 Fence。
- 重建索引不能恢复被禁止的内容。
- 不能因 Supersedes 自动解除 Fence。

### TV-009：历史 Context 不受新版本污染

输入：

```text
Context-001:
  Fact-A = Active

New Write:
  Fact-B supersedes Fact-A
```

预期：

```text
Context-001:
  Fact-A = Active

Context-002:
  Fact-A = Superseded
  Fact-B = Active
```

验收：

- Context-001 内容及引用不发生变化。
- Context-002 正确引用新版本。
- 可以分别重建两个时间点的上下文。

### TV-010：替代关系循环检测

输入：

```text
Fact-A -> Fact-B
Fact-B -> Fact-C
Fact-C -> Fact-A
```

预期：

```text
Write = Rejected
Reason = SupersessionCycle
```

验收：

- 不允许替代关系形成环。
- 已存在的合法版本关系不被破坏。
- 错误操作具有明确诊断信息。

### TV-011：新 Fact 晚到但有效时间更早

输入：

```text
Fact-A:
  value = Tokyo
  valid_from = 2025-01-01
  recorded_at = 2025-01-01

Fact-B:
  value = Osaka
  valid_from = 2025-03-01
  recorded_at = 2026-07-01

Fact-C:
  value = Kyoto
  valid_from = 2025-06-01
  recorded_at = 2026-08-01
```

预期：

```text
Fact-A:
  valid_until = 2025-03-01

Fact-B:
  valid_until = 2025-06-01

Fact-C:
  valid_until = null
```

验收：

- 按有效时间重建事实演化。
- 不按录入顺序建立错误的时间关系。
- 支持历史时间查询。

### TV-012：Superseded Fact 被撤回

输入：

```text
Fact-A = Superseded by Fact-B
Fact-B = Retracted
```

预期：

```text
Fact-A != automatically Active
Fact-B = Retracted
Resolution = required
```

验收：

- 不自动复活 Fact-A。
- 必须执行显式恢复或重新裁定。
- 保留原始替代历史。

## 10. 查询接口建议

建议将事实查询分为以下语义明确的操作。

| 查询 | 目的 |
|---|---|
| `current_facts` | 当前可用事实 |
| `valid_at(t)` | 某个世界时间点成立的事实 |
| `known_at(t)` | 系统在某个历史时间点持有的认知 |
| `fact_history(id)` | 单个事实的完整版本历史 |
| `superseded_by(id)` | 查询直接替代版本 |
| `supersession_lineage(id)` | 查询完整替代链 |
| `conflicts_for(id)` | 查询关联冲突 |
| `contested_facts(scope)` | 查询未解决事实 |
| `context_at(version)` | 查询指定 Context Version |
| `resolution_history(id)` | 查询裁定过程 |

建议统一使用显式查询参数：

```yaml
query:
  valid_at: "2026-06-01T00:00:00Z"
  known_at: "2026-07-01T00:00:00Z"
  context_version_id: context-002
  include_superseded: false
  include_contested: true
```

不能将 `valid_at` 和 `known_at` 混成单一 `timestamp`。

## 11. 关键架构决策建议

### 11.1 建议采纳的方案

推荐：

**Immutable Fact Versions + Bitemporal Validity + Explicit Supersedes Edges + Contested Conflict Sets**

理由：

1. 可以保留完整历史。
2. 可以区分事实变化和认知变化。
3. 可以避免最新录入时间决定真值。
4. 可以显式追踪替代因果关系。
5. 可以处理迟到事件和历史纠错。
6. 可以保持 Runtime 只读性质。
7. 可以与不可变 Context Version 协同。
8. 可以让 Forget Fence 具有独立且明确的约束优先级。

### 11.2 不建议采纳的方案

| 方案 | 不采纳原因 |
|---|---|
| Last Write Wins | 录入顺序不代表现实真值 |
| 直接覆盖旧 Fact | 丢失历史和证据链 |
| 仅按 Confidence 选择 | 置信度不是充分的裁定依据 |
| Runtime 排序即裁定 | 混淆召回优先级和事实生命周期 |
| 所有矛盾都自动 Supersede | 无法表达真实不确定性 |
| 所有历史 Fact 永久 Active | 当前视图无法准确过滤 |
| Context 就地修改 | 破坏历史版本的不可变性 |
| Superseded 后自动恢复旧版本 | 可能重新引入已撤回或已失效的事实 |

### 11.3 建议的最小实施顺序

建议分阶段实施，避免一次性引入过多复杂度。

**Phase 1：事实版本与生命周期**

- 定义 Fact Version 身份。
- 定义 Active、Superseded、Contested。
- 引入 `superseded_by`。
- 建立状态迁移约束。
- 增加基础幂等测试。

**Phase 2：双时间轴**

- 引入 `valid_from`。
- 引入 `valid_until`。
- 引入 `recorded_at`。
- 引入 `superseded_at`。
- 建立历史时间查询。
- 覆盖迟到事件与历史纠错。

**Phase 3：冲突检测与裁定**

- 引入 Semantic Identity。
- 引入 Scope。
- 引入 Conflict Record。
- 建立确定性冲突分类。
- 建立自动裁定与人工裁定边界。
- 增加多来源证据处理。

**Phase 4：Context 与 Runtime 集成**

- Context Version 引用不可变 Fact Version。
- Runtime 实现状态过滤。
- 增加 Contested 感知召回。
- Forget Fence 前置过滤。
- 增加历史 Context 重建测试。

## 12. 风险与待裁定事项

以下事项需要在正式 ADR 中明确，不应在实现阶段自行假定。

| ID | 待裁定问题 | 建议默认口径 |
|---|---|---|
| R-01 | Fact Identity 是否包含 Scope？ | 包含 |
| R-02 | 是否允许多个 Active Fact？ | 允许，但必须语义兼容 |
| R-03 | 是否允许自动 Supersede？ | 仅允许明确、确定性的策略 |
| R-04 | Contested 是否参与普通召回？ | 仅作为带冲突标记的证据 |
| R-05 | 是否采用双时间轴？ | 是 |
| R-06 | 是否允许修改历史 Fact？ | 不允许静默修改 |
| R-07 | 历史纠错是否使用 Supersedes？ | 使用独立 Correction 语义 |
| R-08 | Runtime 是否拥有裁定权？ | 否 |
| R-09 | Forget Fence 是否可被新 Fact 覆盖？ | 否 |
| R-10 | Superseded Fact 是否允许自动恢复？ | 否 |
| R-11 | 是否允许一个 Fact 有多个替代版本？ | 允许历史分叉，但需显式表示 |
| R-12 | 多个 Claim 是否可以支持同一个 Fact？ | 是 |

### 12.1 特别需要裁定：Fact 身份与版本身份

建议区分：

```text
Fact Identity
    |
    +---- Fact Version 1
    |
    +---- Fact Version 2
    |
    +---- Fact Version 3
```

否则在实现中容易出现：

- 一个逻辑事实被误识别为多个独立事实。
- 一个事实的历史版本被误认为新的独立身份。
- 替代边引用错误。
- Context Version 无法精确固定历史状态。

### 12.2 特别需要裁定：Supersedes 与 Correction

建议明确：

```text
Supersedes:
  世界中的事实发生变化，
  新版本取代旧版本的有效地位。

Correction:
  系统发现先前对世界事实的认知或记录存在错误，
  修正当前认知，但保留此前认知历史。
```

二者不能混用。

如果用户在 2026 年纠正 2024 年的事实，那么不意味着世界在 2026 年发生了相应变化。

### 12.3 特别需要裁定：替代关系的分叉

建议区分两个情况：

```text
Fact-A
  |
  +----> Fact-B
  |
  +----> Fact-C
```

如果 B 和 C 分别适用于不同 Scope 或不同时间段，这种分叉可能是合法的。

如果 B 和 C 对同一个有效时间范围提出互斥断言，则必须进入 Contested。

因此，不能简单规定每个 Fact 只能有一个后继版本。

更合理的约束是：

**每个替代边必须合法、可追溯；同一语义作用域和有效时间范围内的竞争性替代必须经过冲突裁定。**

## 13. 最终架构收敛结论

本研究建议将 AMBA 的记忆真值演化机制建立在以下原则之上：

1. Fact-Claim 的工程幂等不能替代语义冲突消解。
2. Claim 是证据，Fact 是结构化事实表示，二者必须区分。
3. 正常状态变化采用 Supersedes。
4. 无法裁定的矛盾采用 Contested。
5. 历史纠错采用独立 Correction 语义。
6. Fact Version 必须不可变。
7. Supersedes 必须有明确的因果边。
8. Fact 必须支持有效时间和事务时间。
9. Compiler 负责冲突候选检测、写入门禁和确定性状态迁移。
10. Runtime 负责状态感知召回与排序，不得静默裁定真值。
11. `memory-context` 负责不可变上下文版本及事实引用。
12. Forget Fence 必须优先于普通事实召回、替代和重建操作。

最终建议采用以下架构：

```text
                Incoming Claims
                       |
                       v
                memory-compiler
                       |
              Semantic Identity
                       |
               Conflict Detection
                       |
              Conflict Classification
                       |
              Resolution Policy
                 /          \
                /            \
               v              v
           Supersedes      Contested
               |              |
               v              v
         Immutable Fact   Conflict Set
             Version          |
               |              |
               +-------+------+
                       |
                       v
                memory-context
                       |
                Immutable Context
                     Version
                       |
                       v
                    Runtime
                       |
                 Forget Fence
                       |
                Lifecycle Filter
                       |
               Temporal Filter
                       |
               Conflict-aware
                    Recall
                       |
                       v
                 Final Context
```

**最终架构原则：**

> AMBA 不应将最新写入的 Fact 自动视为最新真值。真值演化必须通过明确的语义身份、有效时间、证据依据和替代因果关系表达。无法确定替代关系时，系统必须保留竞争事实，而不是制造确定性。

本文建议作为 `memory-compiler` 领域的研究性架构收敛依据，后续通过独立 ADR 裁定状态机、双时间轴、冲突裁定权和 Forget Fence 协同规则，再进入实现阶段。

## 14. 参考资料

以下资料用于支持双时间轴、不可变事件、版本替代和冲突处理的架构研究，不代表 AMBA 已经采用其具体实现。

1. Microsoft Learn — [Event Sourcing Pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing)：不可变事件、补偿事件、事件版本及历史重建。
2. AWS Prescriptive Guidance — [Event Sourcing Pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/event-sourcing-pattern.html)：事件历史、并发写入与一致性处理。
3. Graphiti / Zep 相关模型研究 — [Bi-temporal Knowledge Graph](https://stewardmem.github.io/stewardmem/research/01-bi-temporal.html)：有效时间、事务时间与关系替代。
4. [Engram — Bi-temporal Facts and Supersession](https://github.com/Vrin-cloud/engram/blob/main/docs/concepts/bi-temporal.md)：Fact Version、Supersedes 与历史查询。
5. [Past.dev — Facts That Change Over Time](https://www.past.dev/guides/facts-that-change-over-time)：正常变化与并发矛盾的区分。
6. [Context Graph — Valid Time and Transaction Time](https://github.com/dmccreary/context-graph/blob/main/docs/chapters/13-graph-data-modeling/index.md)：时间有效区间与事务时间的图模型表达。

---

**文档状态：Draft / Informative / Non-Canonical**

**建议后续产物：** 独立 ADR、Fact-Claim 数据模型规范、Compiler 冲突检测契约及 12 组 Test Vectors 的可执行测试规范。
