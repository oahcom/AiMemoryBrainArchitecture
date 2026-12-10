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

# Embedding and Reranker Inference Backend Contract (ONNX Runtime EP Hierarchy, Numeric Drift Bounds, and Deterministic RRF Fallback)

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/embedding-and-reranker-inference-backend-contract.md](../../../05-memory-runtime/embedding-and-reranker-inference-backend-contract.md)
- Source revision: 14b22835b6979194f63b861ae73f4403e2783063

## 1. Scope, Authority, and Zero-Overlap Boundaries

This normative contract resolves `Wave SR23-03` (`#3602`) under `Owner F` (Memory Runtime), with co-signoff from `Owner A` (System Architecture / Release Governance), `Owner E` (Memory Compiler), `Owner G` (Storage / Context), `Owner H` (BMCP Protocol), and `Owner I` (Security / Auth / Isolation). It binds invariants `I-22` (unvalidated numeric thresholds explicitly marked `[TO_VALIDATE]`), `I-23`, and `I-24` (1:1 bilingual parity).

### 1.1 Normative Anchors and Stage-2 Back-Link Plan

- **ADR & Runtime Anchors**:
  - `13-engineering-decisions/decision-register.md` (L224, `ADR-TEC-005`: `CANDIDATE` Embedding/Reranker inference backend; Reranker previously lacked a standalone normative contract) and `13-engineering-decisions/adr/ADR-TEC-005.md` (`ModelProvider` port boundary aligned with `ADR-TEC-009`).
  - `05-memory-runtime/retrieval-engine.md` (L141: `GPU optional for embedding/reranking and never required for default Recall`; §15 observability non-disclosure; §17 retrieval suppression checkpoints).
- **2-Stage Zero-Collision Rollout**:
  - **Stage 1 (this contract)**: Standalone canonical document and its 1:1 `docs/en/` and `docs/zh-CN/` mirrors, with zero `crates/**` or CI script changes.
  - **Stage 2 (deferred post-merge minimal back-links)**: Minimal pointer updates in `13-engineering-decisions/decision-register.md` (`ADR-TEC-005`) and `05-memory-runtime/retrieval-engine.md` (L141) once overlapping in-flight PRs merge.

### 1.2 Explicit Zero-Overlap Delegations

- **Local Generative GPU Admission (`SR22-04`, `#3527`)**: 12–16 GB VRAM generative model GPU admission, preemption, and device-level VRAM budget reservation are owned exclusively by `SR22-04 (#3527)`. This contract consumes only granted optional accelerator capacity and MUST NEVER bypass `SR22-04` VRAM admission.
- **Inference Subprocess OS/Seccomp Isolation (`SEC19-05`, `#3585`)**: OS-level process sandboxing, seccomp filters, and privilege boundaries for inference worker subprocesses are owned exclusively by `SEC19-05 (#3585)`. This contract governs in-session ONNX Runtime Execution Provider (EP) hierarchy, memory arena bounds, cross-hardware numeric drift, model/tokenizer digest pinning, and bounded-latency Reranker fallback.

## 2. `InferenceExecutionProviderHierarchyContractV1`

### 2.1 Field-Level Contract Schema

