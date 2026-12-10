---
document_metadata:
  steward: "F — Memory Runtime"
  domain: memory-runtime
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Runtime normative contract: cross-model-embedding-migration-and-shadow-cutover-contract"
    canonical_scope_id: "memory-runtime/cross-model-embedding-migration-and-shadow-cutover-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "cross-model-embedding-migration-and-shadow-cutover-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/cross-model-embedding-migration-and-shadow-cutover-contract.md"
---

# 跨模型向量迁移与影子切换契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/cross-model-embedding-migration-and-shadow-cutover-contract.md](../../../05-memory-runtime/cross-model-embedding-migration-and-shadow-cutover-contract.md)
- Source revision: 1165f42c0b0e5f8ca07e4382993a9b223bfae3e9

## 1. 范围与规范性权威

本规范契约用于闭环 `SR18-03`，定义不可变向量空间标识、五阶段影子回填与切换编排、双索引遗忘穿透栅栏以及黄金集验证与回滚门禁。计划在 Stage-2 回链的锚点：`05-memory-runtime/retrieval-engine.md`（L55、L62、L73）。

## 2. 不可变向量空间标识

1. 每个向量索引与向量记录 MUST 绑定至不可变五元组：
   `EmbeddingSpaceIdentity = (model_id, model_version_digest, dimension, distance_metric, quantization_profile)`。
2. 严禁在同一索引分区内混存不同 `EmbeddingSpaceIdentity` 五元组的向量。
3. 严禁在不同 `EmbeddingSpaceIdentity` 空间之间直接比较原始相似度分数或进行跨空间原始排序融合。

## 3. 五阶段迁移状态机（`I-01`、`I-16`）

迁移 MUST 严格按五态 `EmbeddingMigrationState` 状态机推进，并由持久化 `backfill_cursor`、有界 `resource_quota` 与 `canonical_version` CAS 守护全部影子写入：

1. `PREPARING_SHADOW`：创建绑定目标 `EmbeddingSpaceIdentity` 的隔离影子索引；初始化 `backfill_cursor` 与 `shadow_forget_watermark`。
2. `DUAL_WRITE_BACKFILL`：将新增规范写入双写至主空间与影子空间，同时后台回填在 `resource_quota` 约束下扫描历史规范记录且不饿死在线召回；陈旧回填版本 MUST 在 `canonical_version` CAS 中败给更新版本。
3. `SHADOW_VALIDATION`：在任何线上流量切换前，针对影子索引执行黄金查询集评估。
4. `ATOMIC_ALIAS_CUTOVER`：原子切换在线读别名至已验证影子空间，并启动反向双写（Reverse Dual-Write）以保障回滚安全。
5. `DRAIN_AND_RETIRE_OLD`：在 `rollback_grace_window_hours`（`24h-72h`）宽限期内保持反向双写并维持旧空间，到期后再排空并回收存储。

## 4. 双索引遗忘穿透栅栏（`I-13`、`I-20`）

1. 所有遗忘、墓碑与作用域撤销操作 MUST 在 `ForgetPenetrationFence` 下双写至主索引与影子索引。
2. 回填工作线程 MUST 执行 100% 防复活跳过：任何被遗忘墓碑或已撤销作用域覆盖的记录 MUST 绝不写入影子索引。
3. 硬性切换前置条件：除非满足 `shadow_forget_watermark >= active_forget_watermark`，否则 `ATOMIC_ALIAS_CUTOVER` MUST 按 fail-closed 阻断。

## 5. 黄金集验证、量化回退与回滚（`I-22`）

1. `SHADOW_VALIDATION` MUST 验证黄金集 `Recall@10`、`nDCG@10` 与 P99 查询延迟，并在切换前显式捕获 `halfvec` 或量化配置带来的精度/延迟回退。
2. 切换 MUST 严格通过原子别名交换执行；严禁未协调的局部索引混用。
3. 在 `rollback_grace_window_hours`（`24h-72h`）期间，反向双写 MUST 保持旧空间同步（含全部新增遗忘），确保紧急回滚可恢复服务且无复活或数据丢失。

## 6. 一致性验证门禁

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-SR-EMB-01` | 索引准入拒绝任何 `EmbeddingSpaceIdentity` 五元组不匹配的向量，并阻断跨空间原始相似度比较。 |
| `GATE-SR-EMB-02` | `EmbeddingMigrationState` 严格遵循五阶段顺序，并具备可恢复 `backfill_cursor` 与 `canonical_version` CAS。 |
| `GATE-SR-EMB-03` | `ForgetPenetrationFence` 双写全部遗忘与撤销操作，且 `DUAL_WRITE_BACKFILL` 期间复活率为 0%。 |
| `GATE-SR-EMB-04` | 当 `shadow_forget_watermark < active_forget_watermark` 时，`ATOMIC_ALIAS_CUTOVER` 按 fail-closed 拒绝切换。 |
| `GATE-SR-EMB-05` | 当 `Recall@10`、`nDCG@10` 或 P99 延迟出现回退（含 `halfvec`/量化变化）时，`SHADOW_VALIDATION` 阻断切换。 |
| `GATE-SR-EMB-06` | `DRAIN_AND_RETIRE_OLD` 维持 `24h-72h` `rollback_grace_window_hours` 与有效反向双写，且回滚安全经验证。 |
