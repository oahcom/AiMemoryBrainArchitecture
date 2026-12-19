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
- Source revision: 79cca2709aaaf26e5325a5b889bb6642f420a962
- Tracks: #3341 (CM13-01), B-ADR-FACT-CLAIM-001, B-DEC-006, B-P2-XO-05; Invariants `I-01, I-04, I-05, I-06, I-12, I-13, I-14, I-15, I-23, I-24`
- Scope: Standalone logical ontology contract; avoids collisions with active edits on `core-entities.md` and `phase-2-domain-extension.md`; defines zero physical storage DDL or implementation claims.

## 1. Controlled 5-Core + Governed `GOAL` `MemoryKind` & Non-Propositional Whitelist

1. **Frozen 5-Core Enum + Governed `GOAL` Extension**: Aligned with `02-domain-model/core-entities.md` and `02-domain-model/memory-kind-boundaries-and-candidate-lifecycle-disposition-contract.md` (`CM16-01`), the core `memory_kind` vocabulary is frozen to five mutually exclusive categories (`episodic` / `EPISODIC`, `semantic` / `SEMANTIC`, `procedural-description` / `PROCEDURAL_DESCRIPTION`, `preference` / `PREFERENCE`, `environment-state` / `ENVIRONMENT_STATE`), with prospective `GOAL` registered as a governed extension (`ext.owner-b.goal`, matching `^ext\.(owner-[a-i])\.[a-z][a-z0-9-]{2,48}$`). Unregistered or malformed kinds MUST fail closed with `ERR_UNREGISTERED_MEMORY_KIND`.
2. **Non-Propositional Whitelist**: Only `episodic` (`EPISODIC`) and `procedural-description` (`PROCEDURAL_DESCRIPTION`) may carry an empty `claims[]` list. The propositional core kinds (`semantic`, `preference`, `environment-state`) and governed prospective `GOAL` (`ext.owner-b.goal`) MUST satisfy `claims.len >= 1`.
3. **Prospective & Execution Guards**: Direct promotion of `GOAL` (`ext.owner-b.goal`) or other `goal`/`intent`/`plan` memories to a `Verified` `Fact` is strictly prohibited (`fact_promotion_policy == PROHIBITED`, aligned with `CM16-01` and `I-06`); when an explicit `outcome` Event/Evidence is observed, any resulting verified fact MUST be materialized as a separate `semantic` record linked via `Provenance` rather than promoting the `GOAL` record itself. `procedural-description` (`PROCEDURAL_DESCRIPTION`) MUST carry `execution_authority == DATA_ONLY_NON_EXECUTABLE` / `executable: false` (`I-12`) to prevent prompt/action injection.
4. **Consolidation Immutability**: `EPISODIC -> SEMANTIC` derivation MUST create a new `Memory` linked via `Provenance(consolidation)`; in-place mutation of immutable episodic records is prohibited.

## 2. `B-ADR-FACT-CLAIM-001` Convergence & `Fact` Revocation State Machine

