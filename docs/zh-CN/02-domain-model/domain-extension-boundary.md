---
document_metadata:
  steward: "B Owner / Domain Model Architect"
  domain: "domain-model"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "PR #3078"
        - "Issue #3304"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Migrated from PR #3078 into a compliant non-frozen successor document per GOV-DOC-002 (historical-archive@1 freeze compliance); formal Owner ratification pending."
    usage_status: "Active"
    modification_status: "Modified"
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "domain-extension-boundary"
      - "phase-2-domain-extension"
      - "claim-revision"
      - "domain-model"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "02-domain-model/domain-extension-boundary.md"
    en: "docs/en/02-domain-model/domain-extension-boundary.md"
    zh-CN: null
    mirrors: []
---

# Phase 2 领域扩展规格

- Source: [`02-domain-model/domain-extension-boundary.md`](../../../02-domain-model/domain-extension-boundary.md)
- Source revision: 305b149b7403dc2aa33bb0179a59907f66eddd6e
- Work Item：GAP-05 / GAP-BASELINE-001
- Owner：B — Domain Model Architect
- 状态：PROPOSED — 仅规格；不代表实现、Schema 冻结或验收
- 基线：`1ad6c2cf67a228f597fcbe1c7149c328ecbf38e9`
- 语言配对：本文与 `docs/en/02-domain-model/domain-extension-boundary.md` 具有相同规范语义

## 1. 决策与范围

Phase 1 已实现为有明确边界的最小领域核心。Phase 2 有充分依据：Phase 1 领域文档和下游 G 契约要求不可变断言修订，以及比当前 Rust 模型更完整的规范指代对象和血缘语义。

这是对现有模型的**窄范围扩展**，不是替换 Phase 1，也不表示旧版领域总览中的所有概念都已获准立即实现。

Phase 2 范围：

1. 将 Claim 身份与不可变 ClaimRevision 状态分离。
2. 独立的 Fact / FactRevision Attestation 概念，但受 §8 的 D/I 边界决策约束。
3. 完整的领域级 Entity 身份和 Relation 类型化关联语义。
4. Evidence 记录及明确的 Claim/Relation Evidence 角色。
5. 显式 Provenance 血缘和类型化 MemorySource 关联。
6. 足以区分发生时间、记录时间和有效时间，且不虚构确定性的时间精度语义。

Phase 2 **不包括** Phase 3、运行时检索/排序、编译器提取、Context 规划/版本生命周期、BMCP Wire Schema、Storage DDL/事务机制、授权策略、密码学信任或物理 Forget 实现。



### Phase 分类说明

基线时 `02-domain-model/` 中的十份文件全部属于 Phase 1 范围；没有任何一份命名 Phase 2。六份基础模型文档描述了更广泛的逻辑 Schema，而 `phase-1-domain-model-freeze.md` 刻意冻结了较小的最小实现闭环。因此，本提案中的 Phase 2 标签，是 GAP-05 对当前 Rust crate 尚未表示的领域概念所采用的交付分组，**并不表示源文档原本将这些概念归类为 Phase 2**。现有 DECIDED 语义在此延续，不重新裁定；OPEN/CANDIDATE 事项继续保持未决。对于广义逻辑 Schema 中描述为 Phase 1、但未进入最小冻结范围且未出现在 Rust 模型中的概念，本提案将其记录为实现/表示缺口，而不是静默改写 Phase 1 决策历史。

## 2. 基于证据的缺口评估

| 缺失或建模不足的概念 | 被何处需要 | Phase 1 现状 | Phase 2 处置 |
|---|---|---|---|
| ClaimRevision 与精确 ClaimRevisionRef | `domain-model-overview.md` §2.4；`06-memory-context/context-versioning.md` §§13.2–13.3 要求精确不可变 ClaimRevision 引用 | 当前 `Claim` 合并了命题和断言状态；没有独立 Revision 类型 | 纳入 |
| Fact 与 FactRevision | Domain Overview §3.15；G Context Versioning §13.3 要求精确 FactRevision 引用 | Rust 无对应类型 | 纳入，但设 D/I 决策门 |
| Entity 身份元数据和生命周期 | `core-entities.md` §6；relationships/provenance 与 lifecycle 文档 | `Entity` 仅有 ID、类型、标签和 Scope | 纳入，扩展 Entity |
| 类型化 Relation 语义 | `core-entities.md` §7；`relationships-and-provenance.md` §§2–3 | `Relation` 仅有字符串类型、不透明端点和 Scope | 纳入，扩展 Relation |
| Evidence 来源/定位/可用性及关联角色 | `core-entities.md` §8；relationships/provenance §4 | `Evidence` 有来源、记录时间、Scope 和角色；缺少 kind、locator、观察时间、采集者、完整性及可用性 | 纳入，扩展 Evidence |
| Provenance 派生图和 MemorySource | `core-entities.md` §9；relationships/provenance §5 | `Provenance` 是扁平记录；`MemorySource` 已存在但字段不足 | 纳入，扩展 |
| 时间精度与显式有效时间语义 | `epistemic-and-temporal-semantics.md` §§5–6 | `TimeValue` 仅为字符串 Instant/Interval/Unknown；没有精度、时区、确定性或原始时间表达 | 纳入，扩展 |
| Context identity、budget、ContextVersion、delivery 和 reconciliation | `06-memory-context/`；GAP-02 | G 所有；Phase 1 已有 `MemoryContext` 和 `ContextEntry` | 不属于 B 范围；由 G 负责 |
| Producer ledger namespace、ForgetFence currentness 和 watermarks | `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` | 无对应领域类型；属于 D/H/I 权威和 BMCP 协议事项 | 不属于 B 范围 |
| Permission、Attestor 授权、安全主体和 Trust Root | `scope-and-permission-model.md`；BMCP currentness 契约 | Phase 1 刻意将 Scope 与 Permission 分离 | 不属于 B 范围；安全决策由 I 负责 |

