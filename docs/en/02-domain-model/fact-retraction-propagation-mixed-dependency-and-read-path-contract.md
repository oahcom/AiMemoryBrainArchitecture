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
      last_verification_note: "Draft/Candidate Stage 1 EN mirror for Issue #3761; Owner acceptance and executable verification remain pending."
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
    canonical_scope: "Normative design contract for FactRevision retraction propagation, mixed-dependency semantics, and read-path behavior (Issue #3761 / CM19-01)"
    canonical_scope_id: "domain-model/fact-retraction-propagation-mixed-dependency-and-read-path"
    canonical_scope_keywords:
      - fact-retraction-propagation
      - mixed-dependency
      - read-path-quarantine
      - pending-propagation
      - owner-decision-fact-retraction-001
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md"
---

# FactRevision Retraction Propagation, Mixed-Dependency Semantics & Read-Path Behavior Contract

- Version: 1.0.0-draft
- Status: **Draft / Candidate** (proposed normative architecture contract; not final SSOT until merged and accepted by Owners B, D, F, G, and I)
- Source: [Normative source specification](../../../02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md)
- Source revision: d6f327d8b95f750f9d4a0d2533d28c60ed87e72d
- Tracking issue: `#3761` (`CM19-01`, Owner B; co-signers D / F / G / I)
- Stage 1 zero-collision boundary: introduces this standalone contract and its EN/ZH-CN mirrors only; Stage 2 minimal cross-reference pointer updates to `02-domain-model/phase-2-domain-extension.md` (`§3.2 L85-101`, `§3.16 L196-208`, `§8 L279-280`, `§9 L305-307`) and `02-domain-model/domain-model-overview.md` (`§3.15 L248-285`, `§3.16 L288-321`, `§8.1 L391-444`) are deferred to a follow-up PR. Orthogonal to `CM18-02` (`#3657`) and `SEC19-06` (`#3586`); closes the four intentionally undefined semantics of `OWNER-DECISION-FACT-RETRACTION-001` and the `D`/`I` handoff boundary (`pending_i()` / `pending_d()`). Zero modifications to `crates/**`, `scripts/**`, `00-governance/**`, or `14-ai-development/work-items/INDEX.md`.

## 1. Purpose, Invariants, and External Standards

This specification closes the four undefined semantics of `OWNER-DECISION-FACT-RETRACTION-001` (trigger & authorization, scope, mixed dependencies, and read-path behavior) and replaces `pending_i()` / `pending_d()` placeholders with explicit Owner I authorization and Owner D canonical commit handoffs.

- **Invariants enforced:**
  - `I-04` / `I-14`: `FactRevision` origins and `pinned_claim_revision_refs` MUST remain byte-immutable; revocations MUST append successor revisions rather than mutating or physically deleting history.
  - `I-05`: Stale or partially retracted facts MUST NOT leak into `ACTIVE_SERVING` responses.
  - `I-13`: Unauthenticated background auto-propagation MUST NOT bypass Owner I `authorization_decision_ref`.
  - `I-16`: Revocation propagation MUST bind Owner D `canonical_commit_ref`, `expected_head_revision_ref` CAS, and idempotent `operation_id`.
  - `I-20`: `Retraction` (`Revoked`) MUST remain strictly distinct from `Forget`; `HISTORICAL_AUDIT` MUST NOT expose `SUPPRESSED_FORGOTTEN` entries.
  - `I-22`: Uncalibrated real-time conjunctive check P99 latency and propagation pending-window caps MUST carry `[TO_VALIDATE]`.
  - `I-23` / `I-24`: Bilingual mirrors and normative identifiers MUST remain 1:1:1 synchronized.