- **Unified Status**: `B-ADR-FACT-CLAIM-001` (`02-domain-model/adr/ADR-001-fact-claim-canonical-model.md`) converges to `DECIDED (Option A + I1 semantic model); OPEN (physical DDL/wire)`.
- **Deprecated Legacy Links**: Direct `FactRevision -> EvidenceRef` links and `Evidence.role` are formally deprecated; all `FactRevision` evidence lineage MUST traverse exact `ClaimRevisionRef` bindings.
- **Deterministic Revocation Mapping**: When a supporting `ClaimRevision` transitions to `Retracted`:
  - If remaining independent valid supporting `ClaimRevision` count equals `0`: atomically exit `ACTIVE` visibility and transition the mutable `Fact` aggregate to `UNSUPPORTED` (non-visible; aligned with `phase-1-domain-model-freeze.md` §Bug-03). Only a separate, explicit authorized governance revocation/invalidation decision may transition `UNSUPPORTED -> INVALIDATED` (terminal) and append `FactOutcome::Revoked`.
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
- **Allowed Transition Matrix, Preconditions & Authorized Actors**:
  - `OPEN -> UNDER_REVIEW`: Begins conflict triage (`member_claim_revision_refs.len >= 2`, monotonic `aggregate_revision`); authorized actor: Owner B / Owner I or authorized triage workflow.
  - `OPEN -> COEXISTENT_SCOPED` | `UNDER_REVIEW -> COEXISTENT_SCOPED`: Requires **scope completeness**—every member claim MUST carry non-empty, mutually disjoint or explicitly qualified `scope_refs` and a valid `environment_scope_id` proving non-overlapping applicability without semantic contradiction; authorized actor: Owner B / Owner I.
  - `OPEN -> DISSOLVED` | `UNDER_REVIEW -> DISSOLVED` | `COEXISTENT_SCOPED -> DISSOLVED`: Requires **lawful dissolution conditions**—at least one member `ClaimRevision` is `Retracted`/`Superseded` or deduplicated via `Provenance` so active conflicting members drop to `< 2`, with dissolution rationale recorded in `resolution_refs[]`; authorized actor: Owner B / Owner I (or Owner D commit-point retraction propagation).
  - `UNDER_REVIEW -> RESOLVED` (and `OPEN -> RESOLVED` solely for deterministic policy-automated adjudication): MUST carry **non-empty, valid `resolution_refs[]` adjudication evidence** (supersession/retraction `ClaimRevisionRef` or signed Owner I/B adjudication `Evidence`/`Provenance` ref) and monotonic `aggregate_revision`; authorized actor: Owner I / Owner B adjudication authority.
  - `COEXISTENT_SCOPED -> UNDER_REVIEW`: Triggered when new overlapping `scope_refs` / `environment_scope_id` invalidate scoped coexistence; authorized actor: Owner B / Owner I.
  - **Terminal States & Fail-Closed Rejection**: `RESOLVED` and `DISSOLVED` are terminal (zero outbound transitions; any newly emerging contradiction MUST mint a new `ConflictSet`). Any unknown `lifecycle_state`, disallowed transition, unauthorized actor, `RESOLVED` with empty/invalid `resolution_refs[]`, `COEXISTENT_SCOPED` lacking complete `scope_refs`/`environment_scope_id`, or `DISSOLVED` lacking lawful dissolution conditions MUST **fail closed** (`ERR_CONFLICTSET_INVALID_TRANSITION`).
- **Explicit Rejection of AGM Recovery**: AIMBA models a finite explicit Belief Base; retracting and later re-asserting a premise MUST NOT auto-resurrect revoked `Fact` objects or derived `Inferred` Claims (whose retracted premises force `Disputed` / `REASSESSMENT_REQUIRED`).

## 5. Falsifiable Verification Gates

- **Gate-CM13-01-A**: Fail-closed rejection (`ERR_UNREGISTERED_MEMORY_KIND`) of unregistered/malformed `MemoryKind`, empty `claims[]` on propositional kinds, any direct promotion of `GOAL` (`ext.owner-b.goal`) to `Verified` `Fact` (`I-06`), or `PROCEDURAL_DESCRIPTION` missing `executable: false` / `DATA_ONLY_NON_EXECUTABLE` (`I-12`).
- **Gate-CM13-01-B**: Cross-document consistency on `B-ADR-FACT-CLAIM-001` (`0` `Evidence.role` residue) and deterministic `UNSUPPORTED` (zero support, requiring explicit governance revocation for `INVALIDATED` + `FactOutcome::Revoked`) vs. `REASSESSMENT_REQUIRED` revocation transitions.
- **Gate-CM13-01-C**: Zero resurrection across `[t2, t3)` retract/re-assert windows under all four bi-temporal predicates, strict `ConflictSet` non-empty/non-overwrite checks, and negative fail-closed rejection (`ERR_CONFLICTSET_INVALID_TRANSITION`) of unknown `lifecycle_state` values, disallowed or terminal-outbound transitions, unauthorized actors, `RESOLVED` without non-empty valid `resolution_refs[]`, `COEXISTENT_SCOPED` with incomplete `scope_refs`/`environment_scope_id`, and `DISSOLVED` without lawful dissolution conditions.
