---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3422（CM15-06）的 Draft/Candidate Stage-1 规范性契约：双时态信念查询（AS_OF/BELIEF_DIFF）、Scope 前缀时间索引隐私与多指标冲突检测。"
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
    canonical_status: Candidate
    canonical_scope: "Normative Stage-1 design contract and falsifiable acceptance gates for Bitemporal Belief Query (AS_OF/BELIEF_DIFF), Scope-Prefixed Temporal Index Privacy, and Multi-Metric Conflict Detection (Issue #3422 / CM15-06)"
    canonical_scope_id: "domain-model/bitemporal-belief-query-scope-temporal-index-conflict-metrics"
    canonical_scope_keywords:
      - bitemporal-belief-query
      - as-of-belief-diff
      - scope-prefixed-temporal-index
      - conflict-detection-metrics
      - zero-t-forget-oracle
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/bitemporal-belief-query-and-conflict-metrics-contract.md"
    en: "docs/en/02-domain-model/bitemporal-belief-query-and-conflict-metrics-contract.md"
    zh-CN: null
---

# 双时态信念查询（AS_OF/BELIEF_DIFF）、Scope 前缀时间索引隐私与多指标冲突检测契约

- 版本：1.0.0-draft
- 状态：**Draft / Candidate**（拟议规范性架构目标；合入并通过 Owner 批准前非最终 SSOT）
- 源规范：[规范性原文](../../../02-domain-model/bitemporal-belief-query-and-conflict-metrics-contract.md)
- 源版本：6d44c0e2251cbe4a0ada637afb4e500608a9485c
- 范围：Issue #3422（`CM15-06`）的 Stage 1 独立零碰撞规范性契约与可证伪验收门禁（`GATE-CM-TMP-01..06`）；零触碰 `epistemic-and-temporal-semantics.md` 或 `crates/**`，且严格遵循 `I-01..I-24`。

## 1. 权威边界与规范基线

