---
document_metadata:
  steward: "Architecture Governance"
  domain: "memory-brain"
  role: "normative-standard"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: "2026-12-10"
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3248"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "ConflictSet/TypedSupersedes 遗忘传播与 Forget T1 幂等重入等价性的纯逻辑架构契约。"
    usage_status: "Active"
    modification_status: "Modified"
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "ConflictSet 唯一状态枚举、TypedSupersedes 遗忘传播与 Forget T1 幂等重入等价性"
    canonical_scope_id: "memory-brain/conflict-set-forget-propagation-and-t1-idempotency"
    canonical_conflict_status: "None"
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/conflict-set-forget-propagation-and-t1-idempotency-contract.md"
    en: "docs/en/03-memory-brain/conflict-set-forget-propagation-and-t1-idempotency-contract.md"
    zh-CN: null
---

- Source: [Canonical specification](../../../03-memory-brain/conflict-set-forget-propagation-and-t1-idempotency-contract.md)
- Source revision: b77f7225d6267e306ac7683c64ebdbd86e7c421f

# ConflictSet/TypedSupersedes 遗忘传播与 Forget T1 幂等重入契约

- 规范 ID：BRAIN-CSFP-T1-001
- 版本：1.0
- 关联 Issue：#3248
- 状态：规范性设计，Under-Review，等待正式批准。
- 范围：`ConflictSet` 权威状态枚举 SSOT（含确定性遗留标签映射与跨层 B/D 权威边界）、权威 Forget/Tombstone 向 `ConflictSet` 与 `TypedSupersedes` 的传播、fail-closed 访问与并发线性化门控，以及 Forget T1 幂等重入等价性。
- 非声明：本文不绑定任何存储引擎、表结构或运行时代码，不宣称实现符合性。

## 1. `ConflictSet` 状态枚举单一事实源（SSOT）与权威边界

在 `02-domain-model` 与 `03-memory-brain` 之间，`ConflictSet` 唯一权威逻辑生命周期枚举冻结为：

- **规范 5 态大写枚举对齐（`#4457`）：** 与 `02-domain-model/cognitive-ontology-bitemporal-conflictset-contract.md`（`Gate-CM13-01-C`）对齐，规范 `ConflictSet` 状态枚举为 `{OPEN, UNDER_REVIEW, RESOLVED, COEXISTENT_SCOPED, DISSOLVED}`；旧版小写持久化标记 `{open, resolved, accepted_coexistence}` 与 `retired` 作为弃用别名确定性映射至 `{OPEN, RESOLVED, COEXISTENT_SCOPED, DISSOLVED}`。为保持 `RESOLVED`/`DISSOLVED` 严格零出边终态不变量与 `Gate-CM13-01-C` 允许迁移矩阵，对终态 `RESOLVED` 的遗忘后裁决作废必须执行零出边 `lifecycle_state` 变更（将原裁决标记为 superseded/inactive；剩余 `>= 2` 条活跃成员时铸造携带 `supersedes_conflict_set_id` 的新一代 `OPEN` `ConflictSet`，不足 2 条时不铸造新 `ConflictSet`）；非终态 `{OPEN, UNDER_REVIEW, COEXISTENT_SCOPED}` 在剩余 `< 2` 条活跃成员时迁移至 `DISSOLVED`，而裁决作废且剩余 `>= 2` 条活跃成员的 `COEXISTENT_SCOPED` 迁移为 `COEXISTENT_SCOPED -> UNDER_REVIEW`（`UNDER_REVIEW` 维持 `UNDER_REVIEW`，严禁 `UNDER_REVIEW -> OPEN`）。
- `open`（`OPEN` 的弃用别名）：存在两条及以上活跃且未被遗忘的冲突声明/记忆等待裁决。
- `resolved`（`RESOLVED` 的弃用别名）：权威裁决已选定胜出声明/谱系，并替代或降级竞争成员。
- `accepted_coexistence`（`COEXISTENT_SCOPED` 的弃用别名）：权威裁决明确允许竞争声明在受限范围/上下文规则下共存。
- `retired`（`DISSOLVED` 的弃用别名）：活跃未遗忘成员基数不足两条或显式权威解散时进入的终态非活跃状态。

