---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3200 (COG-20261209-04)"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "与 06-memory-context/context-budget-and-sufficiency.md 对齐的中文镜像（Issue #3200）；实现未验证。"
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "06-memory-context/context-budget-and-sufficiency.md"
    en: "docs/en/06-memory-context/context-budget-and-sufficiency.md"
    zh-CN: null
---

<!-- source-revision: 4219295fb3c04fb3ec5cdb948d410574b2263a9f -->
<!-- bilingual-pair: ../../en/06-memory-context/context-budget-and-sufficiency.md -->

# 上下文预算与充分性

**状态：** DECIDED 多维策略；CANDIDATE 优化；TO_VALIDATE 阈值

**负责人：** Session G

## 1. 目的

Budget Manager 在有界受管区域内分配上下文资源，同时保留任务所需的覆盖维度、溯源链与不确定性。充分性（Sufficiency）评估的是所选 Context 是否覆盖任务必需的信息维度，而非是否选出了分数最高的 Top-K 记忆。

满足预算的 Context 仍可能不充分；对某一任务充分的 Context 对另一任务可能不充分。本规范不假设存在通用分数或 Top-K 阈值。

## 2. 预算维度

预算是一个多维向量：
- 目标分词器/模型配置下的 Token 预算；
- 序列化字节预算与传输/封包上限；
- 最大 Entry 数与不重复规范引用数；
- 最大关系扇出与溯源深度；
- 规划/提交/投递延迟预算；
- 刷新频率与 CPU/内存开销；
- 压缩成本与预期展开成本；
- 分层保留容量与受保护条目约束。

分词器/模型身份是渲染约束，而非规范记忆依赖。保守字节/计数上界回退（`BYTE_RATIO_FALLBACK`，§10.1）**仅适用于**已注册 `tokenizer_profile`（`adapter_tokenizer_profile_id`）且 `EXACT_PREFLIGHT_API` 与 `LOCAL_BPE_ESTIMATE` 均不可用的场景（必须严格沿 `EXACT_PREFLIGHT_API -> LOCAL_BPE_ESTIMATE -> BYTE_RATIO_FALLBACK` 降级并输出审计记录；在精确或本地分词器可用时严禁直接显式选择或绕过降级链路直达 `BYTE_RATIO_FALLBACK`）；任何未注册、`"UNKNOWN"`、为空（null）或省略的 `tokenizer_profile` 必须（MUST）立即以 `ERR_UNKNOWN_TOKENIZER_PROFILE` 失败封闭拒绝，严禁静默回退。

## 3. 充分性维度

Planner 声明任务特定的需求配置并评估以下 10 项维度：
1. **语义覆盖：** 必需的概念、事实、流程或约束。
2. **实体覆盖：** 任务关键实体及消歧身份。
3. **关系覆盖：** 必需的关系/依赖，而非仅实体名称。
4. **环境覆盖：** 正确的世界/存档/租户/项目状态。
5. **时间有效性：** 当前有效时间；排除过期/被取代修订。
6. **证据覆盖：** 关键声明保留支撑证据/溯源引用及认知标签。
7. **风险覆盖：** 相关危害、不可逆后果与隐私/安全警告（作为数据）。
8. **不确定性覆盖：** 未决冲突、缺失观测与置信度限制。
9. **新鲜度/完整性：** 规范/索引水位足够新；显式暴露截断与滞后。
10. **非冗余性：** 同义改写不得在无覆盖增益时消耗预算。

每项需求标记为满足、部分满足、缺失、冲突或未知，并附来源引用与依据。

## 4. 规划算法

1. 基于结构化任务/意图/遥测及显式 Agent 需求构建需求图，不推断私有 CoT。
2. 识别强制锚点：Scope、环境身份、任务不变量、关键风险与不确定性。
3. 向 F 请求带作用域过滤与覆盖分类的候选集。
4. 重新授权并规范校验每个候选；拒绝过期/撤回/遗忘/不合格版本。
5. 估算候选集成本与边际覆盖增益。
6. 在向量约束下择优，兼顾关系/证据依赖与冗余度。
7. 必要时将冲突声明作为备选项连同争议标记一并保留。
8. 仅当覆盖度与可追溯性通过验证时才执行压缩。
9. 将选中条目放入 P0–P2；其余合格引用延后至 P3。
10. 输出充分性报告：省略项、不确定性、新鲜度与预算利用率。

相关性只是输入之一，绝不能抵消错误环境、失效时间、缺失证据或被拒权限。

## 5. 优化与压缩

**CANDIDATE：** 最大化加权需求覆盖/边际效用，同时惩罚冗余、延迟、Token/字节开销、压缩损失与隐匿不确定性。授权、Forget、时间有效性、环境匹配与必需证据是排序前的硬约束。

压缩必须保留精确规范引用/源成员关系、关键名称/数量/单位/时间限定/条件/例外、不确定性与冲突；不得将转述/推断声明升级为已验证表述，也不得将不一致声明合并为单一合成事实。在当前授权前提下保留展开引用。记录算法/模型版本、输入/输出哈希、开销与验证结果。若无法确立语义保真度，必须拒绝压缩。

## 6. 充分性结果

