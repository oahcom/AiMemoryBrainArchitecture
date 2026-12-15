---
document_metadata:
  domain: security-governance
  role: normative-standard
  steward: "Architecture Governance"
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
      last_verification_note: "Stage 1 normative contract for Issue #3487 (SEC16-04)."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "Embedding inversion, MIA, and vector index centroid forget privacy contract (SEC16-04)."
    canonical_scope_id: "mirror/docs/zh-CN/09-security-governance/embedding-inversion-membership-inference-and-vector-privacy-contract"
    canonical_scope_keywords:
      - "sec16-04"
      - "embedding-inversion"
      - "vector-privacy"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: 09-security-governance/embedding-inversion-membership-inference-and-vector-privacy-contract.md
    en: docs/en/09-security-governance/embedding-inversion-membership-inference-and-vector-privacy-contract.md
    zh-CN: null
---

- Source: [规范源文档](../../../09-security-governance/embedding-inversion-membership-inference-and-vector-privacy-contract.md)
- Source revision: 6ac28389d498de55d8b47b805f4e9f0da4553321

# 向量反演、成员推断（MIA）与向量索引质心遗忘隐私契约（SEC16-04）

## 1. 范围、归属与零重叠边界
- **收口目标**：Stage 1 零碰撞独立契约，补齐 `09-security-governance/forget-retention-backup-and-erasure-policy.md`（§1–§4）与 `09-security-governance/global-forget-target-inventory-and-completion-evidence.md`（向量与派生索引目标章节）在向量敏感分级、共享 IVF/PQ 码本与 HNSW 边隔离、遗忘触发质心重训练及相似度分数 MIA 防护上的规范空白。
- **零重叠委托**：静态每租户/每 Scope 纪元 DEK 加密委托 `SEC15-01`（`#3446`），HNSW 物理墓碑真空清理委托 `SR18-06`（`#3444`），在线 ANN 预过滤性能委托 `SR17-03`（`#3412`）。
- **责任归属**：**Owner I**（主责）、**Owner F**（检索运行时）、**Owner G**（向量存储）、**Owner D**（Memory Brain 遗忘治理）。
- **锚定不变量**：`I-13`（租户/Scope 隔离）、`I-20`（遗忘覆盖派生向量与质心）、`I-22`（重训练与隐私预算阈值标 `TO_VALIDATE`）、`I-23`/`I-24`（双语对等，零物理代码绑定）。

## 2. `VectorSensitivityClassification` 与原始向量禁出站
- 稠密嵌入、PQ 量化码与租户本地质心MUST 统一分级为 `PII_EQUIVALENT_DERIVED`（防范幽灵向量 / Vec2Text 反演重建），并按 `SEC15-01` 执行纪元 DEK 静态加密。
- 严禁经 `MemoryReadPort`、遥测、日志或调试转储外发任何原始浮点向量或 PQ 码，违者 MUST 故障闭锁返回 `ERR_RAW_EMBEDDING_EGRESS_FORBIDDEN`。

## 3. `SharedIndexIsolationAndCentroidForgetContract`
- **严禁跨租户码本与图边（`I-13`）**：禁止跨租户 IVF/PQ 码本联合训练（`ERR_CROSS_TENANT_CODEBOOK_TRAINING_FORBIDDEN`），索引 MUST 仅使用 `PER_TENANT_DEDICATED_CODEBOOK` 或不可变 `PUBLIC_FROZEN_DOMAIN_CODEBOOK`；严禁跨租户 HNSW 邻居边（`ERR_CROSS_TENANT_GRAPH_EDGE_FORBIDDEN`）。
- **遗忘触发质心重训练（`I-20`、`I-22`）**：定义 `centroid_forget_retrain_trigger` 校准钩子 `theta_forget [TO_VALIDATE]`、`N_forget_max [TO_VALIDATE]` 与 `T_retrain_sla [TO_VALIDATE]`；受监管 PII 遗忘须触发立即重训练。每次重训练 MUST 仅基于 `POST_FORGET_LIVE_CORPUS_ONLY` 重建，单调推进 `codebook_epoch_id` 并立即作废旧码本。

## 4. `SimilarityScoreDisclosureAndMIAGuard`
- **严格预过滤**：检索 MUST 强制执行 `STRICT_PRE_FILTER_BEFORE_SCORING`，严禁后过滤打分（`ERR_POST_FILTER_SCORING_FORBIDDEN`）。
- **相似度分数粗化**：严禁对外暴露原始 `float32`/`float64` 相似度分数（`ERR_RAW_SIMILARITY_SCORE_EGRESS_FORBIDDEN`），仅允许返回 `RANK_ONLY` 或宽度 `>= 0.10` 的 `COARSE_BUCKET`。
- **零存在性预言机与 MIA 预算护栏**：未授权、已遗忘与不存在目标的响应形态 MUST 完全不可区分；超出单目标 MIA 探测预算 MUST 返回 `ERR_MIA_QUERY_BUDGET_EXCEEDED`。

## 5. 可证伪红队验收门禁
| 门禁编号 | 可证伪验收条件 |
| :--- | :--- |
| `GATE-SEC16-04-01` | 任何 `MemoryReadPort`、日志、遥测或调试转储包含原始浮点向量或 PQ 码，`100%` 触发 `ERR_RAW_EMBEDDING_EGRESS_FORBIDDEN`。 |
| `GATE-SEC16-04-02` | 跨租户数据进入同一 IVF/PQ 训练集或 HNSW 边表，`100%` 触发 `ERR_CROSS_TENANT_CODEBOOK_TRAINING_FORBIDDEN` / `ERR_CROSS_TENANT_GRAPH_EDGE_FORBIDDEN`。 |
| `GATE-SEC16-04-03` | 命中 `centroid_forget_retrain_trigger` 或受监管 PII 遗忘时，必须仅基于 `POST_FORGET_LIVE_CORPUS_ONLY` 重建、单调推进 `codebook_epoch_id` 并立即作废旧码本。 |
| `GATE-SEC16-04-04` | 任何后过滤打分或原始浮点相似度分数外发，`100%` 触发 `ERR_POST_FILTER_SCORING_FORBIDDEN` / `ERR_RAW_SIMILARITY_SCORE_EGRESS_FORBIDDEN`。 |
| `GATE-SEC16-04-05` | 对受限/已遗忘目标与不存在目标探测的响应结构不可区分；超出 MIA 探测预算 `100%` 触发 `ERR_MIA_QUERY_BUDGET_EXCEEDED`。 |
| `GATE-SEC16-04-06` | 未校准阈值全部标注 `TO_VALIDATE`（`I-22`），且 EN/zh-CN 双语镜像 1:1 对等（`I-23`、`I-24`）。 |
