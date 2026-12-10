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
    canonical_scope: "Memory Runtime normative contract: retrieval-fanout-graph-budget-and-fusion-calibration-contract"
    canonical_scope_id: "memory-runtime/retrieval-fanout-graph-budget-and-fusion-calibration-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "retrieval-fanout-graph-budget-and-fusion-calibration-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/retrieval-fanout-graph-budget-and-fusion-calibration-contract.md"
---

# 检索扇出、图扩展预算与融合校准契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/retrieval-fanout-graph-budget-and-fusion-calibration-contract.md](../../../05-memory-runtime/retrieval-fanout-graph-budget-and-fusion-calibration-contract.md)
- Source revision: 23bbe75bc4e80a5fc868ac96bd1333b4bef3929d

## 1. 范围与规范性权威

本规范契约用于闭环 `SR19-04`，定义版本安全的多通道去重与 `ConflictSet` 保留、八维 `RetrievalBudgetEnvelope`、确定性超级节点剪枝以及受门禁约束的融合校准机制。计划在 Stage-2 回链的锚点：`05-memory-runtime/retrieval-engine.md`（L112、L141、L166）。

## 2. 版本安全去重与 `ConflictSet` 预留（`I-14`）

1. 多通道候选合并 MUST 按三元组 `(memory_id, memory_version_id, artifact_kind)` 去重并在 `hit_channels` 中累积来源通道；严禁仅按裸 `memory_id` 折叠不同版本或冲突断言。
2. 最终候选/重排预算中至少 `15%` MUST 预留为专用 `ConflictSet` 槽位，确保冲突证据不被同质高分命中挤出。
3. 若冲突候选超出 `15%` 预留槽位，响应 MUST 输出结构化 `conflict_truncated` 告警，不得静默丢弃。

## 3. 八维 `RetrievalBudgetEnvelope` 与超级节点剪枝（`I-22`）

| 预算维度 | `Standard` 配置 | `Deep` 配置 |
| :--- | :--- | :--- |
| `max_channels` | `4` | `6` |
| `per_channel_k` | `50` | `200` |
| `total_candidate_buffer` | `200` | `800` |
| `graph_max_depth` | `2` | `3` |
| `graph_max_fanout_per_hop` | `24` | `64` |
| `canonical_revalidation_cap` | `64` | `160` |
| `evidence_max_bytes` | `64 KiB` | `256 KiB` |
| `reranker_input_cap` | `32` | `64` |

- **超级节点剪枝（`D_super = 128`）**：当任意图节点度数超过 `D_super = 128` 时，图扩展 MUST 确定性地将本跳扇出的 `75%` 分配给边/目标相关性最高者，其余 `25%` 按 `relation_type` 轮询分配，所有并列项按稳定边/节点 ID 字典序打破平局。

## 4. 融合基线与校准升级门禁

1. `RRF_V1`（`k = 60`、`0` 热路径 LLM 调用）为强制默认融合算法。
2. 严禁对未校准的 BM25 与余弦相似度分数直接做原始线性求和。
3. 启用 `CALIBRATED_CC_V1`（TM2C2 或 DBSF）MUST 通过全部五项离线留出集门禁：
   - `NDCG@10 >= +1.5%`（`p < 0.01`）；
   - 单通道排序倒置为 `0`；
   - `Recall@20` 下降 `<= 0.5%`；
   - `ConflictSet` 保留率 `= 100%`；
   - 融合 P99 CPU 延迟增量 `<= +1.0 ms`。
4. 发生任何在线校准漂移、NaN/Inf 分数或门禁违背时，MUST 自动回退至 `RRF_V1`。

## 5. 一致性验证门禁

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-SR19-04-01` | 去重以 `(memory_id, memory_version_id, artifact_kind)` 为键并保留 `hit_channels` 溯源，绝不折叠不同版本。 |
| `GATE-SR19-04-02` | `ConflictSet` 保留专用 `15%` 预算并在溢出时发出 `conflict_truncated` 告警（`I-14`）。 |
| `GATE-SR19-04-03` | `Standard` 与 `Deep` 配置严格执行全部 8 项 `RetrievalBudgetEnvelope` 维度上限。 |
| `GATE-SR19-04-04` | 度数 `> D_super (128)` 的节点按 `75%` 相关性 + `25%` `relation_type` 轮询及字典序平局规则确定性剪枝。 |
| `GATE-SR19-04-05` | 默认采用 `RRF_V1`（`k = 60`、`0` 热路径 LLM），拒绝原始 BM25+余弦直接相加。 |
| `GATE-SR19-04-06` | `CALIBRATED_CC_V1` 升级通过全部 5 项离线留出集门禁，并在运行时异常时自动回退至 `RRF_V1`。 |