- **Sufficient（充分）：** 全部硬需求满足；无阻塞性覆盖缺口；新鲜度与授权可接受。
- **Conditionally sufficient（有条件充分）：** 核心需求满足；已显式暴露具名非关键缺口/不确定性。
- **Insufficient（不充分）：** 强制需求缺失、过期、存在实质冲突或缺乏证据支撑。
- **Unknown（未知）：** 无法确立检索完整性、规范新鲜度、环境身份或必需元数据。
- **Abstained（`ContextOutcome::Abstained`）：** 由 `CM13-04` 唯一归属的单一规范 `AbstentionEnvelope` 契约（`02-domain-model/consolidation-salience-prospective-and-abstention-contract.md` §6）及 `CM13-03` 的 `Insufficiency-Abstain Escalation` 发出规则（`06-memory-context/multi-slot-budget-u-layout-and-surgical-edit-contract.md` §1.1、§2.2）共同治理；当确定性证据谓词或强制预算/硬门禁上限导致必需证据谓词未满足、存在未决冲突或受陈旧索引阻塞时发出（`epistemic_sufficiency` 取值 `INSUFFICIENT_ABSTAIN | CONFLICT_ABSTAIN | STALE_INDEX_ABSTAIN`，并填充非空 `abstention_reason_codes[]` 与 `required_evidence_gaps[]`），严禁另建重复弃权模式或伪造充分性（与 `Insufficient` 和 `Unknown` 显式区分）。

充分性取决于任务/配置/时间，不是真值保证、Agent 就绪信号或行动许可。Agent 依自身策略决定是否具备足够信息以及是否行动。

## 7. 溢出策略

确定性溢出降级必须（MUST）严格遵循与 `06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md` §3 对齐的固定 L1–L5 顺序（每次变更后均从头重算规范 UTF-8 字节、当前模式 Token、$T_{\text{eff}}$、双轨硬合取及强制下限满足性）：

1. 使用目标渲染配置重新计算估算值。
2. **L1（`P3`）：** 优先丢弃冗余/低边际价值的 `P3_BACKGROUND` 条目。
3. **L2（`P2`）：** 再淘汰/裁剪冗余的 `P2_EVIDENCE_ANCHOR` 摘录（含可选关系/证据展开），同时保留必需溯源句柄与不确定性。
4. **L3：** 执行通过 Stage-1 + Stage-2 保真校验的 surgical compaction（`§10.2`，委派至 `CM16-04`）。
5. **L4（`P1`）：** 延期符合条件的 `P1_CORE_GOAL` facets（写入 `OverflowPlan`、重算双轨预算并复验 `P0_MANDATORY` 与 `I-14` `CONFLICT_DISCLOSURE` 覆盖率；必要时可在安全前提下向 F 请求更窄候选集或延后刷新）。
6. **L5：** 若 L1–L4 耗尽后强制 `P0_MANDATORY` 或 `I-14` `CONFLICT_DISCLOSURE` 仍超预算，则 fail-closed 返回 `ERR_MANDATORY_BUDGET_EXHAUSTED` 并报告 `Insufficient` 及精确缺口——或在耗尽 L1–L4 触及 `P0_anchor`/`reserve` 下限后仍存在必需证据谓词未满足（`INSUFFICIENT_ABSTAIN`）、未决冲突（`CONFLICT_ABSTAIN`）或陈旧索引阻塞（`STALE_INDEX_ABSTAIN`）时，依 `CM13-03` `Insufficiency-Abstain Escalation`（`06-memory-context/multi-slot-budget-u-layout-and-surgical-edit-contract.md` §1.1、§2.2）升级为 `ContextOutcome::Abstained` 并发出 `CM13-04` 单一规范 `AbstentionEnvelope`（`02-domain-model/consolidation-salience-prospective-and-abstention-contract.md` §6），同时填充非空 `abstention_reason_codes[]` 与 `required_evidence_gaps[]`；严禁静默丢弃 `P0`、`CONFLICT_DISCLOSURE`、风险、不确定性或溯源，且严禁误标充分性。

## 8. 度量与决策

度量 Token/字节/计数利用率、阶段延迟、各维度覆盖率、省略需求、压缩比/成本、语义回归、冗余度、过期条目率与任务结果相关性。覆盖多实体规划、环境仿真、冲突、时间演进、长历史、部分索引中断与严格上限测试。

- **DECIDED：** 向量预算与多维充分性；硬约束优先于排序。
- **CANDIDATE：** 边际覆盖优化与分层预留。
- **TO_VALIDATE：** 权重、阈值、分词器方差、压缩保真度与延迟。
- **DECIDED：** 共享类型化 `TaskRequirementProfile` 模式（`aimba/task-requirement-profile/v1`）、C/F/G 字段归属与未知字段 Fail-Closed 拒收、统一的未知分词器兜底公式与 `ERR_UNKNOWN_TOKENIZER_PROFILE` 触发条件、规划估算 vs 渲染后精确实测绑定，以及 G/H 渲染与 BMCP/Adapter 序列化契约引用均已在 §10.1 中规范化定稿，并与 `06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md` §3 对齐。

## 9. Phase 3.5 候选完整性、类型化新鲜度与生产者约束

### 9.1 运行时候选准入

F 的 `RetrievalResult` 与 `ActivationRecommendation` 是不可变提案，而非 Context 成员资格或授权。G 要求精确类型化的 `MemoryRef`/`MemoryVersionRef`、`ScopeRefs`、激活原因、源/证据引用、认知/生命周期/时间元数据、不确定性、完整性/截断、规范源引用以及按索引/按分区的 `IndexWatermark`。纳入前 G 独立向 D 重新解析规范身份/版本/生命周期，并向 I/D 校验当前权限与栅栏。

单一最大 `IndexWatermark` 无法代表多分区结果。充分性记录按索引/按分区的水位向量、连续缺口状态、新鲜度要求与完整性结论。分区数据缺失或滞后为 Partial/Unknown；省略不等于不存在。F 缓存/索引新鲜度绝不覆盖 D 规范撤回、取代或 `ForgetFence`。

