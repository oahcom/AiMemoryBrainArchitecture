---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "memory-runtime normative contract: embedded-vector-index-selection-and-rebuild-isolation-contract"
    canonical_scope_id: "memory-runtime/embedded-vector-index-selection-and-rebuild-isolation-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "embedded-vector-index-selection-and-rebuild-isolation-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/embedded-vector-index-selection-and-rebuild-isolation-contract.md"
---

# 嵌入式向量索引双层选型、量化召回底线与崩溃安全重建隔离契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/embedded-vector-index-selection-and-rebuild-isolation-contract.md](../../../05-memory-runtime/embedded-vector-index-selection-and-rebuild-isolation-contract.md)
- Source revision: 60a146d0261a2e0850e59440687c906d8b53a31e

## 1. 范围与零重叠权威

本 Stage 1 独立规范契约定义 `Wave SR23-02`（`I-13`、`I-20`、`I-22`、`I-23`、`I-24`），专攻 Phase-1 嵌入式向量后端双层晋升（`sqlite-vec` 精确扫描层 vs `USearch` HNSW 内存映射投影层）、量化两阶段重打分召回底线以及崩溃安全重建与前台 P99 隔离。Stage 1 不修改亦不宣称已关闭 `13-engineering-decisions/decision-register.md` 中的 `ADR-TEC-004` 或 `05-memory-runtime/retrieval-engine.md` §18（Dependencies and Open Questions）；上述基线文档的收口指针与最小回链均延后至 Stage 2。Scoped ANN 预过滤三态路由委托 `SR17-03 (#3412)`，跨模型影子回填委托 `SR18-03 (#3441)`，墓碑真空回收委托 `SR18-06 (#3444)`。计划 Stage-2 锚点：`13-engineering-decisions/decision-register.md` 与 `05-memory-runtime/retrieval-engine.md`。

## 2. `EmbeddedVectorBackendSelectionProfileV1` 与 `VectorQuantizationAndRecallFloorContractV1`

1. 确立 SQLite 主 WAL 为唯一权威 `f32` 真相源（SoT）：Tier-0 `SQLITE_VEC_EXACT`（事务一致精确层）与 Tier-1 `USEARCH_HNSW_MMAP`（可丢弃、可重建投影层）。
2. 滞回晋升/降级门限（均标 `[TO_VALIDATE]`）：满足 `vectors >= 50000` OR `f32_bytes >= 150 MB` OR `p99_latency_ms > 25` 晋升 Tier-1（`USEARCH_HNSW_MMAP`）；`< 35000` 降级；设备可用 RAM `< 512 MB` 强制锁定 `SQLITE_VEC_EXACT`。
3. 支持量化模式：`F32_EXACT`、`F16_NATIVE`（需原生 SIMD 能力）、`I8_SCALAR`（超采 `3.0x`）与 `B1_BINARY`（超采 `8.0x`）。`I8_SCALAR` 与 `B1_BINARY` MUST 回查权威规范 SQLite `f32` 向量执行精确余弦重排。
4. 召回底线（`[TO_VALIDATE]`）：通用 `recall@10 >= 0.96`、长尾精确 `>= 0.92`、`max_ndcg_at_10_drop <= 0.03`。

## 3. `VectorIndexCrashSafeRebuildIsolationContractV1` 与显式错误码

1. 追踪 `index_watermark_lsn` vs `sqlite_head_lsn`（`max_delta_lag_ops: 2048 [TO_VALIDATE]`）。对齐 `05-memory-runtime/retrieval-engine.md` §6（`Scope-before-Candidate — INT-P0-02`），可信 `I-13` `Scope` 谓词 MUST 在每个产生候选的后端内部（`SQLITE_VEC_EXACT`、`USEARCH_HNSW_MMAP` 及 SQLite 增量精确扫描路径）于候选输出前强制执行；严禁先执行全局 ANN top-K 再做后置过滤（后端 MUST NOT 静默后置过滤；若无法保证预过滤，则回退至按作用域物理分区的索引或受作用域约束的精确扫描）。查询 MUST 执行 `ANN_TOP_K_UNION_SQLITE_DELTA_EXACT` 并在终态边界复验 `ForgetFence`（`I-20`）与 `Scope` / `PermissionEpoch`（`I-13`）。
2. 重建写入 `.staging -> fsync -> 原子 rename -> 父目录 fsync`，受后台硬上限约束（`min(2, 25% cores)`、`256 MB` RSS、`32 MB/s` I/O，前台 P99 保护阈值 `30 ms`，均标 `[TO_VALIDATE]`）。
3. 显式错误码：`ERR_VEC_IDX_WATERMARK_DIVERGED`、`ERR_VEC_IDX_MMAP_CORRUPTED`、`ERR_VEC_IDX_RECALL_FLOOR_BREACHED`、`ERR_VEC_IDX_QUANT_UNSUPPORTED`、`ERR_VEC_IDX_REBUILD_BUDGET_EXCEEDED`、`ERR_VEC_IDX_BACKEND_PROMOTION_FAILED`。

## 4. 一致性验证门禁

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-SR23-02-01` | 双层滞回晋升/降级状态机（`SQLITE_VEC_EXACT` <-> `USEARCH_HNSW_MMAP`）与 `< 512 MB` 强制回落 `SQLITE_VEC_EXACT` 验证通过。 |
| `GATE-SR23-02-02` | 量化两阶段回查权威规范 SQLite `f32` 精确余弦重排满足召回底线与 NDCG 退化上限（`I-22`）。 |
| `GATE-SR23-02-03` | `mmap` 截断/损坏注入返回 `ERR_VEC_IDX_MMAP_CORRUPTED` 并从权威规范 SQLite 主 WAL `f32` 真相源无损重建。 |
| `GATE-SR23-02-04` | 后端内 `I-13` `Scope` 强制执行（零后置 ANN 过滤泄漏）叠加 `delta_lag` 与 `ForgetFence` 并发提交实现零漏召回与零已遗忘泄漏（`I-13`、`I-20`）。 |
| `GATE-SR23-02-05` | 后台全量重建压测验证 CPU/RSS/I/O 限流生效且前台 P99 不破保护门限。 |
| `GATE-SR23-02-06` | `I-23`/`I-24` 双语镜像完整对等校验通过。 |
