---
document_metadata:
  authority:
    canonical_conflict_status: None
    canonical_status: Non-Canonical
    normative_status: Informative
  bilingual_counterpart:
    en: docs/en/06-memory-context/requirement-graph-optimizer-and-compaction-fidelity-contract.md
    source: 06-memory-context/requirement-graph-optimizer-and-compaction-fidelity-contract.md
  domain: memory-context
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      last_verified_date: null
      verification_status: Unverified
    modification_status: Modified
    usage_status: Superseded
  role: design-specification
  steward: "Architecture Governance"
---
# 任务需求图、次模 CELF 预算优化器、Fail-Closed 压缩保真与 6 阶段溢出契约
- 文档 ID：MC-REQ-OPT-001
- 源规范：[规范性原文](../../../06-memory-context/requirement-graph-optimizer-and-compaction-fidelity-contract.md)
- 源版本：082ca75e8801cc4f8b95648ad35f5c6a1eb4e14a
- 对应英文：[Task Requirement Graph, Submodular CELF Budget Optimizer, Fail-Closed Compaction Fidelity, and Six-Stage Overflow Contract](../../en/06-memory-context/requirement-graph-optimizer-and-compaction-fidelity-contract.md) ; 状态：Superseded（在 `MG-OPEN-01` / `#4461` 下由 `CM17-05` 与 `06-memory-context/context-budget-and-sufficiency.md` 取代；历史 `CM14-04` 草案 `#3393`） ; Owner：Owner G（Memory Context — 主责）、Owner I（`POLICY_SAFETY` 硬过滤）、Owner C（任务意图与遥测）、Owner F（候选召回集）、Owner H（线协议与渲染 Token 计量）

