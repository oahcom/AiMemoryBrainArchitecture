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
---

# ADR-TEC-004: Vector Index, Hybrid Retrieval, and Temporal Graph Architecture

- Source revision: d304a0985ba4b08e2679a67fc5dfdda7f34fa9e5
- **Status**: `PROPOSED` (candidate only; pending independent Owner review and freeze sign-off; authoring implies neither approval nor implementation)
- **Related Issue**: `#3374` (SR16-02), `#3337` (SR15-03), `#3142`, `#1865`; register §6 ; **Chinese Counterpart**: [ADR-TEC-004：向量索引、混合检索与时序图谱架构](ADR-TEC-004.md)

## Context

Architecture must balance lightweight local hybrid retrieval with scalable cloud bitemporal graph association while prohibiting unmaintained graph engines (such as KuzuDB), bounding recursive graph traversals against query explosion, preventing recall cliffs or watermark usurpation during backend cutovers, and eliminating indirect inference leakage through forgotten nodes in multi-hop Personalized PageRank (PPR).

## Decision

**Archived read-only KuzuDB is permanently prohibited** (archived read-only 2025-10-10, zero maintenance). Lexical retrieval follows `ADR-TEC-003`; vector retrieval uses three-tier routing with a four-stage cutover state machine; temporal graph retrieval uses bounded SQLite bitemporal recursive CTEs in Phase 1 and Graphiti + HippoRAG 2 PPR ($d = 0.5$) with weighted RRF ($k = 60$) in Phase 2+, guarded by a two-layer non-bypassable `ForgetFence` / `PermissionEpoch` gate.
### 1. Three-Tier Vector Routing Boundaries and `usearch` Reconciliation (`VRT-G02`)
| Tier | Target Engine | Capacity & Dimensionality Bounds | Indexing Strategy & Role |
|---|---|---|---|
| **Tier 1 (Local Lightweight)** | `sqlite-vec` | `<= 100,000` vectors; tightened to `<= 50,000` vectors when dimension `>= 1536d` | Co-located with SQLite; Phase 1 canonical local default (supersedes the historical `usearch` candidate mention in `decision-register.md` L223; register row alignment deferred until after PR `#3379`) |
| **Tier 2 (Local Mid-Scale / Filtered Default)** | `LanceDB` | `> 100,000` vectors (or `> 50,000` at `>= 1536d`) | Default `IVF_RQ` / `IVF_PQ` indexing; preferred local/embedded backend for filtered retrieval (`Scope`/`ForgetFence` pre-filtering) |
| **Tier 3 (Phase 2 Cloud / Multi-Tenant)** | `pgvectorscale` / `Qdrant` 1.20+ | Distributed / multi-tenant cloud scale | `pgvectorscale` (StreamingDiskANN) for unified PostgreSQL stacks; `Qdrant` 1.20+ for native hybrid search (BM25 + vector + weighted RRF) |
### 2. Four-Stage Vector Engine Cutover State Machine and `VectorWatermark` Subordination (`VRT-G02`)
Every vector backend transition (e.g., `sqlite-vec -> LanceDB` or `LanceDB -> pgvectorscale/Qdrant`) MUST progress monotonically through four stages (cross-model / cross-dimension migrations additionally obey `EmbeddingSpaceDescriptor` and the five-state zero-downtime migration FSM in `05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md`): 1. **`DUAL_WRITE_BACKFILL`**: Old backend continues serving live traffic; new backend enables dual writes and backfills historical vectors and tombstone state up to the authoritative `IndexWatermark`. ; 2. **`SHADOW_VERIFY`**: Live read queries shadow-fan-out to the new backend; promotion requires **`delta_recall <= 0.02` sustained for `24h`**, latency within SLO budget, and `0%` `ForgetFence` / `PermissionEpoch` leakage. ; 3. **`CANARY_CUTOVER`**: Gradual traffic cutover to the new backend with a mandatory **`48h` hot rollback window** (old backend remains dual-written; any recall or security/forget violation MUST trigger immediate hot rollback). ; 4. **`DECOMMISSION_OLD`**: After a clean `48h` hot rollback window, stop dual writes to the old backend and reclaim old shards and physical storage. **`VectorWatermark <= IndexWatermark` Subordination Law**: ; External vector projections MUST follow Owner F’s one-way `IndexWatermark` dependency (`01-system-architecture/system-boundaries.md` §16.5; mapped to `VectorWatermark` in SQLite/external vector adapters), strictly preserving `VectorWatermark <= IndexWatermark` at all times. ; `VectorWatermark` is strictly a derived, rebuildable, non-authoritative adapter projection of Owner F’s published `IndexWatermark` event (invariant `I-01`). Vector adapters MUST NOT issue, advance, renumber, or replace any authoritative D/E/F watermark value. ; Upstream producers MUST NOT read `VectorWatermark` or treat it as a publication precondition; publication preconditions remain governed solely by authoritative D/E/F contracts. A watermark indicates index freshness, never Forget proof.
### 3. SQLite Recursive CTE Bitemporal Graph Hard Bounds (`VRT-G03`)
Phase 1 local bitemporal graph queries run over SQLite adjacency tables using `WITH RECURSIVE` CTEs and MUST enforce all **five explosion-prevention hard caps** plus bitemporal predicates: 1. **`max_depth <= 5`** (default `3`): Hard hop-depth ceiling; unbounded transitive closure is prohibited. ; 2. **Explicit path `cycle_guard`**: Recursive state tracks visited path IDs (e.g., `path_ids`) and checks `instr(path_ids, next_id) = 0` before expanding any edge, 100% preventing cycle loops. ; 3. **`max_fanout_per_hop <= 50`**: Per-hop neighbor expansion is deterministically capped (ordered by recency/edge weight) to prevent super-node fan-out explosion. ; 4. **`max_visited_nodes <= 2000`**: Hard ceiling on total visited nodes per query; exceeding it halts expansion and emits an explicit `partial`/`degraded` completeness status. ; 5. **`query_timeout_ms <= 150ms`**: Hard execution timeout per graph traversal; timeout fails closed with bounded truncation and telemetry without pinning SQLite WAL checkpoints or long-lived read snapshots. ; **Mandatory Bitemporal Predicates**: Every traversed node and edge MUST enforce both valid-time (`valid_from <= as_of_valid < valid_to`) and transaction-time (`tx_from <= as_of_tx < tx_to`) predicates without conflating axes.
### 4. Graphiti + HippoRAG 2 PPR and Two-Layer Non-Bypassable `ForgetFence` / `PermissionEpoch` Gate (`VRT-G03`)
Phase 2+ integrates Graphiti bitemporal graphs with HippoRAG 2 passage-fact Personalized PageRank (PPR, damping factor $d = 0.5$) and fuses lexical, vector, and graph channels via weighted RRF ($k = 60$; or calibrated Convex Combination when a validated `calibration_manifest` is active per SR15-03). The fusion pipeline MUST enforce two non-bypassable security layers: 1. **Pre-Filter & PPR Transition-Weight Zeroing (Anti-Inference-Leakage)**: ; Lexical and vector channels MUST apply `ForgetFence` and `PermissionEpoch` pre-filtering before candidate scoring; ; Before executing HippoRAG 2 PPR ($d = 0.5$), transition weights for all nodes and incident edges suppressed by `ForgetFence` or unauthorized under `PermissionEpoch` **MUST be zeroed (`transition_weight = 0.0`)** with remaining out-degrees re-normalized (dangling mass returns strictly to authorized seeds), preventing forgotten nodes from indirectly boosting neighbor rankings via multi-hop PPR mass transfer. ; 2. **Post-Fusion Authoritative Re-Check**: ; Before delivering Top-K fused results from weighted RRF ($k = 60$) or CC to `ContextAssembler`, every surviving candidate MUST be re-verified against the latest authoritative `ForgetFence` and `PermissionEpoch`; any item forgotten or revoked mid-query MUST be evicted immediately (invariant `I-07`, `01-system-architecture/forget-fence-and-completion-contract.md` §§10.1–10.3).