| Field | Type | Normative Requirement |
| :--- | :--- | :--- |
| `contract_version` | `string` | MUST equal `"InferenceExecutionProviderHierarchyContractV1"`. |
| `ordered_ep_chain` | `list<EpProfile>` | Ordered preference list (e.g. `CUDA_FP16 -> DirectML_FP16 -> CoreML_FP16 -> CPU_FP32`). MUST terminate with a `CPU_*` profile (`CPU_FP32` or validated `CPU_QINT8`). |
| `allow_cpu_fp16_or_bf16` | `bool` | MUST be `false`. Running `FP16` or `BF16` kernels on CPU execution paths is strictly forbidden. |
| `directml_max_concurrent_runs_per_session` | `u32` | MUST equal `1`. DirectML sessions MUST serialize `Run()` calls via a per-session gate; concurrent entry MUST fail closed with `ERR_INF_BE_DML_CONCURRENCY_VIOLATION`. |
| `cpu_arena_extend_strategy` | `enum` | MUST equal `kSameAsRequested`. Default `SIZE_MAX` and `kNextPowerOfTwo` arena growth strategies are strictly forbidden. |
| `enable_arena_shrinkage_after_run` | `bool` | MUST be `true` for shared CPU allocators to release burst allocations after each inference run. |
| `cpu_arena_max_bytes` | `u64` | Hard upper bound on shared CPU memory arena: `512 MiB [TO_VALIDATE]`. Exceeding the cap MUST abort the call with `ERR_INF_BE_ARENA_CAP_EXCEEDED`. |
| `ep_circuit_breaker.failure_threshold` | `u32` | Consecutive EP init or runtime failures before opening the breaker (`3 [TO_VALIDATE]`). |
| `ep_circuit_breaker.cooldown_ms` | `u64` | Open-state cooldown duration before half-open probe: `60000 ms [TO_VALIDATE]`. |
| `graph_optimization_level` | `enum` | Deterministic ONNX Runtime graph optimization level pinned per EP profile (MUST NOT alter numeric drift compliance). |

### 2.2 Fallback Chain and Circuit-Breaker Semantics

1. **Zero-GPU Recall Guarantee**: Default Recall MUST NEVER require a GPU. If no accelerator is present, or if an accelerated EP fails initialization (`ERR_INF_BE_EP_INIT_FAILED`), fails startup numeric-drift validation (`ERR_INF_BE_NUMERIC_DRIFT_VIOLATION`), or trips its circuit breaker, the backend MUST deterministically fall through to the next entry in `ordered_ep_chain` until reaching the terminal `CPU_*` provider.
2. **Circuit-Breaker Transitions**: Each non-CPU EP maintains an independent 3-state circuit breaker (`CLOSED -> OPEN -> HALF_OPEN -> CLOSED`):
   - `CLOSED -> OPEN`: Triggered when consecutive initialization or execution failures reach `failure_threshold`.
   - `OPEN`: Calls immediately skip the tripped EP with zero blocking and route to the next EP in `ordered_ep_chain` until `cooldown_ms` (`60000 ms [TO_VALIDATE]`) elapses.
   - `OPEN -> HALF_OPEN`: After `cooldown_ms`, a single bounded probe executes; success resets to `CLOSED`, failure re-opens for another `cooldown_ms`.
3. **Total Exhaustion**: Only if every EP in `ordered_ep_chain`—including the terminal `CPU_*` provider—is unavailable may the backend return `ERR_INF_BE_EP_ALL_UNAVAILABLE`.

## 3. `EmbeddingNumericDriftAndArtifactPinContractV1`

### 3.1 Field-Level Contract Schema

| Field | Type | Normative Requirement |
| :--- | :--- | :--- |
| `contract_version` | `string` | MUST equal `"EmbeddingNumericDriftAndArtifactPinContractV1"`. |
| `embedding_space_id` | `string` | Authoritative vector-space identifier formatted as `<family>:<dim>:<norm>:<sha256_prefix16>` (lowercase 16-hex-char prefix of the canonical artifact manifest SHA-256). |
| `artifact_manifest` | `list<ArtifactDigest>` | Complete SHA-256 digest set jointly pinning: (1) ONNX model graph (`.onnx`), (2) external weight shards (`.onnx.data`, if present), (3) `tokenizer.json`, (4) `tokenizer_config.json`, and (5) pooling and prompt/instruction template config. |
| `golden_baseline_ep` | `enum` | MUST equal `CPU_FP32` (deterministic reference baseline). |
| `fp16_drift_bounds` | `DriftBounds` | `max_cosine_delta_p99 <= 1e-3 [TO_VALIDATE]`, `min_top10_jaccard >= 0.95 [TO_VALIDATE]`, `nan_or_inf_tolerance: 0`. |
| `qint8_drift_bounds` | `DriftBounds` | `max_cosine_delta_p99 <= 1.5e-2 [TO_VALIDATE]`, `min_top10_jaccard >= 0.90 [TO_VALIDATE]`, `nan_or_inf_tolerance: 0`. |
| `startup_hash_verification` | `enum` | MUST equal `FAIL_CLOSED_ON_MISMATCH`. |
| `query_space_guard` | `enum` | MUST equal `EXACT_SPACE_ID_MATCH`. |