**跨层权威边界：** Owner B（`02-domain-model/relationships-and-provenance.md`）保留领域实体、关系与领域标识/状态语义权威；Owner D（`03-memory-brain/canonical-memory-store.md`、`03-memory-brain/memory-lifecycle-manager.md` 及本契约）拥有规范记忆生命周期执行、Forget/Tombstone 传播与 Forget T1 幂等重入语义权威。`03-memory-brain/memory-lifecycle-manager.md` 中尚未收敛的 `Claim` 标识/修订 ADR 事项与本契约解耦，不得重新打开本文对齐的规范 5 态 `{OPEN, UNDER_REVIEW, RESOLVED, COEXISTENT_SCOPED, DISSOLVED}` 枚举（旧版小写标记 `{open, resolved, accepted_coexistence}` 与 `retired` 仅作为弃用别名保留）以及遗忘传播与 T1 重入不变量。

**确定性遗留标签映射：** 持久化层的分歧标签（如 `Open`、`Adjudicated` 或 `Closed`）不具权威性，不得引入独立语义状态。任何持久化适配器均必须执行下述确定性映射——只要存在成员被遗忘，该映射即严格从属于低于法定成员数的退场不变量及第 3 节第 3 项的遗忘后裁决失效规则——并在缺少必需的消歧证据或证据存在歧义时必须 fail-closed 拒绝：

- `Open` 映射为 `OPEN`（弃用别名 `open`；受活跃未遗忘成员基数 `>= 2` 与低于法定成员数的退场不变量约束，其遗忘触发情形见第 3 节第 3 项；不足两条时迁移至 `DISSOLVED` / 弃用别名 `retired`）。
- `Adjudicated` 必须严格依据已记录的权威裁决结果证据消歧（受活跃未遗忘成员基数 `>= 2` 约束，且只要存在成员被遗忘，即必须完整满足第 3 节第 3 项全部三条非决定性证据条件）：符合条件的胜出/替代裁决映射为 `RESOLVED`（弃用别名 `resolved`）；符合条件的明确受限共存裁决映射为 `COEXISTENT_SCOPED`（弃用别名 `accepted_coexistence`）；对于遗忘后不满足全部三条第 3 节第 3 项非决定性证据条件的记录，必须按第 3 节第 3 项作废原裁决（对 `COEXISTENT_SCOPED`：剩余 `>= 2` 条活跃成员时迁移 `COEXISTENT_SCOPED -> UNDER_REVIEW`，不足两条时迁移 `COEXISTENT_SCOPED -> DISSOLVED`；对终态 `RESOLVED`：执行零出边 `lifecycle_state` 变更，将原裁决标记为 superseded/inactive，剩余 `>= 2` 条活跃成员时铸造携带 `supersedes_conflict_set_id` 的新一代 `OPEN` `ConflictSet`，不足两条时不铸造新 `ConflictSet`）；缺少权威裁决结果证据的历史记录必须 fail-closed 拒绝，严禁猜测状态。
- `Closed` 必须严格依据权威生命周期/裁决证据消歧：显式权威退场/解散或活跃未遗忘成员基数不足两条（无论源自第 3 节第 3 项的 Forget/Tombstone 还是其他权威生命周期事件）映射为 `DISSOLVED`（弃用别名 `retired`，排除出活跃 `ConflictSet` 状态）——当仍剩余两条及以上活跃未遗忘成员时，单凭曾发生遗忘事件绝不得直接推定进入 `DISSOLVED`（必须按第 3 节第 3 项处理：作废原裁决并铸造携带 `supersedes_conflict_set_id` 的新一代 `OPEN` `ConflictSet`，或仅当存续权威证据完整满足第 3 节第 3 项全部三条非决定性证据条件时才保留 `RESOLVED`/`COEXISTENT_SCOPED`）；具备权威胜出证据、活跃未遗忘成员不少于两条、且（若存在成员被遗忘）完整满足第 3 节第 3 项全部三条非决定性证据条件的已裁决记录映射为 `RESOLVED`；存在歧义或缺少证据的 `Closed` 记录必须 fail-closed 拒绝。
- 任何未识别状态标记均必须 fail-closed 拒绝。

