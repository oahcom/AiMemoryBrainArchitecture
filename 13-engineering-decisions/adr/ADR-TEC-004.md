---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
---

# ADR-TEC-004：向量索引、混合检索与时序图谱架构

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#3374`（SR16-02）、`#3337`（SR15-03）、`#3142`、`#1865`；登记表 §6 ; **English Counterpart**：[ADR-TEC-004: Vector Index, Hybrid Retrieval, and Temporal Graph Architecture](ADR-TEC-004.en.md)

## Context

架构需要兼顾端侧轻量化混合检索与云端大规模双时态图谱联想，同时避免依赖已归档不可维护的图引擎（如 KuzuDB）、防止递归图遍历查询爆炸、防止跨引擎切流期间召回断崖或水位越权，以及防止多跳随机游走（PPR）经由已遗忘节点产生间接推理泄漏。

## Decision

**严禁依赖已归档只读的 KuzuDB**（2025-10-10 归档只读，零维护保障）。词法检索遵循 `ADR-TEC-003`；向量检索采用三档分级路由与四阶段切流状态机；图谱检索采用 Phase 1 SQLite 有界双时态递归 CTE 与 Phase 2 Graphiti + HippoRAG 2 PPR（$d=0.5$）加权 RRF（$k=60$）融合，并强制双层非旁路 `ForgetFence` / `PermissionEpoch` 门禁。
### 1. 三档向量路由边界与 `usearch` 历史选型对齐（`VRT-G02`）
| 档位 | 目标引擎 | 路由容量与维度边界 | 索引策略与适用定位 |
|---|---|---|---|
| **Tier 1（端侧轻量）** | `sqlite-vec` | `<= 100,000` 向量；若向量维度 `>= 1536d`，上限收紧至 `<= 50,000` 向量 | 与 SQLite 生态紧密共置，Phase 1 默认本地向量引擎（取代登记表 L223 中历史候选 `usearch` 的默认位置，`usearch` 仅保留非默认历史参考；台账更新后置于 `#3379`） |
| **Tier 2（端侧中大型 / 过滤首选）** | `LanceDB` | `> 100,000` 向量（或 `>= 1536d` 且 `> 50,000`） | 默认采用 `IVF_RQ` / `IVF_PQ` 索引，为高过滤比（预过滤 `Scope`/`ForgetFence`）场景下的本地/嵌入式默认首选 |
| **Tier 3（Phase 2 云端/多租户）** | `pgvectorscale` / `Qdrant` 1.20+ | 分布式/多租户大规模部署 | `pgvectorscale`（StreamingDiskANN）用于 PG 统一栈；`Qdrant` 1.20+ 用于原生混合检索（BM25 + 向量 + 加权 RRF） |
### 2. 四阶段向量引擎切流状态机与 `VectorWatermark` 隶属关系（`VRT-G02`）
任何向量引擎跨档切换（如 `sqlite-vec → LanceDB` 或 `LanceDB → pgvectorscale/Qdrant`）MUST 按以下四阶段状态机单向推进（若涉及跨 Embedding 模型/维度迁移，同步遵守 `05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md` 的 `EmbeddingSpaceDescriptor` 与五态空间迁移契约）： 1. **`DUAL_WRITE_BACKFILL`**：旧引擎继续承载在线流量；新引擎开启双写并按权威 `IndexWatermark` 游标回填存量向量与墓碑状态。 ; 2. **`SHADOW_VERIFY`**：在线读请求影子旁路至新引擎，须连续 `24h` 满足 `delta_recall <= 0.02`、延迟在 SLO 预算内且 `ForgetFence` / `PermissionEpoch` 泄漏率 `= 0%`，方可进入下一阶段。 ; 3. **`CANARY_CUTOVER`**：按租户/流量比例灰度切流至新引擎，保留 **`48h` 热回滚窗**（期间旧引擎维持双写同步，任何违背 `delta_recall` 或权限/遗忘门禁的异常 MUST 在热窗内一键回滚）。 ; 4. **`DECOMMISSION_OLD`**：热回滚窗无异常结束后，停止旧引擎双写并安全回收旧分片与物理存储。 **`VectorWatermark <= IndexWatermark` 严格隶属法则**： ; 外置向量投影 MUST 遵循 Owner F 的单向 `IndexWatermark` 依赖（`01-system-architecture/system-boundaries.md` §16.5；SQLite/外置向量适配器中映射为 `VectorWatermark`）；任何时刻均须满足 `VectorWatermark <= IndexWatermark`。 ; `VectorWatermark` 仅是由 Owner F 已发布的 `IndexWatermark` 事件派生的、可重建且非权威的适配器投影（遵循 `I-01`）。向量适配器 MUST NOT 自行签发、递增、重新编号或替代 D/E/F 的任何权威水位值。 ; 上游生产者 MUST NOT 读取 `VectorWatermark`，也不得将其作为发布前置条件；发布前置条件仅由 D/E/F 权威契约规定。水位仅表示索引新鲜度，绝不构成 Forget 证明。
### 3. SQLite 递归 CTE 双时态图谱硬边界（`VRT-G03`）
Phase 1 本地双时态图谱基于 SQLite 邻接表与 `WITH RECURSIVE` CTE 实现，MUST 同时强制以下 **5 项防爆炸硬上限** 与双时态谓词： 1. **`max_depth <= 5`**（默认值 `3`）：递归跳数硬封顶，禁止无界传递闭包。 ; 2. **显式路径 `cycle_guard`**：递归状态携带已访问路径集合（如 `path_ids`），在扩展下一跳前显式校验 `instr(path_ids, next_id) = 0`，100% 阻断环路死循环。 ; 3. **`max_fanout_per_hop <= 50`**：单跳邻居按确定性优先级（时间新鲜度 / 边权重）截断，防止超级节点扇出爆炸。 ; 4. **`max_visited_nodes <= 2000`**：单次查询累计访问节点硬上限，超出立即中止扩展并返回显式 `partial`/`degraded` 完备性标记。 ; 5. **`query_timeout_ms <= 150ms`**：单次图遍历执行超时硬上限，超时 fail-closed 截断并上报降级遥测，不得阻塞主库 WAL checkpoint 或长读快照。 ; **双时态谓词强制要求**：每条图边与节点扩展均 MUST 同时校验有效时间（`valid_from <= as_of_valid < valid_to`）与事务时间（`tx_from <= as_of_tx < tx_to`），不得混用时间轴。
### 4. Graphiti + HippoRAG 2 PPR 与双层非旁路 `ForgetFence` / `PermissionEpoch` 门禁（`VRT-G03`）
Phase 2+ 融合 Graphiti 双时态知识图谱与 HippoRAG 2 段落-事实个性化 PageRank（PPR，阻尼系数 $d = 0.5$），并通过加权 RRF（$k = 60$；若存在通过校验的 `calibration_manifest` 可按 SR15-03 契约切换为校准凸组合 CC）聚合词法、向量与图谱通道得分。融合管线 MUST 强制双层非旁路安全门禁： 1. **前置门禁（Pre-filter + PPR 转移权重清零，防推理泄漏）**： ; 词法与向量通道在召回前 MUST 强制施加 `ForgetFence` 与 `PermissionEpoch` 预过滤； ; 在执行 HippoRAG 2 PPR（$d = 0.5$）随机游走之前，MUST 将所有受 `ForgetFence` 抑制或当前 `PermissionEpoch` 无权访问的节点及其关联边的转移权重**强制清零（`transition_weight = 0.0`）**，并对其出度重新归一化（零出度节点按悬空节点阻尼回流至授权种子集），彻底阻断已遗忘信息通过多跳图拓扑间接抬高邻接节点排名的推理泄漏。 ; 2. **融合后权威门禁复核（Post-fusion Authoritative Re-check）**： ; 加权 RRF（$k = 60$）或 CC 融合产出的 Top-K 候选在交付 `ContextAssembler` 前，MUST 使用最新权威 `ForgetFence` 与 `PermissionEpoch` 执行二次全量复核；任何在检索窗口内新近被遗忘或撤销授权的条目 MUST 被立即剔除（遵循 `I-07` 与 `01-system-architecture/forget-fence-and-completion-contract.md` §§10.1–10.3）。

