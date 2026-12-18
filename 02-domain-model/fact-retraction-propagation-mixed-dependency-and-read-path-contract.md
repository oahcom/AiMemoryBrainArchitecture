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
      last_verification_note: "Draft/Candidate Stage 1 normative design specification for Issue #3761 (CM19-01); Owner acceptance and executable verification remain pending."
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
    canonical_status: Candidate
    canonical_scope: "Normative design contract for FactRevision retraction propagation, mixed-dependency disposition, D/I handoff, and read-path isolation (Issue #3761 / Wave CM19-01)"
    canonical_scope_id: "domain-model/fact-retraction-propagation-mixed-dependency-read-path"
    canonical_scope_keywords:
      - "fact-retraction"
      - "mixed-dependency"
      - "read-path-isolation"
      - "cm19-01"
      - "issue-3761"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md"
    zh-CN: "docs/zh-CN/02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md"
---
# FactRevision Retraction Propagation, Mixed-Dependency Semantics & Read-Path Behavior Contract (Wave CM19-01)
- Document ID: DOMAIN-CM19-01
- Status: Draft / Candidate (Stage 1 Standalone Specification for Issue #3761)
- Primary Owner: Owner B (Domain Model)
- Coordinating Owners: Owner D (Memory Brain / Governance / ForgetFence), Owner F (Memory Runtime), Owner G (Storage / Context), Owner I (Security / Auth / Isolation)
- Related Invariants: `I-04`, `I-05`, `I-13`, `I-14`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`
- English mirror: [EN mirror](../docs/en/02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md)
- Chinese mirror: [ZH-CN mirror](../docs/zh-CN/02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md)
## 1. Scope, Baseline Anchors & Failure Modes
### 1.1 Baseline Anchors (`origin/release/2026-12-11 @ acf223d17`)
- `02-domain-model/phase-2-domain-extension.md` §3.2, §3.16, §8 (`B-P2-XO-01`), and §9 (`B-P2-XO-02`): `OWNER-DECISION-FACT-RETRACTION-001` selects Option 3 (appending a `FactOutcome::Revoked` successor revision) while leaving four semantics undefined (Trigger, Scope, Mixed Dependencies, Read-Path Behavior) and leaving `pending_i()` / `pending_d()` placeholder windows open at the `D`/`I` handoff boundary.
- `02-domain-model/domain-model-overview.md` §3.15, §3.16, and §8.1: conjunctive shared-Fact visibility rules are defined for `Forget`, but lack read-path quarantine semantics when a pinned `ClaimRevision` is `Retracted` before the successor `FactRevision` commits.
- Non-overlap boundary: This contract does not duplicate `CM18-02` (`#3657` Claim reinstatement & confidence calibration) or `SEC19-06` (`#3586` silent recovery security); it strictly closes the four `OWNER-DECISION-FACT-RETRACTION-001` semantics and the `D`/`I` handoff boundary without modifying `crates/**`.
### 1.2 Production Failure Modes Addressed
1. **FM-01 (Stale Fact Remains Servable)**: A pinned `ClaimRevision` is `Retracted`, yet missing authorized propagation or conjunctive read-path quarantine allows `F`/`G` to serve unsupported `FactRevision` assertions (`I-04`, `I-14`).
2. **FM-02 (Mixed-Dependency Partial Retraction Leak)**: When a `FactRevision` pins multiple `ClaimRevisionRef`s and only a subset is retracted, missing `ANY_PINNED_RETRACTED` / `ATTESTATION_REQUIRED_SUBSET` / `ALL_PINNED_RETRACTED` policies cause ad-hoc pass-through or in-place pin deletion (`I-05`, `I-14`).
3. **FM-03 (Unauthenticated Auto-Propagation Bypassing `I`/`D`)**: Background watchers write `Revoked` directly or retain `pending_i()` / `pending_d()` placeholders, bypassing Owner I authorization and Owner D canonical commit (`I-13`, `I-16`).
4. **FM-04 (Conflating `Retraction` with `Forget`)**: Physically purging `Revoked` revisions destroys audit provenance (`I-05`, `I-14`), whereas downgrading `Forget` to `Revoked` leaks forgotten data on historical audit paths (`I-20`).
---
## 2. `FactRevocationPropagationEnvelope` (Trigger & `D`/`I` Handoff)
### 2.1 Authorized Trigger Taxonomy
- Every revocation propagation request MUST carry an explicit `FactRevocationPropagationEnvelope` with:
  - `trigger_kind` in `{EXPLICIT_ATTESTOR_CALL, GOVERNED_STEWARD_WORKFLOW, SCHEDULED_RECONCILIATION_AGENT}`.
  - `trigger_actor_ref`: verified typed principal/agent identity.
  - `triggering_claim_revisions[]`: non-empty list of retracted `ClaimRevisionRef`s.
- Unauthenticated automatic inference or watcher-initiated direct mutation MUST be rejected fail-closed (`ERR_FACT_REV_UNAUTHENTICATED_AUTO_PROPAGATION`).
### 2.2 Mandatory Owner I & Owner D Bindings
- `authority_binding.authorization_decision_ref`: MUST reference a live, non-placeholder Owner I `AuthorizationDecisionRef`. Any `pending_i()` placeholder MUST be rejected fail-closed (`ERR_FACT_REV_PLACEHOLDER_AUTHORITY_REJECTED`).
- `canonical_commit_binding`:
  - `canonical_commit_ref`: MUST reference a live Owner D canonical commit (rejecting `pending_d()`).
  - `expected_aggregate_revision`: optimistic CAS check against the mutable `Fact` aggregate's monotonic `aggregate_revision` (aligned with `phase-1-domain-model-freeze.md` §Bug-03 and `ADR-001`; `FactRevisionRef` MUST NOT be used as a CAS token and MAY be carried only as an informational `superseded_fact_revision_ref` lineage pointer); mismatch MUST fail with `ERR_FACT_REV_HEAD_CAS_CONFLICT`.
  - `operation_id`: idempotency key; identical-payload retries MUST return the committed successor idempotently, whereas divergent payloads with the same `operation_id` MUST be rejected fail-closed.
- Per `epistemic-and-temporal-semantics.md` §2.1, a subsequent `ReinstatementLink` MUST NOT automatically resurrect a committed `FactOutcome::Revoked` `FactRevision`; re-establishment requires a new attested `FactRevision`.
---
## 3. `FactMixedDependencyDispositionContract` (Scope & Mixed Dependencies)
### 3.1 Immutability & Disjoint Subset Partition
- A revocation successor `FactRevision` MUST preserve the original `pinned_claim_revision_refs` byte-for-byte without modification.
- Adding a mutable `retracted: bool` flag or deleting entries from `pinned_claim_revision_refs` in place is strictly forbidden (`ERR_FACT_REV_INPLACE_MUTATION_FORBIDDEN`).
- The successor MUST partition `pinned_claim_revision_refs` into two mutually exclusive, jointly exhaustive subsets:
  - `retracted_dependency_subset_refs`
  - `surviving_dependency_subset_refs`
- Any partition where intersection is non-empty or union differs from `pinned_claim_revision_refs` MUST fail closed (`ERR_FACT_REV_SUBSET_PARTITION_INVALID`).
### 3.2 Disposition Policies
All three policies concretely evaluate the `phase-1-domain-model-freeze.md` §Bug-03 and `ADR-001` §2.3 rule (zero remaining attestation-satisfying independent valid support -> `UNSUPPORTED`; `>= 1` remaining attestation-satisfying independent valid support -> `REASSESSMENT_REQUIRED`):
1. `ANY_PINNED_RETRACTED` (Default Fail-Closed Conjunctive Dependency): All pinned `ClaimRevisionRef`s form a single conjunctive support premise; retraction of any pinned `ClaimRevisionRef` leaves zero remaining attestation-satisfying independent valid support and MUST transition the mutable `Fact` aggregate out of `ACTIVE` visibility into `UNSUPPORTED` (non-visible); only a separate explicit authorized governance revocation decision transitions `UNSUPPORTED -> INVALIDATED` and appends `FactOutcome::Revoked`.
2. `ATTESTATION_REQUIRED_SUBSET`: Requires `required_subset_refs` pre-declared in the original attestation. Retraction of any member of `required_subset_refs` leaves zero remaining attestation-satisfying independent valid support and MUST transition the mutable `Fact` aggregate to `UNSUPPORTED` (with explicit governance revocation transitioning `UNSUPPORTED -> INVALIDATED` and appending `FactOutcome::Revoked`); retraction solely within auxiliary pins retains `>= 1` attestation-satisfying independent valid support and MUST transition the mutable `Fact` aggregate lifecycle state to `REASSESSMENT_REQUIRED` (aggregate state only; `FactOutcome::ReassessmentRequired` MUST NOT be modeled on immutable `FactRevision`).
3. `ALL_PINNED_RETRACTED` (Disjunctive Independent Evidence Only): Partial retraction retains `>= 1` independent valid supporting `ClaimRevisionRef` and MUST transition the mutable `Fact` aggregate lifecycle state to `REASSESSMENT_REQUIRED` (never silently remaining `ACTIVE` and never emitting `FactOutcome::ReassessmentRequired`); total retraction (zero remaining independent valid support) MUST transition the mutable `Fact` aggregate to `UNSUPPORTED`, requiring explicit governance revocation to transition `UNSUPPORTED -> INVALIDATED` and append `FactOutcome::Revoked`.
---
## 4. `FactReadPathEvaluationContract` (Read-Path Isolation)
### 4.1 Read Mode Separation
- `ACTIVE_SERVING`: MUST return only `SERVABLE_ACTIVE` revisions. Any revision evaluated as `SUPPRESSED_REVOKED`, `QUARANTINED_REASSESSMENT_REQUIRED`, `PENDING_PROPAGATION_QUARANTINED`, `SUPPRESSED_FORGOTTEN`, or `DENIED_UNAUTHORIZED` MUST be excluded.
- `HISTORICAL_AUDIT` (Authorized Audit Principal Only): MAY return `SUPPRESSED_REVOKED` (original revision, successor, and revocation reason), `QUARANTINED_REASSESSMENT_REQUIRED`, and `PENDING_PROPAGATION_QUARANTINED`, but MUST NEVER return `SUPPRESSED_FORGOTTEN` or `DENIED_UNAUTHORIZED` (`ERR_FACT_REV_FORGOTTEN_AUDIT_LEAK_BLOCKED`, preserving `I-20` and `I-13`).
### 4.2 Pending-Propagation Quarantine & Version Pinning
- During the pending-propagation window (before the successor `FactRevision` commits), `ACTIVE_SERVING` MUST perform a real-time conjunctive check on pinned `ClaimRevisionRef`s: if any required pinned `ClaimRevision` is `Retracted`, the read path MUST classify the `FactRevision` as `PENDING_PROPAGATION_QUARANTINED` and suppress it without performing an unauthorized write-back of `Revoked`.
- When Owner G reads a historical `ContextVersion` pinned to an exact `FactRevisionRef`, the read path MUST NOT silently drift to the latest head.
- Uncalibrated real-time conjunctive check P99 latency overhead and propagation-pending window upper bounds are explicitly marked `[TO_VALIDATE]` (`I-22`).
---
## 5. Fail-Closed Error Codes & Acceptance Gates
### 5.1 Error Codes
- `ERR_FACT_REV_UNAUTHENTICATED_AUTO_PROPAGATION`
- `ERR_FACT_REV_PLACEHOLDER_AUTHORITY_REJECTED`
- `ERR_FACT_REV_INPLACE_MUTATION_FORBIDDEN`
- `ERR_FACT_REV_SUBSET_PARTITION_INVALID`
- `ERR_FACT_REV_HEAD_CAS_CONFLICT`
- `ERR_FACT_REV_FORGOTTEN_AUDIT_LEAK_BLOCKED`
### 5.2 Falsifiable Acceptance Gates
- `GATE-CM19-01-01`: Unauthenticated auto-triggers and requests carrying `pending_i()` / `pending_d()` placeholders are 100% rejected fail-closed.
- `GATE-CM19-01-02`: All three mixed-dependency policies (`ANY_PINNED_RETRACTED`, `ATTESTATION_REQUIRED_SUBSET`, `ALL_PINNED_RETRACTED`) pass positive/negative vectors; `pinned_claim_revision_refs` remains byte-immutable with zero `retracted: bool` mutation.
- `GATE-CM19-01-03`: Within the pending-propagation window, `ACTIVE_SERVING` returns `PENDING_PROPAGATION_QUARANTINED` suppression for 100% of facts with retracted required pins and zero stale leaks.
- `GATE-CM19-01-04`: `HISTORICAL_AUDIT` reads `SUPPRESSED_REVOKED` with full provenance while `SUPPRESSED_FORGOTTEN` remains 100% unreadable (`Retraction != Forget`).
- `GATE-CM19-01-05`: Duplicate `operation_id` with identical payload returns the original successor idempotently; divergent payload triggers conflict rejection; `ReinstatementLink` never auto-resurrects `Revoked`.
- `GATE-CM19-01-06`: Stage 1 specification and `docs/{en,zh-CN}/` mirrors satisfy `I-23`/`I-24` parity, with uncalibrated latency/window thresholds tagged `[TO_VALIDATE]` (`I-22`).
