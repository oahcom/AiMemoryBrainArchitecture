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

- 版本：1.0.0-draft | 状态：**Draft / Candidate**（Owner F、D、I 验收前非最终 SSOT）| Issue：`#3412`（`SR17-03`）
- 源规范：[规范性原文](../../../05-memory-runtime/scoped-ann-prefilter-and-conflict-preserving-fusion-contract.md)
- 源版本：3cccf27eacb345d356aa58ac3ab2f020c5e51b5b
- 阶段 1 边界：仅新增本独立契约及 EN/ZH-CN 镜像；阶段 2 交叉引用更新（`05-memory-runtime/retrieval-engine.md` L95–115, L166）延后。与 `SR15-03`（`#3337`，只读 `tombstone_ratio`）、`SR16-02`（`#3374`）及 `SR16-06`（`#3378`）正交。零修改 `crates/**` 或 `INDEX.md`。

## 1. 目标、不变量与所有权边界
主责任方：**Owner F**（Memory Runtime）；协同方：**Owner D**（Memory Brain）与 **Owner I**（Security Governance）。
- **`I-05`**：每次 ANN 检索、精确扫描、融合候选与溯源跳步 MUST 在准入前强制执行 `tenant_id` 与 `ScopeFilterBitmap` 隔离；未授权存在性 MUST NEVER 泄漏。
- **`I-12`**：多通道融合 MUST 保留冲突主张与竞争版本；去重 MUST 严格以 `(memory_id, memory_version_id)` 为键，且 MUST NOT 合并不同版本或竞争主张。
- **`I-13` / `I-14`**：过期/撤销版本 MUST 被 `VALIDITY_WINDOW_ACTIVE` 排除；墓碑/遗忘记录 MUST 被 `TOMBSTONE_EXCLUDED` 排除并计入 $\rho_{\text{tomb}}$。
- **`I-20` / `I-22` / `I-23` / `I-24`**：融合排序 MUST 确定性可复现；未索引安全谓词、预算耗尽、校准回退与未授权跳步 MUST 失效闭环；图遍历 MUST 遵守硬上限与环检测。

## 2. 三态 `ScopedAnnExecutionPlan`（静态禁止 `GLOBAL_POST_FILTER`）
查询规划器 MUST 静态禁止 `GLOBAL_POST_FILTER`，并基于 `ScopeFilterBitmap`、$\hat{s}_{\text{local}} \in [0,1]$、$\rho_{\text{tomb}} \in [0,1)$（只读自 `SR15-03`）、`scoped_payload_kib`、`has_unindexed_security_predicate` 与 `gamma > 1.0`（$s_{\min} = \frac{1}{\gamma}(1 - \rho_{\text{tomb}})$）解析为三态之一：

| 状态 | 进入条件 | 执行与升级 |
|---|---|---|
| `STATE_C_SCOPED_EXACT_SCAN` | `scoped_payload_kib <= 10240`（10 MiB）、$\hat{s}_{\text{local}} \le s_{\min}$ 或 `has_unindexed_security_predicate == true`。 | 任一成立时规划器 MUST 选 `STATE_C`。SIMD 精确扫描 MUST 仅覆盖 `ScopeFilterBitmap` 准入记录；超预算 MUST 闭环返回 `SCOPE_SCAN_BUDGET_EXCEEDED` 且 MUST NOT 回退 `GLOBAL_POST_FILTER` 或振荡回 `STATE_B`/`STATE_A`。 |
| `STATE_A_PHYSICAL_SHARD_ANN` | 非 `STATE_C`、$\hat{s}_{\text{local}} \ge 0.40 \land \rho_{\text{tomb}} < 0.15$ 且命中隔离物理分片。 | 全部满足时规划器 MUST 选 `STATE_A`。遍历 MUST 限定在物理分片内并在写入 top-$k$ 堆前内联校验 `ScopeFilterBitmap`；仅单向升级至 `STATE_B`/`STATE_C`。 |
| `STATE_B_FILTERED_GRAPH_ITER` | 中等选择性（$s_{\min} < \hat{s}_{\text{local}} < 0.40$）或 $\rho_{\text{tomb}} \ge 0.15$ 且未触发 `STATE_C`。 | 规划器 MUST 选 `STATE_B`。MUST 采用 ACORN 2-hop 谓词子图扩展且 `max_scan_tuples <= 20000`；耗尽或子图断连时 MUST 单向升级至 `STATE_C` 或闭环返回 `SCOPE_SCAN_BUDGET_EXCEEDED`。 |