- **External authoritative references:**
  - W3C PROV-DM: [The PROV Data Model](https://www.w3.org/TR/prov-dm/) (`Invalidation`, `wasRevisionOf`, `Agent`/`Responsibility`).
  - Truth Maintenance Systems: Doyle (1979) [A Truth Maintenance System](https://www.semanticscholar.org/paper/A-Truth-Maintenance-System-Doyle/f08f699374a27cdbc2c1ecf050ae285b01bda723); de Kleer (1986) [An Assumption-based TMS](https://www.researchgate.net/publication/220546361_An_assumption-based_TMS).
  - W3C Bitstring Status List v1.0: [Bitstring Status List v1.0](https://www.w3.org/TR/vc-bitstring-status-list/).
  - Provenance Semirings: Green, Karvounarakis & Tannen (PODS 2007) [Provenance Semirings](https://dl.acm.org/doi/10.1145/1265530.1265535); Senellart (DROPS OASIcs 2024) [Provenance](https://drops.dagstuhl.de/entities/document/10.4230/OASIcs.Tannen.9).

## 2. `FactRevocationPropagationEnvelope` (Trigger & `D`/`I` Handoff)

1. **Authorized triggers only**: Every revocation propagation MUST declare `trigger_kind` in `{EXPLICIT_ATTESTOR_CALL, GOVERNED_STEWARD_WORKFLOW, SCHEDULED_RECONCILIATION_AGENT}`, `trigger_actor_ref`, and non-empty `triggering_claim_revisions[]`. Unauthenticated automatic inference MUST NOT write `FactOutcome::Revoked`.
2. **Mandatory `I` and `D` bindings**: The envelope MUST bind Owner I `authority_binding.authorization_decision_ref` (MUST NOT be `pending_i()`) and Owner D `canonical_commit_binding.canonical_commit_ref` (MUST NOT be `pending_d()`), alongside `expected_head_revision_ref` CAS and `operation_id` idempotency.
3. **No automatic reinstatement**: Aligned with `epistemic-and-temporal-semantics.md §2.1 L97`, a subsequent `ReinstatementLink` MUST NOT automatically resurrect a committed `FactOutcome::Revoked`.

## 3. `FactMixedDependencyDispositionContract` (Scope & Mixed Dependencies)

1. **Immutable pin preservation**: Successor `FactRevision` records MUST preserve the original `pinned_claim_revision_refs` verbatim and partition dependencies into disjoint, union-complete `retracted_dependency_subset_refs` and `surviving_dependency_subset_refs`. In-place `retracted: bool` flags or pin deletion MUST NOT be permitted (`I-04`, `I-14`).
2. **Three explicit mixed-dependency policies**:
   - `ANY_PINNED_RETRACTED` (mandatory fail-closed default): Any retracted pin MUST append `FactOutcome::Revoked`.
   - `ATTESTATION_REQUIRED_SUBSET` (requires pre-declared `required_subset_refs`): Retracting a required pin MUST append `FactOutcome::Revoked`; retracting only auxiliary pins MUST append `FactOutcome::ReassessmentRequired`.
   - `ALL_PINNED_RETRACTED` (disjunctive independent evidence only): Partial retraction MUST append `FactOutcome::ReassessmentRequired` (MUST NOT silently remain `Active`); full retraction MUST append `FactOutcome::Revoked`.

## 4. `FactReadPathEvaluationContract` (Read-Path Behavior)

1. **Mode separation (`ACTIVE_SERVING` vs `HISTORICAL_AUDIT`)**: `ACTIVE_SERVING` MUST return only `SERVABLE_ACTIVE`. Authorized `HISTORICAL_AUDIT` MAY inspect `SUPPRESSED_REVOKED`, `QUARANTINED_REASSESSMENT_REQUIRED`, and `PENDING_PROPAGATION_QUARANTINED`, and MUST NOT expose `SUPPRESSED_FORGOTTEN` or `DENIED_UNAUTHORIZED` (`I-13`, `I-20`).
2. **Real-time conjunctive quarantine during pending window**: Within the propagation pending window (cap `[TO_VALIDATE]`, `I-22`), `ACTIVE_SERVING` MUST evaluate pinned `ClaimRevision` statuses in real time (P99 check overhead `[TO_VALIDATE]`) and MUST return `PENDING_PROPAGATION_QUARANTINED` whenever any required pin is `Retracted`, without mutating canonical state from the read path.
3. **Exact historical context pinning**: When Owner G reads historical `ContextVersion` by exact `FactRevisionRef`, the runtime MUST NOT silently drift to the latest head revision.

## 5. Fail-Closed Error Codes & Falsifiable Acceptance Gates

| Error Code | Trigger Condition | Mandatory Disposition |
| --- | --- | --- |
| `ERR_FACT_REV_UNAUTHENTICATED_AUTO_PROPAGATION` | Revocation attempted without valid `trigger_kind` or Owner I auth | Fail-closed reject (`I-13`) |
| `ERR_FACT_REV_PLACEHOLDER_AUTHORITY_REJECTED` | `pending_i()` or `pending_d()` placeholder present in binding | Fail-closed reject |
| `ERR_FACT_REV_INPLACE_MUTATION_FORBIDDEN` | Attempt to mutate `pinned_claim_revision_refs` or add `retracted: bool` | Permanent reject (`I-04`/`I-14`) |
| `ERR_FACT_REV_SUBSET_PARTITION_INVALID` | Retracted/surviving subsets overlap or omit pinned refs | Reject successor write |
| `ERR_FACT_REV_HEAD_CAS_CONFLICT` | `expected_head_revision_ref` mismatch or conflicting `operation_id` payload | Reject with CAS conflict (`I-16`) |
| `ERR_FACT_REV_FORGOTTEN_AUDIT_LEAK_BLOCKED` | `HISTORICAL_AUDIT` or read path encounters `SUPPRESSED_FORGOTTEN` | Suppress completely (`I-20`) |

- `GATE-CM19-01-01`: Unauthenticated auto-triggers and `pending_i()` / `pending_d()` placeholders MUST be 100% fail-closed rejected.
- `GATE-CM19-01-02`: Positive/negative vectors for `ANY_PINNED_RETRACTED`, `ATTESTATION_REQUIRED_SUBSET`, and `ALL_PINNED_RETRACTED` MUST pass with byte-immutable `pinned_claim_revision_refs`.
- `GATE-CM19-01-03`: During pending propagation, `ACTIVE_SERVING` MUST return `PENDING_PROPAGATION_QUARANTINED` for 100% of facts with retracted required pins.
- `GATE-CM19-01-04`: `HISTORICAL_AUDIT` MUST read `SUPPRESSED_REVOKED` with full provenance while returning 0 `SUPPRESSED_FORGOTTEN` entries.
- `GATE-CM19-01-05`: Idempotent `operation_id` replay MUST return the original successor; conflicting payload MUST fail CAS; `ReinstatementLink` MUST NOT auto-resurrect `Revoked` facts.
- `GATE-CM19-01-06`: Stage 1 bilingual EN/ZH-CN parity and `[TO_VALIDATE]` annotations (`I-22`/`I-23`/`I-24`).