G 契约构成明确的下游依赖：引用 ClaimRevision 或 FactRevision 的 ContextVersion 必须固定精确不可变 Revision，不得跟随当前 Claim Head。这不会把 ContextVersion 语义的所有权转移给 B。

BMCP 契约中的 ProducerWork Registration Ledger Namespace 和 ForgetFence Currentness Proof 并非缺失的领域实体。它们是具有明确 D/H/I 所有权的协议/治理构造。B 不得为它们创建影子领域类型。

### Phase 1 Local-first 隔离声明与候选决策区

Phase 1 边界是 `phase-1-domain-model-freeze.md` 中有明确范围的领域语义：Event → Memory → MemoryVersion → Claim → ScopeRef → Provenance 引用这一最小闭环、Scope/Permission 分离，以及不依赖模型和外部服务的确定性领域校验。该 Freeze 将 Phase 1 实施范围标记为 `DECIDED`，但其元数据中的正式批准状态仍为 Draft、证据核验状态仍为 Unverified；它不授权 Runtime、存储集成、生产实现或部署。`phase-1-memory-store.md` 要求每项操作具有非空且已解析的 Scope，并明确 Scope 兼容性不等于权限 Grant。独立的 `phase-1-storage-trait-contract.md` 存储适配器边界仅定义不依赖具体存储引擎的抽象、后端中立存储适配器契约（涵盖不可变 Version、当前版本 CAS、幂等记录与规范提交序列的可恢复提交边界，以及 Scope 授权、身份不匹配拒绝、基于 `expected_current_version` 的乐观并发控制与幂等语义——对相同键与相同请求摘要，后端可重放原始回执；对相同键但不同请求摘要，后端 MUST 返回 `IdempotencyConflict`）；该契约明确不证明跨进程或多主机线性一致性、分布式协调、故障转移安全、生产就绪性或部署拓扑。在本规格中，**Local-first** 仅表示仓库 Phase 1 的架构定位，而不代表上述后端中立存储适配器契约对后端部署施加本地限制；该契约不选择具体存储引擎，也不确立仅限本地、分布式或完整的部署拓扑。Phase 2 MUST NOT 破坏、重写或静默扩大 Phase 1 领域语义及这些有证据边界的持久化保证。所有 Phase 2 未决扩展统一归入**候选决策区（Candidate Decision Zone）**。每个 `PENDING` 或 `OPEN` 条目仍属未决、未批准、未冻结；不得将其表述为已冻结决议，也不得将其视为实施或反向回流相关语义的授权。

**Phase 1 领域边界不变量（仅限 Owner B 范围）：**
- MUST NOT 将未经批准的 Phase 2 Schema 或语义反向回流至 Phase 1。

只有在责任 Owner 完成登记的前置依赖和解除/退出条件，并针对精确版本/SHA 显式签收后，条目方可退出候选决策区。在此之前，原有 `PENDING` 或 `OPEN` 状态始终具有权威性。

## 3. Phase 2 领域定义

### 3.1 Claim 身份与 ClaimRevision

**Claim** 是一个命题的稳定身份。它包含 ClaimRef 以及该命题所属的 Scope 身份。它本身不是可变的断言状态。

**ClaimRevision** 是某个 Claim 的一个不可变断言状态。它包含 ClaimRevisionRef、ClaimRef、可选的精确父 ClaimRevisionRef、命题字段（subject、predicate、object、polarity 和实质限定条件）、epistemic status、valid-time 引用、Scope 引用、Evidence 引用、Provenance 引用、断言时间以及更正/修订原因。

**不变量（可测试）：**

- 每个 ClaimRevision 必须且只能引用一个已存在的 ClaimRef。
- 每个 ClaimRevisionRef 唯一标识一个不可变 Revision，且永不复用。
- 非初始 Revision 必须且只能有一个属于同一 ClaimRef 的父 Revision；初始 Revision 不得有父 Revision。
- Revision 被接受后不得原地修改；更正必须追加新 Revision。
- DOMAIN-MODEL-001 §2.4 的 CI-01 至 CI-08 将命题实质变化分类为 NEW_CLAIM，并要求显式血缘；CI-09 至 CI-13 将 Evidence/Provenance/状态/评估/编辑变化分类为 NEW_REVISION，并保留 ClaimRef。
- Scope 变化不得静默转移 ClaimRef；必须使用新的 ClaimRef 和显式血缘。
- 受治理身份分类存在歧义时必须拒绝自动分类；不得静默默认 NEW_REVISION。
- 下游引用（包括 G ContextVersion）只能解析精确 ClaimRevisionRef；不得用语义相似性或最新 Head 替代。

