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
        - "Issue #4244 (SSOT-3): English mirror of ADR-001 Fact/Claim canonical model (Option A + I1)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for ADR-001 (Issue #4244 / INT-P0-01); physical DDL/wire remains OPEN/Unverified."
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
    canonical_scope: "ADR-001 canonical Fact/Claim separation model (Option A + I1), mutable Fact aggregate CAS/lifecycle, immutable ClaimRevision/FactRevision lineage, and physical DDL deferral boundary"
    canonical_scope_id: "domain-model/adr/adr-001-fact-claim-canonical-model"
    canonical_scope_keywords:
      - "adr-001"
      - "fact-claim"
      - "option-a-i1"
      - "int-p0-01"
      - "aggregate-revision"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "02-domain-model/adr/ADR-001-fact-claim-canonical-model.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/adr/ADR-001-fact-claim-canonical-model.md"
  steward: "Architecture Governance"
---

# ADR-001: Fact and Claim Canonical Model (`B-ADR-FACT-CLAIM-001` / `INT-P0-01`)

- Source: [Canonical root ADR](../../../../02-domain-model/adr/ADR-001-fact-claim-canonical-model.md)
- Source revision: 926974a070309d41d26b54e091209c0d84d0fcc1
- Chinese counterpart: [ADR-001：Fact 与 Claim 规范模型](../../../zh-CN/02-domain-model/adr/ADR-001-fact-claim-canonical-model.md)
- Status: `Under-Review` / `Unverified` (Semantic Model **DECIDED FOR CONVERGENCE: Option A + I1**; Physical DDL / Wire Schema **OPEN / DEFERRED**)

## 1. Context and Blocker Closed (`INT-P0-01`)

Downstream Layer-03 (`03-memory-brain/canonical-memory-store.md` §6/§18, `03-memory-brain/proposition-envelope-and-claim-revision-storage-contract.md` `SR22-01`) and Layer-02 (`02-domain-model/phase-1-domain-model-freeze.md`, `02-domain-model/core-entities.md`) tracked `INT-P0-01` as `ADR-BLOCKED` while `02-domain-model/adr/ADR-001-fact-claim-canonical-model.md` was absent from disk, even though `phase-1-domain-model-freeze.md` §Bug-03, `core-entities.md` §Bug-03, and `CM13-01` §2 had already converged on **Option A + I1**. This ADR lands the canonical record without prematurely freezing physical DDL or wire schemas.

## 2. Decision: Option A + I1 Canonical Semantic Model

1. **Strict Claim vs. Fact Separation (Option A)**: `Claim` is an attributed, revisable proposition (`ClaimId` + immutable `ClaimRevisionRef`); `Fact` is an independently governed, accepted domain attestation (`FactRef` + mutable aggregate with monotonic `aggregate_revision` and `current_fact_revision_ref` + append-only immutable `FactRevisionRef`). A `Claim` MUST NOT become or be disclosed as a `Fact` without an explicitly authorized `ACCEPTED` `Resolution` AND an independently validated V3 `Attestation` with live Owner I `AuthorizationDecisionRef`.
2. **Exact Revision-Level Evidence Lineage (I1)**: Direct `FactRevision -> EvidenceRef` links and `Evidence.role` are deprecated and isolated as non-authoritative legacy data. All `FactRevision` evidence lineage MUST traverse exact `ClaimRevisionRef` bindings and `EvidenceLink` (`EvidenceLink.role` solely owns evidential role). GRADE `strength_tier` is strictly `HIGH | MODERATE | LOW | INSUFFICIENT` (no `VERY_LOW` alias).
3. **Mutable Fact Aggregate Lifecycle and CAS Token Contract**: The mutable `Fact` aggregate exclusively owns `{ACTIVE, UNSUPPORTED, REASSESSMENT_REQUIRED, INVALIDATED}`. Optimistic CAS MUST compare `expected_aggregate_revision` against `aggregate_revision` (`FactRevisionRef` MUST NOT be used as a CAS token). `REASSESSMENT_REQUIRED` belongs exclusively to the mutable `Fact` aggregate (never `FactOutcome::ReassessmentRequired`). When supporting `Evidence` or pinned `ClaimRevision`s are retracted, remaining independent valid support is evaluated against the original attestation's declared mixed-dependency policy (`CM19-01` §3.2, anchored to `phase-1-domain-model-freeze.md` §Bug-03): `0` remaining attestation-satisfying independent valid support (any pinned ref retracted under default fail-closed conjunctive `ANY_PINNED_RETRACTED`, any `required_subset_refs` member retracted under `ATTESTATION_REQUIRED_SUBSET`, or all pinned refs retracted under disjunctive `ALL_PINNED_RETRACTED`) atomically transitions the `Fact` aggregate to `UNSUPPORTED` (non-visible; only an explicit separate governance revocation decision transitions `UNSUPPORTED -> INVALIDATED` and appends `FactOutcome::Revoked`); `>= 1` remaining attestation-satisfying independent valid support (auxiliary-only retraction under `ATTESTATION_REQUIRED_SUBSET`, or partial retraction under disjunctive `ALL_PINNED_RETRACTED`) transitions to `REASSESSMENT_REQUIRED` (non-visible to `ACTIVE_SERVING`). `ReinstatementLink` MUST NOT auto-resurrect `Revoked`/`INVALIDATED` or auto-restore `UNSUPPORTED` to `ACTIVE`.

## 3. Physical DDL & Wire Schema Boundary (Explicitly Non-Frozen)

Landing this ADR unblocks `INT-P0-01` at the semantic architecture level (`Option A + I1`). Concrete SQL DDL, `crates/**` Rust types, and cross-module wire schemas remain **OPEN / DEFERRED** until engineering authorization and Owner B/D/I ratification (`SR22-01` `GATE-SR22-01-01`). `OpaquePropositionEnvelope` provides the zero-downtime bridge (`Expand -> Dual-Write -> Deterministic Backfill -> Dual-Read Parity Verification -> Contract`) toward `OPTION_A_RATIFIED`.

## 4. Falsifiable Acceptance Gates (`GATE-ADR-001-01`..`04`)

1. **`GATE-ADR-001-01`**: Root ADR and `docs/{en,zh-CN}/` mirrors exist with identical Option A + I1 semantics and exact source-revision blob SHA (`I-23`/`I-24`).
2. **`GATE-ADR-001-02`**: Zero contradictions across `phase-1-domain-model-freeze.md`, `core-entities.md`, `CM13-01`, `CM19-01`, `canonical-memory-store.md`, and `SR22-01` on `UNSUPPORTED` vs. `INVALIDATED`, `aggregate_revision` CAS, and zero `FactOutcome::ReassessmentRequired`.
3. **`GATE-ADR-001-03`**: Direct `FactRevision -> EvidenceRef` and `Evidence.role` remain forbidden; GRADE fourth tier is strictly `INSUFFICIENT`.
4. **`GATE-ADR-001-04`**: Zero premature SQL DDL, wire-schema freeze, or `crates/**` edits (`I-22`).
