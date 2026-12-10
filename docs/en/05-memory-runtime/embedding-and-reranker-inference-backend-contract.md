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

# Embedding and Reranker Inference Backend Contract (ONNX Runtime EP Hierarchy, Drift Bounds, and Deterministic RRF Fallback)

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/embedding-and-reranker-inference-backend-contract.md](../../../05-memory-runtime/embedding-and-reranker-inference-backend-contract.md)
- Source revision: 66fae883108f1c6da58991cb6afddf4571dd573e

## 1. Scope and Non-Overlap Authority

This normative contract resolves `Wave SR23-03` (`I-22`, `I-23`, `I-24`; closing `ADR-TEC-005` and `retrieval-engine.md` L141) by defining ONNX Runtime Execution Provider (EP) fallback hierarchy, memory arena caps, cross-hardware numeric drift bounds, model/tokenizer digest pinning, and bounded-latency Reranker fallback to deterministic RRF. Local 12-16 GB VRAM admission is delegated to `SR22-04 (#3527)` and OS/seccomp worker isolation to `SEC19-05 (#3585)`. Planned Stage-2 anchors: `13-engineering-decisions/decision-register.md` and `05-memory-runtime/retrieval-engine.md`.

## 2. `InferenceExecutionProviderHierarchyContractV1` and `EmbeddingNumericDriftAndArtifactPinContractV1`

1. Ordered EP fallback chain MUST terminate at `CPU_*` (default Recall MUST NEVER require a GPU); `FP16`/`BF16` execution on CPU paths is forbidden.
2. DirectML enforces `max_concurrent_runs_per_session: 1`; shared CPU arena enforces `kSameAsRequested` (banning `SIZE_MAX`/`kNextPowerOfTwo`), `enable_arena_shrinkage_after_run: true`, `cpu_arena_max_bytes: 512 MiB [TO_VALIDATE]`, and EP circuit-breaker cooldown `60000 ms [TO_VALIDATE]`.
3. `embedding_space_id = <family>:<dim>:<norm>:<sha256_prefix16>` jointly pins SHA-256 digests of ONNX model, external weights, `tokenizer.json`, `tokenizer_config.json`, and pooling/prompt templates.
4. Deterministic `CPU_FP32` is the golden baseline: FP16 `max_cosine_delta_p99 <= 1e-3` (QINT8 `<= 1.5e-2`), `min_top10_jaccard >= 0.95` (QINT8 `>= 0.90`), `nan_or_inf_tolerance: 0` (tolerances `[TO_VALIDATE]`).

## 3. `RerankerBoundedLatencyAndFallbackContractV1` and Error Codes

1. Hard input caps (all `[TO_VALIDATE]`): `max_candidates` (CPU `20` / GPU `50`), `max_pair_tokens: 512` (ban static padding to 8192), `deadline_ms` (GPU `120` / CPU `250`).
2. Timeout or OOM triggers `DISCARD_PARTIAL_AND_USE_FULL_RRF` (`k = 60` + deterministic tie-break) and exposes `rerank_disposition` in `{APPLIED_FULL, FALLBACK_RRF_TIMEOUT, FALLBACK_RRF_OOM_OR_ARENA_CAP, SKIPPED_BY_POLICY}`.
3. Error codes: `ERR_INF_BE_EP_INIT_FAILED`, `ERR_INF_BE_EP_ALL_UNAVAILABLE`, `ERR_INF_BE_ARENA_CAP_EXCEEDED`, `ERR_INF_BE_NUMERIC_DRIFT_VIOLATION`, `ERR_INF_BE_ARTIFACT_HASH_MISMATCH`, `ERR_INF_BE_SPACE_ID_MISMATCH`, `ERR_INF_BE_RERANK_TIMEOUT`, `ERR_INF_BE_DML_CONCURRENCY_VIOLATION`.

## 4. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SR23-03-01` | GPU-absent or EP init failure deterministically falls back to `CPU_*` with zero Recall interruption. |
| `GATE-SR23-03-02` | Tampering with any model weight or tokenizer file byte returns `ERR_INF_BE_ARTIFACT_HASH_MISMATCH` at startup. |
| `GATE-SR23-03-03` | Cross-EP golden corpus test verifies cosine drift, Top-10 Jaccard, and zero NaN/Inf (`I-22`). |
| `GATE-SR23-03-04` | Burst batch stress verifies `kSameAsRequested` + arena shrinkage keeps memory `<= cpu_arena_max_bytes`. |
| `GATE-SR23-03-05` | Reranker timeout/OOM injection falls back without blocking to full deterministic RRF (`k = 60`) with accurate `rerank_disposition`. |
| `GATE-SR23-03-06` | `I-23`/`I-24` bilingual parity passes 100%. |
