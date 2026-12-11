---
document_metadata:
  steward: Architecture Governance
  domain: memory-runtime
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: Architecture Governance
      decision_date: '2026-12-10'
      approved_version:
        scheme: content-hash
        value: pending-ratification
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3337
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: Verified 1:1 parity against 05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md@19828851cafd3fd8780e21afa8b81500a0040ce2.
    usage_status: Active
    modification_status: Pending-Reapproval
    supersession:
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: 05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md
    en: null
    zh-CN: docs/zh-CN/05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md
---
# Hybrid Index Synchronization, ANN Tombstone Reclamation, and Cross-Model Vector Migration Contract
- Source: [Normative source specification](../../../05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md)
- Source revision: 7d52a79c6c3aa8ad3554f7a2431a2b74377ef2e8
- Chinese counterpart: [混合索引同步、ANN 墓碑回收与跨模型向量迁移契约](../../zh-CN/05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md) ; **Status:** `PROPOSED / DRAFT` (pure-architecture companion specification; pending Owner F + Owner D + Owner A independent review and freeze sign-off) ; **Tracking Issue:** `#3337` (SR15-03); coordinated with `#3374` (SR16-02) and parent umbrella `#1867` / `#1865` ; **Scope & Zero-Collision Boundary:** Companion normative contract under `05-memory-runtime/` complementing `05-memory-runtime/retrieval-engine.md` and `10-storage-consistency/storage-physical-consistency-contract.md` (§6.3–§6.5) without modifying those locked files. Strictly adheres to existing invariants `I-01` (derived indexes are rebuildable) and `I-07` (forgotten items are never recalled) (strictly within the frozen 24 invariants `I-01`–`I-24`).
## 1. Authority, Invariants, and Tombstone Decoupling
1. **Derived Projection Law (`I-01`, `I-07`):** Lexical indexes (FTS5/Tantivy) and vector indexes (`sqlite-vec`/LanceDB/pgvectorscale/Qdrant) are strictly derived, rebuildable projections governed by Owner F's `IndexWatermark` (`VectorWatermark <= IndexWatermark`, per `ADR-TEC-004`). They MUST NOT override canonical truth in Owner D's store or resurrect forgotten state. ; 2. **Strict Decoupling of ANN Soft-Delete Tombstones vs. Authoritative Forget Tombstones:** ; **Authoritative Forget Tombstones** (governed by Owner D/I under `#3329` and `#3333`) establish permanent logical suppression, anti-resurrection fences, and physical erasure obligations. ; **ANN Soft-Delete Tombstones** (governed by this contract's L0–L3 SLA) are strictly index-internal graph/segment deletion markers used to prevent HNSW/DiskANN graph connectivity degradation. ANN soft-delete tombstones MUST NOT substitute for, delay, or relax authoritative `ForgetFence` enforcement or `I-07` suppression.
## 2. `EmbeddingSpaceDescriptor` and Five-State Zero-Downtime Vector Migration
### 2.1 Immutable `EmbeddingSpaceDescriptor`
Every vector collection, shard, and query embedding MUST be tagged with an immutable 5-tuple `EmbeddingSpaceDescriptor`:
```text
EmbeddingSpaceDescriptor := (
  space_id,               // globally unique immutable identifier per embedding space
  model_id,               // canonical embedding model identifier (e.g., Qwen3-Embedding-4B)
  model_revision,         // exact pinned weight digest / revision tag
  dim,                    // positive integer vector dimensionality
  normalization_and_quant // {l2_normalized: bool, mrl_truncated_from?: uint32, quant: FP32|FP16|SQ8|BQ|PQ}
)
```
**Normative Rules:** 1. **Cross-Space Mixing Prohibition:** Any similarity, inner-product, or distance computation between vectors carrying distinct `space_id` values MUST fail closed immediately with deterministic error `EMBEDDING_SPACE_MISMATCH`. Silent fallback or implicit zero-padding/truncation across spaces is strictly prohibited. ; 2. **MRL Prefix Truncation Mandatory Re-Normalization:** Per Matryoshka Representation Learning (Kusupati et al., arXiv:2205.13147), whenever an embedding is prefix-truncated to a smaller target `dim`, the producer MUST apply **L2 re-normalization** before indexing or cosine similarity scoring and record `mrl_truncated_from` in `normalization_and_quant`. Storing or querying un-normalized MRL prefixes MUST fail closed.
### 2.2 Five-State Zero-Downtime Migration State Machine
Upgrading an embedding model, revision, dimensionality, or quantization profile MUST execute through a strictly monotonic five-state dual-space lifecycle (orthogonally composable with `ADR-TEC-004`'s engine-tier cutover):
| State | Write Path | Read / Serving Path | Exit / Promotion Condition |
|---|---|---|---|
| `SHADOW_BACKFILL` | Dual-write new mutations to old `space_A` and new `space_B`; background backfill scans canonical store up to authoritative cursor watermark | 100% served from `space_A` | Backfill cursor reaches authoritative `IndexWatermark` with `0` missing live items and `0` `ForgetFence` violations |
| `DUAL_SERVING_CANARY` | Dual-write `space_A` + `space_B` | Shadow/canary traffic evaluates `space_B` alongside `space_A` (strictly isolated by `space_id`, never cross-space inner products) | Canary window confirms Recall@10 regression `<= 2%`, p99 latency within SLO, and `0` cross-space errors |
| `ACTIVE_PRIMARY` | Dual-write retained during hot rollback window (`>= 48h` or policy minimum) | 100% live reads served from `space_B` | Rollback window completes cleanly with zero security/forget or recall regressions |
| `DRAINING` | Writes stop to `space_A`; `space_B` is sole active writer | 100% served from `space_B`; in-flight `space_A` readers drain to zero | Zero active readers and zero pending rollback references on `space_A` |
| `RETIRED` | `space_A` closed and read-only tombstoned | `space_A` queries fail closed (`EMBEDDING_SPACE_RETIRED`) | Physical shard storage reclaimed asynchronously |
## 3. ANN Soft-Delete Tombstone L0–L3 Reclamation SLA
High delete/update ratios in HNSW and graph-based ANN indexes degrade graph connectivity and cause silent recall collapse (MN-RU, arXiv:2407.07871; FreshDiskANN, arXiv:2105.09613; Filtered-DiskANN, WWW '23). Every ANN shard MUST continuously track `tombstone_ratio = deleted_nodes / total_nodes` and enforce the following four-tier reclamation SLA:
| Level | `tombstone_ratio` Threshold | Required Operational Action | Serving & Safety Guarantee |
|---|---|---|---|
| **L0** | `< 0.10` | Normal serving with pre-filter / tombstone-bitmap exclusion | Nominal ANN recall and latency |
| **L1** | `>= 0.10` and `< 0.20` | Trigger background incremental streaming merge / segment compaction (FreshDiskANN / Qdrant optimizer pattern) | Online serving continues; merge throttled to preserve p99 SLO |
| **L2** | `>= 0.20` and `< 0.35` | Trigger **shadow full rebuild** of affected shard and atomic pointer swap upon watermark catch-up | Online serving continues on old shard until atomic swap; `ForgetFence` applied to shadow build |
| **L3** | `>= 0.35` | **Fail-closed degradation**: bypass degraded ANN graph and route queries to lexical channel and/or bounded exact scan while raising high-severity operator alert | Prevents silent recall collapse; returns explicit `degraded` completeness status until shadow rebuild finishes |
The following time bounds are normative and MUST be measured against the same reference workload: - **Reference benchmark profile:** One ANN shard containing exactly `100,000` live-vector slots, vector dimension `768`, and `FP16` storage quantization. The reference host MUST provide at least `8` dedicated vCPU cores at `3.0 GHz`, `32 GiB` RAM, and NVMe sequential read throughput of at least `1 GB/s`. The workload MUST sustain `500` ANN queries per second with `64` concurrent query workers and a clean-baseline query p99 latency of `<= 100 ms`. Concurrent mutations MUST NOT exceed `100` vector updates per second. Tombstone ratio MUST be sampled at intervals of `1 second`. Background reclamation MAY be throttled, but MUST remain within `30%` of total host CPU capacity and MUST preserve the `100 ms` query p99 SLO. SLA timing starts at the first sampled observation of the applicable threshold crossing and ends only when the specified operation is observably complete. ; **Max Trigger/Start Latency:** For each transition into L1, L2, or L3, the corresponding merge, shadow rebuild, or fail-closed fallback MUST start within `5 seconds` after the first sampled threshold crossing. ; **L1 Incremental Compaction Completion Upper Bound:** The incremental streaming merge / segment compaction MUST complete within `15 minutes` after the first sampled observation of `tombstone_ratio >= 0.10`. Completion requires the compacted segment to be published and its serving pointer to reference the completed segment. ; **L2 Shadow Full Rebuild & Atomic Swap Completion Upper Bound:** The shadow full rebuild MUST complete and its pointer MUST be atomically swapped within `60 minutes` after the first sampled observation of `tombstone_ratio >= 0.20`. Completion requires authoritative `IndexWatermark` catch-up, successful `ForgetFence` verification, and confirmation that the serving pointer references the rebuilt shard. ; **L3 Max Degraded Serving Duration and Operator Alert SLA:** The `degraded` fallback state MUST NOT continue for more than `15 minutes` after the first sampled observation of `tombstone_ratio >= 0.35`. A high-severity operator alert MUST be acknowledged by the on-call operator within `2 minutes` and escalated to the designated operations owner within `5 minutes` of alert emission if unacknowledged. If the rebuilt shard has not passed authoritative watermark and `ForgetFence` verification by the `15-minute` deadline, the on-call operator MUST take ownership, disable the ANN query path, and return explicit `unavailable` completeness status for affected ANN-dependent requests. Automatic recovery and automatic re-enablement of the ANN path are prohibited; restoration requires an operator-approved rebuild and successful verification. ; Transitions from `L3` back to `L0` require a completed shadow rebuild verified against authoritative `IndexWatermark` and `ForgetFence`.
## 4. Hybrid Retrieval Dual-Mode Fusion Contract
Hybrid retrieval combining lexical, vector, and graph channels MUST operate in one of two explicitly declared fusion modes (Cormack et al., SIGIR '09; Bruch et al., arXiv:2210.11934): 1. **Default Uncalibrated Baseline — Reciprocal Rank Fusion (RRF, $k = 60$):** ; Active whenever no validated domain-specific calibration manifest exists. ; Rank-based fusion avoids brittle cross-channel score scale assumptions and remains the mandatory safe fallback. ; 2. **Calibrated Convex Combination (CC — Min-Max / Z-Score Normalized):** ; Permitted **ONLY** when a cryptographically/version-pinned, validated `calibration_manifest` (recording domain sample size, channel normalization parameters, convex weights $\sum w_i = 1$, and expiry timestamp) is present and active. ; **Automatic Fallback to RRF ($k = 60$):** If `calibration_manifest` is absent, expired, fails integrity validation, encounters insufficient calibration samples, or detects query score distribution drift beyond configured bounds, the runtime MUST automatically fall back to RRF ($k = 60$) and emit a structured fallback telemetry event. ; 3. **Non-Bypassable Security Gate:** Neither RRF nor CC scores may bypass pre-filter `ForgetFence`/`PermissionEpoch` exclusion or post-fusion authoritative re-checking (`ADR-TEC-004` §4).
## 5. SQLite FTS5 External-Content Table Synchronization & Integrity Gate
For Phase 1 SQLite FTS5 external-content tables (`content='<authoritative_table>'`, `content_rowid='<pk>'`), the storage layer MUST enforce: 1. **Single-UoW Trigger Synchronization:** All mutations to the authoritative table MUST synchronize the FTS5 external-content index inside the **same SQLite transaction (Single-UoW)** via `AFTER INSERT`, `AFTER UPDATE`, and `AFTER DELETE` triggers using the FTS5 `'delete'` command protocol before inserting updated tokens. Out-of-band or asynchronous FTS5 updates on co-located Phase 1 tables are prohibited. ; 2. **Mandatory `integrity-check(rank=1)` Gate:** On database startup and on periodic background audits, the runtime MUST execute:
```sql
   INSERT INTO <fts_table>(<fts_table>, rank) VALUES('integrity-check', 1);
```
3. **Fail-Closed `DIRTY` Quarantine & Full Rebuild:** Any `SQLITE_CORRUPT_VTAB` or non-OK integrity-check result MUST immediately: ; Fail closed on lexical queries against the affected FTS5 table (never serving silently desynchronized postings); ; Mark the FTS5 index state `DIRTY`; ; Trigger a deterministic full rebuild (`INSERT INTO <fts_table>(<fts_table>) VALUES('rebuild')` or shadow table rebuild) from the authoritative table, re-running `integrity-check(rank=1)` before restoring serving status.
## 6. Falsifiable Stress & Chaos CI Acceptance Gates
| Gate ID | Scenario / Fault Injection | Falsifiable Pass Criterion |
|---|---|---|
| **`Gate-SR15-03-A`** | **ANN Tombstone Step-Load Stress:** Inject `10%`, `20%`, and `35%` soft-delete tombstones into a `100,000`-vector shard (`768` dimensions, `FP16`) under the §3 reference host and workload (`8` dedicated vCPU cores at `3.0 GHz`, `32 GiB` RAM, NVMe `>= 1 GB/s`, `500` QPS, `64` concurrent query workers, clean-baseline p99 `<= 100 ms`, and `<= 100` vector updates/s); sample tombstone ratio every `1` second | Assert deterministic L1/L2/L3 transitions and all §3 time bounds: each threshold crossing starts its required action within `5 seconds`; L1 compaction publishes its serving pointer within `15 minutes`; L2 shadow rebuild catches up to authoritative `IndexWatermark`, passes `ForgetFence`, and atomically swaps its serving pointer within `60 minutes`; L3 returns `degraded` for no more than `15 minutes`, the alert is acknowledged within `2 minutes` and escalated to the operations owner within `5 minutes` if unacknowledged, and an unrecovered shard is operator-owned, ANN-disabled, `unavailable`, and never automatically re-enabled; assert Recall@10 drift `<= 2%` against the clean baseline while ANN serving is enabled; any missed deadline, missing alert/escalation, invalid recovery, or completeness-status mismatch fails the gate |
| **`Gate-SR15-03-B`** | **Dual-Space Migration & Anti-Mixing Gate:** During `SHADOW_BACKFILL` and `DUAL_SERVING_CANARY`, inject cross-`space_id` queries and un-normalized MRL vectors | Assert `100%` fail-closed rejection (`EMBEDDING_SPACE_MISMATCH`) of cross-space inner products and un-normalized MRL prefixes; `0` missed recalls and no p99 latency spike across cutover |
| **`Gate-SR15-03-C`** | **FTS5 Desync Injection Gate:** Bypass triggers to tamper with FTS5 inverted index rows | Assert `integrity-check(rank=1)` detects `100%` of injected desyncs, transitions index to fail-closed `DIRTY`, completes full rebuild, and restores `100%` lexical parity with the authoritative table |
## 7. Primary Authoritative References & Deferred Cross-Links
- [MN-RU: Efficient Deletion in HNSW Graphs (arXiv:2407.07871)](https://arxiv.org/html/2407.07871v1) ; [Singh et al., FreshDiskANN (arXiv:2105.09613)](https://arxiv.org/html/2105.09613v1) ; [Gollapudi et al., Filtered-DiskANN (WWW '23)](https://harsha-simhadri.org/pubs/Filtered-DiskANN23.pdf) ; [Qdrant Optimizer Documentation](https://qdrant.tech/documentation/ops-optimization/optimizer/) & [Qdrant Embedding Model Migration](https://qdrant.tech/documentation/tutorials-operations/embedding-model-migration/) ; [Weaviate Vector Index Config](https://docs.weaviate.io/weaviate/config-refs/indexing/vector-index) ; [Kusupati et al., Matryoshka Representation Learning (arXiv:2205.13147)](https://arxiv.org/abs/2205.13147) ; [Cormack et al., Reciprocal Rank Fusion (SIGIR '09)](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf) ; [Bruch et al., An Analysis of Fusion Functions for Hybrid Retrieval (arXiv:2210.11934)](https://arxiv.org/html/2210.11934) ; [SQLite FTS5 Extension Documentation](https://sqlite.org/fts5.html) ; **Deferred Cross-Link Synchronization (Zero-Collision Policy):** Direct cross-link insertions into `05-memory-runtime/retrieval-engine.md` (locked by PR `#3357`), `10-storage-consistency/storage-physical-consistency-contract.md` §6.3–§6.5 (locked by PRs `#3291`/`#3361`), and `13-engineering-decisions/decision-register.md` L222–223 (locked by PR `#3379`) are deferred until those open PRs merge.
