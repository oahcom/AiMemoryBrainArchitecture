---
document_metadata:
  steward: "Owner B"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md"
---
# Relation Vocabulary Governance and Provenance DAG Contract (CM18-01)

- Source: [`02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md`](../../../02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md)
- Source revision: c323a2fde81c64916512b3fbe94da3cd5db85ec6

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
   - Writes using `RETIRED` or unregistered predicates MUST fail closed. `RETIRED` predicates MUST NOT be reactivated or rebound to a different identity tuple, while historical edges MUST remain resolvable through read-only compatibility via their immutable identity mapping.
   - `cross_scope_policy` defaults to `DENY_CROSS_SCOPE` (default deny; cross-tenant edges are unconditionally denied). Same-tenant cross-scope relations are permitted ONLY when a predicate opts into `EXPLICIT_SHARED_AUTH_ONLY` with an explicit sharing authorization grant (`explicit_sharing_grant_ref`) and verifiable dual-endpoint authorization proof; missing, expired, or unverifiable authorization fails closed.
   - Mutually exclusive domain predicates declare a shared `conflict_group_id`.
3. **Governance Caps**:
   - `min_deprecation_window_days`: `90 [TO_VALIDATE]` before `DEPRECATED -> RETIRED` transition.
   - `max_extension_predicates_per_namespace`: `128 [TO_VALIDATE]`.

4. **Canonical Identity Compatibility**:
   - The existing immutable identity tuple `(registry_id, namespace, relation_type, semver)` and the two-tier namespaces `aimba.core.rel/*` / `ext.<org>.<pack>/*` remain authoritative. `registry_version` versions the registry snapshot and MUST NOT replace the per-relation `semver`.
   - `predicate_id` MUST match the Issue grammar `^(core|ext\.[a-z0-9_]+):[a-z][a-z0-9_]{1,62}$`. It is a stable lookup key bound one-to-one to the complete identity tuple in the pinned registry snapshot; it is not a replacement identity and MUST NOT be reconstructed through lossy namespace normalization. The extension alias-to-`ext.<org>.<pack>` binding MUST be explicit and immutable in that snapshot. Missing, ambiguous, or colliding bindings fail closed.
5. **Direction and Algebraic Semantics**:
   - `canonical_direction` MUST declare non-empty `source_types`, `target_types`, and `forward_label`; endpoint types are checked against both actual endpoints before write and before inverse projection.
   - `algebraic_properties` MUST declare `symmetric`, `irreflexive`, `transitive`, and `functional`. `PROVENANCE_LINEAGE` MUST set `symmetric=false` and `irreflexive=true`. `DOMAIN_RELATION` may contain cycles where its registered semantics permit them.
   - For `symmetric=true`, `source_types` and `target_types` MUST be equal sets. `functional=true` means at most one target per canonical source within the same Scope and overlapping valid-time interval; it does not imply inverse-functionality. `transitive=true` declares a logical query entailment and MUST NOT silently materialize transitive closure edges.
   - A `conflict_group_id` groups mutually exclusive predicates. Conflict detection MUST use the registered group plus canonical endpoint identity, scope, and overlapping valid-time interval; a conflicting write MUST produce an auditable conflict and MUST NOT silently overwrite another relation.

## 3. CanonicalDirectedEdgeAndInversePolicyV1
1. **Canonical Single-Edge Storage**:
   - Default storage mode is `CANONICAL_SINGLE_EDGE`; reverse lookups use `DERIVED_AT_QUERY_TIME` via reverse index projection.
   - Symmetric predicates MUST normalize orientation with `source_ref.node_id < target_ref.node_id`.
2. **Whitelisted Materialized Pairs**:
   - `PAIRED_MATERIALIZED_EDGE` is permitted ONLY for registry-whitelisted predicates and MUST carry a shared `atomic_tx_group_id` plus `forget_cascade_coupled: true` so erasure or tombstoning removes both directions atomically.
   - Unapproved inverse materialization MUST be rejected fail-closed.