> **已取代（SUPERSEDED，`MG-OPEN-01`，`#4461`）：** 本 `CM14-04`（`MC-REQ-OPT-001`）草案现为 **Superseded / Non-Canonical / Informative**。Stage B 优化器、双轨预算核算、配额划分、5 阶段 `L1–L5` 溢出降级及确定性四元组平局决胜的唯一规范权威为 `06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md`（`CM17-05`）与 `06-memory-context/context-budget-and-sufficiency.md`（L3 手术式压缩委派至 `CM16-04`）。严禁实现已废弃的 `CM14-04` 静态倍率（`1.25/1.50/2.00`）、单调次模 CELF 声明、独立 `8%` 保留桶或 6 阶段 `FAIL_CLOSED_ESCALATE` 阶梯。
## 1. 适用范围、`MG-OPEN-01` 收口与跨 Owner 边界
本规范在 `06-memory-context/` 下以独立零碰撞规范性契约形式收口 **`MG-OPEN-01`**（跟踪 **CM14-04 `#3393`**），对 `06-memory-context/context-budget-and-sufficiency.md` 的交叉引用后置于在途 PR `#3363`/`#3242`，不触碰任何 `crates/**` 或 CI 实现代码。 ; **不变量守恒**：本契约严格维持已冻结的 24 条系统不变量（`I-01` 至 `I-24`），严禁（MUST NOT）引入任何新的不变量编号。本契约落实 **`I-07`**（Memory Context 编辑绝不改写规范记忆）、**`I-08`**（上下文裁剪/溢出绝不触发规范遗忘）与 **`I-19`**（可校验的压缩保真与源指针可展开性）。 ; **跨 Owner 职责边界**： ; **Owner G（Memory Context）** 主责 `TaskRequirementGraph` 装配、确定性 CELF 预算优化器、`CompactionFidelityValidator` 与 `OverflowPlanner`。 ; **Owner I（Security Governance）** 主责 `POLICY_SAFETY` 硬过滤策略；被 Owner I 拒绝的条目严禁（MUST NOT）进入优化候选集。 ; **Owner C（Agent Integration）** 提供结构化任务意图与运行时遥测输入。 ; **Owner F（Memory Runtime）** 提供满足围栏约束的候选召回集。 ; **Owner H（BMCP Protocol）** 负责线协议序列化与渲染侧 Token 计量。
## 2. 十维 `TaskRequirementGraph` 与五维 `BudgetVector`
### 2.1 十维 `TaskRequirementGraph` DAG
每次上下文装配调用必须（MUST）构建覆盖以下十个规范需求维度的有向无环 `TaskRequirementGraph`：
| 维度 # | 维度标识 | 权威产出国/Owner | 在装配中的作用 |
| --- | --- | --- | --- |
| 1 | `POLICY_SAFETY` | Owner I | 强制安全/策略硬约束（`P0`） |
| 2 | `TASK_OBJECTIVE` | Owner C | 核心用户/代理目标与验收框架（`P0`） |
| 3 | `CONSTRAINTS_NEGATIONS` | Owner C / Owner G | 显式禁止项、否定词与边界约束（`P0`） |
| 4 | `ACTIVE_ENTITY_STATE` | Owner F | 任务执行所需的当前实体状态 |
| 5 | `TEMPORAL_VALIDITY_WINDOW` | Owner F | 主张的有效时间与新鲜度边界 |
| 6 | `CONFLICT_UNCERTAINTY_ANCHOR` | Owner F / Owner G | 活跃矛盾冲突与未决认知缺口 |
| 7 | `RECALLED_CANDIDATE_EVIDENCE` | Owner F | 带评分的情景/语义候选记忆 |
| 8 | `PROCEDURAL_TOOL_CONTEXT` | Owner C | 活跃工具 Schema 与有界暂存区引用 |
| 9 | `PROVENANCE_EXPANSION_HANDLE` | Owner G | 保留审计溯源链的可展开 `source_ref` 指针 |
| 10 | `TELEMETRY_RENDER_METADATA` | Owner H | 线协议封装、分词器画像与渲染计量 |
### 2.2 五维 `BudgetVector` 与按脚本分层的分词安全乘数
每次优化运行必须（MUST）强制执行五维 `BudgetVector`：`(max_tokens, max_items, max_ref_depth, max_render_bytes, max_assembly_latency_ms)`。 ; **按脚本分层的 `tokenizer_safety_multiplier`**：离线 Token 估算必须（MUST）对原始 Token 估算值乘以按脚本分层的安全系数，防止与模型实际分词器偏差导致的静默推理窗口截断： ; 拉丁 / ASCII 为主文本：**`1.25`** ; 混合脚本与源代码：**`1.50`** ; CJK 及复杂非拉丁脚本：**`2.00`** ; **零未校准裸估算**：装配器严禁（MUST NOT）对任何非空候选条目使用未校准（`1.00`）裸 Token 估算进行预算计量。
## 3. 确定性单调次模 CELF 优化器
在 `BudgetVector` 背包约束下挑选候选条目必须（MUST）执行经 Cost-Effective Lazy Forward（**CELF**）惰性求值加速的确定性单调次模最大化算法： ; **不可突破的硬性保底配额**：在任意候选分布下，优化器必须（MUST）为 `P0`（`POLICY_SAFETY`、`TASK_OBJECTIVE`、`CONSTRAINTS_NEGATIONS`）保留不少于 **`P0_RESERVE >= 25%`** 的有效 Token 预算，并为活跃 `CONFLICT_UNCERTAINTY_ANCHOR` 条目保留不少于 **`CONFLICT_UNCERTAINTY_RESERVE >= 8%`** 的预算，防止高分单边摘要挤出未决冲突或不确定性信息。 ; **确定性四元组平局决胜顺序**：当两条候选条目的单位 Token 边际收益相同时，优化器必须（MUST）严格按以下全序决胜： ; 1. `marginal_gain_per_token DESC` ; 2. `priority_tier ASC` ; 3. `canonical_recency_seq DESC` ; 4. `stable_item_id ASC` ; **可复现不变量**：相同的 `(TaskRequirementGraph, BudgetVector, candidate_set)` 输入在多次独立运行中必须（MUST）产出逐位一致的选中条目序列。
## 4. Fail-Closed `CompactionFidelityValidator`（`I-07` / `I-19`）
每条经过压缩或摘要处理的上下文条目在准入上下文之前必须（MUST）通过两级失败关闭的 `CompactionFidelityValidator` 校验： ; **Tier-1 结构化零丢失槽位校验**：校验器必须（MUST）验证以下六类强制槽位零丢失： ; 1. 主体 / 实体身份 ; 2. 否定 / 禁止极性 ; 3. 数值与计量单位 ; 4. 时间有效期边界 ; 5. 未决冲突标记 ; 6. 原始可展开 `source_ref` 指针（`I-19`） ; **Tier-2 原子事实 NLI 一致性校验**：校验器必须（MUST）验证压缩文本与源证据之间的原子事实蕴含一致性（对标 FActScore / MiniCheck / SummaC / AlignScore 协议），防止产生无证据支撑主张或认知等级漂移。 ; **失败关闭回退**：若 Tier-1 或 Tier-2 任一校验失败，装配器必须（MUST）回退至未压缩原条目或向溢出规划器上报 `UNCOMPRESSIBLE`；严禁（MUST NOT）静默写入失真或未经验证的摘要。 ; **零规范记忆回写（`I-07`）**：`CompactionFidelityValidator` 及全部上下文编辑原语必须（MUST）仅作用于 Memory Context 视图，严禁（MUST NOT）调用任何指向规范记忆库（Canonical Memory）的写入或修改接口。
## 5. 六阶段确定性 `OverflowPlanner`（`I-08`）
当必需条目超出 `BudgetVector` 时，`OverflowPlanner` 必须（MUST）严格按顺序执行固定的六阶段确定性降级阶梯：
| 阶段 | 动作 | 强制护栏 |
| --- | --- | --- |
| `Stage 1` | 裁剪低优冗余条目 | 保留全部 `P0`、`POLICY_SAFETY` 与冲突锚点 |
| `Stage 2` | 折叠低优冗长详情 | 保留可展开 `source_ref` 句柄 |
| `Stage 3` | 对非 `P0` 条目执行保真校验压缩 | 每份压缩产物必须（MUST）通过 `CompactionFidelityValidator` |
| `Stage 4` | 收缩候选检索窗口 | 保持 `P0_RESERVE >= 25%` 与 `CONFLICT_UNCERTAINTY_RESERVE >= 8%` 不被突破 |
| `Stage 5` | 仅保留 `P0` + `CONFLICT_UNCERTAINTY_ANCHOR` 条目 | 不保留任何非必需上下文 |
| `Stage 6` | 返回 `FAIL_CLOSED_ESCALATE` | 必须（MUST）返回显式升级信封；严禁（MUST NOT）静默丢弃 `P0` |
- **零静默丢弃 `P0` / `POLICY_SAFETY`**：`OverflowPlanner` 的任何阶段均不得 (MAY) 静默丢弃 `P0` 或 `POLICY_SAFETY` 条目；到达 Stage 6 且 `P0` 预算仍无法满足时必须（MUST）返回 `FAIL_CLOSED_ESCALATE`。 ; **与规范遗忘严格隔离（`I-08`）**：溢出过程中被裁剪或折叠的每条记录必须（MUST）仅标注为 Memory Context 视图变更，严禁（MUST NEVER）触发规范记忆删除、归档或 `ForgetFence` 推进。
## 6. 可证伪验收门禁（`GATE-CTX-OPT-01..06`）
| 门禁编号 | 验证焦点 | 可证伪通过判据 |
| --- | --- | --- |
| `GATE-CTX-OPT-01` | 按脚本分层的分词安全乘数 | 所有非空预算计算均应用 `1.25`（拉丁）/ `1.50`（混合/代码）/ `2.00`（CJK/复杂脚本），零未校准裸估算 |
| `GATE-CTX-OPT-02` | 硬性配额与确定性平局决胜 | 任意候选分布下 `P0_RESERVE >= 25%` 与 `CONFLICT_UNCERTAINTY_RESERVE >= 8%` 不可突破；4 元组平局决胜 100% 确定 |
| `GATE-CTX-OPT-03` | Fail-Closed 压缩保真（`I-19`） | 丢失 6 类零丢失槽位任一项或缺失可展开 `source_ref` 时触发确定性失败关闭拒绝 |
| `GATE-CTX-OPT-04` | 规范记忆写隔离（`I-07`） | 压缩或上下文编辑路径上不存在任何指向 Canonical Memory 的写接口引用 |
| `GATE-CTX-OPT-05` | 六阶段溢出与遗忘隔离（`I-08`） | 到达 Stage 6 返回 `FAIL_CLOSED_ESCALATE`；零静默丢弃 `P0` 且零规范遗忘触发 |
| `GATE-CTX-OPT-06` | 跨 Owner 边界与 Pure-Arch 卫生 | Owner G/I/C/F/H 边界清晰、EN/ZH 镜像 1:1 同步、零 `crates/**`、零 `I-24` 之外的新不变量 |
## 7. 外部一手文献参考
- Sviridenko (2004), *A note on maximizing a submodular set function subject to a knapsack constraint* ; Lee et al. (SODA 2009), *Non-monotone Submodular Maximization under Matroid and Knapsack Constraints* ; Lin & Bilmes (ACL 2011), *A Class of Submodular Functions for Document Summarization* ; Leskovec et al. (KDD 2007), *Cost-effective Outbreak Detection in Networks*（CELF） ; Jiang et al., *LLMLingua*（EMNLP 2023）、*LongLLMLingua*（arXiv:2310.06839）与 *LLMLingua-2*（arXiv:2403.12968） ; Min et al., *FActScore*（EMNLP 2023）；Tang et al., *MiniCheck*（arXiv:2404.10774）；Laban et al., *SummaC*（arXiv:2111.09525）；Zha et al., *AlignScore*（arXiv:2305.15425）；NAACL 2024 Findings（`2024.findings-naacl.247`）；OpenAI `tiktoken`