## Considered Options

- **Rejected:** KuzuDB (archived read-only 2025-10-10, zero maintenance guarantee). ; **Rejected:** Standalone Neo4j as Phase 1 default (heavy JVM ops and dual-store consistency burden). ; **Rejected:** Post-filtering only without zeroing PPR transition weights (forgotten nodes would leak influence through multi-hop PageRank mass transfer).

## Consequences

- ANN soft-delete tombstone reclamation (L0–L3 SLA) and cross-model dual-space vector migration are governed by `05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md` (SR15-03 `#3337`) and remain strictly decoupled from authoritative forget tombstones (`#3329`/`#3333`). ; Coordinated updates to `system-boundaries.md` §16.5 and `decision-register.md` §6 (L223) are sequenced cleanly after open colliding PRs to guarantee zero collision. ; Strictly adheres to the existing 24 invariants (`I-01`–`I-24`) (strictly within the frozen 24 invariants).

## Assumptions

- Phase 1 bitemporal graph traversals remain within edge latency budgets under the five hard caps; hybrid fusion scores never bypass the two-layer `ForgetFence` and authorization gates. ; All routing thresholds, four-stage cutover transitions, and PPR zeroing rules are enforced by falsifiable acceptance gates `VRT-G02`, `VRT-G03`, and `VRT-G04`.
## References
- [sqlite-vec Stable Release](https://alexgarcia.xyz/blog/2024/sqlite-vec-stable-release/index.html) ; [LanceDB Enterprise v1.14 Vector Index](https://docs.lancedb.com/enterprise/v1-14-0/indexing/vector-index) ; [pgvectorscale (StreamingDiskANN)](https://github.com/timescale/pgvectorscale) ; [Qdrant Hybrid Search](https://qdrant.tech/documentation/search-tuning/hybrid-search/) ; [SQLite WITH / Recursive CTE](https://www.sqlite.org/lang_with.html) ; [Zep / Graphiti (arXiv:2501.13956)](https://arxiv.org/html/2501.13956v1) ; [HippoRAG 2 (arXiv:2502.14802)](https://arxiv.org/html/2502.14802v2) ; [Reciprocal Rank Fusion (Cormack et al., SIGIR 2009)](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf) ; `05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md` (SR15-03 `#3337`)
