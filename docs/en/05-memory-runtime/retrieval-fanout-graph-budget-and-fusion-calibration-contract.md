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
    canonical_scope: "Memory Runtime normative contract: retrieval-fanout-graph-budget-and-fusion-calibration-contract"
    canonical_scope_id: "memory-runtime/retrieval-fanout-graph-budget-and-fusion-calibration-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "retrieval-fanout-graph-budget-and-fusion-calibration-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/retrieval-fanout-graph-budget-and-fusion-calibration-contract.md"
---

# Retrieval Fanout, Graph Expansion Budget, and Fusion Calibration Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/retrieval-fanout-graph-budget-and-fusion-calibration-contract.md](../../../05-memory-runtime/retrieval-fanout-graph-budget-and-fusion-calibration-contract.md)
- Source revision: 23bbe75bc4e80a5fc868ac96bd1333b4bef3929d

## 1. Scope and Normative Authority

This normative contract resolves `SR19-04` by defining version-safe multi-channel deduplication with `ConflictSet` preservation, an eight-dimensional `RetrievalBudgetEnvelope`, deterministic super-node pruning, and gated fusion calibration. Planned Stage-2 back-link anchor: `05-memory-runtime/retrieval-engine.md` (L112, L141, L166).

## 2. Version-Safe Deduplication and `ConflictSet` Reservation (`I-14`)

1. Multi-channel candidate merging MUST deduplicate by the 3-tuple `(memory_id, memory_version_id, artifact_kind)` while accumulating provenance in `hit_channels`; distinct versions or conflicting claims MUST NOT be collapsed by bare `memory_id`.
2. At least `15%` of the final candidate/reranker budget MUST be reserved as a dedicated `ConflictSet` slot so contradictory evidence is preserved rather than crowded out by top-scoring homogeneous hits.
3. If conflicting candidates exceed the `15%` reservation, the response MUST emit a structured `conflict_truncated` warning without silent omission.

## 3. Eight-Dimensional `RetrievalBudgetEnvelope` and Super-Node Pruning (`I-22`)

| Budget Dimension | `Standard` Profile | `Deep` Profile |
| :--- | :--- | :--- |
| `max_channels` | `4` | `6` |
| `per_channel_k` | `50` | `200` |
| `total_candidate_buffer` | `200` | `800` |
| `graph_max_depth` | `2` | `3` |
| `graph_max_fanout_per_hop` | `24` | `64` |
| `canonical_revalidation_cap` | `64` | `160` |
| `evidence_max_bytes` | `64 KiB` | `256 KiB` |
| `reranker_input_cap` | `32` | `64` |

- **Super-Node Pruning (`D_super = 128`)**: When any graph node degree exceeds `D_super = 128`, expansion MUST deterministically allocate `75%` of hop fanout by edge/target relevance score and `25%` by `relation_type` round-robin, breaking all ties lexicographically by stable edge/node ID.

## 4. Fusion Baseline and Calibrated Upgrade Gates

1. `RRF_V1` (`k = 60`, `0` hot-path LLM calls) is the mandatory default fusion algorithm.
2. Direct raw linear summation of uncalibrated BM25 and cosine similarity scores is strictly prohibited.
3. Promoting `CALIBRATED_CC_V1` (TM2C2 or DBSF) requires passing all five offline holdout gates:
   - `NDCG@10 >= +1.5%` (`p < 0.01`);
   - `0` single-channel rank inversions;
   - `Recall@20` regression `<= 0.5%`;
   - `ConflictSet` preservation `= 100%`;
   - Fusion P99 CPU latency delta `<= +1.0 ms`.
4. Any online calibration drift, NaN/Inf score, or gate violation MUST trigger automatic fallback to `RRF_V1`.

## 5. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SR19-04-01` | Deduplication keys on `(memory_id, memory_version_id, artifact_kind)` with `hit_channels` provenance and never collapses distinct versions. |
| `GATE-SR19-04-02` | `ConflictSet` preserves dedicated `15%` budget and emits `conflict_truncated` when overflow occurs (`I-14`). |
| `GATE-SR19-04-03` | `Standard` and `Deep` profiles strictly enforce all 8 `RetrievalBudgetEnvelope` dimensions. |
| `GATE-SR19-04-04` | Nodes with degree `> D_super (128)` prune deterministically via `75%` relevance + `25%` `relation_type` round-robin with lexicographic tie-breaking. |
| `GATE-SR19-04-05` | `RRF_V1` (`k = 60`, `0` hot-path LLM) is default; raw BM25+cosine summation is rejected. |
| `GATE-SR19-04-06` | `CALIBRATED_CC_V1` promotion passes all 5 offline holdout gates and auto-falls back to `RRF_V1` on runtime anomaly. |