### 9.2 优化前的硬约束

以下均为准入硬约束，而非加权偏好：经认证身份；含 `EnvironmentRef` 的完整必需 Scope；当前 I `PermissionEpoch`/授权；当前 D `ForgetFence` 及源血缘资格；规范 `MemoryVersion`/生命周期/时间有效性；必需证据/溯源授权；密级；以及任务/环境匹配。高相关性分数、P0 优先级、证据摘要或充裕 Token 预算均不能抵消任何一项失败的硬约束。

### 9.3 作为已注册派生物的压缩

压缩是 G 拥有的派生工件，其源集合涵盖每个输入 `ContextEntry`、精确规范 `MemoryVersion`、证据/溯源引用与传递血缘。G 记录算法/模型/配置版本、规范输入/输出摘要、省略/损失、验证结论与展开引用；发布前向 D 注册生产者工作与完整依赖血缘，在最终可见性门禁复核 I `PermissionEpoch` 与 D `ForgetFence`，任意回执/门禁缺失或未知时保持私有。

压缩不得将争议/转述/推断内容转为已验证陈述，不得将冲突 Claim 合并为合成事实，不得移除必需的风险/不确定性限定词或切断溯源。压缩投影改变期望 Context 内容，因此进入新的不可变 `ContextVersion`，但绝不创建或更新规范记忆。

### 9.4 预算报告与安全降级

充分性报告补充：
- 精确 `ContextVersion`、`requirement_profile` 版本（`profile_id`）、版本化 `RenderingProfile` 标识（`rendering_profile_id`、`rendering_profile_revision`、`adapter_tokenizer_profile_id`）及可比性状态 `comparability_status`（`COMPARABLE` | `NON_COMPARABLE_PROFILE_REVISION`）；
- 分维度覆盖与省略项；
- 按索引/按分区的 `IndexWatermark` 向量与完整性缺口；
- 规范提交/栅栏引用与当前 `PermissionEpoch` 决策；
- 预算向量（规划估算与渲染后精确 Token/字节实测值、`rendering/tokenizer_profile`、受管区域摘要 managed-region digest、条目、关系/溯源上界、延迟/CPU），并持久化绑定至已提交 `ContextVersion` 及交付证据（delivery evidence），确保历史预算决策事后可复现；
- 压缩源成员关系与验证/摘要配置；
- 在不泄露未授权存在性或数量前提下的受阻/延后引用。

若无法确立 D/I 当前有效性或 F 完整性，对受影响需求标记 Unknown/Insufficient，不得发布暗示完整覆盖的 Context。若硬需求超预算，报告精确安全省略/缺口；严禁静默丢弃受保护 P0、风险、不确定性或溯源需求。

## 10. 共享 `TaskRequirementProfile`、两阶段 `CompactionFidelityValidator` 与验收门禁（Issue #3200）

关联不变量：`I-05`、`I-07`、`I-14`、`I-15`、`I-19`、`I-20`、`I-23`、`I-24`；流约束：`DF-03`。`I-07` 压缩保真度是**硬保护边界**，而非尽力而为的质量分数。

### 10.1 共享 `TaskRequirementProfile`（`aimba/task-requirement-profile/v1`）

所有 compiler、context 与 runtime 模块必须（MUST）消费同一共享类型化 `TaskRequirementProfile`，其模式 ID 固定为 `aimba/task-requirement-profile/v1`：

| 字段 | 类型 / 约束 | 规范语义 |
|---|---|---|
| `schema_id` | `"aimba/task-requirement-profile/v1"` | 精确固定的模式标识符；未知模式 ID fail-closed |
| `profile_id` | `OpaqueId` | 稳定配置修订身份，绑定至充分性报告与审计日志 |
| `task_class` | 封闭枚举 | 决定强制覆盖维度与延迟上界的任务类别 |
| `environment_ref` | 类型化 `EnvironmentRef` | 必须满足 `EnvMatchFailClosed`（`caller_env_ref == context.environment_ref`） |
| `required_dimensions` | §3 维度的非空集合 | 强制语义、实体、关系、时间、证据、风险与不确定性需求 |
| `mandatory_anchors` | 类型化关键实体/关系与 P0 锚点列表（`anchor_id`、`anchor_kind` ∈ `{ENTITY, RELATION, SCOPE, ENVIRONMENT, RISK_CONFLICT}`、`canonical_key`、`required_relation_endpoints[]?`、`constraint_refs[]`） | 受保护 P0 锚点与 Issue #1199 关键实体/关系（Scope、环境、任务不变量、关键实体/关系与关键风险/冲突引用）；未知 `anchor_kind` 或缺失 `required_relation_endpoints[]` 的 `RELATION` 锚点必须失败封闭拒绝 |
| `tokenizer_profile` | 已注册 `adapter_tokenizer_profile_id`（非空） | 必须指向已注册分词器画像；`"UNKNOWN"`、未注册、为空或缺失值必须以 `ERR_UNKNOWN_TOKENIZER_PROFILE` 失败封闭拒绝 |
| `budget_vector` | 总 Token 上限、字节上限、条目上限、延迟上限 | 驱动确定性 25/45/20/10 分层预留划分 |
| `freshness_bounds` | 按分区水位 + 最大陈旧度 | 对照 F 按分区 `IndexWatermark` 与 D/I 权威评估 |
| `fidelity_policy` | Stage-1 与 Stage-2 阈值 | 固定 `p_contra < 0.20`、`p_entail >= 0.85` 与 `stage1_budget_ms < 5` |
| `explicit_omissions` | 类型化省略声明列表（可为空 `[]`） | 显式非静默省略声明（范围/维度/类别排除及原因码）；严禁豁免受保护 `P0`、风险、不确定性或溯源需求 |
| `source_provenance` | 按面向绑定的多生产者类型化溯源列表（`entries[]`：`{producer_module, owned_facets[], source_refs[], captured_at}`） | 独立且不可变地记录 `Owner C` 与 `Owner F`（Agent/遥测与运行时检索/排序）各自负责面向的来源溯源、面向到 `source_ref` 的确定性绑定及修订谱系，严禁跨 Owner 静默覆盖 |

