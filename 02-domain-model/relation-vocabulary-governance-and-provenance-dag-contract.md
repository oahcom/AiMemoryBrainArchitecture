---
document_metadata:
  domain: "domain-model"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3655 (CM18-01 / INT-P1-06): RelationVocabularyRegistryContractV1, CanonicalDirectedEdgeAndInversePolicyV1, and ProvenanceDagAcyclicityAndCycleGuardV1"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3655 (CM18-01); runtime conformance remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Canonical"
    canonical_scope: "Controlled Relation vocabulary registry, single canonical directed edge storage with inverse derivation, and strict provenance DAG acyclicity closing INT-P1-06"
    canonical_scope_id: "domain-model/relation-vocabulary-governance-provenance-dag"
    canonical_scope_keywords:
      - "relation-vocabulary"
      - "canonical-directed-edge"
      - "provenance-dag"
      - "int-p1-06"
      - "cm18-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md"
    zh-CN: "docs/zh-CN/02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md"
  steward: "Owner B (Primary: Domain Model), Owner A, Owner D, Owner E, Owner F, Owner G, Owner I"
---

# Relation Vocabulary Governance, Canonical Directed Edge/Inverse Policy, and Provenance DAG Acyclicity Contract (`CM18-01` / `INT-P1-06`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3655` / `CM18-01`)
> **Authority & Boundaries**: Complements `02-domain-model/relationships-and-provenance.md`, `02-domain-model/phase-1-domain-model-freeze.md`, `02-domain-model/phase-2-domain-extension.md`, and `04-memory-compiler/compiler-overview.md` (`INT-P1-06`) via deferred Stage-2 back-links. Non-overlapping delegation: evidence independence, echo-chamber anti-inflation, and `B-DEC-005` (`CM17-02 #3538`). Strictly binds to `I-04`, `I-05`, `I-13`, `I-14`, `I-20`, `I-22`, `I-23`, `I-24`; does **not** introduce `I-25`.

## 1. `RelationVocabularyRegistryContractV1` (`I-04`, `I-13`, `I-14`)

- `registry_version`: Immutable SemVer 2.0.0; `predicate_id`: `^(core|ext\.[a-z0-9_]+):[a-z][a-z0-9_]{1,62}$`.
- `graph_layer`: Hard separation `PROVENANCE_LINEAGE | DOMAIN_RELATION` (forbids cross-layer reuse of any predicate).
- `lifecycle_state`: `CANDIDATE -> ACTIVE -> DEPRECATED -> RETIRED` (`RETIRED` blocks new writes while preserving historical read-only resolution).
- `canonical_direction` (`source_types`, `target_types`, `forward_label`), `algebraic_properties` (`PROVENANCE_LINEAGE` mandates `symmetric=false, irreflexive=true`), `cross_scope_policy` (default `DENY_CROSS_SCOPE`), `conflict_group_id`, `min_deprecation_window_days: 90 [TO_VALIDATE]`, `max_extension_predicates_per_namespace: 128 [TO_VALIDATE]`.

## 2. `CanonicalDirectedEdgeAndInversePolicyV1` & `ProvenanceDagAcyclicityAndCycleGuardV1` (`I-05`, `I-20`, `I-22`)

- **Canonical Single Edge**: Default `storage_mode: CANONICAL_SINGLE_EDGE` + `inverse_traversal_mode: DERIVED_AT_QUERY_TIME` (symmetric edges normalized by `source_ref.node_id < target_ref.node_id`). `PAIRED_MATERIALIZED_EDGE` requires `allow_explicit_materialization == true` plus `paired_edge_tx_invariant` (`atomic_tx_group_id` + `forget_cascade_coupled: true`); cross-tenant fails closed; `max_derived_inverse_fanout: 500 [TO_VALIDATE]`.
- **Provenance DAG Acyclicity (`INT-P1-06`)**: `provenance_layer_acyclic: true`, `domain_layer_cycles_allowed: true`, `mixed_layer_traversal_prohibited_in_forget: true`; `write_time_cycle_check: STRICT_FAIL_CLOSED` (no self-loop, `parent.causal_epoch < child.causal_epoch`, ancestor unreachability); `[TO_VALIDATE]` caps (`max_provenance_dag_depth: 32`, `max_write_check_visited_nodes: 10000`, `max_domain_traversal_depth: 6`, `max_forget_cascade_nodes: 50000`); `corrupted_cycle_quarantine_action: HALT_TRAVERSAL_AND_QUARANTINE_SUBGRAPH`.
- **9 Fail-Closed Error Codes (`ERR_REL_PROV_*`)**: `UNREGISTERED_PREDICATE`, `RETIRED_PREDICATE_WRITE`, `DIRECTION_OR_TYPE_MISMATCH`, `UNAPPROVED_INVERSE_MATERIALIZATION`, `PAIRED_EDGE_TX_MISMATCH`, `PROVENANCE_CYCLE_DETECTED`, `DAG_DEPTH_OR_BUDGET_EXCEEDED`, `CROSS_TENANT_OR_SCOPE_DENIED`, `CORRUPTED_CYCLE_QUARANTINED`.

## 3. Falsifiable Acceptance Gates (`GATE-CM18-01-01`..`06`)

- `GATE-CM18-01-01`: Unregistered, case-variant, or `RETIRED` predicate writes trigger `UNREGISTERED_PREDICATE` / `RETIRED_PREDICATE_WRITE`.
- `GATE-CM18-01-02`: Physical edge count stays `1` with equivalent forward/inverse views; unapproved inverse triggers `UNAPPROVED_INVERSE_MATERIALIZATION`.
- `GATE-CM18-01-03`: Approved materialized inverse commits atomically or leaves zero ghost residue under single-side fault / Forget cascade.
- `GATE-CM18-01-04`: Self-loop/k-hop/causal inversion in `PROVENANCE_LINEAGE` triggers `PROVENANCE_CYCLE_DETECTED`; `DOMAIN_RELATION` allows cycles and Forget never crosses layers.
- `GATE-CM18-01-05`: Cross-tenant/scope triggers `CROSS_TENANT_OR_SCOPE_DENIED`; depth overflow & corrupted cycles halt cleanly within budget.
- `GATE-CM18-01-06`: Zero `I-25`, full `[TO_VALIDATE]` (`I-22`), and 1:1 `docs/en/` & `docs/zh-CN/` parity (`I-23`/`I-24`).
