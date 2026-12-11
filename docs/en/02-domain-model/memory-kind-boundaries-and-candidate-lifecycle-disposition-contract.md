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
        - "Issue #3490 (CM16-01): English mirror of memory kind boundaries, candidate rejection disposition, and consolidation stage contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3490 (CM16-01); runtime verification remains OPEN/Unverified."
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
    canonical_scope: "Extensible memory_kind registry & non-executable data ceiling, segregated CandidateDispositionLedger, and orthogonal ConsolidationStageContract"
    canonical_scope_id: "domain-model/memory-kind-boundaries-candidate-lifecycle-disposition"
    canonical_scope_keywords:
      - "memory-kind"
      - "candidate-disposition"
      - "consolidation-stage"
      - "cm16-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "02-domain-model/memory-kind-boundaries-and-candidate-lifecycle-disposition-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/memory-kind-boundaries-and-candidate-lifecycle-disposition-contract.md"
  steward: "Owner B (Primary: Domain Model), Owner D (Memory Brain), Owner E (Memory Compiler), Owner F (Memory Runtime)"
---

# Memory Kind Boundaries, Candidate Rejection Disposition, and Consolidated Stage Contract (`CM16-01`)

- Source: [Canonical root contract](../../../02-domain-model/memory-kind-boundaries-and-candidate-lifecycle-disposition-contract.md)
- Source revision: 0ec1f2efea71d1f459c711c0940a036ec890495f
- Chinese counterpart: [记忆类别边界、候选拒收处置与整合派生阶段契约](../../zh-CN/02-domain-model/memory-kind-boundaries-and-candidate-lifecycle-disposition-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3490` / `CM16-01`; binds to `I-04`, `I-05`, `I-06`, `I-12`, `I-14`, `I-23`, `I-24`; strictly within `I-01`–`I-24`).

## 1. `MemoryKindRegistryContract` & `CandidateRejectionDispositionContract`

- MUST freeze 5 core `memory_kind` values + regex `^ext\.(owner-[a-i])\.[a-z][a-z0-9-]{2,48}$` (`ERR_UNREGISTERED_MEMORY_KIND`); every kind MUST carry `execution_authority == DATA_ONLY_NON_EXECUTABLE` (`I-12`), `procedural-description` MUST carry `untrusted_memory_data:procedural-description` and MUST NOT enter instruction slots, and `fact_promotion_policy == PROHIBITED` for `preference`/`procedural-description`/`goal`/`intent`/`plan` (`I-06`).
- Segregated `CandidateDispositionLedger` records rejected candidates with `recall_index_eligibility: "NEVER_INDEXED"`, `AUDIT_AND_FORENSICS_ONLY`, `retention_ttl_seconds <= 365d`, and `IMMUTABLE_RESUBMIT_AS_NEW_CANDIDATE` (forbidding `Candidate -> Archived`).

## 2. `ConsolidationStageContract` & Acceptance Gates (`GATE-CM16-01-01`..`06`)

- Orthogonal immutable derivation metadata (`NONE | EVALUATING_TRANSIENT | MATERIALIZED_DERIVED | SUPERSEDED_DERIVED | REVOKED_DERIVED`), non-empty `derived_from_refs[]`, `FORBIDDEN_IMMUTABLE_SOURCES`, reversible policies, and MUST preserve `unresolved_conflict_refs[]` (`I-05`, `I-14`).
- `GATE-CM16-01-01..06` verify kind registry, `I-12` non-executable ceiling, `I-06` promotion ban, `NEVER_INDEXED` disposition isolation, `I-05`/`I-14` consolidation provenance, and `I-23`/`I-24` bilingual parity.
