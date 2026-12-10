---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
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
      last_verification_note: "Issue #3412 (SR17-03) 的 Draft/Candidate 阶段 1 规范性设计契约与可证伪验收门禁；Owner F/D/I 评审与可执行压测验证仍待完成。"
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
    canonical_scope: "Normative design contract for Scoped ANN Prefilter Execution, Conflict-Preserving Multi-Channel Fusion, and Per-Hop Authorized Provenance Graph Traversal (Issue #3412 / SR17-03)"
    canonical_scope_id: "memory-runtime/scoped-ann-prefilter-and-conflict-preserving-fusion"
    canonical_scope_keywords:
      - scoped-ann-prefilter
      - conflict-preserving-fusion
      - deterministic-rrf
      - provenance-graph-constraint
      - scope-filter-bitmap
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/scoped-ann-prefilter-and-conflict-preserving-fusion-contract.md"
    en: "docs/en/05-memory-runtime/scoped-ann-prefilter-and-conflict-preserving-fusion-contract.md"
    zh-CN: null
---

# 作用域 ANN 前置过滤、保冲突多通道融合与逐跳鉴权溯源图契约

- 版本：1.0.0-draft
- 状态：**Draft / Candidate**（拟议规范性架构契约；合入并通过 Owner F、D、I 验收前非最终 SSOT）
- 源规范：[规范性原文](../../../05-memory-runtime/scoped-ann-prefilter-and-conflict-preserving-fusion-contract.md)
- 源版本：b0fedadff677ee757f0c2c8a285338b35e8523dd
- 追踪 Issue：`#3412`（`SR17-03`）
- 阶段 1 零碰撞边界：仅新增本独立契约及其 EN/ZH-CN 双语镜像；阶段 2 对 `05-memory-runtime/retrieval-engine.md`（L95–115, L166）的最小交叉引用指针更新将滞后于在途 PR 合入后另开小 PR 完成。与 `SR15-03`（`#3337`，仅只读消费 `tombstone_ratio`）、`SR16-02`（`#3374`）及 `SR16-06`（`#3378`）正交无重叠。严禁修改 `crates/**`、`14-ai-development/work-items/INDEX.md` 或 CI 工作流。

## 1. 目标、不变量与所有权边界

本规范定义 AiMemoryBrainArchitecture Memory Runtime 中**作用域 ANN 前置过滤执行**、**保冲突多通道融合**与**逐跳鉴权溯源图遍历**的规范性架构契约（Issue `#3412` / `SR17-03`）。

### 1.1 强制执行的架构不变量

| 不变量 | 本契约中的规范性要求 |
| :--- | :--- |
| **I-05**（作用域与租户隔离） | 每一次 ANN 检索、精确扫描、融合候选与溯源跳步 MUST 在候选准入前强制执行 `tenant_id` 与 `ScopeFilterBitmap` 隔离；跨租户或未授权记忆的存在性 MUST NEVER 泄漏。 |
| **I-12**（冲突保留） | 多通道融合 MUST 保留冲突记忆主张与竞争版本；去重 MUST 严格以 `(memory_id, memory_version_id)` 为键，且 MUST NOT 合并不同版本或竞争主张。 |
| **I-13**（时态与认识论有效性） | 已过期、已撤销或有效性窗口未激活的版本 MUST 在排序与融合前被 `VALIDITY_WINDOW_ACTIVE` 排除。 |
| **I-14**（墓碑与遗忘排除） | 已墓碑化或已遗忘的记录 MUST 被 `TOMBSTONE_EXCLUDED` 排除，并在选择性与墓碑率路由（$\rho_{\text{tomb}}$）中计入。 |
| **I-20**（确定性重放与可复现性） | 对于相同候选集与平局决胜键，融合排序 MUST 产生确定性的平局决胜顺序。 |
| **I-22**（失效闭环安全） | 未建索引的安全谓词、扫描预算耗尽、校准回退与未授权溯源跳步 MUST 失效闭环，而不是降级为无界全局后过滤或静默存在性泄漏。 |
| **I-23 / I-24**（有界资源与溯源完整性） | 迭代过滤图遍历与溯源图扩展 MUST 遵守扫描元组数、跳数、扇出与已访问节点数的硬上限并启用环检测。 |

### 1.2 所有权与跨 Issue 正交边界