**C/F/G 字段归属与未知字段严格 Fail-Closed 拒收（`additionalProperties: false`）：**

| 归属模块 | `aimba/task-requirement-profile/v1` 规范归属字段 | 跨模块职责边界 |
|---|---|---|
| `Owner C`（Agent Integration） | `task_class`、`environment_ref`、`required_dimensions`（Agent/遥测需求输入）、`mandatory_anchors`（任务/Agent 不变量）、`explicit_omissions`（提案）、`source_provenance`（Agent/遥测面向） | 提供 Agent 侧遥测、任务需求输入与非静默省略提案；不得削弱 `Owner G` 预算上限、`P0` 保护优先级，或静默重定义 `Owner G` 充分性结论 |
| `Owner F`（Memory Runtime） | `freshness_bounds`（配对按分区 `IndexWatermark`）、`source_provenance`（运行时检索/排序面向） | 消费 `TaskRequirementProfile` 执行候选检索/排序并提供不可变检索/激活提案与按分区水位；不得断言 Context 成员资格、授权，或静默重定义 `Owner G` 充分性结论 |
| `Owner G`（Memory Context） | `schema_id`、`profile_id`、`tokenizer_profile`、`budget_vector`、`fidelity_policy`（§9.3/§10.2 规定的 G 归属压缩保真边界）、最终合并的 `required_dimensions`、`mandatory_anchors`、经校验的 `explicit_omissions` 与确定性合并冻结的 `source_provenance` | 权威 Schema 校验器、压缩保真裁决者（§9.3/§10.2）与充分性裁决者；执行多生产者 `source_provenance` 失败封闭合并冻结，将 `TaskRequirementProfile` 确定性编译为 `RequirementNode`，拒绝任何针对 `P0`/风险/不确定性/溯源的省略声明，并在发布 Context 前独立向 D/I 复核权威状态 |

- **多生产者 `source_provenance` 合并冻结与 Fail-Closed 绑定（#1199 P1-01）**：`Owner C` 与 `Owner F` 必须（MUST）各自仅针对其归属的 `owned_facets[]` 产出独立的 `source_provenance` 条目（`Owner C`：`task_class`、`environment_ref`、`required_dimensions`、`mandatory_anchors`、`explicit_omissions` 提案；`Owner F`：`freshness_bounds` / 按分区 `IndexWatermark` 及运行时检索/排序元数据），每条均须包含 `producer_module`、`owned_facets[]`、`source_refs[]` 与 `captured_at`。在 `profile_id` 摘要绑定前执行合并冻结时，`Owner G` 必须（MUST）确定性校验全部已填充画像面向到 `source_ref` 的绑定关系；遇到重复声明同一面向、越权跨 Owner 写入、冲突覆盖或缺失 provenance 条目时，必须（MUST）以 `ERR_INVALID_PROFILE_PROVENANCE` 失败封闭拒收，严禁静默覆盖。
- **`TaskRequirementProfile` 到 `RequirementNode` 的确定性映射契约（#1199 Resolution #1 / `task-requirement-graph-and-marginal-coverage-budget-contract.md` §1）**：`Owner G` 必须（MUST）将 `TaskRequirementProfile` 各核心字段确定性编译为独立的 DAG `RequirementNode` 记录（`requirement_id`、`requirement_kind`、`priority_tier`、`min_coverage_floor`、`dependency_edges[]`、`uncertainty_disclosure_required`）：
  1. `mandatory_anchors`：每个 `SCOPE`、`ENVIRONMENT`、任务不变量或关键 `ENTITY`/`RELATION` 锚点映射为 `requirement_kind: MANDATORY_SAFETY_CONSTRAINT`（`priority_tier: P0_MANDATORY`，不可抑制的 `min_coverage_floor = 1.0`）；每个 `RISK_CONFLICT` 锚点映射为 `requirement_kind: CONFLICT_DISCLOSURE`（`priority_tier: P0_MANDATORY`、`min_coverage_floor = 1.0`、`uncertainty_disclosure_required = true`）。当 `anchor_kind == RELATION` 时，`dependency_edges[]` 必须（MUST）确定性引用其 `required_relation_endpoints[]` 对应的 `ENTITY` 节点 `requirement_id`。
  2. `required_dimensions`：核心语义/实体/关系/环境任务面向映射为 `ACTIVE_GOAL_FACET`（`priority_tier: P1_CORE_GOAL`），证据/溯源面向映射为 `EVIDENCE_PROVENANCE`（`priority_tier: P2_EVIDENCE_ANCHOR`），风险/冲突/不确定性面向映射为 `CONFLICT_DISCLOSURE`（`priority_tier: P0_MANDATORY`、`uncertainty_disclosure_required = true`），可选背景面向映射为 `BACKGROUND_SUPPORT`（`priority_tier: P3_BACKGROUND`），均携带画像绑定的 `min_coverage_floor`（`[TO_VALIDATE]`）以及指向前置 `P0_MANDATORY` 锚点节点的确定性 `dependency_edges[]`。
  3. `freshness_bounds`：将按分区 `IndexWatermark` 与最大陈旧度约束映射为 `requirement_kind: TEMPORAL_ANCHOR`（`priority_tier: P1_CORE_GOAL`，若绑定至 P0 锚点则为 `P0_MANDATORY`），并通过 `dependency_edges[]` 由依赖它的 `ACTIVE_GOAL_FACET` 与 `EVIDENCE_PROVENANCE` 节点引用。
  4. `explicit_omissions`：严禁（MUST NEVER）抑制、削弱或豁免任何 `P0_MANDATORY` 或 `CONFLICT_DISCLOSURE` `RequirementNode`；合法的非 P0 省略须记录为显式排除注释而非静默丢弃，任何依赖环或未映射的必填面向在 Stage A/B 优化前必须（MUST）失败封闭拒收。
