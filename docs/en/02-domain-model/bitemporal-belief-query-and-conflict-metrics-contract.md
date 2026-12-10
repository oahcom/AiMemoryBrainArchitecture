---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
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
      last_verification_note: "Draft/Candidate Stage-1 normative contract for Issue #3422 (CM15-06): Bitemporal Belief Query (AS_OF/BELIEF_DIFF), Scope-Prefixed Temporal Index Privacy, and Multi-Metric Conflict Detection."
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
    canonical_scope: "Normative Stage-1 design contract and falsifiable acceptance gates for Bitemporal Belief Query (AS_OF/BELIEF_DIFF), Scope-Prefixed Temporal Index Privacy, and Multi-Metric Conflict Detection (Issue #3422 / CM15-06)"
    canonical_scope_id: "domain-model/bitemporal-belief-query-scope-temporal-index-conflict-metrics"
    canonical_scope_keywords:
      - bitemporal-belief-query
      - as-of-belief-diff
      - scope-prefixed-temporal-index
      - conflict-detection-metrics
      - zero-t-forget-oracle
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/bitemporal-belief-query-and-conflict-metrics-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/bitemporal-belief-query-and-conflict-metrics-contract.md"
---

# Bitemporal Belief Query (AS_OF/BELIEF_DIFF), Scope-Prefixed Temporal Index Privacy, and Multi-Metric Conflict Detection Contract

- Version: 1.0.0-draft
- Status: **Draft / Candidate** (proposed normative architecture target; not final SSOT until merged and Owner-approved)
- Source: [Normative source specification](../../../02-domain-model/bitemporal-belief-query-and-conflict-metrics-contract.md)
- Source revision: 6d44c0e2251cbe4a0ada637afb4e500608a9485c
- Scope: Stage 1 standalone zero-collision normative contract and falsifiable acceptance gates (`GATE-CM-TMP-01..06`) for Issue #3422 (`CM15-06`); zero edits to `epistemic-and-temporal-semantics.md` or `crates/**`, and strictly within `I-01..I-24`.

## 1. Authority Boundaries and Grounding

