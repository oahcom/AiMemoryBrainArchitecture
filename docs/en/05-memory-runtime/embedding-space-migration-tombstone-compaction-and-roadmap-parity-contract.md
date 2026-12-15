---
document_metadata:
  domain: memory-runtime
  role: normative-standard
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Under-Review
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Pending-Reapproval
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/embedding-space-migration-tombstone-compaction-and-roadmap-parity-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/embedding-space-migration-tombstone-compaction-and-roadmap-parity-contract.md"
---

- Source: [Normative source specification](../../../05-memory-runtime/embedding-space-migration-tombstone-compaction-and-roadmap-parity-contract.md)
- Source revision: afea1b16a02a5e374764c11027ecdf1ccc6629ff

# Embedding Space Migration, Dual-Space Deduplication, Tombstone Compaction & Roadmap Parity Contract (SR11-04)

## 1. Scope, Authority & Zero-Collision Boundaries
- **Closure**: Stage 1 zero-collision normative addendum closing Wave 11-B (`SR11-04`) retrieval evolution and index degradation gaps for `05-memory-runtime/retrieval-engine.md` (§5, §8, §11, §12) and bilingual roadmap parity gaps in `ARCHITECTURE_ROADMAP.md` (`### 1.4` `FC-1..FC-4` and `13-engineering-decisions/adr/` navigation).
- **Deferred Stage 2 Backlinks**: Post-merge index backlinks will connect `05-memory-runtime/retrieval-engine.md` and `ARCHITECTURE_ROADMAP.md` (adding Chinese `### 1.4 A1-1 故障关闭权威规则` `FC-1..FC-4` after `### 1.3` and adding `13-engineering-decisions/adr/` alongside `14-ai-development/adr/`).
- **Owners**: **Owner F** (Memory Runtime, primary); **Owner G** (Storage / Context), **Owner D** (Memory Brain / ForgetFence), **Owner A** (System Architecture).
- **Invariants**: `I-01`, `I-13`, `I-16`, `I-20`, `I-22` (thresholds subject to benchmark calibration), `I-23`, `I-24`.

## 2. `EmbeddingSpaceSpec` & Atomic `alias_epoch` Cutover
- **Mandatory Specification**: Every vector index partition MUST declare an immutable `EmbeddingSpaceSpec` containing `embedding_space_id`, `model_digest`, `dimension`, `distance_metric`, and monotonically increasing `alias_epoch`.
- **Dual-Space Parallel Retrieval & Deduplication**: During blue/green or dual-space migration across old and new embedding models, candidate sets MUST be deduplicated by `(memory_id, memory_version_id)` before final ranking. Raw cosine similarities across distinct `EmbeddingSpaceSpec` spaces MUST NOT be summed directly; fusion MUST use Reciprocal Rank Fusion (RRF) or calibrated quantile fusion.
- **Query Cache Key Binding (§12)**: Retrieval query cache keys MUST include `alias_epoch` alongside tenant/scope and fence parameters so that an atomic `alias_epoch` cutover yields `0%` stale-space cache hits.

## 3. Background Re-Embedding Backfill & `ForgetFence` Admission
- **Insert-Only `revision_guard`**: Background re-embedding workers writing into a target `EmbeddingSpaceSpec` MUST execute insert-only writes guarded by `revision_guard` so stale backfill tasks cannot overwrite newer revisions.
- **Atomic `ForgetFence` Publication Gate (`I-20`)**: Local `ForgetFence` pre-checks are defense-in-depth only and MUST NOT be used as a check-then-write publication gate. Backfill vectors MUST remain private/staged until committed at a single atomic/linearizable visibility boundary via Owner D's `PublishDerivedIfFenceCurrent` semantic primitive, which validates the complete dependency set, active work/attempt identity, latest applicable `ForgetFence`, and Owner I's current `PermissionEpoch` atomically with visibility; any stale/fenced, revoked, or ambiguous outcome MUST fail closed (dropped/quarantined and never materialized as visible in the target space).

## 4. HNSW/ANN `tombstone_ratio` Tiered Compaction
- **Tiered Thresholds**: Vector index segments MUST continuously track `tombstone_ratio = deleted_nodes / total_nodes` and enforce three deterministic compaction tiers:
  - `tombstone_ratio >= 0.15`: trigger background mild segment merge.
  - `tombstone_ratio >= 0.20`: trigger mandatory segment rewrite to prevent HNSW reachability collapse (3–4% unreachable nodes after heavy delete/update churn).
  - `tombstone_ratio >= 0.35`: mark the retrieval channel `degraded` and throttle incoming writes until compaction restores `tombstone_ratio < 0.20`.

## 5. `ARCHITECTURE_ROADMAP.md` Bilingual Parity Specification
- **Missing Chinese `### 1.4` Closure (`I-23`/`I-24`)**: The Chinese roadmap section MUST mirror the English `### 1.4 A1-1 Fail-closed authority rules` (`FC-1..FC-4`) immediately after `### 1.3 架构演进` and before `## 2. 战略架构支柱`, preserving all four fail-closed authority rules verbatim in semantic parity.
- **ADR Navigation Completeness**: Both English and Chinese ADR index pointers MUST reference `13-engineering-decisions/adr/` alongside `14-ai-development/adr/`.

## 6. Falsifiable CI Verification Gates
- `CI-SR11-04-DUAL-SPACE-DEDUP`: Simulate parallel recall across old and new `EmbeddingSpaceSpec` instances for the same `(memory_id, memory_version_id)`; assert zero duplicate entries in fused output, RRF/quantile fusion without raw cosine addition, and `0%` old-cache hit rate after `alias_epoch` cutover.
- `CI-SR11-04-TOMBSTONE-COMPACT`: Simulate 3,000 deletion rounds pushing `tombstone_ratio` past `0.20`; assert automatic mandatory segment rewrite triggers and recall degradation remains `< 1%`.
- `CI-SR11-04-ROADMAP-PARITY`: Verify `ARCHITECTURE_ROADMAP.md` Stage 2 parity includes `FC-1..FC-4` and `13-engineering-decisions/adr/` in both English and Chinese sections, and verify EN/zh-CN mirror parity (`I-23`/`I-24`).