**与 Phase 1 的关系：** Claim 被细化而非移除。ClaimRevision 是新增类型。现有 Claim 中描述断言状态的字段迁移到 Revision 表示；稳定命题身份保留在 Claim 上。

### 3.2 Fact 与 FactRevision

**Fact** 是具有独立身份、受治理的 Attestation。它既不是高 Confidence 的 Claim，也不是 Verified Claim 的同义词。

**FactRevision** 是该 Attestation 的不可变修订。它绑定精确 FactRef 和 FactRevisionRef；精确 ClaimRevisionRef 集合；精确 EvidenceLinkRef 和 ProvenanceRef 集合（EvidenceRef 仅通过 EvidenceLink 可达；任何直接 EvidenceRef 字段均为仅用于迁移的非权威历史数据）；ScopeRef；valid-time 与 recorded/commit-time 引用；Attestor 引用；精确 Attestation Method 标识/版本；I AuthorizationDecisionRef；结果、理由及更正/撤销血缘。

**不变量（可测试）：**

- FactRef、FactRevisionRef 与 ClaimRef、ClaimRevisionRef 相互独立。
- 每个 FactRevision 固定一个或多个精确 ClaimRevisionRef；不得跟随 Claim 当前 Head。采用多值集合是因为 `domain-model-overview.md` §8.1 第 3 项（Shared Fact visibility） 明确写道：“A FactRevision linked to multiple ClaimRevisions may remain visible only if every disclosed dependency is independently authorized and not suppressed by an applicable Forget decision.” 空集合由 `FactRevision::validate` 拒绝。
- 每个 FactRevision 固定精确 EvidenceLinkRef、ProvenanceRef 和一个 Scope 身份；FactRevision 不拥有直接的权威 EvidenceRef 字段（依据 `core-entities.md` §5A 与 `relationships-and-provenance.md` §5A，任何直接 EvidenceRef 字段均为仅用于迁移的非权威历史数据）。
- Confidence 单独存在以及 Verified 状态单独存在均不得创建 Fact。
- 更正、撤回或重新评估必须追加 FactRevision；不得覆盖历史 Revision。
- 缺少必需授权引用或授权引用未解析的 FactRevision，不具备被接受并规范发布的资格。
- 共享 Fact 不会授予对其关联 ClaimRevision、Evidence 或 Provenance 的访问权。

**与 Phase 1 的关系：** 两种类型均为新增，不替换 Claim 或 Evidence。

**已裁定语义决策——固定 ClaimRevision 被撤回后的处理（参见 `domain-model-overview.md` §3.16、`OWNER-DECISION-FACT-RETRACTION-001`）：** 在本裁定之前，规范来源未决定：当 FactRevision 固定的某个精确 ClaimRevision 后续被标记为 `Retracted` 时，该 FactRevision 应如何处置。`epistemic-and-temporal-semantics.md` §2、§9 规定 Claim 状态变更采用追加式历史并保留历史断言；`domain-model-overview.md` §3.15 和 `OWNER-DECISION-FACT-CLAIM-001` §2、§5 要求 Fact 固定精确、不可变的 ClaimRevision，但此前未规定该撤回状态如何影响 Fact。**已选定候选方案 3**：原 FactRevision 保持不变，追加一条后继 FactRevision，其 `outcome` 为 `FactOutcome::Revoked`，并记录非空的 `correction_or_revocation_reason`。该方案**不需要新增任何类型**——`FactOutcome::Revoked`、`parent_revision_ref` 与 `correction_or_revocation_reason` 均已存在，且 `FactRevision::successor()` 已强制父级同属一个 `FactRef`。候选 1 被 §8.1 第 3 条排除：Fact 的可见性本就对所有已披露依赖取合取。候选 2 被本节自身「不得新增 `retracted` 字段」的禁令以及追加式修订不变式排除。撤回不等于 Forget：被撤回的 FactRevision 仍可历史读取，而被遗忘的 Memory 变为不可读。传播不是自动发生的。仍未定义：触发者、作用范围（一条还是全部固定的 ClaimRevision）、混合依赖的处理方式、以及读取路径行为。

**PENDING CROSS-OWNER DECISION：** I 必须定义/批准 Attestor 主体身份、授权决定语义，以及授权引用的安全含义。D 必须确认 Fact/FactRevision 的规范提交、Revision 和 Forget/依赖语义。在两个决策绑定到同一精确契约版本之前，这些字段仅是语义占位引用；实现不得自行推断授权或规范接收结果。

### 3.3 Entity 身份

Entity 仍是具有身份的指代对象，并扩展 identity status、aliases、带 Scope 的外部标识符、身份 Evidence、当前身份/Profile 版本引用，以及 merge/split 血缘引用。

**不变量（可测试）：**

- EntityRef 是不透明、类型化、稳定且永不复用的标识符。
- 显示标签、别名、mention 文本或 embedding 相似性本身不能证明身份相同。
- 外部标识符必须命名空间化；唯一性只在声明的命名空间和适用 Scope 内评估。
- 指代对象发生变化不是标签更正：必须创建新 Entity 身份和显式血缘。
- Merge/split 必须保留源身份和可审计的重定向/引用迁移记录；不得静默重写历史引用。
- 合并后的 Entity 必须标识其后继；拆分必须标识结果身份及引用的受治理分配。
- Identity status 与 Memory lifecycle 相互独立。

