---
document_metadata:
  steward: Architecture Governance
  domain: memory-runtime
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: Architecture Governance
      decision_date: '2026-12-10'
      approved_version:
        scheme: content-hash
        value: pending-ratification
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3337
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: 已核验与 05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md@19828851cafd3fd8780e21afa8b81500a0040ce2 的 1:1 对等。
    usage_status: Active
    modification_status: Pending-Reapproval
    supersession:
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
    source: 05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md
    en: docs/en/05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md
    zh-CN: null
---
# 混合索引同步、ANN 墓碑回收与跨模型向量迁移契约
- 源规范：[规范性原文](../../../05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md)
- 源版本: 7d52a79c6c3aa8ad3554f7a2431a2b74377ef2e8
- 英文镜像：[Hybrid Index Synchronization, ANN Tombstone Reclamation, and Cross-Model Vector Migration Contract](../../en/05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md) ; **状态：** `PROPOSED / DRAFT`（纯架构配套规范；待 Owner F + Owner D + Owner A 独立评审与冻结签批） ; **追踪议题：** `#3337`（SR15-03）；与 `#3374`（SR16-02）及父级总纲 `#1867` / `#1865` 协同 ; **范围与零碰撞边界：** 位于 `05-memory-runtime/` 的配套规范契约，作为 `05-memory-runtime/retrieval-engine.md` 与 `10-storage-consistency/storage-physical-consistency-contract.md`（§6.3–§6.5）的补充规范（不修改被在途 PR 锁定的既有文件）。严格遵守既有不变量 `I-01`（衍生索引可重建）与 `I-07`（遗忘后不可召回），不新增任何新不变量。
## 1. 权威边界、不变量与两类墓碑解耦
1. **衍生投影铁律（`I-01`、`I-07`）：** 词法索引（FTS5/Tantivy）与向量索引（`sqlite-vec`/LanceDB/pgvectorscale/Qdrant）均为受 Owner F `IndexWatermark` 约束的可重建衍生投影（`VectorWatermark <= IndexWatermark`，见 `ADR-TEC-004`），MUST NOT 覆盖 Owner D 规范真相或复活已遗忘状态。 ; 2. **ANN 软删墓碑与权威遗忘墓碑严格解耦：** ; **权威遗忘墓碑**（由 Owner D/I 在 `#3329` 与 `#3333` 下管辖）确立永久逻辑抑制、防复活围栏与物理擦除义务。 ; **ANN 软删墓碑**（由本契约 L0–L3 SLA 管辖）仅服务于衍生索引图结构/段内软删标记，用于防止 HNSW/DiskANN 图连通性退化。ANN 软删墓碑 MUST NOT 替代、延迟或放宽权威 `ForgetFence` 强制执行或 `I-07` 抑制。
## 2. `EmbeddingSpaceDescriptor` 与五态零停机跨模型向量迁移
### 2.1 不可变 `EmbeddingSpaceDescriptor`
每个向量集合、分片及查询向量 MUST 携带不可变 5 元组 `EmbeddingSpaceDescriptor`：
```text
EmbeddingSpaceDescriptor := (
  space_id,               // 每个向量空间全局唯一且不可变的标识符
  model_id,               // 规范 Embedding 模型标识（如 Qwen3-Embedding-4B）
  model_revision,         // 精确锁定的权重摘要 / 修订版本标签
  dim,                    // 正整数向量维度
  normalization_and_quant // {l2_normalized: bool, mrl_truncated_from?: uint32, quant: FP32|FP16|SQ8|BQ|PQ}
)
```
**规范性规则：** 1. **跨空间混算绝对禁止：** 任何携带不同 `space_id` 的向量之间执行相似度、内积或距离计算 MUST 立即 fail-closed，返回确定性错误 `EMBEDDING_SPACE_MISMATCH`。严禁静默回退或隐式补零/截断。 ; 2. **MRL 前缀截断强制 L2 重归一化：** 依据 Matryoshka Representation Learning（Kusupati et al., arXiv:2205.13147），凡将向量前缀截断至更低目标维度 `dim`，生产者 MUST 在入库或余弦相似度计算前执行 **L2 重归一化（re-normalization）** 并在 `normalization_and_quant` 记录 `mrl_truncated_from`；未重归一化的 MRL 前缀向量 MUST fail-closed 拒绝。
### 2.2 五态零停机迁移状态机
升级 Embedding 模型、权重版本、维度或量化配置 MUST 按以下严格单调的五态双空间生命周期推进（可与 `ADR-TEC-004` 四阶段引擎切流正交组合）：
| 状态 | 写入路径 | 读取 / 服务路径 | 退出 / 晋升条件 |
|---|---|---|---|
| `SHADOW_BACKFILL` | 新变更双写旧空间 `space_A` 与新空间 `space_B`；后台回填按权威游标水位线扫描规范库 | 100% 由 `space_A` 服务 | 回填游标追平权威 `IndexWatermark`，存量存活项漏缺 `= 0` 且 `ForgetFence` 违例 `= 0` |
| `DUAL_SERVING_CANARY` | 双写 `space_A` + `space_B` | 影子/灰度流量并行评估 `space_B` 与 `space_A`（严格按 `space_id` 隔离，禁止跨空间内积） | 灰度窗确认 Recall@10 回归 `<= 2%`、p99 延迟在 SLO 内且跨空间错误 `= 0` |
| `ACTIVE_PRIMARY` | 在热回滚窗（`>= 48h` 或策略下限）内保留双写 | 100% 在线读切由 `space_B` 服务 | 热回滚窗无异常结束，零安全/遗忘或召回回归 |
| `DRAINING` | 停止向 `space_A` 写入；`space_B` 成为唯一活跃写空间 | 100% 由 `space_B` 服务；排空 `space_A` 在途读请求 | `space_A` 活跃读者归零且无待决回滚引用 |
| `RETIRED` | `space_A` 关闭并只读墓碑化 | 针对 `space_A` 的查询 fail-closed（`EMBEDDING_SPACE_RETIRED`） | 异步回收 `space_A` 物理分片存储 |
## 3. ANN 软删墓碑 L0–L3 分档回收 SLA
HNSW 与图结构 ANN 索引在高删改比下会因墓碑累积引发图连通性退化与静默召回塌陷（MN-RU, arXiv:2407.07871；FreshDiskANN, arXiv:2105.09613；Filtered-DiskANN, WWW '23）。每个 ANN 分片 MUST 持续追踪 `tombstone_ratio = deleted_nodes / total_nodes` 并强制执行四档回收 SLA：
| 档位 | `tombstone_ratio` 阈值 | 强制运维动作 | 服务与安全保证 |
|---|---|---|---|
| **L0** | `< 0.10` | 常规查询过滤（预过滤 / 墓碑位图剔除） | 正常 ANN 召回与延迟 |
| **L1** | `>= 0.10` 且 `< 0.20` | 触发后台增量流式合并 / 段压缩（FreshDiskANN / Qdrant optimizer 范式） | 在线服务不中断；合并限流以保护 p99 SLO |
| **L2** | `>= 0.20` 且 `< 0.35` | 触发受影响分片**影子全量重建**并在追平水位后原子指针切换 | 切换前旧分片持续服务；影子构建严格施加 `ForgetFence` |
| **L3** | `>= 0.35` | **Fail-closed 降级**：绕过退化 ANN 图索引，将查询切回词法通道和/或有界精确扫描，同时触发高优先级告警 | 彻底防止静默召回塌陷；在影子重建完成前显式返回 `degraded` 完备性状态 |
以下时间界限为规范性要求，MUST 在相同参考负载下测量： - **基准测试配置：** 单个 ANN 分片包含恰好 `100,000` 个存活向量槽位，向量维度为 `768`，存储量化档为 `FP16`。基准主机 MUST 至少提供 `8` 个专用 vCPU 核心、`3.0 GHz` 主频、`32 GiB` 内存及不低于 `1 GB/s` 的 NVMe 顺序读取吞吐量。负载 MUST 持续提供每秒 `500` 次 ANN 查询，由 `64` 个并发查询工作线程执行，干净基线查询 p99 延迟 `<= 100 ms`。并发变更 MUST NOT 超过每秒 `100` 次向量更新。墓碑比例 MUST 每隔 `1 秒`采样一次。后台回收 MAY 限流，但后台回收的 CPU 占用 MUST 不超过主机总 CPU 容量的 `30%`，且 MUST 保持查询 p99 延迟 `100 ms` 的 SLO。计时从首次采样观测到相应阈值越界时开始，仅在指定操作可观测地完成后结束。 ; **最大触发 / 启动延迟：** 每次进入 L1、L2 或 L3 时，对应的合并、影子重建或 fail-closed 降级回退 MUST 在首次采样观测到阈值越界后的 `5 秒` 内启动。 ; **L1 增量压缩完成上限：** 增量流式合并 / 段压缩 MUST 在首次采样观测到 `tombstone_ratio >= 0.10` 后的 `15 分钟` 内完成。完成条件为压缩后的段已发布，且服务指针已指向该完成段。 ; **L2 影子全量重建及原子切换完成上限：** 影子全量重建 MUST 在首次采样观测到 `tombstone_ratio >= 0.20` 后的 `60 分钟` 内完成并完成指针原子切换。完成条件为追平权威 `IndexWatermark`、成功通过 `ForgetFence` 校验，且确认服务指针已指向重建后的分片。 ; **L3 最大降级服务时长及运维告警 SLA：** 从首次采样观测到 `tombstone_ratio >= 0.35` 起，`degraded` 降级回退状态持续时间 MUST NOT 超过 `15 分钟`。高优先级运维告警 MUST 在告警发出后的 `2 分钟` 内由值班运维人员确认；若未确认，MUST 在告警发出后的 `5 分钟` 内升级至指定运维负责人。若重建分片未能在 `15 分钟` 截止时间前通过权威水位和 `ForgetFence` 校验，值班运维人员 MUST 接管，禁用 ANN 查询路径，并对受影响的 ANN 依赖请求返回明确的 `unavailable` 完备性状态。禁止自动恢复及自动重新启用 ANN 路径；恢复服务必须经过运维人员批准的重建及成功校验。 ; 从 `L3` 恢复至 `L0` 必须完成经权威 `IndexWatermark` 与 `ForgetFence` 校验的影子全量重建。
## 4. 混合检索双模式融合契约
融合词法、向量与图谱通道的混合检索 MUST 运行于以下两种显式声明模式之一（Cormack et al., SIGIR '09；Bruch et al., arXiv:2210.11934）： 1. **默认无校准基线 — 倒数排名融合（RRF，$k = 60$）：** ; 当不存在通过校验的域内校准清单时默认启用；基于排名的融合不依赖跨通道分数尺度假设，是强制安全回退基线。 ; 2. **可校准凸组合（CC — Min-Max / Z-Score 归一化）：** ; **仅当**存在经版本/摘要固定且校验通过的 `calibration_manifest`（记录域内样本量、各通道归一化参数、凸权重 $\sum w_i = 1$ 与过期时间戳）时允许启用。 ; **自动回退 RRF（$k = 60$）：** 若 `calibration_manifest` 缺失、过期、完整性校验失败、校准样本不足或检测到分数分布漂移超限，运行时 MUST 自动回退至 RRF（$k = 60$）并输出结构化回退遥测事件。 ; 3. **非旁路安全门禁：** RRF 与 CC 得分均不得绕过前置 `ForgetFence`/`PermissionEpoch` 预过滤或融合后权威复核（`ADR-TEC-004` §4）。
## 5. SQLite FTS5 外部内容表同步与自检门禁
Phase 1 SQLite FTS5 外部内容表（`content='<authoritative_table>'`、`content_rowid='<pk>'`）MUST 强制执行： 1. **同事务（Single-UoW）触发器同步：** 对权威表的一切变更 MUST 在**同一 SQLite 事务（Single-UoW）** 内通过 `AFTER INSERT`、`AFTER UPDATE` 与 `AFTER DELETE` 触发器（更新/删除前按 FTS5 `'delete'` 协议清除旧倒排）同步至 FTS5 外部内容表，严禁对共置 Phase 1 表采用异步/事务外同步。 ; 2. **强制 `integrity-check(rank=1)` 巡检门禁：** 数据库启动及定期后台巡检 MUST 执行：
```sql
   INSERT INTO <fts_table>(<fts_table>, rank) VALUES('integrity-check', 1);
```
3. **Fail-Closed `DIRTY` 隔离与闭环重建：** 一旦返回 `SQLITE_CORRUPT_VTAB` 或任何非 OK 结果，MUST 立即： ; 对受影响 FTS5 表的词法查询 fail-closed（严禁返回静默失步倒排结果）； ; 将索引状态标记为 `DIRTY`； ; 基于权威表触发确定性全量重建（`INSERT INTO <fts_table>(<fts_table>) VALUES('rebuild')` 或影子重建），并在再次通过 `integrity-check(rank=1)` 后恢复服务。
## 6. 可证伪压测与混沌 CI 验收门禁
| 门禁 ID | 场景 / 故障注入 | 可证伪通过判据 |
|---|---|---|
| **`Gate-SR15-03-A`** | **ANN 墓碑阶梯压测：** 在 §3 基准主机与负载下，对一个 `100,000` 向量分片（`768` 维、`FP16`）依次注入 `10%`、`20%`、`35%` 软删墓碑（`8` 个专用 vCPU 核心、`3.0 GHz` 主频、`32 GiB` 内存、NVMe `>= 1 GB/s`、`500` QPS、`64` 个并发查询工作线程、干净基线 p99 `<= 100 ms`、每秒 `<= 100` 次向量更新）；每隔 `1` 秒采样墓碑比例 | 断言 L1/L2/L3 确定性转换及 §3 全部时间界限：每次阈值越界后 `5 秒` 内启动对应动作；L1 压缩在 `15 分钟` 内发布服务指针；L2 影子重建在 `60 分钟` 内追平权威 `IndexWatermark`、通过 `ForgetFence` 校验并完成服务指针原子切换；L3 返回 `degraded` 的时长不超过 `15 分钟`，告警在 `2 分钟` 内确认，未确认时在 `5 分钟` 内升级至运维负责人，未恢复分片由运维人员接管、禁用 ANN 并返回 `unavailable`，且绝不自动重新启用；ANN 服务启用期间断言 Recall@10 相对干净基线的波动 `<= 2%`；任何截止时间超限、告警/升级缺失、无效恢复或完备性状态不匹配均判定门禁失败 |
| **`Gate-SR15-03-B`** | **双空间迁移与防混算门禁：** 在 `SHADOW_BACKFILL` 与 `DUAL_SERVING_CANARY` 阶段注入跨 `space_id` 查询及未归一化 MRL 向量 | 断言 `100%` fail-closed 拒绝（`EMBEDDING_SPACE_MISMATCH`）跨空间内积与未归一化 MRL 前缀；切流前后 `0` 漏召回且无 p99 延迟毛刺 |
| **`Gate-SR15-03-C`** | **FTS5 失步注入门禁：** 人为绕过触发器篡改 FTS5 倒排表 | 断言 `integrity-check(rank=1)` 100% 检出注入失步，标记 `DIRTY` fail-closed 并完成全量重建，恢复后与权威表词法召回 100% 一致 |
## 7. 外部一手权威参考与后置交叉引用对齐
- [MN-RU: Efficient Deletion in HNSW Graphs (arXiv:2407.07871)](https://arxiv.org/html/2407.07871v1) ; [Singh et al., FreshDiskANN (arXiv:2105.09613)](https://arxiv.org/html/2105.09613v1) ; [Gollapudi et al., Filtered-DiskANN (WWW '23)](https://harsha-simhadri.org/pubs/Filtered-DiskANN23.pdf) ; [Qdrant Optimizer Documentation](https://qdrant.tech/documentation/ops-optimization/optimizer/) 与 [Qdrant Embedding Model Migration](https://qdrant.tech/documentation/tutorials-operations/embedding-model-migration/) ; [Weaviate Vector Index Config](https://docs.weaviate.io/weaviate/config-refs/indexing/vector-index) ; [Kusupati et al., Matryoshka Representation Learning (arXiv:2205.13147)](https://arxiv.org/abs/2205.13147) ; [Cormack et al., Reciprocal Rank Fusion (SIGIR '09)](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf) ; [Bruch et al., An Analysis of Fusion Functions for Hybrid Retrieval (arXiv:2210.11934)](https://arxiv.org/abs/2210.11934) ; [SQLite FTS5 Extension Documentation](https://sqlite.org/fts5.html) ; **后置交叉引用对齐（零碰撞策略）：** 对 `05-memory-runtime/retrieval-engine.md`（PR `#3357` 锁定）、`10-storage-consistency/storage-physical-consistency-contract.md` §6.3–§6.5（PR `#3291`/`#3361` 锁定）及 `13-engineering-decisions/decision-register.md` L222–223（PR `#3379` 锁定）的直接链接写入后置于对应在途 PR 合并后执行。