- **未知字段 Fail-Closed 拒收**：`aimba/task-requirement-profile/v1` 强制 `additionalProperties: false`。任何未知、未声明或未版本化字段在规划或候选准入前必须（MUST）以 `ERR_UNKNOWN_PROFILE_FIELD` 失败封闭拒绝；未知或不匹配的 `schema_id` 必须（MUST）以 `ERR_UNSUPPORTED_PROFILE_SCHEMA_VERSION` 失败封闭拒绝（见下文）。
- **画像确定性规范化与 Schema 版本兼容规则（#1199 Owner Decision）**：在校验、`profile_id` 摘要绑定或规划之前，`Owner G` 必须（MUST）对每份 `aimba/task-requirement-profile/v1` 载荷执行确定性规范化：字符串值做 UTF-8 NFC 规范化、去除标识符无语义尾随空白、对集合类字段（`required_dimensions`、`mandatory_anchors`、`explicit_omissions`、按 `(producer_module, owned_facets[], captured_at)` 排序且 `owned_facets[]` 与 `source_refs[]` 均排序去重的 `source_provenance` 条目）做确定性字典序排序与去重，并采用 RFC 8785（JCS）规范键序，确保来自 `Owner C` / `Owner F` 的语义等价画像产生完全一致的规范表示与摘要。兼容性严格按声明的 `schema_id` 版本判定：`v1` 主版本内须严格满足 Schema（`additionalProperties: false`）；任何未识别或不匹配的主/次版本 `schema_id` 必须（MUST）以 `ERR_UNSUPPORTED_PROFILE_SCHEMA_VERSION` 失败封闭拒绝（严禁静默转换或跨版本尽力降级）。

**统一的未知分词器触发条件（`ERR_UNKNOWN_TOKENIZER_PROFILE`）与确定性字节上界（`BYTE_RATIO_FALLBACK`，与 `06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md` §3 对齐）：**
- **未注册画像失败封闭（`ERR_UNKNOWN_TOKENIZER_PROFILE`）**：未注册、`"UNKNOWN"`、为空或缺失的 `tokenizer_profile`（`adapter_tokenizer_profile_id`）必须（MUST）立即以 `ERR_UNKNOWN_TOKENIZER_PROFILE` 失败封闭拒绝，严禁静默降级兜底。
- **已注册画像降级兜底（`BYTE_RATIO_FALLBACK`）**：仅已注册的 `tokenizer_profile`（`adapter_tokenizer_profile_id`）可严格沿 `EXACT_PREFLIGHT_API -> LOCAL_BPE_ESTIMATE -> BYTE_RATIO_FALLBACK` 降级并输出审计记录（在精确或本地分词器可用时严禁直接显式选择或绕过降级链路直达 `BYTE_RATIO_FALLBACK`），且**仅当** `EXACT_PREFLIGHT_API` 与 `LOCAL_BPE_ESTIMATE` 均不可用时方可进入 `BYTE_RATIO_FALLBACK`，统一采用保守 UTF-8 脚本分桶字节上界公式：

`tokens_payload_upper_bound = max(ceil(ascii_bytes / 2.5 + code_bytes / 1.8 + cjk_bytes / 1.5 + other_bytes / 1.0), ceil(canonical_utf8_bytes / rho_min))`
`tokens_upper_bound = tokens_payload_upper_bound + T_framing`（与渲染请求总上限 `T_eff` 及载荷有效上限 `T_payload_eff = max(0, T_eff - T_framing)` 对称核算：准入要求 `tokens_payload_upper_bound <= T_payload_eff`，等价于 `tokens_upper_bound <= T_eff`；若 `T_framing > T_eff` 则失败封闭拒绝）