**与 Phase 1 的关系：** 在语义层面扩展现有 Entity。本规格不强制新增独立 EntityVersion 类型；不可变身份/Profile Revision 的存储方式由 D/Storage 决定。

**PENDING CROSS-OWNER DECISION：** D 必须决定 Entity 身份变更和 merge/split 血缘如何提交，以及如何迁移规范引用而不重写不可变历史。

### 3.4 Relation

Relation 仍是类型化关联，并扩展为具有类型化端点、方向性、结构化限定条件、可选 valid time、epistemic status、Evidence 引用和 Relation lifecycle state。

**不变量（可测试）：**

- 两个端点都是类型化引用，且端点类型均被注册的 Relation 定义允许。
- Relation 类型、方向性、逆向/对称行为和唯一性必须依据带版本的词汇表校验。
- 共同出现或 embedding 相似性不能创建 Relation。
- 缺少 valid time 表示未指定/未知，不代表永恒有效。
- 跨 Scope Relation 引用必须有明确共享授权；Scope 兼容本身不授予权限。
- proposed、active、superseded、retracted 是不同 Relation 生命周期状态，不得与 MemoryLifecycle 或 Claim epistemic status 混用。
- 撤回/替代必须保留历史和原因；不得原地重写语义。

**与 Phase 1 的关系：** 在语义层面扩展现有 Relation。本规格不定义 Relation 词汇注册表或物理图表示。

**PENDING CROSS-OWNER DECISION：** D 必须确认 Relation 变更的规范持久化/版本及引用一致性。I 拥有跨 Scope 引用的授权语义。精确 Relation 词汇治理流程在 B 的领域范围内仍为 OPEN，本规格不予冻结。

### 3.5 Evidence

Evidence 仍是支持、反驳、限定或提供上下文的来源材料/观察。扩展字段包括 Evidence kind、类型化来源引用、可选 locator/content 引用、观察时间、采集者 ActorRef、完整性 Digest、来源可靠性引用和可用性状态。

**不变量（可测试）：**

- 每个 Evidence 具有一个稳定 EvidenceRef、一个类型化来源引用、至少一个 ScopeRef 和记录时间。
- 证据角色由 `EvidenceLink.role` 相对于其精确目标修订独占拥有（遵循受治理的 `EvidenceLink` 角色词汇表，包括 `supporting`、`contradicting`、`contextual` 与 `context_only`）；`Evidence` 记录本身严禁（MUST NOT）拥有面向特定目标的证据角色（依据 `core-entities.md` §8、`relationships-and-provenance.md` §4 与 `epistemic-and-temporal-semantics.md` §4.1）。
- Evidence 不是 Confidence 分数，也不是 Provenance 记录。
- 仅有可变外部 URL 不构成持久保留的 Evidence。
- 来源 Payload 不可用/受限/已遗忘时必须显式表示；不得重建或伪造缺失内容。
- Evidence 可见性必须独立授权，且可以比关联 Memory 或 Claim 更窄。
- 新增 Evidence 不改变 Claim 身份；当断言的 Evidence 状态发生变化时，应创建 ClaimRevision。

**与 Phase 1 的关系：** 在语义层面将现有 Evidence 扩展为来源级记录。依据 `core-entities.md` §8 与 `relationships-and-provenance.md` §4，任何历史 Phase 1 的 `Evidence` 级 `EvidenceRole` 字段均仅为非权威迁移遗留数据；权威证据角色完全归属于 `EvidenceLink.role`。

**PENDING CROSS-OWNER DECISION：** I 拥有受保护来源 Payload 的访问/授权及隐私分类。D 拥有规范保留和 Forget 依赖处理。B 不定义这两类策略。

### 3.6 Provenance 与 MemorySource

Provenance 是显式派生血缘记录。扩展字段包括 target 引用、类型化/带版本的 source edges、派生类型、method/component 版本引用、derived-at 时间、输入 Digest 引用、父 Provenance 引用，以及明确的 unavailable reason。

MemorySource 是 MemoryVersion/派生资产与一个来源之间的类型化关联，包含来源角色、可选 locator、Scope 和创建时间。

**不变量（可测试）：**

- 每个派生规范 Revision 必须具有至少一条完整血缘路径，或具有经其治理策略接受的显式 unavailable reason。
- 每条 source edge 必须标识来源对象；存在带版本来源时必须标识精确版本。
- Provenance 解释来源/派生过程；Evidence 提供支持材料，两者不可互换。
- Method/model 身份是过程元数据，不是正确性证明。
- 来源材料缺失时必须标记 unavailable，不得伪造。
- Provenance 历史只能追加；更正应增加血缘，不得重写旧 Provenance。
- MemorySource 不会将来源材料变成结果 Memory，也不隐含读取来源的权限。
- 具有共同祖先的重复派生物不能仅因重复就成为独立佐证 Evidence。

**与 Phase 1 的关系：** Provenance 和 MemorySource 均为扩展；MemorySource 已在 Rust 中存在，但建模不足。