## 3. `MultiChannelFusionContract`（保冲突确定性多通道融合）
所有通道 MUST 经过 `MultiChannelFusionContract`。每个候选在计分前 MUST 通过四项融合前硬门禁（任一失败 MUST 立即丢弃）：(1) `SCOPE_ACL_VERIFIED`、(2) `TOMBSTONE_EXCLUDED`、(3) `VALIDITY_WINDOW_ACTIVE`、(4) `PROVENANCE_HOP_AUTHORIZED`。
- **保冲突去重（`I-12`）**：去重 MUST 严格以 `(memory_id, memory_version_id)` 为键；保留的冲突主张 MUST 共享 `conflict_cluster_id`。
- **`DETERMINISTIC_RRF_V1`（默认）**：$\text{rrf\_score}(d) = \sum_{c} \frac{1}{60 + r_c(d)}$；平局 MUST 按 `["rrf_score DESC", "version_timestamp DESC", "memory_id ASC", "memory_version_id ASC"]` 决胜。
- **`CALIBRATED_CONVEX_V1`（可选）**：仅当采用离线 `TM2C2` 最小-最大界（`min_calibration_queries >= 200`）、$\Delta \text{NDCG@10} \ge +1.5\%$ 且 $\text{ECE} \le 0.05$ 时 MAY 启用。MUST NOT 使用 `ONLINE_MIN_MAX` 与 `ONLINE_ZMUV`。若 $\text{ECE} > 0.05$、产物缺失或指标回退，运行时 MUST 原子回滚至 `DETERMINISTIC_RRF_V1`。

## 4. `ProvenanceGraphConstraint`（`INT-P1-06`）
遍历 $(u \to v)$ 或检查 $v$ 前，引擎 MUST 调用逐跳鉴权（`MANDATORY_FAIL_CLOSED`）。遇拒绝、不确定或超时，引擎 MUST 执行 `PRUNE_AND_REDACT` 且 `expose_existence: false`：分支 MUST 立即剪枝，$v$ MUST NOT 继续展开，诊断信息 MUST NEVER 暴露 $v$ 的存在性、度数、边类型或占位存根。
- **硬上限**：`max_hops` 默认 `2`、硬上限 `<= 3`（`> 3` MUST 拒绝）；`max_fanout_per_hop <= 32`；`max_visited_nodes <= 256`；`cycle_detection` MUST 维护以规范节点 ID 为键的 `VISITED_SET`。

## 5. 可证伪验收门禁（`GATE-SR-ANN-01` .. `06`，`SPECIFIED / NOT RUN`）
| 门禁 | 目标契约 | 可证伪验收判据 |
|---|---|---|
| `GATE-SR-ANN-01` | 静态禁止 `GLOBAL_POST_FILTER` | 任意选择性、载荷与谓词下 10,000 次模糊计划生成出现次数为 0。 |
| `GATE-SR-ANN-02` | 三态路由与单向升级 | `STATE_A`/`STATE_B`（`max_scan_tuples <= 20000`）/`STATE_C` 精确路由、单向升级及 `SCOPE_SCAN_BUDGET_EXCEEDED` 闭环。 |
| `GATE-SR-ANN-03` | 四项融合前硬门禁 | 注入跨租户、墓碑、过期与未授权跳步候选，融合输出泄漏为 0。 |
| `GATE-SR-ANN-04` | 保冲突去重与确定性 RRF | `(memory_id, memory_version_id)` 去重并保留 `conflict_cluster_id`；平局决胜字节一致。 |
| `GATE-SR-ANN-05` | `CALIBRATED_CONVEX_V1` 与回滚 | 拒绝 `ONLINE_MIN_MAX`/`ONLINE_ZMUV`；需 `>= 200` 查询、`+1.5%` NDCG@10、`ECE <= 0.05`；`ECE > 0.05` 原子回滚。 |
| `GATE-SR-ANN-06` | `ProvenanceGraphConstraint`（`INT-P1-06`） | 遵守 `max_hops <= 3`、`fanout <= 32`、`visited <= 256` 与 `VISITED_SET`；未授权跳步触发 `PRUNE_AND_REDACT` 且零差分泄漏。 |

## 6. 一手工程与研究参考文献
- Patel 等，[*ACORN*](https://arxiv.org/abs/2403.04871)（SIGMOD 2024）| Gollapudi 等，[*Filtered-DiskANN*](https://harsha-simhadri.org/pubs/Filtered-DiskANN23.pdf)（WWW 2023）| [Qdrant Filtering](https://qdrant.tech/documentation/search-design/vector-search-filtering/)
- [pgvector 0.8.0](https://www.postgresql.org/about/news/pgvector-080-released-2952/) & [repo](https://github.com/pgvector/pgvector) | [Milvus Filtered Search](https://milvus.io/docs/filtered-search.md) | Cormack 等，[*RRF*](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf)（SIGIR 2009）| Bruch 等，[*Hybrid Retrieval Fusion*](https://arxiv.org/abs/2210.11934) | Montague & Aslam，[*Score Normalization*](https://www.ccs.neu.edu/home/jaa/papers/MontagueAs01b.pdf)
