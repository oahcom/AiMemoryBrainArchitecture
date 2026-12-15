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
        - "Issue #4244 (SSOT-3): ADR-001 Fact/Claim canonical model convergence (Option A + I1; unblocks INT-P0-01)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Architecture ADR convergence for Issue #4244 (INT-P0-01 / B-ADR-FACT-CLAIM-001); physical DDL/wire format remains OPEN pending engineering-phase authorization."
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
    canonical_status: "Canonical"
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
    source: null
    en: "docs/en/02-domain-model/adr/ADR-001-fact-claim-canonical-model.md"
    zh-CN: "docs/zh-CN/02-domain-model/adr/ADR-001-fact-claim-canonical-model.md"
  steward: "Architecture Governance"
---

# ADR-001: Fact and Claim Canonical Model (`B-ADR-FACT-CLAIM-001` / `INT-P0-01`)

- **Document ID**: `ADR-001` (`B-ADR-FACT-CLAIM-001`)
- **Tracking Issues**: `#4244` (SSOT-3 Arbitration), `INT-P0-01`, `INT-P1-02`, `#3341` (`CM13-01`), `#3524` (`SR22-01`), `#3761` (`CM19-01`)
- **Status**: `Under-Review` / `Unverified` (Semantic Model **DECIDED FOR CONVERGENCE: Option A + I1**; Physical DDL / Wire Schema **OPEN / DEFERRED**)
- **Primary Owner**: **Owner B** (Memory Domain Model); **Co-Signers**: Owner A, Owner D, Owner E, Owner F, Owner G, Owner I
- **Linked Invariants**: `I-01`, `I-04`, `I-05`, `I-06`, `I-13`, `I-14`, `I-15`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24` (zero new invariants beyond `I-01..I-24`)

## 1. Context and Blocker Closed (`INT-P0-01`)

Downstream Layer-03 (`03-memory-brain/canonical-memory-store.md` §6/§18, `03-memory-brain/proposition-envelope-and-claim-revision-storage-contract.md` `SR22-01`) and Layer-02 (`02-domain-model/phase-1-domain-model-freeze.md`, `02-domain-model/core-entities.md`) historically tracked `INT-P0-01` as `ADR-BLOCKED` because `02-domain-model/adr/ADR-001-fact-claim-canonical-model.md` did not exist on disk, even though `phase-1-domain-model-freeze.md` §Bug-03, `core-entities.md` §Bug-03, and `cognitive-ontology-bitemporal-conflictset-contract.md` (`CM13-01` §2) had already converged semantically on **Option A + I1**. This ADR lands the canonical architectural record so all layers reference one authoritative Fact/Claim model without prematurely freezing physical storage DDL or wire schemas.

## 2. Decision: Option A + I1 Canonical Semantic Model

1. **Strict Claim vs. Fact Separation (Option A)**:
   - **`Claim`** is an attributed, revisable proposition (`Observed | Reported | Inferred | Verified | Disputed | Retracted`) with a stable `ClaimId` and append-only immutable `ClaimRevision` records (`ClaimRevisionRef`).
   - **`Fact`** is an independently governed, accepted domain attestation with a stable `FactRef`, a mutable **Fact aggregate** holding monotonic `aggregate_revision` and `current_fact_revision_ref`, and append-only immutable `FactRevision` records (`FactRevisionRef`).
   - A `Claim` (regardless of confidence, repetition, or `Verified` epistemic label) MUST NOT become, be stored as, or be disclosed as a `Fact` without an explicitly authorized `ACCEPTED` `Resolution` AND an independently validated V3 `Attestation` carrying a live Owner I `AuthorizationDecisionRef`.
2. **Exact Revision-Level Evidence Lineage (I1)**:
   - Legacy direct `FactRevision -> EvidenceRef` links and `Evidence.role` are formally deprecated and isolated as migration-only non-authoritative data.
   - All `FactRevision` evidence lineage MUST traverse exact `ClaimRevisionRef` bindings and `EvidenceLink` (`EvidenceLink.role` is the sole owner of evidential role).
   - GRADE `EvidenceAssessment.strength_tier` is strictly the closed 4-tier enum `HIGH | MODERATE | LOW | INSUFFICIENT` (no aliases such as `VERY_LOW`).
3. **Mutable Fact Aggregate Lifecycle and CAS Token Contract**:
   - The mutable `Fact` aggregate exclusively owns the 4-state Fact lifecycle enum: `ACTIVE | UNSUPPORTED | REASSESSMENT_REQUIRED | INVALIDATED`.
   - Optimistic concurrency (`CAS`) MUST compare `expected_aggregate_revision` against the mutable aggregate's monotonic `aggregate_revision`. Using `FactRevisionRef` as a CAS token is strictly forbidden.
   - `REASSESSMENT_REQUIRED` belongs exclusively to the mutable `Fact` aggregate lifecycle (never modeled as `FactOutcome::ReassessmentRequired` on an immutable `FactRevision`).
   - When supporting `Evidence` or pinned `ClaimRevision`s are retracted, remaining independent valid support is evaluated against the original attestation's declared mixed-dependency policy (`02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md` `CM19-01` §3.2, anchored to `phase-1-domain-model-freeze.md` §Bug-03):
     - **Zero remaining attestation-satisfying independent valid support** (i.e., any pinned `ClaimRevisionRef` retracted under default fail-closed conjunctive `ANY_PINNED_RETRACTED`, any member of `required_subset_refs` retracted under `ATTESTATION_REQUIRED_SUBSET`, or all pinned `ClaimRevisionRef`s retracted under disjunctive `ALL_PINNED_RETRACTED`): the mutable `Fact` aggregate atomically exits `ACTIVE` visibility into `UNSUPPORTED` (non-visible). Only a separate, explicit authorized governance revocation/invalidation decision may transition `UNSUPPORTED -> INVALIDATED` (terminal) and append a `FactOutcome::Revoked` successor `FactRevision`.
     - **At least one attestation-satisfying independent valid supporting link/claim remains** (i.e., retraction solely within auxiliary pins under `ATTESTATION_REQUIRED_SUBSET`, or partial retraction under disjunctive `ALL_PINNED_RETRACTED`): the mutable `Fact` aggregate transitions atomically to `REASSESSMENT_REQUIRED` (non-visible to `ACTIVE_SERVING`) pending authorized reassessment.
   - Reinstatement (`ReinstatementLink`) MUST NOT automatically resurrect a `FactOutcome::Revoked` / `INVALIDATED` Fact or automatically return `UNSUPPORTED` to `ACTIVE` without reassessment, independent authorization, V3 `Attestation`, and aggregate CAS.

## 3. Physical DDL & Wire Schema Boundary (Explicitly Non-Frozen)

- Landing this ADR unblocks `INT-P0-01` at the **semantic architecture level** (`Option A + I1`).
- Consistent with `02-domain-model/phase-1-domain-model-freeze.md` §1/§8 and `03-memory-brain/proposition-envelope-and-claim-revision-storage-contract.md` (`SR22-01` `GATE-SR22-01-01`), concrete SQLite/SQL DDL, Rust crate types (`crates/**`), and cross-module physical wire encodings remain **OPEN / DEFERRED** until engineering-phase authorization and Owner B/D/I ratification.
- `SR22-01` `OpaquePropositionEnvelope` remains the lawful zero-downtime bridge (`Expand -> Dual-Write -> Deterministic Backfill -> Dual-Read Parity Verification -> Contract`) transitioning from `ADR_BLOCKED_OPAQUE` toward `OPTION_A_RATIFIED` upon formal Owner B/D/I sign-off.

## 4. Falsifiable Acceptance Gates (`GATE-ADR-001-01`..`04`)

1. **`GATE-ADR-001-01`**: `02-domain-model/adr/ADR-001-fact-claim-canonical-model.md` and its `docs/{en,zh-CN}/` mirrors exist with identical Option A + I1 semantics and exact canonical source-revision blob SHA (`I-23`/`I-24`).
2. **`GATE-ADR-001-02`**: Zero cross-document contradictions across `phase-1-domain-model-freeze.md`, `core-entities.md`, `CM13-01`, `CM19-01`, `canonical-memory-store.md`, and `SR22-01` on `UNSUPPORTED` vs. `INVALIDATED`, `aggregate_revision` CAS (no `FactRevisionRef` CAS), and absence of `FactOutcome::ReassessmentRequired`.
3. **`GATE-ADR-001-03`**: Direct `FactRevision -> EvidenceRef` and `Evidence.role` remain forbidden in all active normative contracts; GRADE fourth tier is strictly `INSUFFICIENT`.
4. **`GATE-ADR-001-04`**: Zero premature SQL DDL, wire-schema freeze, or `crates/**` edits are introduced by this ADR (`I-22`).