- **主责任方**：**Owner F**（Memory Runtime & Retrieval Engine）。
- **协同责任方**：**Owner D**（Memory Brain / 规范存储与索引元数据）与 **Owner I**（Security Governance & Authorization）。
- **正交关系**：
  - `SR15-03`（`#3337`）：本契约仅以只读方式消费 `tombstone_ratio`（$\rho_{\text{tomb}}$）作为路由输入；墓碑压缩机制仍归属 `SR15-03`。
  - `SR16-02`（`#3374`）与 `SR16-06`（`#3378`）：本契约与 `SR16-02`、`SR16-06` 严格正交，对其产物零修改。
  - **阶段 2 滞后范围**：`05-memory-runtime/retrieval-engine.md`（L95–115, L166）的最小交叉引用指针更新滞后至在途 PR 合入后的阶段 2 后续 PR 完成。

---

## 2. 三态 `ScopedAnnExecutionPlan`（静态禁止 `GLOBAL_POST_FILTER`）

无约束全局 ANN 检索叠加后过滤（`GLOBAL_POST_FILTER`）在低谓词选择性下会出现灾难性召回坍塌，并在安全作用域之间制造时序/存在性侧信道。因此，查询规划器 MUST 静态禁止将 `GLOBAL_POST_FILTER` 作为执行计划变体。

每一个带作用域的向量检索请求 MUST 解析为 `ScopedAnnExecutionPlan` 中三个显式执行态之一：

```yaml
ScopedAnnExecutionPlan:
  forbidden_plans:
    - GLOBAL_POST_FILTER   # 静态不可表示 / 计划校验期直接拒绝
  states:
    - STATE_A_PHYSICAL_SHARD_ANN
    - STATE_B_FILTERED_GRAPH_ITER
    - STATE_C_SCOPED_EXACT_SCAN
  inputs:
    scope_filter_bitmap: ScopeFilterBitmap
    estimated_local_selectivity: float64   # s_hat_local in [0.0, 1.0]
    tombstone_ratio: float64               # rho_tomb in [0.0, 1.0), 只读自 SR15-03
    scoped_payload_kib: uint64
    has_unindexed_security_predicate: bool
    graph_traversal_efficiency_gamma: float64  # gamma > 1.0 按索引族标定
```

### 2.1 状态选择与迁移规则

令 $\hat{s}_{\text{local}}$ 表示目标物理作用域分片内的估计存活选择性，$\rho_{\text{tomb}}$ 表示只读自 `SR15-03` 的分片墓碑率，并定义精确扫描交叉阈值：

$$s_{\min} = \frac{1}{\gamma}\left(1 - \rho_{\text{tomb}}\right)$$

1. **`STATE_C_SCOPED_EXACT_SCAN`（作用域内直接精确扫描）**：
   - 当以下任一条件成立时，规划器 MUST 选择 `STATE_C_SCOPED_EXACT_SCAN`：
     - `scoped_payload_kib <= 10240`（10 MiB）；
     - $\hat{s}_{\text{local}} \le s_{\min}$；
     - `has_unindexed_security_predicate == true`。
   - 执行期 MUST 直接在 `ScopeFilterBitmap` 准入的记录上使用 SIMD 内核计算向量距离，而不触碰作用域外向量。
   - 若执行期间超出作用域候选字节或元组预算，引擎 MUST 以类型化错误 `SCOPE_SCAN_BUDGET_EXCEEDED` 失效闭环，且 MUST NOT 回退至 `GLOBAL_POST_FILTER`。

2. **`STATE_A_PHYSICAL_SHARD_ANN`（物理分片作用域 ANN）**：
   - 当 `STATE_C_SCOPED_EXACT_SCAN` 不适用时，当且仅当 $\hat{s}_{\text{local}} \ge 0.40$ 且 $\rho_{\text{tomb}} < 0.15$ 且查询作用域直接映射至隔离的物理租户/作用域分片时，规划器 MUST 选择 `STATE_A_PHYSICAL_SHARD_ANN`。
   - 遍历 MUST 严格限定在该物理分片索引内，且 MUST 在将任何候选写入 top-$k$ 堆之前内联应用 `ScopeFilterBitmap` 校验。

