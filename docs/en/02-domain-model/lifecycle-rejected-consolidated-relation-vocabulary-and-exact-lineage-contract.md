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
  steward: "Architecture Governance"
---

# `Rejected` / `Consolidated` Lifecycle, Two-Tier Relation Vocabulary, and Exact Lineage Compaction Contract (`COG-20261209-02`)

- Source: [Canonical root contract](../../../02-domain-model/lifecycle-rejected-consolidated-relation-vocabulary-and-exact-lineage-contract.md)
- Source revision: a3bd23665688e25b613d892fa5eab3d21b887258
- Chinese counterpart: [Rejected 与 Consolidated 生命周期、双层关系词表与精确血缘压缩契约](../../zh-CN/02-domain-model/lifecycle-rejected-consolidated-relation-vocabulary-and-exact-lineage-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3198` / `COG-20261209-02`; binds to `I-01`, `I-05`, `I-16`, `I-20`, `I-23`, `I-24`, `A2-4` within `I-01..I-24`).

## 1. Frozen Lifecycle Semantics (`Rejected` & `Consolidated`)

- **`Rejected` (Terminal State)**: Frozen terminal lifecycle state whose **sole permitted outgoing transition** is `Rejected -> Forgotten` (`I-20`). Any outgoing edge to `Active`, `Archived`, `Candidate`, or `Consolidated` MUST fail closed.
- **`Consolidated` (Persisted Stage)**: Frozen as a durable **Persisted Stage**—NOT an ephemeral in-memory optimization and NOT a terminal lifecycle state. It MUST be crash-recoverable (`I-16`), invisible to default Runtime recall reads (`I-01`), and **Fail-Closed** on incomplete or uncertain recovery.
- **Stage-2 Mirror Sync**: Deferred Stage-2 updates synchronize `docs/zh-CN/02-domain-model/lifecycle-model.md` (decision-status -> `DECIDED (Phase 1)`) and deduplicate `## 11.` headings in `relationships-and-provenance.md` (EN/ZH mirrors).

## 2. Two-Tier SemVer Relation Vocabulary & GRADE Orthogonality

1. **Core Kernel (`aimba.core.rel/*`)**: SemVer-governed canonical relation predicates.
2. **Controlled Extension Registry (`ext.<org>.<pack>/*`)**: Registered extension packs declaring `(registry_id, pack_semver, compatibility_range, schema_digest_sha256)` with deterministic lookup.
- **Fail-Closed Write Gate**: Unknown, unregistered, version-incompatible, or unauthorized extension relations MUST fail closed (`I-16`).
- **GRADE vs. `A2-4` Orthogonality**: `EvidenceStrengthTier` stays the exact 4-tier GRADE enum (`HIGH | MODERATE | LOW | INSUFFICIENT` (no aliases, aligned with `02-domain-model/epistemic-and-temporal-semantics.md` §4.1)) and strictly orthogonal to `A2-4`.

## 3. Exact Non-Probabilistic Lineage Compaction (`LineageCompactionCheckpoint`)

- **`LineageCompactionCheckpoint`**: Preserves exact `Set<CanonicalSourceIdentity>` and `forget_dependency_index_refs[]` with cryptographic `checkpoint_digest_sha256` (`I-05`, `I-20`).
- **Probabilistic Structure Ban**: Bloom Filters and all probabilistic membership structures are strictly prohibited as authoritative lineage or forget-dependency structures.
- **Fail-Closed Reconstruction**: If exact source identity membership cannot be proven during recovery or forget resolution, the operation MUST fail closed.

## 4. Falsifiable Acceptance Gates (`GATE-DOM-01`..`03`)

- **`GATE-DOM-01`**: Exhaustive transition tests prove `Rejected -> Forgotten` is the sole outgoing edge and `Consolidated` is persisted, crash-recoverable, hidden from default Runtime, and Fail-Closed on recovery uncertainty.
- **`GATE-DOM-02`**: Registry tests accept only SemVer-valid core or registered extension relations; unknown/unregistered/incompatible writes fail closed; GRADE remains 4 tiers and orthogonal to `A2-4`.
- **`GATE-DOM-03`**: Compaction round-trip tests prove exact `Set<CanonicalSourceIdentity>` equality, preserve `forget_dependency_index_refs`, reject Bloom-filter authority, and assert unique headings + `I-23`/`I-24` bilingual parity.
