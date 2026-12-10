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
      last_verification_note: null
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
    source: "05-memory-runtime/hybrid-index-tombstone-sla-and-vector-migration-contract.md"
    en: "docs/en/05-memory-runtime/hybrid-index-tombstone-sla-and-vector-migration-contract.md"
    zh-CN: null
---
# 混合索引、ANN 墓碑回收 SLA 与跨模型向量迁移契约（SR15-03）

- 文档 ID：MEMORY-RUNTIME-SR15-03
- 版本：1.0
- 状态：Draft（待 Owner F / Owner D / Owner A 签批）
- Owner：Memory Runtime（Owner F）
- 源规范：[05-memory-runtime/hybrid-index-tombstone-sla-and-vector-migration-contract.md](../../../05-memory-runtime/hybrid-index-tombstone-sla-and-vector-migration-contract.md)
- 源版本：e91cdb3eaef4bb40d1b0912017e76b3b4127e625
- 关联追踪：#3337（SR15-03）、不变量 `I-01`（衍生索引可重建）与 `I-07`（遗忘后不可召回）、`ADR-TEC-003` / `ADR-TEC-004`
- 范围：独立 Pure-Arch 运行时契约增补；避开 `retrieval-engine.md` 与 `storage-physical-consistency-contract.md` 的并行修改零碰撞；不含物理代码绑定。

## 1. `EmbeddingSpaceDescriptor` 与五态零停机向量迁移

1. **规范五元组**：每个向量索引分区必须绑定不可变 `EmbeddingSpaceDescriptor(space_id, model_id, model_revision, dim, normalization_and_quant)`。
2. **MRL 重归一化与跨空间隔离**：采用 Matryoshka Representation Learning（MRL）前缀截断后必须执行 L2 重归一化；不同 `space_id` 之间严禁计算内积或余弦相似度，必须 fail-closed 拒绝。
3. **五态零停机状态机**：`SHADOW_BACKFILL -> DUAL_SERVING_CANARY -> ACTIVE_PRIMARY -> DRAINING -> RETIRED`。回填完成必须经权威游标水位线校验覆盖完整性后方可进入 `DUAL_SERVING_CANARY`。

## 2. ANN 软删墓碑 L0–L3 回收 SLA（与权威遗忘墓碑严格解耦）

- **严格解耦**：ANN 软删墓碑仅服务于衍生图索引结构，绝不替代权威遗忘墓碑（`#3329`/`#3333`、`I-07`）。
- **分档回收 SLA**（`tombstone_ratio = deleted_nodes / total_nodes`）：
  - `L0 (< 0.10)`：常规查询期过滤。
  - `L1 (>= 0.10)`：触发后台增量图压缩与流式合并（Streaming Merge）。
  - `L2 (>= 0.20)`：触发影子全量重建，校验对等后执行原子切换。
  - `L3 (>= 0.35)`：触发 fail-closed 降级至词法/精确扫描并告警，防止召回率静默塌陷。

## 3. 混合检索双模式融合与 FTS5 同步自检门禁

1. **融合模式边界**：无校准默认采用 **RRF（`k = 60`）**；仅在存在通过校验的 `calibration_manifest` 时允许启用 **Min-Max / Z-Score 凸组合（CC）**，出现分布漂移或样本不足时自动回退 RRF。
2. **FTS5 外部内容表同步**：SQLite FTS5 外部内容表（`content=` / `content_rowid=`）必须经单 UoW `AFTER INSERT/UPDATE/DELETE` 触发器与权威表同步；启动及定期巡检执行 `integrity-check`（`rank = 1`），失败则 fail-closed 标记 `DIRTY` 并触发全量重建。
3. **ADR 选型边界对齐**：词法索引（`FTS5` 嵌入式默认 vs. `Tantivy` 扩展，`ADR-TEC-003`）与 ANN 后端（`usearch` vs. `sqlite-vec`，`ADR-TEC-004`）均严格属于可重建衍生索引（`I-01`）。

## 4. 可证伪验证门禁

- **Gate-SR15-03-A（ANN 墓碑阶梯压测）**：在 100k 向量集注入 10%、20%、35% 软删墓碑，断言按 L1/L2/L3 触发合并、影子重建与 fail-closed 降级，且 `Recall@10` 波动 `<= 2%`。
- **Gate-SR15-03-B（双空间隔离与切换）**：在 `SHADOW_BACKFILL` 与 `DUAL_SERVING_CANARY` 阶段注入跨 `space_id` 查询，断言 100% 拒绝跨空间计算，切换无 p99 毛刺且 0 漏召回。
- **Gate-SR15-03-C（FTS5 失步注入）**：绕过触发器篡改 FTS5 倒排表，断言 `integrity-check(rank=1)` 100% 检出并 fail-closed 重建，恢复后词法召回与权威表 100% 一致。