**PENDING CROSS-OWNER DECISION：** D 必须确认 Provenance edge 和 MemorySource 引用的原子/可恢复提交及 Forget 依赖语义。E 拥有编译派生方法和输入 Digest 的生产语义；B 不定义 E 的流水线。

### 3.7 时间语义

扩展 TimeValue/TemporalRef，以保留精度、时区、确定性、来源表达，以及 Event Time、Recorded At、Valid Time 和（若由 D 采纳）规范提交/事务时间之间的区别。

**不变量（可测试）：**

- 未知时间必须显式表示，绝不能视为永恒有效。
- Event Time、Recorded At、Valid Time 和保留时间是不同维度，不得互相替代。
- 近似时间或来源报告时间必须保留来源表达及不确定性；规范化不得虚构精度。
- 适用区间语义时，Valid interval 使用声明的半开区间约定 [start, end)。
- 时间点断言必须具有时间点语义，不得扩展为虚构时长。
- 解析失败必须保留原始文本，并产生显式 unknown/un-normalized 值。
- 时间变化必须通过 Revision 表达；不得覆盖历史有效时间。

**与 Phase 1 的关系：** 扩展 TimeValue 和 TemporalRef；现有 Instant/Interval/Unknown 变体需要兼容映射。

**PENDING CROSS-OWNER DECISION：** D 必须决定规范提交/事务时间属于领域对象，还是仅属于规范存储元数据。F 拥有时间查询行为；本规格不定义检索语义。

### 3.16 已裁定：固定 ClaimRevision 撤回后向 FactRevision 的传播

**状态：已由 `OWNER-DECISION-FACT-RETRACTION-001` 裁定 —— 选定候选方案 3（追加一条抑制性修订）。**

裁定出处：GitHub Issue #265，评论 7064801226 — https://github.com/oahcom/AiMemoryBrainArchitecture/issues/265#issuecomment-7064801226

每个 FactRevision 固定一个或多个精确、不可变的 ClaimRevisionRef 值。当其中一个被固定的 ClaimRevision 后续被赋予 `Retracted` 时，不得修改或删除该 FactRevision，也不得改写其固定的 `ClaimRevisionRef` 值。受治理的响应方式是：追加一条后继 FactRevision，其 `outcome = FactOutcome::Revoked`，`parent_revision_ref` 指向先前修订，且 `correction_or_revocation_reason` 非空。该方案不需要新增任何类型：`FactOutcome::Revoked`、`parent_revision_ref` 与 `correction_or_revocation_reason` 均已存在，且 `FactRevision::successor()` 已强制父级同属一个 `FactRef`。

候选 1（继续可见）被 `domain-model-overview.md` §8.1 第 3 条排除：Fact 的可见性本就对每一项已披露依赖取合取。候选 2（标记失效）被本节禁止新增可变 `retracted` 字段的规定、以及 §3.15 与 `epistemic-and-temporal-semantics.md` §2、§9 的追加式修订不变式排除。

撤回不等于 Forget：被撤回的 FactRevision 仍可历史读取与审计，而被遗忘的 Memory 变为不可读。传播不是自动的；任何实现都不得仅凭 ClaimRevision 变为 `Retracted` 就推断出处置结果，必须有一次显式授权的调用。

仍刻意未定义：触发者（由哪个主体或进程传播、依据何种授权）、作用范围（一条还是全部固定的 ClaimRevision）、混合依赖的处理方式、读取路径行为。实现 MUST NOT 向 FactRevision 新增 `retracted` 字段，MUST NOT 改写既有 FactRevision 来表示撤回，也 MUST NOT 在本地自行选择或推断上述四项。

## 4. Phase 2 排除项与 Owner 边界

本规格刻意不向 `memory-domain` 新增以下内容：

- G 所有的 ContextIdentity、ContextBudget、ContextVersion、ChangeSet、delivery intent、reconciliation 或 applied-delivery lifecycle。现有 MemoryContext/ContextEntry 保持为有界 Phase 1 领域引用；Context 行为由 G 负责。
- H 所有的 BMCP message、wire field、schema version、ProducerWork Registration Ledger namespace 和 delivery/fence proof 表示。
- D 所有的 Canonical Memory Authority、commit cursor、ForgetFence state machine、producer admission ledger、持久化事务协议和物理 Forget 语义。
- I 所有的 principal、认证身份、凭据、grant、permission policy、Attestor 授权、隐私和 trust-root 决策。
- E 所有的 compiler stage、extraction、inference、model/method 执行和派生记忆生产。
- F 所有的 retrieval、ranking、activation 和 temporal query 执行。

ScopeRef 仍是领域适用范围/命名空间引用，不是授权 Grant。OPEN 的 Scope composition algebra 不会被本扩展静默裁定；其目标候选规范见 [Formal Scope Composition Meet-Semilattice Algebra and Shared-Scope `I-20` Quarantine Contract](formal-scope-composition-algebra-contract.md)（`Under-Review` / `Candidate` / `Unverified`），仍待正式冻结及 ADR 签署。

## 5. 对 Phase 1 Rust 模型的迁移影响

基线 `crates/memory-domain/src/lib.rs` 为 679 行、13 个单元测试。本规格不修改该文件。未来获得授权的实现将影响以下现有声明/验证/测试：

