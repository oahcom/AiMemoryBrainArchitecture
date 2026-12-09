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

# ADR-TEC-006: Local Generative and Structured Extraction Inference Selection

- **Status**: `PROPOSED` (Candidate 2026 selection baseline pending independent Owner review and freeze sign-off; authoring this record does not constitute approval or runtime implementation)
- **Related Issue**: `#3142` (Refs `#1865`, `13-engineering-decisions/decision-register.en.md` §6)

## Context

Structured extraction (entities, claims, evidence) in memory compilation requires strict schema adherence within a 12–16GB VRAM edge envelope.

## Decision

Edge (12–16GB VRAM) uses llama.cpp (GBNF grammar-constrained decoding): Qwen3-8B is a fully GPU-resident profile at 12GB+ VRAM; Qwen3-14B is fully GPU-resident only at 16GB+ VRAM with Q4 quantization and a bounded KV cache. Qwen3-30B-A3B is not a fully GPU-resident 12–16GB profile and requires either CPU/RAM hybrid offloading (with higher host-RAM use and latency trade-offs) or a >=24GB VRAM tier; cloud uses vLLM (XGrammar / llguidance).

## Considered Options

- **Selected (Edge):** `llama.cpp` + GBNF grammar constraints + `Qwen3-14B` / `Qwen3-30B-A3B` / `Qwen3-8B (Q4)`.
- **Selected (Cloud):** `vLLM` + `XGrammar` / `llguidance` constrained decoding.
- **Rejected:** Unconstrained free-text parsing (high parse-failure and hallucinated-field risk); >24GB VRAM minimum edge requirement.

## Consequences

Grammar constraints sharply reduce malformed extraction output, yet extracted items remain unverified candidates and never bypass compiler validation or policy gates.

## Assumptions

Edge feasibility MUST be validated on target hardware by measuring total memory use for model weights, KV cache, and runtime overhead and completing latency benchmarks; both are prerequisites for Owner approval. Cloud vLLM and edge llama.cpp share the same `ModelProvider` abstraction.
