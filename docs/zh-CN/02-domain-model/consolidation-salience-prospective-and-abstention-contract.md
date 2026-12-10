---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3344"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "待完成 CM13-04 (#3344) 独立架构评审与批准。"
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/consolidation-salience-prospective-and-abstention-contract.md"
    en: "docs/en/02-domain-model/consolidation-salience-prospective-and-abstention-contract.md"
    zh-CN: null
---

# 离线巩固、非破坏性显著性衰减、前瞻记忆触发与元认知拒答契约

- 源规范：[规范性原文](../../../02-domain-model/consolidation-salience-prospective-and-abstention-contract.md)
- 源版本：862ff6eb6fdd078e9989b023dbb48645ba4707c0
- 英文镜像：[Offline Consolidation, Non-Destructive Salience Decay, Prospective Trigger, and Metacognitive Abstention Contract](../../en/02-domain-model/consolidation-salience-prospective-and-abstention-contract.md)

## 1. 目的、范围与所有权

本规范确立 **CM13-04**（`#3344`）的独立规范性契约：

1. **离线情景→语义巩固**：闭合 `Consolidated` 的持久化生命周期语义（`lifecycle-model.md` L184），通过幂等 `ConsolidationJob` 执行，严格保留源情景记忆并仅以 `Candidate` 态进入准入流转。
2. **ACT-R / FSRS 非破坏性显著性衰减**：定义 Runtime/Projection 派生的 `SalienceProfile`，与规范记忆版本链（`I-07`）及遗忘/归档治理（`I-08`、`I-20`）彻底隔离。
3. **前瞻记忆触发契约**：定义 `ProspectiveTrigger` 有限状态机与 `ProspectiveTriggerContract`，强制非可执行载荷约束（`I-06`、`I-12`）、防风暴冷却/触发次数上限及 `<= 15%` 上下文子预算上限。
4. **溯源 DAG 单调非增支持度传播**：将派生支持度绑定至 GRADE `strength_tier`，并引入同源钻石 DAG 去重规则，确保多路径派生绝不放大 `independent_support_count`。
5. **唯一规范 `AbstentionEnvelope` Schema 与 `V1` 快照字节冻结**：确立由本议题独占的唯一规范 `AbstentionEnvelope` Schema（供 CM13-03 `#3343` 发射、CM13-06 评测），新增 `InsufficientEvidence` / `AbstainRecommended` 一等结果语义，并严格冻结 `ContextSnapshotCanonicalization-V1` 字节零改动（新字段仅预留于 `V2` 演进槽）。

### 1.1 所有权与不变量预算

- **主责 Owner**：**Owner B**（Domain Model）。
- **协同 Owner**：**Owner D**（巩固持久化与生命周期阶段）、**Owner G**（上下文隔离、`<= 15%` 前瞻子预算与 `V2` 快照槽）、**Owner A**（`component-interactions.md` 结果分类）。
- **不变量预算**：本契约严格绑定既有 24 条架构不变量（`I-01` 至 `I-24`）——具体为 `I-05`、`I-06`、`I-07`、`I-08`、`I-12`、`I-14`、`I-15`、`I-16`、`I-20`、`I-23` 与 `I-24`——**零新增**顶层不变量。
- **零碰撞交付边界**：为避免与在途领域模型及上下文 PR（`#3209`、`#3235`、`#3242`）发生并发合并冲突，对 `02-domain-model/{lifecycle-model,relationships-and-provenance}.md`、`06-memory-context/{context-architecture,context-versioning}.md` 与 `01-system-architecture/component-interactions.md` 的原地双语与章节号对账同步延后至合入后收口。

## 2. 离线情景→语义巩固契约

### 2.1 `Consolidated` 持久化阶段裁决

`Consolidated` 规范性裁定为**持久化生命周期阶段**（闭合 `lifecycle-model.md` L184 `OPEN`）：

- 将多条情景记忆离线巩固为语义综合记忆必须（MUST）经由显式可审计的 `ConsolidationJob` 执行，严禁（MUST NOT）修改、覆写或删除任何源情景记忆记录（`I-05`、`I-15`）。
- 所有新派生的语义产物必须（MUST）严格以 `Candidate` 状态进入生命周期并经标准准入/校验策略流转；巩固严禁（MUST NOT）将产物自动升格为 `Verified`（`I-06`）。
- 巩固严禁（MUST NOT）凭空增加独立原始证据数量；下游支持度计量必须沿溯源 DAG 穿透至去重后的底层原始证据根（第 5 节）。

### 2.2 `ConsolidationJob` Schema

| 字段 | 类型 / 枚举 | 规范性约束 |
|---|---|---|
| `consolidation_job_id` | `string`（UUIDv7/ULID） | 全局唯一作业标识符 |
| `idempotency_key` | `string` | 基于 `(scope_id, sorted(source_memory_version_refs), policy_version)` 的确定性幂等去重键（`I-16`） |
| `trigger_kind` | `IMPORTANCE_THRESHOLD \| EPISODE_COUNT_THRESHOLD \| SCHEDULED_IDLE \| EXPLICIT_COMMAND` | 封闭触发器分类枚举 |
| `source_memory_version_refs[]` | `array<MemoryVersionRef>` | 强制非空的不可变源情景记忆版本引用列表（`I-05`）；缺失列表必须（MUST）失败关闭 |
| `derivation_kind` | 字面量 `"consolidation"` | 固定溯源边分类 |
| `consolidation_outcome` | `CREATED_CANDIDATE \| NO_OP_DUPLICATE \| REJECTED_INSUFFICIENT_SOURCES \| FAILED_RETRYABLE` | 可审计终态结果 |

## 3. ACT-R / FSRS 非破坏性显著性衰减（`I-07`、`I-08`、`I-20`）

显著性衰减仅度量**检索可读性与排序优先级**，绝不代表真值变化、保留合规性或逻辑删除。

### 3.1 `SalienceProfile` 投影 Schema

`SalienceProfile` 严格属于 **Runtime / Projection 派生记录**：

| 字段 | 类型 / 约束 | 语义 |
|---|---|---|
| `decay_model_id` | `ACT_R_BOUNDED_V1 \| FSRS_DSR_V1` | 封闭支持的衰减模型标识符 |
| `stability_s` | `float > 0` | FSRS 记忆稳定度（90% 可提取性对应间隔）或有界等价量 |
| `difficulty_d` | `float`（有界） | FSRS 条目难度参数 |
| `retrievability_r` | `float` 属于 `(0, 1]` | 经过时间 $\Delta t$ 后的瞬时可提取概率 |
| `base_level_activation_b` | `float` | ACT-R 有界基础激活值 $B_i = \ln(\sum t_j^{-d})$（默认 $d = 0.5$） |
| `salience_floor` | `float > 0`（严格正数） | 非零下界，确保任何记忆不会仅因时间推移衰减至不可达的零值 |
| `last_reinforced_at` | `Timestamp`（UTC） | 最近一次经验证的访问或强化事件时间戳 |

### 3.2 硬隔离安全围栏

1. **零规范记忆写入（`I-07`）**：更新 `SalienceProfile` 必须（MUST）对规范记忆版本链执行 **0 次**写入，严禁（MUST NOT）创建新规范记忆版本。
2. **零遗忘 / 归档触发（`I-08`、`I-20`）**：显著性跌至 `salience_floor` 或低于排序阈值仅允许将条目降权至 `P3` 或淘汰出活跃上下文，严禁（MUST NEVER）触发规范生命周期转为 `Archived` 或 `Forgotten`，严禁（MUST NEVER）推进 `ForgetFence`。
3. **严格非零下界不变量**：即使在极端时间流逝（$\Delta t \to 10^6\text{s}$ 及以上）下，有效显著性必须（MUST）保持 $\ge \text{salience\_floor} > 0$。

## 4. 前瞻记忆触发契约

### 4.1 `ProspectiveTrigger` 状态机

每个前瞻记忆触发器必须（MUST）遵循封闭五态生命周期：

```text
Armed -> Fired | Expired | Cancelled | Superseded
```

- `Expired`、`Cancelled` 与 `Superseded` 为终态。
- `Fired` 仅在满足 `fire_count < max_fire_count`、`now < expires_at` 且已过 `cooldown_ms` 时可回到 `Armed`；一旦 `fire_count == max_fire_count`，必须终态转为 `Expired`。

### 4.2 `ProspectiveTriggerContract` Schema 与围栏

| 字段 | 类型 / 约束 | 规范性规则 |
|---|---|---|
| `trigger_id` | `string` | 全局唯一触发器标识符 |
| `bound_memory_version_ref` | `MemoryVersionRef` | 指向底层 `GOAL` / 前瞻记忆版本的不可变引用 |
| `trigger_mode` | `EVENT_FOCAL \| TIME_WINDOW \| CONDITION_MONITORED` | 封闭双通道前瞻触发分类 |
| `cooldown_ms` | `uint64 > 0` | 强制防风暴触发冷却间隔 |
| `max_fire_count` | `uint32 >= 1` | 总触发次数硬上限；超出 `max_fire_count` 的触发请求必须（MUST）拒绝 |
| `expires_at` | `Timestamp`（UTC） | 强制有界 TTL；触发器严禁（MUST NOT）无限期保持 `Armed` |
| `action_payload_class` | 字面量 `"DESCRIPTIVE_REMINDER_ONLY"` | **非可执行铁律**（`I-06`、`I-12`）：任何非描述性或可执行工具/指令载荷必须（MUST）失败关闭拒绝 |

- **上下文子预算上限**：触发后注入 Memory Context 的前瞻提醒归属 `P2_ext`，总量严禁（MUST NOT）超过活跃上下文 Token 预算的 **15%**，且绝不允许（MUST NEVER）挤占 `P0_anchor` 或 `reserve` 槽位。

## 5. 溯源 DAG 单调非增支持度传播

1. **GRADE `strength_tier` 对接**：派生支持度等级必须（MUST）绑定至 `epistemic-and-temporal-semantics.md` 已冻结的 GRADE `strength_tier` 分类（`HIGH > MODERATE > LOW > INSUFFICIENT`），闭合 `relationships-and-provenance.md` 的 `TO_VALIDATE` 缺口。
2. **单调非增传播规则**：对溯源 DAG 中父节点集合为 $P(v)$ 的任意派生节点 $v$，其传播支持度等级严禁（MUST NOT）超过支撑父节点的保守上界：
   $$\text{grade}(v) \le \text{conservative\_bound}(\{\text{grade}(p) : p \in P(v)\})$$
   任何综合、巩固或摘要边均不得凭空产出高于底层已验证证据的 GRADE 等级（`I-05`、`I-06`）。
3. **同源钻石 DAG 去重**：`independent_support_count` 必须（MUST）基于溯源 DAG 中可达的去重底层原始 `Evidence` / 源实体集合计算，严禁按入边条数计数。若 `1` 条底层原始证据经 `k >= 2` 条派生路径汇聚至同一派生主张（钻石 DAG），`independent_support_count` 必须（MUST）等于 `1`。

## 6. 唯一规范 `AbstentionEnvelope` Schema 与 `V1` 字节冻结

### 6.1 结果分类扩展

跨组件检索与装配结果（`component-interactions.md` §7）规范性新增两项一等元认知状态：
- `InsufficientEvidence`：必需证据谓词未满足或受阻于索引过期。
- `AbstainRecommended`：结构化谓词评估建议拒答或输出限定性部分回答，而非无约束生成。

### 6.2 规范 `AbstentionEnvelope` Schema（唯一所有者：CM13-04）

本 Schema 为 **CM13-03**（`#3343`，发射方）与 **CM13-06**（评测方）共享的**唯一权威定义**：

| 字段 | 类型 / 枚举 | 规范性语义 |
|---|---|---|
| `epistemic_sufficiency` | `SUFFICIENT \| PARTIAL_QUALIFIED \| INSUFFICIENT_ABSTAIN \| CONFLICT_ABSTAIN \| STALE_INDEX_ABSTAIN` | 封闭五态认识论充分性分类 |
| `abstention_reason_codes[]` | `array<string>` | 结构化机器可读原因码（当 `epistemic_sufficiency != SUFFICIENT` 时强制非空） |
| `independent_support_count` | `uint32` | 经溯源 DAG 去重后的底层独立原始证据数（第 5 节） |
| `highest_grade_tier` | `HIGH \| MODERATE \| LOW \| INSUFFICIENT` | 存活且未被围栏屏蔽的支撑证据中的最高已验证 GRADE 等级 |
| `contradicting_evidence_count` | `uint32` | 活跃未决冲突证据根数量（`I-14`） |
| `required_evidence_gaps[]` | `array<string>` | 达到 `SUFFICIENT` 所需的缺失谓词/作用域显式清单 |

- **防过度拒答围栏**：拒答判定必须（MUST）由确定性证据谓词（`independent_support_count`、`highest_grade_tier`、`contradicting_evidence_count`、`required_evidence_gaps` 与新鲜度围栏）驱动，严禁外包给未校准的 LLM 自由自报。当全部必需谓词满足且无阻断冲突或过期时，`epistemic_sufficiency` 必须（MUST）判定为 `SUFFICIENT`（`0` 过度拒答）。

### 6.3 `ContextSnapshotCanonicalization-V1` 字节零改动冻结

- `ContextSnapshotCanonicalization-V1`（`context-versioning.md` §14.7.1）为规范性规范化剖面，其规范摘要字节**严格冻结**（允许变动 `0` 字节）；传输/线协议编码仍保持实现级 `CANDIDATE`（`context-versioning.md` §14.7.1）。
- 所有 `SalienceProfile`、`ProspectiveTrigger` 与 `AbstentionEnvelope` 元数据绑定必须（MUST）仅预留于独立版本化的 **`V2` 演进剖面**（`context-versioning.md` §14.7），严禁（MUST NOT）改变任何 `ContextSnapshotCanonicalization-V1`（§14.7.1）规范字节序列或固定 SHA-256 测试向量。

## 7. 可证伪验收门禁（`Gate-CM13-04-A` 至 `Gate-CM13-04-C`）

| 门禁 ID | 核验焦点 | 规范性通过标准 |
|---|---|---|
| `Gate-CM13-04-A` | 巩固与非破坏性衰减隔离 | 巩固产物缺失 `source_memory_version_refs` 或修改源情景记录即失败关闭；极端衰减（$\Delta t \to 10^6\text{s}$）断言规范记忆写入 `= 0`、`Archived`/`Forgotten` 转换 `= 0` 且 `salience >= salience_floor > 0`（`I-07`/`I-08`/`I-20`）。 |
| `Gate-CM13-04-B` | 钻石 DAG 去重与元认知拒答 | `1` 条底层源经 `3` 条派生路径汇聚时断言 `independent_support_count == 1` 且 GRADE 0 升格；截断/冲突/无支撑场景 100% 输出 `*_ABSTAIN`；充分证据集 0 过度拒答。 |
| `Gate-CM13-04-C` | 前瞻防抖与 `V1` 冻结 | 超 `max_fire_count` 或提交非 `"DESCRIPTIVE_REMINDER_ONLY"` 载荷 100% 拒绝（`I-06`/`I-12`）；`ContextSnapshotCanonicalization-V1` 固定 SHA-256 测试向量 0 回归。 |

## 8. 外部一手参考文献

- Anderson et al. (Psychological Review 2004), *An Integrated Theory of the Mind (ACT-R)*。
- Ye et al. (ACM KDD 2022), *A Stochastic Shortest Path Algorithm for Optimizing Spaced Repetition Scheduling (FSRS)*。
- Park et al. (ACM UIST 2023), *Generative Agents: Interactive Simulacra of Human Behavior*（`arXiv:2304.03442`）。
- Kirichenko et al. (2025), *AbstentionBench*（`arXiv:2506.09038`）；Wen et al. (TACL 2024), *Know Your Limits*（`arXiv:2407.18418`）。
- Scullin et al. (2013), *Dynamic Multiprocess Framework of Prospective Memory*；Laird (2022), *Soar Cognitive Architecture*（`arXiv:2205.03854`）。