**低于法定成员数的退场不变量（通用）：** 任何非终态 `ConflictSet`（`{OPEN, UNDER_REVIEW, COEXISTENT_SCOPED}`），只要其活跃且未遗忘的成员基数低于两条，即必须迁移至 `DISSOLVED`（弃用别名 `retired`）并排除出活跃状态集合；无论成员减少源自权威 Forget/Tombstone（该情形由第 3 节第 3 项规定）还是任何其他权威生命周期事件，均适用本不变量。依据 `02-domain-model/cognitive-ontology-bitemporal-conflictset-contract.md` 第 4 节（`Gate-CM13-01-C`），终态 `RESOLVED` `ConflictSet` 必须执行零出边 `lifecycle_state` 变更：当其活跃未遗忘成员基数低于两条时，仅将原裁决标记为 superseded/invalidated 而不改变 `lifecycle_state`，且不铸造新 `ConflictSet`。解散/退场或终态作废过程不得泄露已遗忘或已退场成员的任何信息。

**活跃未遗忘成员基数（计数口径）：** 本契约中一切基数判定所指的“活跃未遗忘成员”，均指仍存在于该 `ConflictSet` 中、且未被权威 `ForgetFence`/Tombstone 覆盖的成员。裁决结果不得改变计数：被裁决判定为胜出、被替代、被降级或落败的成员仍然存在并继续计入；成员只有在被权威遗忘或被显式退场时才离开计数。因此，合法的两成员 `RESOLVED` 集合基数仍为两条，不得仅因裁决降级了其中一名成员即迁移至 `DISSOLVED`。

## 2. `ConflictSet` 与 `TypedSupersedes` 的 Fail-Closed 门控与并发线性化

冲突结构与替代边携带受保护声明的派生引用，必须遵守与规范记忆记录同等的权威门控与线性化约束：

1. 对 `ConflictSet` 或 `TypedSupersedes` 的每次读取、写入、裁决或投影，在返回或变更状态前必须强制校验活跃的 Owner D `ForgetFence`、Owner I `PermissionEpoch` 与 `RestoreFenced` 门控。
2. 当 `ForgetFence`、`PermissionEpoch` 或恢复锚点权威缺失、过期或不可验证时，对受影响 `ConflictSet` 与 `TypedSupersedes` 记录的访问必须 fail-closed 阻断。
3. 持久化层不得经由冲突聚合体或替代边暴露已遗忘成员的载荷、摘要、来源摘录或存在性元数据。
4. **并发线性化与提交时重校验：** 每次 `ConflictSet` 裁决、状态变更与 `TypedSupersedes` 边变更均必须与权威 `ForgetFence` 安装过程串行化（或采用等价的原子围栏重校验协议），并在提交/可见性边界重新校验当前 `ForgetFence`、`PermissionEpoch` 与 `RestoreFenced` 权威。任何基于围栏前观测计算的在途裁决或变更均必须 fail-closed 拒绝或重试，不得在覆盖该成员的 `ForgetFence` 生效后提交。并发检索与谱系遍历必须观测到原子的 T1 后可见性边界，一旦 `ForgetFence` 生效即不得暴露陈旧冲突投影或已失效边。

## 3. 权威 Forget/Tombstone 传播规则

当 `ConflictSet` 引用的任一 `Claim`/`Memory` 或 `TypedSupersedes` 边的任一端点被权威 `ForgetFence`/Tombstone 覆盖时：

