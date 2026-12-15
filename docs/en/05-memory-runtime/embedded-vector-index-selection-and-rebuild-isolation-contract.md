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

# Embedded Vector Index Dual-Tier Selection, Quantization Recall Floor, and Crash-Safe Rebuild Isolation Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/embedded-vector-index-selection-and-rebuild-isolation-contract.md](../../../05-memory-runtime/embedded-vector-index-selection-and-rebuild-isolation-contract.md)
- Source revision: 60a146d0261a2e0850e59440687c906d8b53a31e

## 1. Scope and Non-Overlap Authority

This Stage 1 standalone normative contract specifies `Wave SR23-02` (`I-13`, `I-20`, `I-22`, `I-23`, `I-24`) by defining Phase-1 dual-tier embedded vector backend selection (`sqlite-vec` exact-scan tier vs `USearch` HNSW memory-mapped projection tier), two-stage quantization rescoring recall floors, and crash-safe rebuild isolation. Stage 1 does not modify or claim to close `ADR-TEC-004` in `13-engineering-decisions/decision-register.md` or `05-memory-runtime/retrieval-engine.md` §18 (Dependencies and Open Questions); closing pointers and minimal back-links in those baseline documents remain deferred to Stage 2. Scoped ANN pre-filter routing is delegated to `SR17-03 (#3412)`, cross-model shadow backfill to `SR18-03 (#3441)`, and tombstone vacuum to `SR18-06 (#3444)`. Planned Stage-2 anchors: `13-engineering-decisions/decision-register.md` and `05-memory-runtime/retrieval-engine.md`.

## 2. `EmbeddedVectorBackendSelectionProfileV1` and `VectorQuantizationAndRecallFloorContractV1`

1. SQLite main WAL is the sole authoritative `f32` Source of Truth (SoT): Tier-0 `SQLITE_VEC_EXACT` (transaction-consistent exact tier) and Tier-1 `USEARCH_HNSW_MMAP` (disposable, rebuildable projection tier).
2. Hysteresis promotion/demotion thresholds (all `[TO_VALIDATE]`): promote to Tier-1 (`USEARCH_HNSW_MMAP`) when `vectors >= 50000` OR `f32_bytes >= 150 MB` OR `p99_latency_ms > 25`; demote when `< 35000`; lock to `SQLITE_VEC_EXACT` whenever available device RAM `< 512 MB`.
3. Supported quantization modes: `F32_EXACT`, `F16_NATIVE` (requires native SIMD capability), `I8_SCALAR` (mandatory `3.0x` oversampling), and `B1_BINARY` (mandatory `8.0x` oversampling). `I8_SCALAR` and `B1_BINARY` MUST perform exact cosine reranking against canonical SQLite `f32` vectors.
4. Recall floors (`[TO_VALIDATE]`): general `recall@10 >= 0.96`, long-tail exact `>= 0.92`, `max_ndcg_at_10_drop <= 0.03`.

## 3. `VectorIndexCrashSafeRebuildIsolationContractV1` and Error Codes

1. Track `index_watermark_lsn` vs `sqlite_head_lsn` (`max_delta_lag_ops: 2048 [TO_VALIDATE]`). Aligned with `05-memory-runtime/retrieval-engine.md` §6 (`Scope-before-Candidate — INT-P0-02`), trusted `I-13` `Scope` predicates MUST be enforced inside each candidate-producing backend (`SQLITE_VEC_EXACT`, `USEARCH_HNSW_MMAP`, and the SQLite delta exact-scan path) before candidate emission; global ANN top-K followed by post-ANN filtering is prohibited (backends MUST NOT silently post-filter; if pre-filtering cannot be guaranteed, fall back to physically partitioned per-scope indexes or scoped exact scan). Queries MUST run `ANN_TOP_K_UNION_SQLITE_DELTA_EXACT` and revalidate `ForgetFence` (`I-20`) and `Scope` / `PermissionEpoch` (`I-13`) at the terminal boundary.
2. Rebuilds write to `.staging -> fsync -> atomic rename -> parent directory fsync` under hard background limits (`min(2, 25% cores)`, `256 MB` RSS, `32 MB/s` I/O, foreground P99 guard `30 ms`, all `[TO_VALIDATE]`).
3. Error codes: `ERR_VEC_IDX_WATERMARK_DIVERGED`, `ERR_VEC_IDX_MMAP_CORRUPTED`, `ERR_VEC_IDX_RECALL_FLOOR_BREACHED`, `ERR_VEC_IDX_QUANT_UNSUPPORTED`, `ERR_VEC_IDX_REBUILD_BUDGET_EXCEEDED`, `ERR_VEC_IDX_BACKEND_PROMOTION_FAILED`.

## 4. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SR23-02-01` | Dual-tier hysteresis promotion/demotion state machine (`SQLITE_VEC_EXACT` <-> `USEARCH_HNSW_MMAP`) and `< 512 MB` fallback to `SQLITE_VEC_EXACT` verified. |
| `GATE-SR23-02-02` | Quantized two-stage exact cosine reranking against canonical SQLite `f32` meets recall floors and NDCG degradation bounds (`I-22`). |
| `GATE-SR23-02-03` | `mmap` truncation/corruption returns `ERR_VEC_IDX_MMAP_CORRUPTED` and rebuilds losslessly from the canonical SQLite main WAL `f32` SoT. |
| `GATE-SR23-02-04` | In-backend `I-13` `Scope` enforcement (zero post-ANN filtering leaks) plus concurrent `delta_lag` and `ForgetFence` commits yield `0` missed recalls and `0` forgotten leaks (`I-13`, `I-20`). |
| `GATE-SR23-02-05` | Background rebuild stress test enforces CPU/RSS/I/O caps without breaching foreground P99 guard. |
| `GATE-SR23-02-06` | `I-23`/`I-24` bilingual parity passes 100%. |