### 3.2 Artifact Digest Pinning and Space-ID Isolation

1. **Canonical Manifest Hash**: At model load time, the backend MUST hash every file listed in `artifact_manifest` (model graph, external weights, `tokenizer.json`, `tokenizer_config.json`, and pooling/prompt template definition) in canonical lexicographical path order and compare each SHA-256 digest and the composite `sha256_prefix16` against the pinned manifest. Any missing file or single-byte tampering MUST fail closed at startup with `ERR_INF_BE_ARTIFACT_HASH_MISMATCH`.
2. **Vector-Space Boundary**: Every dense vector index partition MUST store its `embedding_space_id`. Before executing ANN search or writing derived embeddings, the runtime MUST verify `query.embedding_space_id == partition.embedding_space_id`. Any mismatch MUST fail closed with `ERR_INF_BE_SPACE_ID_MISMATCH` and MUST NOT mix vectors across spaces; model/tokenizer upgrades require a controlled index rebuild per `ADR-TEC-005`.
3. **Cross-Hardware Numeric Drift Verification (`I-22`)**: Against a fixed golden multilingual corpus evaluated on deterministic `CPU_FP32`, any candidate accelerated or quantized EP (`FP16`, `QINT8`) MUST satisfy its `max_cosine_delta_p99`, `min_top10_jaccard`, and `nan_or_inf_tolerance: 0` assertions. Any violation MUST reject that EP with `ERR_INF_BE_NUMERIC_DRIFT_VIOLATION` and fall back to the next compliant EP (`CPU_FP32`).

## 4. `RerankerBoundedLatencyAndFallbackContractV1`

### 4.1 Field-Level Contract Schema

| Field | Type | Normative Requirement |
| :--- | :--- | :--- |
| `contract_version` | `string` | MUST equal `"RerankerBoundedLatencyAndFallbackContractV1"`. |
| `max_candidates_cpu` | `u32` | Hard upper bound on Cross-Encoder candidates on CPU: `20 [TO_VALIDATE]`. |
| `max_candidates_gpu` | `u32` | Hard upper bound on Cross-Encoder candidates on GPU: `50 [TO_VALIDATE]`. |
| `max_pair_tokens` | `u32` | Hard token cap per `(query, candidate)` pair: `512 [TO_VALIDATE]`. Static padding to `8192` is strictly forbidden; dynamic per-micro-batch padding up to `<= max_pair_tokens` MUST be used. |
| `deadline_ms_gpu` | `u64` | End-to-end wall-clock rerank budget on GPU: `120 ms [TO_VALIDATE]`. |
| `deadline_ms_cpu` | `u64` | End-to-end wall-clock rerank budget on CPU: `250 ms [TO_VALIDATE]`. |
| `timeout_oom_policy` | `enum` | MUST equal `DISCARD_PARTIAL_AND_USE_FULL_RRF`. |
| `rrf_k` | `u32` | Deterministic Reciprocal Rank Fusion constant: `60`. |
| `tie_break_order` | `list<string>` | Deterministic total order: `["rrf_score DESC", "lexical_rank ASC", "dense_rank ASC", "memory_id ASC", "memory_version ASC"]`. |
| `rerank_disposition` | `enum` | Mandatory caller-visible status: `APPLIED_FULL`, `FALLBACK_RRF_TIMEOUT`, `FALLBACK_RRF_OOM_OR_ARENA_CAP`, or `SKIPPED_BY_POLICY`. |

### 4.2 Bounded Latency, Deterministic RRF Fallback, and Security Checkpoints

1. **No Partial Score Mixing**: If the Cross-Encoder exceeds `deadline_ms` (`ERR_INF_BE_RERANK_TIMEOUT`) or hits OOM / `cpu_arena_max_bytes` (`ERR_INF_BE_ARENA_CAP_EXCEEDED`), the runtime MUST execute `DISCARD_PARTIAL_AND_USE_FULL_RRF`: discard all partial Cross-Encoder logits, cancel in-flight scoring without blocking Recall, and return the complete candidate ranking computed by deterministic RRF:
   $$\text{RRF}(d) = \sum_{c \in C} \frac{1}{k + \text{rank}_c(d)}, \quad k = 60$$
   with ties broken strictly by `tie_break_order`.
