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
        - "Issue #3655 (CM18-01): English mirror of relation vocabulary governance, canonical directed edge/inverse policy, and provenance DAG acyclicity contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3655 (CM18-01); runtime verification remains OPEN/Unverified."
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
    canonical_status: "Non-Canonical"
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
    source: "02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md"
  steward: "Owner B (Primary: Domain Model), Owner A, Owner D, Owner E, Owner F, Owner G, Owner I"
---

# Relation Vocabulary Governance, Canonical Directed Edge/Inverse Policy, and Provenance DAG Acyclicity Contract (`CM18-01` / `INT-P1-06`)

- Source specification: [Canonical root contract](../../../02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md)
- Source revision: 83f791c5e661aca60a0ecdd15f746171258b1e5a
- Chinese counterpart: [Relation 词汇表治理、单规范有向边/逆向推导与 Provenance DAG 无环契约](../../zh-CN/02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3655` / `CM18-01`; binds to `I-04`, `I-05`, `I-13`, `I-14`, `I-20`, `I-22`, `I-23`, `I-24`; no `I-25`).

## 1. Relation Vocabulary & Canonical Directed Edge Storage

- Immutable SemVer `RelationVocabularyRegistryContractV1`, hard `PROVENANCE_LINEAGE | DOMAIN_RELATION` split, `CANDIDATE -> ACTIVE -> DEPRECATED -> RETIRED`, default `DENY_CROSS_SCOPE`, `conflict_group_id`.
- Default `CANONICAL_SINGLE_EDGE` + `DERIVED_AT_QUERY_TIME`; allowlisted `PAIRED_MATERIALIZED_EDGE` mandates atomic tx + `forget_cascade_coupled: true`.

## 2. Provenance DAG Acyclicity (`INT-P1-06`) & Gates (`GATE-CM18-01-01`..`06`)

- `STRICT_FAIL_CLOSED` write-time cycle check (`parent.causal_epoch < child.causal_epoch`), `mixed_layer_traversal_prohibited_in_forget: true`, `[TO_VALIDATE]` traversal caps, `HALT_TRAVERSAL_AND_QUARANTINE_SUBGRAPH`, 9 `ERR_REL_PROV_*` codes, and `GATE-CM18-01-01..06`.
