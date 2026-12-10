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

# ADR-TEC-006: Local Generative, Structured Extraction, and 12–16 GB VRAM Scheduling Contract

- **Status**: `PROPOSED` (candidate only; pending independent Owner review and freeze sign-off; authoring implies neither approval nor implementation)
- **Related Issue**: `#3345` (CM13-05), `#3142`, `#1865`; register §6 (L225); closes `system-architecture-specification.md` L206 open question #5
- **Chinese Counterpart**: [ADR-TEC-006：本地生成、结构化抽取与 12–16 GB VRAM 调度契约](ADR-TEC-006.md)

## Context

Structured extraction (entities, claims, evidence) in memory compilation requires strict schema adherence within a 12–16 GB VRAM edge envelope while safely co-existing with the embedding/reranker backend (`ADR-TEC-005`). A blanket "Q4" label causes structured-output collapse on smaller models; `llama.cpp`'s JSON Schema -> GBNF converter silently skips unsupported JSON Schema constructs (such as combining `properties` with `anyOf`/`oneOf`, or nested `$ref`); and production stability requires isolated worker processes, four-level degradation, and a strict cloud-overflow privacy fence for restricted scopes.

## Decision

Edge inference (12–16 GB VRAM) runs `llama.cpp + GBNF` inside an isolated `inference-worker` process, while cloud fallback uses `vLLM + XGrammar/llguidance` (strictly for policy-permitted unrestricted scopes), governed by four hard contracts:

### 1. AIMBA-GBNF-Safe JSON Schema Subset (`Gate-CM13-05-B`)

Every structured extraction schema executed via local `llama.cpp` GBNF constrained decoding **MUST fall 100% within the AIMBA-GBNF-Safe subset** to guarantee zero silently skipped constraints:
- **Prohibit** combining `properties` with `anyOf` or `oneOf` on the same schema object;
- **Prohibit** nested or recursive `$ref` (all shared sub-schemas MUST be statically flattened at compile time);
- **Prohibit** `prefixItems` and `patternProperties`;
- CI static gate `Gate-CM13-05-B` MUST reject any extraction schema containing unsupported constructs (fail-closed).

### 2. Per-Scale Quantization Precision Hard Floor (`Gate-CM13-05-B`)

| Model Scale Tier | Minimum Allowed Quantization | Compliance & Admission Gate |
|---|---|---|
| **8B–14B models** | `Q4_K_M` | Empirical JSON schema compliance `>= 99.5%` on target hardware |
| **`<= 4B` compact models** | `Q5_K_M` / `Q8_0` | Prevents low-bit structured-field degradation |
| **Globally Prohibited** | **`<= Q3_*` (forbidden)** | CI and runtime config loaders MUST reject 100% of `<= Q3_*` configurations |

- `Qwen3-30B-A3B` is not eligible for full-GPU residency in 12–16 GB VRAM and requires CPU/RAM hybrid offload (higher host RAM and latency) or `>= 24 GB` VRAM.

### 3. Static 12–16 GB VRAM Budget and GPU Scheduling Table (Closes `decision-register.md` L225 & `system-architecture-specification.md` L206 #5)

| VRAM Profile | ONNX Runtime Budget (`ADR-TEC-005`) | `llama.cpp` Extraction Budget (incl. KV Cache) | OS / Display Headroom | Isolation Rule |
|---|---|---|---|---|
| **12 GB VRAM** | `<= 2.0 GB` (`kSameAsRequested`) | `Qwen3-8B` (`>= Q4_K_M`) `<= 8.0 GB` | `>= 2.0 GB` | Hard static cap; dynamic preemption and default `SIZE_MAX` prohibited |
| **16 GB VRAM** | `<= 2.5 GB` (`kSameAsRequested`) | `Qwen3-14B` (`>= Q4_K_M`, bounded KV cache) `<= 12.0 GB` | `>= 1.5 GB` | Hard static cap; batched compilation stays strictly off the durable ingestion critical path |

### 4. Isolated `inference-worker` Process, Four-Level Degradation, and `LOCAL_ONLY` Privacy Fence (`Gate-CM13-05-C`)

1. **Process Isolation & Zero Main-Process Crash:** All local model loading and inference MUST execute inside an isolated OS process (`inference-worker`). An `inference-worker` OOM or crash MUST NEVER crash the main Brain process and MUST trip the circuit breaker into controlled degradation.
2. **Four-Level Degradation to `Deterministic-IR-Only` (`0` Dropped Events):**
   - `L0_FULL_LOCAL` (full GPU extraction) -> `L1_THROTTLED_BATCH` (throttled micro-batch) -> `L2_CPU_LIGHT_ENCODER` (CPU-only light encoder) -> `L3_DETERMINISTIC_IR_ONLY` (zero-model deterministic rule extraction preserving unresolved fields with **0 dropped events**, aligned with `04-memory-compiler/extraction-and-normalization.md` §7.2).
3. **Restricted-Scope `LOCAL_ONLY` Cloud Privacy Fence (`I-13`):**
   - Restricted/sensitive scopes default strictly to `LOCAL_ONLY`; **silent overflow to cloud inference (vLLM / external APIs) is strictly prohibited**.
   - When local inference is unavailable, restricted scopes MUST fail closed or degrade to `Deterministic-IR-Only` with `0` cloud egress.

## Considered Options

- **Rejected:** Unconstrained free-text parsing (high parse-failure and hallucinated-field injection risk).
- **Rejected:** `<= Q3_*` ultra-low-bit quantization to save VRAM (severe structured extraction compliance collapse).
- **Rejected:** In-process inference without VRAM caps (a single OOM takes down the entire memory core).
- **Rejected:** Silent cloud fallback on local unavailability (violates `I-13` scope privacy boundary).

## Consequences

- Extracted items remain unverified candidates and never bypass Compiler Stage I deterministic validation or authorization/forget gates (`I-06`, `I-12`); runtime inference flows through the `ModelProvider` port in `ADR-TEC-009` (`I-03`).
- Register and specification index updates (`decision-register.md` L225, `system-architecture-specification.md` L206 #5) are deferred until after PRs `#3379` and `#3359` merge to guarantee zero file collision.
- Strictly adheres to the existing 24 invariants (`I-01`–`I-24`) (strictly within the frozen 24 invariants).

## Assumptions

- Edge feasibility MUST be validated on target hardware by measuring total memory use for model weights, KV cache, and runtime overhead alongside latency and `>= 99.5%` JSON compliance benchmarks; both are prerequisites for Owner approval.

## References

- [`llama.cpp` Official GBNF Grammar Guide](https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md)
- [ONNX Runtime Execution Providers & CUDA EP Docs](https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html)
- `13-engineering-decisions/adr/ADR-TEC-005.md` (Co-Resident ONNX `gpu_mem_limit` Isolation)
- `04-memory-compiler/extraction-and-normalization.md` (§7.2 Local-GPU Degradation State Machine)