3. **`STATE_B_FILTERED_GRAPH_ITER`（过滤图迭代遍历）**：
   - 当处于中等选择性（$s_{\min} < \hat{s}_{\text{local}} < 0.40$）或较高墓碑率（$\rho_{\text{tomb}} \ge 0.15$）且未直接触发 `STATE_C` 时，规划器 MUST 选择 `STATE_B_FILTERED_GRAPH_ITER`。
   - 执行期 MUST 执行具备 ACORN 风格 2-hop 谓词子图扩展（当 1-hop 谓词连通性下降时按 `ScopeFilterBitmap` 过滤扩展 2-hop 邻居）的谓词感知图遍历，且 MUST 强制执行单次查询硬上限 `max_scan_tuples <= 20000`。
   - 若 `STATE_B_FILTERED_GRAPH_ITER` 在满足 `top_k` 前耗尽 `max_scan_tuples` 或检测到断连谓词子图，引擎 MUST 执行向 `STATE_C_SCOPED_EXACT_SCAN` 的**单向升级**（若在精确扫描预算内），或以 `SCOPE_SCAN_BUDGET_EXCEEDED` 失效闭环。引擎 MUST NOT 从 `STATE_C` 振荡回退至 `STATE_B` 或 `STATE_A`。

| 状态 | 进入条件 | 执行机制 | 升级 / 失败处理 |
| :--- | :--- | :--- | :--- |
| `STATE_A_PHYSICAL_SHARD_ANN` | $\hat{s}_{\text{local}} \ge 0.40 \land \rho_{\text{tomb}} < 0.15$ 且命中物理分片 | 隔离物理分片内联过滤 ANN | 单向升级至 `STATE_B` 或 `STATE_C` |
| `STATE_B_FILTERED_GRAPH_ITER` | 中等选择性或 $\rho_{\text{tomb}} \ge 0.15$ | ACORN 2-hop 谓词子图扩展，`max_scan_tuples <= 20000` | 单向升级至 `STATE_C` 或失效闭环 `SCOPE_SCAN_BUDGET_EXCEEDED` |
| `STATE_C_SCOPED_EXACT_SCAN` | 载荷 $\le 10,240$ KiB、$\hat{s}_{\text{local}} \le s_{\min}$ 或存在未索引安全谓词 | 基于 `ScopeFilterBitmap` 的 SIMD 精确距离扫描 | 失效闭环 `SCOPE_SCAN_BUDGET_EXCEEDED`（终态；禁止降级） |

---

## 3. `MultiChannelFusionContract`（保冲突确定性多通道融合）

记忆检索融合多类异构通道（例如稠密 ANN、词法 BM25、结构化/符号检索与溯源扩展候选）。所有通道在进入上下文装配前 MUST 经过 `MultiChannelFusionContract`。

### 3.1 四项强制融合前硬门禁

任意检索通道产出的每一个候选在进入分值计算与融合前 MUST 通过以下全部四项硬门禁；未通过任一门禁的候选 MUST 立即丢弃：

1. `SCOPE_ACL_VERIFIED`：调用主体在 `ScopeFilterBitmap` 与生效 ACL 策略下对候选的 `tenant_id` 与 `scope_id` 具备授权（`I-05`）。
2. `TOMBSTONE_EXCLUDED`：候选未被墓碑化且未被生效遗忘栅栏取代（`I-14`）。
3. `VALIDITY_WINDOW_ACTIVE`：候选的时态与认识论有效性窗口覆盖查询评估时间戳（`I-13`）。
4. `PROVENANCE_HOP_AUTHORIZED`：若候选通过溯源遍历到达，其授权路径上的每个中间节点与边均已通过逐跳鉴权（§4）。

### 3.2 保冲突去重（`I-12`）

- 跨通道去重 MUST 严格以复合标识 `(memory_id, memory_version_id)` 为键。
- 融合过程 MUST NOT 合并同一 `memory_id` 下的不同 `memory_version_id` 条目，且 MUST NOT 基于余弦相似度、词法重叠或共享实体提及合并不同 `memory_id` 记录。
- 融合结果中保留的冲突或互斥主张 MUST 标注共享的 `conflict_cluster_id`，使下游上下文装配与推理层完整观测全部竞争证据。

### 3.3 融合模式与校准治理