| 现有代码区域 | 未来所需变更 |
|---|---|
| `Claim` 结构体与 `Claim::validate` | 将稳定命题身份与不可变 ClaimRevision 断言字段分离；增加 Revision parent 和精确引用校验 |
| `MemoryVersion.claims` 与 `MemoryVersion::validate` | 用精确不可变 ClaimRevision 引用/快照替换或版本化嵌入 Claim 快照表示；与 D 协调规范持久化 |
| `Entity` 结构体 | 增加 identity status、aliases、带 Scope 的外部标识符、identity Evidence 和 merge/split 血缘 |
| `Relation` 结构体 | 将非类型化端点 ID 替换为类型化引用；增加 directionality、qualifiers、valid time、epistemic/lifecycle state 和 Evidence 引用 |
| `Evidence` 与 `EvidenceLink.role` | 在 `Evidence` 上增加 kind、类型化来源、locator、观察/记录时间、collector、integrity 和 availability；将权威证据角色独占收敛至 `EvidenceLink.role`（历史 `EvidenceRole` 仅保留为非权威迁移数据） |
| `Provenance` 与 `MemorySource` | 增加类型化 target/source edges、派生 method/version、输入 Digest、parent lineage 和显式不可用状态 |
| `TimeValue` 与 `TemporalRef` | 增加 precision/timezone/certainty/source phrase 和显式 valid-time 表示，不与 recorded time 混淆 |
| `DomainError` | 增加类型化引用错误、Revision parent/identity 不匹配、Relation endpoint 无效、身份分类歧义和血缘不完整等确定性错误 |
| 构造器及现有 13 个测试 | 更新 fixtures 并增加不变量测试；保留 Phase 1 行为和回归覆盖 |

由于当前未授权实现，本规格不规定逐行补丁。迁移必须保留既有序列化数据，或使用明确版本化的转换。只有当命题身份和历史无歧义时，旧 Claim 记录才可映射为初始 ClaimRevision。存在歧义的记录必须隔离并交由受治理流程解决；不得自动合并或静默分配新身份。

## 6. Phase 2 必需测试清单

未来实现至少必须提供以下确定性测试：

- DM2-01：多个 Revision 之间 ClaimRef 稳定，ClaimRevisionRef 唯一。
- DM2-02：无效/不匹配的 Revision parent 被拒绝；已接受 Revision 不可变。
- DM2-03：所有 CI-01–CI-13 分类向量产生规定的 NEW_CLAIM/NEW_REVISION 结果。
- DM2-04：精确 ClaimRevisionRef 解析；禁止替换为当前 Head。
- DM2-05：Fact 与 Claim 身份不同；每个 FactRevision 固定一个或多个精确、不可变的 ClaimRevisionRef，以及其 EvidenceLinkRef 和 Provenance 引用。
- DM2-06：缺失或无效的 I 授权引用阻止 Fact 发布（I 决策冻结之后）。
- DM2-07：Entity label/alias 不会合并身份；指代对象变化要求新身份和血缘。
- DM2-08：无效类型化 Relation endpoint 和未注册 Relation 类型被拒绝。
- DM2-09：Relation 的时间/Scope/lifecycle 维度保持独立。
- DM2-10：`EvidenceLink.role`、Evidence availability 和 source Scope 独立执行约束。
- DM2-11：Provenance source/version lineage 或显式 unavailable reason 为必需项。
- DM2-12：共同来源祖先不得被计为独立 Evidence。
- DM2-13：未知/近似时间不得升级为精确时间或永恒有效。
- DM2-14：Phase 1 序列化/迁移兼容性及全部 13 项 Phase 1 回归测试保持有效。

这些是未来实现的验收要求，不代表测试已经编写或运行。

## 7. 明确保留的未决事项

- Relation vocabulary registry 的治理及兼容/版本策略。
- 正式 Scope composition algebra 仍保持 OPEN，待正式冻结与 ADR 签署；目标候选规范见 [Formal Scope Composition Meet-Semilattice Algebra and Shared-Scope `I-20` Quarantine Contract](formal-scope-composition-algebra-contract.md)（`Under-Review` / `Candidate` / `Unverified`）。
- 模糊/近似时间的规范表示细节。
- Entity Profile Revision 是否需要一等 EntityVersion 类型。
- Provenance DAG 的环和压缩策略。
- 物理 Schema、DDL、序列化和公开 API。
- D 规范提交/Forget 集成。
- I 安全/Attestor 授权契约。
- H Wire 映射和 Schema。
- 实现及符合性状态。

## 8. 候选决策区与跨 Owner 决策登记表

