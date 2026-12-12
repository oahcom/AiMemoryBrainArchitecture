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
- Source revision: 59d467ae82b0225e234c30287b8c432e6d25d4fb
- Chinese counterpart: [记忆类别边界、候选拒收处置与整合派生阶段契约](../../zh-CN/02-domain-model/memory-kind-boundaries-and-candidate-lifecycle-disposition-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3490` / `CM16-01`; binds to `I-04`, `I-05`, `I-06`, `I-12`, `I-14`, `I-23`, `I-24`; strictly within `I-01`–`I-24`).

## 1. `MemoryKindRegistryContract`

- **Frozen Core & Governed Extensions**: Aligned with `02-domain-model/core-entities.md` and `02-domain-model/cognitive-ontology-bitemporal-conflictset-contract.md` (`CM13-01`), freezes the 5 core `memory_kind` values (`preference`, `episodic`, `procedural-description`, `semantic`, `environment-state`) plus governed extensions matching `^ext\.(owner-[a-i])\.[a-z][a-z0-9-]{2,48}$` (including prospective `GOAL` registered as `ext.owner-b.goal`). Unregistered or malformed kinds MUST fail closed with `ERR_UNREGISTERED_MEMORY_KIND`.
- **Non-Executable Data Ceiling (`I-12`)**: Every `memory_kind` MUST carry `execution_authority == DATA_ONLY_NON_EXECUTABLE` and `compiler_envelope_tag: "untrusted_memory_data:<kind_id>"` (e.g., `procedural-description` carries `compiler_envelope_tag: "untrusted_memory_data:procedural-description"`), and MUST NOT enter system or developer instruction slots.
- **Fact Promotion Prohibition (`I-06`)**: `fact_promotion_policy == PROHIBITED` for `preference`, `procedural-description`, and all `goal`/`intent`/`plan` extensions (including `ext.owner-b.goal`); direct promotion of a `GOAL` record to a `Verified` `Fact` is forbidden—observed outcomes MUST be materialized as separate `outcome`-evidenced `semantic` records linked via `Provenance`.

## 2. `CandidateRejectionDispositionContract`

- Aligns with `02-domain-model/core-entities.md` and `02-domain-model/lifecycle-model.md` (`COG-20261209-02` DECIDED), where `LifecycleState::Rejected` is frozen as the terminal core lifecycle state for rejected Candidates (with `Rejected -> Forgotten` as the sole permitted outgoing transition), while prohibiting `Candidate -> Archived` pollution.
- Introduces a segregated `CandidateDispositionLedger` persisting the companion structured rejection-reason / disposition record (`CandidateDispositionRecord`) for every `Candidate -> Rejected` transition (and pre-commit disposition):
  - `disposition_code ∈ {DISPOSITION_REJECTED_QUARANTINED, DISPOSITION_POLICY_DENIED, DISPOSITION_CONFLICT_HELD, DISPOSITION_EXPIRED}`
  - `recall_index_eligibility: "NEVER_INDEXED"` (immutable constant)
  - `audit_read_scope: "AUDIT_AND_FORENSICS_ONLY"`
  - `retention_ttl_seconds`: bounded default 30d / 90d / 180d, hard ceiling `<= 365d`
  - `reevaluation_policy: "IMMUTABLE_RESUBMIT_AS_NEW_CANDIDATE"`

## 3. `ConsolidationStageContract`

Rules `Consolidated` as **orthogonal immutable derivation metadata** rather than mutating source `LifecycleState` (`I-05`, `I-14`):
- `consolidation_stage ∈ {NONE, EVALUATING_TRANSIENT, MATERIALIZED_DERIVED, SUPERSEDED_DERIVED, REVOKED_DERIVED}`
- `derived_from_refs[]`: non-empty list of `(source_memory_id, source_version_id, sha256_digest)` (`I-05`)
- `source_lifecycle_mutation: "FORBIDDEN_IMMUTABLE_SOURCES"`
- `reversibility_policy ∈ {REVERSIBLE_TOMBSTONE_DERIVED, REVERSIBLE_REPLAY_FROM_SOURCES}`
- `unresolved_conflict_refs[]`: MUST preserve all active conflicting source branches (`I-14`).

## 4. Falsifiable Acceptance Gates (`GATE-CM16-01-01`..`06`)

- `GATE-CM16-01-01`: Unregistered `memory_kind` or malformed `ext.*` identifier fails closed with `ERR_UNREGISTERED_MEMORY_KIND`.
- `GATE-CM16-01-02`: Any kind claiming `execution_authority != DATA_ONLY_NON_EXECUTABLE` or missing `compiler_envelope_tag: "untrusted_memory_data:<kind_id>"` (or attempting to enter system or developer instruction slots) fails CI (`I-12`).
- `GATE-CM16-01-03`: Direct promotion of `preference`, `procedural-description`, or `goal`/`intent`/`plan` to verified `Fact` fails CI (`I-06`).
- `GATE-CM16-01-04`: Rejected `Candidate` transitions exclusively to terminal `LifecycleState::Rejected` (sole permitted outgoing edge `Rejected -> Forgotten`), persists its segregated `CandidateDispositionRecord`, and never enters `LifecycleState::Archived` or any recall index (`recall_index_eligibility == NEVER_INDEXED`).
- `GATE-CM16-01-05`: `MATERIALIZED_DERIVED` record with empty `derived_from_refs[]`, mutated source `LifecycleState`, or dropped `unresolved_conflict_refs[]` fails CI (`I-05`, `I-14`).
- `GATE-CM16-01-06`: `I-23`/`I-24` bilingual parity verifies root + EN + zh-CN mirrors ship identically with matching enums and gate IDs.