2. **Explicit Disposition Reporting**: Every Recall response involving the rerank stage MUST expose `rerank_disposition` so upstream callers (`Owner G` / `Owner H`) and observability pipelines can distinguish full reranking (`APPLIED_FULL`) from timeout fallback (`FALLBACK_RRF_TIMEOUT`), memory/arena fallback (`FALLBACK_RRF_OOM_OR_ARENA_CAP`), or policy bypass (`SKIPPED_BY_POLICY`).
3. **Suppression & Authority Checkpoints (`retrieval-engine.md` §17)**: The Reranker MUST receive only pre-authorized, canonical-valid candidates. If `Owner I` `PermissionEpoch` or `Owner D` `ForgetFenceGeneration` / `ForgetFenceCursor` advances during reranking, in-flight scores MUST be discarded and candidates revalidated before handoff.

## 5. Explicit Error Code Taxonomy

| Error Code | Trigger Condition | Mandatory Handling |
| :--- | :--- | :--- |
| `ERR_INF_BE_EP_INIT_FAILED` | An ONNX Runtime EP fails session creation or provider registration. | Record failure in EP circuit breaker; deterministically fall back to next EP in `ordered_ep_chain` (terminating at `CPU_*`). |
| `ERR_INF_BE_EP_ALL_UNAVAILABLE` | Every EP in `ordered_ep_chain`, including terminal `CPU_*`, fails init or execution. | Fail closed for dense/rerank operation; surface typed error without crashing host process. |
| `ERR_INF_BE_ARENA_CAP_EXCEEDED` | Shared CPU allocator or inference buffer exceeds `cpu_arena_max_bytes` (`512 MiB [TO_VALIDATE]`). | Abort run, shrink arena; for Reranker, invoke `DISCARD_PARTIAL_AND_USE_FULL_RRF` with `FALLBACK_RRF_OOM_OR_ARENA_CAP`. |
| `ERR_INF_BE_NUMERIC_DRIFT_VIOLATION` | Candidate EP breaches `max_cosine_delta_p99`, `min_top10_jaccard`, or produces any NaN/Inf (`nan_or_inf_tolerance: 0`). | Reject EP from active chain; fall back to next compliant EP (`CPU_FP32`). |
| `ERR_INF_BE_ARTIFACT_HASH_MISMATCH` | SHA-256 mismatch or missing file in model, external weights, tokenizer, or pooling/prompt template manifest. | Fail closed at startup; refuse to load model or serve requests. |
| `ERR_INF_BE_SPACE_ID_MISMATCH` | Query `embedding_space_id` differs from target vector partition `embedding_space_id`. | Fail closed; forbid cross-space similarity search and flag partition for controlled rebuild. |
| `ERR_INF_BE_RERANK_TIMEOUT` | Cross-Encoder wall-clock duration exceeds `deadline_ms_gpu` or `deadline_ms_cpu`. | Cancel/discard partial logits; return full deterministic RRF (`k = 60`) with `FALLBACK_RRF_TIMEOUT`. |
| `ERR_INF_BE_DML_CONCURRENCY_VIOLATION` | Concurrent `Run()` attempted on a DirectML session (`max_concurrent_runs_per_session: 1`). | Fail closed at session concurrency gate before invoking ORT; serialize or trip DirectML breaker. |

## 6. Observability and Non-Disclosure

The inference backend MUST emit structured telemetry covering: active EP name, EP fallback transitions and circuit-breaker state, peak CPU arena bytes and post-run shrinkage events, `embedding_space_id`, `rerank_disposition` counters, and stage latency histograms. Per `05-memory-runtime/retrieval-engine.md` §15, ordinary logs and metrics MUST NEVER record raw query text, raw document payloads, or unauthorized candidate counts.

## 7. Falsifiable Conformance Verification Gates (`GATE-SR23-03-01..06`)