| ID | 候选扩展项与准确问题 | 责任 Owner | 前置依赖 | 解除/退出条件 | 状态 |
|---|---|---|---|---|---|
| B-P2-XO-01 | B 可以存储何种精确的领域侧 Attestor 引用？哪个 I 签发的 AuthorizationDecisionRef 能证明 Attestor 对该 Fact/Scope/Method 有授权？ | I（安全权威）、B（领域绑定）；D 确认持久化处理 | Fact/Scope/Method 引用形态；I 安全侧契约；D 规范引用持久化约束 | I 发布/接受安全侧引用契约；B 与 I 对同一精确版本/SHA 达成一致；D 确认规范持久化引用处理 | PENDING CROSS-OWNER DECISION |
| B-P2-XO-02 | ClaimRevision/FactRevision 及其 Evidence/Provenance edge 适用何种规范提交、不可变 Revision、依赖登记和 Forget 语义？ | D，与 B 协作 | 精确领域引用及受影响的 Revision/Evidence/Provenance 依赖边 | D 接受精确领域引用/提交边界及依赖/Forget 处理；B 记录双方认可的绑定，不修改 D 契约 | PENDING CROSS-OWNER DECISION |
| B-P2-XO-03 | Entity merge/split 身份血缘和历史类型化引用迁移如何提交，同时不重写不可变历史？ | D，与 B 协作 | 领域侧 merge/split 血缘含义及历史类型化引用影响 | D 确认规范提交/历史机制；B 仅冻结领域侧含义 | PENDING CROSS-OWNER DECISION |
| B-P2-XO-04 | Relation 跨 Scope 引用如何授权，策略决定如何绑定类型化端点？ | D、I，与 B 协作 | 类型化 Relation 端点与 Scope 引用语义；D 规范持久化/版本约束；I 授权边界 | D 确认规范持久化/版本及引用一致性；I 定义授权绑定；B 保留 Scope 语义，不定义 Grant | PENDING CROSS-OWNER DECISION |
| B-P2-XO-05 | 规范提交/事务时间属于领域时间对象，还是仅属于存储元数据？ | D，与 B 协作；F 负责时间查询行为 | D 对规范提交/事务元数据的归属决定；F 时间查询边界 | D 明确提交时间归属；F 保留时间查询行为；B 据此调整 TemporalRef，不预设存储或检索语义 | PENDING CROSS-OWNER DECISION |
| B-P2-CDZ-01 | Relation Vocabulary Registry 治理：谁负责类型化 Relation 定义的词汇增加、兼容性和版本管理？ | B | 既有类型化 Relation 端点语义；现有 OPEN/CANDIDATE 词汇事项 | B 针对精确版本/SHA 记录明确的词汇治理及兼容/版本决策；在此之前词汇事项保持未决 | OPEN / CANDIDATE |
| B-P2-CDZ-02 | Evidence 受保护载荷访问、隐私分类、保留和 Forget 行为受何种控制？ | I、D，与 B 协作 | Evidence 来源/定位/完整性模型；I 隐私/安全边界；D 保留和 Forget 权威 | I 与 D 发布/接受精确的访问/隐私及保留/Forget 契约；B 仅针对精确版本/SHA 记录领域绑定 | PENDING CROSS-OWNER DECISION |
| B-P2-CDZ-03 | Provenance 与 MemorySource 适用何种派生方法/摘要以及规范提交/Forget 边界？ | D、E，与 B 协作 | Provenance/MemorySource 领域形态；E 派生方法/摘要语义；D 提交和 Forget 边界 | D 与 E 明确接受方法/摘要及提交/Forget 契约；B 仅针对精确版本/SHA 记录双方认可的领域绑定 | PENDING CROSS-OWNER DECISION |

以上所有条目均处于**候选决策区（Candidate Decision Zone）**。其状态均为 `PENDING` 或 `OPEN`；没有任何一项属于已冻结决议、已批准事项或实施授权。只有责任 Owner 完成所述前置依赖、满足解除/退出条件，并针对精确版本/SHA 显式签收后，条目方可退出候选决策区。本规格不单方面决定安全、规范持久化、Forget 或 Wire 语义。

## 9. Phase 边界与状态

本分支的 Phase 2 实现状态：

