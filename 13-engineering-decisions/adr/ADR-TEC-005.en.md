---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# ADR-TEC-005: Embedding, Reranker, and Multimodal Dual-Track Inference Backend Selection

- **Status**: `PROPOSED` (candidate only; pending independent Owner review and freeze sign-off; authoring implies neither approval nor implementation)
- **Related Issue**: `#3345` (CM13-05), `#3142`, `#1865`; register §6 (L224)
- **Chinese Counterpart**: [ADR-TEC-005：Embedding、Reranker 与多模态双轨推理后端选型](ADR-TEC-005.md)

## Context

Memory retrieval requires long-context multilingual representations, cross-modal retrieval for images and complex visual documents (PDFs/charts), predictable latency, and strict VRAM isolation when co-resident with local generative inference (`ADR-TEC-006`) inside a 12–16 GB VRAM edge envelope. ONNX Runtime's CUDA Execution Provider defaults to `gpu_mem_limit = SIZE_MAX` and `arena_extend_strategy = kNextPowerOfTwo`, which guarantees OOM contention with `llama.cpp` if left unbounded; meanwhile, large-scale real-document benchmarks (UniDoc-Bench) falsify the assumption of a single universal multimodal vector space.

## Decision

Establishes a three-tier local embedding/reranker backend hierarchy, mandatory VRAM isolation guardrails, a text+image (T+I) dual-track multimodal routing architecture, and explicit registration of Reranker as an additive acceptance scope.

### 1. Three-Tier Inference Backends and VRAM Isolation Contract (`Gate-CM13-05-B`)

| Tier | Backend | Platform Probing & Mandatory Configuration Bounds | Role |
|---|---|---|---|
| **Tier 1 (Default Primary)** | **ONNX Runtime** | Platform-ordered EP probing (CUDA -> CoreML / DirectML -> CPU); **MUST** explicitly configure `gpu_mem_limit <= 2.5 GB` (`<= 2.0 GB` on 12 GB VRAM profile, `<= 2.5 GB` on 16 GB VRAM profile; default `SIZE_MAX` strictly forbidden); **MUST** set `arena_extend_strategy = kSameAsRequested` (disabling `kNextPowerOfTwo`); DirectML capped at `opset <= 20` | Primary edge embedding, lightweight visual encoding, and reranking |
| **Tier 2 (Pure-Rust Fallback)** | **HuggingFace Candle** | Pure-Rust embedded inference with zero C++ runtime dependency, governed by identical `ModelProvider` memory and timeout budgets | Controlled degradation in C++-free or constrained build environments |
| **Tier 3 (Shared-Runtime Fallback)** | **`llama.cpp --embedding`** | Reuses the isolated `inference-worker` process and static VRAM budget from `ADR-TEC-006`; never exceeds VRAM cap | Last-resort local fallback when both ONNX and Candle are unavailable |

### 2. Multimodal T+I Dual-Track Routing Architecture

Grounded in UniDoc-Bench (70,000 real PDF pages showing T+I dual-track fusion at `68.4%` outperforms unified single-space multimodal retrieval at `64.1%` and text-only at `65.3%`), retrieval uses explicit dual-track routing:

1. **Text Primary Track:** Runs `Qwen3-Embedding-0.6B/4B` (32K context); all text and derived transcript/summary embeddings carry an immutable `EmbeddingSpaceDescriptor` (SR15-03 `#3337`).
2. **Image Cross-Modal Side Track (SigLIP):** Runs lightweight pairwise-sigmoid dual-encoder **SigLIP** via local ONNX for image-text alignment in an isolated vector space (never mixed with text-track inner products).
3. **On-Demand Visual Document Track (ColPali with Mandatory `>= 3x` Token Pooling):** For visually dense PDFs/charts, enables **ColPali** late-interaction retrieval on demand and **MUST enforce `>= 3x` token pooling** (cutting raw 257.5 KB/page storage by `66.7%` while preserving `97.8%` accuracy); unpooled blanket ColPali persistence is prohibited, and ColBERTv2 remains restricted to high-frequency core slices.

### 3. Reranker Additive Acceptance Scope (`decision-register.md` L224 Alignment)

- Because the original technology blueprint omitted a standalone Reranker, `Qwen3-Reranker-0.6B` / `BGE-Reranker-v2-M3` is explicitly registered as an **Additive Acceptance Scope**.
- Freeze sign-off requires an empirical **NDCG@10 gain and latency overhead benchmark report** on target hardware (`decision-register.md` L224 row alignment deferred until after PR `#3379` merges for zero file collision).

## Considered Options

- **Rejected:** Single universal multimodal vector space (lower accuracy on UniDoc-Bench and brittle cross-modal calibration).
- **Rejected:** Leaving ONNX CUDA EP at default `gpu_mem_limit = SIZE_MAX` / `kNextPowerOfTwo` (deterministic OOM contention with `llama.cpp`).
- **Rejected:** Blanket unpooled ColPali or ColBERTv2 multi-vector indexing (excessive memory/storage bloat).
- **Rejected:** Cloud-only proprietary embedding APIs (violates Local-First offline requirement and `I-13` privacy boundary).

## Consequences

- Model versions, dimensionality, and normalization metadata are pinned to vector indexes and upgrades trigger controlled dual-space migration (SR15-03); the runtime inference boundary is the `ModelProvider` port defined in `ADR-TEC-009` (`I-03` model-agnostic).
- All multimodal raw blobs and derived text/visual embeddings remain subject to `I-12` (untrusted data) and `I-20` (cascade forget with zero logical exposure window B4; see `02-domain-model/multimodal-asset-envelope-and-cross-modal-anchor-forget-contract.md` §3.5.1/§3.6.1).
- Strictly adheres to the existing 24 invariants (`I-01`–`I-24`) (strictly within the frozen 24 invariants).

## Assumptions

- Compatible ONNX artifacts exist for target models, and CI static checks verify that ONNX EP `gpu_mem_limit` is explicitly bounded and never left at `SIZE_MAX` (`Gate-CM13-05-B`).
- When GPU acceleration is absent, inference degrades cleanly to CPU ONNX, Tier 2 Candle, or Tier 3 `llama.cpp --embedding`.

## References

- [ONNX Runtime Execution Providers & CUDA EP Docs](https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html)
- [HuggingFace Candle](https://github.com/huggingface/candle)
- [Faysse et al. (2024), ColPali (arXiv:2407.01449)](https://arxiv.org/html/2407.01449v5)
- [Zhai et al. (ICCV '23 Oral), SigLIP (arXiv:2303.15343)](https://arxiv.org/abs/2303.15343)
- [UniDoc-Bench (arXiv:2510.03663)](https://arxiv.org/html/2510.03663v2)
- `13-engineering-decisions/adr/ADR-TEC-006.md` (Co-Resident 12–16 GB VRAM Budget)
- `02-domain-model/multimodal-asset-envelope-and-cross-modal-anchor-forget-contract.md` (§3.5.1/§3.6.1 Multimodal Envelope & `I-20` Cascade Forget)