- **确定性单遍 UTF-8 脚本分桶优先级**（`canonical_utf8_bytes` 中每个字节仅归入唯一分桶，保证 `ascii_bytes + code_bytes + cjk_bytes + other_bytes == canonical_utf8_bytes`）：
  1. `code_bytes`：最高优先级确定性区间，涵盖 (a) 围栏代码块（` ``` ` / `~~~` 界定区间）与结构化 JSON/YAML/Schema 字段，以及 (b) 其余按空白边界切分的连续 ASCII 片段（`0x00..0x7F`）中 ASCII 标点/符号字节（`0x21..0x2F`、`0x3A..0x40`、`0x5B..0x60`、`0x7B..0x7E`）密度 `>= 25%` 的片段。
  2. `ascii_bytes`：`code_bytes` 区间之外的其余全部普通 ASCII UTF-8 字节（`0x00..0x7F`）。
  3. `cjk_bytes`：CJK 统一表意文字与 CJK 标点区间的 UTF-8 字节（`U+2E80..U+9FFF`、`U+F900..U+FAFF`、`U+3000..U+303F`）。
  4. `other_bytes`：其余全部 UTF-8 字节（含 Emoji、组合标记及其他非拉丁文字），保守按 `1.0` 字节/Token 计费。
- `rho_min`：**必填的**按 `(adapter_tokenizer_profile_id, rendering_profile_revision)` 注册的保守最小字节/Token 下限（`canonical_utf8_bytes / token`，基线数值标记 `[TO_VALIDATE]`，待实现阶段对抗语料校准）。每个已注册画像在进入 `BYTE_RATIO_FALLBACK` 前必须（MUST）在画像注册表中固定 `calibration_status: VALIDATED`、`calibrated_at`、`calibration_corpus_digest` 与 `calibration_expires_at`（经含 CJK、Emoji、组合标记、高密度代码/标点的最坏对抗语料校准，且与 `task-requirement-graph-and-marginal-coverage-budget-contract.md` §3 中的 `T_eff = floor((B_canon / rho_min)(1 - m_var))` 一致）。若 `calibration_expires_at` 或 `calibration_corpus_digest` 缺失，或 `now >= calibration_expires_at`（以权威 UTC 运行时时钟判定），则确定性判定为 `EXPIRED`。任何未校准、`EXPIRED`、缺失、为空、`rho_min <= 0` 或非有限 `rho_min`，以及缺失、为空、`NaN`、非有限、`m_var < 0` 或 `m_var >= 1` 的值，均必须（MUST）以 `ERR_INVALID_BUDGET_PARAMETER` 失败封闭拒绝。
- `T_framing`：由 `Owner H`（`07-agent-integration/applied-evidence-contract.md` 定义的 `inference-request assembler`）针对当前 `rendering_profile_revision` 权威产出的确定性非负整数框架开销，在条目载荷之外一次性计入角色头、分隔符、工具 Schema 包装、协议特殊 Token 与 `context_integrity_manifest`（重复序列化严禁重复计入框架开销），并从总上限 `T_eff` 中预留以形成载荷有效上限 `T_payload_eff = max(0, T_eff - T_framing)`，确保规划载荷上限与渲染请求总上限采用同一核算边界。若 `Owner H` 无法针对当前 `rendering_profile_revision` 确定性产出 `T_framing`，规划与准入必须（MUST）以 `ERR_INVALID_BUDGET_PARAMETER` 失败封闭拒绝。

**版本化 `RenderingProfile` 契约与画像变更语义（#1199 Resolution #2 & #6）：**
- 每次预算规划与已提交 `ContextVersion` 必须（MUST）绑定一份不可变的版本化 `RenderingProfile` 描述符，包含：`rendering_profile_id`、`rendering_profile_revision`、`adapter_tokenizer_profile_id`、`renderer_version`、`canonical_serialization_profile_id`、`byte_token_measurement_boundary`（`07-agent-integration/applied-evidence-contract.md` 中的最终组装 UTF-8 请求 `R`）、`framing_overhead_spec`（`T_framing` 权威来源）、`fallback_mode_policy`（`EXACT_PREFLIGHT_API -> LOCAL_BPE_ESTIMATE -> BYTE_RATIO_FALLBACK` 与已校准 `rho_min`）以及 `measurement_status`（`PLANNING_ESTIMATE` | `POST_RENDER_EXACT`）。
- **修订递增与画像变更治理（#1199 Resolution #6）：**
  1. 凡变更 `adapter_tokenizer_profile_id`、`renderer_version`、受管区域规范序列化规则、`framing_overhead_spec` 或已校准 `rho_min`，必须（MUST）递增 `rendering_profile_revision`。
  2. 当活跃 `profile_id` 或 `rendering_profile_revision` 与缓存规划不匹配时，必须（MUST）使缓存规划估算失效，并由 `Owner G` 触发重新规划及 `Owner G <-> Owner H` 渲染后精确实测复验后方可准入推理。
  3. **历史 `ContextVersion` 不可变性：** 画像或渲染器变更严禁（MUST NEVER）原地修改历史 `ContextVersion` 记录；历史版本仅作为绑定原 `(profile_id, rendering_profile_id, rendering_profile_revision)` 的不可变审计快照保留，未经重新规划/复验不得（MUST NOT）在不匹配画像下作为活跃上下文交付。
  4. **可比性标记：** 跨不同 `(profile_id, rendering_profile_id, rendering_profile_revision)` 元组的预算或充分性报告比对，必须（MUST）显式标记 `comparability_status: NON_COMPARABLE_PROFILE_REVISION`。

**规划估算 vs 渲染后精确实测绑定与 G/H、BMCP/Adapter 序列化契约引用：**
- 规划阶段计数（`LOCAL_BPE_ESTIMATE` 与 `BYTE_RATIO_FALLBACK`）仅作为保守规划上界（`measurement_status: PLANNING_ESTIMATE`），不得（MUST NOT）直接冒充最终推理实耗。
- 在推理准入前，`Owner G` 必须（MUST）将规划估算绑定至 `Owner H` 对最终渲染/序列化载荷的精确实测 Token 与规范 UTF-8 字节数（`measurement_status: POST_RENDER_EXACT`）；若渲染后精确实测超出 `(B_canon, T_eff)`，运行时必须（MUST）重新进入确定性 `L1–L5` 溢出降级，严禁放行超预算载荷。
- **持久化绑定要求（#1199 AC #5）：** 已提交的 `ContextVersion` 及其交付证据（delivery evidence）必须（MUST）持久化绑定 `requirement_profile` 版本（`profile_id`）、版本化 `RenderingProfile` 标识（`rendering_profile_id`、`rendering_profile_revision`、`adapter_tokenizer_profile_id`）、渲染后精确 Token 与规范 UTF-8 字节实测值以及受管区域摘要（managed-region digest），确保所有历史预算决策均可事后审计与复现。
- **ChangeSet 提交期硬预算执行边界（#1152）：** 仅声明渲染后精确实测与 `ContextVersion` 持久化并不足以替代 ChangeSet 提交期的硬预算强制执行。本规范（§10.1）与 Issue `#1152` 权威定义提交期硬预算校验契约，`Owner G` 必须（MUST）在由 `06-memory-context/context-versioning.md` §14.6（ChangeSet 准入与事务完整性）约束的原子提交边界上、针对 `06-memory-context/context-versioning.md` §14.7.1（`ContextSnapshotCanonicalization-V1`）定义的规范快照字节执行该校验：将 `ContextBudget` 绑定至 Context 身份/版本策略，直接基于实际待提交条目独立重算真实条目数与渲染后规范 UTF-8 字节数（严禁信任调用方传入的 `budget_summary`），仅依据实际提交内容生成持久化 `budget_summary`，并在原子发布 `ContextVersion` 之前对任何超预算 ChangeSet 执行失败封闭拒绝。与 `06-memory-context/context-versioning.md` §14.6 中的 `not yet enforced` 提交准入状态及 Issue `#1152` 一致，该提交期门禁的可执行 Rust 运行时强制执行不在本纯架构仓库（`0 crates/**`）交付，属于下游实现仓库的强制交付门禁（`GATE-CTX-01` / `GATE-CM17-05-05`）。
- 跨层权威引用边界：`06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md` §3（`CrossTokenizerBudgetAccountingContract`）以及 `07-agent-integration/inference-boundary-model.md` 与 `07-agent-integration/applied-evidence-contract.md` 定义 `Owner G <-> Owner H` 的 `RenderingProfile` 与渲染后字节/Token 测量边界；`08-bmcp-protocol/protocol-index.md` 与 `08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md` 规范声明摘要与加密回执的线协议序列化（不替代分词器计数规则）。