1. **聚合载荷擦除**：在 T1 同步失效边界内，已遗忘成员的内容、摘要、摘录与标识性元数据必须从 `ConflictSet` 聚合体的所有受治理读取路径上变为不可取回，且其持久的按资源失效义务必须随 T1 围栏一并提交；失效记录本身在线性化点之后按第 4.2 节写入。底层持久载荷的物理删除遵循第 4.1 节的逻辑/物理分离，且不得假定跨存储的原子性。
2. **`TypedSupersedes` 边失效**：凡源端或目标端被权威 Forget Tombstone 覆盖的 `TypedSupersedes` 边，均必须失效并从谱系遍历、检索与冲突消解中排除。
3. **确定性裁决作废与状态迁移（覆盖全部既有状态）**：
   - **剩余活跃未遗忘成员不足两条**：
     - 原处于**非终态**（`OPEN`、`UNDER_REVIEW` 或 `COEXISTENT_SCOPED`，包括原处于 `OPEN` 状态的两成员集合退化为单成员）：原裁决（若有）必须作废，该 `ConflictSet` 必须迁移至 `DISSOLVED`（弃用别名 `retired`）且不泄露已遗忘成员信息（依 `Gate-CM13-01-C` 允许的 `OPEN -> DISSOLVED`、`UNDER_REVIEW -> DISSOLVED`、`COEXISTENT_SCOPED -> DISSOLVED` 边）。
     - 原处于**终态 `RESOLVED`**：依据 `02-domain-model/cognitive-ontology-bitemporal-conflictset-contract.md` 第 4 节（`Gate-CM13-01-C`），`RESOLVED` 为零出边终态，严禁迁移至 `DISSOLVED` 或 `OPEN`；必须在终态 `RESOLVED` 记录上将原裁决标记为 superseded/invalidated 而不改变其 `lifecycle_state` 且不泄露已遗忘成员信息，同时不铸造新 `ConflictSet`（因不足两条活跃成员无法构成 `ConflictSet`）。
   - **仍剩余两条及以上活跃未遗忘成员，且原处于 `OPEN`/`UNDER_REVIEW`，或原处于 `RESOLVED`/`COEXISTENT_SCOPED` 且原裁决已作废**（被遗忘成员起决定性作用，或缺少明确证明原裁决继续有效的权威证据）：已作废裁决不得继续保留为活跃的 `RESOLVED` 或 `COEXISTENT_SCOPED` 裁决；原处于 `OPEN` 的集合保持 `OPEN` 重新裁决；原处于 `UNDER_REVIEW` 的集合保持 `UNDER_REVIEW` 并按剩余活跃成员刷新分诊上下文（依据 `Gate-CM13-01-C`，严禁执行被禁止的 `UNDER_REVIEW -> OPEN` 迁移）；裁决作废的 `COEXISTENT_SCOPED` 集合必须沿允许边 `COEXISTENT_SCOPED -> UNDER_REVIEW` 迁移以重新裁决；裁决作废的终态 `RESOLVED` 集合必须保持其终态 `RESOLVED` `lifecycle_state`（零出边迁移），将原裁决标记为 superseded/inactive，并铸造携带 `supersedes_conflict_set_id` 的新一代 `OPEN` `ConflictSet`。
   - **仍剩余两条及以上活跃未遗忘成员，且原处于 `RESOLVED` 或 `COEXISTENT_SCOPED` 并具备明确权威非决定性证据**：仅当权威裁决证据明确证明被遗忘成员非决定性且原裁决在清除全部已遗忘成员数据后仍有效时，方可保留原 `RESOLVED` 或 `COEXISTENT_SCOPED` 状态；证据缺失或存在歧义时必须 fail-closed 作废原裁决（对 `COEXISTENT_SCOPED` 迁移 `COEXISTENT_SCOPED -> UNDER_REVIEW`；对终态 `RESOLVED` 执行零出边 `lifecycle_state` 变更，将原裁决标记为 superseded/inactive 并铸造携带 `supersedes_conflict_set_id` 的新一代 `OPEN` `ConflictSet`）。

**非决定性证据的最低可验证条件：** 依前一分支保留原裁决时，必须存在已记录的权威裁决结果，且同时满足：(i) 明确点名被遗忘成员；(ii) 明确记录该成员对裁决结果不具决定性；(iii) 在清除被遗忘成员载荷之后仍可独立校验。留存记录缺少上述任一项，或证据在清除后无法重新校验的，一律视为存在歧义，必须按上述第 3 节第 3 项作废原裁决（对 `COEXISTENT_SCOPED`：剩余 `>= 2` 条活跃成员时迁移 `COEXISTENT_SCOPED -> UNDER_REVIEW`，不足两条时迁移至 `DISSOLVED`；对终态 `RESOLVED`：执行零出边 `lifecycle_state` 变更，将原裁决标记为 superseded/inactive，剩余 `>= 2` 条活跃成员时铸造携带 `supersedes_conflict_set_id` 的新一代 `OPEN` `ConflictSet`，不足两条时不铸造新 `ConflictSet`）。

## 4. Forget T1 同步失效集合与幂等重入等价性

Forget T1 定义单一完整的逻辑同步失效集合，其逻辑结果 `（a）`、`（b）`、`（d）` 必须在 T1 提交边界内原子执行；对 `（b）` 而言，原子结果是读取抑制加已提交的按资源失效义务（第 4.2 节）；`（c）` 中的跨资源物理擦除明确不在此原子边界内，由第 4.1 节管辖：

