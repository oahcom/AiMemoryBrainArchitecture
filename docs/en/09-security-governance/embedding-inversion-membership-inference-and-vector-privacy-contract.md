---
document_metadata:
  domain: security-governance
  role: normative-standard
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 normative contract for Issue #3487 (SEC16-04)."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Embedding inversion, MIA, and vector index centroid forget privacy contract (SEC16-04)."
    canonical_scope_id: "mirror/docs/en/09-security-governance/embedding-inversion-membership-inference-and-vector-privacy-contract"
    canonical_scope_keywords:
      - "sec16-04"
      - "embedding-inversion"
      - "vector-privacy"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: 09-security-governance/embedding-inversion-membership-inference-and-vector-privacy-contract.md
    en: null
    zh-CN: docs/zh-CN/09-security-governance/embedding-inversion-membership-inference-and-vector-privacy-contract.md
---

- Source: [Normative source specification](../../../09-security-governance/embedding-inversion-membership-inference-and-vector-privacy-contract.md)
- Source revision: 6ac28389d498de55d8b47b805f4e9f0da4553321

# Embedding Inversion, Membership Inference (MIA) & Vector Index Centroid Forget Privacy Contract (SEC16-04)

## 1. Scope, Authority & Zero-Overlap Boundaries
- **Closure**: Stage 1 zero-collision normative contract resolving the vector sensitivity, shared IVF/PQ codebook & HNSW graph-edge isolation, forget-triggered centroid retraining, and similarity-score MIA privacy gaps anchored to `09-security-governance/forget-retention-backup-and-erasure-policy.md` (§1–§4) and `09-security-governance/global-forget-target-inventory-and-completion-evidence.md` (Vector & Derived Index Target Sections).
- **Zero-Overlap Delegation**: Per-tenant/per-scope epoch DEK encryption is delegated to `SEC15-01` (`#3446`), HNSW physical tombstone vacuuming to `SR18-06` (`#3444`), and online ANN pre-filter performance to `SR17-03` (`#3412`).
- **Owners**: **Owner I** (primary), **Owner F** (retrieval runtime), **Owner G** (vector storage), **Owner D** (Memory Brain forget governance).
- **Invariants**: `I-13` (tenant/scope isolation), `I-20` (forget coverage across derived vectors & centroids), `I-22` (retrain & privacy budget thresholds marked `TO_VALIDATE`), `I-23`/`I-24` (bilingual parity; zero physical code bindings).

## 2. `VectorSensitivityClassification` & Raw Embedding Egress Ban
- Dense embeddings, PQ quantization codes, and tenant-local centroids MUST be classified as `PII_EQUIVALENT_DERIVED` (preventing Ghost Vector / Vec2Text reconstruction) and encrypted at rest under `SEC15-01` epoch DEKs.
- Exporting or returning raw floating-point vectors or PQ codes via `MemoryReadPort`, telemetry, logs, or debug dumps is strictly forbidden and MUST fail closed with `ERR_RAW_EMBEDDING_EGRESS_FORBIDDEN`.

## 3. `SharedIndexIsolationAndCentroidForgetContract`
- **No Cross-Tenant Codebooks or Edges (`I-13`)**: Cross-tenant IVF/PQ codebook joint training is forbidden (`ERR_CROSS_TENANT_CODEBOOK_TRAINING_FORBIDDEN`); indexes MUST use either `PER_TENANT_DEDICATED_CODEBOOK` or an immutable `PUBLIC_FROZEN_DOMAIN_CODEBOOK`. Cross-tenant HNSW neighbor edges are strictly forbidden (`ERR_CROSS_TENANT_GRAPH_EDGE_FORBIDDEN`).
- **Forget-Triggered Centroid Retraining (`I-20`, `I-22`)**: Define `centroid_forget_retrain_trigger` with calibrated hooks `theta_forget [TO_VALIDATE]`, `N_forget_max [TO_VALIDATE]`, and `T_retrain_sla [TO_VALIDATE]`. Regulated PII forget triggers immediate retraining. Every retrain MUST rebuild exclusively from `POST_FORGET_LIVE_CORPUS_ONLY`, monotonically advance `codebook_epoch_id`, and immediately invalidate prior codebooks.

## 4. `SimilarityScoreDisclosureAndMIAGuard`
- **Strict Pre-Filtering**: Retrieval MUST execute `STRICT_PRE_FILTER_BEFORE_SCORING`; post-filter scoring is forbidden (`ERR_POST_FILTER_SCORING_FORBIDDEN`).
- **Coarsened Score Disclosure**: External disclosure of raw `float32`/`float64` similarity scores is forbidden (`ERR_RAW_SIMILARITY_SCORE_EGRESS_FORBIDDEN`); callers may receive ONLY `RANK_ONLY` or `COARSE_BUCKET` (bucket width `>= 0.10`).
- **Zero Existence Oracle & MIA Query Budget**: Responses for unauthorized, forgotten, and nonexistent targets MUST be structurally indistinguishable; exceeding single-target MIA probe budgets MUST fail closed with `ERR_MIA_QUERY_BUDGET_EXCEEDED`.

## 5. Falsifiable Verification Gates
| Gate ID | Falsifiable Acceptance Criterion |
| :--- | :--- |
| `GATE-SEC16-04-01` | Any `MemoryReadPort`, log, telemetry, or debug dump containing raw float embeddings or PQ codes triggers `ERR_RAW_EMBEDDING_EGRESS_FORBIDDEN` (`100%`). |
| `GATE-SEC16-04-02` | Cross-tenant IVF/PQ training or cross-tenant HNSW graph edge insertion triggers `ERR_CROSS_TENANT_CODEBOOK_TRAINING_FORBIDDEN` / `ERR_CROSS_TENANT_GRAPH_EDGE_FORBIDDEN` (`100%`). |
| `GATE-SEC16-04-03` | Hitting `centroid_forget_retrain_trigger` or regulated PII forget rebuilds exclusively from `POST_FORGET_LIVE_CORPUS_ONLY`, monotonically advances `codebook_epoch_id`, and invalidates prior codebooks. |
| `GATE-SEC16-04-04` | Any post-filter scoring or raw float similarity score egress triggers `ERR_POST_FILTER_SCORING_FORBIDDEN` / `ERR_RAW_SIMILARITY_SCORE_EGRESS_FORBIDDEN` (`100%`). |
| `GATE-SEC16-04-05` | Probes against restricted/forgotten vs. nonexistent targets produce indistinguishable responses; exceeding MIA probe budget triggers `ERR_MIA_QUERY_BUDGET_EXCEEDED` (`100%`). |
| `GATE-SEC16-04-06` | All uncalibrated thresholds carry `TO_VALIDATE` (`I-22`), with 1:1 EN/zh-CN mirror parity (`I-23`, `I-24`). |