3. **Fanout Bound**:
   - `max_derived_inverse_fanout`: `500 [TO_VALIDATE]` per query hop.
4. **Endpoint Authorization and Scope Proof**:
   - Before either forward or inverse traversal, the reader MUST be authorized for both endpoint references and the pinned registry entry. Authorization MUST precede result counts, fanout disclosure, and node/edge existence distinctions.
   - Every validation, write, or traversal operation MUST explicitly supply the target operation's `predicate_id` (never omitted) and unconditionally match it against `scope_isolation_proof.predicate_id`; `scope_isolation_proof` MUST bind that exact `predicate_id`, both endpoint tenant and scope references, and carry an `authorization_decision_ref` for the dual-endpoint authorization decision; per-predicate `cross_scope_policy` is evaluated strictly against that bound registry entry and MUST NOT be inherited across other predicates. Cross-tenant edges are unconditionally denied. Under default `DENY_CROSS_SCOPE`, cross-scope relation edges are denied; under `EXPLICIT_SHARED_AUTH_ONLY`, same-tenant cross-scope edges additionally require `cross_scope_authorized: true`, an `explicit_sharing_grant_ref`, and a trusted-boundary `explicit_sharing_grant_verification` record carrying explicit bindings to `grant_ref`, `predicate_id`, `source_tenant_ref`, `target_tenant_ref`, `source_scope_ref`, `target_scope_ref`, trusted allowlisted `issuer_ref`, caller-bound `principal_ref`, `permitted_operation`, validity window (`issued_at_epoch_ms <= now < expires_at_epoch_ms`), non-revocation (`revocation_checked: true`, `revoked: false`), decision freshness (`decision_freshness_verified: true`), and a verifiable cryptographic attestation (`attestation_mac`) over those bound fields so grants cannot be forged or replayed across predicates, endpoints, or principals. A caller-supplied string reference plus boolean alone MUST NEVER constitute self-authorizing proof. A caller's access to one endpoint MUST NOT imply access to the other; missing, expired, revoked, or unverifiable proof fails closed with `ERR_REL_PROV_CROSS_TENANT_OR_SCOPE_DENIED`.
   - **Cryptographic Attestation Protocol (`cm18-grant-hmac-sha256-v1`) & Issuer-Key Lifecycle**: `attestation_mac` MUST be a 64-character lowercase hex `HMAC-SHA256` digest computed over UTF-8 canonical compact JSON (`separators=(",", ":")`, `sort_keys=True`, `ensure_ascii=True`) of all `explicit_sharing_grant_verification` fields excluding `attestation_mac` (`attestation_protocol_version`, `decision_freshness_verified`, `expires_at_epoch_ms`, `grant_ref`, `issued_at_epoch_ms`, `issuer_ref`, `key_id`, `max_revocation_staleness_ms`, `permitted_operation`, `predicate_id`, `principal_ref`, `revocation_checked`, `revocation_checked_at_epoch_ms`, `revoked`, `source_scope_ref`, `source_tenant_ref`, `target_scope_ref`, `target_tenant_ref`), verified using constant-time comparison (`hmac.compare_digest`). Each allowlisted `issuer_ref` binds strictly to its own authorized active `key_id -> key_material` set (no cross-issuer key confusion); production keys MUST be provisioned and rotated via KMS/secret-store (never hardcoded in production), and revoked or compromised `key_id`s MUST be rejected fail-closed immediately.
   - **Revocation Freshness & Post-Issuance Revocation Enforcement**: Signed issuance claims alone do not prove use-time validity. Every verification MUST enforce BOTH bounded revocation freshness (`issued_at_epoch_ms <= revocation_checked_at_epoch_ms <= now_epoch_ms` and `now_epoch_ms - revocation_checked_at_epoch_ms <= max_revocation_staleness_ms`, with `max_revocation_staleness_ms <= 60000`) AND live authoritative revocation introspection at use time (`grant_ref` MUST NOT be present in the authoritative revoked-grant set); any post-issuance revocation or stale revocation check fails closed with `ERR_REL_PROV_CROSS_TENANT_OR_SCOPE_DENIED`.
   - The reverse view is a query projection of the same canonical edge, not a second predicate or independently mutable fact. Symmetric edges are stored once using the lexicographically smaller `node_id` as source; a self-edge is rejected when `irreflexive=true`.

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
4. **Layer Isolation and Forget**:
   - `PROVENANCE_LINEAGE` is a directed acyclic graph; `DOMAIN_RELATION` cycles are not provenance cycles. A predicate or edge MUST belong to exactly one graph layer, and mixed-layer traversal is prohibited.
   - Forget dependency discovery MUST traverse the bounded `PROVENANCE_LINEAGE` closure only. It MUST NOT traverse `DOMAIN_RELATION` edges as causal lineage. Every traversal carries a `visited_set`; depth, visited-node, and cascade budgets are hard limits, and exhaustion fails closed rather than returning a silently truncated closure.
