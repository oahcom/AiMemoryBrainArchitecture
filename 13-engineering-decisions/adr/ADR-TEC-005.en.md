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

# ADR-TEC-005: Embedding and Reranker Inference Backend Selection

- **Status**: `PROPOSED` (Candidate 2026 selection baseline pending independent Owner review and freeze sign-off; authoring this record does not constitute approval or runtime implementation)
- **Related Issue**: `#3142` (Refs `#1865`, `13-engineering-decisions/decision-register.en.md` §6)

## Context

Memory retrieval requires long-context multilingual representations, predictable latency, and cross-platform CPU/GPU edge deployment without tight Python runtime coupling.

## Decision

Edge/local inference uses ONNX Runtime running Qwen3-Embedding-0.6B/4B (32K context) + Qwen3-Reranker-0.6B / BGE-Reranker-v2-M3; ColBERTv2 is restricted to high-frequency core slices.

## Considered Options

- **Selected:** ONNX Runtime + `Qwen3-Embedding-0.6B/4B` (32K) + `Qwen3-Reranker-0.6B` / `BGE-Reranker-v2-M3`; `ColBERTv2` restricted to hot core slices.
- **Rejected:** Blanket ColBERTv2 multi-vector indexing (excessive memory/storage bloat); cloud-only proprietary embedding APIs (violates Local-First offline requirement).

## Consequences

Model version metadata is pinned to vector indexes so upgrades trigger controlled re-indexing; inference backends stay isolated behind the `ModelProvider` port.

## Assumptions

Compatible ONNX artifacts exist for target models; CPU ONNX fallback remains available when GPU acceleration is absent.
