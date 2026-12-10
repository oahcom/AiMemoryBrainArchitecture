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

- Version: 1.0.0-draft | Status: **Draft / Candidate** (not final SSOT until accepted by Owners F, D, I) | Issue: `#3412` (`SR17-03`)
- Source: [Normative source specification](../../../05-memory-runtime/scoped-ann-prefilter-and-conflict-preserving-fusion-contract.md) | Source revision: 3cccf27eacb345d356aa58ac3ab2f020c5e51b5b
- Stage 1 boundary: standalone contract + EN/ZH-CN mirrors only; Stage 2 pointer updates (`05-memory-runtime/retrieval-engine.md` L95–115, L166) are deferred. Orthogonal to `SR15-03` (`#3337`, read-only `tombstone_ratio`), `SR16-02` (`#3374`), and `SR16-06` (`#3378`). Zero edits to `crates/**` or `INDEX.md`.

## 1. Purpose, Invariants, and Ownership
Primary Owner: **Owner F** (Memory Runtime); Co-Owners: **Owner D** (Memory Brain) and **Owner I** (Security Governance).
- **`I-05`**: Every ANN search, exact scan, fusion candidate, and provenance hop MUST enforce `tenant_id` and `ScopeFilterBitmap` isolation before admission; unauthorized existence MUST NEVER leak.
- **`I-12`**: Multi-channel fusion MUST preserve conflicting claims and competing versions; deduplication MUST key strictly on `(memory_id, memory_version_id)` and MUST NOT collapse distinct versions or competing claims.
- **`I-13` / `I-14`**: Expired/revoked versions MUST be excluded by `VALIDITY_WINDOW_ACTIVE`; tombstoned/forgotten records MUST be excluded by `TOMBSTONE_EXCLUDED` and factored into $\rho_{\text{tomb}}$.
- **`I-20` / `I-22` / `I-23` / `I-24`**: Fusion ranking MUST be deterministic; unindexed security predicates, budget exhaustion, calibration regression, and unauthorized hops MUST fail closed; graph traversal MUST obey hard bounds with cycle detection.

## 2. Three-State `ScopedAnnExecutionPlan` (Static Ban on `GLOBAL_POST_FILTER`)
Query planner MUST statically forbid `GLOBAL_POST_FILTER` and resolve every scoped vector query to one of three states using `ScopeFilterBitmap`, $\hat{s}_{\text{local}} \in [0,1]$, $\rho_{\text{tomb}} \in [0,1)$ (read-only from `SR15-03`), `scoped_payload_kib`, `has_unindexed_security_predicate`, and `gamma > 1.0`, with $s_{\min} = \frac{1}{\gamma}(1 - \rho_{\text{tomb}})$:

| State | Entry Condition | Execution & Escalation |
|---|---|---|
| `STATE_C_SCOPED_EXACT_SCAN` | `scoped_payload_kib <= 10240` (10 MiB), $\hat{s}_{\text{local}} \le s_{\min}$, or `has_unindexed_security_predicate == true`. | Planner MUST select `STATE_C` whenever any condition holds. SIMD exact scan MUST run over `ScopeFilterBitmap`-admitted records only; budget overrun MUST fail closed with `SCOPE_SCAN_BUDGET_EXCEEDED` and MUST NOT fall back to `GLOBAL_POST_FILTER` or oscillate back to `STATE_B`/`STATE_A`. |
| `STATE_A_PHYSICAL_SHARD_ANN` | Not `STATE_C`, $\hat{s}_{\text{local}} \ge 0.40 \land \rho_{\text{tomb}} < 0.15$, and isolated physical shard match. | Planner MUST select `STATE_A` iff all hold. Traversal MUST stay in physical shard and verify `ScopeFilterBitmap` inline before top-$k$ admission; unidirectional escalation to `STATE_B`/`STATE_C`. |
| `STATE_B_FILTERED_GRAPH_ITER` | Intermediate selectivity ($s_{\min} < \hat{s}_{\text{local}} < 0.40$) or $\rho_{\text{tomb}} \ge 0.15$ when `STATE_C` is not triggered. | Planner MUST select `STATE_B`. MUST use ACORN 2-hop predicate subgraph expansion with `max_scan_tuples <= 20000`; on exhaustion or disconnected subgraphs, MUST escalate unidirectionally to `STATE_C` or fail closed with `SCOPE_SCAN_BUDGET_EXCEEDED`. |