- （a）对覆盖目标执行遗忘生命周期投影；该投影仅建立逻辑不可见与围栏抑制，不得在 T1 阶段将规范 `Memory` 提前置为终态 `Forgotten`——终态转换须在 Owner I 全局完成标准达成后独立执行（见 `09-security-governance/global-forget-target-inventory-and-completion-evidence.md` 的全局完成证据向量）；
- （b）为每个受影响逻辑资源——`ConflictSet` 成员/聚合体、`TypedSupersedes` 边、主记录，以及派生向量索引与检索索引条目——建立读取抑制状态与持久的按资源失效义务。在线性化点处，原子结果是不可读取：覆盖该资源的 `ForgetFence` 已具权威性，因此自 T1 提交边界起，上述资源对一切受治理读取均被抑制，且记录其失效的义务随围栏一并提交。按资源失效记录本身在线性化点之后按第 4.2 节写入，必须持久、单调、幂等且可重放；其完成是擦除进度的证据，绝不是读取者所依赖的可见性机制；
- （c）对这些资源的物理擦除，不得声称属于 T1 原子边界：其必须在显式的按资源事务边界下执行，具备幂等重放、失败恢复与可验证完成，且不得假定跨独立存储的单一事务（第 4.1 节；`10-storage-consistency/storage-physical-consistency-contract.md` SC-17）；
- （d）持久化入队异步下游清理意图。

**全量等价重入不变量：** 在既有 `ForgetFence` 下幂等重入 Forget T1 时，必须重放与首次 T1 执行完全相同的原子逻辑集合 `（a）`、`（b）`、`（d）`，并必须独立重驱第 4.1 节的物理擦除路径 `（c）`，直至每个受影响资源都具备终态记录。重入分支不得跳过向量/派生索引条目、`ConflictSet` 成员或 `TypedSupersedes` 边的逻辑失效，不得跳过对未完成物理删除的重驱，也不得将 `（c）` 视为 T1 原子事务的一部分。

### 4.1 逻辑不可见性与跨资源物理删除

T1 的原子保证仅覆盖三类结果：逻辑不可见、`ForgetFence`/`RestoreFenced` 读取抑制，以及持久的清理意图入队，外加 `（b）` 的原子结果——对每个受影响资源的读取抑制，以及已提交的按资源失效义务。它不覆盖这些失效记录本身的跨资源同步写入：第 4.2 节要求记录在线性化点之后写入，且持久、单调、幂等、可重放。它同样不主张对独立存储的跨库单事务提交：`10-storage-consistency/storage-physical-consistency-contract.md` 的 SC-17 仍将跨资源 GID/COC 协调协议记录为未冻结、未证明，本契约不得假定该协议或任何等价的隐式原子性。

因此，`ConflictSet` 聚合载荷、`TypedSupersedes` 边、主记录以及向量/检索索引条目的物理删除，必须在显式的按资源事务边界下执行，并对每个受影响资源满足：参与者身份稳定、持久的 prepare 与终态记录、确定性重放，以及该资源单一已接受的终态裁决权威。该权威属于 Owner I：依据第 1 节与 `03-memory-brain/memory-lifecycle-manager.md` 第 10 节，Owner I 拥有权限、保留策略、物理擦除、备份与外部边界决策权，Owner D 拥有规范记忆生命周期执行、`ForgetFence` 与 Forget/Tombstone 传播职责。本契约不将物理擦除的执行指派给任何 Owner。任何执行按资源删除的组件都必须为其暴露可查询的 prepare/终态记录与目标状态；Owner D 必须提供依赖图与逐目标状态（`03-memory-brain/memory-lifecycle-manager.md` 第 10 节）；上述职责均不转移 Owner I 的物理擦除权威。每个不可逆的按资源删除在执行之前，必须获得可验证的 Owner I 擦除决定，或适用且绑定于覆盖该资源的 `ForgetFence` 与当前 `PermissionEpoch` 的 Owner I 保留/擦除策略授权；Owner I 之后对终态记录的接受是独立行为，不得成为 Owner I 在该资源擦除中的唯一参与。Owner D 记录的 `CanonicalSuppressionComplete` 不构成物理擦除证明，不等同于 Owner I 的接受，也不等于全局遗忘完成。仅当每个受影响资源都暴露经 Owner I 接受的终态记录时，Owner I 方可宣告全局遗忘完成；缺少该 Owner I 裁决时，不得将按资源执行聚合为全局完成声明。上述任一项缺失、不可验证，或资源不可达时，该资源必须保持逻辑抑制状态，并必须报告为未完成而非已完成。可验证完成意味着每个受影响资源都暴露经 Owner I 接受的、可查询的终态记录；部分执行不得表示为成功完成，与 Owner I 全局完成证据契约保持一致。