| Gate ID | Fault Injection / Test Scenario | Falsifiable Pass Criterion | Bound Invariants / Codes |
| :--- | :--- | :--- | :--- |
| `GATE-SR23-03-01` | Run Recall with no GPU present and with injected EP initialization failure on CUDA/DirectML/CoreML. | Backend deterministically falls back to `CPU_*`; Recall completes with zero functional interruption; `ERR_INF_BE_EP_INIT_FAILED` logged and breaker updated. | `ERR_INF_BE_EP_INIT_FAILED`, `retrieval-engine.md` L141 |
| `GATE-SR23-03-02` | Flip 1 byte in any pinned file (`.onnx`, external weights, `tokenizer.json`, `tokenizer_config.json`, or pooling/prompt template). | Startup verification fails closed immediately with `ERR_INF_BE_ARTIFACT_HASH_MISMATCH`; query with mismatched `embedding_space_id` returns `ERR_INF_BE_SPACE_ID_MISMATCH`. | `ERR_INF_BE_ARTIFACT_HASH_MISMATCH`, `ERR_INF_BE_SPACE_ID_MISMATCH` |
| `GATE-SR23-03-03` | Evaluate fixed golden corpus on candidate `FP16`/`QINT8` EP vs. deterministic `CPU_FP32` baseline; inject synthetic drift and NaN/Inf. | Compliant EP passes `max_cosine_delta_p99`, `min_top10_jaccard`, and `nan_or_inf_tolerance == 0`; injected breach triggers `ERR_INF_BE_NUMERIC_DRIFT_VIOLATION` and falls back. | `I-22`, `ERR_INF_BE_NUMERIC_DRIFT_VIOLATION` |
| `GATE-SR23-03-04` | Burst micro-batch stress test on shared CPU allocator plus concurrent `Run()` probe on DirectML session. | `kSameAsRequested` + `enable_arena_shrinkage_after_run: true` keeps peak memory `<= cpu_arena_max_bytes` (or returns `ERR_INF_BE_ARENA_CAP_EXCEEDED`); concurrent DirectML call returns `ERR_INF_BE_DML_CONCURRENCY_VIOLATION`. | `I-22`, `ERR_INF_BE_ARENA_CAP_EXCEEDED`, `ERR_INF_BE_DML_CONCURRENCY_VIOLATION` |
| `GATE-SR23-03-05` | Inject Reranker latency exceeding `deadline_ms` and simulated OOM/arena-cap exhaustion mid-batch. | Partial Cross-Encoder scores are discarded; Recall returns non-blocking full deterministic RRF (`k = 60` + `tie_break_order`) with exact `rerank_disposition` (`FALLBACK_RRF_TIMEOUT` / `FALLBACK_RRF_OOM_OR_ARENA_CAP`). | `ERR_INF_BE_RERANK_TIMEOUT`, `ERR_INF_BE_ARENA_CAP_EXCEEDED` |
| `GATE-SR23-03-06` | Run bilingual parity and source-revision pointer verification across canonical, `docs/en/`, and `docs/zh-CN/`. | `check_bilingual_docs.py` and `check_source_revision_pointers.py` pass 100% with exact blob SHA alignment. | `I-23`, `I-24` |

## 8. Primary External References

- ONNX Runtime Execution Providers: [Overview](https://onnxruntime.ai/docs/execution-providers/), [CUDA EP](https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html), [DirectML EP](https://onnxruntime.ai/docs/execution-providers/DirectML-ExecutionProvider.html), [CoreML EP](https://onnxruntime.ai/docs/execution-providers/CoreML-ExecutionProvider.html)
- ONNX Runtime Optimizations & Memory Arena API: [Graph Optimizations](https://onnxruntime.ai/docs/performance/model-optimizations/graph-optimizations.html), [Python/C++ API Summary](https://onnxruntime.ai/docs/api/python/api_summary.html)
- Sentence-Transformers Cross-Encoder Efficiency: [Cross-Encoder Usage & Efficiency](https://sbert.net/docs/cross_encoder/usage/efficiency.html)
- Hugging Face Embedding Quantization: [Binary & Scalar Embedding Quantization](https://huggingface.co/blog/embedding-quantization)
- Listwise Reranking Reference: [jina-reranker-v3: Last but Not Late Interaction for Listwise Document Reranking (arXiv:2509.25085)](https://arxiv.org/abs/2509.25085)
