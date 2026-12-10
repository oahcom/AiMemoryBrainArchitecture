---
document_metadata:
  domain: domain-model
  role: design-specification
  steward: "Owner B"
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
      last_verified_date: "2026-12-10"
      last_verification_note: "GOV-DOC-002 document_metadata backfill for Stage 1 normative contract."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Canonical
    canonical_scope: "FactRevision retraction propagation, mixed-dependency semantics, and read-path behavior contract (CM19-01, #3761)"
    canonical_scope_id: "domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract"
    canonical_scope_keywords:
      - fact-retraction
      - mixed-dependency
      - read-path
      - cm19-01
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md"
    zh-CN: "docs/zh-CN/02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md"
---
# FactRevision Retraction Propagation, Mixed-Dependency Semantics, and Read-Path Behavior Contract (CM19-01)

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3761` (`CM19-01`, Owner B; co-sign Owners D/F/G/I).
- **Stage 1 Scope**: Closes the 4 semantics intentionally left open by `OWNER-DECISION-FACT-RETRACTION-001` (Trigger & authority boundary, Scope, Mixed dependencies, Read-path behavior) and resolves `B-P2-XO-01`/`B-P2-XO-02` handoff boundaries with Owners D and I.
- **Explicit Non-Overlap**: Does not duplicate `CM18-02` (`#3657` Claim reinstatement & calibration) or `SEC19-06` (`#3586` silent recovery security). Stage 2 back-links update `02-domain-model/phase-2-domain-extension.md` and `02-domain-model/domain-model-overview.md`.
- **Governing Invariants**: `I-04`, `I-05`, `I-13`, `I-14`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: Uncalibrated conjunctive-check P99 latency overhead and pending-propagation window ceilings are tagged `[TO_VALIDATE]` (`I-22`).

## 2. `FactRevocationPropagationEnvelope` (Trigger Authority & D/I Handoff)
1. **Explicit Authorized Triggers Only**:
   - Required fields: `trigger_kind` in `{EXPLICIT_ATTESTOR_CALL, GOVERNED_STEWARD_WORKFLOW, SCHEDULED_RECONCILIATION_AGENT}`, `trigger_actor_ref`, and non-empty `triggering_claim_revisions[]`. Unauthenticated background auto-inference is forbidden.
2. **Hard D/I Authority Bindings**:
   - Must bind Owner I `authority_binding.authorization_decision_ref` (rejecting `pending_i()`) and Owner D `canonical_commit_binding.canonical_commit_ref` (rejecting `pending_d()`), with `expected_head_revision_ref` CAS check and `operation_id` idempotency scope.
   - Same `operation_id` + identical payload replays idempotently; payload mismatch fails closed.
3. **No Auto-Resurrection**:
   - A subsequent `ReinstatementLink` on a previously retracted `ClaimRevision` MUST NEVER automatically resurrect a committed `FactOutcome::Revoked` revision.

## 3. `FactMixedDependencyDispositionContract` (Scope & Mixed Dependencies)
1. **Immutable Original Pins**:
   - A successor `FactRevision` preserves the original immutable `pinned_claim_revision_refs` byte-for-byte and partitions them into mutually exclusive, exhaustive `retracted_dependency_subset_refs` and `surviving_dependency_subset_refs`.
   - Adding a mutable `retracted: bool` or mutating/deleting pins in place is forbidden (`I-04`/`I-05`).
2. **Three Explicit Disposition Policies**:
   - `ANY_PINNED_RETRACTED` (mandatory fail-closed default): any retracted pinned claim appends `FactOutcome::Revoked`.
   - `ATTESTATION_REQUIRED_SUBSET` (requires pre-declared `required_subset_refs` on original attestation): loss of any required pin appends `FactOutcome::Revoked`; loss of auxiliary-only pins appends `FactOutcome::ReassessmentRequired`.
   - `ALL_PINNED_RETRACTED` (disjunctive independent evidence groups only): partial retraction appends `FactOutcome::ReassessmentRequired` (never silently stays `Active`); full retraction appends `FactOutcome::Revoked`.

## 4. `FactReadPathEvaluationContract` (Read-Path Isolation & Retraction != Forget)
1. **Serving vs. Historical Audit Modes**:
   - `ACTIVE_SERVING` returns `SERVABLE_ACTIVE` only.
   - Authorized `HISTORICAL_AUDIT` may inspect `SUPPRESSED_REVOKED`, `QUARANTINED_REASSESSMENT_REQUIRED`, and `PENDING_PROPAGATION_QUARANTINED` (preserving full original + successor + rationale), but MUST NEVER expose `SUPPRESSED_FORGOTTEN` or `DENIED_UNAUTHORIZED` (`I-20`/`I-13`).
2. **Pending-Propagation Window Quarantine**:
   - While revocation propagation is pending (`max_pending_propagation_window [TO_VALIDATE]`), `ACTIVE_SERVING` performs live conjunctive pin checks (`conjunctive_check_p99_overhead [TO_VALIDATE]`) and immediately suppresses any Fact with a retracted required pin as `PENDING_PROPAGATION_QUARANTINED` without writing `Revoked` from the read path.
   - Owner G historical `ContextVersion` reads by exact `FactRevisionRef` MUST NOT silently drift to latest head.

## 5. Fail-Closed Error Codes and Falsifiable Gates
- **Error Codes**: `ERR_FACT_REV_UNAUTHENTICATED_AUTO_PROPAGATION`, `ERR_FACT_REV_PLACEHOLDER_AUTHORITY_REJECTED`, `ERR_FACT_REV_INPLACE_MUTATION_FORBIDDEN`, `ERR_FACT_REV_SUBSET_PARTITION_INVALID`, `ERR_FACT_REV_HEAD_CAS_CONFLICT`, `ERR_FACT_REV_FORGOTTEN_AUDIT_LEAK_BLOCKED`.
- **Gates**:
  - `GATE-CM19-01-01`: Unauthenticated auto-triggers and `pending_i()`/`pending_d()` placeholders 100% rejected fail-closed.
  - `GATE-CM19-01-02`: All 3 mixed-dependency policies pass positive/negative vectors; `pinned_claim_revision_refs` byte-immutable and no `retracted: bool`.
  - `GATE-CM19-01-03`: Pending-window `ACTIVE_SERVING` returns `PENDING_PROPAGATION_QUARANTINED` 100% with zero stale Fact leakage.
  - `GATE-CM19-01-04`: `HISTORICAL_AUDIT` reads `SUPPRESSED_REVOKED` completely while blocking `SUPPRESSED_FORGOTTEN` 100% (`Retraction != Forget`).
  - `GATE-CM19-01-05`: `operation_id` replay idempotency, payload-mismatch conflict rejection, and zero auto-resurrection on `ReinstatementLink`.
  - `GATE-CM19-01-06`: Bilingual `docs/{en,zh-CN}/` mirror parity (`I-23`/`I-24`) and `[TO_VALIDATE]` tagging (`I-22`).