1. **Owner 权责划分**：本规范主责方为 **Owner B（Domain Model）**；协同会签方包括 **Owner D（Governance）**（负责 Forget 历史覆盖与零 `t_forget` 存在性 oracle）、**Owner F（Retrieval）**（负责时间索引前导键下推与查询算子）以及 **Owner I（Auth）**（负责跨 Scope 统计侧信道隔离）。
2. **Stage 1 零碰撞范围**：本独立规范面向 Issue #3422（`CM15-06`），在不修改 [认知与时间语义](epistemic-and-temporal-semantics.md) 或 `crates/**` 的前提下收口 [认知与时间语义](epistemic-and-temporal-semantics.md)（L134、L198、L210）的三处架构缺口。向 [认知与时间语义](epistemic-and-temporal-semantics.md) 补充 Stage 2 反链指针将待重叠在途 PR 合入后再执行。全部规则严格遵循 `I-01..I-24`，不引入新不变量。
3. **外部可验证参考**：双时态 SQL 与数据库语义对标 [Kulkarni & Michels (ACM SIGMOD Record, 2012) — Temporal Features in SQL:2011](https://sigmodrecord.org/2012/09/30/temporal-features-in-sql2011/)、[Richard T. Snodgrass — Developing Time-Oriented Database Applications in SQL](https://cs.arizona.edu/~rts/tdbbook.pdf)、[XTDB Documentation — Bitemporal Time in XTDB](https://docs.xtdb.com/about/time-in-xtdb.html)、[Datomic Documentation — Overview](https://docs.datomic.com/datomic-overview.html) 与 [Rasmussen et al. (arXiv:2501.13956) — Zep](https://arxiv.org/abs/2501.13956)；区间代数与冲突评测对标 [James F. Allen (CACM 1983)](https://cse.unl.edu/~choueiry/Documents/Allen-CACM1983.pdf)、[SemEval-2013 Task 1: TempEval-3](https://aclanthology.org/S13-2013.pdf)、[Chen et al. (arXiv:2312.11053)](https://arxiv.org/abs/2312.11053) 与 [PubMed 23524645](https://pubmed.ncbi.nlm.nih.gov/23524645/)。

## 2. `BitemporalBeliefQueryContract`（`I-15`、`I-20`）

### 2.1 四条正交时间轴（`I-15`）

每条时态 Claim 记录必须（MUST）维护四条严格正交的时间轴，严禁（MUST NOT）混用或以一条时间轴替代另一条：

| 时间轴 | 字段 | 语义 |
|---|---|---|
| 1. 事件时间 | `event_time` | 真实世界事件发生时间（通过 `TimeValue` 规范化，可携带边界不确定性） |
| 2. 记录时间 | `recorded_time` | 系统首次持久化摄入的不可变时间戳 |
| 3. 有效区间 | `valid_interval` | 命题成立的默认左闭右开有效区间 `[valid_start, valid_end)`（`TimeValue`） |
| 4. 规范提交时间 | `canonical_commit_time` | 驱动事务时态 `known_by` 查询的规范态提交可见时间戳 |

### 2.2 形式化 `AS_OF` 与 `BELIEF_DIFF` 查询算子

1. **`AS_OF(scope_id, known_by = T2, valid_at = T)`**：必须（MUST）返回 `scope_id` 内满足 `canonical_commit_time <= T2`、`valid_interval` 经 `evaluate_temporal_overlap` 与 `T` 非不相交且未被 Forget 覆盖的授权信念切片。
2. **`BELIEF_DIFF(scope_id, known_by_a, known_by_b, valid_at = T)`**：必须（MUST）计算 `AS_OF(scope_id, known_by_a, valid_at = T)` 与 `AS_OF(scope_id, known_by_b, valid_at = T)` 之间的确定性认知增量，并将每条变更 Claim 分类为 `ADDED`、`RETRACTED`、`SUPERSEDED` 或 `CONFLICT_STATE_CHANGED`（`CONFLICT_OPENED | CONFLICT_RESOLVED`）。
3. 两个算子在访问任何时间索引前必须（MUST）对缺失或未授权的 `scope_id` 执行 Fail-Closed 拒收。

### 2.3 Forget 绝对历史覆盖与零 `t_forget` 存在性 Oracle（`I-20`）

1. 记录一旦在 Owner D/I 权威下被 Forget，对**所有**历史 `AS_OF(scope_id, known_by = T2, valid_at = T)` 与 `BELIEF_DIFF` 查询均必须（MUST）完全不可见，包括所有满足 `T2 < t_forget` 的历史时间点。
2. 查询响应严禁（MUST NOT）返回任何差异化错误码（如 `FORGOTTEN_AT_T`）、脱敏墓碑或计数占位符以暴露记录曾经存在或于 `t_forget` 被遗忘。被遗忘记录在外部可观测性上必须（MUST）与从未存在过的记录完全不可区分。

## 3. `TemporalIndexScopePrivacyContract`（`I-13`）

1. **强制前导键前置过滤下推**：所有时间索引与区间索引（B-Tree、GiST 或区间树）必须（MUST）将 `scope_id` 作为最左前导键 `(scope_id, ...)`，并在存储引擎访问路径层必须（MUST）强制执行前置过滤下推（pre-filter pushdown）。
2. **禁止后置过滤**：严禁（MUST NOT）采用全局时间范围扫描后再于应用层按 `scope_id` 后置过滤的查询执行路径。
3. **零跨 Scope 统计侧信道**：存储层与检索层严禁（MUST NOT）维护或暴露跨 `scope_id` 共享的时间桶直方图、跨 Scope 基数估算器或共享缓存命中率遥测，防止攻击者推断其他 Scope 的事件存在性或时间分布密度。

## 4. `ConflictDetectionMetricsContract`（`I-14`、`I-22`）

### 4.1 Allen 区间重叠族与谓词基数区分

1. **Allen 重叠族绑定**：冲突候选判定必须（MUST）绑定 Allen 区间代数重叠族（`overlaps`、`during`、`starts`、`finishes`、`equals`、`contains`），并通过 `evaluate_temporal_overlap` 符号化求值（`DEFINITELY_OVERLAPPING` 或 `POSSIBLY_OVERLAPPING`）。
2. **谓词基数语义区分**：
   - **函数型谓词**（任一有效时刻仅允许单一取值，如单一当前主雇主或主居住地）：在重叠 `valid_interval` 窗口内出现不同互斥客体值时必须（MUST）触发 `ConflictSet` 生成，绝不静默覆盖（`I-14`）。
   - **开放多值谓词**：在重叠窗口内并存多个不同取值可以（MAY）合法共存，除非存在显式语义对立或极性冲突。
3. **相邻非重叠合法演进**：相邻左闭右开区间 `[t1, t2)` 与 `[t2, t3)` 属于 Allen `meets` / `met-by` 关系（`DEFINITELY_DISJOINT`），严禁（MUST NOT）被误判为冲突。

### 4.2 废除单一 F1 与三项分离评测指标

评测门禁严禁（MUST NOT）将非对称冲突风险折叠进单一综合 F1 指标。每项冲突检测基准必须（MUST）声明公开可复现数据集与工作负载配置（`I-22`），且必须（MUST）分别报告以下三项可证伪指标：

| 指标 | 定义 | 规范性阈值 |
|---|---|---|
| **MCR**（漏检率，Missed Conflict Rate） | 检测器漏报的真实冲突占全部真值冲突的比例 | 函数型谓词 `<= 2%`；开放谓词 `<= 5%` |
| **FCR**（误报率，False Conflict Rate） | 输出的 `ConflictSet` 提案中非真实冲突的比例 | `<= 10%` |
| **TNER**（非重叠时态误判率，Temporal Non-Overlap Error Rate） | 将连续非重叠合法演进（如 `[t1, t2)` 与 `[t2, t3)`）误判为冲突的比例 | `<= 5%` |

## 5. 可证伪验收门禁（`GATE-CM-TMP-01..06`）

以下六项验收门禁必须（MUST）在蓄意反例上失败、在合规输入上通过：

| 门禁编号 | 目标要求 | 关联不变量 | 证伪 / 通过条件 |
|---|---|---|---|
| `GATE-CM-TMP-01` | 四条正交时间轴与 `AS_OF`/`BELIEF_DIFF` 语义 | `I-15` | 契约正交声明 `event_time`、`recorded_time`、`valid_interval [valid_start, valid_end)` 与 `canonical_commit_time`，并形式化定义确定性 `AS_OF` 与 `BELIEF_DIFF` 输出。 |
| `GATE-CM-TMP-02` | Forget 绝对历史覆盖与零 `t_forget` oracle | `I-20` | 被遗忘记录对所有 `T2`（含 `T2 < t_forget`）不可见；响应零差异化错误码、零墓碑、零暴露 `t_forget` 的计数占位符。 |
| `GATE-CM-TMP-03` | Scope 前导键时间索引下推与零统计泄漏 | `I-13` | 所有时间/区间索引强制 `(scope_id, ...)` 前导键前置过滤下推；明文禁止全局扫描+后置过滤及跨 Scope 直方图/基数泄漏。 |
| `GATE-CM-TMP-04` | Allen 重叠族与谓词基数规则 | `I-14` | 冲突触发绑定 Allen 重叠族并区分函数型/开放型谓词；相邻 `[t1, t2)` 与 `[t2, t3)` 求值为 `DEFINITELY_DISJOINT` 且绝不触发冲突。 |
| `GATE-CM-TMP-05` | 三项分离冲突评测指标 | `I-14`, `I-22` | 门禁分别报告 `MCR`（`<= 2%` 函数型 / `<= 5%` 开放型）、`FCR <= 10%` 与 `TNER <= 5%` 并绑定工作负载声明；以单一 F1 掩盖退化 Fail-Closed 拒收。 |
| `GATE-CM-TMP-06` | Stage 1 双语对齐与纯架构边界 | `I-23`, `I-24` | 根规范与 `docs/{en,zh-CN}/` 镜像在标题树、RFC 2119 动词与 `源版本` blob SHA 上 1:1:1 一致；零 `crates/**` 改动且严守 `I-01..I-24`。 |