```yaml
MultiChannelFusionContract:
  default_mode: DETERMINISTIC_RRF_V1
  rrf_k: 60
  deterministic_tie_breaker:
    - "rrf_score DESC"
    - "version_timestamp DESC"
    - "memory_id ASC"
    - "memory_version_id ASC"
  optional_mode: CALIBRATED_CONVEX_V1
  calibration_requirements:
    normalization: OFFLINE_THEORETICAL_MIN_MAX_TM2C2
    forbidden_normalizations:
      - ONLINE_MIN_MAX
      - ONLINE_ZMUV
    min_calibration_queries: 200
    min_ndcg_at_10_gain_pct: 1.5
    max_ece: 0.05
    rollback_policy: ATOMIC_FALLBACK_TO_DETERMINISTIC_RRF_V1
```

1. **`DETERMINISTIC_RRF_V1`（强制默认模式）**：
   - 对于在通道 $c \in \mathcal{C}$ 中处于 1-based 排名 $r_c(d)$ 的每个存活 `(memory_id, memory_version_id)` 候选 $d$：
     $$\text{rrf\_score}(d) = \sum_{c \in \mathcal{C},\; d \in c} \frac{1}{k + r_c(d)}, \quad k = 60$$
   - 平局 MUST 按精确字典序元组 `["rrf_score DESC", "version_timestamp DESC", "memory_id ASC", "memory_version_id ASC"]` 确定性决胜。

2. **`CALIBRATED_CONVEX_V1`（受治理可选升级）**：
   - 仅当分值采用离线理论最小-最大界（`TM2C2`）归一化且在 `min_calibration_queries >= 200` 的已验证数据集上完成校准时，部署 MAY 启用 `CALIBRATED_CONVEX_V1`。
   - MUST NOT 使用在线查询批次 Min-Max（`ONLINE_MIN_MAX`）或在线 Z-score / 零均值单位方差（`ONLINE_ZMUV`）归一化，因为单查询分值分布非平稳，会破坏跨查询校准与确定性。
   - 晋升至 `CALIBRATED_CONVEX_V1` MUST 同时证明相对 `DETERMINISTIC_RRF_V1` 的 $\Delta \text{NDCG@10} \ge +1.5\%$ 且期望校准误差 $\text{ECE} \le 0.05$。
   - 若运行时遥测或周期性离线重校准检测到 $\text{ECE} > 0.05$、校准产物缺失或指标回退，运行时 MUST 执行原子回滚至 `DETERMINISTIC_RRF_V1`。

---

## 4. `ProvenanceGraphConstraint`（`INT-P1-06`）

溯源引导检索从种子记忆出发扩展支撑证据、派生边与矛盾边。无界或后置鉴权的图游走会引发环路膨胀与存在性预言机泄漏。

```yaml
ProvenanceGraphConstraint:
  interface_id: INT-P1-06
  per_hop_authorization: MANDATORY_FAIL_CLOSED
  unauthorized_node_handling: PRUNE_AND_REDACT
  expose_existence: false
  max_hops_default: 2
  max_hops_hard_cap: 3
  max_fanout_per_hop: 32
  max_visited_nodes: 256
  cycle_detection: VISITED_SET
```

### 4.1 逐跳失效闭环鉴权与存在性隐藏

- 在遍历任何出边 $(u \to v)$ 或检查节点 $v$ 的属性前，遍历引擎 MUST 对边与目标节点 $v$ 同时调用鉴权校验（`per_hop_authorization: "MANDATORY_FAIL_CLOSED"`）。
- 若鉴权返回拒绝、不确定或超时，引擎 MUST 执行 `PRUNE_AND_REDACT` 且保持 `expose_existence: false`：该分支 MUST 立即剪枝，节点 $v$ MUST NOT 继续展开，且响应/诊断信息 MUST NEVER 暴露 $v$ 是否存在、其度数、边类型或脱敏占位存根。

### 4.2 遍历硬上限与环路防死循环

- `max_hops`：默认 `2`；硬上限 `max_hops <= 3`。指定 `max_hops > 3` 的请求 MUST 在校验阶段直接拒绝。
- `max_fanout_per_hop`：每个展开节点的确定性排序邻居硬上限 `<= 32`。
- `max_visited_nodes`：单次查询总访问节点数硬上限 `<= 256`。
- `cycle_detection`：MUST 维护以规范节点 ID 为键的 `VISITED_SET`，保证在含环溯源图上必定终止。

---

## 5. 可证伪验收门禁（`GATE-SR-ANN-01` .. `GATE-SR-ANN-06`）

下表全部门禁在阶段 1 均为 **SPECIFIED / NOT RUN**（本 Draft/Candidate 规范不宣称任何运行时代码实现或测试套件已执行）。

