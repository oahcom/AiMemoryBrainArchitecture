---
document_metadata:
  domain: memory-runtime
  role: normative-standard
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Under-Review
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Pending-Reapproval
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/embedding-space-migration-tombstone-compaction-and-roadmap-parity-contract.md"
    en: "docs/en/05-memory-runtime/embedding-space-migration-tombstone-compaction-and-roadmap-parity-contract.md"
    zh-CN: null
---

- Source: [Normative source specification](../../../05-memory-runtime/embedding-space-migration-tombstone-compaction-and-roadmap-parity-contract.md)
- Source revision: afea1b16a02a5e374764c11027ecdf1ccc6629ff

# 跨模型向量空间迁移、双空间去重、墓碑压缩分级与路线图对等契约（SR11-04）

## 1. 范围、权威性与零碰撞边界
- **闭环目标**：本文件为 Stage 1 零碰撞规范增补，收敛 Wave 11-B（`SR11-04`）中 `05-memory-runtime/retrieval-engine.md`（§5、§8、§11、§12）的检索演进与索引退化缺口，以及 `ARCHITECTURE_ROADMAP.md` 中双语路线图对等缺口（`### 1.4` `FC-1..FC-4` 与 `13-engineering-decisions/adr/` 导航）。
- **延后 Stage 2 回链**：合并后索引回链将对接 `05-memory-runtime/retrieval-engine.md` 与 `ARCHITECTURE_ROADMAP.md`（在中文 `### 1.3` 后补齐 `### 1.4 A1-1 故障关闭权威规则` `FC-1..FC-4`，并在 `14-ai-development/adr/` 旁补充 `13-engineering-decisions/adr/`）。
- **责任人**：**Owner F**（Memory Runtime，主责）；**Owner G**（Storage / Context）、**Owner D**（Memory Brain / ForgetFence）、**Owner A**（System Architecture）。
- **不变量**：`I-01`、`I-13`、`I-16`、`I-20`、`I-22`（阈值须经基准校准）、`I-23`、`I-24`。

## 2. `EmbeddingSpaceSpec` 与原子 `alias_epoch` 切换
- **必选规范**：每个向量索引分区 MUST 声明不可变 `EmbeddingSpaceSpec`，包含 `embedding_space_id`、`model_digest`、`dimension`、`distance_metric` 与单调递增的 `alias_epoch`。
- **双空间并行检索与去重**：跨模型蓝绿或双空间迁移期间，候选集合在最终排序前 MUST 按 `(memory_id, memory_version_id)` 去重。严禁（MUST NOT）将不同 `EmbeddingSpaceSpec` 空间的原始余弦分数直接相加；融合 MUST 采用倒数排名融合（RRF）或校准分位融合。
- **查询缓存键绑定（§12）**：检索查询缓存键 MUST 绑定 `alias_epoch`（连同租户/Scope 与围栏参数），确保原子切换 `alias_epoch` 后旧空间缓存命中率为 `0%`。

## 3. 后台重嵌回填与 `ForgetFence` 准入门禁
- **仅插入 `revision_guard`**：向目标 `EmbeddingSpaceSpec` 写入的后台重嵌任务 MUST 采用受 `revision_guard` 保护的仅插入写入，防止陈旧回填倒灌覆盖更新修订。
- **原子 `ForgetFence` 发布门禁（`I-20`）**：本地 `ForgetFence` 预检查仅为纵深防御，严禁（MUST NOT）作为先检后写（check-then-write）的发布门禁。回填向量 MUST 保持私有/暂存状态，直至通过 Owner D 的 `PublishDerivedIfFenceCurrent` 语义原语在单一原子/可线性化可见性边界上提交——该原语将完整依赖集合、活动工作/尝试身份、最新适用 `ForgetFence` 以及 Owner I 当前的 `PermissionEpoch` 与可见性切换原子绑定；任何陈旧/被围栏拦截、权限已撤销或结果不明确的情况 MUST 失败关闭（丢弃/隔离且严禁在目标空间中变为可见）。

## 4. HNSW/ANN `tombstone_ratio` 分级压缩阶梯
- **三级阈值**：向量索引段 MUST 持续追踪 `tombstone_ratio = deleted_nodes / total_nodes`，并执行三级确定性压缩：
  - `tombstone_ratio >= 0.15`：触发后台轻度段合并。
  - `tombstone_ratio >= 0.20`：触发强制段重写，避免高频删改导致 HNSW 不可达节点激增（3–4% 不可达）。
  - `tombstone_ratio >= 0.35`：标记检索通道为 `degraded` 并限流写入，直至压缩将 `tombstone_ratio` 恢复至 `< 0.20`。

## 5. `ARCHITECTURE_ROADMAP.md` 双语对等规范
- **中文 `### 1.4` 缺失闭环（`I-23`/`I-24`）**：中文路线图 MUST 在 `### 1.3 架构演进` 之后、`## 2. 战略架构支柱` 之前完整镜像英文 `### 1.4 A1-1 Fail-closed authority rules`（`FC-1..FC-4`），保证四条故障关闭权威规则语义完全对等。
- **ADR 导航完整性**：中英文 ADR 索引入口 MUST 同时包含 `13-engineering-decisions/adr/` 与 `14-ai-development/adr/`。

## 6. 可证伪 CI 验证门禁
- `CI-SR11-04-DUAL-SPACE-DEDUP`：模拟新旧双 `EmbeddingSpaceSpec` 并行召回同一 `(memory_id, memory_version_id)`，断言融合输出零重复、采用 RRF/分位融合且无原始余弦相加，且切换 `alias_epoch` 后旧缓存命中率为 `0%`。
- `CI-SR11-04-TOMBSTONE-COMPACT`：模拟 3,000 轮删除使 `tombstone_ratio` 越过 `0.20`，断言自动触发强制段重写且召回率退化 `< 1%`。
- `CI-SR11-04-ROADMAP-PARITY`：校验 `ARCHITECTURE_ROADMAP.md` Stage 2 对等性在中英文均包含 `FC-1..FC-4` 与 `13-engineering-decisions/adr/`，且 EN/zh-CN 双语镜像对等（`I-23`/`I-24`）。