### 4.2 T1 线性化点与崩溃恢复

T1 的逻辑原子性是围栏中介的可见性保证，而非跨库物理事务。其唯一线性化点是权威 `ForgetFence` 的安装，该安装与持久的清理意图在任一受治理操作观测到围栏后状态之前完成提交：

1. **线性化点之前**，受治理的读取、写入、裁决或遍历可能观测到围栏前状态；此类操作必须在其自身的提交/可见性边界重校验，不得在围栏生效后提交（`CSFP-I07`）。
2. **线性化点及其之后**，每条受治理读取路径在返回状态前必须解析覆盖该资源的 `ForgetFence` 与抑制状态，从而任何读取者在围栏安装至其按资源失效记录完成之间，都无法观测到被覆盖的成员、聚合载荷、边或索引条目。某个资源的失效记录或抑制状态不可读取时，必须 fail-closed，绝不得暴露围栏前数据。
3. **`（b）` 的按资源失效记录与 `（c）` 的物理删除均在围栏后写入，且持久、单调、幂等。** 它们在独立存储之间的完成顺序不受约束；中途崩溃会留下权威围栏与持久清理意图，恢复过程必须重放未完成的记录与删除至终态记录，且不得回退已完成项。记录完成仅为擦除进度证据；对每个读取者的可见性，早在第 2 步由围栏与抑制解析在线性化点处确定。
4. **任何受治理读取都不得依赖跨库事务。** 读取者所依赖的原子性来自第 2 步的围栏与抑制解析；第 3 步的物理记录是擦除进度的证据，不是可见性机制。

在线性化点之前崩溃的 T1 执行不得留下围栏后观测；在其之后崩溃的执行必须使目标保持逻辑抑制并被报告为未完成，直至每个资源都具备终态记录。

## 5. 规范不变量（`CSFP-I01`–`CSFP-I07`）与负向向量

- `CSFP-I01`：`{OPEN, UNDER_REVIEW, RESOLVED, COEXISTENT_SCOPED, DISSOLVED}` 为 `ConflictSet` 唯一权威状态枚举（旧版小写标记 `{open, resolved, accepted_coexistence, retired}` 仅作为弃用别名保留）；遗留标签严格依据权威证据映射，否则 fail-closed 拒绝。
- `CSFP-I02`：所有 `ConflictSet` 与 `TypedSupersedes` 操作均对 `ForgetFence`、`PermissionEpoch` 与 `RestoreFenced` 执行 fail-closed 门控，并与 `ForgetFence` 安装线性化且在提交边界重校验。
- `CSFP-I03`：已遗忘成员的内容、摘要与元数据在自 T1 边界起的任何受治理读取路径上均不可取回；物理擦除的完成由经 Owner I 接受的按资源终态记录证明（第 4.1 节，SC-17），绝不从跨库事务推断。
- `CSFP-I04`：凡触及已遗忘端点的 `TypedSupersedes` 边均失效并排除出遍历路径。
- `CSFP-I05`：遗忘决定性成员将严格依照 `Gate-CM13-01-C` 作废既有的 `RESOLVED`/`COEXISTENT_SCOPED` 裁决：剩余活跃成员 `>= 2` 时，`COEXISTENT_SCOPED` 迁移 `COEXISTENT_SCOPED -> UNDER_REVIEW`，`UNDER_REVIEW` 保持 `UNDER_REVIEW`（严禁 `UNDER_REVIEW -> OPEN`），`OPEN` 保持 `OPEN`，终态 `RESOLVED` 执行零出边 `lifecycle_state` 变更并将原裁决标记为 superseded/inactive 同时铸造携带 `supersedes_conflict_set_id` 的新一代 `OPEN` `ConflictSet`；剩余活跃未遗忘成员不足两条时，任何非终态 `ConflictSet`（`OPEN`、`UNDER_REVIEW` 或 `COEXISTENT_SCOPED`）迁移至 `DISSOLVED`（弃用别名 `retired`）且零泄露，而终态 `RESOLVED` 执行零出边变更、将原裁决标记为 superseded/invalidated 且零泄露，并不铸造新 `ConflictSet`。
- `CSFP-I06`：Forget T1 幂等重入执行完整同步失效集合（含向量/派生索引失效），零跳步。
- `CSFP-I07`：基于围栏前快照的在途裁决或变更不得在权威 `ForgetFence` 生效后提交，且并发读取观测原子 T1 后可见性边界。