| 门禁编号 | 状态 | 目标契约 | 可证伪验收判据 |
| :--- | :--- | :--- | :--- |
| `GATE-SR-ANN-01` | `SPECIFIED / NOT RUN` | 静态禁止 `GLOBAL_POST_FILTER` | 计划模式与规划器单元/属性测试验证在任意选择性、载荷大小或谓词组合下均无法构造或产出 `GLOBAL_POST_FILTER`；10,000 次模糊计划生成中出现次数为 0。 |
| `GATE-SR-ANN-02` | `SPECIFIED / NOT RUN` | 三态路由与单向升级 | 边界测试确认 `STATE_A`（$\hat{s}_{\text{local}} \ge 0.40, \rho_{\text{tomb}} < 0.15$）、`STATE_B`（ACORN 2-hop，`max_scan_tuples <= 20000`）与 `STATE_C`（载荷 $\le 10,240$ KiB、$\hat{s} \le s_{\min}$ 或未索引安全谓词）的精确路由，以及单向升级与 `SCOPE_SCAN_BUDGET_EXCEEDED` 失效闭环。 |
| `GATE-SR-ANN-03` | `SPECIFIED / NOT RUN` | 四项融合前硬门禁 | 对抗注入跨租户、已墓碑化、有效期失效与未授权跳步候选，融合输出中泄漏为 0（`SCOPE_ACL_VERIFIED`、`TOMBSTONE_EXCLUDED`、`VALIDITY_WINDOW_ACTIVE`、`PROVENANCE_HOP_AUTHORIZED`）。 |
| `GATE-SR-ANN-04` | `SPECIFIED / NOT RUN` | 保冲突去重与确定性 RRF | 跨通道重复 `(memory_id, memory_version_id)` 正确合并，不同版本与冲突主张完整保留并携带 `conflict_cluster_id`；重复执行在 `["rrf_score DESC", "version_timestamp DESC", "memory_id ASC", "memory_version_id ASC"]` 下产出字节一致排序。 |
| `GATE-SR-ANN-05` | `SPECIFIED / NOT RUN` | `CALIBRATED_CONVEX_V1` 护栏与原子回滚 | 在线 Min-Max/ZMUV 配置被拒绝；晋升满足 `min_calibration_queries >= 200`、NDCG@10 $\ge +1.5\%$ 且 $\text{ECE} \le 0.05$；注入 $\text{ECE} > 0.05$ 在单个评估周期内原子回滚至 `DETERMINISTIC_RRF_V1`。 |
| `GATE-SR-ANN-06` | `SPECIFIED / NOT RUN` | `ProvenanceGraphConstraint`（`INT-P1-06`） | 含环与高扇出对抗图严格遵守 `max_hops <= 3`、`max_fanout_per_hop <= 32`、`max_visited_nodes <= 256` 与 `VISITED_SET`；未授权跳步触发 `PRUNE_AND_REDACT` 且 `expose_existence: false`，零差分响应泄漏。 |

---

## 6. 一手工程与研究参考文献

1. Patel 等，*ACORN: Performant and Predicate-Agnostic Search Over Vector Embeddings and Structured Data*（SIGMOD 2024）：https://arxiv.org/abs/2403.04871
2. Gollapudi 等，*Filtered-DiskANN: Graph Algorithms for Approximate Nearest Neighbor Search with Filters*（WWW 2023）：https://harsha-simhadri.org/pubs/Filtered-DiskANN23.pdf
3. Qdrant，*Filtering in Vector Search Design*：https://qdrant.tech/documentation/search-design/vector-search-filtering/
4. PostgreSQL / pgvector 0.8.0 发布说明（迭代索引扫描）：https://www.postgresql.org/about/news/pgvector-080-released-2952/
5. pgvector 代码库与迭代扫描文档：https://github.com/pgvector/pgvector
6. Milvus，*Filtered Search Architecture*：https://milvus.io/docs/filtered-search.md
7. Cormack、Clarke 与 Buettcher，*Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods*（SIGIR 2009）：https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf
8. Bruch 等，*An Analysis of Fusion Functions for Hybrid Retrieval*（ACM TOIS / arXiv:2210.11934）：https://arxiv.org/abs/2210.11934
9. Montague 与 Aslam，*Relevance Score Normalization for Metasearch*（CIKM 2001）：https://www.ccs.neu.edu/home/jaa/papers/MontagueAs01b.pdf