## Considered Options

- **否决**：KuzuDB（2025-10-10 归档只读，零维护保障）。 ; **否决**：独立 Neo4j 作为 Phase 1 默认（重 JVM 运维与双库一致性负担）。 ; **否决**：仅在融合后做后过滤而不对 PPR 转移权重清零（已遗忘节点仍可通过多跳 PageRank 质量传递造成侧信道推理泄漏）。

## Consequences

- 向量索引软删墓碑回收（L0–L3 SLA）与跨模型双空间迁移由 `05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md`（SR15-03 `#3337`）统一约束，与权威遗忘墓碑（`#3329`/`#3333`）严格解耦。 ; `system-boundaries.md` §16.5 与 `decision-register.md` §6（L223）的联动更新按零碰撞队列后置执行。 ; 全文严格遵守既有 24 条不变量（`I-01`–`I-24`），不新增任何新不变量。

## Assumptions

- Phase 1 双时态图遍历在 5 项硬上限内可满足端侧延迟预算；跨引擎融合分数永远不得绕过硬权限与 `ForgetFence` 双层门禁。 ; 所有路由阈值、四阶段切流状态机与 PPR 权重清零条款均受可证伪门禁 `VRT-G02`、`VRT-G03`、`VRT-G04` 约束。
## References
- [sqlite-vec Stable Release](https://alexgarcia.xyz/blog/2024/sqlite-vec-stable-release/index.html) ; [LanceDB Enterprise v1.14 Vector Index](https://docs.lancedb.com/enterprise/v1-14-0/indexing/vector-index) ; [pgvectorscale (StreamingDiskANN)](https://github.com/timescale/pgvectorscale) ; [Qdrant Hybrid Search](https://qdrant.tech/documentation/search-tuning/hybrid-search/) ; [SQLite WITH / Recursive CTE](https://www.sqlite.org/lang_with.html) ; [Zep / Graphiti (arXiv:2501.13956)](https://arxiv.org/html/2501.13956v1) ; [HippoRAG 2 (arXiv:2502.14802)](https://arxiv.org/html/2502.14802v2) ; [Reciprocal Rank Fusion (Cormack et al., SIGIR 2009)](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf) ; `05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md`（SR15-03 `#3337`）