| 规格条目 | 状态 | 可执行证明 |
|---|---|---|
| ClaimRef / ClaimRevisionRef / ClaimRevision | TYPED | `dm2_01_claim_revision_parent_must_belong_to_same_claim`；`dm2_02_claim_revision_is_append_only_and_immutable` 在追加后继 Revision 前后序列化父 Revision，并证明字节完全一致；恢复的 Phase 1 断言：`claim_revision_ref_constructs_and_validates`、`claim_revision_ref_rejects_empty_id`、`claim_revision_constructs_and_preserves_stable_identity_across_revisions`、`claim_revision_rejects_empty_scope_and_empty_reference`；compile-fail doctest 证明不同引用类型混用及修改操作会被拒绝 |
| FactRef / FactRevisionRef / Fact / FactRevision | TYPED | `dm2_03_fact_refs_are_distinct_and_fact_pins_exact_claim_revision`；`dm2_09_fact_pinning_does_not_follow_claim_head_after_append` 追加 Claim Revision 2 后，解析 Fact 固定的 Revision 1，证明引用未跟随 Head；`dm2_04_fact_cannot_be_constructed_without_claim_evidence_provenance`；恢复的 Phase 1 断言：`fact_revision_ref_constructs_and_validates_independently`、`fact_revision_ref_rejects_empty_id`、`fact_revision_constructs_and_binds_exact_claim_revision_and_authorization`、`fact_revision_rejects_missing_method_scope_and_empty_references`；`fact_with_placeholder_attestor_validates_today` 固定已知占位窗口；compile-fail doctest 证明仅凭 confidence/Verified 无法构造 Fact |
| ClaimRef / FactRef 构造 | TYPED | 恢复的 Phase 1 断言：`claim_ref_constructs_and_validates`、`claim_ref_rejects_empty_id`、`fact_ref_constructs_and_validates_independently`、`fact_ref_rejects_empty_id`；`all_macro_generated_refs_reject_empty_id` 覆盖全部十种宏生成引用类型的空 ID 拒绝；同时覆盖构造器和反序列化后的空 ID 校验 |
| Entity 身份扩展 | TYPED | `dm2_05_entity_merge_requires_successor_lineage_but_alias_does_not` 证明 A 指向后继 B、B 不反向指向 A，且 A 的 aliases/带 Scope 外部标识符迁移到 B |
| Relation 类型化端点及有效时间区分 | TYPED | `dm2_06_relation_endpoint_kind_is_checked_against_definition` 在词汇表仅允许 (Entity, Entity) 时拒绝 (Entity, Claim)；`dm2_08_unknown_valid_time_is_not_timeless` |
| Evidence 扩展 | TYPED | `dm2_07_evidence_extension_requires_integrity_and_scope` |
| Provenance 图扩展 | NOT TYPED | 仅新增 `ProvenanceRef` newtype；尚无扩展后的 Provenance 记录或 DAG 校验 |
| MemorySource 扩展 | NOT TYPED | 本轮明确排除 |
| 时间精度/时区/确定性扩展 | NOT TYPED | 仅类型化并测试了 Relation 的 Unknown 与 AllTime 有效时间区别 |
| I 授权与 Attestor 语义 | PLACEHOLDER ONLY — 已知可构造窗口 | `pending_i()` 为公开方法；`FactRevision::validate` 无法区分占位值与真实 I 签发引用。`fact_with_placeholder_attestor_validates_today` 有意固定此行为；关闭窗口需要 I 的契约及不可伪造、可验证的引用 |
| D 规范提交语义 | PLACEHOLDER ONLY — 已知可构造窗口 | `pending_d()` 为公开方法；`FactRevision::validate` 无法区分占位值与真实 D 提交引用。关闭窗口需要 D 的契约及不可伪造、可验证的引用 |
| 固定 ClaimRevision 被撤回后的 Fact 处置 | 已裁定 | `OWNER-DECISION-FACT-RETRACTION-001` 选定候选方案 3：追加一条 `FactOutcome::Revoked` 的后继 FactRevision。不新增 `retracted` 字段，不改写既有 FactRevision。传播触发者、范围、混合依赖处理与读取路径行为仍未定义 |

Entity、Relation 和 Evidence 的 Phase 1 结构体保持源码兼容；Phase 2 语义通过新增扩展记录表达。同样地，在当前增量实现中，Phase 1 的 Claim 结构体保持源码兼容且不发生破坏性变更，ClaimRevision 作为新增扩展类型引入；§3.1 中将断言状态字段从 Claim 迁移至 ClaimRevision 的表述属于 Phase 2 目标逻辑表示，而非 Phase 1 结构体的破坏性迁移。Fact 构造必须提供完整的初始 FactRevision 及其必需的 I/D 占位字段。

- Phase 1：有界领域核心已实现；本提案不重新开启 `phase-1-domain-model-freeze.md` 中标记为 DECIDED 的语义。该 Freeze 的正式批准及证据核验元数据仍分别为 Draft 和 Unverified。
- Phase 2：上述条目仅在表中注明的范围内达到 TYPED；NOT TYPED 条目仍未完成。实现尚未接受，必须经过独立复审。
- Phase 3：未评估，且不声称完成。

上述 Phase 1 领域边界仍是基线，并与 Phase 2 候选决策区严格隔离。此处引用的持久化行为仅限抽象、后端中立的存储适配器契约（`phase-1-storage-trait-contract.md`），不代表任何具体存储引擎、分布式运行能力或完整部署架构。上表中的 `TYPED` 条目仅为分支内增量候选类型实验，不代表验收或 Schema 冻结。在满足 §8 解除/退出条件之前，任何 Phase 2 候选 Schema 或语义均不得反向回流 Phase 1。

代码和测试已提交到本分支。测试执行情况另行报告；不声称自我批准或验收。
## 10. 参考资料

以下仓库资料均在基线 `1ad6c2cf67a228f597fcbe1c7149c328ecbf38e9` 回读：

- `02-domain-model/domain-model-overview.md`
- `02-domain-model/core-entities.md`
- `02-domain-model/relationships-and-provenance.md`
- `02-domain-model/epistemic-and-temporal-semantics.md`
- `02-domain-model/lifecycle-model.md`
- `02-domain-model/scope-and-permission-model.md`
- `02-domain-model/phase-1-domain-model-freeze.md`
- `02-domain-model/phase-1-memory-store.md`
- `02-domain-model/phase-1-storage-trait-contract.md`
- `crates/memory-domain/src/lib.rs`
- `06-memory-context/context-versioning.md`
- `06-memory-context/context-architecture.md`
- `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`
- `14-ai-development/work-items/GAP-BASELINE-001.md`
- `14-ai-development/prompts/owners/B/owner-session-v2.md`
- `14-ai-development/prompts/global/chatgpt-session-contract-v1.md`