1. **Owner Partitioning**: **Owner B (Domain Model)** is the primary owner of this specification. Co-signatories are **Owner D (Governance)** for Forget historical override and zero `t_forget` oracle enforcement, **Owner F (Retrieval)** for temporal index leading-key pushdown and query operators, and **Owner I (Auth)** for cross-Scope statistical side-channel isolation.
2. **Stage 1 Zero-Collision Scope**: This standalone specification closes the three gaps identified in [Epistemic and Temporal Semantics](epistemic-and-temporal-semantics.md) (L134, L198, L210) for Issue #3422 (`CM15-06`) without modifying [Epistemic and Temporal Semantics](epistemic-and-temporal-semantics.md) or `crates/**`. Stage 2 back-links into [Epistemic and Temporal Semantics](epistemic-and-temporal-semantics.md) remain deferred until overlapping open PRs merge. All rules operate strictly within `I-01..I-24`; no new invariant is introduced.
3. **External Verifiable References**: Bitemporal SQL and database semantics align with [Kulkarni & Michels (ACM SIGMOD Record, 2012) — Temporal Features in SQL:2011](https://sigmodrecord.org/2012/09/30/temporal-features-in-sql2011/), [Richard T. Snodgrass — Developing Time-Oriented Database Applications in SQL](https://cs.arizona.edu/~rts/tdbbook.pdf), [XTDB Documentation — Bitemporal Time in XTDB](https://docs.xtdb.com/about/time-in-xtdb.html), [Datomic Documentation — Overview](https://docs.datomic.com/datomic-overview.html), and [Rasmussen et al. (arXiv:2501.13956) — Zep](https://arxiv.org/abs/2501.13956); interval algebra and conflict evaluation align with [James F. Allen (CACM 1983)](https://cse.unl.edu/~choueiry/Documents/Allen-CACM1983.pdf), [SemEval-2013 Task 1: TempEval-3](https://aclanthology.org/S13-2013.pdf), [Chen et al. (arXiv:2312.11053)](https://arxiv.org/abs/2312.11053), and [PubMed 23524645](https://pubmed.ncbi.nlm.nih.gov/23524645/).

## 2. `BitemporalBeliefQueryContract` (`I-15`, `I-20`)

### 2.1 Four Orthogonal Time Axes (`I-15`)

Every temporal Claim record MUST maintain four strictly orthogonal time axes and MUST NOT conflate or substitute one axis for another:

| Axis | Field | Semantics |
|---|---|---|
| 1. Event Time | `event_time` | Real-world occurrence time (normalized via `TimeValue`; may carry bounded uncertainty) |
| 2. Recorded Time | `recorded_time` | Immutable timestamp of initial durable ingestion into the system |
| 3. Valid Interval | `valid_interval` | Default half-open interval `[valid_start, valid_end)` during which the proposition holds (`TimeValue`) |
| 4. Canonical Commit Time | `canonical_commit_time` | Canonical state commit visibility timestamp driving transaction-time `known_by` queries |

### 2.2 Formal `AS_OF` and `BELIEF_DIFF` Operators

1. **`AS_OF(scope_id, known_by = T2, valid_at = T)`**: MUST return the authorized belief slice within `scope_id` consisting of Claims whose `canonical_commit_time <= T2`, whose `valid_interval` satisfies non-disjoint temporal evaluation against `T` via `evaluate_temporal_overlap`, and that are not overridden by Forget.
2. **`BELIEF_DIFF(scope_id, known_by_a, known_by_b, valid_at = T)`**: MUST compute the deterministic epistemic delta between `AS_OF(scope_id, known_by_a, valid_at = T)` and `AS_OF(scope_id, known_by_b, valid_at = T)`, classifying each changed Claim into `ADDED`, `RETRACTED`, `SUPERSEDED`, or `CONFLICT_STATE_CHANGED` (`CONFLICT_OPENED | CONFLICT_RESOLVED`).
3. Both operators MUST reject missing or unauthorized `scope_id` fail-closed before accessing any temporal index.

### 2.3 Forget Absolute Historical Override and Zero `t_forget` Existence Oracle (`I-20`)

1. Once a record is forgotten under Owner D/I authority, it MUST be invisible across **all** historical `AS_OF(scope_id, known_by = T2, valid_at = T)` and `BELIEF_DIFF` queries, including all timestamps `T2 < t_forget`.
2. Query responses MUST NOT emit differentiated error codes (such as `FORGOTTEN_AT_T`), redacted tombstones, or count placeholders revealing that a record previously existed or was forgotten at `t_forget`. A forgotten record MUST be externally indistinguishable from a record that never existed.

## 3. `TemporalIndexScopePrivacyContract` (`I-13`)

1. **Mandatory Leading-Key Pre-Filter Pushdown**: Every temporal index and interval index (B-Tree, GiST, or interval tree) MUST define `scope_id` as its leftmost leading key `(scope_id, ...)` and MUST enforce pre-filter pushdown at the storage-engine access-path layer.
2. **Prohibition of Post-Filtering**: Performing a global time-range scan followed by application-layer post-filtering on `scope_id` MUST NOT be permitted.
3. **Zero Cross-Scope Statistical Side Channels**: Storage and retrieval layers MUST NOT maintain or expose cross-`scope_id` shared time-bucket histograms, cross-scope cardinality estimators, or shared cache-hit-rate telemetry that allow inferring event presence or temporal density in another Scope.

## 4. `ConflictDetectionMetricsContract` (`I-14`, `I-22`)

### 4.1 Allen Interval Overlap Family and Predicate Cardinality

1. **Allen Overlap Family Binding**: Conflict candidacy MUST bind to the Allen interval algebra overlap family (`overlaps`, `during`, `starts`, `finishes`, `equals`, `contains`), evaluated symbolically via `evaluate_temporal_overlap` (`DEFINITELY_OVERLAPPING` or `POSSIBLY_OVERLAPPING`).
2. **Predicate Cardinality Distinction**:
   - **Functional predicates** (single-valued at any valid instant, such as current primary employer or primary residence): distinct incompatible object values over overlapping `valid_interval` windows MUST trigger `ConflictSet` generation without silent overwrite (`I-14`).
   - **Open multi-valued predicates**: concurrent distinct values over overlapping windows MAY coexist unless explicit semantic opposition or polarity incompatibility holds.
3. **Adjacent Non-Overlapping Evolution**: Adjacent half-open intervals `[t1, t2)` and `[t2, t3)` satisfy Allen `meets` / `met-by` (`DEFINITELY_DISJOINT`) and MUST NOT be classified as conflicts.

### 4.2 Abolition of Single F1 and Three Separated Evaluation Metrics

Evaluation gates MUST NOT collapse asymmetric conflict risks into a single composite F1 score. Every conflict detection benchmark MUST declare its reproducible public dataset and workload profile (`I-22`) and MUST report three separated falsifiable metrics:

| Metric | Definition | Normative Threshold |
|---|---|---|
| **MCR** (Missed Conflict Rate) | Fraction of true ground-truth conflicts missed by the detector | `<= 2%` for functional predicates; `<= 5%` for open predicates |
| **FCR** (False Conflict Rate) | Fraction of emitted `ConflictSet` proposals that are not genuine conflicts | `<= 10%` |
| **TNER** (Temporal Non-Overlap Error Rate) | Fraction of consecutive non-overlapping legal evolutions (e.g., `[t1, t2)` and `[t2, t3)`) misclassified as conflicts | `<= 5%` |

## 5. Falsifiable Acceptance Gates (`GATE-CM-TMP-01..06`)

All six acceptance gates MUST fail on a deliberate counterexample and pass on conforming inputs:

| Gate ID | Target Requirement | Invariants | Falsification / Pass Condition |
|---|---|---|---|
| `GATE-CM-TMP-01` | Four orthogonal time axes and `AS_OF`/`BELIEF_DIFF` semantics | `I-15` | Contract declares `event_time`, `recorded_time`, `valid_interval [valid_start, valid_end)`, and `canonical_commit_time` orthogonally and specifies deterministic `AS_OF` and `BELIEF_DIFF` outputs. |
| `GATE-CM-TMP-02` | Forget absolute historical override and zero `t_forget` oracle | `I-20` | Forgotten records are absent for all `T2` (including `T2 < t_forget`); responses emit zero differentiated codes, tombstones, or count placeholders revealing `t_forget`. |
| `GATE-CM-TMP-03` | Scope-prefixed temporal index pushdown and zero statistical leakage | `I-13` | All temporal/interval indexes enforce `(scope_id, ...)` leading-key pre-filter pushdown; global scan + post-filter and cross-scope histograms/cardinality leaks are explicitly prohibited. |
| `GATE-CM-TMP-04` | Allen overlap family and predicate cardinality rules | `I-14` | Conflict triggers bind Allen overlap relations and distinguish functional vs. open predicates; adjacent `[t1, t2)` and `[t2, t3)` evaluate `DEFINITELY_DISJOINT` and never trigger conflict. |
| `GATE-CM-TMP-05` | Three separated conflict evaluation metrics | `I-14`, `I-22` | Gates report `MCR` (`<= 2%` functional / `<= 5%` open), `FCR <= 10%`, and `TNER <= 5%` separately with workload declaration; single-F1 masking fails closed. |
| `GATE-CM-TMP-06` | Stage 1 bilingual and pure-arch parity | `I-23`, `I-24` | Root spec and `docs/{en,zh-CN}/` mirrors align 1:1:1 on heading tree, RFC 2119 verbs, and `Source revision` blob SHA; zero `crates/**` edits and zero invariants beyond `I-01..I-24`. |
