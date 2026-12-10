---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
  role: design-specification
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
      last_verification_note: "Draft/Candidate Stage 1 normative design specification and falsifiable acceptance gates for Issue #3412 (SR17-03); Owner F/D/I review and executable harness verification remain pending."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Normative design contract for Scoped ANN Prefilter Execution, Conflict-Preserving Multi-Channel Fusion, and Per-Hop Authorized Provenance Graph Traversal (Issue #3412 / SR17-03)"
    canonical_scope_id: "memory-runtime/scoped-ann-prefilter-and-conflict-preserving-fusion"
    canonical_scope_keywords:
      - scoped-ann-prefilter
      - conflict-preserving-fusion
      - deterministic-rrf
      - provenance-graph-constraint
      - scope-filter-bitmap
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/scoped-ann-prefilter-and-conflict-preserving-fusion-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/scoped-ann-prefilter-and-conflict-preserving-fusion-contract.md"
---

# Scoped ANN Prefilter, Conflict-Preserving Multi-Channel Fusion, and Provenance Graph Contract

- Version: 1.0.0-draft
- Status: **Draft / Candidate** (proposed normative architecture contract; not final SSOT until merged and accepted by Owners F, D, and I)
- Source: [Normative source specification](../../../05-memory-runtime/scoped-ann-prefilter-and-conflict-preserving-fusion-contract.md)
- Source revision: b0fedadff677ee757f0c2c8a285338b35e8523dd
- Tracking issue: `#3412` (`SR17-03`)
- Stage 1 zero-collision boundary: introduces this standalone contract and its EN/ZH-CN mirrors only; Stage 2 minimal cross-reference pointer updates to `05-memory-runtime/retrieval-engine.md` (L95–115, L166) are deferred to a follow-up PR after in-flight PRs merge. Orthogonal to `SR15-03` (`#3337`, read-only consumption of `tombstone_ratio`), `SR16-02` (`#3374`), and `SR16-06` (`#3378`). Zero modifications to `crates/**`, `14-ai-development/work-items/INDEX.md`, or CI workflows.

## 1. Purpose, Invariants, and Ownership

This specification defines the normative architecture contract for **Scoped ANN Prefilter Execution**, **Conflict-Preserving Multi-Channel Fusion**, and **Per-Hop Authorized Provenance Graph Traversal** in the AiMemoryBrainArchitecture Memory Runtime (Issue `#3412` / `SR17-03`).

### 1.1 Architecture Invariants Enforced

| Invariant | Normative Requirement in This Contract |
| :--- | :--- |
| **I-05** (Scope & Tenant Isolation) | Every ANN search, exact scan, fusion candidate, and provenance hop MUST enforce `tenant_id` and `ScopeFilterBitmap` isolation prior to candidate admission; cross-tenant or unauthorized memory existence MUST NEVER leak. |
| **I-12** (Conflict Preservation) | Multi-channel fusion MUST preserve conflicting memory claims and competing versions; deduplication MUST key strictly on `(memory_id, memory_version_id)` and MUST NOT collapse distinct versions or competing claims. |
| **I-13** (Temporal & Epistemic Validity) | Expired, revoked, or validity-window-inactive versions MUST be excluded by `VALIDITY_WINDOW_ACTIVE` before ranking and fusion. |
| **I-14** (Tombstone & Forget Exclusion) | Tombstoned or forgotten records MUST be excluded by `TOMBSTONE_EXCLUDED` and accounted for in selectivity and tombstone-ratio routing ($\rho_{\text{tomb}}$). |
| **I-20** (Deterministic Replay & Reproducibility) | Fusion ranking MUST produce deterministic tie-broken orderings for identical candidate sets and tie-break keys. |
| **I-22** (Fail-Closed Safety) | Unindexed security predicates, scan budget exhaustion, calibration regression, and unauthorized provenance hops MUST fail closed rather than degrading into unbounded global post-filtering or silent existence leaks. |
| **I-23 / I-24** (Bounded Resource & Provenance Integrity) | Iterative filtered graph traversal and provenance graph expansion MUST obey hard upper bounds on scanned tuples, hops, fanout, and visited nodes with cycle detection. |

### 1.2 Ownership and Cross-Issue Orthogonality

- **Primary Owner**: **Owner F** (Memory Runtime & Retrieval Engine).
- **Co-Owners**: **Owner D** (Memory Brain / Canonical Storage & Index Metadata) and **Owner I** (Security Governance & Authorization).
- **Orthogonality**:
  - `SR15-03` (`#3337`): This contract consumes `tombstone_ratio` ($\rho_{\text{tomb}}$) read-only as a routing input; tombstone compaction mechanics remain owned by `SR15-03`.
  - `SR16-02` (`#3374`) and `SR16-06` (`#3378`): This contract is strictly orthogonal to `SR16-02` and `SR16-06` and introduces zero edits to their artifacts.
  - **Stage 2 Deferral**: Minimal cross-reference pointer updates in `05-memory-runtime/retrieval-engine.md` (L95–115, L166) are deferred to a Stage 2 follow-up PR after open PRs merge.

---

## 2. Three-State `ScopedAnnExecutionPlan` (Static Ban on `GLOBAL_POST_FILTER`)

Unconstrained global ANN search followed by post-filtering (`GLOBAL_POST_FILTER`) suffers catastrophic recall collapse under low predicate selectivity and creates timing/existence side-channels across security scopes. Therefore, the query planner MUST statically forbid `GLOBAL_POST_FILTER` as an execution plan variant.

Every scoped vector retrieval request MUST resolve to exactly one of three explicit execution states in `ScopedAnnExecutionPlan`:

```yaml
ScopedAnnExecutionPlan:
  forbidden_plans:
    - GLOBAL_POST_FILTER   # statically unrepresentable / rejected at plan validation
  states:
    - STATE_A_PHYSICAL_SHARD_ANN
    - STATE_B_FILTERED_GRAPH_ITER
    - STATE_C_SCOPED_EXACT_SCAN
  inputs:
    scope_filter_bitmap: ScopeFilterBitmap
    estimated_local_selectivity: float64   # s_hat_local in [0.0, 1.0]
    tombstone_ratio: float64               # rho_tomb in [0.0, 1.0), read-only from SR15-03
    scoped_payload_kib: uint64
    has_unindexed_security_predicate: bool
    graph_traversal_efficiency_gamma: float64  # gamma > 1.0 calibrated per index family
```

### 2.1 State Selection and Transition Rules

Let $\hat{s}_{\text{local}}$ denote the estimated live selectivity inside the target physical scope shard, $\rho_{\text{tomb}}$ denote the shard tombstone ratio read-only from `SR15-03`, and define the exact-scan crossover threshold:

$$s_{\min} = \frac{1}{\gamma}\left(1 - \rho_{\text{tomb}}\right)$$

1. **`STATE_C_SCOPED_EXACT_SCAN` (Direct Scoped Exact Scan)**:
   - The planner MUST select `STATE_C_SCOPED_EXACT_SCAN` whenever ANY of the following holds:
     - `scoped_payload_kib <= 10240` (10 MiB);
     - $\hat{s}_{\text{local}} \le s_{\min}$;
     - `has_unindexed_security_predicate == true`.
   - Execution MUST evaluate vector distance using SIMD kernels directly over records admitted by `ScopeFilterBitmap` without touching out-of-scope vectors.
   - If the scoped candidate byte or tuple budget is exceeded during execution, the engine MUST fail closed with typed error `SCOPE_SCAN_BUDGET_EXCEEDED` and MUST NOT fall back to `GLOBAL_POST_FILTER`.

2. **`STATE_A_PHYSICAL_SHARD_ANN` (Physical-Shard Scoped ANN)**:
   - When `STATE_C_SCOPED_EXACT_SCAN` does not apply, the planner MUST select `STATE_A_PHYSICAL_SHARD_ANN` if and only if $\hat{s}_{\text{local}} \ge 0.40$ AND $\rho_{\text{tomb}} < 0.15$ AND the query scope maps directly to an isolated physical tenant/scope shard.
   - Traversal MUST remain strictly confined to the physical shard index and MUST apply `ScopeFilterBitmap` verification inline before admitting any candidate to the top-$k$ heap.

3. **`STATE_B_FILTERED_GRAPH_ITER` (Filtered Graph Iterative Traversal)**:
   - For intermediate selectivity ($s_{\min} < \hat{s}_{\text{local}} < 0.40$) or elevated tombstone ratio ($\rho_{\text{tomb}} \ge 0.15$) when `STATE_C` is not immediately triggered, the planner MUST select `STATE_B_FILTERED_GRAPH_ITER`.
   - Execution MUST perform predicate-aware graph traversal with ACORN-style 2-hop predicate subgraph expansion (expanding 2-hop neighbors filtered by `ScopeFilterBitmap` when 1-hop predicate connectivity drops) and MUST enforce a hard per-query cap of `max_scan_tuples <= 20000`.
   - If `STATE_B_FILTERED_GRAPH_ITER` exhausts `max_scan_tuples` before satisfying `top_k` or detects disconnected predicate subgraphs, the engine MUST execute a **unidirectional escalation** to `STATE_C_SCOPED_EXACT_SCAN` (if within exact-scan budget) or fail closed with `SCOPE_SCAN_BUDGET_EXCEEDED`. The engine MUST NOT oscillate from `STATE_C` back to `STATE_B` or `STATE_A`.

| State | Entry Condition | Execution Mechanism | Escalation / Failure |
| :--- | :--- | :--- | :--- |
| `STATE_A_PHYSICAL_SHARD_ANN` | $\hat{s}_{\text{local}} \ge 0.40 \land \rho_{\text{tomb}} < 0.15$ and physical shard match | Inline-filtered ANN inside isolated physical shard | Unidirectional to `STATE_B` or `STATE_C` |
| `STATE_B_FILTERED_GRAPH_ITER` | Intermediate selectivity or $\rho_{\text{tomb}} \ge 0.15$ | ACORN 2-hop predicate subgraph expansion, `max_scan_tuples <= 20000` | Unidirectional to `STATE_C` or fail-closed `SCOPE_SCAN_BUDGET_EXCEEDED` |
| `STATE_C_SCOPED_EXACT_SCAN` | Payload $\le 10,240$ KiB, $\hat{s}_{\text{local}} \le s_{\min}$, or unindexed security predicate | SIMD exact distance scan on `ScopeFilterBitmap` | Fail-closed `SCOPE_SCAN_BUDGET_EXCEEDED` (terminal; no downgrade) |

---

## 3. `MultiChannelFusionContract` (Conflict-Preserving Deterministic Fusion)

Memory retrieval combines heterogeneous channels (e.g., dense ANN, lexical BM25, structured/symbolic, and provenance-expanded candidates). All channels MUST pass through `MultiChannelFusionContract` before context assembly.

### 3.1 Four Mandatory Pre-Fusion Hard Gates

Every candidate emitted by any retrieval channel MUST pass all four hard gates prior to score computation and fusion; a candidate failing any gate MUST be dropped immediately:

1. `SCOPE_ACL_VERIFIED`: Caller principal is authorized for the candidate's `tenant_id` and `scope_id` under `ScopeFilterBitmap` and active ACL policy (`I-05`).
2. `TOMBSTONE_EXCLUDED`: Candidate is not tombstoned or superseded by an active forget fence (`I-14`).
3. `VALIDITY_WINDOW_ACTIVE`: Candidate's temporal and epistemic validity window covers the query evaluation timestamp (`I-13`).
4. `PROVENANCE_HOP_AUTHORIZED`: If the candidate was reached via provenance traversal, every intermediate node and edge on the authorizing path passed per-hop authorization (§4).

### 3.2 Conflict-Preserving Deduplication (`I-12`)

- Deduplication across channels MUST key strictly on the composite identity `(memory_id, memory_version_id)`.
- Fusion MUST NOT collapse distinct `memory_version_id` entries belonging to the same `memory_id`, and MUST NOT collapse distinct `memory_id` records based on cosine similarity, lexical overlap, or shared entity mentions.
- Conflicting or mutually incompatible claims retained in the fused result MUST be annotated with a shared `conflict_cluster_id` so downstream context assembly and reasoning layers observe all competing evidence intact.

### 3.3 Fusion Modes and Calibration Governance

```yaml
MultiChannelFusionContract:
  default_mode: DETERMINISTIC_RRF_V1
  rrf_k: 60
  deterministic_tie_breaker:
    - "rrf_score DESC"
    - "version_timestamp DESC"
    - "memory_id ASC"
    - "memory_version_id ASC"
  optional_mode: CALIBRATED_CONVEX_V1
  calibration_requirements:
    normalization: OFFLINE_THEORETICAL_MIN_MAX_TM2C2
    forbidden_normalizations:
      - ONLINE_MIN_MAX
      - ONLINE_ZMUV
    min_calibration_queries: 200
    min_ndcg_at_10_gain_pct: 1.5
    max_ece: 0.05
    rollback_policy: ATOMIC_FALLBACK_TO_DETERMINISTIC_RRF_V1
```

1. **`DETERMINISTIC_RRF_V1` (Mandatory Default)**:
   - For each surviving `(memory_id, memory_version_id)` candidate $d$ appearing at 1-based rank $r_c(d)$ in channel $c \in \mathcal{C}$:
     $$\text{rrf\_score}(d) = \sum_{c \in \mathcal{C},\; d \in c} \frac{1}{k + r_c(d)}, \quad k = 60$$
   - Ties MUST be broken deterministically by the exact lexicographic tuple `["rrf_score DESC", "version_timestamp DESC", "memory_id ASC", "memory_version_id ASC"]`.

2. **`CALIBRATED_CONVEX_V1` (Opt-In Governed Upgrade)**:
   - A deployment MAY enable `CALIBRATED_CONVEX_V1` only when scores are normalized via offline theoretical min-max bounds (`TM2C2`) calibrated on a verified dataset with `min_calibration_queries >= 200`.
   - Online query-batch Min-Max (`ONLINE_MIN_MAX`) and online Z-score / Zero-Mean Unit-Variance (`ONLINE_ZMUV`) normalizations MUST NOT be used, because single-query score distributions are non-stationary and break cross-query calibration and determinism.
   - Promotion to `CALIBRATED_CONVEX_V1` MUST demonstrate both $\Delta \text{NDCG@10} \ge +1.5\%$ over `DETERMINISTIC_RRF_V1` and Expected Calibration Error $\text{ECE} \le 0.05$.
   - If runtime telemetry or periodic offline recalibration detects $\text{ECE} > 0.05$, missing calibration artifacts, or metric regression, the runtime MUST execute an atomic rollback to `DETERMINISTIC_RRF_V1`.

---

## 4. `ProvenanceGraphConstraint` (`INT-P1-06`)

Provenance-guided retrieval expands supporting evidence, derivation links, and contradiction edges from seed memories. Unbounded or post-authorized graph walks risk cyclic blowup and existence oracle leaks.

```yaml
ProvenanceGraphConstraint:
  interface_id: INT-P1-06
  per_hop_authorization: MANDATORY_FAIL_CLOSED
  unauthorized_node_handling: PRUNE_AND_REDACT
  expose_existence: false
  max_hops_default: 2
  max_hops_hard_cap: 3
  max_fanout_per_hop: 32
  max_visited_nodes: 256
  cycle_detection: VISITED_SET
```

### 4.1 Per-Hop Fail-Closed Authorization and Existence Hiding

- Before traversing any outgoing edge $(u \to v)$ or inspecting node $v$'s attributes, the traversal engine MUST invoke authorization verification on both the edge and target node $v$ (`per_hop_authorization: "MANDATORY_FAIL_CLOSED"`).
- If authorization returns deny, indeterminate, or timeout, the engine MUST apply `PRUNE_AND_REDACT` with `expose_existence: false`: the branch MUST be pruned immediately, node $v$ MUST NOT be expanded further, and responses/diagnostics MUST NEVER expose whether $v$ exists, its degree, its edge type, or a redacted placeholder stub.

### 4.2 Hard Traversal Bounds and Cycle Prevention

- `max_hops`: default `2`; hard ceiling `max_hops <= 3`. Requests specifying `max_hops > 3` MUST be rejected at validation time.
- `max_fanout_per_hop`: hard ceiling `<= 32` deterministically ordered neighbors per expanded node.
- `max_visited_nodes`: hard ceiling `<= 256` total visited nodes per query.
- `cycle_detection`: MUST maintain a `VISITED_SET` keyed by canonical node ID to guarantee termination on cyclic provenance graphs.

---

## 5. Falsifiable Acceptance Gates (`GATE-SR-ANN-01` .. `GATE-SR-ANN-06`)

All gates below are **SPECIFIED / NOT RUN** in Stage 1 (no runtime code or harness execution is claimed in this Draft/Candidate specification).

| Gate ID | Status | Target Contract | Falsifiable Verification Criterion |
| :--- | :--- | :--- | :--- |
| `GATE-SR-ANN-01` | `SPECIFIED / NOT RUN` | Static Ban on `GLOBAL_POST_FILTER` | Plan schema and planner unit/property tests verify `GLOBAL_POST_FILTER` cannot be constructed or emitted for any selectivity, payload size, or predicate combination; 0 occurrences across 10,000 fuzzed plans. |
| `GATE-SR-ANN-02` | `SPECIFIED / NOT RUN` | 3-State Routing & Unidirectional Escalation | Boundary tests confirm exact routing across `STATE_A` ($\hat{s}_{\text{local}} \ge 0.40, \rho_{\text{tomb}} < 0.15$), `STATE_B` (ACORN 2-hop, `max_scan_tuples <= 20000`), and `STATE_C` (payload $\le 10,240$ KiB, $\hat{s} \le s_{\min}$, or unindexed security predicate), plus unidirectional escalation and fail-closed `SCOPE_SCAN_BUDGET_EXCEEDED`. |
| `GATE-SR-ANN-03` | `SPECIFIED / NOT RUN` | Four Pre-Fusion Hard Gates | Adversarial injection of cross-tenant, tombstoned, validity-expired, and unauthorized-hop candidates yields 0 leakage into fused output (`SCOPE_ACL_VERIFIED`, `TOMBSTONE_EXCLUDED`, `VALIDITY_WINDOW_ACTIVE`, `PROVENANCE_HOP_AUTHORIZED`). |
| `GATE-SR-ANN-04` | `SPECIFIED / NOT RUN` | Conflict-Preserving Dedup & Deterministic RRF | Duplicate `(memory_id, memory_version_id)` across channels merge cleanly while distinct versions and conflicting claims are preserved with `conflict_cluster_id`; repeated runs produce byte-identical ordering under `["rrf_score DESC", "version_timestamp DESC", "memory_id ASC", "memory_version_id ASC"]`. |
| `GATE-SR-ANN-05` | `SPECIFIED / NOT RUN` | `CALIBRATED_CONVEX_V1` Guardrails & Atomic Rollback | Online Min-Max/ZMUV configs are rejected; promotion requires `min_calibration_queries >= 200`, NDCG@10 $\ge +1.5\%$, and $\text{ECE} \le 0.05$; injecting $\text{ECE} > 0.05$ triggers atomic rollback to `DETERMINISTIC_RRF_V1` within one evaluation cycle. |
| `GATE-SR-ANN-06` | `SPECIFIED / NOT RUN` | `ProvenanceGraphConstraint` (`INT-P1-06`) | Cyclic and high-fanout adversarial graphs respect `max_hops <= 3`, `max_fanout_per_hop <= 32`, `max_visited_nodes <= 256`, and `VISITED_SET`; unauthorized hops trigger `PRUNE_AND_REDACT` with `expose_existence: false` and 0 differential response leakage. |

---

## 6. Primary Engineering and Research References

1. Patel et al., *ACORN: Performant and Predicate-Agnostic Search Over Vector Embeddings and Structured Data* (SIGMOD 2024): https://arxiv.org/abs/2403.04871
2. Gollapudi et al., *Filtered-DiskANN: Graph Algorithms for Approximate Nearest Neighbor Search with Filters* (WWW 2023): https://harsha-simhadri.org/pubs/Filtered-DiskANN23.pdf
3. Qdrant, *Filtering in Vector Search Design*: https://qdrant.tech/documentation/search-design/vector-search-filtering/
4. PostgreSQL / pgvector 0.8.0 Release (Iterative Index Scans): https://www.postgresql.org/about/news/pgvector-080-released-2952/
5. pgvector Repository and Iterative Scan Documentation: https://github.com/pgvector/pgvector
6. Milvus, *Filtered Search Architecture*: https://milvus.io/docs/filtered-search.md
7. Cormack, Clarke, and Buettcher, *Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods* (SIGIR 2009): https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf
8. Bruch et al., *An Analysis of Fusion Functions for Hybrid Retrieval* (ACM TOIS / arXiv:2210.11934): https://arxiv.org/abs/2210.11934
9. Montague and Aslam, *Relevance Score Normalization for Metasearch* (CIKM 2001): https://www.ccs.neu.edu/home/jaa/papers/MontagueAs01b.pdf