| 向量 | 输入 / 故障 | 必需结果 |
|---|---|---|
| `CSFP-NEG-01` | 持久化层返回未识别状态或缺少权威消歧证据的 `Adjudicated`/`Closed` 记录 | fail-closed；拒绝未映射或歧义状态标记 |
| `CSFP-NEG-02` | `RestoreFenced` 或 `ForgetFence` 权威缺失时读写 `ConflictSet` | fail-closed；零读取且零变更 |
| `CSFP-NEG-03` | 遗忘覆盖 `RESOLVED` 或 `COEXISTENT_SCOPED` 状态 `ConflictSet` 的决定性成员（或缺少非决定性证据） | 在 T1 使聚合载荷不可取回，作废原裁决（不得保留活跃的 `RESOLVED`/`COEXISTENT_SCOPED` 裁决）：对 `COEXISTENT_SCOPED`，迁移 `COEXISTENT_SCOPED -> UNDER_REVIEW`（`>= 2` 条活跃）或 `COEXISTENT_SCOPED -> DISSOLVED`（`< 2` 条活跃）；对终态 `RESOLVED`，依据 `Gate-CM13-01-C` 执行零出边 `lifecycle_state` 变更，将原裁决标记为 superseded/inactive，并铸造携带 `supersedes_conflict_set_id` 的新一代 `OPEN` `ConflictSet`（`>= 2` 条活跃）或不铸造新 `ConflictSet`（`< 2` 条活跃），全程零泄露已遗忘成员，并按第 4.1 节完成物理清除 |
| `CSFP-NEG-04` | 遗忘覆盖 `TypedSupersedes` 源端或目标端 | 边失效并从谱系/检索中排除 |
| `CSFP-NEG-05` | 存在带外遗留向量索引条目时触发 Forget T1 幂等重入 | 重放原子逻辑集合 `（a）`、`（b）`、`（d）`，在 T1 逻辑抑制遗留向量索引条目，并按第 4.1 节重驱其物理删除直至终态记录 |
| `CSFP-NEG-06` | 重入分支因围栏已存在而企图跳过逻辑索引失效或物理删除重驱 | 按违反 `CSFP-I06` 契约拒绝 |
| `CSFP-NEG-07` | 遗忘覆盖原处于 `OPEN` 状态的两成员 `ConflictSet` 之一 | 在 T1 使聚合载荷不可取回，使退化后的单成员集合迁移至 `DISSOLVED` 且零泄露（`CSFP-I05`），并按第 4.1 节完成物理清除 |
| `CSFP-NEG-08` | 基于围栏前快照的并发裁决与权威 `ForgetFence` 安装发生竞态 | 在提交边界重校验 fail-closed 拒绝或重试；零围栏后提交（`CSFP-I02`、`CSFP-I07`） |
| `CSFP-NEG-09` | 实现宣告全局遗忘完成，但某个按资源物理删除缺失、失败、缺少终态记录，或终态记录尚未获 Owner I 接受 | 按虚假完成拒绝；该资源保持逻辑抑制，结论为未完成（`CSFP-I03`、第 4.1 节、SC-17） |
| `CSFP-POS-01` | 遗忘覆盖成员数 `>= 3` 的 `RESOLVED` 或 `COEXISTENT_SCOPED` 状态 `ConflictSet` 之一（剩余活跃未遗忘成员 `>= 2`），且留存权威裁决记录在载荷清除后仍满足第 3 节全部三项非决定性条件 (i)–(iii) | 在 T1 使已遗忘成员载荷不可取回，按第 4.1 节完成物理清除，且可在不泄露已遗忘成员的前提下保留原 `RESOLVED` 或 `COEXISTENT_SCOPED` 状态（第 3 节第 3 项） |

## 6. 变更控制与非目标

对本契约的任何规范性修订均必须同步更新中英文镜像。`02-domain-model/relationships-and-provenance.md` 与 `03-memory-brain/memory-lifecycle-manager.md` 中的反向引用将由无写冲突的后续 PR 补充，以避免与并行赛道发生写冲突。本文不修改实现代码、CI 脚本、工作项索引或既有在途 PR 文件。
