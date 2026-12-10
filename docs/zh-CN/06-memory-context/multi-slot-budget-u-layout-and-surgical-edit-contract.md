---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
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
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3343"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "待完成 CM13-03 (#3343) 独立架构评审与批准。"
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
    source: "06-memory-context/multi-slot-budget-u-layout-and-surgical-edit-contract.md"
    en: "docs/en/06-memory-context/multi-slot-budget-u-layout-and-surgical-edit-contract.md"
    zh-CN: null
---

# 多槽位上下文预算、双区前缀稳定 U 型布局与外科手术式编辑契约

- 源规范：[规范性原文](../../../06-memory-context/multi-slot-budget-u-layout-and-surgical-edit-contract.md)
- 源版本：2bfe2bd960ef97e158fc7211e0b415bc757d0573
- 英文镜像：[Multi-Slot Context Budget, Dual-Zone Prefix-Stable U-Shaped Layout, and Surgical Edit Contract](../../en/06-memory-context/multi-slot-budget-u-layout-and-surgical-edit-contract.md)

## 1. 目的、范围与所有权

本规范确立 **CM13-03**（`#3343`）的独立规范性契约：

1. **五槽位 Token 预算模型**：规定硬下界、单向弹性借用、KV 前缀缓存复用计量以及 4 条可判定的多轮检索充分性停机条件。
2. **双区前缀稳定 U 型布局**（**Zone A** 前缀锁定首因区 + **Zone B** 易变后缀与近因尾区）：在缓解 Lost-in-the-Middle 注意力退化的同时保全跨轮 KV 前缀缓存块哈希，并保证命中 `ForgetFence` / `PermissionEpoch` 推进或 `Redact` 时严格失败关闭失效。
3. **外科手术式上下文编辑原语**（`Prune`、`Compress`、`Redact`、`Replace`）：严守架构不变量 `I-07`、`I-08`、`I-14`、`I-19`、`I-20`、`I-23`、`I-24`，并引入 `CompactionFidelityReceipt` 反语义漂移校验（失配返回 `COMPACTION_DRIFT_DETECTED`）。
4. **跨文档边界澄清**：明确 `ATTENTION-COST-001`（研发工单切换成本 vs. 推理期 LLM 注意力预算）的领域边界、`context-manager.md`（§10.3 取代 §3）以及 `context-staging-and-cache-policy.md`（`ForgetFence` 前缀缓存失效交接）。

### 1.1 所有权、跨层仲裁与不变量预算

- **主责 Owner**：**Owner G**（Memory Context）。
- **协同 Owner**：**Owner H**（前缀缓存与协议投递边界）、**Owner F**（检索充分性与边际增益）、**Owner A**（`ATTENTION-COST-001` 领域边界）。
- **唯一 `AbstentionEnvelope` 跨层仲裁**：当触发 `Insufficiency-Abstain Escalation` 时，本契约必须（MUST）直接发射由 **CM13-04**（`#3344`，定义于 `02-domain-model/consolidation-salience-prospective-and-abstention-contract.md`）独占的唯一规范 `AbstentionEnvelope` Schema，严禁（MUST NOT）另造重复拒答 Schema。
- **不变量预算**：本契约严格遵守既有 24 条架构不变量（`I-01` 至 `I-24`），**零新增**顶层不变量。全部规范性要求均锚定 `I-07`、`I-08`、`I-14`、`I-19`、`I-20`、`I-23` 与 `I-24`。
- **零碰撞交付边界**：为避免与在途上下文及治理 PR（`#3242`、`#3363`、`#3388`）发生并发合并冲突，对 `06-memory-context/{context-budget-and-sufficiency,context-edit-operations,context-manager,context-reconciliation}.md`、`01-system-architecture/ATTENTION-COST-001.*` 与 `07-agent-integration/context-staging-and-cache-policy.md` 的原地索引与对账同步延后至合入后收口。

## 2. 五槽位上下文预算模型与充分性停机条件

### 2.1 五槽位预算划分

每次推理上下文装配请求必须（MUST）将其有效上下文窗口 $B_{\text{total}}$ 划分为五个互斥 Token 槽位：

$$B_{\text{total}} = B_{\text{P0\_anchor}} + B_{\text{P1\_task}} + B_{\text{P2\_ext}} + B_{\text{tool\_scratch}} + B_{\text{reserve}}$$

| 槽位 | 优先级 | 下界 / 上限策略 | 弹性借用规则 |
|---|---|---|---|
| `P0_anchor` | P0（硬性） | 强制硬下界 $B_{\text{P0\_anchor}} \ge B_{\text{P0\_min}}$ | **禁止借出**；绝不允许被 P1、P2、工具暂存或前瞻提醒挤占 |
| `P1_task` | P1（高） | 当前轮任务活跃已验证证据、冲突标记与引用 | 允许接收来自 `tool_scratch` 与 `P2_ext` 的单向弹性借用 |
| `P2_ext` | P2（中） | 背景上下文、次级摘要与有界前瞻提醒（子上限 `<= 15%`） | 仅可作为借出方（`P2_ext -> tool_scratch -> P1_task`） |
| `tool_scratch` | P2 / 瞬态 | 临时工具输出与中间暂存笔记 | 可向 `P2_ext` 借入；可向 `P1_task` 借出（`P2_ext -> tool_scratch -> P1_task`） |
| `reserve` | P0（硬性） | 强制硬下界 $B_{\text{reserve}} \ge B_{\text{reserve\_min}}$（系统框架与模型输出余量） | **禁止借出**；装配器在触及前必须（MUST）失败关闭或裁剪低优槽位 |

- **单向弹性借用铁律**：借用方向必须（MUST）严格限定为 `P2_ext -> tool_scratch -> P1_task`。严禁从 `P1_task` 向 `P2_ext` 反向借用，严禁从 `P0_anchor` 或 `reserve` 借出任何预算。
- **前缀缓存计量字段**：每个 `ContextBudgetVector` 必须（MUST）携带两个强制缓存经济性字段：
  - `prefix_cache_min_reuse_ratio`（`float`，`[0.0, 1.0]`）：触发重算节流前的最低 Zone A 前缀 Token 复用率。
  - `invalidation_cost_tokens`（`uint64`）：若修改 Zone A 将导致全量重算的预估 KV 前缀 Token 数。

### 2.2 四条可判定的多轮检索充分性停机条件

迭代式检索与装配循环必须（MUST）执行有界轮次上限（默认 $R_{\max} \le 3$），并在每轮 $r$ 结束后评估四条互斥可判定停机条件：

1. **`Hard-Satisfied Stop`（硬满足停机）**：当前轮全部必需证据谓词均已满足，无未决阻断缺口且无充分性违规，直接进入上下文渲染。
2. **`Marginal-Gain Saturation Stop`（边际增益饱和停机）**：增量效用低于配置阈值（$\Delta U_r < \tau_{\text{gain}}$），或检索候选集达到边际收益拐点且未闭合任何新证据缺口，立即停止后续检索轮次。
3. **`Budget/Latency Ceiling Stop`（预算/延迟上限停机）**：轮次达到 $R_{\max}$、剩余 Token 预算在不破坏 `P0_anchor`/`reserve` 硬下界前提下无法接纳新证据块，或剩余时延预算耗尽，立即停止检索。
4. **`Insufficiency-Abstain Escalation`（不充分拒答升级）**：检索因饱和或上限停止，但必需证据谓词仍未满足、存在未决冲突或受阻于过期索引；装配器必须（MUST）发射规范 **CM13-04** `AbstentionEnvelope`（`INSUFFICIENT_ABSTAIN`、`CONFLICT_ABSTAIN` 或 `STALE_INDEX_ABSTAIN`），严禁静默放任无约束生成。

## 3. 双区前缀稳定 U 型布局

为同时满足 U 型注意力分布（首因 + 近因）与 KV 前缀缓存块哈希稳定性，每份渲染上下文必须（MUST）由显式不可变边界标记 `prefix_boundary_entry_id` 划分为两个严格有序的区域：

### 3.1 Zone A —— 前缀锁定首因区（Prefix-Locked Primacy Zone）

- **内容**：置于提示词头部的 P0 核心锚点、稳定身份/策略框架与高耐久规范锚点。
- **边界封口**：以 `prefix_boundary_entry_id` 封界，并绑定单调递增的 `prefix_epoch` 与密码学 `zone_a_prefix_hash`。
- **不可变规则**：在当前 `prefix_epoch` 锁定后，严禁（MUST NOT）对 Zone A 执行插入、删除、原地编辑或重排，除非满足以下两项条件之一：
  1. **强制安全/治理失效（最高优先级）**：Zone A 中任一条目命中 `ForgetFence` 推进（`I-20`）、`PermissionEpoch` 撤销（`I-13`）或 `Redact` 指令。此时必须（MUST）无视重算成本立即失效 Zone A，必须（MUST）单调递增 `prefix_epoch`，并必须（MUST）向暂存/适配层下发 `PREFIX_CACHE_INVALIDATE` 指令。
  2. **新鲜度收益达标重排**：未触发任何安全围栏，且预期新鲜度收益严格超过加权重算惩罚：
     $$\Delta U_{\text{freshness}} > \alpha \cdot P_{\text{recompute}}$$
     其中 $P_{\text{recompute}}$ 由 `invalidation_cost_tokens` 参数化，$\alpha > 0$ 为策略配置的缓存稳定性权重。

### 3.2 Zone B —— 易变后缀与近因尾区（Volatile Suffix & Recency Tail）

- **内容与 U 型排序**：追加在 `prefix_boundary_entry_id` 之后的所有条目均位于 Zone B，必须（MUST）遵循 U 型显著性排序：
  - **中段（低权重区）**：`P2_ext` 背景上下文、压缩摘要与瞬态 `tool_scratch` 条目。
  - **近因尾段（最高当前轮显著性）**：本轮高优 `P1_task` 已验证证据、活跃 `conflict_markers`（`I-14`）以及 `AbstentionEnvelope` / 认识论限定指令。
- **零爆炸半径保证**：严格在 Zone B 内执行追加、裁剪、压缩或重排必须（MUST）对 Zone A 产生 **0 字节**改动，并必须（MUST）完全保持 `zone_a_prefix_hash` 不变。

## 4. 外科手术式上下文编辑原语（`I-07`、`I-08`、`I-19`、`I-20`）

所有上下文编辑操作仅作用于 **Memory Context** 表示层，严禁（MUST NEVER）直接修改 **Canonical Memory**（`I-07`），亦不得等同于或替代 Canonical Forget（`I-08`）。

| 原语 | 允许作用域 | 对规范记忆的影响（`I-07`/`I-08`） | 强制安全围栏 |
|---|---|---|---|
| `Prune` | Zone B（或达标重排时的 Zone A） | **无**（`0` 写入；绝不触发 Forget） | 仅清理低价值上下文条目以回收 Token 预算；在上下文增量审计中记录被裁剪条目 ID |
| `Compress` | Zone B（或经批准重排时的 Zone A） | **无**（`0` 写入） | 必须（MUST）保留 `source_memory_version_refs`、`expansion_handle` 与 `conflict_markers`（`I-19`）；必须（MUST）输出 `CompactionFidelityReceipt` |
| `Redact` | Zone A 或 Zone B（一等原语） | 不直接改写规范记忆；执行经授权的掩码抑制 | 确定性掩码替换；若目标命中 Zone A，必须（MUST）推进 `prefix_epoch` 并发射 `PREFIX_CACHE_INVALIDATE`（`I-20`） |
| `Replace` | Zone B（或经批准重排时的 Zone A） | **无**（`0` 写入） | 严禁覆写或吞并任何未决 `conflict_markers`（`I-14`）；必须引用替代源 `source_memory_version_refs` |

### 4.1 `Compress` 反语义漂移校验（`CompactionFidelityReceipt`）

每次 `Compress` 操作在将压缩条目提交至上下文版本前，必须（MUST）产出结构化 `CompactionFidelityReceipt`：

- **必需字段**：
  - `compaction_op_id`：唯一操作标识
  - `source_memory_version_refs[]`：非空源规范记忆版本引用列表（`I-19`）
  - `expansion_handle`：在保留数据允许时支持按需展开的可解析句柄（`I-19`）
  - `conflict_markers[]`：逐项原样保留输入条目中的所有未决冲突标记（`I-14`）
  - `entity_and_numeric_conservation_ok`（`bool`）：校验命名实体、标识符、单位与数值边界守恒
  - `epistemic_non_escalation_ok`（`bool`）：校验未将任何 `Candidate`、`Intent`、`Plan` 或假设性陈述升格为 `Verified` 或既定事实（`I-06`）
  - `conflict_preservation_ok`（`bool`）：校验未静默合并或丢弃任何活跃冲突（`I-14`）
- **失败关闭拒绝**：若 `entity_and_numeric_conservation_ok`、`epistemic_non_escalation_ok` 或 `conflict_preservation_ok` 任一项为 `false`，或缺失 `source_memory_version_refs` / `expansion_handle`，操作必须（MUST）失败关闭并返回 `COMPACTION_DRIFT_DETECTED`，严禁提交该压缩条目。

## 5. 治理与跨文档收敛边界

1. **`ATTENTION-COST-001` 领域边界**：`01-system-architecture/ATTENTION-COST-001.{en,zh-CN}.md` 评估的是研发工单/任务上下文切换成本，严禁（MUST NOT）与本规范及 `06-memory-context/context-budget-and-sufficiency.md` 治理的推理期 LLM 注意力与 Token 预算混淆。`ATTENTION-COST-001` 内部关于 `AC8` 状态宣称与章节号引用（`§5` vs. `§6`）的矛盾必须（MUST）显式消解，且不得暗示其覆盖推理期 LLM 注意力预算。
2. **`context-manager.md` 流程取代关系**：13 步编排流程（`§10.3`）规范性取代旧版 11 步流程（`§3`），在投递暂存前显式插入充分性停机条件评估（第 2.2 节）与 Zone A `prefix_epoch` / `ForgetFence` 门控（第 3.1 节）。
3. **暂存与缓存策略交接**：`07-agent-integration/context-staging-and-cache-policy.md` 必须（MUST）消费 Zone A 因 `ForgetFence` / `PermissionEpoch` / `Redact` 发射的 `prefix_epoch` 与 `PREFIX_CACHE_INVALIDATE`，并拒绝复用绑定于已过期 `prefix_epoch` 的缓存前缀。

## 6. 可证伪验收门禁（`G-CF-21` 至 `G-CF-25`）

| 门禁 ID | 核验焦点 | 规范性通过标准 |
|---|---|---|
| `G-CF-21` | Zone A 前缀哈希稳定 | Zone B 内追加、裁剪或重排产生 **0** 字节差异与 **0** 次 `zone_a_prefix_hash` 变更。 |
| `G-CF-22` | `ForgetFence` 与 `Redact` Zone A 优先 | 任何命中 Zone A 的 `ForgetFence` 推进、`PermissionEpoch` 撤销或 `Redact` 100% 递增 `prefix_epoch`、发射 `PREFIX_CACHE_INVALIDATE` 并拒用旧前缀。 |
| `G-CF-23` | 双区 U 型排序 | 渲染上下文将 `P0_anchor` 置于 Zone A、低显著性 `P2_ext`/`tool_scratch` 居中于 Zone B、高优 `P1_task` 证据与 `conflict_markers` 置于 Zone B 近因尾段。 |
| `G-CF-24` | 有界充分性停机与拒答 | 超过 $R_{\max}$ 或满足 $\Delta U_r < \tau_{\text{gain}}$ 时 100% 停机；证据谓词未满足时发射规范 CM13-04 `AbstentionEnvelope`。 |
| `G-CF-25` | 压缩反漂移失败关闭 | 注入认识论升格、实体/数值丢失或冲突合并的对抗压缩样本 100% 触发 `COMPACTION_DRIFT_DETECTED`，且规范记忆写次数 `= 0`（`I-07`/`I-08`/`I-19`）。 |

## 7. 外部一手参考文献

- Liu et al. (TACL 2024), *Lost in the Middle: How Language Models Use Long Contexts*（`arXiv:2307.03172`）。
- Jiang et al. (ACL 2024), *LongLLMLingua: Accelerating and Enhancing LLMs in Long Context Scenarios via Prompt Compression*。
- Zheng et al. (NeurIPS 2024), *SGLang: Efficient Execution of Structured Language Model Programs (RadixAttention)* 与 *vLLM Automatic Prefix Caching*。
- Joren et al. (ICLR 2025), *Sufficient Context: A New Lens on Retrieval Augmented Generation Systems*（`arXiv:2411.06037`）；Asai et al. (ICLR 2024), *Self-RAG*（`arXiv:2310.11511`）。
