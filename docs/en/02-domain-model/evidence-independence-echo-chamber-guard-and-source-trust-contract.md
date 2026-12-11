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
      last_verification_note: null
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/evidence-independence-echo-chamber-guard-and-source-trust-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/evidence-independence-echo-chamber-guard-and-source-trust-contract.md"
---
- Source: [`02-domain-model/evidence-independence-echo-chamber-guard-and-source-trust-contract.md`](../../../02-domain-model/evidence-independence-echo-chamber-guard-and-source-trust-contract.md)
- Source revision: 9041ee733f334dfcc2a1dce39ee11cbcb96d3b76

# Evidence Independence, Echo-Chamber Anti-Inflation Guard & Source Trust Decay Contract (`CM17-02`)

- **Tracking Issue**: `#3538` (`CM17-02`, closes `B-DEC-005` in `13-engineering-decisions/decision-register.md`)
- **Stage 1 Zero-Collision Delivery**: Standalone domain-model contract resolving `B-DEC-005` and `TO_VALIDATE` gaps in `02-domain-model/relationships-and-provenance.md`, `02-domain-model/epistemic-and-temporal-semantics.md`, and `13-engineering-decisions/decision-register.md` (Stage 2 back-links deferred until overlapping open PRs land).
- **Explicit Zero-Overlap Boundary**: Provenance DAG cycle detection, topological ordering, and lineage compaction are strictly delegated to `CM15-02 (#3418)`.
- **Invariants**: `I-04`, `I-05`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Owners**: Primary `Owner B`; Co-signers `Owner D`, `Owner E`, `Owner F`, `Owner I`.

## 1. `SourceEvidenceEdgeIdentityGranularityContract` (`B-DEC-005`)

Three distinct first-class identity types enforce UUIDv7 primary IDs and deterministic SHA256 deduplication keys:

- **`SourceRef`**: `source_id` (UUIDv7), `source_origin_class` (`EXTERNAL_HUMAN | EXTERNAL_SYSTEM | INTERNAL_AGENT_RECALL | DERIVED_COMPILER`), `source_dedup_key` (SHA256).
- **`EvidenceRecordRef`**: `evidence_record_id` (UUIDv7), `bound_source_id`, `evidence_dedup_key` (SHA256), `captured_at_utc`.
- **`ProvenanceEdgeRef`**: `provenance_edge_id` (UUIDv7), `from_node_id`, `to_node_id`, `activity_id`, `edge_dedup_key` (SHA256), `upstream_dag_policy_ref: "CM15-02 (#3418)"`.

## 2. `EvidenceIndependenceAndEchoChamberAntiInflationContract`

- **3-Class Independence Taxonomy**: `INDEPENDENT_EXTERNAL_SOURCE | CORRELATED_SAME_ORIGIN | SELF_ECHO_DERIVED`.
- **Root-Cluster Deduplication**: Corroboration aggregates over common-ancestor `root_cluster_id` rather than raw evidence count; governed by `correlated_cluster_discount_alpha [TO_VALIDATE]`, `max_cluster_cumulative_weight [TO_VALIDATE]`, and `min_independent_clusters_for_verified [TO_VALIDATE]`.
- **Hard Self-Echo Guard & `UNKNOWN` Lineage Fail-Closed (`relationships-and-provenance.md`)**: Any evidence classified as `SELF_ECHO_DERIVED` (e.g., `INTERNAL_AGENT_RECALL` or `DERIVED_COMPILER` tracing back to the claim's own lineage) MUST yield `effective_confidence_delta == 0.0` and `echo_guard_verdict == BLOCK_SELF_ECHO_INFLATION`. Inheriting `02-domain-model/relationships-and-provenance.md`, any unverifiable or broken provenance/lineage MUST fail closed as `UNKNOWN` (`effective_confidence_delta == 0.0`, zero independent-support promotion).

## 3. `SourceTrustDecayAndRubricCalibrationContract`

- **Half-Life Exponential Trust Decay**:
  $$T_{\text{eff}}(s, t) = T_{\text{floor}} + (T_{\text{base}} - T_{\text{floor}}) \cdot 2^{-\Delta t / H(s)}$$
  combined with multi-hop derivation discount (all `T_base`, `T_floor`, `H(s)`, and hop-discount parameters marked `[TO_VALIDATE]`).
- **Immediate Revocation & Compromise Demotion**: On `REVOKED` or `COMPROMISED` status bound to Owner D `revocation_authority_event_id`, effective trust zeroes immediately and sole-supported claims demote to `UNVERIFIED_NEEDS_RECORROBORATION`.
- **4-Dimension Evidence-Strength Rubric**: `(capture_fidelity_tier, freshness, effective_source_trust, independence_class)` with all calibration weights explicitly `[TO_VALIDATE]` (`I-22`).

## 4. Falsifiable Acceptance Gates (`GATE-CM17-02-01`..`06`)

1. **`GATE-CM17-02-01`**: `SourceRef`, `EvidenceRecordRef`, and `ProvenanceEdgeRef` enforce distinct UUIDv7 IDs and deterministic SHA256 dedup keys (`B-DEC-005`).
2. **`GATE-CM17-02-02`**: `SELF_ECHO_DERIVED` inputs produce `effective_confidence_delta == 0.0` and `BLOCK_SELF_ECHO_INFLATION` under recursive recall/re-extraction loops.
3. **`GATE-CM17-02-03`**: Correlated same-origin evidence is bounded by `max_cluster_cumulative_weight` and cannot satisfy `min_independent_clusters_for_verified` alone.
4. **`GATE-CM17-02-04`**: `REVOKED`/`COMPROMISED` source events bound to Owner D immediately zero trust and demote sole-supported claims to `UNVERIFIED_NEEDS_RECORROBORATION`.
5. **`GATE-CM17-02-05`**: Zero overlap with `CM15-02 (#3418)` DAG cycle/compaction logic; all numeric thresholds tagged `[TO_VALIDATE]` (`I-22`).
6. **`GATE-CM17-02-06`**: Bilingual `docs/en/` & `docs/zh-CN/` parity (`I-23`/`I-24`) and Stage 1 zero-collision standalone creation pass 100%.
