# Relation Vocabulary Governance and Provenance DAG Contract (CM18-01)

- Source: [`02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md`](../../../02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md)
- Source revision: 9953c7798df36f21b8c00d932121de092bbf43a0

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3655` (`CM18-01`, `INT-P1-06`, Owner B).
- **Stage 1 Scope**: Normative standalone contract governing relation vocabulary registration, canonical directed edge storage and inverse query derivation, and fail-closed provenance DAG acyclicity enforcement.
- **Explicit Non-Overlap**: Delegates `B-DEC-005` evidence independence, echo-chamber anti-amplification, and corroboration graph weighting to `CM17-02 (#3538)`.
- **Governing Invariants**: `I-04`, `I-05`, `I-13`, `I-14`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: All uncalibrated numeric caps and time windows are tagged `[TO_VALIDATE]`.

## 2. RelationVocabularyRegistryContractV1
1. **Versioning & Predicate ID Grammar**:
   - Registry schema follows SemVer `2.0.0`.
   - `predicate_id` MUST match `^(core|ext\.[a-z0-9_]+):[a-z][a-z0-9_]{1,62}$`.
   - `graph_layer` MUST be explicitly classified as `PROVENANCE_LINEAGE` or `DOMAIN_RELATION`.
2. **Lifecycle & Scope Isolation**:
   - State machine: `CANDIDATE -> ACTIVE -> DEPRECATED -> RETIRED`.
   - Writes using `RETIRED` or unregistered predicates MUST fail closed.
   - `cross_scope_policy` is fixed to `DENY_CROSS_SCOPE` (no cross-tenant or cross-scope relation edges).
   - Mutually exclusive domain predicates declare a shared `conflict_group_id`.
3. **Governance Caps**:
   - `min_deprecation_window_days`: `90 [TO_VALIDATE]` before `DEPRECATED -> RETIRED` transition.
   - `max_extension_predicates_per_namespace`: `128 [TO_VALIDATE]`.

## 3. CanonicalDirectedEdgeAndInversePolicyV1
1. **Canonical Single-Edge Storage**:
   - Default storage mode is `CANONICAL_SINGLE_EDGE`; reverse lookups use `DERIVED_AT_QUERY_TIME` via reverse index projection.
   - Symmetric predicates MUST normalize orientation with `source_ref.node_id < target_ref.node_id`.
2. **Whitelisted Materialized Pairs**:
   - `PAIRED_MATERIALIZED_EDGE` is permitted ONLY for registry-whitelisted predicates and MUST carry a shared `atomic_tx_group_id` plus `forget_cascade_coupled: true` so erasure or tombstoning removes both directions atomically.
   - Unapproved inverse materialization MUST be rejected fail-closed.
3. **Fanout Bound**:
   - `max_derived_inverse_fanout`: `500 [TO_VALIDATE]` per query hop.

## 4. ProvenanceDagAcyclicityAndCycleGuardV1
1. **Write-Time Acyclicity (`STRICT_FAIL_CLOSED`)**:
   - Every `PROVENANCE_LINEAGE` edge MUST satisfy `parent.causal_epoch < child.causal_epoch` and pass bounded ancestor reachability checks prior to commit.
   - `max_provenance_dag_depth`: `32 [TO_VALIDATE]`.
   - `max_write_check_visited_nodes`: `10000 [TO_VALIDATE]`.
2. **Read-Time & Cascade Bounds**:
   - `max_domain_traversal_depth`: `6 [TO_VALIDATE]`.
   - `max_forget_cascade_nodes`: `50000 [TO_VALIDATE]`.
3. **Corrupted Cycle Quarantine**:
   - If a cycle is ever observed in persisted provenance storage, traversal MUST execute `HALT_TRAVERSAL_AND_QUARANTINE_SUBGRAPH` and emit a fail-closed quarantine error without silent truncation.

## 5. Normative Error Codes
- `ERR_REL_PROV_UNREGISTERED_PREDICATE`: Predicate ID absent from registry or malformed.
- `ERR_REL_PROV_RETIRED_PREDICATE_WRITE`: Write attempted with a `RETIRED` predicate.
- `ERR_REL_PROV_DIRECTION_OR_TYPE_MISMATCH`: Endpoint node type or symmetric canonical order violated.
- `ERR_REL_PROV_UNAPPROVED_INVERSE_MATERIALIZATION`: Materialized inverse edge attempted outside whitelist.
- `ERR_REL_PROV_PAIRED_EDGE_TX_MISMATCH`: Paired materialized edges lack matching `atomic_tx_group_id` or `forget_cascade_coupled: true`.
- `ERR_REL_PROV_PROVENANCE_CYCLE_DETECTED`: Write violates `parent.causal_epoch < child.causal_epoch` or introduces a cycle.
- `ERR_REL_PROV_DAG_DEPTH_OR_BUDGET_EXCEEDED`: Depth, visited-node, fanout, or forget-cascade budget exceeded.
- `ERR_REL_PROV_CROSS_TENANT_OR_SCOPE_DENIED`: Edge crosses tenant or scope boundary (`DENY_CROSS_SCOPE`).
- `ERR_REL_PROV_CORRUPTED_CYCLE_QUARANTINED`: Persisted provenance cycle detected; subgraph quarantined.

## 6. Verification Gates
- `GATE-CM18-01-01`: Registry regex, SemVer `2.0.0`, `CANDIDATE -> ACTIVE -> DEPRECATED -> RETIRED`, and `DENY_CROSS_SCOPE` rejection tests.
- `GATE-CM18-01-02`: Canonical single-edge orientation (`source_ref.node_id < target_ref.node_id`) and query-time inverse derivation tests.
- `GATE-CM18-01-03`: Whitelisted `PAIRED_MATERIALIZED_EDGE` atomic `atomic_tx_group_id` and `forget_cascade_coupled` tests.
- `GATE-CM18-01-04`: Provenance write-time `STRICT_FAIL_CLOSED` cycle detection and `causal_epoch` monotonicity tests.
- `GATE-CM18-01-05`: Depth/visited/fanout/forget-cascade bound enforcement with `[TO_VALIDATE]` budget overrides.
- `GATE-CM18-01-06`: Corrupted persisted cycle `HALT_TRAVERSAL_AND_QUARANTINE_SUBGRAPH` fail-closed tests.