5. **Concurrent Write Linearization**:
   - Cycle validation and insertion MUST share one serialization boundary (e.g. serializable transaction or graph-partition CAS/epoch). The ancestor-reachability check MUST be evaluated against the same linearized graph state that the edge commit extends; concurrent individually-valid writes MUST NOT jointly create a cycle.
   - The target revision and required provenance edge set MUST commit atomically, or through a transactional outbox with an explicit non-published/incomplete state. A derived target MUST NOT be reported complete while lineage is missing.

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
- `GATE-CM18-01-01`: Registry schema validates the exact `predicate_id` grammar, immutable identity binding, SemVer snapshot version, lifecycle enum, and `DENY_CROSS_SCOPE`; unregistered and `RETIRED` writes fail closed at the registry semantic boundary.
- `GATE-CM18-01-02`: Canonical single-edge orientation (`source_ref.node_id < target_ref.node_id`) and query-time inverse derivation tests.
- `GATE-CM18-01-03`: Only an explicitly approved predicate can use `PAIRED_MATERIALIZED_EDGE`; both writes and Forget deletion share `atomic_tx_group_id` and `forget_cascade_coupled=true`.
- `GATE-CM18-01-04`: Provenance write-time `STRICT_FAIL_CLOSED`, no-self/ancestor-cycle checks, `causal_epoch` monotonicity, graph-layer isolation, and concurrent-write linearization.
- `GATE-CM18-01-05`: Both-endpoint tenant/Scope authorization and depth/visited/fanout/Forget budgets fail closed; all uncalibrated numeric values retain `[TO_VALIDATE]`.
- `GATE-CM18-01-06`: A persisted provenance cycle halts traversal and quarantines the affected subgraph; no silent truncation or mixed-layer Forget traversal is allowed.

## 7. Machine-Readable Schema and Test Boundary
- Normative schema: `02-domain-model/schemas/relation-vocabulary-registry-v1.schema.json` (JSON Schema Draft 2020-12). It validates the registry entry shape, identity fields, layer/algebraic constraints, canonical-edge policy, paired-edge transaction envelope, provenance DAG policy, budget annotations, and error-code vocabulary.
- Schema conformance tests: `python -m pytest -q scripts/test_relation_vocabulary_contract.py`.
- JSON Schema does not prove registry-snapshot membership, cross-record identity uniqueness, authorization, transactional atomicity, concurrent reachability, or runtime quarantine. Those remain mandatory semantic/runtime enforcement obligations and MUST NOT be represented as already implemented by this schema-only Stage 1 artifact.
- All numeric limits and deprecation windows remain `[TO_VALIDATE]`; this contract introduces no `I-25` and does not authorize implementation in `crates/**`.
