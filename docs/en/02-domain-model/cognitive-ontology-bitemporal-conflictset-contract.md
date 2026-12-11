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
    source: "02-domain-model/cognitive-ontology-bitemporal-conflictset-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/cognitive-ontology-bitemporal-conflictset-contract.md"
---
# Cognitive Memory Ontology, Selective Bi-Temporal & ConflictSet Contract (CM13-01)

- Document ID: DOMAIN-MODEL-CM13-01
- Version: 1.0
- Status: Draft (Pending Owner B / Owner A / Owner D / Owner I sign-off)
- Owner: Memory Domain Model (Owner B)
- Source: [02-domain-model/cognitive-ontology-bitemporal-conflictset-contract.md](../../../02-domain-model/cognitive-ontology-bitemporal-conflictset-contract.md)
- Source revision: bcd8089c0ccd7ea3d98864e96cb8626cd3258369
- Tracks: #3341 (CM13-01), B-ADR-FACT-CLAIM-001, B-DEC-006, B-P2-XO-05; Invariants `I-01, I-04, I-05, I-06, I-12, I-13, I-14, I-15, I-23, I-24`
- Scope: Standalone logical ontology contract; avoids collisions with active edits on `core-entities.md` and `phase-2-domain-extension.md`; defines zero physical storage DDL or implementation claims.

## 1. Controlled 5-Core + Governed-Extension `MemoryKind` & Non-Propositional Whitelist

1. **Closed Core + Governed Extensions**: Aligned with `core-entities.md` and `memory-kind-boundaries-and-candidate-lifecycle-disposition-contract.md` (`CM16-01`), `MemoryKind` freezes five core categories (`EPISODIC | SEMANTIC | PROCEDURAL_DESCRIPTION | PREFERENCE | ENVIRONMENT_STATE`, i.e. `episodic`, `semantic`, `procedural-description`, `preference`, `environment-state`) plus governed extensions matching `^ext\.(owner-[a-i])\.[a-z][a-z0-9-]{2,48}$` (where `goal`/`intent`/`plan` reside as governed extensions). Unregistered or malformed kinds MUST fail closed (`ERR_UNREGISTERED_MEMORY_KIND`).
2. **Non-Propositional Whitelist**: Only `EPISODIC` and `PROCEDURAL_DESCRIPTION` may carry an empty `claims[]` list. Propositional core kinds (`SEMANTIC`, `PREFERENCE`, `ENVIRONMENT_STATE`) and propositional `goal`/`intent`/`plan` extensions MUST satisfy `claims.len >= 1`.
3. **Prospective & Execution Guards**: Consistent with `CM16-01`, `goal`/`intent`/`plan` extensions MUST enforce `fact_promotion_policy == PROHIBITED` and MUST NOT promote directly to verified `Fact` (`I-06`); any realized outcome MUST be recorded as a separate `Evidence`-backed `Fact` assertion rather than promoting the `GOAL` record itself. `PROCEDURAL_DESCRIPTION` MUST carry `executable: false` (`execution_authority == DATA_ONLY_NON_EXECUTABLE`, `I-12`) to prevent prompt/action injection.
4. **Consolidation Immutability**: `EPISODIC -> SEMANTIC` derivation MUST create a new `Memory` linked via `Provenance(consolidation)`; in-place mutation of immutable episodic records is prohibited.

## 2. `B-ADR-FACT-CLAIM-001` Convergence & `Fact` Revocation State Machine

- **Unified Status**: `B-ADR-FACT-CLAIM-001` converges to `DECIDED (Option A + I1 semantic model); OPEN (physical DDL/wire)`.
- **Deprecated Legacy Links**: Direct `FactRevision -> EvidenceRef` links and `Evidence.role` are formally deprecated; all `FactRevision` evidence lineage MUST traverse exact `ClaimRevisionRef` bindings.
- **Deterministic Revocation Mapping**: When a supporting `ClaimRevision` transitions to `Retracted`:
  - If remaining independent valid supporting `ClaimRevision` count equals `0`: atomically append `FactOutcome::Revoked` and transition the `Fact` aggregate to `INVALIDATED`.
  - If at least one independent valid supporting `ClaimRevision` remains: transition the `Fact` aggregate to `REASSESSMENT_REQUIRED` (non-visible to external readers) pending authorized Owner I/B reassessment.

## 3. Five-Axis Temporal Semantics & Selective Bi-Temporality (`B-DEC-006`)

1. **Five Canonical Axes**: `event_time` (world occurrence), `observed_at` (sensor/agent observation), `recorded_at` (ingestion receipt), `valid_time` (half-open validity `[start, end)`), and `commit_time` (single-writer commit timestamp issued exclusively by Owner D at commit point, closing `B-P2-XO-05`).
2. **Selective Bi-Temporal Matrix**:
   - **Mandatory Bi-Temporal (`valid_time` + `commit_time`)**: `ClaimRevision`, `FactRevision`, `Relation`.
   - **Mono-Temporal (append-only)**: `Event`, `Evidence`, `Provenance`, `EPISODIC`, `ContextEntry`.
3. **Four Frozen Query Predicates**: `CURRENT_AS_OF_NOW`, `VALID_AT(T)`, `AS_KNOWN_AT(T2)`, and `BITEMPORAL(T, T2)` over half-open `[start, end)` intervals.

## 4. `ConflictSet` First-Class Ontology & Non-AGM Belief Base Revision

- **Canonical Schema**: `ConflictSet(conflict_set_id, member_claim_revision_refs[>=2], conflict_kind, overlap_classification, scope_refs, environment_scope_id, lifecycle_state, resolution_refs[], aggregate_revision)`.
- **Lifecycle Enum**: `lifecycle_state ∈ {OPEN, UNDER_REVIEW, RESOLVED, COEXISTENT_SCOPED, DISSOLVED}`. Silent overwrites and `< 2` members are prohibited.
- **Explicit Rejection of AGM Recovery**: AIMBA models a finite explicit Belief Base; retracting and later re-asserting a premise MUST NOT auto-resurrect revoked `Fact` objects or derived `Inferred` Claims (whose retracted premises force `Disputed` / `REASSESSMENT_REQUIRED`).

## 5. Falsifiable Verification Gates

- **Gate-CM13-01-A**: Fail-closed rejection of unknown/unregistered `MemoryKind` (`ERR_UNREGISTERED_MEMORY_KIND`), empty `claims[]` on propositional kinds, direct promotion of `goal`/`intent`/`plan` (or `preference`/`procedural-description`) to verified `Fact` (`I-06`), or `PROCEDURAL_DESCRIPTION` missing `executable: false` (`I-12`).
- **Gate-CM13-01-B**: Cross-document consistency on `B-ADR-FACT-CLAIM-001` (`0` `Evidence.role` residue) and deterministic `INVALIDATED` vs. `REASSESSMENT_REQUIRED` revocation transitions.
- **Gate-CM13-01-C**: Zero resurrection across `[t2, t3)` retract/re-assert windows under all four bi-temporal predicates and strict `ConflictSet` non-empty/non-overwrite checks.