**精确分层预留记账与溢出行为：** 给定总整数 Token 预算 `B`：
- `P0 = floor(B * 0.25)`、`P1 = floor(B * 0.45)`、`P2 = floor(B * 0.20)`、`Headroom = B - (P0 + P1 + P2)`（精确 10% 加确定性整数向下取整余数，保证 `P0 + P1 + P2 + Headroom == B` 零漂移）。
- 未使用的 `P0` 容量可（MAY）在同一规划轮次内向下借出，但不得降低 `P0` 保护优先级；`Headroom` 不得（MUST NOT）被投机性 P2 扩展消耗。
- 溢出时（严格遵循与 §7 及 `task-requirement-graph-and-marginal-coverage-budget-contract.md` §3 对齐的固定 L1–L5 确定性降级顺序）：(1) 用目标渲染配置重算估算，(2) **L1（`P3`）**：先丢弃冗余/低边际价值 `P3_BACKGROUND` 项，(3) **L2（`P2`）**：再淘汰/裁剪冗余 `P2_EVIDENCE_ANCHOR` 摘录并保留溯源句柄与不确定性，(4) **L3**：执行 Stage-1 + Stage-2 经保真校验的 surgical compaction（`§10.2`），(5) **L4（`P1`）**：延期符合条件的 `P1_CORE_GOAL` facets 并写入 `OverflowPlan` 完成双轨重算，(6) **L5**：若强制 `P0_MANDATORY` 或 `I-14` `CONFLICT_DISCLOSURE` 仍超预算，返回 `ERR_MANDATORY_BUDGET_EXHAUSTED` 并输出 `Insufficient` 与精确缺口列表——**严禁静默丢弃 P0、`CONFLICT_DISCLOSURE`、风险、不确定性或溯源**。

### 10.2 两阶段 `CompactionFidelityValidator`（I-07 硬边界）

每次压缩输出在准入新 `ContextVersion` 候选前必须（MUST）顺序通过以下两阶段校验：

1. **Stage 1 — 确定性符号校验（`stage1_budget_ms < 5`，硬超时）：**
   - 校验 CCL 原子必填字段（`atom_id`、`type`、`evidence_spans`、`confidence`、`risk`、`conflict_set`）、完整 source-span 覆盖、完好的规范 `MemoryVersion` 溯源/谱系、确定性顺序，以及全部受保护事实（实体身份、数量、单位、时间限定、条件、例外与未决冲突集合）的保留。
   - 强制执行 I-07 不变量：禁止将转述/推断声明升级为已验证事实、禁止将冲突声明合并为合成共识、禁止对高风险/低置信度关键原子做有损压缩。
   - 任意 Stage-1 校验失败、元数据缺失或执行耗时 `>= 5ms`（超出 `stage1_budget_ms`）立即 fail-closed 返回 `COMPACTION_VALIDATION_FAILED`（如 `failure_reason: STAGE1_TIMEOUT`，跳过 Stage 2）。
2. **Stage 2 — 轻量级 NLI 语义校验（Fail-Closed）：**
   - 对照固定 source spans 评估矛盾概率 `p_contra` 与蕴含概率 `p_entail`。
   - **Fail-closed 拒绝规则：** 只要 `p_contra >= 0.20` **OR** `p_entail < 0.85`，必须（MUST）拒绝并返回 `COMPACTION_VALIDATION_FAILED`。
   - 分数缺失、`NaN`/越界值（`[0.0, 1.0]`）、校验器超时或 NLI 服务不可用同样必须（MUST）fail-closed 返回 `COMPACTION_VALIDATION_FAILED`。

