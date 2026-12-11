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
        - "Issue #3198 (COG-20261209-02): English mirror of Rejected/Consolidated lifecycle, relation vocabulary, and exact lineage compaction contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3198 (COG-20261209-02); runtime verification remains OPEN/Unverified."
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
    canonical_scope: "Rejected terminal lifecycle semantics, Consolidated persisted stage, two-tier SemVer relation vocabulary, GRADE orthogonality to A2-4, and exact LineageCompactionCheckpoint"
    canonical_scope_id: "domain-model/lifecycle-rejected-consolidated-relation-exact-lineage"
    canonical_scope_keywords:
      - "lifecycle-model"
      - "relation-vocabulary"
      - "lineage-compaction"
      - "cog-20261209-02"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "02-domain-model/lifecycle-rejected-consolidated-relation-vocabulary-and-exact-lineage-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/lifecycle-rejected-consolidated-relation-vocabulary-and-exact-lineage-contract.md"
  steward: "Owner B (Primary: Domain Model), Owner D (Memory Brain / ForgetFence)"
---

# `Rejected` / `Consolidated` Lifecycle, Two-Tier Relation Vocabulary, and Exact Lineage Compaction Contract (`COG-20261209-02`)

- Source: [Canonical root contract](../../../02-domain-model/lifecycle-rejected-consolidated-relation-vocabulary-and-exact-lineage-contract.md)
- Source revision: 80360fb5988193ccb957a7b880d3e6adb973cf57
- Chinese counterpart: [Rejected 与 Consolidated 生命周期、双层关系词表与精确血缘压缩契约](../../zh-CN/02-domain-model/lifecycle-rejected-consolidated-relation-vocabulary-and-exact-lineage-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3198` / `COG-20261209-02`; binds to `I-01`, `I-05`, `I-16`, `I-20`, `I-23`, `I-24`, `A2-4` within `I-01..I-24`).

## 1. Frozen Lifecycle Semantics & Two-Tier Relation Vocabulary

- `Rejected` is a terminal state whose sole outgoing transition is `Rejected -> Forgotten` (`I-20`); any outgoing edge to `Active`, `Archived`, `Candidate`, or `Consolidated` MUST fail closed. `Consolidated` is a durable **Persisted Stage** that MUST be crash-recoverable (`I-16`), invisible to default Runtime reads (`I-01`), and Fail-Closed on recovery uncertainty.
- Two-tier SemVer vocabulary: `aimba.core.rel/*` + controlled `ext.<org>.<pack>/*`; unknown/unregistered/incompatible writes MUST fail closed (`I-16`). 4-tier GRADE `EvidenceStrengthTier` stays orthogonal to `A2-4`.

## 2. Exact `LineageCompactionCheckpoint` & Acceptance Gates (`GATE-DOM-01`..`03`)

- `LineageCompactionCheckpoint` preserves exact `Set<CanonicalSourceIdentity>` and `forget_dependency_index_refs`; Bloom Filters and probabilistic structures are strictly banned as authoritative lineage/forget dependencies. If exact source identity membership cannot be proven during recovery or forget resolution, the operation MUST fail closed.
- `GATE-DOM-01..03` verify lifecycle transitions/recovery, SemVer registry fail-closed + GRADE/`A2-4` orthogonality, and exact compaction round-trip + bilingual parity.
