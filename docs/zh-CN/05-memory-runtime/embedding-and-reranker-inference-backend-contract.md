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
    canonical_scope: "memory-runtime normative contract: embedding-and-reranker-inference-backend-contract"
    canonical_scope_id: "memory-runtime/embedding-and-reranker-inference-backend-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "embedding-and-reranker-inference-backend-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/embedding-and-reranker-inference-backend-contract.md"
---

# Embedding 与 Reranker 推理后端契约（ONNX Runtime 执行提供者分层、数值漂移容差与确定性 RRF 回退）

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/embedding-and-reranker-inference-backend-contract.md](../../../05-memory-runtime/embedding-and-reranker-inference-backend-contract.md)
- Source revision: 66fae883108f1c6da58991cb6afddf4571dd573e

## 1. 范围与零重叠权威

本规范契约用于闭环 `Wave SR23-03`（`I-22`、`I-23`、`I-24`；收口 `ADR-TEC-005` 与 `retrieval-engine.md` L141），专攻 ONNX Runtime 执行提供者（CPU/CUDA/DirectML/CoreML）分层降级、内存池硬上限、跨硬件余弦漂移容差与模型/Tokenizer 摘要锁定，以及 Reranker 有界延迟与确定性 RRF 回退。端侧 12-16 GB VRAM 准入委托 `SR22-04 (#3527)`，推理子进程 OS/seccomp 沙箱委托 `SEC19-05 (#3585)`。计划 Stage-2 锚点：`13-engineering-decisions/decision-register.md` 与 `05-memory-runtime/retrieval-engine.md`。

## 2. `InferenceExecutionProviderHierarchyContractV1` 与 `EmbeddingNumericDriftAndArtifactPinContractV1`

1. 有序 EP 降级链 MUST 以 `CPU_*` 兜底（默认 Recall 永不强依赖 GPU）；严禁 CPU 路径运行 `FP16`/`BF16`。
2. DirectML 强制 `max_concurrent_runs_per_session: 1`；共享 CPU 分配器强制 `kSameAsRequested`（禁用默认 `SIZE_MAX`/`kNextPowerOfTwo`）、`enable_arena_shrinkage_after_run: true`、`cpu_arena_max_bytes: 512 MiB [TO_VALIDATE]` 与 EP 熔断冷却 `60000 ms [TO_VALIDATE]`。
3. 权威空间标识 `embedding_space_id = <family>:<dim>:<norm>:<sha256_prefix16>` 联合锁定 ONNX 模型、外部权重、`tokenizer.json`、`tokenizer_config.json` 与 pooling/prompt 模板的 SHA-256。
4. 以确定性 `CPU_FP32` 为黄金基线：FP16 `max_cosine_delta_p99 <= 1e-3`（QINT8 `<= 1.5e-2`）、`min_top10_jaccard >= 0.95`（QINT8 `>= 0.90`）、`nan_or_inf_tolerance: 0`（容差均标 `[TO_VALIDATE]`）。

## 3. `RerankerBoundedLatencyAndFallbackContractV1` 与显式错误码

1. 输入硬上限（均标 `[TO_VALIDATE]`）：`max_candidates`（CPU `20` / GPU `50`）、`max_pair_tokens: 512`（严禁静态填充至 8192）、`deadline_ms`（GPU `120` / CPU `250`）。
2. 超时或 OOM 触发 `DISCARD_PARTIAL_AND_USE_FULL_RRF`（`k = 60` + 确定性 tie-break），并透出 `rerank_disposition` 枚举（`APPLIED_FULL`、`FALLBACK_RRF_TIMEOUT`、`FALLBACK_RRF_OOM_OR_ARENA_CAP`、`SKIPPED_BY_POLICY`）。
3. 显式错误码：`ERR_INF_BE_EP_INIT_FAILED`、`ERR_INF_BE_EP_ALL_UNAVAILABLE`、`ERR_INF_BE_ARENA_CAP_EXCEEDED`、`ERR_INF_BE_NUMERIC_DRIFT_VIOLATION`、`ERR_INF_BE_ARTIFACT_HASH_MISMATCH`、`ERR_INF_BE_SPACE_ID_MISMATCH`、`ERR_INF_BE_RERANK_TIMEOUT`、`ERR_INF_BE_DML_CONCURRENCY_VIOLATION`。

## 4. 一致性验证门禁

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-SR23-03-01` | 无 GPU/EP 初始化失败场景确定性回落 `CPU_*`，Recall 零中断。 |
| `GATE-SR23-03-02` | 篡改模型权重或 Tokenizer 文件字节时启动即返回 `ERR_INF_BE_ARTIFACT_HASH_MISMATCH`。 |
| `GATE-SR23-03-03` | 跨 EP 黄金语料对拍验证余弦漂移、Top-10 Jaccard 与零 NaN/Inf（`I-22`）。 |
| `GATE-SR23-03-04` | 突发大批量压测验证 `kSameAsRequested` + Arena 收缩使内存不超过 `cpu_arena_max_bytes`。 |
| `GATE-SR23-03-05` | 注入 Reranker 超时与 OOM 时零阻塞回退完整确定性 RRF（`k = 60`）并准确返回 `rerank_disposition`。 |
| `GATE-SR23-03-06` | `I-23`/`I-24` 双语镜像完整对等校验通过。 |