**校验报告字段与准入映射：** 每次运行产出不可变 `CompactionValidationReport`，包含 `validator_version`、`calibration_profile_id`、`stage1_latency_ms`、`stage1_checks`、`p_contra`、`p_entail`、`verdict`（`PASS` | `COMPACTION_VALIDATION_FAILED`）、`input_digest`、`output_digest` 与 `failure_reason`。仅 `verdict == PASS`（两阶段均通过）允许压缩投影进入候选 `ContextVersion` 暂存；`COMPACTION_VALIDATION_FAILED` 阻断准入并保留未压缩候选或输出 `Insufficient`。

### 10.3 可证伪验收 / CI 门禁（`GATE-CTX-01` .. `GATE-CTX-03`）

**交付边界：** `GATE-CTX-01..03` 是消费这些契约的 Rust/crate 实现阶段必须满足的下游验收门禁。它们要求在该实现工作流中提供可执行的 schema/属性、符号/NLI、回退、保留及 ForgetFence 测试，并接入 CI。**本 `0 crates/**` 纯文档 PR 不交付这些测试，也不声称已执行这些门禁**；本 PR 仅记录其规范性验收标准。下游实现 PR 必须将可执行测试套件接入 CI，并在声明实现符合性前证明三个门禁全部通过。

- **`GATE-CTX-01`（Profile 与预算——含 `#1199` Resolution 7 跨 Owner 一致性测试套件）：** Schema 测试校验 `aimba/task-requirement-profile/v1`（含 `explicit_omissions`、`source_provenance` 与 `additionalProperties: false`）；跨 Owner 一致性与属性测试验证 `max(ceil(ascii/2.5 + code/1.8 + cjk/1.5 + other/1.0), ceil(canonical_utf8_bytes / rho_min)) + T_framing`、精确 `25/45/20/10` 预留记账、未知分词器（`ERR_UNKNOWN_TOKENIZER_PROFILE`）、渲染器变更、协议框架开销（`T_framing`）、Unicode 脚本分桶/CJK/Emoji 核算、画像版本不匹配、舍入与溢出用例。
- **`GATE-CTX-02`（保真度 Fail-Closed）：** Stage-1 确定性符号测试验证 `< 5ms` 目标与 I-07 字段/溯源检查；Stage-2 边界测试证明在 `p_contra >= 0.20` 或 `p_entail < 0.85` 时拒绝，且分数缺失/非法或校验器不可用时返回 `COMPACTION_VALIDATION_FAILED`。
- **`GATE-CTX-03`（快照回退与保留）：** 定义于 `06-memory-context/context-versioning.md` §7.1；边界测试覆盖全部六个 OR 回退谓词（`C_fence | C_integrity | C_schema | C_span(>50) | C_bytes(>=0.70) | C_replay(>50ms)`）、`100 条 / 24h / max(4xSnapshot, 16MiB)` 保留上限，以及立即 `ForgetFence` 截断且零跨栅栏 Delta。

## 11. `SufficiencyReport` v2 只读元认知扩展（Issue #3201 / COG-20261209-05）

在 §6（充分性结果）与 §9.4（预算报告与安全降级）基础上，Context 与 Memory Runtime 共享版本化 **`SufficiencyReport` v2（`schema_version: "2.0"`）** 契约，规范定义见 [`05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md`](../../../05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md) §3 并与 [`01-system-architecture/ATTENTION-COST-001.zh-CN.md`](../../../01-system-architecture/ATTENTION-COST-001.zh-CN.md) §2.6 对齐（`GATE-AC-02`、`GATE-MC-01`）：

- **必需的 `metacognitive_signals` 字段：**
  - `gap_taxonomy[]`：类型化缺口描述符（`gap_class`、`severity`、`detection_evidence`、`affected_dimension`、`policy_safe_summary`），完整支持七个命名类别：`COVERAGE_OMISSION`、`FRESHNESS_LAG`、`FENCE_OR_AUTH_SUPPRESSION`（不泄露被抑制明细）、`CONFLICT_UNRESOLVED`、`PROVENANCE_INCOMPLETE`、`CAPACITY_TRUNCATION`、`ENVIRONMENT_OR_SCOPE_MISMATCH`。
  - `parametric_confabulation_risk`：`{ score_bp: 0..=10000, normalized_score: 0.0..=1.0, band: LOW | MODERATE | HIGH | CRITICAL, uncertainty_state: MEASURED | INDETERMINATE }`；输入缺失或为 `INDETERMINATE` 时 **MUST** 失败关闭至 `band = CRITICAL` 且 `advisory_epistemic_posture = UNKNOWN_FAIL_CLOSED`。
  - `advisory_epistemic_posture`：`GROUNDED_SUFFICIENT` | `GROUNDED_WITH_GAPS` | `CONTESTED_UNCERTAIN` | `INSUFFICIENT_ABSTAIN` | `UNKNOWN_FAIL_CLOSED`。
  - `read_only_attestation`：字面量 `true`。
- **非越权不变量（`I-05`、`I-07`、`I-14`、`I-20`、`I-23`、`I-24`）：** `SufficiencyReport` v2 严格为只读且仅作建议，**MUST NOT** 变更权威 Claim、将报告/推断主张提升为已验证事实、覆盖 Owner D `ForgetFence` 或 Owner I `PermissionEpoch` 权威，或授权任何外部动作。