## 3. `MultiChannelFusionContract` (Conflict-Preserving Deterministic Fusion)
All channels MUST pass through `MultiChannelFusionContract`. Every candidate MUST pass four pre-fusion hard gates before scoring (failing any gate MUST drop the candidate immediately): (1) `SCOPE_ACL_VERIFIED`, (2) `TOMBSTONE_EXCLUDED`, (3) `VALIDITY_WINDOW_ACTIVE`, (4) `PROVENANCE_HOP_AUTHORIZED`.
- **Conflict-Preserving Dedup (`I-12`)**: Deduplication MUST key strictly on `(memory_id, memory_version_id)`. Conflicting claims retained MUST share `conflict_cluster_id`.
- **`DETERMINISTIC_RRF_V1` (Default)**: $\text{rrf\_score}(d) = \sum_{c} \frac{1}{60 + r_c(d)}$; ties MUST break by `["rrf_score DESC", "version_timestamp DESC", "memory_id ASC", "memory_version_id ASC"]`.
- **`CALIBRATED_CONVEX_V1` (Opt-In)**: Deployment MAY enable only with offline `TM2C2` min-max bounds (`min_calibration_queries >= 200`), $\Delta \text{NDCG@10} \ge +1.5\%$, and $\text{ECE} \le 0.05$. `ONLINE_MIN_MAX` and `ONLINE_ZMUV` MUST NOT be used. If $\text{ECE} > 0.05$, artifacts are missing, or metrics regress, runtime MUST atomically roll back to `DETERMINISTIC_RRF_V1`.

## 4. `ProvenanceGraphConstraint` (`INT-P1-06`)
Before traversing $(u \to v)$ or inspecting $v$, engine MUST verify per-hop authorization (`MANDATORY_FAIL_CLOSED`). On deny, indeterminate, or timeout, engine MUST apply `PRUNE_AND_REDACT` with `expose_existence: false`: branch MUST be pruned, $v$ MUST NOT be expanded, and diagnostics MUST NEVER expose $v$'s existence, degree, edge type, or stub.
- **Bounds**: `max_hops` default `2`, hard cap `<= 3` (`> 3` MUST be rejected); `max_fanout_per_hop <= 32`; `max_visited_nodes <= 256`; `cycle_detection` MUST maintain `VISITED_SET` by canonical node ID.

## 5. Falsifiable Acceptance Gates (`GATE-SR-ANN-01` .. `06`, `SPECIFIED / NOT RUN`)
| Gate | Target Contract | Falsifiable Verification Criterion |
|---|---|---|
| `GATE-SR-ANN-01` | Static Ban on `GLOBAL_POST_FILTER` | 0 occurrences across 10,000 fuzzed plans for any selectivity, payload size, or predicate combination. |
| `GATE-SR-ANN-02` | 3-State Routing & Escalation | Exact routing across `STATE_A`/`STATE_B` (`max_scan_tuples <= 20000`)/`STATE_C`, unidirectional escalation, fail-closed `SCOPE_SCAN_BUDGET_EXCEEDED`. |
| `GATE-SR-ANN-03` | Four Pre-Fusion Hard Gates | Adversarial cross-tenant, tombstoned, expired, and unauthorized-hop candidates yield 0 leakage into fused output. |
| `GATE-SR-ANN-04` | Conflict-Preserving Dedup & RRF | `(memory_id, memory_version_id)` dedup preserves competing claims with `conflict_cluster_id`; byte-identical tie-break ordering. |
| `GATE-SR-ANN-05` | `CALIBRATED_CONVEX_V1` & Rollback | `ONLINE_MIN_MAX`/`ONLINE_ZMUV` rejected; requires `>= 200` queries, `+1.5%` NDCG@10, `ECE <= 0.05`; `ECE > 0.05` rolls back atomically. |
| `GATE-SR-ANN-06` | `ProvenanceGraphConstraint` (`INT-P1-06`) | Enforces `max_hops <= 3`, `fanout <= 32`, `visited <= 256`, `VISITED_SET`; unauthorized hops trigger `PRUNE_AND_REDACT` with 0 differential leakage. |

## 6. Primary Engineering and Research References
- Patel et al., [*ACORN*](https://arxiv.org/abs/2403.04871) (SIGMOD 2024) | Gollapudi et al., [*Filtered-DiskANN*](https://harsha-simhadri.org/pubs/Filtered-DiskANN23.pdf) (WWW 2023) | [Qdrant Filtering](https://qdrant.tech/documentation/search-design/vector-search-filtering/)
- [pgvector 0.8.0](https://www.postgresql.org/about/news/pgvector-080-released-2952/) & [repo](https://github.com/pgvector/pgvector) | [Milvus Filtered Search](https://milvus.io/docs/filtered-search.md) | Cormack et al., [*RRF*](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf) (SIGIR 2009) | Bruch et al., [*Hybrid Retrieval Fusion*](https://arxiv.org/abs/2210.11934) | Montague & Aslam, [*Score Normalization*](https://www.ccs.neu.edu/home/jaa/papers/MontagueAs01b.pdf)
