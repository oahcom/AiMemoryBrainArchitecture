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

- **Status**: `PROPOSED` (candidate only; pending independent Owner review and freeze sign-off; authoring implies neither approval nor implementation)
- **Related Issue**: `#3142`, `#1865`; register §6

## Context

Structured extraction (entities, claims, evidence) in memory compilation requires strict schema adherence within a 12–16GB VRAM edge envelope.

## Decision

Edge (12–16GB VRAM) uses llama.cpp + GBNF: Qwen3-8B (Q4) can be fully GPU-resident at 12GB+ VRAM; Qwen3-14B requires 16GB+ VRAM, Q4 quantization, and bounded KV cache. Qwen3-30B-A3B is not fully GPU-resident in 12–16GB and requires CPU/RAM offload (higher host-RAM use and latency) or >=24GB VRAM; cloud uses vLLM + XGrammar/llguidance.

## Considered Options

- **Rejected:** Unconstrained free-text parsing (high parse-failure and hallucinated-field risk); >24GB VRAM minimum edge requirement.

## Consequences

Extracted items remain unverified candidates and never bypass compiler validation or policy gates; the runtime inference boundary is the `ModelProvider` port defined in ADR-TEC-009.

## Assumptions

Edge feasibility MUST be validated on target hardware by measuring total memory use for model weights, KV cache, and runtime overhead and completing latency benchmarks; both are prerequisites for Owner approval.
